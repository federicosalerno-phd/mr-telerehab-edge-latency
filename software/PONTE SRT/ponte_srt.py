"""
PONTE_SRT.PY - Il WebSocket dell'app dentro un collegamento SRT (UDP 1234), senza cambiare l'app
================================================================================================
Due ponti, uno per lato, portano la connessione TCP dell'app (FRAME, MANO, GIUDIZIO) dentro SRT:

    ZBOOK                                                          SERVER IA
    pc_paziente.py ─TCP─► ponte zbook ══════ SRT, UDP 1234 ══════► ponte server ─TCP─► server_ia.py
    ws://127.0.0.1:8865/paziente  (127.0.0.1:8865)                   (10.66.2.2:1234)     (127.0.0.1:8765)

    PING degli orologi: pc_paziente.py --host-orologio 10.66.2.2 → ws://10.66.2.2:8766/orologio,
    diretti, fuori dal ponte e da netem (come sempre).

Così funziona con qualunque copia e opzione del server: l'app non sa che c'è SRT in mezzo,
t1 e t4 li prende l'app come sempre. Il ponte aggiunge il buffer di SRT e due passaggi in
locale (vedi plan/srt_20261104.md, §11).

Come si comporta SRT qui:
- buffer (latenza) = 2,5 × RTT, come deciso per le misure (--multiplo-rtt), con un minimo di 20 ms
  (--latenza-minima-ms): sotto i 20 ms SRT non fa in tempo a rimandare niente. L'RTT si misura
  a ogni prova, prima di collegarsi: tre collegamenti di prova ("sonde"), ognuno dura 2 RTT;
  --latenza-ms N la fissa invece a mano;
- **non butta mai pacchetti** (TLPKTDROP spento): dentro c'è un flusso TCP, un buco lo
  romperebbe. Un pacchetto che arriva dopo il buffer ferma il flusso finché non arriva;
- il ritorno (MANO, GIUDIZIO, pochi byte) ha un suo buffer, di base 20 ms
  (--latenza-ritorno-ms; --ritorno-come-andata per usare lo stesso dell'andata);
- statistiche di SRT ogni secondo in misure/<prova>_ponte_<lato>_<data_ora>/ponte_srt.csv
  (RTT, pacchetti persi, ritrasmessi, buffer), più ponte_info.json.

Uso (prima il server IA, poi il ponte server, poi il ponte ZBOOK, poi pc_paziente.py):
    sul server:  python ponte_srt.py server --ascolta 10.66.2.2
    sullo ZBOOK: python ponte_srt.py zbook --server 10.66.2.2 --nome-prova srt_perdita1_01
"""

from __future__ import annotations

import argparse
import csv
import ctypes
import ipaddress
import json
import logging
import re
import socket
import statistics
import sys
import threading
import time
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Sequence

from libreria_srt import (
    CAMPI_RIEPILOGO, PAYLOAD_LIVE, SRTO_LATENCY, SRTO_PEERLATENCY, ConnessioneSrtChiusa, ErroreSrt,
    InvioSrtInRitardo, OpzioniSrt, PresaSrt, libreria,
)

logger = logging.getLogger("ponte_srt")

CARTELLA = Path(__file__).resolve().parent
PORTA_SRT = 1234                 # UDP sul server: la porta che 02G-netem-plp.sh mette in netem (8767 fino al 09/11)
PORTA_LOCALE_ZBOOK = 8865        # TCP su 127.0.0.1 dello ZBOOK: qui si collega pc_paziente.py
APP_SERVER = ("127.0.0.1", 8765)  # server_ia.py, sullo stesso PC del ponte server
ID_SONDA = "sonda"
_NOME_VALIDO = re.compile(r"[A-Za-z0-9_-]{1,64}")
_ATTESA_SVUOTA_S = 3.0           # alla fine si aspetta che SRT abbia consegnato tutto, al massimo così
_ATTESA_RICEZIONE_MS = 200
_BLOCCO_TCP = 65536
# Tailscale porta pacchetti IP fino a 1280 byte: 1200 di dati + 16 di SRT + 8 di UDP + 20 di IP = 1244 ci
# stanno, i 1316 di base (1360 in tutto) andrebbero spezzati in due frammenti IP.
PACCHETTO_TAILSCALE = 1200
PACCHETTO_MINIMO = 188
PACCHETTO_MASSIMO_TAILSCALE = 1236       # 1280 - 20 IP - 8 UDP - 16 SRT
_RETE_TAILSCALE = ipaddress.ip_network("100.64.0.0/10")


def latenza_da_rtt(rtt_ms: float, multiplo: float, minima_ms: int) -> int:
    """Il buffer di SRT: multiplo × RTT, arrotondato, mai sotto minima_ms."""
    return max(minima_ms, round(multiplo * rtt_ms))


@dataclass(frozen=True)
class ConfigPonte:
    """Parametri di un ponte (salvati in ponte_info.json)."""

    lato: str                                   # "zbook" o "server"
    server: str = "10.66.2.2"                   # zbook: IPv4 del server IA
    ascolta: str = "0.0.0.0"                    # server: indirizzo su cui ascoltare SRT
    porta_srt: int = PORTA_SRT
    porta_locale: int = PORTA_LOCALE_ZBOOK      # zbook: porta TCP per pc_paziente.py
    app: tuple[str, int] = APP_SERVER           # server: dove sta server_ia.py
    latenza_ms: int | None = None               # zbook: None = multiplo × RTT misurato
    multiplo_rtt: float = 2.5
    latenza_minima_ms: int = 20
    latenza_ritorno_ms: int = 20
    ritorno_come_andata: bool = False
    senza_tsbpd: bool = False
    sonde: int = 3
    nome_prova: str = "srt"
    cartella_misure: Path = CARTELLA / "misure"
    intervallo_s: float = 1.0
    pacchetto_byte: int = PAYLOAD_LIVE          # byte di dati per pacchetto SRT (06/11: 1200 con Tailscale)

    def __post_init__(self) -> None:
        """Controlla i valori."""
        if self.lato not in ("zbook", "server"):
            raise ValueError(f"lato: 'zbook' o 'server', non '{self.lato}'")
        for porta in (self.porta_srt, self.app[1]):
            if not 1 <= porta <= 65535:
                raise ValueError(f"porta non valida: {porta}")
        if not 0 <= self.porta_locale <= 65535:             # 0 = una qualsiasi libera (nei test)
            raise ValueError(f"porta_locale non valida: {self.porta_locale}")
        if self.porta_srt in (8765, 8766) and self.lato == "server":
            raise ValueError("porta_srt: 8765 e 8766 sono dell'app (TCP); per SRT si usa la UDP 1234")
        if self.latenza_ms is not None and not 0 <= self.latenza_ms <= 8000:
            raise ValueError(f"latenza_ms fuori da 0-8000: {self.latenza_ms}")
        if not 0 < self.multiplo_rtt <= 20 or not 0 <= self.latenza_minima_ms <= 1000:
            raise ValueError("multiplo_rtt tra 0 e 20, latenza_minima_ms tra 0 e 1000")
        if not 0 <= self.latenza_ritorno_ms <= 8000 or not 1 <= self.sonde <= 10:
            raise ValueError("latenza_ritorno_ms tra 0 e 8000, sonde tra 1 e 10")
        if _NOME_VALIDO.fullmatch(self.nome_prova) is None:
            raise ValueError("nome_prova: da 1 a 64 caratteri tra lettere, numeri, '_' e '-'")
        if self.intervallo_s <= 0:
            raise ValueError("intervallo_s deve essere positivo")
        if not PACCHETTO_MINIMO <= self.pacchetto_byte <= PAYLOAD_LIVE:
            raise ValueError(f"pacchetto_byte tra {PACCHETTO_MINIMO} e {PAYLOAD_LIVE}: {self.pacchetto_byte}")


class RegistroPonte:
    """La cartella di una prova: ponte_srt.csv (una riga al secondo) e ponte_info.json (alla fine)."""

    COLONNE = ("t_s", "ora", *CAMPI_RIEPILOGO, "byte_da_tcp", "byte_da_srt")

    def __init__(self, cartella_base: Path, nome: str, lato: str, info: dict[str, Any]) -> None:
        self.cartella = cartella_base / f"{nome}_ponte_{lato}_{datetime.now():%Y%m%d_%H%M%S}"
        self.cartella.mkdir(parents=True, exist_ok=False)
        self.info = dict(info)
        self._inizio = time.monotonic()
        self._file = open(self.cartella / "ponte_srt.csv", "w", newline="", encoding="utf-8")
        self._csv = csv.DictWriter(self._file, fieldnames=self.COLONNE)
        self._csv.writeheader()
        self.ultime: dict[str, Any] = {}

    def riga(self, presa: PresaSrt, tubo: Tubo) -> None:
        """Una riga di statistiche di SRT (dall'inizio del collegamento)."""
        statistiche = presa.statistiche()
        if not statistiche:
            return
        self.ultime = {**statistiche, "byte_da_tcp": tubo.byte_da_tcp, "byte_da_srt": tubo.byte_da_srt}
        self._csv.writerow({"t_s": round(time.monotonic() - self._inizio, 3),
                            "ora": datetime.now().isoformat(timespec="milliseconds"), **self.ultime})
        self._file.flush()

    def chiudi(self, **altro: Any) -> None:
        """Scrive ponte_info.json con i totali e chiude il CSV."""
        self._file.close()
        self.info.update(altro, totali=self.ultime, durata_s=round(time.monotonic() - self._inizio, 2))
        (self.cartella / "ponte_info.json").write_text(json.dumps(self.info, indent=2, ensure_ascii=False,
                                                                  default=str), encoding="utf-8")


class Tubo:
    """Gira i byte tra un socket TCP e un collegamento SRT, nei due versi, finché uno dei due chiude."""

    def __init__(self, tcp: socket.socket, srt: PresaSrt, registro: RegistroPonte | None,
                 intervallo_s: float = 1.0, pacchetto_byte: int = PAYLOAD_LIVE) -> None:
        self._tcp, self._srt, self._registro = tcp, srt, registro
        self._intervallo_s = intervallo_s
        self._pacchetto = pacchetto_byte
        self.max_da_srt = 0                   # il messaggio più grande arrivato dall'altro ponte
        self._fine = threading.Event()
        self.motivo = ""
        self.byte_da_tcp = 0
        self.byte_da_srt = 0

    def gira(self) -> str:
        """Fa girare i due versi; torna quando il collegamento è finito, con il motivo."""
        versi = [threading.Thread(target=self._da_tcp_a_srt, name="tcp-srt", daemon=True),
                 threading.Thread(target=self._da_srt_a_tcp, name="srt-tcp", daemon=True)]
        for verso in versi:
            verso.start()
        while not self._fine.wait(self._intervallo_s):
            if self._registro is not None:
                self._registro.riga(self._srt, self)
        if self._registro is not None:
            self._registro.riga(self._srt, self)
        self._chiudi()
        for verso in versi:
            verso.join(2.0)
        return self.motivo

    def _finisci(self, motivo: str) -> None:
        if not self._fine.is_set():
            self.motivo = motivo
            self._fine.set()

    def _da_tcp_a_srt(self) -> None:
        try:
            while not self._fine.is_set():
                dati = self._tcp.recv(_BLOCCO_TCP)
                if not dati:
                    self._svuota()                 # prima che SRT si chiuda, l'altro capo riceve tutto
                    self._finisci("il lato TCP ha chiuso")
                    return
                for inizio in range(0, len(dati), self._pacchetto):
                    self._invia(dati[inizio:inizio + self._pacchetto])
                self.byte_da_tcp += len(dati)
        except ConnessioneSrtChiusa:
            self._finisci("SRT chiuso")
        except OSError as errore:              # anche ErroreSrt
            self._finisci(f"TCP o SRT: {errore}")

    def _invia(self, pezzo: bytes) -> None:
        """Mai buttare: se il buffer di SRT è pieno si riprova (il TCP dell'app intanto rallenta)."""
        while True:
            try:
                self._srt.invia(pezzo)
                return
            except InvioSrtInRitardo:
                if self._fine.is_set():
                    raise ConnessioneSrtChiusa("collegamento in chiusura") from None

    def _svuota(self) -> None:
        limite = time.monotonic() + _ATTESA_SVUOTA_S
        while self._srt.da_confermare() > 0 and time.monotonic() < limite:
            time.sleep(0.01)

    def _da_srt_a_tcp(self) -> None:
        buffer = ctypes.create_string_buffer(PAYLOAD_LIVE + 64)
        try:
            self._srt.imposta_attesa_ricezione(_ATTESA_RICEZIONE_MS)
            while not self._fine.is_set():
                quanti = self._srt.ricevi(buffer)
                if quanti is None:
                    continue
                self._tcp.sendall(buffer.raw[:quanti])
                self.max_da_srt = max(self.max_da_srt, quanti)
                self.byte_da_srt += quanti
        except ConnessioneSrtChiusa:
            self._finisci("l'altro ponte ha chiuso SRT")
        except OSError as errore:
            self._finisci(f"SRT o TCP: {errore}")

    def _chiudi(self) -> None:
        try:
            self._tcp.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        self._tcp.close()
        self._srt.chiudi()


def _opzioni(cfg: ConfigPonte, latenza_ms: int, ritorno_ms: int | None = None) -> OpzioniSrt:
    return OpzioniSrt(latenza_ms=latenza_ms, tsbpd=not cfg.senza_tsbpd, butta_ritardatari=False,
                      latenza_ricezione_ms=ritorno_ms)


def misura_rtt(cfg: ConfigPonte) -> list[float]:
    """RTT verso il ponte server, in ms, da collegamenti di prova (ognuno dura circa 2 RTT).

    Misurato il 04/11 in locale con la rete finta: 10 ms per verso → 44–46 ms di collegamento,
    50 ± 5 ms → 190–228 ms; senza rete 2,3 ms.

    Raises:
        ErroreSrt: se il ponte server non risponde.
    """
    rtt: list[float] = []
    for _ in range(cfg.sonde):
        presa = PresaSrt(_opzioni(cfg, cfg.latenza_minima_ms or 20))
        try:
            presa.imposta_id_flusso(ID_SONDA)
            inizio = time.perf_counter()
            presa.chiama(cfg.server, cfg.porta_srt)
            rtt.append((time.perf_counter() - inizio) * 1000 / 2)
        finally:
            presa.chiudi()
    return rtt


def _nodelay(tcp: socket.socket) -> None:
    tcp.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)    # MANO e GIUDIZIO subito, come l'app


def gestisci_zbook(cfg: ConfigPonte, tcp: socket.socket) -> None:
    """Un pc_paziente.py collegato: misura l'RTT, apre SRT, gira i byte, salva le statistiche."""
    try:
        sonde = misura_rtt(cfg)          # sempre: anche con --latenza-ms dice se netem tocca SRT (RTT ~112 ms)
        rtt_ms = statistics.median(sonde) if sonde else None
        latenza = cfg.latenza_ms if cfg.latenza_ms is not None else latenza_da_rtt(
            rtt_ms or 0.0, cfg.multiplo_rtt, cfg.latenza_minima_ms)
        ritorno = latenza if cfg.ritorno_come_andata else cfg.latenza_ritorno_ms
        presa = PresaSrt(_opzioni(cfg, latenza, ritorno))
        presa.imposta_id_flusso(cfg.nome_prova)
        try:
            presa.chiama(cfg.server, cfg.porta_srt)
        except BaseException:
            presa.chiudi()
            raise
    except (ErroreSrt, OSError) as errore:
        logger.error("SRT verso %s:%d non collegato (%s): chiudo la connessione di pc_paziente.py. Il ponte "
                     "server è acceso? La porta UDP %d passa dal firewall?", cfg.server, cfg.porta_srt, errore,
                     cfg.porta_srt)
        tcp.close()
        return
    concordate = {"andata_ms": presa.leggi_int(SRTO_PEERLATENCY), "ritorno_ms": presa.leggi_int(SRTO_LATENCY)}
    logger.info("SRT collegato a %s:%d: RTT misurato %s ms (sonde %s) -> latenza andata %d ms, ritorno %d ms",
                cfg.server, cfg.porta_srt, f"{rtt_ms:.1f}" if rtt_ms is not None else "-",
                [round(s, 1) for s in sonde], concordate["andata_ms"], concordate["ritorno_ms"])
    registro = RegistroPonte(cfg.cartella_misure, cfg.nome_prova, "zbook", {
        "ruolo": "ponte_zbook", "config": asdict(cfg), "libsrt": libreria().versione(),
        "timer_1ms": libreria().timer_1ms, "rtt_sonde_ms": [round(s, 2) for s in sonde],
        "rtt_ms": None if rtt_ms is None else round(rtt_ms, 2), "latenza_scelta_ms": latenza,
        "latenze_concordate": concordate, "inizio": datetime.now().isoformat(timespec="seconds")})
    tubo = Tubo(tcp, presa, registro, cfg.intervallo_s, cfg.pacchetto_byte)
    motivo = tubo.gira()
    registro.chiudi(motivo_fine=motivo, max_messaggio_da_srt=tubo.max_da_srt)
    logger.info("Prova finita (%s). Statistiche SRT in %s", motivo, registro.cartella)


def gestisci_server(cfg: ConfigPonte, presa: PresaSrt, chi: str) -> None:
    """Un ponte ZBOOK collegato: apre il TCP verso server_ia.py e gira i byte."""
    nome = presa.leggi_id_flusso()
    if nome == ID_SONDA:                         # collegamento di prova per misurare l'RTT
        presa.chiudi()
        return
    if _NOME_VALIDO.fullmatch(nome) is None:
        nome = "senza_nome"
    try:
        tcp = socket.create_connection(cfg.app, timeout=3.0)
    except OSError as errore:
        logger.error("server_ia.py non risponde su %s:%d (%s): chiudo SRT con %s. Il server IA è acceso?",
                     *cfg.app, errore, chi)
        presa.chiudi()
        return
    tcp.settimeout(None)
    _nodelay(tcp)
    concordate = {"andata_ms": presa.leggi_int(SRTO_LATENCY), "ritorno_ms": presa.leggi_int(SRTO_PEERLATENCY)}
    logger.info("Prova '%s' da %s: SRT collegato (latenza andata %d ms, ritorno %d ms), server_ia.py su %s:%d",
                nome, chi, concordate["andata_ms"], concordate["ritorno_ms"], *cfg.app)
    registro = RegistroPonte(cfg.cartella_misure, nome, "server", {
        "ruolo": "ponte_server", "config": asdict(cfg), "libsrt": libreria().versione(),
        "timer_1ms": libreria().timer_1ms, "da": chi, "latenze_concordate": concordate,
        "inizio": datetime.now().isoformat(timespec="seconds")})
    tubo = Tubo(tcp, presa, registro, cfg.intervallo_s, cfg.pacchetto_byte)
    motivo = tubo.gira()
    registro.chiudi(motivo_fine=motivo, max_messaggio_da_srt=tubo.max_da_srt)
    logger.info("Prova '%s' finita (%s). Statistiche SRT in %s", nome, motivo, registro.cartella)


class Ponte:
    """Il ponte acceso: accetta i collegamenti in un thread; fermare() lo chiude."""

    def __init__(self, cfg: ConfigPonte) -> None:
        self.cfg = cfg
        self._fermo = threading.Event()
        self._tcp: socket.socket | None = None
        self._srt: PresaSrt | None = None
        self.porta = 0
        self._thread: threading.Thread | None = None

    def avvia(self) -> None:
        """Apre la porta (TCP sullo ZBOOK, UDP SRT sul server) e comincia ad accettare."""
        libreria()
        if self.cfg.lato == "zbook":
            self._tcp = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._tcp.bind(("127.0.0.1", self.cfg.porta_locale))
            self._tcp.listen(4)
            self._tcp.settimeout(0.5)            # così Ctrl+C e fermare() funzionano
            self.porta = self._tcp.getsockname()[1]
            bersaglio = self._accetta_tcp
        else:
            self._srt = PresaSrt(_opzioni(self.cfg, self.cfg.latenza_minima_ms or 20))
            self._srt.ascolta(self.cfg.ascolta, self.cfg.porta_srt)
            self.porta = self.cfg.porta_srt
            bersaglio = self._accetta_srt
        self._thread = threading.Thread(target=bersaglio, name="ponte-accetta", daemon=True)
        self._thread.start()

    def _accetta_tcp(self) -> None:
        assert self._tcp is not None
        while not self._fermo.is_set():
            try:
                tcp, chi = self._tcp.accept()
            except TimeoutError:
                continue
            except OSError:
                return
            tcp.settimeout(None)
            _nodelay(tcp)
            logger.info("pc_paziente.py collegato da %s:%d: apro SRT verso %s:%d", *chi, self.cfg.server,
                        self.cfg.porta_srt)
            threading.Thread(target=gestisci_zbook, args=(self.cfg, tcp), name="ponte-zbook", daemon=True).start()

    def _accetta_srt(self) -> None:
        assert self._srt is not None
        while not self._fermo.is_set():
            try:
                presa, chi = self._srt.accetta()
            except ErroreSrt as errore:
                if self._fermo.is_set():
                    return
                logger.warning("Chiamata SRT non accettata: %s", errore)
                time.sleep(0.1)
                continue
            threading.Thread(target=gestisci_server, args=(self.cfg, presa, chi), name="ponte-server",
                             daemon=True).start()

    def ferma(self) -> None:
        """Chiude la porta in ascolto (le prove in corso finiscono da sole quando un capo chiude)."""
        self._fermo.set()
        if self._tcp is not None:
            self._tcp.close()
        if self._srt is not None:
            self._srt.chiudi()
        if self._thread is not None:
            self._thread.join(2.0)


def da_riga_di_comando(argv: Sequence[str] | None = None) -> ConfigPonte:
    """Legge i parametri."""
    parser = argparse.ArgumentParser(description="Ponte SRT: il WebSocket dell'app dentro SRT (UDP 1234)")
    parser.add_argument("lato", choices=("zbook", "server"))
    parser.add_argument("--server", default="10.66.2.2", help="zbook: IPv4 del server IA (default: %(default)s)")
    parser.add_argument("--ascolta", default="0.0.0.0",
                        help="server: IPv4 su cui ascoltare SRT; in lab l'alias 10.66.2.2 (default: %(default)s)")
    parser.add_argument("--porta-srt", type=int, default=PORTA_SRT, help="porta UDP di SRT (default: %(default)s)")
    parser.add_argument("--porta-locale", type=int, default=PORTA_LOCALE_ZBOOK,
                        help="zbook: porta TCP per pc_paziente.py su 127.0.0.1 (default: %(default)s)")
    parser.add_argument("--porta-app", type=int, default=APP_SERVER[1],
                        help="server: porta di server_ia.py su 127.0.0.1 (default: %(default)s)")
    parser.add_argument("--latenza-ms", type=int, default=None,
                        help="zbook: buffer SRT fisso in ms (senza: multiplo × RTT misurato a ogni prova)")
    parser.add_argument("--multiplo-rtt", type=float, default=2.5, help="zbook: buffer = multiplo × RTT (default: 2.5)")
    parser.add_argument("--latenza-minima-ms", type=int, default=20, help="buffer minimo (default: %(default)s)")
    parser.add_argument("--latenza-ritorno-ms", type=int, default=20,
                        help="zbook: buffer per MANO e GIUDIZIO verso lo ZBOOK (default: %(default)s)")
    parser.add_argument("--ritorno-come-andata", action="store_true", help="zbook: ritorno con lo stesso buffer")
    parser.add_argument("--senza-tsbpd", action="store_true", help="consegna appena possibile (uguale sui due ponti)")
    parser.add_argument("--sonde", type=int, default=3, help="zbook: collegamenti di prova per l'RTT")
    parser.add_argument("--nome-prova", default="srt", help="zbook: nome della prova (arriva anche al ponte server)")
    parser.add_argument("--cartella-misure", type=Path, default=CARTELLA / "misure")
    parser.add_argument("--pacchetto-byte", type=int, default=PAYLOAD_LIVE,
                        help=f"byte di dati per pacchetto SRT mandato da questo ponte (default: %(default)s; con "
                             f"Tailscale {PACCHETTO_TAILSCALE}, che porta pacchetti IP fino a 1280 byte). Conta quello "
                             f"dello ZBOOK (le immagini); quello del server vale per MANO e GIUDIZIO")
    args = parser.parse_args(argv)
    try:
        return ConfigPonte(lato=args.lato, server=args.server, ascolta=args.ascolta, porta_srt=args.porta_srt,
                           porta_locale=args.porta_locale, app=("127.0.0.1", args.porta_app),
                           latenza_ms=args.latenza_ms, multiplo_rtt=args.multiplo_rtt,
                           latenza_minima_ms=args.latenza_minima_ms, latenza_ritorno_ms=args.latenza_ritorno_ms,
                           ritorno_come_andata=args.ritorno_come_andata, senza_tsbpd=args.senza_tsbpd,
                           sonde=args.sonde, nome_prova=args.nome_prova, cartella_misure=args.cartella_misure,
                           pacchetto_byte=args.pacchetto_byte)
    except ValueError as errore:
        parser.error(str(errore))
        raise


def avviso_pacchetto(cfg: ConfigPonte) -> str | None:
    """Un avviso se il ponte ZBOOK parla con un indirizzo Tailscale con pacchetti che Tailscale spezzerebbe."""
    if cfg.lato != "zbook" or cfg.pacchetto_byte <= PACCHETTO_MASSIMO_TAILSCALE:
        return None
    try:
        tailscale = ipaddress.ip_address(cfg.server) in _RETE_TAILSCALE
    except ValueError:
        return None
    if not tailscale:
        return None
    return (f"{cfg.server} è un indirizzo Tailscale (pacchetti IP fino a 1280 byte) ma i pacchetti SRT sono da "
            f"{cfg.pacchetto_byte} byte: verrebbero spezzati in due. Rilancia con --pacchetto-byte {PACCHETTO_TAILSCALE}")


def main() -> None:
    """Punto di ingresso da riga di comando."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    sys.setswitchinterval(0.0005)        # i thread dei due versi riprendono subito il controllo
    cfg = da_riga_di_comando()
    ponte = Ponte(cfg)
    try:
        ponte.avvia()
    except (FileNotFoundError, OSError) as errore:
        logger.error("Ponte non partito: %s", errore)
        sys.exit(1)
    if cfg.lato == "zbook":
        logger.info("Ponte ZBOOK pronto su 127.0.0.1:%d -> SRT udp://%s:%d, pacchetti da %d byte. Ora: python "
                    "pc_paziente.py --server ws://127.0.0.1:%d/paziente --host-orologio %s ...", ponte.porta,
                    cfg.server, cfg.porta_srt, cfg.pacchetto_byte, ponte.porta, cfg.server)
        avviso = avviso_pacchetto(cfg)
        if avviso:
            logger.warning("%s", avviso)
    else:
        logger.info("Ponte server pronto: SRT udp://%s:%d -> server_ia.py su %s:%d, pacchetti da %d byte "
                    "(Ctrl+C per fermare)", cfg.ascolta, cfg.porta_srt, *cfg.app, cfg.pacchetto_byte)
    try:
        while True:
            time.sleep(0.5)
    except KeyboardInterrupt:
        logger.info("Ponte fermato (Ctrl+C)")
    finally:
        ponte.ferma()


if __name__ == "__main__":
    main()
