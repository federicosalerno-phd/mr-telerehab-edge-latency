"""Controlli di gw_netem.sh (alias 10.66 sul gateway per le misure con netem).

Gira con bash (Git Bash su Windows) su un gateway finto: ip, sysctl, iptables, tc, ethtool, sudo,
ping e timeout sono piccoli script messi per primi nel PATH. Scrivono ogni chiamata in un registro
e tengono lo stato (alias, sysctl, code tc, filtri, vicini ARP) in file. Il tc finto stampa netem e
filtri u32 come iproute2 (tc_finto.py); il timeout finto dà i tempi di apertura TCP scelti dal controllo.
"""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Dict, Optional

from tc_finto import argomenti_plp, argomenti_srt, filtri_plp, stampa_filtri, stampa_filtro

_SCRIPT = Path(__file__).resolve().parents[1] / "gw_netem.sh"
_SCRIPT_02G = Path(__file__).resolve().parents[1] / "02G-netem-plp.sh"
_TC_FINTO = Path(__file__).resolve().parent / "tc_finto.py"
_MAC_SERVER = "02:00:00:00:00:01"
_MAC_ZBOOK = "02:00:00:00:00:06"
_CODA_NORMALE = "qdisc fq_codel 0: root refcnt 2 limit 10240p flows 1024\n"
_PRIO = "qdisc prio 1: root refcnt 2 bands 3 priomap 1 1 1 1 1 1 1 1 1 1 1 1 1 1 1 1\n"
_CODA_PLP = _PRIO + "qdisc netem 30: parent 1:3 limit 100000 delay 10ms rate 10Gbit\n"
_CODA_ALTRUI = "qdisc htb 1: root refcnt 2 r2q 10 default 0x10\n"
# come li stampa "tc filter show" per i comandi di 02G-netem-plp.sh: di oggi (due filtri: TCP 8765 e UDP 1234),
# dal 05/11 al 09/11 (TCP 8765 e UDP 8767), del 04/11 (solo TCP 8765) e vecchio, fino al 03/11 (solo l'indirizzo)
FILTRO_PLP = {s: filtri_plp(s) for s in ("ens1", "eno1")}
FILTRO_8767 = {s: filtri_plp(s, 8767) for s in ("ens1", "eno1")}
FILTRO_TCP = {s: stampa_filtro(argomenti_plp(s)) for s in ("ens1", "eno1")}
FILTRO_VECCHIO = {s: stampa_filtro(argomenti_plp(s, vecchio=True)) for s in ("ens1", "eno1")}
FILTRO_EDO = "filter parent 1: protocol ip pref 1 fw chain 0 handle 0x3 classid 1:3\n"  # 02G-netem-vr.sh


def _bash() -> Optional[str]:
    """Il bash vero: su Windows quello di Git (non il bash.exe di WSL), su Linux quello del sistema."""
    if os.name != "nt":
        return shutil.which("bash")
    for base in (os.environ.get("ProgramFiles"), os.environ.get("ProgramW6432"), r"C:\Program Files"):
        candidato = Path(base or "") / "Git" / "usr" / "bin" / "bash.exe"
        if base and candidato.is_file():
            return str(candidato)
    return None


BASH = _bash()


def posix(percorso: Path) -> str:
    """Un percorso come lo vuole bash (su Windows /c/Users/...)."""
    testo = str(Path(percorso).resolve())
    return testo if os.name != "nt" else "/" + testo[0].lower() + testo[2:].replace("\\", "/")


_TESTA = '#!/usr/bin/env bash\necho "{nome} $*" >> "$FINTO_LOG"\nS="$FINTO_STATO"\n'
_FINTI = {
    "ip": r'''case "$*" in
    "-4 addr show dev "*) [ -f "$S/ind_$5" ] && sed 's/^/    inet /; s/$/ scope global/' "$S/ind_$5" ;;
    "addr add "*)         echo "$3" >> "$S/ind_$5" ;;
    "addr del "*)         grep -vx "$3" "$S/ind_$5" > "$S/t"; mv "$S/t" "$S/ind_$5" ;;
    "neigh show "*)       m="$(cat "$S/vicino_$3" 2> /dev/null)"; [ -n "$m" ] && echo "$3 dev ens1 lladdr $m REACHABLE" ;;
esac
exit 0
''',
    "sysctl": 'cat "$S/sysctl_$2"\n',
    "iptables": 'cat "$S/forward"\n',
    # rifiuta / interrompi: un modello di comando (es. "filter add dev eno1*") che tc rifiuta, o durante il quale
    # arriva un TERM a chi l'ha lanciato (come un Ctrl+C a metà)
    "tc": r'''if [[ -f "$S/rifiuta" && "$*" == $(cat "$S/rifiuta") ]]; then echo "RTNETLINK answers: Invalid argument" >&2; exit 2; fi
if [[ -f "$S/interrompi" && "$*" == $(cat "$S/interrompi") ]]; then kill -TERM "$PPID"; fi
case "$1 $2" in
    "qdisc show")  cat "$S/coda_$4" ;;
    "filter show") cat "$S/filtro_$4" 2> /dev/null ;;
    "qdisc del")   echo "qdisc fq_codel 0: root refcnt 2 limit 10240p flows 1024" > "$S/coda_$4"; rm -f "$S/filtro_$4" ;;
    "qdisc add")
        if [[ " $* " == *" prio "* ]]; then
            echo "qdisc prio 1: root refcnt 2 bands 3 priomap 1 1 1 1 1 1 1 1 1 1 1 1 1 1 1 1" > "$S/coda_$4"
        else
            riga="$("$FINTO_PYTHON" "$FINTO_TC" "$@")" || exit 1
            echo "$riga" >> "$S/coda_$4"
        fi ;;
    "filter add")                     # tc_finto.py legge i filtri di prima e scrive tutti quelli di dopo
        if [[ -f "$S/filtro_$4" ]]; then prima="$S/filtro_$4"; else prima=/dev/null; fi
        "$FINTO_PYTHON" "$FINTO_TC" "$@" < "$prima" > "$S/filtro_nuovo" || exit 1
        mv "$S/filtro_nuovo" "$S/filtro_$4" ;;
esac
exit 0
''',
    "ethtool": r'''v="$(cat "$S/offload_$2")"
printf 'tcp-segmentation-offload: %s\ngeneric-segmentation-offload: %s\ngeneric-receive-offload: %s\n' "$v" "$v" "$v"
''',
    "sudo": r'''while [[ $# -gt 0 && "$1" == -* ]]; do shift; done
[[ $# -eq 0 ]] && exit 0
exec "$@"
''',
    "ping": "exit 1\n",
    # timeout 3 bash -c '... /dev/tcp/10.66.2.2/<porta> ...': il tempo scelto dal controllo (tempo_<porta>, in µs),
    # oppure una connessione vera verso un indirizzo locale (vero_<porta> = 127.0.0.1/<porta locale>)
    "timeout": r'''p="$(grep -oE '/dev/tcp/[^/]+/[0-9]+' <<< "$*" | sed 's#.*/##')"
echo "$p" >> "$S/aperture"
if [[ -f "$S/vero_$p" ]]; then
    comando="${4/10.66.2.2\/$p/$(cat "$S/vero_$p")}"
    exec /usr/bin/timeout "$1" bash -c "$comando"
fi
[[ -s "$S/tempo_$p" ]] || exit 1
cat "$S/tempo_$p"
''',
}


@unittest.skipIf(BASH is None, "serve bash (Git Bash su Windows)")
class GatewayFinto(unittest.TestCase):
    """Un gateway finto pronto per le misure: base dei controlli degli script con netem (nessun controllo qui)."""

    def setUp(self) -> None:
        self.cartella = Path(tempfile.mkdtemp(prefix="gw_netem_"))
        self.finti = self.cartella / "finti"
        self.stato = self.cartella / "stato"
        self.finti.mkdir()
        self.stato.mkdir()
        self.log = self.cartella / "chiamate.log"
        for nome, corpo in _FINTI.items():
            (self.finti / nome).write_text(_TESTA.format(nome=nome) + corpo, newline="\n")
        self.imposta(
            sysctl_net_ipv4_ip_forward="1", sysctl_net_ipv4_conf_all_arp_ignore="1",
            sysctl_net_ipv4_conf_all_arp_announce="2", forward="-P FORWARD ACCEPT\n",
            coda_eno1=_CODA_NORMALE, coda_ens1=_CODA_NORMALE, offload_eno1="off", offload_ens1="off",
            **{"vicino_10.66.2.2": _MAC_SERVER, "vicino_10.66.1.1": _MAC_ZBOOK},
        )

    def tearDown(self) -> None:
        shutil.rmtree(self.cartella, ignore_errors=True)

    def imposta(self, **file: str) -> None:
        for nome, testo in file.items():
            nome = nome.replace("sysctl_net_ipv4_conf_all_", "sysctl_net.ipv4.conf.all.")
            nome = nome.replace("sysctl_net_ipv4_", "sysctl_net.ipv4.")
            (self.stato / nome).write_text(testo, newline="\n")

    def leggi(self, nome: str) -> str:
        percorso = self.stato / nome
        return percorso.read_text() if percorso.exists() else ""

    def alias(self, scheda: str) -> str:
        return self.leggi(f"ind_{scheda}")

    def con_alias(self) -> None:
        self.imposta(ind_eno1="10.66.1.2/30\n", ind_ens1="10.66.2.1/30\n")

    def netem_plp(self, *schede: str, filtri: Dict[str, str] = FILTRO_PLP, coda: str = _CODA_PLP) -> None:
        for scheda in schede:
            self.imposta(**{f"coda_{scheda}": coda, f"filtro_{scheda}": filtri[scheda]})

    def lancia(self, *argomenti: str, script: Path = _SCRIPT) -> subprocess.CompletedProcess:
        ambiente: Dict[str, str] = dict(os.environ, FINTO_LOG=posix(self.log), FINTO_STATO=posix(self.stato),
                                        FINTO_PYTHON=posix(Path(sys.executable)), FINTO_TC=posix(_TC_FINTO),
                                        TC="tc", LC_ALL="C")
        ambiente["PATH"] = posix(self.finti) + ":" + ("/usr/bin:/bin" if os.name == "nt" else ambiente["PATH"])
        return subprocess.run([BASH, posix(script), *argomenti], capture_output=True, text=True,
                              encoding="utf-8", env=ambiente, timeout=120)

    def chiamate(self) -> str:
        return self.log.read_text() if self.log.exists() else ""


class TestGwNetem(GatewayFinto):
    def test_prepara_su_gw_pronto_mette_i_due_alias(self) -> None:
        esito = self.lancia("prepara")
        self.assertEqual(esito.returncode, 0, esito.stdout + esito.stderr)
        self.assertIn("10.66.1.2/30", self.alias("eno1"))
        self.assertIn("10.66.2.1/30", self.alias("ens1"))
        self.assertIn("TUTTO A POSTO", esito.stdout)
        self.assertIn("risponde il server giusto", esito.stdout)

    def test_prepara_due_volte_non_aggiunge_doppioni(self) -> None:
        self.lancia("prepara")
        self.log.unlink()
        esito = self.lancia("prepara")
        self.assertEqual(esito.returncode, 0, esito.stdout)
        self.assertNotIn("addr add", self.chiamate())
        self.assertEqual(self.alias("eno1").count("10.66.1.2/30"), 1)

    def test_gw_riavviato_chiede_01g_senza_toccare_le_impostazioni(self) -> None:
        self.imposta(sysctl_net_ipv4_ip_forward="0", sysctl_net_ipv4_conf_all_arp_ignore="0", offload_ens1="on")
        esito = self.lancia("prepara")
        self.assertEqual(esito.returncode, 2)
        self.assertIn("ip_forward = 0 invece di 1", esito.stdout)
        self.assertIn("arp_ignore = 0 invece di 1", esito.stdout)
        self.assertIn("ens1: offload accesi", esito.stdout)
        self.assertIn("01G-firewallSetup.sh", esito.stdout)
        self.assertNotIn(" -w ", self.chiamate())

    def test_prepara_toglie_il_netem_plp_rimasto(self) -> None:
        self.netem_plp("ens1")
        esito = self.lancia("prepara")
        self.assertEqual(esito.returncode, 0, esito.stdout)
        self.assertIn("tc qdisc del dev ens1 root", self.chiamate())
        self.assertNotIn("tc qdisc del dev eno1 root", self.chiamate())

    def test_configurazione_tc_altrui_resta_e_avvisa(self) -> None:
        self.imposta(coda_eno1=_CODA_ALTRUI)
        esito = self.lancia("prepara")
        self.assertEqual(esito.returncode, 2)
        self.assertIn("un'altra configurazione tc", esito.stdout)
        self.assertNotIn("qdisc del dev eno1", self.chiamate())
        esito = self.lancia("chiudi")
        self.assertNotIn("qdisc del dev eno1", self.chiamate())
        self.assertEqual(self.leggi("coda_eno1"), _CODA_ALTRUI)

    def test_stato_mostra_il_netem_attivo_e_non_cambia_niente(self) -> None:
        self.con_alias()
        self.netem_plp("ens1", "eno1")
        esito = self.lancia("stato")
        self.assertEqual(esito.returncode, 0, esito.stdout)
        self.assertIn("ens1: netem PLP attivo solo sull'app: TCP 8765 e UDP 1234 -> delay 10ms rate 10Gbit", esito.stdout)
        self.assertNotRegex(self.chiamate(), r"addr (add|del)|qdisc del")

    def test_filtro_con_srt_su_8767_si_riconosce_e_si_toglie(self) -> None:
        # TCP 8765 + UDP 8767 (dal 05/11 al 09/11): è nostro, ma SRT oggi va sulla 1234
        self.con_alias()
        self.netem_plp("ens1", "eno1", filtri=FILTRO_8767)
        esito = self.lancia("stato")
        self.assertEqual(esito.returncode, 2, esito.stdout)
        self.assertIn("ens1: netem PLP con il filtro del 05/11-09/11, SRT su UDP 8767: manca UDP 1234 (SRT di oggi)",
                      esito.stdout)
        self.assertNotIn("di un altro utente?", esito.stdout)
        esito = self.lancia("togli-netem")
        self.assertEqual(esito.returncode, 0, esito.stdout)
        for scheda in ("ens1", "eno1"):
            self.assertIn(f"qdisc del dev {scheda} root", self.chiamate())

    def test_filtro_del_4_novembre_si_riconosce_e_si_toglie(self) -> None:
        # solo TCP 8765 (04/11): è nostro, ma manca la parte UDP 1234 del video su SRT
        self.con_alias()
        self.netem_plp("ens1", "eno1", filtri=FILTRO_TCP)
        esito = self.lancia("stato")
        self.assertEqual(esito.returncode, 2, esito.stdout)
        self.assertIn("ens1: netem PLP con il filtro del 04/11, solo TCP 8765: manca UDP 1234 (SRT)", esito.stdout)
        esito = self.lancia("togli-netem")
        self.assertEqual(esito.returncode, 0, esito.stdout)
        for scheda in ("ens1", "eno1"):
            self.assertIn(f"tc qdisc del dev {scheda} root", self.chiamate())

    def test_filtro_vecchio_si_riconosce_e_si_toglie(self) -> None:
        # rimasto dal 03/11: è nostro (si toglie), ma rallenta anche i PING degli orologi
        self.con_alias()
        self.netem_plp("ens1", "eno1", filtri=FILTRO_VECCHIO)
        esito = self.lancia("stato")
        self.assertEqual(esito.returncode, 2, esito.stdout)
        self.assertIn("ens1: netem PLP con il filtro VECCHIO", esito.stdout)
        esito = self.lancia("togli-netem")
        self.assertEqual(esito.returncode, 0, esito.stdout)
        for scheda in ("ens1", "eno1"):
            self.assertIn(f"tc qdisc del dev {scheda} root", self.chiamate())
            self.assertIn(f"{scheda}: nessun netem", esito.stdout)

    def test_filtro_con_spazi_e_righe_in_altro_ordine(self) -> None:
        self.con_alias()
        # 0-1 testa della tabella, 2 nodo TCP, 3-5 sue righe match, 6 nodo UDP, 7-9 sue righe match
        righe = FILTRO_PLP["ens1"].splitlines()
        mescolato = "\n".join([righe[0], righe[1], righe[6].replace(" ", "  "), "\t" + righe[9], righe[7],
                               "  match   00110000/00ff0000  at 8", righe[2], "\tmatch 0000223d/0000ffff at 20   ",
                               "  match   00060000/00ff0000  at 8", righe[3]]) + "\n"
        self.netem_plp("ens1", "eno1", filtri={"ens1": mescolato, "eno1": FILTRO_PLP["eno1"]})
        esito = self.lancia("stato")
        self.assertEqual(esito.returncode, 0, esito.stdout)
        self.assertIn("ens1: netem PLP attivo solo sull'app: TCP 8765 e UDP 1234", esito.stdout)

    def test_filtri_che_non_sono_nostri_non_si_toccano(self) -> None:
        senza_porta = "".join(r + "\n" for r in FILTRO_PLP["ens1"].splitlines() if " at 20" not in r)
        altro_indirizzo = stampa_filtro(["match", "ip", "dst", "10.0.2.2/32", "flowid", "1:3"])   # come il prof
        sbagliato = FILTRO_PLP["eno1"]                       # i filtri verso il PC sulla scheda verso il server
        con_fw = FILTRO_PLP["ens1"] + FILTRO_EDO              # i nostri due u32 più un filtro "fw" di qualcun altro
        udp = stampa_filtro(["match", "ip", "dst", "10.66.2.2/32", "match", "ip", "protocol", "17", "0xff",
                             "flowid", "1:3"])
        tre_filtri = stampa_filtri([argomenti_plp("ens1"), argomenti_srt("ens1"),
                                    ["match", "ip", "dst", "10.66.2.2/32", "flowid", "1:2"]])
        udp_altra_porta = stampa_filtri([argomenti_plp("ens1"), argomenti_srt("ens1", porta=8768)])
        scambiati = stampa_filtri([argomenti_srt("ens1", porta=1234, protocollo=6),      # TCP 1234 e UDP 8765:
                                   argomenti_srt("ens1", porta=8765, protocollo=17)])    # le stesse 6 righe, mescolate
        solo_udp = stampa_filtro(argomenti_srt("ens1"))
        doppio_tcp = stampa_filtri([argomenti_plp("ens1"), argomenti_plp("ens1")])
        for filtro in (senza_porta, altro_indirizzo, sbagliato, con_fw, udp, tre_filtri, udp_altra_porta, scambiati,
                       solo_udp, doppio_tcp):
            with self.subTest(filtro=filtro.splitlines()[-1]):
                self.con_alias()
                self.netem_plp("ens1", filtri={"ens1": filtro})
                if self.log.exists():
                    self.log.unlink()
                for azione in ("stato", "togli-netem"):
                    esito = self.lancia(azione)
                    self.assertEqual(esito.returncode, 2, azione)
                    self.assertIn("ens1: c'è un'altra configurazione tc (di un altro utente?)", esito.stdout, azione)
                self.assertNotIn("qdisc del dev ens1", self.chiamate())

    def test_stato_senza_alias_avvisa(self) -> None:
        esito = self.lancia("stato")
        self.assertEqual(esito.returncode, 2)
        self.assertIn("manca l'alias 10.66.1.2 su eno1", esito.stdout)
        self.assertNotIn("addr add", self.chiamate())

    def test_chiudi_toglie_netem_e_alias(self) -> None:
        self.imposta(ind_eno1="192.0.2.95/26\n10.66.1.2/30\n", ind_ens1="10.66.2.1/30\n")
        self.netem_plp("ens1", "eno1")
        esito = self.lancia("chiudi")
        self.assertEqual(esito.returncode, 0, esito.stdout)
        self.assertEqual(self.alias("eno1"), "192.0.2.95/26\n")
        self.assertEqual(self.alias("ens1"), "")
        self.assertIn("tc qdisc del dev ens1 root", self.chiamate())
        self.assertIn("tc qdisc del dev eno1 root", self.chiamate())
        self.assertIn("GW richiuso", esito.stdout)

    def test_indirizzo_usato_da_un_altro_pc(self) -> None:
        self.imposta(**{"vicino_10.66.2.2": "02:00:00:00:00:07"})
        esito = self.lancia("prepara")
        self.assertEqual(esito.returncode, 2)
        self.assertIn("10.66.2.2 lo usa un ALTRO PC (MAC 02:00:00:00:00:07", esito.stdout)

    def test_pc_non_ancora_pronto_non_e_un_errore(self) -> None:
        self.imposta(**{"vicino_10.66.1.1": ""})
        esito = self.lancia("prepara")
        self.assertEqual(esito.returncode, 0, esito.stdout)
        self.assertIn("10.66.1.1 (ZBOOK): non risponde ancora", esito.stdout)

    def test_netem_di_edo_con_la_stessa_coda_non_si_tocca(self) -> None:
        # 02G-netem-vr.sh crea prio 1: + netem 30: come il nostro, ma con un filtro "fw"
        self.con_alias()
        self.netem_plp("ens1", "eno1", filtri={"ens1": FILTRO_EDO, "eno1": FILTRO_EDO})
        for azione in ("prepara", "togli-netem", "chiudi"):
            esito = self.lancia(azione)
            self.assertEqual(esito.returncode, 2, azione)
            self.assertIn("ens1: c'è un'altra configurazione tc (di un altro utente?)", esito.stdout, azione)
            self.assertNotIn("netem PLP attivo", esito.stdout, azione)
        self.assertNotIn("qdisc del", self.chiamate())

    def test_togli_netem_lascia_gli_alias(self) -> None:
        self.con_alias()
        self.netem_plp("ens1", "eno1")
        esito = self.lancia("togli-netem")
        self.assertEqual(esito.returncode, 0, esito.stdout)
        self.assertIn("ens1: nessun netem", esito.stdout)
        self.assertEqual(self.alias("ens1"), "10.66.2.1/30\n")

    def test_rp_filter_rigido_avvisa(self) -> None:
        self.imposta(**{"sysctl_net.ipv4.conf.all.rp_filter": "0", "sysctl_net.ipv4.conf.ens1.rp_filter": "1",
                        "sysctl_net.ipv4.conf.eno1.rp_filter": "2"})
        esito = self.lancia("stato")
        self.assertIn("rp_filter rigido su ens1", esito.stdout)
        self.assertIn("eno1: rp_filter = 2 (non blocca)", esito.stdout)

    def test_senza_ethtool_controlla_comunque_le_code(self) -> None:
        (self.finti / "ethtool").unlink()
        self.imposta(coda_eno1=_CODA_ALTRUI)
        esito = self.lancia("stato")
        self.assertIn("ethtool assente", esito.stdout)
        self.assertIn("eno1: c'è un'altra configurazione tc", esito.stdout)
        self.assertIn("ens1: nessun netem", esito.stdout)

    def test_la_voce_arp_vecchia_viene_tolta_prima_del_controllo(self) -> None:
        self.lancia("stato")
        self.assertIn("ip neigh del 10.66.2.2 dev ens1", self.chiamate())
        self.assertIn("ip neigh del 10.66.1.1 dev eno1", self.chiamate())

    def test_uso_sbagliato(self) -> None:
        esito = self.lancia("boh")
        self.assertEqual(esito.returncode, 1)
        self.assertIn("Uso:", esito.stderr)


class TestProva(GatewayFinto):
    """bash gw_netem.sh prova: apertura TCP verso la porta dell'app (8765) e degli orologi (8766)."""

    def prova(self, app: Optional[int], orologio: Optional[int]) -> subprocess.CompletedProcess:
        self.imposta(**{f"tempo_{porta}": str(us) for porta, us in ((8765, app), (8766, orologio)) if us is not None})
        return self.lancia("prova")

    def test_senza_netem_le_due_porte_uguali(self) -> None:
        esito = self.prova(1000, 900)
        self.assertEqual(esito.returncode, 0, esito.stdout)
        self.assertRegex(esito.stdout, r"1\)\s+1,0 ms\s+0,9 ms")
        self.assertRegex(esito.stdout, r"mediana\s+1,0 ms\s+0,9 ms")
        self.assertIn("VERDETTO: nessun netem, le due porte rispondono uguali (differenza 0,1 ms)", esito.stdout)
        self.assertEqual(self.leggi("aperture").split(), ["8765", "8766"] * 5)

    def test_netem_rallenta_solo_l_app(self) -> None:
        self.netem_plp("ens1", "eno1")
        esito = self.prova(11_200, 1_100)
        self.assertEqual(esito.returncode, 0, esito.stdout)
        self.assertIn("la 8765 deve essere circa 10,0 ms più lenta della 8766 (± 1,0 ms)", esito.stdout)
        self.assertIn("VERDETTO: netem rallenta solo l'app: la 8765 è 10,1 ms più lenta, la 8766 (orologi) no",
                      esito.stdout)

    def test_eno1_non_messo_come_ens1(self) -> None:
        # la prova dal GW passa solo da ens1: eno1 (verso il PC) si controlla dalle impostazioni
        altro_ritardo = _PRIO + "qdisc netem 30: parent 1:3 limit 100000 delay 20ms rate 10Gbit\n"
        for nome, eno1 in (("senza netem", None), ("filtro vecchio", (FILTRO_VECCHIO["eno1"], _CODA_PLP)),
                           ("solo TCP", (FILTRO_TCP["eno1"], _CODA_PLP)),
                           ("ritardo diverso", (FILTRO_PLP["eno1"], altro_ritardo))):
            with self.subTest(eno1=nome):
                self.imposta(coda_eno1=_CODA_NORMALE, filtro_eno1="")
                self.netem_plp("ens1")
                if eno1 is not None:
                    self.netem_plp("eno1", filtri={"eno1": eno1[0]}, coda=eno1[1])
                esito = self.prova(11_000, 1_000)
                self.assertEqual(esito.returncode, 2, esito.stdout)
                self.assertIn("VERDETTO: su ens1 va bene, ma su eno1 (verso il PC) netem non è messo come su ens1",
                              esito.stdout)

    def test_anche_la_8766_rallentata(self) -> None:
        self.netem_plp("ens1", "eno1")
        esito = self.prova(11_000, 11_000)
        self.assertEqual(esito.returncode, 2, esito.stdout)
        self.assertIn("VERDETTO: la 8765 è 0,0 ms più lenta della 8766 invece di circa 10,0 ms: NON misurare",
                      esito.stdout)

    def test_jitter_allarga_la_tolleranza(self) -> None:
        self.netem_plp("ens1", "eno1", coda=_PRIO + "qdisc netem 30: parent 1:3 limit 100000 delay 50ms  5ms "
                                                    "loss 1% rate 10Gbit\n")
        esito = self.prova(58_000, 1_000)
        self.assertEqual(esito.returncode, 0, esito.stdout)
        self.assertIn("circa 50,0 ms più lenta della 8766 (± 10,0 ms)", esito.stdout)

    def test_solo_perdita(self) -> None:
        self.netem_plp("ens1", "eno1", coda=_PRIO + "qdisc netem 30: parent 1:3 limit 100000 loss 1% rate 10Gbit\n")
        esito = self.prova(1_000, 1_000)
        self.assertEqual(esito.returncode, 0, esito.stdout)
        self.assertIn("VERDETTO: netem senza ritardo (solo perdita), solo sulla porta 8765", esito.stdout)

    def test_porta_degli_orologi_chiusa(self) -> None:
        esito = self.prova(1_000, None)
        self.assertEqual(esito.returncode, 2, esito.stdout)
        self.assertRegex(esito.stdout, r"1\)\s+1,0 ms\s+non si apre")
        self.assertIn("VERDETTO: la porta 8766 (orologi) è chiusa: il server IA non è partito con il codice nuovo",
                      esito.stdout)
        self.assertEqual(self.leggi("aperture").split().count("8766"), 1)      # chiusa subito: non si riprova

    def test_porta_dell_app_chiusa(self) -> None:
        esito = self.prova(None, 1_000)
        self.assertEqual(esito.returncode, 2, esito.stdout)
        self.assertIn("VERDETTO: la porta 8765 non si apre", esito.stdout)

    def test_filtro_vecchio(self) -> None:
        self.netem_plp("ens1", "eno1", filtri=FILTRO_VECCHIO)
        esito = self.prova(11_000, 11_000)
        self.assertEqual(esito.returncode, 2, esito.stdout)
        self.assertIn("VERDETTO: netem con il filtro VECCHIO: rallenta anche la 8766", esito.stdout)

    def test_filtro_con_srt_su_8767(self) -> None:
        self.netem_plp("ens1", "eno1", filtri=FILTRO_8767)
        esito = self.prova(11_000, 1_000)
        self.assertEqual(esito.returncode, 2, esito.stdout)
        self.assertIn("VERDETTO: netem con SRT ancora su UDP 8767 (filtro del 05/11-09/11), non su 1234: rilancia "
                      "02G-netem-plp.sh", esito.stdout)

    def test_filtro_senza_udp(self) -> None:
        self.netem_plp("ens1", "eno1", filtri=FILTRO_TCP)
        esito = self.prova(11_000, 1_000)
        self.assertEqual(esito.returncode, 2, esito.stdout)
        self.assertIn("VERDETTO: netem senza la parte UDP 1234 (SRT): rilancia 02G-netem-plp.sh", esito.stdout)

    def test_netem_di_edo(self) -> None:
        self.netem_plp("ens1", "eno1", filtri={"ens1": FILTRO_EDO, "eno1": FILTRO_EDO})
        esito = self.prova(11_000, 1_000)
        self.assertEqual(esito.returncode, 2, esito.stdout)
        self.assertIn("VERDETTO: su ens1 c'è un'altra configurazione tc (di un altro utente?)", esito.stdout)

    def test_aperture_vere_con_bash(self) -> None:
        # il pezzo che misura davvero (bash, /dev/tcp, EPOCHREALTIME), verso una porta aperta e una chiusa
        with socket.socket() as aperta, socket.socket() as libera:
            aperta.bind(("127.0.0.1", 0))
            aperta.listen(16)
            libera.bind(("127.0.0.1", 0))
            chiusa = libera.getsockname()[1]
            libera.close()
            self.imposta(vero_8765=f"127.0.0.1/{aperta.getsockname()[1]}", vero_8766=f"127.0.0.1/{chiusa}")
            esito = self.lancia("prova")
        self.assertEqual(esito.returncode, 2, esito.stdout)
        self.assertRegex(esito.stdout, r"1\)\s+\d+,\d ms\s+non si apre")
        self.assertRegex(esito.stdout, r"mediana\s+\d+,\d ms\s+-")
        self.assertIn("VERDETTO: la porta 8766 (orologi) è chiusa", esito.stdout)


if __name__ == "__main__":
    unittest.main()
