"""
NETEM_GATEWAY.PY - Il netem davvero attivo sul gateway, e il controllo dei suoi effetti
======================================================================================
Serve a report_netem.py:

- leggi_netem(): da stato_gateway.txt (scritto da cattura_gateway.sh prima e dopo la prova) il
  netem di ens1 (verso il server) e di eno1 (verso il PC), con ritardo, jitter e perdita, quanti
  pacchetti ha trattenuto durante la prova e (dal 04/11) il filtro di tc: quali pacchetti finivano in netem;
- netem_scenario(), filtro_scenario(): il netem di uno scenario e il suo filtro, dalle sue prove (avvisa se
  cambiano da una prova all'altra);
- controlli_netem(): di quanto sono cresciuti i tempi rispetto allo scenario senza netem, e di quanto
  dovevano crescere. Il giro dei PING degli orologi (porta 8766, fuori da netem) non deve crescere.

Il netem di 02G-netem-plp.sh è "qdisc netem 30: ... parent 1:3". Un netem con un altro
identificativo si riporta lo stesso, segnato "non PLP". Il netem di altro utente (02G-netem-vr.sh) usa anche
lui 30: parent 1:3: da tc qdisc non si distingue, lo distingue il filtro. Il filtro è in stato_gateway.txt
solo dal 04/11; dal 04/11 02G-netem-plp.sh manda in netem solo la connessione TCP dell'app (porta 8765).

Dove compare il ritardo: tcpdump registra i pacchetti in uscita DOPO la coda, quindi il ritardo di
netem finisce dentro l'attraversamento del gateway: t2 → t3 (verso il server, netem su ens1) e
t7 → t9 (verso il PC, netem su eno1). "Rete + gateway" = (t11 − t1) − (t5 − t4) cresce della somma dei
due; t1 → t11 contiene anche il server (MediaPipe cambia con o senza la mano), quindi è solo informazione.
"""

from __future__ import annotations

import ipaddress
import re
import statistics
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

SCHEDE = ("ens1", "eno1")               # ens1 = uscita verso il server, eno1 = uscita verso il PC
TOLLERANZA_MS = 1.0                     # esito OK se |crescita − attesa| ≤ max(1 ms, 10 % dell'attesa, ...)
TOLLERANZA_QUOTA = 0.10
TOLLERANZA_JITTER = 2.5                 # FRAME: + 2,5 × jitter di ens1 (l'ultimo pezzo TCP porta il massimo)
SCONOSCIUTO = "sconosciuto"
NESSUNO = "nessuno"
CAMBIATO = "cambiato durante la prova"
NON_APPLICABILE = "non applicabile"
RETE_GATEWAY = "calcolato.rete_gateway_us"      # (t11 − t1) − (t5 − t4) di ogni frame, vedi report_netem.py
GIRO_PING = "calcolato.giro_ping_us"            # (t_d − t_a) − (t_c − t_b) dei PING degli orologi, vedi report_netem.py
PORTA_APP = 8765                                # solo la connessione TCP dell'app passa da netem (dal 04/11)
PORTA_SRT = 1234                                # e il video su SRT (UDP), con il GW: 1234 dal 10/11...
PORTA_SRT_VECCHIA = 8767                        # ... 8767 dal 05/11 (unica giornata SRT con il GW prima del 10/11).
                                                # I ponti senza GW: 8767 fino al 06/11, 1234 dal 09/11
FILTRO_APP = f"netem solo sull'app: TCP {PORTA_APP} e UDP {PORTA_SRT}"
FILTRO_APP_VECCHIO = f"netem solo sull'app: TCP {PORTA_APP} e UDP {PORTA_SRT_VECCHIA} (porta SRT dal 05/11 al 09/11)"
FILTRO_PORTA = f"netem solo su TCP {PORTA_APP}, senza il video su SRT (filtro del 04/11)"
FILTRO_TUTTO = "tutto il traffico verso PC e server, anche i PING (filtro vecchio)"
FILTRO_ALTRO = "filtro non PLP (di altro utente?)"
FILTRO_NESSUNO = "nessun filtro"
DESTINAZIONI = {"ens1": ("10.66.2.2", "dport"), "eno1": ("10.66.1.1", "sport")}   # come in 02G-netem-plp.sh

_SEZIONE = re.compile(r"### (prima|dopo)\b")
_SEZIONE_FILTRO = re.compile(r"### tc filter show dev (\S+)")
_PER_SCHEDA = re.compile(r"### tc (qdisc|filter) show dev ")
_MATCH = re.compile(r"\bmatch ([0-9a-f]{8})/([0-9a-f]{8}) at (\d+)\b")
_U32 = re.compile(r" u32( |$)")
_FLOWID_FILTRO = re.compile(r"^filter .* \*?flowid (\S+)")
_NETEM = re.compile(r"^qdisc netem (\S+): dev (\S+) (?:root|parent (\S+))(.*)$")
_TEMPO = r"(\d+(?:\.\d+)?)(us|ms|s)\b"
_RITARDO = re.compile(rf"\bdelay {_TEMPO}(?: {_TEMPO})?")
_NUMERO_PCT = r"(\d+(?:\.\d+)?(?:e-?\d+)?)%"          # tc stampa con "%g": sotto lo 0,0001 % diventa "5e-05%"
_PERDITA = re.compile(rf"\bloss (?:random )?{_NUMERO_PCT}")
_RAFFICA = re.compile(rf"\bloss gemodel p {_NUMERO_PCT} r {_NUMERO_PCT} 1-h {_NUMERO_PCT} 1-k {_NUMERO_PCT}")
_BANDA = re.compile(r"\brate (\d+(?:\.\d+)?)([KMG]?)bit\b")
_INVIATI = re.compile(r"^\s*Sent \d+ bytes (\d+) pkt")
_FATTORE_MS = {"us": 0.001, "ms": 1.0, "s": 1000.0}
_FATTORE_MBIT = {"": 1e-6, "K": 1e-3, "M": 1.0, "G": 1e3}
BANDA_FIFO_MBIT = 1000.0        # da qui in su "rate" non limita: è il "rate 10gbit" che tiene i pacchetti in ordine


@dataclass(frozen=True)
class Netem:
    """Un netem come lo scrive "tc qdisc show"."""

    ritardo_ms: Optional[float]
    jitter_ms: Optional[float]
    perdita_pct: Optional[float]                # con le raffiche: la perdita media del modello
    nostro: bool                # "netem 30: parent 1:3", cioè la coda di 02G-netem-plp.sh
    testo: str                  # i parametri come li scrive tc (senza seed)
    banda_mbit: Optional[float] = None          # None = banda non limitata (niente "rate", o il "rate 10gbit")
    raffica: Optional[Tuple[float, float, float, float]] = None   # "loss gemodel": p, r, 1-h, 1-k in %


@dataclass(frozen=True)
class NetemProva:
    """Il netem di una prova, da stato_gateway.txt.

    Attributes:
        letto: False se il file manca o non ha le parti "prima"/"dopo" (allora il netem è sconosciuto).
        schede: scheda → netem alla fine della prova (None = nessun netem).
        pacchetti: scheda → pacchetti trattenuti da netem durante la prova (None = non si sa).
        cambiato: il netem prima e dopo la prova non è lo stesso: i ritardi della prova non sono noti.
        filtri: scheda → filtro di tc alla fine della prova (FILTRO_PORTA, FILTRO_TUTTO, ...); vuoto se
            stato_gateway.txt non contiene i filtri (catture fatte prima del 04/11).
    """

    letto: bool
    schede: Dict[str, Optional[Netem]] = field(default_factory=dict)
    pacchetti: Dict[str, Optional[int]] = field(default_factory=dict)
    cambiato: bool = False
    filtri: Dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class NetemScenario:
    """Il netem di uno scenario: descrizione per scheda, ritardi nominali (None = non noti), jitter di ens1,
    perdita impostata per scheda in % (None = non nota)."""

    descrizione: Dict[str, str]
    ritardi_ms: Optional[Dict[str, float]]
    jitter_ms: Optional[float]
    perdite_pct: Optional[Dict[str, float]] = None
    fattori_varianza: Optional[Dict[str, float]] = None   # scheda → varianza dei persi / quella binomiale (raffiche)
    banda_mbit: Optional[float] = None                    # banda limitata verso il server (ens1), None = no


@dataclass(frozen=True)
class Verifica:
    """Un tempo da controllare.

    Attributes:
        tipo: "ritardo" (deve crescere dei ritardi delle schede), "zero" (non deve crescere: netem sta
            dentro il gateway, o non lo tocca) o "informazione" (si mostra la crescita, senza esito).
        schede: le schede il cui ritardo finisce dentro questo tempo.
        frame: il tempo dipende dall'ultimo pezzo TCP di un FRAME: tolleranza allargata dal jitter di ens1.
        anche_senza_ritardo: si controlla anche con un netem di sola perdita, con attesa 0 (dal 04/11 tutti i tempi
            tranne t1 → t11: se crescono, TCP non regge la perdita, vedi perdita_gateway.spiega_controlli).
    """

    chiave: str
    etichetta: str
    colonna: str                # "fonte.colonna" come in tabella_risultati, o RETE_GATEWAY / GIRO_PING
    tipo: str
    schede: Tuple[str, ...] = ()
    frame: bool = False
    anche_senza_ritardo: bool = False


VERIFICHE = (
    Verifica("gateway_andata", "dentro il gateway, andata FRAME (t2 → t3)", "frame.gateway_andata_us", "ritardo",
             ("ens1",), frame=True, anche_senza_ritardo=True),
    Verifica("gateway_ritorno", "dentro il gateway, ritorno MANO (t7 → t9)", "frame.gateway_ritorno_us", "ritardo",
             ("eno1",), anche_senza_ritardo=True),
    Verifica("rete_gateway", "rete + gateway: (t11 − t1) − (t5 − t4)", RETE_GATEWAY, "ritardo", SCHEDE, frame=True,
             anche_senza_ritardo=True),
    Verifica("giro_pc_gateway", "giro PC ↔ gateway (senza il gateway)", "frame.rete_lato_paziente_us", "zero",
             anche_senza_ritardo=True),
    Verifica("giro_gateway_server", "giro gateway ↔ server (senza il server)", "frame.rete_lato_server_us", "zero",
             anche_senza_ritardo=True),
    Verifica("totale_mano", "t1 → t11 (contiene anche il server)", "frame.totale_us", "informazione", SCHEDE),
    Verifica("giro_ping", "giro PING (porta 8766, fuori da netem)", GIRO_PING, "zero", anche_senza_ritardo=True),
)


@dataclass(frozen=True)
class ScenarioControllo:
    """Ciò che serve a controllare uno scenario: ritardi e jitter nominali, mediane (ms) delle colonne di VERIFICHE.

    Attributes:
        senza_netem: nessun netem su tutte e due le schede (può fare da riferimento). None = si deduce dai
            ritardi (tutti 0), come prima del 04/11: allora un netem di sola perdita conterebbe come "senza netem".
        note: colonna → perché quel controllo non si applica a questo scenario (esito "non applicabile").
    """

    nome: str
    ritardi_ms: Optional[Dict[str, float]]
    mediane_ms: Dict[str, Optional[float]]
    jitter_ms: Optional[float] = None
    senza_netem: Optional[bool] = None
    note: Dict[str, str] = field(default_factory=dict)


def leggi_netem(percorso: Path) -> NetemProva:
    """Il netem di ens1 e eno1 prima e dopo la prova, e il suo filtro (se c'è), da stato_gateway.txt."""
    if not Path(percorso).is_file():
        return NetemProva(False)
    sezioni: Dict[str, Dict[str, List[Any]]] = {}       # prima/dopo → scheda → [Netem, pacchetti]
    filtri: Dict[str, Dict[str, List[str]]] = {}        # prima/dopo → scheda → righe di "tc filter show"
    attuale: Optional[str] = None
    ultima: Optional[str] = None
    blocco_filtro: Optional[str] = None
    per_scheda = False
    for riga in Path(percorso).read_text(encoding="utf-8", errors="replace").splitlines():
        trovato = _SEZIONE.match(riga)
        if trovato is not None:
            attuale, ultima, blocco_filtro, per_scheda = trovato.group(1), None, None, False
            sezioni.setdefault(attuale, {})
            continue
        if attuale is None:
            continue
        if riga.startswith("### "):         # un altro comando: le code scheda per scheda si leggono già da "tc -s"
            ultima, per_scheda = None, _PER_SCHEDA.match(riga) is not None
            filtro = _SEZIONE_FILTRO.match(riga)
            blocco_filtro = filtro.group(1) if filtro is not None and filtro.group(1) in SCHEDE else None
            if blocco_filtro is not None:
                filtri.setdefault(attuale, {})[blocco_filtro] = []
            continue
        if blocco_filtro is not None:
            filtri[attuale][blocco_filtro].append(riga)
            continue
        if per_scheda:
            continue
        netem = _NETEM.match(" ".join(riga.split()))
        if netem is not None and netem.group(2) in SCHEDE:
            sezioni[attuale][netem.group(2)] = [_netem(netem.group(1), netem.group(3), netem.group(4)), None]
            ultima = netem.group(2)
        elif ultima is not None and _INVIATI.match(riga):
            sezioni[attuale][ultima][1] = int(_INVIATI.match(riga).group(1))
            ultima = None
        elif riga.startswith("qdisc "):
            ultima = None
    if not sezioni:
        return NetemProva(False)
    prima, dopo = sezioni.get("prima", {}), sezioni.get("dopo")
    finale = dopo if dopo is not None else prima         # senza "dopo" (script interrotto) vale "prima"
    schede = {s: finale[s][0] if s in finale else None for s in SCHEDE}
    pacchetti = {s: _durante(prima.get(s), dopo.get(s)) if dopo is not None else None for s in SCHEDE}
    cambiato = dopo is not None and "prima" in sezioni and any(
        (prima[s][0] if s in prima else None) != schede[s] for s in SCHEDE)
    blocchi = filtri.get("dopo" if dopo is not None else "prima", {})
    return NetemProva(True, schede, pacchetti, cambiato, {s: tipo_filtro(s, righe) for s, righe in blocchi.items()})


def righe_filtro_plp(scheda: str, porta: int = PORTA_APP, protocollo: int = 6) -> Tuple[str, str, str]:
    """Le tre righe "match" che "tc filter show" stampa per un filtro u32 di 02G-netem-plp.sh su una scheda.

    u32 (iproute2) mette ogni condizione in una parola di 32 bit dell'intestazione IP, a una posizione
    multipla di 4, e la stampa come "match valore/maschera at posizione":
    - destinazione /32: la parola a 16, tutta;
    - protocol 6 (TCP) o 17 (UDP), byte 9: la parola a 8, con il valore spostato di 16 bit → 00060000/00ff0000;
    - dport (byte 22-23): la metà bassa della parola a 20; sport (byte 20-21): la metà alta.
    """
    indirizzo, verso = DESTINAZIONI[scheda]
    esadecimale = f"{porta:04x}"
    righe_porta = {"dport": f"match 0000{esadecimale}/0000ffff at 20", "sport": f"match {esadecimale}0000/ffff0000 at 20"}
    return (f"match {int(ipaddress.IPv4Address(indirizzo)):08x}/ffffffff at 16",
            f"match {protocollo:04x}0000/00ff0000 at 8", righe_porta[verso])


def firme_filtri(righe: Sequence[str]) -> List[str]:
    """Una firma per filtro, "flowid|righe match in ordine, separate da ;", in ordine ("?" = non u32).

    Come firme_filtri() di gw_netem.sh: le righe "filter" senza flowid (le teste della tabella u32) non contano.
    """
    firme: List[str] = []
    flowid: Optional[str] = None
    match: List[str] = []
    for riga in (" ".join(r.split()) for r in righe if r.strip()):         # spazi e tabulazioni messi a posto
        trovato = _FLOWID_FILTRO.search(riga) if riga.startswith("filter ") else None
        if riga.startswith("filter ") and not _U32.search(riga):
            firme.append(f"?|{riga}")                   # un filtro che non è u32 (per esempio "fw" di altro utente)
        elif trovato is not None:
            if flowid is not None:
                firme.append(f"{flowid}|{';'.join(sorted(match))}")
            flowid, match = trovato.group(1), []
        elif riga.startswith("match "):
            flowid = flowid or "?"                      # una riga "match" senza filtro: strano
            match.append(riga)
    if flowid is not None:
        firme.append(f"{flowid}|{';'.join(sorted(match))}")
    return sorted(firme)


def firma_plp(scheda: str, quale: str) -> str:
    """La firma di un nostro filtro: "tcp" (TCP 8765), "udp" (UDP 1234, video su SRT), "udp8767" (il video su SRT dal
    05/11 al 09/11) o "vecchio" (solo l'indirizzo)."""
    righe = {"tcp": righe_filtro_plp(scheda), "udp": righe_filtro_plp(scheda, PORTA_SRT, 17),
             "udp8767": righe_filtro_plp(scheda, PORTA_SRT_VECCHIA, 17), "vecchio": righe_filtro_plp(scheda)[:1]}[quale]
    return "1:3|" + ";".join(sorted(righe))


def porta_srt_del_filtro(filtro: str, predefinita: int = PORTA_SRT) -> int:
    """La porta UDP del video su SRT in uno scenario, dal suo filtro (filtro_scenario): 8767 per le giornate dal 05/11 al
    09/11, altrimenti `predefinita`."""
    return PORTA_SRT_VECCHIA if filtro.startswith(FILTRO_APP_VECCHIO) else predefinita


def porta_srt_filtrata(filtro: str) -> Optional[int]:
    """La porta UDP del video su SRT che netem filtrava (filtro_scenario), None se il filtro non ne aveva."""
    if filtro.startswith(FILTRO_APP_VECCHIO):
        return PORTA_SRT_VECCHIA
    return PORTA_SRT if filtro.startswith(FILTRO_APP) else None


_UDP_CATTURATA = re.compile(r"^### filtro di tcpdump: .*?\budp port (\d+)", re.MULTILINE)


def porta_srt_della_cattura(stato: Path) -> Optional[int]:
    """La porta UDP che cattura_gateway.sh registrava, dalla riga "### filtro di tcpdump" di stato_gateway.txt (8767 dal
    05/11, 1234 dal 10/11). None se il file manca, non registrava UDP (prima del 05/11) o dice porte diverse."""
    try:
        testo = Path(stato).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    porte = {int(p) for p in _UDP_CATTURATA.findall(testo)}
    return porte.pop() if len(porte) == 1 else None


def tipo_filtro(scheda: str, righe: Sequence[str]) -> str:
    """Il filtro di una scheda dalle righe di "tc filter show" (spazi e ordine delle righe non contano).

    La stessa regola di gw_netem.sh e 02G-netem-plp.sh: si legge filtro per filtro e i nostri sono solo filtri
    u32 con flowid 1:3 ed esattamente le loro righe "match", niente di più.
    - FILTRO_APP: i due filtri di oggi (10/11), TCP 8765 e UDP 1234;
    - FILTRO_APP_VECCHIO: i due filtri dal 05/11 al 09/11, TCP 8765 e UDP 8767;
    - FILTRO_PORTA: il solo filtro TCP 8765 (04/11);
    - FILTRO_TUTTO: il filtro vecchio, fino al 03/11 (solo l'indirizzo);
    - FILTRO_NESSUNO: nessun filtro; FILTRO_ALTRO: qualsiasi altra cosa (per esempio "fw" di altro utente, o i nostri due
      più un altro filtro).
    """
    firme = firme_filtri(righe)
    if not firme:
        return FILTRO_NESSUNO
    if firme == sorted([firma_plp(scheda, "tcp"), firma_plp(scheda, "udp")]):
        return FILTRO_APP
    if firme == sorted([firma_plp(scheda, "tcp"), firma_plp(scheda, "udp8767")]):
        return FILTRO_APP_VECCHIO
    if firme == [firma_plp(scheda, "tcp")]:
        return FILTRO_PORTA
    return FILTRO_TUTTO if firme == [firma_plp(scheda, "vecchio")] else FILTRO_ALTRO


def filtro_scenario(nome: str, prove: Sequence[Tuple[str, bool, NetemProva]]) -> Tuple[str, List[str]]:
    """Il filtro di netem di uno scenario in parole, e gli avvisi.

    Si guardano le prove usate (o tutte, se nessuna è usata), solo sulle schede che avevano un netem.
    """
    lette = [riga for riga in prove if riga[2].letto]
    scelte = [riga for riga in lette if riga[1]] or lette
    trovati: Set[Optional[str]] = {netem.filtri.get(s) for _, _, netem in scelte for s in SCHEDE if netem.schede.get(s)}
    if not trovati:
        return "nessun netem", []
    if len(trovati) == 1 and trovati <= {FILTRO_APP, FILTRO_APP_VECCHIO, FILTRO_PORTA}:
        return f"{next(iter(trovati))}: PING degli orologi, ICMP e NTP fuori da netem", []
    if trovati == {None}:
        return "non registrato (stato_gateway.txt senza i filtri, catture fatte prima del 04/11)", []
    testo = "; ".join(sorted(f or "non registrato" for f in trovati))
    avviso = f"scenario {nome}: netem non solo sull'app (filtro: {testo})"
    return testo, [avviso] if trovati & {FILTRO_TUTTO, FILTRO_ALTRO, FILTRO_NESSUNO} else []


def descrivi_netem(netem: Optional[Netem], letto: bool = True) -> str:
    """"10 ms", "50 ± 5 ms, perdita 1 %", "perdita 1 %, nessun ritardo", "nessuno" o "sconosciuto".

    Con le raffiche: "25 ms, perdita a raffica in media 2,35 % (Gilbert-Elliott: p 1 %, ...)"; con la banda
    limitata, in fondo ", banda 20 Mbit/s".
    """
    if not letto:
        return SCONOSCIUTO
    if netem is None:
        return NESSUNO
    if not netem.ritardo_ms and not netem.perdita_pct and netem.banda_mbit:
        testo = "nessun ritardo"
    elif netem.ritardo_ms or not netem.perdita_pct:
        testo = f"{_n(netem.ritardo_ms or 0)}" + (f" ± {_n(netem.jitter_ms)}" if netem.jitter_ms else "") + " ms"
        if netem.perdita_pct:
            testo += f", {_testo_perdita(netem)}"
    else:
        testo = f"{_testo_perdita(netem)}, nessun ritardo"
    if netem.banda_mbit:
        testo += f", banda {_n(netem.banda_mbit)} Mbit/s"
    return testo if netem.nostro else f"{testo} (netem non PLP: {netem.testo})"


def perdita_media_raffica(p: float, r: float, perdita_cattivo: float, perdita_buono: float) -> float:
    """La perdita media (%) di "loss gemodel p r 1-h 1-k" di netem (tutti in %).

    A ogni pacchetto si passa dallo stato buono al cattivo con probabilità p e dal cattivo al buono con r; nel
    cattivo si perde con probabilità 1-h (perdita_cattivo), nel buono con 1-k (perdita_buono). A lungo andare si
    sta nel cattivo per una quota p / (p + r). Se p e r sono 0 la catena resta nel buono, da dove parte.
    """
    cattivo = p / (p + r) if p + r > 0 else 0.0
    return cattivo * perdita_cattivo + (1 - cattivo) * perdita_buono


def fattore_varianza_raffica(p: float, r: float, perdita_cattivo: float, perdita_buono: float) -> float:
    """Quante volte la varianza dei pacchetti persi supera quella di perdite indipendenti con la stessa media.

    Con le raffiche le perdite vicine si somigliano. Su n pacchetti la varianza vale circa
    n · [m(1 − m) + 2 · (l_c − l_b)² · π_c · π_b · λ / (1 − λ)], con m la perdita media, π_c e π_b le quote di
    tempo nei due stati, l_c e l_b le perdite nei due stati, λ = 1 − p − r la "memoria" della catena. Mai sotto 1.
    """
    pc, pr = p / 100, r / 100
    lc, lb = perdita_cattivo / 100, perdita_buono / 100
    if not 0 < pc + pr < 1:                 # catena ferma, o senza memoria (λ ≤ 0): come perdite indipendenti
        return 1.0
    cattivo = pc / (pc + pr)
    media = cattivo * lc + (1 - cattivo) * lb
    if not 0 < media < 1:
        return 1.0
    memoria = 1 - pc - pr
    in_piu = 2 * (lc - lb) ** 2 * cattivo * (1 - cattivo) * memoria / (1 - memoria)
    return max(1.0, 1 + in_piu / (media * (1 - media)))


def descrivi_prova(netem: NetemProva, scheda: str) -> str:
    """Il netem di una prova su una scheda, oppure "cambiato durante la prova"."""
    return CAMBIATO if netem.cambiato else descrivi_netem(netem.schede.get(scheda), netem.letto)


def netem_scenario(nome: str, prove: Sequence[Tuple[str, bool, NetemProva]]) -> Tuple[NetemScenario, List[str]]:
    """Il netem di uno scenario dalle sue prove (nome, usata, netem) e gli avvisi.

    Il netem nominale è quello delle prove usate (o di tutte, se nessuna è usata). Se le prove
    usate non hanno lo stesso netem, o una l'ha visto cambiare, i ritardi non sono noti e il
    controllo dello scenario salta.
    """
    lette = [(prova, usata, netem) for prova, usata, netem in prove if netem.letto]
    avvisi = _avvisi_prove(nome, lette)
    scelte = [riga for riga in lette if riga[1]] or lette
    if not scelte:
        return NetemScenario({s: SCONOSCIUTO for s in SCHEDE}, None, None), avvisi
    netem = scelte[0][2]
    descrizione = dict(zip(SCHEDE, _firma(netem)))
    noto = len({_firma(riga[2]) for riga in scelte}) == 1 and not netem.cambiato
    ritardi = {s: (netem.schede[s].ritardo_ms or 0.0) if netem.schede.get(s) else 0.0 for s in SCHEDE}
    perdite = {s: (netem.schede[s].perdita_pct or 0.0) if netem.schede.get(s) else 0.0 for s in SCHEDE}
    if noto and descrizione["ens1"] != descrizione["eno1"]:
        avvisi.append(f"scenario {nome}: netem diverso nei due versi (verso il server {descrizione['ens1']}, "
                      f"verso il PC {descrizione['eno1']})")
    jitter = netem.schede["ens1"].jitter_ms if netem.schede.get("ens1") else None
    fattori = {s: fattore_varianza_raffica(*netem.schede[s].raffica)
               if netem.schede.get(s) and netem.schede[s].raffica else 1.0 for s in SCHEDE}
    banda = netem.schede["ens1"].banda_mbit if netem.schede.get("ens1") else None
    return NetemScenario(descrizione, ritardi if noto else None, jitter, perdite if noto else None,
                         fattori if noto else None, banda if noto else None), avvisi


def esito(crescita_ms: float, attesa_ms: float, tolleranza_ms: Optional[float] = None) -> str:
    """"OK" se la crescita misurata è vicina a quella attesa, altrimenti "da controllare"."""
    if tolleranza_ms is None:
        tolleranza_ms = max(TOLLERANZA_MS, TOLLERANZA_QUOTA * attesa_ms)
    return "OK" if abs(crescita_ms - attesa_ms) <= tolleranza_ms else "da controllare"


def tolleranza(verifica: Verifica, ritardi_ms: Dict[str, float], jitter_ms: Optional[float]) -> float:
    """La tolleranza di un controllo, in ms.

    - "zero": max(1 ms, 10 % del ritardo aggiunto in tutto);
    - "ritardo": max(1 ms, 10 % dell'attesa) e, se tocca il FRAME, anche 2,5 × il jitter di ens1: con
      "rate 10gbit" netem non riordina, e l'ultimo pezzo TCP di un FRAME porta circa il massimo di più
      ritardi a caso (con jitter 5 ms la mediana sale di 5-9 ms per 4-20 pezzi).
    """
    if verifica.tipo == "zero":
        return max(TOLLERANZA_MS, TOLLERANZA_QUOTA * sum(ritardi_ms.values()))
    attesa = sum(ritardi_ms.get(s, 0.0) for s in verifica.schede)
    allargata = TOLLERANZA_JITTER * (jitter_ms or 0.0) if verifica.frame else 0.0
    return max(TOLLERANZA_MS, TOLLERANZA_QUOTA * attesa, allargata)


def nomi_riferimento(per: Optional[str]) -> List[str]:
    """I nomi preferiti per il riferimento di `per`: "<configurazione>_normale", poi "normale"."""
    return ([f"{per.split('_')[0]}_normale"] if per and "_" in per else []) + ["normale"]


def scegli_riferimento(scenari: Sequence[ScenarioControllo], colonna: str = "frame.totale_us",
                       per: Optional[str] = None) -> Optional[ScenarioControllo]:
    """Lo scenario senza netem che ha dei dati in quella colonna.

    Preferito, nell'ordine: "<configurazione>_normale" se lo scenario `per` si chiama "<configurazione>_..."
    (dal 05/11: vid-onnx_ritardo50j5 → vid-onnx_normale, lo stesso server), poi "normale", poi il primo.
    Il riferimento si sceglie colonna per colonna: t2 → t3 e t7 → t9 vogliono solo le catture del
    gateway, quindi si controllano anche in una giornata senza le cartelle del PC.
    """
    candidati = [s for s in scenari if _senza_netem(s) and s.mediane_ms.get(colonna) is not None]
    for nome in nomi_riferimento(per):
        trovati = [s for s in candidati if s.nome == nome]
        if trovati:
            return trovati[0]
    return candidati[0] if candidati else None


def controlli_netem(scenari: Sequence[ScenarioControllo]) -> Tuple[Optional[str], List[Dict[str, Any]]]:
    """(nome del riferimento principale, righe del controllo) per ogni scenario con netem noto.

    Con un ritardo si controllano tutti i tempi; con un netem di sola perdita (dal 04/11) tutti tranne t1 → t11,
    con attesa 0: se crescono, TCP non regge la perdita. Senza riferimento per una colonna si dà solo
    il valore assoluto, con esito "senza riferimento". Il riferimento si sceglie scenario per scenario (vedi
    scegli_riferimento); quello "principale" è quello del primo scenario con netem (o "normale").
    """
    righe = []
    principale: Optional[ScenarioControllo] = None
    for scenario in scenari:
        if scenario.ritardi_ms is None or _senza_netem(scenario):
            continue
        con_ritardo = any(scenario.ritardi_ms.values())
        riferimenti = {v.colonna: scegli_riferimento(scenari, v.colonna, scenario.nome) for v in VERIFICHE}
        if principale is None:
            principale = riferimenti[RETE_GATEWAY] or riferimenti["frame.gateway_andata_us"]
        righe += [_riga_controllo(scenario, v, riferimenti[v.colonna]) for v in VERIFICHE
                  if con_ritardo or v.anche_senza_ritardo]
    if principale is None:
        principale = scegli_riferimento(scenari, RETE_GATEWAY) or scegli_riferimento(scenari, "frame.gateway_andata_us")
    return (principale.nome if principale is not None else None), righe


def mediana_ms(valori_us: Sequence[float]) -> Optional[float]:
    """La mediana in ms (None senza valori)."""
    return round(statistics.median(valori_us) / 1000, 3) if valori_us else None


def _senza_netem(scenario: ScenarioControllo) -> bool:
    """Lo scenario non ha netem (né ritardo né perdita): può fare da riferimento."""
    if scenario.ritardi_ms is None:
        return False
    return scenario.senza_netem if scenario.senza_netem is not None else not any(scenario.ritardi_ms.values())


def _riga_controllo(scenario: ScenarioControllo, verifica: Verifica,
                    riferimento: Optional[ScenarioControllo]) -> Dict[str, Any]:
    ritardi = scenario.ritardi_ms or {}
    attesa = 0.0 if verifica.tipo == "zero" else sum(ritardi.get(s, 0.0) for s in verifica.schede)
    margine = round(tolleranza(verifica, ritardi, scenario.jitter_ms), 3)
    non_applicabile = verifica.colonna in scenario.note     # per esempio i PING che viaggiavano con le immagini
    if non_applicabile:
        riferimento = None
    misurato = None if non_applicabile else scenario.mediane_ms.get(verifica.colonna)
    base = riferimento.mediane_ms.get(verifica.colonna) if riferimento is not None else None
    crescita = round(misurato - base, 3) if misurato is not None and base is not None else None
    if non_applicabile:
        giudizio = NON_APPLICABILE
    elif verifica.tipo == "informazione":
        giudizio = "solo informazione"
    elif crescita is not None:
        giudizio = esito(crescita, attesa, margine)
    else:
        giudizio = "senza riferimento" if misurato is not None else "nessun dato"
    return {"scenario": scenario.nome, "chiave": verifica.chiave, "misura": verifica.etichetta, "tipo": verifica.tipo,
            "atteso_ms": attesa, "tolleranza_ms": None if verifica.tipo == "informazione" else margine,
            "misurato_ms": misurato, "riferimento": riferimento.nome if riferimento is not None else None,
            "riferimento_ms": base, "crescita_ms": crescita, "esito": giudizio,
            "nota": scenario.note.get(verifica.colonna) if non_applicabile else None}


def _avvisi_prove(nome: str, lette: Sequence[Tuple[str, bool, NetemProva]]) -> List[str]:
    """Netem diverso tra le prove, cambiato durante una prova, contatori a zero o scesi."""
    avvisi = []
    if len({_firma(netem) for _, _, netem in lette}) > 1:
        elenco = "; ".join(f"{prova} = {' / '.join(_firma(netem))}" for prova, _, netem in lette)
        avvisi.append(f"scenario {nome}: netem diverso da una prova all'altra (ens1 / eno1): {elenco}")
    for prova, _, netem in lette:
        if netem.cambiato:
            avvisi.append(f"{prova}: netem {CAMBIATO}: i suoi ritardi non si conoscono")
        for scheda, quanti in netem.pacchetti.items():
            if quanti == 0 and netem.schede.get(scheda):
                avvisi.append(f"{prova}: il netem su {scheda} non ha trattenuto nessun pacchetto durante la prova "
                              "(il filtro non prende gli indirizzi 10.66?)")
            elif quanti is not None and quanti < 0:
                avvisi.append(f"{prova}: il contatore del netem su {scheda} è sceso durante la prova "
                              "(02G rilanciato mentre la prova girava?)")
    return avvisi


def _netem(handle: str, genitore: Optional[str], resto: str) -> Netem:
    ritardo, perdita = _RITARDO.search(resto), _PERDITA.search(resto)
    trovata_raffica, trovata_banda = _RAFFICA.search(resto), _BANDA.search(resto)
    valore = _ms(ritardo.group(1), ritardo.group(2)) if ritardo else None
    jitter = _ms(ritardo.group(3), ritardo.group(4)) if ritardo and ritardo.group(3) else None
    raffica: Optional[Tuple[float, float, float, float]] = None
    if trovata_raffica:
        p, r, cattivo, buono = (float(x) for x in trovata_raffica.groups())
        raffica = (p, r, cattivo, buono)
    if raffica:
        percentuale: Optional[float] = float(f"{perdita_media_raffica(*raffica):.6g}")   # 6 cifre significative
    else:
        percentuale = float(perdita.group(1)) if perdita else None
    banda = round(float(trovata_banda.group(1)) * _FATTORE_MBIT[trovata_banda.group(2)], 6) if trovata_banda else None
    return Netem(valore, jitter, percentuale, handle == "30" and genitore == "1:3",
                 re.sub(r" seed \d+", "", resto).strip(),
                 banda if banda is not None and banda < BANDA_FIFO_MBIT else None, raffica)


def _testo_perdita(netem: Netem) -> str:
    """"perdita 1 %" o, con le raffiche, "perdita a raffica in media 2,35 % (Gilbert-Elliott: p 1 %, ...)"."""
    if not netem.raffica:
        return f"perdita {_n(netem.perdita_pct or 0)} %"
    p, r, cattivo, buono = netem.raffica
    media = float(f"{netem.perdita_pct or 0:.3g}")         # 3 cifre significative: 2,35 %, 0,0123 %
    return (f"perdita a raffica in media {_n(media)} % (Gilbert-Elliott: p {_n(p)} %, "
            f"r {_n(r)} %, 1-h {_n(cattivo)} %, 1-k {_n(buono)} %)")


def _ms(numero: str, unita: str) -> float:
    return round(float(numero) * _FATTORE_MS[unita], 6)


def _durante(prima: Optional[List[Any]], dopo: Optional[List[Any]]) -> Optional[int]:
    """Pacchetti trattenuti durante la prova: contatore dopo − contatore prima (se è la stessa coda)."""
    if dopo is None or dopo[1] is None:
        return None
    if prima is not None and prima[1] is not None and prima[0] == dopo[0]:
        return dopo[1] - prima[1]
    return dopo[1]


def _firma(netem: NetemProva) -> Tuple[str, ...]:
    return tuple(descrivi_prova(netem, s) for s in SCHEDE)


def _n(valore: float) -> str:
    return f"{valore:g}".replace(".", ",")
