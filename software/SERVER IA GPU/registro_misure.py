"""
REGISTRO_MISURE.PY - Salvataggio delle misure
=============================================
Ogni prova crea una cartella con data e ora nel nome, ad esempio:

    misure/lab_30fps_20261014_103000/
        server_frame.csv   una riga per frame, con tutti gli orari e le durate
        run_info.json      parametri, versioni dei programmi, orologio, riepilogo

Così ogni misura è riproducibile: si sa sempre con quali impostazioni e con
quale software è stata ottenuta.
"""

from __future__ import annotations

import csv
import json
import platform
import socket
from datetime import datetime
from importlib import metadata
from pathlib import Path
from typing import Any, Mapping, Sequence, TextIO

import numpy as np

PACCHETTI_DA_REGISTRARE = ("numpy", "opencv-python", "mediapipe", "tensorflow", "tf-keras", "websockets")
_RIGHE_PER_SALVATAGGIO = 30


def info_ambiente() -> dict[str, Any]:
    """Computer, sistema e versioni dei pacchetti (per la riproducibilità)."""
    versioni: dict[str, str | None] = {}
    for nome in PACCHETTI_DA_REGISTRARE:
        try:
            versioni[nome] = metadata.version(nome)
        except metadata.PackageNotFoundError:
            versioni[nome] = None
    return {
        "computer": socket.gethostname(),
        "sistema": platform.platform(),
        "processore": platform.processor(),
        "python": platform.python_version(),
        "pacchetti": versioni,
    }


def statistiche(valori: Sequence[float]) -> dict[str, float | int | None]:
    """Numero di valori, mediana, 95° percentile, massimo e media."""
    if len(valori) == 0:
        return {"n": 0, "mediana": None, "p95": None, "massimo": None, "media": None}
    dati = np.asarray(valori, dtype=np.float64)
    return {
        "n": int(dati.size),
        "mediana": round(float(np.median(dati)), 3),
        "p95": round(float(np.percentile(dati, 95)), 3),
        "massimo": round(float(dati.max()), 3),
        "media": round(float(dati.mean()), 3),
    }


class RegistroMisure:
    """Una cartella di misure con una o più tabelle CSV e un run_info.json."""

    def __init__(self, cartella_base: Path, nome_prova: str,
                 tabelle: Mapping[str, Sequence[str]], info: Mapping[str, Any]) -> None:
        """Crea la cartella della prova, run_info.json e i file CSV vuoti.

        Args:
            cartella_base: dove creare la cartella della prova.
            nome_prova: etichetta della prova.
            tabelle: nome del file CSV -> nomi delle colonne.
            info: dati descrittivi da salvare in run_info.json.
        """
        self.cartella = _nuova_cartella(cartella_base, nome_prova)
        self._percorso_info = self.cartella / "run_info.json"
        self._info = dict(info)
        self._scrivi_info()
        self._file: dict[str, TextIO] = {}
        self._scrittori: dict[str, csv.DictWriter] = {}
        self._righe: dict[str, int] = {}
        for nome_file, colonne in tabelle.items():
            file = (self.cartella / nome_file).open("w", newline="", encoding="utf-8")
            scrittore = csv.DictWriter(file, fieldnames=list(colonne))
            scrittore.writeheader()
            self._file[nome_file], self._scrittori[nome_file] = file, scrittore
            self._righe[nome_file] = 0

    def scrivi(self, tabella: str, riga: Mapping[str, Any]) -> None:
        """Aggiunge una riga; salva su disco ogni tanto per non rallentare."""
        self._scrittori[tabella].writerow(riga)
        self._righe[tabella] += 1
        if self._righe[tabella] % _RIGHE_PER_SALVATAGGIO == 0:
            self._file[tabella].flush()

    def chiudi(self, riepilogo: Mapping[str, Any]) -> None:
        """Chiude i CSV e aggiunge il riepilogo a run_info.json."""
        for file in self._file.values():
            if not file.closed:
                file.close()
        self._info["righe_registrate"] = dict(self._righe)
        self._info["riepilogo"] = dict(riepilogo)
        self._scrivi_info()

    def _scrivi_info(self) -> None:
        testo = json.dumps(self._info, indent=2, ensure_ascii=False, default=str)
        self._percorso_info.write_text(testo, encoding="utf-8")


def _nuova_cartella(base: Path, nome: str) -> Path:
    """Crea misure/<nome>_<AAAAMMGG_HHMMSS> senza mai sovrascrivere."""
    stampa = datetime.now().strftime("%Y%m%d_%H%M%S")
    for tentativo in range(100):
        suffisso = "" if tentativo == 0 else f"_{tentativo}"
        cartella = base / f"{nome}_{stampa}{suffisso}"
        try:
            cartella.mkdir(parents=True, exist_ok=False)
            return cartella
        except FileExistsError:
            continue
    raise RuntimeError(f"Impossibile creare una cartella di misura in {base}")
