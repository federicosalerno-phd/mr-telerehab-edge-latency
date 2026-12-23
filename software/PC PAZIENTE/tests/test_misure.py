"""Controlli di misure_paziente.py: formule dei tempi, abbinamento delle ricevute, riepilogo."""

from __future__ import annotations

import unittest

import numpy as np

from misure_paziente import (
    InoltroFatto, RegistroInoltri, StatoPaziente, riga_frame, riga_messaggio, riga_ricevuta,
    scarto_dai_ping_veloci, tempi_pong, tempi_ricevuta,
)
from protocollo import MessaggioGiudizio, MessaggioMano, MessaggioPong, MessaggioRicevuta, Tipo
from sorgenti import FotoPronta

_MS = 1_000_000          # un millisecondo in nanosecondi
_OSSA = np.zeros((20, 7), dtype=np.float32)


class TestFormule(unittest.TestCase):
    def test_mano(self) -> None:
        # partito a 1 ms, al server da 50 a 63 ms (suo orologio), tornato a 15 ms, girato a 15,1 ms
        mano = MessaggioMano(5, 1 * _MS, 50 * _MS, 63 * _MS, True, True, _OSSA)
        riga = riga_messaggio(mano, 15 * _MS, 15 * _MS + 100_000)
        self.assertEqual((riga["totale_us"], riga["server_us"], riga["rete_us"], riga["inoltro_us"]),
                         (14_000.0, 13_000.0, 1_000.0, 100.0))
        self.assertEqual((riga["tipo"], riga["mano_presente"], riga["esercizio"]), ("mano", 1, ""))

    def test_giudizio_senza_visore(self) -> None:
        giudizio = MessaggioGiudizio(5, 1 * _MS, 50 * _MS, 81 * _MS, 2, 2, 1, 0.93, True)
        riga = riga_messaggio(giudizio, 33 * _MS, None)
        self.assertEqual((riga["totale_us"], riga["server_us"], riga["rete_us"]), (32_000.0, 31_000.0, 1_000.0))
        self.assertEqual((riga["t_inoltro_ns"], riga["inoltro_us"]), ("", ""))
        self.assertEqual((riga["esercizio"], riga["esito"], riga["confidenza"]), (2, 1, 0.93))

    def test_ricevuta(self) -> None:
        # visore (suo orologio): arrivo 100 ms, mostrato 108, invio 109,5 → dentro 9,5 ms
        # PC: t1 = 1 ms, inoltro 20 ms, ricevuta 30 ms → giro 10 ms → rete 0,5 ms (andata + ritorno)
        ricevuta = MessaggioRicevuta(5, Tipo.MANO, 100 * _MS, 108 * _MS, 109 * _MS + 500_000)
        inoltro = InoltroFatto(t1_ns=1 * _MS, t_inoltro_ns=20 * _MS)
        tempi = tempi_ricevuta(ricevuta, inoltro, 30 * _MS)
        self.assertAlmostEqual(tempi.giro_us, 10_000.0)
        self.assertAlmostEqual(tempi.dentro_visore_us, 9_500.0)
        self.assertAlmostEqual(tempi.rete_visore_us, 500.0)
        self.assertAlmostEqual(tempi.mostrato_us or 0.0, 8_000.0)
        self.assertAlmostEqual(tempi.stima_arrivo_us, 19_250.0)          # 19 ms + metà di 0,5 ms
        self.assertAlmostEqual(tempi.stima_mostrato_us or 0.0, 27_250.0)
        riga = riga_ricevuta(ricevuta, inoltro, 30 * _MS, tempi)
        self.assertEqual((riga["tipo"], riga["rete_visore_us"]), ("mano", 500.0))

    def test_ricevuta_senza_mostrato(self) -> None:
        ricevuta = MessaggioRicevuta(5, Tipo.GIUDIZIO, 100 * _MS, 0, 100 * _MS)
        tempi = tempi_ricevuta(ricevuta, InoltroFatto(1 * _MS, 20 * _MS), 21 * _MS)
        self.assertIsNone(tempi.mostrato_us)
        self.assertIsNone(tempi.stima_mostrato_us)
        self.assertEqual(riga_ricevuta(ricevuta, InoltroFatto(1 * _MS, 20 * _MS), 21 * _MS, tempi)["mostrato_us"], "")

    def test_pong_alla_ntp(self) -> None:
        # server avanti di 5 µs, 100 ns per tratto, 50 ns dentro il server
        pong = MessaggioPong(0, t_a_ns=0, t_b_ns=5_100, t_c_ns=5_150)
        rtt_us, scarto_us = tempi_pong(pong, t_d_ns=250)
        self.assertAlmostEqual(rtt_us, 0.2)
        self.assertAlmostEqual(scarto_us, 5.0)

    def test_scarto_solo_dai_ping_veloci(self) -> None:
        rtt = [10.0, 10.0] + [100.0] * 18
        scarto = [5.0, 5.0] + [50.0] * 18
        self.assertEqual(scarto_dai_ping_veloci(rtt, scarto), 5.0)
        self.assertIsNone(scarto_dai_ping_veloci([], []))

    def test_riga_frame(self) -> None:
        riga = riga_frame(FotoPronta(3, 10 * _MS, 11 * _MS, b"12345"), 11 * _MS + 200_000)
        self.assertEqual((riga["jpeg_byte"], riga["compressione_us"], riga["attesa_invio_us"]), (5, 1_000.0, 200.0))


class TestRegistroInoltri(unittest.TestCase):
    def test_abbina_una_volta_sola_e_dimentica_i_vecchi(self) -> None:
        registro = RegistroInoltri(massimo=2)
        for frame_id in (1, 2, 3):
            registro.ricorda(Tipo.MANO, frame_id, frame_id, 10 * frame_id)
        self.assertIsNone(registro.trova(Tipo.MANO, 1))                  # il più vecchio è stato dimenticato
        self.assertEqual(registro.trova(Tipo.MANO, 3), InoltroFatto(3, 30))
        self.assertIsNone(registro.trova(Tipo.MANO, 3))                  # una ricevuta doppia non si abbina
        self.assertIsNone(registro.trova(Tipo.GIUDIZIO, 2))              # stesso frame, altro flusso


class TestStato(unittest.TestCase):
    def test_riepilogo(self) -> None:
        stato = StatoPaziente()
        for numero in range(31):                                        # 31 invii a 30 immagini/s
            t1_ns = numero * _MS * 100 // 3
            stato.registra_invio(FotoPronta(numero, t1_ns - _MS, t1_ns - 500_000, b"x"), t1_ns)
            stato.registra_messaggio(MessaggioMano(numero, t1_ns, 0, 13 * _MS, numero % 2 == 0, True, _OSSA),
                                     t1_ns + 14 * _MS, t1_ns + 14 * _MS + 80_000)
        riepilogo = stato.riepilogo(frame_scartati_coda=0, inoltri=None)
        self.assertEqual(riepilogo["frame_inviati"], 31)
        self.assertAlmostEqual(riepilogo["fps_invio"], 30.0, places=1)
        self.assertEqual(riepilogo["mani_ricevute"], 31)
        self.assertEqual(riepilogo["mani_presenti_percento"], 51.6)
        self.assertEqual(riepilogo["tempi_us"]["mano_rete_us"]["mediana"], 1_000.0)
        self.assertEqual(riepilogo["tempi_us"]["inoltro_us"]["mediana"], 80.0)
        self.assertIsNone(riepilogo["scarto_orologi_ping_veloci_us"])

    def test_ricevute_con_tempi_negativi_contate_come_anomale(self) -> None:
        stato = StatoPaziente()
        # il visore dichiara 5 ms al suo interno, ma tra inoltro e ricevuta sono passati solo 2 ms
        ricevuta = MessaggioRicevuta(1, Tipo.MANO, 100 * _MS, 0, 105 * _MS)
        stato.registra_ricevuta(Tipo.MANO, tempi_ricevuta(ricevuta, InoltroFatto(0, 10 * _MS), 12 * _MS))
        riepilogo = stato.riepilogo(frame_scartati_coda=0, inoltri=None)
        self.assertEqual((riepilogo["ricevute"]["mano"], riepilogo["ricevute"]["anomale"]), (1, 1))


if __name__ == "__main__":
    unittest.main()
