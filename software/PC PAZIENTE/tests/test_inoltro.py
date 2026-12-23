"""Controlli di inoltro_visore.py: byte identici alla porta giusta, ricevute, porte chiuse, pacchetti strani."""

from __future__ import annotations

import queue
import socket
import time
import unittest

import numpy as np

from inoltro_visore import IndirizziVisore, InoltroVisore
from orologio import OrologioPreciso
from protocollo import (
    MessaggioGiudizio, MessaggioMano, MessaggioRicevuta, Tipo, codifica_giudizio, codifica_mano,
    codifica_ricevuta,
)

_MANO = codifica_mano(MessaggioMano(7, 1, 2, 3, True, True, np.zeros((20, 7), dtype=np.float32)))
_GIUDIZIO = codifica_giudizio(MessaggioGiudizio(7, 1, 2, 4, 0, 0, 1, 0.9, True))
_RICEVUTA = codifica_ricevuta(MessaggioRicevuta(7, Tipo.MANO, 10, 20, 30))


def _porta_libera() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as presa:
        presa.bind(("127.0.0.1", 0))
        return int(presa.getsockname()[1])


class TestInoltro(unittest.TestCase):
    def setUp(self) -> None:
        self.visore: dict[Tipo, socket.socket] = {}
        for tipo in (Tipo.MANO, Tipo.GIUDIZIO):
            presa = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            presa.bind(("127.0.0.1", 0))
            presa.settimeout(2.0)
            self.visore[tipo] = presa
        self.ricevute: queue.Queue[tuple[int, bytes]] = queue.Queue()
        self.inoltro = self._nuovo_inoltro(self._porta(Tipo.MANO), self._porta(Tipo.GIUDIZIO))

    def tearDown(self) -> None:
        self.inoltro.chiudi()
        for presa in self.visore.values():
            presa.close()

    def _porta(self, tipo: Tipo) -> int:
        return int(self.visore[tipo].getsockname()[1])

    def _nuovo_inoltro(self, porta_mano: int, porta_giudizio: int) -> InoltroVisore:
        inoltro = InoltroVisore(IndirizziVisore("127.0.0.1", porta_mano, porta_giudizio, 0), OrologioPreciso())
        inoltro.avvia(lambda t_ns, dati: self.ricevute.put((t_ns, dati)))
        return inoltro

    def _manda_e_ricevi_ricevuta(self) -> None:
        """Il PC gira una MANO, il visore risponde: la ricevuta deve arrivare."""
        self.inoltro.inoltra(Tipo.MANO, _MANO)
        _, mittente = self.visore[Tipo.MANO].recvfrom(4096)
        self.visore[Tipo.MANO].sendto(_RICEVUTA, mittente)
        self.assertEqual(self.ricevute.get(timeout=2.0)[1], _RICEVUTA)

    def test_byte_identici_alla_porta_giusta(self) -> None:
        self.assertIsNotNone(self.inoltro.inoltra(Tipo.MANO, _MANO))
        self.assertIsNotNone(self.inoltro.inoltra(Tipo.GIUDIZIO, _GIUDIZIO))
        dati, mittente = self.visore[Tipo.MANO].recvfrom(4096)
        self.assertEqual(dati, _MANO)
        self.assertEqual(mittente[1], self.inoltro.porta_locale)
        self.assertEqual(self.visore[Tipo.GIUDIZIO].recvfrom(4096)[0], _GIUDIZIO)
        self.assertEqual(self.inoltro.contatori()["mano"], 1)

    def test_la_ricevuta_torna_al_pc_dopo_l_inoltro(self) -> None:
        t_inoltro_ns = self.inoltro.inoltra(Tipo.MANO, _MANO)
        _, mittente = self.visore[Tipo.MANO].recvfrom(4096)
        self.visore[Tipo.MANO].sendto(_RICEVUTA, mittente)
        t_ricevuta_ns, dati = self.ricevute.get(timeout=2.0)
        self.assertEqual(dati, _RICEVUTA)
        self.assertGreater(t_ricevuta_ns, t_inoltro_ns or 0)

    def test_porta_del_visore_chiusa_non_ferma_le_ricevute(self) -> None:
        # Su Windows un invio verso una porta chiusa fa fallire il recvfrom successivo
        # (ConnectionResetError): il thread delle ricevute deve sopravvivere.
        self.inoltro.chiudi()
        self.inoltro = self._nuovo_inoltro(_porta_libera(), self._porta(Tipo.GIUDIZIO))
        for _ in range(3):
            self.inoltro.inoltra(Tipo.MANO, _MANO)
        time.sleep(0.3)
        self.inoltro.inoltra(Tipo.GIUDIZIO, _GIUDIZIO)
        _, mittente = self.visore[Tipo.GIUDIZIO].recvfrom(4096)
        ricevuta = codifica_ricevuta(MessaggioRicevuta(7, Tipo.GIUDIZIO, 10, 0, 30))
        self.visore[Tipo.GIUDIZIO].sendto(ricevuta, mittente)
        self.assertEqual(self.ricevute.get(timeout=2.0)[1], ricevuta)

    def test_pacchetto_grande_non_ferma_le_ricevute(self) -> None:
        self.inoltro.inoltra(Tipo.MANO, _MANO)
        _, mittente = self.visore[Tipo.MANO].recvfrom(4096)
        self.visore[Tipo.MANO].sendto(b"x" * 3000, mittente)              # più di un buffer piccolo
        self.assertEqual(len(self.ricevute.get(timeout=2.0)[1]), 3000)
        self._manda_e_ricevi_ricevuta()

    def test_pacchetti_estranei_ignorati(self) -> None:
        estraneo = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            estraneo.bind(("127.0.0.2", 0))
        except OSError:
            estraneo.close()
            self.skipTest("127.0.0.2 non disponibile su questo PC")
        with estraneo:
            estraneo.sendto(_RICEVUTA, ("127.0.0.1", self.inoltro.porta_locale))
            self._manda_e_ricevi_ricevuta()             # arriva solo quella del visore vero
        self.assertEqual(self.inoltro.contatori()["pacchetti_estranei"], 1)
        self.assertTrue(self.ricevute.empty())

    def test_errore_nel_gestore_non_ferma_le_ricevute(self) -> None:
        self.inoltro.chiudi()
        chiamate: list[bytes] = []

        def gestore_difettoso(_t_ns: int, dati: bytes) -> None:
            chiamate.append(dati)
            if len(chiamate) == 1:
                raise ValueError("errore di prova")
            self.ricevute.put((0, dati))

        self.inoltro = InoltroVisore(
            IndirizziVisore("127.0.0.1", self._porta(Tipo.MANO), self._porta(Tipo.GIUDIZIO), 0), OrologioPreciso())
        self.inoltro.avvia(gestore_difettoso)
        with self.assertLogs("pc_paziente", level="ERROR"):
            self.inoltro.inoltra(Tipo.MANO, _MANO)
            _, mittente = self.visore[Tipo.MANO].recvfrom(4096)
            self.visore[Tipo.MANO].sendto(_RICEVUTA, mittente)          # la prima fa fallire il gestore
            self.visore[Tipo.MANO].sendto(_RICEVUTA, mittente)          # la seconda deve arrivare
            self.assertEqual(self.ricevute.get(timeout=2.0)[1], _RICEVUTA)

    def test_invio_impossibile_non_blocca(self) -> None:
        troppo_grande = b"x" * 70_000            # oltre il massimo di un pacchetto UDP (65 507 byte)
        self.assertIsNone(self.inoltro.inoltra(Tipo.MANO, troppo_grande))
        self.assertEqual(self.inoltro.contatori()["errori_invio"], 1)
        self.assertIsNotNone(self.inoltro.inoltra(Tipo.MANO, _MANO))     # e poi si continua

    def test_porta_locale_occupata_spiegata(self) -> None:
        with self.assertRaisesRegex(OSError, "già in uso"):
            InoltroVisore(IndirizziVisore("127.0.0.1", 1, 2, self.inoltro.porta_locale), OrologioPreciso())


if __name__ == "__main__":
    unittest.main()
