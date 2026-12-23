"""
LIBRERIA_SRT.PY - La libreria SRT (libsrt) usata da Python, senza pacchetti in più
==================================================================================
SRT (Secure Reliable Transport) manda i dati su UDP e recupera i pacchetti persi
chiedendoli di nuovo (ARQ): chi riceve si accorge del buco nella numerazione e
manda subito un NAK, chi spedisce rimanda solo quel pacchetto. Non c'è la
"finestra" di TCP che si dimezza a ogni perdita: il flusso va alla velocità
dell'applicazione anche con l'1 % di perdita.

In modo "live" (quello del video) ogni pacchetto viene consegnato all'app
esattamente "latenza" ms dopo la sua partenza (TSBPD, Timestamp Based Packet
Delivery): il buffer di ricezione dà il tempo alle ritrasmissioni di arrivare.
Se un pacchetto non arriva entro la latenza, SRT lo salta (TLPKTDROP): meglio
un buco che un ritardo che cresce. Con tsbpd=False si consegna appena possibile,
in ordine, senza mai saltare (come TCP, ma senza il crollo della finestra).

La libreria è un file .dll in C, caricato con ctypes. Su questo PC c'è già, dentro
OBS Studio (libsrt 1.4.2 + libmbedcrypto.dll, 2 MB in tutto). Dove la cerca, in ordine:
    1. la variabile d'ambiente PLP_SRT_DLL (il file libsrt.dll o la sua cartella);
    2. la cartella srt_dll\\ accanto a questo file;
    3. C:\\Program Files\\obs-studio\\bin\\64bit (OBS Studio).
Su Linux (dal 12/11, per un server Linux; non ancora provato su un Linux vero) cerca libsrt*.so* in PLP_SRT_DLL,
in srt_dll/ e nelle cartelle di sistema (pacchetto libsrt1.5-openssl o libsrt1.4-openssl su Debian/Ubuntu,
srt-libs su Fedora). Le versioni 1.4.x e 1.5.x hanno le stesse funzioni e opzioni usate qui; le statistiche
della 1.5 sono più lunghe, quindi si leggono in un buffer più grande.

Riferimento delle funzioni e dei numeri delle opzioni: srtcore/srt.h della 1.4.2.
"""

from __future__ import annotations

import ctypes
import logging
import os
import socket
import sys
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any

logger = logging.getLogger("srt")

VARIABILE_DLL = "PLP_SRT_DLL"
CARTELLA_DLL_VICINA = Path(__file__).resolve().parent / "srt_dll"
CARTELLA_OBS = Path(r"C:\Program Files\obs-studio\bin\64bit")
NOMI_DLL = ("libsrt.dll", "srt.dll")

PAYLOAD_LIVE = 1316          # byte utili in un pacchetto SRT live (7 x 188, come MPEG-TS)
LATENZA_PREDEFINITA_MS = 120  # valore predefinito di libsrt

# Numeri delle opzioni (enum SRT_SOCKOPT di srt.h 1.4.2)
SRTO_SNDSYN = 1
SRTO_RCVSYN = 2
SRTO_UDP_SNDBUF = 8
SRTO_UDP_RCVBUF = 9
SRTO_SNDTIMEO = 13
SRTO_RCVTIMEO = 14
SRTO_SNDDATA = 19
SRTO_TSBPDMODE = 22
SRTO_LATENCY = 23
SRTO_TLPKTDROP = 31
SRTO_NAKREPORT = 33
SRTO_VERSION = 34
SRTO_PEERVERSION = 35
SRTO_CONNTIMEO = 36
SRTO_RCVLATENCY = 43
SRTO_PEERLATENCY = 44
SRTO_STREAMID = 46
SRTO_PAYLOADSIZE = 49
SRTO_TRANSTYPE = 50
SRTO_PEERIDLETIMEO = 55
SRTO_PACKETFILTER = 60

# Codici di errore (SRT_ERRNO = maggiore x 1000 + minore)
SRT_ECONNREJ = 1002
SRT_ECONNLOST = 2001
SRT_ENOCONN = 2002
SRT_EASYNCSND = 6001
SRT_EASYNCRCV = 6002
SRT_ETIMEOUT = 6003
_ERRORI_ATTESA = frozenset({SRT_EASYNCRCV, SRT_ETIMEOUT})
_ERRORI_INVIO_IN_RITARDO = frozenset({SRT_EASYNCSND, SRT_ETIMEOUT})
# Al massimo quanto può aspettare un invio quando il buffer è pieno (senza TSBPD chi spedisce non
# butta mai niente: con la rete ferma il buffer si riempie e l'invio bloccherebbe il programma)
ATTESA_INVIO_MS = 100
_ERRORI_CHIUSA = frozenset({SRT_ECONNLOST, SRT_ENOCONN})

SRTS_CONNECTED = 5
_SRT_ERROR = -1
_AF_INET = 2
_UDP_BUFFER_BYTE = 4 * 1024 * 1024   # buffer UDP del sistema: una raffica di 24 pacchetti non va mai persa qui


class ErroreSrt(OSError):
    """Una chiamata a libsrt è fallita (codice SRT in .codice)."""

    def __init__(self, messaggio: str, codice: int = 0) -> None:
        super().__init__(messaggio)
        self.codice = codice


class ConnessioneSrtChiusa(ErroreSrt):
    """L'altro capo ha chiuso, o la connessione è caduta (niente pacchetti per PEERIDLETIMEO)."""


class InvioSrtInRitardo(ErroreSrt):
    """Il buffer di invio è pieno da più di ATTESA_INVIO_MS: il messaggio non è partito (o solo in parte)."""


class _SockaddrIn(ctypes.Structure):
    _fields_ = [("sin_family", ctypes.c_ushort), ("sin_port", ctypes.c_ushort),
                ("sin_addr", ctypes.c_ubyte * 4), ("sin_zero", ctypes.c_ubyte * 8)]


class StatisticheSrt(ctypes.Structure):
    """SRT_TRACEBSTATS (CBytePerfMon di srt.h 1.4.2), campo per campo e nello stesso ordine."""

    _fields_ = [
        ("msTimeStamp", ctypes.c_int64), ("pktSentTotal", ctypes.c_int64), ("pktRecvTotal", ctypes.c_int64),
        ("pktSndLossTotal", ctypes.c_int), ("pktRcvLossTotal", ctypes.c_int), ("pktRetransTotal", ctypes.c_int),
        ("pktSentACKTotal", ctypes.c_int), ("pktRecvACKTotal", ctypes.c_int), ("pktSentNAKTotal", ctypes.c_int),
        ("pktRecvNAKTotal", ctypes.c_int), ("usSndDurationTotal", ctypes.c_int64),
        ("pktSndDropTotal", ctypes.c_int), ("pktRcvDropTotal", ctypes.c_int), ("pktRcvUndecryptTotal", ctypes.c_int),
        ("byteSentTotal", ctypes.c_uint64), ("byteRecvTotal", ctypes.c_uint64), ("byteRcvLossTotal", ctypes.c_uint64),
        ("byteRetransTotal", ctypes.c_uint64), ("byteSndDropTotal", ctypes.c_uint64),
        ("byteRcvDropTotal", ctypes.c_uint64), ("byteRcvUndecryptTotal", ctypes.c_uint64),
        ("pktSent", ctypes.c_int64), ("pktRecv", ctypes.c_int64), ("pktSndLoss", ctypes.c_int),
        ("pktRcvLoss", ctypes.c_int), ("pktRetrans", ctypes.c_int), ("pktRcvRetrans", ctypes.c_int),
        ("pktSentACK", ctypes.c_int), ("pktRecvACK", ctypes.c_int), ("pktSentNAK", ctypes.c_int),
        ("pktRecvNAK", ctypes.c_int), ("mbpsSendRate", ctypes.c_double), ("mbpsRecvRate", ctypes.c_double),
        ("usSndDuration", ctypes.c_int64), ("pktReorderDistance", ctypes.c_int),
        ("pktRcvAvgBelatedTime", ctypes.c_double), ("pktRcvBelated", ctypes.c_int64),
        ("pktSndDrop", ctypes.c_int), ("pktRcvDrop", ctypes.c_int), ("pktRcvUndecrypt", ctypes.c_int),
        ("byteSent", ctypes.c_uint64), ("byteRecv", ctypes.c_uint64), ("byteRcvLoss", ctypes.c_uint64),
        ("byteRetrans", ctypes.c_uint64), ("byteSndDrop", ctypes.c_uint64), ("byteRcvDrop", ctypes.c_uint64),
        ("byteRcvUndecrypt", ctypes.c_uint64),
        ("usPktSndPeriod", ctypes.c_double), ("pktFlowWindow", ctypes.c_int), ("pktCongestionWindow", ctypes.c_int),
        ("pktFlightSize", ctypes.c_int), ("msRTT", ctypes.c_double), ("mbpsBandwidth", ctypes.c_double),
        ("byteAvailSndBuf", ctypes.c_int), ("byteAvailRcvBuf", ctypes.c_int), ("mbpsMaxBW", ctypes.c_double),
        ("byteMSS", ctypes.c_int), ("pktSndBuf", ctypes.c_int), ("byteSndBuf", ctypes.c_int),
        ("msSndBuf", ctypes.c_int), ("msSndTsbPdDelay", ctypes.c_int), ("pktRcvBuf", ctypes.c_int),
        ("byteRcvBuf", ctypes.c_int), ("msRcvBuf", ctypes.c_int), ("msRcvTsbPdDelay", ctypes.c_int),
        ("pktSndFilterExtraTotal", ctypes.c_int), ("pktRcvFilterExtraTotal", ctypes.c_int),
        ("pktRcvFilterSupplyTotal", ctypes.c_int), ("pktRcvFilterLossTotal", ctypes.c_int),
        ("pktSndFilterExtra", ctypes.c_int), ("pktRcvFilterExtra", ctypes.c_int),
        ("pktRcvFilterSupply", ctypes.c_int), ("pktRcvFilterLoss", ctypes.c_int),
        ("pktReorderTolerance", ctypes.c_int),
        ("pktSentUniqueTotal", ctypes.c_int64), ("pktRecvUniqueTotal", ctypes.c_int64),
        ("byteSentUniqueTotal", ctypes.c_uint64), ("byteRecvUniqueTotal", ctypes.c_uint64),
        ("pktSentUnique", ctypes.c_int64), ("pktRecvUnique", ctypes.c_int64),
        ("byteSentUnique", ctypes.c_uint64), ("byteRecvUnique", ctypes.c_uint64),
        ("_margine", ctypes.c_ubyte * 512),     # se la dll è più nuova e scrive qualche campo in più
    ]


# I contatori che finiscono nel riepilogo della prova (nome nostro -> campo di SRT_TRACEBSTATS)
CAMPI_RIEPILOGO = {
    "pacchetti_inviati": "pktSentTotal",
    "pacchetti_ricevuti": "pktRecvTotal",
    "persi_visti_da_chi_invia": "pktSndLossTotal",
    "persi_visti_da_chi_riceve": "pktRcvLossTotal",
    "ritrasmessi": "pktRetransTotal",
    "nak_inviati": "pktSentNAKTotal",
    "nak_ricevuti": "pktRecvNAKTotal",
    "buttati_in_invio_troppo_tardi": "pktSndDropTotal",
    "buttati_in_ricezione_troppo_tardi": "pktRcvDropTotal",
    "rtt_ms": "msRTT",
    "latenza_ricezione_ms": "msRcvTsbPdDelay",
    "latenza_invio_ms": "msSndTsbPdDelay",
    "fec_recuperati": "pktRcvFilterSupplyTotal",
    "fec_non_recuperabili": "pktRcvFilterLossTotal",
    "fec_pacchetti_extra": "pktSndFilterExtraTotal",
    "buffer_ricezione_ms": "msRcvBuf",
    "buffer_invio_ms": "msSndBuf",
}


@dataclass(frozen=True)
class OpzioniSrt:
    """Come si comporta il collegamento SRT (deve essere uguale sui due lati).

    Attributes:
        latenza_ms: buffer di ricezione: ogni pacchetto è consegnato latenza_ms dopo la
            partenza (più il ritardo di andata). Le guide SRT consigliano almeno 3-4 x RTT.
        tsbpd: True = consegna a tempo fisso (live, il modo standard di SRT); False = consegna
            appena possibile, in ordine.
        fec: filtro FEC di SRT, es. "fec,cols:12,rows:1,arq:onreq" (None = niente FEC).
        attesa_connessione_ms: quanto aspettare la risposta alla chiamata (SRTO_CONNTIMEO).
        silenzio_max_ms: senza pacchetti per così tanto la connessione si considera caduta.
        butta_ritardatari: True = salta i pacchetti che arrivano dopo la latenza (TLPKTDROP);
            None = come tsbpd. Per portare un flusso TCP (il ponte) va False: un buco romperebbe
            il flusso, quindi si aspetta il pacchetto rimandato.
        latenza_ricezione_ms: buffer per i pacchetti che arrivano a QUESTO lato, se diverso da
            latenza_ms (None = uguale). Vale la più alta tra questa e la latenza dell'altro capo.
    """

    latenza_ms: int = LATENZA_PREDEFINITA_MS
    tsbpd: bool = True
    fec: str | None = None
    attesa_connessione_ms: int = 3000
    silenzio_max_ms: int = 5000
    butta_ritardatari: bool | None = None
    latenza_ricezione_ms: int | None = None

    def __post_init__(self) -> None:
        """Controlla i valori prima di aprire il collegamento."""
        for latenza in (self.latenza_ms, self.latenza_ricezione_ms):
            if latenza is not None and not 0 <= latenza <= 8000:
                raise ValueError(f"latenza SRT fuori da 0-8000 ms: {latenza}")
        if self.fec is not None and not self.fec.startswith("fec"):
            raise ValueError(f"fec deve iniziare con 'fec', es. fec,cols:12,rows:1: '{self.fec}'")
        if self.attesa_connessione_ms < 100 or self.silenzio_max_ms < 1000:
            raise ValueError("attesa_connessione_ms >= 100 e silenzio_max_ms >= 1000")

    @property
    def tlpktdrop(self) -> bool:
        """Se SRT salta i pacchetti troppo in ritardo (ha senso solo con TSBPD)."""
        return self.tsbpd if self.butta_ritardatari is None else self.butta_ritardatari and self.tsbpd

    def descrizione(self) -> dict[str, Any]:
        """Per run_info.json."""
        return {"latenza_ms": self.latenza_ms, "tsbpd": self.tsbpd, "fec": self.fec,
                "attesa_connessione_ms": self.attesa_connessione_ms, "silenzio_max_ms": self.silenzio_max_ms,
                "butta_ritardatari": self.tlpktdrop, "latenza_ricezione_ms": self.latenza_ricezione_ms}


CARTELLE_LINUX = (Path("/usr/lib/x86_64-linux-gnu"), Path("/usr/lib64"), Path("/usr/local/lib"), Path("/usr/lib"),
                  Path("/usr/lib/aarch64-linux-gnu"))


def _trova_so() -> Path:
    """Linux: il file libsrt*.so* (PLP_SRT_DLL, poi srt_dll/, poi le cartelle di sistema), il più nuovo per primo.

    Raises:
        FileNotFoundError: se non c'è da nessuna parte.
    """
    cartelle: list[Path] = []
    da_variabile = os.environ.get(VARIABILE_DLL)
    if da_variabile:
        percorso = Path(da_variabile)
        if percorso.is_file():
            return percorso
        cartelle.append(percorso)
    cartelle.append(CARTELLA_DLL_VICINA)
    cartelle.extend(CARTELLE_LINUX)
    for cartella in cartelle:
        trovati = sorted((p for p in cartella.glob("libsrt*.so*") if p.is_file()), key=lambda p: p.name, reverse=True)
        if trovati:
            return trovati[0]
    raise FileNotFoundError(
        "libsrt non trovata. Su Debian/Ubuntu: sudo apt install libsrt1.5-openssl (Ubuntu 22.04: libsrt1.4-openssl); "
        f"su Fedora: sudo dnf install srt-libs. Oppure indica il file con la variabile {VARIABILE_DLL}. "
        f"Cercata in: {', '.join(str(c) for c in cartelle)}")


def trova_dll() -> Path:
    """Il percorso di libsrt.dll (su Linux libsrt*.so), nei posti scritti in cima al file.

    Raises:
        FileNotFoundError: se la libreria non c'è da nessuna parte.
    """
    if sys.platform.startswith("linux"):
        return _trova_so()
    candidati: list[Path] = []
    da_variabile = os.environ.get(VARIABILE_DLL)
    if da_variabile:
        percorso = Path(da_variabile)
        candidati.extend([percorso] if percorso.suffix.lower() == ".dll" else [percorso / n for n in NOMI_DLL])
    for cartella in (CARTELLA_DLL_VICINA, CARTELLA_OBS):
        candidati.extend(cartella / nome for nome in NOMI_DLL)
    for candidato in candidati:
        if candidato.is_file():
            return candidato
    raise FileNotFoundError(
        "libsrt.dll non trovata. Mettila (con libmbedcrypto.dll) nella cartella srt_dll\\ accanto ai programmi, "
        f"oppure indica dove sta con la variabile {VARIABILE_DLL}. Su questo server c'è in {CARTELLA_OBS} (OBS Studio). "
        f"Cercata in: {', '.join(str(c) for c in candidati)}")


class _Libreria:
    """La dll caricata una volta sola, con i tipi delle funzioni usate."""

    def __init__(self, percorso: Path) -> None:
        if sys.platform == "win32":
            self._cartella = os.add_dll_directory(str(percorso.parent))   # per libmbedcrypto.dll
        self.percorso = percorso
        dll = ctypes.CDLL(str(percorso))
        self.dll = dll
        firme: dict[str, tuple[Any, list[Any]]] = {
            "srt_startup": (ctypes.c_int, []),
            "srt_cleanup": (ctypes.c_int, []),
            "srt_getversion": (ctypes.c_uint32, []),
            "srt_create_socket": (ctypes.c_int, []),
            "srt_bind": (ctypes.c_int, [ctypes.c_int, ctypes.c_void_p, ctypes.c_int]),
            "srt_listen": (ctypes.c_int, [ctypes.c_int, ctypes.c_int]),
            "srt_accept": (ctypes.c_int, [ctypes.c_int, ctypes.c_void_p, ctypes.POINTER(ctypes.c_int)]),
            "srt_connect": (ctypes.c_int, [ctypes.c_int, ctypes.c_void_p, ctypes.c_int]),
            "srt_close": (ctypes.c_int, [ctypes.c_int]),
            "srt_sendmsg": (ctypes.c_int, [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_int, ctypes.c_int]),
            "srt_recvmsg": (ctypes.c_int, [ctypes.c_int, ctypes.c_void_p, ctypes.c_int]),
            "srt_setsockflag": (ctypes.c_int, [ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int]),
            "srt_getsockflag": (ctypes.c_int, [ctypes.c_int, ctypes.c_int, ctypes.c_void_p,
                                               ctypes.POINTER(ctypes.c_int)]),
            "srt_getsockstate": (ctypes.c_int, [ctypes.c_int]),
            "srt_bstats": (ctypes.c_int, [ctypes.c_int, ctypes.c_void_p, ctypes.c_int]),
            "srt_getlasterror": (ctypes.c_int, [ctypes.c_void_p]),
            "srt_getlasterror_str": (ctypes.c_char_p, []),
            "srt_clearlasterror": (None, []),
            "srt_setloglevel": (None, [ctypes.c_int]),
        }
        for nome, (risultato, argomenti) in firme.items():
            funzione = getattr(dll, nome)
            funzione.restype = risultato
            funzione.argtypes = argomenti
        if dll.srt_startup() < 0:
            raise ErroreSrt("srt_startup fallita")
        dll.srt_setloglevel(3)          # solo gli errori (LOG_ERR) nel terminale
        self.timer_1ms = _timer_di_windows_a_1ms()

    def versione(self) -> str:
        """La versione della libreria, es. '1.4.2'."""
        numero = self.dll.srt_getversion()
        return f"{(numero >> 16) & 0xFF}.{(numero >> 8) & 0xFF}.{numero & 0xFF}"

    def errore(self, cosa: str) -> ErroreSrt:
        """L'ultimo errore di questo thread, come eccezione (ConnessioneSrtChiusa se è caduta)."""
        codice = self.dll.srt_getlasterror(None)
        testo = (self.dll.srt_getlasterror_str() or b"?").decode("utf-8", "replace")
        self.dll.srt_clearlasterror()
        classe = ConnessioneSrtChiusa if codice in _ERRORI_CHIUSA else ErroreSrt
        return classe(f"{cosa}: {testo} (codice SRT {codice})", codice)


def _timer_di_windows_a_1ms() -> bool:
    """Chiede a Windows timer da 1 ms per questo processo (timeBeginPeriod), solo su Windows.

    I thread interni di libsrt (ACK ogni 10 ms, consegna a tempo) aspettano con i timer normali
    di Windows, che scattano ogni 15,6 ms. Misurato il 04/11 in locale, latenza 120 ms: senza
    questa chiamata un'immagine arrivava dopo 130 ms (fino a 134), con questa dopo 121 (max 123).
    Da Windows 10 2004 vale solo per il processo che la chiede e finisce con lui.
    """
    if sys.platform != "win32":
        return False
    try:
        return ctypes.WinDLL("winmm").timeBeginPeriod(1) == 0
    except OSError:
        logger.warning("timeBeginPeriod(1) non disponibile: i tempi di SRT possono scattare di 15 ms")
        return False


_libreria: _Libreria | None = None
_blocco_libreria = threading.Lock()


def libreria() -> _Libreria:
    """La libreria SRT, caricata alla prima chiamata.

    Raises:
        FileNotFoundError: se libsrt.dll non si trova.
        OSError: se la dll c'è ma non si carica (manca libmbedcrypto.dll, dll a 32 bit...).
    """
    global _libreria
    with _blocco_libreria:
        if _libreria is None:
            percorso = trova_dll()
            _libreria = _Libreria(percorso)
            logger.info("libsrt %s caricata da %s (timer di Windows a 1 ms: %s)", _libreria.versione(), percorso,
                        "sì" if _libreria.timer_1ms else "no")
        return _libreria


def _indirizzo(host: str, porta: int) -> _SockaddrIn:
    """sockaddr_in per un IPv4 (anche un nome, es. localhost)."""
    ip = socket.gethostbyname(host)
    indirizzo = _SockaddrIn()
    indirizzo.sin_family = _AF_INET
    indirizzo.sin_port = socket.htons(porta)
    indirizzo.sin_addr[:] = list(socket.inet_aton(ip))
    return indirizzo


class PresaSrt:
    """Un socket SRT in modo live (si chiude con chiudi(), anche da un altro thread)."""

    def __init__(self, opzioni: OpzioniSrt, numero: int | None = None) -> None:
        """Crea il socket e imposta le opzioni (prima di bind/connect).

        Args:
            opzioni: latenza, TSBPD, FEC, tempi di attesa.
            numero: socket già esistente (quello restituito da accept); None = uno nuovo.
        """
        self._lib = libreria()
        self.opzioni = opzioni
        self._chiusa = False
        if numero is not None:
            self.numero = numero
            return
        self.numero = self._lib.dll.srt_create_socket()
        if self.numero == _SRT_ERROR:
            raise self._lib.errore("srt_create_socket")
        try:
            self._imposta_int(SRTO_TRANSTYPE, 0)                     # SRTT_LIVE
            self._imposta_int(SRTO_LATENCY, opzioni.latenza_ms)       # vale nei due versi (RCV e PEER)
            if opzioni.latenza_ricezione_ms is not None:              # solo per ciò che arriva qui
                self._imposta_int(SRTO_RCVLATENCY, opzioni.latenza_ricezione_ms)
            self._imposta_int(SRTO_TSBPDMODE, int(opzioni.tsbpd))
            self._imposta_int(SRTO_TLPKTDROP, int(opzioni.tlpktdrop))  # saltare i ritardatari: solo con TSBPD
            self._imposta_int(SRTO_CONNTIMEO, opzioni.attesa_connessione_ms)
            self._imposta_int(SRTO_PEERIDLETIMEO, opzioni.silenzio_max_ms)
            self._imposta_int(SRTO_UDP_RCVBUF, _UDP_BUFFER_BYTE)
            self._imposta_int(SRTO_UDP_SNDBUF, _UDP_BUFFER_BYTE)
            self._imposta_int(SRTO_SNDTIMEO, ATTESA_INVIO_MS)
            if opzioni.fec:
                testo = opzioni.fec.encode("ascii")
                if self._lib.dll.srt_setsockflag(self.numero, SRTO_PACKETFILTER, testo, len(testo)) == _SRT_ERROR:
                    raise self._lib.errore(f"FEC '{opzioni.fec}' rifiutato")
        except BaseException:
            self.chiudi()
            raise

    def _imposta_int(self, opzione: int, valore: int) -> None:
        dato = ctypes.c_int32(valore)
        if self._lib.dll.srt_setsockflag(self.numero, opzione, ctypes.byref(dato), ctypes.sizeof(dato)) == _SRT_ERROR:
            raise self._lib.errore(f"opzione SRT {opzione} = {valore}")

    def imposta_id_flusso(self, testo: str) -> None:
        """SRTO_STREAMID: un nome che chi chiama manda a chi ascolta (es. il nome della prova).

        Va impostato prima di chiama(); al massimo 512 caratteri ASCII.
        """
        dati = testo.encode("ascii")[:512]
        if self._lib.dll.srt_setsockflag(self.numero, SRTO_STREAMID, dati, len(dati)) == _SRT_ERROR:
            raise self._lib.errore("SRTO_STREAMID")

    def leggi_id_flusso(self) -> str:
        """Il nome mandato da chi ha chiamato ("" se non l'ha messo)."""
        buffer = ctypes.create_string_buffer(600)
        lunghezza = ctypes.c_int(len(buffer))
        if self._lib.dll.srt_getsockflag(self.numero, SRTO_STREAMID, buffer, ctypes.byref(lunghezza)) == _SRT_ERROR:
            return ""
        return buffer.raw[:max(0, min(lunghezza.value, len(buffer)))].split(b"\0", 1)[0].decode("ascii", "replace")

    def da_confermare(self) -> int:
        """Pacchetti spediti e non ancora confermati dall'altro capo (SRTO_SNDDATA)."""
        try:
            return self.leggi_int(SRTO_SNDDATA)
        except ErroreSrt:
            return 0

    def leggi_int(self, opzione: int) -> int:
        """Il valore attuale di un'opzione intera (o booleana) del socket."""
        dato = ctypes.c_int64(0)                 # 8 byte: va bene anche per le opzioni da 1 o 4 byte
        lunghezza = ctypes.c_int(ctypes.sizeof(dato))
        if self._lib.dll.srt_getsockflag(self.numero, opzione, ctypes.byref(dato), ctypes.byref(lunghezza)) \
                == _SRT_ERROR:
            raise self._lib.errore(f"lettura opzione SRT {opzione}")
        maschera = (1 << (8 * lunghezza.value)) - 1 if 0 < lunghezza.value < 8 else -1
        valore = dato.value & maschera if maschera != -1 else dato.value
        if lunghezza.value == 4 and valore >= 1 << 31:
            valore -= 1 << 32
        return valore

    def imposta_attesa_ricezione(self, millisecondi: int) -> None:
        """Dopo quanto ricevi() torna None se non arriva niente (-1 = aspetta per sempre)."""
        self._imposta_int(SRTO_RCVTIMEO, millisecondi)

    def ascolta(self, host: str, porta: int) -> None:
        """Mette il socket in ascolto (lato server)."""
        indirizzo = _indirizzo(host, porta)
        if self._lib.dll.srt_bind(self.numero, ctypes.byref(indirizzo), ctypes.sizeof(indirizzo)) == _SRT_ERROR:
            raise self._lib.errore(f"porta UDP {porta} non disponibile per SRT")
        if self._lib.dll.srt_listen(self.numero, 1) == _SRT_ERROR:
            raise self._lib.errore("srt_listen")

    def accetta(self) -> tuple[PresaSrt, str]:
        """Aspetta una chiamata (bloccante) e restituisce il nuovo socket e l'indirizzo di chi chiama."""
        indirizzo = (ctypes.c_ubyte * 128)()
        lunghezza = ctypes.c_int(ctypes.sizeof(indirizzo))
        numero = self._lib.dll.srt_accept(self.numero, ctypes.byref(indirizzo), ctypes.byref(lunghezza))
        if numero == _SRT_ERROR:
            raise self._lib.errore("srt_accept")
        dati = bytes(indirizzo)
        testo = f"{socket.inet_ntoa(dati[4:8])}:{int.from_bytes(dati[2:4], 'big')}"
        return PresaSrt(self.opzioni, numero), testo

    def chiama(self, host: str, porta: int) -> None:
        """Si collega a un server SRT in ascolto (bloccante, al massimo attesa_connessione_ms)."""
        indirizzo = _indirizzo(host, porta)
        if self._lib.dll.srt_connect(self.numero, ctypes.byref(indirizzo), ctypes.sizeof(indirizzo)) == _SRT_ERROR:
            raise self._lib.errore(f"collegamento SRT a {host}:{porta}")

    def invia(self, dati: bytes) -> None:
        """Manda un messaggio di al massimo PAYLOAD_LIVE byte (un pacchetto).

        Raises:
            InvioSrtInRitardo: buffer di invio pieno per più di ATTESA_INVIO_MS.
            ConnessioneSrtChiusa: collegamento caduto.
        """
        if self._lib.dll.srt_sendmsg(self.numero, dati, len(dati), -1, 0) != _SRT_ERROR:
            return
        errore = self._lib.errore("invio SRT")
        if errore.codice in _ERRORI_INVIO_IN_RITARDO:
            raise InvioSrtInRitardo(str(errore), errore.codice)
        raise errore

    def ricevi(self, buffer: ctypes.Array[ctypes.c_char]) -> int | None:
        """Riceve un messaggio nel buffer.

        Returns:
            Quanti byte sono arrivati, o None se è scaduta l'attesa (imposta_attesa_ricezione).

        Raises:
            ConnessioneSrtChiusa: se l'altro capo ha chiuso o la connessione è caduta.
        """
        quanti = self._lib.dll.srt_recvmsg(self.numero, buffer, len(buffer))
        if quanti != _SRT_ERROR:
            return quanti
        errore = self._lib.errore("ricezione SRT")
        if errore.codice in _ERRORI_ATTESA:
            return None
        if self._chiusa:
            raise ConnessioneSrtChiusa("socket chiuso da questo programma", errore.codice)
        raise errore

    def collegata(self) -> bool:
        """Vero finché la connessione è attiva."""
        return not self._chiusa and self._lib.dll.srt_getsockstate(self.numero) == SRTS_CONNECTED

    def statistiche(self) -> dict[str, float]:
        """I contatori principali di SRT dall'inizio del collegamento (vedi CAMPI_RIEPILOGO)."""
        # buffer più grande della struttura 1.4.2: le versioni più nuove (1.5) aggiungono campi in fondo e
        # srt_bstats li scrive tutti; i campi letti qui restano gli stessi, nello stesso posto
        spazio = ctypes.create_string_buffer(ctypes.sizeof(StatisticheSrt) + 1024)
        dati = StatisticheSrt.from_buffer(spazio)
        if self._chiusa or self._lib.dll.srt_bstats(self.numero, ctypes.byref(spazio), 0) == _SRT_ERROR:
            return {}
        return {nome: round(float(getattr(dati, campo)), 3) for nome, campo in CAMPI_RIEPILOGO.items()}

    def chiudi(self) -> None:
        """Chiude il socket (si può chiamare più volte; sblocca un ricevi() in corso)."""
        if self._chiusa:
            return
        self._chiusa = True
        self._lib.dll.srt_close(self.numero)
