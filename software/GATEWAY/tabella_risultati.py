"""
TABELLA_RISULTATI.PY - La tabella dei risultati: un tempo della catena per riga
===============================================================================
Riempie, per ogni scenario, la tabella da dare al prof:

    pacchetto | tratta | numero di campioni | media | mediana | deviazione standard | p95 | note

con i tempi in ms, nell'ordine della catena dello schema (da t1 a t12).

Da dove prende i valori:
- con il gateway (--giornata, dopo analisi_giornata.py): riepilogo.json dice quali prove
  valgono; di ognuna legge gateway_frame.csv e gateway_giudizi.csv, e le ricevute del visore
  dalla cartella del PC paziente;
- senza gateway (--senza-gateway): solo le cartelle del PC paziente (paziente_messaggi.csv e
  paziente_ricevute.csv). I passaggi dal gateway (t2, t3, t7-t10) allora non ci sono.
I valori delle prove valide di uno scenario si mettono insieme, come in analisi_giornata.py.
Una prova con file rovinati finisce tra le escluse, senza fermare le altre.

Esatti e stime (colonna "note"):
- esatto: inizio e fine li segna lo stesso orologio (gateway t3 - t2, server t5 - t4,
  totale t11 - t1, i giri di andata e ritorno);
- stima: un tratto in un solo verso tra due macchine (t2 - t1, t4 - t3, ...). Gli orologi non
  sono sincronizzati, quindi si prende metà del giro di quel tratto: andata e ritorno supposti
  uguali.

Esempi (sul server, dalla cartella GATEWAY):
    ..\\rete6g\\venv\\Scripts\\python.exe tabella_risultati.py --giornata misure\\giornata_20261023_170000
    ..\\rete6g\\venv\\Scripts\\python.exe tabella_risultati.py --senza-gateway --data 20261023
    ..\\rete6g\\venv\\Scripts\\python.exe tabella_risultati.py --modello --uscita ..\\plan
Scrive tabella_risultati.csv (punto decimale, per i programmi) e tabella_risultati.md (virgola,
da leggere): nella cartella della giornata, in misure\\tabella_senza_gateway_<data_ora>\\ oppure,
con --modello, il modello vuoto in --uscita.
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import statistics
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path, PureWindowsPath
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

from abbina import FILE_MESSAGGI_PAZIENTE, statistiche
from analisi_gateway import CARTELLA_BASE, FILE_FRAME, FILE_GIUDIZI, nuova_cartella
from prove_giornata import FILE_RUN_INFO, MOTIVO_COMPLETA, NOME_CARTELLA_PAZIENTE, leggi_ricevute, scenario_di

logger = logging.getLogger("tabella")

FILE_CSV = "tabella_risultati.csv"
FILE_MD = "tabella_risultati.md"
FILE_MODELLO_CSV = "modello_tabella_risultati.csv"
FILE_MODELLO_MD = "modello_tabella_risultati.md"
COLONNE = ("scenario", "pacchetto", "tratta", "numero_campioni", "media_ms", "mediana_ms", "dev_std_ms", "p95_ms",
           "note")
_TITOLI_MD = ("Pacchetto", "Tratta", "Numero di campioni", "Media (ms)", "Mediana (ms)", "Deviazione standard (ms)",
              "p95 (ms)", "Note")
_NON_MISURATO = "non misurato; "
_ESATTO_GATEWAY = "esatto: orologio del gateway (tcpdump)"
_ESATTO_SERVER = "esatto: orologio del server"
_ESATTO_PC = "esatto: orologio del PC paziente"
_GIRO = "esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio"
_STIMA_PAZIENTE = "stima: metà del giro PC ↔ gateway (andata = ritorno)"
_STIMA_SERVER = "stima: metà del giro gateway ↔ server (andata = ritorno)"
_STIMA_PC_SERVER = "stima: metà del giro PC ↔ server (andata = ritorno)"
_ERRORI_FILE = (OSError, ValueError, csv.Error)     # ValueError comprende i file non UTF-8


@dataclass(frozen=True)
class Voce:
    """Una riga della tabella: cosa misura e dove si trova il valore (in µs) di ogni frame."""

    pacchetto: str
    tratta: str
    fonte: str          # "frame", "giudizi" (risultati del gateway), "mano", "giudizio" (PC), "visore" (ricevute)
    colonna: str
    nota: str
    fattore: float = 1.0    # 0.5 = metà del giro: stima di un tratto in un solo verso

    @property
    def chiave(self) -> str:
        return f"{self.fonte}.{self.colonna}"


VOCI_VISORE = (
    Voce("MANO → visore", "giro PC ↔ visore (ricevuta)", "visore", "rete_visore_us",
         "esatto: orologio del PC, tolto il tempo dentro il visore"),
    Voce("MANO → visore", "t1 → mano arrivata nel visore", "visore", "stima_arrivo_us",
         "stima: (inoltro − t1) + metà del giro PC ↔ visore"),
    Voce("MANO → visore", "t1 → mano applicata nel visore", "visore", "stima_mostrato_us",
         "stima: come sopra + attesa nel visore; senza il disegno sullo schermo"),
)
VOCI_GATEWAY = (
    Voce("FRAME (video)", "t1 → t2  PC → gateway (eno1)", "frame", "rete_lato_paziente_us", _STIMA_PAZIENTE, 0.5),
    Voce("FRAME (video)", "t2 → t3  dentro il gateway", "frame", "gateway_andata_us", _ESATTO_GATEWAY),
    Voce("FRAME (video)", "t3 → t4  gateway (ens1) → server", "frame", "rete_lato_server_us", _STIMA_SERVER, 0.5),
    Voce("server", "t4 → t5  posa + scena: MANO pronta", "frame", "server_us", _ESATTO_SERVER),
    Voce("server", "t4 → t6  posa + valutazione: GIUDIZIO pronto", "giudizi", "server_us", _ESATTO_SERVER),
    Voce("MANO (grafica)", "t5 → t7  server → gateway (ens1)", "frame", "rete_lato_server_us", _STIMA_SERVER, 0.5),
    Voce("MANO (grafica)", "t7 → t9  dentro il gateway", "frame", "gateway_ritorno_us", _ESATTO_GATEWAY),
    Voce("MANO (grafica)", "t9 → t11  gateway (eno1) → PC", "frame", "rete_lato_paziente_us", _STIMA_PAZIENTE, 0.5),
    Voce("GIUDIZIO (controllo)", "t6 → t8  server → gateway (ens1)", "giudizi", "rete_lato_server_us",
         _STIMA_SERVER, 0.5),
    Voce("GIUDIZIO (controllo)", "t8 → t10  dentro il gateway", "giudizi", "gateway_ritorno_us", _ESATTO_GATEWAY),
    Voce("GIUDIZIO (controllo)", "t10 → t12  gateway (eno1) → PC", "giudizi", "rete_lato_paziente_us",
         _STIMA_PAZIENTE, 0.5),
    Voce("MANO (grafica)", "t1 → t11  totale: immagine → mano", "frame", "totale_us", _ESATTO_PC),
    Voce("GIUDIZIO (controllo)", "t1 → t12  totale: immagine → giudizio", "giudizi", "totale_us", _ESATTO_PC),
    Voce("FRAME + MANO", "giro PC ↔ gateway: (t11 − t1) − (t9 − t2)", "frame", "rete_lato_paziente_us", _GIRO),
    Voce("FRAME + MANO", "giro gateway ↔ server: (t7 − t3) − (t5 − t4)", "frame", "rete_lato_server_us", _GIRO),
) + VOCI_VISORE
VOCI_PC = (
    Voce("FRAME (video)", "t1 → t4  PC → server", "mano", "rete_us", _STIMA_PC_SERVER, 0.5),
    Voce("server", "t4 → t5  posa + scena: MANO pronta", "mano", "server_us", _ESATTO_SERVER),
    Voce("server", "t4 → t6  posa + valutazione: GIUDIZIO pronto", "giudizio", "server_us", _ESATTO_SERVER),
    Voce("MANO (grafica)", "t5 → t11  server → PC", "mano", "rete_us", _STIMA_PC_SERVER, 0.5),
    Voce("GIUDIZIO (controllo)", "t6 → t12  server → PC", "giudizio", "rete_us", _STIMA_PC_SERVER, 0.5),
    Voce("MANO (grafica)", "t1 → t11  totale: immagine → mano", "mano", "totale_us", _ESATTO_PC),
    Voce("GIUDIZIO (controllo)", "t1 → t12  totale: immagine → giudizio", "giudizio", "totale_us", _ESATTO_PC),
    Voce("FRAME + MANO", "giro PC ↔ server: (t11 − t1) − (t5 − t4)", "mano", "rete_us", _GIRO),
) + VOCI_VISORE

Valori = Dict[str, List[float]]      # "fonte.colonna" → valori in µs, frame dopo frame


@dataclass
class Scenario:
    """Le prove di uno scenario e i valori di tutti i loro frame messi insieme."""

    nome: str
    usate: List[str] = field(default_factory=list)
    escluse: List[Tuple[str, str]] = field(default_factory=list)     # (prova, motivo)
    avvisi: List[str] = field(default_factory=list)                  # da controllare, es. ricevute non trovate
    valori: Valori = field(default_factory=dict)


def leggi_giornata(giornata: Path, paziente: Optional[Path], includi_tutte: bool,
                   voci: Sequence[Voce] = VOCI_GATEWAY) -> Tuple[List[Scenario], Dict[str, Any]]:
    """Gli scenari di una giornata analizzata da analisi_giornata.py, e la configurazione salvata con essa.

    Raises:
        OSError, ValueError: se riepilogo.json manca, non si legge o non ha nessuna prova.
    """
    percorso = Path(giornata) / "riepilogo.json"
    info = json.loads(percorso.read_text(encoding="utf-8"))
    prove = info.get("prove") if isinstance(info, dict) else None
    if not prove:
        raise ValueError(f"nessuna prova in {percorso}")
    chiavi = {voce.chiave for voce in voci}
    scenari: Dict[str, Scenario] = {}
    for prova in prove:
        scenario = scenari.setdefault(prova["scenario"], Scenario(prova["scenario"]))
        nome = _nome(prova.get("risultati")) or prova["prova"]
        motivo, forzabile = _motivo_giornata(prova, Path(giornata))
        if motivo and not (includi_tutte and forzabile):
            scenario.escluse.append((nome, motivo))
            continue
        cartella_pc = _cartella_pc(prova.get("paziente"), paziente)
        try:
            valori: Valori = {}
            for fonte, nome_file in (("frame", FILE_FRAME), ("giudizi", FILE_GIUDIZI)):
                with (Path(giornata) / nome / nome_file).open(encoding="utf-8", newline="") as file:
                    _aggiungi(valori, fonte, csv.DictReader(file), chiavi)
            _aggiungi_ricevute(valori, cartella_pc, chiavi)
        except _ERRORI_FILE as errore:
            scenario.escluse.append((nome, f"file illeggibile ({errore})"))
            continue
        if cartella_pc is None:
            scenario.avvisi.append(f"{nome}: cartella del PC paziente non trovata ({prova.get('paziente') or 'nessuna'}"
                                   "), quindi mancano le sue ricevute del visore. Indicala con --paziente.")
        _unisci(scenario.valori, valori)
        scenario.usate.append(nome + (f" (non valida: {motivo})" if motivo else ""))
    return [scenari[nome] for nome in sorted(scenari)], info.get("config") or {}


def leggi_pc(paziente: Path, data: Optional[str], includi_tutte: bool,
             voci: Sequence[Voce] = VOCI_PC) -> List[Scenario]:
    """Gli scenari dalle sole cartelle <prova>_paziente_<data_ora> del PC paziente (senza gateway).

    Raises:
        ValueError: se non c'è nessuna cartella del PC (di quel giorno).
    """
    base = Path(paziente)
    cartelle = sorted(c for c in base.iterdir() if c.is_dir() and _prova_pc(c.name, data)) if base.is_dir() else []
    if not cartelle:
        giorno = f" del {data}" if data else ""
        raise ValueError(f"nessuna cartella <prova>_paziente_<data_ora>{giorno} in {paziente}")
    chiavi = {voce.chiave for voce in voci}
    scenari: Dict[str, Scenario] = {}
    for cartella in cartelle:
        nome_scenario = scenario_di(_prova_pc(cartella.name, data) or cartella.name)
        scenario = scenari.setdefault(nome_scenario, Scenario(nome_scenario))
        motivo, forzabile = _motivo_pc(cartella)
        if motivo and not (includi_tutte and forzabile):
            scenario.escluse.append((cartella.name, motivo))
            continue
        try:
            valori: Valori = {}
            with (cartella / FILE_MESSAGGI_PAZIENTE).open(encoding="utf-8", newline="") as file:
                _aggiungi(valori, "", ({f"{r.get('tipo')}.{n}": v for n, v in _tempi_pc(r).items()}
                                       for r in csv.DictReader(file)), chiavi)
            _aggiungi_ricevute(valori, cartella, chiavi)
        except _ERRORI_FILE as errore:
            scenario.escluse.append((cartella.name, f"file illeggibile ({errore})"))
            continue
        _unisci(scenario.valori, valori)
        scenario.usate.append(cartella.name + (f" (non valida: {motivo})" if motivo else ""))
    return [scenari[nome] for nome in sorted(scenari)]


def righe_tabella(scenari: Sequence[Scenario], voci: Sequence[Voce]) -> List[Dict[str, Any]]:
    """Una riga per scenario e per voce, con le statistiche in ms."""
    righe = []
    for scenario in scenari:
        for voce in voci:
            valori = scenario.valori.get(voce.chiave, [])
            nota = voce.nota if valori else _NON_MISURATO + voce.nota
            righe.append({"scenario": scenario.nome, "pacchetto": voce.pacchetto, "tratta": voce.tratta,
                          **statistiche_ms(valori, voce.fattore), "note": nota})
    return righe


def statistiche_ms(valori_us: Sequence[float], fattore: float = 1.0) -> Dict[str, Any]:
    """Numero di campioni, media, mediana, deviazione standard (campionaria, n − 1) e p95, in ms.

    I percentili sono quelli di numpy (interpolazione lineare), come nel resto dell'analisi.
    """
    valori = [v * fattore for v in valori_us]
    base = statistiche(valori)
    dev_std = statistics.stdev(valori) if len(valori) > 1 else None
    return {"numero_campioni": base["n"], "media_ms": _ms(base["media"]), "mediana_ms": _ms(base["mediana"]),
            "dev_std_ms": _ms(dev_std), "p95_ms": _ms(base["p95"])}


def scrivi(cartella: Path, righe: Sequence[Dict[str, Any]], testo: str, nomi: Tuple[str, str]) -> Path:
    """Scrive il CSV e il Markdown; restituisce il percorso del CSV."""
    cartella.mkdir(parents=True, exist_ok=True)
    percorso = cartella / nomi[0]
    with percorso.open("w", newline="", encoding="utf-8") as file:
        scrittore = csv.DictWriter(file, fieldnames=list(COLONNE))
        scrittore.writeheader()
        scrittore.writerows(righe)
    (cartella / nomi[1]).write_text(testo, encoding="utf-8")
    return percorso


def testo_markdown(titolo: str, origine: str, scenari: Sequence[Scenario], righe: Sequence[Dict[str, Any]]) -> str:
    """Una tabella per scenario, con le prove usate ed escluse, e la spiegazione di esatto / stima."""
    testo = [f"# {titolo}", "", origine, "",
             "- **esatto**: inizio e fine li segna lo stesso orologio, quindi non serve sincronizzare niente;",
             "- **stima**: tratto in un solo verso tra due macchine. Vale metà del giro di andata e ritorno di quel",
             "  tratto (si suppone andata = ritorno). Il FRAME porta un'immagine intera, il ritorno pochi byte:",
             "  l'andata vera è un po' più lunga della stima, il ritorno un po' più corto;",
             "- deviazione standard campionaria (n − 1); p95 = 95° percentile.", ""]
    for scenario in scenari:
        testo += [f"## Scenario `{_md(scenario.nome)}`", "",
                  f"Prove usate ({len(scenario.usate)}): " + (", ".join(_md(p) for p in scenario.usate) or "nessuna"),
                  ""]
        if scenario.escluse:
            testo += ["Prove escluse:"] + [f"- {_md(nome)}: {_md(motivo)}" for nome, motivo in scenario.escluse] + [""]
        if scenario.avvisi:
            testo += ["Da controllare:"] + [f"- {_md(avviso)}" for avviso in scenario.avvisi] + [""]
        testo += ["| " + " | ".join(_TITOLI_MD) + " |", "|" + "---|" * len(_TITOLI_MD)]
        for riga in (r for r in righe if r["scenario"] == scenario.nome):
            testo.append(f"| {_md(riga['pacchetto'])} | {_md(riga['tratta'])} | {riga['numero_campioni']} | "
                         + " | ".join(_numero(riga[c]) for c in ("media_ms", "mediana_ms", "dev_std_ms", "p95_ms"))
                         + f" | {_md(riga['note'])} |")
        testo.append("")
    return "\n".join(testo)


def _motivo_giornata(prova: Dict[str, Any], giornata: Path) -> Tuple[str, bool]:
    """(perché la prova non vale, "" se vale; se si può usare lo stesso con --includi-tutte)."""
    esclusione = prova.get("esclusione") or ""
    nome = _nome(prova.get("risultati"))
    mancanti = [f for f in (FILE_FRAME, FILE_GIUDIZI) if not nome or not (giornata / nome / f).is_file()]
    if mancanti:
        return "; ".join(filter(None, (esclusione, f"risultati mancanti: {', '.join(mancanti)}"))), False
    return esclusione, True


def _motivo_pc(cartella: Path) -> Tuple[str, bool]:
    """(perché la prova del PC non vale, "" se è finita per durata; se si può usare con --includi-tutte)."""
    if not (cartella / FILE_MESSAGGI_PAZIENTE).is_file():
        return f"{FILE_MESSAGGI_PAZIENTE} mancante", False
    try:
        info = json.loads((cartella / FILE_RUN_INFO).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return f"{FILE_RUN_INFO} mancante o illeggibile (prova interrotta?)", True
    riepilogo = info.get("riepilogo") if isinstance(info, dict) else None
    motivo_fine = riepilogo.get("motivo_fine") if isinstance(riepilogo, dict) else None
    if motivo_fine == MOTIVO_COMPLETA:
        return "", True
    return f"prova finita prima del tempo (motivo: {motivo_fine or 'sconosciuto'})", True


def _prova_pc(nome_cartella: str, data: Optional[str]) -> Optional[str]:
    """Il nome della prova da <prova>_paziente_<data_ora>; None se non è una cartella del PC (di quel giorno)."""
    trovato = NOME_CARTELLA_PAZIENTE.fullmatch(nome_cartella)
    if trovato is None or (data is not None and trovato.group(2) != data):
        return None
    return trovato.group(1)


def _tempi_pc(riga: Dict[str, str]) -> Dict[str, Optional[float]]:
    """Da una riga di paziente_messaggi.csv: totale, server e giro di rete in µs (None se manca un orario)."""
    def _differenza(da: str, a: str) -> Optional[float]:
        try:
            return (int(riga[a]) - int(riga[da])) / 1000
        except (KeyError, TypeError, ValueError):
            return None

    totale, server = _differenza("t1_ns", "t_arrivo_ns"), _differenza("t4_ns", "t_server_ns")
    rete = totale - server if totale is not None and server is not None else None
    return {"totale_us": totale, "server_us": server, "rete_us": rete}


def _aggiungi(valori: Valori, fonte: str, righe: Iterable[Dict[Any, Any]], chiavi: Set[str]) -> None:
    """Aggiunge i valori numerici delle colonne che servono (celle vuote o non numeriche saltate).

    fonte = "" se le colonne hanno già la forma "fonte.colonna".
    """
    for riga in righe:
        for colonna, valore in riga.items():
            chiave = f"{fonte}.{colonna}" if fonte else str(colonna)
            if chiave not in chiavi or valore is None or valore == "":
                continue
            try:
                valori.setdefault(chiave, []).append(float(valore))
            except (TypeError, ValueError):
                continue


def _aggiungi_ricevute(valori: Valori, cartella_pc: Optional[Path], chiavi: Set[str]) -> None:
    for colonna, lista in leggi_ricevute(cartella_pc).items():
        if f"visore.{colonna}" in chiavi:
            valori.setdefault(f"visore.{colonna}", []).extend(lista)


def _unisci(scenario: Valori, prova: Valori) -> None:
    for chiave, lista in prova.items():
        scenario.setdefault(chiave, []).extend(lista)


def _nome(registrato: Optional[str]) -> str:
    """L'ultimo pezzo di un percorso scritto in riepilogo.json, con "\\" o "/" (Windows o Linux)."""
    return PureWindowsPath(registrato).name if registrato else ""


def _cartella_pc(registrata: Optional[str], paziente: Optional[Path]) -> Optional[Path]:
    """La cartella del PC di una prova; se la giornata è stata spostata, la si cerca per nome in --paziente."""
    if not registrata:
        return None
    if Path(registrata).is_dir():
        return Path(registrata)
    alternativa = Path(paziente) / _nome(registrata) if paziente is not None else None
    return alternativa if alternativa is not None and alternativa.is_dir() else None


def _ms(valore_us: Optional[float]) -> Any:
    return "" if valore_us is None else round(valore_us / 1000, 3)


def _numero(valore: Any) -> str:
    """Un tempo in ms con la virgola e 3 decimali (cioè al µs); "—" se manca."""
    return "—" if valore == "" or valore is None else f"{valore:.3f}".replace(".", ",")


def _md(testo: Any) -> str:
    """Testo sicuro dentro una tabella Markdown (la barra verticale chiuderebbe la cella)."""
    return str(testo).replace("|", "\\|")


def _ascii(testo: str) -> str:
    """Il terminale di Windows non sa scrivere frecce e meno tipografico."""
    for prima, dopo in (("↔", "<->"), ("→", "->"), ("−", "-")):
        testo = testo.replace(prima, dopo)
    return testo


def da_riga_di_comando(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    """Legge i parametri dalla riga di comando."""
    parser = argparse.ArgumentParser(description="Tabella dei risultati: media, mediana, deviazione standard e p95 "
                                                 "di ogni tratto della catena, per scenario")
    modo = parser.add_mutually_exclusive_group(required=True)
    modo.add_argument("--giornata", type=Path, help="cartella misure\\giornata_<data_ora> di analisi_giornata.py")
    modo.add_argument("--senza-gateway", action="store_true", help="solo le cartelle del PC paziente")
    modo.add_argument("--modello", action="store_true", help="solo il modello vuoto della tabella")
    parser.add_argument("--paziente", type=Path, default=CARTELLA_BASE.parent / "PC PAZIENTE" / "misure",
                        help="cartella con le misure del PC paziente (default: %(default)s)")
    parser.add_argument("--data", help="senza gateway: solo le prove di questo giorno, AAAAMMGG")
    parser.add_argument("--includi-tutte", action="store_true", help="usa anche le prove che non valgono")
    parser.add_argument("--uscita", type=Path, help="dove scrivere (default: la cartella della giornata; senza "
                                                    "gateway misure\\tabella_senza_gateway_<data_ora>; modello: misure)")
    args = parser.parse_args(argv)
    if args.data is not None and (len(args.data) != 8 or not args.data.isdigit()):
        parser.error("--data va scritta AAAAMMGG, per esempio 20261023")
    return args


def main(argv: Optional[Sequence[str]] = None) -> Path:
    """Punto di ingresso da riga di comando; restituisce il CSV scritto."""
    args = da_riga_di_comando(argv)
    quando = datetime.now().strftime("%d/%m/%Y %H:%M")
    if args.modello:
        vuoti = [Scenario("<scenario> con gateway"), Scenario("<scenario> senza gateway")]
        righe = righe_tabella(vuoti[:1], VOCI_GATEWAY) + righe_tabella(vuoti[1:], VOCI_PC)
        for riga in righe:      # nel modello "non misurato" non ha senso: restano solo le spiegazioni
            riga.update(numero_campioni="", note=riga["note"][len(_NON_MISURATO):])
        testo = testo_markdown("Modello della tabella dei risultati", f"Modello vuoto ({quando}).", vuoti, righe)
        percorso = scrivi(args.uscita or CARTELLA_BASE / "misure", righe, testo, (FILE_MODELLO_CSV, FILE_MODELLO_MD))
        logger.info("Scritto %s (e %s)", percorso, FILE_MODELLO_MD)
        return percorso
    if args.giornata is not None:
        scenari, config = leggi_giornata(args.giornata, args.paziente, args.includi_tutte)
        righe, cartella = righe_tabella(scenari, VOCI_GATEWAY), args.uscita or args.giornata
        origine = f"Dalla giornata `{Path(args.giornata).name}` (con le catture del gateway), {quando}."
        if bool(config.get("includi_tutte")) != args.includi_tutte:
            origine += (" Attenzione: `riepilogo.md` della giornata è stato fatto "
                        f"{'con' if config.get('includi_tutte') else 'senza'} --includi-tutte, questa tabella "
                        f"{'con' if args.includi_tutte else 'senza'}: le prove usate possono essere diverse.")
    else:
        scenari = leggi_pc(args.paziente, args.data, args.includi_tutte)
        righe = righe_tabella(scenari, VOCI_PC)
        cartella = args.uscita or nuova_cartella(CARTELLA_BASE / "misure", "tabella_senza_gateway")
        origine = (f"Dalle sole cartelle del PC paziente{' del ' + args.data if args.data else ''} (senza le catture "
                   f"del gateway: niente t2, t3, t7-t10), {quando}.")
    if args.includi_tutte:
        origine += " **Comprese le prove che non valgono** (--includi-tutte)."
    percorso = scrivi(Path(cartella), righe, testo_markdown("Tabella dei risultati", origine, scenari, righe),
                      (FILE_CSV, FILE_MD))
    for scenario in scenari:
        totale = next((r for r in righe if r["scenario"] == scenario.nome and "totale" in r["tratta"]), None)
        logger.info("%s: %d prove usate, %d escluse%s", _ascii(scenario.nome), len(scenario.usate),
                    len(scenario.escluse), "" if totale is None or totale["mediana_ms"] == "" else
                    f"; totale MANO mediana {totale['mediana_ms']} ms, p95 {totale['p95_ms']} ms")
        for avviso in scenario.avvisi:
            logger.warning("%s", _ascii(avviso))
    logger.info("Scritto %s (e %s)", percorso, FILE_MD)
    return percorso


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    try:
        main()
    except (OSError, ValueError, KeyError, csv.Error) as errore:
        logger.error("Tabella non riuscita: %s", errore)
        sys.exit(1)
