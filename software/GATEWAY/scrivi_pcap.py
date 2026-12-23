"""
SCRIVI_PCAP.PY - Scrittura di file di cattura (per il finto gateway e i controlli)
=================================================================================
Scrive file pcap (orari in µs o in ns) e pcapng con pacchetti TCP costruiti a
mano. Serve solo dove non c'è tcpdump: il finto gateway (finto_gateway.py) e i
controlli automatici. I checksum di IP e TCP restano a zero: il nostro lettore
non li guarda (Wireshark invece li segnala come sbagliati).
"""

from __future__ import annotations

import ipaddress
import struct
from pathlib import Path
from types import TracebackType
from typing import BinaryIO, Optional, Type

from pacchetti_tcp import FLAG_ACK, FLAG_PSH, LINKTYPE_ETHERNET, LINKTYPE_RAW

_MAC_FINTO_A = bytes.fromhex("020000000001")
_MAC_FINTO_B = bytes.fromhex("020000000002")
_SNAPLEN = 262144


class ScrittoreCattura:
    """Un file di cattura aperto in scrittura."""

    def __init__(self, percorso: Path, formato: str = "pcap", nanosecondi: bool = True,
                 collegamento: int = LINKTYPE_ETHERNET, big_endian: bool = False) -> None:
        """Crea il file e scrive l'intestazione.

        Args:
            percorso: file da creare (viene sovrascritto).
            formato: "pcap" o "pcapng".
            nanosecondi: orari in ns (altrimenti in µs).
            collegamento: tipo di collegamento dei pacchetti (LINKTYPE_*).
            big_endian: scrive i numeri "alla rovescia", come le macchine big endian.
        """
        if formato not in ("pcap", "pcapng"):
            raise ValueError(f"formato sconosciuto: {formato}")
        self._formato = formato
        self._nano = nanosecondi
        self._ordine = ">" if big_endian else "<"
        self._file: BinaryIO = Path(percorso).open("wb")
        if formato == "pcap":
            magia = 0xA1B23C4D if nanosecondi else 0xA1B2C3D4
            self._file.write(struct.pack(self._ordine + "IHHiIII", magia, 2, 4, 0, 0, _SNAPLEN, collegamento))
        else:
            self._scrivi_blocco(0x0A0D0D0A, struct.pack(self._ordine + "IHHq", 0x1A2B3C4D, 1, 0, -1))
            esponente = 9 if nanosecondi else 6
            opzioni = struct.pack(self._ordine + "HH", 9, 1) + bytes([esponente, 0, 0, 0]) + b"\x00" * 4
            self._scrivi_blocco(0x00000001, struct.pack(self._ordine + "HHI", collegamento, 0, _SNAPLEN) + opzioni)

    def scrivi(self, tempo_ns: int, dati: bytes, lunghezza_originale: Optional[int] = None) -> None:
        """Aggiunge un pacchetto visto all'istante tempo_ns (ns dal 1/1/1970)."""
        originale = len(dati) if lunghezza_originale is None else lunghezza_originale
        if self._formato == "pcap":
            secondi, resto = divmod(tempo_ns, 1_000_000_000)
            frazione = resto if self._nano else resto // 1000
            self._file.write(struct.pack(self._ordine + "IIII", secondi, frazione, len(dati), originale))
            self._file.write(dati)
            return
        unita = tempo_ns if self._nano else tempo_ns // 1000
        corpo = struct.pack(self._ordine + "IIIII", 0, unita >> 32, unita & 0xFFFFFFFF, len(dati), originale)
        self._scrivi_blocco(0x00000006, corpo + dati + b"\x00" * (-len(dati) % 4))

    @property
    def chiuso(self) -> bool:
        """Vero se il file è già stato chiuso."""
        return self._file.closed

    def chiudi(self) -> None:
        """Chiude il file (si può chiamare più volte)."""
        if not self._file.closed:
            self._file.close()

    def __enter__(self) -> ScrittoreCattura:
        return self

    def __exit__(self, tipo: Optional[Type[BaseException]], errore: Optional[BaseException],
                 traccia: Optional[TracebackType]) -> None:
        self.chiudi()

    def _scrivi_blocco(self, tipo: int, corpo: bytes) -> None:
        lunghezza = 12 + len(corpo)
        self._file.write(struct.pack(self._ordine + "II", tipo, lunghezza) + corpo
                         + struct.pack(self._ordine + "I", lunghezza))


def pacchetto_tcp(ip_sorgente: str, porta_sorgente: int, ip_destinazione: str, porta_destinazione: int,
                  seq: int, dati: bytes = b"", flag: int = FLAG_ACK | FLAG_PSH, ack: int = 0,
                  collegamento: int = LINKTYPE_ETHERNET, ttl: int = 64, ip_id: int = 0) -> bytes:
    """Un pacchetto TCP completo (IPv4 o IPv6, con o senza busta Ethernet).

    Args:
        ip_sorgente, porta_sorgente, ip_destinazione, porta_destinazione: chi parla con chi.
        seq: numero di sequenza del primo byte di dati (modulo 2^32).
        dati: i byte di dati.
        flag: flag TCP.
        ack: numero di riscontro.
        collegamento: LINKTYPE_ETHERNET o LINKTYPE_RAW.
        ttl: TTL (IPv4) o hop limit (IPv6).
        ip_id: identificativo IP (solo IPv4): un pacchetto TCP rimandato ne ha uno nuovo.

    Returns:
        I byte del pacchetto, pronti per ScrittoreCattura.scrivi.
    """
    tcp = struct.pack("!HHIIBBHHH", porta_sorgente, porta_destinazione, seq & 0xFFFFFFFF,
                      ack & 0xFFFFFFFF, 5 << 4, flag, 65535, 0, 0) + dati
    sorgente = ipaddress.ip_address(ip_sorgente)
    destinazione = ipaddress.ip_address(ip_destinazione)
    if sorgente.version == 4:
        ip = struct.pack("!BBHHHBBH4s4s", 0x45, 0, 20 + len(tcp), ip_id & 0xFFFF, 0x4000, ttl, 6, 0,
                         sorgente.packed, destinazione.packed) + tcp
        ethertype = 0x0800
    else:
        ip = struct.pack("!IHBB16s16s", 6 << 28, len(tcp), 6, ttl, sorgente.packed, destinazione.packed) + tcp
        ethertype = 0x86DD
    if collegamento == LINKTYPE_RAW:
        return ip
    if collegamento != LINKTYPE_ETHERNET:
        raise ValueError(f"collegamento non supportato dallo scrittore: {collegamento}")
    return _MAC_FINTO_B + _MAC_FINTO_A + struct.pack("!H", ethertype) + ip
