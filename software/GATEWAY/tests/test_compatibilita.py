"""Il programma deve girare anche sul gateway: Linux, Python 3.8 o più recente, solo libreria standard."""

from __future__ import annotations

import ast
import sys
import unittest
from pathlib import Path

_QUI = Path(__file__).resolve().parents[1]
_SERVER = _QUI.parent / "SERVER IA"
_MODULI = sorted(_QUI.glob("*.py"))
_LOCALI = {percorso.stem for percorso in _MODULI}


class TestCompatibilita(unittest.TestCase):
    def test_sintassi_di_python_3_8(self) -> None:
        for percorso in _MODULI:
            with self.subTest(file=percorso.name):
                ast.parse(percorso.read_text(encoding="utf-8"), filename=str(percorso), feature_version=(3, 8))

    @unittest.skipUnless(hasattr(sys, "stdlib_module_names"), "serve Python 3.10+ per l'elenco della libreria standard")
    def test_solo_libreria_standard(self) -> None:
        for percorso in _MODULI:
            albero = ast.parse(percorso.read_text(encoding="utf-8"))
            for nodo in ast.walk(albero):
                if isinstance(nodo, ast.Import):
                    nomi = [alias.name.split(".")[0] for alias in nodo.names]
                elif isinstance(nodo, ast.ImportFrom) and nodo.level == 0 and nodo.module:
                    nomi = [nodo.module.split(".")[0]]
                else:
                    continue
                for nome in nomi:
                    with self.subTest(file=percorso.name, modulo=nome):
                        self.assertTrue(nome in sys.stdlib_module_names or nome in _LOCALI,
                                        f"{percorso.name} importa {nome}, che sul gateway potrebbe mancare")

    def test_script_del_gateway_con_a_capo_linux(self) -> None:
        script = sorted(_QUI.glob("*.sh"))
        self.assertIn("cattura_gateway.sh", [s.name for s in script])
        for percorso in script:
            with self.subTest(script=percorso.name):
                self.assertNotIn(b"\r", percorso.read_bytes(),
                                 f"{percorso.name} ha gli a capo di Windows (CRLF): su Linux bash non lo esegue")

    @unittest.skipUnless(_SERVER.is_dir(), "cartella SERVER IA non presente (es. sul gateway)")
    def test_orologio_identico_a_quello_del_server(self) -> None:
        self.assertEqual((_QUI / "orologio.py").read_bytes(), (_SERVER / "orologio.py").read_bytes(),
                         "orologio.py è diverso da quello del SERVER IA: va ricopiato")


if __name__ == "__main__":
    unittest.main()
