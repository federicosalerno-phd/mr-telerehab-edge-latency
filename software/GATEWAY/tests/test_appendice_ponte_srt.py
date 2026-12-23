"""Test di appendice_ponte_srt.py: abbinamento dei due ponti, numeri per verso, testo dell'appendice."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import appendice_ponte_srt as aps  # noqa: E402


def _scrivi(base: Path, nome: str, info: dict) -> None:
    cartella = base / nome
    cartella.mkdir(parents=True)
    (cartella / aps.FILE_INFO).write_text(json.dumps(info), encoding="utf-8")


ZBOOK = {"rtt_ms": 95.46, "rtt_sonde_ms": [86.3, 111.1, 95.5],
         "latenze_concordate": {"andata_ms": 239, "ritorno_ms": 20},
         "totali": {"pacchetti_inviati": 60766.0, "ritrasmessi": 1437.0, "persi_visti_da_chi_riceve": 62.0,
                    "buttati_in_invio_troppo_tardi": 0.0, "buttati_in_ricezione_troppo_tardi": 0.0}}
SERVER = {"latenze_concordate": {"andata_ms": 239, "ritorno_ms": 20},
          "totali": {"pacchetti_inviati": 5472.0, "ritrasmessi": 129.0, "persi_visti_da_chi_riceve": 617.0,
                     "buttati_in_invio_troppo_tardi": 0.0, "buttati_in_ricezione_troppo_tardi": 0.0}}


class TestAppendicePonteSrt(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.zbook, self.server = self.base / "zbook", self.base / "server"
        self.zbook.mkdir()
        self.server.mkdir()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_abbina_e_conta_per_verso(self) -> None:
        _scrivi(self.zbook, "srt_perdita1_01_ponte_zbook_20261105_165350", ZBOOK)
        _scrivi(self.server, "srt_perdita1_01_ponte_server_20261105_165350", SERVER)
        _scrivi(self.zbook, "srt_vecchia_01_ponte_zbook_20261104_120000", ZBOOK)     # altro giorno: fuori
        ponti = aps.trova_ponti(self.zbook, self.server, "20261105")
        self.assertEqual([p.prova for p in ponti], ["srt_perdita1_01"])
        riga = aps.riga_prova(ponti[0])
        self.assertEqual(riga["buffer_andata_ms"], 239)
        self.assertEqual(riga["video_mandati"], 60766.0 - 1437.0)  # senza i rinvii
        self.assertEqual(riga["video_mancanti"], 617.0)          # li vede chi riceve il video: il server
        self.assertEqual(riga["video_rimandati"], 1437.0)        # li rimanda chi lo manda: il PC paziente
        self.assertAlmostEqual(riga["video_rinvii_per_mancante"], 1437 / 617, places=4)
        self.assertAlmostEqual(riga["ritorno_rinvii_per_mancante"], 129 / 62, places=4)
        self.assertEqual(riga["ritorno_mandati"], 5472.0 - 129.0)
        self.assertEqual(riga["ritorno_mancanti"], 62.0)
        self.assertEqual(riga["manca"], [])

    def test_un_ponte_solo_e_testo(self) -> None:
        _scrivi(self.zbook, "srt_normale_01_ponte_zbook_20261105_155835",
                {**ZBOOK, "config": {"multiplo_rtt": 2.5, "latenza_minima_ms": 20, "latenza_ritorno_ms": 20,
                                     "porta_srt": 1234}})
        uscita = aps.scrivi_appendice(self.zbook, self.server, "20261105", self.base / "report")
        self.assertIsNotNone(uscita)
        testo = uscita.read_text(encoding="utf-8")
        self.assertIn("| srt_normale_01 | 95,5 | 239 | 59 329 | — | 1 437 (2,42 %) | — |", testo)   # senza mancanti
        self.assertIn("SRT viaggia su UDP 1234.", testo)
        self.assertIn("## Video (PC paziente → server)", testo)
        self.assertNotIn("ZBOOK", testo)
        self.assertIn("2,5 × RTT, almeno 20 ms", testo)
        self.assertIn("manca il ponte server", testo)
        self.assertNotIn("troppo tardi |", testo.lower())
        self.assertTrue(uscita.with_suffix(".json").is_file())

    def test_lato_dalla_cartella_e_nomi_ripetuti(self) -> None:
        _scrivi(self.server, "srt_x_01_ponte_zbook_20261105_100000", ZBOOK)        # lato sbagliato: ignorata
        _scrivi(self.zbook, "srt_x_01_ponte_zbook_20261105_100000", ZBOOK)
        _scrivi(self.zbook, "srt_x_01_ponte_zbook_20261105_100500", {**ZBOOK, "rtt_ms": 50.0})
        with self.assertLogs("ponte_srt", level="WARNING") as log:
            ponti = aps.trova_ponti(self.zbook, self.server, "20261105")
        self.assertEqual((len(ponti), ponti[0].server, ponti[0].zbook["rtt_ms"]), (1, None, 50.0))
        self.assertTrue(any("più cartelle del ponte zbook" in riga for riga in log.output), log.output)

    def test_porte_e_arrotondamento(self) -> None:
        righe = [{"prova": "a_01", "porta_srt": 8767}, {"prova": "b_01", "porta_srt": 1234},
                 {"prova": "b_02", "porta_srt": 1234}, {"prova": "c_01", "porta_srt": None}]
        self.assertEqual(aps._testo_porte(righe), " SRT viaggia su UDP 1234 (b_01, b_02); UDP 8767 (a_01).")
        self.assertEqual(aps._testo_porte(righe[1:]), " SRT viaggia su UDP 1234.")
        self.assertEqual(aps._testo_porte([]), "")
        self.assertEqual(aps._n(aps._rapporto(10451, 10000), 1), "1,0")      # 1,0451: un solo arrotondamento
        self.assertIsNone(aps._rapporto(5, 0))

    def test_percentuali_piccole(self) -> None:
        self.assertEqual(aps._conta(5, 56519), "5 (0,00885 %)")
        self.assertEqual(aps._conta(0, 100), "0 (0 %)")

    def test_nessuna_prova(self) -> None:
        self.assertIsNone(aps.scrivi_appendice(self.zbook, self.server, "20261105", self.base / "report"))
        self.assertEqual(aps.main(["--data", "20261105", "--zbook", str(self.zbook), "--server",
                                   str(self.server), "--uscita", str(self.base / "r")]), 1)


if __name__ == "__main__":
    unittest.main()
