"""Controlli di mano_finta.py: mano costruita bene, giudizi finti, prova completa con il finto visore."""

from __future__ import annotations

import json
import tempfile
import threading
import unittest
from pathlib import Path
from typing import Any

import numpy as np

from finto_visore import FintoVisore
from mano_finta import ConfigManoFinta, esegui, giudizio_al_tempo, mano_sana, ossa_al_tempo
from orologio import OrologioPreciso
from protocollo import ESITO_NESSUNO


class TestManoSintetica(unittest.TestCase):
    def test_forma_e_centro(self) -> None:
        punti = mano_sana("sinistra", 0.3, 10.0)
        self.assertEqual(punti.shape, (21, 3))
        np.testing.assert_allclose(punti.mean(axis=0), 0.0, atol=1e-12)

    def test_pollice_dal_lato_giusto(self) -> None:
        # palmo in giù e dita in avanti: la sinistra ha il pollice a destra (+x), la destra a sinistra
        sinistra, destra = mano_sana("sinistra", 0.0, 0.0), mano_sana("destra", 0.0, 0.0)
        self.assertGreater(sinistra[4, 0], sinistra[20, 0])
        self.assertLess(destra[4, 0], destra[20, 0])
        np.testing.assert_allclose(destra, sinistra * np.array([-1.0, 1.0, 1.0]), atol=1e-12)

    def test_pugno_piega_le_dita_verso_il_palmo(self) -> None:
        aperta, chiusa = mano_sana("sinistra", 0.0, 0.0), mano_sana("sinistra", 1.0, 0.0)
        for punta in (8, 12, 16, 20):
            with self.subTest(punta=punta):
                # palmo in giù: chiudendo, la punta scende (y) e torna indietro (z) rispetto alla nocca
                self.assertLess(chiusa[punta, 1] - chiusa[punta - 3, 1], aperta[punta, 1] - aperta[punta - 3, 1] - 0.02)
                self.assertLess(chiusa[punta, 2] - chiusa[punta - 3, 2], aperta[punta, 2] - aperta[punta - 3, 2])

    def test_ossa_valide_in_ogni_istante(self) -> None:
        for t_s in np.linspace(0.0, 8.0, 17):
            with self.subTest(t_s=float(t_s)):
                ossa = ossa_al_tempo(float(t_s), "destra", "pugno")
                self.assertEqual(ossa.shape, (20, 7))
                self.assertTrue(np.all(np.isfinite(ossa)))
                np.testing.assert_allclose(np.linalg.norm(ossa[:, 3:], axis=1), 1.0, atol=1e-5)

    def test_mano_ferma_non_cambia(self) -> None:
        np.testing.assert_array_equal(ossa_al_tempo(0.0, "sinistra", "fermo"), ossa_al_tempo(5.3, "sinistra", "fermo"))


class TestGiudiziFinti(unittest.TestCase):
    def test_pausa_dopo_il_cambio_poi_esiti_alterni(self) -> None:
        self.assertEqual(giudizio_al_tempo(0.5, 10.0), (0, 6, ESITO_NESSUNO))
        self.assertEqual(giudizio_al_tempo(2.5, 10.0), (0, 0, 1))
        self.assertEqual(giudizio_al_tempo(4.5, 10.0), (0, 1, 0))
        self.assertEqual(giudizio_al_tempo(10.5, 10.0)[2], ESITO_NESSUNO)
        self.assertEqual(giudizio_al_tempo(10.5, 10.0)[0], 1)
        self.assertEqual(giudizio_al_tempo(61.0, 10.0)[0], 0)          # dopo il sesto esercizio si ricomincia


class TestConfig(unittest.TestCase):
    def test_valori_sbagliati(self) -> None:
        errati: list[dict[str, Any]] = [
            {"visore": "visore.local"}, {"fps": 0}, {"secondi": 0}, {"porta_mano": 6000, "porta_giudizio": 6000},
            {"mano_sana": "entrambe"}, {"movimento": "salto"}, {"durata_esercizio_s": 1.0}, {"nome_prova": "a b"},
        ]
        for valori in errati:
            with self.subTest(valori=valori), self.assertRaises(ValueError):
                ConfigManoFinta(**{"visore": "127.0.0.1", **valori})


class TestProvaCompleta(unittest.TestCase):
    def test_con_il_finto_visore(self) -> None:
        visore = FintoVisore("127.0.0.1", 0, 0, 0.002, True, OrologioPreciso())
        fermo = threading.Event()
        thread = threading.Thread(target=visore.gira, args=(fermo,), daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as cartella:
                cfg = ConfigManoFinta(visore="127.0.0.1", porta_mano=visore.porte[0], porta_giudizio=visore.porte[1],
                                      secondi=1.0, nome_prova="test", cartella_misure=Path(cartella))
                riepilogo = esegui(cfg)
                cartelle = list(Path(cartella).iterdir())
                self.assertEqual(len(cartelle), 1)
                info = json.loads((cartelle[0] / "run_info.json").read_text(encoding="utf-8"))
                righe = (cartelle[0] / "paziente_ricevute.csv").read_text(encoding="utf-8").splitlines()
        finally:
            fermo.set()
            thread.join(2.0)
            visore.chiudi()
        spediti = riepilogo["spediti"]
        self.assertGreaterEqual(spediti["mano"], 25)                      # 30 se il PC non resta indietro
        self.assertLessEqual(spediti["mano"] + riepilogo["turni_saltati"], 30)      # mai più dei turni di 1 s
        self.assertEqual(riepilogo["ricevute"], spediti)                  # una ricevuta per messaggio
        self.assertEqual(riepilogo["ricevute_non_abbinate"], 0)
        self.assertEqual(riepilogo["ricevute_non_mostrate"], {"mano": 0, "giudizio": 0})
        self.assertGreater(riepilogo["tempi_us"]["visore_mostrato_mano_us"]["mediana"], 2000)   # 2 ms finti
        self.assertEqual(info["riepilogo"]["spediti"], spediti)
        self.assertEqual(len(righe), 1 + spediti["mano"] + spediti["giudizio"])


if __name__ == "__main__":
    unittest.main()
