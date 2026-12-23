"""Controlli degli script per il gateway: gw_controllo.sh, gw_prepara.sh, gw_ripristina.sh.

Girano con bash (Git Bash su Windows) su un gateway finto: ip, sysctl, iptables, tc, sudo,
chronyc... sono piccoli script messi per primi nel PATH. Scrivono ogni chiamata in un
registro e tengono lo stato del gateway (rotte, sysctl, firewall, code di rete) in file,
così si può controllare che il ripristino rimetta tutto esattamente com'era.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Dict, Optional

_QUI = Path(__file__).resolve().parents[1]
_SCRIPT = ("gw_controllo.sh", "gw_prepara.sh", "gw_ripristina.sh", "cattura_gateway.sh")


def _bash() -> Optional[str]:
    """Il bash vero: su Windows quello di Git (non il bash.exe di WSL), su Linux quello del sistema."""
    if os.name != "nt":
        return shutil.which("bash")
    for base in (os.environ.get("ProgramFiles"), os.environ.get("ProgramW6432"), r"C:\Program Files"):
        candidato = Path(base or "") / "Git" / "usr" / "bin" / "bash.exe"
        if base and candidato.is_file():
            return str(candidato)
    return None


_BASH = _bash()
_PATH_DI_BASE = str(Path(_BASH).parent) if os.name == "nt" and _BASH else "/usr/bin:/bin"


def _posix(percorso: Path) -> str:
    """Un percorso come lo vuole bash (su Windows /c/Users/...)."""
    testo = str(Path(percorso).resolve())
    return testo if os.name != "nt" else "/" + testo[0].lower() + testo[2:].replace("\\", "/")


_TESTA = '#!/usr/bin/env bash\necho "{nome} $*" >> "$FINTO_LOG"\n'
_FINTI = {
    "ip": r'''S="$FINTO_STATO"
while [[ $# -gt 0 && "$1" == -* ]]; do shift; done
oggetto="${1:-}"; shift || true
case "$oggetto" in
    addr|address)
        if [[ "${1:-}" == "show" && "${2:-}" == "dev" ]]; then grep "^$3 " "$S/indirizzi" || true
        else cat "$S/indirizzi"; fi ;;
    link)
        if [[ "${1:-}" == "show" && "${2:-}" == "type" ]]; then cat "$S/ponti" 2> /dev/null || true
        elif [[ "${1:-}" == "show" && "${2:-}" == "dev" ]]; then
            padrone=""
            if grep -qx "$3" "$S/schiave" 2> /dev/null; then padrone=" master br0"; fi
            echo "2: $3: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc fq_codel${padrone} state UP mode DEFAULT"
        else awk '{print $1, $2}' "$S/indirizzi"; fi ;;
    route)
        azione="${1:-show}"; shift || true
        case "$azione" in
            show|list)
                if [[ $# -eq 0 ]]; then cat "$S/rotte"
                elif [[ "$1" == "default" ]]; then grep '^default ' "$S/rotte" || true
                else
                    if [[ "$1" == "exact" ]]; then shift; fi
                    awk -v d="${1%/32}" '$1 == d' "$S/rotte"
                fi ;;
            add)
                if [[ "${FINTO_GUASTO:-}" == "ip_route_add" ]]; then echo "RTNETLINK answers: Operation not permitted" >&2; exit 2; fi
                if awk -v d="${1%/32}" '$1 == d {t = 1} END {exit !t}' "$S/rotte"; then echo "RTNETLINK answers: File exists" >&2; exit 2; fi
                echo "${1%/32} dev $3 scope link" >> "$S/rotte" ;;
            del|delete)
                if ! awk -v d="${1%/32}" '$1 == d {t = 1} END {exit !t}' "$S/rotte"; then echo "RTNETLINK answers: No such process" >&2; exit 2; fi
                awk -v d="${1%/32}" '$1 != d' "$S/rotte" > "$S/rotte.nuove"; mv "$S/rotte.nuove" "$S/rotte" ;;
            get)
                riga="$(awk -v d="$1" '$1 == d' "$S/rotte" | head -n1)"
                if [[ -z "$riga" ]]; then riga="$(grep '/26 ' "$S/rotte" | head -n1)"; fi
                scheda="$(awk '{for (i = 1; i < NF; i++) if ($i == "dev") {print $(i + 1); exit}}' <<< "$riga")"
                echo "$1 dev $scheda src 192.0.2.95 uid 1000"
                echo "    cache" ;;
        esac ;;
esac
exit 0
''',
    "sysctl": r'''S="$FINTO_STATO/sysctl"
modo=leggi
case "${1:-}" in -n) modo=valore; shift ;; -w) modo=scrivi; shift ;; esac
for voce in "$@"; do
    chiave="${voce%%=*}"
    if [[ ! -f "$S/$chiave" ]]; then echo "sysctl: cannot stat /proc/sys/${chiave//.//}: No such file or directory" >&2; exit 255; fi
    case "$modo" in
        valore) cat "$S/$chiave" ;;
        scrivi) echo "${voce#*=}" > "$S/$chiave"; echo "$chiave = ${voce#*=}" ;;
        leggi)  echo "$chiave = $(cat "$S/$chiave")" ;;
    esac
done
''',
    "iptables": r'''S="$FINTO_STATO"
tabella=filter
if [[ "${1:-}" == "-t" ]]; then tabella="$2"; shift 2; fi
azione="$1"; catena="$2"; shift 2
if [[ "$azione" == "-I" && "${1:-}" =~ ^[0-9]+$ ]]; then shift; fi
regola="-A $catena"
while [[ $# -gt 0 ]]; do
    case "$1" in
        -s|-d) x="$2"; [[ "$x" == */* ]] || x="$x/32"; regola+=" $1 $x"; shift 2 ;;
        *) regola+=" $1"; shift ;;
    esac
done
case "$tabella$azione" in
    filter-S) echo "-P FORWARD $(cat "$S/politica")"; cat "$S/forward" ;;
    nat-S)    echo "-P POSTROUTING ACCEPT"; cat "$S/nat" ;;
    filter-C) grep -qxF -- "$regola" "$S/forward" || { echo "iptables: Bad rule (does a matching rule exist in that chain?)." >&2; exit 1; } ;;
    filter-I) { echo "$regola"; cat "$S/forward"; } > "$S/forward.nuovo"; mv "$S/forward.nuovo" "$S/forward" ;;
    filter-D) grep -qxF -- "$regola" "$S/forward" || { echo "iptables: Bad rule" >&2; exit 1; }
              awk -v r="$regola" '$0 == r && !fatto {fatto = 1; next} {print}' "$S/forward" > "$S/forward.nuovo"
              mv "$S/forward.nuovo" "$S/forward" ;;
esac
exit 0
''',
    "tc": r'''S="$FINTO_STATO"
if [[ "${1:-}" == "-s" ]]; then shift; fi
if [[ "$1 $2" == "qdisc show" ]]; then
    if [[ "${3:-}" == "dev" ]]; then
        tipo="$(cat "$S/coda_$4")"
        echo "qdisc $tipo 1: root refcnt 2 limit 1000"
        if [[ "$tipo" == "prio" ]]; then echo "qdisc netem 40: parent 1:4 limit 1000 delay 10ms"; fi
    else
        for scheda in eno1 ens1; do echo "qdisc $(cat "$S/coda_$scheda") 1: dev $scheda root refcnt 2"; done
    fi
elif [[ "$1 $2" == "qdisc del" ]]; then
    cp "$S/coda_predefinita_$4" "$S/coda_$4"
fi
exit 0
''',
    "sudo": r'''permesso="$(cat "$FINTO_STATO/sudo")"
while [[ $# -gt 0 && "$1" == -* ]]; do
    if [[ "$1" == "-v" ]]; then
        if [[ "$permesso" == "si" ]]; then exit 0; fi
        echo "Sorry, user gwuser may not run sudo on gw-finto." >&2; exit 1
    fi
    shift
done
if [[ "$permesso" != "si" ]]; then echo "sudo: a password is required" >&2; exit 1; fi
exec "$@"
''',
    "chronyc": 'if [[ "${1:-}" == "tracking" ]]; then cat "$FINTO_STATO/chrony"; fi\nexit 0\n',
    "systemctl": 'grep -qx "${@: -1}" "$FINTO_STATO/servizi_attivi" 2> /dev/null && exit 0\nexit 3\n',
    "df": ('echo "Filesystem     1024-blocks     Used Available Capacity Mounted on"\n'
           'echo "/dev/sda2        100000000 50000000 $(cat "$FINTO_STATO/libero_kb") 50% /"\n'),
    "uptime": 'echo "up 3 hours, 2 minutes"\n',
    "who": 'echo "gwuser     tty2         2026-10-26 09:00 (tty2)"\n',
    "hostname": 'echo gw-finto\n',
    "tcpdump": 'exit 0\n',
    "tmux": 'exit 0\n',
    "ethtool": 'exit 0\n',
}
_SYSCTL = {
    "net.ipv4.ip_forward": "0", "net.ipv4.conf.all.arp_ignore": "0", "net.ipv4.conf.all.arp_announce": "0",
    "net.ipv4.conf.all.send_redirects": "1", "net.ipv4.conf.eno1.send_redirects": "1",
    "net.ipv4.conf.ens1.send_redirects": "1", "net.ipv4.conf.all.rp_filter": "2",
    "net.ipv4.conf.eno1.rp_filter": "2", "net.ipv4.conf.ens1.rp_filter": "2", "net.ipv4.conf.all.proxy_arp": "0",
}
_STATO = {
    "indirizzi": "lo UNKNOWN 127.0.0.1/8\neno1 UP 192.0.2.95/26\nens1 UP 192.0.2.96/26\n",
    "rotte": ("default via 192.0.2.126 dev ens1 proto static\n"
              "192.0.2.64/26 dev eno1 proto kernel scope link src 192.0.2.95\n"
              "192.0.2.64/26 dev ens1 proto kernel scope link src 192.0.2.96\n"),
    "politica": "ACCEPT\n", "forward": "", "nat": "",
    "coda_eno1": "fq_codel\n", "coda_ens1": "fq_codel\n",
    "coda_predefinita_eno1": "fq_codel\n", "coda_predefinita_ens1": "fq_codel\n",
    "chrony": ("Reference ID    : C1CC72E8 (ntp1.inrim.it)\nStratum         : 2\n"
               "System time     : 0.000012345 seconds fast of NTP time\nLeap status     : Normal\n"),
    "sudo": "si\n", "libero_kb": "20000000\n", "servizi_attivi": "",
}
_SCHEDE = {"eno1": ("up", "1000", "full", "02:00:00:00:00:10"), "ens1": ("up", "1000", "full", "02:00:00:00:00:0f"),
           "lo": ("unknown", "", "", "02:00:00:00:00:11")}
_SCRITTURE = ("sysctl -w", "route add", "route del", "iptables -I", "iptables -D", "tc qdisc del")


def _scrivi(percorso: Path, testo: str) -> None:
    percorso.parent.mkdir(parents=True, exist_ok=True)
    with percorso.open("w", encoding="utf-8", newline="\n") as file:
        file.write(testo)


@unittest.skipIf(_BASH is None, "bash non disponibile (su Windows serve Git for Windows)")
class _GatewayFinto(unittest.TestCase):
    def setUp(self) -> None:
        cartella = tempfile.TemporaryDirectory()
        self.addCleanup(cartella.cleanup)
        self.base = Path(cartella.name).resolve()
        self.bin, self.stato, self.reti, self.casa = (self.base / n for n in ("bin", "stato", "reti", "casa"))
        self.registro = self.base / "registro.txt"
        for nome, corpo in _FINTI.items():
            self.finto(nome, corpo)
        for chiave, valore in _SYSCTL.items():
            _scrivi(self.stato / "sysctl" / chiave, valore + "\n")
        for nome, testo in _STATO.items():
            _scrivi(self.stato / nome, testo)
        for scheda, valori in _SCHEDE.items():
            for nome, valore in zip(("operstate", "speed", "duplex", "address"), valori):
                _scrivi(self.reti / scheda / nome, valore + "\n")
        self.casa.mkdir()
        _scrivi(self.registro, "")

    def finto(self, nome: str, corpo: str) -> None:
        percorso = self.bin / nome
        _scrivi(percorso, _TESTA.format(nome=nome) + corpo)
        percorso.chmod(0o755)

    def lancia(self, script: str, *argomenti: str, guasto: str = "") -> subprocess.CompletedProcess:
        ambiente = {k: v for k, v in os.environ.items() if k.upper() not in ("PATH", "HOME")}
        ambiente.update(PATH=os.pathsep.join([str(self.bin), _PATH_DI_BASE]), HOME=_posix(self.casa),
                        GW_SYS_NET=_posix(self.reti), FINTO_STATO=_posix(self.stato),
                        FINTO_LOG=_posix(self.registro), FINTO_GUASTO=guasto)
        return subprocess.run([_BASH, _posix(_QUI / script), *argomenti], env=ambiente, capture_output=True,
                              text=True, encoding="utf-8", errors="replace", timeout=180)

    def foto(self) -> Dict[str, str]:
        """Lo stato del gateway finto: file → contenuto."""
        return {p.relative_to(self.stato).as_posix(): p.read_text(encoding="utf-8")
                for p in sorted(self.stato.rglob("*")) if p.is_file()}

    def chiamate(self) -> str:
        return self.registro.read_text(encoding="utf-8")

    def quante(self, inizio: str) -> int:
        """Quante chiamate cominciano così (una chiamata con sudo compare due volte: sudo e il comando)."""
        return sum(riga.startswith(inizio) for riga in self.chiamate().splitlines())

    def file_stato(self) -> Path:
        trovati = sorted(self.casa.glob("stato_iniziale_*.txt"))
        self.assertEqual(len(trovati), 1, trovati)
        return trovati[0]

    def assertNessunaScrittura(self) -> None:
        for comando in _SCRITTURE:
            self.assertNotIn(comando, self.chiamate())


class TestSintassi(unittest.TestCase):
    @unittest.skipIf(_BASH is None, "bash non disponibile")
    def test_bash_n(self) -> None:
        for nome in _SCRIPT:
            with self.subTest(script=nome):
                esito = subprocess.run([_BASH, "-n", _posix(_QUI / nome)], capture_output=True, text=True)
                self.assertEqual(esito.returncode, 0, esito.stderr)


class TestControllo(_GatewayFinto):
    def test_tutto_ok_e_sola_lettura(self) -> None:
        esito = self.lancia("gw_controllo.sh")
        self.assertEqual(esito.returncode, 0, esito.stdout + esito.stderr)
        self.assertIn("Tutto OK", esito.stdout)
        self.assertIn("chrony sincronizzato (C1CC72E8 (ntp1.inrim.it))", esito.stdout)
        self.assertNessunaScrittura()

    def test_tutti_i_problemi(self) -> None:
        _scrivi(self.reti / "ens1" / "operstate", "down\n")
        _scrivi(self.reti / "eno1" / "speed", "100\n")
        _scrivi(self.stato / "politica", "DROP\n")
        _scrivi(self.stato / "nat", "-A POSTROUTING -o ens1 -j MASQUERADE\n")
        _scrivi(self.stato / "coda_eno1", "netem\n")
        _scrivi(self.stato / "chrony", "Reference ID    : 7F7F0101 ()\nLeap status     : Not synchronised\n")
        _scrivi(self.stato / "libero_kb", "1000000\n")
        _scrivi(self.stato / "rotte", _STATO["rotte"].replace("dev ens1 proto static", "dev eno1 proto static"))
        _scrivi(self.stato / "servizi_attivi", "docker\n")
        (self.bin / "tcpdump").unlink()
        if os.name != "nt" and any(Path(d, "tcpdump").exists() for d in ("/usr/sbin", "/sbin")):
            self.skipTest("su questo Linux tcpdump c'è davvero")
        esito = self.lancia("gw_controllo.sh")
        self.assertEqual(esito.returncode, 2, esito.stdout + esito.stderr)
        for atteso in ("ens1 non è attiva", "eno1 va a 100 Mbit/s", "FORWARD DROP", "MASQUERADE",
                       "su eno1 c'è già una regola", "chrony NON sincronizzato", "MB liberi",
                       "la strada verso Internet passa da eno1", "docker è attivo", "manca tcpdump"):
            with self.subTest(atteso=atteso):
                self.assertIn(atteso, esito.stdout)
        self.assertNessunaScrittura()

    def test_senza_sudo(self) -> None:
        _scrivi(self.stato / "sudo", "no\n")
        esito = self.lancia("gw_controllo.sh")
        self.assertEqual(esito.returncode, 2)
        self.assertIn("niente sudo", esito.stdout)
        self.assertIn("(saltato: serve sudo)", esito.stdout)
        self.assertNotIn("iptables", self.chiamate())

    def test_ponte_rotta_altrove_e_preparazione_rimasta(self) -> None:
        _scrivi(self.stato / "schiave", "eno1\n")
        _scrivi(self.stato / "rotte", _STATO["rotte"] + "192.0.2.90 dev ens1 scope link\n")
        _scrivi(self.casa / ".gw_preparazione_attiva", "/home/gwuser/stato_iniziale_x.txt\n")
        esito = self.lancia("gw_controllo.sh")
        self.assertEqual(esito.returncode, 2)
        self.assertIn("eno1 fa parte di un ponte", esito.stdout)
        self.assertIn("rotta /32 verso 192.0.2.90 che non esce da eno1", esito.stdout)
        self.assertIn("preparazione di gw_prepara.sh ancora attiva", esito.stdout)

    def test_parametri_sbagliati(self) -> None:
        for argomenti in (("eno1;rm",), ("eno1", "ens1", "192.0.2")):
            with self.subTest(argomenti=argomenti):
                self.assertEqual(self.lancia("gw_controllo.sh", *argomenti).returncode, 1)


class TestPreparaRipristina(_GatewayFinto):
    def test_prepara_e_ripristina_esatto(self) -> None:
        prima = self.foto()
        esito = self.lancia("gw_prepara.sh")
        self.assertEqual(esito.returncode, 0, esito.stdout + esito.stderr)
        stato = self.file_stato()
        righe = stato.read_text(encoding="utf-8").splitlines()
        self.assertEqual(righe[0], "# GW_STATO 1")
        for attesa in ("PARAMETRI eno1 ens1 192.0.2.90 192.0.2.117", "SYSCTL net.ipv4.ip_forward 0",
                       "SYSCTL net.ipv4.conf.ens1.send_redirects 1", "SYSCTL net.ipv4.conf.all.rp_filter 2",
                       "QDISC eno1 fq_codel", "POLITICA_FORWARD ACCEPT", "ROTTA_PRIMA 192.0.2.90/32 assente",
                       "AGGIUNTO ROTTA 192.0.2.90/32 eno1", "AGGIUNTO ROTTA 192.0.2.117/32 ens1"):
            with self.subTest(attesa=attesa):
                self.assertIn(attesa, righe)
        self.assertFalse(any(r.startswith("AGGIUNTO FORWARD") for r in righe))    # il firewall non blocca
        dopo = self.foto()
        for chiave, voluto in (("ip_forward", "1"), ("conf.all.arp_ignore", "1"), ("conf.all.arp_announce", "2"),
                               ("conf.all.send_redirects", "0"), ("conf.eno1.send_redirects", "0"),
                               ("conf.ens1.send_redirects", "0")):
            self.assertEqual(dopo[f"sysctl/net.ipv4.{chiave}"], voluto + "\n", chiave)
        self.assertIn("192.0.2.90 dev eno1 scope link", dopo["rotte"])
        self.assertIn("192.0.2.117 dev ens1 scope link", dopo["rotte"])
        self.assertIn("route add 192.0.2.117 mask 255.255.255.255 192.0.2.95", esito.stdout)
        self.assertIn("route add 192.0.2.90 mask 255.255.255.255 192.0.2.96", esito.stdout)
        puntatore = self.casa / ".gw_preparazione_attiva"
        self.assertEqual(puntatore.read_text(encoding="utf-8").strip(), _posix(stato))
        # durante la giornata: netem filtrato sulla porta (prio + netem) e rp_filter cambiato a mano
        _scrivi(self.stato / "coda_ens1", "prio\n")
        _scrivi(self.stato / "sysctl" / "net.ipv4.conf.eno1.rp_filter", "0\n")
        esito = self.lancia("gw_ripristina.sh")
        self.assertEqual(esito.returncode, 0, esito.stdout + esito.stderr)
        self.assertEqual(self.foto(), prima)
        self.assertFalse(puntatore.exists())
        self.assertIn("route delete 192.0.2.117", esito.stdout)
        self.assertEqual(sum(r.startswith("RIPRISTINATO ") for r in stato.read_text(encoding="utf-8").splitlines()), 1)
        # una seconda volta, con il file indicato: niente da fare
        esito = self.lancia("gw_ripristina.sh", _posix(stato))
        self.assertEqual(esito.returncode, 0, esito.stdout + esito.stderr)
        self.assertEqual(self.foto(), prima)
        self.assertEqual(sum(r.startswith("RIPRISTINATO ") for r in stato.read_text(encoding="utf-8").splitlines()), 1)

    def test_due_volte_tiene_lo_stato_di_partenza(self) -> None:
        prima = self.foto()
        self.assertEqual(self.lancia("gw_prepara.sh").returncode, 0)
        esito = self.lancia("gw_prepara.sh")
        self.assertEqual(esito.returncode, 0, esito.stdout + esito.stderr)
        self.assertIn("Preparazione già fatta", esito.stdout)
        righe = self.file_stato().read_text(encoding="utf-8").splitlines()
        self.assertIn("SYSCTL net.ipv4.ip_forward 0", righe)
        self.assertEqual(len(righe), len(set(righe)))                  # nessuna riga ripetuta
        self.assertEqual(self.quante("ip route add"), 2)
        self.assertEqual(self.lancia("gw_ripristina.sh").returncode, 0)
        self.assertEqual(self.foto(), prima)

    def test_firewall_che_blocca(self) -> None:
        _scrivi(self.stato / "politica", "DROP\n")
        prima = self.foto()
        for _ in range(2):
            esito = self.lancia("gw_prepara.sh")
            self.assertEqual(esito.returncode, 0, esito.stdout + esito.stderr)
        regole = self.foto()["forward"].splitlines()
        self.assertEqual(sorted(regole), ["-A FORWARD -s 192.0.2.117/32 -d 192.0.2.90/32 -j ACCEPT",
                                          "-A FORWARD -s 192.0.2.90/32 -d 192.0.2.117/32 -j ACCEPT"])
        righe = self.file_stato().read_text(encoding="utf-8").splitlines()
        self.assertIn("AGGIUNTO FORWARD 192.0.2.90 192.0.2.117", righe)
        self.assertEqual(self.lancia("gw_ripristina.sh").returncode, 0)
        self.assertEqual(self.foto(), prima)

    def test_regole_che_bloccano_con_politica_accept(self) -> None:
        _scrivi(self.stato / "forward", "-A FORWARD -j REJECT --reject-with icmp-host-prohibited\n")
        prima = self.foto()
        self.assertEqual(self.lancia("gw_prepara.sh").returncode, 0)
        self.assertEqual(len(self.foto()["forward"].splitlines()), 3)
        self.assertEqual(self.lancia("gw_ripristina.sh").returncode, 0)
        self.assertEqual(self.foto(), prima)

    def test_rotta_gia_presente_su_altra_scheda(self) -> None:
        _scrivi(self.stato / "rotte", _STATO["rotte"] + "192.0.2.90 dev ens1 scope link\n")
        prima = self.foto()
        esito = self.lancia("gw_prepara.sh")
        self.assertEqual(esito.returncode, 1)
        self.assertIn("C'è già una rotta verso 192.0.2.90", esito.stderr)
        self.assertIn("Preparazione rimasta a metà", esito.stderr)
        self.assertIn("ROTTA_PRIMA 192.0.2.90/32 presente", self.file_stato().read_text(encoding="utf-8"))
        esito = self.lancia("gw_ripristina.sh")
        self.assertEqual(esito.returncode, 0, esito.stdout + esito.stderr)
        self.assertEqual(self.foto(), prima)                       # la rotta di prima resta

    def test_guasto_a_meta(self) -> None:
        prima = self.foto()
        esito = self.lancia("gw_prepara.sh", guasto="ip_route_add")
        self.assertEqual(esito.returncode, 1)
        self.assertIn("Operation not permitted", esito.stderr)
        self.assertNotIn("AGGIUNTO ROTTA", self.file_stato().read_text(encoding="utf-8"))
        self.assertEqual(self.lancia("gw_ripristina.sh").returncode, 0)
        self.assertEqual(self.foto(), prima)

    def test_senza_sudo_o_con_scheda_sbagliata_non_cambia_niente(self) -> None:
        for argomenti, sudo in (((), "no"), (("eth9",), "si")):
            with self.subTest(argomenti=argomenti, sudo=sudo):
                _scrivi(self.stato / "sudo", sudo + "\n")
                prima = self.foto()
                self.assertEqual(self.lancia("gw_prepara.sh", *argomenti).returncode, 1)
                self.assertEqual(self.foto(), prima)
                self.assertEqual(list(self.casa.iterdir()), [])
        self.assertNessunaScrittura()

    def test_parametri_diversi_da_quelli_attivi(self) -> None:
        self.assertEqual(self.lancia("gw_prepara.sh").returncode, 0)
        esito = self.lancia("gw_prepara.sh", "eno1", "ens1", "192.0.2.91")
        self.assertEqual(esito.returncode, 1)
        self.assertIn("altri parametri", esito.stderr)

    def test_netem_di_altri_resta(self) -> None:
        _scrivi(self.stato / "coda_eno1", "netem\n")
        prima = self.foto()
        self.assertEqual(self.lancia("gw_prepara.sh").returncode, 0)
        esito = self.lancia("gw_ripristina.sh")
        self.assertEqual(esito.returncode, 0, esito.stdout + esito.stderr)
        self.assertEqual(self.foto(), prima)
        self.assertNotIn("tc qdisc del", self.chiamate())

    def test_file_di_stato_manomesso(self) -> None:
        stato = self.casa / "stato_iniziale_20261026_100000.txt"
        _scrivi(stato, "# GW_STATO 1\nSYSCTL net.ipv4.ip_forward 1;touch_x\n")
        esito = self.lancia("gw_ripristina.sh", _posix(stato))
        self.assertEqual(esito.returncode, 1)
        self.assertIn("Riga non valida", esito.stderr)
        self.assertNessunaScrittura()
        _scrivi(stato, "una riga qualsiasi\n")
        self.assertEqual(self.lancia("gw_ripristina.sh", _posix(stato)).returncode, 1)

    def test_ripristina_senza_preparazione(self) -> None:
        esito = self.lancia("gw_ripristina.sh")
        self.assertEqual(esito.returncode, 1)
        self.assertIn("Nessuna preparazione attiva", esito.stderr)


if __name__ == "__main__":
    unittest.main()
