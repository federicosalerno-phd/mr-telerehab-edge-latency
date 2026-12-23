"""
SESSIONE.PY - Stato e registrazione di una sessione del SERVER IA
=================================================================
Una sessione = una connessione del PC paziente. Qui stanno:
- i dati che passano da un pezzo all'altro del server (FrameInCoda, EsitoVisione);
- StatoSessione: finestra della LSTM, valutatore, contatori e durate misurate;
- il formato delle righe dei due file CSV e il riepilogo finale.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from typing import Any

import numpy as np

from config import ConfigServer
from protocollo import MessaggioFrame
from punti_mano import PuntiMano
from registro_misure import statistiche
from valutazione_gesto import (
    FPS_ADDESTRAMENTO, FinestraGesti, Giudizio, ProgrammaEsercizi, RitmoFinestra, ValutatoreEsercizio,
    conferme_con_passo,
)

logger = logging.getLogger("server_ia")

FILE_FRAME = "server_frame.csv"
FILE_GIUDIZI = "server_giudizi.csv"
COLONNE_FRAME = (
    "frame_id", "t1_ns", "t4_ns", "inizio_ns", "attesa_us", "decodifica_us", "mediapipe_us",
    "scena_us", "t5_ns", "mano_presente", "lato", "punteggio_lato", "lstm_avviata",
)
COLONNE_GIUDIZI = (
    "frame_id", "t1_ns", "t4_ns", "avvio_lstm_ns", "lstm_us", "t6_ns", "esercizio", "gesto",
    "confidenza", "esito", "stabile",
)
FRAME_PER_STATO = 150             # una riga di stato ogni ~5 s a 30 fps
_DURATE = ("attesa_us", "decodifica_us", "mediapipe_us", "scena_us", "server_mano_us",
           "lstm_us", "server_giudizio_us")
_FRAME_PER_CONTROLLO_FPS = 90     # dopo ~3 s si controlla il ritmo in ingresso
_TOLLERANZA_FPS = 0.10


@dataclass(frozen=True)
class FrameInCoda:
    """Un frame ricevuto, con l'istante di arrivo t4."""

    messaggio: MessaggioFrame
    t4_ns: int


@dataclass(frozen=True)
class EsitoVisione:
    """Risultato di decodifica + MediaPipe + scena, con le durate in µs."""

    punti: PuntiMano
    ossa: np.ndarray | None
    decodifica_us: float
    mediapipe_us: float
    scena_us: float


class StatoSessione:
    """Strumenti e contatori di una sessione (= una connessione del PC paziente)."""

    def __init__(self, cfg: ConfigServer, inizio_ns: int) -> None:
        """Prepara finestra, valutatore e contatori vuoti.

        Args:
            cfg: parametri del server.
            inizio_ns: istante di inizio della sessione (per il programma esercizi).
        """
        self.finestra = FinestraGesti()
        self.ritmo = RitmoFinestra(cfg.passo_finestra, cfg.passo_lstm)
        self.conferme = conferme_con_passo(cfg.conferme_giudizio, cfg.passo_lstm)
        self.valutatore = ValutatoreEsercizio(cfg.soglia_confidenza, self.conferme)
        self.programma = ProgrammaEsercizi(cfg.esercizi, cfg.durata_esercizio_s)
        self.inizio_ns = inizio_ns
        self.lstm_in_corso: asyncio.Task[None] | None = None
        self.frame_ricevuti = 0
        self.frame_elaborati = 0
        self.frame_scartati_coda = 0
        self.frame_non_validi = 0
        self.messaggi_non_validi = 0
        self.mani_trovate = 0
        self.giudizi_inviati = 0
        self.lstm_saltate = 0              # toccava alla LSTM, ma era ancora occupata
        self.finestra_aggiornamenti = 0    # frame entrati nella finestra (uno ogni passo_finestra)
        self.lstm_fuori_turno = 0          # finestra piena ma non è il turno della LSTM (passo_lstm)
        self.durate: dict[str, list[float]] = {nome: [] for nome in _DURATE}
        self._primo_t4_ns: int | None = None
        self._ultimo_t4_ns: int | None = None
        self._primo_t4_finestra_ns: int | None = None      # t4 del primo e dell'ultimo frame entrato
        self._ultimo_t4_finestra_ns: int | None = None     # nella finestra (ritmo vero della finestra)

    def nuovo_frame(self, t4_ns: int) -> None:
        """Conta un frame arrivato e, dopo qualche secondo, controlla il ritmo."""
        self.frame_ricevuti += 1
        if self._primo_t4_ns is None:
            self._primo_t4_ns = t4_ns
        self._ultimo_t4_ns = t4_ns
        if self.frame_ricevuti == _FRAME_PER_CONTROLLO_FPS:
            self._controlla_ritmo()

    def _controlla_ritmo(self) -> None:
        """Avvisa se la finestra della LSTM non va a 30 Hz (immagini al secondo diviso passo_finestra)."""
        fps = self.fps_ingresso()
        if fps is None:
            return
        passo = self.ritmo.passo_finestra
        ritmo = fps / passo
        if abs(ritmo - FPS_ADDESTRAMENTO) <= _TOLLERANZA_FPS * FPS_ADDESTRAMENTO:
            return
        if passo == 1:
            logger.warning(
                "Arrivano %.1f immagini/s ma la LSTM è addestrata a %d: "
                "il riconoscimento dei gesti può peggiorare", fps, FPS_ADDESTRAMENTO)
            if fps > 1.5 * FPS_ADDESTRAMENTO:
                logger.warning("Con la camera a %.0f fps serve --passo-finestra %d",
                               fps, round(fps / FPS_ADDESTRAMENTO))
        else:
            logger.warning(
                "Arrivano %.1f immagini/s: con --passo-finestra %d la finestra della LSTM va a %.1f Hz, "
                "ma la LSTM è addestrata a %d: il riconoscimento dei gesti può peggiorare",
                fps, passo, ritmo, FPS_ADDESTRAMENTO)

    def ritmo_finestra(self) -> float | None:
        """Frame al secondo entrati davvero nella finestra della LSTM (dagli istanti t4).

        Se gli istanti non ci sono, la stima: immagini al secondo / passo_finestra.
        """
        primo, ultimo = self._primo_t4_finestra_ns, self._ultimo_t4_finestra_ns
        if self.finestra_aggiornamenti >= 2 and primo is not None and ultimo is not None and ultimo > primo:
            return (self.finestra_aggiornamenti - 1) / ((ultimo - primo) / 1e9)
        fps = self.fps_ingresso()
        return None if fps is None else fps / self.ritmo.passo_finestra

    def aggiorna_finestra(self, frame_id: int, normalizzati: np.ndarray, t4_ns: int | None = None) -> bool:
        """Mette il frame nella finestra, se è il suo turno, e dice se avviare adesso la LSTM.

        Args:
            frame_id: numero del frame (entra solo se divisibile per passo_finestra).
            normalizzati: i 63 valori dei punti della mano.
            t4_ns: arrivo del frame al server, per misurare il ritmo vero della finestra.

        Returns:
            Vero se la finestra è appena cambiata, è piena, tocca alla LSTM (passo_lstm) e la LSTM
            è libera. Se toccava alla LSTM ma è ancora occupata, il giro si salta (lstm_saltate),
            come prima: niente code. Con passo_finestra = passo_lstm = 1 è il comportamento di sempre.
        """
        if not self.ritmo.entra(frame_id):
            return False
        self.finestra.aggiungi(normalizzati)
        self.finestra_aggiornamenti += 1
        if t4_ns is not None:
            if self._primo_t4_finestra_ns is None:
                self._primo_t4_finestra_ns = t4_ns
            self._ultimo_t4_finestra_ns = t4_ns
        if not self.finestra.piena():
            return False
        if not self.ritmo.tocca_alla_lstm():
            self.lstm_fuori_turno += 1
            return False
        if self.lstm_libera():
            return True
        self.lstm_saltate += 1
        return False

    def fps_ingresso(self) -> float | None:
        """Immagini al secondo in arrivo, calcolate sugli istanti t4."""
        if self.frame_ricevuti < 2 or self._primo_t4_ns is None or self._ultimo_t4_ns is None:
            return None
        durata_s = (self._ultimo_t4_ns - self._primo_t4_ns) / 1e9
        return (self.frame_ricevuti - 1) / durata_s if durata_s > 0 else None

    def lstm_libera(self) -> bool:
        """Vero se la LSTM non sta già lavorando su una finestra precedente."""
        return self.lstm_in_corso is None or self.lstm_in_corso.done()

    def registra_frame(self, durate: dict[str, float], mano_presente: bool) -> None:
        """Aggiunge le durate del ramo visione/mano di un frame."""
        self.frame_elaborati += 1
        self.mani_trovate += int(mano_presente)
        for nome, valore in durate.items():
            self.durate[nome].append(valore)

    def registra_giudizio(self, lstm_us: float, server_giudizio_us: float) -> None:
        """Aggiunge le durate del ramo gesto."""
        self.giudizi_inviati += 1
        self.durate["lstm_us"].append(lstm_us)
        self.durate["server_giudizio_us"].append(server_giudizio_us)

    def stato_breve(self) -> str:
        """Una riga di stato per il terminale."""
        ultime = self.durate["server_mano_us"][-FRAME_PER_STATO:]
        mediana_ms = float(np.median(ultime)) / 1000 if ultime else float("nan")
        percento = 100 * self.mani_trovate / max(self.frame_elaborati, 1)
        return (f"frame {self.frame_elaborati} | ingresso {self.fps_ingresso() or 0.0:.1f} img/s | "
                f"mano trovata {percento:.0f}% | server→mano mediana {mediana_ms:.1f} ms | "
                f"giudizi {self.giudizi_inviati}, LSTM saltate {self.lstm_saltate}")

    def riepilogo(self, deriva_orologio_ns: int) -> dict[str, Any]:
        """Riepilogo della sessione, salvato in run_info.json."""
        return {
            "frame_ricevuti": self.frame_ricevuti,
            "frame_elaborati": self.frame_elaborati,
            "frame_scartati_coda": self.frame_scartati_coda,
            "frame_non_validi": self.frame_non_validi,
            "messaggi_non_validi": self.messaggi_non_validi,
            "giudizi_inviati": self.giudizi_inviati,
            "lstm_saltate": self.lstm_saltate,
            "passo_finestra": self.ritmo.passo_finestra,
            "passo_lstm": self.ritmo.passo_lstm,
            "conferme_effettive": self.conferme,
            "finestra_aggiornamenti": self.finestra_aggiornamenti,
            "lstm_fuori_turno": self.lstm_fuori_turno,
            "mani_trovate_percento": round(100 * self.mani_trovate / max(self.frame_elaborati, 1), 1),
            "fps_ingresso": round(self.fps_ingresso() or 0.0, 2),
            "ritmo_finestra_hz": round(self.ritmo_finestra() or 0.0, 2),
            "deriva_orologio_ms": round(deriva_orologio_ns / 1e6, 3),
            "durate_us": {nome: statistiche(valori) for nome, valori in self.durate.items()},
        }


def riga_frame(elemento: FrameInCoda, inizio_ns: int, attesa_us: float, visione: EsitoVisione,
               t5_ns: int, lstm_avviata: bool) -> dict[str, Any]:
    """Una riga di server_frame.csv."""
    frame, punti = elemento.messaggio, visione.punti
    return {
        "frame_id": frame.frame_id,
        "t1_ns": frame.t1_ns,
        "t4_ns": elemento.t4_ns,
        "inizio_ns": inizio_ns,
        "attesa_us": round(attesa_us, 1),
        "decodifica_us": round(visione.decodifica_us, 1),
        "mediapipe_us": round(visione.mediapipe_us, 1),
        "scena_us": round(visione.scena_us, 1),
        "t5_ns": t5_ns,
        "mano_presente": int(punti.presente),
        "lato": punti.lato or "",
        "punteggio_lato": round(punti.punteggio_lato, 3),
        "lstm_avviata": int(lstm_avviata),
    }


def riga_giudizio(elemento: FrameInCoda, avvio_ns: int, lstm_us: float, t6_ns: int,
                  giudizio: Giudizio) -> dict[str, Any]:
    """Una riga di server_giudizi.csv (frame_id = ultimo frame della finestra)."""
    frame = elemento.messaggio
    return {
        "frame_id": frame.frame_id,
        "t1_ns": frame.t1_ns,
        "t4_ns": elemento.t4_ns,
        "avvio_lstm_ns": avvio_ns,
        "lstm_us": round(lstm_us, 1),
        "t6_ns": t6_ns,
        "esercizio": giudizio.esercizio,
        "gesto": giudizio.gesto,
        "confidenza": round(giudizio.confidenza, 4),
        "esito": giudizio.esito,
        "stabile": int(giudizio.stabile),
    }


def testo_riepilogo(riepilogo: dict[str, Any]) -> str:
    """Il riepilogo in una forma leggibile nel terminale (mediana / p95)."""
    durate = riepilogo["durate_us"]

    def ms(nome: str) -> str:
        valori = durate[nome]
        if valori["mediana"] is None:
            return "n/d"
        return f"{valori['mediana'] / 1000:.1f}/{valori['p95'] / 1000:.1f} ms"

    return (f"frame {riepilogo['frame_elaborati']}/{riepilogo['frame_ricevuti']} "
            f"(scartati in coda {riepilogo['frame_scartati_coda']}, non validi {riepilogo['frame_non_validi']}), "
            f"ingresso {riepilogo['fps_ingresso']} img/s, mano trovata {riepilogo['mani_trovate_percento']}%, "
            f"giudizi {riepilogo['giudizi_inviati']} (LSTM saltate {riepilogo['lstm_saltate']}) "
            f"| mediana/p95: attesa {ms('attesa_us')}, decodifica {ms('decodifica_us')}, "
            f"MediaPipe {ms('mediapipe_us')}, scena {ms('scena_us')}, LSTM {ms('lstm_us')}, "
            f"server→mano {ms('server_mano_us')}, server→giudizio {ms('server_giudizio_us')}")
