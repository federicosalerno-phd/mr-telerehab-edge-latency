"""Controlli di config.py: i parametri sbagliati vengono rifiutati subito."""

from __future__ import annotations

import contextlib
import io
import unittest

from config import ConfigServer, da_riga_di_comando, nome_valido


class TestConfig(unittest.TestCase):
    def test_valori_predefiniti_validi(self) -> None:
        self.assertEqual(ConfigServer().porta, 8765)

    def test_durata_non_finita_rifiutata(self) -> None:
        for durata in (float("nan"), float("inf"), -1.0):
            with self.subTest(durata=durata), self.assertRaises(ValueError):
                ConfigServer(durata_esercizio_s=durata)

    def test_nomi_di_prova(self) -> None:
        self.assertTrue(nome_valido("lab_30fps-1"))
        for nome in ("", "a" * 65, "../fuori", "città", "con spazio"):
            with self.subTest(nome=nome):
                self.assertFalse(nome_valido(nome))

    def test_riga_di_comando_sbagliata_esce_con_errore(self) -> None:
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            da_riga_di_comando(["--durata-esercizio", "nan"])

    def test_riga_di_comando_corretta(self) -> None:
        cfg = da_riga_di_comando(["--esercizi", "0,4", "--nome-prova", "prova_lab"])
        self.assertEqual(cfg.esercizi, (0, 4))
        self.assertEqual(cfg.nome_prova, "prova_lab")

    def test_orologio_e_passi_predefiniti(self) -> None:
        cfg = ConfigServer()
        self.assertEqual(cfg.porta_orologio, 8766)
        self.assertEqual((cfg.passo_finestra, cfg.passo_lstm), (1, 1))          # come prima del 03/11

    def test_orologio_e_passi_da_riga_di_comando(self) -> None:
        cfg = da_riga_di_comando(["--porta-orologio", "0", "--passo-finestra", "2", "--passo-lstm", "3"])
        self.assertEqual((cfg.porta_orologio, cfg.passo_finestra, cfg.passo_lstm), (0, 2, 3))

    def test_orologio_e_passi_sbagliati(self) -> None:
        for valori in ({"porta_orologio": -1}, {"porta_orologio": 70000}, {"porta_orologio": 8765},
                       {"porta": 9000, "porta_orologio": 9000}, {"passo_finestra": 0}, {"passo_lstm": 0}):
            with self.subTest(valori=valori), self.assertRaises(ValueError):
                ConfigServer(**valori)
        for argomenti in (["--porta-orologio", "8765"], ["--passo-finestra", "0"], ["--passo-lstm", "-1"]):
            with self.subTest(argomenti=argomenti), contextlib.redirect_stderr(io.StringIO()), \
                    self.assertRaises(SystemExit):
                da_riga_di_comando(argomenti)

    def test_modalita_mano(self) -> None:
        self.assertEqual(ConfigServer().modalita_mano, "immagine")       # il predefinito resta quello del 23/10
        self.assertEqual(da_riga_di_comando(["--modalita-mano", "video"]).modalita_mano, "video")
        with self.assertRaises(ValueError):
            ConfigServer(modalita_mano="turbo")
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            da_riga_di_comando(["--modalita-mano", "turbo"])

    def test_motore_lstm(self) -> None:
        cfg = ConfigServer()
        self.assertEqual((cfg.motore_lstm, cfg.thread_lstm), ("tf", 1))     # il predefinito resta quello di oggi
        self.assertEqual(cfg.modello_lstm_onnx.name, "lstm_gesti.onnx")
        cfg = da_riga_di_comando(["--motore-lstm", "onnx-gpu", "--thread-lstm", "2"])
        self.assertEqual((cfg.motore_lstm, cfg.thread_lstm), ("onnx-gpu", 2))
        for valori in ({"motore_lstm": "cuda"}, {"thread_lstm": 0}, {"thread_lstm": 65}):
            with self.subTest(valori=valori), self.assertRaises(ValueError):
                ConfigServer(**valori)
        for argomenti in (["--motore-lstm", "gpu"], ["--thread-lstm", "0"]):
            with self.subTest(argomenti=argomenti), contextlib.redirect_stderr(io.StringIO()), \
                    self.assertRaises(SystemExit):
                da_riga_di_comando(argomenti)


if __name__ == "__main__":
    unittest.main()
