"""Collaudi a programmi veri: ponte_automatico.py col ponte finto, e la giornata intera (PowerShell 5.1)
con gw_segue.py --finto e pc_paziente finto. Solo su Windows."""
import csv
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

CARTELLA = Path(__file__).resolve().parents[1]
FINTI = CARTELLA / "finti"
POWERSHELL = shutil.which("powershell.exe")


class TestPonteAutomatico(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cartella = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def lancia(self, *in_piu):
        ambiente = dict(os.environ, FINTO_CARTELLA=str(self.cartella))
        return subprocess.Popen(
            [sys.executable, str(CARTELLA / "ponte_automatico.py"), "--ponte", str(FINTI / "ponte_finto.py"),
             "--file-stop", str(self.cartella / "stop"), "--attesa-salvataggio-s", "1", *in_piu, "--", "zbook",
             "--server", "10.66.2.2",
             "--porta-srt", "1234", "--nome-prova", "srt_prova_01"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, env=ambiente)

    def test_si_ferma_come_con_ctrl_c(self):
        processo = self.lancia()
        time.sleep(2)
        (self.cartella / "stop").write_text("")
        _, errori = processo.communicate(timeout=15)
        self.assertEqual(processo.returncode, 0)
        self.assertIn("Ponte ZBOOK pronto", errori)
        self.assertIn("RTT misurato 52.3 ms", errori)
        self.assertIn("Ponte fermato (Ctrl+C)", errori)
        self.assertTrue((self.cartella / "fermato_srt_prova_01.txt").exists())

    def test_ctrl_c_aspetta_il_salvataggio_della_prova(self):
        processo = self.lancia("--attesa-salvataggio-s", "10")
        time.sleep(2)
        (self.cartella / "fine_srt_prova_01.txt").write_text("")     # pc_paziente ha appena chiuso...
        (self.cartella / "stop").write_text("")                      # ...e il Ctrl+C arriva subito
        _, errori = processo.communicate(timeout=20)
        self.assertTrue((self.cartella / "salvato_srt_prova_01.txt").exists(), errori)
        self.assertIn("Statistiche SRT in", errori)

    def test_tempo_massimo(self):
        processo = self.lancia("--max-secondi", "2")
        _, errori = processo.communicate(timeout=15)
        self.assertIn("Ponte fermato (Ctrl+C)", errori)

    def test_file_di_stop_vecchio_cancellato(self):
        (self.cartella / "stop").write_text("")
        processo = self.lancia("--max-secondi", "3")
        time.sleep(1.5)
        self.assertIsNone(processo.poll())               # non si è fermato subito per il file vecchio
        processo.communicate(timeout=15)


@unittest.skipUnless(POWERSHELL, "serve Windows PowerShell")
class TestGiornata(unittest.TestCase):
    porta_gw = 18799

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cartella = Path(self.tmp.name)
        (self.cartella / "paziente").mkdir()
        shutil.copy(FINTI / "pc_paziente_finto.py", self.cartella / "paziente" / "pc_paziente.py")
        self.gw = None
        TestGiornata.porta_gw += 2                       # porte nuove a ogni collaudo

    def tearDown(self):
        if self.gw is not None:
            self.gw.kill()
            self.gw.communicate()
        self.tmp.cleanup()

    def accendi_gw(self):
        self.gw = subprocess.Popen(
            [sys.executable, str(CARTELLA / "gw_segue.py"), "--finto", "--ascolto", "presa", "--pc", "127.0.0.1",
             "--gw", "127.0.0.1", "--porta", str(self.porta_gw), "--cartella-registri", str(self.cartella / "gw")],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
        time.sleep(1)

    def giornata(self, da, a, se_problema="ferma", argomenti=(), **ambiente_in_piu):
        ambiente = dict(os.environ, FINTO_CARTELLA=str(self.cartella), **ambiente_in_piu)
        comando = [POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File",
                   str(CARTELLA / "giornata_automatica.ps1"), "-DaProva", str(da), "-AProva", str(a),
                   "-Camera", "0", "-Secondi", "1", "-DurataCattura", "10", "-Gw", "127.0.0.1",
                   "-Locale", "127.0.0.1",
                   "-PortaGw", str(self.porta_gw), "-PortaLocale", str(self.porta_gw + 1),
                   "-CartellaPaziente", str(self.cartella / "paziente"),
                   "-CartellaPonte", str(self.cartella / "paziente"), "-Python", sys.executable,
                   "-ScriptPonte", str(FINTI / "ponte_finto.py"), "-CartellaRisultati", str(self.cartella),
                   "-SeProblema", se_problema, "-SenzaBip", *argomenti]
        uscita = subprocess.run(comando, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=ambiente,
                                timeout=300, universal_newlines=True, errors="replace")
        return uscita.returncode, uscita.stdout

    def foglio(self):
        fogli = list(self.cartella.glob("foglio_punto3_*.csv"))
        if not fogli:
            return []
        with fogli[0].open(encoding="utf-8-sig", newline="") as file:
            return list(csv.DictReader(file))

    def test_quattro_prove_tutte_ok(self):
        self.accendi_gw()
        codice, testo = self.giornata(1, 4)
        self.assertEqual(codice, 0, testo)
        righe = self.foglio()
        self.assertEqual([r["nome"] for r in righe],
                         ["vid-onnx_normale_01", "srt_normale_01", "vid-onnx_p02-r5_01", "srt_p02-r5_01"])
        self.assertEqual({r["esito"] for r in righe}, {"OK"})
        self.assertEqual(righe[3]["rtt_srt_ms"], "52.3")
        self.assertEqual(righe[3]["latenza_andata_ms"], "130")
        contatori = (self.cartella / "paziente" / "misure" / "tcp_ritrasmessi.txt").read_text(encoding="utf-16")
        self.assertEqual(len(contatori.splitlines()), 8)
        self.assertIn("srt_p02-r5_01_dopo;", contatori)
        self.assertTrue((self.cartella / "fermato_srt_normale_01.txt").exists())
        self.assertTrue((self.cartella / "fermato_srt_p02-r5_01.txt").exists())
        for nome in ("srt_normale_01", "srt_p02-r5_01"):            # statistiche SRT salvate prima del Ctrl+C
            self.assertTrue((self.cartella / f"salvato_{nome}.txt").exists(), nome)
        uscita_gw = self.gw.stdout
        self.gw.kill()
        testo_gw = uscita_gw.read()
        self.gw.communicate()
        self.gw = None
        self.assertEqual(testo_gw.count("<- RETE"), 2)
        self.assertEqual(testo_gw.count("<- CATTURA"), 4)
        self.assertEqual(testo_gw.count("<- FINE"), 4)

    def test_pochi_frame_si_ferma(self):
        self.accendi_gw()
        codice, testo = self.giornata(1, 2, FINTO_PROVA_CON_POCHI_FRAME="vid-onnx_normale_01")
        self.assertEqual(codice, 1, testo)
        righe = self.foglio()
        self.assertEqual(len(righe), 1)
        self.assertEqual(righe[0]["esito"], "DA GUARDARE")
        self.assertIn("meno di 2650", righe[0]["problemi"])
        self.assertIn("-DaProva 1", testo)

    def test_rtt_basso_e_avanti(self):
        self.accendi_gw()
        codice, testo = self.giornata(3, 4, se_problema="avanti", FINTO_RTT_MS="2.1")
        self.assertEqual(codice, 0, testo)
        righe = self.foglio()
        self.assertEqual([r["esito"] for r in righe], ["OK", "DA GUARDARE"])
        self.assertIn("netem non tocca SRT", righe[1]["problemi"])

    def test_tcp_con_perdita_pochi_frame_va_bene(self):
        self.accendi_gw()
        sys.path.insert(0, str(CARTELLA))
        import genera_elenco
        prova = genera_elenco.righe()[40]
        self.assertEqual((prova["tipo"], prova["soglia_frame"]), ("TCP", "0"))    # TCP con perdita
        codice, testo = self.giornata(41, 41, FINTO_PROVA_CON_POCHI_FRAME=prova["nome"])
        self.assertEqual(codice, 0, testo)
        righe = self.foglio()
        self.assertEqual(righe[0]["esito"], "OK")
        self.assertIn("normale con perdita", righe[0]["note"])

    def test_rtt_di_base_del_modo_nat(self):
        # GW in modo nat: 38 ms di Internet. Con 5 ms di netem (atteso almeno 9 + 0,9 x 38 = 43,2 ms) un RTT di 40 ms
        # vuol dire netem assente; 50 ms va bene
        self.accendi_gw()
        codice, testo = self.giornata(4, 4, se_problema="avanti", argomenti=("-RttBaseMs", "38"), FINTO_RTT_MS="40")
        self.assertEqual(codice, 0, testo)
        self.assertIn("atteso almeno 43.2", self.foglio()[0]["problemi"])
        for foglio in self.cartella.glob("foglio_punto3_*.csv"):
            foglio.unlink()
        codice, testo = self.giornata(4, 4, argomenti=("-RttBaseMs", "38"), FINTO_RTT_MS="50")
        self.assertEqual(codice, 0, testo)
        self.assertEqual(self.foglio()[0]["esito"], "OK")

    def test_prova_che_finisce_fuori_dalla_cattura(self):
        self.accendi_gw()
        codice, testo = self.giornata(1, 1, FINTO_RITARDO_S="6")
        self.assertEqual(codice, 1, testo)
        self.assertIn("fuori dalla cattura", self.foglio()[0]["problemi"])

    def test_ponte_che_non_salva(self):
        self.accendi_gw()
        codice, testo = self.giornata(2, 2, FINTO_SALVATAGGIO_S="60")
        self.assertEqual(codice, 1, testo)
        self.assertIn("Statistiche SRT in", self.foglio()[0]["problemi"])

    def test_senza_videocamera_non_parte(self):
        comando = [POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File",
                   str(CARTELLA / "giornata_automatica.ps1"), "-DaProva", "1", "-AProva", "1"]
        uscita = subprocess.run(comando, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60,
                                universal_newlines=True, errors="replace")
        self.assertNotEqual(uscita.returncode, 0)
        self.assertIn("Camera", uscita.stdout)

    def test_gw_spento(self):
        codice, testo = self.giornata(1, 1)
        self.assertEqual(codice, 1, testo)
        self.assertIn("Il GW non risponde", testo)

    def senza_gw(self, *in_piu):
        ambiente = dict(os.environ, FINTO_CARTELLA=str(self.cartella))
        comando = [POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File",
                   str(CARTELLA / "giornata_automatica.ps1"), "-SenzaGw", "-Camera", "0", "-Secondi", "1",
                   "-CartellaPaziente", str(self.cartella / "paziente"),
                   "-CartellaPonte", str(self.cartella / "paziente"), "-Python", sys.executable,
                   "-ScriptPonte", str(FINTI / "ponte_finto.py"), "-CartellaRisultati", str(self.cartella),
                   "-SeProblema", "ferma", "-SenzaBip", *in_piu]
        uscita = subprocess.run(comando, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=ambiente,
                                timeout=300, universal_newlines=True, errors="replace")
        return uscita.returncode, uscita.stdout

    def test_senza_gw_tailscale_quattro_prove(self):
        codice, testo = self.senza_gw("-Server", "100.64.0.1", "-Rete", "remoto-wifi", "-Visore", "192.168.77.2")
        self.assertEqual(codice, 0, testo)
        fogli = list(self.cartella.glob("foglio_senza_gw_*.csv"))
        self.assertEqual(len(fogli), 1, testo)
        with fogli[0].open(encoding="utf-8-sig", newline="") as file:
            righe = list(csv.DictReader(file))
        self.assertEqual([r["nome"] for r in righe], ["remoto-wifi_tcp_01", "remoto-wifi_srt_01",
                                                      "remoto-wifi_tcp_02", "remoto-wifi_srt_02"])
        self.assertEqual({r["esito"] for r in righe}, {"OK"})
        self.assertEqual({r["cattura"] for r in righe}, {"senza GW"})
        ponte = (self.cartella / "argomenti_ponte_remoto-wifi_srt_01.txt").read_text()
        self.assertIn("--server 100.64.0.1", ponte)
        self.assertIn("--pacchetto-byte 1200", ponte)                 # Tailscale: pacchetti da 1200 byte
        tcp = (self.cartella / "argomenti_paziente_remoto-wifi_tcp_01.txt").read_text()
        self.assertIn("--server ws://100.64.0.1:8765/paziente", tcp)
        self.assertIn("--visore 192.168.77.2", tcp)
        srt = (self.cartella / "argomenti_paziente_remoto-wifi_srt_02.txt").read_text()
        self.assertIn("--host-orologio 100.64.0.1", srt)
        self.assertNotIn("Il GW", testo)

    def test_senza_gw_ip_pubblico_pacchetti_normali(self):
        codice, testo = self.senza_gw("-Server", "192.0.2.117", "-Rete", "remoto-5g", "-DaProva", "2", "-AProva", "2")
        self.assertEqual(codice, 0, testo)
        ponte = (self.cartella / "argomenti_ponte_remoto-5g_srt_01.txt").read_text()
        self.assertNotIn("--pacchetto-byte", ponte)

    def test_senza_gw_serve_il_nome_della_rete(self):
        for rete in ("", "Remoto_wifi", "Remoto-wifi"):
            with self.subTest(rete=rete):
                argomenti = ("-Server", "127.0.0.1") + (("-Rete", rete) if rete else ())
                codice, testo = self.senza_gw(*argomenti)
                self.assertNotEqual(codice, 0, testo)
                self.assertIn("-Rete", testo)
        self.assertEqual(list(self.cartella.glob("foglio_*.csv")), [])


if __name__ == "__main__":
    unittest.main()
