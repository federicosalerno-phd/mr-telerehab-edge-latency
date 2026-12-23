"""Controllo: i moduli in comune sono identici a quelli del SERVER IA."""

from __future__ import annotations

import unittest
from pathlib import Path

_QUI = Path(__file__).resolve().parents[1]
_SERVER = _QUI.parent / "SERVER IA"
_IN_COMUNE = ("protocollo.py", "orologio.py", "registro_misure.py", "scena_mano.py")


@unittest.skipUnless(_SERVER.is_dir(), "cartella SERVER IA non presente (es. sul PC paziente)")
class TestCopieIdentiche(unittest.TestCase):
    def test_moduli_in_comune_identici(self) -> None:
        for nome in _IN_COMUNE:
            with self.subTest(file=nome):
                self.assertEqual((_QUI / nome).read_bytes(), (_SERVER / nome).read_bytes(),
                                 f"{nome} è diverso da quello del SERVER IA: va ricopiato")


if __name__ == "__main__":
    unittest.main()
