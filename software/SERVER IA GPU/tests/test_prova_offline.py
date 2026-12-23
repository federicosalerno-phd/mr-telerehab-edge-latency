"""Controlli di prova_offline_mano.py: parametri, etichette, prove intere su video finti (LSTM vera esclusa)."""

from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import cv2
import numpy as np

import prova_offline_mano as pom

sys.path.append(str(Path(__file__).resolve().parent))         # mano_disegnata.py sta qui, anche senza "discover"
from mano_disegnata import disegna_mano  # noqa: E402

MODELLO = Path(__file__).resolve().parents[1] / "modelli" / "hand_landmarker.task"


def _video_finto(cartella: Path, immagini: int = 24, con_mano: bool = False) -> Path:
    """Un .avi MJPG 640x480: grigio con un quadrato che si muove, oppure la mano disegnata che si sposta."""
    video = cartella / "finto.avi"
    scrittore = cv2.VideoWriter(str(video), cv2.VideoWriter.fourcc(*"MJPG"), 30.0, (640, 480))
    for i in range(immagini):
        if con_mano:
            immagine = disegna_mano(cx=220 + 2 * (i % 20), seme=i)
        else:
            immagine = np.full((480, 640, 3), 90, dtype=np.uint8)
            cv2.rectangle(immagine, (50 + 5 * i, 200), (150 + 5 * i, 300), (200, 200, 200), -1)
        scrittore.write(immagine)
    scrittore.release()
    return video


def _argomenti_silenziosi(argv: list[str]):
    with contextlib.redirect_stderr(io.StringIO()):
        return pom._argomenti(argv)


def _json_rigoroso(cartella: Path) -> dict:
    with open(cartella / "riepilogo.json", encoding="utf-8") as f:
        return json.load(f, parse_constant=lambda c: (_ for _ in ()).throw(ValueError(f"costante non valida: {c}")))


class _LstmFinta:
    """Al posto della LSTM vera: gesto 4 sicuro se nella finestra c'è una mano, altrimenti gesto 0 incerto."""

    def __init__(self, percorso: Path) -> None:
        self.percorso = percorso

    def predici(self, batch: np.ndarray) -> np.ndarray:
        prob = np.full(7, 0.02, dtype=np.float32)
        if np.count_nonzero(batch):
            prob[4] = 0.7
        else:
            prob[0] = 0.5
        return prob


class TestArgomenti(unittest.TestCase):
    def test_parametri_sbagliati_rifiutati(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            video = _video_finto(Path(tmp), 3)
            for extra in (["--qualita", "0"], ["--riscaldamento", "-1"], ["--passo-lstm", "0"],
                          ["--nome", "con spazio"], ["--gateway-ms", "nan"], ["--rete-ms", "inf"], ["--altro-ms", "-1"],
                          ["--soglia-confidenza", "0"], ["--modalita", "video,video"], ["--modalita", "turbo"],
                          ["--etichette", str(Path(tmp) / "non_esiste.json")],
                          ["--modello-lstm", str(Path(tmp) / "non_esiste.h5")]):
                with self.subTest(extra=extra), self.assertRaises(SystemExit):
                    _argomenti_silenziosi(["--video", str(video), *extra])
            with self.assertRaises(SystemExit):
                _argomenti_silenziosi(["--video", str(Path(tmp) / "manca.avi")])

    def test_parametri_corretti(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            video = _video_finto(Path(tmp), 3)
            args = _argomenti_silenziosi(["--video", str(video), "--senza-lstm", "--modalita", "video",
                                          "--modello-lstm", str(Path(tmp) / "ignorato.h5")])   # non serve: saltata
            self.assertEqual(args.modalita, ("video",))
            self.assertEqual(args.soglia_confidenza, 0.6)


class TestEtichette(unittest.TestCase):
    def test_json_valido_e_non(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "e.json"
            file.write_text(json.dumps({"n_frame": 10, "tratti": [
                {"esercizio": -1, "frame_inizio": 0, "frame_fine": 4, "nome": "x"},
                {"esercizio": 2, "frame_inizio": 4, "frame_fine": 10}]}), encoding="utf-8")
            tratti, n = pom.carica_tratti(file)
            self.assertEqual(n, 10)
            self.assertEqual(tratti[1], {"esercizio": 2, "frame_inizio": 4, "frame_fine": 10})
            for rotto in ("[]", "{}", '{"tratti": [{"esercizio": 1}]}', "non json", '{"tratti": 5}'):
                file.write_text(rotto, encoding="utf-8")
                with self.subTest(rotto=rotto), self.assertRaises(RuntimeError):
                    pom.carica_tratti(file)


@unittest.skipUnless(MODELLO.exists(), "modello MediaPipe assente")
class TestProvaIntera(unittest.TestCase):
    def test_video_senza_mano(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            video = _video_finto(Path(tmp), 24)
            video.with_suffix(".json").write_text(json.dumps({"n_frame": 24, "tratti": [
                {"esercizio": -1, "frame_inizio": 0, "frame_fine": 8},
                {"esercizio": 0, "frame_inizio": 8, "frame_fine": 24},
            ]}), encoding="utf-8")
            args = _argomenti_silenziosi(["--video", str(video), "--senza-lstm", "--riscaldamento", "4",
                                          "--cartella-misure", str(Path(tmp) / "misure"), "--nome", "fumo"])
            with contextlib.redirect_stdout(io.StringIO()) as uscita:
                cartella = pom.esegui(args)
            self.assertTrue(cartella.name.startswith("offline_fumo_"))
            for nome in ("frame_immagine.csv", "frame_video.csv", "punti_immagine.npy", "punti_video.npy",
                         "riepilogo.md", "riepilogo.json"):
                self.assertTrue((cartella / nome).exists(), nome)
            self.assertFalse((cartella / "lstm_immagine.csv").exists())
            info = _json_rigoroso(cartella)                              # niente NaN nel JSON
            self.assertEqual(info["immagini"], 24)
            self.assertEqual((info["larghezza"], info["altezza"]), (640, 480))
            self.assertTrue(info["etichette"].endswith("finto.json"))
            self.assertEqual(info["riepiloghi"]["video"]["immagini"], 20)
            self.assertIsNone(info["riepiloghi"]["video"]["mediapipe_mano"]["mediana_ms"])
            self.assertEqual(info["riepiloghi"]["video"]["mani_trovate_percento"], 0.0)
            self.assertEqual(info["confronto_punti"]["immagini_con_mano_in_entrambe"], 0)
            self.assertIsNone(info["lstm"])
            self.assertIn("| — / — | — / — |", uscita.getvalue())
            righe = (cartella / "frame_video.csv").read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(righe), 25)
            self.assertEqual(righe[1].split(",")[:2], ["0", "-1"])

    def test_video_con_mano_disegnata(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            video = _video_finto(Path(tmp), 12, con_mano=True)
            args = _argomenti_silenziosi(["--video", str(video), "--senza-lstm", "--riscaldamento", "2",
                                          "--cartella-misure", str(Path(tmp) / "misure")])
            with contextlib.redirect_stdout(io.StringIO()):
                cartella = pom.esegui(args)
            info = _json_rigoroso(cartella)
            self.assertIsNone(info["etichette"])
            for m in ("immagine", "video"):
                self.assertGreater(info["riepiloghi"][m]["mani_trovate_percento_tutte"], 50.0)
                self.assertIn("t1_t11_mediana_ms", info["catene"][m])
            self.assertGreater(info["confronto_punti"]["immagini_con_mano_in_entrambe"], 0)
            self.assertLess(info["confronto_punti"]["distanza_media_px"], 30.0)

    def test_lstm_finta_fino_in_fondo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            video = _video_finto(Path(tmp), 70, con_mano=True)
            video.with_suffix(".json").write_text(json.dumps({"n_frame": 70, "tratti": [
                {"esercizio": 4, "frame_inizio": 0, "frame_fine": 70}]}), encoding="utf-8")
            args = _argomenti_silenziosi(["--video", str(video), "--riscaldamento", "2", "--passo-lstm", "2",
                                          "--cartella-misure", str(Path(tmp) / "misure")])
            with mock.patch.object(pom, "ModelloGesti", _LstmFinta), contextlib.redirect_stdout(io.StringIO()):
                cartella = pom.esegui(args)
            info = _json_rigoroso(cartella)
            lstm = info["lstm"]
            self.assertEqual(lstm["finestre"], 6)                           # fini 60, 62, ..., 70
            self.assertEqual(lstm["finestre_pulite_con_esercizio"], 6)
            self.assertEqual(lstm["accordo_percento_esercizi"], 100.0)
            self.assertEqual(lstm["giudizio_giusto_prima_percento"], 100.0)    # gesto 4 con confidenza 0,7
            self.assertEqual(lstm["accuratezza_per_esercizio"]["4"]["seconda_con_soglia"], 100.0)
            righe = (cartella / "lstm_video.csv").read_text(encoding="utf-8").splitlines()
            self.assertTrue(righe[0].startswith("ultimo_frame,esercizio,pulita,gesto,confidenza,p0"))
            self.assertEqual(righe[1].split(",")[:4], ["59", "4", "1", "4"])
            self.assertIn("stesso gesto nel 100.0% delle 6 finestre", (cartella / "riepilogo.md").read_text("utf-8"))

    def test_errore_negli_ingressi_non_lascia_cartelle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            video = _video_finto(Path(tmp), 5)
            misure = Path(tmp) / "misure"
            args = _argomenti_silenziosi(["--video", str(video), "--senza-lstm", "--riscaldamento", "5",
                                          "--cartella-misure", str(misure)])
            with self.assertRaises(RuntimeError):
                pom.esegui(args)
            self.assertFalse(misure.exists())


if __name__ == "__main__":
    unittest.main()
