"""Controlli di netem_gateway.py, report_netem.py e report_netem_testo.py."""

from __future__ import annotations

import json
import tempfile
import unittest
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from unittest import mock

from messaggi_finti import scrivi_prova_finta
from netem_gateway import (
    FILTRO_ALTRO, FILTRO_APP, FILTRO_APP_VECCHIO, FILTRO_NESSUNO, FILTRO_PORTA, FILTRO_TUTTO, GIRO_PING, RETE_GATEWAY,
    NetemProva, NetemScenario, ScenarioControllo, controlli_netem, descrivi_netem, descrivi_prova, esito,
    fattore_varianza_raffica, filtro_scenario, leggi_netem, netem_scenario, perdita_media_raffica, porta_srt_del_filtro,
    porta_srt_della_cattura, porta_srt_filtrata, righe_filtro_plp, tipo_filtro,
)
from report_netem import (
    NOTA_PING, ConfigReport, _differenze, _tcp, copia_appendici, crea_report, da_riga_di_comando, nota_banda,
    note_controlli, porta_srt_scenario,
)
from tc_finto import argomenti_plp, argomenti_srt, filtri_plp, stampa_filtro

_GIORNO = "20261103"
_FILTRO = {s: stampa_filtro(argomenti_plp(s)) for s in ("ens1", "eno1")}               # dal 04/11
_FILTRO_VECCHIO = {s: stampa_filtro(argomenti_plp(s, vecchio=True)) for s in ("ens1", "eno1")}
_FILTRO_EDO = "filter parent 1: protocol ip pref 1 fw chain 0 handle 0x3 classid 1:3\n"


def _stato(prima: str, dopo: Optional[str], filtri: Optional[Dict[str, str]] = None) -> str:
    """Un stato_gateway.txt con le righe di tc date per "prima" e "dopo" (None = parte "dopo" mancante).

    filtri: scheda → righe di "tc filter show", scritte come cattura_gateway.sh dal 04/11 (None = senza filtri).
    """
    blocchi = "".join(f"### tc qdisc show dev {scheda}\nqdisc netem 30: parent 1:3 limit 100000 delay 99ms\n"
                      f"### tc filter show dev {scheda}\n{righe}" for scheda, righe in (filtri or {}).items())
    testo = (f"### prima: 2026-11-03T10:00:00\n### tc -s qdisc show\n{prima}\n{blocchi}"
             "### sysctl\nnet.ipv4.ip_forward = 1\n")
    if dopo is not None:
        testo += f"### dopo: 2026-11-03T10:02:00\n### tc -s qdisc show\n{dopo}\n{blocchi}"
    return testo


def _netem_plp(parametri: str, pacchetti: int, seme: int = 1, velocita: str = "10Gbit") -> str:
    """Le righe di tc per il netem di 02G-netem-plp.sh su ens1 e eno1 (velocita: la banda come la stampa tc)."""
    righe = []
    for scheda in ("ens1", "eno1"):
        righe += [f"qdisc prio 1: dev {scheda} root refcnt 2 bands 3 priomap 1 1 1 1 1 1 1 1 1 1 1 1 1 1 1 1",
                  " Sent 9000 bytes 90 pkt (dropped 0, overlimits 0 requeues 0)",
                  f"qdisc netem 30: dev {scheda} parent 1:3 limit 100000 {parametri} rate {velocita} seed {seme}",
                  f" Sent {pacchetti * 100} bytes {pacchetti} pkt (dropped 0, overlimits 0 requeues 0)",
                  " backlog 0b 0p requeues 0"]
    return "\n".join(righe)


class _ConCartella(unittest.TestCase):
    def setUp(self) -> None:
        cartella = tempfile.TemporaryDirectory()
        self.addCleanup(cartella.cleanup)
        self.base = Path(cartella.name)

    def _leggi(self, testo: str) -> NetemProva:
        percorso = self.base / "stato_gateway.txt"
        percorso.write_text(testo, encoding="utf-8")
        return leggi_netem(percorso)


class TestRafficaEBanda(unittest.TestCase):
    def test_perdita_media(self) -> None:
        self.assertAlmostEqual(perdita_media_raffica(1, 30, 70, 0.1), 70 / 31 + 0.1 * 30 / 31)
        self.assertAlmostEqual(perdita_media_raffica(0, 0, 70, 0.1), 0.1)       # resta nello stato buono

    def test_fattore_varianza(self) -> None:
        # profilo 13: m = 2,35 %, λ = 0,69 → varianza circa 3,95 volte quella di perdite indipendenti
        self.assertAlmostEqual(fattore_varianza_raffica(1, 30, 70, 0.1), 3.953, places=2)
        self.assertGreater(fattore_varianza_raffica(2, 20, 70, 0.1), 1.0)
        # catena senza memoria (p + r = 1) o ferma (p = r = 0): come perdite indipendenti
        self.assertEqual(fattore_varianza_raffica(50, 50, 70, 0.1), 1.0)
        self.assertEqual(fattore_varianza_raffica(0, 0, 70, 0.1), 1.0)
        self.assertEqual(fattore_varianza_raffica(1, 30, 0.1, 0.1), 1.0)        # stessa perdita nei due stati

    def test_note_con_la_banda(self) -> None:
        senza = NetemScenario({"ens1": "25 ms", "eno1": "25 ms"}, {"ens1": 25.0, "eno1": 25.0}, None)
        self.assertEqual(note_controlli(senza, False), {})
        self.assertEqual(note_controlli(senza, True), {GIRO_PING: NOTA_PING})
        con = NetemScenario(senza.descrizione, senza.ritardi_ms, None, banda_mbit=20.0)
        # i tempi che contengono un FRAME crescono anche del tempo di trasmissione, e se la banda non basta le
        # immagini aspettano nel PC (giro PC ↔ GW): non si giudicano
        nota = nota_banda(20.0)
        self.assertEqual(note_controlli(con, False), {"frame.gateway_andata_us": nota, RETE_GATEWAY: nota,
                                                      "frame.rete_lato_paziente_us": nota})
        self.assertIn("a 20 Mbit/s un'immagine impiega anche il tempo per passare (circa 35 KB in 14 ms)", nota)
        self.assertIn("(circa 35 KB in 36 ms)", nota_banda(8.0))

    def test_tcp_con_la_banda_e_le_raffiche(self) -> None:
        # perdita 0,01 % con RTT 52 ms: Mathis circa 27 Mbit/s, ma netem limita a 8: il video da 8,6 non ci sta
        def riga(nome: str, perdita: Dict[str, Any]) -> Dict[str, Any]:
            return {"nome": nome, "perdita": perdita, "ritardi_ms": {"ens1": 25.0, "eno1": 25.0},
                    "video": {"bitrate_offerto_mbit_s": 8.6}, "misure": {"rete_gateway": {"mediana_ms": 2.0}}}
        senza_banda = riga("A", {"impostata_pct": {"ens1": 0.01}})
        con_banda = riga("B", {"impostata_pct": {"ens1": 0.01}, "banda_mbit": 8.0, "a_raffica": True})
        _tcp([senza_banda, con_banda], "A", [])
        self.assertTrue(senza_banda["perdita"]["tcp"]["regge"])
        tcp = con_banda["perdita"]["tcp"]
        self.assertEqual((tcp["rtt_ms"], tcp["banda_mbit_s"], tcp["a_raffica"], tcp["regge"]), (52.0, 8.0, True, False))
        self.assertGreater(tcp["massimo_mbit_s"], 20)

    def test_tcp_con_rete_gw_non_applicabile_usa_lo_stesso_server(self) -> None:
        # con la banda la riga "rete + GW" non ha riferimento: l'RTT di base viene da vid-onnx_normale, come nei
        # controlli, e non dal riferimento principale ("normale", un altro server)
        def riga(nome: str, rete_ms: Optional[float], perdita: Dict[str, Any], netem: str = "nessuno") -> Dict[str, Any]:
            return {"nome": nome, "perdita": perdita, "ritardi_ms": {"ens1": 25.0, "eno1": 25.0},
                    "video": {"bitrate_offerto_mbit_s": 8.6}, "misure": {"rete_gateway": {"mediana_ms": rete_ms}},
                    "netem": {"ens1": netem, "eno1": netem}}
        scenario = {"impostata_pct": {"ens1": 0.01}, "banda_mbit": 20.0}
        controlli = [{"scenario": "vid-onnx_p15-r25b20", "chiave": "rete_gateway", "esito": "non applicabile",
                      "riferimento_ms": None}]
        righe = [riga("normale", 5.0, {}), riga("vid-onnx_normale", 2.0, {}),
                 riga("vid-onnx_p15-r25b20", 60.0, dict(scenario), "25 ms, banda 20 Mbit/s")]
        _tcp(righe, "normale", controlli)
        self.assertEqual(righe[2]["perdita"]["tcp"]["rtt_ms"], 52.0)
        # un "vid-onnx_normale" lanciato per sbaglio con netem non fa da base: si passa a "normale"
        righe = [riga("normale", 5.0, {}), riga("vid-onnx_normale", 2.0, {}, "10 ms"),
                 riga("vid-onnx_p15-r25b20", 60.0, dict(scenario), "25 ms, banda 20 Mbit/s")]
        _tcp(righe, "normale", controlli)
        self.assertEqual(righe[2]["perdita"]["tcp"]["rtt_ms"], 55.0)


class TestPortaSrt(_ConCartella):
    """La porta UDP del video su SRT: dalla cattura, poi dal filtro di netem (8767 il 05/11, 1234 dal 10/11)."""

    def _cattura(self, nome: str, porta: Optional[int]) -> Path:
        cartella = self.base / nome
        cartella.mkdir()
        udp = f" or udp port {porta}" if porta else ""
        (cartella / "stato_gateway.txt").write_text(
            f"### prima: 2026-11-05T10:00:00\n### filtro di tcpdump: tcp port 8765 or tcp port 8766{udp}\n"
            f"### dopo: 2026-11-05T10:02:00\n### filtro di tcpdump: tcp port 8765 or tcp port 8766{udp}\n", encoding="utf-8")
        return cartella

    def test_dalla_cattura(self) -> None:
        self.assertEqual(porta_srt_della_cattura(self._cattura("a", 8767) / "stato_gateway.txt"), 8767)
        self.assertEqual(porta_srt_della_cattura(self._cattura("b", 1234) / "stato_gateway.txt"), 1234)
        self.assertIsNone(porta_srt_della_cattura(self._cattura("c", None) / "stato_gateway.txt"))     # prima del 05/11
        self.assertIsNone(porta_srt_della_cattura(self.base / "non_esiste.txt"))

    def test_scenario_senza_netem_del_5_novembre(self) -> None:
        # srt_normale del 05/11: nessun netem, quindi niente filtro; la cattura dice 8767 (il guasto della revisione)
        self.assertEqual(porta_srt_scenario([self._cattura("a", 8767)], "nessun netem", 1234), (8767, []))

    def test_dal_filtro_se_la_cattura_non_lo_dice(self) -> None:
        self.assertEqual(porta_srt_scenario([self._cattura("a", None)], f"{FILTRO_APP_VECCHIO}: ...", 1234), (8767, []))
        self.assertEqual(porta_srt_scenario([self._cattura("b", None)], "nessun netem", 1234), (1234, []))

    def test_filtro_vecchio_in_una_giornata_nuova(self) -> None:
        # 02G non rilanciato dopo il 10/11: netem filtrava la 8767, il video viaggiava sulla 1234
        porta, avvisi = porta_srt_scenario([self._cattura("a", 1234)], f"{FILTRO_APP_VECCHIO}: ...", 1234)
        self.assertEqual(porta, 1234)
        self.assertEqual(avvisi, ["netem filtrava UDP 8767, ma il video su SRT viaggiava sulla 1234: netem non toccava SRT "
                                  "(02G-netem-plp.sh non rilanciato dopo il cambio di porta?)"])
        self.assertEqual(porta_srt_filtrata(f"{FILTRO_APP}: ..."), 1234)
        self.assertIsNone(porta_srt_filtrata("nessun netem"))
        # al contrario: netem sulla 1234 ma la cattura registrava la 8767 → una copia vecchia di cattura_gateway.sh
        _, avvisi = porta_srt_scenario([self._cattura("b", 8767)], f"{FILTRO_APP}: ...", 1234)
        self.assertEqual(avvisi, ["netem filtrava UDP 1234, ma il video su SRT viaggiava sulla 8767: netem non toccava SRT "
                                  "(sul GW una copia vecchia di cattura_gateway.sh, o i ponti su un'altra porta?)"])

    def test_catture_con_porte_diverse(self) -> None:
        porta, avvisi = porta_srt_scenario([self._cattura("a", 8767), self._cattura("b", 1234)], "nessun netem", 1234)
        self.assertEqual(porta, 1234)
        self.assertTrue(avvisi[0].startswith("le catture registravano porte UDP diverse (1234, 8767)"), avvisi)


class TestLeggiNetem(_ConCartella):
    def test_nessun_netem(self) -> None:
        netem = self._leggi(_stato("qdisc fq_codel 0: dev ens1 root refcnt 2 limit 10240p", "qdisc fq_codel 0: dev "
                                   "ens1 root refcnt 2 limit 10240p"))
        self.assertTrue(netem.letto)
        self.assertEqual([descrivi_netem(netem.schede[s]) for s in ("ens1", "eno1")], ["nessuno", "nessuno"])

    def test_ritardo_e_pacchetti_durante_la_prova(self) -> None:
        netem = self._leggi(_stato(_netem_plp("delay 10ms", 100, 1), _netem_plp("delay 10ms", 400, 2)))
        self.assertEqual((netem.schede["ens1"].ritardo_ms, netem.schede["ens1"].jitter_ms), (10.0, None))
        self.assertTrue(netem.schede["eno1"].nostro)
        self.assertEqual(netem.pacchetti, {"ens1": 300, "eno1": 300})      # il seme diverso non conta
        self.assertEqual(descrivi_netem(netem.schede["ens1"]), "10 ms")

    def test_jitter_perdita_e_unita(self) -> None:
        for parametri, attesa in (("delay 50ms  5ms", "50 ± 5 ms"), ("delay 50.0ms 5.0ms loss 1%", "50 ± 5 ms, perdita 1 %"),
                                  ("delay 10.0ms", "10 ms"), ("delay 500us", "0,5 ms"), ("delay 1s", "1000 ms"),
                                  ("delay 20ms 2ms 25% loss random 0.5%", "20 ± 2 ms, perdita 0,5 %")):
            with self.subTest(parametri=parametri):
                netem = self._leggi(_stato(_netem_plp(parametri, 5), _netem_plp(parametri, 9)))
                self.assertEqual(descrivi_netem(netem.schede["ens1"]), attesa)

    def test_file_mancante_o_senza_parti(self) -> None:
        self.assertFalse(leggi_netem(self.base / "non_esiste.txt").letto)
        self.assertFalse(self._leggi("qdisc netem 30: dev ens1 parent 1:3 delay 10ms\n").letto)
        self.assertEqual(descrivi_netem(None, letto=False), "sconosciuto")

    def test_netem_cambiato_durante_la_prova(self) -> None:
        netem = self._leggi(_stato(_netem_plp("delay 10ms", 100), _netem_plp("delay 20ms", 5)))
        self.assertTrue(netem.cambiato)
        self.assertEqual(descrivi_prova(netem, "ens1"), "cambiato durante la prova")
        scenario, avvisi = netem_scenario("A", [("A_01", True, netem)])
        self.assertIsNone(scenario.ritardi_ms)                              # non si prende il "dopo"
        self.assertTrue(any("cambiato durante la prova" in a for a in avvisi))
        tolto = self._leggi(_stato(_netem_plp("delay 10ms", 100), "qdisc fq_codel 0: dev ens1 root limit 10240p"))
        self.assertTrue(tolto.cambiato)

    def test_contatore_sceso(self) -> None:
        netem = self._leggi(_stato(_netem_plp("delay 10ms", 500), _netem_plp("delay 10ms", 40)))  # 02G rilanciato
        self.assertFalse(netem.cambiato)
        self.assertEqual(netem.pacchetti["ens1"], -460)
        _, avvisi = netem_scenario("A", [("A_01", True, netem)])
        self.assertTrue(any("è sceso durante la prova" in a for a in avvisi))

    def test_perdita_senza_ritardo(self) -> None:
        for parametri, attesa in (("loss 1%", "perdita 1 %, nessun ritardo"), ("delay 10ms loss 1%", "10 ms, perdita 1 %"),
                                  ("loss 0.1%", "perdita 0,1 %, nessun ritardo"),
                                  ("delay 50ms  5ms loss 0.1%", "50 ± 5 ms, perdita 0,1 %")):
            with self.subTest(parametri=parametri):
                netem = self._leggi(_stato(_netem_plp(parametri, 5), _netem_plp(parametri, 9)))
                self.assertEqual(descrivi_netem(netem.schede["eno1"]), attesa)
                self.assertEqual(netem.pacchetti["eno1"], 4)

    def test_perdita_a_raffica(self) -> None:
        # profili 13 e 14 del prof: la perdita media del modello di Gilbert-Elliott è π_cattivo · (1-h) + π_buono · (1-k)
        for parametri, media, attesa in (
            ("delay 25ms loss gemodel p 1% r 30% 1-h 70% 1-k 0.1%", 2.3548,
             "25 ms, perdita a raffica in media 2,35 % (Gilbert-Elliott: p 1 %, r 30 %, 1-h 70 %, 1-k 0,1 %)"),
            ("delay 25ms loss gemodel p 2% r 20% 1-h 70% 1-k 0.1%", 6.4545,
             "25 ms, perdita a raffica in media 6,45 % (Gilbert-Elliott: p 2 %, r 20 %, 1-h 70 %, 1-k 0,1 %)"),
            ("loss gemodel p 1% r 30% 1-h 70% 1-k 0.1%", 2.3548,
             "perdita a raffica in media 2,35 % (Gilbert-Elliott: p 1 %, r 30 %, 1-h 70 %, 1-k 0,1 %), nessun ritardo"),
        ):
            with self.subTest(parametri=parametri):
                netem = self._leggi(_stato(_netem_plp(parametri, 5), _netem_plp(parametri, 9)))
                ens1 = netem.schede["ens1"]
                self.assertEqual(ens1.raffica[2:], (70.0, 0.1))
                self.assertAlmostEqual(ens1.perdita_pct, media, places=3)
                self.assertEqual(descrivi_netem(ens1), attesa)
                scenario, _ = netem_scenario("A", [("A_01", True, netem)])
                self.assertAlmostEqual(scenario.perdite_pct["ens1"], media, places=3)
                self.assertGreater(scenario.fattori_varianza["ens1"], 1.0)

    def test_perdite_piccolissime_con_l_esponente(self) -> None:
        # tc stampa con "%g": sotto lo 0,0001 % la perdita diventa "5e-05%"
        netem = self._leggi(_stato(_netem_plp("delay 25ms loss 5e-05%", 5), _netem_plp("delay 25ms loss 5e-05%", 9)))
        self.assertEqual(netem.schede["ens1"].perdita_pct, 5e-05)
        raffica = "loss gemodel p 1e-05% r 30% 1-h 70% 1-k 0%"
        netem = self._leggi(_stato(_netem_plp(raffica, 5), _netem_plp(raffica, 9)))
        self.assertEqual(netem.schede["ens1"].raffica, (1e-05, 30.0, 70.0, 0.0))
        self.assertIn("perdita a raffica in media 2,33e-05 %", descrivi_netem(netem.schede["ens1"]))

    def test_banda(self) -> None:
        for parametri, velocita, banda, attesa in (
            ("delay 25ms", "20Mbit", 20.0, "25 ms, banda 20 Mbit/s"),
            ("delay 25ms loss 1%", "8Mbit", 8.0, "25 ms, perdita 1 %, banda 8 Mbit/s"),
            ("delay 25ms", "500Kbit", 0.5, "25 ms, banda 0,5 Mbit/s"),
            ("delay 25ms", "2500Kbit", 2.5, "25 ms, banda 2,5 Mbit/s"),     # 2.5mbit come la stampa tc
            ("", "20Mbit", 20.0, "nessun ritardo, banda 20 Mbit/s"),
            ("delay 25ms", "10Gbit", None, "25 ms"),                 # il "rate 10gbit" che tiene solo l'ordine
        ):
            with self.subTest(velocita=velocita):
                netem = self._leggi(_stato(_netem_plp(parametri, 5, velocita=velocita),
                                           _netem_plp(parametri, 9, velocita=velocita)))
                self.assertEqual(netem.schede["ens1"].banda_mbit, banda)
                self.assertEqual(descrivi_netem(netem.schede["ens1"]), attesa)
                scenario, _ = netem_scenario("A", [("A_01", True, netem)])
                self.assertEqual(scenario.banda_mbit, banda)
                self.assertEqual(scenario.fattori_varianza, {"ens1": 1.0, "eno1": 1.0})

    def test_filtri_dal_04_11(self) -> None:
        netem = self._leggi(_stato(_netem_plp("delay 10ms", 100), _netem_plp("delay 10ms", 400), _FILTRO))
        self.assertEqual(netem.filtri, {"ens1": FILTRO_PORTA, "eno1": FILTRO_PORTA})
        # le code ripetute scheda per scheda ("delay 99ms") non cambiano né il netem né i contatori di "tc -s"
        self.assertEqual((netem.schede["ens1"].ritardo_ms, netem.pacchetti["ens1"], netem.cambiato), (10.0, 300, False))
        vecchio = self._leggi(_stato(_netem_plp("delay 10ms", 1), _netem_plp("delay 10ms", 2), _FILTRO_VECCHIO))
        self.assertEqual(vecchio.filtri, {"ens1": FILTRO_TUTTO, "eno1": FILTRO_TUTTO})
        altri = self._leggi(_stato(_netem_plp("delay 10ms", 1), _netem_plp("delay 10ms", 2),
                                   {"ens1": _FILTRO_EDO, "eno1": ""}))
        self.assertEqual(altri.filtri, {"ens1": FILTRO_ALTRO, "eno1": FILTRO_NESSUNO})
        senza = self._leggi(_stato(_netem_plp("delay 10ms", 1), _netem_plp("delay 10ms", 2)))
        self.assertEqual(senza.filtri, {})                                 # catture fatte prima del 04/11

    def test_filtro_con_spazi_e_ordine_diversi(self) -> None:
        righe = _FILTRO["eno1"].splitlines()
        mescolate = [righe[0], righe[2].replace(" ", "  "), "\tmatch 223d0000/ffff0000 at 20  ",
                     righe[3].replace(" ", "   "), "match 00060000/00ff0000 at 8"]
        self.assertEqual(tipo_filtro("eno1", mescolate), FILTRO_PORTA)
        self.assertEqual(tipo_filtro("ens1", _FILTRO["eno1"].splitlines()), FILTRO_ALTRO)       # indirizzo dell'altra
        senza_porta = [r for r in _FILTRO["ens1"].splitlines() if " at 20" not in r]
        self.assertEqual(tipo_filtro("ens1", senza_porta), FILTRO_ALTRO)   # né quello di oggi né quello vecchio
        self.assertEqual(tipo_filtro("ens1", []), FILTRO_NESSUNO)

    def test_nostro_solo_se_non_c_e_altro(self) -> None:
        # solo filtri u32, un solo "flowid 1:3" e solo le nostre righe "match", come in gw_netem.sh e 02G
        udp = stampa_filtro(["match", "ip", "dst", "10.66.2.2/32", "match", "ip", "protocol", "17", "0xff",
                             "flowid", "1:3"])
        due_flowid = _FILTRO["ens1"] + stampa_filtro(["match", "ip", "dst", "10.66.2.2/32", "flowid", "1:2"])
        quattro_righe = _FILTRO["ens1"] + "  match 00000000/00000000 at 0\n"
        senza_flowid = "".join(r + "\n" for r in _FILTRO["ens1"].splitlines() if "flowid" not in r)
        for nome, testo in (("u32 + fw", _FILTRO["ens1"] + _FILTRO_EDO), ("udp", udp), ("due flowid", due_flowid),
                            ("quattro match", quattro_righe), ("senza flowid", senza_flowid),
                            ("vecchio + fw", _FILTRO_VECCHIO["ens1"] + _FILTRO_EDO)):
            with self.subTest(nome):
                self.assertEqual(tipo_filtro("ens1", testo.splitlines()), FILTRO_ALTRO)
        self.assertEqual(tipo_filtro("ens1", _FILTRO_VECCHIO["ens1"].splitlines()), FILTRO_TUTTO)

    def test_due_filtri_dal_05_11(self) -> None:
        # TCP 8765 + UDP 1234 (dal 10/11), come li stampa tc (anche con "*flowid", senza "not_in_hw" e con l'UDP prima)
        for scheda in ("ens1", "eno1"):
            self.assertEqual(tipo_filtro(scheda, filtri_plp(scheda).splitlines()), FILTRO_APP)
            girati = [r.replace(" flowid", " *flowid").replace(" not_in_hw", "") for r in
                      stampa_filtro(argomenti_srt(scheda)).splitlines() + stampa_filtro(argomenti_plp(scheda)).splitlines()]
            self.assertEqual(tipo_filtro(scheda, girati), FILTRO_APP)
            # TCP 8765 + UDP 8767: le giornate dal 05/11 al 09/11
            self.assertEqual(tipo_filtro(scheda, filtri_plp(scheda, 8767).splitlines()), FILTRO_APP_VECCHIO)
        stampato = """filter parent 1: protocol ip pref 2 u32 chain 0
filter parent 1: protocol ip pref 2 u32 chain 0 fh 800: ht divisor 1
filter parent 1: protocol ip pref 2 u32 chain 0 fh 800::800 order 2048 key ht 800 bkt 0 flowid 1:3 not_in_hw
  match 0a420202/ffffffff at 16
  match 00060000/00ff0000 at 8
  match 0000223d/0000ffff at 20
filter parent 1: protocol ip pref 2 u32 chain 0 fh 800::801 order 2049 key ht 800 bkt 0 flowid 1:3 not_in_hw
  match 0a420202/ffffffff at 16
  match 00110000/00ff0000 at 8
  match 0000223f/0000ffff at 20"""
        self.assertEqual(tipo_filtro("ens1", stampato.splitlines()), FILTRO_APP_VECCHIO)     # 223f = 8767: 05/11
        self.assertEqual(tipo_filtro("ens1", stampato.replace("0000223f", "000004d2").splitlines()), FILTRO_APP)  # 1234
        self.assertEqual(tipo_filtro("eno1", stampato.splitlines()), FILTRO_ALTRO)     # indirizzi dell'altra scheda
        altra_porta = filtri_plp("ens1").replace("000004d2/0000ffff", "000004d3/0000ffff")
        for nome, testo in (("i nostri due + fw", filtri_plp("ens1") + _FILTRO_EDO), ("UDP su un'altra porta", altra_porta),
                            ("solo UDP", stampa_filtro(argomenti_srt("ens1")))):
            with self.subTest(nome):
                self.assertEqual(tipo_filtro("ens1", testo.splitlines()), FILTRO_ALTRO)
        netem = self._leggi(_stato(_netem_plp("delay 50ms", 1), _netem_plp("delay 50ms", 9),
                                   {s: filtri_plp(s) for s in ("ens1", "eno1")}))
        self.assertEqual(netem.filtri, {"ens1": FILTRO_APP, "eno1": FILTRO_APP})
        testo, avvisi = filtro_scenario("vid-onnx_ritardo50j5", [("vid-onnx_ritardo50j5_01", True, netem)])
        self.assertEqual((testo, avvisi), (f"{FILTRO_APP}: PING degli orologi, ICMP e NTP fuori da netem", []))
        self.assertEqual(porta_srt_del_filtro(testo), 1234)
        vecchio = self._leggi(_stato(_netem_plp("delay 50ms", 1), _netem_plp("delay 50ms", 9),
                                     {s: filtri_plp(s, 8767) for s in ("ens1", "eno1")}))
        testo, avvisi = filtro_scenario("srt_ritardo50j5", [("srt_ritardo50j5_01", True, vecchio)])
        self.assertEqual((testo, avvisi), (f"{FILTRO_APP_VECCHIO}: PING degli orologi, ICMP e NTP fuori da netem", []))
        self.assertEqual(porta_srt_del_filtro(testo), 8767)          # la perdita SRT del 05/11 si conta sulla 8767
        self.assertEqual(porta_srt_del_filtro("senza GW"), 1234)

    def test_righe_attese_come_le_stampa_iproute2(self) -> None:
        # le righe che gli script cercano sono quelle che u32 di iproute2 crea per il comando di 02G-netem-plp.sh
        for scheda in ("ens1", "eno1"):
            stampate = [r.strip() for r in _FILTRO[scheda].splitlines() if r.strip().startswith("match")]
            self.assertEqual(tuple(stampate), righe_filtro_plp(scheda))
        self.assertEqual(righe_filtro_plp("ens1"), ("match 0a420202/ffffffff at 16", "match 00060000/00ff0000 at 8",
                                                    "match 0000223d/0000ffff at 20"))
        self.assertEqual(righe_filtro_plp("eno1"), ("match 0a420101/ffffffff at 16", "match 00060000/00ff0000 at 8",
                                                    "match 223d0000/ffff0000 at 20"))
        self.assertEqual(righe_filtro_plp("ens1", 8767, 17), ("match 0a420202/ffffffff at 16",
                                                              "match 00110000/00ff0000 at 8", "match 0000223f/0000ffff at 20"))

    def test_netem_non_plp_e_parte_dopo_mancante(self) -> None:
        netem = self._leggi(_stato("qdisc netem 8001: dev ens1 root refcnt 2 limit 1000 delay 10ms", None))
        self.assertFalse(netem.schede["ens1"].nostro)
        self.assertIn("non PLP", descrivi_netem(netem.schede["ens1"]))
        self.assertIsNone(netem.pacchetti["ens1"])


class TestNetemScenario(_ConCartella):
    def _prova(self, parametri: str, pacchetti: int = 300) -> NetemProva:
        return self._leggi(_stato(_netem_plp(parametri, 0), _netem_plp(parametri, pacchetti)))

    def test_stesso_netem(self) -> None:
        netem, avvisi = netem_scenario("ritardo10", [("ritardo10_01", True, self._prova("delay 10ms")),
                                                     ("ritardo10_02", True, self._prova("delay 10ms"))])
        self.assertEqual((netem.ritardi_ms, netem.descrizione["ens1"], avvisi), ({"ens1": 10.0, "eno1": 10.0}, "10 ms", []))

    def test_netem_diverso_tra_le_prove(self) -> None:
        netem, avvisi = netem_scenario("A", [("A_01", True, self._prova("delay 10ms")),
                                             ("A_02", True, self._prova("delay 20ms"))])
        self.assertIsNone(netem.ritardi_ms)
        self.assertTrue(any("diverso da una prova all'altra" in a for a in avvisi))

    def test_prova_esclusa_diversa_avvisa_ma_non_toglie_il_netem(self) -> None:
        netem, avvisi = netem_scenario("A", [("A_01", True, self._prova("delay 10ms")),
                                             ("A_02", False, self._prova("delay 20ms"))])
        self.assertEqual(netem.ritardi_ms, {"ens1": 10.0, "eno1": 10.0})
        self.assertEqual(len(avvisi), 1)

    def test_netem_che_non_trattiene_niente_e_versi_diversi(self) -> None:
        _, avvisi = netem_scenario("A", [("A_01", True, self._prova("delay 10ms", pacchetti=0))])
        self.assertTrue(any("non ha trattenuto nessun pacchetto" in a for a in avvisi))
        solo_andata = self._leggi(_stato(_netem_plp("delay 10ms", 0).split("\nqdisc prio 1: dev eno1")[0],
                                         _netem_plp("delay 10ms", 9).split("\nqdisc prio 1: dev eno1")[0]))
        netem, avvisi = netem_scenario("B", [("B_01", True, solo_andata)])
        self.assertEqual(netem.ritardi_ms, {"ens1": 10.0, "eno1": 0.0})
        self.assertTrue(any("diverso nei due versi" in a for a in avvisi))

    def test_tutto_sconosciuto(self) -> None:
        netem, avvisi = netem_scenario("C", [("C_01", True, NetemProva(False))])
        self.assertEqual((netem.ritardi_ms, netem.descrizione["eno1"], avvisi), (None, "sconosciuto", []))

    def test_solo_perdita(self) -> None:
        netem, avvisi = netem_scenario("solo_perdita1", [("solo_perdita1_01", True, self._prova("loss 1%"))])
        self.assertEqual((netem.ritardi_ms, netem.descrizione, avvisi),
                         ({"ens1": 0.0, "eno1": 0.0}, {"ens1": "perdita 1 %, nessun ritardo",
                                                       "eno1": "perdita 1 %, nessun ritardo"}, []))
        self.assertEqual(netem.perdite_pct, {"ens1": 1.0, "eno1": 1.0})
        netem, _ = netem_scenario("p01", [("p01_01", True, self._prova("delay 50ms 5ms loss 0.1%"))])
        self.assertEqual(netem.perdite_pct, {"ens1": 0.1, "eno1": 0.1})
        netem, _ = netem_scenario("perdita001", [("perdita001_01", True, self._prova("delay 50ms 5ms loss 0.01%"))])
        self.assertEqual((netem.perdite_pct, netem.ritardi_ms, netem.descrizione["ens1"]),
                         ({"ens1": 0.01, "eno1": 0.01}, {"ens1": 50.0, "eno1": 50.0}, "50 ± 5 ms, perdita 0,01 %"))
        self.assertIsNone(netem_scenario("C", [("C_01", True, NetemProva(False))])[0].perdite_pct)

    def test_filtro_dello_scenario(self) -> None:
        def prova(filtri: Optional[Dict[str, str]], parametri: str = "delay 10ms") -> NetemProva:
            return self._leggi(_stato(_netem_plp(parametri, 0), _netem_plp(parametri, 9), filtri))

        testo, avvisi = filtro_scenario("A", [("A_01", True, prova(_FILTRO)), ("A_02", True, prova(_FILTRO))])
        self.assertTrue(testo.startswith(FILTRO_PORTA) and not avvisi, testo)
        testo, avvisi = filtro_scenario("B", [("B_01", True, prova(_FILTRO_VECCHIO))])
        self.assertEqual(testo, FILTRO_TUTTO)
        self.assertTrue(any("netem non solo sull'app" in a for a in avvisi))
        testo, _ = filtro_scenario("C", [("C_01", True, prova(None))])
        self.assertTrue(testo.startswith("non registrato"), testo)
        normale = self._leggi(_stato("qdisc fq_codel 0: dev ens1 root", "qdisc fq_codel 0: dev ens1 root"))
        self.assertEqual(filtro_scenario("D", [("D_01", True, normale)]), ("nessun netem", []))


class TestControlli(unittest.TestCase):
    def test_tolleranza(self) -> None:
        self.assertEqual([esito(c, a) for c, a in ((10.9, 10), (11.1, 10), (104, 100), (111, 100), (0.5, 0))],
                         ["OK", "da controllare", "OK", "da controllare", "OK"])

    @staticmethod
    def _scenario(nome: str, ritardo: Optional[float], andata: Optional[float] = None, ritorno: Optional[float] = None,
                  rete: Optional[float] = None, giri: Tuple[Optional[float], Optional[float]] = (None, None),
                  totale: Optional[float] = None, jitter: Optional[float] = None, ping: Optional[float] = None,
                  senza_netem: Optional[bool] = None, note: Optional[Dict[str, str]] = None) -> ScenarioControllo:
        ritardi: Optional[Dict[str, float]] = None if ritardo is None else {"ens1": ritardo, "eno1": ritardo}
        return ScenarioControllo(nome, ritardi, {
            "frame.gateway_andata_us": andata, "frame.gateway_ritorno_us": ritorno, RETE_GATEWAY: rete,
            "frame.rete_lato_paziente_us": giri[0], "frame.rete_lato_server_us": giri[1], "frame.totale_us": totale,
            GIRO_PING: ping,
        }, jitter, senza_netem, note or {})

    @staticmethod
    def _righe(righe: List[Dict[str, object]]) -> Dict[str, Tuple[object, object]]:
        return {str(r["chiave"]): (r["crescita_ms"], r["esito"]) for r in righe}

    def test_crescite_rispetto_al_riferimento(self) -> None:
        riferimento, righe = controlli_netem([
            self._scenario("vuoto", 0),                                          # senza dati: non fa da riferimento
            self._scenario("altro", 0, 0.1, 0.1, 3.0, (0.5, 0.6), 26.0),
            self._scenario("normale", 0, 0.03, 0.03, 2.9, (0.5, 0.6), 25.0, ping=2.39),   # "normale" vince se c'è
            self._scenario("ritardo10", 10, 10.05, 13.0, 23.1, (0.7, 0.6), 45.2, ping=2.5),
            self._scenario("ignoto", None, 50, 50, 103, (0.5, 0.6), 125),         # netem non noto: niente controllo
        ])
        self.assertEqual(riferimento, "normale")
        self.assertEqual({r["scenario"] for r in righe}, {"ritardo10"})
        self.assertEqual(self._righe(righe), {
            "gateway_andata": (10.02, "OK"), "gateway_ritorno": (12.97, "da controllare"), "rete_gateway": (20.2, "OK"),
            "giro_pc_gateway": (0.2, "OK"), "giro_gateway_server": (0.0, "OK"), "totale_mano": (20.2, "solo informazione"),
            "giro_ping": (0.11, "OK"),
        })
        self.assertEqual({r["riferimento"] for r in righe}, {"normale"})

    def test_il_tempo_del_server_non_cambia_l_esito(self) -> None:
        # MediaPipe 14 ms nel riferimento e 23 ms con netem (mano davanti alla webcam): t1 → t11 cresce di 29 ms,
        # la rete + gateway solo dei 20 ms di netem
        for totale in (2.9 + 14 + 20, 2.9 + 23 + 20):
            _, righe = controlli_netem([self._scenario("normale", 0, 0.03, 0.03, 2.9, (0.5, 0.6), 2.9 + 14),
                                        self._scenario("ritardo10", 10, 10.03, 10.03, 22.9, (0.5, 0.6), totale)])
            self.assertEqual(self._righe(righe)["rete_gateway"], (20.0, "OK"))
            self.assertEqual(self._righe(righe)["totale_mano"][1], "solo informazione")

    def test_jitter_allarga_la_tolleranza_solo_del_frame(self) -> None:
        base = self._scenario("normale", 0, 0.05, 0.04, 2.9, (0.5, 0.6), 17.0)
        for in_piu, andata, ritorno in ((8.0, "OK", "da controllare"), (20.0, "da controllare", "da controllare")):
            _, righe = controlli_netem([base, self._scenario("ritardo50j5", 50, 50.05 + in_piu, 50.04 + in_piu,
                                                             102.9 + in_piu, (0.5, 0.6), 117.0, jitter=5.0)])
            esiti = self._righe(righe)
            self.assertEqual((esiti["gateway_andata"][1], esiti["gateway_ritorno"][1]), (andata, ritorno), in_piu)
        tolleranze = {r["chiave"]: r["tolleranza_ms"] for r in righe}
        self.assertEqual((tolleranze["gateway_andata"], tolleranze["gateway_ritorno"], tolleranze["rete_gateway"]),
                         (12.5, 5.0, 12.5))

    def test_netem_sulla_scheda_sbagliata_fa_crescere_un_giro(self) -> None:
        _, righe = controlli_netem([self._scenario("normale", 0, 0.03, 0.03, 2.9, (0.5, 0.6), 17.0),
                                    self._scenario("ritardo10", 10, 0.03, 10.03, 22.9, (10.5, 0.6), 37.0)])
        esiti = self._righe(righe)
        self.assertEqual(esiti["giro_pc_gateway"], (10.0, "da controllare"))    # tolleranza max(1, 10 % di 20) = 2
        self.assertEqual(esiti["giro_gateway_server"], (0.0, "OK"))

    def test_riferimento_scelto_tempo_per_tempo(self) -> None:
        # giornata del solo gateway nel riferimento: t2 → t3 e t7 → t9 si controllano lo stesso
        _, righe = controlli_netem([self._scenario("normale", 0, 0.03, 0.03),
                                    self._scenario("ritardo10", 10, 10.03, 10.03, 22.9, (0.5, 0.6), 37.0)])
        esiti = self._righe(righe)
        self.assertEqual((esiti["gateway_andata"], esiti["gateway_ritorno"]), ((10.0, "OK"), (10.0, "OK")))
        self.assertEqual(esiti["rete_gateway"], (None, "senza riferimento"))

    def test_senza_riferimento(self) -> None:
        riferimento, righe = controlli_netem([self._scenario("ritardo50", 50, 50.1, 50.1, 103, (0.5, 0.6), 125.0,
                                                             ping=2.4)])
        self.assertIsNone(riferimento)
        self.assertEqual({r["esito"] for r in righe}, {"senza riferimento", "solo informazione"})
        self.assertEqual({r["crescita_ms"] for r in righe}, {None})
        self.assertEqual(self._righe(righe)["rete_gateway"], (None, "senza riferimento"))

    def test_ping_che_cresce_con_netem(self) -> None:
        # PING dentro netem: la richiesta del prof non è rispettata
        _, righe = controlli_netem([self._scenario("normale", 0, 0.03, 0.03, ping=2.39),
                                    self._scenario("ritardo10", 10, 10.03, 10.03, ping=22.39)])
        self.assertEqual(self._righe(righe)["giro_ping"], (20.0, "da controllare"))
        self.assertEqual([r["tolleranza_ms"] for r in righe if r["chiave"] == "giro_ping"], [2.0])

    def test_riferimento_della_stessa_configurazione(self) -> None:
        # 05/11: niente "normale"; vid-onnx_ritardo10 si confronta con vid-onnx_normale (lo stesso server)
        scenari = [self._scenario("imm-tf_normale", 0, 0.03, 0.03, 2.9), self._scenario("vid-onnx_normale", 0, 0.05,
                                                                                         0.05, 2.5),
                   self._scenario("vid-onnx_ritardo10", 10, 10.05, 10.05, 22.5), self._scenario("ritardo10", 10, 10.0,
                                                                                               10.0, 22.9)]
        principale, righe = controlli_netem(scenari)
        self.assertEqual(principale, "vid-onnx_normale")
        rete = {r["scenario"]: (r["riferimento"], r["crescita_ms"]) for r in righe if r["chiave"] == "rete_gateway"}
        self.assertEqual(rete, {"vid-onnx_ritardo10": ("vid-onnx_normale", 20.0), "ritardo10": ("imm-tf_normale", 20.0)})

    def test_solo_perdita_controlla_i_tempi_che_non_devono_crescere(self) -> None:
        scenari = [self._scenario("solo_perdita1", 0, 0.9, 0.8, ping=2.45, senza_netem=False),
                   self._scenario("veloce", 0, 0.03, 0.03, ping=2.1, senza_netem=True),
                   self._scenario("normale", 0, 0.03, 0.03, ping=2.39, senza_netem=True)]
        riferimento, righe = controlli_netem(scenari)
        self.assertEqual((riferimento, self._righe(righe)), ("normale", {
            "gateway_andata": (0.87, "OK"), "gateway_ritorno": (0.77, "OK"), "rete_gateway": (None, "nessun dato"),
            "giro_pc_gateway": (None, "nessun dato"), "giro_gateway_server": (None, "nessun dato"),
            "giro_ping": (0.06, "OK")}))                    # attesa 0: niente t1 → t11, che è solo informazione
        # un netem di sola perdita non fa mai da riferimento
        _, righe = controlli_netem([scenari[0], self._scenario("ritardo10", 10, 10.03, 10.03, ping=2.4)])
        self.assertEqual(self._righe(righe)["giro_ping"], (None, "senza riferimento"))

    def test_ping_con_le_immagini_non_applicabile(self) -> None:
        _, righe = controlli_netem([self._scenario("normale", 0, 0.03, 0.03, ping=2.39),
                                    self._scenario("ritardo10", 10, 10.03, 10.03, ping=22.39,
                                                   note={GIRO_PING: "PING con le immagini"})])
        [riga] = [r for r in righe if r["chiave"] == "giro_ping"]
        self.assertEqual((riga["esito"], riga["crescita_ms"], riga["misurato_ms"], riga["riferimento"]),
                         ("non applicabile", None, None, None))
        self.assertEqual(self._righe(righe)["gateway_andata"], (10.0, "OK"))


class TestReportCompleto(_ConCartella):
    def setUp(self) -> None:
        super().setUp()
        self.catture, self.pc = self.base / "catture", self.base / "pc"
        self.catture.mkdir()
        self.pc.mkdir()

    def _report(self, **opzioni: object) -> Path:
        opzioni.setdefault("pdf", False)            # il PDF ha i suoi controlli (test_report_pdf.py)
        opzioni.setdefault("server", ())            # mai le cartelle vere del server IA
        opzioni.setdefault("appendici", None)       # né le appendici vere
        cfg = ConfigReport(_GIORNO, self.catture, self.pc, self.base / "report", **opzioni)
        with redirect_stderr(StringIO()):
            return crea_report(cfg)

    def test_giornata_con_netem(self) -> None:
        for nome, ora in (("normale_01", "100000"), ("normale_02", "100500")):
            scrivi_prova_finta(self.catture, self.pc, nome, f"{_GIORNO}_{ora}")
        for nome, ora in (("ritardo10_01", "110000"), ("ritardo10_02", "110500")):
            scrivi_prova_finta(self.catture, self.pc, nome, f"{_GIORNO}_{ora}", andata_gateway_us=10_050,
                               ritorno_gateway_us=10_040)
            (self.catture / f"{nome}_gateway_{_GIORNO}_{ora}" / "stato_gateway.txt").write_text(
                _stato(_netem_plp("delay 10ms", 100, 1), _netem_plp("delay 10ms", 260, 2)), encoding="utf-8")
        cartella = self._report(note="visore DIRETTA")
        dati = json.loads((cartella / "report_netem.json").read_text(encoding="utf-8"))
        self.assertEqual([s["nome"] for s in dati["scenari"]], ["normale", "ritardo10"])
        self.assertEqual([s["netem"]["ens1"] for s in dati["scenari"]], ["nessuno", "10 ms"])
        self.assertEqual(dati["scenari"][1]["prove_usate"], ["ritardo10_01", "ritardo10_02"])
        self.assertEqual(dati["riferimento"], "normale")
        self.assertEqual([(c["chiave"], c["crescita_ms"], c["esito"]) for c in dati["controlli"]], [
            ("gateway_andata", 10.0, "OK"), ("gateway_ritorno", 10.0, "OK"), ("rete_gateway", 20.0, "OK"),
            ("giro_pc_gateway", 0.0, "OK"), ("giro_gateway_server", 0.0, "OK"), ("totale_mano", 20.0, "solo informazione"),
            ("giro_ping", None, "nessun dato"),                         # le prove finte qui non hanno PING
        ])
        # rete + gateway frame per frame = (t11 − t1) − (t5 − t4): 1 + 0,05 + 0,5 + 0,3 + 0,04 + 0,5 ms senza netem
        self.assertEqual(dati["scenari"][0]["misure"]["rete_gateway"]["mediana_ms"], 2.39)
        testo = (cartella / "report_netem.md").read_text(encoding="utf-8")
        for titolo in ("## 1. Cosa è stato misurato", "## 4. Controllo di netem", "## 8. Da controllare", "## 10. File"):
            self.assertIn(titolo, testo)
        self.assertIn("Note: visore DIRETTA", testo)
        # latenza percepita in testa: t1 → MANO arrivata nel visore (finta: t11 − t1 + 0,4 ms = 16,79 ms)
        self.assertLess(testo.index("## Latenza percepita (punto 5 del prof)"), testo.index("## 1. Cosa è stato misurato"))
        self.assertIn("| normale | cavo + GW, video su TCP | 16,79 (16,79) | **inavvertibile** | inavvertibile |", testo)
        self.assertIn("| ritardo10 | rete + gateway: (t11 − t1) − (t5 − t4) | 20,00 | 2,00 | 22,39 | 2,39 (normale) "
                      "| 20,00 | **OK** |", testo)
        self.assertIn("| rete + gateway: (t11 − t1) − (t5 − t4) | 2,39 (2,39) | 22,39 (22,39) |", testo)
        self.assertIn("Riferimento principale (senza netem): **normale**", testo)
        giornata = cartella / dati["cartelle"]["giornata"]
        self.assertTrue((giornata / "riepilogo.md").is_file() and (giornata / "tabella_risultati.md").is_file())
        self.assertEqual(len(dati["orologi"]), 4)                   # i PING finti sono vuoti: si dice, non si ferma
        self.assertTrue(all(f in dati["grafici"] for f in ("schema_punti_misura.png", "grafico_barre_tempi.png",
                                                           "grafico_barre_impilate.png", "grafico_controllo_netem.png"))
                        or dati["nota_grafici"])
        # dal 04/11: perdita contata dalle catture (le catture finte non perdono niente), video, barre impilate
        for scenario in dati["scenari"]:
            self.assertEqual({s: v["esito"] for s, v in scenario["perdita"]["app"].items()},
                             {"ens1": "nessuno buttato", "eno1": "nessuno buttato"})
            self.assertEqual(scenario["perdita"]["app"]["ens1"]["dati_entrati"], 8)     # 2 prove × (HTTP + 3 FRAME)
        self.assertEqual(dati["scenari"][0]["video"]["immagini"], 0)     # paziente_frame.csv finto: senza jpeg_byte
        grafica = {t["tratto"]: t["media_ms"] for t in dati["scenari"][1]["scomposizione"]["grafica"]}
        self.assertEqual(grafica["t2 → t3  dentro il GW"], 10.05)
        self.assertEqual(grafica["t1 → t2  PC → GW"], 0.75)                  # metà del giro PC ↔ GW (1 + 0,5 ms)
        for titolo in ("### I due anelli affiancati", "## 5. Perdita", "### Barre impilate", "## 6. Jitter",
                       "## 7. Orologi"):
            self.assertIn(titolo, testo)
        self.assertIsNone(dati["pdf"])

    def test_perdita_senza_le_prove_con_buchi_di_tcpdump(self) -> None:
        scrivi_prova_finta(self.catture, self.pc, "normale_01", f"{_GIORNO}_100000")
        scrivi_prova_finta(self.catture, self.pc, "normale_02", f"{_GIORNO}_100500", persi=3)
        dati = json.loads((self._report(includi_tutte=True) / "report_netem.json").read_text(encoding="utf-8"))
        [scenario] = dati["scenari"]
        self.assertEqual(len(scenario["prove_usate"]), 2)                       # i tempi usano tutte e due
        self.assertEqual(len(scenario["perdita"]["prove_contate"]), 1)          # la perdita solo quella buona
        self.assertTrue(any("tcpdump ha perso pacchetti" in a for a in dati["avvisi"]))

    def test_srt_e_wifi_con_i_tempi_del_pc(self) -> None:
        scrivi_prova_finta(self.catture, self.pc, "normale_01", f"{_GIORNO}_100000")
        scrivi_prova_finta(self.catture, self.pc, "srt_normale_01", f"{_GIORNO}_101000")
        scrivi_prova_finta(self.catture, self.pc, "wifi_01", f"{_GIORNO}_102000", scrivi_catture=False)
        cartella = self._report()
        dati = json.loads((cartella / "report_netem.json").read_text(encoding="utf-8"))
        scenari = {s["nome"]: s for s in dati["scenari"]}
        self.assertEqual([(n, s["solo_pc"], s["netem"]["ens1"]) for n, s in scenari.items()],
                         [("normale", False, "nessuno"), ("srt_normale", True, "nessuno"), ("wifi", True, "senza GW")])
        for nome in ("srt_normale", "wifi"):        # t1 → t11 dal PC: 1 + 0,05 + 0,5 + 14 + 0,3 + 0,04 + 0,5 ms
            self.assertEqual(scenari[nome]["misure"]["totale_mano"]["mediana_ms"], 16.39)
        self.assertEqual(scenari["srt_normale"]["perdita"]["protocollo"], "UDP")
        self.assertEqual(scenari["wifi"]["collegamento"], "Wi-Fi, senza GW")
        self.assertIn(("wifi_01", True), [(p["prova"], p["usata"]) for p in dati["prove"]])
        self.assertFalse(any("wifi_01" in a for a in dati["avvisi"]), dati["avvisi"])
        self.assertFalse(any(c["scenario"] in ("srt_normale", "wifi") for c in dati["controlli"]))
        testo = (cartella / "report_netem.md").read_text(encoding="utf-8")
        self.assertIn("### Collegamenti a confronto: cavo + GW, SRT, Wi-Fi, hotspot", testo)
        self.assertIn("| wifi | Wi-Fi, senza GW | senza GW |", testo)

    def test_jitter_rfc3550(self) -> None:
        # andata nel GW 50, 1650, 50 µs: |D| = 1600, 1600 → J = 100, poi 100 + 1500/16 = 193,75 µs
        scrivi_prova_finta(self.catture, self.pc, "normale_01", f"{_GIORNO}_100000", scosse_us=(0, 1600))
        cartella = self._report()
        dati = json.loads((cartella / "report_netem.json").read_text(encoding="utf-8"))
        andata = dati["scenari"][0]["jitter_rfc3550"]["gateway_andata"]
        self.assertEqual((andata["finale_ms"], andata["media_ms"]), (0.194, 0.147))
        self.assertEqual([p["prova"] for p in andata["prove"]], ["normale_01"])
        testo = (cartella / "report_netem.md").read_text(encoding="utf-8")
        self.assertIn("### Jitter come in RFC 3550 (RTP)", testo)
        self.assertIn("| gateway, andata FRAME (t3 − t2) | 0,147 (0,194) |", testo)

    def test_appendici(self) -> None:
        sorgente = self.base / "appendici"
        sorgente.mkdir()
        (sorgente / "jitter_netem.md").write_text("# Appendice: il jitter di netem\n\ntesto ±σ√π\n", encoding="utf-8")
        (sorgente / "altra.md").write_text("senza titolo\n", encoding="utf-8")
        (sorgente / "non_md.txt").write_text("no\n", encoding="utf-8")
        scrivi_prova_finta(self.catture, self.pc, "normale_01", f"{_GIORNO}_100000")
        cartella = self._report(appendici=sorgente)
        dati = json.loads((cartella / "report_netem.json").read_text(encoding="utf-8"))
        self.assertEqual(dati["appendici"], [["appendice_altra.md", "altra"],
                                             ["appendice_jitter_netem.md", "il jitter di netem"]])
        self.assertEqual((cartella / "appendice_jitter_netem.md").read_text(encoding="utf-8"),
                         "# Appendice: il jitter di netem\n\ntesto ±σ√π\n")
        self.assertFalse((cartella / "appendice_non_md.md").exists())
        testo = (cartella / "report_netem.md").read_text(encoding="utf-8")
        self.assertTrue(testo.rstrip().endswith("- [il jitter di netem](appendice_jitter_netem.md)"), testo[-300:])

    def test_appendici_cartella_mancante_o_vuota(self) -> None:
        scrivi_prova_finta(self.catture, self.pc, "normale_01", f"{_GIORNO}_100000")
        (self.base / "vuota").mkdir()
        self.assertEqual(copia_appendici(self.base / "vuota", self.base), [])
        self.assertEqual(copia_appendici(self.base / "non_esiste", self.base), [])
        self.assertEqual(copia_appendici(None, self.base), [])
        dati = json.loads((self._report(appendici=self.base / "non_esiste") / "report_netem.json").read_text(
            encoding="utf-8"))
        self.assertEqual(dati["appendici"], [])
        self.assertFalse(any("appendici" in a for a in dati["avvisi"]))

    def test_pdf_scritto(self) -> None:
        scrivi_prova_finta(self.catture, self.pc, "normale_01", f"{_GIORNO}_100000")
        with mock.patch("report_netem.crea_pdf_esterno", side_effect=lambda c, u, p: u) as finto:
            dati = json.loads((self._report(pdf=True) / "report_netem.json").read_text(encoding="utf-8"))
        self.assertEqual(dati["pdf"], f"report_netem_{_GIORNO}.pdf")
        self.assertEqual(finto.call_args[0][1].name, dati["pdf"])

    def test_pdf_non_riuscito(self) -> None:
        scrivi_prova_finta(self.catture, self.pc, "normale_01", f"{_GIORNO}_100000")
        with mock.patch("report_netem.crea_pdf_esterno", side_effect=RuntimeError("reportlab non c'è")):
            cartella = self._report(pdf=True)
        dati = json.loads((cartella / "report_netem.json").read_text(encoding="utf-8"))
        self.assertIsNone(dati["pdf"])
        testo = (cartella / "report_netem.md").read_text(encoding="utf-8")
        self.assertIn("PDF (report_pdf.py)» non riuscito: RuntimeError: reportlab non c'è", testo)

    def _giornata(self, ping_su: int, filtri: Optional[Dict[str, str]], netem: str = "delay 10ms",
                  andata_us: int = 10_050, ritorno_us: int = 10_040, nome: str = "ritardo10",
                  velocita: str = "10Gbit") -> Dict[str, Any]:
        """normale_01 + <nome>_01 con netem, PING su ping_su; restituisce report_netem.json."""
        scrivi_prova_finta(self.catture, self.pc, "normale_01", f"{_GIORNO}_100000", ping_su=ping_su)
        scrivi_prova_finta(self.catture, self.pc, f"{nome}_01", f"{_GIORNO}_110000", andata_gateway_us=andata_us,
                           ritorno_gateway_us=ritorno_us, ping_su=ping_su)
        (self.catture / f"{nome}_01_gateway_{_GIORNO}_110000" / "stato_gateway.txt").write_text(
            _stato(_netem_plp(netem, 100, 1, velocita), _netem_plp(netem, 260, 2, velocita), filtri), encoding="utf-8")
        self.cartella = self._report()
        return json.loads((self.cartella / "report_netem.json").read_text(encoding="utf-8"))

    def test_ping_fuori_da_netem(self) -> None:
        dati = self._giornata(8766, _FILTRO)
        controlli = {c["chiave"]: c for c in dati["controlli"]}
        # giro (t_d − t_a) − (t_c − t_b) = 1 + 0,05 + 0,5 + 0,3 + 0,04 + 0,5 ms in tutti e due gli scenari
        self.assertEqual((controlli["giro_ping"]["misurato_ms"], controlli["giro_ping"]["crescita_ms"],
                          controlli["giro_ping"]["esito"]), (2.39, 0.0, "OK"))
        self.assertEqual(controlli["rete_gateway"]["esito"], "OK")
        self.assertTrue(dati["scenari"][1]["filtro_netem"].startswith(FILTRO_PORTA))
        testo = (self.cartella / "report_netem.md").read_text(encoding="utf-8")
        self.assertIn("| ritardo10 | giro PING (porta 8766, fuori da netem) | 0,000 | 2,00 | 2,39 | 2,39 (normale) "
                      "| 0,000 | **OK** |", testo)
        self.assertIn("Filtro di netem (quali pacchetti trattiene, da `stato_gateway.txt`): ritardo10: netem solo su "
                      "TCP 8765, senza il video su SRT (filtro del 04/11)", testo)
        prove = json.loads((self.cartella / dati["cartelle"]["giornata"] / "riepilogo.json").read_text(encoding="utf-8"))
        risultati = Path(next(p["risultati"] for p in prove["prove"] if p["prova"] == "ritardo10_01"))
        info = json.loads((risultati / "run_info.json").read_text(encoding="utf-8"))
        self.assertEqual(info["catture"]["lato_paziente"]["messaggi_per_porta"],
                         {"8765": {"frame": 3, "giudizio": 3, "mano": 3}, "8766": {"ping": 3, "pong": 3}})
        self.assertEqual(info["riepilogo"]["messaggi"]["ping"]["abbinati"], 3)

    def test_banda_e_raffiche_nel_report(self) -> None:
        dati = self._giornata(8766, _FILTRO, netem="delay 10ms loss gemodel p 1% r 30% 1-h 70% 1-k 0.1%", nome="banda8",
                              velocita="8Mbit")
        [scenario] = [s for s in dati["scenari"] if s["nome"] == "banda8"]
        self.assertIn("perdita a raffica in media 2,35 %", scenario["netem"]["ens1"])
        self.assertIn("banda 8 Mbit/s", scenario["netem"]["ens1"])
        controlli = {c["chiave"]: c for c in dati["controlli"] if c["scenario"] == "banda8"}
        for chiave in ("gateway_andata", "rete_gateway", "giro_pc_gateway"):
            self.assertEqual((controlli[chiave]["esito"], controlli[chiave]["nota"]), ("non applicabile", nota_banda(8.0)))
        self.assertEqual(controlli["giro_ping"]["nota"], None)
        self.assertEqual(scenario["perdita"]["banda_mbit"], 8.0)
        self.assertTrue(scenario["perdita"]["a_raffica"])
        testo = (self.cartella / "report_netem.md").read_text(encoding="utf-8")
        self.assertIn(f"- **banda8**, «non applicabile»: {nota_banda(8.0)}.", testo)
        self.assertIn("Con la banda limitata da netem (banda8) «Ci sta?» confronta il video", testo)
        self.assertIn("Con le perdite a raffica (banda8) la stima usa la perdita media", testo)
        self.assertIn("il giro PC ↔ GW non si giudica: con la banda limitata da netem a 8 Mbit/s", testo)
        self.assertNotIn("manca lo scenario di riferimento", testo)

    def test_ping_con_le_immagini_non_applicabile(self) -> None:
        dati = self._giornata(8765, None)
        [riga] = [c for c in dati["controlli"] if c["chiave"] == "giro_ping"]
        self.assertEqual((riga["esito"], riga["crescita_ms"]), ("non applicabile", None))
        self.assertEqual(riga["nota"], NOTA_PING)
        self.assertTrue(dati["scenari"][1]["filtro_netem"].startswith("non registrato"))
        self.assertIn("**non applicabile**", (self.cartella / "report_netem.md").read_text(encoding="utf-8"))

    def test_solo_perdita(self) -> None:
        dati = self._giornata(8766, _FILTRO, netem="loss 1%", andata_us=50, ritorno_us=40, nome="solo_perdita1")
        self.assertEqual(dati["scenari"][1]["netem"]["ens1"], "perdita 1 %, nessun ritardo")
        self.assertEqual(dati["riferimento"], "normale")
        self.assertEqual([(c["chiave"], c["crescita_ms"], c["esito"]) for c in dati["controlli"]],
                         [(chiave, 0.0, "OK") for chiave in ("gateway_andata", "gateway_ritorno", "rete_gateway",
                                                             "giro_pc_gateway", "giro_gateway_server", "giro_ping")])
        self.assertTrue(dati["scenari"][1]["perdita"]["spiegazione"].startswith("TCP regge"))

    def test_filtro_vecchio_avvisa(self) -> None:
        dati = self._giornata(8765, _FILTRO_VECCHIO)
        self.assertTrue(any("netem non solo sull'app" in a for a in dati["avvisi"]))

    def test_nessuna_prova(self) -> None:
        cartella = self._report()
        testo = (cartella / "report_netem.md").read_text(encoding="utf-8")
        self.assertIn("Nessuna prova trovata", testo)
        self.assertIn("non riuscito: ValueError: nessuna cartella", testo)

    def test_testo_non_riuscito(self) -> None:
        scrivi_prova_finta(self.catture, self.pc, "normale_01", f"{_GIORNO}_100000")
        with mock.patch("report_netem.testo_report", side_effect=RuntimeError("guasto finto")):
            cartella = self._report()
        testo = (cartella / "report_netem.md").read_text(encoding="utf-8")
        self.assertIn("Il testo non è riuscito", testo)
        self.assertIn("testo del report (report_netem_testo.py)» non riuscito: RuntimeError: guasto finto", testo)
        self.assertTrue((cartella / "report_netem.json").is_file())

    def test_prove_senza_cartella_del_pc(self) -> None:
        scrivi_prova_finta(self.catture, self.pc, "sola_01", f"{_GIORNO}_100000", scrivi_pc=False)
        dati = json.loads((self._report() / "report_netem.json").read_text(encoding="utf-8"))
        self.assertEqual(dati["scenari"][0]["frame"], 0)
        self.assertTrue(any("--includi-tutte" in a for a in dati["avvisi"]))


class TestRigaDiComando(_ConCartella):
    def test_parametri_sbagliati(self) -> None:
        with redirect_stderr(StringIO()):
            with self.assertRaises(SystemExit):
                da_riga_di_comando(["--data", "3-11-2026", "--catture", str(self.base), "--paziente", str(self.base)])
            with self.assertRaises(SystemExit):
                da_riga_di_comando(["--data", _GIORNO, "--catture", str(self.base / "no"), "--paziente", str(self.base)])
            with self.assertRaises(SystemExit):     # 31 novembre: otto cifre, ma non è un giorno
                da_riga_di_comando(["--data", "20261131", "--catture", str(self.base), "--paziente", str(self.base)])
        self.assertEqual(ConfigReport("20261130", self.base, self.base).data, "20261130")
        cfg = da_riga_di_comando(["--data", _GIORNO, "--catture", str(self.base), "--paziente", str(self.base)])
        self.assertEqual((cfg.porta, cfg.porta_orologio), (8765, 8766))
        cfg = da_riga_di_comando(["--data", _GIORNO, "--catture", str(self.base), "--paziente", str(self.base),
                                  "--porta-orologio", "0"])
        self.assertIsNone(cfg.porta_orologio)

    def test_differenze_riga_per_riga(self) -> None:
        righe = [{"totale_us": "25000", "server_us": "14000"}, {"totale_us": "", "server_us": "14000"},
                 {"totale_us": "30000"}, {"totale_us": "36000", "server_us": "23000"}]
        self.assertEqual(_differenze(righe, "totale_us", "server_us"), [11000.0, 13000.0])


if __name__ == "__main__":
    unittest.main()
