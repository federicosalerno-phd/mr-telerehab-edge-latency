"""Controlli di cattura_gateway.sh su un gateway finto (bash di Git su Windows).

sudo, tcpdump, tc, ip e sysctl sono piccoli script messi per primi nel PATH; timeout è quello vero. Le
schede sono cartelle finte (SCHEDE_SYS al posto di /sys/class/net). Il tcpdump finto scrive un file vuoto
e, quando timeout lo ferma, i suoi conteggi finali come quello vero.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Dict

from netem_gateway import leggi_netem
from prove_giornata import Prova, leggi_contorno
from test_gw_netem import BASH, FILTRO_PLP, posix

_SCRIPT = Path(__file__).resolve().parents[1] / "cattura_gateway.sh"
_TC_S = """qdisc noqueue 0: dev lo root refcnt 2
 Sent 0 bytes 0 pkt (dropped 0, overlimits 0 requeues 0)
qdisc prio 1: dev ens1 root refcnt 2 bands 3 priomap 1 1 1 1 1 1 1 1 1 1 1 1 1 1 1 1
 Sent 2626 bytes 15 pkt (dropped 0, overlimits 0 requeues 0)
qdisc netem 30: dev ens1 parent 1:3 limit 100000 delay 10ms rate 10Gbit
 Sent 900 bytes 9 pkt (dropped 0, overlimits 0 requeues 0)
qdisc prio 1: dev eno1 root refcnt 2 bands 3 priomap 1 1 1 1 1 1 1 1 1 1 1 1 1 1 1 1
 Sent 42 bytes 1 pkt (dropped 0, overlimits 0 requeues 0)
qdisc netem 30: dev eno1 parent 1:3 limit 100000 delay 10ms rate 10Gbit
 Sent 700 bytes 7 pkt (dropped 0, overlimits 0 requeues 0)
"""
_CODA = ("qdisc prio 1: root refcnt 2 bands 3 priomap 1 1 1 1 1 1 1 1 1 1 1 1 1 1 1 1\n"
         "qdisc netem 30: parent 1:3 limit 100000 delay 10ms rate 10Gbit\n")
_TESTA = '#!/usr/bin/env bash\necho "{nome} $*" >> "$FINTO_LOG"\nS="$FINTO_STATO"\n'
_FINTI = {
    "sudo": 'while [[ $# -gt 0 && "$1" == -* ]]; do shift; done\n[[ $# -eq 0 ]] && exit 0\nexec "$@"\n',
    "tcpdump": r'''[[ "${1:-}" == "--help" ]] && { echo "  --time-stamp-precision"; exit 0; }
echo "filtro di tcpdump: ${!#}" >> "$FINTO_LOG"
prima=""
for a in "$@"; do [[ "$prima" == "-w" ]] && : > "$a"; prima="$a"; done
[[ -f "$S/tcpdump_esce" ]] && { echo "tcpdump: finto errore" >&2; exit 1; }
trap 'echo "3 packets captured" >&2; echo "0 packets dropped by kernel" >&2; exit 0' TERM
while true; do sleep 0.2; done
''',
    "tc": r'''case "$*" in
    "-s qdisc show")    cat "$S/tc_s" ;;
    "qdisc show dev "*) cat "$S/coda_$4" ;;
    "filter show dev "*) cat "$S/filtro_$4" ;;
esac
''',
    "ip": "exit 0\n",
    "sysctl": "exit 0\n",
}


@unittest.skipIf(BASH is None, "serve bash (Git Bash su Windows)")
class TestCatturaGateway(unittest.TestCase):
    def setUp(self) -> None:
        self.cartella = Path(tempfile.mkdtemp(prefix="cattura_gw_"))
        self.finti, self.stato, self.casa = self.cartella / "finti", self.cartella / "stato", self.cartella / "casa"
        self.schede = self.cartella / "schede"
        for cartella in (self.finti, self.stato, self.casa):
            cartella.mkdir()
        for scheda in ("eno1", "ens1"):
            (self.schede / scheda).mkdir(parents=True)
            (self.schede / scheda / "operstate").write_text("up\n", newline="\n")
            (self.stato / f"coda_{scheda}").write_text(_CODA, newline="\n")
            (self.stato / f"filtro_{scheda}").write_text(FILTRO_PLP[scheda], newline="\n")
        (self.stato / "tc_s").write_text(_TC_S, newline="\n")
        self.log = self.cartella / "chiamate.log"
        for nome, corpo in _FINTI.items():
            (self.finti / nome).write_text(_TESTA.format(nome=nome) + corpo, newline="\n")

    def tearDown(self) -> None:
        shutil.rmtree(self.cartella, ignore_errors=True)

    def lancia(self, *argomenti: str) -> subprocess.CompletedProcess:
        ambiente: Dict[str, str] = dict(os.environ, FINTO_LOG=posix(self.log), FINTO_STATO=posix(self.stato),
                                        SCHEDE_SYS=posix(self.schede), HOME=posix(self.casa), LC_ALL="C")
        ambiente["PATH"] = posix(self.finti) + ":" + ("/usr/bin:/bin" if os.name == "nt" else ambiente["PATH"])
        return subprocess.run([BASH, posix(_SCRIPT), *argomenti], capture_output=True, text=True, encoding="utf-8",
                              env=ambiente, timeout=120)

    def filtri_di_tcpdump(self) -> list:
        return [r.split(": ", 1)[1] for r in self.log.read_text().splitlines() if r.startswith("filtro di tcpdump: ")]

    def test_porte_catturate(self) -> None:
        # la porta TCP 8766 dei PING degli orologi e la UDP 1234 del video su SRT si catturano sempre, anche con il
        # comando del 03/11 ("8765")
        (self.stato / "tcpdump_esce").write_text("")          # le catture si fermano subito: basta il filtro
        tutte = "tcp port 8765 or tcp port 8766 or udp port 1234"
        for argomenti, filtro in ((("prova_a",), tutte), (("prova_b", "eno1", "ens1", "8765", "150"), tutte),
                                  (("prova_c", "eno1", "ens1", "8765,8766"), tutte),
                                  (("prova_d", "eno1", "ens1", "9000"), "tcp port 9000 or tcp port 8766 or udp port 1234")):
            with self.subTest(argomenti=argomenti):
                if self.log.exists():
                    self.log.unlink()
                esito = self.lancia(*argomenti)
                self.assertEqual(esito.returncode, 1, esito.stdout + esito.stderr)    # "una cattura non è partita"
                self.assertEqual(self.filtri_di_tcpdump(), [filtro, filtro])

    def test_parametri_sbagliati(self) -> None:
        for argomenti in (("x", "eno1", "ens1", "87a5"), ("x", "eno1", "ens1", "8765,"), ("x", "eno1", "ens1", "70000"),
                          ("x", "eno1", "ens1", "8765", "5"), ("x", "eth9")):
            with self.subTest(argomenti=argomenti):
                esito = self.lancia(*argomenti)
                self.assertEqual(esito.returncode, 1, esito.stdout + esito.stderr)
                self.assertFalse(self.log.exists() and "tcpdump -i" in self.log.read_text())

    def test_prova_intera_con_code_e_filtri_nello_stato(self) -> None:
        esito = self.lancia("ritardo10_01", "eno1", "ens1", "8765", "10")     # si ferma da sola dopo 10 s
        self.assertEqual(esito.returncode, 0, esito.stdout + esito.stderr)
        self.assertIn("Durata massima raggiunta (10 s)", esito.stdout)
        self.assertEqual(self.filtri_di_tcpdump(), ["tcp port 8765 or tcp port 8766 or udp port 1234"] * 2)
        [cartella] = list((self.casa / "catture").iterdir())
        self.assertTrue((cartella / "lato_paziente_eno1.pcap").is_file() and (cartella / "lato_server_ens1.pcap").is_file())
        stato = (cartella / "stato_gateway.txt").read_text(encoding="utf-8")
        for momento in ("prima", "dopo"):
            self.assertIn(f"### {momento}: ", stato)
        for riga in ("### filtro di tcpdump: tcp port 8765 or tcp port 8766 or udp port 1234", "### tc qdisc show dev ens1",
                     "### tc filter show dev eno1", "  match 0000223d/0000ffff at 20", "  match 223d0000/ffff0000 at 20",
                     "  match 000004d2/0000ffff at 20", "  match 04d20000/ffff0000 at 20", "fh 800::801 order 2049"):
            self.assertIn(riga, stato)
        # il file resta leggibile come prima: netem e contatori da "tc -s", in più i blocchi dei filtri; le code non
        # raddoppiano. Come netem_gateway.py chiama i due filtri del 05/11 lo decide la sessione del report.
        netem = leggi_netem(cartella / "stato_gateway.txt")
        self.assertEqual((netem.schede["ens1"].ritardo_ms, netem.pacchetti, sorted(netem.filtri)),
                         (10.0, {"ens1": 0, "eno1": 0}, ["eno1", "ens1"]))
        contorno = leggi_contorno(Prova("ritardo10_01", cartella, None))
        self.assertEqual(len(contorno.code_prima or []), 5)          # le 5 righe "qdisc" di "tc -s qdisc show"
        self.assertEqual(contorno.code_prima, contorno.code_dopo)
        self.assertEqual(contorno.persi_kernel, {"lato_paziente": 0, "lato_server": 0})


if __name__ == "__main__":
    unittest.main()
