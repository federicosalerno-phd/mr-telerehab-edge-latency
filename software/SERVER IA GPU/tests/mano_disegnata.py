"""Una mano disegnata che MediaPipe riconosce: serve ai test che hanno bisogno di una mano senza webcam."""

from __future__ import annotations

import math

import cv2
import numpy as np

PELLE = (120, 160, 215)
PIEGHE = (95, 130, 185)


def _capsula(immagine: np.ndarray, p0: tuple[int, int], p1: tuple[int, int], raggio: int) -> None:
    cv2.line(immagine, p0, p1, PELLE, 2 * raggio, lineType=cv2.LINE_AA)
    cv2.circle(immagine, p0, raggio, PELLE, -1, lineType=cv2.LINE_AA)
    cv2.circle(immagine, p1, raggio, PELLE, -1, lineType=cv2.LINE_AA)


def disegna_mano(larghezza: int = 640, altezza: int = 480, cx: int = 320, cy: int = 280, scala: float = 1.0,
                 angolo: float = 0.0, sfondo: tuple[int, int, int] = (200, 200, 200), seme: int = 0) -> np.ndarray:
    """Un'immagine BGR con palmo, quattro dita, pollice e avambraccio (con un po' di rumore).

    MediaPipe 0.10.33 la riconosce con lo sfondo chiaro predefinito, scala 0,8-1,0 e il
    palmo tra x = 200 e x = 420 (verificato il 24/10); su sfondi scuri spesso no.

    Args:
        cx, cy: centro del palmo in pixel; scala: 1.0 = palmo largo circa 150 px; angolo in radianti.
    """
    rng = np.random.default_rng(seme)
    immagine = np.full((altezza, larghezza, 3), sfondo, dtype=np.uint8)
    rotazione = np.array([[math.cos(angolo), -math.sin(angolo)], [math.sin(angolo), math.cos(angolo)]])

    def punto(p: np.ndarray) -> tuple[int, int]:
        q = rotazione @ (np.asarray(p, dtype=np.float64) * scala)
        return int(cx + q[0]), int(cy + q[1])

    palmo = np.array([[-70, -60], [70, -60], [80, 40], [50, 100], [-50, 100], [-80, 40]], dtype=np.float64)
    cv2.fillPoly(immagine, [np.array([punto(p) for p in palmo], dtype=np.int32)], PELLE, lineType=cv2.LINE_AA)
    for base_x, lunghezza, inclinazione in ((-55, 105, -0.12), (-18, 125, -0.03), (20, 120, 0.04), (55, 95, 0.14)):
        base = np.array([base_x, -55.0])
        punta = base + lunghezza * np.array([math.sin(inclinazione), -math.cos(inclinazione)])
        _capsula(immagine, punto(base), punto(punta), int(17 * scala))
        for frazione in (0.33, 0.66):                     # le pieghe delle falangi
            centro = base + frazione * (punta - base)
            lato = np.array([math.cos(inclinazione), math.sin(inclinazione)]) * 14
            cv2.line(immagine, punto(centro - lato), punto(centro + lato), PIEGHE, max(1, int(2 * scala)),
                     lineType=cv2.LINE_AA)
    _capsula(immagine, punto(np.array([-70, 50])), punto(np.array([-125, -10])), int(19 * scala))      # pollice
    _capsula(immagine, punto(np.array([-125, -10])), punto(np.array([-150, -60])), int(17 * scala))
    _capsula(immagine, punto(np.array([0, 110])), punto(np.array([0, 260])), int(55 * scala))          # polso
    immagine = cv2.GaussianBlur(immagine, (5, 5), 1.2)
    rumore = rng.normal(0, 4, immagine.shape)
    return np.clip(immagine.astype(np.float64) + rumore, 0, 255).astype(np.uint8)
