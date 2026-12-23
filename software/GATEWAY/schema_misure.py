"""
SCHEMA_MISURE.PY - Lo schema dei punti di misura (immagine per il report)
========================================================================
Disegna con matplotlib la catena PC paziente → GW eno1 → GW ens1 → SERVER e ritorno, il visore, gli istanti
t1-t12, dove agisce netem (solo la connessione TCP della porta 8765, in uscita da ens1 e da eno1) e la
connessione dei PING degli orologi (porta 8766), che passa dal GW ma fuori da netem.

tcpdump registra i pacchetti in uscita dopo la coda di netem: il ritardo cade dentro t2 → t3 e t7 → t9.
Lo usa grafici_report.py (che sceglie i colori); non dipende dai dati della giornata.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Tuple

# coordinate in un foglio 100 × 62; righe orizzontali delle frecce
_ANDATA, _RITORNO, _PING = 41.0, 27.0, 12.5
_X_VISORE, _X_ZBOOK, _X_GW, _X_SERVER = (1.0, 13.0), (19.0, 33.0), (41.0, 71.0), (79.0, 99.0)
_ALTO, _BASSO = 52.0, 6.0
_PUNTO_R = 0.75


def disegna_schema(plt: Any, percorso: Path, colori: Dict[str, str]) -> bool:
    """Scrive lo schema in `percorso` (PNG); colori: superficie, inchiostro, secondario, muto, bordo, frame,
    ritorno, netem, visore."""
    figura = plt.figure(figsize=(7.2, 4.5))
    asse = figura.add_axes((0, 0, 1, 1))
    asse.set_xlim(0, 100)
    asse.set_ylim(0, 62)
    asse.axis("off")
    _scatole(plt, asse, colori)
    _netem(plt, asse, colori)
    _frecce(asse, colori)
    _istanti(plt, asse, colori)
    _testi(asse, colori)
    figura.savefig(percorso, dpi=200)
    return True


def _scatole(plt: Any, asse: Any, c: Dict[str, str]) -> None:
    scatole = (
        (_X_VISORE, "VISORE\nHoloLens 2", "cavo USB-C"),
        (_X_ZBOOK, "PC paziente", "10.66.1.1\nvideocamera USB"),
        (_X_GW, "GATEWAY (Linux)", "tcpdump su eno1 ed ens1"),
        (_X_SERVER, "SERVER IA", "10.66.2.2"),
    )
    for (sinistra, destra), titolo, sotto in scatole:
        asse.add_patch(plt.Rectangle((sinistra, _BASSO), destra - sinistra, _ALTO - _BASSO, facecolor="#f3f2ee",
                                     edgecolor=c["bordo"], linewidth=1.0, zorder=1))
        centro = (sinistra + destra) / 2
        asse.text(centro, _ALTO - 1.5, titolo, ha="center", va="top", fontsize=8.5, fontweight="bold",
                  color=c["inchiostro"], zorder=5)
        asse.text(centro, _BASSO + 1.2, sotto, ha="center", va="bottom", fontsize=6.5, color=c["secondario"],
                  zorder=5)
    for x, nome, indirizzo in ((_X_GW[0], "eno1", "10.66.1.2"), (_X_GW[1], "ens1", "10.66.2.1")):
        asse.add_patch(plt.Rectangle((x - 1.6, 22.0), 3.2, 24.5, facecolor=c["bordo"], edgecolor="none", zorder=2))
        asse.text(x, 49.0, f"{nome}\n{indirizzo}", ha="center", va="top", fontsize=6.5, color=c["inchiostro"],
                  fontweight="bold", zorder=5, bbox={"facecolor": "#f3f2ee", "edgecolor": "none", "pad": 0.6})
    asse.text(sum(_X_SERVER) / 2, 37.0, "t4 → t5  MediaPipe (21 giunti)\n→ MANO: anello GRAFICA\n\n"
              "t4 → t6  + LSTM (60 immagini)\n→ GIUDIZIO: RETE NEURALE", ha="center", va="top",
              fontsize=6.0, color=c["secondario"], zorder=5, linespacing=1.25)
    asse.text(sum(_X_VISORE) / 2, 37.0, "riceve la\nMANO e la\napplica nella\nscena", ha="center", va="top",
              fontsize=6.0, color=c["secondario"], zorder=5)


def _netem(plt: Any, asse: Any, c: Dict[str, str]) -> None:
    for (sinistra, y), testo in (((58.5, _ANDATA), "netem su ens1"), ((44.5, _RITORNO), "netem su eno1")):
        asse.add_patch(plt.Rectangle((sinistra, y - 3.2), 10.5, 6.4, facecolor=c["netem"], edgecolor="none",
                                     zorder=3))
        asse.text(sinistra + 5.25, y, f"{testo}\nsolo porta 8765", ha="center", va="center", fontsize=6.2,
                  color=c["inchiostro"], zorder=5, fontweight="bold")


def _freccia(asse: Any, da: Tuple[float, float], a: Tuple[float, float], colore: str, stile: str = "-",
             doppia: bool = False) -> None:
    asse.annotate("", xy=a, xytext=da, zorder=4,
                  arrowprops={"arrowstyle": "<|-|>" if doppia else "-|>", "color": colore, "linewidth": 1.6,
                              "linestyle": stile, "shrinkA": 0, "shrinkB": 0, "mutation_scale": 9})


def _frecce(asse: Any, c: Dict[str, str]) -> None:
    for da, a in (((_X_ZBOOK[1], _ANDATA), (58.5, _ANDATA)), ((69.0, _ANDATA), (_X_SERVER[0], _ANDATA))):
        _freccia(asse, da, a, c["frame"])
    for da, a in (((_X_SERVER[0], _RITORNO), (55.0, _RITORNO)), ((44.5, _RITORNO), (_X_ZBOOK[1], _RITORNO)),
                  ((_X_ZBOOK[0], _RITORNO), (_X_VISORE[1], _RITORNO))):
        _freccia(asse, da, a, c["ritorno"])
    _freccia(asse, (_X_ZBOOK[1], _PING), (_X_SERVER[0], _PING), c["muto"], stile="--", doppia=True)
    asse.text(51.5, _ANDATA + 1.2, "FRAME (video JPEG)\nTCP porta 8765", ha="center", va="bottom", fontsize=6.5,
              color=c["frame"], fontweight="bold", zorder=5)
    asse.text(62.5, _RITORNO - 1.2, "MANO e GIUDIZIO\nTCP porta 8765", ha="center", va="top", fontsize=6.5,
              color=c["ritorno"], fontweight="bold", zorder=5)
    asse.text(56.0, _PING + 1.4, "PING degli orologi — porta 8766: passa dal GW, fuori da netem", ha="center",
              fontsize=6.5, color=c["secondario"], zorder=5,
              bbox={"facecolor": "#f3f2ee", "edgecolor": "none", "pad": 0.4})


def _istanti(plt: Any, asse: Any, c: Dict[str, str]) -> None:
    punti = (
        ((_X_ZBOOK[1], _ANDATA), "t1", "above"), ((_X_GW[0], _ANDATA), "t2", "above"),
        ((_X_GW[1], _ANDATA), "t3", "above"), ((_X_SERVER[0], _ANDATA), "t4", "above"),
        ((_X_SERVER[0], _RITORNO), "t5 / t6", "below"), ((_X_GW[1], _RITORNO), "t7 / t8", "below"),
        ((_X_GW[0], _RITORNO), "t9 / t10", "below"), ((_X_ZBOOK[1], _RITORNO), "t11 / t12", "below"),
        ((_X_VISORE[1], _RITORNO), "applicata\n(stima)", "below"),
    )
    for (x, y), testo, dove in punti:
        asse.add_patch(plt.Circle((x, y), _PUNTO_R, facecolor=c["inchiostro"], edgecolor=c["superficie"],
                                  linewidth=0.8, zorder=6))
        asse.text(x, y + (1.6 if dove == "above" else -1.6), testo, ha="center",
                  va="bottom" if dove == "above" else "top", fontsize=7, fontweight="bold", color=c["inchiostro"],
                  zorder=7, bbox={"facecolor": c["superficie"], "edgecolor": "none", "pad": 0.3, "alpha": 0.85})
    asse.text(sum(_X_ZBOOK) / 2, 35.5, "cattura dalla\nvideocamera\n→ t1:\ncompressione\ne coda di invio", ha="center",
              va="center", fontsize=6.0, color=c["secondario"], zorder=5)


def _testi(asse: Any, c: Dict[str, str]) -> None:
    asse.text(1.0, 60.5, "Dove si misura: ogni tempo esatto usa un solo orologio (PC: t1, t11, t12; GW: t2, t3, "
              "t7-t10; server: t4-t6)", fontsize=7.2, color=c["inchiostro"], va="top", fontweight="bold")
    asse.text(1.0, 57.2, "tcpdump vede i pacchetti in uscita dopo netem: il ritardo di netem cade dentro t2 → t3 "
              "(verso il server) e t7 → t9 (verso il PC); i pacchetti buttati non escono.", fontsize=6.6,
              color=c["secondario"], va="top")
    asse.text(1.0, 2.5, "I tratti tra due macchine (t1 → t2, t3 → t4, ...) sono stime: metà del giro di andata e "
              "ritorno, perché gli orologi dei PC non sono sincronizzati.", fontsize=6.6, color=c["secondario"],
              va="bottom")
