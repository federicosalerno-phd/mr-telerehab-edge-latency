"""
PACCHETTI_TCP.PY - Dai byte catturati ai segmenti TCP
=====================================================
Un pacchetto catturato è come una matrioska: busta Ethernet, dentro la busta
IP, dentro la busta TCP, dentro i dati dell'applicazione (un pezzo di
WebSocket). Qui si aprono le buste una per una e si tiene solo ciò che serve:
indirizzi, porte, numero di sequenza TCP, flag e dati.

Collegamenti letti: Ethernet (anche con VLAN), IP "nudo", Linux "cooked"
(tcpdump -i any, versioni 1 e 2) e loopback. IP: versione 4 e 6.

I dati TCP si tagliano alla lunghezza scritta nell'intestazione IP: così si
buttano i byte di riempimento che Ethernet aggiunge ai pacchetti piccoli.
"""

from __future__ import annotations

import ipaddress
import struct
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from typing import Dict, FrozenSet, Iterable, Optional, Tuple, Union

from leggi_pcap import PacchettoGrezzo

FLAG_FIN = 0x01
FLAG_SYN = 0x02
FLAG_RST = 0x04
FLAG_PSH = 0x08
FLAG_ACK = 0x10

LINKTYPE_NULL = 0
LINKTYPE_ETHERNET = 1
LINKTYPE_RAW = 101
LINKTYPE_LOOP = 108
LINKTYPE_LINUX_SLL = 113
LINKTYPE_IPV4 = 228
LINKTYPE_IPV6 = 229
LINKTYPE_LINUX_SLL2 = 276
_RAW_ALTRI = (12, 14)                      # "IP nudo" con i numeri di alcuni sistemi
_ETHERTYPE_IPV4 = 0x0800
_ETHERTYPE_IPV6 = 0x86DD
_ETHERTYPE_VLAN = (0x8100, 0x88A8, 0x9100)
_PROTOCOLLO_TCP = 6
_IPV6_ESTENSIONI = (0, 43, 60)             # hop-by-hop, routing, opzioni di destinazione
_IPV6_FRAMMENTO = 44
_TCP = struct.Struct("!HHI")               # porta sorgente, porta destinazione, seq


@dataclass(frozen=True)
class SegmentoTcp:
    """Un pacchetto TCP visto dalla scheda.

    Attributes:
        tempo_ns: quando la scheda lo ha visto (ns dal 1/1/1970).
        ip_sorgente, porta_sorgente, ip_destinazione, porta_destinazione: chi parla con chi.
        seq: numero di sequenza TCP (posizione del primo byte di dati, modulo 2^32).
        flag: flag TCP (FLAG_SYN, FLAG_FIN, ...).
        dati: i byte di dati catturati.
        lunghezza_dati: quanti byte di dati c'erano davvero (di più se la cattura li tagliava).
        ttl: "vita" rimasta al pacchetto IP (TTL, o hop limit in IPv6): ogni router la
            scala di 1. Lo stesso pacchetto visto due volte dalla stessa scheda con TTL
            diversi è entrato ed è uscito da lì (traffico "a U").
    """

    tempo_ns: int
    ip_sorgente: str
    porta_sorgente: int
    ip_destinazione: str
    porta_destinazione: int
    seq: int
    flag: int
    dati: memoryview
    lunghezza_dati: int
    ttl: int = 0


class LettoreTcp:
    """Apre i pacchetti e conta quelli scartati, per motivo."""

    def __init__(self, porta: Union[int, Iterable[int], None] = None) -> None:
        """Prepara i contatori.

        Args:
            porta: se data, si tengono solo i segmenti che hanno da un lato questa porta, o una di
                queste porte (per esempio 8765 dell'app e 8766 dei PING degli orologi).
        """
        self._porte: Optional[FrozenSet[int]] = (None if porta is None
                                                 else frozenset([porta] if isinstance(porta, int) else porta))
        self.scartati: Dict[str, int] = Counter()
        self.troncati = 0

    def segmento(self, pacchetto: PacchettoGrezzo) -> Optional[SegmentoTcp]:
        """Il segmento TCP dentro il pacchetto, o None (e il motivo finisce in `scartati`)."""
        ip = self._dentro_collegamento(pacchetto.collegamento, pacchetto.dati)
        if ip is None:
            return None
        if len(ip) < 1:
            self.scartati["troncato"] += 1
            return None
        versione = ip[0] >> 4
        if versione == 4:
            aperto = self._ipv4(ip)
        elif versione == 6:
            aperto = self._ipv6(ip)
        else:
            self.scartati["non_ip"] += 1
            return None
        if aperto is None:
            return None
        sorgente, destinazione, tcp, lunghezza_tcp, ttl = aperto
        return self._tcp(pacchetto.tempo_ns, sorgente, destinazione, tcp, lunghezza_tcp, ttl)

    def _dentro_collegamento(self, collegamento: int, dati: memoryview) -> Optional[memoryview]:
        """Toglie la busta del collegamento e restituisce il pacchetto IP."""
        if collegamento == LINKTYPE_ETHERNET:
            return self._dentro_ethernet(dati)
        if collegamento in (LINKTYPE_RAW, LINKTYPE_IPV4, LINKTYPE_IPV6) or collegamento in _RAW_ALTRI:
            return dati
        if collegamento == LINKTYPE_LINUX_SLL:
            return self._con_ethertype(dati, 14, 16)
        if collegamento == LINKTYPE_LINUX_SLL2:
            return self._con_ethertype(dati, 0, 20)
        if collegamento in (LINKTYPE_NULL, LINKTYPE_LOOP):
            if len(dati) < 4:
                self.scartati["troncato"] += 1
                return None
            return dati[4:]                     # la versione IP la dice il primo byte dopo
        self.scartati[f"collegamento_{collegamento}"] += 1
        return None

    def _dentro_ethernet(self, dati: memoryview) -> Optional[memoryview]:
        if len(dati) < 14:
            self.scartati["troncato"] += 1
            return None
        tipo = int.from_bytes(dati[12:14], "big")
        posizione = 14
        while tipo in _ETHERTYPE_VLAN and len(dati) >= posizione + 4:
            tipo = int.from_bytes(dati[posizione + 2:posizione + 4], "big")
            posizione += 4
        if tipo not in (_ETHERTYPE_IPV4, _ETHERTYPE_IPV6):
            self.scartati["non_ip"] += 1
            return None
        return dati[posizione:]

    def _con_ethertype(self, dati: memoryview, posizione_tipo: int, intestazione: int) -> Optional[memoryview]:
        """Linux "cooked": il tipo del contenuto sta in una posizione fissa."""
        if len(dati) < intestazione:
            self.scartati["troncato"] += 1
            return None
        if int.from_bytes(dati[posizione_tipo:posizione_tipo + 2], "big") not in (_ETHERTYPE_IPV4, _ETHERTYPE_IPV6):
            self.scartati["non_ip"] += 1
            return None
        return dati[intestazione:]

    def _ipv4(self, ip: memoryview) -> Optional[Tuple[str, str, memoryview, int, int]]:
        if len(ip) < 20:
            self.scartati["troncato"] += 1
            return None
        intestazione = (ip[0] & 0x0F) * 4
        totale = int.from_bytes(ip[2:4], "big") or len(ip)    # 0 = pacchetto enorme (TSO/BIG TCP)
        if intestazione < 20 or totale < intestazione:
            self.scartati["ip_non_valido"] += 1
            return None
        if int.from_bytes(ip[6:8], "big") & 0x3FFF:           # "altri frammenti" o spostamento ≠ 0
            self.scartati["frammento_ip"] += 1
            return None
        if ip[9] != _PROTOCOLLO_TCP:
            self.scartati["non_tcp"] += 1
            return None
        return (_indirizzo(bytes(ip[12:16])), _indirizzo(bytes(ip[16:20])),
                ip[intestazione:min(totale, len(ip))], totale - intestazione, ip[8])

    def _ipv6(self, ip: memoryview) -> Optional[Tuple[str, str, memoryview, int, int]]:
        if len(ip) < 40:
            self.scartati["troncato"] += 1
            return None
        carico = int.from_bytes(ip[4:6], "big") or len(ip) - 40   # 0 = "jumbogram"
        totale = 40 + carico
        prossimo, posizione = ip[6], 40
        while prossimo in _IPV6_ESTENSIONI:
            if len(ip) < posizione + 2:
                self.scartati["troncato"] += 1
                return None
            prossimo, posizione = ip[posizione], posizione + (ip[posizione + 1] + 1) * 8
        if prossimo == _IPV6_FRAMMENTO:
            self.scartati["frammento_ip"] += 1
            return None
        if prossimo != _PROTOCOLLO_TCP or posizione > totale:
            self.scartati["non_tcp"] += 1
            return None
        return (_indirizzo(bytes(ip[8:24])), _indirizzo(bytes(ip[24:40])),
                ip[posizione:min(totale, len(ip))], totale - posizione, ip[7])

    def _tcp(self, tempo_ns: int, sorgente: str, destinazione: str, tcp: memoryview,
             lunghezza_tcp: int, ttl: int) -> Optional[SegmentoTcp]:
        if len(tcp) < 20:
            self.scartati["troncato"] += 1
            return None
        porta_sorgente, porta_destinazione, seq = _TCP.unpack_from(tcp, 0)
        intestazione = (tcp[12] >> 4) * 4
        if intestazione < 20 or intestazione > lunghezza_tcp:
            self.scartati["tcp_non_valido"] += 1
            return None
        if self._porte is not None and porta_sorgente not in self._porte and porta_destinazione not in self._porte:
            self.scartati["altra_porta"] += 1
            return None
        lunghezza_dati = lunghezza_tcp - intestazione
        dati = tcp[intestazione:intestazione + lunghezza_dati]
        if len(dati) < lunghezza_dati:
            self.troncati += 1
        return SegmentoTcp(tempo_ns, sorgente, porta_sorgente, destinazione, porta_destinazione,
                           seq, tcp[13], dati, lunghezza_dati, ttl)


@lru_cache(maxsize=1024)
def _indirizzo(byte_indirizzo: bytes) -> str:
    """4 o 16 byte → "10.10.1.2" o "fe80::1"."""
    return str(ipaddress.ip_address(byte_indirizzo))
