"""Test di scenari_solo_pc.py: prefissi, trasporto e tratti delle barre impilate (06/11: Wi-Fi + Tailscale, SRT)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from grafici_report import scomposizione  # noqa: E402
from scenari_solo_pc import TRATTI_PC, TRATTI_PC_SRT, collegamento, prefisso, trasporto, tratti_pc  # noqa: E402


class TestScenariSoloPc(unittest.TestCase):
    def test_etichette(self) -> None:
        attese = {
            "srt_normale": "cavo + GW, video su SRT (UDP)",
            "wifi": "Wi-Fi, senza GW",
            "wifits_tcp": "Wi-Fi + Tailscale, video su TCP, senza GW",
            "hotspot5g_srt": "hotspot del telefono (Wi-Fi + rete mobile) + Tailscale, video su SRT (UDP), senza GW",
            "hotspot5g_senzats_srt": "hotspot del telefono (Wi-Fi + rete mobile), senza Tailscale (diretto su Internet), "
                                     "video su SRT (UDP), senza GW",
            "vid-onnx_normale": "cavo + GW, video su TCP",
        }
        for nome, testo in attese.items():
            with self.subTest(nome=nome):
                self.assertEqual(collegamento(nome), testo)
        self.assertEqual((prefisso("wifits_srt"), prefisso("wifi_srt")), ("wifits", "wifi"))
        self.assertEqual([trasporto(n) for n in ("srt_x", "wifits_srt", "hotspot5g_tcp", "wifits_tcpdump", "wifi")],
                         ["srt", "srt", "tcp", "", ""])

    def test_srt_non_si_divide_a_meta(self) -> None:
        self.assertIs(tratti_pc("hotspot5g_srt"), TRATTI_PC_SRT)
        self.assertIs(tratti_pc("srt_normale"), TRATTI_PC_SRT)
        self.assertIs(tratti_pc("wifits_tcp"), TRATTI_PC)
        # rete 230 ms (andata con buffer 130, ritorno con 20: a metà verrebbe 115 per verso, meno del buffer)
        valori = {"mano.rete_us": [230_000.0], "mano.server_us": [12_000.0], "mano.totale_us": [242_000.0],
                  "visore.stima_mostrato_us": [250_000.0], "giudizio.rete_us": [230_000.0],
                  "giudizio.server_us": [16_000.0]}
        grafica = scomposizione(valori, tratti_pc("hotspot5g_srt"))["grafica"]
        self.assertEqual([(t["gruppo"], t["media_ms"], t["stima"]) for t in grafica],
                         [("rete_srt", 230.0, False), ("server", 12.0, False), ("visore", 8.0, True)])



class TestTitoliPdf(unittest.TestCase):
    def test_titolo_senza_gw_solo_se_tutto_senza_gw(self) -> None:
        from report_netem import _titoli_pdf
        senza = {"solo_pc": True, "netem": {"ens1": "senza GW"}}
        self.assertTrue(_titoli_pdf([senza])["titolo_pdf"].startswith("Misure senza GW"))
        self.assertEqual(_titoli_pdf([senza, {"solo_pc": False, "netem": {"ens1": "nessuno"}}]), {})
        self.assertEqual(_titoli_pdf([{"solo_pc": True, "netem": {"ens1": "nessuno"}}]), {})     # SRT con il GW
        self.assertEqual(_titoli_pdf([]), {})


if __name__ == "__main__":
    unittest.main()
