"""Un tc finto per i controlli: come iproute2 legge e stampa un netem e un filtro u32.

Lo usa il tc finto di test_gw_netem.py (``python tc_finto.py qdisc add dev ens1 ... netem ...`` e
``python tc_finto.py filter add dev ens1 ... u32 match ...``): stampa la riga che poi "tc qdisc show" e
"tc filter show" mostrerebbero, oppure rifiuta il comando come tc (uscita 1).

Le regole sono ricopiate da iproute2 (tc/f_u32.c e tc/q_netem.c), solo per i casi che usiamo:

- u32: "match ip dst A/n" → parola a 16; "match ip protocol N M" → pack_key8 a 9; "match ip sport P M" →
  pack_key16 a 20; "match ip dport P M" → pack_key16 a 22. pack_key8/16 allineano la posizione a un multiplo
  di 4 e spostano valore e maschera dentro la parola (8 bit: di 24/16/8/0 bit secondo posizione % 4;
  16 bit: di 16 bit se posizione % 4 == 0). Due condizioni nella stessa parola si uniscono (pack_key).
  Ogni parola si stampa "  match %08x/%08x at %d".
- netem: "distribution" con ritardo 0 o jitter 0 si rifiuta ("distribution specified but no latency and
  jitter values"); la riga si stampa "limit L delay D  J loss P% rate R" (ritardo assente se è 0).
  "loss gemodel P R 1-H 1-K" si stampa "loss gemodel p P r R 1-h 1-H 1-k 1-K" (print_percent, "%g%%");
  la banda si stampa con l'unità maiuscola: 20mbit → 20Mbit, 10gbit → 10Gbit.
"""

from __future__ import annotations

import ipaddress
import sys
from typing import List, Sequence, Tuple

_UNITA_NS = {"ns": 1, "us": 1_000, "ms": 1_000_000, "s": 1_000_000_000}


class Rifiutato(Exception):
    """tc rifiuterebbe il comando."""


def _pack(chiavi: List[List[int]], valore: int, maschera: int, posizione: int) -> None:
    valore &= maschera
    for chiave in chiavi:
        if chiave[2] == posizione:
            if (valore ^ chiave[0]) & maschera & chiave[1]:
                raise Rifiutato("condizioni in conflitto nella stessa parola")
            chiave[0] |= valore
            chiave[1] |= maschera
            return
    if posizione % 4:
        raise Rifiutato("posizione non allineata")
    chiavi.append([valore, maschera, posizione])


def _pack8(chiavi: List[List[int]], valore: int, maschera: int, posizione: int) -> None:
    spostamento = (24, 16, 8, 0)[posizione & 3]
    _pack(chiavi, valore << spostamento, maschera << spostamento, posizione & ~3)


def _pack16(chiavi: List[List[int]], valore: int, maschera: int, posizione: int) -> None:
    spostamento = 16 if posizione & 3 == 0 else 0
    _pack(chiavi, valore << spostamento, maschera << spostamento, posizione & ~3)


def _numero(testo: str) -> int:
    return int(testo, 0)


def argomenti_plp(scheda: str, vecchio: bool = False) -> List[str]:
    """Gli argomenti u32 del filtro TCP 8765 di 02G-netem-plp.sh (vecchio = quello fino al 03/11: solo l'indirizzo)."""
    indirizzo, verso = {"ens1": ("10.66.2.2", "dport"), "eno1": ("10.66.1.1", "sport")}[scheda]
    condizioni = ["match", "ip", "dst", f"{indirizzo}/32"]
    if not vecchio:
        condizioni += ["match", "ip", "protocol", "6", "0xff", "match", "ip", verso, "8765", "0xffff"]
    return condizioni + ["flowid", "1:3"]


def argomenti_srt(scheda: str, porta: int = 1234, protocollo: int = 17) -> List[str]:
    """Gli argomenti u32 del filtro UDP del video su SRT di 02G-netem-plp.sh: 1234 dal 10/11 (8767 dal 05/11 al 09/11)."""
    indirizzo, verso = {"ens1": ("10.66.2.2", "dport"), "eno1": ("10.66.1.1", "sport")}[scheda]
    return ["match", "ip", "dst", f"{indirizzo}/32", "match", "ip", "protocol", str(protocollo), "0xff",
            "match", "ip", verso, str(porta), "0xffff", "flowid", "1:3"]


def filtri_plp(scheda: str, porta_srt: int = 1234) -> str:
    """Quello che "tc filter show dev X" stampa dopo 02G-netem-plp.sh: TCP 8765 e poi UDP 1234 (dal 10/11; con
    porta_srt=8767, i due filtri dal 05/11 al 09/11)."""
    return stampa_filtri([argomenti_plp(scheda), argomenti_srt(scheda, porta_srt)])


def chiavi_u32(argomenti: Sequence[str]) -> List[Tuple[int, int, int]]:
    """(valore, maschera, posizione) di ogni parola, nell'ordine in cui tc le crea."""
    chiavi: List[List[int]] = []
    indice = 0
    while indice < len(argomenti):
        if argomenti[indice] != "match":
            indice += 1
            continue
        if argomenti[indice + 1] != "ip":
            raise Rifiutato(f"non simulato: match {argomenti[indice + 1]}")
        campo = argomenti[indice + 2]
        if campo in ("src", "dst"):
            indirizzo, _, bit = argomenti[indice + 3].partition("/")
            maschera = (0xFFFFFFFF << (32 - int(bit or 32))) & 0xFFFFFFFF
            _pack(chiavi, int(ipaddress.IPv4Address(indirizzo)), maschera, 12 if campo == "src" else 16)
            indice += 4
        elif campo == "protocol":
            _pack8(chiavi, _numero(argomenti[indice + 3]), _numero(argomenti[indice + 4]), 9)
            indice += 5
        elif campo in ("sport", "dport"):
            _pack16(chiavi, _numero(argomenti[indice + 3]), _numero(argomenti[indice + 4]),
                    20 if campo == "sport" else 22)
            indice += 5
        else:
            raise Rifiutato(f"non simulato: match ip {campo}")
    return [(valore, maschera, posizione) for valore, maschera, posizione in chiavi]


def stampa_filtro(argomenti: Sequence[str]) -> str:
    """Quello che "tc filter show dev X" stampa dopo "tc filter add dev X ... u32 <argomenti> flowid F"."""
    return aggiungi_filtro("", argomenti)


def stampa_filtri(elenco: Sequence[Sequence[str]]) -> str:
    """Quello che "tc filter show dev X" stampa dopo più "tc filter add ... prio 2 u32", uno per argomenti."""
    testo = ""
    for argomenti in elenco:
        testo = aggiungi_filtro(testo, argomenti)
    return testo


def aggiungi_filtro(prima: str, argomenti: Sequence[str]) -> str:
    """"tc filter show" dopo un altro "tc filter add ... parent 1: protocol ip prio 2 u32 <argomenti>".

    Il primo filtro u32 di una priorità crea la tabella 800: (le due righe di testa) e il nodo 800::800; ogni
    filtro in più con la stessa priorità diventa un altro nodo della stessa tabella, con il numero dopo
    (800::801, "order 2049"), e si stampa dopo.
    """
    flowid = argomenti[argomenti.index("flowid") + 1]
    testa = "filter parent 1: protocol ip pref 2 u32 chain 0 "
    nodi = prima.count(" fh 800::")
    righe = [] if nodi else [testa, testa + "fh 800: ht divisor 1 "]
    righe.append(testa + f"fh 800::{0x800 + nodi:x} order {0x800 + nodi} key ht 800 bkt 0 flowid {flowid} not_in_hw ")
    righe += [f"  match {valore:08x}/{maschera:08x} at {posizione}" for valore, maschera, posizione in chiavi_u32(argomenti)]
    return prima + "\n".join(righe) + "\n"


def _tempo_ns(testo: str) -> int:
    for unita in ("ns", "us", "ms", "s"):
        if testo.endswith(unita) and testo[:-len(unita)].replace(".", "", 1).isdigit():
            return round(float(testo[:-len(unita)]) * _UNITA_NS[unita])
    raise Rifiutato(f'Illegal "latency" {testo}')


def _scrivi_tempo(ns: int) -> str:
    """Come sprint_time64 di iproute2: tre cifre significative."""
    for limite, unita in ((1_000_000_000, "s"), (1_000_000, "ms"), (1_000, "us")):
        if ns >= limite:
            return f"{ns / limite:.3g}{unita}"
    return f"{ns}ns"


def _percentuale(testo: str, nome: str) -> float:
    """get_percent di iproute2: "1%", "0.1%" (anche senza %; da 0 a 100), altrimenti Rifiutato."""
    try:
        valore = float(testo[:-1] if testo.endswith("%") else testo)
    except ValueError:
        raise Rifiutato(f'Illegal "{nome}"') from None
    if not 0 <= valore <= 100:
        raise Rifiutato(f'Illegal "{nome}"')
    return valore


def _banda(testo: str) -> str:
    """La banda come la stampa tc, oppure Rifiutato per un'unità che non conosciamo.

    Come get_rate64 e print_rate di iproute2: la banda diventa byte al secondo interi (unità senza maiuscole),
    poi si stampa in bit con K/M/G, dividendo per 1000 finché il numero è almeno 1000 e o si divide esatto o è
    almeno un milione: 20mbit → 20Mbit, 2.5mbit → 2500Kbit, 1000kbit → 1Mbit, 0.5gbit → 500Mbit.
    """
    piccolo = testo.lower()
    for unita, scala in (("kbit", 1e3), ("mbit", 1e6), ("gbit", 1e9)):
        numero = piccolo[:-len(unita)]
        if piccolo.endswith(unita) and numero.replace(".", "", 1).isdigit():
            bit = int(float(numero) * scala / 8) * 8
            break
    else:
        raise Rifiutato(f'Illegal "rate" {testo}')
    indice = 0
    while indice < 4 and bit >= 1000 and (bit % 1000 == 0 or bit >= 1_000_000):
        bit //= 1000
        indice += 1
    return f"{bit}{('', 'K', 'M', 'G', 'T')[indice]}bit"


def stampa_netem(argomenti: Sequence[str]) -> str:
    """La riga di "tc qdisc show" per "netem <argomenti>", oppure Rifiutato come farebbe tc."""
    ritardo = jitter = 0
    perdita, limite, distribuzione, velocita = "", "1000", False, ""
    raffica: List[float] = []
    indice = 0
    while indice < len(argomenti):
        parola = argomenti[indice]
        if parola in ("delay", "latency"):
            ritardo = _tempo_ns(argomenti[indice + 1])
            indice += 2
            if indice < len(argomenti) and argomenti[indice][:1].isdigit():
                jitter = _tempo_ns(argomenti[indice])
                indice += 1
        elif parola == "distribution":
            distribuzione, indice = True, indice + 2
        elif parola == "loss" and indice + 1 < len(argomenti) and argomenti[indice + 1] == "gemodel":
            indice += 2
            while indice < len(argomenti) and len(raffica) < 4 and argomenti[indice][:1].isdigit():
                raffica.append(_percentuale(argomenti[indice], "loss"))
                indice += 1
            if len(raffica) != 4:                   # 02G le passa sempre tutte e quattro
                raise Rifiutato("non simulato: gemodel senza i quattro valori")
        elif parola == "loss":
            perdita, indice = argomenti[indice + 1], indice + 2
            _percentuale(perdita, "loss")
        elif parola == "limit":
            limite, indice = argomenti[indice + 1], indice + 2
        elif parola == "rate":
            velocita, indice = _banda(argomenti[indice + 1]), indice + 2
        else:
            raise Rifiutato(f"What is \"{parola}\"?")
    if distribuzione and (ritardo == 0 or jitter == 0):
        raise Rifiutato("distribution specified but no latency and jitter values")
    testo = f"limit {limite}"
    if ritardo:
        testo += f" delay {_scrivi_tempo(ritardo)}" + (f"  {_scrivi_tempo(jitter)}" if jitter else "")
    if perdita:
        testo += f" loss {float(perdita.rstrip('%')):g}%"
    if raffica:
        testo += " loss gemodel" + "".join(f" {nome} {valore:g}%" for nome, valore in zip(("p", "r", "1-h", "1-k"), raffica))
    if velocita:
        testo += f" rate {velocita}"
    return testo


def main(argomenti: Sequence[str]) -> int:
    """tc_finto.py qdisc add dev X parent 1:3 handle 30: netem ...  |  tc_finto.py filter add dev X ... u32 ...

    Per "filter add" legge da stdin quello che "tc filter show" stampava prima e scrive tutto quello che
    stampa dopo (i filtri di prima e quello nuovo).
    """
    sys.stdout.reconfigure(newline="\n")        # a capo Linux anche su Windows: le righe le legge bash
    try:
        if argomenti[:2] == ["qdisc", "add"] and "netem" in argomenti:
            resto = argomenti[argomenti.index("netem") + 1:]
            print(f"qdisc netem 30: parent 1:3 {stampa_netem(resto)}")
        elif argomenti[:2] == ["filter", "add"] and "u32" in argomenti:
            sys.stdout.write(aggiungi_filtro(sys.stdin.read(), argomenti[argomenti.index("u32") + 1:]))
        else:
            raise Rifiutato("comando non simulato: " + " ".join(argomenti))
    except Rifiutato as errore:
        print(errore, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
