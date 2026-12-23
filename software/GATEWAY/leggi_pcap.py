"""
LEGGI_PCAP.PY - Lettura dei file di cattura (pcap e pcapng)
===========================================================
tcpdump salva ogni pacchetto insieme all'ora in cui la scheda di rete lo ha
visto. Questo modulo legge quei file con la sola libreria standard di Python
(niente Wireshark, scapy o dpkt): così funziona anche sul gateway, così com'è.

Formati letti:
- pcap classico ("tcpdump -w"), con orari in µs oppure in ns
  ("--time-stamp-precision=nano"), scritto in little o big endian;
- pcapng (Wireshark, "pktmon etl2pcap" su Windows). I pacchetti senza orario
  (Simple Packet Block) si contano e si saltano.

Gli orari diventano interi in nanosecondi dal 1/1/1970, come quelli del server
e del PC paziente (orologio.py). Un file che finisce a metà di un pacchetto
(tcpdump fermato di colpo) si legge fino all'ultimo pacchetto intero.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterator, List, Tuple

_MAGIA_US = 0xA1B2C3D4
_MAGIA_NS = 0xA1B23C4D
_INTESTAZIONE_PCAP = 24
_INTESTAZIONE_RECORD = 16
_TESTA_SHB = b"\x0a\x0d\x0d\x0a"          # uguale letta in ogni ordine dei byte
_ORDINE_PCAPNG = 0x1A2B3C4D
_BLOCCO_IDB = 0x00000001
_BLOCCO_PB = 0x00000002                    # vecchio "Packet Block"
_BLOCCO_SPB = 0x00000003
_BLOCCO_EPB = 0x00000006
_OPZIONE_FINE = 0
_OPZIONE_NOME = 2                          # if_name
_OPZIONE_TSRESOL = 9                       # if_tsresol
_OPZIONE_TSOFFSET = 14                     # if_tsoffset
_MAX_PACCHETTO = 16 * 1024 * 1024          # oltre: file rovinato


class ErroreCattura(ValueError):
    """File di cattura illeggibile o di un formato sconosciuto."""


@dataclass(frozen=True)
class PacchettoGrezzo:
    """Un pacchetto così come è salvato nella cattura.

    Attributes:
        tempo_ns: quando la scheda lo ha visto, in ns dal 1/1/1970 (orologio di chi cattura).
        collegamento: tipo di collegamento (LINKTYPE_*): dice come leggere i byte.
        dati: i byte salvati (meno di quelli trasmessi se la cattura li tagliava).
        lunghezza_originale: quanti byte erano sul cavo.
        interfaccia: numero della scheda nel file (sempre 0 nel pcap classico).
    """

    tempo_ns: int
    collegamento: int
    dati: memoryview
    lunghezza_originale: int
    interfaccia: int = 0


@dataclass(frozen=True)
class _Interfaccia:
    """Una scheda descritta in un file pcapng (blocco IDB)."""

    collegamento: int
    nome: str
    base: int              # unità degli orari: base ** -esponente secondi
    esponente: int
    scarto_s: int          # if_tsoffset: secondi da aggiungere a ogni orario

    def in_ns(self, valore: int) -> int:
        """Converte un orario del file in ns dal 1/1/1970."""
        if self.base == 10:
            if self.esponente <= 9:
                ns = valore * 10 ** (9 - self.esponente)
            else:
                ns = valore // 10 ** (self.esponente - 9)
        else:
            ns = (valore * 1_000_000_000) >> self.esponente
        return ns + self.scarto_s * 1_000_000_000

    def precisione(self) -> str:
        """La risoluzione degli orari, in parole (per run_info.json)."""
        return f"{self.base}^-{self.esponente} s"


class Cattura:
    """Un file pcap o pcapng: formato, precisione degli orari e pacchetti.

    Dopo aver letto i pacchetti, `troncato` dice se il file finiva a metà di
    un pacchetto e `senza_orario` quanti pacchetti senza orario sono stati saltati.
    """

    def __init__(self, percorso: Path) -> None:
        """Apre il file e ne riconosce il formato.

        Args:
            percorso: il file .pcap o .pcapng.

        Raises:
            ErroreCattura: se il file non è un pcap né un pcapng.
        """
        self.percorso = Path(percorso)
        self._dati = memoryview(self.percorso.read_bytes())
        self.troncato = False
        self.senza_orario = 0
        self._interfacce_viste: List[_Interfaccia] = []
        if len(self._dati) >= 4 and bytes(self._dati[:4]) == _TESTA_SHB:
            self.formato = "pcapng"
            self._ordine = "<"
            self._nano = False
            return
        if len(self._dati) < _INTESTAZIONE_PCAP:
            raise ErroreCattura(f"{self.percorso.name}: file troppo corto per essere una cattura")
        self.formato = "pcap"
        self._ordine, self._nano = _ordine_pcap(bytes(self._dati[:4]), self.percorso.name)
        intestazione = struct.unpack_from(self._ordine + "IHHiIII", self._dati, 0)
        self._collegamento = intestazione[6] & 0xFFFF

    def pacchetti(self) -> Iterator[PacchettoGrezzo]:
        """Tutti i pacchetti del file, nell'ordine in cui sono scritti.

        Raises:
            ErroreCattura: se il file è rovinato (lunghezze impossibili).
        """
        if self.formato == "pcap":
            return self._pacchetti_pcap()
        return self._pacchetti_pcapng()

    def info(self) -> Dict[str, Any]:
        """Formato e precisione degli orari (da chiamare dopo aver letto i pacchetti)."""
        if self.formato == "pcap":
            precisione = "1 ns" if self._nano else "1 µs"
            collegamenti = [self._collegamento]
        else:
            precisione = ", ".join(sorted({i.precisione() for i in self._interfacce_viste})) or "?"
            collegamenti = sorted({i.collegamento for i in self._interfacce_viste})
        return {
            "formato": self.formato,
            "precisione_orari": precisione,
            "collegamenti": collegamenti,
            "interfacce": [i.nome for i in self._interfacce_viste],
            "file_troncato": self.troncato,
            "pacchetti_senza_orario": self.senza_orario,
        }

    def _pacchetti_pcap(self) -> Iterator[PacchettoGrezzo]:
        dati = self._dati
        record = struct.Struct(self._ordine + "IIII")
        fattore = 1 if self._nano else 1000
        posizione = _INTESTAZIONE_PCAP
        while posizione < len(dati):
            if posizione + _INTESTAZIONE_RECORD > len(dati):
                self.troncato = True
                return
            secondi, frazione, salvati, originali = record.unpack_from(dati, posizione)
            if salvati > _MAX_PACCHETTO:
                raise ErroreCattura(f"{self.percorso.name}: pacchetto di {salvati} byte, file rovinato")
            inizio = posizione + _INTESTAZIONE_RECORD
            fine = inizio + salvati
            if fine > len(dati):
                self.troncato = True
                return
            yield PacchettoGrezzo(secondi * 1_000_000_000 + frazione * fattore, self._collegamento,
                                  dati[inizio:fine], originali)
            posizione = fine

    def _pacchetti_pcapng(self) -> Iterator[PacchettoGrezzo]:
        dati = self._dati
        interfacce: List[_Interfaccia] = []
        posizione = 0
        while posizione < len(dati):
            if posizione + 12 > len(dati):
                self.troncato = True
                return
            if bytes(dati[posizione:posizione + 4]) == _TESTA_SHB:
                self._ordine = _ordine_sezione(dati, posizione, self.percorso.name)
                interfacce = []               # ogni sezione elenca di nuovo le sue schede
            tipo, lunghezza = struct.unpack_from(self._ordine + "II", dati, posizione)
            if lunghezza < 12 or lunghezza % 4:
                raise ErroreCattura(f"{self.percorso.name}: blocco con lunghezza {lunghezza} non valida")
            if posizione + lunghezza > len(dati):
                self.troncato = True
                return
            corpo = dati[posizione + 8:posizione + lunghezza - 4]
            if tipo == _BLOCCO_IDB:
                if len(corpo) < 8:
                    raise ErroreCattura(f"{self.percorso.name}: descrizione di una scheda troppo corta")
                interfaccia = _leggi_idb(corpo, self._ordine)
                interfacce.append(interfaccia)
                self._interfacce_viste.append(interfaccia)
            elif tipo in (_BLOCCO_EPB, _BLOCCO_PB):
                yield self._leggi_pacchetto(tipo, corpo, interfacce)
            elif tipo == _BLOCCO_SPB:
                self.senza_orario += 1
            posizione += lunghezza

    def _leggi_pacchetto(self, tipo: int, corpo: memoryview,
                         interfacce: List[_Interfaccia]) -> PacchettoGrezzo:
        """Enhanced Packet Block (o il vecchio Packet Block) → pacchetto."""
        if len(corpo) < 20:
            raise ErroreCattura(f"{self.percorso.name}: blocco di pacchetto troppo corto, file rovinato")
        if tipo == _BLOCCO_EPB:
            numero, alto, basso, salvati, originali = struct.unpack_from(self._ordine + "IIIII", corpo, 0)
        else:
            numero, _, alto, basso, salvati, originali = struct.unpack_from(self._ordine + "HHIIII", corpo, 0)
        if numero >= len(interfacce):
            raise ErroreCattura(f"{self.percorso.name}: pacchetto di una scheda non dichiarata ({numero})")
        if 20 + salvati > len(corpo):
            raise ErroreCattura(f"{self.percorso.name}: pacchetto più lungo del suo blocco")
        interfaccia = interfacce[numero]
        return PacchettoGrezzo(interfaccia.in_ns((alto << 32) | basso), interfaccia.collegamento,
                               corpo[20:20 + salvati], originali, numero)


def _ordine_pcap(magia: bytes, nome: str) -> Tuple[str, bool]:
    """Ordine dei byte e precisione (ns?) di un pcap classico, dai primi 4 byte."""
    for ordine in ("<", ">"):
        (valore,) = struct.unpack(ordine + "I", magia)
        if valore == _MAGIA_US:
            return ordine, False
        if valore == _MAGIA_NS:
            return ordine, True
    raise ErroreCattura(f"{nome}: non è un file pcap né pcapng (inizio {magia.hex()})")


def _ordine_sezione(dati: memoryview, posizione: int, nome: str) -> str:
    """Ordine dei byte di una sezione pcapng, dal suo Section Header Block."""
    if posizione + 12 > len(dati):
        raise ErroreCattura(f"{nome}: sezione pcapng troncata")
    for ordine in ("<", ">"):
        (valore,) = struct.unpack_from(ordine + "I", dati, posizione + 8)
        if valore == _ORDINE_PCAPNG:
            return ordine
    raise ErroreCattura(f"{nome}: sezione pcapng con ordine dei byte sconosciuto")


def _leggi_idb(corpo: memoryview, ordine: str) -> _Interfaccia:
    """Interface Description Block → tipo di collegamento, nome e unità degli orari."""
    collegamento, _, _ = struct.unpack_from(ordine + "HHI", corpo, 0)
    nome, base, esponente, scarto = "", 10, 6, 0          # senza if_tsresol gli orari sono in µs
    for codice, valore in _opzioni(corpo[8:], ordine):
        if codice == _OPZIONE_NOME:
            nome = bytes(valore).decode("utf-8", "replace")
        elif codice == _OPZIONE_TSRESOL and len(valore) >= 1:
            base, esponente = (2, valore[0] & 0x7F) if valore[0] & 0x80 else (10, valore[0])
        elif codice == _OPZIONE_TSOFFSET and len(valore) >= 8:
            (scarto,) = struct.unpack_from(ordine + "q", valore, 0)
    return _Interfaccia(collegamento, nome, base, esponente, scarto)


def _opzioni(dati: memoryview, ordine: str) -> Iterator[Tuple[int, memoryview]]:
    """Le opzioni di un blocco pcapng: (codice, valore)."""
    posizione = 0
    while posizione + 4 <= len(dati):
        codice, lunghezza = struct.unpack_from(ordine + "HH", dati, posizione)
        if codice == _OPZIONE_FINE:
            return
        inizio = posizione + 4
        if inizio + lunghezza > len(dati):
            return
        yield codice, dati[inizio:inizio + lunghezza]
        posizione = inizio + lunghezza + (-lunghezza % 4)
