"""
GENERA_VIDEO_MANO.PY - Un video con la mano disegnata che si muove, per le prove del server senza webcam
=======================================================================================================
La mano dei test (tests/mano_disegnata.py) va avanti e indietro, ruota e cambia grandezza. MediaPipe
la riconosce, quindi il server lavora come con una mano vera (palmo trovato, 21 punti, ossa, LSTM).
Non è un gesto vero: i GIUDIZI non hanno significato, contano solo i tempi.
Quando c'è un video vero (registra_video_mano.py sullo ZBOOK), meglio usare quello.

Uso:  .venv_gpu\\Scripts\\python.exe genera_video_mano.py [--uscita video\\mano_disegnata.avi] [--secondi 10]
"""

from __future__ import annotations

import argparse
import logging
import math
import sys
from pathlib import Path

import cv2

CARTELLA_BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(CARTELLA_BASE / "tests"))
from mano_disegnata import disegna_mano  # noqa: E402

logger = logging.getLogger("genera_video_mano")
FPS = 30


def genera(uscita: Path, secondi: float) -> int:
    """Scrive il video (MJPG, 640x480, 30 fps) e restituisce il numero di immagini.

    Raises:
        RuntimeError: se OpenCV non riesce a scrivere il file.
    """
    uscita.parent.mkdir(parents=True, exist_ok=True)
    scrittore = cv2.VideoWriter(str(uscita), cv2.VideoWriter_fourcc(*"MJPG"), FPS, (640, 480))
    if not scrittore.isOpened():
        raise RuntimeError(f"Impossibile scrivere {uscita}")
    n = int(secondi * FPS)
    try:
        for k in range(n):
            fase = 2 * math.pi * k / n           # un giro completo: il video si ripete senza salti
            immagine = disegna_mano(cx=int(310 + 50 * math.sin(fase)), cy=int(280 + 15 * math.sin(2 * fase)),
                                    scala=0.92 + 0.07 * math.cos(fase), angolo=0.25 * math.sin(fase), seme=k)
            scrittore.write(immagine)
    finally:
        scrittore.release()
    return n


def main() -> None:
    """Punto di ingresso da riga di comando."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    parser = argparse.ArgumentParser(description="Video con la mano disegnata in movimento")
    parser.add_argument("--uscita", type=Path, default=CARTELLA_BASE / "video" / "mano_disegnata.avi")
    parser.add_argument("--secondi", type=float, default=10.0)
    args = parser.parse_args()
    if not 1 <= args.secondi <= 600:
        parser.error("--secondi tra 1 e 600")
    n = genera(args.uscita, args.secondi)
    logger.info("Video scritto: %s (%d immagini, %d fps)", args.uscita, n, FPS)


if __name__ == "__main__":
    main()
