"""Controlli di tabella_risultati.py: statistiche, giornata finta con il gateway, prove del solo PC, modello."""

from __future__ import annotations

import csv
import json
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
from typing import Dict, List, Tuple

import tabella_risultati
from analisi_giornata import ConfigGiornata, analizza_giornata
from messaggi_finti import scrivi_prova_finta
from tabella_risultati import VOCI_GATEWAY, VOCI_PC, statistiche_ms

_GIORNO = "20261023"
_MS = 1_000_000


def _righe(percorso: Path) -> List[Dict[str, str]]:
    with percorso.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def _riga(righe: List[Dict[str, str]], scenario: str, inizio_tratta: str) -> Dict[str, str]:
    trovate = [r for r in righe if r["scenario"] == scenario and r["tratta"].startswith(inizio_tratta)]
    if len(trovate) != 1:
        raise AssertionError(f"{len(trovate)} righe per {scenario} / {inizio_tratta}")
    return trovate[0]


class TestStatistiche(unittest.TestCase):
    def test_valori_noti(self) -> None:
        self.assertEqual(statistiche_ms([1000, 2000, 3000, 4000]),
                         {"numero_campioni": 4, "media_ms": 2.5, "mediana_ms": 2.5, "dev_std_ms": 1.291,
                          "p95_ms": 3.85})

    def test_meta_del_giro(self) -> None:
        self.assertEqual(statistiche_ms([1000, 2000, 3000, 4000], 0.5),
                         {"numero_campioni": 4, "media_ms": 1.25, "mediana_ms": 1.25, "dev_std_ms": 0.645,
                          "p95_ms": 1.925})

    def test_pochi_valori(self) -> None:
        self.assertEqual(statistiche_ms([]), {"numero_campioni": 0, "media_ms": "", "mediana_ms": "",
                                              "dev_std_ms": "", "p95_ms": ""})
        self.assertEqual(statistiche_ms([1500])["dev_std_ms"], "")      # con un valore solo non c'è


class _ConCartelle(unittest.TestCase):
    def setUp(self) -> None:
        cartella = tempfile.TemporaryDirectory()
        self.addCleanup(cartella.cleanup)
        self.base = Path(cartella.name)
        self.catture, self.pc = self.base / "catture", self.base / "pc"
        self.catture.mkdir()
        self.pc.mkdir()


class TestConGateway(_ConCartelle):
    """Prove finte di messaggi_finti: t2-t1 = 1 ms, t4-t3 = 0,5, t5-t4 = 14, t6-t4 = 30, t7-t5 = t8-t6 = 0,3,
    t11-t9 = t12-t10 = 0,5 ms; gateway andata 50 o 70 µs, ritorno 40 µs; 3 frame per prova."""

    def setUp(self) -> None:
        super().setUp()
        scrivi_prova_finta(self.catture, self.pc, "normale_01", f"{_GIORNO}_100000", andata_gateway_us=50)
        scrivi_prova_finta(self.catture, self.pc, "normale_02", f"{_GIORNO}_100500", andata_gateway_us=70)
        scrivi_prova_finta(self.catture, self.pc, "B_01", f"{_GIORNO}_120000", motivo_fine="server")
        self.giornata = analizza_giornata(ConfigGiornata(self.catture, self.pc, _GIORNO,
                                                         cartella_misure=self.base / "misure"))

    def _tabella(self, *altri: str) -> List[Dict[str, str]]:
        return _righe(tabella_risultati.main(["--giornata", str(self.giornata), *altri]))

    def test_tempi_della_catena(self) -> None:
        righe = self._tabella()
        self.assertEqual(len(righe), 2 * len(VOCI_GATEWAY))          # scenari "B" e "normale"
        attesi = {                         # inizio della tratta → (campioni, media ms, mediana ms)
            "t1 → t2": ("6", "0.75", "0.75"),         # metà del giro PC ↔ gateway: (1 + 0,5) / 2
            "t2 → t3": ("6", "0.06", "0.06"),         # 50 e 70 µs
            "t3 → t4": ("6", "0.4", "0.4"),           # metà di (0,5 + 0,3)
            "t4 → t5": ("6", "14.0", "14.0"),
            "t4 → t6": ("6", "30.0", "30.0"),
            "t7 → t9": ("6", "0.04", "0.04"),
            "t9 → t11": ("6", "0.75", "0.75"),
            "t1 → t11": ("6", "16.4", "16.4"),        # 16,39 e 16,41 ms
            "t1 → t12": ("6", "32.4", "32.4"),
            "giro PC ↔ gateway": ("6", "1.5", "1.5"),
            "giro gateway ↔ server": ("6", "0.8", "0.8"),
            "giro PC ↔ visore": ("6", "0.801", "0.801"),   # ricevute 800, 801, 802 µs in ogni prova
        }
        for tratta, (n, media, mediana) in attesi.items():
            with self.subTest(tratta=tratta):
                riga = _riga(righe, "normale", tratta)
                self.assertEqual((riga["numero_campioni"], riga["media_ms"], riga["mediana_ms"]), (n, media, mediana))
        self.assertEqual(_riga(righe, "normale", "t2 → t3")["dev_std_ms"], "0.011")
        self.assertIn("stima", _riga(righe, "normale", "t1 → t2")["note"])
        self.assertTrue(_riga(righe, "normale", "t2 → t3")["note"].startswith("esatto"))

    def test_prova_esclusa_e_includi_tutte(self) -> None:
        riga = _riga(self._tabella(), "B", "t1 → t11")
        self.assertEqual(riga["numero_campioni"], "0")
        self.assertTrue(riga["note"].startswith("non misurato"))
        testo = (self.giornata / tabella_risultati.FILE_MD).read_text(encoding="utf-8")
        self.assertIn("## Scenario `normale`", testo)
        self.assertRegex(testo, r"Prove escluse:\n- B_01_gateway_\d{8}_\d{6}: prova finita prima del tempo")
        riga = _riga(self._tabella("--includi-tutte"), "B", "t1 → t11")
        self.assertEqual(riga["numero_campioni"], "3")
        testo = (self.giornata / tabella_risultati.FILE_MD).read_text(encoding="utf-8")
        self.assertIn("non valida", testo)
        self.assertIn("Attenzione: `riepilogo.md` della giornata è stato fatto senza --includi-tutte", testo)

    def test_giornata_e_pc_spostati(self) -> None:
        """Le cartelle copiate su un altro PC: le ricevute si trovano per nome con --paziente."""
        nuova_giornata = self.base / "copia" / self.giornata.name
        shutil.copytree(self.giornata, nuova_giornata)
        nuovo_pc = self.base / "pc_copiato"
        self.pc.rename(nuovo_pc)
        righe = _righe(tabella_risultati.main(["--giornata", str(nuova_giornata), "--paziente", str(nuovo_pc)]))
        self.assertEqual(_riga(righe, "normale", "giro PC ↔ visore")["numero_campioni"], "6")
        self.assertEqual(_riga(righe, "normale", "t2 → t3")["numero_campioni"], "6")
        self.assertNotIn("Da controllare", (nuova_giornata / tabella_risultati.FILE_MD).read_text(encoding="utf-8"))

    def test_percorsi_scritti_da_windows(self) -> None:
        """riepilogo.json scritto su Windows e letto altrove (es. sul gateway Linux): contano i nomi."""
        percorso = self.giornata / "riepilogo.json"
        info = json.loads(percorso.read_text(encoding="utf-8"))
        for prova in info["prove"]:
            prova["risultati"] = "C:\\altro\\pc\\" + Path(prova["risultati"]).name
            prova["paziente"] = "C:\\altro\\pc\\" + Path(prova["paziente"]).name
        percorso.write_text(json.dumps(info), encoding="utf-8")
        righe = self._tabella("--paziente", str(self.pc))
        self.assertEqual(_riga(righe, "normale", "t2 → t3")["numero_campioni"], "6")
        self.assertEqual(_riga(righe, "normale", "giro PC ↔ visore")["numero_campioni"], "6")

    def test_cartella_del_pc_non_trovata(self) -> None:
        """Le ricevute di una prova mancano: la tabella lo dice, invece di dare meno campioni in silenzio."""
        shutil.rmtree(next(self.pc.glob("normale_02_paziente_*")))
        righe = self._tabella("--paziente", str(self.base / "nessuna"))
        self.assertEqual(_riga(righe, "normale", "giro PC ↔ visore")["numero_campioni"], "3")
        self.assertEqual(_riga(righe, "normale", "t2 → t3")["numero_campioni"], "6")
        testo = (self.giornata / tabella_risultati.FILE_MD).read_text(encoding="utf-8")
        self.assertRegex(testo, r"Da controllare:\n- normale_02_gateway_\S+: cartella del PC paziente non trovata")

    def test_risultati_mancanti(self) -> None:
        info = json.loads((self.giornata / "riepilogo.json").read_text(encoding="utf-8"))
        prova_b = next(p for p in info["prove"] if p["prova"] == "B_01")
        (Path(prova_b["risultati"]) / "gateway_frame.csv").unlink()
        righe = self._tabella("--includi-tutte")                 # nemmeno a forza: mancano i risultati
        self.assertEqual(_riga(righe, "B", "t1 → t11")["numero_campioni"], "0")
        self.assertEqual(_riga(righe, "normale", "t1 → t11")["numero_campioni"], "6")
        testo = (self.giornata / tabella_risultati.FILE_MD).read_text(encoding="utf-8")
        self.assertIn("prova finita prima del tempo (motivo: server); risultati mancanti: gateway_frame.csv", testo)

    def test_csv_rovinato(self) -> None:
        """Un CSV che non si legge esclude solo la sua prova."""
        info = json.loads((self.giornata / "riepilogo.json").read_text(encoding="utf-8"))
        prova = next(p for p in info["prove"] if p["prova"] == "normale_02")
        (Path(prova["risultati"]) / "gateway_giudizi.csv").write_bytes(b"frame_id,totale_us\n1,\xff\xfe\n")
        righe = self._tabella()
        self.assertEqual(_riga(righe, "normale", "t2 → t3")["numero_campioni"], "3")
        self.assertIn("file illeggibile", (self.giornata / tabella_risultati.FILE_MD).read_text(encoding="utf-8"))

    def test_giornata_senza_prove(self) -> None:
        (self.giornata / "riepilogo.json").write_text(json.dumps({"prove": []}), encoding="utf-8")
        with self.assertRaises(ValueError):
            self._tabella()


class TestOgniRigaHaLaSuaColonna(unittest.TestCase):
    """Ogni riga prende la colonna e il fattore giusti: un valore diverso per ogni colonna, e
    una tabella attesa scritta a parte dalle formule (non ricavata dalle VOCI)."""

    _GATEWAY = {   # inizio della tratta → (fonte.colonna, fattore)
        "t1 → t2": ("frame.rete_lato_paziente_us", 0.5), "t2 → t3": ("frame.gateway_andata_us", 1),
        "t3 → t4": ("frame.rete_lato_server_us", 0.5), "t4 → t5": ("frame.server_us", 1),
        "t4 → t6": ("giudizi.server_us", 1), "t5 → t7": ("frame.rete_lato_server_us", 0.5),
        "t7 → t9": ("frame.gateway_ritorno_us", 1), "t9 → t11": ("frame.rete_lato_paziente_us", 0.5),
        "t6 → t8": ("giudizi.rete_lato_server_us", 0.5), "t8 → t10": ("giudizi.gateway_ritorno_us", 1),
        "t10 → t12": ("giudizi.rete_lato_paziente_us", 0.5), "t1 → t11": ("frame.totale_us", 1),
        "t1 → t12": ("giudizi.totale_us", 1), "giro PC ↔ gateway": ("frame.rete_lato_paziente_us", 1),
        "giro gateway ↔ server": ("frame.rete_lato_server_us", 1),
    }
    _PC = {
        "t1 → t4": ("mano.rete_us", 0.5), "t4 → t5": ("mano.server_us", 1), "t4 → t6": ("giudizio.server_us", 1),
        "t5 → t11": ("mano.rete_us", 0.5), "t6 → t12": ("giudizio.rete_us", 0.5), "t1 → t11": ("mano.totale_us", 1),
        "t1 → t12": ("giudizio.totale_us", 1), "giro PC ↔ server": ("mano.rete_us", 1),
    }
    _VISORE = {"giro PC ↔ visore": ("visore.rete_visore_us", 1),
               "t1 → mano arrivata": ("visore.stima_arrivo_us", 1),
               "t1 → mano applicata": ("visore.stima_mostrato_us", 1)}

    def _controlla(self, voci: tuple, attese: Dict[str, tuple]) -> None:
        chiavi = sorted({chiave for chiave, _ in attese.values()})
        # 1, 3, 5... ms: dispari, così colonna o fattore sbagliati non possono dare per caso lo stesso numero
        valori = {chiave: [1000.0 * (2 * indice + 1)] for indice, chiave in enumerate(chiavi)}
        righe = tabella_risultati.righe_tabella([tabella_risultati.Scenario("s", valori=valori)], voci)
        self.assertEqual(len(righe), len(attese))
        for inizio, (chiave, fattore) in attese.items():
            with self.subTest(tratta=inizio):
                self.assertEqual(_riga([{k: str(v) for k, v in r.items()} for r in righe], "s", inizio)["media_ms"],
                                 str(round(valori[chiave][0] * fattore / 1000, 3)))

    def test_con_gateway(self) -> None:
        self._controlla(VOCI_GATEWAY, {**self._GATEWAY, **self._VISORE})

    def test_senza_gateway(self) -> None:
        self._controlla(VOCI_PC, {**self._PC, **self._VISORE})


class TestSenzaGateway(_ConCartelle):
    def _prova_pc(self, nome: str, data_ora: str, motivo_fine: str = "durata", frame_n: int = 3) -> None:
        cartella = self.pc / f"{nome}_paziente_{data_ora}"
        cartella.mkdir()
        base = 1_792_000_000_000_000_000
        with (cartella / "paziente_messaggi.csv").open("w", newline="", encoding="utf-8") as file:
            scrittore = csv.writer(file)
            scrittore.writerow(["tipo", "frame_id", "t1_ns", "t4_ns", "t_server_ns", "t_arrivo_ns"])
            for k in range(frame_n):
                t1 = base + k * 33 * _MS
                t4 = t1 + 3 * _MS // 2
                scrittore.writerow(["mano", k, t1, t4, t4 + 14 * _MS, t4 + 14 * _MS + 3 * _MS // 2])
                scrittore.writerow(["giudizio", k, t1, t4, t4 + 30 * _MS, t4 + 30 * _MS + 3 * _MS // 2])
            scrittore.writerow(["mano", frame_n, base, "", "", base + 20 * _MS])     # senza t4: solo il totale
        (cartella / "run_info.json").write_text(json.dumps({"riepilogo": {"motivo_fine": motivo_fine}}),
                                                encoding="utf-8")

    def test_tempi_dal_solo_pc(self) -> None:
        self._prova_pc("normale_01", f"{_GIORNO}_100000")
        self._prova_pc("normale_02", f"{_GIORNO}_100500")
        self._prova_pc("corta_01", f"{_GIORNO}_110000", motivo_fine="server")
        self._prova_pc("ieri_01", "20261022_100000")
        uscita = self.base / "tabella"
        righe = _righe(tabella_risultati.main(["--senza-gateway", "--paziente", str(self.pc), "--data", _GIORNO,
                                               "--uscita", str(uscita)]))
        self.assertEqual({r["scenario"] for r in righe}, {"normale", "corta"})
        self.assertEqual(len(righe), 2 * len(VOCI_PC))
        attesi = {"t1 → t4": ("6", "1.5"), "t4 → t5": ("6", "14.0"), "t4 → t6": ("6", "30.0"),
                  "t5 → t11": ("6", "1.5"), "t6 → t12": ("6", "1.5"), "t1 → t12": ("6", "33.0"),
                  "giro PC ↔ server": ("6", "3.0")}
        for tratta, (n, media) in attesi.items():
            with self.subTest(tratta=tratta):
                riga = _riga(righe, "normale", tratta)
                self.assertEqual((riga["numero_campioni"], riga["media_ms"]), (n, media))
        totale = _riga(righe, "normale", "t1 → t11")
        self.assertEqual(totale["numero_campioni"], "8")                       # 6 completi + 2 senza t4
        self.assertTrue(_riga(righe, "normale", "giro PC ↔ visore")["note"].startswith("non misurato"))
        self.assertEqual(_riga(righe, "corta", "t1 → t11")["numero_campioni"], "0")
        self.assertIn("corta_01_paziente", (uscita / tabella_risultati.FILE_MD).read_text(encoding="utf-8"))

    def test_nessuna_cartella(self) -> None:
        with self.assertRaises(ValueError):
            tabella_risultati.main(["--senza-gateway", "--paziente", str(self.pc), "--data", _GIORNO])

    def _tabella_pc(self, *altri: str) -> Tuple[List[Dict[str, str]], str]:
        uscita = self.base / "tabella"
        righe = _righe(tabella_risultati.main(["--senza-gateway", "--paziente", str(self.pc), "--data", _GIORNO,
                                               "--uscita", str(uscita), *altri]))
        return righe, (uscita / tabella_risultati.FILE_MD).read_text(encoding="utf-8")

    def test_file_rovinati_e_prova_interrotta(self) -> None:
        """Una prova illeggibile non ferma le altre; una senza riepilogo entra solo con --includi-tutte."""
        self._prova_pc("normale_01", f"{_GIORNO}_100000")
        self._prova_pc("normale_02", f"{_GIORNO}_100500")
        rovinata = next(self.pc.glob("normale_02_paziente_*")) / "paziente_messaggi.csv"
        rovinata.write_bytes(b"tipo,t1_ns,t_arrivo_ns\nmano,1,\xff\xfe\n")      # non è UTF-8
        self._prova_pc("normale_03", f"{_GIORNO}_101000")
        (next(self.pc.glob("normale_03_paziente_*")) / "run_info.json").write_text("{}", encoding="utf-8")
        righe, testo = self._tabella_pc()
        self.assertEqual(_riga(righe, "normale", "t4 → t5")["numero_campioni"], "3")
        self.assertIn("file illeggibile", testo)
        self.assertIn("prova finita prima del tempo (motivo: sconosciuto)", testo)
        righe, _ = self._tabella_pc("--includi-tutte")
        self.assertEqual(_riga(righe, "normale", "t4 → t5")["numero_campioni"], "6")    # normale_01 + normale_03


class TestRigaDiComando(_ConCartelle):
    def test_modello_vuoto(self) -> None:
        righe = _righe(tabella_risultati.main(["--modello", "--uscita", str(self.base)]))
        self.assertEqual(len(righe), len(VOCI_GATEWAY) + len(VOCI_PC))
        self.assertTrue(all(r["numero_campioni"] == "" and r["media_ms"] == "" for r in righe))
        self.assertFalse(any(r["note"].startswith("non misurato") for r in righe))
        self.assertTrue((self.base / tabella_risultati.FILE_MODELLO_MD).is_file())

    def test_parametri_sbagliati(self) -> None:
        for argv in (["--modello", "--senza-gateway"], [], ["--senza-gateway", "--data", "23/10/2026"]):
            with self.subTest(argv=argv), redirect_stderr(StringIO()), self.assertRaises(SystemExit):
                tabella_risultati.da_riga_di_comando(argv)


if __name__ == "__main__":
    unittest.main()
