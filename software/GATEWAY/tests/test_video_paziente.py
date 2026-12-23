"""Controlli di video_paziente.py: bitrate, immagini al secondo e tempi dalla cattura."""

from __future__ import annotations

import csv
import json
import tempfile
import unittest
from pathlib import Path
from typing import List, Optional, Sequence

from video_paziente import (
    ATTESA_PRIMA_T1, CATTURA_GIUDIZIO, CATTURA_MANO, CATTURA_VISORE, leggi_video, riassunto_video, video_scenario,
)

MS = 1_000_000
BASE = 1_793_719_452_000_000_000


def scrivi_pc(cartella: Path, immagini: int = 31, passo_ns: int = 33_333_333, peso: int = 1000,
              attesa_ns: int = 2 * MS, scartate: Optional[int] = 30, colonne: Sequence[str] = ()) -> Path:
    """Una cartella del PC: immagini ogni passo_ns, attesa_ns tra cattura e t1, MANO 30 ms e GIUDIZIO 50 ms dopo t1,
    mano applicata nel visore 40 ms dopo t1 (solo per le immagini pari)."""
    cartella.mkdir(parents=True)
    frame: List[List[object]] = []
    messaggi: List[List[object]] = []
    ricevute: List[List[object]] = []
    for k in range(immagini):
        cattura = BASE + k * passo_ns
        t1 = cattura + attesa_ns
        frame.append([k, cattura, t1, peso])
        messaggi += [["mano", k, t1, t1 + 30 * MS], ["giudizio", k, t1, t1 + 50 * MS]]
        if k % 2 == 0:
            ricevute.append(["mano", k, 40_000.0])
    intestazione = list(colonne) or ["frame_id", "t_cattura_ns", "t1_ns", "jpeg_byte"]
    for nome, testa, righe in (("paziente_frame.csv", intestazione, frame),
                               ("paziente_messaggi.csv", ["tipo", "frame_id", "t1_ns", "t_arrivo_ns"], messaggi),
                               ("paziente_ricevute.csv", ["tipo", "frame_id", "stima_mostrato_us"], ricevute)):
        with (cartella / nome).open("w", newline="", encoding="utf-8") as file:
            scrittore = csv.writer(file)
            scrittore.writerow(testa)
            scrittore.writerows([riga[:len(testa)] for riga in righe])
    info = {"config": {"fps": 30.0, "larghezza": 640, "altezza": 480},
            "riepilogo": {"frame_scartati_coda": scartate} if scartate is not None else {}}
    (cartella / "run_info.json").write_text(json.dumps(info), encoding="utf-8")
    return cartella


class TestVideo(unittest.TestCase):
    def setUp(self) -> None:
        cartella = tempfile.TemporaryDirectory()
        self.addCleanup(cartella.cleanup)
        self.base = Path(cartella.name)

    def test_bitrate_e_immagini_al_secondo(self) -> None:
        video = leggi_video(scrivi_pc(self.base / "a"))
        riassunto = riassunto_video([video])
        # 30 intervalli in 1 s, 1000 byte l'uno → 30 img/s e 0,24 Mbit/s; con 30 buttate la webcam ne dava 60
        self.assertEqual((riassunto["immagini"], riassunto["immagini_s"], riassunto["bitrate_mbit_s"]), (31, 30.0, 0.24))
        self.assertEqual((riassunto["scartate"], riassunto["immagini_webcam_s"], riassunto["bitrate_offerto_mbit_s"]),
                         (30, 60.0, 0.48))
        self.assertEqual((riassunto["peso_mediano_kib"], riassunto["risoluzione"], riassunto["fps_impostati"]),
                         (1.0, "640×480", 30.0))

    def test_tempi_dalla_cattura(self) -> None:
        tempi = leggi_video(scrivi_pc(self.base / "a")).tempi_us
        self.assertEqual(set(tempi[ATTESA_PRIMA_T1]), {2000.0})
        self.assertEqual(set(tempi[CATTURA_MANO]), {32000.0})
        self.assertEqual(set(tempi[CATTURA_GIUDIZIO]), {52000.0})
        self.assertEqual((set(tempi[CATTURA_VISORE]), len(tempi[CATTURA_VISORE])), ({42000.0}, 16))

    def test_piu_prove_si_sommano(self) -> None:
        riassunto, tempi, avvisi = video_scenario([scrivi_pc(self.base / "a"),
                                                   scrivi_pc(self.base / "b", peso=3000, scartate=0)])
        # 60 intervalli in 2 s, (30 × 1000 + 30 × 3000) byte → 30 img/s e 0,48 Mbit/s
        self.assertEqual((riassunto["prove"], riassunto["immagini_s"], riassunto["bitrate_mbit_s"]), (2, 30.0, 0.48))
        self.assertEqual((riassunto["scartate"], len(tempi[CATTURA_MANO]), avvisi), (30, 62, []))

    def test_file_vecchi_o_mancanti(self) -> None:
        vecchio = leggi_video(scrivi_pc(self.base / "a", colonne=("frame_id", "t_cattura_ns", "t1_ns"), scartate=None))
        riassunto = riassunto_video([vecchio])
        self.assertEqual((riassunto["immagini"], riassunto["bitrate_mbit_s"], riassunto["scartate"]), (0, None, None))
        self.assertEqual(len(vecchio.tempi_us[CATTURA_MANO]), 31)        # i tempi dalla cattura ci sono lo stesso
        (self.base / "vuota").mkdir()
        vuoto = leggi_video(self.base / "vuota")
        self.assertEqual((vuoto.t1_ns, vuoto.tempi_us[ATTESA_PRIMA_T1]), ([], []))
        self.assertIsNone(riassunto_video([])["immagini_s"])


if __name__ == "__main__":
    unittest.main()
