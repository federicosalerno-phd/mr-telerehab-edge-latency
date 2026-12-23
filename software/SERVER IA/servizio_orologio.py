"""
SERVIZIO_OROLOGIO.PY - I PING del PC paziente su una connessione a parte
=======================================================================
Il PC paziente manda un PING al secondo per stimare lo scarto tra gli orologi
(stima alla NTP, vedi ..\\PC PAZIENTE\\misure_paziente.py). Dal 03/11 li manda su
una seconda connessione WebSocket, separata da quella delle immagini:

    ws://<IP del server>:8766/orologio        (porta: --porta-orologio, 0 = spenta)

Il netem del gateway ritarda solo la porta 8765 (video e grafica): così i PING
non vengono ritardati e non aspettano mai dietro un JPEG.

La risposta è la stessa della connessione principale: t_b preso appena arriva il
PING, t_c subito prima di spedire il PONG, tutto nel ciclo asyncio (mai nei
thread di calcolo). Questa connessione non dipende da /paziente: si può aprire
prima o dopo, e possono collegarsi più PC insieme. I PING sulla connessione
principale funzionano ancora (PC paziente vecchi, o PC che ci ripiega).
"""

from __future__ import annotations

import asyncio
import contextlib
import functools
import logging
from typing import AsyncIterator

from websockets.asyncio.server import Server, ServerConnection, serve
from websockets.exceptions import ConnectionClosed

from orologio import OrologioPreciso
from protocollo import ErroreProtocollo, MessaggioPing, MessaggioPong, codifica_pong, decodifica
from rete_tcp import spegni_nagle

logger = logging.getLogger("server_ia")

PERCORSO_OROLOGIO = "/orologio"
SILENZIO_MAX_S = 10.0          # come per /paziente: senza PING per più di così la connessione si chiude
_MAX_BYTE = 1024               # un PING pesa 20 byte


async def rispondi_ai_ping(connessione: ServerConnection, orologio: OrologioPreciso) -> None:
    """Gestisce una connessione dell'orologio: un PONG per ogni PING, finché il PC resta collegato.

    Args:
        connessione: la connessione WebSocket appena accettata.
        orologio: lo stesso orologio preciso del resto del server.
    """
    richiesta = getattr(connessione, "request", None)
    percorso = richiesta.path if richiesta is not None else ""
    if percorso != PERCORSO_OROLOGIO:
        logger.warning("Orologio: connessione rifiutata, percorso '%s' (usare %s)", percorso, PERCORSO_OROLOGIO)
        await connessione.close(1008, f"usare {PERCORSO_OROLOGIO}")
        return
    indirizzo = connessione.remote_address
    nodelay = spegni_nagle(getattr(connessione, "transport", None))      # PONG subito (rete_tcp.py)
    logger.info("Orologio: collegato %s (TCP_NODELAY %s)", indirizzo, "attivo" if nodelay else "NON attivo")
    risposte = await _rispondi(connessione, orologio)
    logger.info("Orologio: scollegato %s dopo %d PONG", indirizzo, risposte)


async def _rispondi(connessione: ServerConnection, orologio: OrologioPreciso) -> int:
    """Il ciclo di risposta. Restituisce quanti PONG ha mandato."""
    risposte = 0
    try:
        while True:
            try:
                async with asyncio.timeout(SILENZIO_MAX_S):
                    dati = await connessione.recv()
                    t_b_ns = orologio.ora_ns()
            except TimeoutError:
                logger.warning("Orologio: nessun PING da %.0f s, chiudo la connessione", SILENZIO_MAX_S)
                await connessione.close(1001, "nessun PING")
                return risposte
            ping = _leggi_ping(dati)
            if ping is None:
                continue
            pong = MessaggioPong(ping.seq, ping.t_a_ns, t_b_ns, orologio.ora_ns())
            await connessione.send(codifica_pong(pong))
            risposte += 1
    except ConnectionClosed:
        return risposte


def _leggi_ping(dati: str | bytes) -> MessaggioPing | None:
    """Il PING contenuto nel messaggio; None (con un avviso) per qualsiasi altra cosa."""
    if isinstance(dati, str):
        logger.warning("Orologio: messaggio di testo scartato")
        return None
    try:
        messaggio = decodifica(dati)
    except ErroreProtocollo as errore:
        logger.warning("Orologio: messaggio scartato: %s", errore)
        return None
    if not isinstance(messaggio, MessaggioPing):
        logger.warning("Orologio: atteso un PING, arrivato %s: scartato", type(messaggio).__name__)
        return None
    return messaggio


async def _ascolta(host: str, porta: int, orologio: OrologioPreciso) -> Server | None:
    """Apre la porta dell'orologio; None (con un errore nel log) se la porta non si apre."""
    try:
        return await serve(functools.partial(rispondi_ai_ping, orologio=orologio), host, porta,
                           max_size=_MAX_BYTE, compression=None, ping_interval=None)
    except OSError as errore:
        logger.error("Porta %d dell'orologio non disponibile (%s): i PC paziente manderanno i PING sulla "
                     "connessione principale, dove il netem del gateway li ritarda", porta, errore)
        return None


@contextlib.asynccontextmanager
async def servizio_orologio(host: str, porta: int, orologio: OrologioPreciso) -> AsyncIterator[str | None]:
    """Tiene in ascolto ws://<host>:<porta>/orologio per la durata del blocco "async with".

    Se la porta non si apre il server va avanti lo stesso: i PC paziente ripiegano da soli
    sui PING nella connessione principale.

    Args:
        host: indirizzo di ascolto (lo stesso della porta delle immagini).
        porta: porta dell'orologio; 0 = spenta.
        orologio: lo stesso orologio preciso del resto del server.

    Yields:
        L'indirizzo in ascolto, oppure None se l'orologio è spento o la porta non si è aperta.
    """
    if porta == 0:
        logger.info("Connessione dell'orologio spenta (--porta-orologio 0): PING solo sulla connessione principale")
        yield None
        return
    server = await _ascolta(host, porta, orologio)
    if server is None:
        yield None
        return
    url = f"ws://{host}:{porta}{PERCORSO_OROLOGIO}"
    logger.info("Orologio pronto: %s (PING del PC paziente su una connessione a parte)", url)
    try:
        yield url
    finally:
        server.close()
        await server.wait_closed()
