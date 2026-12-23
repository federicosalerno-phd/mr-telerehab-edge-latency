"""Controlli di pacchetti_tcp.py: dalle buste di rete ai segmenti TCP."""

from __future__ import annotations

import struct
import unittest

from leggi_pcap import PacchettoGrezzo
from pacchetti_tcp import (
    FLAG_ACK, FLAG_PSH, FLAG_SYN, LINKTYPE_ETHERNET, LINKTYPE_LINUX_SLL, LINKTYPE_LINUX_SLL2, LINKTYPE_NULL,
    LINKTYPE_RAW, LettoreTcp,
)
from scrivi_pcap import pacchetto_tcp

_DATI = b"\x82\x94ciao dal PC paziente"


def _grezzo(dati: bytes, collegamento: int = LINKTYPE_ETHERNET) -> PacchettoGrezzo:
    return PacchettoGrezzo(123, collegamento, memoryview(dati), len(dati))


def _ip_e_tcp() -> bytes:
    return pacchetto_tcp("10.10.1.2", 50000, "10.10.2.2", 8765, 1000, _DATI, collegamento=LINKTYPE_RAW)


class TestBuste(unittest.TestCase):
    def test_ethernet_ipv4(self) -> None:
        segmento = LettoreTcp().segmento(_grezzo(pacchetto_tcp("10.10.1.2", 50000, "10.10.2.2", 8765, 1000, _DATI)))
        assert segmento is not None
        self.assertEqual((segmento.ip_sorgente, segmento.porta_sorgente), ("10.10.1.2", 50000))
        self.assertEqual((segmento.ip_destinazione, segmento.porta_destinazione), ("10.10.2.2", 8765))
        self.assertEqual((segmento.seq, segmento.flag), (1000, FLAG_ACK | FLAG_PSH))
        self.assertEqual(bytes(segmento.dati), _DATI)
        self.assertEqual((segmento.tempo_ns, segmento.ttl), (123, 64))

    def test_riempimento_ethernet_tolto(self) -> None:
        piccolo = pacchetto_tcp("10.10.1.2", 50000, "10.10.2.2", 8765, 7, b"ab")
        segmento = LettoreTcp().segmento(_grezzo(piccolo + b"\x00" * 6))     # come i pacchetti < 60 byte
        assert segmento is not None
        self.assertEqual(bytes(segmento.dati), b"ab")

    def test_vlan(self) -> None:
        ethernet = pacchetto_tcp("10.10.1.2", 50000, "10.10.2.2", 8765, 1000, _DATI)
        con_vlan = ethernet[:12] + struct.pack("!HH", 0x8100, 42) + ethernet[12:]
        segmento = LettoreTcp().segmento(_grezzo(con_vlan))
        assert segmento is not None
        self.assertEqual(bytes(segmento.dati), _DATI)

    def test_ipv6(self) -> None:
        segmento = LettoreTcp().segmento(_grezzo(
            pacchetto_tcp("fd00::2", 50000, "fd00::1", 8765, 5, _DATI, collegamento=LINKTYPE_RAW, ttl=63),
            LINKTYPE_RAW))
        assert segmento is not None
        self.assertEqual((segmento.ip_sorgente, segmento.ip_destinazione), ("fd00::2", "fd00::1"))
        self.assertEqual((bytes(segmento.dati), segmento.ttl), (_DATI, 63))

    def test_linux_cooked_e_loopback(self) -> None:
        ip = _ip_e_tcp()
        casi = {
            LINKTYPE_LINUX_SLL: struct.pack("!HHH8sH", 0, 1, 6, b"\x00" * 8, 0x0800) + ip,
            LINKTYPE_LINUX_SLL2: struct.pack("!HHIHBB8s", 0x0800, 0, 3, 1, 0, 6, b"\x00" * 8) + ip,
            LINKTYPE_NULL: struct.pack("<I", 2) + ip,
            LINKTYPE_RAW: ip,
        }
        for collegamento, dati in casi.items():
            with self.subTest(collegamento=collegamento):
                segmento = LettoreTcp().segmento(_grezzo(dati, collegamento))
                assert segmento is not None
                self.assertEqual(bytes(segmento.dati), _DATI)

    def test_syn_senza_dati(self) -> None:
        segmento = LettoreTcp().segmento(_grezzo(pacchetto_tcp("10.10.1.2", 50000, "10.10.2.2", 8765, 99,
                                                               flag=FLAG_SYN)))
        assert segmento is not None
        self.assertEqual((segmento.flag, len(segmento.dati)), (FLAG_SYN, 0))


class TestScarti(unittest.TestCase):
    def test_udp_frammenti_altre_porte_e_non_ip(self) -> None:
        lettore = LettoreTcp(porta=8765)
        ip = bytearray(_ip_e_tcp())
        udp = bytearray(ip)
        udp[9] = 17
        frammento = bytearray(ip)
        frammento[6] = 0x20                                       # "altri frammenti"
        altra_porta = pacchetto_tcp("10.10.1.2", 50000, "10.10.2.2", 22, 1, _DATI, collegamento=LINKTYPE_RAW)
        arp = b"\xff" * 12 + b"\x08\x06" + b"\x00" * 28
        for dati, collegamento in ((bytes(udp), LINKTYPE_RAW), (bytes(frammento), LINKTYPE_RAW),
                                   (altra_porta, LINKTYPE_RAW), (arp, LINKTYPE_ETHERNET), (b"\x45", LINKTYPE_RAW)):
            self.assertIsNone(lettore.segmento(_grezzo(dati, collegamento)))
        self.assertEqual(dict(lettore.scartati), {"non_tcp": 1, "frammento_ip": 1, "altra_porta": 1, "non_ip": 1,
                                                  "troncato": 1})

    def test_porta_dell_app_e_degli_orologi(self) -> None:
        lettore = LettoreTcp(porta=(8765, 8766))
        for porta, tenuto in ((8765, True), (8766, True), (22, False), (8767, False)):
            verso_server = pacchetto_tcp("10.10.1.2", 50001, "10.10.2.2", porta, 1, _DATI, collegamento=LINKTYPE_RAW)
            verso_pc = pacchetto_tcp("10.10.2.2", porta, "10.10.1.2", 50001, 1, _DATI, collegamento=LINKTYPE_RAW)
            for dati in (verso_server, verso_pc):
                self.assertEqual(lettore.segmento(_grezzo(dati, LINKTYPE_RAW)) is not None, tenuto, porta)
        self.assertEqual(dict(lettore.scartati), {"altra_porta": 4})

    def test_cattura_che_taglia_i_dati(self) -> None:
        lettore = LettoreTcp()
        intero = _ip_e_tcp()
        segmento = lettore.segmento(_grezzo(intero[:-5], LINKTYPE_RAW))   # come tcpdump con -s piccolo
        assert segmento is not None
        self.assertEqual(len(segmento.dati), len(_DATI) - 5)
        self.assertEqual(segmento.lunghezza_dati, len(_DATI))
        self.assertEqual(lettore.troncati, 1)


if __name__ == "__main__":
    unittest.main()
