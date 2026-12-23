"""
SERVER_REPORT.PY - Dove va il tempo dentro il server, per configurazione (per il report di report_netem.py)
=========================================================================================================
Il server IA scrive una cartella per ogni collegamento del PC paziente (<nome_prova>_<data_ora>, in
SERVER IA\\misure o, dal 05/11, SERVER IA GPU\\misure) con:
- server_frame.csv: per FRAME t1 (scritto dal PC), t4, attesa in coda, decodifica JPEG, MediaPipe,
  scena e t5 (MANO pronta);
- server_giudizi.csv: per GIUDIZIO t4, avvio della LSTM, durata della LSTM e t6 (GIUDIZIO pronto);
- run_info.json: la configurazione (modalita_mano, motore_lstm, passo_lstm, passo_finestra, ...).

Abbinamento con le prove del PC: il t1 della prima immagine è lo stesso numero nei due file (il server lo
legge dal messaggio del PC), quindi si cerca la cartella del server con lo stesso primo t1; se non c'è (la
prima immagine persa per strada) quella che parte meno di 10 s dopo il PC.

Per scenario: mediana e media (ms) di ogni pezzo, con le cartelle del server di tutte le prove usate.
"""

from __future__ import annotations

import csv
import json
import logging
import statistics
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

logger = logging.getLogger("server")

FILE_FRAME_SERVER = "server_frame.csv"
FILE_GIUDIZI_SERVER = "server_giudizi.csv"
FILE_INFO_SERVER = "run_info.json"
FINESTRA_NS = 10_000_000_000                # il server parte al massimo 10 s dopo la prima immagine del PC
# pezzo → (file, colonna in µs) oppure (file, (fine_ns, inizio_ns))
PEZZI: Tuple[Tuple[str, str, str, Any], ...] = (
    ("attesa", "attesa in coda", FILE_FRAME_SERVER, "attesa_us"),
    ("decodifica", "decodifica JPEG", FILE_FRAME_SERVER, "decodifica_us"),
    ("mediapipe", "MediaPipe (21 giunti)", FILE_FRAME_SERVER, "mediapipe_us"),
    ("scena", "ossa e scena", FILE_FRAME_SERVER, "scena_us"),
    ("mano", "MANO pronta (t4 → t5)", FILE_FRAME_SERVER, ("t5_ns", "t4_ns")),
    ("prima_lstm", "t4 → avvio della LSTM", FILE_GIUDIZI_SERVER, ("avvio_lstm_ns", "t4_ns")),
    ("lstm", "LSTM", FILE_GIUDIZI_SERVER, "lstm_us"),
    ("giudizio", "GIUDIZIO pronto (t4 → t6)", FILE_GIUDIZI_SERVER, ("t6_ns", "t4_ns")),
)


def indice_server(radici: Iterable[Path]) -> Dict[int, Path]:
    """Primo t1 (ns) → cartella del server, per tutte le cartelle con server_frame.csv nelle radici."""
    indice: Dict[int, Path] = {}
    for radice in radici:
        if not Path(radice).is_dir():
            continue
        for cartella in sorted(Path(radice).iterdir()):
            primo = _primo_t1(cartella / FILE_FRAME_SERVER)
            if primo is not None:
                indice.setdefault(primo, cartella)
    return indice


def cartella_server(cartella_pc: Path, indice: Dict[int, Path]) -> Optional[Path]:
    """La cartella del server della stessa prova del PC (stesso primo t1, o la più vicina entro 10 s)."""
    primo = _primo_t1(Path(cartella_pc) / "paziente_frame.csv")
    if primo is None:
        return None
    if primo in indice:
        return indice[primo]
    vicine = [(t - primo, c) for t, c in indice.items() if 0 <= t - primo <= FINESTRA_NS]
    return min(vicine, key=lambda v: v[0])[1] if vicine else None


def leggi_server(cartella: Path) -> Tuple[Dict[str, List[float]], Dict[str, Any]]:
    """(pezzo → valori in µs, configurazione) di una cartella del server.

    Raises:
        OSError, ValueError, csv.Error: se server_frame.csv manca o è rovinato.
    """
    valori: Dict[str, List[float]] = {chiave: [] for chiave, *_ in PEZZI}
    for nome_file in (FILE_FRAME_SERVER, FILE_GIUDIZI_SERVER):
        percorso = Path(cartella) / nome_file
        if nome_file == FILE_GIUDIZI_SERVER and not percorso.is_file():
            continue
        with percorso.open(encoding="utf-8", newline="") as file:
            for riga in csv.DictReader(file):
                for chiave, _, file_pezzo, colonna in PEZZI:
                    if file_pezzo == nome_file:
                        valore = _valore(riga, colonna)
                        if valore is not None:
                            valori[chiave].append(valore)
    try:
        info = json.loads((Path(cartella) / FILE_INFO_SERVER).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        info = {}
    return valori, info if isinstance(info, dict) else {}


def configurazione(info: Dict[str, Any]) -> str:
    """La configurazione del server in parole, da run_info.json (i valori mancanti sono quelli di prima del 04/11)."""
    config = info.get("config") if isinstance(info.get("config"), dict) else {}
    modo = config.get("modalita_mano", "immagine")
    motore = config.get("motore_lstm", "tf")
    passo, finestra = config.get("passo_lstm", 1) or 1, config.get("passo_finestra", 1) or 1
    testo = f"MediaPipe {modo}, LSTM {motore}" + (f" ogni {passo} immagini" if passo != 1 else "")
    return testo + (f", finestra 1 immagine su {finestra}" if finestra != 1 else "")


def server_scenario(cartelle_pc: Sequence[Path], indice: Dict[int, Path]) -> Tuple[Dict[str, Any], List[str]]:
    """(il server di uno scenario per report_netem.json, avvisi): mediane e medie dei pezzi, configurazione."""
    valori: Dict[str, List[float]] = {chiave: [] for chiave, *_ in PEZZI}
    configurazioni, cartelle, ingresso, avvisi = [], [], [], []
    for cartella_pc in cartelle_pc:
        trovata = cartella_server(cartella_pc, indice)
        if trovata is None:
            avvisi.append(f"{Path(cartella_pc).name}: cartella del server non trovata (stesso primo t1)")
            continue
        try:
            della_prova, info = leggi_server(trovata)
        except (OSError, ValueError, csv.Error) as errore:
            avvisi.append(f"{trovata.name}: tempi del server non letti ({type(errore).__name__}: {errore})")
            continue
        for chiave, lista in della_prova.items():
            valori[chiave].extend(lista)
        configurazioni.append(configurazione(info))
        cartelle.append(f"{trovata.parent.parent.name}\\{trovata.name}")
        fps = (info.get("riepilogo") or {}).get("fps_ingresso")
        if isinstance(fps, (int, float)):
            ingresso.append(float(fps))
    diverse = sorted(set(configurazioni))
    if len(diverse) > 1:
        avvisi.append(f"configurazione del server diversa tra le prove: {'; '.join(diverse)}")
    return {
        "configurazione": "; ".join(diverse), "cartelle": cartelle,
        "immagini_s": round(statistics.fmean(ingresso), 2) if ingresso else None,
        "mediane_ms": {chiave: _ms(statistics.median(v)) if v else None for chiave, v in valori.items()},
        "medie_ms": {chiave: _ms(statistics.fmean(v)) if v else None for chiave, v in valori.items()},
        "p95_ms": {chiave: _ms(_p95(v)) for chiave, v in valori.items()},
    }, avvisi


def _primo_t1(percorso: Path) -> Optional[int]:
    """Il t1_ns della prima riga di un CSV (None se il file manca o non lo ha)."""
    try:
        with Path(percorso).open(encoding="utf-8", newline="") as file:
            riga = next(csv.DictReader(file), None)
    except (OSError, ValueError, csv.Error):
        return None
    try:
        return int(riga["t1_ns"]) if riga else None
    except (KeyError, TypeError, ValueError):
        return None


def _valore(riga: Dict[str, str], colonna: Any) -> Optional[float]:
    """Il valore in µs: una colonna già in µs, oppure (fine_ns, inizio_ns) → differenza in µs."""
    try:
        if isinstance(colonna, tuple):
            return (int(riga[colonna[0]]) - int(riga[colonna[1]])) / 1000
        return float(riga[colonna])
    except (KeyError, TypeError, ValueError):
        return None


def _p95(valori: Sequence[float]) -> Optional[float]:
    if not valori:
        return None
    ordinati = sorted(valori)
    posizione = 0.95 * (len(ordinati) - 1)
    basso = int(posizione)
    alto = min(basso + 1, len(ordinati) - 1)
    return ordinati[basso] + (ordinati[alto] - ordinati[basso]) * (posizione - basso)


def _ms(valore_us: Optional[float]) -> Optional[float]:
    return None if valore_us is None else round(valore_us / 1000, 3)
