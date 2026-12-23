"""
GRAFICI_PUNTO3.PY - I grafici del punto 3 del prof (§3.5), per tabella_punto3.py
================================================================================
- grafico_punto3_rtt.png: latenza percepita in funzione dell'RTT aggiunto (profili 01-05), TCP contro SRT;
- grafico_punto3_disturbi.png: la stessa latenza con jitter, perdita casuale, perdita a raffica e banda, quattro
  pannelli (scala logaritmica: con la perdita TCP arriva a secondi, SRT resta sotto 200 ms);
- grafico_punto3_immagini.png: immagini al secondo inviate dal PC per profilo, TCP contro SRT.

Punto = mediana sulle immagini delle due prove insieme (report_netem.py); barretta = p95. Le fasce del prof sono
sfondi con il loro nome. Colori: TCP blu e SRT arancio, gli stessi del report (tavolozza controllata con
validate_palette.js della skill dataviz: tutti i controlli superati); ogni serie ha anche un suo simbolo e il nome
scritto accanto, così non si distinguono solo per il colore. matplotlib è facoltativo: senza, niente grafici.
"""

from __future__ import annotations

import importlib
import logging
from pathlib import Path
from typing import Any, Callable, Dict, List, Sequence, Tuple

from grafici_report import (ASSE, DPI, GRIGLIA, INCHIOSTRO, LARGHEZZA_IN, MUTO, SECONDARIO, SERIE, SUPERFICIE,
                            _stile)
from latenza_percepita import FASCE

logger = logging.getLogger("grafici_punto3")

FILE_RTT = "grafico_punto3_rtt.png"
FILE_DISTURBI = "grafico_punto3_disturbi.png"
FILE_IMMAGINI = "grafico_punto3_immagini.png"
COLORI = {"TCP": SERIE[0], "SRT": SERIE[1]}
SIMBOLI = {"TCP": "o", "SRT": "s"}
PROFILI_RTT = ("01", "02", "03", "04", "05")
BREVI = {"01": "nessuno", "02": "5 ms", "03": "10 ms", "04": "25 ms", "05": "50 ms", "06": "25±5", "07": "25±10",
         "08": "25±20", "09": "0,1 %", "10": "0,5 %", "11": "1 %", "12": "2 %", "13": "GE\n2,35 %",
         "14": "GE\n6,45 %", "15": "20\nMbit/s", "16": "10\nMbit/s", "17": "8\nMbit/s", "18": "25±10\n1 %"}
# pannello: titolo, etichetta dell'asse x, (profilo, etichetta del punto); tutti con 25 ms per verso
PANNELLI: Tuple[Tuple[str, str, Tuple[Tuple[str, str], ...]], ...] = (
    ("Jitter", "jitter per verso, distribuzione normale (ms)", (("04", "0"), ("06", "5"), ("07", "10"), ("08", "20"))),
    ("Perdita casuale", "perdita impostata per verso (%)",
     (("04", "0"), ("09", "0,1"), ("10", "0,5"), ("11", "1"), ("12", "2"))),
    ("Perdita a raffica (Gilbert-Elliott)", "perdita media per verso (%)",
     (("04", "0"), ("13", "2,35"), ("14", "6,45"))),
    ("Banda", "banda del collo di bottiglia (Mbit/s)",
     (("04", "nessun\nlimite"), ("15", "20"), ("16", "10"), ("17", "8"))),
)
TACCHE_LOG = (20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000)    # 150 è la riga tratteggiata delle fasce


def disegna_punto3(cartella: Path, righe: Sequence[Dict[str, Any]]) -> List[Tuple[str, str]]:
    """(file PNG scritto, didascalia) per ogni grafico riuscito; uno che non riesce non ferma gli altri."""
    try:
        matplotlib = importlib.import_module("matplotlib")
        matplotlib.use("Agg")
        plt = importlib.import_module("matplotlib.pyplot")
    except ImportError:
        logger.warning("matplotlib non è installato: niente grafici del punto 3")
        return []
    _stile(plt)
    indice = {(r["profilo"], r["trasporto"]): r for r in righe}
    lavori: Sequence[Tuple[str, str, Callable[[Any, Path, Dict[Tuple[str, str], Dict[str, Any]]], bool]]] = (
        (FILE_RTT, "Latenza percepita in funzione dell'RTT aggiunto (profili 01-05): punto = mediana, "
                   "barretta = p95, sfondi = fasce del prof.", _rtt),
        (FILE_DISTURBI, "Latenza percepita con jitter, perdita e banda (25 ms per verso; scala logaritmica): "
                        "punto = mediana, barretta = p95. Il profilo 18 (jitter e perdita insieme) è solo in tabella.",
         _disturbi),
        (FILE_IMMAGINI, "Immagini al secondo inviate dal PC, per profilo: barra = media delle due prove, "
                        "trattini = le due prove.", _immagini),
    )
    scritti = []
    for nome, didascalia, funzione in lavori:
        try:
            if funzione(plt, Path(cartella) / nome, indice):
                scritti.append((nome, didascalia))
        except (ValueError, TypeError, KeyError, OSError) as errore:
            logger.warning("grafico %s non riuscito: %s", nome, errore)
        finally:
            plt.close("all")
    return scritti


def _rtt(plt: Any, percorso: Path, indice: Dict[Tuple[str, str], Dict[str, Any]]) -> bool:
    figura, asse = plt.subplots(figsize=(LARGHEZZA_IN, 3.4))
    massimo = 0.0
    for trasporto in ("TCP", "SRT"):
        punti = [(indice[(p, trasporto)]["rtt_aggiunto_ms"], indice[(p, trasporto)]["latenza"])
                 for p in PROFILI_RTT if (indice.get((p, trasporto)) or {}).get("latenza")]
        if not punti:
            continue
        x = [rtt for rtt, _ in punti]
        mediane = [lat["mediana_ms"] for _, lat in punti]
        p95 = [lat["p95_ms"] or lat["mediana_ms"] for _, lat in punti]
        massimo = max(massimo, *p95)
        _serie(asse, trasporto, x, mediane, p95, [bool(lat.get("da_prove_singole")) for _, lat in punti])
        asse.annotate(trasporto, (x[-1], mediane[-1]), xytext=(8, 0), textcoords="offset points", va="center",
                      fontsize=8, fontweight="bold", color=INCHIOSTRO)
    if massimo == 0:
        plt.close(figura)
        return False
    limite = max(160.0, massimo * 1.1)
    _fasce(asse, limite)
    asse.set_ylim(0, limite)
    asse.set_xlim(-4, 112)
    asse.set_xticks([0, 10, 20, 50, 100])
    asse.set_xlabel("RTT aggiunto da netem (ms): il doppio del ritardo per verso")
    asse.set_ylabel("latenza percepita (ms)")
    asse.set_title("Latenza percepita in funzione dell'RTT aggiunto, TCP contro SRT", loc="left")
    asse.grid(axis="y", color=GRIGLIA, linewidth=0.6, zorder=0)
    asse.legend(loc="upper left", fontsize=7)
    figura.tight_layout()
    figura.savefig(percorso, dpi=DPI)
    return True


def _disturbi(plt: Any, percorso: Path, indice: Dict[Tuple[str, str], Dict[str, Any]]) -> bool:
    figura, assi = plt.subplots(2, 2, figsize=(LARGHEZZA_IN, 5.6))
    valori = [lat[k] for r in indice.values() for lat in [r.get("latenza")] if lat
              for k in ("mediana_ms", "p95_ms") if lat.get(k)]
    if not valori:
        plt.close(figura)
        return False
    basso, alto = max(10.0, min(valori) * 0.7), max(valori) * 1.4
    for asse, (titolo, etichetta_x, punti) in zip(assi.flat, PANNELLI):
        for trasporto in ("TCP", "SRT"):
            presenti = [(i, (indice.get((p, trasporto)) or {}).get("latenza")) for i, (p, _) in enumerate(punti)]
            presenti = [(i, lat) for i, lat in presenti if lat]
            if presenti:
                _serie(asse, trasporto, [i for i, _ in presenti], [lat["mediana_ms"] for _, lat in presenti],
                       [lat["p95_ms"] or lat["mediana_ms"] for _, lat in presenti],
                       [bool(lat.get("da_prove_singole")) for _, lat in presenti])
        asse.set_yscale("log")
        asse.set_ylim(basso, alto)
        tacche = [t for t in TACCHE_LOG if basso <= t <= alto]
        asse.set_yticks(tacche, [str(t) for t in tacche])
        asse.minorticks_off()
        _fasce(asse, alto, scritte=asse in (assi.flat[1], assi.flat[3]))
        asse.set_xticks(range(len(punti)), [etichetta for _, etichetta in punti])
        asse.set_xlim(-0.5, len(punti) - 0.5)
        asse.set_xlabel(etichetta_x, fontsize=7)
        asse.set_title(titolo, loc="left")
        asse.grid(axis="y", color=GRIGLIA, linewidth=0.6, zorder=0)
        asse.tick_params(length=0)
    assi.flat[0].set_ylabel("latenza percepita (ms)")
    assi.flat[2].set_ylabel("latenza percepita (ms)")
    voci: Dict[str, Any] = {}
    for asse in assi.flat:                          # la legenda una volta sola, con tutte le voci dei pannelli
        for gestore, nome in zip(*asse.get_legend_handles_labels()):
            voci.setdefault(nome, gestore)
    figura.legend(list(voci.values()), list(voci), loc="lower center", ncol=3, fontsize=6.5)
    figura.suptitle("Latenza percepita con i disturbi di rete (25 ms per verso in tutti i profili)", x=0.01,
                    ha="left", fontsize=9, fontweight="bold", color=INCHIOSTRO)
    figura.tight_layout(rect=(0, 0.04, 1, 0.97))
    figura.savefig(percorso, dpi=DPI)
    return True


def _immagini(plt: Any, percorso: Path, indice: Dict[Tuple[str, str], Dict[str, Any]]) -> bool:
    profili = sorted({p for p, _ in indice})
    if not profili:
        return False
    figura, asse = plt.subplots(figsize=(LARGHEZZA_IN, 3.2))
    larghezza = 0.38
    for spostamento, trasporto in ((-larghezza / 2, "TCP"), (larghezza / 2, "SRT")):
        nella_legenda = False
        for i, profilo in enumerate(profili):
            prove = [p.get("img_s") for p in (indice.get((profilo, trasporto)) or {}).get("prove", [])
                     if p.get("img_s") is not None]
            if not prove:
                continue
            media = sum(prove) / len(prove)
            asse.bar(i + spostamento, media, larghezza * 0.92, color=COLORI[trasporto], edgecolor=SUPERFICIE,
                     linewidth=0.8, zorder=2, label=None if nella_legenda else trasporto)
            nella_legenda = True
            asse.hlines(prove, i + spostamento - larghezza * 0.3, i + spostamento + larghezza * 0.3,
                        color=INCHIOSTRO, linewidth=0.9, zorder=3)
    asse.axhline(30, color=MUTO, linewidth=0.7, linestyle="--", zorder=1)
    asse.text(len(profili) - 0.45, 30.6, "30 img/s della videocamera", ha="right", fontsize=6.5, color=SECONDARIO)
    asse.set_xticks(range(len(profili)), [f"{p}\n{BREVI.get(p, '')}" for p in profili], fontsize=6)
    asse.set_xlim(-0.6, len(profili) - 0.4)
    asse.set_ylim(0, 36)
    asse.set_yticks(range(0, 31, 5))
    asse.set_ylabel("immagini al secondo")
    asse.set_title("Immagini al secondo inviate dal PC, per profilo", loc="left")
    asse.grid(axis="y", color=GRIGLIA, linewidth=0.6, zorder=0)
    asse.tick_params(axis="x", length=0)
    asse.legend(loc="upper left", fontsize=7, ncol=2)
    figura.tight_layout()
    figura.savefig(percorso, dpi=DPI)
    return True


def _serie(asse: Any, trasporto: str, x: Sequence[float], mediane: Sequence[float], p95: Sequence[float],
           singole: Sequence[bool] = ()) -> None:
    """Linea delle mediane con il simbolo della serie, barretta fino al p95. Simbolo vuoto = valore dalle singole
    prove (il report le aveva escluse tutte, vedi tabella_punto3._latenza_singole)."""
    colore = COLORI[trasporto]
    asse.plot(x, mediane, color=colore, linewidth=1.6, marker=SIMBOLI[trasporto], markersize=6,
              markeredgecolor=SUPERFICIE, markeredgewidth=1.2, label=f"{trasporto}: mediana (barretta: p95)",
              zorder=3)
    vuoti = [(xi, yi) for xi, yi, vuoto in zip(x, mediane, singole) if vuoto]
    if vuoti:
        asse.plot([v[0] for v in vuoti], [v[1] for v in vuoti], linestyle="none", marker=SIMBOLI[trasporto],
                  markersize=6, markerfacecolor=SUPERFICIE, markeredgecolor=colore, markeredgewidth=1.4, zorder=4,
                  label=f"{trasporto}: prove finite prima (simbolo vuoto)")
    asse.vlines(x, mediane, p95, color=colore, linewidth=1.0, zorder=2)
    asse.hlines(p95, [v - _mezza_tacca(x) for v in x], [v + _mezza_tacca(x) for v in x], color=colore,
                linewidth=1.0, zorder=2)


def _mezza_tacca(x: Sequence[float]) -> float:
    ampiezza = (max(x) - min(x)) if len(x) > 1 else 1.0
    return max(ampiezza * 0.012, 0.06)


def _fasce(asse: Any, limite: float, scritte: bool = True) -> None:
    """Le fasce del prof come sfondi orizzontali, con il nome a destra."""
    sotto = 0.0
    for tetto, nome, colore in FASCE:
        fino = min(tetto, limite)
        if fino > sotto:
            asse.axhspan(sotto, fino, color=colore, alpha=0.10, linewidth=0, zorder=0)
            if scritte:
                asse.text(1.0, _centro(asse, sotto, fino), f" {nome}", transform=asse.get_yaxis_transform(),
                          ha="left", va="center", fontsize=6, color=SECONDARIO, clip_on=False)
        if tetto < limite:
            asse.axhline(tetto, color=ASSE, linewidth=0.6, linestyle="--", zorder=1)
        sotto = fino


def _centro(asse: Any, sotto: float, sopra: float) -> float:
    if asse.get_yscale() == "log":
        sotto = max(sotto, asse.get_ylim()[0])
        return (sotto * sopra) ** 0.5
    return (sotto + sopra) / 2
