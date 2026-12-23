"""
WEBSOCKET_PL.PY - Dai byte di un flusso TCP ai messaggi "PL" della catena
=========================================================================
PC paziente e server parlano in WebSocket. Ogni messaggio della catena (FRAME,
MANO, GIUDIZIO, PING, PONG) viaggia dentro una "busta" WebSocket:

    intestazione WebSocket (2-14 byte) | messaggio PL (vedi ..\\SERVER IA\\protocollo.py)

- La connessione inizia con una richiesta HTTP ("GET /paziente ...") e la
  risposta "HTTP/1.1 101 ...": si saltano.
- I messaggi dal PC al server sono "mascherati" (regola del WebSocket, RFC 6455):
  ogni byte è mescolato (XOR) con una chiave di 4 byte scritta nell'intestazione.
  Per leggere tipo, frame_id e t1 si toglie la maschera ai primi byte.
- I messaggi di controllo del WebSocket (chiusura, ping, pong) si saltano.
- Server e PC tengono spenta la compressione (compression=None): un messaggio
  compresso viene solo contato.

Se nella cattura manca proprio il pezzo dove inizia un messaggio, si cerca il
prossimo inizio sicuro: un'intestazione WebSocket seguita da "PL", versione 1
e un tipo valido.

Questo modulo non importa protocollo.py (che richiede numpy): legge da solo
l'intestazione PL e gli orari che seguono. Un controllo automatico verifica che
i due restino d'accordo.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass
from typing import List, Optional, Tuple

from flussi_tcp import FlussoTcp

TIPO_FRAME = 1
TIPO_MANO = 2
TIPO_GIUDIZIO = 3
TIPO_PING = 4
TIPO_PONG = 5
NOMI_TIPI = {TIPO_FRAME: "frame", TIPO_MANO: "mano", TIPO_GIUDIZIO: "giudizio", TIPO_PING: "ping",
             TIPO_PONG: "pong"}

# Orari scritti subito dopo l'intestazione PL: FRAME t1; MANO t1, t4, t5;
# GIUDIZIO t1, t4, t6; PING t_a; PONG t_a, t_b, t_c
_ORARI_PER_TIPO = {TIPO_FRAME: 1, TIPO_MANO: 3, TIPO_GIUDIZIO: 3, TIPO_PING: 1, TIPO_PONG: 3}
_INTESTAZIONE_PL = struct.Struct("<2sBBQ")       # magia, versione, tipo, frame_id
_MAGIA_VERSIONE = b"PL\x01"
_PRIMI_BYTE = 40                                 # intestazione PL (12) + fino a tre orari (24)
_MAX_INTESTAZIONE_HTTP = 16384
_MAX_MESSAGGIO = 64 * 1024 * 1024
_BLOCCO_RICERCA = 1 << 20
_INIZIO_BINARIO = 0x82                           # FIN + messaggio binario: così inizia ogni messaggio PL
_CONTINUAZIONE, _TESTO, _BINARIO = 0x0, 0x1, 0x2
_CONTROLLO = (0x8, 0x9, 0xA)                     # chiusura, ping, pong del WebSocket
_RSV1 = 0x40                                     # bit della compressione


@dataclass(frozen=True)
class MessaggioVisto:
    """Un messaggio PL visto passare da una scheda.

    Attributes:
        tipo: tipo del messaggio (TIPO_FRAME, TIPO_MANO, ...).
        frame_id: numero del frame (per PING e PONG: numero di sequenza).
        orari: orari scritti dentro il messaggio (FRAME: t1; MANO: t1, t4, t5; ...).
        al_server: vero se va dal PC paziente al server.
        connessione: "ip:porta > ip:porta #n" del flusso in cui è passato.
        inizio, fine: posizione nel flusso del primo byte e subito dopo l'ultimo
            (intestazione WebSocket compresa).
        t_primo_ns: quando è passato il primo byte (None se non si sa).
        t_ultimo_ns: quando sono passati tutti i byte (None = messaggio incompleto).
        ripetizioni: pacchetti ripetuti (ritrasmissioni TCP) che toccano il messaggio.
    """

    tipo: int
    frame_id: int
    orari: Tuple[int, ...]
    al_server: bool
    connessione: str
    inizio: int
    fine: int
    t_primo_ns: Optional[int]
    t_ultimo_ns: Optional[int]
    ripetizioni: int

    @property
    def chiave(self) -> Tuple[int, int, int]:
        """(tipo, frame_id, primo orario): riconosce lo stesso messaggio sulle due schede."""
        return self.tipo, self.frame_id, self.orari[0]

    @property
    def byte(self) -> int:
        """Byte del messaggio sul cavo, intestazione WebSocket compresa."""
        return self.fine - self.inizio


@dataclass
class ContatoriLettura:
    """Cosa è successo leggendo i flussi di una scheda (finisce in run_info.json)."""

    flussi: int = 0
    strette_di_mano: int = 0          # richieste/risposte HTTP iniziali saltate
    risincronizzazioni: int = 0       # volte in cui si è cercato un nuovo inizio sicuro
    byte_saltati: int = 0             # byte attraversati per ritrovare un inizio
    controllo: int = 0                # chiusura, ping, pong del WebSocket
    non_pl: int = 0                   # messaggi che non sono della catena
    compressi: int = 0
    illeggibili: int = 0              # inizio del messaggio mancante nella cattura
    incompleti: int = 0               # messaggi a cui manca almeno un byte


def leggi_messaggi(flusso: FlussoTcp, al_server: bool, contatori: ContatoriLettura) -> List[MessaggioVisto]:
    """I messaggi PL di un verso di una connessione, in ordine.

    Args:
        flusso: il verso ricostruito da flussi_tcp.
        al_server: vero se il verso va dal PC paziente al server (messaggi mascherati).
        contatori: dove contare stranezze e risincronizzazioni.
    """
    contatori.flussi += 1
    return _LettoreWebSocket(flusso, al_server, contatori).leggi()


class _LettoreWebSocket:
    """Legge una intestazione WebSocket dopo l'altra lungo un flusso."""

    def __init__(self, flusso: FlussoTcp, al_server: bool, contatori: ContatoriLettura) -> None:
        self._flusso = flusso
        self._al_server = al_server
        self._contatori = contatori
        self._connessione = f"{flusso.verso} #{flusso.numero}"
        self._messaggi: List[MessaggioVisto] = []
        self._inizio_messaggio: Optional[int] = None
        self._primi = bytearray()
        self._primi_mancanti = False
        self._compresso = False

    def leggi(self) -> List[MessaggioVisto]:
        posizione = self._salta_http()
        while posizione is not None and posizione < self._flusso.lunghezza:
            posizione = self._un_frame(posizione)
        if self._inizio_messaggio is not None:       # cattura finita a metà messaggio
            self._contatori.incompleti += 1
        return self._messaggi

    def _salta_http(self) -> Optional[int]:
        """Posizione del primo messaggio WebSocket, dopo la stretta di mano HTTP."""
        inizio = self._flusso.contiguo(0, _MAX_INTESTAZIONE_HTTP)
        if inizio.startswith((b"GET ", b"HTTP/")):
            fine = inizio.find(b"\r\n\r\n")
            if fine >= 0:
                self._contatori.strette_di_mano += 1
                return fine + 4
        if self._flusso.lunghezza == 0:
            return None
        return self._risincronizza(0)

    def _un_frame(self, posizione: int) -> Optional[int]:
        """Legge il frame WebSocket in `posizione`; restituisce dove inizia il successivo."""
        intestazione = self._intestazione(posizione)
        if intestazione is None:
            return self._risincronizza(posizione)
        b0, mascherato, lunghezza, chiave, dati = intestazione
        fin, rsv, codice = b0 & 0x80, b0 & 0x70, b0 & 0x0F
        if not self._valida(rsv, codice, fin, mascherato, lunghezza):
            return self._risincronizza(posizione + 1)
        fine = dati + lunghezza
        if codice in _CONTROLLO:
            self._contatori.controllo += 1
            return fine
        if codice != _CONTINUAZIONE:
            if self._inizio_messaggio is not None:   # il messaggio precedente non è mai finito
                self._contatori.incompleti += 1
            self._inizio_messaggio = posizione
            self._primi = bytearray()
            self._primi_mancanti = False
            self._compresso = bool(rsv & _RSV1)
        elif self._inizio_messaggio is None:
            return fine                              # continuazione di un messaggio perso
        self._leggi_primi(dati, lunghezza, chiave)
        if fin:
            self._chiudi_messaggio(fine)
        return fine

    def _intestazione(self, posizione: int) -> Optional[Tuple[int, bool, int, bytes, int]]:
        """(primo byte, mascherato, lunghezza dei dati, chiave, posizione dei dati), o None se manca."""
        testa = self._flusso.byte(posizione, 2)
        if testa is None:
            return None
        mascherato = bool(testa[1] & 0x80)
        lunghezza = testa[1] & 0x7F
        dopo = posizione + 2
        if lunghezza >= 126:
            quanti = 2 if lunghezza == 126 else 8
            estesa = self._flusso.byte(dopo, quanti)
            if estesa is None:
                return None
            lunghezza = int.from_bytes(estesa, "big")
            dopo += quanti
        chiave = b""
        if mascherato:
            letta = self._flusso.byte(dopo, 4)
            if letta is None:
                return None
            chiave = letta
            dopo += 4
        return testa[0], mascherato, lunghezza, chiave, dopo

    def _valida(self, rsv: int, codice: int, fin: int, mascherato: bool, lunghezza: int) -> bool:
        """Vero se l'intestazione è plausibile per questo verso (altrimenti si è persa la fila)."""
        if mascherato != self._al_server or lunghezza > _MAX_MESSAGGIO:
            return False
        if codice in _CONTROLLO:
            return rsv == 0 and bool(fin) and lunghezza <= 125
        return codice in (_CONTINUAZIONE, _TESTO, _BINARIO) and rsv in (0, _RSV1)

    def _leggi_primi(self, dati: int, lunghezza: int, chiave: bytes) -> None:
        """Toglie la maschera ai primi byte del messaggio (bastano per tipo, frame_id e orari).

        Se la cattura ha un buco, si tengono i byte fino al buco: spesso bastano
        lo stesso (un FRAME ne vuole solo 20). Dopo il buco non si aggiunge più
        niente, perché i byte non sarebbero più in fila.
        """
        mancano = _PRIMI_BYTE - len(self._primi)
        if self._primi_mancanti or mancano <= 0 or lunghezza == 0:
            return
        quanti = min(mancano, lunghezza)
        grezzi = self._flusso.contiguo(dati, quanti)
        if len(grezzi) < quanti:
            self._primi_mancanti = True
        if chiave:
            grezzi = bytes(valore ^ chiave[indice % 4] for indice, valore in enumerate(grezzi))
        self._primi.extend(grezzi)

    def _chiudi_messaggio(self, fine: int) -> None:
        inizio = self._inizio_messaggio
        self._inizio_messaggio = None
        if inizio is None:
            return
        if self._compresso:
            self._contatori.compressi += 1
            return
        letto = leggi_intestazione_pl(bytes(self._primi))
        if letto is None:
            if self._primi_mancanti:
                self._contatori.illeggibili += 1
            else:
                self._contatori.non_pl += 1
            return
        tipo, frame_id, orari = letto
        t_ultimo = self._flusso.tempo_completo(inizio, fine)
        if t_ultimo is None:
            self._contatori.incompleti += 1
        self._messaggi.append(MessaggioVisto(
            tipo, frame_id, orari, self._al_server, self._connessione, inizio, fine,
            self._flusso.tempo_byte(inizio), t_ultimo, self._flusso.ripetizioni(inizio, fine)))

    def _risincronizza(self, da: int) -> Optional[int]:
        """Il prossimo inizio sicuro di un messaggio PL da `da` in poi (None se non ce ne sono)."""
        self._contatori.risincronizzazioni += 1
        if self._inizio_messaggio is not None:
            self._contatori.incompleti += 1
            self._inizio_messaggio = None
        posizione = self._flusso.prossimo_coperto(da)
        while posizione is not None:
            blocco = self._flusso.contiguo(posizione, _BLOCCO_RICERCA)
            if not blocco:
                return None
            indice = blocco.find(bytes([_INIZIO_BINARIO]))
            while indice >= 0:
                if self._inizio_sicuro(posizione + indice):
                    self._contatori.byte_saltati += posizione + indice - da
                    return posizione + indice
                indice = blocco.find(bytes([_INIZIO_BINARIO]), indice + 1)
            posizione = self._flusso.prossimo_coperto(posizione + len(blocco))
        return None

    def _inizio_sicuro(self, posizione: int) -> bool:
        """Vero se in `posizione` inizia un messaggio PL intero (un solo frame binario)."""
        intestazione = self._intestazione(posizione)
        if intestazione is None:
            return False
        b0, mascherato, lunghezza, chiave, dati = intestazione
        if b0 != _INIZIO_BINARIO or mascherato != self._al_server or not 12 <= lunghezza <= _MAX_MESSAGGIO:
            return False
        primi = self._flusso.byte(dati, 4)
        if primi is None:
            return False
        if chiave:
            primi = bytes(valore ^ chiave[indice] for indice, valore in enumerate(primi))
        return primi[:3] == _MAGIA_VERSIONE and primi[3] in _ORARI_PER_TIPO


def leggi_intestazione_pl(primi: bytes) -> Optional[Tuple[int, int, Tuple[int, ...]]]:
    """(tipo, frame_id, orari) dai primi byte di un messaggio PL, o None se non lo è.

    Args:
        primi: i primi byte del messaggio, già senza maschera (ne bastano 36).
    """
    if len(primi) < _INTESTAZIONE_PL.size or primi[:3] != _MAGIA_VERSIONE:
        return None
    _, _, tipo, frame_id = _INTESTAZIONE_PL.unpack_from(primi, 0)
    quanti = _ORARI_PER_TIPO.get(tipo)
    if quanti is None or len(primi) < _INTESTAZIONE_PL.size + 8 * quanti:
        return None
    orari = struct.unpack_from("<" + "q" * quanti, primi, _INTESTAZIONE_PL.size)
    return tipo, frame_id, tuple(orari)
