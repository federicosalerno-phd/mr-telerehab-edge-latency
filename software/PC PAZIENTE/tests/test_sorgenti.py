"""Controlli di sorgenti.py: formato delle immagini, ritmo, webcam veloci, video, produttore e coda."""

from __future__ import annotations

import threading
import time
import unittest

import cv2
import numpy as np

from orologio import OrologioPreciso
from sorgenti import (
    CodaFoto, FotoPronta, Produttore, Ritmo, SorgenteSintetica, SorgenteVideo, SorgenteWebcam,
    adatta_formato,
)


class FintaWebcam:
    """Una webcam finta: 'immagini' fotogrammi a 'fps' al secondo, con un orologio finto.

    Ha solo read(), come si usa davvero: con DirectShow grab() tornerebbe subito
    senza aspettare (se la sorgente lo chiamasse, il test fallirebbe).
    """

    def __init__(self, fps: float, immagini: int) -> None:
        self.adesso = 0.0
        self._passo = 1.0 / fps
        self._rimaste = immagini

    def read(self) -> tuple[bool, np.ndarray | None]:
        if self._rimaste == 0:
            return False, None              # la webcam "si scollega"
        self._rimaste -= 1
        self.adesso += self._passo
        return True, np.zeros((480, 640, 3), dtype=np.uint8)

    def set(self, proprieta: int, valore: float) -> bool:
        return True

    def get(self, proprieta: int) -> float:
        return 0.0

    def release(self) -> None:
        pass


class FintoVideo:
    """Un video finto di 'immagini' fotogrammi: il valore dei pixel è il numero del fotogramma."""

    def __init__(self, immagini: int, fps: float) -> None:
        self._immagini, self._fps, self._posizione = immagini, fps, 0

    def read(self) -> tuple[bool, np.ndarray | None]:
        if self._posizione >= self._immagini:
            return False, None
        immagine = np.full((48, 64, 3), self._posizione, dtype=np.uint8)
        self._posizione += 1
        return True, immagine

    def set(self, proprieta: int, valore: float) -> bool:
        if proprieta == cv2.CAP_PROP_POS_FRAMES:
            self._posizione = int(valore)
        return True

    def get(self, proprieta: int) -> float:
        return self._fps if proprieta == cv2.CAP_PROP_FPS else 0.0

    def release(self) -> None:
        pass


class TestAdattaFormato(unittest.TestCase):
    def test_da_16_9_a_4_3_si_tagliano_i_lati(self) -> None:
        immagine = np.zeros((720, 1280, 3), dtype=np.uint8)
        immagine[:, :160] = 255             # 1280 - 960 = 320: 160 pixel per lato da tagliare
        immagine[:, -160:] = 255
        risultato = adatta_formato(immagine, 640, 480)
        self.assertEqual(risultato.shape, (480, 640, 3))
        self.assertEqual(int(risultato.max()), 0)

    def test_da_4_3_a_16_9_si_tagliano_sopra_e_sotto(self) -> None:
        immagine = np.zeros((480, 640, 3), dtype=np.uint8)
        immagine[:60] = 255                 # 480 - 360 = 120: 60 righe sopra e 60 sotto
        immagine[-60:] = 255
        risultato = adatta_formato(immagine, 640, 360)
        self.assertEqual(risultato.shape, (360, 640, 3))
        self.assertEqual(int(risultato.max()), 0)

    def test_stessa_dimensione_non_cambia_nulla(self) -> None:
        immagine = np.zeros((480, 640, 3), dtype=np.uint8)
        self.assertIs(adatta_formato(immagine, 640, 480), immagine)


class TestRitmo(unittest.TestCase):
    def test_ritmo_regolare(self) -> None:
        ritmo = Ritmo(200.0)                # un'immagine ogni 5 ms
        inizio = time.perf_counter()
        for _ in range(21):
            ritmo.aspetta()
        durata = time.perf_counter() - inizio
        self.assertGreater(durata, 0.095)
        self.assertLess(durata, 0.25)

    def test_dopo_un_ritardo_niente_raffica(self) -> None:
        ritmo = Ritmo(100.0)                # un'immagine ogni 10 ms
        ritmo.aspetta()
        time.sleep(0.05)                    # 5 intervalli persi
        ritmo.aspetta()                     # subito: era in ritardo
        inizio = time.perf_counter()
        ritmo.aspetta()                     # la successiva aspetta di nuovo
        self.assertGreater(time.perf_counter() - inizio, 0.002)


class TestWebcam(unittest.TestCase):
    def _conta(self, fps_webcam: float, immagini: int, fps: float = 30.0) -> tuple[int, int]:
        finta = FintaWebcam(fps_webcam, immagini)
        sorgente = SorgenteWebcam(finta, 640, 480, fps, {}, adesso=lambda: finta.adesso)
        prese = 0
        with self.assertRaises(RuntimeError):           # alla fine la webcam "si scollega"
            while True:
                sorgente.prossima()
                prese += 1
        return prese, sorgente.saltate

    def test_webcam_a_60_ne_passa_una_su_due(self) -> None:
        self.assertEqual(self._conta(60.0, 120), (60, 60))

    def test_webcam_a_30_le_passa_tutte(self) -> None:
        self.assertEqual(self._conta(30.0, 90), (90, 0))

    def test_webcam_a_40_resta_sotto_30(self) -> None:
        prese, saltate = self._conta(40.0, 400)                  # 10 secondi
        self.assertLessEqual(prese, 302)                          # 30/s più la scorta iniziale di 2
        self.assertGreaterEqual(prese, 298)
        self.assertEqual(prese + saltate, 400)

    def test_tetto_sotto_il_ritmo_della_webcam(self) -> None:
        prese, _ = self._conta(30.0, 300, fps=25.0)             # 10 secondi a 25 al massimo
        self.assertLessEqual(prese, 252)
        self.assertGreaterEqual(prese, 248)

    def test_info_conta_le_saltate(self) -> None:
        finta = FintaWebcam(60.0, 4)
        sorgente = SorgenteWebcam(finta, 640, 480, 30.0, {"tipo": "webcam"}, adesso=lambda: finta.adesso)
        sorgente.prossima()
        sorgente.prossima()
        self.assertEqual(sorgente.info(), {"tipo": "webcam", "saltate_perche_troppo_veloce": 1})


class TestVideo(unittest.TestCase):
    def _sequenza(self, immagini: int, fps_video: float, fps: float, quante: int) -> list[int]:
        sorgente = SorgenteVideo(FintoVideo(immagini, fps_video), "finto.mp4", 64, 48, fps)
        return [int(sorgente.prossima()[0, 0, 0]) for _ in range(quante)]

    def test_video_piu_veloce_salta_e_ricomincia(self) -> None:
        # come un video a 60 fps mandato a 30: uno su due, poi si ricomincia dall'inizio
        self.assertEqual(self._sequenza(6, 2000.0, 1000.0, 6), [0, 2, 4, 0, 2, 4])

    def test_video_piu_lento_ripete(self) -> None:
        # come un video a 24 fps mandato a 30: ogni tanto un'immagine si ripete
        self.assertEqual(self._sequenza(10, 800.0, 1000.0, 8), [0, 0, 1, 2, 3, 4, 4, 5])

    def test_video_illeggibile(self) -> None:
        sorgente = SorgenteVideo(FintoVideo(0, 30.0), "vuoto.mp4", 64, 48, 1000.0)
        with self.assertRaises(RuntimeError):
            sorgente.prossima()


class TestProduttore(unittest.TestCase):
    def test_foto_in_ordine_e_jpeg_valido(self) -> None:
        foto: list[FotoPronta] = []
        finito = threading.Event()
        errori: list[BaseException | None] = []

        def alla_fine(errore: BaseException | None) -> None:
            errori.append(errore)
            finito.set()

        produttore = Produttore(SorgenteSintetica(320, 240, 200.0), OrologioPreciso(), 70, foto.append, alla_fine)
        produttore.start()
        time.sleep(0.15)
        produttore.ferma()
        self.assertTrue(finito.wait(2.0))
        self.assertEqual(errori, [None])
        self.assertGreater(len(foto), 5)
        self.assertEqual([f.frame_id for f in foto], list(range(len(foto))))
        for f in foto:
            self.assertTrue(f.jpeg.startswith(b"\xff\xd8"))
            self.assertGreaterEqual(f.t_pronta_ns, f.t_cattura_ns)

    def test_errore_della_sorgente_viene_riportato(self) -> None:
        errori: list[BaseException | None] = []
        finito = threading.Event()

        def alla_fine(errore: BaseException | None) -> None:
            errori.append(errore)
            finito.set()

        webcam = FintaWebcam(30.0, 0)                    # nessuna immagine: "scollegata"
        sorgente = SorgenteWebcam(webcam, 640, 480, 30.0, {})
        Produttore(sorgente, OrologioPreciso(), 70, lambda _foto: None, alla_fine).start()
        self.assertTrue(finito.wait(2.0))
        self.assertIsInstance(errori[0], RuntimeError)


class TestCodaFoto(unittest.IsolatedAsyncioTestCase):
    async def test_coda_piena_butta_la_piu_vecchia(self) -> None:
        coda = CodaFoto(massimo=2)
        for numero in range(5):
            coda.metti(FotoPronta(numero, 0, 0, b"x"))
        self.assertEqual(coda.scartate, 3)
        self.assertEqual((await coda.prendi()).frame_id, 3)
        self.assertEqual((await coda.prendi()).frame_id, 4)


if __name__ == "__main__":
    unittest.main()
