"""
JITTER_REPORT.PY - Il jitter come in RFC 3550, prova per prova, per il report di report_netem.py
==============================================================================================
Il jitter "classico" della giornata (riepilogo.md di analisi_giornata.py) è la media di |D|, cioè di
|differenza tra i tempi di due messaggi vicini| (IPDV, RFC 3393): ogni coppia conta uguale.

RFC 3550 (quella di RTP, chiesta dal prof) usa le stesse |D| ma le mette in una media "che dimentica":
    J(i) = J(i−1) + (|D(i−1, i)| − J(i−1)) / 16
così J segue il jitter degli ultimi ~16 messaggi (mezzo secondo a 30 img/s). Per ogni tratto e ogni prova
si danno il J finale (il valore a fine prova, quello che un ricevitore RTP riporterebbe in quel momento) e
la media di J lungo la prova. In uno scenario si fa la media delle prove (J vive dentro una prova: non si
continua da una prova all'altra).

Le |D| sono le stesse di analisi_giornata.py: abbina.salti() sui CSV dell'analisi del gateway, con le
coppie a cavallo di un frame mancante saltate.
"""

from __future__ import annotations

import csv
import statistics
from pathlib import Path, PureWindowsPath
from typing import Any, Dict, List, Optional, Sequence, Tuple

from abbina import jitter_rfc3550, salti, serie
from analisi_gateway import FILE_FRAME, FILE_GIUDIZI
from analisi_giornata import JITTER

_FILE = {"frame": FILE_FRAME, "giudizi": FILE_GIUDIZI}


def jitter_prova(cartella: Path) -> Dict[str, Tuple[Optional[float], Optional[float]]]:
    """Tratto (chiave di analisi_giornata.JITTER) → (J finale, media di J) in µs, per una prova.

    Raises:
        OSError, ValueError, csv.Error: se i CSV dell'analisi mancano o sono rovinati.
    """
    tabelle = {}
    for nome, file in _FILE.items():
        with (Path(cartella) / file).open(encoding="utf-8", newline="") as aperto:
            tabelle[nome] = list(csv.DictReader(aperto))
    return {m.chiave: jitter_rfc3550(salti(serie(tabelle[m.tabella], m.colonna, solo_consecutivi=m.tabella == "frame")))
            for m in JITTER}


def jitter_scenari(giornata: Optional[Path], prove: Sequence[Dict[str, Any]]
                   ) -> Tuple[Dict[str, Dict[str, Any]], List[str]]:
    """(scenario → tratto → {"finale_ms", "media_ms", "prove"}, avvisi) dalle prove date (già scelte come usate).

    finale_ms e media_ms sono la media sulle prove dello scenario; "prove" ha i valori di ognuna (ms).
    """
    per_scenario: Dict[str, Dict[str, List[Tuple[str, Optional[float], Optional[float]]]]] = {}
    avvisi: List[str] = []
    if giornata is None:
        return {}, avvisi
    for prova in prove:
        nome = PureWindowsPath(prova.get("risultati") or "").name
        if not nome:
            continue
        try:
            valori = jitter_prova(Path(giornata) / nome)
        except (OSError, ValueError, KeyError, csv.Error) as errore:
            avvisi.append(f"{prova.get('prova')}: jitter RFC 3550 non calcolato ({type(errore).__name__}: {errore})")
            continue
        tratti = per_scenario.setdefault(prova["scenario"], {})
        for chiave, (finale, media) in valori.items():
            tratti.setdefault(chiave, []).append((prova.get("prova", nome), _ms(finale), _ms(media)))
    risultato: Dict[str, Dict[str, Any]] = {}
    for scenario, tratti in per_scenario.items():
        risultato[scenario] = {chiave: {"finale_ms": _media([f for _, f, _ in righe]),
                                        "media_ms": _media([m for _, _, m in righe]),
                                        "prove": [{"prova": p, "finale_ms": f, "media_ms": m} for p, f, m in righe]}
                               for chiave, righe in tratti.items()}
    return risultato, avvisi


def _ms(valore_us: Optional[float]) -> Optional[float]:
    return None if valore_us is None else round(valore_us / 1000, 3)


def _media(valori: Sequence[Optional[float]]) -> Optional[float]:
    presenti = [v for v in valori if v is not None]
    return round(statistics.fmean(presenti), 3) if presenti else None
