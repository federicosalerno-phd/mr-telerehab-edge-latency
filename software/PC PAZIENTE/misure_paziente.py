"""
MISURE_PAZIENTE.PY - Cosa registra il PC paziente e come calcola i tempi
========================================================================
Ogni prova crea misure/<prova>_paziente_<data_ora>/ con:

    paziente_frame.csv      una riga per immagine spedita (t_cattura, t1, peso del JPEG)
    paziente_messaggi.csv   una riga per MANO o GIUDIZIO arrivato (t1, t4, t5/t6, t11/t12, t_inoltro)
    paziente_ricevute.csv   una riga per RICEVUTA del visore
    paziente_ping.csv       una riga per PING (scarto tra gli orologi), qualunque connessione abbia usato
    run_info.json           parametri, programmi, webcam, orologio e riepilogo (con la strada dei PING)

Le tabelle si uniscono con frame_id. Nessuna formula ha bisogno di orologi
sincronizzati:

    rete PC↔server = (t11 − t1) − (t5 − t4)      andata + ritorno (per GIUDIZIO: t12 e t6)
    inoltro        =  t_inoltro − t11             tempo del PC per girare il messaggio
    rete PC↔visore = (t_ricevuta − t_inoltro) − (t_invio − t_arrivo)    andata + ritorno
    stima t1 → visore = (t_inoltro − t1) + rete PC↔visore / 2   (tratto supposto simmetrico)
"""

from __future__ import annotations

import logging
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence, Union

import numpy as np

from protocollo import MessaggioGiudizio, MessaggioMano, MessaggioPong, MessaggioRicevuta, Tipo
from registro_misure import statistiche
from sorgenti import FotoPronta

logger = logging.getLogger("pc_paziente")

MessaggioDiRitorno = Union[MessaggioMano, MessaggioGiudizio]

FILE_FRAME = "paziente_frame.csv"
FILE_MESSAGGI = "paziente_messaggi.csv"
FILE_RICEVUTE = "paziente_ricevute.csv"
FILE_PING = "paziente_ping.csv"
TABELLE: dict[str, tuple[str, ...]] = {
    FILE_FRAME: ("frame_id", "t_cattura_ns", "t_pronta_ns", "t1_ns", "jpeg_byte", "compressione_us",
                 "attesa_invio_us"),
    FILE_MESSAGGI: ("tipo", "frame_id", "t1_ns", "t4_ns", "t_server_ns", "t_arrivo_ns", "t_inoltro_ns",
                    "totale_us", "server_us", "rete_us", "inoltro_us", "mano_presente", "esercizio",
                    "gesto", "esito", "confidenza"),
    FILE_RICEVUTE: ("tipo", "frame_id", "t1_ns", "t_inoltro_ns", "t_ricevuta_ns", "t_arrivo_visore_ns",
                    "t_mostrato_visore_ns", "t_invio_visore_ns", "giro_us", "dentro_visore_us",
                    "rete_visore_us", "mostrato_us", "stima_arrivo_us", "stima_mostrato_us"),
    FILE_PING: ("seq", "t_a_ns", "t_b_ns", "t_c_ns", "t_d_ns", "rtt_us", "scarto_us"),
}
FRAME_PER_STATO = 150                 # una riga di stato ogni ~5 s a 30 immagini/s
_INOLTRI_RICORDATI = 600              # ~10 s di messaggi (60 al secondo): ricevute più in ritardo non si abbinano
_NOMI = {Tipo.MANO: "mano", Tipo.GIUDIZIO: "giudizio"}
_TEMPI = (
    "intervallo_invio_us", "compressione_us", "attesa_invio_us",
    "mano_totale_us", "mano_server_us", "mano_rete_us",
    "giudizio_totale_us", "giudizio_server_us", "giudizio_rete_us", "inoltro_us",
    "visore_rete_mano_us", "visore_dentro_mano_us", "visore_mostrato_mano_us",
    "stima_t1_al_visore_mano_us", "stima_t1_mostrato_mano_us",
    "visore_rete_giudizio_us", "visore_dentro_giudizio_us", "visore_mostrato_giudizio_us",
    "stima_t1_al_visore_giudizio_us", "stima_t1_mostrato_giudizio_us",
    "ping_rtt_us", "ping_scarto_us",
)


@dataclass(frozen=True)
class InoltroFatto:
    """Un messaggio girato al visore: serve per abbinargli la ricevuta."""

    t1_ns: int
    t_inoltro_ns: int


@dataclass(frozen=True)
class TempiRicevuta:
    """I tempi ricavati da una ricevuta, in µs (None = il visore non li ha misurati)."""

    giro_us: float                    # t_ricevuta − t_inoltro           (orologio del PC)
    dentro_visore_us: float           # t_invio − t_arrivo               (orologio del visore)
    rete_visore_us: float             # giro − dentro: andata + ritorno PC↔visore
    mostrato_us: float | None         # t_mostrato − t_arrivo            (orologio del visore)
    stima_arrivo_us: float            # da t1 all'arrivo nel visore (stima)
    stima_mostrato_us: float | None   # da t1 a quando il visore lo mostra (stima)


class RegistroInoltri:
    """Ricorda gli ultimi messaggi girati al visore, per abbinarli alle ricevute."""

    def __init__(self, massimo: int = _INOLTRI_RICORDATI) -> None:
        self._inoltri: OrderedDict[tuple[int, int], InoltroFatto] = OrderedDict()
        self._massimo = massimo

    def ricorda(self, tipo: Tipo, frame_id: int, t1_ns: int, t_inoltro_ns: int) -> None:
        """Annota un inoltro; i più vecchi oltre il massimo si dimenticano."""
        self._inoltri[(int(tipo), frame_id)] = InoltroFatto(t1_ns, t_inoltro_ns)
        while len(self._inoltri) > self._massimo:
            self._inoltri.popitem(last=False)

    def trova(self, tipo: Tipo, frame_id: int) -> InoltroFatto | None:
        """L'inoltro corrispondente (poi lo dimentica); None se sconosciuto o troppo vecchio."""
        return self._inoltri.pop((int(tipo), frame_id), None)


def _us(nanosecondi: int) -> float:
    return nanosecondi / 1000


def riga_frame(foto: FotoPronta, t1_ns: int) -> dict[str, Any]:
    """Una riga di paziente_frame.csv."""
    return {
        "frame_id": foto.frame_id, "t_cattura_ns": foto.t_cattura_ns, "t_pronta_ns": foto.t_pronta_ns,
        "t1_ns": t1_ns, "jpeg_byte": len(foto.jpeg),
        "compressione_us": round(_us(foto.t_pronta_ns - foto.t_cattura_ns), 1),
        "attesa_invio_us": round(_us(t1_ns - foto.t_pronta_ns), 1),
    }


def _t_server_ns(messaggio: MessaggioDiRitorno) -> int:
    """L'istante di partenza dal server: t5 per MANO, t6 per GIUDIZIO."""
    return messaggio.t5_ns if isinstance(messaggio, MessaggioMano) else messaggio.t6_ns


def tempi_messaggio(messaggio: MessaggioDiRitorno, t_arrivo_ns: int) -> tuple[float, float]:
    """(totale, server) in µs: totale = t_arrivo − t1 (PC), server = t5 o t6 − t4 (server)."""
    return _us(t_arrivo_ns - messaggio.t1_ns), _us(_t_server_ns(messaggio) - messaggio.t4_ns)


def riga_messaggio(messaggio: MessaggioDiRitorno, t_arrivo_ns: int, t_inoltro_ns: int | None) -> dict[str, Any]:
    """Una riga di paziente_messaggi.csv (t_arrivo = t11 per MANO, t12 per GIUDIZIO)."""
    totale_us, server_us = tempi_messaggio(messaggio, t_arrivo_ns)
    riga: dict[str, Any] = dict.fromkeys(TABELLE[FILE_MESSAGGI], "")
    riga.update(
        tipo="mano" if isinstance(messaggio, MessaggioMano) else "giudizio", frame_id=messaggio.frame_id,
        t1_ns=messaggio.t1_ns, t4_ns=messaggio.t4_ns, t_server_ns=_t_server_ns(messaggio),
        t_arrivo_ns=t_arrivo_ns, totale_us=round(totale_us, 1), server_us=round(server_us, 1),
        rete_us=round(totale_us - server_us, 1),
    )
    if t_inoltro_ns is not None:
        riga.update(t_inoltro_ns=t_inoltro_ns, inoltro_us=round(_us(t_inoltro_ns - t_arrivo_ns), 1))
    if isinstance(messaggio, MessaggioMano):
        riga["mano_presente"] = int(messaggio.presente)
    else:
        riga.update(esercizio=messaggio.esercizio, gesto=messaggio.gesto, esito=messaggio.esito,
                    confidenza=round(messaggio.confidenza, 4))
    return riga


def tempi_ricevuta(ricevuta: MessaggioRicevuta, inoltro: InoltroFatto, t_ricevuta_ns: int) -> TempiRicevuta:
    """Applica le formule della ricevuta (vedi l'inizio del file)."""
    giro_us = _us(t_ricevuta_ns - inoltro.t_inoltro_ns)
    dentro_us = _us(ricevuta.t_invio_ns - ricevuta.t_arrivo_ns)
    rete_us = giro_us - dentro_us
    mostrato_us = _us(ricevuta.t_mostrato_ns - ricevuta.t_arrivo_ns) if ricevuta.t_mostrato_ns else None
    arrivo_us = _us(inoltro.t_inoltro_ns - inoltro.t1_ns) + rete_us / 2
    return TempiRicevuta(giro_us, dentro_us, rete_us, mostrato_us, arrivo_us,
                         None if mostrato_us is None else arrivo_us + mostrato_us)


def riga_ricevuta(ricevuta: MessaggioRicevuta, inoltro: InoltroFatto, t_ricevuta_ns: int,
                  tempi: TempiRicevuta) -> dict[str, Any]:
    """Una riga di paziente_ricevute.csv."""

    def arrotonda(valore: float | None) -> float | str:
        return "" if valore is None else round(valore, 1)

    return {
        "tipo": _NOMI[ricevuta.tipo_ricevuto], "frame_id": ricevuta.frame_id, "t1_ns": inoltro.t1_ns,
        "t_inoltro_ns": inoltro.t_inoltro_ns, "t_ricevuta_ns": t_ricevuta_ns,
        "t_arrivo_visore_ns": ricevuta.t_arrivo_ns, "t_mostrato_visore_ns": ricevuta.t_mostrato_ns,
        "t_invio_visore_ns": ricevuta.t_invio_ns, "giro_us": arrotonda(tempi.giro_us),
        "dentro_visore_us": arrotonda(tempi.dentro_visore_us), "rete_visore_us": arrotonda(tempi.rete_visore_us),
        "mostrato_us": arrotonda(tempi.mostrato_us), "stima_arrivo_us": arrotonda(tempi.stima_arrivo_us),
        "stima_mostrato_us": arrotonda(tempi.stima_mostrato_us),
    }


def tempi_pong(pong: MessaggioPong, t_d_ns: int) -> tuple[float, float]:
    """Stima alla NTP in µs: (RTT, scarto = orologio del server − orologio del PC)."""
    rtt_us = _us((t_d_ns - pong.t_a_ns) - (pong.t_c_ns - pong.t_b_ns))
    scarto_us = _us((pong.t_b_ns - pong.t_a_ns) + (pong.t_c_ns - t_d_ns)) / 2
    return rtt_us, scarto_us


def riga_ping(pong: MessaggioPong, t_d_ns: int) -> dict[str, Any]:
    """Una riga di paziente_ping.csv."""
    rtt_us, scarto_us = tempi_pong(pong, t_d_ns)
    return {"seq": pong.seq, "t_a_ns": pong.t_a_ns, "t_b_ns": pong.t_b_ns, "t_c_ns": pong.t_c_ns,
            "t_d_ns": t_d_ns, "rtt_us": round(rtt_us, 1), "scarto_us": round(scarto_us, 1)}


def scarto_dai_ping_veloci(rtt_us: Sequence[float], scarto_us: Sequence[float]) -> float | None:
    """Scarto tra gli orologi stimato solo dal 10% di PING più veloci.

    Sulla connessione principale i PING viaggiano insieme alle immagini: quelli rimasti
    in coda dietro un JPEG hanno un RTT più alto e una stima distorta. Anche NTP tiene
    solo i più veloci. Sulla connessione dell'orologio (dal 03/11) quella coda non c'è,
    ma il filtro resta utile contro i ritardi casuali di rete e di Windows.
    """
    if len(rtt_us) == 0:
        return None
    soglia = float(np.percentile(rtt_us, 10))
    migliori = [scarto for rtt, scarto in zip(rtt_us, scarto_us) if rtt <= soglia]
    return round(float(np.median(migliori)), 1)


class StatoPaziente:
    """Contatori e tempi raccolti durante la prova."""

    def __init__(self) -> None:
        self.frame_inviati = 0
        self.mani_ricevute = 0
        self.mani_presenti = 0
        self.giudizi_ricevuti = 0
        self.messaggi_non_validi = 0
        self.ricevute = {"mano": 0, "giudizio": 0}
        self.ricevute_non_abbinate = 0
        self.ricevute_non_valide = 0
        self.ricevute_anomale = 0            # tempi negativi: orologio del visore sbagliato o ricevuta malfatta
        self.tempi: dict[str, list[float]] = {nome: [] for nome in _TEMPI}
        self._primo_t1_ns: int | None = None
        self._ultimo_t1_ns: int | None = None

    def registra_invio(self, foto: FotoPronta, t1_ns: int) -> None:
        """Una foto è partita verso il server."""
        self.frame_inviati += 1
        if self._ultimo_t1_ns is not None:
            self.tempi["intervallo_invio_us"].append(_us(t1_ns - self._ultimo_t1_ns))
        if self._primo_t1_ns is None:
            self._primo_t1_ns = t1_ns
        self._ultimo_t1_ns = t1_ns
        self.tempi["compressione_us"].append(_us(foto.t_pronta_ns - foto.t_cattura_ns))
        self.tempi["attesa_invio_us"].append(_us(t1_ns - foto.t_pronta_ns))

    def registra_messaggio(self, messaggio: MessaggioDiRitorno, t_arrivo_ns: int, t_inoltro_ns: int | None) -> None:
        """È arrivato un MANO o un GIUDIZIO."""
        totale_us, server_us = tempi_messaggio(messaggio, t_arrivo_ns)
        if isinstance(messaggio, MessaggioMano):
            flusso = "mano"
            self.mani_ricevute += 1
            self.mani_presenti += int(messaggio.presente)
        else:
            flusso = "giudizio"
            self.giudizi_ricevuti += 1
        self.tempi[f"{flusso}_totale_us"].append(totale_us)
        self.tempi[f"{flusso}_server_us"].append(server_us)
        self.tempi[f"{flusso}_rete_us"].append(totale_us - server_us)
        if t_inoltro_ns is not None:
            self.tempi["inoltro_us"].append(_us(t_inoltro_ns - t_arrivo_ns))

    def registra_ricevuta(self, tipo: Tipo, tempi: TempiRicevuta) -> None:
        """È arrivata (e si è abbinata) una ricevuta del visore."""
        nome = _NOMI[tipo]
        self.ricevute[nome] += 1
        if tempi.rete_visore_us < 0 or tempi.dentro_visore_us < 0:
            self.ricevute_anomale += 1
        self.tempi[f"visore_rete_{nome}_us"].append(tempi.rete_visore_us)
        self.tempi[f"visore_dentro_{nome}_us"].append(tempi.dentro_visore_us)
        self.tempi[f"stima_t1_al_visore_{nome}_us"].append(tempi.stima_arrivo_us)
        if tempi.mostrato_us is not None and tempi.stima_mostrato_us is not None:
            self.tempi[f"visore_mostrato_{nome}_us"].append(tempi.mostrato_us)
            self.tempi[f"stima_t1_mostrato_{nome}_us"].append(tempi.stima_mostrato_us)

    def registra_ping(self, pong: MessaggioPong, t_d_ns: int) -> None:
        """È arrivato un PONG."""
        rtt_us, scarto_us = tempi_pong(pong, t_d_ns)
        self.tempi["ping_rtt_us"].append(rtt_us)
        self.tempi["ping_scarto_us"].append(scarto_us)

    def fps_invio(self) -> float | None:
        """Immagini al secondo davvero spedite (dagli istanti t1)."""
        if self.frame_inviati < 2 or self._primo_t1_ns is None or self._ultimo_t1_ns is None:
            return None
        durata_s = (self._ultimo_t1_ns - self._primo_t1_ns) / 1e9
        return (self.frame_inviati - 1) / durata_s if durata_s > 0 else None

    def stato_breve(self) -> str:
        """Una riga di stato per il terminale."""
        ultimi = self.tempi["mano_totale_us"][-FRAME_PER_STATO:]
        mano_ms = float(np.median(ultimi)) / 1000 if ultimi else float("nan")
        return (f"frame {self.frame_inviati} | invio {self.fps_invio() or 0.0:.1f} img/s | "
                f"MANO {self.mani_ricevute} (t11-t1 mediana {mano_ms:.1f} ms) | "
                f"GIUDIZI {self.giudizi_ricevuti} | ricevute {self.ricevute['mano'] + self.ricevute['giudizio']}")

    def riepilogo(self, frame_scartati_coda: int, inoltri: dict[str, int] | None) -> dict[str, Any]:
        """Riepilogo della prova, salvato in run_info.json."""
        return {
            "frame_inviati": self.frame_inviati,
            "frame_scartati_coda": frame_scartati_coda,
            "fps_invio": round(self.fps_invio() or 0.0, 2),
            "mani_ricevute": self.mani_ricevute,
            "mani_presenti_percento": round(100 * self.mani_presenti / max(self.mani_ricevute, 1), 1),
            "giudizi_ricevuti": self.giudizi_ricevuti,
            "frame_senza_mano_di_ritorno": self.frame_inviati - self.mani_ricevute,
            "messaggi_non_validi": self.messaggi_non_validi,
            "inoltri": inoltri,
            "ricevute": dict(self.ricevute, non_abbinate=self.ricevute_non_abbinate,
                             non_valide=self.ricevute_non_valide, anomale=self.ricevute_anomale),
            "scarto_orologi_ping_veloci_us": scarto_dai_ping_veloci(
                self.tempi["ping_rtt_us"], self.tempi["ping_scarto_us"]),
            "tempi_us": {nome: statistiche(valori) for nome, valori in self.tempi.items()},
        }


def stampa_riepilogo(riepilogo: dict[str, Any], cartella: Path) -> None:
    """Scrive nel terminale i numeri principali (mediana e 95° percentile, in ms)."""
    tempi = riepilogo["tempi_us"]

    def ms(nome: str) -> str:
        valori = tempi[nome]
        if valori["mediana"] is None:
            return "     n/d"
        return f"{valori['mediana'] / 1000:8.2f} {valori['p95'] / 1000:8.2f}"

    ricevute = riepilogo["ricevute"]
    logger.info("Prova finita per: %s, dopo %.1f s", riepilogo.get("motivo_fine", "?"), riepilogo.get("durata_s", 0.0))
    logger.info("Frame inviati %d a %.1f img/s (buttati in coda %d) | MANO %d (mano trovata nel %.0f%%) "
                "| GIUDIZI %d | ricevute del visore %d + %d", riepilogo["frame_inviati"],
                riepilogo["fps_invio"], riepilogo["frame_scartati_coda"], riepilogo["mani_ricevute"],
                riepilogo["mani_presenti_percento"], riepilogo["giudizi_ricevuti"],
                ricevute["mano"], ricevute["giudizio"])
    if ricevute["anomale"]:
        logger.warning("%d ricevute con tempi negativi: controllare l'orologio del visore", ricevute["anomale"])
    logger.info("%-38s %8s %8s   (ms)", "", "mediana", "p95")
    for etichetta, chiave in (
        ("compressione JPEG (PC)", "compressione_us"),
        ("mano: totale (t11 - t1)", "mano_totale_us"),
        ("mano: server (t5 - t4)", "mano_server_us"),
        ("mano: rete PC-server andata+ritorno", "mano_rete_us"),
        ("giudizio: totale (t12 - t1)", "giudizio_totale_us"),
        ("giudizio: server (t6 - t4)", "giudizio_server_us"),
        ("inoltro al visore (dentro il PC)", "inoltro_us"),
        ("visore: rete andata+ritorno (mano)", "visore_rete_mano_us"),
        ("stima t1 -> mano nel visore", "stima_t1_al_visore_mano_us"),
        ("stima t1 -> mano applicata nel visore", "stima_t1_mostrato_mano_us"),
        ("ping: RTT", "ping_rtt_us"),
    ):
        logger.info("%-38s %s", etichetta, ms(chiave))
    scarto = riepilogo["scarto_orologi_ping_veloci_us"]
    if scarto is not None:
        logger.info("%-38s %8.3f ms  (dal 10%% di PING più veloci)", "scarto orologi server - PC", scarto / 1000)
    ping = riepilogo.get("ping")
    if ping is not None:
        logger.info("PING: %d sulla connessione %s (--porta-orologio %d), ricadute sulla principale %d",
                    ping["ping_inviati"], ping["connessione"], ping["porta_orologio"], ping["ricadute"])
    logger.info("Misure salvate in %s", cartella)
