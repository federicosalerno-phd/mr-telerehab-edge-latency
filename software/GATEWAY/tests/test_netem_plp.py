"""Controlli di 02G-netem-plp.sh: netem solo sui flussi dell'app (TCP 8765 e UDP 1234), sul gateway finto.

Il tc finto (tc_finto.py) rifiuta i comandi come tc di iproute2 e stampa netem e filtri come lui: così si
controlla anche che gw_netem.sh riconosca i filtri che 02G-netem-plp.sh ha appena messo.
"""

from __future__ import annotations

import unittest

from tc_finto import Rifiutato, argomenti_plp, argomenti_srt, filtri_plp, stampa_filtro, stampa_netem
from test_gw_netem import _SCRIPT_02G, FILTRO_8767, FILTRO_EDO, FILTRO_PLP, FILTRO_TCP, FILTRO_VECCHIO, GatewayFinto

_COMANDI = {   # i quattro "tc filter add" di 02G-netem-plp.sh, come li registra il tc finto
    ("ens1", "tcp"): "tc filter add dev ens1 parent 1: protocol ip prio 2 u32 match ip dst 10.66.2.2/32 "
                     "match ip protocol 6 0xff match ip dport 8765 0xffff flowid 1:3",
    ("ens1", "udp"): "tc filter add dev ens1 parent 1: protocol ip prio 2 u32 match ip dst 10.66.2.2/32 "
                     "match ip protocol 17 0xff match ip dport 1234 0xffff flowid 1:3",
    ("eno1", "tcp"): "tc filter add dev eno1 parent 1: protocol ip prio 2 u32 match ip dst 10.66.1.1/32 "
                     "match ip protocol 6 0xff match ip sport 8765 0xffff flowid 1:3",
    ("eno1", "udp"): "tc filter add dev eno1 parent 1: protocol ip prio 2 u32 match ip dst 10.66.1.1/32 "
                     "match ip protocol 17 0xff match ip sport 1234 0xffff flowid 1:3",
}


class TestTcFinto(unittest.TestCase):
    """Il tc finto si comporta come iproute2 nei casi che servono."""

    def test_netem_come_lo_stampa_tc(self) -> None:
        self.assertEqual(stampa_netem("delay 50ms 5ms distribution normal loss 1% rate 10gbit limit 100000".split()),
                         "limit 100000 delay 50ms  5ms loss 1% rate 10Gbit")         # come il 03/11 sul GW vero
        self.assertEqual(stampa_netem("delay 0ms loss 0.1% rate 10gbit limit 100000".split()),
                         "limit 100000 loss 0.1% rate 10Gbit")

    def test_raffica_e_banda_come_li_stampa_tc(self) -> None:
        self.assertEqual(stampa_netem("delay 25ms loss gemodel 1% 30% 70% 0.1% rate 10gbit limit 100000".split()),
                         "limit 100000 delay 25ms loss gemodel p 1% r 30% 1-h 70% 1-k 0.1% rate 10Gbit")
        self.assertEqual(stampa_netem("delay 25ms rate 20mbit limit 283".split()), "limit 283 delay 25ms rate 20Mbit")
        self.assertEqual(stampa_netem("rate 500kbit limit 8".split()), "limit 8 rate 500Kbit")
        # print_rate di iproute2: byte al secondo interi, poi K/M/G solo se si divide esatto (o sopra un milione)
        for banda, stampata in (("2.5mbit", "2500Kbit"), ("1000kbit", "1Mbit"), ("0.5gbit", "500Mbit"),
                                ("20Mbit", "20Mbit"), ("10gbit", "10Gbit"), ("8mbit", "8Mbit")):
            with self.subTest(banda=banda):
                self.assertEqual(stampa_netem(["rate", banda]), f"limit 1000 rate {stampata}")
        for argomenti in ("delay 25ms loss gemodel 1% 30% 170% 0.1%", "delay 25ms loss gemodel 1% 30%",
                          "delay 25ms rate 20mb"):
            with self.subTest(argomenti=argomenti), self.assertRaises(Rifiutato):
                stampa_netem(argomenti.split())

    def test_distribuzione_con_jitter_zero_rifiutata(self) -> None:
        # è il guasto di prima: "02G-netem-plp.sh 0ms 0ms 1%" passava "delay 0ms 0ms distribution normal"
        for argomenti in ("delay 0ms 0ms distribution normal loss 1%", "delay 10ms 0ms distribution normal loss 1%",
                          "delay 10ms loss 150%"):
            with self.subTest(argomenti=argomenti), self.assertRaises(Rifiutato):
                stampa_netem(argomenti.split())

    def test_filtro_u32_come_lo_stampa_tc(self) -> None:
        righe = stampa_filtro(argomenti_plp("ens1")).splitlines()
        self.assertEqual([r.strip() for r in righe[3:]], ["match 0a420202/ffffffff at 16", "match 00060000/00ff0000 at 8",
                                                         "match 0000223d/0000ffff at 20"])
        righe = stampa_filtro(argomenti_plp("eno1")).splitlines()
        self.assertEqual(righe[-1].strip(), "match 223d0000/ffff0000 at 20")
        # sport e dport nella stessa parola si uniscono, come in pack_key di iproute2
        unite = stampa_filtro("match ip sport 8765 0xffff match ip dport 8766 0xffff flowid 1:3".split())
        self.assertEqual(unite.splitlines()[-1].strip(), "match 223d223e/ffffffff at 20")

    def test_due_filtri_nella_stessa_tabella(self) -> None:
        # il secondo filtro u32 con la stessa priorità diventa il nodo 800::801 della tabella 800: (niente testa nuova)
        righe = filtri_plp("ens1").splitlines()
        self.assertEqual(len(righe), 10)
        self.assertEqual(sum(" fh 800: ht divisor 1" in r for r in righe), 1)
        self.assertIn("fh 800::800 order 2048 key ht 800 bkt 0 flowid 1:3", righe[2])
        self.assertIn("fh 800::801 order 2049 key ht 800 bkt 0 flowid 1:3", righe[6])
        self.assertEqual([r.strip() for r in righe[7:]], ["match 0a420202/ffffffff at 16", "match 00110000/00ff0000 at 8",
                                                         "match 000004d2/0000ffff at 20"])
        self.assertEqual(filtri_plp("eno1").splitlines()[-1].strip(), "match 04d20000/ffff0000 at 20")
        self.assertEqual(stampa_filtro(argomenti_srt("eno1")).splitlines()[-2].strip(), "match 00110000/00ff0000 at 8")


class TestNetemPlp(GatewayFinto):
    def lancia_02g(self, *argomenti: str):  # type: ignore[no-untyped-def]
        if self.log.exists():
            self.log.unlink()
        return self.lancia(*argomenti, script=_SCRIPT_02G)

    def test_netem_solo_sui_flussi_dell_app(self) -> None:
        self.con_alias()
        esito = self.lancia_02g("10ms")
        self.assertEqual(esito.returncode, 0, esito.stdout + esito.stderr)
        chiamate = self.chiamate()
        for comando in _COMANDI.values():
            self.assertIn(comando + "\n", chiamate)
        self.assertEqual((self.leggi("filtro_ens1"), self.leggi("filtro_eno1")), (FILTRO_PLP["ens1"], FILTRO_PLP["eno1"]))
        self.assertIn("OK: netem solo sull'app, TCP 8765 e UDP 1234", esito.stdout)
        esito = self.lancia("stato")                 # gw_netem.sh riconosce i filtri appena messi
        self.assertEqual(esito.returncode, 0, esito.stdout)
        for scheda in ("ens1", "eno1"):
            self.assertIn(f"{scheda}: netem PLP attivo solo sull'app: TCP 8765 e UDP 1234 -> delay 10ms rate 10Gbit",
                          esito.stdout)
        esito = self.lancia("togli-netem")           # e li toglie
        self.assertEqual(esito.returncode, 0, esito.stdout)
        self._pulite()

    def test_ritardo_jitter_e_perdita(self) -> None:
        self.con_alias()
        for argomenti, netem, stampato in (
            (("10ms",), "delay 10ms rate 10gbit limit 100000", "delay 10ms rate 10Gbit"),
            (("50ms", "5ms"), "delay 50ms 5ms distribution normal rate 10gbit limit 100000", "delay 50ms  5ms rate"),
            (("50ms", "5ms", "1%"), "delay 50ms 5ms distribution normal loss 1% rate 10gbit limit 100000",
             "delay 50ms  5ms loss 1% rate"),
            (("0ms", "0ms", "1%"), "loss 1% rate 10gbit limit 100000", "-> loss 1% rate 10Gbit"),
            (("10ms", "0ms", "1%"), "delay 10ms loss 1% rate 10gbit limit 100000", "delay 10ms loss 1% rate"),
            (("50ms", "5ms", "0.1%"), "delay 50ms 5ms distribution normal loss 0.1% rate 10gbit limit 100000",
             "delay 50ms  5ms loss 0.1% rate"),
            (("10ms", "0us", "0%"), "delay 10ms rate 10gbit limit 100000", "delay 10ms rate 10Gbit"),
            (("0ms", "0ms", "100%"), "loss 100% rate 10gbit limit 100000", "-> loss 100% rate 10Gbit"),
        ):
            with self.subTest(argomenti=argomenti):
                esito = self.lancia_02g(*argomenti)
                self.assertEqual(esito.returncode, 0, esito.stdout + esito.stderr)
                for scheda in ("ens1", "eno1"):
                    self.assertIn(f"tc qdisc add dev {scheda} parent 1:3 handle 30: netem {netem}\n", self.chiamate())
                esito = self.lancia("stato")
                self.assertEqual(esito.returncode, 0, esito.stdout)
                self.assertIn(stampato, esito.stdout)

    def test_perdita_a_raffica(self) -> None:
        self.con_alias()
        esito = self.lancia_02g("25ms", "0ms", "ge:1%,30%,70%,0.1%")
        self.assertEqual(esito.returncode, 0, esito.stdout + esito.stderr)
        for scheda in ("ens1", "eno1"):
            self.assertIn(f"tc qdisc add dev {scheda} parent 1:3 handle 30: netem delay 25ms loss gemodel 1% 30% 70% "
                          "0.1% rate 10gbit limit 100000\n", self.chiamate())
        self.assertIn("OK: netem solo sull'app", esito.stdout)
        esito = self.lancia("stato")                 # gw_netem.sh riconosce lo stesso il nostro netem
        self.assertEqual(esito.returncode, 0, esito.stdout)
        self.assertIn("ens1: netem PLP attivo solo sull'app: TCP 8765 e UDP 1234 -> delay 25ms loss gemodel p 1% r 30% "
                      "1-h 70% 1-k 0.1% rate 10Gbit", esito.stdout)

    def test_banda_con_la_coda_calcolata(self) -> None:
        # limit = ⌈banda · (2,5 · (2 · ritardo + 2 ms) + ritardo + 4 · jitter) / (1374 B · 8)⌉ (deciso il 10/11)
        self.con_alias()
        for argomenti, netem, coda in (
            (("25ms", "0ms", "0%", "20mbit"), "delay 25ms rate 20mbit limit 283", "283 pacchetti = buffer 2.5 × RTT 52 ms = 130 ms"),
            (("25ms", "0ms", "0%", "10mbit"), "delay 25ms rate 10mbit limit 142", "142 pacchetti"),
            (("25ms", "0ms", "0%", "8mbit"), "delay 25ms rate 8mbit limit 113", "113 pacchetti"),
            (("50ms", "5ms", "0%", "20mbit"), "delay 50ms 5ms distribution normal rate 20mbit limit 592",
             "592 pacchetti = buffer 2.5 × RTT 102 ms = 255 ms"),
            (("0ms", "0ms", "0%", "20mbit"), "rate 20mbit limit 10", "10 pacchetti = buffer 2.5 × RTT 2 ms = 5 ms"),
            (("25ms", "0ms", "0%", "500kbit"), "delay 25ms rate 500kbit limit 8", "8 pacchetti"),
            (("25ms", "0ms", "ge:1%,30%,70%,0.1%", "10mbit"), "delay 25ms loss gemodel 1% 30% 70% 0.1% rate 10mbit limit 142",
             "142 pacchetti"),
            (("0.5ms", "0ms", "0%", "20mbit"), "delay 0.5ms rate 20mbit limit 15", "15 pacchetti = buffer 2.5 × RTT 3 ms"),
            (("25ms", "0ms", "0%", "2.5mbit"), "delay 25ms rate 2.5mbit limit 36", "36 pacchetti"),
            (("25ms", "0ms", "0%", "20Mbit"), "delay 25ms rate 20mbit limit 283", "283 pacchetti"),   # maiuscola
            (("25ms", "0ms", "1%", "20mbit"), "delay 25ms loss 1% rate 20mbit limit 283", "283 pacchetti"),
        ):
            with self.subTest(argomenti=argomenti):
                esito = self.lancia_02g(*argomenti)
                self.assertEqual(esito.returncode, 0, esito.stdout + esito.stderr)
                for scheda in ("ens1", "eno1"):
                    self.assertIn(f"tc qdisc add dev {scheda} parent 1:3 handle 30: netem {netem}\n", self.chiamate())
                self.assertIn(f"banda {argomenti[3].lower()}: coda di netem {coda}", esito.stdout)
                self.assertNotIn("rate 10gbit", self.chiamate())       # la banda tiene già i pacchetti in ordine
        esito = self.lancia("stato")
        self.assertIn("-> delay 25ms loss 1% rate 20Mbit", esito.stdout)

    def test_parametri_sbagliati_non_toccano_niente(self) -> None:
        self.con_alias()
        for argomenti, messaggio in ((("0ms", "5ms"), "Jitter senza ritardo"), (("10",), "Uso:"),
                                     (("10ms", "5ms", "1"), "Uso:"), (("10ms", "-5ms"), "Uso:"),
                                     (("10ms", "0ms", "150%"), "Perdita 150%: deve essere al massimo 100%"),
                                     (("10ms", "0ms", "100.5%"), "al massimo 100%"),
                                     (("0ms",), "Niente da applicare: per lo scenario normale usa bash gw_netem.sh "
                                                "togli-netem"),
                                     (("0ms", "0ms", "0%"), "Niente da applicare"),
                                     (("25ms", "0ms", "ge:1%,30%,70%"), "Uso:"),
                                     (("25ms", "0ms", "gemodel"), "Uso:"),
                                     (("25ms", "0ms", "ge:1%,30%,170%,0.1%"),
                                      "Perdita a raffica ge:1%,30%,170%,0.1%: ogni valore deve essere al massimo 100%"),
                                     (("25ms", "0ms", "ge:1%,0%,100%,0%"), "con r = 0% dallo stato cattivo non si esce"),
                                     (("0ms", "0ms", "ge:0%,0%,0%,0%"), "Niente da applicare"),   # p = 0 e 1-k = 0
                                     (("25ms", "0ms", "18446744073709551616%"), "al massimo 100%"),
                                     (("25ms", "0ms", "0%", "20"), "Uso:"),
                                     (("25ms", "0ms", "0%", "20mb"), "Uso:"),
                                     (("25ms", "0ms", "0%", "0mbit"), "Banda 0mbit: troppo piccola, almeno 8kbit"),
                                     (("25ms", "0ms", "0%", "0.0001kbit"), "troppo piccola"),
                                     (("25ms", "0ms", "0%", "1gbit"), "Banda 1gbit: da 1gbit in su netem non limita"),
                                     (("25ms", "0ms", "0%", "99999999999999999999mbit"), "da 1gbit in su"),
                                     (("10000s", "0ms", "0%", "900mbit"), "Coda di netem troppo grande")):
            with self.subTest(argomenti=argomenti):
                esito = self.lancia_02g(*argomenti)
                self.assertEqual(esito.returncode, 1, esito.stdout)
                self.assertIn(messaggio, esito.stdout)
                self.assertNotIn("tc qdisc", self.chiamate())

    def test_raffica_senza_perdite_e_un_no_op(self) -> None:
        self.con_alias()
        esito = self.lancia_02g("25ms", "0ms", "ge:0%,0%,0%,0%")      # si resta nello stato buono: nessuna perdita
        self.assertEqual(esito.returncode, 0, esito.stdout + esito.stderr)
        self.assertIn("netem delay 25ms rate 10gbit limit 100000\n", self.chiamate())

    def test_awk_rotto_non_tocca_niente(self) -> None:
        # se awk non funziona la coda non si calcola: 02G si ferma prima di toccare le code
        self.con_alias()
        (self.finti / "awk").write_text("#!/bin/bash\nexit 1\n", newline="\n")
        esito = self.lancia_02g("25ms", "0ms", "0%", "20mbit")
        self.assertEqual(esito.returncode, 1, esito.stdout)
        self.assertIn("[!] Banda 20mbit: non riesco a convertirla (awk?)", esito.stdout)
        self.assertNotIn("tc qdisc", self.chiamate())

    def _pulite(self) -> None:
        """Tutte e due le schede con la coda normale e senza filtri: niente netem a metà."""
        for scheda in ("ens1", "eno1"):
            self.assertTrue(self.leggi(f"coda_{scheda}").startswith("qdisc fq_codel"), self.leggi(f"coda_{scheda}"))
            self.assertEqual(self.leggi(f"filtro_{scheda}"), "")

    def test_tc_rifiuta_a_meta_e_si_toglie_tutto(self) -> None:
        self.con_alias()
        for prima, rifiutato, scheda in ((False, "filter add dev eno1*", "eno1"),
                                         (False, "filter add dev ens1 *protocol 17*", "ens1"),   # solo il filtro UDP
                                         (True, "qdisc add dev ens1 parent 1:3*", "ens1")):   # sopra lo scenario di prima
            with self.subTest(rifiutato=rifiutato):
                if prima:
                    self.netem_plp("ens1", "eno1")
                self.imposta(rifiuta=rifiutato)
                esito = self.lancia_02g("10ms")
                self.assertEqual(esito.returncode, 1, esito.stdout + esito.stderr)
                self.assertIn(f"[!] tc ha rifiutato un comando su {scheda}: tolgo il netem PLP appena messo.", esito.stdout)
                self.assertIn("netem NON attivo: NON misurare, manda uno screenshot.", esito.stdout)
                self._pulite()
                (self.stato / "rifiuta").unlink()
                esito = self.lancia_02g("10ms")              # rilanciato, funziona: niente "di altro utente?" sul nostro avanzo
                self.assertEqual(esito.returncode, 0, esito.stdout + esito.stderr)
                self.assertEqual((self.leggi("filtro_ens1"), self.leggi("filtro_eno1")),
                                 (FILTRO_PLP["ens1"], FILTRO_PLP["eno1"]))

    def test_interrotto_a_meta_si_toglie_tutto(self) -> None:
        self.con_alias()
        self.imposta(interrompi="filter add dev ens1*")       # come un Ctrl+C dopo il primo filtro di ens1
        esito = self.lancia_02g("10ms")
        self.assertEqual(esito.returncode, 1, esito.stdout + esito.stderr)
        self.assertIn("[!] Interrotto mentre mettevo netem: tolgo il netem PLP appena messo.", esito.stdout)
        self._pulite()
        self.assertNotIn("tc qdisc add dev eno1", self.chiamate())

    def test_non_tocca_i_nostri_u32_con_un_filtro_in_piu(self) -> None:
        self.con_alias()
        for filtro in (FILTRO_PLP["ens1"] + FILTRO_EDO, FILTRO_TCP["ens1"] + stampa_filtro(argomenti_srt("ens1", 8768))):
            with self.subTest(filtro=filtro.splitlines()[-1]):
                self.netem_plp("ens1", filtri={"ens1": filtro})
                esito = self.lancia_02g("10ms")
                self.assertEqual(esito.returncode, 1, esito.stdout)
                self.assertIn("Su ens1 c'è un'altra configurazione tc", esito.stdout)
                self.assertNotRegex(self.chiamate(), r"qdisc (del|add)")

    def test_sostituisce_i_filtri_piu_vecchi(self) -> None:
        # 03/11: solo l'indirizzo; 04/11: solo TCP 8765; dal 05/11 al 09/11: TCP 8765 + UDP 8767
        for vecchi in (FILTRO_VECCHIO, FILTRO_TCP, FILTRO_8767):
            with self.subTest(vecchi=vecchi["ens1"].splitlines()[-1]):
                self.con_alias()
                self.netem_plp("ens1", "eno1", filtri=vecchi)
                esito = self.lancia_02g("10ms")
                self.assertEqual(esito.returncode, 0, esito.stdout + esito.stderr)
                self.assertEqual((self.leggi("filtro_ens1"), self.leggi("filtro_eno1")),
                                 (FILTRO_PLP["ens1"], FILTRO_PLP["eno1"]))

    def test_cambia_scenario_sopra_il_nostro_netem(self) -> None:
        self.con_alias()
        self.netem_plp("ens1")
        esito = self.lancia_02g("50ms", "5ms")
        self.assertEqual(esito.returncode, 0, esito.stdout + esito.stderr)
        self.assertIn("tc qdisc add dev ens1 parent 1:3 handle 30: netem delay 50ms 5ms", self.chiamate())
        self.assertIn(_COMANDI[("eno1", "udp")], self.chiamate())

    def test_non_cancella_una_configurazione_altrui(self) -> None:
        senza_porta = "".join(r + "\n" for r in FILTRO_PLP["eno1"].splitlines() if " at 20" not in r)
        for filtro in (FILTRO_EDO, senza_porta):
            with self.subTest(filtro=filtro.splitlines()[-1]):
                self.con_alias()
                self.netem_plp("eno1", filtri={"eno1": filtro})
                esito = self.lancia_02g("10ms")
                self.assertEqual(esito.returncode, 1)
                self.assertIn("Su eno1 c'è un'altra configurazione tc", esito.stdout)
                self.assertNotRegex(self.chiamate(), r"qdisc (del|add)")

    def test_filtro_stampato_diverso_ferma_le_misure(self) -> None:
        # se un giorno tc stampasse i filtri in un altro modo, 02G lo dice subito e toglie il netem appena messo
        # (altrimenti gw_netem.sh lo scambierebbe per quello di un altro e non lo toglierebbe)
        self.con_alias()
        tc = self.finti / "tc"
        tc.write_text(tc.read_text().replace('mv "$S/filtro_nuovo" "$S/filtro_$4"',
                                             'sed "s/ at 8$/ at 9/" "$S/filtro_nuovo" > "$S/filtro_$4"'), newline="\n")
        esito = self.lancia_02g("10ms")
        self.assertEqual(esito.returncode, 1, esito.stdout)
        self.assertIn("[!] su ens1 i filtri stampati da tc (qui sopra) non sono quelli attesi", esito.stdout)
        self.assertIn("[!] filtri non riconosciuti su ens1: tolgo il netem PLP appena messo.", esito.stdout)
        self.assertIn("netem NON attivo: NON misurare, manda uno screenshot.", esito.stdout)
        self._pulite()


if __name__ == "__main__":
    unittest.main()
