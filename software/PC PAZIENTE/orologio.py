"""
OROLOGIO.PY - Orologio preciso per i timestamp (t1 ... t12)
===========================================================
Perché serve: su Windows, con Python 3.12, time.time() avanza "a scatti"
di circa 15,6 ms. Per misurare latenze di pochi millisecondi è troppo
grossolano.

Come si risolve, in ordine di preferenza:
1. Windows: si chiama direttamente GetSystemTimePreciseAsFileTime, la stessa
   funzione che usa Python 3.13 (risoluzione sotto il microsecondo). Segue
   l'orologio di sistema, quindi anche le correzioni della sincronizzazione.
2. Altri sistemi (es. Linux), dove time.time_ns() è già preciso: si usa quello.
3. Ultima risorsa: si aggancia una volta l'ora di sistema a perf_counter_ns()
   e da lì si conta il tempo trascorso (non segue correzioni successive).

Le DIFFERENZE tra due orari presi sulla stessa macchina sono sempre precise,
anche senza sincronizzare gli orologi tra computer diversi.
"""

from __future__ import annotations

import ctypes
import platform
import sys
import time
from dataclasses import asdict, dataclass
from typing import Callable

_ATTESA_MAX_AGGANCIO_S = 0.1
_PASSO_GIA_PRECISO_NS = 10_000                  # sotto 10 µs time.time_ns() va già bene
_DA_1601_A_1970_100NS = 116_444_736_000_000_000   # l'orologio di Windows conta dal 1601


@dataclass(frozen=True)
class InfoOrologio:
    """Come viene letta l'ora (salvato insieme alle misure).

    Attributes:
        metodo: quale dei tre metodi descritti sopra è in uso.
        passo_sistema_ns: di quanto "scatta" time.time_ns() su questa macchina (stima).
        python: versione di Python.
        sistema: sistema operativo.
    """

    metodo: str
    passo_sistema_ns: int
    python: str
    sistema: str


class OrologioPreciso:
    """Ora di sistema ad alta risoluzione, in nanosecondi dal 1/1/1970."""

    def __init__(self) -> None:
        """Sceglie il metodo più preciso disponibile su questa macchina."""
        self._ancora_sistema_ns, self._ancora_perf_ns, self._passo_ns = _aggancia()
        ora_windows = _ora_precisa_windows()
        if ora_windows is not None:
            self._leggi, self._metodo = ora_windows, "GetSystemTimePreciseAsFileTime"
        elif 0 < self._passo_ns < _PASSO_GIA_PRECISO_NS:
            self._leggi, self._metodo = time.time_ns, "time.time_ns"
        else:
            self._leggi, self._metodo = self._ora_agganciata, "aggancio a perf_counter"

    def ora_ns(self) -> int:
        """Restituisce l'ora attuale in ns dal 1/1/1970, ad alta risoluzione."""
        return self._leggi()

    def deriva_ns(self) -> int:
        """Scarto tra time.time_ns() e questo orologio (cresce solo con l'aggancio,
        se l'orologio di sistema viene corretto durante la prova)."""
        return time.time_ns() - self.ora_ns()

    def info(self) -> dict[str, int | str]:
        """Dati sull'orologio, da salvare insieme alle misure."""
        return asdict(InfoOrologio(
            metodo=self._metodo,
            passo_sistema_ns=self._passo_ns,
            python=sys.version.split()[0],
            sistema=platform.platform(),
        ))

    def _ora_agganciata(self) -> int:
        return self._ancora_sistema_ns + (time.perf_counter_ns() - self._ancora_perf_ns)


def _ora_precisa_windows() -> Callable[[], int] | None:
    """Funzione che legge GetSystemTimePreciseAsFileTime, o None se non c'è (non Windows)."""
    if sys.platform != "win32":
        return None
    try:
        funzione = ctypes.windll.kernel32.GetSystemTimePreciseAsFileTime
    except AttributeError:
        return None
    funzione.argtypes = [ctypes.POINTER(ctypes.c_uint64)]
    funzione.restype = None

    def ora_ns() -> int:
        valore = ctypes.c_uint64()          # nuovo a ogni chiamata: sicuro tra thread
        funzione(ctypes.byref(valore))
        return (valore.value - _DA_1601_A_1970_100NS) * 100

    return ora_ns


def _aggancia() -> tuple[int, int, int]:
    """Aspetta uno "scatto" dell'orologio di sistema e lo abbina a perf_counter.

    Returns:
        (ora di sistema allo scatto, perf_counter allo scatto, ampiezza dello scatto).
    """
    limite = time.perf_counter() + _ATTESA_MAX_AGGANCIO_S
    prima = time.time_ns()
    while True:
        adesso = time.time_ns()
        perf = time.perf_counter_ns()
        if adesso != prima:
            return adesso, perf, adesso - prima
        if time.perf_counter() > limite:
            return adesso, perf, 0
