"""Controlli di analisi_offline.py con numeri finti: etichette, tempi, mani, confronto punti, finestre, LSTM, stima."""

from __future__ import annotations

import unittest

import numpy as np

import analisi_offline as ao


def _etichette() -> np.ndarray:
    # 10 immagini: 2 senza mano, 4 di esercizio 0, 2 di esercizio 4, 2 senza mano
    return np.array([-1, -1, 0, 0, 0, 0, 4, 4, -1, -1])


def _prob(gesti: list[int], confidenza: float = 0.94) -> np.ndarray:
    p = np.full((len(gesti), 7), (1 - confidenza) / 6, dtype=np.float32)
    for k, g in enumerate(gesti):
        p[k, g] = confidenza
    return p


class TestEtichette(unittest.TestCase):
    def test_dai_tratti(self) -> None:
        tratti = [{"esercizio": -1, "frame_inizio": 0, "frame_fine": 2},
                  {"esercizio": 3, "frame_inizio": 2, "frame_fine": 99}]
        etichette = ao.etichette_per_frame(tratti, 5)
        self.assertEqual(etichette.tolist(), [-1, -1, 3, 3, 3])          # frame_fine oltre il video: tagliato

    def test_senza_json(self) -> None:
        self.assertEqual(ao.etichette_per_frame(None, 3).tolist(), [ao.SCONOSCIUTO] * 3)

    def test_buco_tra_i_tratti(self) -> None:
        etichette = ao.etichette_per_frame([{"esercizio": 1, "frame_inizio": 2, "frame_fine": 3}], 4)
        self.assertEqual(etichette.tolist(), [ao.SCONOSCIUTO, ao.SCONOSCIUTO, 1, ao.SCONOSCIUTO])


class TestStatistiche(unittest.TestCase):
    def test_vuota(self) -> None:
        stat = ao.statistiche_ms(np.array([]))
        self.assertEqual(stat["n"], 0)
        self.assertIsNone(stat["mediana_ms"])                           # None, non NaN: il JSON resta valido

    def test_valori(self) -> None:
        stat = ao.statistiche_ms(np.array([1000.0, 2000.0, 3000.0, 4000.0, 100000.0]))
        self.assertEqual(stat["n"], 5)
        self.assertEqual(stat["mediana_ms"], 3.0)
        self.assertEqual(stat["max_ms"], 100.0)
        self.assertEqual(stat["media_ms"], 22.0)

    def test_riepilogo_modalita(self) -> None:
        etichette = _etichette()
        presente = np.array([0, 1, 1, 1, 1, 0, 1, 1, 0, 0], dtype=bool)   # una falsa mano al frame 1 (riscaldamento)
        mediapipe = np.where(presente, 20000.0, 12000.0)
        decodifica = np.full(10, 1000.0)
        r = ao.riepilogo_modalita(mediapipe, decodifica, presente, etichette, riscaldamento=2)
        self.assertEqual(r["immagini"], 8)
        self.assertEqual(r["mediapipe_mano"]["n"], 5)
        self.assertEqual(r["mediapipe_mano"]["mediana_ms"], 20.0)
        self.assertEqual(r["mediapipe_senza_mano"]["mediana_ms"], 12.0)
        self.assertAlmostEqual(r["mani_trovate_percento"], 100 * 5 / 6)   # esercizi: frame 2-7, mano in 5
        self.assertEqual(r["false_mani_percento"], 0.0)                   # frame 8-9 senza mano, nessuna trovata
        self.assertEqual(r["mani_trovate_per_esercizio"], {0: 75.0, 4: 100.0})
        self.assertEqual(r["decodifica"]["mediana_ms"], 1.0)


class TestConfrontoPunti(unittest.TestCase):
    def test_spostamento_noto(self) -> None:
        prima = np.random.default_rng(0).random((6, 63)).astype(np.float32)
        seconda = prima.copy()
        seconda[:, 0::3] += 0.01                                      # tutte le x spostate dell'1% dell'immagine
        presente = np.ones(6, dtype=bool)
        c = ao.confronto_punti(prima, seconda, presente, presente, riscaldamento=1, larghezza=640, altezza=480)
        self.assertEqual(c["immagini_con_mano_in_entrambe"], 5)
        self.assertAlmostEqual(c["differenza_max"], 0.01, places=5)
        self.assertAlmostEqual(c["distanza_media_px"], 6.4, places=3)   # 1% di 640 pixel
        self.assertEqual(c["solo_prima"], 0)

    def test_mani_diverse(self) -> None:
        punti = np.zeros((4, 63), dtype=np.float32)
        c = ao.confronto_punti(punti, punti, np.array([1, 1, 0, 0], bool), np.array([1, 0, 1, 0], bool), 0)
        self.assertEqual((c["immagini_con_mano_in_entrambe"], c["solo_prima"], c["solo_seconda"]), (1, 1, 1))

    def test_nessuna_in_comune(self) -> None:
        punti = np.zeros((2, 63), dtype=np.float32)
        c = ao.confronto_punti(punti, punti, np.array([1, 0], bool), np.array([0, 1], bool), 0)
        self.assertEqual(c["immagini_con_mano_in_entrambe"], 0)
        self.assertNotIn("differenza_max", c)


class TestFinestreELstm(unittest.TestCase):
    def test_finestre(self) -> None:
        etichette = np.array([0] * 10 + [4] * 10)
        fini, etichetta, pulite = ao.finestre(etichette, lunghezza=5, passo=5)
        self.assertEqual(fini.tolist(), [5, 10, 15, 20])
        self.assertEqual(etichetta.tolist(), [0, 0, 4, 4])
        self.assertEqual(pulite.tolist(), [True, True, True, True])
        fini, etichetta, pulite = ao.finestre(etichette, lunghezza=5, passo=1)
        self.assertEqual(len(fini), 16)
        self.assertFalse(pulite[fini.tolist().index(12)])            # 7..12 a cavallo del cambio
        self.assertTrue(pulite[fini.tolist().index(15)])

    def test_video_corto(self) -> None:
        fini, etichetta, pulite = ao.finestre(np.array([0, 0]), lunghezza=5)
        self.assertEqual((len(fini), len(etichetta), len(pulite)), (0, 0, 0))
        self.assertEqual(ao.accordo_lstm(np.zeros((0, 7)), np.zeros((0, 7)), etichetta, pulite, 0.6),
                         {"finestre": 0})

    def test_accordo_lstm(self) -> None:
        etichetta = np.array([0, 0, 0, 4, 4, -1, -1])
        pulite = np.array([True, True, False, True, True, True, True])
        # Finestra 1: la seconda dice 2. Finestra 4: la prima dice 1. Finestra 5 (senza mano): la prima dà
        # un gesto sicuro (falso giudizio), la seconda "Nessun Gesto". Finestra 6: entrambe poco sicure.
        prima = _prob([0, 0, 0, 4, 1, 3, 0])
        seconda = _prob([0, 2, 0, 4, 4, 6, 0])
        prima[6], seconda[6] = _prob([0], 0.5)[0], _prob([0], 0.5)[0]
        a = ao.accordo_lstm(prima, seconda, etichetta, pulite, soglia=0.6)
        self.assertEqual(a["finestre"], 7)
        self.assertEqual(a["soglia"], 0.6)
        self.assertAlmostEqual(a["accordo_percento"], 100 * 4 / 7)
        self.assertAlmostEqual(a["accordo_percento_esercizi"], 100 * 2 / 4)   # finestre 0,1,3,4: uguali 0 e 3
        self.assertEqual(a["finestre_pulite_con_esercizio"], 4)
        self.assertAlmostEqual(a["accuratezza_prima_percento"], 75.0)         # 0,0,4,1 → 3 su 4
        self.assertAlmostEqual(a["accuratezza_seconda_percento"], 75.0)       # 0,2,4,4 → 3 su 4
        self.assertAlmostEqual(a["giudizio_giusto_prima_percento"], 75.0)     # tutte sicure (0,94)
        self.assertEqual(a["finestre_pulite_senza_mano"], 2)
        self.assertEqual(a["falsi_giudizi_senza_mano_prima_percento"], 50.0)   # il 3 sicuro sì, lo 0 a 0,5 no
        self.assertEqual(a["falsi_giudizi_senza_mano_seconda_percento"], 0.0)  # "Nessun Gesto" non è un falso
        self.assertEqual(a["accuratezza_per_esercizio"][4],
                         {"finestre": 2, "prima": 50.0, "seconda": 100.0, "prima_con_soglia": 50.0,
                          "seconda_con_soglia": 100.0})
        self.assertGreater(a["differenza_probabilita_max"], 0.9)

    def test_soglia_toglie_i_giudizi_incerti(self) -> None:
        etichetta, pulite = np.array([0, 0]), np.array([True, True])
        incerta = _prob([0, 0], 0.5)
        a = ao.accordo_lstm(incerta, incerta, etichetta, pulite, soglia=0.6)
        self.assertEqual(a["accuratezza_prima_percento"], 100.0)
        self.assertEqual(a["giudizio_giusto_prima_percento"], 0.0)        # giusto ma sotto soglia: il server tace
        self.assertEqual(a["accuratezza_per_esercizio"][0]["prima_con_soglia"], 0.0)


class TestStimaERiepilogo(unittest.TestCase):
    def test_stima_catena(self) -> None:
        mediapipe = np.array([30000.0, 8000.0, 8000.0, 8000.0])
        decodifica = np.full(4, 1000.0)
        presente = np.array([True, True, True, False])
        s = ao.stima_catena(mediapipe, decodifica, presente, 1, ao.CostantiCatena(1.9, 1.0, 0.5))
        self.assertEqual(s["immagini_con_mano"], 2)
        self.assertAlmostEqual(s["t4_t5_mediana_ms"], 10.0)
        self.assertAlmostEqual(s["t1_t11_mediana_ms"], 12.4)
        self.assertEqual(s["sotto_obiettivo_percento"], 100.0)
        self.assertEqual(s["costanti"]["gateway_ms"], 0.5)
        vuota = ao.stima_catena(mediapipe, decodifica, np.zeros(4, bool), 0, ao.CostantiCatena())
        self.assertNotIn("t1_t11_mediana_ms", vuota)

    def test_testo_riepilogo(self) -> None:
        etichette = _etichette()
        presente = np.ones(10, dtype=bool)
        costanti = ao.CostantiCatena()
        riepiloghi, catene = {}, {}
        for m, ms in (("immagine", 21000.0), ("video", 8000.0)):
            mediapipe = np.full(10, ms)
            riepiloghi[m] = ao.riepilogo_modalita(mediapipe, np.full(10, 1000.0), presente, etichette, 2)
            catene[m] = ao.stima_catena(mediapipe, np.full(10, 1000.0), presente, 2, costanti)
        confronto = ao.confronto_punti(np.zeros((10, 63)), np.zeros((10, 63)), presente, presente, 2)
        lstm = ao.accordo_lstm(_prob([0, 4, 3]), _prob([0, 4, 6]), np.array([0, 4, -1]), np.ones(3, bool), 0.6)
        testo = ao.testo_riepilogo("Titolo", ("immagine", "video"), riepiloghi, catene, confronto, lstm, ("nota 1",))
        self.assertIn("| immagini analizzate (dopo il riscaldamento) | 8 | 8 |", testo)
        self.assertIn("| 23.00 / 23.00 | 10.00 / 10.00 |", testo)    # t4→t5: MediaPipe + 1 decodifica + 1.0 altro
        self.assertIn("**25.40 / 25.40** | **12.40 / 12.40**", testo)  # t1→t11: + 1.9 rete + 0.5 gateway
        self.assertIn("| 0.0 | 100.0 |", testo)                       # sotto i 15 ms: nessuna / tutte
        self.assertIn("— / —", testo)                                 # senza mano: nessuna immagine → trattini
        self.assertIn("stesso gesto nel 100.0% delle 2 finestre dentro un solo esercizio", testo)
        self.assertIn("Falsi giudizi nelle 1 finestre senza mano: immagine 100.0%, video 0.0%", testo)
        self.assertIn("| 4 | 1 | 100.0 | 100.0 | 100.0 | 100.0 |", testo)
        self.assertIn("- nota 1", testo)
        self.assertIn("[ipotesi]", testo)


if __name__ == "__main__":
    unittest.main()
