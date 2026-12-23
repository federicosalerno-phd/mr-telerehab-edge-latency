"""Controlli di punti_mano.py con il modello MediaPipe vero: modalità immagine e video, istanti, mano disegnata."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np

from config import MODALITA_MANO
from punti_mano import DIM_NORMALIZZATI, RilevatoreMano

sys.path.append(str(Path(__file__).resolve().parent))         # mano_disegnata.py sta qui, anche senza "discover"
from mano_disegnata import disegna_mano  # noqa: E402

MODELLO = Path(__file__).resolve().parents[1] / "modelli" / "hand_landmarker.task"
VUOTA = np.zeros((480, 640, 3), dtype=np.uint8)


class _RilevatoreSpia:
    """Si mette davanti a MediaPipe e annota le chiamate che riceve."""

    def __init__(self, vero: object) -> None:
        self._vero = vero
        self.istanti: list[int] = []
        self.chiamate_immagine = 0

    def detect(self, immagine: object) -> object:
        self.chiamate_immagine += 1
        return self._vero.detect(immagine)                             # type: ignore[attr-defined]

    def detect_for_video(self, immagine: object, istante_ms: int) -> object:
        self.istanti.append(istante_ms)
        return self._vero.detect_for_video(immagine, istante_ms)      # type: ignore[attr-defined]

    def close(self) -> None:
        self._vero.close()                                             # type: ignore[attr-defined]


def _con_spia(rilevatore: RilevatoreMano) -> _RilevatoreSpia:
    spia = _RilevatoreSpia(rilevatore._rilevatore)
    rilevatore._rilevatore = spia                                      # type: ignore[assignment]
    return spia


@unittest.skipUnless(MODELLO.exists(), "modello MediaPipe assente")
class TestRilevatoreMano(unittest.TestCase):
    def test_modalita_sconosciuta_rifiutata(self) -> None:
        with self.assertRaises(ValueError):
            RilevatoreMano(MODELLO, "turbo")

    def test_modello_mancante(self) -> None:
        with self.assertRaises(FileNotFoundError):
            RilevatoreMano(MODELLO.with_name("non_esiste.task"))

    def test_immagine_vuota_in_entrambe_le_modalita(self) -> None:
        for modalita in MODALITA_MANO:
            with self.subTest(modalita=modalita):
                rilevatore = RilevatoreMano(MODELLO, modalita)
                try:
                    self.assertEqual(rilevatore.modalita, modalita)
                    for _ in range(3):
                        punti = rilevatore.rileva(VUOTA)
                        self.assertFalse(punti.presente)
                        self.assertEqual(punti.normalizzati.shape, (DIM_NORMALIZZATI,))
                        self.assertEqual(punti.normalizzati.dtype, np.float32)
                        self.assertEqual(int(np.count_nonzero(punti.normalizzati)), 0)
                        self.assertIsNone(punti.mondo)
                        self.assertIsNone(punti.lato)
                finally:
                    rilevatore.chiudi()

    def test_video_istanti_forzati_a_crescere(self) -> None:
        # Senza la guardia MediaPipe rifiuterebbe un istante uguale o precedente
        orologio = iter([5000, 5000, 5000, 100, 100, 7000])
        rilevatore = RilevatoreMano(MODELLO, "video", orologio_ms=lambda: next(orologio))
        spia = _con_spia(rilevatore)
        try:
            for _ in range(6):
                self.assertFalse(rilevatore.rileva(VUOTA).presente)
        finally:
            rilevatore.chiudi()
        self.assertEqual(spia.istanti, [5000, 5001, 5002, 5003, 5004, 7000])

    def test_azzera_in_modalita_immagine_non_chiama_mediapipe(self) -> None:
        rilevatore = RilevatoreMano(MODELLO, "immagine")
        spia = _con_spia(rilevatore)
        try:
            rilevatore.azzera()
            self.assertEqual((spia.chiamate_immagine, spia.istanti), (0, []))
            self.assertTrue(rilevatore.rileva(disegna_mano()).presente)
            self.assertEqual(spia.chiamate_immagine, 1)
        finally:
            rilevatore.chiudi()

    def test_azzera_in_modalita_video_passa_una_immagine(self) -> None:
        rilevatore = RilevatoreMano(MODELLO, "video", orologio_ms=lambda: 1000)
        spia = _con_spia(rilevatore)
        try:
            rilevatore.azzera()
            self.assertEqual((spia.chiamate_immagine, len(spia.istanti)), (0, 1))
        finally:
            rilevatore.chiudi()


@unittest.skipUnless(MODELLO.exists(), "modello MediaPipe assente")
class TestManoDisegnata(unittest.TestCase):
    """Con una mano disegnata: stesso formato nelle due modalità, inseguimento, azzeramento tra sessioni."""

    def test_immagine_e_video_trovano_la_mano_con_punti_vicini(self) -> None:
        mano = disegna_mano()
        immagine, video = RilevatoreMano(MODELLO, "immagine"), RilevatoreMano(MODELLO, "video")
        try:
            punti_immagine = immagine.rileva(mano)
            self.assertTrue(punti_immagine.presente)
            assert punti_immagine.mondo is not None
            self.assertEqual(punti_immagine.mondo.shape, (21, 3))
            primo = video.rileva(mano)                                  # prima immagine: palmo cercato da capo
            np.testing.assert_allclose(primo.normalizzati, punti_immagine.normalizzati, atol=1e-6)
            for _ in range(5):                                          # poi la mano è inseguita
                punti_video = video.rileva(mano)
            self.assertTrue(punti_video.presente)
            self.assertEqual(punti_video.normalizzati.dtype, np.float32)
            differenza = np.abs(punti_video.normalizzati - punti_immagine.normalizzati).reshape(21, 3)
            self.assertLess(float(differenza[:, :2].max()), 0.06)       # nel piano: misurato ≤ 0,03 il 24/10
            self.assertLess(float(differenza[:, 2].max()), 0.3)         # la profondità z è stimata, più ballerina
        finally:
            immagine.chiudi()
            video.chiudi()

    def test_azzera_dimentica_la_mano_della_sessione_precedente(self) -> None:
        prima_sessione, seconda_sessione = disegna_mano(cx=320), disegna_mano(cx=200, seme=1)
        nuovo = RilevatoreMano(MODELLO, "video")
        riusato = RilevatoreMano(MODELLO, "video")
        try:
            atteso = nuovo.rileva(seconda_sessione)                    # un rilevatore appena creato
            for _ in range(5):
                riusato.rileva(prima_sessione)                         # sessione precedente, mano altrove
            riusato.azzera()
            ottenuto = riusato.rileva(seconda_sessione)
            self.assertTrue(atteso.presente)
            self.assertTrue(ottenuto.presente)
            np.testing.assert_allclose(ottenuto.normalizzati, atteso.normalizzati, atol=1e-6)
        finally:
            nuovo.chiudi()
            riusato.chiudi()


if __name__ == "__main__":
    unittest.main()
