"""
PROVE_GIORNATA.PY - Le prove di una giornata: chi va con chi, e se la prova vale
================================================================================
Ogni prova lascia due cartelle con lo stesso nome:

    sul gateway        <prova>_gateway_<data_ora>     (cattura_gateway.sh)
    sul PC paziente    <prova>_paziente_<data_ora>    (pc_paziente.py)

Abbinamento:
- se un nome compare una volta sola da tutte e due le parti, basta il nome;
- se compare più volte (una prova rifatta con lo stesso nome), decide il
  contenuto. Ogni cattura va con la cartella del PC che ha mandato i suoi
  FRAME: il t1 che il PC scrive dentro ogni FRAME si ritrova nella cattura.
Le ore nei nomi delle cartelle non servono ad abbinare: vengono da due orologi diversi.

Il nome dice anche lo scenario: <scenario>_<numero>, per esempio normale_01.

Da ogni prova si raccolgono le cose che l'analisi del gateway non vede:
- dal PC: perché è finita (motivo_fine), frame inviati, ricevute del visore;
- da tcpdump: i pacchetti persi ("packets dropped by kernel");
- dallo stato del gateway: le code di rete (tc qdisc) prima e dopo la prova.
"""

from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Pattern, Sequence, Set, Tuple

from analisi_gateway import NOME_CARTELLA_CATTURE, leggi_lato, trova_cattura
from leggi_pcap import ErroreCattura
from websocket_pl import TIPO_FRAME

NOME_CARTELLA_PAZIENTE = re.compile(r"([A-Za-z0-9_-]{1,64})_paziente_(\d{8})_(\d{6})(?:_\d+)?")
FILE_RUN_INFO = "run_info.json"
FILE_FRAME_PAZIENTE = "paziente_frame.csv"
FILE_RICEVUTE = "paziente_ricevute.csv"
FILE_STATO = "stato_gateway.txt"
FILE_TCPDUMP = {"lato_paziente": "tcpdump_lato_paziente.txt", "lato_server": "tcpdump_lato_server.txt"}
MOTIVO_COMPLETA = "durata"                         # come in pc_paziente.py
QUOTA_MINIMA = 0.9                                 # sotto il 90% di messaggi ritrovati la prova non vale
_TIPI_CHE_MODELLANO = ("netem", "tbf", "htb")      # code che cambiano la rete; le altre sono quelle di sempre
_SCENARIO = re.compile(r"(.+?)_\d+")
_PERSI = re.compile(r"(\d+) packets? dropped by kernel")
_SEZIONE = re.compile(r"### (prima|dopo)\b")
_PER_SCHEDA = re.compile(r"### tc (qdisc|filter) show dev ")   # dal 04/11: code ripetute scheda per scheda e filtri


@dataclass(frozen=True)
class Prova:
    """Una prova: il suo nome e le cartelle che ha lasciato."""

    nome: str
    catture: Path
    paziente: Optional[Path]

    @property
    def scenario(self) -> str:
        """normale_01 → "normale"; un nome senza numero in fondo è già lo scenario."""
        return scenario_di(self.nome)


def scenario_di(nome: str) -> str:
    """Lo scenario di una prova: il nome senza il numero finale (normale_01 → "normale")."""
    trovato = _SCENARIO.fullmatch(nome)
    return trovato.group(1) if trovato else nome


@dataclass
class Contorno:
    """Ciò che sta intorno all'analisi del gateway: PC paziente, tcpdump, code di rete.

    Attributes:
        persi_kernel: pacchetti persi da tcpdump per lato (None = non si sa).
        code_prima, code_dopo: le code di rete (righe "qdisc ...") prima e dopo la
            prova; None = stato del gateway non salvato.
        problemi: segni che la prova è rovinata (la prova non vale).
        mancanti: file che non ci sono, per esempio con il finto gateway (solo da controllare).
    """

    motivo_fine: Optional[str] = None
    frame_inviati: Optional[int] = None
    fps_invio: Optional[float] = None
    ricevute_mano: Optional[int] = None
    ricevute_giudizio: Optional[int] = None
    persi_kernel: Dict[str, Optional[int]] = field(default_factory=dict)
    code_prima: Optional[List[str]] = None
    code_dopo: Optional[List[str]] = None
    problemi: List[str] = field(default_factory=list)
    mancanti: List[str] = field(default_factory=list)


def trova_prove(cartella_catture: Path, cartella_paziente: Path, porta: int,
                data: Optional[str] = None) -> Tuple[List[Prova], List[Path], List[str]]:
    """Abbina le cartelle del gateway a quelle del PC paziente.

    Args:
        cartella_catture: dove stanno le cartelle <prova>_gateway_<data_ora>.
        cartella_paziente: dove stanno le cartelle <prova>_paziente_<data_ora>.
        porta: porta del server (serve per leggere le catture dei nomi ripetuti).
        data: se data (AAAAMMGG), si tengono solo le cartelle di quel giorno.

    Returns:
        Le prove in ordine di ora (paziente=None se la cartella del PC manca), le
        cartelle del PC rimaste senza catture e le note sui nomi ripetuti.
    """
    catture = _cartelle(cartella_catture, NOME_CARTELLA_CATTURE, data)
    pazienti = _cartelle(cartella_paziente, NOME_CARTELLA_PAZIENTE, data)
    prove, note = [], []
    usate: Set[Path] = set()
    for nome, elenco in catture.items():
        dal_pc = [cartella for _, cartella in pazienti.get(nome, [])]
        if len(elenco) == 1 and len(dal_pc) <= 1:
            coppie = [(elenco[0][1], dal_pc[0] if dal_pc else None)]
        else:
            coppie = abbina_per_contenuto([cartella for _, cartella in elenco], dal_pc, porta)
            note.append(f"nome {nome} ripetuto: {len(elenco)} catture e {len(dal_pc)} cartelle del PC, "
                        "abbinate dai t1 dei FRAME")
        for (data_ora, _), (cattura, paziente) in zip(elenco, coppie):
            if paziente is not None:
                usate.add(paziente)
            prove.append((data_ora, Prova(nome, cattura, paziente)))
    orfane = sorted(cartella for elenco in pazienti.values() for _, cartella in elenco if cartella not in usate)
    return [prova for _, prova in sorted(prove, key=lambda coppia: (coppia[0], coppia[1].nome))], orfane, note


def abbina_per_contenuto(catture: Sequence[Path], pazienti: Sequence[Path],
                         porta: int) -> List[Tuple[Path, Optional[Path]]]:
    """Ogni cattura (in ordine di ora) va con la cartella del PC che ha più t1 in comune con lei."""
    t1_pc = {cartella: _t1_del_pc(cartella) for cartella in pazienti}
    libere = list(pazienti)
    coppie: List[Tuple[Path, Optional[Path]]] = []
    for cattura in catture:
        t1_gateway = _t1_della_cattura(cattura, porta)
        comuni = {cartella: len(t1_gateway & t1_pc[cartella]) for cartella in libere}
        migliore = max(comuni, key=lambda cartella: comuni[cartella], default=None)
        if migliore is not None and comuni[migliore] > 0:
            libere.remove(migliore)
            coppie.append((cattura, migliore))
        else:
            coppie.append((cattura, None))
    return coppie


def leggi_contorno(prova: Prova) -> Contorno:
    """Raccoglie dal PC, da tcpdump e dallo stato del gateway ciò che serve a giudicare la prova.

    Raises:
        OSError, ValueError: se run_info.json del PC manca o è illeggibile.
    """
    contorno = Contorno()
    if prova.paziente is not None:
        info = json.loads((prova.paziente / FILE_RUN_INFO).read_text(encoding="utf-8"))
        riepilogo = info.get("riepilogo") or {}
        ricevute = riepilogo.get("ricevute") or {}
        contorno.motivo_fine = riepilogo.get("motivo_fine")
        contorno.frame_inviati = riepilogo.get("frame_inviati")
        contorno.fps_invio = riepilogo.get("fps_invio")
        contorno.ricevute_mano = ricevute.get("mano")
        contorno.ricevute_giudizio = ricevute.get("giudizio")
    for lato, nome_file in FILE_TCPDUMP.items():
        percorso = prova.catture / nome_file
        if not percorso.is_file():
            contorno.persi_kernel[lato] = None
            contorno.mancanti.append(nome_file)
            continue
        contorno.persi_kernel[lato] = _persi(percorso)
        if contorno.persi_kernel[lato] is None:
            contorno.problemi.append(f"tcpdump ({lato.replace('_', ' ')}) non ha scritto i conteggi finali: "
                                     "fermato di colpo?")
    stato = prova.catture / FILE_STATO
    if not stato.is_file():
        contorno.mancanti.append(FILE_STATO)
    else:
        contorno.code_prima, contorno.code_dopo = _code(stato)
        if contorno.code_prima is None or contorno.code_dopo is None:
            contorno.problemi.append(f"{FILE_STATO} senza la parte 'prima' o 'dopo': lo script non si è chiuso bene")
    return contorno


def motivo_esclusione(prova: Prova, contorno: Contorno, riepilogo: Dict[str, Any]) -> str:
    """Perché la prova non entra nel riepilogo del suo scenario ("" = la prova vale).

    Args:
        prova: la prova.
        contorno: ciò che si sa dal PC, da tcpdump e dallo stato del gateway.
        riepilogo: il riepilogo dell'analisi del gateway (run_info.json).
    """
    if prova.paziente is None:
        return "manca la cartella del PC paziente"
    if contorno.motivo_fine != MOTIVO_COMPLETA:
        return f"prova finita prima del tempo (motivo: {contorno.motivo_fine or 'sconosciuto'})"
    if contorno.problemi:
        return "; ".join(contorno.problemi)
    persi = [f"{n} sul {lato.replace('_', ' ')}" for lato, n in contorno.persi_kernel.items() if n]
    if persi:
        return "tcpdump ha perso pacchetti: " + ", ".join(persi)
    if None not in (contorno.code_prima, contorno.code_dopo) and contorno.code_prima != contorno.code_dopo:
        return "le regole di rete (tc/netem) sono cambiate durante la prova"
    messaggi = riepilogo.get("messaggi") or {}
    mano = (messaggi.get("mano") or {}).get("abbinati") or 0
    t11 = (riepilogo.get("arrivi_dal_pc_paziente") or {}).get("t11") or 0
    if mano and t11 < QUOTA_MINIMA * mano:
        return f"la cartella del PC non è di questa prova: t11 ritrovato per {t11} MANO su {mano}"
    frame = (messaggi.get("frame") or {}).get("abbinati") or 0
    inviati = contorno.frame_inviati or 0
    if inviati and frame < QUOTA_MINIMA * inviati:
        return (f"cattura incompleta: {frame} FRAME abbinati su {inviati} inviati dal PC "
                "(cattura partita tardi o fermata presto?)")
    avvisi = riepilogo.get("avvisi") or []
    if avvisi:
        return f"{len(avvisi)} avvisi dell'analisi: " + "; ".join(avvisi)
    return ""


def leggi_ricevute(cartella_paziente: Optional[Path]) -> Dict[str, List[float]]:
    """Dalle ricevute del visore per i messaggi MANO: colonna → valori in µs (celle vuote o rovinate saltate)."""
    valori: Dict[str, List[float]] = {}
    percorso = Path(cartella_paziente) / FILE_RICEVUTE if cartella_paziente is not None else None
    if percorso is None or not percorso.is_file():
        return valori
    with percorso.open(encoding="utf-8", newline="") as file:
        for riga in csv.DictReader(file):
            if riga.get("tipo") != "mano":
                continue
            for colonna, testo in riga.items():
                if colonna in (None, "tipo") or not isinstance(testo, str) or testo == "":
                    continue
                try:
                    valori.setdefault(colonna, []).append(float(testo))
                except ValueError:
                    continue
    return valori


def descrivi_regole(code: Optional[List[str]]) -> str:
    """Le code che cambiano la rete (netem, tbf, htb) in una riga: "" se nessuna, "?" se non si sa."""
    if code is None:
        return "?"
    regole = []
    for riga in code:
        parti = riga.split()
        if len(parti) > 2 and parti[0] == "qdisc" and parti[1] in _TIPI_CHE_MODELLANO:
            regole.append(" ".join([parti[1]] + parti[3:]))    # senza "qdisc" e senza l'identificativo
    return "; ".join(regole)


def info_contorno(contorno: Contorno) -> Dict[str, Any]:
    """Il contorno in forma salvabile in JSON."""
    return {
        "motivo_fine_pc": contorno.motivo_fine, "frame_inviati": contorno.frame_inviati,
        "fps_invio": contorno.fps_invio, "ricevute_mano": contorno.ricevute_mano,
        "ricevute_giudizio": contorno.ricevute_giudizio, "persi_kernel": contorno.persi_kernel,
        "code_prima": contorno.code_prima, "code_dopo": contorno.code_dopo,
        "problemi": contorno.problemi, "file_mancanti": contorno.mancanti,
    }


def _cartelle(base: Path, schema: Pattern[str], data: Optional[str]) -> Dict[str, List[Tuple[str, Path]]]:
    """nome della prova → [(data_ora, cartella)], dalla più vecchia."""
    risultato: Dict[str, List[Tuple[str, Path]]] = {}
    if not Path(base).is_dir():
        return risultato
    for cartella in Path(base).iterdir():
        trovato = schema.fullmatch(cartella.name) if cartella.is_dir() else None
        if trovato is None or (data is not None and trovato.group(2) != data):
            continue
        risultato.setdefault(trovato.group(1), []).append((trovato.group(2) + trovato.group(3), cartella))
    return {nome: sorted(elenco) for nome, elenco in risultato.items()}


def _t1_del_pc(cartella: Path) -> Set[int]:
    """I t1 dei FRAME mandati dal PC (vuoto se il file manca o è illeggibile)."""
    valori: Set[int] = set()
    try:
        with (cartella / FILE_FRAME_PAZIENTE).open(encoding="utf-8", newline="") as file:
            for riga in csv.DictReader(file):
                try:
                    valori.add(int(riga["t1_ns"]))
                except (KeyError, TypeError, ValueError):
                    continue
    except (OSError, csv.Error):
        return set()
    return valori


def _t1_della_cattura(cattura: Path, porta: int) -> Set[int]:
    """I t1 dei FRAME visti dalla scheda lato paziente (vuoto se la cattura è illeggibile)."""
    try:
        lato = leggi_lato(trova_cattura(cattura, "paziente"), porta)
    except (ErroreCattura, OSError, ValueError):
        return set()
    return {messaggio.orari[0] for messaggio in lato.messaggi if messaggio.tipo == TIPO_FRAME}


def _persi(percorso: Path) -> Optional[int]:
    """I pacchetti persi da tcpdump, dal suo messaggio finale (None se il conteggio non c'è)."""
    trovati = _PERSI.findall(percorso.read_text(encoding="utf-8", errors="replace"))
    return int(trovati[-1]) if trovati else None


def _code(percorso: Path) -> Tuple[Optional[List[str]], Optional[List[str]]]:
    """Le code di rete (righe "qdisc ...") prima e dopo la prova, da stato_gateway.txt.

    Si tiene l'identificativo della coda: se netem viene tolto e rimesso uguale
    durante la prova, l'identificativo cambia e il cambio si vede. Si toglie invece
    il "seed" casuale che le versioni nuove di tc scrivono a ogni lettura. Le code
    ripetute scheda per scheda (stato_gateway.txt dal 04/11) non si contano due volte.
    """
    sezioni: Dict[str, List[str]] = {}
    attuale: Optional[str] = None
    per_scheda = False
    for riga in percorso.read_text(encoding="utf-8", errors="replace").splitlines():
        trovato = _SEZIONE.match(riga)
        if riga.startswith("### "):
            per_scheda = _PER_SCHEDA.match(riga) is not None
        if trovato is not None:
            attuale = trovato.group(1)
            sezioni.setdefault(attuale, [])
        elif attuale is not None and not per_scheda and riga.startswith("qdisc "):
            pulita = re.sub(r" (refcnt|seed) \d+", "", " ".join(riga.split()))
            sezioni[attuale].append(pulita)
    return sezioni.get("prima"), sezioni.get("dopo")
