"""
PING_OROLOGIO.PY - I PING per lo scarto tra gli orologi, su una connessione a parte
===================================================================================
Il PC manda un PING al secondo; il server risponde con un PONG che porta i suoi
orari (stima alla NTP dello scarto tra gli orologi, vedi misure_paziente.tempi_pong).

Dal 03/11 i PING viaggiano su una seconda connessione WebSocket,

    ws://<server>:8766/orologio       (--porta-orologio; la porta del PC la sceglie Windows)

separata da quella delle immagini (8765). Il netem del gateway ritarda solo la
porta 8765 (video e grafica): così i PING non vengono ritardati e non aspettano
mai dietro un JPEG.

Se la connessione dell'orologio non si apre all'inizio, cade durante la prova o
smette di rispondere, i PING tornano sulla connessione principale, come prima del
03/11, con un avviso nel terminale: la prova non si ferma mai per colpa
dell'orologio. Con --porta-orologio 0 i PING restano sempre sulla principale.

paziente_ping.csv non cambia: una riga per PONG, qualunque strada abbia fatto il
PING. Quale strada, e per quali numeri di sequenza, lo dice run_info.json
(riepilogo → "ping").
"""

from __future__ import annotations

import asyncio
import logging
import socket
from dataclasses import asdict, dataclass
from typing import Any, Callable

from websockets.asyncio.client import ClientConnection, connect
from websockets.exceptions import ConnectionClosed, WebSocketException

from orologio import OrologioPreciso
from protocollo import ErroreProtocollo, MessaggioPing, MessaggioPong, codifica_ping, decodifica

logger = logging.getLogger("pc_paziente")

SEPARATA = "separata"
PRINCIPALE = "principale"
INTERVALLO_PING_S = 1.0
_ATTESA_APERTURA_S = 3.0      # di più, di solito, vuol dire un firewall che scarta i pacchetti in silenzio
_ATTESA_CHIUSURA_S = 2.0      # saluto WebSocket a fine prova: oltre, si chiude senza
_MAX_SENZA_RISPOSTA = 5       # PING di fila senza PONG (5 s): la connessione dell'orologio è morta
_MAX_BYTE_DAL_SERVER = 1024   # un PONG pesa 36 byte

AlPong = Callable[[MessaggioPong, int], None]


@dataclass
class TrattoPing:
    """PING consecutivi spediti sulla stessa connessione (per run_info.json)."""

    connessione: str          # SEPARATA o PRINCIPALE
    porta_server: int
    porta_pc: int
    primo_seq: int
    ultimo_seq: int


class PingOrologio:
    """Un PING al secondo: sulla connessione dell'orologio se c'è, altrimenti su quella principale."""

    def __init__(self, orologio: OrologioPreciso, url: str | None, porta_orologio: int, al_pong: AlPong) -> None:
        """Prepara i PING senza aprire ancora niente.

        Args:
            orologio: lo stesso orologio delle altre misure (t_a e t_d).
            url: ws://<server>:<porta>/orologio; None = PING sempre sulla connessione principale.
            porta_orologio: il valore di --porta-orologio (finisce in run_info.json).
            al_pong: chiamata per ogni PONG arrivato sulla connessione dell'orologio, con t_d già preso.
        """
        self._orologio = orologio
        self._url = url
        self._porta_orologio = porta_orologio
        self._al_pong = al_pong
        self._ws: ClientConnection | None = None
        self._ricezione: asyncio.Task[None] | None = None
        self._senza_risposta = 0
        self._chiusa = False
        self.ricadute = 0
        self.non_validi = 0
        self.tratti: list[TrattoPing] = []

    async def gira(self, principale: ClientConnection) -> None:
        """Manda un PING al secondo per tutta la prova (il numero di sequenza viaggia nel campo frame_id).

        Prima prova ad aprire la connessione dell'orologio (al massimo qualche secondo, senza
        fermare le immagini, che intanto partono).

        Raises:
            ConnectionClosed: solo se si chiude la connessione principale (la prova finisce comunque).
        """
        if self._url is not None:
            await self._apri(self._url)
        seq = 0
        while True:
            await self._manda(principale, seq)
            seq += 1
            await asyncio.sleep(INTERVALLO_PING_S)

    async def chiudi(self) -> None:
        """Chiude la connessione dell'orologio con il saluto WebSocket (si può chiamare più volte)."""
        if self._chiusa:
            return
        self._chiusa = True
        ws, self._ws = self._ws, None
        try:
            if ws is not None:
                await ws.close()                   # aspetta al massimo _ATTESA_CHIUSURA_S
        finally:                                   # anche se annullata a metà (secondo Ctrl+C)
            if self._ricezione is not None:
                self._ricezione.cancel()
                await asyncio.gather(self._ricezione, return_exceptions=True)

    def info(self) -> dict[str, Any]:
        """Quale strada hanno fatto i PING, per run_info.json (riepilogo → "ping")."""
        strade = {tratto.connessione for tratto in self.tratti}
        connessione = "nessuna" if not strade else strade.pop() if len(strade) == 1 else "mista"
        return {
            "connessione": connessione,            # separata | principale | mista | nessuna
            "porta_orologio": self._porta_orologio,
            "url_orologio": self._url,
            "ricadute": self.ricadute,             # quante volte i PING sono tornati sulla principale
            "ping_inviati": sum(tratto.ultimo_seq - tratto.primo_seq + 1 for tratto in self.tratti),
            "messaggi_non_validi": self.non_validi,
            "tratti": [asdict(tratto) for tratto in self.tratti],
        }

    async def _apri(self, url: str) -> None:
        """Apre la connessione dell'orologio; se non si apre, avvisa e i PING vanno sulla principale."""
        try:
            ws = await connect(url, max_size=_MAX_BYTE_DAL_SERVER, compression=None, ping_interval=None,
                               proxy=None, open_timeout=_ATTESA_APERTURA_S, close_timeout=_ATTESA_CHIUSURA_S)
        except (OSError, WebSocketException) as errore:       # TimeoutError è un OSError
            logger.warning("Connessione dell'orologio %s non aperta (%s): i PING vanno sulla connessione "
                           "principale, dove il netem del gateway li ritarda insieme alle immagini",
                           url, str(errore) or type(errore).__name__)
            return
        if self._chiusa:                           # prova finita mentre si collegava
            await ws.close()
            return
        _spegni_nagle(ws)
        self._ws = ws
        self._ricezione = asyncio.create_task(self._ricevi(ws))
        self._ricezione.add_done_callback(_segnala_errore)
        logger.info("PING sulla connessione dell'orologio %s, dalla porta TCP %d del PC", url, ws.local_address[1])

    async def _manda(self, principale: ClientConnection, seq: int) -> None:
        """Un PING sulla connessione dell'orologio; se non si può, sulla principale (t_a subito prima)."""
        ws = self._ws
        if ws is not None and self._senza_risposta >= _MAX_SENZA_RISPOSTA:
            self._ricadi(ws, f"Nessun PONG sulla connessione dell'orologio da {_MAX_SENZA_RISPOSTA} PING")
            ws = None
        if ws is not None:
            try:
                await ws.send(codifica_ping(MessaggioPing(seq, self._orologio.ora_ns())))
                self._senza_risposta += 1
                self._annota(SEPARATA, ws, seq)
                return
            except ConnectionClosed:
                self._ricadi(ws, "La connessione dell'orologio si è chiusa")
        await principale.send(codifica_ping(MessaggioPing(seq, self._orologio.ora_ns())))
        self._annota(PRINCIPALE, principale, seq)

    async def _ricevi(self, ws: ClientConnection) -> None:
        """Riceve i PONG dell'orologio: t_d appena arriva il messaggio, poi la riga in paziente_ping.csv."""
        try:
            async for dati in ws:
                t_d_ns = self._orologio.ora_ns()
                pong = self._leggi_pong(dati)
                if pong is not None:
                    self._senza_risposta = 0
                    self._al_pong(pong, t_d_ns)
        except ConnectionClosed:
            pass
        finally:
            if not self._chiusa:
                self._ricadi(ws, "Il server ha chiuso la connessione dell'orologio")

    def _leggi_pong(self, dati: str | bytes) -> MessaggioPong | None:
        """Il PONG contenuto nel messaggio; None (contato) per qualsiasi altra cosa."""
        try:
            messaggio = decodifica(dati) if isinstance(dati, bytes) else None
        except ErroreProtocollo as errore:
            logger.warning("Messaggio non valido sulla connessione dell'orologio: %s", errore)
            messaggio = None
        if isinstance(messaggio, MessaggioPong):
            return messaggio
        self.non_validi += 1
        return None

    def _ricadi(self, ws: ClientConnection, motivo: str) -> None:
        """Da qui in poi i PING vanno sulla connessione principale (una volta sola per connessione)."""
        if self._ws is not ws:
            return
        self._ws = None
        self.ricadute += 1
        logger.warning("%s: da qui i PING vanno sulla connessione principale (la prova continua)", motivo)
        trasporto = ws.transport
        if not trasporto.is_closing():
            trasporto.abort()                      # connessione abbandonata: chiusa subito, senza saluto

    def _annota(self, connessione: str, ws: ClientConnection, seq: int) -> None:
        """Allunga il tratto in corso o ne apre uno nuovo (cambio di strada)."""
        if self.tratti and self.tratti[-1].connessione == connessione:
            self.tratti[-1].ultimo_seq = seq
            return
        self.tratti.append(TrattoPing(connessione, ws.remote_address[1], ws.local_address[1], seq, seq))


def _spegni_nagle(ws: ClientConnection) -> None:
    """TCP_NODELAY sulla connessione dell'orologio (asyncio di solito lo fa già: qui per sicurezza)."""
    presa = ws.transport.get_extra_info("socket")
    try:
        presa.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    except (OSError, AttributeError) as errore:
        logger.debug("TCP_NODELAY non impostato sulla connessione dell'orologio: %s", errore)


def _segnala_errore(compito: asyncio.Task[None]) -> None:
    """Scrive nel log un errore inatteso della ricezione dei PONG (la prova va avanti comunque)."""
    if not compito.cancelled() and compito.exception() is not None:
        logger.error("Errore nella ricezione dei PONG dell'orologio", exc_info=compito.exception())
