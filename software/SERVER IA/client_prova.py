"""
CLIENT_PROVA.PY - Finto PC paziente per provare il SERVER IA
============================================================
Serve a verificare il server da solo, prima di avere il vero PC paziente e
il visore. Fa tre cose:
1. manda immagini al server, 30 al secondo: dalla webcam, da un file video,
   oppure sintetiche (senza mano: servono solo a provare la catena);
2. riceve MANO e GIUDIZIO e calcola i tempi di ogni frame:
       totale = t_arrivo - t1    (solo l'orologio di questo PC)
       server = t5 - t4          (solo l'orologio del server)
       rete   = totale - server  (andata + ritorno, senza sincronizzare nulla)
3. ogni secondo manda un PING per stimare lo scarto tra i due orologi (come NTP).

I risultati vanno in misure/<prova>_client_<data_ora>/.

Esempi:
    python client_prova.py --sorgente sintetica --secondi 20
    python client_prova.py --server ws://192.0.2.117:8765/paziente --sorgente webcam --secondi 60
    python client_prova.py --sorgente video_prova.mp4
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from websockets.asyncio.client import ClientConnection, connect
from websockets.exceptions import ConnectionClosed

from config import nome_valido
from orologio import OrologioPreciso
from protocollo import (
    MAX_BYTE_JPEG, ErroreProtocollo, MessaggioFrame, MessaggioGiudizio, MessaggioMano,
    MessaggioPing, MessaggioPong, codifica_frame, codifica_ping, decodifica,
)
from registro_misure import RegistroMisure, info_ambiente, statistiche

logger = logging.getLogger("client_prova")

CARTELLA_BASE = Path(__file__).resolve().parent
FILE_MESSAGGI = "client_messaggi.csv"
FILE_PING = "client_ping.csv"
COLONNE_MESSAGGI = (
    "tipo", "frame_id", "t1_ns", "t4_ns", "t_server_ns", "t_arrivo_ns", "totale_us",
    "server_us", "rete_us", "mano_presente", "esercizio", "gesto", "esito", "confidenza",
)
COLONNE_PING = ("seq", "t_a_ns", "t_b_ns", "t_c_ns", "t_d_ns", "rtt_us", "scarto_us")
LARGHEZZA, ALTEZZA = 640, 480
_INTERVALLO_PING_S = 1.0
_ATTESA_ULTIME_RISPOSTE_S = 1.0


class SorgenteImmagini:
    """Immagini BGR 640x480: sintetiche, da webcam (indice) o da un file video."""

    def __init__(self, sorgente: str) -> None:
        self._contatore = 0
        self._cattura: cv2.VideoCapture | None = None
        self._da_file = False
        if sorgente == "sintetica":
            return
        if sorgente == "webcam" or sorgente.isdigit():
            self._cattura = cv2.VideoCapture(0 if sorgente == "webcam" else int(sorgente))
            self._cattura.set(cv2.CAP_PROP_FRAME_WIDTH, LARGHEZZA)
            self._cattura.set(cv2.CAP_PROP_FRAME_HEIGHT, ALTEZZA)
        else:
            if not Path(sorgente).is_file():
                raise FileNotFoundError(f"Video non trovato: {sorgente}")
            self._cattura = cv2.VideoCapture(sorgente)
            self._da_file = True
        if not self._cattura.isOpened():
            raise RuntimeError(f"Impossibile aprire la sorgente '{sorgente}'")

    def leggi(self) -> np.ndarray:
        """La prossima immagine (il video ricomincia quando finisce)."""
        if self._cattura is None:
            return self._sintetica()
        ok, immagine = self._cattura.read()
        if not ok and self._da_file:
            self._cattura.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ok, immagine = self._cattura.read()
        if not ok:
            raise RuntimeError("Lettura dell'immagine fallita")
        if immagine.shape[:2] != (ALTEZZA, LARGHEZZA):
            immagine = cv2.resize(immagine, (LARGHEZZA, ALTEZZA))
        return immagine

    def chiudi(self) -> None:
        """Rilascia la webcam o il file video."""
        if self._cattura is not None:
            self._cattura.release()

    def _sintetica(self) -> np.ndarray:
        immagine = np.full((ALTEZZA, LARGHEZZA, 3), 90, dtype=np.uint8)
        x = (self._contatore * 7) % (LARGHEZZA - 80)
        cv2.rectangle(immagine, (x, 200), (x + 80, 280), (200, 200, 200), -1)
        cv2.putText(immagine, f"frame {self._contatore}", (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2)
        self._contatore += 1
        return immagine


class StatoClient:
    """Contatori e tempi raccolti durante la prova."""

    def __init__(self) -> None:
        self.frame_inviati = 0
        self.mani_ricevute = 0
        self.mani_presenti = 0
        self.giudizi_ricevuti = 0
        self.tempi: dict[str, list[float]] = {nome: [] for nome in (
            "mano_totale_us", "mano_server_us", "mano_rete_us",
            "giudizio_totale_us", "giudizio_server_us", "giudizio_rete_us",
            "ping_rtt_us", "ping_scarto_us",
        )}

    def riepilogo(self) -> dict[str, Any]:
        """Riepilogo della prova, salvato in run_info.json."""
        return {
            "frame_inviati": self.frame_inviati,
            "mani_ricevute": self.mani_ricevute,
            "mani_presenti_percento": round(100 * self.mani_presenti / max(self.mani_ricevute, 1), 1),
            "giudizi_ricevuti": self.giudizi_ricevuti,
            "frame_senza_risposta": self.frame_inviati - self.mani_ricevute,
            "scarto_orologi_ping_veloci_us": _scarto_dai_ping_veloci(
                self.tempi["ping_rtt_us"], self.tempi["ping_scarto_us"]),
            "tempi_us": {nome: statistiche(valori) for nome, valori in self.tempi.items()},
        }


def _scarto_dai_ping_veloci(rtt_us: list[float], scarto_us: list[float]) -> float | None:
    """Scarto tra gli orologi stimato solo dal 10% di PING più veloci.

    I PING viaggiano insieme alle immagini: quelli rimasti in coda dietro un JPEG
    hanno un RTT più alto e una stima distorta. Anche NTP tiene solo i campioni
    più veloci.
    """
    if not rtt_us:
        return None
    soglia = float(np.percentile(rtt_us, 10))
    migliori = [scarto for rtt, scarto in zip(rtt_us, scarto_us) if rtt <= soglia]
    return round(float(np.median(migliori)), 1)


def _cattura_e_comprimi(sorgente: SorgenteImmagini, parametri: list[int], scadenza: float) -> bytes:
    """Aspetta l'istante giusto, prende un'immagine e la comprime (thread a parte)."""
    attesa = scadenza - time.perf_counter()
    if attesa > 0:
        time.sleep(attesa)          # su Windows time.sleep è preciso (Python >= 3.11)
    ok, buffer = cv2.imencode(".jpg", sorgente.leggi(), parametri)
    if not ok:
        raise RuntimeError("Compressione JPEG fallita")
    return buffer.tobytes()


async def _invia_frame(ws: ClientConnection, sorgente: SorgenteImmagini, orologio: OrologioPreciso,
                       args: argparse.Namespace, stato: StatoClient,
                       esecutore: ThreadPoolExecutor) -> None:
    """Manda le immagini al ritmo richiesto; t1 = istante di invio."""
    ciclo = asyncio.get_running_loop()
    intervallo = 1.0 / args.fps
    parametri = [cv2.IMWRITE_JPEG_QUALITY, args.qualita]
    scadenza = time.perf_counter()
    fine = scadenza + args.secondi if args.secondi > 0 else float("inf")
    frame_id = 0
    while scadenza < fine:
        jpeg = await ciclo.run_in_executor(esecutore, _cattura_e_comprimi, sorgente, parametri, scadenza)
        t1_ns = orologio.ora_ns()
        await ws.send(codifica_frame(MessaggioFrame(frame_id, t1_ns, jpeg)))
        stato.frame_inviati += 1
        frame_id += 1
        scadenza = max(scadenza + intervallo, time.perf_counter())


async def _ping_periodico(ws: ClientConnection, orologio: OrologioPreciso) -> None:
    seq = 0
    while True:
        await ws.send(codifica_ping(MessaggioPing(seq, orologio.ora_ns())))
        seq += 1
        await asyncio.sleep(_INTERVALLO_PING_S)


async def _ricevi(ws: ClientConnection, orologio: OrologioPreciso, registro: RegistroMisure,
                  stato: StatoClient) -> None:
    """Riceve MANO, GIUDIZIO e PONG e registra i tempi (t_arrivo = t11 / t12)."""
    try:
        async for dati in ws:
            t_arrivo_ns = orologio.ora_ns()
            if isinstance(dati, str):
                continue
            try:
                messaggio = decodifica(dati)
            except ErroreProtocollo as errore:
                logger.warning("Messaggio non valido dal server: %s", errore)
                continue
            if isinstance(messaggio, MessaggioMano):
                _registra_mano(messaggio, t_arrivo_ns, registro, stato)
            elif isinstance(messaggio, MessaggioGiudizio):
                _registra_giudizio(messaggio, t_arrivo_ns, registro, stato)
            elif isinstance(messaggio, MessaggioPong):
                _registra_pong(messaggio, t_arrivo_ns, registro, stato)
    except ConnectionClosed:
        pass


def _riga(tipo: str, frame_id: int, t1_ns: int, t4_ns: int, t_server_ns: int, t_arrivo_ns: int,
          totale_us: float, server_us: float, **extra: Any) -> dict[str, Any]:
    riga: dict[str, Any] = dict.fromkeys(COLONNE_MESSAGGI, "")
    riga.update(tipo=tipo, frame_id=frame_id, t1_ns=t1_ns, t4_ns=t4_ns, t_server_ns=t_server_ns,
                t_arrivo_ns=t_arrivo_ns, totale_us=round(totale_us, 1), server_us=round(server_us, 1),
                rete_us=round(totale_us - server_us, 1))
    riga.update(extra)
    return riga


def _aggiungi_tempi(stato: StatoClient, flusso: str, totale_us: float, server_us: float) -> None:
    stato.tempi[f"{flusso}_totale_us"].append(totale_us)
    stato.tempi[f"{flusso}_server_us"].append(server_us)
    stato.tempi[f"{flusso}_rete_us"].append(totale_us - server_us)


def _registra_mano(m: MessaggioMano, t_arrivo_ns: int, registro: RegistroMisure, stato: StatoClient) -> None:
    totale_us, server_us = (t_arrivo_ns - m.t1_ns) / 1000, (m.t5_ns - m.t4_ns) / 1000
    stato.mani_ricevute += 1
    stato.mani_presenti += int(m.presente)
    _aggiungi_tempi(stato, "mano", totale_us, server_us)
    registro.scrivi(FILE_MESSAGGI, _riga("mano", m.frame_id, m.t1_ns, m.t4_ns, m.t5_ns, t_arrivo_ns,
                                         totale_us, server_us, mano_presente=int(m.presente)))


def _registra_giudizio(m: MessaggioGiudizio, t_arrivo_ns: int, registro: RegistroMisure,
                       stato: StatoClient) -> None:
    totale_us, server_us = (t_arrivo_ns - m.t1_ns) / 1000, (m.t6_ns - m.t4_ns) / 1000
    stato.giudizi_ricevuti += 1
    _aggiungi_tempi(stato, "giudizio", totale_us, server_us)
    registro.scrivi(FILE_MESSAGGI, _riga("giudizio", m.frame_id, m.t1_ns, m.t4_ns, m.t6_ns, t_arrivo_ns,
                                         totale_us, server_us, esercizio=m.esercizio, gesto=m.gesto,
                                         esito=m.esito, confidenza=round(m.confidenza, 4)))


def _registra_pong(p: MessaggioPong, t_d_ns: int, registro: RegistroMisure, stato: StatoClient) -> None:
    """Stima alla NTP: RTT = tempo in rete; scarto = orologio server - orologio client."""
    rtt_us = ((t_d_ns - p.t_a_ns) - (p.t_c_ns - p.t_b_ns)) / 1000
    scarto_us = ((p.t_b_ns - p.t_a_ns) + (p.t_c_ns - t_d_ns)) / 2 / 1000
    stato.tempi["ping_rtt_us"].append(rtt_us)
    stato.tempi["ping_scarto_us"].append(scarto_us)
    registro.scrivi(FILE_PING, {"seq": p.seq, "t_a_ns": p.t_a_ns, "t_b_ns": p.t_b_ns, "t_c_ns": p.t_c_ns,
                                "t_d_ns": t_d_ns, "rtt_us": round(rtt_us, 1), "scarto_us": round(scarto_us, 1)})


async def _connetti(url: str, attesa_s: float) -> ClientConnection:
    """Si collega al server, riprovando finché non è pronto (il caricamento richiede secondi)."""
    limite = time.monotonic() + attesa_s
    while True:
        try:
            return await connect(url, max_size=MAX_BYTE_JPEG, compression=None, ping_interval=None)
        except OSError as errore:
            if time.monotonic() >= limite:
                raise ConnectionError(f"Server non raggiungibile su {url}") from errore
            logger.info("Server non ancora pronto (%s): riprovo tra 2 s", type(errore).__name__)
            await asyncio.sleep(2.0)


async def esegui(args: argparse.Namespace) -> None:
    """Esegue una prova completa e salva le misure."""
    orologio = OrologioPreciso()
    sorgente = SorgenteImmagini(args.sorgente)
    esecutore = ThreadPoolExecutor(max_workers=1, thread_name_prefix="cattura")
    stato = StatoClient()
    registro = RegistroMisure(
        args.cartella_misure, f"{args.nome_prova}_client",
        {FILE_MESSAGGI: COLONNE_MESSAGGI, FILE_PING: COLONNE_PING},
        info={"ruolo": "client_prova", "parametri": vars(args), "ambiente": info_ambiente(),
              "orologio": orologio.info()},
    )
    try:
        ws = await _connetti(args.server, args.attesa_connessione)
        logger.info("Collegato a %s: invio %.0f immagini/s (sorgente: %s)", args.server, args.fps, args.sorgente)
        ricezione = asyncio.create_task(_ricevi(ws, orologio, registro, stato))
        ping = asyncio.create_task(_ping_periodico(ws, orologio))
        try:
            await _invia_frame(ws, sorgente, orologio, args, stato, esecutore)
            await asyncio.sleep(_ATTESA_ULTIME_RISPOSTE_S)
        except ConnectionClosed:
            logger.warning("Il server ha chiuso la connessione")
        finally:
            ping.cancel()
            await asyncio.gather(ping, return_exceptions=True)
            await ws.close()
            await ricezione
    finally:
        esecutore.shutdown(wait=True, cancel_futures=True)
        sorgente.chiudi()
        riepilogo = stato.riepilogo()
        registro.chiudi(riepilogo)
        _stampa_riepilogo(riepilogo, registro.cartella)


def _stampa_riepilogo(riepilogo: dict[str, Any], cartella: Path) -> None:
    tempi = riepilogo["tempi_us"]

    def ms(nome: str) -> str:
        valori = tempi[nome]
        if valori["mediana"] is None:
            return "     n/d"
        return f"{valori['mediana'] / 1000:8.2f} {valori['p95'] / 1000:8.2f}"

    logger.info("Frame inviati %d | MANO ricevute %d (mano trovata nel %.0f%%) | GIUDIZI ricevuti %d",
                riepilogo["frame_inviati"], riepilogo["mani_ricevute"],
                riepilogo["mani_presenti_percento"], riepilogo["giudizi_ricevuti"])
    logger.info("%-30s %8s %8s   (ms)", "", "mediana", "p95")
    for etichetta, chiave in (
        ("mano: totale (t11 - t1)", "mano_totale_us"),
        ("mano: server (t5 - t4)", "mano_server_us"),
        ("mano: rete andata+ritorno", "mano_rete_us"),
        ("giudizio: totale (t12 - t1)", "giudizio_totale_us"),
        ("giudizio: server (t6 - t4)", "giudizio_server_us"),
        ("giudizio: rete andata+ritorno", "giudizio_rete_us"),
        ("ping: RTT", "ping_rtt_us"),
    ):
        logger.info("%-30s %s", etichetta, ms(chiave))
    scarto = riepilogo["scarto_orologi_ping_veloci_us"]
    if scarto is not None:
        logger.info("%-30s %8.3f ms  (dal 10%% di PING più veloci)", "scarto orologi server-client", scarto / 1000)
    logger.info("Misure salvate in %s", cartella)


def _argomenti() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Finto PC paziente per provare il SERVER IA")
    parser.add_argument("--server", default="ws://127.0.0.1:8765/paziente")
    parser.add_argument("--sorgente", default="sintetica",
                        help="sintetica | webcam | indice della webcam | percorso di un video")
    parser.add_argument("--fps", type=float, default=30.0, help="immagini al secondo (default: %(default)s)")
    parser.add_argument("--qualita", type=int, default=70, help="qualità JPEG 1-100 (default: %(default)s)")
    parser.add_argument("--secondi", type=float, default=30.0, help="durata della prova, 0 = fino a Ctrl+C")
    parser.add_argument("--nome-prova", default="prova")
    parser.add_argument("--cartella-misure", type=Path, default=CARTELLA_BASE / "misure")
    parser.add_argument("--attesa-connessione", type=float, default=60.0,
                        help="secondi di attesa se il server non è ancora pronto")
    args = parser.parse_args()
    if not 0 < args.fps <= 120:
        parser.error("--fps deve essere tra 0 e 120")
    if not 1 <= args.qualita <= 100:
        parser.error("--qualita deve essere tra 1 e 100")
    if not nome_valido(args.nome_prova):
        parser.error("--nome-prova: usare solo lettere, numeri, '_' e '-'")
    return args


def main() -> None:
    """Punto di ingresso da riga di comando."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    args = _argomenti()
    try:
        asyncio.run(esegui(args))
    except KeyboardInterrupt:
        logger.info("Prova interrotta dall'utente (Ctrl+C)")
    except ConnectionError as errore:
        logger.error("%s", errore)


if __name__ == "__main__":
    main()
