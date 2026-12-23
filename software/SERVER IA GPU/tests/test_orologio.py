"""Controlli di orologio.py: l'orologio non torna indietro e ha risoluzione fine."""

from __future__ import annotations

import sys
import time
import unittest

from orologio import OrologioPreciso

_TOLLERANZA_DA_SISTEMA_NS = 50_000_000     # 50 ms: l'ora di sistema su Windows scatta di ~15,6 ms
_RISOLUZIONE_MINIMA_NS = 100_000           # 0,1 ms


class TestOrologio(unittest.TestCase):
    def setUp(self) -> None:
        self.orologio = OrologioPreciso()

    def test_non_torna_mai_indietro(self) -> None:
        letture = [self.orologio.ora_ns() for _ in range(20_000)]
        self.assertTrue(all(b >= a for a, b in zip(letture, letture[1:])))

    def test_vicino_all_ora_di_sistema(self) -> None:
        self.assertLess(abs(self.orologio.ora_ns() - time.time_ns()), _TOLLERANZA_DA_SISTEMA_NS)

    def test_risoluzione_fine(self) -> None:
        letture = [self.orologio.ora_ns() for _ in range(20_000)]
        salti = [b - a for a, b in zip(letture, letture[1:]) if b > a]
        self.assertTrue(salti)
        self.assertLess(min(salti), _RISOLUZIONE_MINIMA_NS)

    def test_info_completa(self) -> None:
        info = self.orologio.info()
        for chiave in ("metodo", "passo_sistema_ns", "python", "sistema"):
            self.assertIn(chiave, info)

    @unittest.skipUnless(sys.platform == "win32", "solo su Windows")
    def test_su_windows_usa_la_funzione_precisa(self) -> None:
        self.assertEqual(self.orologio.info()["metodo"], "GetSystemTimePreciseAsFileTime")


if __name__ == "__main__":
    unittest.main()
