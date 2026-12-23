"""Controlli di grafici_report.py (e schema_misure.py): scomposizione dei tratti e grafici scritti."""

from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path
from typing import Any, Dict, Optional

from latenza_percepita import FILE_LATENZA, fascia
from grafici_report import (
    FILE_BARRE, FILE_IMPILATE, FILE_NETEM, FILE_SCHEMA, FILE_SERVER, MISURE_BARRE, con_perdita, disegna_grafici,
    etichetta_barra, scomposizione,
)

_MATPLOTLIB = importlib.util.find_spec("matplotlib") is not None


def _valori() -> Dict[str, list]:
    """Tempi in µs di due frame: medie facili da controllare."""
    return {"frame.rete_lato_paziente_us": [1000, 3000], "frame.gateway_andata_us": [100, 100],
            "frame.rete_lato_server_us": [800, 1200], "frame.server_us": [20000, 30000],
            "frame.gateway_ritorno_us": [40, 60], "frame.totale_us": [21940, 34360],
            "visore.stima_mostrato_us": [31940, 44360], "giudizi.server_us": [50000]}


def _scenario(nome: str, mediana: float, perdita: float = 0.0) -> Dict[str, Any]:
    misure = {chiave: {"n": 2, "mediana_ms": mediana, "p95_ms": mediana * 1.2}
              for chiave in [c for c, _ in MISURE_BARRE] + ["visore_arrivata"]}
    return {"nome": nome, "misure": misure, "scomposizione": scomposizione(_valori()),
            "perdita": {"impostata_pct": {"ens1": perdita, "eno1": perdita}},
            "server": {"medie_ms": {"attesa": 0.1, "decodifica": 1.0, "mediapipe": 25.0, "scena": 0.5, "mano": 26.7,
                                    "prima_lstm": 27.0, "lstm": 22.0, "giudizio": 50.0}}}


class TestScomposizione(unittest.TestCase):
    def test_medie_dei_tratti(self) -> None:
        tratti = {t["tratto"]: t for t in scomposizione(_valori())["grafica"]}
        self.assertEqual(tratti["t1 → t2  PC → GW"]["media_ms"], 1.0)               # metà del giro medio (2 ms)
        self.assertEqual(tratti["t3 → t4  GW → server"]["media_ms"], 0.5)
        self.assertEqual(tratti["t4 → t5  server"]["media_ms"], 25.0)
        self.assertEqual(tratti["t11 → mano applicata nel visore"]["media_ms"], 10.0)  # 38,15 − 28,15 ms
        self.assertTrue(tratti["t1 → t2  PC → GW"]["stima"] and not tratti["t2 → t3  dentro il GW"]["stima"])
        somma = sum(t["media_ms"] for nome, t in tratti.items() if "visore" not in nome)
        self.assertAlmostEqual(somma, 28.15)                                          # = media di t1 → t11
        neurale = {t["tratto"]: t["media_ms"] for t in scomposizione(_valori())["rete_neurale"]}
        self.assertEqual((neurale["t4 → t6  server"], neurale["t2 → t3  dentro il GW"]), (50.0, None))

    def test_etichetta_rete_senza_gw(self) -> None:
        rete = dict(MISURE_BARRE)["rete_gateway"]
        senza = [{"solo_pc": True}, {"solo_pc": True}]
        self.assertEqual(etichetta_barra("rete_gateway", rete, senza), "rete PC ↔ server: (t11 − t1) − (t5 − t4)")
        self.assertEqual(etichetta_barra("rete_gateway", rete, senza + [{}]), rete)       # c'è anche il GW
        self.assertEqual(etichetta_barra("rete_gateway", rete, []), rete)
        self.assertEqual(etichetta_barra("totale_mano", "x", senza), "x")

    def test_fasce_del_prof(self) -> None:
        self.assertEqual([fascia(v) for v in (None, 0.0, 49.99, 50.0, 99.9, 100.0, 149.9, 150.0, 747.0)],
                         ["—", "inavvertibile", "inavvertibile", "avvertibile, usabile", "avvertibile, usabile",
                          "utilizzo difficoltoso", "utilizzo difficoltoso", "inutilizzabile", "inutilizzabile"])

    def test_con_perdita(self) -> None:
        self.assertTrue(con_perdita(_scenario("p", 700, 1.0)))
        self.assertFalse(con_perdita(_scenario("n", 30)))
        self.assertFalse(con_perdita({"nome": "x"}))


@unittest.skipUnless(_MATPLOTLIB, "matplotlib non installato")
class TestDisegni(unittest.TestCase):
    def setUp(self) -> None:
        cartella = tempfile.TemporaryDirectory()
        self.addCleanup(cartella.cleanup)
        self.base = Path(cartella.name)

    def _dati(self, controlli: Optional[list] = None) -> Dict[str, Any]:
        return {"scenari": [_scenario("normale", 31), _scenario("ritardo10", 51), _scenario("perdita1", 745, 1.0)],
                "controlli": controlli if controlli is not None else [
                    {"scenario": "ritardo10", "chiave": "rete_gateway", "tipo": "ritardo", "atteso_ms": 20.0,
                     "crescita_ms": 19.9},
                    {"scenario": "perdita1", "chiave": "rete_gateway", "tipo": "ritardo", "atteso_ms": 100.0,
                     "crescita_ms": 719.0}]}

    def test_tutti_i_grafici(self) -> None:
        scritti, nota = disegna_grafici(self.base, self._dati())
        self.assertEqual(scritti, [FILE_SCHEMA, FILE_LATENZA, FILE_BARRE, FILE_IMPILATE, FILE_SERVER, FILE_NETEM])
        self.assertIsNone(nota)
        for nome in scritti:
            self.assertGreater((self.base / nome).stat().st_size, 10_000, nome)

    def test_senza_dati_resta_lo_schema(self) -> None:
        scritti, nota = disegna_grafici(self.base, {"scenari": [], "controlli": []})
        self.assertEqual((scritti, nota), ([FILE_SCHEMA], None))

    def test_un_grafico_rotto_non_ferma_gli_altri(self) -> None:
        dati = self._dati(controlli=[{"scenario": "ritardo10", "tipo": "ritardo", "crescita_ms": 1.0}])   # senza chiavi
        with self.assertLogs("grafici", level="ERROR"):
            scritti, nota = disegna_grafici(self.base, dati)
        self.assertEqual(scritti, [FILE_SCHEMA, FILE_LATENZA, FILE_BARRE, FILE_IMPILATE, FILE_SERVER])
        self.assertIn(f"{FILE_NETEM} non riuscito (KeyError", nota)


if __name__ == "__main__":
    unittest.main()
