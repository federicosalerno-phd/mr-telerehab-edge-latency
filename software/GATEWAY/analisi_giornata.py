"""
ANALISI_GIORNATA.PY - Tutte le prove di una giornata in una volta
=================================================================
Trova le prove (vedi prove_giornata.py), fa per ognuna l'analisi di
analisi_gateway.py, poi mette insieme i risultati per scenario.

Una prova entra nel riepilogo del suo scenario solo se vale:
- c'è la cartella del PC paziente, è proprio la sua, e il PC ha finito per durata;
- tcpdump ha scritto i suoi conteggi e non ha perso pacchetti;
- le regole di rete (tc/netem) non sono cambiate durante la prova;
- la cattura contiene quasi tutti i FRAME mandati dal PC;
- l'analisi non ha dato avvisi.
Le altre restano nell'elenco delle prove, con il motivo (con --includi-tutte
entrano comunque nel riepilogo, e il riepilogo lo dice).
Una prova con file rovinati non ferma le altre: risulta "analisi non riuscita".

Scrive in misure/giornata_<data_ora>/:
    riepilogo.md            da leggere per primo: misure e jitter per scenario, prove, "Da controllare"
    riepilogo_scenari.csv   una riga per scenario: i frame delle prove usate, tutti insieme
    riepilogo_prove.csv     una riga per prova, valida o no, con il motivo
    riepilogo.json          cartelle lette, prove escluse e perché, versioni
    <prova>_gateway_<...>/  i risultati completi di ogni prova (come analisi_gateway.py)

Esempio (sul server, dalla cartella GATEWAY):
    ..\\rete6g\\venv\\Scripts\\python.exe analisi_giornata.py --data 20261023
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import platform
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from abbina import salti, serie, statistiche
from analisi_gateway import (
    CARTELLA_BASE, FILE_FRAME, FILE_GIUDIZI, PORTA_OROLOGIO, PORTA_PREDEFINITA, ConfigAnalisi, analizza,
    nuova_cartella, trova_cattura,
)
from prove_giornata import (
    Contorno, Prova, descrivi_regole, info_contorno, leggi_contorno, leggi_ricevute, motivo_esclusione,
    trova_prove,
)

logger = logging.getLogger("giornata")

_DATA = re.compile(r"\d{8}")


@dataclass(frozen=True)
class Misura:
    """Un tempo da riassumere e dove si trova (valori in µs)."""

    chiave: str
    etichetta: str
    tabella: str                  # "frame", "giudizi" (risultati del gateway) o "visore" (ricevute del PC)
    colonna: str


MISURE = (
    Misura("totale_mano", "totale MANO (t11 − t1)", "frame", "totale_us"),
    Misura("totale_giudizio", "totale GIUDIZIO (t12 − t1)", "giudizi", "totale_us"),
    Misura("rete_lato_paziente", "rete lato paziente, andata + ritorno", "frame", "rete_lato_paziente_us"),
    Misura("gateway_andata", "gateway, andata FRAME (t3 − t2)", "frame", "gateway_andata_us"),
    Misura("rete_lato_server", "rete lato server, andata + ritorno", "frame", "rete_lato_server_us"),
    Misura("server_mano", "server, MANO (t5 − t4)", "frame", "server_us"),
    Misura("server_giudizio", "server, GIUDIZIO (t6 − t4)", "giudizi", "server_us"),
    Misura("gateway_ritorno_mano", "gateway, ritorno MANO (t9 − t7)", "frame", "gateway_ritorno_us"),
    Misura("gateway_ritorno_giudizio", "gateway, ritorno GIUDIZIO (t10 − t8)", "giudizi", "gateway_ritorno_us"),
    Misura("visore_rete", "PC ↔ visore, andata + ritorno", "visore", "rete_visore_us"),
    Misura("mano_nel_visore", "t1 → mano nel visore (stima)", "visore", "stima_arrivo_us"),
    Misura("mano_applicata", "t1 → mano applicata nel visore (stima)", "visore", "stima_mostrato_us"),
)
# Jitter (vedi abbina.jitter): |differenza| tra frame consecutivi (tra GIUDIZI consecutivi per l'ultimo),
# lungo la catena dal PC al PC
JITTER = (
    Misura("pc_gateway", "verso il server: PC → gateway (t2 − t1)", "frame", "tratto_pc_gateway_us"),
    Misura("gateway_andata", "gateway, andata FRAME (t3 − t2)", "frame", "gateway_andata_us"),
    Misura("gateway_server", "verso il server: gateway → server (t4 − t3)", "frame", "tratto_gateway_server_us"),
    Misura("server_mano", "server, MANO (t5 − t4)", "frame", "server_us"),
    Misura("server_gateway", "verso il paziente: server → gateway (t7 − t5)", "frame", "tratto_server_gateway_us"),
    Misura("gateway_ritorno_mano", "gateway, ritorno MANO (t9 − t7)", "frame", "gateway_ritorno_us"),
    Misura("gateway_pc", "verso il paziente: gateway → PC (t11 − t9)", "frame", "tratto_gateway_pc_us"),
    Misura("totale_mano", "totale MANO (t11 − t1)", "frame", "totale_us"),
    Misura("totale_giudizio", "totale GIUDIZIO (t12 − t1)", "giudizi", "totale_us"),
)
_FILE_TABELLA = {"frame": FILE_FRAME, "giudizi": FILE_GIUDIZI}
_STATISTICHE_SCENARIO = ("n", "mediana_ms", "p95_ms", "massimo_ms", "mediana_min_ms", "mediana_max_ms")
COLONNE_PROVE = (
    "prova", "scenario", "valida", "esclusione", "catture", "paziente", "risultati", "fine_pc",
    "frame_inviati", "fps_invio", "frame_abbinati", "giudizi_abbinati", "ricevute_mano", "ricevute_giudizio",
    "persi_lato_paziente", "persi_lato_server", "regole_di_rete", "file_mancanti", "avvisi",
) + tuple(f"{m.chiave}_{nome}_ms" for m in MISURE for nome in ("mediana", "p95")) + tuple(
    f"jitter_{m.chiave}_{nome}_ms" for m in JITTER for nome in ("medio", "p95"))
COLONNE_SCENARI = ("scenario", "prove_totali", "prove_valide", "prove_usate", "regole_di_rete") + tuple(
    f"{m.chiave}_{nome}" for m in MISURE for nome in _STATISTICHE_SCENARIO) + tuple(
    f"jitter_{m.chiave}_{nome}" for m in JITTER for nome in ("coppie", "medio_ms", "p95_ms"))
_IN_TERMINALE = ("totale_mano", "gateway_andata", "gateway_ritorno_mano", "server_mano", "mano_nel_visore")


@dataclass(frozen=True)
class ConfigGiornata:
    """Dove sono le prove e dove scrivere i risultati.

    Attributes:
        catture: cartella con le cartelle <prova>_gateway_<data_ora> copiate dal gateway.
        paziente: cartella con le cartelle <prova>_paziente_<data_ora> copiate dal PC paziente.
        data: solo le prove di questo giorno (AAAAMMGG); None = tutte.
        porta: porta dell'app sul server IA.
        cartella_misure: dove creare la cartella giornata_<data_ora>.
        includi_tutte: usa nel riepilogo degli scenari anche le prove che non valgono.
        porta_orologio: porta dei PING degli orologi sul server IA (None = solo la porta dell'app).
    """

    catture: Path = CARTELLA_BASE / "catture"
    paziente: Path = CARTELLA_BASE.parent / "PC PAZIENTE" / "misure"
    data: Optional[str] = None
    porta: int = PORTA_PREDEFINITA
    cartella_misure: Path = CARTELLA_BASE / "misure"
    includi_tutte: bool = False
    porta_orologio: Optional[int] = PORTA_OROLOGIO

    def __post_init__(self) -> None:
        """Controlla i valori prima di cominciare."""
        if not Path(self.catture).is_dir():
            raise ValueError(f"cartella delle catture non trovata: {self.catture}")
        if not Path(self.paziente).is_dir():
            raise ValueError(f"cartella delle misure del PC paziente non trovata: {self.paziente}")
        if self.data is not None and _DATA.fullmatch(self.data) is None:
            raise ValueError(f"data '{self.data}' non valida: serve AAAAMMGG, per esempio 20261023")
        if not 1 <= self.porta <= 65535:
            raise ValueError(f"porta non valida: {self.porta}")
        if self.porta_orologio is not None and not 1 <= self.porta_orologio <= 65535:
            raise ValueError(f"porta degli orologi non valida: {self.porta_orologio}")


@dataclass
class Risultato:
    """Una prova analizzata."""

    prova: Prova
    contorno: Contorno
    cartella: Optional[Path]                # risultati di analisi_gateway (None se l'analisi è fallita)
    riepilogo: Dict[str, Any]               # il riepilogo in run_info.json dell'analisi
    valori: Dict[str, List[float]]          # misura → valori dei singoli frame, in µs
    esclusione: str                         # "" = la prova vale
    salti: Dict[str, List[float]] = field(default_factory=dict)   # jitter → |differenze| tra frame vicini, µs


def analizza_giornata(cfg: ConfigGiornata) -> Path:
    """Analizza tutte le prove trovate e scrive i riepiloghi.

    Returns:
        La cartella giornata_<data_ora> con i risultati.

    Raises:
        ValueError: se non c'è nessuna prova da analizzare.
    """
    prove, orfane, note = trova_prove(cfg.catture, cfg.paziente, cfg.porta, cfg.data)
    if not prove:
        giorno = f" del {cfg.data}" if cfg.data else ""
        raise ValueError(f"nessuna cartella <prova>_gateway_<data_ora>{giorno} in {cfg.catture}")
    cartella = nuova_cartella(cfg.cartella_misure, "giornata")
    risultati = []
    for indice, prova in enumerate(prove, 1):
        risultato = analizza_prova(prova, cartella, cfg.porta, cfg.porta_orologio)
        logger.info("[%d/%d] %-20s %s", indice, len(prove), prova.nome,
                    "vale" if not risultato.esclusione else f"esclusa: {risultato.esclusione}")
        risultati.append(risultato)
    scenari = righe_scenari(risultati, cfg.includi_tutte)
    righe = righe_prove(risultati)
    avvisi = note + _avvisi(risultati, scenari, orfane)
    quando = datetime.now().strftime("%d/%m/%Y %H:%M")
    _scrivi_csv(cartella / "riepilogo_scenari.csv", COLONNE_SCENARI, scenari)
    _scrivi_csv(cartella / "riepilogo_prove.csv", COLONNE_PROVE, righe)
    (cartella / "riepilogo.md").write_text(testo_markdown(scenari, righe, avvisi, quando, cfg), encoding="utf-8")
    info = {
        "creato": quando, "comando": sys.argv,
        "config": {nome: str(valore) if isinstance(valore, Path) else valore
                   for nome, valore in vars(cfg).items()},
        "ambiente": {"sistema": platform.platform(), "python": platform.python_version()},
        "prove": [{"prova": r.prova.nome, "scenario": r.prova.scenario, "catture": str(r.prova.catture),
                   "paziente": str(r.prova.paziente) if r.prova.paziente else None,
                   "risultati": str(r.cartella) if r.cartella else None, "esclusione": r.esclusione,
                   "contorno": info_contorno(r.contorno), "avvisi_analisi": r.riepilogo.get("avvisi", [])}
                  for r in risultati],
        "cartelle_pc_senza_catture": [str(p) for p in orfane],
        "avvisi": avvisi,
    }
    (cartella / "riepilogo.json").write_text(json.dumps(info, indent=2, ensure_ascii=False, default=str),
                                             encoding="utf-8")
    stampa_riepilogo(scenari, avvisi, cartella)
    return cartella


def analizza_prova(prova: Prova, cartella: Path, porta: int, porta_orologio: Optional[int] = PORTA_OROLOGIO
                   ) -> Risultato:
    """Una prova: contorno, analisi del gateway (porta dell'app e degli orologi), valori per frame e giudizio finale.

    Qualunque errore resta dentro la prova (file rovinati, formati inattesi):
    la prova risulta "analisi non riuscita" e le altre vanno avanti.
    """
    contorno = Contorno()
    try:
        contorno = leggi_contorno(prova)
        risultati = analizza(ConfigAnalisi(trova_cattura(prova.catture, "paziente"),
                                           trova_cattura(prova.catture, "server"), prova.paziente, porta,
                                           prova.nome, cartella, porta_orologio))
        riepilogo = json.loads((risultati / "run_info.json").read_text(encoding="utf-8"))["riepilogo"]
        tabelle = _tabelle(risultati)
        valori = _valori(tabelle, prova.paziente)
        differenze = _salti(tabelle)
    except Exception as errore:  # una prova rovinata non deve fermare la giornata
        logger.exception("%s: analisi non riuscita", prova.nome)
        return Risultato(prova, contorno, None, {}, {}, f"analisi non riuscita: {type(errore).__name__}: {errore}")
    return Risultato(prova, contorno, risultati, riepilogo, valori, motivo_esclusione(prova, contorno, riepilogo),
                     differenze)


def righe_scenari(risultati: Sequence[Risultato], includi_tutte: bool) -> List[Dict[str, Any]]:
    """Una riga per scenario: i frame di tutte le prove usate, messi insieme."""
    gruppi: Dict[str, List[Risultato]] = {}
    for risultato in risultati:
        gruppi.setdefault(risultato.prova.scenario, []).append(risultato)
    righe = []
    for scenario, elenco in gruppi.items():
        usate = [r for r in elenco if r.cartella is not None and (includi_tutte or not r.esclusione)]
        regole = sorted({descrivi_regole(r.contorno.code_prima) for r in usate})
        riga: Dict[str, Any] = {
            "scenario": scenario, "prove_totali": len(elenco),
            "prove_valide": sum(1 for r in elenco if not r.esclusione), "prove_usate": len(usate),
            "regole_di_rete": " || ".join(regole) if usate else "—",
        }
        for misura in MISURE:
            tutti = [valore for r in usate for valore in r.valori.get(misura.chiave, [])]
            insieme = statistiche(tutti)
            mediane = [statistiche(r.valori[misura.chiave])["mediana"] for r in usate if r.valori.get(misura.chiave)]
            riga.update({
                f"{misura.chiave}_n": insieme["n"],
                f"{misura.chiave}_mediana_ms": _ms(insieme["mediana"]),
                f"{misura.chiave}_p95_ms": _ms(insieme["p95"]),
                f"{misura.chiave}_massimo_ms": _ms(insieme["massimo"]),
                f"{misura.chiave}_mediana_min_ms": _ms(min(mediane)) if mediane else "",
                f"{misura.chiave}_mediana_max_ms": _ms(max(mediane)) if mediane else "",
            })
        for misura in JITTER:
            # le differenze si calcolano dentro ogni prova (mai tra l'ultimo frame di una e il primo dell'altra)
            insieme = statistiche([valore for r in usate for valore in r.salti.get(misura.chiave, [])])
            riga.update({
                f"jitter_{misura.chiave}_coppie": insieme["n"],
                f"jitter_{misura.chiave}_medio_ms": _ms(insieme["media"]),
                f"jitter_{misura.chiave}_p95_ms": _ms(insieme["p95"]),
            })
        righe.append(riga)
    return righe


def righe_prove(risultati: Sequence[Risultato]) -> List[Dict[str, Any]]:
    """Una riga per prova, valida o no."""
    righe = []
    for r in risultati:
        messaggi = r.riepilogo.get("messaggi", {})
        riga: Dict[str, Any] = {
            "prova": r.prova.nome, "scenario": r.prova.scenario, "valida": int(not r.esclusione),
            "esclusione": r.esclusione, "catture": r.prova.catture.name,
            "paziente": r.prova.paziente.name if r.prova.paziente else "",
            "risultati": r.cartella.name if r.cartella else "", "fine_pc": r.contorno.motivo_fine or "",
            "frame_inviati": _o(r.contorno.frame_inviati), "fps_invio": _o(r.contorno.fps_invio),
            "frame_abbinati": messaggi.get("frame", {}).get("abbinati", ""),
            "giudizi_abbinati": messaggi.get("giudizio", {}).get("abbinati", ""),
            "ricevute_mano": _o(r.contorno.ricevute_mano), "ricevute_giudizio": _o(r.contorno.ricevute_giudizio),
            "persi_lato_paziente": _o(r.contorno.persi_kernel.get("lato_paziente")),
            "persi_lato_server": _o(r.contorno.persi_kernel.get("lato_server")),
            "regole_di_rete": descrivi_regole(r.contorno.code_prima), "file_mancanti": "; ".join(r.contorno.mancanti),
            "avvisi": "; ".join(r.riepilogo.get("avvisi", [])),
        }
        for misura in MISURE:
            stat = statistiche(r.valori.get(misura.chiave, []))
            riga[f"{misura.chiave}_mediana_ms"] = _ms(stat["mediana"])
            riga[f"{misura.chiave}_p95_ms"] = _ms(stat["p95"])
        for misura in JITTER:
            stat = statistiche(r.salti.get(misura.chiave, []))
            riga[f"jitter_{misura.chiave}_medio_ms"] = _ms(stat["media"])
            riga[f"jitter_{misura.chiave}_p95_ms"] = _ms(stat["p95"])
        righe.append(riga)
    return righe


def testo_markdown(scenari: Sequence[Dict[str, Any]], prove: Sequence[Dict[str, Any]], avvisi: Sequence[str],
                   quando: str, cfg: ConfigGiornata) -> str:
    """Le tabelle da leggere: misure per scenario (mediana / p95), elenco delle prove, cose da controllare."""
    nomi = [s["scenario"] for s in scenari]
    quali = ("**tutte le prove, anche quelle che non valgono** (--includi-tutte)" if cfg.includi_tutte
             else "solo le prove valide")
    righe = [f"# Riepilogo delle prove ({quando})", "",
             f"Prove {'del ' + cfg.data if cfg.data else 'di tutte le date'}. Nel riepilogo degli scenari entrano "
             f"{quali}, con i frame di tutte le prove insieme. Mediana / 95° percentile, in ms.", "",
             "## Scenari", "",
             "| Misura | " + " | ".join(_md(n) for n in nomi) + " |", "|---|" + "---|" * len(nomi),
             "| prove usate (valide su totali) | "
             + " | ".join(f"{s['prove_usate']} ({s['prove_valide']} su {s['prove_totali']})" for s in scenari) + " |",
             "| regole di rete (tc) | " + " | ".join(_md(s["regole_di_rete"] or "nessuna") for s in scenari) + " |",
             "| frame usati (MANO / GIUDIZIO / ricevute) | "
             + " | ".join(f"{s['totale_mano_n']} / {s['totale_giudizio_n']} / {s['visore_rete_n']}" for s in scenari)
             + " |"]
    for misura in MISURE:
        celle = [_cella(s[f"{misura.chiave}_mediana_ms"], s[f"{misura.chiave}_p95_ms"]) for s in scenari]
        righe.append(f"| {misura.etichetta} | " + " | ".join(celle) + " |")
    righe += ["", "## Jitter", "",
              "Quanto cambia ogni tempo da un frame al successivo: |differenza| tra due frame consecutivi (per il "
              "GIUDIZIO tra due GIUDIZI consecutivi), media / 95° percentile, in ms. Nei tratti in un solo verso lo "
              "scarto costante tra gli orologi si cancella, quindi valgono anche senza sincronizzazione; una "
              "correzione dell'orologio durante la prova (NTP, chrony) però ci entra, e un salto alza la media "
              "più del p95. I jitter dei tratti non si sommano: il totale va letto a parte.", "",
              "| Jitter | " + " | ".join(_md(n) for n in nomi) + " |", "|---|" + "---|" * len(nomi)]
    for misura in JITTER:
        celle = [_cella(s[f"jitter_{misura.chiave}_medio_ms"], s[f"jitter_{misura.chiave}_p95_ms"]) for s in scenari]
        righe.append(f"| {misura.etichetta} | " + " | ".join(celle) + " |")
    righe += ["", "## Prove", "",
              "| Prova | Scenario | Vale | Frame inviati | Persi (paziente / server) | Totale MANO, mediana (ms) | Motivo |",
              "|---|---|---|---|---|---|---|"]
    for p in prove:
        persi = " / ".join(str(p[f"persi_lato_{lato}"]) if p[f"persi_lato_{lato}"] != "" else "?"
                           for lato in ("paziente", "server"))
        righe.append(f"| {_md(p['prova'])} | {_md(p['scenario'])} | {'sì' if p['valida'] else 'no'} | "
                     f"{p['frame_inviati']} | {persi} | {_numero(p['totale_mano_mediana_ms'])} | "
                     f"{_md(p['esclusione']) or '—'} |")
    if avvisi:
        righe += ["", "## Da controllare", ""] + [f"- {avviso}" for avviso in avvisi]
    return "\n".join(righe) + "\n"


def stampa_riepilogo(scenari: Sequence[Dict[str, Any]], avvisi: Sequence[str], cartella: Path) -> None:
    """Scrive nel terminale le misure principali di ogni scenario (mediana / p95, in ms)."""
    # Il terminale di Windows non sa sempre scrivere "−", "→" e "—": lì si usano "-", "->" e "n/d"
    etichette = {m.chiave: m.etichetta.replace("−", "-").replace("→", "->") for m in MISURE}
    for scenario in scenari:
        logger.info("Scenario %s: %d prove usate (%d valide su %d); regole di rete: %s", scenario["scenario"],
                    scenario["prove_usate"], scenario["prove_valide"], scenario["prove_totali"],
                    (scenario["regole_di_rete"] or "nessuna").replace("—", "n/d"))
        for chiave in _IN_TERMINALE:
            cella = _cella(scenario[f"{chiave}_mediana_ms"], scenario[f"{chiave}_p95_ms"]).replace("—", "n/d")
            logger.info("    %-40s %s ms", etichette[chiave], cella)
        cella = _cella(scenario["jitter_totale_mano_medio_ms"], scenario["jitter_totale_mano_p95_ms"]).replace("—", "n/d")
        logger.info("    %-40s %s ms (medio / p95)", "jitter totale MANO", cella)
    for avviso in avvisi:
        logger.warning("DA CONTROLLARE - %s", avviso)
    logger.info("Riepilogo in %s (riepilogo.md da leggere, i CSV per i grafici)", cartella)


def _avvisi(risultati: Sequence[Risultato], scenari: Sequence[Dict[str, Any]], orfane: Sequence[Path]) -> List[str]:
    avvisi = [f"{r.prova.nome}: esclusa ({r.esclusione})" for r in risultati if r.esclusione]
    avvisi += [f"{r.prova.nome}: mancano {', '.join(r.contorno.mancanti)} (finto gateway, o file non copiati?)"
               for r in risultati if r.contorno.mancanti]
    avvisi += [f"scenario {s['scenario']}: regole di rete diverse da una prova all'altra ({s['regole_di_rete']})"
               for s in scenari if " || " in s["regole_di_rete"]]
    avvisi += [f"cartella del PC senza catture del gateway: {p.name}" for p in orfane]
    return avvisi


def _tabelle(risultati: Path) -> Dict[str, List[Dict[str, str]]]:
    """Le tabelle dei frame e dei giudizi scritte da analisi_gateway (righe in ordine di t1)."""
    tabelle = {}
    for nome, nome_file in _FILE_TABELLA.items():
        with (risultati / nome_file).open(encoding="utf-8", newline="") as file:
            tabelle[nome] = list(csv.DictReader(file))
    return tabelle


def _salti(tabelle: Dict[str, List[Dict[str, str]]]) -> Dict[str, List[float]]:
    """Jitter → |differenze| tra frame consecutivi (GIUDIZI consecutivi) in µs, dentro una prova."""
    return {m.chiave: salti(serie(tabelle[m.tabella], m.colonna, solo_consecutivi=m.tabella == "frame"))
            for m in JITTER}


def _valori(tabelle: Dict[str, List[Dict[str, str]]], paziente: Optional[Path]) -> Dict[str, List[float]]:
    """Misura → valori dei singoli frame (µs), dai CSV dell'analisi e dalle ricevute del PC."""
    ricevute = leggi_ricevute(paziente)
    valori = {}
    for misura in MISURE:
        if misura.tabella == "visore":
            valori[misura.chiave] = ricevute.get(misura.colonna, [])
        else:
            valori[misura.chiave] = [float(riga[misura.colonna]) for riga in tabelle[misura.tabella]
                                     if riga[misura.colonna] != ""]
    return valori


def _scrivi_csv(percorso: Path, colonne: Sequence[str], righe: Sequence[Dict[str, Any]]) -> None:
    with percorso.open("w", newline="", encoding="utf-8") as file:
        scrittore = csv.DictWriter(file, fieldnames=list(colonne))
        scrittore.writeheader()
        scrittore.writerows(righe)


def _ms(valore_us: Optional[float]) -> Any:
    return "" if valore_us is None else round(valore_us / 1000, 3)


def _o(valore: Any) -> Any:
    return "" if valore is None else valore


def _numero(valore: Any) -> str:
    """Un tempo in ms con la virgola: 3 decimali sotto 1 ms, altrimenti 2."""
    if valore == "" or valore is None:
        return "—"
    return (f"{valore:.3f}" if abs(valore) < 1 else f"{valore:.2f}").replace(".", ",")


def _cella(mediana: Any, p95: Any) -> str:
    return "—" if mediana == "" else f"{_numero(mediana)} / {_numero(p95)}"


def _md(testo: Any) -> str:
    """Testo sicuro dentro una tabella Markdown (la barra verticale chiuderebbe la cella)."""
    return str(testo).replace("|", "\\|")


def da_riga_di_comando(argv: Optional[Sequence[str]] = None) -> ConfigGiornata:
    """Legge i parametri dalla riga di comando."""
    base = ConfigGiornata.__dataclass_fields__
    parser = argparse.ArgumentParser(description="Analisi di tutte le prove di una giornata, con il riepilogo per scenario")
    parser.add_argument("--catture", type=Path, default=base["catture"].default,
                        help="cartella con le catture copiate dal gateway (default: %(default)s)")
    parser.add_argument("--paziente", type=Path, default=base["paziente"].default,
                        help="cartella con le misure copiate dal PC paziente (default: %(default)s)")
    parser.add_argument("--data", help="solo le prove di questo giorno, AAAAMMGG (default: tutte)")
    parser.add_argument("--porta", type=int, default=PORTA_PREDEFINITA,
                        help="porta dell'app sul server (default: %(default)s)")
    parser.add_argument("--porta-orologio", type=int, default=PORTA_OROLOGIO,
                        help="porta dei PING degli orologi sul server; 0 = solo --porta (default: %(default)s)")
    parser.add_argument("--cartella-misure", type=Path, default=base["cartella_misure"].default)
    parser.add_argument("--includi-tutte", action="store_true",
                        help="usa nel riepilogo degli scenari anche le prove escluse")
    args = parser.parse_args(argv)
    try:
        return ConfigGiornata(args.catture, args.paziente, args.data, args.porta, args.cartella_misure,
                              args.includi_tutte, args.porta_orologio or None)
    except ValueError as errore:
        parser.error(str(errore))
        raise  # parser.error esce dal programma: qui non si arriva mai


def main() -> None:
    """Punto di ingresso da riga di comando."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    logging.getLogger("gateway").setLevel(logging.WARNING)   # di ogni prova si vedono solo gli avvisi
    cfg = da_riga_di_comando()
    try:
        analizza_giornata(cfg)
    except (ValueError, OSError) as errore:
        logger.error("Analisi della giornata non riuscita: %s", errore)
        sys.exit(1)


if __name__ == "__main__":
    main()
