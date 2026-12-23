"""
SERVER_IA.PY - Il SERVER IA della catena di tele-riabilitazione (visore passivo)
================================================================================
Per ogni immagine che arriva dal PC paziente:

    arriva il frame (t4) → decodifica JPEG → MediaPipe: 21 punti della mano
       ├─► specchia + calcola le ossa → manda MANO              (t5, flusso verde)
       └─► finestra di 60 frame → LSTM → esito → manda GIUDIZIO (t6, flusso viola)

I due rami lavorano in parallelo, come nel disegno (Scene Update e Movement
Assessment). La mano parte sempre subito dopo MediaPipe. La LSTM gira su un
thread suo: se è ancora occupata con la finestra precedente, quel giro si salta
invece di fare coda, così il ritardo non si accumula mai.

Con la camera a 60 fps: --passo-finestra 2 fa entrare nella finestra un frame su
due (la finestra resta a 30 Hz, come nell'addestramento); --passo-lstm M fa
girare la LSTM solo ogni M aggiornamenti della finestra (meno GIUDIZI, più CPU
per MediaPipe). La mano (MANO) resta a ogni frame.

Il visore è passivo: riceve solo MANO e GIUDIZIO, già pronti.
Misure: misure/<prova>_<data_ora>/server_frame.csv e server_giudizi.csv.

COPIA GPU (cartella SERVER IA GPU): in più c'è --motore-lstm (vedi motore_lstm.py):
tf (predefinito, come il server in uso), onnx-cpu, onnx-gpu. Il motore usato davvero, con il
provider e i nodi che girano sulla GPU, finisce in run_info.json alla voce "motore_lstm".

Avvio (sul PC server):
    python server_ia.py --nome-prova lab_30fps
    python server_ia.py --nome-prova lab_60fps --passo-finestra 2 --passo-lstm 2
    .venv_gpu\\Scripts\\python.exe server_ia.py --nome-prova gpu_30fps --motore-lstm onnx-gpu

Il PC paziente si collega a  ws://<IP del server>:8765/paziente  (uno alla volta)
e deve mandare qualcosa (immagini o PING) almeno ogni 10 secondi. I PING per lo
scarto tra gli orologi arrivano di solito su una connessione a parte,
ws://<IP del server>:8766/orologio (vedi servizio_orologio.py), così il netem
del gateway sulla porta 8765 non li tocca.
"""

from __future__ import annotations

import asyncio
import logging
import sys
import time
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import asdict

import cv2
import numpy as np
from websockets.asyncio.server import ServerConnection, serve
from websockets.exceptions import ConnectionClosed

from config import ConfigServer, da_riga_di_comando
from motore_lstm import crea_modello_gesti
from orologio import OrologioPreciso
from protocollo import (
    MAX_BYTE_JPEG, MAX_PIXEL_IMMAGINE, VALORI_PER_OSSO, ErroreProtocollo, MessaggioFrame,
    MessaggioGiudizio, MessaggioMano, MessaggioPing, MessaggioPong, codifica_giudizio,
    codifica_mano, codifica_pong, decodifica, dimensioni_jpeg,
)
from punti_mano import RilevatoreMano
from registro_misure import RegistroMisure, info_ambiente
from rete_tcp import spegni_nagle
from scena_mano import NOMI_OSSA, calcola_scena
from servizio_orologio import servizio_orologio
from sessione import (
    COLONNE_FRAME, COLONNE_GIUDIZI, FILE_FRAME, FILE_GIUDIZI, FRAME_PER_STATO, EsitoVisione,
    FrameInCoda, StatoSessione, riga_frame, riga_giudizio, testo_riepilogo,
)
from valutazione_gesto import DURATA_FINESTRA_S, FPS_ADDESTRAMENTO, LUNGHEZZA_FINESTRA, conferme_con_passo

logger = logging.getLogger("server_ia")

PERCORSO_PAZIENTE = "/paziente"
SILENZIO_MAX_S = 10.0             # senza messaggi per più di così la sessione si chiude
_CODA_DI_ALLARME = 30             # ogni ~1 s di immagini in attesa si avvisa
_CODA_MAX = 300                   # oltre ~10 s di arretrato si scarta l'immagine più vecchia
_INTERVALLO_GIL_S = 0.0005        # vedi main()
_OSSA_VUOTE = np.empty((0, VALORI_PER_OSSO), dtype=np.float32)


class ServerIA:
    """Carica i modelli una volta sola e serve un paziente alla volta."""

    def __init__(self, cfg: ConfigServer, orologio: OrologioPreciso) -> None:
        """Carica MediaPipe e la LSTM e prepara i due thread di calcolo.

        Args:
            cfg: parametri del server.
            orologio: orologio preciso per i timestamp.
        """
        self._cfg = cfg
        self._orologio = orologio
        self._ambiente = info_ambiente()          # una volta sola: richiede ~10 ms
        # Un thread per ramo: asyncio resta libero di ricevere (t4 preciso); uno solo anche per ONNX/DirectML
        self._esecutore_visione = ThreadPoolExecutor(max_workers=1, thread_name_prefix="visione")
        self._esecutore_gesti = ThreadPoolExecutor(max_workers=1, thread_name_prefix="gesti")
        logger.info("Caricamento MediaPipe (modalità %s): %s", cfg.modalita_mano, cfg.modello_mano)
        self._rilevatore = RilevatoreMano(cfg.modello_mano, cfg.modalita_mano)
        self._rilevatore.rileva(np.zeros((480, 640, 3), dtype=np.uint8))  # riscaldamento
        logger.info("Caricamento LSTM, motore %s (richiede qualche secondo): %s", cfg.motore_lstm,
                    cfg.modello_lstm if cfg.motore_lstm == "tf" else cfg.modello_lstm_onnx)
        self._modello, self.info_lstm = crea_modello_gesti(
            cfg.motore_lstm, cfg.modello_lstm, cfg.modello_lstm_onnx, cfg.thread_lstm)
        self._occupato = False
        self.sessione_finita = asyncio.Event()
        self.url_orologio: str | None = None      # lo imposta avvia(), se la connessione dell'orologio è aperta

    async def gestisci(self, connessione: ServerConnection) -> None:
        """Riceve ogni nuova connessione WebSocket: un paziente alla volta su /paziente."""
        richiesta = getattr(connessione, "request", None)
        percorso = richiesta.path if richiesta is not None else ""
        if percorso != PERCORSO_PAZIENTE:
            logger.warning("Connessione rifiutata: percorso '%s' (usare %s)", percorso, PERCORSO_PAZIENTE)
            await connessione.close(1008, f"usare {PERCORSO_PAZIENTE}")
            return
        if self._occupato:
            logger.warning("Connessione rifiutata da %s: c'è già un paziente collegato",
                           connessione.remote_address)
            await connessione.close(1013, "server occupato: un paziente alla volta")
            return
        self._occupato = True
        try:
            await self._sessione(connessione)
        finally:
            self._occupato = False
            self.sessione_finita.set()

    def chiudi(self) -> None:
        """Ferma i thread di calcolo e libera MediaPipe."""
        self._esecutore_visione.shutdown(wait=True, cancel_futures=True)
        self._esecutore_gesti.shutdown(wait=True, cancel_futures=True)
        self._rilevatore.chiudi()

    async def _sessione(self, connessione: ServerConnection) -> None:
        """Una sessione completa: ricezione, elaborazione, registrazione, riepilogo."""
        indirizzo = connessione.remote_address
        nodelay = spegni_nagle(getattr(connessione, "transport", None))   # MANO e GIUDIZIO subito (rete_tcp.py)
        logger.info("Paziente collegato: %s (TCP_NODELAY %s)", indirizzo, "attivo" if nodelay else "NON attivo")
        stato = StatoSessione(self._cfg, self._orologio.ora_ns())
        registro = RegistroMisure(
            self._cfg.cartella_misure, self._cfg.nome_prova,
            {FILE_FRAME: COLONNE_FRAME, FILE_GIUDIZI: COLONNE_GIUDIZI},
            info={"ruolo": "server_ia", "paziente": str(indirizzo), "tcp_nodelay": nodelay,
                  "orologio_separato": self.url_orologio,
                  "config": asdict(self._cfg), "motore_lstm": self.info_lstm,
                  "ambiente": self._ambiente, "orologio": self._orologio.info(),
                  "ordine_ossa": list(NOMI_OSSA)},
        )
        coda: asyncio.Queue[FrameInCoda | None] = asyncio.Queue()
        lavoratore = asyncio.create_task(self._lavora(connessione, coda, stato, registro))
        try:
            await self._ricevi(connessione, coda, stato)
            await coda.put(None)
            await lavoratore
            if stato.lstm_in_corso is not None:
                await asyncio.gather(stato.lstm_in_corso, return_exceptions=True)
        finally:
            for compito in (lavoratore, stato.lstm_in_corso):
                if compito is not None and not compito.done():
                    compito.cancel()
            riepilogo = stato.riepilogo(self._orologio.deriva_ns())
            registro.chiudi(riepilogo)
            logger.info("Paziente scollegato. Misure in: %s", registro.cartella)
            logger.info("Riepilogo: %s", testo_riepilogo(riepilogo))
            self._dimentica_mano()

    def _dimentica_mano(self) -> None:
        """Modalità video: mette in coda sul thread "visione" l'azzeramento di MediaPipe, senza aspettarlo.

        Si fa alla fine di ogni sessione, così la mano del paziente appena uscito non viene
        cercata sul prossimo e nessuna immagine deve aspettare l'azzeramento (~10 ms). La
        prima sessione è coperta dal riscaldamento fatto all'avvio con un'immagine nera.
        """
        if self._cfg.modalita_mano != "video":
            return
        try:
            self._esecutore_visione.submit(self._rilevatore.azzera).add_done_callback(_segnala_errore_thread)
        except RuntimeError:              # server in chiusura: il thread è già fermo e non serve più
            logger.debug("Azzeramento di MediaPipe saltato: server in chiusura")

    async def _ricevi(self, connessione: ServerConnection,
                      coda: asyncio.Queue[FrameInCoda | None], stato: StatoSessione) -> None:
        """Riceve i messaggi e mette i frame in coda; ai PING risponde subito.

        Se il paziente resta in silenzio per più di SILENZIO_MAX_S la sessione si
        chiude: così un collegamento caduto non tiene il server occupato per sempre.
        """
        try:
            while True:
                try:
                    async with asyncio.timeout(SILENZIO_MAX_S):
                        dati = await connessione.recv()
                        t4_ns = self._orologio.ora_ns()
                except TimeoutError:
                    logger.warning("Nessun messaggio da %.0f s: chiudo la sessione", SILENZIO_MAX_S)
                    await connessione.close(1001, "paziente inattivo")
                    return
                if isinstance(dati, str):
                    stato.messaggi_non_validi += 1
                    continue
                try:
                    messaggio = decodifica(dati)
                except ErroreProtocollo as errore:
                    stato.messaggi_non_validi += 1
                    logger.warning("Messaggio scartato: %s", errore)
                    continue
                if isinstance(messaggio, MessaggioFrame):
                    stato.nuovo_frame(t4_ns)
                    _accoda(coda, FrameInCoda(messaggio, t4_ns), stato)
                elif isinstance(messaggio, MessaggioPing):
                    pong = MessaggioPong(messaggio.seq, messaggio.t_a_ns, t4_ns, self._orologio.ora_ns())
                    await connessione.send(codifica_pong(pong))
                else:
                    stato.messaggi_non_validi += 1
                    logger.warning("Messaggio inatteso dal paziente: %s", type(messaggio).__name__)
        except ConnectionClosed:
            pass

    async def _lavora(self, connessione: ServerConnection, coda: asyncio.Queue[FrameInCoda | None],
                      stato: StatoSessione, registro: RegistroMisure) -> None:
        """Elabora i frame in ordine di arrivo finché la sessione non finisce."""
        try:
            while True:
                elemento = await coda.get()
                if elemento is None:
                    return
                await self._elabora(elemento, connessione, stato, registro)
        except ConnectionClosed:
            logger.info("Connessione chiusa durante l'invio: elaborazione interrotta")
        except Exception:
            logger.exception("Errore durante l'elaborazione: chiudo la connessione")
            await connessione.close(1011, "errore interno del server")
            raise

    async def _elabora(self, elemento: FrameInCoda, connessione: ServerConnection,
                       stato: StatoSessione, registro: RegistroMisure) -> None:
        """Ramo visione + mano (flusso verde); avvia il ramo gesto se la LSTM è libera."""
        ciclo = asyncio.get_running_loop()
        frame = elemento.messaggio
        inizio_ns = self._orologio.ora_ns()
        visione = await ciclo.run_in_executor(self._esecutore_visione, self._fase_visione, frame.jpeg)
        if visione is None:
            stato.frame_non_validi += 1
            logger.warning("Frame %d scartato: immagine non leggibile o più grande di %d pixel",
                           frame.frame_id, MAX_PIXEL_IMMAGINE)
            return

        # Ramo "Scene Update" (flusso verde): la mano parte subito
        punti = visione.punti
        ossa = visione.ossa if visione.ossa is not None else _OSSA_VUOTE
        t5_ns = self._orologio.ora_ns()
        await connessione.send(codifica_mano(MessaggioMano(
            frame.frame_id, frame.t1_ns, elemento.t4_ns, t5_ns, punti.presente, True, ossa)))

        # Ramo "Movement Assessment" (flusso viola): in parallelo, mai in coda.
        # Nella finestra entra un frame ogni passo_finestra; la LSTM gira ogni passo_lstm aggiornamenti.
        lstm_avviata = stato.aggiorna_finestra(frame.frame_id, punti.normalizzati, elemento.t4_ns)
        if lstm_avviata:
            stato.lstm_in_corso = asyncio.create_task(
                self._valuta(elemento, stato.finestra.come_batch(), connessione, stato, registro))
            stato.lstm_in_corso.add_done_callback(_segnala_errore)

        attesa_us = (inizio_ns - elemento.t4_ns) / 1000
        registro.scrivi(FILE_FRAME, riga_frame(elemento, inizio_ns, attesa_us, visione, t5_ns, lstm_avviata))
        stato.registra_frame({
            "attesa_us": attesa_us,
            "decodifica_us": visione.decodifica_us,
            "mediapipe_us": visione.mediapipe_us,
            "scena_us": visione.scena_us,
            "server_mano_us": (t5_ns - elemento.t4_ns) / 1000,
        }, punti.presente)
        if stato.frame_elaborati % FRAME_PER_STATO == 0:
            logger.info(stato.stato_breve())

    async def _valuta(self, elemento: FrameInCoda, batch: np.ndarray, connessione: ServerConnection,
                      stato: StatoSessione, registro: RegistroMisure) -> None:
        """Ramo gesto: LSTM sulla finestra, esito, invio del GIUDIZIO (t6)."""
        ciclo = asyncio.get_running_loop()
        frame = elemento.messaggio
        avvio_ns = self._orologio.ora_ns()
        secondi = (avvio_ns - stato.inizio_ns) / 1e9
        esercizio = stato.programma.corrente(secondi)
        in_transizione = stato.programma.secondi_dal_cambio(secondi) < DURATA_FINESTRA_S
        probabilita, lstm_us = await ciclo.run_in_executor(self._esecutore_gesti, self._fase_gesto, batch)
        giudizio = stato.valutatore.valuta(esercizio, probabilita, in_transizione)
        t6_ns = self._orologio.ora_ns()
        try:
            await connessione.send(codifica_giudizio(MessaggioGiudizio(
                frame.frame_id, frame.t1_ns, elemento.t4_ns, t6_ns, giudizio.esercizio,
                giudizio.gesto, giudizio.esito, giudizio.confidenza, giudizio.stabile)))
        except ConnectionClosed:
            return
        registro.scrivi(FILE_GIUDIZI, riga_giudizio(elemento, avvio_ns, lstm_us, t6_ns, giudizio))
        stato.registra_giudizio(lstm_us, (t6_ns - elemento.t4_ns) / 1000)

    def _fase_visione(self, jpeg: bytes) -> EsitoVisione | None:
        """Decodifica + MediaPipe + scena (thread "visione"). None se l'immagine non va bene."""
        p0 = time.perf_counter_ns()
        dimensioni = dimensioni_jpeg(jpeg)
        if dimensioni is None or dimensioni[0] * dimensioni[1] > MAX_PIXEL_IMMAGINE:
            return None
        try:
            immagine = cv2.imdecode(np.frombuffer(jpeg, dtype=np.uint8), cv2.IMREAD_COLOR)
        except cv2.error:
            return None
        p1 = time.perf_counter_ns()
        if immagine is None:
            return None
        punti = self._rilevatore.rileva(immagine)
        p2 = time.perf_counter_ns()
        ossa = None
        if punti.presente and punti.mondo is not None:
            ossa = calcola_scena(punti.mondo, self._cfg.posizione_camera, self._cfg.inverti_normale_palmo)
        p3 = time.perf_counter_ns()
        return EsitoVisione(punti, ossa, (p1 - p0) / 1000, (p2 - p1) / 1000, (p3 - p2) / 1000)

    def _fase_gesto(self, batch: np.ndarray) -> tuple[np.ndarray, float]:
        """LSTM sulla finestra (thread "gesti"). Restituisce probabilità e µs."""
        inizio = time.perf_counter_ns()
        probabilita = self._modello.predici(batch)
        return probabilita, (time.perf_counter_ns() - inizio) / 1000


def _accoda(coda: asyncio.Queue[FrameInCoda | None], elemento: FrameInCoda, stato: StatoSessione) -> None:
    """Mette il frame in coda; oltre _CODA_MAX di arretrato scarta il più vecchio."""
    if coda.qsize() >= _CODA_MAX:
        coda.get_nowait()
        stato.frame_scartati_coda += 1
        if stato.frame_scartati_coda % _CODA_DI_ALLARME == 1:
            logger.warning("Arretrato oltre %d immagini: scarto le più vecchie (%d finora)",
                           _CODA_MAX, stato.frame_scartati_coda)
    elif (coda.qsize() + 1) % _CODA_DI_ALLARME == 0:
        logger.warning("Server in ritardo: %d immagini in attesa", coda.qsize() + 1)
    coda.put_nowait(elemento)


def _segnala_errore(compito: asyncio.Task[None]) -> None:
    """Scrive nel log un eventuale errore del ramo gesto (che gira come compito a parte)."""
    if not compito.cancelled() and compito.exception() is not None:
        logger.error("Errore nel ramo di valutazione del gesto", exc_info=compito.exception())


def _segnala_errore_thread(futuro: Future[None]) -> None:
    """Scrive nel log un eventuale errore di un lavoro mandato a un thread senza aspettarlo."""
    if not futuro.cancelled() and futuro.exception() is not None:
        logger.error("Errore nell'azzeramento di MediaPipe", exc_info=futuro.exception())


def _scrivi_ritmo_lstm(cfg: ConfigServer) -> None:
    """Dice nel terminale come la LSTM vede le immagini (--passo-finestra, --passo-lstm)."""
    k, m = cfg.passo_finestra, cfg.passo_lstm
    logger.info("LSTM: finestra di %d frame, ne entra uno ogni %d (frame_id divisibile per %d); "
                "a finestra piena la LSTM gira ogni %d aggiornamenti; %d predizioni uguali di fila per "
                "giudicare (--conferme-giudizio %d)", LUNGHEZZA_FINESTRA, k, k, m,
                conferme_con_passo(cfg.conferme_giudizio, m), cfg.conferme_giudizio)
    logger.info("La finestra va a %d Hz (2 s) con la camera a %d fps", FPS_ADDESTRAMENTO, FPS_ADDESTRAMENTO * k)


async def avvia(cfg: ConfigServer) -> None:
    """Carica i modelli e mette in ascolto il server WebSocket (e, a parte, quello dell'orologio)."""
    orologio = OrologioPreciso()
    logger.info("Orologio: %s", orologio.info()["metodo"])
    server = ServerIA(cfg, orologio)
    _scrivi_ritmo_lstm(cfg)
    try:
        # Prima l'orologio, poi le immagini: un PC che si collega appena la 8765 è aperta trova già la 8766.
        # compression=None: il JPEG è già compresso, comprimerlo di nuovo farebbe solo perdere tempo
        async with servizio_orologio(cfg.host, cfg.porta_orologio, orologio) as url_orologio, \
                serve(server.gestisci, cfg.host, cfg.porta, max_size=MAX_BYTE_JPEG + 1024,
                      compression=None, ping_interval=None):
            server.url_orologio = url_orologio
            logger.info("SERVER IA pronto: ws://%s:%d%s", cfg.host, cfg.porta, PERCORSO_PAZIENTE)
            if cfg.una_sessione:
                await server.sessione_finita.wait()
                logger.info("Sessione terminata: chiusura del server (--una-sessione)")
            else:
                # Attesa senza fine. Con Ctrl+C si annulla e "async with" chiude il server
                # e le connessioni aperte (serve_forever qui resterebbe bloccato).
                await asyncio.get_running_loop().create_future()
    finally:
        server.chiudi()


def main() -> None:
    """Punto di ingresso da riga di comando."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    # Quando arriva un messaggio, il ciclo asyncio deve riprendere il controllo in
    # fretta anche se i thread di calcolo stanno lavorando: altrimenti t4 e t6
    # verrebbero presi in ritardo (con i 5 ms predefiniti di Python, fino a ~15 ms).
    sys.setswitchinterval(_INTERVALLO_GIL_S)
    cfg = da_riga_di_comando()
    try:
        asyncio.run(avvia(cfg))
    except KeyboardInterrupt:
        logger.info("Server fermato dall'utente (Ctrl+C)")


if __name__ == "__main__":
    main()
