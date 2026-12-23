"""
SICUREZZA_MISURE.PY - Non disturbare il server vero mentre misura
=================================================================
Su questo PC gira anche il SERVER IA usato per le misure in laboratorio (cartella SERVER IA,
porte 8765 e 8766). Un benchmark pesante sulla CPU o sulla GPU in quel momento falserebbe i
suoi tempi. Prima di ogni benchmark (e prima di ogni giro dei benchmark lunghi) si controlla che:
- nessun processo stia eseguendo un server_ia.py fuori dalla cartella "SERVER IA GPU";
- nessun altro programma di misura sia acceso (client_prova, prova_offline_mano, benchmark_*);
- nessuno sia in ascolto sulle porte 8765 e 8766 (IPv4 e IPv6).
Nel dubbio si sta fermi: se l'elenco dei processi o delle porte non si riesce a leggere, o se c'è un
Python di cui non si vede la riga di comando (ad esempio avviato da amministratore), il benchmark non
parte. --forza lo fa partire lo stesso: solo d'accordo con chi misura.
La copia GPU, per le prove, usa le porte 8775 e 8776.
"""

from __future__ import annotations

import json
import logging
import os
import re
import subprocess
from dataclasses import dataclass
from typing import Sequence

logger = logging.getLogger("sicurezza_misure")

PORTE_SERVER_VERO = (8765, 8766)
PORTE_PROVA = (8775, 8776)
CARTELLA_COPIA = "server ia gpu"                       # confronti sempre in minuscolo
_SERVER = re.compile(r"server_ia(\.py)?\b", re.IGNORECASE)
_ALTRE_MISURE = re.compile(r"\b(client_prova|prova_offline_mano|benchmark_lstm|benchmark_server|"
                           r"prova_mediapipe_onnx|ispeziona_mediapipe)(\.py)?\b", re.IGNORECASE)
_POWERSHELL_UTF8 = "[Console]::OutputEncoding=[Text.Encoding]::UTF8; "


@dataclass(frozen=True)
class Lettura:
    """Quello che si è riuscito a leggere: valori, oppure None se la lettura non è riuscita."""

    processi: list[tuple[int, int, str | None]] | None   # (PID, PID del padre, riga di comando o None)
    porte: set[int] | None


def _powershell(comando: str) -> str | None:
    """Testo prodotto da un comando PowerShell, o None se il comando fallisce."""
    try:
        risultato = subprocess.run(["powershell", "-NoProfile", "-Command", _POWERSHELL_UTF8 + comando],
                                   capture_output=True, timeout=60, check=False)
    except (OSError, subprocess.TimeoutExpired) as errore:
        logger.warning("PowerShell non disponibile: %s", errore)
        return None
    if risultato.returncode != 0:
        logger.warning("PowerShell ha risposto con un errore (%d): %s", risultato.returncode,
                       risultato.stderr.decode("utf-8", errors="replace")[:200])
        return None
    return risultato.stdout.decode("utf-8", errors="replace")


def leggi_processi_json(testo: str) -> list[tuple[int, int, str | None]]:
    """(PID, PID del padre, riga di comando) dal JSON di Get-CimInstance (un oggetto o una lista).

    Raises:
        ValueError: se il testo non è il JSON atteso.
    """
    testo = testo.strip()
    if not testo:
        return []
    dati = json.loads(testo)
    dati = dati if isinstance(dati, list) else [dati]
    return [(int(d.get("ProcessId") or 0), int(d.get("ParentProcessId") or 0), d.get("CommandLine") or None)
            for d in dati]


def processi_python() -> list[tuple[int, int, str | None]] | None:
    """I processi Python del PC; None se l'elenco non si riesce a leggere."""
    testo = _powershell("Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | "
                        "Select-Object ProcessId,ParentProcessId,CommandLine | ConvertTo-Json -Compress")
    if testo is None:
        return None
    try:
        return leggi_processi_json(testo)
    except ValueError as errore:
        logger.warning("Elenco dei processi illeggibile: %s", errore)
        return None


def porte_in_ascolto() -> set[int] | None:
    """Porte TCP in ascolto (IPv4 e IPv6); None se non si riesce a leggerle."""
    testo = _powershell("Get-NetTCPConnection -State Listen | Select-Object -ExpandProperty LocalPort")
    if testo is None:
        return None
    try:
        return {int(riga) for riga in testo.split() if riga.strip()}
    except ValueError as errore:
        logger.warning("Elenco delle porte illeggibile: %s", errore)
        return None


def motivi_per_non_misurare(lettura: Lettura, pid_propri: Sequence[int] = ()) -> list[str]:
    """Perché adesso non si deve lanciare un benchmark (lista vuota = via libera).

    Args:
        lettura: processi e porte letti (None = lettura non riuscita: nel dubbio si sta fermi).
        pid_propri: processi di questo stesso benchmark (lui e chi l'ha lanciato), da non contare.
    """
    motivi: list[str] = []
    if lettura.processi is None:
        motivi.append("elenco dei processi non leggibile")
    for pid, _padre, riga in lettura.processi or []:
        if pid in pid_propri:
            continue
        if riga is None:
            motivi.append(f"Python (PID {pid}) di cui non si vede la riga di comando (forse avviato da amministratore)")
        elif _SERVER.search(riga) and CARTELLA_COPIA not in riga.lower():
            motivi.append(f"server_ia.py in esecuzione (PID {pid}): {riga.strip()[:160]}")
        elif _ALTRE_MISURE.search(riga):
            motivi.append(f"altro programma di misura acceso (PID {pid}): {riga.strip()[:160]}")
    if lettura.porte is None:
        motivi.append("elenco delle porte in ascolto non leggibile")
    motivi += [f"porta {porta} in ascolto (server vero)" for porta in PORTE_SERVER_VERO
               if lettura.porte is not None and porta in lettura.porte]
    return motivi


def via_libera(forza: bool = False) -> bool:
    """Vero se si può misurare; altrimenti scrive i motivi nel log (con forza=True avvisa e basta)."""
    lettura = Lettura(processi_python(), porte_in_ascolto())
    propri = (os.getpid(), os.getppid())
    motivi = motivi_per_non_misurare(lettura, propri)
    if not motivi:
        return True
    for motivo in motivi:
        (logger.warning if forza else logger.error)("Non si misura: %s", motivo)
    if forza:
        logger.warning("--forza: si misura lo stesso, i tempi del server in laboratorio possono risentirne")
        return True
    logger.error("Benchmark non lanciato per non falsare le misure in laboratorio (riprovare a server spento)")
    return False
