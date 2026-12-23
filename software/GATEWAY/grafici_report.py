"""
GRAFICI_REPORT.PY - I grafici del report di report_netem.py (PNG, con matplotlib)
================================================================================
- grafico_latenza_percepita.png: t1 → MANO arrivata nel visore, sulle fasce del prof (50, 100, 150 ms);
- grafico_barre_tempi.png: per scenario, la mediana dei tempi principali (barra) e il 95° percentile
  (barretta): t1 → t11, t1 → mano applicata nel visore, t1 → t12, rete + gateway;
- grafico_barre_impilate.png: per scenario, i tratti della catena uno dopo l'altro, per l'anello della
  grafica (MANO, fino al visore) e per quello della rete neurale (GIUDIZIO). I tratti tra due macchine
  sono stime (metà del giro, a righe nella legenda); si usa la media, così i pezzi sommati danno la media
  del totale;
- schema_punti_misura.png: dove si prendono t1-t12, dove agisce netem, la connessione dei PING;
- grafico_server.png: dentro il server, per scenario (configurazioni a confronto): attesa, decodifica,
  MediaPipe, scena (MANO) e attesa + LSTM (GIUDIZIO);
- grafico_controllo_netem.png: crescita misurata e attesa con netem (scenari senza perdita).

Gli scenari con perdita (centinaia di ms) vanno in un pannello a parte, con la loro scala.
Colori: tavolozza categoriale controllata (validate_palette.js della skill dataviz, contrasto basso per
acqua, giallo e magenta: i numeri sono anche nelle tabelle del report). matplotlib è facoltativo.
"""

from __future__ import annotations

import importlib
import logging
import statistics
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from latenza_percepita import FASCE, FILE_LATENZA
from schema_misure import disegna_schema

logger = logging.getLogger("grafici")

FILE_SCHEMA = "schema_punti_misura.png"
FILE_BARRE = "grafico_barre_tempi.png"
FILE_IMPILATE = "grafico_barre_impilate.png"
FILE_NETEM = "grafico_controllo_netem.png"
FILE_SERVER = "grafico_server.png"
SUPERFICIE, INCHIOSTRO, SECONDARIO, MUTO = "#fcfcfb", "#0b0b0b", "#52514e", "#898781"
GRIGLIA, ASSE = "#e1e0d9", "#c3c2b7"
SERIE = ("#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4")      # blu, arancio, acqua, giallo, magenta
DPI = 200
LARGHEZZA_IN = 7.2                                                   # 18 cm: la pagina A4 del PDF

MISURE_BARRE = (
    ("totale_mano", "grafica: immagine → MANO al PC (t1 → t11)"),
    ("visore_applicata", "grafica: immagine → mano applicata nel visore (stima)"),
    ("totale_giudizio", "rete neurale: immagine → GIUDIZIO al PC (t1 → t12)"),
    ("rete_gateway", "rete + gateway: (t11 − t1) − (t5 − t4)"),
)


@dataclass(frozen=True)
class Tratto:
    """Un pezzo della catena nelle barre impilate: media di una colonna (× fattore, − la media di `meno`)."""

    etichetta: str
    gruppo: str
    colonna: str
    fattore: float = 1.0
    meno: str = ""


GRUPPI = {      # gruppo → (legenda, colore, stima?) nell'ordine della legenda
    "server": ("server (esatto)", SERIE[0], False),
    "rete_server": ("rete GW ↔ server (stima: metà del giro)", SERIE[1], True),
    "gw": ("dentro il GW, con netem (esatto)", SERIE[2], False),
    "rete_pc": ("rete lato PC: PC ↔ GW, o PC ↔ server senza GW (stima: metà del giro)", SERIE[3], True),
    "visore": ("PC → visore, mano applicata (stima)", SERIE[4], True),
    # video su SRT (06/11): il giro PC ↔ server non si divide a metà, i due versi hanno buffer diversi (es. 170 e 20 ms)
    "rete_srt": ("rete PC ↔ server con SRT (esatto, intero)", "#a86f00", False),
}


def gruppi_usati(scenari: Sequence[Dict[str, Any]]) -> List[str]:
    """I gruppi delle barre impilate che compaiono davvero negli scenari, nell'ordine di GRUPPI (per le legende)."""
    usati = {t["gruppo"] for s in scenari for righe in (s.get("scomposizione") or {}).values() for t in righe
             if t.get("media_ms")}
    return [g for g in GRUPPI if g in usati]
TRATTI = {
    "grafica": (
        Tratto("t1 → t2  PC → GW", "rete_pc", "frame.rete_lato_paziente_us", 0.5),
        Tratto("t2 → t3  dentro il GW", "gw", "frame.gateway_andata_us"),
        Tratto("t3 → t4  GW → server", "rete_server", "frame.rete_lato_server_us", 0.5),
        Tratto("t4 → t5  server", "server", "frame.server_us"),
        Tratto("t5 → t7  server → GW", "rete_server", "frame.rete_lato_server_us", 0.5),
        Tratto("t7 → t9  dentro il GW", "gw", "frame.gateway_ritorno_us"),
        Tratto("t9 → t11  GW → PC", "rete_pc", "frame.rete_lato_paziente_us", 0.5),
        Tratto("t11 → mano applicata nel visore", "visore", "visore.stima_mostrato_us", meno="frame.totale_us"),
    ),
    "rete_neurale": (
        Tratto("t1 → t2  PC → GW", "rete_pc", "giudizi.rete_lato_paziente_us", 0.5),
        Tratto("t2 → t3  dentro il GW", "gw", "giudizi.gateway_andata_us"),
        Tratto("t3 → t4  GW → server", "rete_server", "giudizi.rete_lato_server_us", 0.5),
        Tratto("t4 → t6  server", "server", "giudizi.server_us"),
        Tratto("t6 → t8  server → GW", "rete_server", "giudizi.rete_lato_server_us", 0.5),
        Tratto("t8 → t10  dentro il GW", "gw", "giudizi.gateway_ritorno_us"),
        Tratto("t10 → t12  GW → PC", "rete_pc", "giudizi.rete_lato_paziente_us", 0.5),
    ),
}
TITOLI_ANELLI = {"grafica": "Anello GRAFICA: immagine → MANO al PC → visore",
                 "rete_neurale": "Anello RETE NEURALE: immagine → GIUDIZIO al PC (t1 → t12)"}
TITOLI_BREVI = {"grafica": "GRAFICA: t1 → t11 → visore", "rete_neurale": "RETE NEURALE: t1 → t12"}


def scomposizione(valori: Dict[str, List[float]], quali: Optional[Dict[str, Sequence[Tratto]]] = None
                  ) -> Dict[str, List[Dict[str, Any]]]:
    """anello → tratti con la media in ms (None se mancano i valori); quali: i tratti (default TRATTI, con il GW)."""
    medie = {colonna: statistics.fmean(lista) / 1000 for colonna, lista in valori.items() if lista}
    risultato: Dict[str, List[Dict[str, Any]]] = {}
    for anello, tratti in (quali or TRATTI).items():
        righe = []
        for tratto in tratti:
            media = medie.get(tratto.colonna)
            if media is not None and tratto.meno:
                media = media - medie[tratto.meno] if tratto.meno in medie else None
            righe.append({"tratto": tratto.etichetta, "gruppo": tratto.gruppo, "stima": GRUPPI[tratto.gruppo][2],
                          "media_ms": None if media is None else round(media * tratto.fattore, 3)})
        risultato[anello] = righe
    return risultato


def con_perdita(scenario: Dict[str, Any]) -> bool:
    """Lo scenario ha un netem con perdita (va nel pannello a parte)."""
    return any((scenario.get("perdita") or {}).get("impostata_pct", {}).values())


def disegna_grafici(cartella: Path, dati: Dict[str, Any]) -> Tuple[List[str], Optional[str]]:
    """(file PNG scritti, nota su quelli mancanti). Un grafico che non riesce non ferma gli altri."""
    try:    # facoltativo: la cartella GATEWAY usa solo la libreria standard (gira anche sul gateway)
        matplotlib = importlib.import_module("matplotlib")
        matplotlib.use("Agg")
        plt = importlib.import_module("matplotlib.pyplot")
    except ImportError:
        return [], "matplotlib non è installato: niente grafici"
    _stile(plt)
    scritti, note = [], []
    lavori: Sequence[Tuple[str, Callable[[Any, Path, Dict[str, Any]], bool]]] = (
        (FILE_SCHEMA, lambda p, f, d: disegna_schema(p, f, _colori_schema())), (FILE_LATENZA, _latenza),
        (FILE_BARRE, _barre_tempi), (FILE_IMPILATE, _barre_impilate), (FILE_SERVER, _server),
        (FILE_NETEM, _controllo_netem))
    for nome, funzione in lavori:
        try:
            if funzione(plt, Path(cartella) / nome, dati):
                scritti.append(nome)
        except Exception as errore:  # un grafico rotto non deve fermare il report
            logger.error("Grafico %s non riuscito: %s: %s", nome, type(errore).__name__, errore)
            note.append(f"{nome} non riuscito ({type(errore).__name__}: {errore})")
        finally:
            plt.close("all")
    return scritti, "; ".join(note) or (None if scritti else "nessun dato da disegnare")


def _stile(plt: Any) -> None:
    disponibili = {f.name for f in importlib.import_module("matplotlib.font_manager").fontManager.ttflist}
    plt.rcParams.update({
        "font.family": "Arial" if "Arial" in disponibili else "DejaVu Sans", "font.size": 8,
        "axes.edgecolor": ASSE, "axes.labelcolor": SECONDARIO, "axes.titlesize": 9, "axes.titleweight": "bold",
        "axes.titlecolor": INCHIOSTRO, "xtick.color": SECONDARIO, "ytick.color": SECONDARIO,
        "axes.facecolor": SUPERFICIE, "figure.facecolor": SUPERFICIE, "savefig.facecolor": SUPERFICIE,
        "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
        "hatch.linewidth": 0.7, "hatch.color": SUPERFICIE,
    })


def _colori_schema() -> Dict[str, str]:
    return {"superficie": SUPERFICIE, "inchiostro": INCHIOSTRO, "secondario": SECONDARIO, "muto": MUTO,
            "bordo": ASSE, "frame": SERIE[0], "ritorno": SERIE[2], "netem": SERIE[3], "visore": SERIE[4]}


def _pannelli(scenari: Sequence[Dict[str, Any]]) -> List[Tuple[str, List[Dict[str, Any]]]]:
    """[(titolo, scenari)]: senza perdita e, a parte, con perdita (solo i gruppi non vuoti)."""
    senza = [s for s in scenari if not con_perdita(s)]
    con = [s for s in scenari if con_perdita(s)]
    if not con:
        return [("", senza)] if senza else []
    return [p for p in (("Senza perdita", senza), ("Con perdita (scala a parte)", con)) if p[1]]


def etichetta_barra(chiave: str, etichetta: str, scenari: Sequence[Dict[str, Any]]) -> str:
    """L'etichetta di una misura nel grafico a barre: senza il GW in nessuno scenario la rete è solo PC ↔ server."""
    if chiave == "rete_gateway" and scenari and all(s.get("solo_pc") for s in scenari):
        return "rete PC ↔ server: (t11 − t1) − (t5 − t4)"
    return etichetta


def _barre_tempi(plt: Any, percorso: Path, dati: Dict[str, Any]) -> bool:
    scenari = [s for s in dati["scenari"] if any(s["misure"][k]["mediana_ms"] is not None for k, _ in MISURE_BARRE)]
    pannelli = _pannelli(scenari)
    if not pannelli:
        return False
    figura, assi = plt.subplots(1, len(pannelli), figsize=(LARGHEZZA_IN, 3.6), squeeze=False,
                                gridspec_kw={"width_ratios": [max(len(p[1]), 1.5) for p in pannelli]})
    larghezza = 0.8 / len(MISURE_BARRE)
    for asse, (titolo, gruppo) in zip(assi[0], pannelli):
        for indice, (chiave, etichetta) in enumerate(MISURE_BARRE):
            etichetta = etichetta_barra(chiave, etichetta, scenari)
            posizioni, mediane, sopra = [], [], []
            for numero, scenario in enumerate(gruppo):
                statistica = scenario["misure"][chiave]
                if statistica["mediana_ms"] is None:
                    continue
                posizioni.append(numero - 0.4 + larghezza * (indice + 0.5))
                mediane.append(statistica["mediana_ms"])
                sopra.append(max((statistica["p95_ms"] or statistica["mediana_ms"]) - statistica["mediana_ms"], 0))
            asse.bar(posizioni, mediane, larghezza, color=SERIE[indice], edgecolor=SUPERFICIE, linewidth=0.8,
                     label=etichetta, zorder=2)
            cime = [m + s for m, s in zip(mediane, sopra)]          # barretta: dalla mediana al 95° percentile
            asse.vlines(posizioni, mediane, cime, color=SECONDARIO, linewidth=0.8, zorder=3)
            asse.hlines(cime, [p - larghezza * 0.2 for p in posizioni], [p + larghezza * 0.2 for p in posizioni],
                        color=SECONDARIO, linewidth=0.8, zorder=3)
        _assi_categorie(asse, [s["nome"] for s in gruppo], verticale=True)
        asse.set_title(titolo, loc="left")
    assi[0][0].set_ylabel("ms (barra: mediana, barretta: 95° percentile)")
    maniglie, etichette = assi[0][0].get_legend_handles_labels()
    figura.legend(maniglie, etichette, loc="upper left", ncol=2, bbox_to_anchor=(0.01, 1.0), fontsize=7.5)
    figura.tight_layout(rect=(0, 0, 1, 0.86))
    figura.savefig(percorso, dpi=DPI)
    return True


def _barre_impilate(plt: Any, percorso: Path, dati: Dict[str, Any]) -> bool:
    scenari = [s for s in dati["scenari"] if any(t["media_ms"] for righe in (s.get("scomposizione") or {}).values()
                                                 for t in righe)]
    pannelli = _pannelli(scenari)
    if not pannelli:
        return False
    altezza = 1.0 + 0.32 * max(len(p[1]) for p in pannelli) * 2
    figura, assi = plt.subplots(2, len(pannelli), figsize=(LARGHEZZA_IN, max(altezza, 3.6)), squeeze=False,
                                sharex="col", gridspec_kw={"width_ratios": [1.6 if p[0].startswith("Senza") else 1
                                                                            for p in pannelli]})
    for colonna, (titolo, gruppo) in enumerate(pannelli):
        for riga, anello in enumerate(TRATTI):
            asse = assi[riga][colonna]
            nomi = [s["nome"] for s in gruppo]
            for numero, scenario in enumerate(gruppo):
                sinistra = 0.0
                for tratto in (scenario.get("scomposizione") or {}).get(anello, []):
                    valore = max(tratto["media_ms"] or 0.0, 0.0)
                    legenda, colore, stima = GRUPPI[tratto["gruppo"]]
                    asse.barh(numero, valore, 0.62, left=sinistra, color=colore, edgecolor=SUPERFICIE,
                              linewidth=0.6, hatch="////" if stima else None, zorder=2)
                    sinistra += valore
                if sinistra:
                    asse.text(sinistra, numero, f"  {_virgola(sinistra)} ms", va="center", fontsize=7,
                              color=SECONDARIO)
            _assi_categorie(asse, nomi, verticale=False)
            asse.margins(x=0.18)
            testo = TITOLI_BREVI[anello] + (f" — {titolo.lower()}" if titolo else "") if colonna == 0 else titolo
            asse.set_title(testo, loc="left", fontsize=8.5)
        assi[-1][colonna].set_xlabel("ms (media di ogni tratto: la somma è la media del totale)" if colonna == 0
                                     else "ms (media)")
    usati = gruppi_usati(scenari)
    maniglie = [plt.Rectangle((0, 0), 1, 1, facecolor=GRUPPI[g][1], edgecolor=SUPERFICIE,
                              hatch="////" if GRUPPI[g][2] else None) for g in usati]
    figura.legend(maniglie, [GRUPPI[g][0] for g in usati], loc="upper left", ncol=2 if len(usati) <= 4 else 3,
                  bbox_to_anchor=(0.01, 1.0), fontsize=7)
    figura.tight_layout(rect=(0, 0, 1, 0.90))
    figura.savefig(percorso, dpi=DPI)
    return True


def _latenza(plt: Any, percorso: Path, dati: Dict[str, Any]) -> bool:
    """Latenza percepita (t1 → MANO arrivata nel visore) per scenario, sulle fasce del prof.

    Barra = mediana, barretta = p95, rombo = mano applicata (mediana). Le fasce sono sfondi con i colori di stato
    (sempre con il loro nome scritto). Oltre 300 ms (perdita) la barra si taglia e si scrive il valore.
    """
    scenari = [s for s in dati["scenari"] if s["misure"].get("visore_arrivata", {}).get("mediana_ms") is not None]
    if not scenari:
        return False
    massimo = max((s["misure"]["visore_arrivata"].get("p95_ms") or 0.0) for s in scenari)
    limite = max(200.0, min(300.0, massimo * 1.08))
    figura, asse = plt.subplots(figsize=(LARGHEZZA_IN, 1.5 + 0.3 * len(scenari)))
    sotto = 0.0
    for tetto, nome, colore in FASCE:
        fino = min(tetto, limite)
        asse.axvspan(sotto, fino, color=colore, alpha=0.13, linewidth=0, zorder=0)
        asse.text((sotto + fino) / 2, -0.62, nome.replace("sempre più ", "sempre più\n"), ha="center", va="center",
                  fontsize=6.5, color=SECONDARIO, linespacing=1.0)
        if tetto < limite:
            asse.axvline(tetto, color=MUTO, linewidth=0.7, linestyle="--", zorder=1)
        sotto = fino
    for numero, scenario in enumerate(scenari):
        arrivo, applicata = scenario["misure"]["visore_arrivata"], scenario["misure"].get("visore_applicata", {})
        mediana, p95 = arrivo["mediana_ms"], arrivo.get("p95_ms") or arrivo["mediana_ms"]
        asse.barh(numero, min(mediana, limite), 0.55, color=SERIE[0], edgecolor=SUPERFICIE, linewidth=0.6,
                  label="mano arrivata nel visore: mediana (barretta: p95)" if numero == 0 else None, zorder=2)
        if p95 > mediana and mediana < limite:
            asse.hlines(numero, mediana, min(p95, limite), color=SECONDARIO, linewidth=0.8, zorder=3)
            if p95 < limite:
                asse.vlines(p95, numero - 0.12, numero + 0.12, color=SECONDARIO, linewidth=0.8, zorder=3)
        if applicata.get("mediana_ms") is not None and applicata["mediana_ms"] < limite:
            asse.plot(applicata["mediana_ms"], numero, marker="D", markersize=4, color=INCHIOSTRO, linestyle="none",
                      label="mano applicata nel visore (mediana)" if numero == 0 else None, zorder=4)
        piu_lontano = max(mediana, p95, applicata.get("mediana_ms") or 0.0)
        if mediana >= limite or piu_lontano > limite - 25:      # dentro la barra, in bianco
            asse.text(min(mediana, limite) - 2, numero, f"{_virgola(mediana)} ms" + (" →" if mediana >= limite else ""),
                      va="center", ha="right", fontsize=7, color=SUPERFICIE, zorder=5)
        else:                                                   # dopo la barretta e il rombo
            asse.text(piu_lontano + 3, numero, f"{_virgola(mediana)} ms", va="center", ha="left", fontsize=7,
                      color=SECONDARIO, zorder=5)
    _assi_categorie(asse, [s["nome"] for s in scenari], verticale=False)
    asse.set_xlim(0, limite)
    asse.set_ylim(len(scenari) - 0.5, -1.0)
    asse.set_xlabel("ms, da t1 (il PC spedisce l'immagine) alla MANO arrivata nel visore (stima)")
    asse.set_title("Latenza percepita, sulle fasce del prof", loc="left")
    asse.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12 - 0.6 / max(len(scenari), 1)), ncol=2, fontsize=7)
    figura.tight_layout()
    figura.savefig(percorso, dpi=DPI, bbox_inches="tight")
    return True


def _server(plt: Any, percorso: Path, dati: Dict[str, Any]) -> bool:
    """Dentro il server, per scenario (media, ms): MANO = attesa + decodifica + MediaPipe + scena; GIUDIZIO =
    fino all'avvio della LSTM + LSTM. Colori controllati con validate_palette.js (ordine adiacente)."""
    scenari = [s for s in dati["scenari"] if ((s.get("server") or {}).get("medie_ms") or {}).get("mano")]
    if not scenari:
        return False
    pannelli = (("MANO pronta (t4 → t5)", (("attesa", "attesa in coda", SERIE[3]), ("decodifica", "decodifica JPEG",
                                                                                   SERIE[2]),
                                           ("mediapipe", "MediaPipe", SERIE[0]), ("scena", "ossa e scena", SERIE[1]))),
                ("GIUDIZIO pronto (t4 → t6)", (("prima_lstm", "fino all'avvio della LSTM", SERIE[0]),
                                               ("lstm", "LSTM", SERIE[4]))))
    figura, assi = plt.subplots(1, 2, figsize=(LARGHEZZA_IN, 1.4 + 0.3 * len(scenari)), sharey=True)
    for asse, (titolo, pezzi) in zip(assi, pannelli):
        for numero, scenario in enumerate(scenari):
            medie, sinistra = scenario["server"]["medie_ms"], 0.0
            for chiave, etichetta, colore in pezzi:
                valore = max(medie.get(chiave) or 0.0, 0.0)
                asse.barh(numero, valore, 0.62, left=sinistra, color=colore, edgecolor=SUPERFICIE, linewidth=0.6,
                          label=etichetta if numero == 0 else None, zorder=2)
                sinistra += valore
            totale = medie.get("mano" if titolo.startswith("MANO") else "giudizio")
            if totale:
                asse.text(sinistra, numero, f"  {_virgola(totale)} ms", va="center", fontsize=7, color=SECONDARIO)
        _assi_categorie(asse, [s["nome"] for s in scenari], verticale=False)
        asse.margins(x=0.2)
        asse.set_title(titolo, loc="left", fontsize=8.5)
        asse.set_xlabel("ms (media)")
        asse.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18 - 0.02 * len(scenari)), ncol=2, fontsize=7)
    if not assi[0].yaxis_inverted():        # asse y in comune: _assi_categorie lo ha girato due volte
        assi[0].invert_yaxis()
    figura.tight_layout()
    figura.savefig(percorso, dpi=DPI, bbox_inches="tight")
    return True


def _controllo_netem(plt: Any, percorso: Path, dati: Dict[str, Any]) -> bool:
    perdita = {s["nome"] for s in dati["scenari"] if con_perdita(s)}
    righe = [r for r in dati["controlli"] if r.get("tipo") == "ritardo" and r.get("crescita_ms") is not None
             and r["scenario"] not in perdita]
    if not righe:
        return False
    figura, asse = plt.subplots(figsize=(LARGHEZZA_IN, 3.2))
    posizioni = range(len(righe))
    asse.bar([p - 0.2 for p in posizioni], [r["atteso_ms"] for r in righe], 0.4, color=SERIE[0],
             edgecolor=SUPERFICIE, label="attesa (dal netem impostato)", zorder=2)
    asse.bar([p + 0.2 for p in posizioni], [r["crescita_ms"] for r in righe], 0.4, color=SERIE[1],
             edgecolor=SUPERFICIE, label="misurata (mediana − mediana del riferimento)", zorder=2)
    brevi = {"gateway_andata": "GW andata\nt2 → t3", "gateway_ritorno": "GW ritorno\nt7 → t9",
             "rete_gateway": "rete + GW"}
    _assi_categorie(asse, [f"{r['scenario']}\n{brevi.get(r['chiave'], r['chiave'])}" for r in righe], verticale=True,
                    ruota=False)
    asse.set_ylabel("crescita rispetto al riferimento (ms)")
    asse.set_title("Controllo di netem: crescita misurata e attesa (scenari con perdita: sezione 5)", loc="left")
    asse.legend(loc="upper left", fontsize=7.5)
    figura.tight_layout()
    figura.savefig(percorso, dpi=DPI)
    return True


def _assi_categorie(asse: Any, nomi: Sequence[str], verticale: bool, ruota: bool = True) -> None:
    """Categorie sull'asse, griglia leggera sull'altro asse."""
    posizioni = list(range(len(nomi)))
    if verticale:
        asse.set_xticks(posizioni, nomi, rotation=25 if ruota and len(nomi) > 3 else 0,
                        ha="right" if ruota and len(nomi) > 3 else "center")
        asse.grid(axis="y", color=GRIGLIA, linewidth=0.6, zorder=0)
        asse.set_xlim(-0.6, len(nomi) - 0.4)
    else:
        asse.set_yticks(posizioni, nomi)
        asse.invert_yaxis()
        asse.grid(axis="x", color=GRIGLIA, linewidth=0.6, zorder=0)
    asse.tick_params(length=0)


def _virgola(valore: float) -> str:
    return (f"{valore:.1f}" if valore < 100 else f"{valore:.0f}").replace(".", ",")
