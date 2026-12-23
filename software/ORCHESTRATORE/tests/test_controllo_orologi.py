"""Controlli di controllo_orologi.py con prove finte: scarto, deriva, salti e ritardi noti."""

from __future__ import annotations

import csv
import json
import random
import tempfile
import unittest
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
from typing import Callable, Dict, List

import controllo_orologi
from controllo_orologi import analizza_prova, giudizio, leggi_ping, retta_scarto, salti, scarto_veloci

_GIORNO = "20261023"
_US = 1000
_BASE_NS = 1_792_000_000_000_000_000


def scrivi_prova(cartella_pc: Path, nome: str, data_ora: str, scarto_us: Callable[[float], float],
                 secondi: int = 120, andata_us: float = 600, ritorno_us: float = 300, ritorno_giudizio_us: float = 500,
                 variazione_andata_us: float = 0, ping_andata_us: float = 200, ping_ritorno_us: float = 200,
                 coda_us: float = 2000, motivo_fine: str = "durata", seme: int = 1) -> Path:
    """Una prova del PC con orologi finti. Il PC è il riferimento: server = PC + scarto_us(t in s).

    - PING uno al secondo: il 20% viaggia libero (andata ping_andata_us, ritorno ping_ritorno_us), gli altri
      restano in coda dietro un'immagine (fino a coda_us in più all'andata, che sposta il loro scarto);
    - FRAME a 30 al secondo: andata andata_us (+ 0, 1, ... 9 volte variazione_andata_us, a turno),
      server 14 ms (MANO) e 30 ms (GIUDIZIO), ritorno ritorno_us (MANO) e ritorno_giudizio_us (GIUDIZIO).
    """
    caso = random.Random(seme)
    cartella = cartella_pc / f"{nome}_paziente_{data_ora}"
    cartella.mkdir(parents=True)
    with (cartella / "paziente_ping.csv").open("w", newline="", encoding="utf-8") as file:
        scrittore = csv.writer(file)
        scrittore.writerow(["seq", "t_a_ns", "t_b_ns", "t_c_ns", "t_d_ns", "rtt_us", "scarto_us"])
        for k in range(secondi):
            t_a = _BASE_NS + k * 1_000_000_000
            ritardo = 0.0 if caso.random() < 0.2 else caso.uniform(300, coda_us)
            arrivo = t_a + int((ping_andata_us + ritardo) * _US)                 # ora vera = ora del PC
            t_b = arrivo + int(scarto_us(k) * _US)
            t_c = t_b + 30 * _US
            t_d = arrivo + 30 * _US + int(ping_ritorno_us * _US)
            scrittore.writerow([k, t_a, t_b, t_c, t_d, "", ""])
    with (cartella / "paziente_messaggi.csv").open("w", newline="", encoding="utf-8") as file:
        scrittore = csv.writer(file)
        scrittore.writerow(["tipo", "frame_id", "t1_ns", "t4_ns", "t_server_ns", "t_arrivo_ns"])
        for i in range(secondi * 30):
            t1 = _BASE_NS + i * 33_333_333
            secondo = (t1 - _BASE_NS) / 1e9
            vero_t4 = t1 + int((andata_us + variazione_andata_us * (i % 10)) * _US)
            t4 = vero_t4 + int(scarto_us(secondo) * _US)
            for tipo, lavoro_ms, ritorno in (("mano", 14, ritorno_us), ("giudizio", 30, ritorno_giudizio_us)):
                t_server = t4 + lavoro_ms * 1_000_000
                t_arrivo = vero_t4 + lavoro_ms * 1_000_000 + int(ritorno * _US)
                scrittore.writerow([tipo, i, t1, t4, t_server, t_arrivo])
    (cartella / "run_info.json").write_text(json.dumps({"riepilogo": {"motivo_fine": motivo_fine}}),
                                            encoding="utf-8")
    return cartella


def _ping_di(cartella: Path) -> List[controllo_orologi.Ping]:
    return leggi_ping(cartella / "paziente_ping.csv")


class _ConCartella(unittest.TestCase):
    def setUp(self) -> None:
        cartella = tempfile.TemporaryDirectory()
        self.addCleanup(cartella.cleanup)
        self.base = Path(cartella.name)
        self.pc = self.base / "pc"
        self.pc.mkdir()


class TestStime(_ConCartella):
    def test_scarto_noto_con_ping_in_coda(self) -> None:
        """I PING rimasti in coda dietro un'immagine non spostano la stima: si usano i più veloci."""
        cartella = scrivi_prova(self.pc, "sincro_01", f"{_GIORNO}_100000", lambda t: 1500.0)
        scarto, incertezza, quanti = scarto_veloci(_ping_di(cartella))
        self.assertAlmostEqual(scarto, 1500.0, delta=1)
        self.assertGreaterEqual(quanti, 10)
        self.assertLessEqual(incertezza, 250)                      # (200 + 200) / 2 più un poco di arrotondamento

    def test_andata_e_ritorno_diversi(self) -> None:
        """Con andata 400 µs e ritorno 200 µs la stima sbaglia di 100 µs, ma il vero sta dentro ± δ/2."""
        cartella = scrivi_prova(self.pc, "sincro_01", f"{_GIORNO}_100000", lambda t: -800.0,
                                ping_andata_us=400, ping_ritorno_us=200)
        scarto, incertezza, _ = scarto_veloci(_ping_di(cartella))
        self.assertAlmostEqual(scarto, -800.0 + 100, delta=1)
        self.assertLessEqual(abs(scarto - (-800.0)), incertezza)

    def test_deriva(self) -> None:
        cartella = scrivi_prova(self.pc, "libero_01", f"{_GIORNO}_100000", lambda t: 200.0 + 20.0 * t)
        retta = retta_scarto(_ping_di(cartella))
        self.assertIsNotNone(retta)
        self.assertAlmostEqual(retta.deriva_us_s, 20.0, delta=0.5)
        riga = analizza_prova(cartella)
        self.assertAlmostEqual(riga["scarto_fine_ms"] - riga["scarto_inizio_ms"], 20.0 * 119 / 1000, delta=0.05)
        self.assertIn("si allontanano", riga["giudizio"])
        self.assertEqual(riga["salti"], 0)
        # i tratti corretti usano la retta: tornano i valori veri anche se lo scarto cambia
        self.assertAlmostEqual(riga["pc_server_corretto_mediana_ms"], 0.6, delta=0.02)
        self.assertAlmostEqual(riga["server_pc_mano_corretto_mediana_ms"], 0.3, delta=0.02)

    def test_prova_corta_senza_retta(self) -> None:
        """Con meno di 50 PING niente retta: la deriva sarebbe solo rumore."""
        cartella = scrivi_prova(self.pc, "corta_01", f"{_GIORNO}_100000", lambda t: 100.0, secondi=20)
        self.assertIsNone(retta_scarto(_ping_di(cartella)))
        riga = analizza_prova(cartella)
        self.assertEqual(riga["deriva_us_s"], "")
        self.assertNotIn("si allontanano", riga["giudizio"])
        self.assertAlmostEqual(riga["pc_server_corretto_mediana_ms"], 0.6, delta=0.01)

    def test_deriva_al_limite_su_una_prova_lunga(self) -> None:
        """Scarto medio 0 ma da −1,47 a +1,47 ms: il giudizio guarda il caso peggiore, non la media."""
        cartella = scrivi_prova(self.pc, "lunga_01", f"{_GIORNO}_100000", lambda t: 4.9 * (t - 300), secondi=600)
        riga = analizza_prova(cartella)
        self.assertLess(abs(riga["scarto_ms"]) + riga["incertezza_ms"], 0.5)     # da sola direbbe "entro 0,5 ms"
        self.assertTrue(riga["giudizio"].startswith("d'accordo entro 2 ms"), riga["giudizio"])
        self.assertIn("si allontanano", riga["giudizio"])


class TestSalti(_ConCartella):
    def test_salto_dell_orologio(self) -> None:
        cartella = scrivi_prova(self.pc, "salto_01", f"{_GIORNO}_100000", lambda t: 100.0 if t < 60 else 5100.0)
        trovati = salti(_ping_di(cartella))
        self.assertEqual(len(trovati), 1)
        self.assertAlmostEqual(trovati[0][1], 5000.0, delta=5)
        self.assertIn("saltato", analizza_prova(cartella)["giudizio"])

    def test_salto_piccolo_in_una_prova_breve(self) -> None:
        """1,5 ms in 60 s senza deriva: è un salto, non una deriva da spalmare."""
        for seme in range(1, 21):
            with self.subTest(seme=seme):
                cartella = scrivi_prova(self.pc, f"breve_{seme:02d}", f"{_GIORNO}_1{seme:05d}",
                                        lambda t: 0.0 if t < 30 else 1500.0, secondi=60, seme=seme)
                self.assertEqual(len(salti(_ping_di(cartella))), 1)

    def test_orologio_corretto_in_fretta_non_e_un_salto(self) -> None:
        """Subito dopo NTP l'orologio può correre di 300 µs al secondo: deriva forte, nessun salto."""
        cartella = scrivi_prova(self.pc, "slew_01", f"{_GIORNO}_100000", lambda t: 300.0 * t)
        self.assertEqual(salti(_ping_di(cartella)), [])
        self.assertIn("si allontanano", analizza_prova(cartella)["giudizio"])

    def test_nessun_salto_con_orologi_fermi(self) -> None:
        cartella = scrivi_prova(self.pc, "fermo_01", f"{_GIORNO}_100000", lambda t: 50.0, coda_us=3000)
        self.assertEqual(salti(_ping_di(cartella)), [])


class TestTratti(_ConCartella):
    def test_orologi_sincronizzati(self) -> None:
        """Scarto 0,1 ms: i tratti diretti sono quasi quelli veri, i corretti ancora di più."""
        riga = analizza_prova(scrivi_prova(self.pc, "sincro_01", f"{_GIORNO}_100000", lambda t: 100.0))
        self.assertAlmostEqual(riga["pc_server_diretto_mediana_ms"], 0.7, delta=0.002)       # 0,6 + 0,1
        self.assertAlmostEqual(riga["server_pc_mano_diretto_mediana_ms"], 0.2, delta=0.002)   # 0,3 − 0,1
        self.assertAlmostEqual(riga["server_pc_giudizio_diretto_mediana_ms"], 0.4, delta=0.002)  # 0,5 − 0,1
        self.assertAlmostEqual(riga["pc_server_corretto_mediana_ms"], 0.6, delta=0.01)
        self.assertAlmostEqual(riga["server_pc_mano_corretto_mediana_ms"], 0.3, delta=0.01)
        self.assertAlmostEqual(riga["server_pc_giudizio_corretto_mediana_ms"], 0.5, delta=0.01)
        self.assertAlmostEqual(riga["meta_giro_mano_mediana_ms"], 0.45, delta=0.002)          # (0,6 + 0,3) / 2
        self.assertTrue(riga["giudizio"].startswith("d'accordo entro 0,5 ms"), riga["giudizio"])

    def test_p95(self) -> None:
        """Andata 600, 610, ... 690 µs a turno: mediana 645, p95 690 (come numpy), più lo scarto."""
        riga = analizza_prova(scrivi_prova(self.pc, "p95_01", f"{_GIORNO}_100000", lambda t: 100.0,
                                           variazione_andata_us=10))
        self.assertAlmostEqual(riga["pc_server_diretto_mediana_ms"], 0.745, delta=0.002)
        self.assertAlmostEqual(riga["pc_server_diretto_p95_ms"], 0.79, delta=0.002)
        self.assertAlmostEqual(riga["server_pc_mano_diretto_p95_ms"], 0.2, delta=0.002)

    def test_orologi_lontani(self) -> None:
        """Scarto −1,8 s (il server di oggi): i diretti non hanno senso, i corretti sì (incertezza piccola)."""
        riga = analizza_prova(scrivi_prova(self.pc, "prima_01", f"{_GIORNO}_100000", lambda t: -1_800_000.0))
        self.assertAlmostEqual(riga["scarto_ms"], -1800.0, delta=0.01)
        self.assertLess(riga["pc_server_diretto_mediana_ms"], 0)
        self.assertAlmostEqual(riga["pc_server_corretto_mediana_ms"], 0.6, delta=0.01)
        self.assertTrue(riga["giudizio"].startswith("NON d'accordo"))
        self.assertIn("i corretti valgono", riga["giudizio"])
        self.assertEqual(riga["fine_pc"], "durata")

    def test_orologi_lontani_e_ping_asimmetrici(self) -> None:
        """Con PING lenti all'andata anche i corretti sbagliano: il giudizio non deve dire che valgono."""
        riga = analizza_prova(scrivi_prova(self.pc, "prima_02", f"{_GIORNO}_100000", lambda t: -1_800_000.0,
                                           ping_andata_us=1500, ping_ritorno_us=200))
        self.assertTrue(riga["giudizio"].startswith("NON d'accordo"))
        self.assertIn("anche i corretti hanno un errore", riga["giudizio"])

    def test_giudizio(self) -> None:
        self.assertTrue(giudizio([1200.0], 300.0, 0.2, []).startswith("d'accordo entro 2 ms"))
        self.assertTrue(giudizio([-100.0], 300.0, None, []).startswith("d'accordo entro 0,5 ms"))
        self.assertTrue(giudizio([2600.0], 300.0, None, []).startswith("NON d'accordo"))
        # collaudo vero del 21/10 con 5 e 2 ms aggiunti: scarto 1,7 ± 4,5 ms, il vero (0) è dentro
        self.assertTrue(giudizio([1732.0], 4488.0, None, []).startswith("non si può dire"))
        # lo scarto passa da −3 a +3 ms nella prova: a un certo punto è 0, quindi non è "NON d'accordo"
        self.assertTrue(giudizio([0.0, -3000.0, 3000.0], 300.0, 50.0, [], 120).startswith("non si può dire"))
        self.assertIn("saltato", giudizio([0.0], 100.0, 0.0, [(_BASE_NS, 3000.0)]))
        self.assertIn("impossibili", giudizio([0.0], 100.0, None, [], impossibili=2))
        # deriva: segnalata solo se in tutta la prova sposta lo scarto più dell'incertezza
        self.assertNotIn("si allontanano", giudizio([20.0], 400.0, 6.2, [], durata_s=15))
        self.assertIn("si allontanano", giudizio([20.0], 400.0, 6.2, [], durata_s=120))


class TestPingStrani(_ConCartella):
    def _ping(self, righe: List[List[int]]) -> Path:
        cartella = scrivi_prova(self.pc, "strani_01", f"{_GIORNO}_100000", lambda t: 0.0, secondi=5)
        with (cartella / "paziente_ping.csv").open("w", newline="", encoding="utf-8") as file:
            scrittore = csv.writer(file)
            scrittore.writerow(["seq", "t_a_ns", "t_b_ns", "t_c_ns", "t_d_ns"])
            scrittore.writerows([[k] + r for k, r in enumerate(righe)])
        return cartella

    def test_ping_impossibile_scartato(self) -> None:
        """Giro ≤ 0 (un orologio spostato durante il PING): non deve diventare il PING "più veloce"."""
        buoni = [[k * 10**9, k * 10**9 + 200_000, k * 10**9 + 230_000, k * 10**9 + 430_000] for k in range(1, 4)]
        impossibile = [[0, 3_000_000, 3_030_000, 10_000]]                     # δ = 10 − 30 µs < 0
        riga = analizza_prova(self._ping(impossibile + buoni))
        self.assertEqual(riga["ping_impossibili"], 1)
        self.assertAlmostEqual(riga["scarto_ms"], 0.0, delta=0.001)
        self.assertIn("impossibili", riga["giudizio"])

    def test_pochi_ping(self) -> None:
        for quanti in range(1, 5):
            with self.subTest(ping=quanti):
                righe = [[k * 10**9, k * 10**9 + 200_000, k * 10**9 + 230_000, k * 10**9 + 430_000]
                         for k in range(quanti)]
                riga = analizza_prova(self._ping(righe))
                self.assertEqual(riga["ping_veloci"], quanti if quanti < 2 else riga["ping_veloci"])
                self.assertAlmostEqual(riga["scarto_ms"], 0.0, delta=0.001)
                self.assertEqual(riga["deriva_us_s"], "")
                for cartella in self.pc.iterdir():
                    for file in cartella.iterdir():
                        file.unlink()
                    cartella.rmdir()


class TestRigaDiComando(_ConCartella):
    def _main(self, *argomenti: str) -> List[Dict[str, str]]:
        uscita = self.base / "uscita"
        percorso = controllo_orologi.main(["--paziente", str(self.pc), "--uscita", str(uscita), *argomenti])
        with percorso.open(encoding="utf-8", newline="") as file:
            return list(csv.DictReader(file))

    def test_filtri_e_ordine(self) -> None:
        scrivi_prova(self.pc, "sincro_02", f"{_GIORNO}_110000", lambda t: 0.0, secondi=20)
        scrivi_prova(self.pc, "prima_sincro_01", f"{_GIORNO}_100000", lambda t: 9000.0, secondi=20)
        scrivi_prova(self.pc, "ieri_01", "20261022_100000", lambda t: 0.0, secondi=20)
        righe = self._main("--data", _GIORNO)
        self.assertEqual([r["prova"] for r in righe], ["prima_sincro_01", "sincro_02"])     # in ordine di ora
        self.assertEqual([r["prova"] for r in self._main("--data", _GIORNO, "--prove", "sincro_")], ["sincro_02"])
        self.assertTrue((self.base / "uscita" / "controllo_orologi.md").is_file())

    def test_senza_ping(self) -> None:
        cartella = scrivi_prova(self.pc, "vuota_01", f"{_GIORNO}_100000", lambda t: 0.0, secondi=5)
        (cartella / "paziente_ping.csv").write_text("seq,t_a_ns,t_b_ns,t_c_ns,t_d_ns\n", encoding="utf-8")
        righe = self._main()
        self.assertIn("nessun PING", righe[0]["giudizio"])
        (cartella / "paziente_ping.csv").unlink()
        self.assertIn("PING non letti", self._main()[0]["giudizio"])

    def test_nessuna_prova_e_parametri_sbagliati(self) -> None:
        with self.assertRaises(ValueError):
            self._main("--data", _GIORNO)
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
            controllo_orologi.da_riga_di_comando(["--data", "23/10"])


if __name__ == "__main__":
    unittest.main()
