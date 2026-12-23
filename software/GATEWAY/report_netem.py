"""
REPORT_NETEM.PY - Il report finale di una giornata di misure con netem
======================================================================
Mette in fila tutto quello che si calcola dopo le misure e lo scrive in un solo report:

1. analisi_giornata.py: ogni prova (catture del gateway + cartella del PC paziente), se vale, riepilogo
   per scenario;
2. tabella_risultati.py: la tabella per il prof, da t1 a t12, per scenario;
3. controllo_orologi.py (cartella ORCHESTRATORE): di quanto erano sfasati server e PC in ogni prova usata;
4. il netem davvero attivo sul gateway, da stato_gateway.txt di ogni cattura (vedi netem_gateway.py), e
   (dal 04/11) il suo filtro: netem solo sulla porta 8765 dell'app?
5. il controllo di netem: di quanto sono cresciuti i tempi rispetto allo scenario senza netem, e di
   quanto dovevano crescere. Il giro dei PING degli orologi, (t_d − t_a) − (t_c − t_b) da paziente_ping.csv,
   non deve crescere: dal 04/11 i PING viaggiano su una connessione a parte (porta 8766), fuori da netem.
   Prima viaggiavano con le immagini: quel controllo è "non applicabile".
6. (dal 04/11) la perdita davvero applicata, contata dalle catture (perdita_gateway.py): negli scenari con
   perdita, se il giro PC ↔ GW cresce e netem ha buttato quanto impostato, l'esito è "TCP non regge: le
   immagini si accodano nel PC" invece di "da controllare"; il video (video_paziente.py): immagini al
   secondo, bitrate e tempi dalla cattura dell'immagine (prima di t1); i due anelli (grafica e rete
   neurale) affiancati; grafici a barre, barre impilate e schema dei punti di misura (grafici_report.py).
7. il PDF con le immagini (report_pdf.py, serve reportlab: se questo Python non lo ha, lo si lancia con
   --python-pdf, di solito il Python di anaconda).

Un passo che non riesce, o una prova rovinata, non ferma il report: finisce in "Da controllare".

Scrive in misure\\report_netem_<data>_<data_ora>\\ (oppure in --uscita):
    report_netem.md       da leggere: tutte le sezioni, con i grafici
    report_netem.json     gli stessi numeri, per i programmi
    report_netem_<data>.pdf  lo stesso report in PDF, con le immagini e la tabella completa in appendice
    *.png                 i grafici e lo schema (se c'è matplotlib)
    giornata_<data_ora>\\  i risultati di analisi_giornata.py e tabella_risultati.py

Uso (sul server, dalla cartella GATEWAY):
    ..\\rete6g\\venv\\Scripts\\python.exe report_netem.py --data 20261104 --paziente ..\\temp\\zbook_20261104
    ..\\rete6g\\venv\\Scripts\\python.exe report_netem.py --data 20261103 --note "visore DIRETTA, videocamera esterna"
Uscita: 0 = report scritto (leggere "Da controllare"), 1 = parametri sbagliati o report non scritto.
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import logging
import re
import statistics
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path, PureWindowsPath
from types import ModuleType
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple, TypeVar

import tabella_risultati
from abbina import FILE_PING_PAZIENTE, statistiche
from analisi_gateway import CARTELLA_BASE, FILE_FRAME, PORTA_OROLOGIO, PORTA_PREDEFINITA, nuova_cartella
from analisi_giornata import JITTER, ConfigGiornata, analizza_giornata
from grafici_report import disegna_grafici, scomposizione
from jitter_report import jitter_scenari
from netem_gateway import (
    FILTRO_PORTA, GIRO_PING, NESSUNO, RETE_GATEWAY, SCHEDE, VERIFICHE, NetemProva, NetemScenario, ScenarioControllo,
    controlli_netem, descrivi_prova, filtro_scenario, leggi_netem, mediana_ms, netem_scenario, nomi_riferimento,
    PORTA_SRT_VECCHIA, porta_srt_del_filtro, porta_srt_della_cattura, porta_srt_filtrata,
)
from perdita_gateway import UDP, massimo_tcp_mbit, perdita_scenario, spiega_controlli
from prove_giornata import FILE_STATO
from report_netem_testo import ascii_terminale, testo_report
from report_pdf import PREFISSO_APPENDICE, PYTHON_PDF, crea_pdf_esterno
from scenari_solo_pc import (
    COLLEGAMENTO_GW, PORTA_SRT, PREFISSI_SOLO_PC, collegamento, nome_cartella, prefisso, tratti_pc, valori_solo_pc,
)
from server_report import indice_server, server_scenario
from video_paziente import ATTESA_PRIMA_T1, CATTURA_GIUDIZIO, CATTURA_MANO, CATTURA_VISORE, video_scenario

logger = logging.getLogger("report")

FILE_MD = "report_netem.md"
FILE_JSON = "report_netem.json"
OROLOGI = CARTELLA_BASE.parent / "ORCHESTRATORE" / "controllo_orologi.py"
SERVER_MISURE = (CARTELLA_BASE.parent / "SERVER IA" / "misure", CARTELLA_BASE.parent / "SERVER IA GPU" / "misure")
_PROBLEMI_OROLOGI = ("NON d'accordo", "ATTENZIONE", "non letti", "nessun PING")
_CARTELLA_RISULTATI = re.compile(r"_(?:gateway|paziente)_\d{8}_\d{6}(?:_\d+)?")
PING_FUORI, PING_DENTRO, PING_MISTI = "fuori", "dentro", "misti"     # su quale connessione viaggiavano i PING
NOTA_PING = ("i PING viaggiavano sulla connessione delle immagini (porta 8765, prima del 04/11), quindi passavano "
             "da netem")
IMMAGINE_KB = 35                # un FRAME JPEG a 640 × 480 (09/11: 34,7-35,8 KiB)
CONTROLLI_BANDA = ("gateway_andata", "rete_gateway", "giro_pc_gateway")   # quelli che la banda limitata fa crescere
T = TypeVar("T")


def nota_banda(banda_mbit: float) -> str:
    """Perché, con la banda limitata, i tempi dell'immagine e del giro PC ↔ GW non crescono solo del ritardo."""
    passaggio = IMMAGINE_KB * 1024 * 8 / (banda_mbit * 1e6) * 1000
    banda = f"{banda_mbit:g}".replace(".", ",")
    return (f"con la banda limitata da netem a {banda} Mbit/s un'immagine impiega anche il tempo per passare "
            f"(circa {IMMAGINE_KB} KB in {passaggio:.0f} ms) e, se la banda non basta, aspetta in coda o nel PC: la "
            "crescita non è solo il ritardo")


def porta_srt_scenario(catture: Sequence[Path], filtro: str, predefinita: int) -> Tuple[int, List[str]]:
    """(la porta UDP del video su SRT di uno scenario, avvisi).

    Prima quella che le catture registravano (stato_gateway.txt: 8767 il 05/11, 1234 dal 10/11), poi quella del filtro
    di netem, poi `predefinita`. Se netem filtrava un'altra porta UDP, netem non toccava SRT: lo si dice.
    """
    registrate = sorted({p for p in (porta_srt_della_cattura(Path(c) / FILE_STATO) for c in catture) if p is not None})
    porta = registrate[0] if len(registrate) == 1 else porta_srt_del_filtro(filtro, predefinita)
    avvisi = []
    if len(registrate) > 1:
        avvisi.append(f"le catture registravano porte UDP diverse ({', '.join(map(str, registrate))}): perdita del video "
                      f"su SRT contata sulla {porta}")
    filtrata = porta_srt_filtrata(filtro)
    if filtrata is not None and filtrata != porta:
        causa = ("02G-netem-plp.sh non rilanciato dopo il cambio di porta?" if filtrata == PORTA_SRT_VECCHIA else
                 "sul GW una copia vecchia di cattura_gateway.sh, o i ponti su un'altra porta?")
        avvisi.append(f"netem filtrava UDP {filtrata}, ma il video su SRT viaggiava sulla {porta}: netem non toccava SRT "
                      f"({causa})")
    return porta, avvisi


def note_controlli(netem: NetemScenario, ping_con_le_immagini: bool) -> Dict[str, str]:
    """Colonna → perché quel controllo non si applica allo scenario (esito "non applicabile")."""
    note = {GIRO_PING: NOTA_PING} if ping_con_le_immagini else {}
    if netem.banda_mbit:
        note.update({v.colonna: nota_banda(netem.banda_mbit) for v in VERIFICHE if v.chiave in CONTROLLI_BANDA})
    return note


@dataclass(frozen=True)
class MisuraReport:
    """Un tempo della tabella principale: dove si trova (chiave "fonte.colonna" di tabella_risultati)."""

    chiave: str
    etichetta: str
    colonna: str


MISURE_REPORT = (
    MisuraReport("totale_mano", "t1 → t11  immagine → mano tornata al PC", "frame.totale_us"),
    MisuraReport("totale_giudizio", "t1 → t12  immagine → giudizio", "giudizi.totale_us"),
    MisuraReport("rete_gateway", "rete + gateway: (t11 − t1) − (t5 − t4)", RETE_GATEWAY),
    MisuraReport("giro_pc_gateway", "giro PC ↔ gateway (senza il gateway)", "frame.rete_lato_paziente_us"),
    MisuraReport("giro_gateway_server", "giro gateway ↔ server (senza il server)", "frame.rete_lato_server_us"),
    MisuraReport("gateway_andata", "dentro il gateway, andata FRAME (t2 → t3)", "frame.gateway_andata_us"),
    MisuraReport("gateway_ritorno", "dentro il gateway, ritorno MANO (t7 → t9)", "frame.gateway_ritorno_us"),
    MisuraReport("server_mano", "server, MANO pronta (t4 → t5)", "frame.server_us"),
    MisuraReport("server_giudizio", "server, GIUDIZIO pronto (t4 → t6)", "giudizi.server_us"),
    MisuraReport("visore_arrivata", "t1 → MANO arrivata nel visore: latenza percepita (stima)",
                 "visore.stima_arrivo_us"),
    MisuraReport("visore_applicata", "t1 → mano applicata nel visore (stima)", "visore.stima_mostrato_us"),
    MisuraReport("visore_giro", "giro PC ↔ visore (ricevuta)", "visore.rete_visore_us"),
    MisuraReport("attesa_prima_t1", "cattura → t1: attesa nel PC prima di partire", ATTESA_PRIMA_T1),
    MisuraReport("cattura_mano", "cattura → MANO al PC (t11)", CATTURA_MANO),
    MisuraReport("cattura_giudizio", "cattura → GIUDIZIO al PC (t12)", CATTURA_GIUDIZIO),
    MisuraReport("cattura_visore", "cattura → mano applicata nel visore (stima)", CATTURA_VISORE),
)
# il ritorno del GIUDIZIO nelle barre impilate vuole anche il suo t2 → t3 (non è nella tabella completa)
VOCI_REPORT = tabella_risultati.VOCI_GATEWAY + (
    tabella_risultati.Voce("GIUDIZIO (controllo)", "t2 → t3  dentro il gateway", "giudizi", "gateway_andata_us", ""),)


@dataclass(frozen=True)
class ConfigReport:
    """Cosa mettere nel report e dove scriverlo."""

    data: str
    catture: Path = CARTELLA_BASE / "catture"
    paziente: Path = CARTELLA_BASE.parent / "PC PAZIENTE" / "misure"
    uscita: Optional[Path] = None
    note: str = ""
    includi_tutte: bool = False
    porta: int = PORTA_PREDEFINITA
    porta_orologio: Optional[int] = PORTA_OROLOGIO
    pdf: bool = True
    python_pdf: Optional[Path] = PYTHON_PDF
    server: Tuple[Path, ...] = SERVER_MISURE        # dove cercare le cartelle del server IA
    solo_pc: Tuple[str, ...] = PREFISSI_SOLO_PC     # scenari con i tempi solo da PC e server (vedi scenari_solo_pc)
    appendici: Optional[Path] = CARTELLA_BASE / "appendici"     # *.md da mettere in fondo al report e al PDF
    porta_srt: int = PORTA_SRT                      # video su SRT: UDP

    def __post_init__(self) -> None:
        """Controlla i valori prima di cominciare."""
        try:
            valida = len(self.data) == 8 and self.data.isdigit() and bool(datetime.strptime(self.data, "%Y%m%d"))
        except ValueError:
            valida = False
        if not valida:
            raise ValueError(f"data '{self.data}' non valida: serve un giorno vero AAAAMMGG, per esempio 20261103")
        for nome, cartella in (("catture", self.catture), ("misure del PC paziente", self.paziente)):
            if not Path(cartella).is_dir():
                raise ValueError(f"cartella delle {nome} non trovata: {cartella}")


def crea_report(cfg: ConfigReport) -> Path:
    """Fa tutti i passi e scrive il report; restituisce la sua cartella."""
    cartella = Path(cfg.uscita) if cfg.uscita else nuova_cartella(CARTELLA_BASE / "misure", f"report_netem_{cfg.data}")
    cartella.mkdir(parents=True, exist_ok=True)
    avvisi: List[str] = []
    giornata = _passo(avvisi, "analisi della giornata (analisi_giornata.py)", lambda: analizza_giornata(
        ConfigGiornata(cfg.catture, cfg.paziente, cfg.data, cfg.porta, cartella, cfg.includi_tutte,
                       cfg.porta_orologio)))
    info: Dict[str, Any] = {}
    scenari: List[tabella_risultati.Scenario] = []
    if giornata is not None:
        _passo(avvisi, "tabella dei risultati (tabella_risultati.py)", lambda: tabella_risultati.main(
            ["--giornata", str(giornata), "--paziente", str(cfg.paziente)]
            + (["--includi-tutte"] if cfg.includi_tutte else [])))
        info = _passo(avvisi, "lettura di riepilogo.json", lambda: json.loads(
            (giornata / "riepilogo.json").read_text(encoding="utf-8"))) or {}
        scenari = _passo(avvisi, "lettura dei tempi per scenario", lambda: tabella_risultati.leggi_giornata(
            giornata, cfg.paziente, cfg.includi_tutte, VOCI_REPORT)[0]) or []
    prove = info.get("prove") or []
    avvisi += info.get("avvisi") or []
    scenari_pc = _passo(avvisi, "prove con i tempi solo da PC e server: SRT, Wi-Fi, hotspot (tabella_risultati.py)",
                        lambda: _scenari_solo_pc(cfg)) or []
    dati = componi(cfg, cartella, giornata, prove, scenari, avvisi, scenari_pc)
    grafici = _passo(avvisi, "grafici (grafici_report.py)", lambda: disegna_grafici(cartella, dati)) \
        or ([], "grafici non riusciti: vedi Da controllare")
    dati["grafici"], dati["nota_grafici"] = grafici
    if grafici[1] and "non riuscito" in grafici[1]:
        avvisi.append(f"grafici: {grafici[1]}")
    dati["pdf"] = f"report_netem_{cfg.data}.pdf" if cfg.pdf else None
    dati["appendici"] = _passo(avvisi, "appendici (cartella appendici)", lambda: copia_appendici(
        cfg.appendici, cartella)) or []
    _scrivi(cartella, dati, avvisi)
    if cfg.pdf:
        pdf = _passo(avvisi, "PDF (report_pdf.py)", lambda: crea_pdf_esterno(
            cartella, cartella / dati["pdf"], cfg.python_pdf))
        if pdf is None:                     # il PDF manca: lo si dice nel report, che si riscrive
            dati["pdf"] = None
            _scrivi(cartella, dati, avvisi)
    _stampa(dati, cartella)
    return cartella


def copia_appendici(sorgente: Optional[Path], cartella: Path) -> List[List[str]]:
    """Copia ogni sorgente/*.md come cartella/appendice_<nome>.md; restituisce [[file, titolo]] in ordine di nome.

    Il titolo è la prima riga "# ..." del file (senza "Appendice:"), altrimenti il nome. Cartella mancante o vuota:
    nessuna appendice, nessun errore.
    """
    if sorgente is None or not Path(sorgente).is_dir():
        return []
    copiate = []
    for file in sorted(Path(sorgente).glob("*.md")):
        testo = file.read_text(encoding="utf-8")
        nome = f"{PREFISSO_APPENDICE}{file.stem}.md"
        (Path(cartella) / nome).write_text(testo, encoding="utf-8")
        titolo = next((r[2:].strip() for r in testo.splitlines() if r.startswith("# ")), file.stem)
        copiate.append([nome, re.sub(r"^Appendice:\s*", "", titolo)])
    return copiate


def _scrivi(cartella: Path, dati: Dict[str, Any], avvisi: List[str]) -> None:
    """Scrive report_netem.md e report_netem.json (gli avvisi sono già dentro dati, per riferimento)."""
    testo = _passo(avvisi, "testo del report (report_netem_testo.py)", lambda: testo_report(dati))
    if testo is None:       # almeno gli avvisi, e i numeri restano nel JSON
        testo = "# Report delle misure con netem\n\nIl testo non è riuscito: i numeri sono in `report_netem.json`.\n\n" \
                "## Da controllare\n\n" + "".join(f"- {avviso}\n" for avviso in avvisi)
    (cartella / FILE_JSON).write_text(json.dumps(dati, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    (cartella / FILE_MD).write_text(testo, encoding="utf-8")


def componi(cfg: ConfigReport, cartella: Path, giornata: Optional[Path], prove: Sequence[Dict[str, Any]],
            scenari: Sequence[tabella_risultati.Scenario], avvisi: List[str],
            scenari_pc: Sequence[tabella_risultati.Scenario] = ()) -> Dict[str, Any]:
    """Tutti i numeri del report in un dizionario (lo stesso che finisce in report_netem.json).

    scenari_pc: gli scenari "solo PC" (SRT, Wi-Fi, hotspot), già letti dalle cartelle del PC: per loro le prove del
    gateway (se ci sono) servono solo per netem, bitrate e perdita UDP, e i loro avvisi di validità si tolgono.
    """
    solo_pc = {p["prova"] for p in prove if prefisso(p["scenario"], cfg.solo_pc)}
    cartelle_solo_pc = {nome_cartella(u) for s in scenari_pc for u in s.usate}     # Wi-Fi, hotspot: niente catture
    avvisi[:] = [a for a in avvisi if not any(a.startswith(f"{n}:") or f"{n}_gateway_" in a for n in solo_pc)
                 and not any(c in a for c in cartelle_solo_pc)]
    netem_prove = [(prova, _netem_prova(prova, cfg, avvisi)) for prova in prove]
    jitter = _jitter_scenari(giornata, avvisi)
    rete = _rete_gateway(giornata, prove, cfg, avvisi)
    ping, note_ping = _giro_ping(giornata, prove, cfg, avvisi)
    per_nome = {s.nome: s for s in scenari}
    ordine = [nome for nome in dict.fromkeys([p["scenario"] for p in prove] + list(per_nome))   # in ordine di ora
              if not prefisso(nome, cfg.solo_pc)]
    usate = [p for p in prove if _usata(p, cfg)]
    jitter_rfc, avvisi_rfc = jitter_scenari(giornata, usate)
    avvisi += avvisi_rfc
    indice = _passo(avvisi, "cartelle del server (server_report.py)", lambda: indice_server(cfg.server)) or {}
    righe, da_controllare = [], []
    for nome in ordine:
        scenario = per_nome.get(nome) or tabella_risultati.Scenario(nome)
        delle_prove = [(p["prova"], _usata(p, cfg), n) for p, n in netem_prove if p["scenario"] == nome]
        netem, altri = netem_scenario(nome, delle_prove)
        filtro, avvisi_filtro = filtro_scenario(nome, delle_prove)
        senza_buchi = [p for p in usate if p["scenario"] == nome and not _persi_tcpdump(p)]
        if len(senza_buchi) < sum(1 for p in usate if p["scenario"] == nome):
            avvisi.append(f"scenario {nome}: perdita contata senza le prove in cui tcpdump ha perso pacchetti "
                          "(sembrerebbero buttati da netem)")
        perdita, avvisi_perdita = _passo(avvisi, f"perdita dello scenario {nome} (perdita_gateway.py)", lambda: (
            perdita_scenario([c for c in (_cartella_catture(p, cfg) for p in senza_buchi) if c is not None],
                             cfg.porta, cfg.porta_orologio, netem.perdite_pct,
                             fattori_varianza=netem.fattori_varianza, banda_mbit=netem.banda_mbit))) \
            or (_perdita_vuota(), [])
        video, dalla_cattura, avvisi_video = _passo(avvisi, f"video dello scenario {nome} (video_paziente.py)", lambda: (
            video_scenario([c for c in (_cartella_pc(p.get("paziente"), cfg.paziente) for p in usate
                                        if p["scenario"] == nome) if c is not None]))) or ({}, {}, [])
        valori = {**scenario.valori, RETE_GATEWAY: rete.get(nome, []), GIRO_PING: ping.get(nome, []),
                  **dalla_cattura}
        server, avvisi_server = _passo(avvisi, f"server dello scenario {nome} (server_report.py)", lambda: (
            server_scenario([c for c in (_cartella_pc(p.get("paziente"), cfg.paziente) for p in usate
                                         if p["scenario"] == nome) if c is not None], indice))) or ({}, [])
        avvisi += [f"scenario {nome}: {a}" for a in avvisi_server] if indice else []
        avvisi += altri + avvisi_filtro + scenario.avvisi + [f"scenario {nome}: {a}" for a in avvisi_perdita
                                                             + avvisi_video]
        if scenario.usate and not valori.get("visore.rete_visore_us"):
            avvisi.append(f"scenario {nome}: nessuna ricevuta del visore (visore spento, app chiusa o --visore mancante?)")
        righe.append({**_riga_scenario(scenario, valori, netem, jitter.get(nome, {})), "filtro_netem": filtro,
                      "perdita": perdita, "video": video, "scomposizione": scomposizione(valori),
                      "jitter_rfc3550": jitter_rfc.get(nome, {}), "server": server, "solo_pc": False,
                      "collegamento": COLLEGAMENTO_GW})
        da_controllare.append(ScenarioControllo(
            nome, netem.ritardi_ms, {v.colonna: mediana_ms(valori.get(v.colonna, [])) for v in VERIFICHE},
            netem.jitter_ms, senza_netem=all(netem.descrizione.get(s) == NESSUNO for s in SCHEDE),
            note=note_controlli(netem, nome in note_ping)))
    for scenario_pc in scenari_pc:
        riga, avvisi_pc = _riga_solo_pc(scenario_pc, cfg, netem_prove, indice)
        righe.append(riga)
        avvisi += [f"scenario {scenario_pc.nome}: {a}" for a in avvisi_pc]
    if prove and not usate:
        avvisi.append("nessuna prova usata, quindi i tempi sono vuoti: con --includi-tutte entrano lo stesso le "
                      "prove che hanno i risultati del gateway (per esempio quelle senza la cartella del PC)")
    riferimento, controlli = controlli_netem(da_controllare)
    _tcp(righe, riferimento, controlli)         # prima: la stima di Mathis entra nell'esito
    controlli, spiegazioni = spiega_controlli(controlli, {r["nome"]: r["perdita"] for r in righe})
    for riga in righe:
        if riga["nome"] in spiegazioni:
            riga["perdita"]["spiegazione"] = spiegazioni[riga["nome"]]
    avvisi += [f"controllo netem, scenario {c['scenario']}: {c['misura']} cresciuto di {c['crescita_ms']} ms "
               f"invece di circa {c['atteso_ms']:g} ms" for c in controlli if c["esito"] == "da controllare"]
    orologi = _passo(avvisi, "controllo degli orologi (controllo_orologi.py)",
                     lambda: _orologi(prove, cfg, avvisi)) or []
    return {
        "creato": datetime.now().strftime("%d/%m/%Y %H:%M"), "data": cfg.data, "note": cfg.note,
        "comando": sys.argv, "includi_tutte": cfg.includi_tutte,
        "porte": {"app": cfg.porta, "orologio": cfg.porta_orologio},
        "cartelle": {"catture": str(cfg.catture), "paziente": str(cfg.paziente), "report": str(cartella),
                     "giornata": giornata.name if giornata else None},
        "prove": _elenco_prove(netem_prove, scenari_pc, cfg),
        "scenari": righe, "riferimento": riferimento, "controlli": controlli,
        "orologi": orologi, "avvisi": avvisi,
        "etichette_misure": [[m.chiave, m.etichetta] for m in MISURE_REPORT],
        "etichette_jitter": [[m.chiave, m.etichetta] for m in JITTER],
        **_titoli_pdf(righe),
    }


def _titoli_pdf(righe: Sequence[Dict[str, Any]]) -> Dict[str, str]:
    """Titolo, sottotitolo e piè di pagina del PDF per una giornata tutta senza GW (Wi-Fi, hotspot: dal 06/11).

    Con almeno uno scenario con il GW restano quelli di report_pdf.py ("Misure con netem ...").
    """
    if not righe or not all(r.get("solo_pc") and r.get("netem", {}).get("ens1") == "senza GW" for r in righe):
        return {}
    return {"titolo_pdf": "Misure senza GW: catena di tele-riabilitazione PLP-XR",
            "sottotitolo_pdf": "PC paziente su rete senza fili → server IA → visore HoloLens 2, senza gateway",
            "piede_pdf": "PLP-XR: misure senza GW"}


def _tcp(righe: Sequence[Dict[str, Any]], riferimento: Optional[str], controlli: Sequence[Dict[str, Any]]) -> None:
    """Negli scenari con perdita: il conto di TCP (formula di Mathis), in riga["perdita"]["tcp"].

    RTT senza code = rete + gateway del riferimento dello scenario (senza netem, lo stesso server) + i ritardi
    di netem; perdita = quella verso il server (ens1), dove viaggia il video. Si confronta con il bitrate che
    la videocamera dava; con la banda limitata da netem, con il più piccolo tra il massimo di TCP e la banda.
    Con le perdite a raffica la perdita è la media del modello: la stima è pessimista (TCP rallenta una volta per
    raffica, non per ogni pacchetto perso), e la riga lo segna ("a_raffica").
    """
    principale = next((r["misure"]["rete_gateway"]["mediana_ms"] for r in righe if r["nome"] == riferimento), None)
    for riga in righe:
        perdita = riga["perdita"]
        p = (perdita.get("impostata_pct") or {}).get("ens1") or 0.0
        base = next((c["riferimento_ms"] for c in controlli if c["scenario"] == riga["nome"]
                     and c["chiave"] == "rete_gateway" and c.get("riferimento_ms") is not None), None)
        if base is None:    # rete + GW «non applicabile» (banda limitata): lo stesso riferimento dei controlli
            base = next((r["misure"]["rete_gateway"]["mediana_ms"] for nome in nomi_riferimento(riga["nome"])
                         for r in righe if r["nome"] == nome and r.get("netem")
                         and all(v == NESSUNO for v in r["netem"].values())        # davvero senza netem
                         and (r.get("misure", {}).get("rete_gateway") or {}).get("mediana_ms") is not None), principale)
        if not p or riga["ritardi_ms"] is None or base is None:
            continue
        rtt = round(base + sum(riga["ritardi_ms"].values()), 2)
        massimo, offerto = massimo_tcp_mbit(rtt, p), (riga.get("video") or {}).get("bitrate_offerto_mbit_s")
        banda = perdita.get("banda_mbit")
        limite = massimo if not banda else (banda if massimo is None else min(massimo, banda))
        perdita["tcp"] = {"rtt_ms": rtt, "perdita_pct": p, "massimo_mbit_s": massimo, "offerto_mbit_s": offerto,
                          "banda_mbit_s": banda, "a_raffica": bool(perdita.get("a_raffica")),
                          "regge": None if limite is None or offerto is None else limite >= offerto}


def _scenari_solo_pc(cfg: ConfigReport) -> List[tabella_risultati.Scenario]:
    """Gli scenari "solo PC" del giorno, dalle cartelle del PC (vuoto se non ce ne sono)."""
    if not any(c.is_dir() and prefisso(c.name.split("_paziente_")[0].rsplit("_", 1)[0], cfg.solo_pc)
               for c in Path(cfg.paziente).iterdir()):
        return []
    return [s for s in tabella_risultati.leggi_pc(cfg.paziente, cfg.data, cfg.includi_tutte)
            if prefisso(s.nome, cfg.solo_pc)]


def _riga_solo_pc(scenario: tabella_risultati.Scenario, cfg: ConfigReport,
                  netem_prove: Sequence[Tuple[Dict[str, Any], NetemProva]], indice: Dict[int, Path]
                  ) -> Tuple[Dict[str, Any], List[str]]:
    """La riga di uno scenario "solo PC": tempi dal PC, video, server, e dal GW (se c'è) netem e perdita UDP."""
    avvisi: List[str] = []
    nome = scenario.nome
    cartelle_pc = [c for c in (Path(cfg.paziente) / nome_cartella(u) for u in scenario.usate) if c.is_dir()]
    delle_prove = [(p["prova"], True, n) for p, n in netem_prove if p["scenario"] == nome]
    if delle_prove:
        netem, altri = netem_scenario(nome, delle_prove)
        filtro, altri_filtro = filtro_scenario(nome, delle_prove)
        avvisi += altri + altri_filtro
        if filtro.startswith(FILTRO_PORTA):
            avvisi.append("netem non toccava il video su SRT: il filtro è quello del 04/11, solo TCP 8765")
    else:
        netem, filtro = NetemScenario({s: "senza GW" for s in SCHEDE}, None, None), "senza GW"
    catture = [c for c in (_cartella_catture(p, cfg) for p, _ in netem_prove
                           if p["scenario"] == nome and not _persi_tcpdump(p)) if c is not None]
    perdita = _perdita_vuota()
    if catture:     # la porta del video su SRT: quella che le catture registravano (8767 il 05/11, 1234 dal 10/11)
        porta_srt, avvisi_porta = porta_srt_scenario(catture, filtro, cfg.porta_srt)
        avvisi += avvisi_porta
        perdita, avvisi_perdita = perdita_scenario(catture, porta_srt, cfg.porta_orologio, netem.perdite_pct, UDP,
                                                   fattori_varianza=netem.fattori_varianza, banda_mbit=netem.banda_mbit)
        avvisi += avvisi_perdita
    video, dalla_cattura, avvisi_video = video_scenario(cartelle_pc)
    server, avvisi_server = server_scenario(cartelle_pc, indice) if indice else ({}, [])
    valori = {**valori_solo_pc(scenario.valori), **dalla_cattura}
    riga = {**_riga_scenario(scenario, valori, netem, {}), "filtro_netem": filtro, "perdita": perdita,
            "video": video, "scomposizione": scomposizione(valori, tratti_pc(nome, cfg.solo_pc)), "jitter_rfc3550": {},
            "server": server, "solo_pc": True, "collegamento": collegamento(nome, cfg.solo_pc)}
    return riga, avvisi + scenario.avvisi + avvisi_video + avvisi_server


def _elenco_prove(netem_prove: Sequence[Tuple[Dict[str, Any], NetemProva]],
                  scenari_pc: Sequence[tabella_risultati.Scenario], cfg: ConfigReport) -> List[Dict[str, Any]]:
    """Le prove per report_netem.json: quelle del gateway e, per gli scenari "solo PC", quelle del PC."""
    elenco = [{"prova": p["prova"], "scenario": p["scenario"], "usata": _usata(p, cfg),
               "esclusione": p.get("esclusione") or "", "netem": {s: _testo_netem(n, s) for s in SCHEDE}}
              for p, n in netem_prove if not prefisso(p["scenario"], cfg.solo_pc)]
    for scenario in scenari_pc:
        netem = {s: "senza GW" for s in SCHEDE}
        for p, n in netem_prove:
            if p["scenario"] == scenario.nome:
                netem = {s: _testo_netem(n, s) for s in SCHEDE}
        elenco += [{"prova": _nome_prova(nome_cartella(u)), "scenario": scenario.nome, "usata": True,
                    "esclusione": "", "netem": netem, "solo_pc": True} for u in scenario.usate]
        elenco += [{"prova": _nome_prova(n), "scenario": scenario.nome, "usata": False, "esclusione": motivo,
                    "netem": netem, "solo_pc": True} for n, motivo in scenario.escluse]
    return elenco


def _perdita_vuota() -> Dict[str, Any]:
    """La perdita di uno scenario quando il conteggio non è riuscito (un dizionario nuovo ogni volta)."""
    return {"impostata_pct": {}, "prove_contate": [], "app": {}, "ping": {}}


def _persi_tcpdump(prova: Dict[str, Any]) -> int:
    """Pacchetti persi da tcpdump in una prova (riepilogo.json della giornata; 0 se non si sa)."""
    persi = ((prova.get("contorno") or {}).get("persi_kernel") or {}).values()
    return sum(v for v in persi if isinstance(v, int) and v > 0)


def _cartella_catture(prova: Dict[str, Any], cfg: ConfigReport) -> Optional[Path]:
    """La cartella delle catture di una prova; se è stata spostata, la si cerca per nome in --catture."""
    registrata = prova.get("catture") or ""
    if registrata and Path(registrata).is_dir():
        return Path(registrata)
    alternativa = Path(cfg.catture) / PureWindowsPath(registrata).name if registrata else None
    return alternativa if alternativa is not None and alternativa.is_dir() else None


def _riga_scenario(scenario: tabella_risultati.Scenario, valori: Dict[str, List[float]], netem: NetemScenario,
                   jitter: Dict[str, Any]) -> Dict[str, Any]:
    andata = valori.get("frame.gateway_andata_us", [])
    return {
        "nome": scenario.nome, "netem": netem.descrizione, "ritardi_ms": netem.ritardi_ms,
        "jitter_nominale_ms": netem.jitter_ms, "prove_usate": [_nome_prova(nome) for nome in scenario.usate],
        "prove_escluse": [[_nome_prova(nome), motivo] for nome, motivo in scenario.escluse],
        "frame": len(valori.get("frame.totale_us", [])),
        "misure": {m.chiave: _statistiche_ms(valori.get(m.colonna, [])) for m in MISURE_REPORT},
        "dev_std_andata_ms": round(statistics.stdev(andata) / 1000, 3) if len(andata) > 1 else None,
        "jitter": jitter,
    }


def _statistiche_ms(valori_us: Sequence[float]) -> Dict[str, Any]:
    base = statistiche(valori_us)
    return {"n": base["n"], **{f"{nome}_ms": None if base[nome] is None else round(base[nome] / 1000, 3)
                               for nome in ("mediana", "p95")}}


def _netem_prova(prova: Dict[str, Any], cfg: ConfigReport, avvisi: List[str]) -> NetemProva:
    """Il netem di una prova; una cattura illeggibile dà "sconosciuto" e un avviso, senza fermare il report."""
    try:
        cartella = Path(prova.get("catture") or "")
        if not cartella.is_dir():
            cartella = Path(cfg.catture) / PureWindowsPath(prova.get("catture") or "").name
        return leggi_netem(cartella / FILE_STATO)
    except (OSError, ValueError, IndexError) as errore:
        avvisi.append(f"{prova.get('prova')}: netem non letto da {FILE_STATO} ({type(errore).__name__}: {errore})")
        return NetemProva(False)


def _rete_gateway(giornata: Optional[Path], prove: Sequence[Dict[str, Any]], cfg: ConfigReport,
                  avvisi: List[str]) -> Dict[str, List[float]]:
    """Scenario → (t11 − t1) − (t5 − t4) di ogni frame (µs), riga per riga da gateway_frame.csv delle prove usate.

    Toglie il server dal totale: resta rete + gateway, cioè ciò che il PC paziente stampa come "rete PC-server
    andata+ritorno". Si calcola sulla stessa riga perché le liste per colonna non sono allineate.
    """
    valori: Dict[str, List[float]] = {}
    for prova in prove if giornata is not None else []:
        nome = PureWindowsPath(prova.get("risultati") or "").name
        if not nome or not _usata(prova, cfg):
            continue
        try:
            with (giornata / nome / FILE_FRAME).open(encoding="utf-8", newline="") as file:
                righe = list(csv.DictReader(file))
        except (OSError, ValueError, csv.Error) as errore:
            avvisi.append(f"{prova['prova']}: rete + gateway non calcolata ({type(errore).__name__}: {errore})")
            continue
        valori.setdefault(prova["scenario"], []).extend(_differenze(righe, "totale_us", "server_us"))
    return valori


def _differenze(righe: Sequence[Dict[str, str]], da: str, meno: str) -> List[float]:
    """da − meno per ogni riga che li ha tutti e due (le altre si saltano)."""
    risultato = []
    for riga in righe:
        try:
            risultato.append(float(riga[da]) - float(riga[meno]))
        except (KeyError, TypeError, ValueError):
            continue
    return risultato


def _giro_ping(giornata: Optional[Path], prove: Sequence[Dict[str, Any]], cfg: ConfigReport,
               avvisi: List[str]) -> Tuple[Dict[str, List[float]], Set[str]]:
    """(scenario → giri dei PING degli orologi in µs, scenari in cui il controllo non si applica).

    Si usano le prove usate i cui PING viaggiavano sulla connessione degli orologi, fuori da netem (lo dice
    la cattura del lato paziente). Giro = (t_d − t_a) − (t_c − t_b), PING per PING, da paziente_ping.csv.
    Uno scenario senza PING "fuori", ma con PING sulla connessione delle immagini, è "non applicabile".
    """
    valori: Dict[str, List[float]] = {}
    dentro: Set[str] = set()
    if giornata is None:
        return valori, dentro
    for prova in prove:
        if not _usata(prova, cfg):
            continue
        dove = _dove_ping(giornata, prova, cfg)
        cartella = _cartella_pc(prova.get("paziente"), cfg.paziente)
        if dove == PING_FUORI and cartella is not None:
            try:
                valori.setdefault(prova["scenario"], []).extend(_giri_ping(cartella / FILE_PING_PAZIENTE))
            except (OSError, ValueError, csv.Error) as errore:
                avvisi.append(f"{prova['prova']}: giro dei PING non calcolato ({type(errore).__name__}: {errore})")
        elif dove in (PING_DENTRO, PING_MISTI):
            dentro.add(prova["scenario"])
    return valori, {nome for nome in dentro if not valori.get(nome)}


def _dove_ping(giornata: Path, prova: Dict[str, Any], cfg: ConfigReport) -> Optional[str]:
    """PING_FUORI (solo sulla porta degli orologi), PING_DENTRO (solo su quella dell'app), PING_MISTI o None.

    Dalla cattura del lato paziente: run_info.json dei risultati della prova, "messaggi_per_porta".
    """
    nome = PureWindowsPath(prova.get("risultati") or "").name
    try:
        info = json.loads((giornata / nome / "run_info.json").read_text(encoding="utf-8")) if nome else {}
    except (OSError, ValueError):
        return None
    per_porta = ((info.get("catture") or {}).get("lato_paziente") or {}).get("messaggi_per_porta") or {}
    app = (per_porta.get(str(cfg.porta)) or {}).get("ping", 0)
    orologio = (per_porta.get(str(cfg.porta_orologio)) or {}).get("ping", 0) if cfg.porta_orologio else 0
    if orologio and not app:
        return PING_FUORI
    if app:
        return PING_MISTI if orologio else PING_DENTRO
    return None


def _giri_ping(percorso: Path) -> List[float]:
    """(t_d − t_a) − (t_c − t_b) in µs di ogni PING di paziente_ping.csv (righe incomplete e giri ≤ 0 saltati)."""
    giri = []
    with Path(percorso).open(encoding="utf-8", newline="") as file:
        for riga in csv.DictReader(file):
            try:
                t_a, t_b, t_c, t_d = (int(riga[c]) for c in ("t_a_ns", "t_b_ns", "t_c_ns", "t_d_ns"))
            except (KeyError, TypeError, ValueError):
                continue
            giro = ((t_d - t_a) - (t_c - t_b)) / 1000
            if giro > 0:                    # ≤ 0 è impossibile: un orologio spostato durante il PING
                giri.append(giro)
    return giri


def _jitter_scenari(giornata: Optional[Path], avvisi: List[str]) -> Dict[str, Dict[str, Any]]:
    """Scenario → jitter (medio e p95, ms) da riepilogo_scenari.csv della giornata."""
    if giornata is None:
        return {}
    try:
        with (giornata / "riepilogo_scenari.csv").open(encoding="utf-8", newline="") as file:
            return {riga["scenario"]: {m.chiave: {nome: _numero(riga.get(f"jitter_{m.chiave}_{nome}_ms"))
                                                  for nome in ("medio", "p95")} for m in JITTER}
                    for riga in csv.DictReader(file)}
    except (OSError, ValueError, KeyError, csv.Error) as errore:
        avvisi.append(f"jitter non letto da riepilogo_scenari.csv ({type(errore).__name__}: {errore})")
        return {}


def _orologi(prove: Sequence[Dict[str, Any]], cfg: ConfigReport, avvisi: List[str]) -> List[Dict[str, Any]]:
    """Una riga di controllo_orologi.py per ogni prova usata che ha la cartella del PC."""
    modulo = _carica(OROLOGI)
    righe = []
    for prova in prove:
        cartella = _cartella_pc(prova.get("paziente"), cfg.paziente)
        if not _usata(prova, cfg) or cartella is None:
            continue
        try:
            esito = modulo.analizza_prova(cartella)
        except Exception as errore:  # una cartella rovinata non deve fermare le altre
            avvisi.append(f"{prova['prova']}: orologi non controllati ({type(errore).__name__}: {errore})")
            continue
        riga = {chiave: esito.get(chiave, "") for chiave in ("scarto_ms", "incertezza_ms", "deriva_us_s", "giudizio")}
        righe.append({"prova": prova["prova"], "scenario": prova["scenario"], **riga})
        if any(parola in str(riga["giudizio"]) for parola in _PROBLEMI_OROLOGI):
            avvisi.append(f"{prova['prova']}: orologi: {riga['giudizio']}")
    return righe


def _carica(percorso: Path) -> ModuleType:
    """Carica un modulo da un file di un'altra cartella (senza toccare sys.path)."""
    if percorso.stem in sys.modules:
        return sys.modules[percorso.stem]
    specifica = importlib.util.spec_from_file_location(percorso.stem, percorso)
    if specifica is None or specifica.loader is None:
        raise ImportError(f"modulo non trovato: {percorso}")
    modulo = importlib.util.module_from_spec(specifica)
    sys.modules[percorso.stem] = modulo          # le dataclass del modulo lo cercano qui mentre si carica
    try:
        specifica.loader.exec_module(modulo)
    except BaseException:
        del sys.modules[percorso.stem]
        raise
    return modulo


def _cartella_pc(registrata: Optional[str], paziente: Path) -> Optional[Path]:
    """La cartella del PC di una prova; se è stata spostata, la si cerca per nome in --paziente."""
    if not registrata:
        return None
    if Path(registrata).is_dir():
        return Path(registrata)
    alternativa = Path(paziente) / PureWindowsPath(registrata).name
    return alternativa if alternativa.is_dir() else None


def _nome_prova(nome: str) -> str:
    """normale_01_gateway_20261103_141137 (non valida: ...) → normale_01 (non valida: ...)."""
    return _CARTELLA_RISULTATI.sub("", nome, count=1)


def _usata(prova: Dict[str, Any], cfg: ConfigReport) -> bool:
    return not prova.get("esclusione") or (cfg.includi_tutte and bool(prova.get("risultati")))


def _testo_netem(netem: NetemProva, scheda: str) -> str:
    return descrivi_prova(netem, scheda)


def _numero(testo: Optional[str]) -> Optional[float]:
    try:
        return float(testo) if testo not in (None, "") else None
    except ValueError:
        return None


def _passo(avvisi: List[str], nome: str, funzione: Callable[[], T]) -> Optional[T]:
    """Un passo del report: se non riesce, lo si scrive in "Da controllare" e si va avanti."""
    try:
        return funzione()
    except Exception as errore:  # un passo che non riesce non deve fermare il report
        logger.error("Passo '%s' non riuscito: %s: %s", ascii_terminale(nome), type(errore).__name__,
                     ascii_terminale(str(errore)))
        avvisi.append(f"passo «{nome}» non riuscito: {type(errore).__name__}: {errore}")
        return None


def _stampa(dati: Dict[str, Any], cartella: Path) -> None:
    for scenario in dati["scenari"]:
        totale = scenario["misure"]["totale_mano"]
        logger.info("%s: %d prove usate, netem %s / %s, t1-t11 mediana %s ms", ascii_terminale(scenario["nome"]),
                    len(scenario["prove_usate"]), *(ascii_terminale(scenario["netem"][s]) for s in SCHEDE),
                    "n/d" if totale["mediana_ms"] is None else totale["mediana_ms"])
    for riga in dati["controlli"]:
        logger.info("controllo netem %s, %s: %s", ascii_terminale(riga["scenario"]), riga["chiave"], riga["esito"])
    for avviso in dati["avvisi"]:
        logger.warning("DA CONTROLLARE - %s", ascii_terminale(avviso))
    logger.info("Report scritto: %s", cartella / FILE_MD)


def da_riga_di_comando(argv: Optional[Sequence[str]] = None) -> ConfigReport:
    """Legge i parametri dalla riga di comando."""
    base = ConfigReport.__dataclass_fields__
    parser = argparse.ArgumentParser(description="Report finale di una giornata di misure con netem")
    parser.add_argument("--data", required=True, help="il giorno delle prove, AAAAMMGG")
    parser.add_argument("--catture", type=Path, default=base["catture"].default,
                        help="cartella con le catture copiate dal gateway (default: %(default)s)")
    parser.add_argument("--paziente", type=Path, default=base["paziente"].default,
                        help="cartella con le misure copiate dal PC paziente (default: %(default)s)")
    parser.add_argument("--uscita", type=Path, help="dove scrivere (default: misure\\report_netem_<data>_<data_ora>)")
    parser.add_argument("--note", default="", help="testo libero per il report, es. \"visore DIRETTA, videocamera esterna\"")
    parser.add_argument("--includi-tutte", action="store_true", help="usa anche le prove che non valgono")
    parser.add_argument("--porta", type=int, default=PORTA_PREDEFINITA,
                        help="porta dell'app sul server (default: %(default)s)")
    parser.add_argument("--porta-orologio", type=int, default=PORTA_OROLOGIO,
                        help="porta dei PING degli orologi sul server; 0 = solo --porta (default: %(default)s)")
    parser.add_argument("--server", type=Path, action="append",
                        help="cartella con le misure del server IA (si può ripetere; default: le cartelle misure di "
                             "SERVER IA e SERVER IA GPU)")
    parser.add_argument("--senza-pdf", action="store_true", help="non fare il PDF")
    parser.add_argument("--python-pdf", type=Path, default=PYTHON_PDF,
                        help="un Python con reportlab per il PDF, se questo non lo ha (default: %(default)s)")
    args = parser.parse_args(argv)
    try:
        return ConfigReport(args.data, args.catture, args.paziente, args.uscita, args.note, args.includi_tutte,
                            args.porta, args.porta_orologio or None, not args.senza_pdf, args.python_pdf,
                            tuple(args.server) if args.server else SERVER_MISURE)
    except ValueError as errore:
        parser.error(str(errore))
        raise  # parser.error esce dal programma: qui non si arriva mai


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Punto di ingresso da riga di comando."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    logging.getLogger("gateway").setLevel(logging.WARNING)      # di ogni prova si vedono solo gli avvisi
    cfg = da_riga_di_comando(argv)
    try:
        crea_report(cfg)
    except (OSError, RuntimeError) as errore:
        logger.error("Report non scritto: %s", ascii_terminale(str(errore)))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
