"""Controlli di registra_video_mano.py con webcam e orologio finti: tratti, video, etichette, fermate, webcam muta."""

from __future__ import annotations

import argparse
import json
import signal
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

import cv2
import numpy as np

import config_registrazione as cr
import registra_video_mano as rvm

FPS = 32.0          # 1/32 s è esatto in binario: i conti sulle immagini tornano al pezzo
_PASSO = 1.0 / FPS
# Programma dei test: preparazione 0,25 s (9 immagini buttate: la prima fa partire il conto),
# poi 0,25 | 0,5 | 0,5 | 0,25 s = 8 | 16 | 16 | 8 immagini, 48 in tutto, tratti (-1, 0, 4, -1).
_PREPARAZIONE = 9
_TRATTI_ATTESI = [(cr.SENZA_MANO, 0, 8), (0, 8, 24), (4, 24, 40), (cr.SENZA_MANO, 40, 48)]


class FintaWebcam:
    """Webcam finta con orologio finto, a 'fps' immagini al secondo.

    Può "morire" dopo tot immagini (read() torna False), alzare la bandierina di
    fermata o mandare un vero SIGINT dopo tot letture, e fare un salto di
    orologio (PC bloccato) a una lettura data.
    """

    def __init__(self, immagini: int = 1000, larghezza: int = 640, altezza: int = 480, fps: float = FPS,
                 bande_bianche: bool = False, fermo: threading.Event | None = None,
                 ferma_dopo: int | None = None, segnale_dopo: int | None = None,
                 salto_a: int | None = None, salto_s: float = 0.0) -> None:
        self.adesso = 0.0
        self.lette = 0
        self.rilasciata = False
        self._rimaste = immagini
        self._passo = 1.0 / fps
        self._forma = (altezza, larghezza, 3)
        self._bande = bande_bianche
        self._fermo, self._ferma_dopo, self._segnale_dopo = fermo, ferma_dopo, segnale_dopo
        self._salto_a, self._salto_s = salto_a, salto_s

    def read(self) -> tuple[bool, np.ndarray | None]:
        if self._rimaste == 0:
            return False, None
        self._rimaste -= 1
        self.lette += 1
        self.adesso += self._passo
        if self.lette == self._salto_a:
            self.adesso += self._salto_s
        if self._fermo is not None and self.lette == self._ferma_dopo:
            self._fermo.set()
        if self.lette == self._segnale_dopo:
            signal.raise_signal(signal.SIGINT)
        immagine = np.full(self._forma, 90, dtype=np.uint8)
        if self._bande:                                   # bande bianche ai lati: il ritaglio deve toglierle
            immagine[:, :160] = 255
            immagine[:, -160:] = 255
        return True, immagine

    def release(self) -> None:
        self.rilasciata = True


def _config(cartella: Path, **extra: Any) -> cr.ConfigRegistrazione:
    valori: dict[str, Any] = dict(fps=FPS, esercizi=(0, 4), secondi_esercizio=0.5, secondi_vuoto=0.25,
                                  secondi_preparazione=0.25, cartella=cartella, anteprima=False)
    valori.update(extra)
    return cr.ConfigRegistrazione(**valori)


def _registra(webcam: FintaWebcam, cfg: cr.ConfigRegistrazione,
              fermo: threading.Event | None = None) -> dict[str, Any]:
    descrizione = {"tipo": "webcam", "indice": 0, "finta": True}
    with mock.patch.object(rvm, "apri_cattura_webcam", return_value=(webcam, descrizione)):
        return rvm.registra(cfg, adesso=lambda: webcam.adesso, fermo=fermo)


def _frame_nel_file(file_video: Path) -> tuple[int, int, int, float]:
    cattura = cv2.VideoCapture(str(file_video))
    try:
        return (int(cattura.get(cv2.CAP_PROP_FRAME_COUNT)), int(cattura.get(cv2.CAP_PROP_FRAME_WIDTH)),
                int(cattura.get(cv2.CAP_PROP_FRAME_HEIGHT)), cattura.get(cv2.CAP_PROP_FPS))
    finally:
        cattura.release()


def _tratti_brevi(info: dict[str, Any]) -> list[tuple[int, int, int]]:
    return [(t["esercizio"], t["frame_inizio"], t["frame_fine"]) for t in info["tratti"]]


def _info_finto(**extra: Any) -> dict[str, Any]:
    info: dict[str, Any] = {"file_video": "mano_x.avi", "n_frame": 10, "durata_s": 0.3, "fps_misurati": 30.0,
                            "interrotto_prima_della_fine": False, "motivo_fine": rvm.MOTIVO_COMPLETATO,
                            "ritmo_ok": True, "giudizio_ritmo": "OK"}
    info.update(extra)
    return info


class TestConfigurazione(unittest.TestCase):
    def test_valori_rifiutati(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cartella = Path(tmp)
            for sbagliato in (dict(camera=-1), dict(backend="x"), dict(fps=0.0), dict(fps=float("nan")),
                              dict(fps=200.0), dict(esercizi=(6,)), dict(esercizi=()), dict(secondi_esercizio=0.0),
                              dict(secondi_vuoto=-1.0), dict(secondi_preparazione=float("inf")),
                              dict(nome="mano cattiva"), dict(larghezza=4000, altezza=4000)):
                with self.subTest(sbagliato=sbagliato), self.assertRaises(ValueError):
                    _config(cartella, **sbagliato)

    def test_dalla_riga_di_comando(self) -> None:
        args = cr.costruisci_parser().parse_args(
            ["--risoluzione", "320x240", "--esercizi", "0,5", "--secondi-vuoto", "0", "--senza-anteprima",
             "--cartella", "qui", "--nome", "prova-1"])
        cfg = cr.config_da_argomenti(args)
        self.assertEqual((cfg.larghezza, cfg.altezza), (320, 240))
        self.assertEqual(cfg.esercizi, (0, 5))
        self.assertEqual(cfg.secondi_vuoto, 0.0)
        self.assertFalse(cfg.anteprima)
        self.assertEqual(cfg.cartella, Path("qui"))
        self.assertEqual(cfg.nome, "prova-1")
        self.assertEqual(cr.ConfigRegistrazione().esercizi, (0, 1, 2, 3, 4, 5))

    def test_lista_esercizi(self) -> None:
        self.assertEqual(cr._lista_esercizi("0,5"), (0, 5))
        with self.assertRaises(argparse.ArgumentTypeError):
            cr._lista_esercizi("a")


class TestProgramma(unittest.TestCase):
    def test_vuoto_esercizi_vuoto(self) -> None:
        tratti = cr.programma((0, 1), 15.0, 5.0)
        self.assertEqual([t.esercizio for t in tratti], [cr.SENZA_MANO, 0, 1, cr.SENZA_MANO])
        self.assertEqual([t.secondi for t in tratti], [5.0, 15.0, 15.0, 5.0])
        self.assertIn("SENZA MANO", tratti[0].nome)
        self.assertEqual(tratti[1].nome, cr.NOMI_ESERCIZI[0])

    def test_senza_tratti_vuoti(self) -> None:
        self.assertEqual([t.esercizio for t in cr.programma((3,), 10.0, 0.0)], [3])

    def test_guida_non_sporca_il_video(self) -> None:
        immagine = np.zeros((480, 640, 3), dtype=np.uint8)
        anteprima = rvm._disegna_guida(immagine, ("1/4  prova", " 3.0 s", "poi: fine"))
        self.assertEqual(int(immagine.max()), 0)           # l'originale resta nero
        self.assertGreater(int(anteprima.max()), 0)        # la copia ha le scritte

    def test_nome_libero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cartella = Path(tmp)
            primo = rvm._nome_libero(cartella, "mano", "20261024_120000")
            self.assertEqual(primo.name, "mano_20261024_120000.avi")
            primo.touch()
            secondo = rvm._nome_libero(cartella, "mano", "20261024_120000")
            self.assertEqual(secondo.name, "mano_20261024_120000_2.avi")
            secondo.with_suffix(".json").touch()           # basta anche il solo .json a occupare il nome
            self.assertEqual(rvm._nome_libero(cartella, "mano", "20261024_120000").name,
                             "mano_20261024_120000_3.avi")


class TestRegistrazione(unittest.TestCase):
    def test_programma_completo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            webcam = FintaWebcam()
            info = _registra(webcam, _config(Path(tmp)))
            file_video = Path(tmp) / info["file_video"]
            self.assertTrue(webcam.rilasciata)
            self.assertEqual(info["motivo_fine"], rvm.MOTIVO_COMPLETATO)
            self.assertFalse(info["interrotto_prima_della_fine"])
            self.assertEqual(info["immagini_preparazione_scartate"], _PREPARAZIONE)
            self.assertEqual(info["n_frame"], 48)
            self.assertEqual(_tratti_brevi(info), _TRATTI_ATTESI)
            self.assertEqual([t["n_frame"] for t in info["tratti"]], [8, 16, 16, 8])
            self.assertEqual([(t["inizio_s"], t["fine_s"]) for t in info["tratti"]],
                             [(0.0, 0.25), (0.25, 0.75), (0.75, 1.25), (1.25, 1.5)])
            self.assertEqual(info["tratti"][1]["nome"], cr.NOMI_ESERCIZI[0])
            self.assertEqual(info["fps_misurati"], 32.0)
            self.assertTrue(info["ritmo_ok"])
            self.assertTrue(info["inizio"])
            self.assertEqual(info["webcam"]["finta"], True)
            self.assertEqual(info["webcam"]["saltate_perche_troppo_veloce"], 0)
            self.assertTrue(info["scrittore"])
            # Il file video corrisponde al .json e il .json su disco è quello restituito
            self.assertEqual(_frame_nel_file(file_video), (48, 640, 480, FPS))
            self.assertEqual(json.loads(file_video.with_suffix(".json").read_text(encoding="utf-8")), info)

    def test_webcam_16_9_viene_ritagliata_non_schiacciata(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            webcam = FintaWebcam(larghezza=1280, altezza=720, bande_bianche=True)
            info = _registra(webcam, _config(Path(tmp), esercizi=(2,)))
            file_video = Path(tmp) / info["file_video"]
            self.assertEqual(_frame_nel_file(file_video)[1:3], (640, 480))
            cattura = cv2.VideoCapture(str(file_video))
            try:
                ok, immagine = cattura.read()
            finally:
                cattura.release()
            self.assertTrue(ok)
            self.assertLess(int(immagine.max()), 128)      # le bande bianche ai lati sono state tagliate via
            self.assertEqual(_tratti_brevi(info), [(cr.SENZA_MANO, 0, 8), (2, 8, 24), (cr.SENZA_MANO, 24, 32)])

    def test_webcam_veloce_viene_limitata(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            # La webcam finta fa 32 immagini/s; con il tetto a 16 ne resta una su due
            info = _registra(FintaWebcam(), _config(Path(tmp), fps=16.0))
            self.assertEqual(info["fps_misurati"], 16.0)
            self.assertEqual(info["n_frame"], 24)
            self.assertEqual(_frame_nel_file(Path(tmp) / info["file_video"])[0], 24)
            self.assertGreater(info["webcam"]["saltate_perche_troppo_veloce"], 0)

    def test_webcam_lenta_viene_segnalata(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            info = _registra(FintaWebcam(fps=16.0), _config(Path(tmp)))   # 16 immagini/s invece di 32
            self.assertEqual(info["fps_misurati"], 16.0)
            self.assertFalse(info["ritmo_ok"])
            self.assertIn("TROPPO LENTA", info["giudizio_ritmo"])
            self.assertEqual(info["n_frame"], 24)

    def test_ctrl_c_ferma_a_fine_giro(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fermo = threading.Event()
            webcam = FintaWebcam(fermo=fermo, ferma_dopo=_PREPARAZIONE + 11)
            info = _registra(webcam, _config(Path(tmp)), fermo=fermo)
            self.assertEqual(info["motivo_fine"], "ctrl_c")
            self.assertTrue(info["interrotto_prima_della_fine"])
            self.assertEqual(info["n_frame"], 11)
            self.assertEqual(_tratti_brevi(info), [(cr.SENZA_MANO, 0, 8), (0, 8, 11)])
            self.assertEqual(info["tratti"][-1]["fine_s"], round(11 * _PASSO, 2))    # un'immagine dopo l'ultima
            self.assertEqual(_frame_nel_file(Path(tmp) / info["file_video"])[0], 11)

    def test_ctrl_c_vero_e_gestore_rimesso(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            prima = signal.getsignal(signal.SIGINT)
            webcam = FintaWebcam(segnale_dopo=_PREPARAZIONE + 11)        # un vero SIGINT durante read()
            info = _registra(webcam, _config(Path(tmp)))
            self.assertEqual(info["motivo_fine"], "ctrl_c")
            self.assertEqual(info["n_frame"], 11)
            self.assertEqual(_frame_nel_file(Path(tmp) / info["file_video"])[0], 11)
            self.assertIs(signal.getsignal(signal.SIGINT), prima)

    def test_fermata_sul_confine_lascia_un_tratto_di_una_immagine(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fermo = threading.Event()
            webcam = FintaWebcam(fermo=fermo, ferma_dopo=_PREPARAZIONE + 9)   # la 9ª immagine apre il tratto 1
            info = _registra(webcam, _config(Path(tmp)), fermo=fermo)
            self.assertEqual(_tratti_brevi(info), [(cr.SENZA_MANO, 0, 8), (0, 8, 9)])
            ultimo = info["tratti"][-1]
            self.assertLess(ultimo["inizio_s"], ultimo["fine_s"])

    def test_pc_bloccato_salta_un_tratto_intero_e_avvisa(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            # Dopo 2 immagini registrate l'orologio salta di 0,75 s: il tratto 1 resta senza immagini
            webcam = FintaWebcam(salto_a=_PREPARAZIONE + 3, salto_s=0.75)
            with self.assertLogs(rvm.logger, level="WARNING") as registro:
                info = _registra(webcam, _config(Path(tmp)))
            self.assertEqual(info["motivo_fine"], rvm.MOTIVO_COMPLETATO)
            self.assertEqual(_tratti_brevi(info), [(cr.SENZA_MANO, 0, 2), (0, 2, 2), (4, 2, 16), (cr.SENZA_MANO, 16, 24)])
            self.assertEqual([t["n_frame"] for t in info["tratti"]], [2, 0, 14, 8])
            self.assertGreaterEqual(sum("solo" in riga for riga in registro.output), 2)

    def test_webcam_muore_a_meta(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            webcam = FintaWebcam(immagini=_PREPARAZIONE + 19)
            info = _registra(webcam, _config(Path(tmp)))
            self.assertEqual(info["motivo_fine"], "webcam_muta")
            self.assertEqual(info["n_frame"], 19)
            self.assertEqual(_tratti_brevi(info), [(cr.SENZA_MANO, 0, 8), (0, 8, 19)])
            self.assertTrue(webcam.rilasciata)
            self.assertEqual(_frame_nel_file(Path(tmp) / info["file_video"])[0], 19)
            self.assertTrue((Path(tmp) / info["file_video"]).with_suffix(".json").exists())

    def test_webcam_muta_dall_inizio_non_lascia_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            webcam = FintaWebcam(immagini=3)                           # muore durante la preparazione
            with self.assertRaises(RuntimeError):
                _registra(webcam, _config(Path(tmp)))
            self.assertTrue(webcam.rilasciata)
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_tasto_q_nell_anteprima(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            webcam = FintaWebcam()
            tasti = [-1] * 12 + [ord("q")] + [-1] * 200             # 8 anteprime di preparazione + 5 registrate
            with mock.patch.object(rvm.cv2, "imshow"), mock.patch.object(rvm.cv2, "waitKey", side_effect=tasti), \
                 mock.patch.object(rvm.cv2, "getWindowProperty", return_value=1.0), \
                 mock.patch.object(rvm.cv2, "destroyAllWindows") as chiudi:
                info = _registra(webcam, _config(Path(tmp), anteprima=True))
            self.assertEqual(info["motivo_fine"], "tasto")
            self.assertEqual(info["n_frame"], 5)
            self.assertEqual(_tratti_brevi(info), [(cr.SENZA_MANO, 0, 5)])
            chiudi.assert_called_once()

    def test_finestra_chiusa(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            visibile = [1.0] * 10 + [0.0] + [1.0] * 200                # 8 di preparazione + 3 registrate
            with mock.patch.object(rvm.cv2, "imshow"), mock.patch.object(rvm.cv2, "waitKey", return_value=-1), \
                 mock.patch.object(rvm.cv2, "getWindowProperty", side_effect=visibile), \
                 mock.patch.object(rvm.cv2, "destroyAllWindows"):
                info = _registra(FintaWebcam(), _config(Path(tmp), anteprima=True))
            self.assertEqual(info["motivo_fine"], "finestra_chiusa")
            self.assertEqual(info["n_frame"], 3)

    def test_errore_opencv_nell_anteprima_salva_comunque_il_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            errori = [None] * 11 + [cv2.error("finestra sparita")]   # 8 di preparazione + 3 registrate, poi errore
            with mock.patch.object(rvm.cv2, "imshow", side_effect=errori), \
                 mock.patch.object(rvm.cv2, "waitKey", return_value=-1), \
                 mock.patch.object(rvm.cv2, "getWindowProperty", return_value=1.0), \
                 mock.patch.object(rvm.cv2, "destroyAllWindows"):
                info = _registra(FintaWebcam(), _config(Path(tmp), anteprima=True))
            self.assertEqual(info["motivo_fine"], "errore_opencv")
            self.assertEqual(info["n_frame"], 4)
            self.assertEqual(_frame_nel_file(Path(tmp) / info["file_video"])[0], 4)

    def test_cartella_che_e_un_file_non_apre_la_webcam(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "non_una_cartella"
            file.touch()
            with mock.patch.object(rvm, "apri_cattura_webcam") as apri:
                with self.assertRaises(OSError):
                    rvm.registra(_config(file))
            apri.assert_not_called()

    def test_scrittore_che_fallisce_rilascia_la_webcam(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            webcam = FintaWebcam()
            with mock.patch.object(rvm, "_apri_scrittore", side_effect=RuntimeError("niente file")):
                with self.assertRaises(RuntimeError):
                    _registra(webcam, _config(Path(tmp)))
            self.assertTrue(webcam.rilasciata)


class TestMain(unittest.TestCase):
    def _esegui(self, esito: Any) -> int | None:
        """Lancia main() con registra() finto; restituisce il codice di uscita (None = nessuna uscita)."""
        with mock.patch.object(sys, "argv", ["registra_video_mano.py", "--senza-anteprima"]), \
             mock.patch.object(rvm.logging, "basicConfig"), \
             mock.patch.object(rvm, "registra", side_effect=esito if isinstance(esito, BaseException) else None,
                               return_value=None if isinstance(esito, BaseException) else esito):
            try:
                rvm.main()
            except SystemExit as uscita:
                return int(uscita.code)
        return None

    def test_codici_di_uscita(self) -> None:
        self.assertIsNone(self._esegui(_info_finto()))
        self.assertIsNone(self._esegui(_info_finto(interrotto_prima_della_fine=True, motivo_fine="tasto")))
        self.assertEqual(self._esegui(_info_finto(ritmo_ok=False, giudizio_ritmo="TROPPO LENTA")), 2)
        # Fermato a mano dopo una sola immagine: il ritmo non si può misurare, ma non è colpa della webcam
        self.assertIsNone(self._esegui(_info_finto(interrotto_prima_della_fine=True, motivo_fine="tasto",
                                                   n_frame=1, fps_misurati=None, ritmo_ok=False)))
        self.assertEqual(self._esegui(_info_finto(interrotto_prima_della_fine=True, motivo_fine="webcam_muta")), 2)
        self.assertEqual(self._esegui(RuntimeError("webcam chiusa")), 1)
        self.assertIsNone(self._esegui(KeyboardInterrupt()))


if __name__ == "__main__":
    unittest.main()
