"""
PROTOCOLLO.PY - Formato dei messaggi tra PC paziente, SERVER IA e visore
========================================================================
Tutti i messaggi sono BINARI (sequenze di byte), in ordine little-endian,
e iniziano con la stessa intestazione di 12 byte:

    magia "PL" (2 byte) | versione (1) | tipo (1) | frame_id (8)

Tipi di messaggio:
    1 FRAME     PC paziente → server           t1 + immagine JPEG      (flusso blu)
    2 MANO      server → PC paziente → visore  ossa della mano         (flusso verde)
    3 GIUDIZIO  server → PC paziente → visore  esercizio, gesto, esito (flusso viola)
    4 PING      PC paziente → server           per stimare lo scarto tra gli orologi
    5 PONG      server → PC paziente           risposta al PING
    6 RICEVUTA  visore → PC paziente           "ho ricevuto MANO/GIUDIZIO", con gli orari del visore

Gli orari sono interi in nanosecondi dal 1/1/1970 (int64), presi con
orologio.OrologioPreciso. Ogni messaggio di ritorno riporta anche t1 e t4:
chi lo riceve può calcolare i tempi senza dover unire file diversi.
Fanno eccezione gli orari della RICEVUTA: vengono dall'orologio del visore
e contano solo le loro differenze.

Perché binario e non JSON: il messaggio MANO pesa ~600 byte invece di
~1500, sta sempre in un solo pacchetto di rete e il visore (C#) lo legge
con un semplice BinaryReader. Il PC paziente lo può inoltrare così com'è.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass
from enum import IntEnum
from typing import Callable, Union

import numpy as np

MAGIA = b"PL"
VERSIONE = 1

ESITO_NESSUNO = -1          # nessun giudizio: gesto incerto o "nessun gesto"
ESITO_SBAGLIATO = 0
ESITO_CORRETTO = 1

FLAG_MANO_PRESENTE = 0x01
FLAG_MANO_SPECCHIATA = 0x02
FLAG_GIUDIZIO_STABILE = 0x01

VALORI_PER_OSSO = 7         # posizione x, y, z + rotazione qx, qy, qz, qw
MAX_OSSA = 64
MAX_BYTE_JPEG = 4 * 1024 * 1024
MAX_PIXEL_IMMAGINE = 1920 * 1080    # immagini più grandi vengono scartate senza decodificarle

# Marcatori JPEG "Start Of Frame": contengono larghezza e altezza dell'immagine
_MARCATORI_SOF = frozenset({0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF})
_MARCATORE_SOS = 0xDA               # dopo questo iniziano i dati compressi


class Tipo(IntEnum):
    """Codice del tipo di messaggio (quarto byte dell'intestazione)."""

    FRAME = 1
    MANO = 2
    GIUDIZIO = 3
    PING = 4
    PONG = 5
    RICEVUTA = 6


_INTESTAZIONE = struct.Struct("<2sBBQ")         # 12 byte
_CORPO_FRAME = struct.Struct("<q")               # t1
_CORPO_MANO = struct.Struct("<qqqBB")            # t1, t4, t5, flag, n_ossa
_OSSO = struct.Struct("<7f")                     # 28 byte per osso
_CORPO_GIUDIZIO = struct.Struct("<qqqbbbBf")     # t1, t4, t6, esercizio, gesto, esito, flag, confidenza
_CORPO_PING = struct.Struct("<q")                # t_a
_CORPO_PONG = struct.Struct("<qqq")              # t_a, t_b, t_c
_CORPO_RICEVUTA = struct.Struct("<Bqqq")         # tipo ricevuto, t_arrivo, t_mostrato, t_invio (visore)
_TIPI_CON_RICEVUTA = frozenset({Tipo.MANO, Tipo.GIUDIZIO})


class ErroreProtocollo(ValueError):
    """Messaggio malformato o di una versione diversa."""


@dataclass(frozen=True)
class MessaggioFrame:
    """Un'immagine dal PC paziente (t1 = istante di invio)."""

    frame_id: int
    t1_ns: int
    jpeg: bytes


@dataclass(frozen=True)
class MessaggioMano:
    """La mano specchiata: posizione e rotazione di ogni osso (t5 = invio)."""

    frame_id: int
    t1_ns: int
    t4_ns: int
    t5_ns: int
    presente: bool
    specchiata: bool
    ossa: np.ndarray            # forma (n_ossa, 7), float32


@dataclass(frozen=True)
class MessaggioGiudizio:
    """Esercizio proposto, gesto riconosciuto ed esito (t6 = invio)."""

    frame_id: int
    t1_ns: int
    t4_ns: int
    t6_ns: int
    esercizio: int
    gesto: int
    esito: int
    confidenza: float
    stabile: bool


@dataclass(frozen=True)
class MessaggioPing:
    """Richiesta di orario: t_a = invio dal PC paziente."""

    seq: int
    t_a_ns: int


@dataclass(frozen=True)
class MessaggioPong:
    """Risposta: t_b = arrivo del PING al server, t_c = partenza del PONG."""

    seq: int
    t_a_ns: int
    t_b_ns: int
    t_c_ns: int


@dataclass(frozen=True)
class MessaggioRicevuta:
    """Il visore conferma di aver ricevuto un MANO o un GIUDIZIO (frame_id = quello ricevuto).

    Gli orari vengono dall'orologio del visore: servono solo le loro differenze,
    quindi non serve sincronizzarlo. t_mostrato_ns = 0 se il visore non lo misura.
    """

    frame_id: int
    tipo_ricevuto: Tipo         # Tipo.MANO o Tipo.GIUDIZIO
    t_arrivo_ns: int            # il messaggio è arrivato al visore
    t_mostrato_ns: int          # il visore lo ha applicato alla scena (mano mossa, colore cambiato)
    t_invio_ns: int             # parte la ricevuta


Messaggio = Union[MessaggioFrame, MessaggioMano, MessaggioGiudizio, MessaggioPing, MessaggioPong,
                  MessaggioRicevuta]


def _intestazione(tipo: Tipo, frame_id: int) -> bytes:
    return _INTESTAZIONE.pack(MAGIA, VERSIONE, tipo, frame_id)


def codifica_frame(messaggio: MessaggioFrame) -> bytes:
    """Trasforma un FRAME in byte."""
    return (_intestazione(Tipo.FRAME, messaggio.frame_id)
            + _CORPO_FRAME.pack(messaggio.t1_ns) + messaggio.jpeg)


def codifica_mano(messaggio: MessaggioMano) -> bytes:
    """Trasforma un messaggio MANO in byte."""
    ossa = np.ascontiguousarray(messaggio.ossa, dtype="<f4").reshape(-1, VALORI_PER_OSSO)
    if len(ossa) > MAX_OSSA:
        raise ErroreProtocollo(f"troppe ossa: {len(ossa)} (massimo {MAX_OSSA})")
    flag = ((FLAG_MANO_PRESENTE if messaggio.presente else 0)
            | (FLAG_MANO_SPECCHIATA if messaggio.specchiata else 0))
    corpo = _CORPO_MANO.pack(messaggio.t1_ns, messaggio.t4_ns, messaggio.t5_ns, flag, len(ossa))
    return _intestazione(Tipo.MANO, messaggio.frame_id) + corpo + ossa.tobytes()


def codifica_giudizio(messaggio: MessaggioGiudizio) -> bytes:
    """Trasforma un messaggio GIUDIZIO in byte."""
    flag = FLAG_GIUDIZIO_STABILE if messaggio.stabile else 0
    corpo = _CORPO_GIUDIZIO.pack(
        messaggio.t1_ns, messaggio.t4_ns, messaggio.t6_ns, messaggio.esercizio,
        messaggio.gesto, messaggio.esito, flag, messaggio.confidenza,
    )
    return _intestazione(Tipo.GIUDIZIO, messaggio.frame_id) + corpo


def codifica_ping(messaggio: MessaggioPing) -> bytes:
    """Trasforma un PING in byte (il numero di sequenza va nel campo frame_id)."""
    return _intestazione(Tipo.PING, messaggio.seq) + _CORPO_PING.pack(messaggio.t_a_ns)


def codifica_pong(messaggio: MessaggioPong) -> bytes:
    """Trasforma un PONG in byte."""
    corpo = _CORPO_PONG.pack(messaggio.t_a_ns, messaggio.t_b_ns, messaggio.t_c_ns)
    return _intestazione(Tipo.PONG, messaggio.seq) + corpo


def codifica_ricevuta(messaggio: MessaggioRicevuta) -> bytes:
    """Trasforma una RICEVUTA in byte (37 byte in tutto)."""
    if messaggio.tipo_ricevuto not in _TIPI_CON_RICEVUTA:
        raise ErroreProtocollo(f"ricevuta per un tipo che non la prevede: {messaggio.tipo_ricevuto}")
    corpo = _CORPO_RICEVUTA.pack(messaggio.tipo_ricevuto, messaggio.t_arrivo_ns,
                                 messaggio.t_mostrato_ns, messaggio.t_invio_ns)
    return _intestazione(Tipo.RICEVUTA, messaggio.frame_id) + corpo


def decodifica(dati: bytes) -> Messaggio:
    """Legge un messaggio ricevuto dalla rete.

    Args:
        dati: i byte ricevuti.

    Returns:
        Il messaggio, del tipo indicato nell'intestazione.

    Raises:
        ErroreProtocollo: se il messaggio è malformato o di un'altra versione.
    """
    if len(dati) < _INTESTAZIONE.size:
        raise ErroreProtocollo(f"messaggio troppo corto ({len(dati)} byte)")
    magia, versione, codice_tipo, frame_id = _INTESTAZIONE.unpack_from(dati, 0)
    if magia != MAGIA:
        raise ErroreProtocollo(f"magia errata: {magia!r}")
    if versione != VERSIONE:
        raise ErroreProtocollo(f"versione {versione} non supportata (attesa {VERSIONE})")
    try:
        tipo = Tipo(codice_tipo)
    except ValueError as errore:
        raise ErroreProtocollo(f"tipo di messaggio sconosciuto: {codice_tipo}") from errore
    return _LETTORI[tipo](frame_id, memoryview(dati)[_INTESTAZIONE.size:])


def dimensioni_jpeg(dati: bytes) -> tuple[int, int] | None:
    """Larghezza e altezza scritte nell'intestazione di un JPEG, senza decodificarlo.

    Serve a scartare immagini troppo grandi PRIMA di decodificarle: un'intestazione
    falsa di pochi byte potrebbe altrimenti far allocare gigabyte di memoria.

    Args:
        dati: i byte del file JPEG.

    Returns:
        (larghezza, altezza), oppure None se i dati non sono un JPEG leggibile.
    """
    if len(dati) < 4 or dati[:2] != b"\xff\xd8":
        return None
    posizione = 2
    while posizione + 4 <= len(dati):
        if dati[posizione] != 0xFF:
            return None
        marcatore = dati[posizione + 1]
        if marcatore == 0xFF:                               # byte di riempimento
            posizione += 1
            continue
        if marcatore == 0x01 or 0xD0 <= marcatore <= 0xD8:   # marcatori senza lunghezza
            posizione += 2
            continue
        if marcatore == _MARCATORE_SOS:
            return None
        lunghezza = int.from_bytes(dati[posizione + 2:posizione + 4], "big")
        if lunghezza < 2:
            return None
        if marcatore in _MARCATORI_SOF:
            if posizione + 9 > len(dati):
                return None
            altezza = int.from_bytes(dati[posizione + 5:posizione + 7], "big")
            larghezza = int.from_bytes(dati[posizione + 7:posizione + 9], "big")
            return larghezza, altezza
        posizione += 2 + lunghezza
    return None


def _controlla(corpo: memoryview, attesi: int, nome: str) -> None:
    if len(corpo) != attesi:
        raise ErroreProtocollo(f"{nome}: attesi {attesi} byte di corpo, ricevuti {len(corpo)}")


def _leggi_frame(frame_id: int, corpo: memoryview) -> MessaggioFrame:
    if len(corpo) <= _CORPO_FRAME.size:
        raise ErroreProtocollo("FRAME senza immagine")
    if len(corpo) - _CORPO_FRAME.size > MAX_BYTE_JPEG:
        raise ErroreProtocollo("FRAME: immagine troppo grande")
    (t1_ns,) = _CORPO_FRAME.unpack_from(corpo, 0)
    return MessaggioFrame(frame_id, t1_ns, bytes(corpo[_CORPO_FRAME.size:]))


def _leggi_mano(frame_id: int, corpo: memoryview) -> MessaggioMano:
    if len(corpo) < _CORPO_MANO.size:
        raise ErroreProtocollo("MANO troppo corto")
    t1_ns, t4_ns, t5_ns, flag, n_ossa = _CORPO_MANO.unpack_from(corpo, 0)
    _controlla(corpo, _CORPO_MANO.size + n_ossa * _OSSO.size, "MANO")
    ossa = np.frombuffer(corpo, dtype="<f4", count=n_ossa * VALORI_PER_OSSO,
                         offset=_CORPO_MANO.size).reshape(n_ossa, VALORI_PER_OSSO).copy()
    return MessaggioMano(frame_id, t1_ns, t4_ns, t5_ns, bool(flag & FLAG_MANO_PRESENTE),
                         bool(flag & FLAG_MANO_SPECCHIATA), ossa)


def _leggi_giudizio(frame_id: int, corpo: memoryview) -> MessaggioGiudizio:
    _controlla(corpo, _CORPO_GIUDIZIO.size, "GIUDIZIO")
    t1_ns, t4_ns, t6_ns, esercizio, gesto, esito, flag, confidenza = _CORPO_GIUDIZIO.unpack(corpo)
    return MessaggioGiudizio(frame_id, t1_ns, t4_ns, t6_ns, esercizio, gesto, esito,
                             confidenza, bool(flag & FLAG_GIUDIZIO_STABILE))


def _leggi_ping(seq: int, corpo: memoryview) -> MessaggioPing:
    _controlla(corpo, _CORPO_PING.size, "PING")
    (t_a_ns,) = _CORPO_PING.unpack(corpo)
    return MessaggioPing(seq, t_a_ns)


def _leggi_pong(seq: int, corpo: memoryview) -> MessaggioPong:
    _controlla(corpo, _CORPO_PONG.size, "PONG")
    t_a_ns, t_b_ns, t_c_ns = _CORPO_PONG.unpack(corpo)
    return MessaggioPong(seq, t_a_ns, t_b_ns, t_c_ns)


def _leggi_ricevuta(frame_id: int, corpo: memoryview) -> MessaggioRicevuta:
    _controlla(corpo, _CORPO_RICEVUTA.size, "RICEVUTA")
    codice, t_arrivo_ns, t_mostrato_ns, t_invio_ns = _CORPO_RICEVUTA.unpack(corpo)
    if codice not in _TIPI_CON_RICEVUTA:
        raise ErroreProtocollo(f"RICEVUTA per un tipo che non la prevede: {codice}")
    return MessaggioRicevuta(frame_id, Tipo(codice), t_arrivo_ns, t_mostrato_ns, t_invio_ns)


_LETTORI: dict[Tipo, Callable[[int, memoryview], Messaggio]] = {
    Tipo.FRAME: _leggi_frame,
    Tipo.MANO: _leggi_mano,
    Tipo.GIUDIZIO: _leggi_giudizio,
    Tipo.PING: _leggi_ping,
    Tipo.PONG: _leggi_pong,
    Tipo.RICEVUTA: _leggi_ricevuta,
}
