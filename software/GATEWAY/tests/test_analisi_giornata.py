"""Controlli di prove_giornata.py e analisi_giornata.py con una giornata finta."""

from __future__ import annotations

import csv
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any, Dict, List
from unittest import mock

import analisi_giornata
from analisi_giornata import ConfigGiornata, analizza_giornata, da_riga_di_comando
from messaggi_finti import scrivi_prova_finta
from prove_giornata import Prova, leggi_contorno, motivo_esclusione, trova_prove

_GIORNO = "20261023"
_NETEM = ("delay 10ms", "delay 10ms")


def _righe(percorso: Path) -> List[Dict[str, str]]:
    with percorso.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


class _ConCartelle(unittest.TestCase):
    def setUp(self) -> None:
        cartella = tempfile.TemporaryDirectory()
        self.addCleanup(cartella.cleanup)
        self.base = Path(cartella.name)
        self.catture, self.pc = self.base / "catture", self.base / "pc"
        self.catture.mkdir()
        self.pc.mkdir()

    def _giornata(self, **opzioni: Any) -> Path:
        return analizza_giornata(ConfigGiornata(self.catture, self.pc, _GIORNO, cartella_misure=self.base / "misure",
                                                **opzioni))


class TestGiornataFinta(_ConCartelle):
    def setUp(self) -> None:
        super().setUp()
        for nome, ora, opzioni in (
            ("normale_01", "100000", {"andata_gateway_us": 50}),
            ("normale_02", "100500", {"andata_gateway_us": 70}),
            ("A_01", "110000", {"andata_gateway_us": 10_050, "netem": _NETEM}),
            ("A_02", "110500", {"andata_gateway_us": 10_050, "netem": _NETEM, "persi": 5}),
            ("A_03", "111000", {"netem": ("delay 10ms", "")}),                 # netem tolto durante la prova
            ("B_01", "120000", {"motivo_fine": "server"}),                     # il server ha chiuso prima
        ):
            scrivi_prova_finta(self.catture, self.pc, nome, f"{_GIORNO}_{ora}", **opzioni)
        scrivi_prova_finta(self.catture, self.pc, "ieri_01", "20261022_150000")             # un altro giorno
        scrivi_prova_finta(self.catture, self.pc, "orfana_01", f"{_GIORNO}_130000", scrivi_pc=False)
        scrivi_prova_finta(self.catture, self.pc, "sola_01", f"{_GIORNO}_140000", scrivi_catture=False)

    def test_giornata_completa(self) -> None:
        cartella = self._giornata()
        prove = {r["prova"]: r for r in _righe(cartella / "riepilogo_prove.csv")}
        self.assertEqual(set(prove), {"normale_01", "normale_02", "A_01", "A_02", "A_03", "B_01", "orfana_01"})
        self.assertEqual({nome for nome, r in prove.items() if r["valida"] == "1"}, {"normale_01", "normale_02", "A_01"})
        self.assertIn("perso pacchetti", prove["A_02"]["esclusione"])
        self.assertIn("regole di rete", prove["A_03"]["esclusione"])
        self.assertIn("server", prove["B_01"]["esclusione"])
        self.assertIn("PC paziente", prove["orfana_01"]["esclusione"])
        self.assertEqual((prove["A_02"]["persi_lato_paziente"], prove["normale_01"]["frame_abbinati"]), ("5", "3"))

        scenari = {r["scenario"]: r for r in _righe(cartella / "riepilogo_scenari.csv")}
        self.assertEqual(list(scenari), ["normale", "A", "B", "orfana"])          # in ordine di ora
        normale = scenari["normale"]
        self.assertEqual([normale[c] for c in ("prove_totali", "prove_valide", "prove_usate", "regole_di_rete")],
                         ["2", "2", "2", ""])
        self.assertEqual((normale["gateway_andata_n"], normale["visore_rete_n"]), ("6", "6"))
        self.assertEqual(float(normale["gateway_andata_mediana_ms"]), 0.06)     # frame da 50 e da 70 µs insieme
        self.assertEqual((float(normale["gateway_andata_mediana_min_ms"]),
                          float(normale["gateway_andata_mediana_max_ms"])), (0.05, 0.07))
        self.assertEqual(float(normale["gateway_ritorno_mano_mediana_ms"]), 0.04)
        scenario_a = scenari["A"]
        self.assertEqual([scenario_a[c] for c in ("prove_totali", "prove_valide", "prove_usate")], ["3", "1", "1"])
        self.assertEqual(scenario_a["regole_di_rete"], "netem dev ens1 root limit 1000 delay 10ms")
        self.assertEqual(float(scenario_a["gateway_andata_mediana_ms"]), 10.05)
        scenario_b = scenari["B"]
        self.assertEqual((scenario_b["prove_usate"], scenario_b["regole_di_rete"], scenario_b["totale_mano_mediana_ms"]),
                         ("0", "—", ""))

        testo = (cartella / "riepilogo.md").read_text(encoding="utf-8")
        self.assertIn("solo le prove valide", testo)
        self.assertIn("| Misura | normale | A | B | orfana |", testo)
        self.assertIn("| prove usate (valide su totali) | 2 (2 su 2) | 1 (1 su 3) | 0 (0 su 1) | 0 (0 su 1) |", testo)
        self.assertIn("| gateway, andata FRAME (t3 − t2) | 0,060 / 0,070 | 10,05 / 10,05 | — | — |", testo)
        self.assertIn("cartella del PC senza catture del gateway: sola_01_paziente_20261023_140000", testo)
        info = json.loads((cartella / "riepilogo.json").read_text(encoding="utf-8"))
        self.assertEqual([Path(p).name for p in info["cartelle_pc_senza_catture"]], ["sola_01_paziente_20261023_140000"])
        self.assertEqual(len(list(cartella.glob("*_gateway_*"))), 7)            # i risultati completi di ogni prova

    def test_includi_tutte_e_regole_diverse_nello_stesso_scenario(self) -> None:
        scrivi_prova_finta(self.catture, self.pc, "A_04", f"{_GIORNO}_111500", netem=("delay 20ms", "delay 20ms"))
        cartella = self._giornata(includi_tutte=True)
        scenari = {r["scenario"]: r for r in _righe(cartella / "riepilogo_scenari.csv")}
        self.assertEqual([scenari["A"][c] for c in ("prove_totali", "prove_valide", "prove_usate")], ["4", "2", "4"])
        self.assertIn(" || ", scenari["A"]["regole_di_rete"])
        testo = (cartella / "riepilogo.md").read_text(encoding="utf-8")
        self.assertIn("anche quelle che non valgono", testo)
        self.assertIn("regole di rete diverse da una prova all'altra", testo)

    def test_nessuna_prova_e_parametri_sbagliati(self) -> None:
        with self.assertRaises(ValueError):
            analizza_giornata(ConfigGiornata(self.catture, self.pc, "20200101", cartella_misure=self.base / "m"))
        with self.assertRaises(SystemExit):
            da_riga_di_comando(["--catture", str(self.catture), "--paziente", str(self.pc), "--data", "23-10-2026"])
        with self.assertRaises(ValueError):
            ConfigGiornata(self.base / "non_esiste", self.pc)
        with self.assertRaises(ValueError):
            ConfigGiornata(self.catture, self.base / "non_esiste")


class TestJitterGiornata(_ConCartelle):
    def test_jitter_per_scenario_dentro_ogni_prova(self) -> None:
        scrivi_prova_finta(self.catture, self.pc, "J_01", f"{_GIORNO}_100000", scosse_us=(0, 100, 0))
        scrivi_prova_finta(self.catture, self.pc, "J_02", f"{_GIORNO}_100500", scosse_us=(0, 300, 0))
        cartella = self._giornata()
        [scenario] = _righe(cartella / "riepilogo_scenari.csv")
        self.assertEqual(scenario["jitter_gateway_andata_coppie"], "4")      # 2 per prova, nessuna a cavallo
        self.assertEqual((float(scenario["jitter_gateway_andata_medio_ms"]),
                          float(scenario["jitter_gateway_andata_p95_ms"])), (0.2, 0.3))
        self.assertEqual(float(scenario["jitter_totale_mano_medio_ms"]), 0.2)   # lo scossone arriva fino al PC
        self.assertEqual(float(scenario["jitter_gateway_server_medio_ms"]), 0.0)
        prove = {r["prova"]: r for r in _righe(cartella / "riepilogo_prove.csv")}
        self.assertEqual(float(prove["J_01"]["jitter_gateway_andata_medio_ms"]), 0.1)
        testo = (cartella / "riepilogo.md").read_text(encoding="utf-8")
        self.assertIn("## Jitter", testo)
        self.assertIn("| gateway, andata FRAME (t3 − t2) | 0,200 / 0,300 |", testo)


class TestAbbinamento(_ConCartelle):
    def test_stesso_nome_due_volte(self) -> None:
        for ora in ("093000", "090000"):
            scrivi_prova_finta(self.catture, self.pc, "doppia_01", f"{_GIORNO}_{ora}")
        prove, orfane, note = trova_prove(self.catture, self.pc, 8765)
        self.assertEqual([(p.catture.name, p.paziente.name if p.paziente else None) for p in prove],
                         [("doppia_01_gateway_20261023_090000", "doppia_01_paziente_20261023_090000"),
                          ("doppia_01_gateway_20261023_093000", "doppia_01_paziente_20261023_093000")])
        self.assertEqual(orfane, [])
        self.assertEqual(len(note), 1)

    def test_prova_rifatta_con_lo_stesso_nome(self) -> None:
        # Primo tentativo: il PC non si è collegato (nessuna sua cartella, cattura vuota). Poi la prova rifatta.
        scrivi_prova_finta(self.catture, self.pc, "R_01", f"{_GIORNO}_090000", frame_n=0, scrivi_pc=False)
        scrivi_prova_finta(self.catture, self.pc, "R_01", f"{_GIORNO}_090500")
        prove = {r["catture"]: r for r in _righe(self._giornata() / "riepilogo_prove.csv")}
        rifatta = prove["R_01_gateway_20261023_090500"]
        self.assertEqual((rifatta["paziente"], rifatta["valida"]), ("R_01_paziente_20261023_090500", "1"))
        self.assertIn("PC paziente", prove["R_01_gateway_20261023_090000"]["esclusione"])

    def test_cartella_del_pc_di_un_altra_prova(self) -> None:
        scrivi_prova_finta(self.catture, self.pc, "X_01", f"{_GIORNO}_100000", scrivi_pc=False)
        scrivi_prova_finta(self.catture, self.pc, "X_01", f"{_GIORNO}_103000", scrivi_catture=False)
        [riga] = _righe(self._giornata() / "riepilogo_prove.csv")
        self.assertEqual(riga["valida"], "0")
        self.assertIn("non è di questa prova", riga["esclusione"])

    def test_scenario_dal_nome(self) -> None:
        for nome, scenario in (("normale_01", "normale"), ("A_3", "A"), ("verifica", "verifica"),
                               ("lab_rete_normale_12", "lab_rete_normale")):
            with self.subTest(nome=nome):
                self.assertEqual(Prova(nome, Path("."), None).scenario, scenario)


class TestProveRovinate(_ConCartelle):
    def test_file_rovinati_mancanti_e_isolamento(self) -> None:
        scrivi_prova_finta(self.catture, self.pc, "buona_01", f"{_GIORNO}_100000", frame_n=20)
        scrivi_prova_finta(self.catture, self.pc, "fermata_01", f"{_GIORNO}_100100", tcpdump="senza_conteggi")
        scrivi_prova_finta(self.catture, self.pc, "script_01", f"{_GIORNO}_100200", stato="senza_dopo")
        scrivi_prova_finta(self.catture, self.pc, "finta_01", f"{_GIORNO}_100300", tcpdump="assente", stato="assente")
        scrivi_prova_finta(self.catture, self.pc, "rotta_01", f"{_GIORNO}_100400")
        scrivi_prova_finta(self.catture, self.pc, "nulla_01", f"{_GIORNO}_100500")
        (self.pc / f"nulla_01_paziente_{_GIORNO}_100500" / "run_info.json").write_text('{"riepilogo": null}',
                                                                                         encoding="utf-8")
        messaggi = self.pc / f"buona_01_paziente_{_GIORNO}_100000" / "paziente_messaggi.csv"
        messaggi.write_text(messaggi.read_text(encoding="utf-8")[:-15], encoding="utf-8")   # ultima riga a metà
        vera = analisi_giornata.analizza

        def analizza_che_si_rompe(cfg: Any) -> Path:
            if cfg.nome_prova == "rotta_01":
                raise RuntimeError("file rovinato")
            return vera(cfg)

        with mock.patch.object(analisi_giornata, "analizza", side_effect=analizza_che_si_rompe), \
                self.assertLogs("giornata", level="ERROR"):
            cartella = self._giornata()
        prove = {r["prova"]: r for r in _righe(cartella / "riepilogo_prove.csv")}
        self.assertEqual(prove["buona_01"]["valida"], "1")
        self.assertIn("conteggi finali", prove["fermata_01"]["esclusione"])
        self.assertIn("'dopo'", prove["script_01"]["esclusione"])
        self.assertEqual((prove["finta_01"]["valida"], prove["finta_01"]["regole_di_rete"]), ("1", "?"))
        self.assertIn("RuntimeError", prove["rotta_01"]["esclusione"])
        self.assertIn("finita prima", prove["nulla_01"]["esclusione"])
        testo = (cartella / "riepilogo.md").read_text(encoding="utf-8")
        self.assertIn("finta_01: mancano tcpdump_lato_paziente.txt", testo)

    def test_regole_di_rete_prima_e_dopo(self) -> None:
        riepilogo = {"messaggi": {"mano": {"abbinati": 3}, "frame": {"abbinati": 3}}, "arrivi_dal_pc_paziente": {"t11": 3}}
        for nome, dopo, cambiate in (
            ("seed_01", "qdisc netem 8001: dev ens1 root refcnt 2 limit 1000 delay 10ms seed 999", False),
            ("rimessa_01", "qdisc netem 8002: dev ens1 root refcnt 2 limit 1000 delay 10ms seed 456", True),
        ):
            with self.subTest(prova=nome):
                scrivi_prova_finta(self.catture, self.pc, nome, f"{_GIORNO}_100000")
                cattura = self.catture / f"{nome}_gateway_{_GIORNO}_100000"
                (cattura / "stato_gateway.txt").write_text(
                    "### prima: x\nqdisc netem 8001: dev ens1 root refcnt 2 limit 1000 delay 10ms seed 123\n"
                    f"### dopo: y\n{dopo}\n", encoding="utf-8")
                prova = Prova(nome, cattura, self.pc / f"{nome}_paziente_{_GIORNO}_100000")
                motivo = motivo_esclusione(prova, leggi_contorno(prova), riepilogo)
                self.assertEqual("regole di rete" in motivo, cambiate)

    def test_code_e_filtri_scheda_per_scheda_non_si_contano_due_volte(self) -> None:
        # stato_gateway.txt dal 04/11: dopo "tc -s qdisc show" le code e i filtri di ens1 ed eno1, uno per uno
        scrivi_prova_finta(self.catture, self.pc, "filtri_01", f"{_GIORNO}_100000")
        cattura = self.catture / f"filtri_01_gateway_{_GIORNO}_100000"
        per_scheda = ("### tc qdisc show dev ens1\nqdisc prio 1: root refcnt 2 bands 3\n"
                      "qdisc netem 30: parent 1:3 limit 100000 delay 10ms rate 10Gbit\n"
                      "### tc filter show dev ens1\nfilter parent 1: protocol ip pref 2 u32 chain 0\n"
                      "  match 0000223d/0000ffff at 20\n### tc qdisc show dev eno1\nqdisc fq_codel 0: root refcnt 2\n")
        tc = ("### tc -s qdisc show\nqdisc netem 30: dev ens1 parent 1:3 limit 100000 delay 10ms rate 10Gbit\n"
              " Sent 10 bytes 1 pkt (dropped 0, overlimits 0 requeues 0)\n")
        (cattura / "stato_gateway.txt").write_text(f"### prima: x\n{tc}{per_scheda}### dopo: y\n{tc}{per_scheda}",
                                                   encoding="utf-8")
        contorno = leggi_contorno(Prova("filtri_01", cattura, self.pc / f"filtri_01_paziente_{_GIORNO}_100000"))
        self.assertEqual(contorno.code_prima, ["qdisc netem 30: dev ens1 parent 1:3 limit 100000 delay 10ms rate 10Gbit"])
        self.assertEqual(contorno.code_prima, contorno.code_dopo)


if __name__ == "__main__":
    unittest.main()
