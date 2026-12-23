"""
LATENZA_WEBCAM.PY - Quanto ritarda la webcam? Un orologio sullo schermo dello ZBOOK
==================================================================================
Il punto 5 delle richieste chiede la latenza percepita: dalla mano vera alla mano vista nel
visore. pc_paziente.py misura da quando l'immagine arriva al programma (t_cattura);
qui si misura il pezzo prima: dentro la webcam (esposizione, trasferimento USB, driver).

Come funziona: lo schermo dello ZBOOK mostra un marcatore ArUco (un quadrato a
quadretti bianchi e neri). Ogni --cambio-ms (70) il marcatore cambia numero, e il
programma si segna l'ora in cui ha chiesto allo schermo di mostrare il numero nuovo.
La webcam inquadra lo schermo: in ogni foto si legge il numero, e il ritardo è

    t_cattura della foto (preso come in pc_paziente.py) − ora in cui quel numero è andato a schermo

Il numero resta fermo per 70 ms perché una foto è esposta per un po' (fino a 33 ms a
30 img/s): se cambiasse a ogni refresh, in una foto se ne mescolerebbero due o tre e non
se ne leggerebbe nessuno. Il prezzo è che la foto può essere stata scattata in un
momento qualunque dei 70 ms: il ritardo letto va dal ritardo vero fino a 70 ms in più.
Per questo il riepilogo dà anche il 5° percentile (vicino al ritardo vero) e la mediana
meno metà del tempo di cambio.

Contiene anche il tempo che lo schermo dello ZBOOK impiega a mostrare il numero (attesa
del refresh, composizione di Windows, pannello). Attenzione: l'esposizione automatica
davanti a uno schermo luminoso può essere diversa da quella davanti alla mano, e
l'esposizione fa parte del ritardo: il riepilogo salva i valori di esposizione della
webcam. La webcam si apre come in pc_paziente.py (stessi --backend, --risoluzione, --fps).

Uso (dalla cartella PC PAZIENTE, con il Python del progetto):
    python latenza_webcam.py --camera 0 --backend dshow --secondi 30
Prima ci sono --secondi-inquadratura (10) per puntare la webcam sullo schermo: a sinistra
si vede cosa vede la webcam (in negativo, così non si legge per sbaglio) e quante foto si
leggono; SPAZIO passa subito alla misura. Q o Esc fermano. --finestra = niente schermo intero.
Risultato: misure\\latenza_webcam_<nome>_<data_ora>\\latenza_webcam.csv e riepilogo.json,
salvati anche se la prova si interrompe.
Codice di uscita: 0 fatto; 1 errore (webcam, finestra) o prova interrotta; 2 troppo poche
foto lette (meno di 30, o meno della metà): webcam non puntata bene sullo schermo.
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import ctypes
import json
import logging
import math
import sys
import threading
import time
from collections import defaultdict, deque
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Optional, Protocol, Sequence

import cv2
import numpy as np

from config import BACKEND_WEBCAM, CARTELLA_BASE, nome_valido, risoluzione_da_testo
from orologio import OrologioPreciso
from registro_misure import statistiche
from sorgenti import CatturaVideo, SorgenteWebcam, apri_cattura_webcam

logger = logging.getLogger("latenza_webcam")

NUMERI = 1000                       # numeri del dizionario ArUco 4x4 (quadretti grandi: si leggono bene)
_TELA = (1422, 800)                 # 16:9 come lo schermo: Windows allarga la tela a tutta la finestra
_LATO_MARCATORE = 600
_ANTEPRIMA = (10, 10, 240, 180)     # x, y, larghezza, altezza: nella fascia a sinistra, lontano dal marcatore
_GIRO_MINIMO_S = 0.002              # il ciclo dello schermo non gira più spesso di così
_RITARDO_MASSIMO_NS = 500_000_000   # oltre 0,5 s la lettura non è credibile
_STORIA_NS = 2_000_000_000          # dei disegni si ricordano gli ultimi 2 s
_MINIMO_VALIDE = 30
_QUOTA_MINIMA = 0.5
_FINESTRA = "Latenza webcam - SPAZIO misura, Q o Esc chiude"
COLONNE = ("foto", "fase", "t_cattura_ns", "numero", "t_disegno_ns", "ritardo_ms")


@dataclass(frozen=True)
class Campione:
    """Una foto della webcam: il numero letto e, se credibile, il ritardo."""

    foto: int
    fase: str                       # "inquadratura" o "misura"
    t_cattura_ns: int
    numero: Optional[int]
    t_disegno_ns: Optional[int]
    ritardo_ms: Optional[float]


class TabellaDisegni:
    """Quando è stato chiesto allo schermo di mostrare ogni numero (solo gli ultimi secondi)."""

    def __init__(self, storia_ns: int = _STORIA_NS) -> None:
        """Prepara una tabella vuota; storia_ns = per quanto si ricorda un disegno."""
        self._per_numero: dict[int, deque[int]] = defaultdict(deque)
        self._storia_ns = storia_ns
        self._lucchetto = threading.Lock()

    def registra(self, numero: int, t_ns: int) -> None:
        """Il numero sta per andare a schermo per la prima volta all'ora t_ns."""
        with self._lucchetto:
            tempi = self._per_numero[numero]
            tempi.append(t_ns)
            while tempi[0] < t_ns - self._storia_ns:
                tempi.popleft()

    def ora_di(self, numero: int, t_cattura_ns: int) -> Optional[int]:
        """L'ultima volta che il numero è andato a schermo prima della foto (None se mai)."""
        with self._lucchetto:
            prima = [t for t in self._per_numero.get(numero, ()) if t <= t_cattura_ns]
        return max(prima) if prima else None


def crea_rilevatore() -> cv2.aruco.ArucoDetector:
    """Il lettore dei marcatori ArUco 4x4 (non legge i marcatori in negativo)."""
    dizionario = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_1000)
    return cv2.aruco.ArucoDetector(dizionario, cv2.aruco.DetectorParameters())


def leggi_numero(immagine: np.ndarray, rilevatore: cv2.aruco.ArucoDetector) -> Optional[int]:
    """Il numero del marcatore più grande nella foto (None se non se ne legge nessuno)."""
    grigia = cv2.cvtColor(immagine, cv2.COLOR_BGR2GRAY) if immagine.ndim == 3 else immagine
    angoli, numeri, _ = rilevatore.detectMarkers(grigia)
    if numeri is None or len(numeri) == 0:
        return None
    aree = [abs(cv2.contourArea(a.reshape(-1, 2))) for a in angoli]
    return int(numeri[int(np.argmax(aree))][0])


def tela_con_numero(numero: int, dizionario: cv2.aruco.Dictionary) -> np.ndarray:
    """Tela bianca (BGR) con il marcatore del numero al centro, con il margine bianco che serve a leggerlo."""
    larghezza, altezza = _TELA
    tela = np.full((altezza, larghezza), 255, np.uint8)
    x, y = (larghezza - _LATO_MARCATORE) // 2, (altezza - _LATO_MARCATORE) // 2
    tela[y:y + _LATO_MARCATORE, x:x + _LATO_MARCATORE] = \
        cv2.aruco.generateImageMarker(dizionario, numero, _LATO_MARCATORE)
    return cv2.cvtColor(tela, cv2.COLOR_GRAY2BGR)


def con_anteprima(tela: np.ndarray, anteprima: Optional[np.ndarray], quota: float, restano_s: float) -> np.ndarray:
    """Durante l'inquadratura: cosa vede la webcam (in negativo) e quante foto si leggono, a sinistra."""
    x, y, larghezza, altezza = _ANTEPRIMA
    if anteprima is not None:
        piccola = cv2.resize(anteprima, (larghezza, altezza), interpolation=cv2.INTER_AREA)
        tela[y:y + altezza, x:x + larghezza] = 255 - piccola     # in negativo: il lettore non la scambia per il marcatore
    cv2.putText(tela, f"lette {quota:.0%}", (20, 240), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2)
    cv2.putText(tela, f"misura tra {max(restano_s, 0):.0f} s", (20, 280), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
    cv2.putText(tela, "SPAZIO = subito", (20, 315), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
    return tela


def campione(foto: int, fase: str, t_cattura_ns: int, numero: Optional[int],
             tabella: TabellaDisegni) -> Campione:
    """Abbina la foto al momento in cui il suo numero è andato a schermo."""
    t_disegno = tabella.ora_di(numero, t_cattura_ns) if numero is not None else None
    if t_disegno is None or not 0 <= t_cattura_ns - t_disegno <= _RITARDO_MASSIMO_NS:
        return Campione(foto, fase, t_cattura_ns, numero, t_disegno, None)
    return Campione(foto, fase, t_cattura_ns, numero, t_disegno, round((t_cattura_ns - t_disegno) / 1e6, 3))


class Schermo(Protocol):
    """Dove si mostra la tela (nei test se ne usa uno finto)."""

    def mostra(self, immagine: np.ndarray) -> int: ...
    def aperta(self) -> bool: ...
    def chiudi(self) -> None: ...


class SchermoOpenCV:
    """Una finestra OpenCV, di solito a schermo intero."""

    def __init__(self, schermo_intero: bool) -> None:
        """Apre la finestra."""
        cv2.namedWindow(_FINESTRA, cv2.WINDOW_NORMAL)
        if schermo_intero:
            cv2.setWindowProperty(_FINESTRA, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)

    def mostra(self, immagine: np.ndarray) -> int:
        """Mostra l'immagine; restituisce il tasto premuto (-1 se nessuno)."""
        cv2.imshow(_FINESTRA, immagine)
        return cv2.waitKey(1)

    def aperta(self) -> bool:
        """Falso se la finestra è stata chiusa con la X."""
        return cv2.getWindowProperty(_FINESTRA, cv2.WND_PROP_VISIBLE) >= 1

    def chiudi(self) -> None:
        """Chiude la finestra."""
        with contextlib.suppress(cv2.error):
            cv2.destroyWindow(_FINESTRA)


class LettoreWebcam(threading.Thread):
    """Thread che legge le foto, ne legge il numero e registra i campioni."""

    def __init__(self, sorgente: SorgenteWebcam, orologio: OrologioPreciso,
                 tabella: TabellaDisegni) -> None:
        """Prepara il thread (parte con start())."""
        super().__init__(name="latenza_webcam", daemon=True)
        self._sorgente, self._orologio, self._tabella = sorgente, orologio, tabella
        self._rilevatore = crea_rilevatore()
        self._fermo = threading.Event()
        self._lucchetto = threading.Lock()
        self._campioni: list[Campione] = []
        self.fase = "inquadratura"
        self.ultima: Optional[np.ndarray] = None
        self.errore: Optional[BaseException] = None

    def ferma(self) -> None:
        """Chiede al thread di fermarsi dopo la foto in corso."""
        self._fermo.set()

    def campioni(self) -> list[Campione]:
        """Copia dei campioni raccolti finora."""
        with self._lucchetto:
            return list(self._campioni)

    def quota_recente(self, quante: int = 30) -> float:
        """Su quante delle ultime foto il ritardo è stato letto (0-1)."""
        with self._lucchetto:
            ultime = self._campioni[-quante:]
        return sum(c.ritardo_ms is not None for c in ultime) / len(ultime) if ultime else 0.0

    def run(self) -> None:
        """Ciclo: aspetta la foto, prende l'ora come pc_paziente.py, legge il numero."""
        foto = 0
        try:
            while not self._fermo.is_set():
                immagine = self._sorgente.prossima()
                t_cattura = self._orologio.ora_ns()        # come il Produttore di sorgenti.py
                numero = leggi_numero(immagine, self._rilevatore)
                nuovo = campione(foto, self.fase, t_cattura, numero, self._tabella)
                with self._lucchetto:
                    self._campioni.append(nuovo)
                    self.ultima = immagine
                foto += 1
        except (RuntimeError, OSError, cv2.error) as problema:
            self.errore = problema
            logger.error("La webcam si è fermata: %s", problema)
        except Exception as problema:  # confine del thread: ogni errore va riportato al programma
            self.errore = problema
            logger.exception("Errore inatteso nel thread della webcam")


def misura(schermo: Schermo, lettore: LettoreWebcam, tabella: TabellaDisegni, orologio: OrologioPreciso,
           secondi_inquadratura: float, secondi: float, cambio_s: float,
           adesso: Callable[[], float] = time.perf_counter) -> str:
    """Ciclo dello schermo: un numero nuovo ogni cambio_s. Restituisce perché si è fermato."""
    dizionario = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_1000)
    numero, inizio, inizio_misura, ultimo_cambio = 0, adesso(), None, None
    tela_numero = tela_con_numero(numero, dizionario)
    while True:
        giro = adesso()
        if inizio_misura is None and giro - inizio >= secondi_inquadratura:
            inizio_misura, lettore.fase = giro, "misura"
        if inizio_misura is not None and giro - inizio_misura >= secondi:
            return "durata"
        if lettore.errore is not None or not lettore.is_alive():
            return "webcam"
        nuovo =ultimo_cambio is None or giro - ultimo_cambio >= cambio_s
        if nuovo and ultimo_cambio is not None:
            numero = (numero + 1) % NUMERI
            tela_numero = tela_con_numero(numero, dizionario)
        if nuovo:
            ultimo_cambio = giro
        tela = tela_numero
        if inizio_misura is None:
            tela = con_anteprima(tela_numero.copy(), lettore.ultima, lettore.quota_recente(),
                                 secondi_inquadratura - (giro - inizio))
        if nuovo:       # solo la PRIMA volta che il numero va a schermo, e prima di chiederlo: stima per eccesso
            tabella.registra(numero, orologio.ora_ns())
        tasto = schermo.mostra(tela) & 0xFF
        if tasto in (ord("q"), ord("Q"), 27):
            return "fermata a mano"
        if not schermo.aperta():
            return "finestra chiusa"
        if tasto == ord(" ") and inizio_misura is None:
            inizio_misura, lettore.fase = adesso(), "misura"
        attesa = _GIRO_MINIMO_S - (adesso() - giro)
        if attesa > 0:
            time.sleep(attesa)


def riepilogo(campioni: Sequence[Campione], cambio_ms: float) -> dict[str, Any]:
    """Quante foto, quante lette, ritmo della webcam e statistiche del ritardo (fase di misura)."""
    in_misura = [c for c in campioni if c.fase == "misura"]
    ritardi = [c.ritardo_ms for c in in_misura if c.ritardo_ms is not None]
    tempi = [c.t_cattura_ns for c in in_misura]
    durata_s = (tempi[-1] - tempi[0]) / 1e9 if len(tempi) > 1 else 0.0
    statistica: dict[str, Any] = dict(statistiche(ritardi))
    statistica["p5"] = round(float(np.percentile(ritardi, 5)), 3) if ritardi else None
    statistica["minimo"] = round(min(ritardi), 3) if ritardi else None
    mediana = statistica["mediana"]
    return {
        "foto": len(in_misura),
        "numeri_letti": sum(c.numero is not None for c in in_misura),
        "ritardi_validi": len(ritardi),
        "quota_valide": round(len(ritardi) / len(in_misura), 3) if in_misura else 0.0,
        "fps_webcam": round((len(tempi) - 1) / durata_s, 2) if durata_s > 0 else None,
        "cambio_ms": cambio_ms,
        "ritardo_ms": statistica,
        "stima_ritardo_ms": {        # il numero resta fermo cambio_ms: la foto cade a caso in quella finestra
            "p5": statistica["p5"],
            "mediana_meno_meta_cambio": round(mediana - cambio_ms / 2, 3) if mediana is not None else None,
        },
    }


def codice_uscita(sintesi: dict[str, Any]) -> int:
    """0 se ci sono abbastanza ritardi letti, altrimenti 2."""
    return 0 if sintesi["ritardi_validi"] >= _MINIMO_VALIDE and sintesi["quota_valide"] >= _QUOTA_MINIMA else 2


def cartella_libera(base: Path, nome: str, quando: datetime) -> Path:
    """misure\\latenza_webcam_<nome>_<data_ora>, con _2, _3... se esiste già."""
    cartella = base / f"latenza_webcam_{nome}_{quando:%Y%m%d_%H%M%S}"
    numero = 2
    while cartella.exists():
        cartella = base / f"latenza_webcam_{nome}_{quando:%Y%m%d_%H%M%S}_{numero}"
        numero += 1
    return cartella


def salva(cartella: Path, campioni: Sequence[Campione], sintesi: dict[str, Any], info: dict[str, Any]) -> None:
    """Scrive latenza_webcam.csv (una riga per foto) e riepilogo.json."""
    cartella.mkdir(parents=True, exist_ok=False)
    with open(cartella / "latenza_webcam.csv", "w", newline="", encoding="utf-8") as file:
        scrittore = csv.DictWriter(file, fieldnames=COLONNE)
        scrittore.writeheader()
        for c in campioni:
            scrittore.writerow({k: ("" if v is None else v) for k, v in asdict(c).items()})
    with open(cartella / "riepilogo.json", "w", encoding="utf-8") as file:
        json.dump({**info, "riepilogo": sintesi}, file, ensure_ascii=False, indent=2)


def leggi_esposizione(cattura: CatturaVideo) -> dict[str, float]:
    """Esposizione della webcam come la dichiara il driver (si legge solo a thread fermo)."""
    return {"esposizione": cattura.get(cv2.CAP_PROP_EXPOSURE),
            "esposizione_automatica": cattura.get(cv2.CAP_PROP_AUTO_EXPOSURE)}


def _timer_preciso(pila: contextlib.ExitStack) -> None:
    """Su Windows: sleep e waitKey al millisecondo (come registra_video_mano.py)."""
    if sys.platform != "win32":
        return
    winmm = ctypes.windll.winmm                      # type: ignore[attr-defined]
    if winmm.timeBeginPeriod(1) == 0:
        pila.callback(winmm.timeEndPeriod, 1)


def leggi_argomenti(argv: Optional[Sequence[str]]) -> argparse.Namespace:
    """Parametri da riga di comando."""
    parser = argparse.ArgumentParser(description="Ritardo della webcam con un orologio sullo schermo")
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--backend", choices=BACKEND_WEBCAM, default="dshow")
    parser.add_argument("--risoluzione", type=risoluzione_da_testo, default=(640, 480))
    parser.add_argument("--fps", type=float, default=30.0)
    parser.add_argument("--secondi", type=float, default=30.0, help="durata della misura (default: %(default)s)")
    parser.add_argument("--secondi-inquadratura", type=float, default=10.0,
                        help="tempo per puntare la webcam sullo schermo (default: %(default)s)")
    parser.add_argument("--cambio-ms", type=float, default=70.0,
                        help="ogni quanto cambia il numero; più alto se si leggono poche foto (default: %(default)s)")
    parser.add_argument("--finestra", action="store_true", help="finestra normale invece dello schermo intero")
    parser.add_argument("--nome", default="prova", help="etichetta della cartella dei risultati")
    parser.add_argument("--cartella-misure", type=Path, default=CARTELLA_BASE / "misure")
    args = parser.parse_args(argv)
    valori = (args.secondi, args.secondi_inquadratura, args.fps, args.cambio_ms)
    if not all(math.isfinite(v) for v in valori):
        parser.error("i numeri devono essere finiti")
    if args.secondi <= 0 or args.secondi_inquadratura < 0 or not 1 <= args.fps <= 120:
        parser.error("--secondi > 0, --secondi-inquadratura >= 0, --fps da 1 a 120")
    if not 10 <= args.cambio_ms <= 400:
        parser.error("--cambio-ms da 10 a 400")
    if min(args.risoluzione) < 16:
        parser.error("--risoluzione almeno 16x16")
    if not nome_valido(args.nome):
        parser.error("--nome: da 1 a 64 caratteri tra lettere, numeri, '_' e '-'")
    return args


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Apre webcam e schermo, misura, salva (anche se interrotta) e stampa il riepilogo."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    args = leggi_argomenti(argv)
    larghezza, altezza = args.risoluzione
    orologio = OrologioPreciso()
    try:
        cattura, descrizione = apri_cattura_webcam(args.camera, args.backend, larghezza, altezza, args.fps)
    except RuntimeError as problema:
        logger.error("%s", problema)
        return 1
    esposizione = {"inizio": leggi_esposizione(cattura), "fine": None}
    sorgente = SorgenteWebcam(cattura, larghezza, altezza, args.fps, descrizione)
    tabella = TabellaDisegni()
    lettore = LettoreWebcam(sorgente, orologio, tabella)
    motivo, interrotta = "?", False
    try:
        with contextlib.ExitStack() as pila:
            _timer_preciso(pila)
            schermo = SchermoOpenCV(schermo_intero=not args.finestra)
            pila.callback(schermo.chiudi)
            lettore.start()
            motivo = misura(schermo, lettore, tabella, orologio, args.secondi_inquadratura, args.secondi,
                            args.cambio_ms / 1000)
    except (cv2.error, OSError, RuntimeError) as problema:
        motivo, interrotta = f"errore: {problema}", True
        logger.error("Prova interrotta: %s", problema)
    except KeyboardInterrupt:
        motivo, interrotta = "Ctrl+C", True
    finally:
        lettore.ferma()
        if lettore.ident is not None:
            lettore.join(timeout=3.0)
        if lettore.is_alive():      # bloccato dentro read(): rilasciare adesso potrebbe far cadere il programma
            logger.warning("La webcam non risponde: non la rilascio (si libera alla chiusura del programma)")
        else:
            esposizione["fine"] = leggi_esposizione(cattura)
            sorgente.chiudi()
    campioni = lettore.campioni()
    sintesi = riepilogo(campioni, args.cambio_ms)
    cartella = cartella_libera(args.cartella_misure, args.nome, datetime.now())
    salva(cartella, campioni, sintesi, {
        "ruolo": "latenza_webcam", "motivo_fine": motivo,
        "errore_webcam": None if lettore.errore is None else str(lettore.errore),
        "parametri": {k: str(v) for k, v in vars(args).items()},
        "webcam": sorgente.info(), "esposizione_webcam": esposizione, "orologio": orologio.info(),
        "nota": "ritardo = t_cattura − ora in cui il numero è stato chiesto allo schermo per la prima volta. "
                "Contiene il ritardo dello schermo dello ZBOOK e fino a cambio_ms in più (la foto cade a caso "
                "mentre il numero è fermo): stima del ritardo della webcam = p5, o mediana − cambio_ms/2. "
                "L'esposizione davanti allo schermo può essere diversa da quella davanti alla mano.",
    })
    r, stima = sintesi["ritardo_ms"], sintesi["stima_ritardo_ms"]
    logger.info("Foto in misura %d, ritardi letti %d (%.0f%%), webcam a %s img/s", sintesi["foto"],
                sintesi["ritardi_validi"], 100 * sintesi["quota_valide"], sintesi["fps_webcam"])
    if r["n"]:
        logger.info("Ritardo webcam + schermo: mediana %.1f ms, p5 %.1f, p95 %.1f (numero fermo %g ms)",
                    r["mediana"], r["p5"], r["p95"], args.cambio_ms)
        logger.info("Stima del ritardo della webcam: %.1f ms (p5), %.1f ms (mediana - %g)",
                    stima["p5"], stima["mediana_meno_meta_cambio"], args.cambio_ms / 2)
    logger.info("Risultati in %s", cartella)
    if interrotta or lettore.errore is not None:
        return 1
    codice = codice_uscita(sintesi)
    if codice == 2:
        logger.warning("Troppo poche foto lette: avvicina la webcam allo schermo, dritta; "
                       "se non basta riprova con --cambio-ms 120")
    return codice


if __name__ == "__main__":
    sys.exit(main())
