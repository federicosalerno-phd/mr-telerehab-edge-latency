"""
FINTO_GATEWAY.PY - Un "gateway" di prova che gira su un PC qualsiasi
====================================================================
Serve a provare la catena di misura senza il gateway vero. Si mette in mezzo
tra PC paziente e server, gira i byte da una parte all'altra e intanto scrive
due catture, come farebbe tcpdump sulle due schede del gateway:

    PC paziente ──► finto gateway (ascolta su 8766) ──► SERVER IA (8765)
                    lato_paziente.pcap      lato_server.pcap

Può aggiungere un ritardo fisso in ciascun verso, come netem: l'analisi deve
ritrovarlo nell'attraversamento del gateway.

È un programma, non un router: apre due connessioni TCP separate e gira i dati.
Nelle catture però scrive pacchetti come quelli di un router (stessi indirizzi e
stessa numerazione TCP sui due lati), oppure come un router con NAT (--nat:
indirizzo, porta e numerazione diversi sul lato server). Gli orari vengono da
orologio.py, lo stesso orologio di server e PC paziente.

Esempio (server già acceso sulla porta 8765):
    python finto_gateway.py --cartella catture/collaudo_gateway --ritardo-verso-server 5 --ritardo-verso-paziente 3
    python pc_paziente.py --server ws://127.0.0.1:8766/paziente --sorgente sintetica --secondi 30
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import math
import random
import socket
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Sequence, Tuple

from orologio import OrologioPreciso
from pacchetti_tcp import FLAG_ACK, FLAG_SYN
from scrivi_pcap import ScrittoreCattura, pacchetto_tcp

logger = logging.getLogger("finto_gateway")

_MSS = 1448                     # byte di dati per pacchetto, come su Ethernet
_LETTURA_MAX = 65536
_RITARDO_MAX_MS = 10_000.0


@dataclass(frozen=True)
class ConfigFintoGateway:
    """Parametri del finto gateway.

    Attributes:
        cartella: dove scrivere lato_paziente.pcap e lato_server.pcap.
        host_ascolto, porta_ascolto: dove aspetta il PC paziente.
        host_server, porta_server: dove si trova il server IA.
        ritardo_verso_server_ms: ritardo aggiunto a ogni pezzo diretto al server.
        ritardo_verso_paziente_ms: ritardo aggiunto a ogni pezzo diretto al PC paziente.
        nat: se vero, sul lato server le catture mostrano indirizzo e porta del gateway.
        una_connessione: se vero, il programma si chiude quando finisce la prima connessione.
    """

    cartella: Path
    host_ascolto: str = "127.0.0.1"
    porta_ascolto: int = 8766
    host_server: str = "127.0.0.1"
    porta_server: int = 8765
    ritardo_verso_server_ms: float = 0.0
    ritardo_verso_paziente_ms: float = 0.0
    nat: bool = False
    una_connessione: bool = False

    def __post_init__(self) -> None:
        """Controlla i valori prima di aprire porte e file."""
        if not 0 <= self.porta_ascolto <= 65535 or not 1 <= self.porta_server <= 65535:
            raise ValueError("porte non valide")
        for nome in ("ritardo_verso_server_ms", "ritardo_verso_paziente_ms"):
            valore = getattr(self, nome)
            if not math.isfinite(valore) or not 0 <= valore <= _RITARDO_MAX_MS:
                raise ValueError(f"{nome} deve essere tra 0 e {_RITARDO_MAX_MS:.0f} ms")


@dataclass(frozen=True)
class _Lato:
    """Come appare una connessione su una scheda: indirizzi e numeri di sequenza iniziali."""

    ip_paziente: str
    porta_paziente: int
    ip_server: str
    porta_server: int
    isn_verso_server: int
    isn_verso_paziente: int


class FintoGateway:
    """Gira i byte tra PC paziente e server e scrive le due catture."""

    def __init__(self, cfg: ConfigFintoGateway, orologio: OrologioPreciso) -> None:
        """Crea la cartella e apre le due catture."""
        Path(cfg.cartella).mkdir(parents=True, exist_ok=True)
        self._cfg = cfg
        self._orologio = orologio
        self._catture = {
            "paziente": ScrittoreCattura(Path(cfg.cartella) / "lato_paziente.pcap"),
            "server": ScrittoreCattura(Path(cfg.cartella) / "lato_server.pcap"),
        }
        self.connessioni = 0
        self.aperte = 0
        self.byte_verso_server = 0
        self.byte_verso_paziente = 0
        self.connessione_finita = asyncio.Event()

    def chiudi(self) -> None:
        """Chiude le catture (si può chiamare più volte)."""
        if self.aperte:
            logger.warning("Chiudo le catture con %d connessioni ancora aperte: la loro fine manca", self.aperte)
        for cattura in self._catture.values():
            cattura.chiudi()

    async def aspetta_connessioni(self, limite_s: float = 5.0) -> None:
        """Aspetta che le connessioni in corso finiscano di scrivere (al massimo `limite_s`)."""
        scadenza = asyncio.get_running_loop().time() + limite_s
        while self.aperte and asyncio.get_running_loop().time() < scadenza:
            await asyncio.sleep(0.01)

    async def gestisci(self, lettore_paziente: asyncio.StreamReader,
                       scrittore_paziente: asyncio.StreamWriter) -> None:
        """Una connessione del PC paziente: collegamento al server e due versi in parallelo."""
        _spegni_nagle(scrittore_paziente)
        try:
            lettore_server, scrittore_server = await asyncio.open_connection(self._cfg.host_server,
                                                                             self._cfg.porta_server)
        except OSError as errore:
            logger.error("Server non raggiungibile (%s): chiudo la connessione del paziente", errore)
            scrittore_paziente.close()
            return
        self.connessioni += 1
        self.aperte += 1
        lati = self._lati(scrittore_paziente, scrittore_server)
        adesso = self._orologio.ora_ns()
        for nome, lato in zip(("paziente", "server"), lati):
            _scrivi_apertura(self._catture[nome], lato, adesso)
        trasferiti = 0
        try:
            trasferiti = sum(await asyncio.gather(
                self._verso(lettore_paziente, scrittore_server, lati, verso_server=True),
                self._verso(lettore_server, scrittore_paziente, lati, verso_server=False),
            ))
        finally:
            for scrittore in (scrittore_paziente, scrittore_server):
                scrittore.close()
            self.aperte -= 1
            if trasferiti:
                self.connessione_finita.set()
            else:
                logger.info("Connessione chiusa senza dati (una prova di collegamento?): non conta")

    def _lati(self, scrittore_paziente: asyncio.StreamWriter,
              scrittore_server: asyncio.StreamWriter) -> Tuple[_Lato, _Lato]:
        ip_paziente, porta_paziente = scrittore_paziente.get_extra_info("peername")[:2]
        ip_server, porta_server = scrittore_server.get_extra_info("peername")[:2]
        lato = _Lato(ip_paziente, porta_paziente, ip_server, porta_server,
                     random.getrandbits(32), random.getrandbits(32))
        if not self._cfg.nat:
            return lato, lato                 # come un router: lo stesso pacchetto sulle due schede
        ip_gateway, porta_gateway = scrittore_server.get_extra_info("sockname")[:2]
        return lato, _Lato(ip_gateway, porta_gateway, ip_server, porta_server,
                           random.getrandbits(32), random.getrandbits(32))

    async def _verso(self, lettore: asyncio.StreamReader, scrittore: asyncio.StreamWriter,
                     lati: Tuple[_Lato, _Lato], verso_server: bool) -> int:
        """Un verso: ogni pezzo letto "entra" da una scheda e, dopo il ritardo, "esce" dall'altra.

        Returns:
            Quanti byte sono passati in questo verso.
        """
        ritardo_ms = self._cfg.ritardo_verso_server_ms if verso_server else self._cfg.ritardo_verso_paziente_ms
        entrata, uscita = ("paziente", "server") if verso_server else ("server", "paziente")
        lato_entrata, lato_uscita = (lati[0], lati[1]) if verso_server else (lati[1], lati[0])
        coda: asyncio.Queue[Optional[Tuple[int, bytes]]] = asyncio.Queue()
        uscite = asyncio.ensure_future(self._uscite(coda, scrittore, uscita, lato_uscita, verso_server))
        posizione = 0
        try:
            while True:
                dati = await lettore.read(_LETTURA_MAX)
                adesso = self._orologio.ora_ns()
                if not dati:
                    break
                _scrivi_dati(self._catture[entrata], lato_entrata, verso_server, posizione, dati, adesso)
                posizione += len(dati)
                await coda.put((adesso + int(ritardo_ms * 1_000_000), dati))
        except OSError:
            pass                              # connessione interrotta: si chiude anche l'altro verso
        finally:
            await coda.put(None)
            await uscite
        if verso_server:
            self.byte_verso_server += posizione
        else:
            self.byte_verso_paziente += posizione
        return posizione

    async def _uscite(self, coda: asyncio.Queue[Optional[Tuple[int, bytes]]], scrittore: asyncio.StreamWriter,
                      uscita: str, lato: _Lato, verso_server: bool) -> None:
        """Spedisce i pezzi in ordine, ognuno non prima del suo istante di uscita."""
        posizione = 0
        try:
            while True:
                elemento = await coda.get()
                if elemento is None:
                    break
                quando_ns, dati = elemento
                attesa_s = (quando_ns - self._orologio.ora_ns()) / 1e9
                if attesa_s > 0:
                    # time.sleep in un thread: su Windows asyncio.sleep può scattare solo ogni ~15 ms,
                    # time.sleep (Python 3.11+) è preciso sotto il millisecondo
                    await asyncio.get_running_loop().run_in_executor(None, time.sleep, attesa_s)
                _scrivi_dati(self._catture[uscita], lato, verso_server, posizione, dati, self._orologio.ora_ns())
                posizione += len(dati)
                scrittore.write(dati)
                await scrittore.drain()
            if scrittore.can_write_eof():
                scrittore.write_eof()
        except OSError:
            pass


def _spegni_nagle(scrittore: asyncio.StreamWriter) -> None:
    """TCP_NODELAY sulla connessione accettata dal PC paziente.

    Su Windows asyncio non lo mette da solo sulle connessioni accettate (vedi
    SERVER IA\\rete_tcp.py): in rete vera i messaggi piccoli verso il PC aspetterebbero
    la sua conferma, e la cattura (scritta prima dell'invio) non lo mostrerebbe.
    """
    sock = scrittore.get_extra_info("socket")
    try:
        if sock is not None:
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    except OSError as errore:
        logger.warning("TCP_NODELAY non impostato verso il paziente (%s)", errore)


def _scrivi_apertura(cattura: ScrittoreCattura, lato: _Lato, tempo_ns: int) -> None:
    """SYN e SYN-ACK: dicono al lettore da dove si contano i byte."""
    if cattura.chiuso:
        return
    cattura.scrivi(tempo_ns, pacchetto_tcp(lato.ip_paziente, lato.porta_paziente, lato.ip_server,
                                           lato.porta_server, lato.isn_verso_server, flag=FLAG_SYN))
    cattura.scrivi(tempo_ns, pacchetto_tcp(lato.ip_server, lato.porta_server, lato.ip_paziente,
                                           lato.porta_paziente, lato.isn_verso_paziente,
                                           flag=FLAG_SYN | FLAG_ACK, ack=lato.isn_verso_server + 1))


def _scrivi_dati(cattura: ScrittoreCattura, lato: _Lato, verso_server: bool, posizione: int, dati: bytes,
                 tempo_ns: int) -> None:
    """Un pezzo di dati, diviso in pacchetti da _MSS byte con lo stesso orario."""
    if cattura.chiuso:
        return                                # catture già chiuse: il programma si sta fermando
    if verso_server:
        indirizzi = (lato.ip_paziente, lato.porta_paziente, lato.ip_server, lato.porta_server)
        isn = lato.isn_verso_server
    else:
        indirizzi = (lato.ip_server, lato.porta_server, lato.ip_paziente, lato.porta_paziente)
        isn = lato.isn_verso_paziente
    for inizio in range(0, len(dati), _MSS):
        cattura.scrivi(tempo_ns, pacchetto_tcp(*indirizzi, seq=isn + 1 + posizione + inizio,
                                               dati=dati[inizio:inizio + _MSS]))


async def avvia(cfg: ConfigFintoGateway) -> None:
    """Ascolta il PC paziente finché non arriva Ctrl+C (o finisce la prima connessione)."""
    gateway = FintoGateway(cfg, OrologioPreciso())
    server = await asyncio.start_server(gateway.gestisci, cfg.host_ascolto, cfg.porta_ascolto)
    logger.info("Finto gateway pronto: %s:%d -> %s:%d (ritardi %.1f ms verso il server, %.1f ms verso il "
                "paziente%s). Catture in %s", cfg.host_ascolto, cfg.porta_ascolto, cfg.host_server,
                cfg.porta_server, cfg.ritardo_verso_server_ms, cfg.ritardo_verso_paziente_ms,
                ", con NAT" if cfg.nat else "", cfg.cartella)
    try:
        async with server:
            if cfg.una_connessione:
                await gateway.connessione_finita.wait()
                logger.info("Connessione finita: chiusura (--una-connessione)")
            else:
                await server.serve_forever()
    finally:
        await gateway.aspetta_connessioni()
        gateway.chiudi()
        logger.info("Connessioni %d, byte verso il server %d, verso il paziente %d", gateway.connessioni,
                    gateway.byte_verso_server, gateway.byte_verso_paziente)


def _indirizzo(testo: str) -> Tuple[str, int]:
    """Converte "127.0.0.1:8766" in ("127.0.0.1", 8766)."""
    host, _, porta = testo.rpartition(":")
    if not host or not porta.isdigit():
        raise argparse.ArgumentTypeError(f"indirizzo non valido: '{testo}' (esempio: 127.0.0.1:8766)")
    return host, int(porta)


def da_riga_di_comando(argv: Optional[Sequence[str]] = None) -> ConfigFintoGateway:
    """Legge i parametri dalla riga di comando."""
    parser = argparse.ArgumentParser(description="Finto gateway: gira i byte e scrive due catture")
    parser.add_argument("--cartella", type=Path, required=True, help="dove scrivere le due catture")
    parser.add_argument("--ascolta", type=_indirizzo, default=("127.0.0.1", 8766),
                        help="dove aspettare il PC paziente (default: 127.0.0.1:8766)")
    parser.add_argument("--server", type=_indirizzo, default=("127.0.0.1", 8765),
                        help="dove si trova il server IA (default: 127.0.0.1:8765)")
    parser.add_argument("--ritardo-verso-server", type=float, default=0.0, help="ms aggiunti verso il server")
    parser.add_argument("--ritardo-verso-paziente", type=float, default=0.0, help="ms aggiunti verso il paziente")
    parser.add_argument("--nat", action="store_true", help="sul lato server mostra indirizzo e porta del gateway")
    parser.add_argument("--una-connessione", action="store_true",
                        help="si chiude da solo quando il PC paziente si scollega")
    args = parser.parse_args(argv)
    try:
        return ConfigFintoGateway(args.cartella, args.ascolta[0], args.ascolta[1], args.server[0], args.server[1],
                                  args.ritardo_verso_server, args.ritardo_verso_paziente, args.nat,
                                  args.una_connessione)
    except ValueError as errore:
        parser.error(str(errore))
        raise  # parser.error esce dal programma: qui non si arriva mai


def main() -> None:
    """Punto di ingresso da riga di comando."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    cfg = da_riga_di_comando()
    try:
        asyncio.run(avvia(cfg))
    except KeyboardInterrupt:
        logger.info("Finto gateway fermato (Ctrl+C)")


if __name__ == "__main__":
    main()
