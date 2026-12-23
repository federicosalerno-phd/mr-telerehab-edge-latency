"""
CONFIG_REGISTRAZIONE.PY - Parametri e programma di registra_video_mano.py
=========================================================================
Qui stanno i parametri della registrazione (una struttura immutabile, come
ConfigPaziente in config.py), la loro lettura dalla riga di comando e il
"programma": la sequenza di tratti che la persona davanti alla webcam deve
seguire, cioè gli esercizi 0-5 della LSTM con un tratto senza mano all'inizio
e alla fine.
"""

from __future__ import annotations

import argparse
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from config import BACKEND_WEBCAM, nome_valido, risoluzione_da_testo
from protocollo import MAX_PIXEL_IMMAGINE

CARTELLA_BASE = Path(__file__).resolve().parent
# Stessi gesti 0-5 di GESTI in SERVER IA\valutazione_gesto.py (il 6 è "Nessun Gesto"),
# scritti con "->" perché le scritte di OpenCV non mostrano i caratteri speciali.
NOMI_ESERCIZI = (
    "Pollice -> Indice",
    "Pollice -> Medio",
    "Pollice -> Anulare",
    "Pollice -> Mignolo",
    "Chiusura Pugno",
    "Flessione/Estensione Pollice",
)
SENZA_MANO = -1                     # etichetta dei tratti in cui la mano non deve esserci
SECONDI_PREPARAZIONE = 1.0          # come controlla_webcam.py: il primo secondo non conta


@dataclass(frozen=True)
class ConfigRegistrazione:
    """Parametri della registrazione (controllati una volta sola, qui).

    Attributes:
        camera: numero della webcam (0 = la prima).
        backend: come Windows legge la webcam ("auto", "dshow", "msmf").
        larghezza, altezza: dimensioni delle immagini salvate (come il PC paziente).
        fps: tetto di immagini al secondo e ritmo dichiarato nel file video.
        esercizi: esercizi (0-5) da registrare, in ordine.
        secondi_esercizio: durata di ogni esercizio.
        secondi_vuoto: secondi senza mano all'inizio e alla fine (0 = nessuno).
        secondi_preparazione: secondi iniziali letti e buttati (regolazione della luce).
        cartella: dove salvare video e .json.
        nome: inizio del nome dei file.
        anteprima: se vero mostra la finestra con la guida.
    """

    camera: int = 0
    backend: str = "auto"
    larghezza: int = 640
    altezza: int = 480
    fps: float = 30.0
    esercizi: tuple[int, ...] = tuple(range(len(NOMI_ESERCIZI)))
    secondi_esercizio: float = 15.0
    secondi_vuoto: float = 5.0
    secondi_preparazione: float = SECONDI_PREPARAZIONE
    cartella: Path = CARTELLA_BASE / "video"
    nome: str = "mano"
    anteprima: bool = True

    def __post_init__(self) -> None:
        """Controlla che i valori abbiano senso prima di aprire la webcam."""
        if self.camera < 0:
            raise ValueError("camera deve essere 0 o più")
        if self.backend not in BACKEND_WEBCAM:
            raise ValueError(f"backend deve essere uno tra {BACKEND_WEBCAM}, non '{self.backend}'")
        if self.larghezza < 16 or self.altezza < 16 or self.larghezza * self.altezza > MAX_PIXEL_IMMAGINE:
            raise ValueError(f"risoluzione {self.larghezza}x{self.altezza} fuori dai limiti "
                             f"(il server scarta immagini oltre {MAX_PIXEL_IMMAGINE} pixel)")
        if not math.isfinite(self.fps) or not 1 <= self.fps <= 120:
            raise ValueError("fps deve essere tra 1 e 120")
        if not self.esercizi or any(not 0 <= e < len(NOMI_ESERCIZI) for e in self.esercizi):
            raise ValueError(f"esercizi deve contenere valori tra 0 e {len(NOMI_ESERCIZI) - 1}")
        if not math.isfinite(self.secondi_esercizio) or self.secondi_esercizio <= 0:
            raise ValueError("secondi_esercizio deve essere un numero finito maggiore di zero")
        for campo in ("secondi_vuoto", "secondi_preparazione"):
            valore = getattr(self, campo)
            if not math.isfinite(valore) or valore < 0:
                raise ValueError(f"{campo} deve essere un numero finito, zero o positivo")
        if not nome_valido(self.nome):
            raise ValueError("nome: da 1 a 64 caratteri tra lettere, numeri, '_' e '-'")


@dataclass(frozen=True)
class Tratto:
    """Un pezzo del programma: un esercizio (0-5) oppure SENZA_MANO, per tot secondi."""

    esercizio: int
    secondi: float

    @property
    def nome(self) -> str:
        """Testo da mostrare a chi registra."""
        if self.esercizio == SENZA_MANO:
            return "SENZA MANO (toglila dall'inquadratura)"
        return NOMI_ESERCIZI[self.esercizio]


def programma(esercizi: Sequence[int], secondi_esercizio: float, secondi_vuoto: float) -> tuple[Tratto, ...]:
    """Il programma della registrazione: tratto vuoto, gli esercizi, tratto vuoto."""
    tratti = [Tratto(e, secondi_esercizio) for e in esercizi]
    if secondi_vuoto > 0:
        tratti = [Tratto(SENZA_MANO, secondi_vuoto), *tratti, Tratto(SENZA_MANO, secondi_vuoto)]
    return tuple(tratti)


def _lista_esercizi(testo: str) -> tuple[int, ...]:
    """Converte "0,1,4" in (0, 1, 4); i valori li controlla ConfigRegistrazione."""
    try:
        return tuple(int(parte) for parte in testo.split(",") if parte.strip())
    except ValueError as errore:
        raise argparse.ArgumentTypeError(f"Lista di esercizi non valida: '{testo}'") from errore


def costruisci_parser() -> argparse.ArgumentParser:
    """I parametri della riga di comando (stessi nomi di pc_paziente.py e controlla_webcam.py)."""
    base = ConfigRegistrazione()
    parser = argparse.ArgumentParser(description="Registra un video della mano, guidando gli esercizi 0-5")
    parser.add_argument("--camera", type=int, default=base.camera, help="numero della webcam (default: %(default)s)")
    parser.add_argument("--backend", choices=BACKEND_WEBCAM, default=base.backend,
                        help="come Windows legge la webcam (default: %(default)s)")
    parser.add_argument("--risoluzione", type=risoluzione_da_testo, default=(base.larghezza, base.altezza),
                        help="dimensioni delle immagini salvate, es. 640x480 (default)")
    parser.add_argument("--fps", type=float, default=base.fps,
                        help="tetto di immagini al secondo, dichiarato anche nel file (default: %(default)s)")
    parser.add_argument("--esercizi", type=_lista_esercizi, default=base.esercizi,
                        help="esercizi da registrare in ordine, es. 0,1,4 (default: tutti)")
    parser.add_argument("--secondi-esercizio", type=float, default=base.secondi_esercizio,
                        help="secondi per esercizio (default: %(default)s)")
    parser.add_argument("--secondi-vuoto", type=float, default=base.secondi_vuoto,
                        help="secondi senza mano all'inizio e alla fine, 0 = nessuno (default: %(default)s)")
    parser.add_argument("--secondi-preparazione", type=float, default=base.secondi_preparazione,
                        help="secondi iniziali letti e buttati (default: %(default)s)")
    parser.add_argument("--cartella", type=Path, default=base.cartella,
                        help="dove salvare video e .json (default: la cartella video qui accanto)")
    parser.add_argument("--nome", default=base.nome, help="inizio del nome dei file (default: %(default)s)")
    parser.add_argument("--senza-anteprima", action="store_true",
                        help="nessuna finestra: ci si ferma solo per durata o con Ctrl+C nel terminale")
    return parser


def config_da_argomenti(args: argparse.Namespace) -> ConfigRegistrazione:
    """Dagli argomenti della riga di comando alla configurazione (ValueError se non vanno bene)."""
    return ConfigRegistrazione(
        camera=args.camera, backend=args.backend, larghezza=args.risoluzione[0], altezza=args.risoluzione[1],
        fps=args.fps, esercizi=tuple(args.esercizi), secondi_esercizio=args.secondi_esercizio,
        secondi_vuoto=args.secondi_vuoto, secondi_preparazione=args.secondi_preparazione,
        cartella=args.cartella, nome=args.nome, anteprima=not args.senza_anteprima,
    )
