"""Test di tabella_punto3.py e grafici_punto3.py (punto 3 del prof) e delle tabelle larghe di report_netem_testo."""

from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any, Dict, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import tabella_punto3 as tp  # noqa: E402
from report_netem_testo import _jitter, a_gruppi  # noqa: E402

_DATA = "20261111"
_ELENCO = """numero;nome_prof;nome_nei_file;profilo;trasporto;ripetizione;netem_prof;tc_sul_gw;rtt_aggiunto_ms
1;lab_tcp_p01_01;vid-onnx_normale_01;01;TCP;01;nessuno;nessun netem;0
2;lab_srt_p01_01;srt_normale_01;01;SRT;01;nessuno;nessun netem;0
3;lab_tcp_p14_01;vid-onnx_p14-r25ge2_01;14;TCP;01;delay 25ms loss gemodel 2% 20% 70% 0.1%;x;50
4;lab_srt_p14_01;srt_p14-r25ge2_01;14;SRT;01;delay 25ms loss gemodel 2% 20% 70% 0.1%;x;50
5;lab_tcp_p01_02;vid-onnx_normale_02;01;TCP;02;nessuno;nessun netem;0
6;lab_srt_p01_02;srt_normale_02;01;SRT;02;nessuno;nessun netem;0
7;lab_tcp_p14_02;vid-onnx_p14-r25ge2_02;14;TCP;02;delay 25ms loss gemodel 2% 20% 70% 0.1%;x;50
8;lab_srt_p14_02;srt_p14-r25ge2_02;14;SRT;02;delay 25ms loss gemodel 2% 20% 70% 0.1%;x;50
"""
_HA_MATPLOTLIB = importlib.util.find_spec("matplotlib") is not None


def _run_info(mediana_ms: float, inviati: int, buttate: int, fps: float, motivo: str = "durata",
              durata: float = 91.0) -> Dict[str, Any]:
    return {"riepilogo": {"frame_inviati": inviati, "frame_scartati_coda": buttate, "fps_invio": fps,
                          "durata_s": durata, "motivo_fine": motivo,
                          "tempi_us": {"stima_t1_al_visore_mano_us": {
                              "n": inviati, "mediana": mediana_ms * 1000, "p95": mediana_ms * 1100}}}}


def _scrivi_json(cartella: Path, nome: str, dati: Dict[str, Any]) -> None:
    cartella.mkdir(parents=True, exist_ok=True)
    (cartella / nome).write_text(json.dumps(dati), encoding="utf-8")


class TestTabelleLarghe(unittest.TestCase):
    def test_a_gruppi(self) -> None:
        scenari = [{"nome": f"s{i}"} for i in range(13)]
        self.assertEqual([len(g) for g in a_gruppi(scenari)], [6, 6, 1])
        self.assertEqual(a_gruppi([]), [])
        self.assertEqual([len(g) for g in a_gruppi(scenari[:4])], [4])        # pochi scenari: una tabella sola

    def test_jitter_spezzato(self) -> None:
        scenari = [{"nome": f"s{i}", "jitter": {"k": {"medio": 1.0, "p95": 2.0}},
                    "jitter_rfc3550": {"k": {"media_ms": 1.0, "finale_ms": 1.5}}} for i in range(8)]
        jitter = _jitter({"scenari": scenari, "etichette_jitter": [("k", "Etichetta")]})
        self.assertIn("| Jitter | s0 | s1 | s2 | s3 | s4 | s5 |", jitter)
        self.assertIn("| Jitter | s6 | s7 |", jitter)
        self.assertIn("| Jitter RFC 3550 | s6 | s7 |", jitter)
        self.assertEqual(jitter.count("| Etichetta |"), 4)


class TestTabellaPunto3(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.paziente, self.server, self.report = self.base / "pc", self.base / "ponti_server", self.base / "report"
        for cartella in (self.paziente, self.server, self.report):
            cartella.mkdir()
        (self.base / "nomi.csv").write_text(_ELENCO, encoding="utf-8-sig")
        latenze = {"vid-onnx_normale": 15.0, "srt_normale": 57.5, "vid-onnx_p14-r25ge2": 0.0, "srt_p14-r25ge2": 222.0}
        for numero, riga in enumerate(_ELENCO.splitlines()[1:], 1):
            nome, trasporto = riga.split(";")[2], riga.split(";")[4]
            scenario = nome.rsplit("_", 1)[0]
            if scenario == "vid-onnx_p14-r25ge2":       # le prove TCP del profilo 14 finiscono prima
                info = _run_info(800.0 if nome.endswith("01") else 450.0, 150, 1300, 4.7, "server", 50.6)
            else:
                info = _run_info(latenze[scenario] + numero / 10, 2700, 0, 30.0)
            _scrivi_json(self.paziente / f"{nome}_paziente_{_DATA}_1{numero:05d}", "run_info.json", info)
            if trasporto == "SRT":
                _scrivi_json(self.paziente / f"{nome}_ponte_zbook_{_DATA}_1{numero:05d}", "ponte_info.json",
                             {"rtt_sonde_ms": [2.0, 2.1, 2.2], "rtt_ms": 2.1,
                              "latenze_concordate": {"andata_ms": 20, "ritorno_ms": 20},
                              "totali": {"pacchetti_inviati": 1000.0, "ritrasmessi": 40.0,
                                         "persi_visti_da_chi_riceve": 0.0}})
                _scrivi_json(self.server / f"{nome}_ponte_server_{_DATA}_1{numero:05d}", "ponte_info.json",
                             {"totali": {"pacchetti_inviati": 500.0, "ritrasmessi": 0.0,
                                         "persi_visti_da_chi_riceve": 20.0}})
        righe = []
        for ora, nome in enumerate(("vid-onnx_normale_01", "vid-onnx_p14-r25ge2_01")):
            righe += [f"{nome}_prima;2026-11-11T1{ora}:00:00;0;1000;10",
                      f"{nome}_dopo;2026-11-11T1{ora}:01:30;500;3000;30"]
        (self.paziente / "tcp_ritrasmessi.txt").write_bytes(("\r\n".join(righe) + "\r\n").encode("utf-16"))
        scenari = [{"nome": s, "prove_usate": [f"{s}_01", f"{s}_02"], "prove_escluse": [],
                    "misure": {"visore_arrivata": {"mediana_ms": v, "p95_ms": v * 1.1, "n": 5400}}}
                   for s, v in latenze.items() if v]
        scenari.append({"nome": "vid-onnx_p14-r25ge2", "prove_usate": [], "misure": {"visore_arrivata": {}},
                        "prove_escluse": [["vid-onnx_p14-r25ge2_01", "prova finita prima del tempo (motivo: server)"],
                                          ["vid-onnx_p14-r25ge2_02", "prova finita prima del tempo (motivo: server)"]]})
        (self.report / tp.FILE_REPORT_JSON).write_text(json.dumps({"scenari": scenari}), encoding="utf-8")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _scrivi(self, report: Optional[Path] = None) -> int:
        return tp.scrivi(report or self.report, tp.leggi_elenco(self.base / "nomi.csv"), self.paziente,
                         self.paziente / "tcp_ritrasmessi.txt", _DATA, self.server)

    def test_tabella_completa(self) -> None:
        self.assertEqual(self._scrivi(), 0)
        testo = (self.report / tp.FILE_MD).read_text(encoding="utf-8")
        self.assertIn("| 01 | nessuno (+0) | **15,0** (16,5) [15,1; 15,5] | inavvertibile | **57,5** (63,3)", testo)
        self.assertIn("**625,0** (880,0) † [800,0; 450,0]", testo)        # profilo 14 TCP: dalle singole prove
        # profilo 14 TCP finito prima: img/s = 150 inviate / 50,6 s, non fps_invio (4,7)
        self.assertIn("| 14 | 3,0 / 3,0 | 1 300 / 1 300 | 1 % / — | 30,0 / 30,0 | 0 / 0 | 20 (40) / 20 (40) |",
                      testo)
        self.assertIn("lab_tcp_p14_01 (`vid-onnx_p14-r25ge2_01`): chiusa dal server dopo 50,6 s", testo)
        self.assertNotIn("‡", testo)
        dati = json.loads((self.report / tp.FILE_JSON).read_text(encoding="utf-8"))
        self.assertEqual(len(dati["righe"]), 4)
        self.assertEqual(dati["mancano"], [])
        appendice = (self.report / tp.FILE_APPENDICE).read_text(encoding="utf-8")
        self.assertEqual(appendice.count("| lab_"), 8)
        self.assertIn("| 3 | lab_tcp_p14_01 | vid-onnx_p14-r25ge2_01 | 800,0 (880,0) | 3,0 | 150 / 1 300 | 1 % |",
                      appendice)

    def test_latenza_solo_nei_casi_giusti(self) -> None:
        prove = [{"nome_file": f"x_0{i}", "latenza_mediana_ms": m, "latenza_p95_ms": m * 2, "latenza_n": 10}
                 for i, m in ((1, 100.0), (2, 200.0))]
        finita = "prova finita prima del tempo (motivo: server)"
        self.assertIsNone(tp._latenza_scenario({}, prove))                           # scenario non nel report
        self.assertIsNone(tp._latenza_scenario(                                       # escluse per un altro motivo
            {"prove_usate": [], "prove_escluse": [["x_01", "le regole di rete (tc/netem) sono cambiate"],
                                                  ["x_02", "le regole di rete (tc/netem) sono cambiate"]]}, prove))
        una = tp._latenza_scenario({"prove_usate": [], "prove_escluse": [["x_01", finita], ["x_02", "altro"]]}, prove)
        self.assertEqual((una["mediana_ms"], una["p95_ms"], una["da_prove_singole"]), (100.0, 200.0, True))
        solo = tp._latenza_scenario({"prove_usate": ["x_01"], "prove_escluse": [["x_02", finita]],
                                     "misure": {"visore_arrivata": {"mediana_ms": 99.0, "p95_ms": 120.0}}}, prove)
        self.assertTrue(solo["solo_alcune"])
        self.assertIn("**99,0** (120,0) ‡ [100,0; 200,0]", tp._latenza({"latenza": solo, "prove": prove}))

    def test_report_di_un_altro_giorno(self) -> None:
        percorso = self.report / tp.FILE_REPORT_JSON
        percorso.write_text(json.dumps({**json.loads(percorso.read_text(encoding="utf-8")), "data": "20261110"}),
                            encoding="utf-8")
        with self.assertLogs("punto3", level="ERROR"):
            self.assertEqual(self._scrivi(), 1)

    def test_senza_file_dei_rinvii(self) -> None:
        (self.paziente / "tcp_ritrasmessi.txt").unlink()
        with self.assertLogs("punto3", level="WARNING"):
            self.assertEqual(self._scrivi(), 0)
        self.assertIn("| 01 | 30,0 / 30,0 | 0 / 0 | — / — |", (self.report / tp.FILE_MD).read_text(encoding="utf-8"))

    @unittest.skipUnless(_HA_MATPLOTLIB, "matplotlib non installato")
    def test_grafici(self) -> None:
        self.assertEqual(self._scrivi(), 0)
        for nome in ("grafico_punto3_rtt.png", "grafico_punto3_disturbi.png", "grafico_punto3_immagini.png"):
            self.assertGreater((self.report / nome).stat().st_size, 10000, nome)
        self.assertIn("![", (self.report / tp.FILE_MD).read_text(encoding="utf-8"))

    def test_senza_report_netem(self) -> None:
        vuota = self.base / "vuota"
        vuota.mkdir()
        with self.assertLogs("punto3", level="ERROR"):
            self.assertEqual(self._scrivi(vuota), 1)

    def test_numeri_con_la_virgola(self) -> None:
        self.assertEqual(tp._n(11495.936, 1), "11 495,9")
        self.assertEqual(tp._n(None, 1), "—")
        self.assertEqual(tp._n(0, 0), "0")

    def test_riga_di_comando_giorno_sbagliato(self) -> None:
        with self.assertRaises(SystemExit):
            tp.main(["--data", "2026111", "--nomi", "x", "--paziente", "x", "--report", "x"])


if __name__ == "__main__":
    unittest.main()
