"""Controlli di protocollo.py: ogni messaggio torna identico dopo codifica e decodifica."""

from __future__ import annotations

import struct
import unittest

import cv2
import numpy as np

from protocollo import (
    ESITO_NESSUNO, MAGIA, MAX_PIXEL_IMMAGINE, ErroreProtocollo, MessaggioFrame, MessaggioGiudizio,
    MessaggioMano, MessaggioPing, MessaggioPong, MessaggioRicevuta, Tipo, codifica_frame,
    codifica_giudizio, codifica_mano, codifica_ping, codifica_pong, codifica_ricevuta, decodifica,
    dimensioni_jpeg,
)

_MTU_UTILE_UDP = 1472     # byte utili in un pacchetto Ethernet senza frammentazione


class TestAndataERitorno(unittest.TestCase):
    def test_frame(self) -> None:
        originale = MessaggioFrame(7, 1_760_000_000_123_456_789, b"\xff\xd8 finto jpeg \xff\xd9")
        self.assertEqual(decodifica(codifica_frame(originale)), originale)

    def test_mano_con_20_ossa(self) -> None:
        ossa = np.random.default_rng(0).normal(size=(20, 7)).astype(np.float32)
        originale = MessaggioMano(42, 1, 2, 3, True, True, ossa)
        dati = codifica_mano(originale)
        letto = decodifica(dati)
        self.assertIsInstance(letto, MessaggioMano)
        self.assertEqual((letto.frame_id, letto.t1_ns, letto.t4_ns, letto.t5_ns), (42, 1, 2, 3))
        self.assertTrue(letto.presente and letto.specchiata)
        np.testing.assert_array_equal(letto.ossa, ossa)
        self.assertLessEqual(len(dati), _MTU_UTILE_UDP)

    def test_mano_assente(self) -> None:
        originale = MessaggioMano(1, 1, 2, 3, False, True, np.empty((0, 7), dtype=np.float32))
        letto = decodifica(codifica_mano(originale))
        self.assertFalse(letto.presente)
        self.assertEqual(letto.ossa.shape, (0, 7))

    def test_giudizio_con_valori_negativi(self) -> None:
        originale = MessaggioGiudizio(9, 10, 20, 30, 2, 6, ESITO_NESSUNO, 0.5, False)
        self.assertEqual(decodifica(codifica_giudizio(originale)), originale)

    def test_ping_e_pong(self) -> None:
        ping = MessaggioPing(3, 123)
        pong = MessaggioPong(3, 123, 456, 789)
        self.assertEqual(decodifica(codifica_ping(ping)), ping)
        self.assertEqual(decodifica(codifica_pong(pong)), pong)

    def test_ricevuta_di_mano_e_di_giudizio(self) -> None:
        for tipo in (Tipo.MANO, Tipo.GIUDIZIO):
            with self.subTest(tipo=tipo.name):
                originale = MessaggioRicevuta(1532, tipo, 10_000, 0, 10_500)
                dati = codifica_ricevuta(originale)
                letta = decodifica(dati)
                self.assertEqual(letta, originale)
                self.assertIs(letta.tipo_ricevuto, tipo)
                self.assertEqual(len(dati), 37)


class TestMessaggiNonValidi(unittest.TestCase):
    def test_troppo_corto(self) -> None:
        with self.assertRaises(ErroreProtocollo):
            decodifica(b"PL")

    def test_magia_errata(self) -> None:
        with self.assertRaises(ErroreProtocollo):
            decodifica(b"XX" + codifica_ping(MessaggioPing(1, 1))[2:])

    def test_versione_errata(self) -> None:
        with self.assertRaises(ErroreProtocollo):
            decodifica(struct.pack("<2sBBQ", MAGIA, 99, 4, 1) + struct.pack("<q", 1))

    def test_tipo_sconosciuto(self) -> None:
        with self.assertRaises(ErroreProtocollo):
            decodifica(struct.pack("<2sBBQ", MAGIA, 1, 200, 1))

    def test_mano_troncata(self) -> None:
        dati = codifica_mano(MessaggioMano(1, 1, 2, 3, True, True, np.zeros((20, 7), dtype=np.float32)))
        with self.assertRaises(ErroreProtocollo):
            decodifica(dati[:-4])

    def test_frame_senza_immagine(self) -> None:
        with self.assertRaises(ErroreProtocollo):
            decodifica(codifica_frame(MessaggioFrame(1, 1, b"")))

    def test_ricevuta_di_un_tipo_che_non_la_prevede(self) -> None:
        with self.assertRaises(ErroreProtocollo):
            codifica_ricevuta(MessaggioRicevuta(1, Tipo.PING, 1, 2, 3))
        falsa = struct.pack("<2sBBQ", MAGIA, 1, Tipo.RICEVUTA, 1) + struct.pack("<Bqqq", Tipo.FRAME, 1, 2, 3)
        with self.assertRaises(ErroreProtocollo):
            decodifica(falsa)

    def test_ricevuta_troncata(self) -> None:
        dati = codifica_ricevuta(MessaggioRicevuta(1, Tipo.MANO, 1, 2, 3))
        with self.assertRaises(ErroreProtocollo):
            decodifica(dati[:-1])


class TestDimensioniJpeg(unittest.TestCase):
    def test_jpeg_vero(self) -> None:
        ok, dati = cv2.imencode(".jpg", np.zeros((480, 640, 3), dtype=np.uint8))
        self.assertTrue(ok)
        self.assertEqual(dimensioni_jpeg(dati.tobytes()), (640, 480))

    def test_intestazione_falsa_enorme_viene_riconosciuta(self) -> None:
        # pochi byte che dichiarano un'immagine 4000x3000: va scartata senza decodificarla
        falso = b"\xff\xd8\xff\xc0" + struct.pack(">HBHHB", 11, 8, 3000, 4000, 3) + b"\x00" * 9
        larghezza, altezza = dimensioni_jpeg(falso)
        self.assertEqual((larghezza, altezza), (4000, 3000))
        self.assertGreater(larghezza * altezza, MAX_PIXEL_IMMAGINE)

    def test_dati_che_non_sono_jpeg(self) -> None:
        for dati in (b"", b"ciao", b"\xff\xd8", b"\xff\xd8\xff\xda\x00\x02", b"\x89PNG\r\n\x1a\n" + b"\x00" * 20):
            with self.subTest(dati=dati[:8]):
                self.assertIsNone(dimensioni_jpeg(dati))


if __name__ == "__main__":
    unittest.main()
