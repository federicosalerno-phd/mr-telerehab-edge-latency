"""
INOLTRO_VISORE.PY - Il PC paziente gira MANO e GIUDIZIO al visore
=================================================================
Il PC fa da postino: MANO e GIUDIZIO arrivano dal server e ripartono verso il
visore così come sono, senza ricodificarli, in UDP (la "cartolina": veloce;
se un pacchetto si perde, il successivo arriva comunque 33 ms dopo senza
aspettare nessuno):

    MANO      → visore, porta 5053   (flusso verde)
    GIUDIZIO  → visore, porta 5054   (flusso viola)

Il visore, quando ha ricevuto (e mostrato) un messaggio, rimanda una RICEVUTA
all'indirizzo da cui l'ha ricevuto. Il PC calcola il tempo del tratto con il
solo suo orologio, togliendo il tempo passato dentro il visore: è lo stesso
trucco usato con il server, quindi non serve sincronizzare gli orologi.

    rete PC↔visore (andata + ritorno) = (t_ricevuta − t_inoltro) − (t_invio − t_arrivo)
                                         orologio del PC           orologio del visore

Un solo socket UDP fa tutto: spedisce i messaggi e riceve le ricevute, che
così sono risposte a pacchetti partiti da qui (di solito il firewall di
Windows le lascia passare senza regole in più).
"""

from __future__ import annotations

import ipaddress
import logging
import socket
import threading
from dataclasses import dataclass
from typing import Callable

from orologio import OrologioPreciso
from protocollo import Tipo

logger = logging.getLogger("pc_paziente")

_ATTESA_RICEZIONE_S = 0.2       # ogni quanto il thread delle ricevute controlla se deve fermarsi
_MAX_BYTE_PACCHETTO = 65535     # su Windows un pacchetto più grande del buffer dà errore invece di troncarsi
_AVVISO_OGNI = 100              # un avviso ogni 100 problemi, per non riempire il terminale


@dataclass(frozen=True)
class IndirizziVisore:
    """Dove mandare i messaggi e da quale porta del PC.

    Attributes:
        ip: indirizzo IPv4 del visore.
        porta_mano: porta UDP del visore per MANO.
        porta_giudizio: porta UDP del visore per GIUDIZIO.
        porta_locale: porta UDP del PC (0 = una qualsiasi libera).
    """

    ip: str
    porta_mano: int
    porta_giudizio: int
    porta_locale: int


class InoltroVisore:
    """Spedisce MANO e GIUDIZIO al visore e raccoglie le sue ricevute (in un thread)."""

    def __init__(self, indirizzi: IndirizziVisore, orologio: OrologioPreciso) -> None:
        """Apre il socket UDP; le ricevute si raccolgono dopo avvia().

        Args:
            indirizzi: IP e porte del visore, porta locale del PC.
            orologio: orologio preciso per t_inoltro e t_ricevuta.

        Raises:
            OSError: se la porta locale è già occupata.
        """
        self._ip = indirizzi.ip
        self._destinazioni = {Tipo.MANO: (indirizzi.ip, indirizzi.porta_mano),
                              Tipo.GIUDIZIO: (indirizzi.ip, indirizzi.porta_giudizio)}
        self._orologio = orologio
        self._socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            self._socket.bind((_indirizzo_locale(indirizzi.ip), indirizzi.porta_locale))
        except OSError as errore:
            self._socket.close()
            raise OSError(f"Porta UDP {indirizzi.porta_locale} del PC già in uso (c'è già un pc_paziente "
                          f"acceso? altrimenti usare --porta-locale 0): {errore}") from errore
        self._socket.settimeout(_ATTESA_RICEZIONE_S)
        self._fermo = threading.Event()
        self._thread: threading.Thread | None = None
        self.inoltrati = {Tipo.MANO: 0, Tipo.GIUDIZIO: 0}
        self.errori_invio = 0
        self.errori_ricezione = 0
        self.pacchetti_estranei = 0

    @property
    def porta_locale(self) -> int:
        """La porta UDP del PC da cui partono gli inoltri."""
        return int(self._socket.getsockname()[1])

    def avvia(self, alla_ricevuta: Callable[[int, bytes], None]) -> None:
        """Avvia il thread che raccoglie le ricevute del visore.

        Args:
            alla_ricevuta: chiamata dal thread delle ricevute con (t_ricevuta_ns, byte).
        """
        self._thread = threading.Thread(target=self._ricevi, args=(alla_ricevuta,), name="ricevute", daemon=True)
        self._thread.start()

    def inoltra(self, tipo: Tipo, dati: bytes) -> int | None:
        """Gira i byte al visore così come sono.

        Args:
            tipo: Tipo.MANO o Tipo.GIUDIZIO (sceglie la porta).
            dati: il messaggio ricevuto dal server, byte per byte.

        Returns:
            t_inoltro in ns, o None se l'invio è fallito. Si prende subito PRIMA dell'invio, come t1:
            preso dopo, se il thread venisse sospeso proprio lì, la ricevuta potrebbe arrivare
            "prima" dell'inoltro e il tempo di andata e ritorno uscirebbe negativo.
        """
        t_inoltro_ns = self._orologio.ora_ns()
        try:
            self._socket.sendto(dati, self._destinazioni[tipo])
        except OSError as errore:
            self.errori_invio += 1
            if self.errori_invio % _AVVISO_OGNI == 1:
                logger.warning("Inoltro al visore fallito (%d finora): %s", self.errori_invio, errore)
            return None
        self.inoltrati[tipo] += 1
        return t_inoltro_ns

    def contatori(self) -> dict[str, int]:
        """Quanti messaggi sono partiti e quanti problemi ci sono stati (per il riepilogo)."""
        return {"mano": self.inoltrati[Tipo.MANO], "giudizio": self.inoltrati[Tipo.GIUDIZIO],
                "errori_invio": self.errori_invio, "errori_ricezione": self.errori_ricezione,
                "pacchetti_estranei": self.pacchetti_estranei}

    def chiudi(self) -> None:
        """Ferma il thread delle ricevute e chiude il socket."""
        self._fermo.set()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=2 * _ATTESA_RICEZIONE_S + 1.0)
        self._socket.close()

    def _ricevi(self, alla_ricevuta: Callable[[int, bytes], None]) -> None:
        """Thread delle ricevute: t_ricevuta si prende appena il pacchetto arriva."""
        while not self._fermo.is_set():
            try:
                dati, mittente = self._socket.recvfrom(_MAX_BYTE_PACCHETTO)
            except TimeoutError:
                continue
            except ConnectionResetError:
                # Windows: un invio precedente ha trovato chiusa la porta del visore
                # (app non ancora avviata). Il socket resta valido: si continua.
                continue
            except OSError as errore:
                if self._fermo.is_set() or self._socket.fileno() == -1:
                    return
                self.errori_ricezione += 1
                if self.errori_ricezione % _AVVISO_OGNI == 1:
                    logger.warning("Errore nel ricevere le ricevute (%d finora): %s", self.errori_ricezione, errore)
                continue
            t_ricevuta_ns = self._orologio.ora_ns()
            if mittente[0] != self._ip:
                self.pacchetti_estranei += 1
                continue
            try:
                alla_ricevuta(t_ricevuta_ns, dati)
            except Exception:  # confine del thread: un errore non deve fermare la raccolta
                logger.exception("Errore nel gestire una ricevuta")


def _indirizzo_locale(ip_visore: str) -> str:
    """Con il visore su questo stesso PC (prove in locale) si ascolta solo su 127.0.0.1:
    così il firewall di Windows non apre finestre."""
    return "127.0.0.1" if ipaddress.IPv4Address(ip_visore).is_loopback else "0.0.0.0"
