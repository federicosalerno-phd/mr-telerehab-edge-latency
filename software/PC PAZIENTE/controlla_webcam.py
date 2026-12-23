"""
CONTROLLA_WEBCAM.PY - Prima di tutto: la webcam dà davvero 30 immagini al secondo?
==================================================================================
Da usare sul PC paziente prima delle prove:

    python controlla_webcam.py --elenca          quali webcam ci sono (0, 1, 2…)
    python controlla_webcam.py --camera 1        mostra l'immagine e misura il ritmo vero

La finestra serve a inquadrare la mano sana; si chiude con Q o Esc, oppure da
sola dopo --secondi. Alla fine il programma dice quante immagini al secondo
sono arrivate davvero. Molte webcam, con poca luce, scendono da 30 a 15
immagini al secondo: la LSTM del server ne vuole 30.

Apre la webcam come pc_paziente.py (stessi --backend e --risoluzione), quindi
il risultato vale anche per le prove.
"""

from __future__ import annotations

import argparse
import logging
import sys
import time
from typing import Sequence

import cv2
import numpy as np

from config import BACKEND_WEBCAM, risoluzione_da_testo
from sorgenti import BACKEND_OPENCV, apri_cattura_webcam

logger = logging.getLogger("controlla_webcam")

_INDICI_DA_PROVARE = 6
_SECONDI_DI_ASSESTAMENTO = 1.0     # il primo secondo non conta: la webcam regola ancora la luce
_TOLLERANZA = 0.10                 # come il server: oltre il 10% di scarto si avvisa
_FINESTRA = "Controllo webcam - Q o Esc per chiudere"


def elenca(massimo: int = _INDICI_DA_PROVARE) -> list[tuple[int, str, str]]:
    """Prova le webcam da 0 a massimo-1 con DirectShow e Media Foundation.

    Returns:
        Righe (indice, backend, risultato) per ogni webcam che si apre.
    """
    trovate: list[tuple[int, str, str]] = []
    for backend in ("dshow", "msmf"):
        for indice in range(massimo):
            cattura = cv2.VideoCapture(indice, BACKEND_OPENCV[backend])
            try:
                if not cattura.isOpened():
                    continue
                ok, immagine = cattura.read()
                dimensioni = (f"{immagine.shape[1]}x{immagine.shape[0]}" if ok and immagine is not None
                              else "nessuna immagine")
                trovate.append((indice, backend, dimensioni))
            finally:
                cattura.release()
    return trovate


def giudica_ritmo(fps_misurati: float, fps_voluti: float) -> tuple[bool, str]:
    """Dice se il ritmo misurato va bene per la LSTM e, se no, cosa provare.

    Returns:
        (va bene?, frase da mostrare).
    """
    if fps_misurati < fps_voluti * (1 - _TOLLERANZA):
        return False, (f"TROPPO LENTA: {fps_misurati:.1f} immagini/s invece di {fps_voluti:.0f}. Prova: più luce "
                       "sulla mano; chiudere gli altri programmi che usano la webcam; l'altro --backend "
                       "(dshow / msmf); una risoluzione più bassa.")
    if fps_misurati > fps_voluti * (1 + _TOLLERANZA):
        return True, (f"OK: la webcam ne fa {fps_misurati:.1f} al secondo; pc_paziente.py ne userà al massimo "
                      f"{fps_voluti:.0f} (le altre vengono saltate).")
    return True, f"OK: {fps_misurati:.1f} immagini/s (richieste {fps_voluti:.0f})."


def statistiche_ritmo(istanti_s: Sequence[float]) -> dict[str, float] | None:
    """Immagini al secondo e intervalli tra un'immagine e l'altra (in ms)."""
    if len(istanti_s) < 3:
        return None
    intervalli_ms = np.diff(np.asarray(istanti_s)) * 1000
    durata_s = istanti_s[-1] - istanti_s[0]
    return {
        "fps": (len(istanti_s) - 1) / durata_s if durata_s > 0 else 0.0,
        "intervallo_mediana_ms": float(np.median(intervalli_ms)),
        "intervallo_p95_ms": float(np.percentile(intervalli_ms, 95)),
        "intervallo_massimo_ms": float(intervalli_ms.max()),
    }


def misura(indice: int, backend: str, larghezza: int, altezza: int, fps: float, secondi: float,
           finestra: bool) -> dict[str, float] | None:
    """Legge la webcam per 'secondi', mostra l'immagine e misura il ritmo vero."""
    cattura, descrizione = apri_cattura_webcam(indice, backend, larghezza, altezza, fps)
    logger.info("Webcam %d aperta con %s: %dx%d, formato %s, dichiara %.1f immagini/s", indice,
                descrizione["backend"], descrizione["larghezza_webcam"], descrizione["altezza_webcam"],
                descrizione["formato_webcam"], descrizione["fps_dichiarati_webcam"])
    istanti: list[float] = []
    inizio = time.perf_counter()
    try:
        while time.perf_counter() - inizio < secondi:
            ok, immagine = cattura.read()
            adesso = time.perf_counter()
            if not ok or immagine is None:
                logger.error("La webcam non manda immagini")
                break
            if adesso - inizio >= _SECONDI_DI_ASSESTAMENTO:
                istanti.append(adesso)
            if finestra and _mostra(immagine, istanti):
                break
    finally:
        cattura.release()
        if finestra:
            cv2.destroyAllWindows()
    return statistiche_ritmo(istanti)


def _mostra(immagine: np.ndarray, istanti: list[float]) -> bool:
    """Mostra l'immagine con il ritmo dell'ultimo secondo; vero se l'utente vuole chiudere."""
    recenti = [t for t in istanti if t >= istanti[-1] - 1.0] if istanti else []
    testo = f"{len(recenti) - 1} img/s" if len(recenti) > 1 else "misura in corso..."
    cv2.putText(immagine, testo, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 0), 2)
    cv2.imshow(_FINESTRA, immagine)
    return (cv2.waitKey(1) & 0xFF) in (ord("q"), 27)


def _argomenti() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Controlla la webcam: quali ci sono e quante immagini/s danno")
    parser.add_argument("--elenca", action="store_true", help="elenca le webcam disponibili ed esce")
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--backend", choices=BACKEND_WEBCAM, default="auto")
    parser.add_argument("--risoluzione", type=risoluzione_da_testo, default=(640, 480))
    parser.add_argument("--fps", type=float, default=30.0)
    parser.add_argument("--secondi", type=float, default=10.0, help="durata della misura (default: %(default)s)")
    parser.add_argument("--senza-finestra", action="store_true", help="misura senza mostrare l'immagine")
    args = parser.parse_args()
    if args.camera < 0 or not 0 < args.fps <= 120 or not 2 < args.secondi <= 600:
        parser.error("valori non validi: --camera >= 0, --fps tra 0 e 120, --secondi tra 2 e 600")
    return args


def main() -> None:
    """Punto di ingresso da riga di comando."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    cv2.utils.logging.setLogLevel(cv2.utils.logging.LOG_LEVEL_ERROR)   # niente avvisi per le webcam assenti
    args = _argomenti()
    if args.elenca:
        trovate = elenca()
        if not trovate:
            logger.warning("Nessuna webcam trovata")
        for indice, backend, immagine in trovate:
            logger.info("webcam %d  backend %-5s  %s", indice, backend, immagine)
        logger.info("Su un portatile la webcam esterna di solito è la 1 (la 0 è quella integrata); "
                    "per riconoscerla: python controlla_webcam.py --camera N")
        return
    try:
        risultato = misura(args.camera, args.backend, args.risoluzione[0], args.risoluzione[1], args.fps,
                           args.secondi, not args.senza_finestra)
    except RuntimeError as errore:
        logger.error("%s", errore)
        sys.exit(1)
    if risultato is None:
        logger.error("Troppe poche immagini per misurare il ritmo")
        sys.exit(1)
    va_bene, frase = giudica_ritmo(risultato["fps"], args.fps)
    logger.info("Intervallo tra le immagini: mediana %.1f ms, p95 %.1f ms, massimo %.1f ms",
                risultato["intervallo_mediana_ms"], risultato["intervallo_p95_ms"], risultato["intervallo_massimo_ms"])
    (logger.info if va_bene else logger.warning)("%s", frase)
    if not va_bene:
        sys.exit(2)


if __name__ == "__main__":
    main()
