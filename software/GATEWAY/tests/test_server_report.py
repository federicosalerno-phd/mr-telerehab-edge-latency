"""Controlli di server_report.py: abbinamento delle cartelle del server e tempi dentro il server."""

from __future__ import annotations

import csv
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any, Dict, List, Optional

from server_report import cartella_server, configurazione, indice_server, leggi_server, server_scenario

MS = 1_000_000
BASE = 1_793_719_452_000_000_000


def _csv(percorso: Path, righe: List[Dict[str, Any]]) -> None:
    percorso.parent.mkdir(parents=True, exist_ok=True)
    with percorso.open("w", newline="", encoding="utf-8") as file:
        scrittore = csv.DictWriter(file, fieldnames=list(righe[0]))
        scrittore.writeheader()
        scrittore.writerows(righe)


def scrivi_pc(cartella: Path, primo_t1: int) -> Path:
    _csv(cartella / "paziente_frame.csv", [{"frame_id": k, "t1_ns": primo_t1 + k * 33 * MS} for k in range(3)])
    return cartella


def scrivi_server(cartella: Path, primo_t1: int, mediapipe_us: float = 20_000.0,
                  config: Optional[Dict[str, Any]] = None) -> Path:
    frame = []
    for k in range(3):
        t1 = primo_t1 + k * 33 * MS
        t4 = t1 + 2 * MS
        frame.append({"frame_id": k, "t1_ns": t1, "t4_ns": t4, "attesa_us": 100.0, "decodifica_us": 1000.0,
                      "mediapipe_us": mediapipe_us, "scena_us": 500.0,
                      "t5_ns": t4 + int((1600 + mediapipe_us) * 1000)})
    _csv(cartella / "server_frame.csv", frame)
    _csv(cartella / "server_giudizi.csv", [{"frame_id": 2, "t1_ns": frame[2]["t1_ns"], "t4_ns": frame[2]["t4_ns"],
                                            "avvio_lstm_ns": frame[2]["t4_ns"] + 22 * MS, "lstm_us": 5000.0,
                                            "t6_ns": frame[2]["t4_ns"] + 27 * MS}])
    info = {"config": config or {"modalita_mano": "immagine"}, "riepilogo": {"fps_ingresso": 30.0}}
    (cartella / "run_info.json").write_text(json.dumps(info), encoding="utf-8")
    return cartella


class TestServer(unittest.TestCase):
    def setUp(self) -> None:
        cartella = tempfile.TemporaryDirectory()
        self.addCleanup(cartella.cleanup)
        self.base = Path(cartella.name)

    def test_abbinamento_per_primo_t1(self) -> None:
        a = scrivi_server(self.base / "SERVER IA" / "misure" / "netem_a", BASE)
        b = scrivi_server(self.base / "SERVER IA GPU" / "misure" / "imm_onnx_b", BASE + 600 * 1000 * MS)
        (self.base / "SERVER IA" / "misure" / "vuota").mkdir()
        indice = indice_server([self.base / "SERVER IA" / "misure", self.base / "SERVER IA GPU" / "misure",
                                self.base / "non_esiste"])
        self.assertEqual(indice, {BASE: a, BASE + 600 * 1000 * MS: b})
        self.assertEqual(cartella_server(scrivi_pc(self.base / "pc1", BASE), indice), a)
        # prima immagine persa per strada: il server parte 33 ms dopo il PC → la cartella più vicina entro 10 s
        self.assertEqual(cartella_server(scrivi_pc(self.base / "pc2", BASE + 600 * 1000 * MS - 33 * MS), indice), b)
        self.assertIsNone(cartella_server(scrivi_pc(self.base / "pc3", BASE + 300 * 1000 * MS), indice))

    def test_pezzi_e_configurazione(self) -> None:
        valori, info = leggi_server(scrivi_server(self.base / "s", BASE, config={
            "modalita_mano": "video", "motore_lstm": "onnx-cpu", "passo_lstm": 2, "passo_finestra": 2}))
        self.assertEqual((valori["mediapipe"], valori["mano"]), ([20_000.0] * 3, [21_600.0] * 3))
        self.assertEqual((valori["prima_lstm"], valori["lstm"], valori["giudizio"]), ([22_000.0], [5000.0], [27_000.0]))
        self.assertEqual(configurazione(info), "MediaPipe video, LSTM onnx-cpu ogni 2 immagini, finestra 1 immagine "
                                               "su 2")
        self.assertEqual(configurazione({}), "MediaPipe immagine, LSTM tf")      # prima del 04/11

    def test_scenario(self) -> None:
        scrivi_server(self.base / "srv" / "x", BASE, mediapipe_us=20_000.0)
        scrivi_server(self.base / "srv" / "y", BASE + 120 * 1000 * MS, mediapipe_us=30_000.0)
        indice = indice_server([self.base / "srv"])
        pc = [scrivi_pc(self.base / "pc1", BASE), scrivi_pc(self.base / "pc2", BASE + 120 * 1000 * MS),
              scrivi_pc(self.base / "pc3", BASE + 900 * 1000 * MS)]
        server, avvisi = server_scenario(pc, indice)
        self.assertEqual((server["mediane_ms"]["mediapipe"], server["medie_ms"]["mediapipe"]), (25.0, 25.0))
        self.assertEqual((server["configurazione"], server["immagini_s"], len(server["cartelle"])),
                         ("MediaPipe immagine, LSTM tf", 30.0, 2))
        self.assertTrue(any(a.startswith("pc3: cartella del server non trovata") for a in avvisi), avvisi)


if __name__ == "__main__":
    unittest.main()
