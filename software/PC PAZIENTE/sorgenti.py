"""
SORGENTI.PY - Da dove arrivano le immagini del PC paziente
==========================================================
Tre sorgenti, tutte con immagini BGR della dimensione scelta (640x480 di base):

- webcam: è la webcam a dettare il ritmo. Si prende ogni immagine appena è
  pronta, ma mai più di "fps" al secondo: se la webcam ne fa 60, una su due
  viene saltata; se ne fa 40, una su quattro. Così nessuna immagine parte due
  volte e le immagini vecchie non restano ad aspettare dentro il driver;
- video: un file, al ritmo richiesto e alla sua velocità reale (un video a
  60 fps mandato a 30 salta un'immagine su due); ricomincia quando finisce;
- sintetica: immagini senza mano, solo per provare la catena.

Se l'immagine ha proporzioni diverse (es. 16:9 invece di 4:3) si ritaglia la
parte centrale invece di schiacciarla: la mano mantiene le sue proporzioni.

Il lavoro lento (attesa della webcam, compressione JPEG) gira in un thread a
parte, il "produttore": il ciclo asyncio resta libero di ricevere e i tempi
t11 e t12 non vengono presi in ritardo.
"""

from __future__ import annotations

import asyncio
import logging
import math
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Protocol

import cv2
import numpy as np

from config import ConfigPaziente
from orologio import OrologioPreciso

logger = logging.getLogger("pc_paziente")

BACKEND_OPENCV = {"auto": cv2.CAP_ANY, "dshow": cv2.CAP_DSHOW, "msmf": cv2.CAP_MSMF}
_MARGINE_LIMITATORE = 0.6     # mai due immagini a meno di 0,6 intervalli l'una dall'altra
_GETTONI_MAX = 2.0            # quante immagini "di scorta" può accumulare il limitatore
_FOTO_IN_CODA_MAX = 2         # oltre, la foto più vecchia si butta (vedi CodaFoto)
_AVVISO_OGNI = 30             # ogni quante foto buttate si scrive un avviso


class CatturaVideo(Protocol):
    """La parte di cv2.VideoCapture usata qui (nei test si usa una cattura finta)."""

    def read(self) -> tuple[bool, np.ndarray | None]: ...
    def set(self, proprieta: int, valore: float) -> bool: ...
    def get(self, proprieta: int) -> float: ...
    def release(self) -> None: ...


class Sorgente(Protocol):
    """Una sorgente di immagini: prossima() aspetta il momento giusto e la restituisce."""

    def prossima(self) -> np.ndarray: ...
    def chiudi(self) -> None: ...
    def info(self) -> dict[str, Any]: ...


@dataclass(frozen=True)
class FotoPronta:
    """Un'immagine compressa, pronta da spedire."""

    frame_id: int
    t_cattura_ns: int           # l'immagine è arrivata dalla sorgente
    t_pronta_ns: int            # la compressione JPEG è finita
    jpeg: bytes


def adatta_formato(immagine: np.ndarray, larghezza: int, altezza: int) -> np.ndarray:
    """Ritaglia al centro le proporzioni giuste (es. da 16:9 a 4:3), poi ridimensiona.

    Args:
        immagine: immagine BGR di qualsiasi dimensione.
        larghezza: larghezza voluta, in pixel.
        altezza: altezza voluta, in pixel.

    Returns:
        L'immagine larghezza x altezza, senza deformare la mano.
    """
    alta, larga = immagine.shape[:2]
    if (larga, alta) == (larghezza, altezza):
        return immagine
    if larga * altezza > alta * larghezza:                  # troppo larga: si tagliano i lati
        nuova = round(alta * larghezza / altezza)
        inizio = (larga - nuova) // 2
        immagine = immagine[:, inizio:inizio + nuova]
    elif larga * altezza < alta * larghezza:                # troppo alta: si tagliano sopra e sotto
        nuova = round(larga * altezza / larghezza)
        inizio = (alta - nuova) // 2
        immagine = immagine[inizio:inizio + nuova, :]
    rimpicciolisce = immagine.shape[1] > larghezza
    return cv2.resize(immagine, (larghezza, altezza),
                      interpolation=cv2.INTER_AREA if rimpicciolisce else cv2.INTER_LINEAR)


class Ritmo:
    """Scandisce il tempo per le sorgenti senza un orologio proprio (video e sintetica)."""

    def __init__(self, fps: float) -> None:
        self._intervallo_s = 1.0 / fps
        self._prossima_s: float | None = None

    def aspetta(self) -> None:
        """Aspetta il prossimo istante della griglia (time.sleep è preciso con Python >= 3.11).

        Se si è in ritardo di più di un intervallo, gli istanti persi si saltano
        invece di recuperarli con una raffica di immagini.
        """
        adesso = time.perf_counter()
        if self._prossima_s is None:
            self._prossima_s = adesso
        elif self._prossima_s > adesso:
            time.sleep(self._prossima_s - adesso)
        self._prossima_s += self._intervallo_s
        ritardo = time.perf_counter() - self._prossima_s
        if ritardo >= 0:                    # istanti persi: si riparte dal primo ancora nel futuro
            self._prossima_s += (math.floor(ritardo / self._intervallo_s) + 1) * self._intervallo_s


class SorgenteSintetica:
    """Immagini senza mano (un quadrato che si sposta): solo per provare la catena."""

    def __init__(self, larghezza: int, altezza: int, fps: float) -> None:
        self._larghezza, self._altezza, self._fps = larghezza, altezza, fps
        self._ritmo = Ritmo(fps)
        self._contatore = 0

    def prossima(self) -> np.ndarray:
        """La prossima immagine, al ritmo richiesto."""
        self._ritmo.aspetta()
        immagine = np.full((self._altezza, self._larghezza, 3), 90, dtype=np.uint8)
        lato = max(self._altezza // 6, 8)
        x = (self._contatore * 7) % max(self._larghezza - lato, 1)
        y = (self._altezza - lato) // 2
        cv2.rectangle(immagine, (x, y), (x + lato, y + lato), (200, 200, 200), -1)
        cv2.putText(immagine, f"frame {self._contatore}", (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2)
        self._contatore += 1
        return immagine

    def chiudi(self) -> None:
        """Niente da liberare."""

    def info(self) -> dict[str, Any]:
        """Descrizione della sorgente (per run_info.json)."""
        return {"tipo": "sintetica", "larghezza": self._larghezza, "altezza": self._altezza,
                "fps_richiesti": self._fps}


class SorgenteVideo:
    """Un file video, al ritmo richiesto e alla sua velocità reale; ricomincia quando finisce."""

    def __init__(self, cattura: CatturaVideo, nome: str, larghezza: int, altezza: int, fps: float) -> None:
        self._cattura, self._nome = cattura, nome
        self._larghezza, self._altezza, self._fps = larghezza, altezza, fps
        fps_video = cattura.get(cv2.CAP_PROP_FPS)
        self._fps_video = fps_video if math.isfinite(fps_video) and fps_video > 0 else fps
        self._passo = self._fps_video / fps         # immagini del video per ogni immagine spedita
        self._ritmo = Ritmo(fps)
        self._posizione = 0.0                       # quale immagine del video serve adesso
        self._lette = 0                             # quante immagini del video sono state lette
        self._ultima: np.ndarray | None = None

    def prossima(self) -> np.ndarray:
        """La prossima immagine: alcune si saltano o si ripetono per seguire la velocità del video."""
        self._ritmo.aspetta()
        while self._lette <= int(self._posizione):
            ok, immagine = self._cattura.read()
            if ok and immagine is not None:
                self._ultima = immagine
                self._lette += 1
                continue
            if self._lette == 0:
                raise RuntimeError(f"Il video {self._nome} non contiene immagini leggibili")
            self._cattura.set(cv2.CAP_PROP_POS_FRAMES, 0)    # fine del video: si ricomincia
            self._posizione -= self._lette
            self._lette = 0
        self._posizione += self._passo
        assert self._ultima is not None
        return adatta_formato(self._ultima, self._larghezza, self._altezza)

    def chiudi(self) -> None:
        """Chiude il file video."""
        self._cattura.release()

    def info(self) -> dict[str, Any]:
        """Descrizione della sorgente (per run_info.json)."""
        return {"tipo": "video", "file": self._nome, "fps_video": round(self._fps_video, 3),
                "larghezza": self._larghezza, "altezza": self._altezza, "fps_richiesti": self._fps}


class SorgenteWebcam:
    """Una webcam: detta lei il ritmo, con un tetto di "fps" immagini al secondo.

    Il tetto funziona a gettoni: ogni secondo arrivano "fps" gettoni (al massimo
    2 di scorta) e ogni immagine spedita ne consuma uno; senza gettoni l'immagine
    si salta. In più due immagini non partono mai a meno di 0,6 intervalli.
    Si usa read() e non grab(): con DirectShow grab() torna subito senza
    aspettare l'immagine, e il ciclo girerebbe a vuoto.
    """

    def __init__(self, cattura: CatturaVideo, larghezza: int, altezza: int, fps: float,
                 descrizione: dict[str, Any], adesso: Callable[[], float] = time.perf_counter) -> None:
        """Prepara la webcam già aperta.

        Args:
            cattura: la webcam aperta (cv2.VideoCapture).
            larghezza: larghezza voluta delle immagini.
            altezza: altezza voluta delle immagini.
            fps: massimo di immagini al secondo.
            descrizione: dati della webcam da salvare in run_info.json.
            adesso: orologio in secondi (nei test se ne usa uno finto).
        """
        self._cattura = cattura
        self._larghezza, self._altezza = larghezza, altezza
        self._fps = fps
        self._intervallo_minimo_s = _MARGINE_LIMITATORE / fps
        self._adesso = adesso
        self._ultima_s = -math.inf
        self._gettoni = _GETTONI_MAX
        self._ultimi_gettoni_s = -math.inf
        self._descrizione = dict(descrizione)
        self.saltate = 0

    def prossima(self) -> np.ndarray:
        """Aspetta la prossima immagine della webcam; salta quelle oltre il tetto di fps."""
        while True:
            ok, immagine = self._cattura.read()     # aspetta l'immagine, con qualsiasi backend
            adesso = self._adesso()
            if not ok or immagine is None:
                raise RuntimeError("La webcam non manda più immagini (scollegata o usata da un altro programma?)")
            self._gettoni = min(self._gettoni + (adesso - self._ultimi_gettoni_s) * self._fps, _GETTONI_MAX)
            self._ultimi_gettoni_s = adesso
            if self._gettoni < 1.0 or adesso - self._ultima_s < self._intervallo_minimo_s:
                self.saltate += 1                   # la webcam va più veloce del richiesto
                continue
            self._gettoni -= 1.0
            self._ultima_s = adesso
            return adatta_formato(immagine, self._larghezza, self._altezza)

    def chiudi(self) -> None:
        """Rilascia la webcam."""
        self._cattura.release()

    def info(self) -> dict[str, Any]:
        """Descrizione della webcam (per run_info.json)."""
        return {**self._descrizione, "saltate_perche_troppo_veloce": self.saltate}


def apri_cattura_webcam(indice: int, backend: str, larghezza: int, altezza: int,
                        fps: float) -> tuple[cv2.VideoCapture, dict[str, Any]]:
    """Apre la webcam e le chiede dimensioni e ritmo (non tutte le webcam obbediscono).

    Returns:
        La webcam aperta e la sua descrizione (valori dichiarati dalla webcam).

    Raises:
        RuntimeError: se la webcam non si apre.
    """
    cattura = cv2.VideoCapture(indice, BACKEND_OPENCV[backend])
    if not cattura.isOpened():
        cattura.release()
        raise RuntimeError(f"Impossibile aprire la webcam {indice} (backend {backend}): "
                           "prova 'python controlla_webcam.py --elenca'")
    # MJPG prima delle dimensioni: senza compressione, sopra 640x480 molte webcam USB
    # non ce la fanno a 30 immagini/s (se la webcam non lo accetta, resta il suo formato)
    cattura.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter.fourcc(*"MJPG"))
    cattura.set(cv2.CAP_PROP_FRAME_WIDTH, larghezza)
    cattura.set(cv2.CAP_PROP_FRAME_HEIGHT, altezza)
    cattura.set(cv2.CAP_PROP_FPS, fps)
    codice = int(cattura.get(cv2.CAP_PROP_FOURCC))
    descrizione = {
        "tipo": "webcam",
        "indice": indice,
        "backend_richiesto": backend,
        "backend": cattura.getBackendName(),
        "formato_webcam": "".join(chr((codice >> 8 * i) & 0xFF) for i in range(4)).strip("\x00 ") or "?",
        "larghezza_webcam": int(cattura.get(cv2.CAP_PROP_FRAME_WIDTH)),
        "altezza_webcam": int(cattura.get(cv2.CAP_PROP_FRAME_HEIGHT)),
        "fps_dichiarati_webcam": round(cattura.get(cv2.CAP_PROP_FPS), 2),
        "larghezza": larghezza,
        "altezza": altezza,
        "fps_massimi": fps,
    }
    return cattura, descrizione


def apri_sorgente(cfg: ConfigPaziente) -> Sorgente:
    """Apre la sorgente indicata nei parametri.

    Raises:
        RuntimeError: se la webcam o il video non si aprono.
    """
    if cfg.sorgente == "sintetica":
        return SorgenteSintetica(cfg.larghezza, cfg.altezza, cfg.fps)
    if cfg.usa_webcam:
        cattura, descrizione = apri_cattura_webcam(cfg.camera, cfg.backend, cfg.larghezza, cfg.altezza, cfg.fps)
        return SorgenteWebcam(cattura, cfg.larghezza, cfg.altezza, cfg.fps, descrizione)
    cattura = cv2.VideoCapture(str(Path(cfg.sorgente)))
    if not cattura.isOpened():
        cattura.release()
        raise RuntimeError(f"Impossibile aprire il video '{cfg.sorgente}'")
    return SorgenteVideo(cattura, Path(cfg.sorgente).name, cfg.larghezza, cfg.altezza, cfg.fps)


class Produttore(threading.Thread):
    """Thread che prende le immagini dalla sorgente, le comprime e le consegna."""

    def __init__(self, sorgente: Sorgente, orologio: OrologioPreciso, qualita: int,
                 consegna: Callable[[FotoPronta], None],
                 alla_fine: Callable[[BaseException | None], None]) -> None:
        """Prepara il thread (parte con start()).

        Args:
            sorgente: da dove prendere le immagini.
            orologio: orologio preciso per t_cattura e t_pronta.
            qualita: qualità JPEG 1-100.
            consegna: chiamata con ogni foto pronta (dal thread del produttore).
            alla_fine: chiamata quando il thread finisce, con l'eventuale errore.
        """
        super().__init__(name="produttore", daemon=True)
        self._sorgente, self._orologio = sorgente, orologio
        self._parametri = [cv2.IMWRITE_JPEG_QUALITY, qualita]
        self._consegna, self._alla_fine = consegna, alla_fine
        self._fermo = threading.Event()

    def ferma(self) -> None:
        """Chiede al thread di fermarsi (finisce entro un'immagine)."""
        self._fermo.set()

    def run(self) -> None:
        """Ciclo del thread: prendi, comprimi, consegna."""
        errore: BaseException | None = None
        frame_id = 0
        try:
            while not self._fermo.is_set():
                immagine = self._sorgente.prossima()
                t_cattura_ns = self._orologio.ora_ns()
                ok, buffer = cv2.imencode(".jpg", immagine, self._parametri)
                if not ok:
                    raise RuntimeError("Compressione JPEG fallita")
                foto = FotoPronta(frame_id, t_cattura_ns, self._orologio.ora_ns(), buffer.tobytes())
                if self._fermo.is_set():
                    break
                self._consegna(foto)
                frame_id += 1
        except (RuntimeError, OSError, cv2.error) as problema:
            errore = problema
            logger.error("La sorgente delle immagini si è fermata: %s", problema)
        except Exception as problema:  # confine del thread: ogni errore va riportato al programma
            errore = problema
            logger.exception("Errore inatteso nel thread delle immagini")
        finally:
            self._alla_fine(errore)


class CodaFoto:
    """Coda corta tra il produttore e l'invio (si usa solo dal ciclo asyncio).

    Se il PC non riesce a spedire in tempo, la foto più vecchia si butta invece
    di fare coda: come nel server, il ritardo non si accumula mai. Le foto
    buttate si contano e lasciano un buco nei frame_id.
    """

    def __init__(self, massimo: int = _FOTO_IN_CODA_MAX) -> None:
        self._coda: asyncio.Queue[FotoPronta] = asyncio.Queue()
        self._massimo = massimo
        self.scartate = 0

    def metti(self, foto: FotoPronta) -> None:
        """Aggiunge una foto; se la coda è piena butta la più vecchia."""
        if self._coda.qsize() >= self._massimo:
            vecchia = self._coda.get_nowait()
            self.scartate += 1
            if self.scartate % _AVVISO_OGNI == 1:
                logger.warning("Il PC non riesce a spedire in tempo: buttata la foto %d (%d finora)",
                               vecchia.frame_id, self.scartate)
        self._coda.put_nowait(foto)

    async def prendi(self) -> FotoPronta:
        """Aspetta e restituisce la prossima foto da spedire."""
        return await self._coda.get()
