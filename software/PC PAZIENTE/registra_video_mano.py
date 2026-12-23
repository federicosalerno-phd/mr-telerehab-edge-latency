"""
REGISTRA_VIDEO_MANO.PY - Registra un video della mano per prove ripetibili
=========================================================================
Per confrontare due versioni del server (per esempio MediaPipe in modalità
"immagine" e in modalità "video") servono le STESSE immagini in tutte le
prove. Questo script registra la webcam passando dalla stessa SorgenteWebcam
di pc_paziente.py: stesso tetto di immagini al secondo (30) e stesso ritaglio
al centro se la webcam è 16:9. Le immagini salvate sono quindi quelle che il
server vedrebbe dal vivo, salvo la compressione JPEG, che si rifà dopo.

Una scritta sullo schermo guida gli esercizi 0-5; compare solo nell'anteprima,
nel video salvato non c'è. Accanto al video c'è un file .json con i tratti
(quale esercizio c'era, da quale immagine a quale): così ogni immagine ha la
sua etichetta. Parametri e programma stanno in config_registrazione.py.

Uso (dalla cartella PC PAZIENTE, con il Python del progetto):
    python registra_video_mano.py                                 # programma predefinito
    python registra_video_mano.py --secondi-esercizio 20 --camera 1
    python registra_video_mano.py --senza-anteprima --secondi-esercizio 2   # prova rapida

Programma predefinito: 1 s di preparazione (non si salva: la webcam regola
ancora la luce), 5 s senza mano, gli esercizi 0-5 per 15 s l'uno, 5 s senza
mano: 1 minuto e 40 secondi di video. Per fermarsi prima: Q o Esc nella
finestra (vale anche Ctrl+C lì, o chiuderla), oppure Ctrl+C nel terminale. Il
video resta valido fino a lì e il .json dice dove e perché ci si è fermati.
Se la webcam dà meno di 27 immagini al secondo il programma avvisa: la LSTM
del server ne vuole 30 e il confronto non sarebbe attendibile.
Risultato:  video\\mano_AAAAMMGG_HHMMSS.avi  e  video\\mano_AAAAMMGG_HHMMSS.json
Codice di uscita: 0 tutto bene (anche se fermato a mano); 1 errore (webcam che
non si apre, nessuna immagine, file non scrivibile); 2 presa incompleta per
colpa della webcam o ritmo troppo lento per la LSTM.
"""

from __future__ import annotations

import ctypes
import json
import logging
import signal
import sys
import threading
import time
from contextlib import ExitStack, contextmanager
from datetime import datetime
from itertools import accumulate
from pathlib import Path
from typing import Any, Callable, Iterator, Sequence

import cv2
import numpy as np

from config_registrazione import (
    NOMI_ESERCIZI, SENZA_MANO, ConfigRegistrazione, Tratto, config_da_argomenti, costruisci_parser, programma,
)
from controlla_webcam import giudica_ritmo
from sorgenti import SorgenteWebcam, apri_cattura_webcam

logger = logging.getLogger("registra_video_mano")

QUALITA_MJPG = 95                   # più alta del JPEG 70 della catena, che si riapplica dopo
MOTIVO_COMPLETATO = "programma_completato"
MOTIVI_COLPA_WEBCAM = ("webcam_muta", "errore_opencv")     # presa incompleta non voluta: codice di uscita 2
_TASTI_FINE = (ord("q"), ord("Q"), 27, 3)       # Q, Esc, Ctrl+C dentro la finestra
_FINESTRA = "Registrazione mano - Q o Esc per fermare"


def _disegna_guida(immagine: np.ndarray, righe: Sequence[str]) -> np.ndarray:
    """Copia dell'immagine con le tre righe di guida (l'originale resta pulito per il video)."""
    anteprima = immagine.copy()
    stili = ((0.7, (0, 255, 0)), (1.0, (0, 255, 255)), (0.55, (200, 200, 200)))
    for riga, (frase, (scala, colore)) in enumerate(zip(righe, stili)):
        cv2.putText(anteprima, frase, (10, 30 + riga * 32), cv2.FONT_HERSHEY_SIMPLEX, scala, colore, 2)
    return anteprima


@contextmanager
def _ctrl_c_alza_bandierina(fermo: threading.Event) -> Iterator[None]:
    """Nel thread principale Ctrl+C alza solo la bandierina: il ciclo si ferma a fine giro, mai a metà.

    Resta attivo finché il .json non è su disco, così un secondo Ctrl+C impaziente
    non interrompe la chiusura del video. Il gestore chiama Event.set(), che prende
    un lucchetto: va bene perché il thread principale fa solo is_set(), senza lucchetto.
    """
    if threading.current_thread() is not threading.main_thread():
        yield
        return
    precedente = signal.signal(signal.SIGINT, lambda *_: fermo.set())
    try:
        yield
    finally:
        signal.signal(signal.SIGINT, precedente)


def _timer_preciso(pila: ExitStack) -> None:
    """Su Windows porta il timer di sistema a 1 ms per tutta la presa: waitKey(1) dura 1 ms, non 16."""
    if sys.platform != "win32":
        return
    try:
        winmm = ctypes.windll.winmm                      # type: ignore[attr-defined]
        if winmm.timeBeginPeriod(1) == 0:
            pila.callback(winmm.timeEndPeriod, 1)
    except (AttributeError, OSError):
        logger.warning("Timer di sistema non regolabile: l'anteprima potrebbe far saltare qualche immagine")


class _Presa:
    """Lo stato di una registrazione: tratti chiusi, immagini scritte, tempi e com'è finita."""

    def __init__(self, cfg: ConfigRegistrazione, tratti: Sequence[Tratto],
                 adesso: Callable[[], float], fermo: threading.Event) -> None:
        self.cfg, self.tratti, self.adesso, self.fermo = cfg, tuple(tratti), adesso, fermo
        self.fine_tratto_s = list(accumulate(t.secondi for t in self.tratti))
        self.etichette: list[dict[str, Any]] = []
        self.indice = 0                 # tratto in corso
        self.frame_inizio = 0           # prima immagine del tratto in corso
        self.n_frame = 0                # immagini scritte nel video
        self.preparazione = 0           # immagini lette e buttate all'inizio
        self.t_primo_s: float | None = None
        self.t_ultimo_s: float | None = None
        self.inizio_iso = ""            # ora della prima immagine salvata
        self.motivo_fine = ""

    @property
    def durata_s(self) -> float:
        """Secondi tra la prima e l'ultima immagine salvata."""
        if self.t_primo_s is None or self.t_ultimo_s is None:
            return 0.0
        return self.t_ultimo_s - self.t_primo_s

    def esegui(self, sorgente: SorgenteWebcam, scrittore: cv2.VideoWriter) -> None:
        """Preparazione, poi i tratti del programma; chiude il tratto a metà se ci si ferma prima."""
        try:
            if self._prepara(sorgente):
                self._registra(sorgente, scrittore)
        except cv2.error as errore:         # finestra o scrittura: i conteggi sono già coerenti qui
            logger.error("Errore OpenCV: %s", errore)
            self.motivo_fine = "errore_opencv"
        if self.indice < len(self.tratti) and self.n_frame > self.frame_inizio:
            self._chiudi_tratto(self.durata_s + 1 / self.cfg.fps)      # finisce un'immagine dopo l'ultima
        if self.motivo_fine != MOTIVO_COMPLETATO and self.n_frame > 0:
            logger.info("Fermata (%s): chiudo il video e scrivo il .json", self.motivo_fine)

    def _prepara(self, sorgente: SorgenteWebcam) -> bool:
        """Legge e butta le immagini dei primi secondi, contati dalla prima che arriva.

        Returns:
            Falso se ci si deve già fermare (bandierina, webcam muta, tasto).
        """
        if self.cfg.secondi_preparazione <= 0:
            return True
        inizio: float | None = None
        while True:
            if self.fermo.is_set():
                self.motivo_fine = "ctrl_c"
                return False
            immagine = self._leggi(sorgente)
            if immagine is None:
                return False
            istante = self.adesso()
            inizio = istante if inizio is None else inizio
            self.preparazione += 1
            restanti = self.cfg.secondi_preparazione - (istante - inizio)
            if restanti <= 0:
                return True
            righe = ("PREPARATI: non si registra ancora", f"{restanti:4.1f} s", f"poi: {self.tratti[0].nome}")
            if self.cfg.anteprima and self._mostra(immagine, righe):
                return False

    def _registra(self, sorgente: SorgenteWebcam, scrittore: cv2.VideoWriter) -> None:
        """Il ciclo vero: ogni immagine va nel tratto che corrisponde al suo istante."""
        logger.info("Registrazione iniziata. Tratto 1/%d: %s", len(self.tratti), self.tratti[0].nome)
        while self.indice < len(self.tratti):
            if self.fermo.is_set():
                self.motivo_fine = "ctrl_c"
                return
            immagine = self._leggi(sorgente)
            if immagine is None:
                return
            istante = self.adesso()
            if self.t_primo_s is None:
                self.t_primo_s = istante
                self.inizio_iso = datetime.now().isoformat(timespec="seconds")
            trascorsi = istante - self.t_primo_s
            while self.indice < len(self.tratti) and trascorsi >= self.fine_tratto_s[self.indice]:
                self._chiudi_tratto()
            if self.indice >= len(self.tratti):
                break
            scrittore.write(immagine)
            self.n_frame += 1
            self.t_ultimo_s = istante
            if self.cfg.anteprima and self._mostra(immagine, self._guida(trascorsi)):
                return
        self.motivo_fine = MOTIVO_COMPLETATO

    def _leggi(self, sorgente: SorgenteWebcam) -> np.ndarray | None:
        """La prossima immagine; None (e motivo "webcam_muta") se la webcam non ne dà più."""
        try:
            return sorgente.prossima()
        except RuntimeError as errore:
            logger.error("%s", errore)
            self.motivo_fine = "webcam_muta"
            return None

    def _guida(self, trascorsi: float) -> tuple[str, str, str]:
        """Le tre righe dell'anteprima: tratto in corso, secondi che restano, tratto successivo."""
        tratto = self.tratti[self.indice]
        prossimo = self.tratti[self.indice + 1].nome if self.indice + 1 < len(self.tratti) else "fine"
        return (f"{self.indice + 1}/{len(self.tratti)}  {tratto.nome}",
                f"{self.fine_tratto_s[self.indice] - trascorsi:4.1f} s", f"poi: {prossimo}")

    def _mostra(self, immagine: np.ndarray, righe: Sequence[str]) -> bool:
        """Mostra l'anteprima; vero se l'utente vuole fermarsi (tasto o finestra chiusa)."""
        cv2.imshow(_FINESTRA, _disegna_guida(immagine, righe))
        if (cv2.waitKey(1) & 0xFF) in _TASTI_FINE:
            self.motivo_fine = "tasto"
            return True
        if cv2.getWindowProperty(_FINESTRA, cv2.WND_PROP_VISIBLE) < 1:
            self.motivo_fine = "finestra_chiusa"
            return True
        return False

    def _chiudi_tratto(self, fine_s: float | None = None) -> None:
        """Scrive l'etichetta del tratto in corso e passa al successivo.

        Args:
            fine_s: istante di fine vero, se ci si è fermati prima di quello previsto.
        """
        tratto = self.tratti[self.indice]
        fine_prevista = self.fine_tratto_s[self.indice]
        inizio = fine_prevista - tratto.secondi
        fine = fine_prevista if fine_s is None else fine_s
        n = self.n_frame - self.frame_inizio
        self.etichette.append({
            "esercizio": tratto.esercizio, "nome": tratto.nome, "frame_inizio": self.frame_inizio,
            "frame_fine": self.n_frame, "n_frame": n, "inizio_s": round(inizio, 2), "fine_s": round(fine, 2),
        })
        attese = (fine - inizio) * self.cfg.fps
        if n < attese / 2:
            logger.warning("Tratto '%s': solo %d immagini invece di circa %d (webcam lenta o PC occupato?)",
                           tratto.nome, n, round(attese))
        self.indice += 1
        self.frame_inizio = self.n_frame
        if self.indice < len(self.tratti):
            logger.info("Tratto %d/%d: %s", self.indice + 1, len(self.tratti), self.tratti[self.indice].nome)

    def info(self, file_video: Path, webcam: dict[str, Any], scrittore: str) -> dict[str, Any]:
        """Il contenuto del .json che accompagna il video."""
        cfg = self.cfg
        fps_misurati = (self.n_frame - 1) / self.durata_s if self.n_frame > 1 and self.durata_s > 0 else None
        if fps_misurati is None:
            ritmo_ok, giudizio = False, "troppo poche immagini per misurare il ritmo"
        else:
            ritmo_ok, giudizio = giudica_ritmo(fps_misurati, cfg.fps)
        return {
            "file_video": file_video.name,
            "inizio": self.inizio_iso,
            "fine": datetime.now().isoformat(timespec="seconds"),
            "motivo_fine": self.motivo_fine,
            "interrotto_prima_della_fine": self.motivo_fine != MOTIVO_COMPLETATO,
            "larghezza": cfg.larghezza,
            "altezza": cfg.altezza,
            "fps_dichiarati": cfg.fps,
            "fps_misurati": None if fps_misurati is None else round(fps_misurati, 2),
            "ritmo_ok": ritmo_ok,
            "giudizio_ritmo": giudizio,
            "n_frame": self.n_frame,
            "durata_s": round(self.durata_s, 2),
            "immagini_preparazione_scartate": self.preparazione,
            "webcam": webcam,
            "scrittore": scrittore,
            "programma": {"esercizi": list(cfg.esercizi), "secondi_esercizio": cfg.secondi_esercizio,
                          "secondi_vuoto": cfg.secondi_vuoto, "secondi_preparazione": cfg.secondi_preparazione},
            "nomi_esercizi": list(NOMI_ESERCIZI),
            "nota": (f"esercizio {SENZA_MANO} = senza mano; frame contati da 0, frame_fine escluso; durata_s e "
                     "fps_misurati vanno dalla prima all'ultima immagine salvata; un tratto fermato a metà "
                     "finisce un'immagine (1/fps) dopo la sua ultima"),
            "tratti": self.etichette,
        }


def _nome_libero(cartella: Path, nome: str, marca: str) -> Path:
    """Il file video "<nome>_<marca>.avi", con un numero in coda se esiste già."""
    candidato = cartella / f"{nome}_{marca}.avi"
    numero = 2
    while candidato.exists() or candidato.with_suffix(".json").exists():
        candidato = cartella / f"{nome}_{marca}_{numero}.avi"
        numero += 1
    return candidato


def _apri_scrittore(file_video: Path, cfg: ConfigRegistrazione) -> cv2.VideoWriter:
    """Apre il file MJPG: con il codificatore interno di OpenCV a qualità fissa, se c'è.

    Raises:
        RuntimeError: se il file non si può scrivere.
    """
    fourcc = cv2.VideoWriter.fourcc(*"MJPG")
    dimensioni = (cfg.larghezza, cfg.altezza)
    backend = getattr(cv2, "CAP_OPENCV_MJPEG", None)
    scrittore = None
    if backend is not None:
        scrittore = cv2.VideoWriter(str(file_video), backend, fourcc, cfg.fps, dimensioni)
        if scrittore.isOpened():
            scrittore.set(cv2.VIDEOWRITER_PROP_QUALITY, QUALITA_MJPG)
    if scrittore is None or not scrittore.isOpened():
        scrittore = cv2.VideoWriter(str(file_video), fourcc, cfg.fps, dimensioni)
        logger.warning("Codificatore MJPG interno non disponibile per %s: uso quello di sistema", file_video)
    if not scrittore.isOpened():
        raise RuntimeError(f"Impossibile scrivere il video {file_video}")
    return scrittore


def registra(cfg: ConfigRegistrazione, *, adesso: Callable[[], float] = time.perf_counter,
             fermo: threading.Event | None = None) -> dict[str, Any]:
    """Registra il video seguendo il programma e scrive il .json dei tratti.

    Args:
        cfg: parametri della registrazione.
        adesso: orologio in secondi (nei test se ne usa uno finto).
        fermo: bandierina che ferma la registrazione a fine giro (Ctrl+C la alza).

    Returns:
        Il contenuto del .json (vedi _Presa.info).

    Raises:
        RuntimeError: se la webcam non si apre, non dà nemmeno un'immagine o il file non si scrive.
        OSError: se la cartella non si può creare.
    """
    tratti = programma(cfg.esercizi, cfg.secondi_esercizio, cfg.secondi_vuoto)
    fermo = fermo if fermo is not None else threading.Event()
    cfg.cartella.mkdir(parents=True, exist_ok=True)      # prima della webcam: se fallisce non c'è nulla da rilasciare
    file_video = _nome_libero(cfg.cartella, cfg.nome, datetime.now().strftime("%Y%m%d_%H%M%S"))
    presa = _Presa(cfg, tratti, adesso, fermo)
    with _ctrl_c_alza_bandierina(fermo):
        with ExitStack() as pila:                         # rilascia tutto anche se qualcosa fallisce a metà
            cattura, descrizione = apri_cattura_webcam(cfg.camera, cfg.backend, cfg.larghezza, cfg.altezza, cfg.fps)
            pila.callback(cattura.release)
            sorgente = SorgenteWebcam(cattura, cfg.larghezza, cfg.altezza, cfg.fps, descrizione, adesso)
            scrittore = _apri_scrittore(file_video, cfg)
            pila.callback(scrittore.release)
            nome_scrittore = scrittore.getBackendName()
            if cfg.anteprima:
                pila.callback(cv2.destroyAllWindows)
                _timer_preciso(pila)
            logger.info("Webcam: %s", descrizione)
            logger.info("Video: %s (codificatore %s). Programma: %s", file_video, nome_scrittore,
                        " | ".join(f"{t.nome} {t.secondi:g} s" for t in tratti))
            presa.esegui(sorgente, scrittore)
            webcam = sorgente.info()
        if presa.n_frame == 0:
            file_video.unlink(missing_ok=True)
            raise RuntimeError(f"Nessuna immagine registrata ({presa.motivo_fine}): nessun file salvato")
        info = presa.info(file_video, webcam, nome_scrittore)
        file_video.with_suffix(".json").write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8")
    return info


def main() -> None:
    """Punto di ingresso da riga di comando (codici di uscita nella docstring del modulo)."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    parser = costruisci_parser()
    args = parser.parse_args()
    try:
        cfg = config_da_argomenti(args)
    except ValueError as errore:
        parser.error(str(errore))
    try:
        info = registra(cfg)
    except (RuntimeError, OSError, cv2.error) as errore:
        logger.error("%s", errore)
        sys.exit(1)
    except KeyboardInterrupt:                   # Ctrl+C arrivato quando il .json era già scritto
        logger.info("Fermato dall'utente (Ctrl+C)")
        return
    file_video = cfg.cartella / info["file_video"]
    logger.info("Video: %s  (%d immagini, %.1f s, %s immagini/s)", file_video, info["n_frame"],
                info["durata_s"], info["fps_misurati"])
    if info["interrotto_prima_della_fine"]:
        logger.warning("Fermato prima della fine (%s): il video copre solo i tratti elencati nel .json",
                       info["motivo_fine"])
    (logger.info if info["ritmo_ok"] else logger.warning)("%s", info["giudizio_ritmo"])
    logger.info("Etichette dei tratti: %s", file_video.with_suffix(".json"))
    ritmo_misurato_e_cattivo = info["fps_misurati"] is not None and not info["ritmo_ok"]
    if info["motivo_fine"] in MOTIVI_COLPA_WEBCAM or ritmo_misurato_e_cattivo:
        sys.exit(2)


if __name__ == "__main__":
    main()
