"""
PC_PAZIENTE.PY - Il programma del PC paziente (visore passivo)
==============================================================
Il PC paziente fa da postino tra la webcam, il SERVER IA e il visore:

    webcam → JPEG → FRAME (t1) ──────────────────────────► SERVER IA
    visore ◄── UDP ── MANO (t11), GIUDIZIO (t12) ◄───────── SERVER IA
    visore ── RICEVUTA ──► PC         (misura il tratto PC → visore)

MANO e GIUDIZIO vengono girati al visore così come arrivano, senza
ricodificarli. In più il programma manda un PING al secondo, per stimare lo
scarto tra gli orologi del PC e del server, e salva tutte le misure in
misure/<prova>_paziente_<data_ora>/ (vedi misure_paziente.py). La cartella si
crea solo quando la prova parte davvero (server raggiunto).

I PING viaggiano su una connessione a parte, ws://<server>:8766/orologio
(--porta-orologio, vedi ping_orologio.py), così il netem del gateway sulla porta
8765 non li ritarda; se quella connessione non va, tornano sulla principale.
La sessione principale resta aperta grazie alle immagini: il server la chiude
dopo 10 s senza messaggi.

Codici di uscita: 0 = prova completa (o fermata con Ctrl+C); 1 = prova non
partita (webcam, server o porte del PC); 2 = prova finita prima del tempo
(server che chiude, webcam che si ferma): il motivo è anche in run_info.json.

Esempi:
    python pc_paziente.py --camera 1 --visore 169.254.58.146 --nome-prova lab_cavo --secondi 120
    python pc_paziente.py --server ws://127.0.0.1:8765/paziente --sorgente sintetica --visore 127.0.0.1
    python pc_paziente.py --camera 1 --fps 60 --porta-tcp-locale 40000 --nome-prova lab_netem
"""

from __future__ import annotations

import asyncio
import errno
import logging
import socket
import struct
import sys
import time
from dataclasses import asdict
from typing import Any, Callable

from websockets.asyncio.client import ClientConnection, connect
from websockets.exceptions import ConnectionClosed, WebSocketException
from websockets.uri import parse_uri

from config import ConfigPaziente, da_riga_di_comando
from inoltro_visore import IndirizziVisore, InoltroVisore
from misure_paziente import (
    FILE_FRAME, FILE_MESSAGGI, FILE_PING, FILE_RICEVUTE, FRAME_PER_STATO, TABELLE, MessaggioDiRitorno,
    RegistroInoltri, StatoPaziente, riga_frame, riga_messaggio, riga_ping, riga_ricevuta,
    stampa_riepilogo, tempi_ricevuta,
)
from orologio import OrologioPreciso
from ping_orologio import PingOrologio
from protocollo import (
    ErroreProtocollo, MessaggioFrame, MessaggioGiudizio, MessaggioMano, MessaggioPong, MessaggioRicevuta, Tipo,
    codifica_frame, decodifica,
)
from registro_misure import RegistroMisure, info_ambiente
from sorgenti import CodaFoto, FotoPronta, Produttore, Sorgente, apri_sorgente

logger = logging.getLogger("pc_paziente")

MOTIVO_COMPLETA = "durata"        # gli altri motivi: server, sorgente, errore, interrotta
_ATTESA_ULTIME_RISPOSTE_S = 1.0
_ATTESA_FINE_PRODUTTORE_S = 2.0
_MAX_BYTE_DAL_SERVER = 64 * 1024
_INTERVALLO_GIL_S = 0.0005        # vedi main()
# Porta TCP fissa del PC (--porta-tcp-locale): vedi _presa_con_porta_fissa
_LINGER_ZERO = struct.pack("HH" if sys.platform == "win32" else "ii", 1, 0)    # struct linger: attivo, 0 s
_WINERROR_PORTA_RISERVATA = 10013  # porta riservata da Windows (Hyper-V, WSL, Docker)
_WINERROR_PORTA_FERMA = 52         # coppia di porte ancora ferma (TIME_WAIT) sul PC
_ATTESA_RISPOSTA_SERVER_S = 5.0    # oltre, il server di solito tiene ferma la connessione di prima
_ATTESA_PORTA_FERMA_S = 130.0      # Windows 11 libera una coppia di porte dopo 120 s (misurato il 26/10)


class PortaNonUtilizzabile(OSError):
    """La porta TCP fissa del PC è riservata da Windows o già in uso: riprovare non serve."""


class SessionePaziente:
    """Una prova: invio delle immagini, ricezione e inoltro, PING, misure."""

    def __init__(self, orologio: OrologioPreciso, registro: RegistroMisure, inoltro: InoltroVisore | None,
                 url_orologio: str | None = None, porta_orologio: int = 0) -> None:
        """Prepara la prova.

        Args:
            orologio: orologio preciso per tutti gli istanti.
            registro: dove scrivere le misure.
            inoltro: inoltro al visore (None = nessun visore).
            url_orologio: connessione a parte per i PING (None = PING sulla connessione principale).
            porta_orologio: il valore di --porta-orologio, per run_info.json.
        """
        self._orologio = orologio
        self._registro = registro
        self.inoltro = inoltro
        self.stato = StatoPaziente()
        self.coda = CodaFoto()
        self.inoltri = RegistroInoltri()
        self.ping = PingOrologio(orologio, url_orologio, porta_orologio, self.pong_arrivato)

    async def invia_immagini(self, ws: ClientConnection) -> None:
        """Spedisce le foto appena sono pronte; t1 = istante di invio."""
        while True:
            foto = await self.coda.prendi()
            t1_ns = self._orologio.ora_ns()
            try:
                await ws.send(codifica_frame(MessaggioFrame(foto.frame_id, t1_ns, foto.jpeg)))
            except asyncio.CancelledError:
                # websockets scrive i byte e solo dopo aspetta: annullato qui, il frame è già partito
                self._annota_invio(foto, t1_ns)
                raise
            self._annota_invio(foto, t1_ns)

    def _annota_invio(self, foto: FotoPronta, t1_ns: int) -> None:
        self._registro.scrivi(FILE_FRAME, riga_frame(foto, t1_ns))
        self.stato.registra_invio(foto, t1_ns)
        if self.stato.frame_inviati % FRAME_PER_STATO == 0:
            logger.info(self.stato.stato_breve())

    def pong_arrivato(self, pong: MessaggioPong, t_d_ns: int) -> None:
        """Un PONG, da una connessione o dall'altra (t_d già preso all'arrivo): riga in paziente_ping.csv."""
        self._registro.scrivi(FILE_PING, riga_ping(pong, t_d_ns))
        self.stato.registra_ping(pong, t_d_ns)

    async def ricevi(self, ws: ClientConnection) -> None:
        """Riceve MANO, GIUDIZIO e PONG: t11/t12 all'arrivo, poi subito l'inoltro al visore."""
        try:
            async for dati in ws:
                t_arrivo_ns = self._orologio.ora_ns()
                if isinstance(dati, str):
                    self.stato.messaggi_non_validi += 1
                    continue
                try:
                    messaggio = decodifica(dati)
                except ErroreProtocollo as errore:
                    self.stato.messaggi_non_validi += 1
                    logger.warning("Messaggio non valido dal server: %s", errore)
                    continue
                if isinstance(messaggio, (MessaggioMano, MessaggioGiudizio)):
                    self._gira_al_visore(messaggio, dati, t_arrivo_ns)
                elif isinstance(messaggio, MessaggioPong):         # PING sulla connessione principale
                    self.pong_arrivato(messaggio, t_arrivo_ns)
                else:
                    self.stato.messaggi_non_validi += 1
        except ConnectionClosed:
            pass

    def _gira_al_visore(self, messaggio: MessaggioDiRitorno, dati: bytes, t_arrivo_ns: int) -> None:
        """Inoltro immediato (prima di qualsiasi registrazione), poi le misure."""
        tipo = Tipo.MANO if isinstance(messaggio, MessaggioMano) else Tipo.GIUDIZIO
        t_inoltro_ns = self.inoltro.inoltra(tipo, dati) if self.inoltro is not None else None
        if t_inoltro_ns is not None:
            self.inoltri.ricorda(tipo, messaggio.frame_id, messaggio.t1_ns, t_inoltro_ns)
        self._registro.scrivi(FILE_MESSAGGI, riga_messaggio(messaggio, t_arrivo_ns, t_inoltro_ns))
        self.stato.registra_messaggio(messaggio, t_arrivo_ns, t_inoltro_ns)

    def ricevuta_arrivata(self, t_ricevuta_ns: int, dati: bytes) -> None:
        """Una ricevuta del visore (eseguita nel ciclo asyncio, t_ricevuta già preso)."""
        try:
            ricevuta = decodifica(dati)
        except ErroreProtocollo:
            self.stato.ricevute_non_valide += 1
            return
        if not isinstance(ricevuta, MessaggioRicevuta):
            self.stato.ricevute_non_valide += 1
            return
        inoltro = self.inoltri.trova(ricevuta.tipo_ricevuto, ricevuta.frame_id)
        if inoltro is None:
            self.stato.ricevute_non_abbinate += 1
            return
        tempi = tempi_ricevuta(ricevuta, inoltro, t_ricevuta_ns)
        self._registro.scrivi(FILE_RICEVUTE, riga_ricevuta(ricevuta, inoltro, t_ricevuta_ns, tempi))
        self.stato.registra_ricevuta(ricevuta.tipo_ricevuto, tempi)

    def riepilogo(self, sorgente: Sorgente, motivo_fine: str, durata_s: float) -> dict[str, Any]:
        """Il riepilogo della prova, con il motivo della fine e i dati della sorgente."""
        inoltri = self.inoltro.contatori() if self.inoltro is not None else None
        riepilogo = self.stato.riepilogo(self.coda.scartate, inoltri)
        riepilogo.update(motivo_fine=motivo_fine, durata_s=round(durata_s, 2), sorgente=sorgente.info(),
                         ping=self.ping.info())
        return riepilogo


class _Risorse:
    """Ciò che va chiuso alla fine della prova, qualunque cosa succeda (si può chiudere due volte)."""

    def __init__(self, sorgente: Sorgente) -> None:
        self.sorgente = sorgente
        self.inoltro: InoltroVisore | None = None
        self.ws: ClientConnection | None = None
        self.presa: socket.socket | None = None          # solo con la porta TCP fissa: vedi _chiudi_ws
        self.produttore: Produttore | None = None
        self._chiuse = False

    async def chiudi(self) -> None:
        """Ferma il thread delle immagini, poi rilascia webcam, socket UDP e connessione."""
        if self._chiuse:
            return
        self._chiuse = True
        if self.produttore is not None and self.produttore.is_alive():
            self.produttore.ferma()
            await asyncio.to_thread(self.produttore.join, _ATTESA_FINE_PRODUTTORE_S)
        if self.produttore is not None and self.produttore.is_alive():
            logger.warning("La sorgente delle immagini non si ferma: la lascio chiudere al sistema")
        else:
            self.sorgente.chiudi()
        if self.inoltro is not None:
            await asyncio.to_thread(self.inoltro.chiudi)      # aspetta il thread senza fermare il ciclo
        if self.ws is not None:
            await _chiudi_ws(self.ws, self.presa)


def _nel_ciclo(ciclo: asyncio.AbstractEventLoop, funzione: Callable[..., None], *argomenti: Any) -> None:
    """Fa eseguire la funzione dal ciclo asyncio; la usano gli altri thread."""
    try:
        ciclo.call_soon_threadsafe(funzione, *argomenti)
    except RuntimeError:            # ciclo già chiuso: la prova è finita
        pass


def _codice(errore: OSError) -> int | None:
    """Il codice dell'errore: quello di Windows se c'è, altrimenti errno."""
    return getattr(errore, "winerror", None) or errore.errno


def _presa_con_porta_fissa(porta: int) -> socket.socket:
    """Un socket TCP sulla porta fissa del PC, pronto per collegarsi al server.

    Con SO_LINGER a 0, chiuso senza shutdown, il socket manda un reset: così Windows non tiene
    ferma la coppia di porte per 2 minuti (TIME_WAIT), né sul PC né sul server, e la prova dopo
    riparte subito dalla stessa porta. Provato il 26/10 su Windows 11: con la chiusura normale
    la prova dopo restava appesa una volta su due. Vale anche se il programma viene chiuso male.

    Raises:
        PortaNonUtilizzabile: se Windows riserva la porta o la usa già un altro programma.
    """
    presa = socket.socket(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP)
    try:
        presa.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, _LINGER_ZERO)
        presa.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)     # messaggi piccoli subito (niente Nagle)
        presa.setblocking(False)
        try:
            presa.bind(("0.0.0.0", porta))
        except OSError as errore:
            if _codice(errore) in (_WINERROR_PORTA_RISERVATA, errno.EACCES):
                raise PortaNonUtilizzabile(
                    f"Windows riserva la porta TCP {porta} (Hyper-V, WSL o Docker): scegline un'altra con "
                    "--porta-tcp-locale. Le porte riservate si vedono con: "
                    "netsh interface ipv4 show excludedportrange protocol=tcp") from errore
            raise PortaNonUtilizzabile(
                f"Porta TCP {porta} del PC già in uso (c'è già un pc_paziente acceso?): chiudilo o scegli "
                f"un'altra porta con --porta-tcp-locale ({errore})") from errore
    except BaseException:
        presa.close()
        raise
    return presa


async def _collega_da_porta_fissa(url: str, porta: int) -> tuple[ClientConnection, socket.socket]:
    """Si collega al server partendo dalla porta fissa del PC.

    Returns:
        La connessione e il suo socket, da chiudere con _chiudi_ws.
    """
    uri = parse_uri(url)
    ciclo = asyncio.get_running_loop()
    indirizzi = await ciclo.getaddrinfo(uri.host, uri.port, family=socket.AF_INET, type=socket.SOCK_STREAM)
    presa = _presa_con_porta_fissa(porta)
    try:
        await asyncio.wait_for(ciclo.sock_connect(presa, indirizzi[0][4]), _ATTESA_RISPOSTA_SERVER_S)
        ws = await connect(url, sock=presa, proxy=None, max_size=_MAX_BYTE_DAL_SERVER, compression=None,
                           ping_interval=None)
    except BaseException:
        presa.close()
        raise
    return ws, presa


async def _chiudi_ws(ws: ClientConnection, presa: socket.socket | None) -> None:
    """Chiude la connessione col server.

    Senza porta fissa (presa None): la chiusura normale di WebSocket. Con la porta fissa si chiude
    il socket direttamente, senza shutdown: parte un reset e la porta si può riusare subito (vedi
    _presa_con_porta_fissa). Le ultime risposte sono già arrivate; il server vede la connessione
    chiusa senza saluto finale e chiude la sessione come al solito.
    """
    if presa is None:
        await ws.close()
        return
    presa.close()
    await ws.wait_closed()


def _porta_ferma(porta: int, url: str) -> str:
    """Cosa fare se dalla porta fissa il collegamento resta appeso: o connessione di prima ferma, o rete."""
    altra = porta + 1 if porta < 65535 else porta - 1
    uri = parse_uri(url)
    return (f"Dalla porta TCP {porta} del PC il server non risponde. Se la prova prima è finita perché il server "
            f"ha chiuso (codice 2), il server tiene ferma quella connessione per al massimo 2 minuti: aspetta, "
            f"oppure usa --porta-tcp-locale {altra}. Altrimenti è la rete: controlla gateway e rotte "
            f"(Test-NetConnection {uri.host} -Port {uri.port})")


async def _connetti(url: str, attesa_s: float,
                    porta_tcp: int = 0) -> tuple[ClientConnection, socket.socket | None]:
    """Si collega al server, riprovando finché non è pronto (il caricamento richiede secondi).

    Args:
        url: indirizzo WebSocket del server.
        attesa_s: per quanti secondi riprovare.
        porta_tcp: porta TCP fissa del PC da cui partire (0 = la sceglie Windows).

    Returns:
        La connessione e, con la porta fissa, il suo socket (None altrimenti): servono a _chiudi_ws.

    Raises:
        PortaNonUtilizzabile: subito, se la porta fissa è riservata o in uso.
        ConnectionError: se il server non risponde in tempo.
    """
    limite = time.monotonic() + attesa_s
    avvisato = False
    while True:
        try:
            if porta_tcp:
                return await _collega_da_porta_fissa(url, porta_tcp)
            return await connect(url, max_size=_MAX_BYTE_DAL_SERVER, compression=None, ping_interval=None), None
        except PortaNonUtilizzabile:
            raise
        except OSError as errore:
            ferma = porta_tcp > 0 and (isinstance(errore, TimeoutError) or _codice(errore) == _WINERROR_PORTA_FERMA)
            if time.monotonic() >= limite:
                motivo = _porta_ferma(porta_tcp, url) if ferma else f"Server non raggiungibile su {url}"
                raise ConnectionError(motivo) from errore
            if ferma and not avvisato:
                logger.warning("%s. Intanto riprovo ogni 2 s (Ctrl+C per smettere)", _porta_ferma(porta_tcp, url))
                limite = max(limite, time.monotonic() + _ATTESA_PORTA_FERMA_S)
                avvisato = True
            elif not ferma:
                logger.info("Server non ancora pronto (%s): riprovo tra 2 s", type(errore).__name__)
            await asyncio.sleep(2.0)


def _motivo_fine(nome: str, compito: asyncio.Task[Any], ws: ClientConnection, secondi: float) -> str:
    """Dice nel terminale perché la prova è finita e restituisce il motivo da salvare."""
    errore = None if compito.cancelled() else compito.exception()
    if nome == "durata":
        logger.info("Fine della prova: passati %.0f s", secondi)
        return MOTIVO_COMPLETA
    if nome == "sorgente":
        logger.error("La prova finisce prima: la sorgente delle immagini si è fermata (vedi sopra)")
        return "sorgente"
    if errore is None or isinstance(errore, ConnectionClosed):
        logger.warning("La prova finisce prima: il server ha chiuso la connessione (codice %s: %s)",
                       ws.close_code, ws.close_reason or "-")
        return "server"
    logger.error("La prova finisce prima per un errore (%s)", nome, exc_info=errore)
    return "errore"


async def _gira(sessione: SessionePaziente, ws: ClientConnection, produttore: Produttore,
                fine_produttore: asyncio.Event, secondi: float, presa: socket.socket | None = None) -> str:
    """La prova vera e propria: dura 'secondi' (0 = fino a Ctrl+C), finché ci sono server e immagini.

    Returns:
        Il motivo della fine: "durata" se la prova è completa.
    """
    compiti: dict[str, asyncio.Task[Any]] = {
        "ricezione": asyncio.create_task(sessione.ricevi(ws)),
        "invio": asyncio.create_task(sessione.invia_immagini(ws)),
        "ping": asyncio.create_task(sessione.ping.gira(ws)),          # apre anche la connessione dell'orologio
        "sorgente": asyncio.create_task(fine_produttore.wait()),
    }
    if secondi > 0:
        compiti["durata"] = asyncio.create_task(asyncio.sleep(secondi))
    produttore.start()
    try:
        fatti, _ = await asyncio.wait(compiti.values(), return_when=asyncio.FIRST_COMPLETED)
        nome = next(nome for nome, compito in compiti.items() if compito in fatti)
        motivo = _motivo_fine(nome, compiti[nome], ws, secondi)
        produttore.ferma()
        compiti["invio"].cancel()
        if not compiti["ricezione"].done():
            await asyncio.sleep(_ATTESA_ULTIME_RISPOSTE_S)        # arrivano le ultime risposte
    finally:
        produttore.ferma()
        for nome, compito in compiti.items():
            if nome != "ricezione":
                compito.cancel()
        await sessione.ping.chiudi()          # saluto WebSocket sull'orologio (porta del PC scelta da Windows)
        await _chiudi_ws(ws, presa)
        await asyncio.gather(*compiti.values(), return_exceptions=True)
    return motivo


def _scrivi_strada_ping(cfg: ConfigPaziente) -> None:
    """Dice nel terminale dove andranno i PING quando non c'è la connessione dell'orologio."""
    if cfg.url_orologio is not None:
        return                             # lo dice ping_orologio.py quando la apre (o non ci riesce)
    if cfg.porta_orologio == 0:
        logger.info("PING sulla connessione principale (--porta-orologio 0), come prima del 03/11")
    else:
        logger.warning("--porta-orologio %d è la porta di --server: i PING restano sulla connessione principale",
                       cfg.porta_orologio)


async def _prova(cfg: ConfigPaziente, orologio: OrologioPreciso, registro: RegistroMisure,
                 risorse: _Risorse) -> dict[str, Any]:
    """Una prova già collegata al server: invio, ricezione, inoltro, riepilogo."""
    ciclo = asyncio.get_running_loop()
    assert risorse.ws is not None
    sessione = SessionePaziente(orologio, registro, risorse.inoltro, cfg.url_orologio, cfg.porta_orologio)
    _scrivi_strada_ping(cfg)
    fine_produttore = asyncio.Event()
    risorse.produttore = Produttore(risorse.sorgente, orologio, cfg.qualita,
                                    consegna=lambda foto: _nel_ciclo(ciclo, sessione.coda.metti, foto),
                                    alla_fine=lambda _errore: _nel_ciclo(ciclo, fine_produttore.set))
    if risorse.inoltro is not None:
        risorse.inoltro.avvia(lambda t_ns, dati: _nel_ciclo(ciclo, sessione.ricevuta_arrivata, t_ns, dati))
        logger.info("Inoltro al visore %s: MANO -> porta %d, GIUDIZIO -> porta %d (ricevute sulla porta %d)",
                    cfg.visore, cfg.porta_mano, cfg.porta_giudizio, risorse.inoltro.porta_locale)
    else:
        logger.info("Nessun visore indicato (--visore): MANO e GIUDIZIO non vengono inoltrati")
    logger.info("Collegato a %s dalla porta TCP %d del PC: invio fino a %.0f immagini/s (sorgente: %s)",
                cfg.server, risorse.ws.local_address[1], cfg.fps, cfg.sorgente)
    inizio_s = time.perf_counter()
    motivo = "interrotta"
    try:
        motivo = await _gira(sessione, risorse.ws, risorse.produttore, fine_produttore, cfg.secondi, risorse.presa)
    finally:
        await sessione.ping.chiudi()       # di solito già chiusa da _gira: qui per sicurezza
        await risorse.chiudi()             # prima si fermano i thread...
        await asyncio.sleep(0)             # ...poi si contano le ultime ricevute già arrivate
        riepilogo = sessione.riepilogo(risorse.sorgente, motivo, time.perf_counter() - inizio_s)
        registro.chiudi(riepilogo)
        stampa_riepilogo(riepilogo, registro.cartella)
    return riepilogo


async def esegui(cfg: ConfigPaziente) -> dict[str, Any]:
    """Esegue una prova completa e salva le misure.

    Args:
        cfg: parametri della prova.

    Returns:
        Il riepilogo della prova (lo stesso salvato in run_info.json).

    Raises:
        RuntimeError: se la webcam o il video non si aprono.
        OSError: se il server non risponde o una porta del PC (UDP del visore, TCP fissa) è occupata.
    """
    orologio = OrologioPreciso()
    risorse = _Risorse(apri_sorgente(cfg))
    try:
        if cfg.visore is not None:
            risorse.inoltro = InoltroVisore(
                IndirizziVisore(cfg.visore, cfg.porta_mano, cfg.porta_giudizio, cfg.porta_locale), orologio)
        risorse.ws, risorse.presa = await _connetti(cfg.server, cfg.attesa_connessione_s, cfg.porta_tcp_locale)
        registro = RegistroMisure(
            cfg.cartella_misure, f"{cfg.nome_prova}_paziente", TABELLE,
            info={"ruolo": "pc_paziente", "config": asdict(cfg), "ambiente": info_ambiente(),
                  "orologio": orologio.info(), "sorgente": risorse.sorgente.info(),
                  "porta_tcp_pc": risorse.ws.local_address[1]},
        )
        return await _prova(cfg, orologio, registro, risorse)
    finally:
        await risorse.chiudi()


def main() -> None:
    """Punto di ingresso da riga di comando."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    # Quando arriva un messaggio, il ciclo asyncio deve riprendere il controllo in
    # fretta anche se gli altri thread lavorano: altrimenti t11 e t12 verrebbero
    # presi in ritardo (con i 5 ms predefiniti di Python).
    sys.setswitchinterval(_INTERVALLO_GIL_S)
    cfg = da_riga_di_comando()
    try:
        riepilogo = asyncio.run(esegui(cfg))
    except KeyboardInterrupt:
        logger.info("Prova interrotta dall'utente (Ctrl+C)")
        return
    except (RuntimeError, OSError, WebSocketException) as errore:
        logger.error("Prova non partita: %s", errore)
        sys.exit(1)
    if riepilogo["motivo_fine"] != MOTIVO_COMPLETA:
        sys.exit(2)


if __name__ == "__main__":
    main()
