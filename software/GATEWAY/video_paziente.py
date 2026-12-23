"""
VIDEO_PAZIENTE.PY - Il video mandato dal PC paziente, e quanto aspettano le immagini prima di partire
====================================================================================================
Dalla cartella <prova>_paziente_<data_ora> del PC paziente:

- paziente_frame.csv, una riga per immagine spedita: t_cattura_ns (l'immagine esce dalla videocamera),
  t1_ns (parte verso il server) e jpeg_byte (peso del JPEG). Le immagini buttate dal PC perché la coda
  era piena non ci sono: il loro numero è in run_info.json (riepilogo.frame_scartati_coda);
- paziente_messaggi.csv: t_arrivo_ns di MANO e GIUDIZIO; paziente_ricevute.csv: la mano applicata nel
  visore (stima_mostrato_us, da t1).

Calcola, per prova e per scenario:
- immagini al secondo = (n − 1) / (t1 ultima − t1 prima) e bitrate del video = byte dei JPEG dalla
  seconda immagine in poi × 8 / lo stesso tempo (solo i JPEG: le intestazioni di WebSocket, TCP e IP
  aggiungono circa il 3 %);
- il bitrate "offerto", quello che la videocamera dava: bitrate spedito × (immagini spedite + buttate dal PC) /
  spedite (cioè con il peso medio delle spedite). Se è più alto del bitrate spedito, la rete (TCP) non ha
  portato tutto e il PC ha buttato immagini;
- i tempi dalla cattura, tutti con l'orologio del PC: cattura → t1 (attesa nel PC: compressione e coda
  di invio; con la perdita le immagini aspettano qui che TCP riparta), cattura → MANO al PC (t11),
  cattura → GIUDIZIO al PC (t12), cattura → mano applicata nel visore (stima, come t1 → visore).
  La videocamera stessa aggiunge il suo ritardo prima di t_cattura (esposizione, USB): non è qui.
"""

from __future__ import annotations

import csv
import json
import logging
import statistics
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

logger = logging.getLogger("video")

FILE_FRAME_PC = "paziente_frame.csv"
FILE_MESSAGGI_PC = "paziente_messaggi.csv"
FILE_RICEVUTE_PC = "paziente_ricevute.csv"
FILE_RUN_INFO_PC = "run_info.json"
ATTESA_PRIMA_T1 = "calcolato.attesa_prima_t1_us"          # t1 − t_cattura
CATTURA_MANO = "calcolato.cattura_mano_us"                # t11 − t_cattura
CATTURA_GIUDIZIO = "calcolato.cattura_giudizio_us"        # t12 − t_cattura
CATTURA_VISORE = "calcolato.cattura_visore_us"            # (t1 − t_cattura) + stima_mostrato_us
COLONNE_CATTURA = (ATTESA_PRIMA_T1, CATTURA_MANO, CATTURA_GIUDIZIO, CATTURA_VISORE)


@dataclass
class VideoProva:
    """Il video di una prova: tempi (ns) e pesi (byte) delle immagini spedite, e le impostazioni del PC."""

    t1_ns: List[int] = field(default_factory=list)
    pesi_byte: List[int] = field(default_factory=list)
    scartate: Optional[int] = None
    fps_impostati: Optional[float] = None
    risoluzione: str = ""
    tempi_us: Dict[str, List[float]] = field(default_factory=dict)     # colonne COLONNE_CATTURA


def leggi_video(cartella: Path) -> VideoProva:
    """Il video di una prova; i file che mancano lasciano vuote le loro parti (nessuna eccezione).

    Raises:
        OSError, ValueError, csv.Error: se paziente_frame.csv c'è ma non si legge.
    """
    cartella = Path(cartella)
    video = VideoProva()
    catture: Dict[str, int] = {}
    t1: Dict[str, int] = {}
    if (cartella / FILE_FRAME_PC).is_file():
        with (cartella / FILE_FRAME_PC).open(encoding="utf-8", newline="") as file:
            for riga in csv.DictReader(file):
                tempo = _intero(riga.get("t1_ns"))
                if tempo is None:
                    continue
                t1[riga.get("frame_id", "")] = tempo
                peso = _intero(riga.get("jpeg_byte"))
                if peso is not None:
                    video.t1_ns.append(tempo)
                    video.pesi_byte.append(peso)
                cattura = _intero(riga.get("t_cattura_ns"))
                if cattura is not None:
                    catture[riga.get("frame_id", "")] = cattura
    video.tempi_us = {colonna: [] for colonna in COLONNE_CATTURA}
    for frame_id, cattura in catture.items():
        video.tempi_us[ATTESA_PRIMA_T1].append((t1[frame_id] - cattura) / 1000)
    _da_messaggi(cartella, catture, video.tempi_us)
    _da_ricevute(cartella, catture, t1, video.tempi_us)
    _da_run_info(cartella, video)
    return video


def riassunto_video(prove: Sequence[VideoProva]) -> Dict[str, Any]:
    """Immagini al secondo, bitrate, peso, immagini buttate dal PC e risoluzione di uno scenario.

    Le prove si sommano: immagini e byte di tutte, diviso il tempo di tutte (non la media delle medie).
    """
    durata_ns = intervalli = byte = scartate_contate = 0
    pesi: List[int] = []
    for video in prove:
        ordinate = sorted(zip(video.t1_ns, video.pesi_byte))
        if len(ordinate) < 2 or ordinate[-1][0] <= ordinate[0][0]:
            continue
        durata_ns += ordinate[-1][0] - ordinate[0][0]
        intervalli += len(ordinate) - 1
        byte += sum(peso for _, peso in ordinate[1:])
        pesi += [peso for _, peso in ordinate]
        scartate_contate += video.scartate or 0
    scartate = [v.scartate for v in prove if v.scartate is not None]
    fps_impostati = sorted({v.fps_impostati for v in prove if v.fps_impostati})
    risoluzioni = sorted({v.risoluzione for v in prove if v.risoluzione})
    secondi = durata_ns / 1e9
    peso = statistics.median(pesi) if pesi else None
    spedito = byte * 8 / secondi / 1e6 if secondi else None
    # quello che la videocamera dava: immagini spedite + buttate dal PC (coda piena), con il peso medio delle spedite
    offerto = spedito * (intervalli + scartate_contate) / intervalli if spedito is not None else None
    return {
        "prove": sum(1 for v in prove if len(v.t1_ns) > 1), "immagini": len(pesi),
        "immagini_s": _tondo(intervalli / secondi if secondi else None, 2),
        "immagini_webcam_s": _tondo((intervalli + scartate_contate) / secondi if secondi else None, 2),
        "fps_impostati": fps_impostati[0] if len(fps_impostati) == 1 else None,
        "peso_mediano_kib": _tondo(peso / 1024 if peso is not None else None, 1),
        "bitrate_mbit_s": _tondo(spedito, 2),
        "bitrate_offerto_mbit_s": _tondo(offerto, 2),
        "scartate": sum(scartate) if scartate else None, "risoluzione": ", ".join(risoluzioni),
    }


def video_scenario(cartelle: Sequence[Path]) -> Tuple[Dict[str, Any], Dict[str, List[float]], List[str]]:
    """(riassunto del video, tempi dalla cattura in µs, avvisi) di uno scenario, dalle cartelle del PC."""
    prove, avvisi = [], []
    for cartella in cartelle:
        try:
            prove.append(leggi_video(cartella))
        except (OSError, ValueError, csv.Error) as errore:
            avvisi.append(f"{Path(cartella).name}: video non letto ({type(errore).__name__}: {errore})")
    return riassunto_video(prove), tempi_dalla_cattura(prove), avvisi


def tempi_dalla_cattura(prove: Sequence[VideoProva]) -> Dict[str, List[float]]:
    """colonna → valori in µs di tutte le prove (per le statistiche del report)."""
    tempi: Dict[str, List[float]] = {colonna: [] for colonna in COLONNE_CATTURA}
    for video in prove:
        for colonna, valori in video.tempi_us.items():
            tempi.setdefault(colonna, []).extend(valori)
    return tempi


def _da_messaggi(cartella: Path, catture: Dict[str, int], tempi: Dict[str, List[float]]) -> None:
    percorso = cartella / FILE_MESSAGGI_PC
    if not catture or not percorso.is_file():
        return
    colonne = {"mano": CATTURA_MANO, "giudizio": CATTURA_GIUDIZIO}
    with percorso.open(encoding="utf-8", newline="") as file:
        for riga in csv.DictReader(file):
            colonna = colonne.get(riga.get("tipo", ""))
            arrivo, cattura = _intero(riga.get("t_arrivo_ns")), catture.get(riga.get("frame_id", ""))
            if colonna is not None and arrivo is not None and cattura is not None:
                tempi[colonna].append((arrivo - cattura) / 1000)


def _da_ricevute(cartella: Path, catture: Dict[str, int], t1: Dict[str, int], tempi: Dict[str, List[float]]) -> None:
    percorso = cartella / FILE_RICEVUTE_PC
    if not catture or not percorso.is_file():
        return
    with percorso.open(encoding="utf-8", newline="") as file:
        for riga in csv.DictReader(file):
            frame_id = riga.get("frame_id", "")
            mostrato = _numero(riga.get("stima_mostrato_us"))
            if riga.get("tipo") == "mano" and mostrato is not None and frame_id in catture:
                tempi[CATTURA_VISORE].append((t1[frame_id] - catture[frame_id]) / 1000 + mostrato)


def _da_run_info(cartella: Path, video: VideoProva) -> None:
    try:
        info = json.loads((cartella / FILE_RUN_INFO_PC).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    if not isinstance(info, dict):
        return
    riepilogo, config = info.get("riepilogo") or {}, info.get("config") or {}
    scartate = riepilogo.get("frame_scartati_coda") if isinstance(riepilogo, dict) else None
    video.scartate = scartate if isinstance(scartate, int) else None
    if isinstance(config, dict):
        fps = config.get("fps")
        video.fps_impostati = float(fps) if isinstance(fps, (int, float)) and fps > 0 else None
        if config.get("larghezza") and config.get("altezza"):
            video.risoluzione = f"{config['larghezza']}×{config['altezza']}"


def _intero(testo: Optional[str]) -> Optional[int]:
    try:
        return int(testo) if testo not in (None, "") else None
    except ValueError:
        return None


def _numero(testo: Optional[str]) -> Optional[float]:
    try:
        return float(testo) if testo not in (None, "") else None
    except ValueError:
        return None


def _tondo(valore: Optional[float], cifre: int) -> Optional[float]:
    return None if valore is None else round(valore, cifre)
