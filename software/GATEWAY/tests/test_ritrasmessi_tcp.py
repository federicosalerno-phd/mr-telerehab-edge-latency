"""Test di ritrasmessi_tcp.py: file UTF-16 di PowerShell, coppie prima/dopo, giorno, casi strani."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ritrasmessi_tcp as rt  # noqa: E402

# come il file vero del 09/11 (Tee-Object di PowerShell 5.1: UTF-16 con BOM, righe CRLF)
FILE_VERO = """prova;2026-11-09T15:01:08;3895974;3279224;1356
wifits_tcp_01_prima;2026-11-09T15:04:53;3916065;3317701;1379
wifits_tcp_01_dopo;2026-11-09T15:06:27;4095724;3592326;1533
hotspot5g_tcp_01_prima;2026-11-09T15:29:42;4565651;4374616;1911
hotspot5g_tcp_01_dopo;2026-11-09T15:31:16;4666841;4475896;2120
"""


class TestRitrasmessiTcp(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _file(self, testo: str, codifica: str = "utf-16") -> Path:
        percorso = self.base / "tcp_ritrasmessi.txt"
        percorso.write_bytes(testo.replace("\n", "\r\n").encode(codifica))
        return percorso

    def test_file_vero_utf16(self) -> None:
        righe = rt.coppie(rt.leggi(self._file(FILE_VERO)), "20261109")
        self.assertEqual([r["prova"] for r in righe], ["wifits_tcp_01", "hotspot5g_tcp_01"])   # "prova" da sola no
        wifi, hotspot = righe
        self.assertEqual((wifi["trasmessi"], wifi["ritrasmessi"], wifi["secondi"]), (274625, 154, 94))
        self.assertAlmostEqual(hotspot["percento"], 100 * 209 / 101280, places=3)

    def test_file_misto_utf16_e_utf8(self) -> None:
        # come il file vero dell'11/11: UTF-16 con BOM, poi righe UTF-8, poi UTF-16 senza BOM da un byte dispari
        pezzi = FILE_VERO.replace("\n", "\r\n").splitlines(keepends=True)
        grezzo = "".join(pezzi[:3]).encode("utf-16") + "".join(pezzi[3:]).encode("utf-8") + b"x\r\n"
        if len(grezzo) % 2 == 0:
            grezzo += b"\n"                                         # il pezzo UTF-16 parte da un byte dispari
        grezzo += ("lab_prima;2026-11-09T16:00:00;5000000;5000000;3000\r\n"
                   "lab_dopo;2026-11-09T16:01:30;5100000;5100000;3100\r\n").encode("utf-16-le")
        percorso = self.base / "tcp_ritrasmessi.txt"
        percorso.write_bytes(grezzo)
        with self.assertLogs("rinvii_tcp", level="WARNING") as log:  # solo la riga "x" non si legge
            righe = rt.coppie(rt.leggi(percorso), "20261109")
        self.assertEqual(len(log.output), 1, log.output)
        self.assertEqual([r["prova"] for r in righe], ["wifits_tcp_01", "hotspot5g_tcp_01", "lab"])
        self.assertEqual((righe[2]["trasmessi"], righe[2]["ritrasmessi"]), (100000, 100))

    def test_bom_utf8_scritto_in_utf16(self) -> None:
        grezzo = "﻿x_prima;2026-11-09T10:00:00;0;1000;10\r\nx_dopo;2026-11-09T10:01:00;5;2000;20\r\n"
        self.assertEqual(rt.testo_ascii(grezzo.encode("utf-8").decode("latin-1").encode("utf-16-le"))[:7],
                         "x_prima")                                 # EF 00 BB 00 BF 00 davanti: tolto anche lui
        self.assertEqual(rt.testo_ascii(grezzo.encode("utf-16")), grezzo.replace("﻿", ""))

    def test_giorno_ripetuti_e_contatori_che_scendono(self) -> None:
        testo = FILE_VERO + (
            "wifits_tcp_01_prima;2026-11-10T10:00:00;1;10;0\n"          # altro giorno: fuori
            "hotspot5g_tcp_01_dopo;2026-11-09T15:40:00;4666900;4476000;2130\n"   # ripetuta: ignorata
            "riavvio_prima;2026-11-09T16:00:00;5000000;5000000;3000\n"
            "riavvio_dopo;2026-11-09T16:02:00;100;100;1\n"              # contatori ripartiti da zero
            "riga rotta\n")
        with self.assertLogs("rinvii_tcp", level="WARNING") as log:
            righe = rt.coppie(rt.leggi(self._file(testo, "utf-8")), "20261109")
        self.assertEqual([r["prova"] for r in righe], ["wifits_tcp_01", "hotspot5g_tcp_01"])
        self.assertEqual(righe[1]["ritrasmessi"], 2120 - 1911)     # il _dopo ripetuto non allunga la coppia
        self.assertTrue(any("riavvio" in riga for riga in log.output), log.output)
        self.assertTrue(any("riga 10" in riga for riga in log.output), log.output)

    def test_tcp_ripetuti_per_sbaglio(self) -> None:
        testo = ("x_prima;2026-11-09T10:00:00;0;1000;10\n"
                 "x_dopo;2026-11-09T10:01:30;500;2000;20\n"
                 "x_prima;2026-11-09T10:02:00;600;2100;21\n"        # rilanciato per sbaglio, senza prova
                 "y_prima;2026-11-09T10:05:00;700;2200;22\n"
                 "y_dopo;2026-11-09T10:06:30;800;3200;30\n"
                 "y_dopo;2026-11-09T10:07:00;900;3300;31\n")        # ripetuto dopo: non allunga la coppia
        with self.assertLogs("rinvii_tcp", level="WARNING") as log:
            righe = rt.coppie(rt.leggi(self._file(testo, "utf-8")), "20261109")
        self.assertEqual([(r["prova"], r["trasmessi"], r["ritrasmessi"]) for r in righe],
                         [("x", 1000, 10), ("y", 1000, 8)])
        self.assertTrue(any("x: manca la riga _dopo" in riga for riga in log.output), log.output)
        self.assertTrue(any("senza un _prima aperto" in riga for riga in log.output), log.output)

    def test_giorno_non_valido(self) -> None:
        for sbagliato in ("2026119", "20261332", "oggi"):
            with self.subTest(data=sbagliato), self.assertRaises(SystemExit) as uscita:
                rt.main(["--file", "x.txt", "--data", sbagliato, "--uscita", str(self.base)])
            self.assertEqual(uscita.exception.code, 2)

    def test_appendice_e_niente_da_scrivere(self) -> None:
        uscita = self.base / "report"
        self.assertIsNone(rt.scrivi_appendice(self._file("prova;2026-11-09T15:01:08;1;2;0\n"), "20261109", uscita))
        percorso = rt.scrivi_appendice(self._file(FILE_VERO), "20261109", uscita)
        testo = percorso.read_text(encoding="utf-8")
        self.assertIn("| hotspot5g_tcp_01 | 15:29:42 | 94 | 101 280 | 209 (0,21 %) | 101 190 |", testo)
        self.assertEqual(len(json.loads(percorso.with_suffix(".json").read_text(encoding="utf-8"))), 2)
        self.assertEqual(rt.main(["--file", str(self.base / "manca.txt"), "--data", "20261109",
                                  "--uscita", str(uscita)]), 1)


if __name__ == "__main__":
    unittest.main()
