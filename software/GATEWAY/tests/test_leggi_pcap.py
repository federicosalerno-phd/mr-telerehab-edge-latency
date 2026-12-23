"""Controlli di leggi_pcap.py (e di scrivi_pcap.py): ogni pacchetto torna con il suo orario."""

from __future__ import annotations

import struct
import tempfile
import unittest
from pathlib import Path

from leggi_pcap import Cattura, ErroreCattura
from pacchetti_tcp import LINKTYPE_ETHERNET, LINKTYPE_RAW
from scrivi_pcap import ScrittoreCattura

_ORARI = (1_760_000_000_123_456_789, 1_760_000_000_123_457_000, 1_760_000_001_000_000_001)
_DATI = (b"primo", b"secondo pacchetto", bytes(range(256)) * 6)


class TestFormati(unittest.TestCase):
    def setUp(self) -> None:
        self._cartella = tempfile.TemporaryDirectory()
        self.addCleanup(self._cartella.cleanup)

    def _scrivi_e_leggi(self, nome: str, **opzioni: object) -> tuple:
        percorso = Path(self._cartella.name) / nome
        with ScrittoreCattura(percorso, **opzioni) as scrittore:   # type: ignore[arg-type]
            for orario, dati in zip(_ORARI, _DATI):
                scrittore.scrivi(orario, dati)
        cattura = Cattura(percorso)
        return cattura, list(cattura.pacchetti())

    def _controlla(self, pacchetti: list, orari: tuple, collegamento: int = LINKTYPE_ETHERNET) -> None:
        self.assertEqual([p.tempo_ns for p in pacchetti], list(orari))
        self.assertEqual([bytes(p.dati) for p in pacchetti], list(_DATI))
        self.assertEqual([p.lunghezza_originale for p in pacchetti], [len(d) for d in _DATI])
        self.assertTrue(all(p.collegamento == collegamento for p in pacchetti))

    def test_pcap_nanosecondi(self) -> None:
        cattura, pacchetti = self._scrivi_e_leggi("ns.pcap", nanosecondi=True)
        self._controlla(pacchetti, _ORARI)
        self.assertEqual(cattura.info()["precisione_orari"], "1 ns")

    def test_pcap_microsecondi_tronca_al_microsecondo(self) -> None:
        cattura, pacchetti = self._scrivi_e_leggi("us.pcap", nanosecondi=False)
        self._controlla(pacchetti, tuple(o // 1000 * 1000 for o in _ORARI))
        self.assertEqual(cattura.info()["precisione_orari"], "1 µs")

    def test_pcap_big_endian_e_ip_nudo(self) -> None:
        _, pacchetti = self._scrivi_e_leggi("be.pcap", big_endian=True, collegamento=LINKTYPE_RAW)
        self._controlla(pacchetti, _ORARI, LINKTYPE_RAW)

    def test_pcapng_nanosecondi_e_microsecondi(self) -> None:
        for nano, attesi in ((True, _ORARI), (False, tuple(o // 1000 * 1000 for o in _ORARI))):
            with self.subTest(nanosecondi=nano):
                cattura, pacchetti = self._scrivi_e_leggi(f"{nano}.pcapng", formato="pcapng", nanosecondi=nano)
                self._controlla(pacchetti, attesi)
                self.assertEqual(cattura.formato, "pcapng")

    def test_pcapng_big_endian(self) -> None:
        _, pacchetti = self._scrivi_e_leggi("be.pcapng", formato="pcapng", big_endian=True)
        self._controlla(pacchetti, _ORARI)

    def test_pcapng_risoluzione_binaria_scarto_e_blocchi_vari(self) -> None:
        # Una scheda con orari in 2^-20 s e +100 s di scarto; un pacchetto senza orario; il vecchio Packet Block
        def blocco(tipo: int, corpo: bytes) -> bytes:
            return struct.pack("<II", tipo, 12 + len(corpo)) + corpo + struct.pack("<I", 12 + len(corpo))

        opzioni = (struct.pack("<HH", 2, 4) + b"eno1" + struct.pack("<HH", 9, 1) + bytes([0x80 | 20, 0, 0, 0])
                   + struct.pack("<HHq", 14, 8, 100) + b"\x00" * 4)
        dati = b"ciao" * 3
        unita = 5 * (1 << 20) + (1 << 19)                       # 5,5 s
        file = (blocco(0x0A0D0D0A, struct.pack("<IHHq", 0x1A2B3C4D, 1, 0, -1))
                + blocco(1, struct.pack("<HHI", 1, 0, 65535) + opzioni)
                + blocco(3, struct.pack("<I", 4) + b"abcd")
                + blocco(2, struct.pack("<HHIIII", 0, 0, unita >> 32, unita & 0xFFFFFFFF, len(dati), len(dati)) + dati))
        percorso = Path(self._cartella.name) / "misto.pcapng"
        percorso.write_bytes(file)
        cattura = Cattura(percorso)
        pacchetti = list(cattura.pacchetti())
        self.assertEqual(len(pacchetti), 1)
        self.assertEqual(pacchetti[0].tempo_ns, 105_500_000_000)
        self.assertEqual(bytes(pacchetti[0].dati), dati)
        self.assertEqual(cattura.senza_orario, 1)
        self.assertEqual(cattura.info()["interfacce"], ["eno1"])

    def test_file_che_finisce_a_meta_pacchetto(self) -> None:
        percorso = Path(self._cartella.name) / "troncato.pcap"
        with ScrittoreCattura(percorso) as scrittore:
            for orario, dati in zip(_ORARI, _DATI):
                scrittore.scrivi(orario, dati)
        percorso.write_bytes(percorso.read_bytes()[:-10])
        cattura = Cattura(percorso)
        pacchetti = list(cattura.pacchetti())
        self.assertEqual(len(pacchetti), 2)
        self.assertTrue(cattura.troncato)

    def test_file_che_non_e_una_cattura(self) -> None:
        percorso = Path(self._cartella.name) / "testo.pcap"
        percorso.write_bytes(b"questo non e' un file di cattura, solo testo")
        with self.assertRaises(ErroreCattura):
            Cattura(percorso)

    def test_pcapng_con_blocco_di_pacchetto_troppo_corto(self) -> None:
        def blocco(tipo: int, corpo: bytes) -> bytes:
            return struct.pack("<II", tipo, 12 + len(corpo)) + corpo + struct.pack("<I", 12 + len(corpo))

        file = (blocco(0x0A0D0D0A, struct.pack("<IHHq", 0x1A2B3C4D, 1, 0, -1))
                + blocco(1, struct.pack("<HHI", 1, 0, 65535)) + blocco(6, b"\x00" * 8))
        percorso = Path(self._cartella.name) / "corto.pcapng"
        percorso.write_bytes(file)
        with self.assertRaises(ErroreCattura):
            list(Cattura(percorso).pacchetti())

    def test_lunghezza_impossibile(self) -> None:
        percorso = Path(self._cartella.name) / "rovinato.pcap"
        with ScrittoreCattura(percorso) as scrittore:
            scrittore.scrivi(_ORARI[0], _DATI[0])
        dati = bytearray(percorso.read_bytes())
        struct.pack_into("<I", dati, 24 + 8, 0x7FFFFFFF)      # lunghezza salvata assurda
        percorso.write_bytes(bytes(dati))
        with self.assertRaises(ErroreCattura):
            list(Cattura(percorso).pacchetti())


if __name__ == "__main__":
    unittest.main()
