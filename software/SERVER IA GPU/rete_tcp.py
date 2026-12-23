"""
RETE_TCP.PY - Messaggi piccoli spediti subito (TCP_NODELAY) sulle connessioni del server
=======================================================================================
asyncio spegne da solo l'algoritmo di Nagle sulle connessioni che APRE, ma su Windows
(ProactorEventLoop) non su quelle che il server ACCETTA: il socket nasce con proto 0 e
il controllo di asyncio (proto == IPPROTO_TCP) lo salta. Provato il 23/10 con Python
3.12.7: connessione accettata TCP_NODELAY=0, connessione aperta TCP_NODELAY=1.

Con Nagle acceso un messaggio piccolo (MANO, GIUDIZIO, PONG) aspetta che il PC paziente
confermi il messaggio precedente, e il PC la conferma insieme all'immagine successiva.
In rete vera, il 23/10, MANO arrivava così circa 18 ms dopo: un'immagine ogni 33 ms,
meno i 15 ms di lavoro del server. In locale non si vede, perché lì le conferme sono
immediate.
"""

from __future__ import annotations

import logging
import socket
from typing import Any

logger = logging.getLogger("server_ia")


def spegni_nagle(transport: Any) -> bool:
    """Mette TCP_NODELAY sul socket di una connessione asyncio.

    Args:
        transport: il trasporto asyncio della connessione (con websockets: connessione.transport).

    Returns:
        True se ora TCP_NODELAY è attivo; False (con un avviso) se non si è potuto.
    """
    sock = transport.get_extra_info("socket") if transport is not None else None
    if sock is None:
        logger.warning("Connessione senza socket: TCP_NODELAY non impostato")
        return False
    try:
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        attivo = bool(sock.getsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY))
    except OSError as errore:
        logger.warning("TCP_NODELAY non impostato (%s): MANO e GIUDIZIO possono partire in ritardo", errore)
        return False
    if not attivo:
        logger.warning("TCP_NODELAY risulta ancora spento: MANO e GIUDIZIO possono partire in ritardo")
    return attivo
