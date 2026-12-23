"""Controlli di controlla_webcam.py: giudizio sul ritmo della webcam."""

from __future__ import annotations

import unittest

from controlla_webcam import giudica_ritmo, statistiche_ritmo


class TestGiudizioRitmo(unittest.TestCase):
    def test_trenta_va_bene(self) -> None:
        self.assertTrue(giudica_ritmo(29.5, 30.0)[0])

    def test_quindici_troppo_lenta(self) -> None:
        va_bene, frase = giudica_ritmo(15.0, 30.0)
        self.assertFalse(va_bene)
        self.assertIn("TROPPO LENTA", frase)

    def test_sessanta_va_bene_ma_si_salta(self) -> None:
        va_bene, frase = giudica_ritmo(60.0, 30.0)
        self.assertTrue(va_bene)
        self.assertIn("al massimo 30", frase)

    def test_statistiche(self) -> None:
        istanti = [numero / 30 for numero in range(91)]
        risultato = statistiche_ritmo(istanti)
        self.assertIsNotNone(risultato)
        assert risultato is not None
        self.assertAlmostEqual(risultato["fps"], 30.0)
        self.assertAlmostEqual(risultato["intervallo_mediana_ms"], 33.333, places=2)
        self.assertIsNone(statistiche_ritmo([0.0, 0.1]))


if __name__ == "__main__":
    unittest.main()
