"""gw_netem.sh e 02G-netem-plp.sh su un GW diverso da quello di Torino (plp_gw.conf), per esempio a Remoto.

Stesso gateway finto di test_gw_netem.py, con le schede enp1s0 (verso il PC paziente) ed enp2s0 (verso il
server IA) e qualche comando finto in più: sysctl -w, iptables con le regole in un file, ethtool -K,
ip route get. Senza plp_gw.conf gli script si comportano come a Torino: lo controllano gli altri test.
"""

from __future__ import annotations

import os
import shutil
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from test_gw_netem import _SCRIPT, _SCRIPT_02G, GatewayFinto, posix

_PAZ, _SRV = "enp1s0", "enp2s0"
_CODA_NORMALE = "qdisc fq_codel 0: root refcnt 2 limit 10240p flows 1024\n"

_IP = r'''case "$*" in
    "-4 addr show dev "*) [ -f "$S/ind_$5" ] && sed 's/^/    inet /; s/$/ scope global/' "$S/ind_$5" ;;
    "addr add "*)         echo "$3" >> "$S/ind_$5" ;;
    "addr del "*)         grep -vx "$3" "$S/ind_$5" > "$S/t"; mv "$S/t" "$S/ind_$5" ;;
    "neigh show "*)       m="$(cat "$S/vicino_$3" 2> /dev/null)"; [ -n "$m" ] && echo "$3 dev x lladdr $m REACHABLE" ;;
    "-4 route get "*)     cat "$S/rotta" 2> /dev/null ;;
esac
exit 0
'''
_SYSCTL = r'''if [ "$1" = "-n" ]; then cat "$S/sysctl_$2"; exit $?; fi
for a in "$@"; do case "$a" in *=*) echo "${a#*=}" > "$S/sysctl_${a%%=*}" ;; esac; done
exit 0
'''
# regole in file: forward_regole e nat_regole, una per riga come "-A CATENA spec"; politica in forward_politica
_IPTABLES = r'''tabella=filter
if [ "$1" = "-t" ]; then tabella="$2"; shift 2; fi
f="$S/${tabella}_regole"; touch "$f"
azione="$1"; catena="$2"; shift 2
if [ "$azione" = "-I" ]; then shift; fi        # la posizione
riga="-A $catena $*"
case "$azione" in
    -S) echo "-P $catena $(cat "$S/forward_politica" 2> /dev/null || echo ACCEPT)"; grep -- "^-A $catena " "$f"; true ;;
    -C) grep -qxF -- "$riga" "$f" ;;
    -A|-I) echo "$riga" >> "$f" ;;
    -D) grep -qxF -- "$riga" "$f" || exit 1
        awk -v r="$riga" '!fatto && $0 == r { fatto = 1; next } { print }' "$f" > "$S/t"; mv "$S/t" "$f" ;;
esac
'''
_ETHTOOL = r'''if [ "$1" = "-K" ]; then v="${!#}"; echo "$v" > "$S/offload_$2"; exit 0; fi
v="$(cat "$S/offload_$2")"
printf 'tcp-segmentation-offload: %s\ngeneric-segmentation-offload: %s\ngeneric-receive-offload: %s\n' "$v" "$v" "$v"
'''
_TESTA = '#!/usr/bin/env bash\necho "{nome} $*" >> "$FINTO_LOG"\nS="$FINTO_STATO"\n'


class GatewayRemoto(GatewayFinto):
    """Un GW con schede enp1s0/enp2s0 e un plp_gw.conf in una cartella a parte (con lo stato di "prepara")."""

    def setUp(self) -> None:
        super().setUp()
        for nome, corpo in (("ip", _IP), ("sysctl", _SYSCTL), ("iptables", _IPTABLES), ("ethtool", _ETHTOOL)):
            (self.finti / nome).write_text(_TESTA.format(nome=nome) + corpo, newline="\n")
        self.cartella_conf = Path(tempfile.mkdtemp(prefix="plp_conf_"))
        self.conf = self.cartella_conf / "plp_gw.conf"
        self.imposta(**{f"coda_{_PAZ}": _CODA_NORMALE, f"coda_{_SRV}": _CODA_NORMALE,
                        f"offload_{_PAZ}": "off", f"offload_{_SRV}": "off", "vicino_10.66.1.1": "aa:bb:cc:00:00:01",
                        "vicino_10.66.2.2": "aa:bb:cc:00:00:02"})
        self.addCleanup(shutil.rmtree, self.cartella_conf, True)

    def scrivi_conf(self, **valori: str) -> None:
        base = {"SCHEDA_PAZIENTE": _PAZ, "SCHEDA_SERVER": _SRV, "MODO": "alias", "IP_SERVER": "10.66.2.2",
                "GW_NOSTRO": "1", "RTT_BASE_MS": "2"}
        base.update(valori)
        self.conf.write_text("# prova\n" + "".join(f"{k}={v}\n" for k, v in base.items()), newline="\n")

    def lancia(self, *argomenti: str, script: Path = _SCRIPT):  # type: ignore[override]
        with mock.patch.dict(os.environ, {"PLP_GW_CONF": posix(self.conf)}):
            return super().lancia(*argomenti, script=script)


class TestRemotoAlias(GatewayRemoto):
    def test_prepara_gw_nostro_accende_inoltro_e_spegne_offload_poi_chiudi_rimette(self) -> None:
        self.scrivi_conf()
        self.imposta(sysctl_net_ipv4_ip_forward="0", **{f"offload_{_PAZ}": "on", f"offload_{_SRV}": "on"},
                     forward_politica="DROP")
        esito = self.lancia("prepara")
        self.assertEqual(esito.returncode, 0, esito.stdout + esito.stderr)
        self.assertIn("10.66.1.2/30", self.alias(_PAZ))
        self.assertIn("10.66.2.1/30", self.alias(_SRV))
        self.assertEqual(self.leggi("sysctl_net.ipv4.ip_forward").strip(), "1")
        self.assertEqual(self.leggi(f"offload_{_PAZ}").strip(), "off")
        self.assertEqual(self.leggi("filter_regole").count("--comment plp -j ACCEPT"), 2)
        self.assertNotIn("MASQUERADE", self.leggi("nat_regole"))
        self.assertNotIn("arp_ignore", esito.stdout)               # serve solo a Torino
        self.assertIn("risponde (ZBOOK, MAC aa:bb:cc:00:00:01", esito.stdout)
        self.assertTrue((self.cartella_conf / ".stato_gw_nostro").is_file())
        # rilanciare prepara non perde com'era il GW prima
        self.lancia("prepara")
        self.assertIn("ip_forward=0", (self.cartella_conf / ".stato_gw_nostro").read_text())

        esito = self.lancia("chiudi")
        self.assertEqual(esito.returncode, 0, esito.stdout + esito.stderr)
        self.assertEqual(self.leggi("sysctl_net.ipv4.ip_forward").strip(), "0")
        self.assertEqual(self.leggi(f"offload_{_SRV}").strip(), "on")
        self.assertEqual(self.leggi("filter_regole").strip(), "")
        self.assertNotIn("10.66", self.alias(_PAZ) + self.alias(_SRV))
        self.assertFalse((self.cartella_conf / ".stato_gw_nostro").exists())
        self.assertIn("GW richiuso", esito.stdout)

    def test_chiudi_toglie_le_regole_anche_se_la_scheda_e_cambiata(self) -> None:
        self.scrivi_conf()
        self.imposta(forward_politica="DROP", offload_wlan9="on")
        self.lancia("prepara")
        self.assertEqual(self.leggi("filter_regole").count("plp"), 2)
        # plp_gw.conf corretto dopo "prepara": un'altra scheda verso il server; prepara di nuovo, poi chiudi
        self.scrivi_conf(SCHEDA_SERVER="wlan9")
        self.imposta(coda_wlan9=_CODA_NORMALE)
        self.lancia("prepara")
        self.assertIn("offload wlan9 gro on", (self.cartella_conf / ".stato_gw_nostro").read_text())
        esito = self.lancia("chiudi")
        self.assertEqual(self.leggi("filter_regole").strip(), "", esito.stdout)     # anche le due con enp2s0
        self.assertEqual(self.leggi("offload_wlan9").strip(), "on")
        self.assertNotIn("restano regole iptables plp", esito.stdout)

    def test_chiudi_via_ssh_sul_cavo_toglie_l_alias_per_ultimo(self) -> None:
        self.scrivi_conf()
        self.lancia("prepara")
        with mock.patch.dict(os.environ, {"SSH_CONNECTION": "10.66.1.1 50123 10.66.1.2 22"}):
            esito = self.lancia("chiudi")
        self.assertEqual(esito.returncode, 0, esito.stdout + esito.stderr)
        self.assertIn("si toglie fra 3 secondi", esito.stdout)
        self.assertIn("GW richiuso", esito.stdout)
        self.assertIn("10.66.1.2/30", self.alias(_PAZ))               # ancora lì: la finestra ssh vive fino al riepilogo
        self.assertNotIn("10.66.2.1", self.alias(_SRV))
        for _ in range(40):
            if "10.66.1.2/30" not in self.alias(_PAZ):
                break
            time.sleep(0.25)
        self.assertNotIn("10.66.1.2/30", self.alias(_PAZ))

    def test_inoltro_gia_libero_niente_regole(self) -> None:
        self.scrivi_conf()
        esito = self.lancia("prepara")
        self.assertEqual(esito.returncode, 0, esito.stdout)
        self.assertEqual(self.leggi("filter_regole").strip(), "")

    def test_gw_condiviso_si_controlla_soltanto(self) -> None:
        self.scrivi_conf(GW_NOSTRO="0")
        self.imposta(sysctl_net_ipv4_ip_forward="0", sysctl_net_ipv4_conf_all_arp_ignore="1",
                     sysctl_net_ipv4_conf_all_arp_announce="2")
        esito = self.lancia("prepara")
        self.assertEqual(esito.returncode, 2, esito.stdout)
        self.assertIn("ip_forward = 0 invece di 1", esito.stdout)
        self.assertNotIn(" -w ", self.chiamate())
        self.assertNotIn("iptables -I", self.chiamate())

    def test_netem_02g_sulle_schede_di_remoto(self) -> None:
        self.scrivi_conf()
        self.imposta(**{f"ind_{_PAZ}": "10.66.1.2/30\n", f"ind_{_SRV}": "10.66.2.1/30\n"})
        esito = self.lancia("50ms", "5ms", "1%", script=_SCRIPT_02G)
        self.assertEqual(esito.returncode, 0, esito.stdout + esito.stderr)
        self.assertIn(f"verso 10.66.2.2 su {_SRV}, verso 10.66.1.1 su {_PAZ}", esito.stdout)
        self.assertIn("match 0a420202/ffffffff at 16", self.leggi(f"filtro_{_SRV}"))
        self.assertIn("match 0a420101/ffffffff at 16", self.leggi(f"filtro_{_PAZ}"))
        self.assertNotIn("eno1", self.chiamate() + esito.stdout)
        stato = self.lancia("stato")
        self.assertIn(f"{_SRV}: netem PLP attivo solo sull'app", stato.stdout)
        self.assertIn(f"{_PAZ}: netem PLP attivo solo sull'app", stato.stdout)
        togli = self.lancia("togli-netem")
        self.assertIn(f"netem PLP tolto da {_SRV}", togli.stdout)
        self.assertIn(f"netem PLP tolto da {_PAZ}", togli.stdout)

    def test_02g_senza_alias_sul_lato_server_si_rifiuta(self) -> None:
        self.scrivi_conf()
        self.imposta(**{f"ind_{_PAZ}": "10.66.1.2/30\n"})
        esito = self.lancia("10ms", script=_SCRIPT_02G)
        self.assertEqual(esito.returncode, 1)
        self.assertIn(f"sudo ip addr add 10.66.2.1/30 dev {_SRV}", esito.stdout)


class TestRemotoNat(GatewayRemoto):
    def setUp(self) -> None:
        super().setUp()
        self.scrivi_conf(MODO="nat", IP_SERVER="192.0.2.117", RTT_BASE_MS="40")
        self.imposta(rotta=f"192.0.2.117 via 192.168.1.1 dev {_SRV} src 192.168.1.50 uid 1000\n")

    def test_prepara_mette_il_nat_e_chiudi_lo_toglie(self) -> None:
        esito = self.lancia("prepara")
        self.assertEqual(esito.returncode, 0, esito.stdout + esito.stderr)
        self.assertIn(f"-A POSTROUTING -s 10.66.1.0/30 -o {_SRV} -m comment --comment plp -j MASQUERADE",
                      self.leggi("nat_regole"))
        self.assertEqual(self.alias(_SRV), "")                      # niente alias verso Internet
        self.assertIn(f"verso il server 192.0.2.117 il GW esce da {_SRV}", esito.stdout)
        self.assertIn("NAT: 10.66.1.1 esce", esito.stdout)
        esito = self.lancia("chiudi")
        self.assertEqual(self.leggi("nat_regole").strip(), "")
        self.assertIn("GW richiuso", esito.stdout)

    def test_scheda_server_sbagliata_avvisa(self) -> None:
        self.imposta(rotta="192.0.2.117 via 10.0.0.1 dev wlan0 src 10.0.0.5\n")
        esito = self.lancia("prepara")
        self.assertEqual(esito.returncode, 2)
        self.assertIn("esce da 'wlan0' e non da enp2s0", esito.stdout)

    def test_prova_via_internet_tollera_il_jitter_della_rete(self) -> None:
        # niente netem, RTT di base 40 ms: 2,5 ms fra le due porte è il jitter di Internet, non un errore (margine 4 ms);
        # con 6 ms di differenza invece si ripete
        self.imposta(tempo_8765="40000\n", tempo_8766="37500\n")
        esito = self.lancia("prova")
        self.assertIn("OK          VERDETTO: nessun netem", esito.stdout, esito.stdout)
        self.imposta(tempo_8765="44000\n", tempo_8766="38000\n")
        esito = self.lancia("prova")
        self.assertIn("ATTENZIONE  VERDETTO: nessun netem, ma le due porte differiscono", esito.stdout)

    def test_ip_con_zeri_davanti_non_e_ottale(self) -> None:
        self.scrivi_conf(MODO="nat", IP_SERVER="192.000.002.117", RTT_BASE_MS="40")
        self.imposta(**{f"ind_{_PAZ}": "10.66.1.2/30\n"})
        esito = self.lancia("10ms", script=_SCRIPT_02G)
        self.assertEqual(esito.returncode, 0, esito.stdout + esito.stderr)
        self.assertIn("match c0000275/ffffffff at 16", self.leggi(f"filtro_{_SRV}"))
        self.assertIn("ip dst 192.0.2.117/32", self.chiamate())
        stato = self.lancia("stato")
        self.assertIn(f"{_SRV}: netem PLP attivo solo sull'app", stato.stdout)

    def test_netem_verso_il_server_pubblico_con_la_coda_dall_rtt_di_base(self) -> None:
        self.imposta(**{f"ind_{_PAZ}": "10.66.1.2/30\n"})
        esito = self.lancia("25ms", "0ms", "0%", "20mbit", script=_SCRIPT_02G)
        self.assertEqual(esito.returncode, 0, esito.stdout + esito.stderr)
        self.assertIn("match c0000275/ffffffff at 16", self.leggi(f"filtro_{_SRV}"))   # 192.0.2.117
        # RTT 2·25 + 40 = 90 ms, buffer 225 ms: ⌈20e6 · (225 + 25) ms / (1374 · 8)⌉ = 455 pacchetti
        self.assertIn("limit 455", self.leggi(f"coda_{_SRV}"))
        stato = self.lancia("stato")
        self.assertIn(f"{_SRV}: netem PLP attivo solo sull'app", stato.stdout)


class TestConfSbagliata(GatewayRemoto):
    def test_valori_impossibili_fermano_tutto(self) -> None:
        for valori, parola in (({"MODO": "alias", "IP_SERVER": "192.0.2.117"}, "MODO=nat"),
                               ({"SCHEDA_SERVER": _PAZ}, "due schede diverse"),
                               ({"MODO": "ponte"}, "alias oppure nat"),
                               ({"MODO": "nat", "IP_SERVER": "192.0.2.117", "GW_NOSTRO": "0"}, "GW_NOSTRO=1"),
                               ({"IP_SERVER": "10.66.2"}, "IPv4")):
            with self.subTest(valori=valori):
                self.scrivi_conf(**valori)
                esito = self.lancia("stato")
                self.assertEqual(esito.returncode, 1)
                self.assertIn(parola, esito.stderr)
                self.assertEqual(self.lancia("10ms", script=_SCRIPT_02G).returncode, 1)
        self.assertNotIn("addr add", self.chiamate())
        self.assertNotIn("qdisc add", self.chiamate())

    def test_file_scritto_male_non_ricade_su_eno1(self) -> None:
        base = "SCHEDA_SERVER=enp2s0\nMODO=alias\nIP_SERVER=10.66.2.2\nGW_NOSTRO=1\n"
        for testo, parola in (("SCHEDA_PAZIENTE = enp1s0\n" + base, "riga 1"),            # spazi intorno a =
                              ("export SCHEDA_PAZIENTE=enp1s0\n" + base, "riga 1"),
                              ("SCHEDA_PAZIENTE=enp1s0\r\n" + base, "a capo di Windows"),
                              (base, "SCHEDA_PAZIENTE e SCHEDA_SERVER")):              # scheda mancante
            with self.subTest(testo=testo):
                self.conf.write_bytes(testo.encode())
                esito = self.lancia("stato")
                self.assertEqual(esito.returncode, 1, esito.stdout)
                self.assertIn(parola, esito.stderr)
                self.assertNotIn("eno1", esito.stdout + esito.stderr)
                self.assertEqual(self.lancia("10ms", script=_SCRIPT_02G).returncode, 1)
        self.assertNotIn("qdisc add", self.chiamate())


if __name__ == "__main__":
    unittest.main()
