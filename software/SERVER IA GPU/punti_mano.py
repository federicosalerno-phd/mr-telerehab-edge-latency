"""
PUNTI_MANO.PY - Blocco "Joint Pose Estimation": trovare i 21 punti della mano
=============================================================================
Usa MediaPipe HandLandmarker con lo stesso file .task e le stesse soglie usate
per creare il dataset di addestramento della LSTM (Codice_rete.py), una mano sola.

Due modalità (config.py, opzione --modalita-mano):
- "immagine" (predefinita, come nell'addestramento): ogni immagine è a sé.
  MediaPipe cerca il palmo in tutta l'immagine e poi i 21 punti: circa 21 ms
  su CPU, di cui circa 12 per la ricerca del palmo.
- "video": MediaPipe segue la mano da un'immagine alla successiva e cerca il
  palmo da capo solo quando la perde. Stessi 21 punti, stesso formato. Vuole
  un istante (in ms) sempre crescente per ogni immagine: qui si usa l'orologio
  del PC, forzato a crescere di almeno 1 ms a ogni chiamata.
  È la leva per scendere sotto i 15 ms; la differenza sui punti e sui gesti
  della LSTM si verifica con prova_offline_mano.py.

Per ogni immagine restituisce:
- normalizzati: 63 numeri (x, y, z dei 21 punti, in proporzione all'immagine).
  Sono quelli che la LSTM ha visto in addestramento: NON vanno modificati.
- mondo: i 21 punti in METRI, centrati sulla mano (servono per la mano 3D).
- lato: "Left"/"Right" secondo MediaPipe. Attenzione: MediaPipe presuppone
  un'immagine a specchio come un selfie, quindi il lato può risultare invertito.

Se nell'immagine non c'è una mano, i 63 numeri sono tutti zero (come nel
server originale) e "mondo" è None.
"""

from __future__ import annotations

import sys
import time
import types
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import cv2

# MediaPipe importa sempre sounddevice (audio), che su Linux senza la libreria PortAudio (libportaudio2) si ferma con
# OSError e blocca tutto il server. Il server usa solo la mano, mai l'audio: in quel caso si mette al suo posto un
# modulo vuoto. Su Windows sounddevice si carica (PortAudio è dentro il pacchetto) e qui non cambia niente.
try:
    import sounddevice  # noqa: F401
except (OSError, ImportError):
    sys.modules["sounddevice"] = types.ModuleType("sounddevice")

import mediapipe as mp  # noqa: E402
import numpy as np
from mediapipe.tasks import python as mp_tasks
from mediapipe.tasks.python import vision

from config import MODALITA_MANO

NUM_PUNTI = 21
DIM_NORMALIZZATI = NUM_PUNTI * 3


def _orologio_ms() -> int:
    """Millisecondi dell'orologio monotono del PC (l'origine non conta, conta che cresca)."""
    return time.perf_counter_ns() // 1_000_000


@dataclass(frozen=True)
class PuntiMano:
    """Risultato di MediaPipe su un'immagine.

    Attributes:
        presente: vero se è stata trovata una mano.
        normalizzati: (63,) coordinate in proporzione all'immagine, per la LSTM.
        mondo: (21, 3) coordinate in metri negli assi della camera, o None.
        lato: "Left"/"Right" secondo MediaPipe, o None.
        punteggio_lato: quanto MediaPipe è sicuro del lato (0-1).
    """

    presente: bool
    normalizzati: np.ndarray
    mondo: np.ndarray | None
    lato: str | None
    punteggio_lato: float


class RilevatoreMano:
    """Involucro di MediaPipe HandLandmarker (una mano; modalità "immagine" o "video")."""

    def __init__(self, percorso_modello: Path, modalita: str = "immagine",
                 orologio_ms: Callable[[], int] = _orologio_ms) -> None:
        """Carica il modello MediaPipe.

        Args:
            percorso_modello: file hand_landmarker.task.
            modalita: "immagine" o "video" (vedi sopra).
            orologio_ms: istanti in ms per la modalità video (nei test se ne usa uno finto).

        Raises:
            FileNotFoundError: se il file non esiste.
            ValueError: se la modalità non è tra quelle previste.
        """
        if modalita not in MODALITA_MANO:
            raise ValueError(f"modalita deve essere una tra {MODALITA_MANO}, non '{modalita}'")
        if not percorso_modello.exists():
            raise FileNotFoundError(f"Modello MediaPipe non trovato: {percorso_modello}")
        self.modalita = modalita
        self._video = modalita == "video"
        self._orologio_ms = orologio_ms
        self._ultimo_ms = -1
        opzioni = vision.HandLandmarkerOptions(
            base_options=mp_tasks.BaseOptions(model_asset_path=str(percorso_modello)),
            running_mode=vision.RunningMode.VIDEO if self._video else vision.RunningMode.IMAGE,
            num_hands=1,
            min_hand_detection_confidence=0.5,
            min_hand_presence_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        self._rilevatore = vision.HandLandmarker.create_from_options(opzioni)

    def rileva(self, immagine_bgr: np.ndarray) -> PuntiMano:
        """Trova la mano in un'immagine OpenCV (BGR).

        Args:
            immagine_bgr: immagine decodificata con OpenCV.

        Returns:
            I punti della mano (o "mano assente").
        """
        rgb = cv2.cvtColor(immagine_bgr, cv2.COLOR_BGR2RGB)
        immagine = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        if self._video:
            # MediaPipe rifiuta un istante uguale o precedente al precedente: si forza la crescita
            self._ultimo_ms = max(self._orologio_ms(), self._ultimo_ms + 1)
            risultato = self._rilevatore.detect_for_video(immagine, self._ultimo_ms)
        else:
            risultato = self._rilevatore.detect(immagine)
        if not risultato.hand_landmarks:
            return PuntiMano(False, np.zeros(DIM_NORMALIZZATI, dtype=np.float32), None, None, 0.0)

        normalizzati = np.array(
            [[p.x, p.y, p.z] for p in risultato.hand_landmarks[0]], dtype=np.float32
        ).reshape(-1)
        mondo = np.array([[p.x, p.y, p.z] for p in risultato.hand_world_landmarks[0]], dtype=np.float64)
        lato, punteggio = None, 0.0
        if risultato.handedness and risultato.handedness[0]:
            categoria = risultato.handedness[0][0]
            lato, punteggio = categoria.category_name, float(categoria.score)
        return PuntiMano(True, normalizzati, mondo, lato, punteggio)

    def azzera(self) -> None:
        """Modalità video: dimentica la mano seguita finora (da chiamare tra una sessione e l'altra).

        MediaPipe ricorda dove stava la mano nell'ultima immagine e la cerca lì anche
        dopo una pausa lunga: con un paziente nuovo la prima immagine uscirebbe sbagliata
        o vuota. Un'immagine nera gliela fa perdere, così si riparte come con un
        rilevatore appena creato. Costa circa 10 ms: il server lo fa a fine sessione, così
        nessuna immagine lo aspetta. In modalità immagine non c'è nulla da dimenticare.
        """
        if self._video:
            self.rileva(np.zeros((480, 640, 3), dtype=np.uint8))

    def chiudi(self) -> None:
        """Libera le risorse di MediaPipe."""
        self._rilevatore.close()
