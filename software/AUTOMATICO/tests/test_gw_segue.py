"""Collaudi di gw_segue.py senza GW: biglietti, lettura di pcap, doppioni, controlli sugli ordini."""
import io
import socket
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import gw_segue as gs  # noqa: E402

SESSIONE = "0a1b2c3d"


def trama_udp(sorgente="10.66.1.1", destinazione="10.66.1.2", porta_s=8798, porta_d=8799, dati=b"x", vlan=False,
              protocollo=17) -> bytes:
    udp = struct.pack("!HHHH", porta_s, porta_d, 8 + len(dati), 0) + dati
    ip = struct.pack("!BBHHHBBH4s4s", 0x45, 0, 20 + len(udp), 0, 0, 64, protocollo, 0,
                     socket.inet_aton(sorgente), socket.inet_aton(destinazione)) + udp
    ethernet = b"\xaa" * 6 + b"\xbb" * 6
    if vlan:
        ethernet += b"\x81\x00\x00\x05"
    return ethernet + b"\x08\x00" + ip + b"\x00" * 4          # più i byte di riempimento di Ethernet


def flusso_pcap(trame, ordine="<", tipo=1) -> bytes:
    dati = struct.pack(ordine + "IHHiIII", 0xA1B2C3D4, 2, 4, 0, 0, 262144, tipo)
    for trama in trame:
        dati += struct.pack(ordine + "IIII", 1, 2, len(trama), len(trama)) + trama
    return dati


class TestBiglietti(unittest.TestCase):
    def test_biglietto_valido(self):
        b = gs.leggi_biglietto(f"PLP1 {SESSIONE} 7 RETE 25ms 0ms ge:1%,30%,70%,0.1%".encode())
        self.assertEqual(b, gs.Biglietto(SESSIONE, 7, "RETE", ("25ms", "0ms", "ge:1%,30%,70%,0.1%")))

    def test_biglietti_non_validi(self):
        for testo in (b"", b"ciao", f"PLP2 {SESSIONE} 1 STATO".encode(), b"PLP1 XYZ 1 STATO",
                      f"PLP1 {SESSIONE} uno STATO".encode(), f"PLP1 {SESSIONE} 0 STATO".encode(),
                      f"PLP1 {SESSIONE} 1 RM -rf".encode(), "PLP1 0a1b2c3d 1 STATO è".encode("utf-8")):
            self.assertIsNone(gs.leggi_biglietto(testo), testo)

    def test_risposta_su_una_riga_e_corta(self):
        b = gs.Biglietto(SESSIONE, 3, "STATO", ())
        risposta = gs.scrivi_risposta(b, gs.Esito(True, "riga uno\nriga due  " + "x" * 2000))
        self.assertTrue(risposta.startswith(f"PLP1 {SESSIONE} 3 OK riga uno riga due".encode()))
        self.assertLessEqual(len(risposta), gs.TESTO_MASSIMO)
        self.assertNotIn(b"\n", risposta)
        self.assertIn(b" ERRORE ", gs.scrivi_risposta(b, gs.Esito(False, "no")))


class TestPcap(unittest.TestCase):
    def test_ethernet_vlan_e_ordine_dei_byte(self):
        for vlan in (False, True):
            for ordine in ("<", ">"):
                ricevuti = []
                flusso = io.BytesIO(flusso_pcap([trama_udp(dati=b"PLP1 ciao", vlan=vlan)], ordine))
                with self.assertRaises(EOFError):
                    gs.leggi_pacchetti_pcap(flusso, lambda *p: ricevuti.append(p))
                self.assertEqual(ricevuti, [("10.66.1.1", 8798, b"PLP1 ciao")])

    def test_linux_cooked_e_ip_grezzo(self):
        ip = trama_udp(dati=b"abc")[14:-4]
        cotta = b"\x00" * 14 + b"\x08\x00" + ip
        self.assertEqual(gs.pacchetto_udp(113, cotta), ("10.66.1.1", 8798, b"abc"))
        self.assertEqual(gs.pacchetto_udp(101, ip), ("10.66.1.1", 8798, b"abc"))

    def test_non_udp_o_rotto(self):
        self.assertIsNone(gs.pacchetto_udp(1, trama_udp(protocollo=6)))
        self.assertIsNone(gs.pacchetto_udp(1, trama_udp()[:30]))
        self.assertIsNone(gs.pacchetto_udp(1, b"\x00" * 12 + b"\x86\xdd" + b"\x00" * 60))
        self.assertIsNone(gs.pacchetto_udp(999, trama_udp()))
        with self.assertRaises(ValueError):
            gs.leggi_intestazione_pcap(b"\x00" * 24)


class AscoltoFinto:
    def __init__(self):
        self.risposte = []
        self.errore = None

    def rispondi(self, ip, porta, dati):
        self.risposte.append((ip, porta, dati))


class EsecutoreContatore:
    def __init__(self):
        self.eseguiti = []

    def esegui(self, biglietto):
        self.eseguiti.append(biglietto)
        return gs.Esito(True, f"fatto {biglietto.numero}")


class TestDoppioni(unittest.TestCase):
    def setUp(self):
        self.ascolto, self.esecutore = AscoltoFinto(), EsecutoreContatore()
        self.segue = gs.Segue(self.ascolto, self.esecutore, lambda testo: None)

    def manda(self, numero, sessione=SESSIONE, ordine="STATO"):
        return self.segue.gestisci("10.66.1.1", 8798, f"PLP1 {sessione} {numero} {ordine}".encode())

    def test_doppione_non_si_rifa_ma_si_risponde(self):
        prima = self.manda(1)
        seconda = self.manda(1)
        self.assertEqual(prima, seconda)
        self.assertEqual(len(self.esecutore.eseguiti), 1)
        self.assertEqual(len(self.ascolto.risposte), 2)
        self.assertEqual(self.ascolto.risposte[0][:2], ("10.66.1.1", 8798))

    def test_biglietto_vecchio_ignorato_e_sessione_nuova(self):
        self.manda(5)
        self.assertIsNone(self.manda(4))
        self.manda(1, sessione="ffffffff")
        self.assertEqual([b.numero for b in self.esecutore.eseguiti], [5, 1])

    def test_spazzatura_ignorata(self):
        self.assertIsNone(self.segue.gestisci("10.66.1.1", 8798, b"\xff\xfe"))
        self.assertEqual(self.ascolto.risposte, [])


class EsecutoreUscite(gs.EsecutoreFinto):
    """Esecutore finto che stampa le righe scelte dal collaudo."""

    def __init__(self, cartella, uscita_netem="", uscita_togli="", uscita_verifica="", codice=0):
        super().__init__(cartella, cartella / "registri", lambda testo: None)
        self.uscite = {"netem": uscita_netem, "togli": uscita_togli, "verifica": uscita_verifica}
        self.codice = codice

    def _stampa(self, chiave):
        return self._python(f"import sys; print({self.uscite[chiave]!r}); sys.exit({self.codice})")

    def comando_netem(self, argomenti):
        return self._stampa("netem")

    def comando_togli(self):
        return self._stampa("togli")

    def comando_verifica(self):
        return self._stampa("verifica")


def biglietto(ordine, *argomenti):
    return gs.Biglietto(SESSIONE, 1, ordine, tuple(argomenti))


class TestOrdini(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cartella = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_comandi_veri_sono_quelli_della_guida(self):
        e = gs.Esecutore(Path("/home/gwuser/plp"), Path("/tmp"), lambda t: None)
        self.assertEqual(e.comando_netem(("25ms", "0ms", "1%"))[1:], ["/home/gwuser/plp/02G-netem-plp.sh", "25ms", "0ms", "1%"]
                         if sys.platform != "win32" else e.comando_netem(("25ms", "0ms", "1%"))[1:])
        self.assertEqual(e.comando_cattura("srt_p04-r25_01", 120)[2:], ["srt_p04-r25_01", "eno1", "ens1", "8765", "120"])
        self.assertEqual(e.comando_verifica()[2:], ["prova"])
        self.assertEqual(e.comando_togli()[2:], ["togli-netem"])

    def test_netem_ok_e_non_ok(self):
        ok = EsecutoreUscite(self.cartella, uscita_netem="OK: netem solo sull'app, TCP 8765 e UDP 1234")
        self.assertEqual(ok.esegui(biglietto("RETE", "25ms")), gs.Esito(True, "OK: netem solo sull'app, TCP 8765 e UDP 1234"))
        male = EsecutoreUscite(self.cartella, uscita_netem="    netem NON attivo: NON misurare, manda uno screenshot.", codice=1)
        esito = male.esegui(biglietto("RETE", "25ms"))
        self.assertFalse(esito.ok)
        self.assertIn("NON misurare", esito.testo)

    def test_argomenti_di_netem_pericolosi_rifiutati(self):
        e = EsecutoreUscite(self.cartella, uscita_netem="OK: netem solo sull'app")
        for argomenti in ((), ("25ms;", "rm"), ("$(id)",), ("a",) * 5, ("25MS",)):
            self.assertFalse(e.esegui(biglietto("RETE", *argomenti)).ok, argomenti)

    def test_togli_con_attenzione_non_va(self):
        ok = EsecutoreUscite(self.cartella, uscita_togli="OK          netem PLP tolto da eno1")
        self.assertTrue(ok.esegui(biglietto("RETE", "togli")).ok)
        male = EsecutoreUscite(self.cartella, uscita_togli="ATTENZIONE  altra configurazione tc (di altro utente?)", codice=2)
        esito = male.esegui(biglietto("RETE", "togli"))
        self.assertFalse(esito.ok)
        self.assertIn("altro utente", esito.testo)

    def test_verifica(self):
        ok = EsecutoreUscite(self.cartella, uscita_verifica="OK          VERDETTO: netem PLP attivo sulla 8765")
        self.assertEqual(ok.esegui(biglietto("VERIFICA")), gs.Esito(True, "VERDETTO: netem PLP attivo sulla 8765"))
        male = EsecutoreUscite(self.cartella, uscita_verifica="ATTENZIONE  VERDETTO: la porta 8765 non si apre", codice=2)
        self.assertFalse(male.esegui(biglietto("VERIFICA")).ok)
        nulla = EsecutoreUscite(self.cartella, uscita_verifica="niente")
        self.assertFalse(nulla.esegui(biglietto("VERIFICA")).ok)

    def test_cattura_completa_e_controlli(self):
        e = gs.EsecutoreFinto(self.cartella, self.cartella / "registri", lambda testo: None)
        self.assertFalse(e.esegui(biglietto("CATTURA", "Nome Brutto", "2")).ok)
        self.assertFalse(e.esegui(biglietto("CATTURA", "srt_x_01", "999")).ok)
        self.assertFalse(e.esegui(biglietto("FINE", "srt_x_01")).ok)
        avvio = e.esegui(biglietto("CATTURA", "srt_x_01", "2"))
        self.assertTrue(avvio.ok, avvio)
        self.assertIn("Catture avviate", avvio.testo)
        self.assertFalse(e.esegui(biglietto("CATTURA", "srt_y_01", "2")).ok)      # una alla volta
        self.assertFalse(e.esegui(biglietto("RETE", "25ms")).ok)                 # netem fermo durante la cattura
        self.assertFalse(e.esegui(biglietto("FINE", "srt_y_01")).ok)              # nome sbagliato
        fine = e.esegui(biglietto("FINE", "srt_x_01"))
        self.assertTrue(fine.ok, fine)
        self.assertIn("Catture salvate in", fine.testo)
        self.assertIn("pronto", e.esegui(biglietto("STATO")).testo)

    def test_un_solo_gw_segue_alla_volta(self):
        primo = gs.Ascolto("127.0.0.1", "127.0.0.1", 18999)
        try:
            with self.assertRaises(OSError):
                gs.Ascolto("127.0.0.1", "127.0.0.1", 18999)
        finally:
            primo.chiudi()

    def test_consiglio_per_cattura_bloccata_non_ferma_gw_segue(self):
        e = gs.EsecutoreFinto(self.cartella, self.cartella / "registri", lambda testo: None)
        e.esegui(biglietto("CATTURA", "srt_x_01", "30"))
        e.fine_massima = 0                                   # come se fosse passato il tempo massimo
        esito = e.esegui(biglietto("FINE", "srt_x_01"))
        e.cattura.kill()
        e.cattura.wait()
        self.assertFalse(esito.ok)
        self.assertIn("pkill -TERM -f '^tcpdump .*/catture/srt_x_01_gateway_'", esito.testo)
        self.assertNotIn("-x tcpdump", esito.testo)

    def test_durata_minima_vera(self):
        e = gs.Esecutore(self.cartella, self.cartella / "registri", lambda testo: None)
        self.assertFalse(e.esegui(biglietto("CATTURA", "srt_x_01", "4")).ok)


class TestConfGw(unittest.TestCase):
    """plp_gw.conf (GW diverso da quello di Torino): le schede della cattura e dell'ascolto."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cartella = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_senza_conf_valgono_le_schede_di_torino(self):
        self.assertEqual(gs.leggi_conf_gw(self.cartella), {})
        self.assertEqual(gs.schede_da_conf({}), ("eno1", "ens1"))

    def test_conf_come_la_legge_bash(self):
        (self.cartella / "plp_gw.conf").write_bytes(
            b"# commento\n\nSCHEDA_PAZIENTE=enp1s0   # verso il PC\nSCHEDA_SERVER=\"enp2s0\"\nMODO=nat\nGW_NOSTRO=1\n"
            b"MAC_SERVER=\n")
        conf = gs.leggi_conf_gw(self.cartella)
        self.assertEqual(conf["SCHEDA_PAZIENTE"], "enp1s0")
        self.assertEqual(conf["MODO"], "nat")
        self.assertEqual(conf["GW_NOSTRO"], "1")
        self.assertEqual(conf["MAC_SERVER"], "")
        schede = gs.schede_da_conf(conf)
        self.assertEqual(schede, ("enp1s0", "enp2s0"))
        e = gs.Esecutore(Path("/home/plp/plp"), Path("/tmp"), lambda t: None, schede)
        self.assertEqual(e.comando_cattura("vid-onnx_normale_01", 120)[2:],
                         ["vid-onnx_normale_01", "enp1s0", "enp2s0", "8765", "120"])

    def test_schede_sbagliate(self):
        for conf in ({"SCHEDA_PAZIENTE": "enp1s0", "SCHEDA_SERVER": "enp1s0"}, {"SCHEDA_PAZIENTE": "en p1"},
                     {"SCHEDA_SERVER": "$(rm -rf ~)"}, {gs.FILE_CONF: "plp_gw.conf", "SCHEDA_PAZIENTE": "enp1s0"}):
            with self.subTest(conf=conf), self.assertRaises(ValueError):
                gs.schede_da_conf(conf)

    def test_conf_scritto_male_si_ferma_come_bash(self):
        for testo in (b"SCHEDA_PAZIENTE = enp1s0\nSCHEDA_SERVER=enp2s0\n",           # spazi intorno a =
                      b"export SCHEDA_PAZIENTE=enp1s0\nSCHEDA_SERVER=enp2s0\n",       # export
                      b"SCHEDA_PAZIENTE=enp1s0\r\nSCHEDA_SERVER=enp2s0\r\n"):         # a capo di Windows
            with self.subTest(testo=testo):
                (self.cartella / "plp_gw.conf").write_bytes(testo)
                with self.assertRaises(ValueError):
                    gs.leggi_conf_gw(self.cartella)


if __name__ == "__main__":
    unittest.main()
