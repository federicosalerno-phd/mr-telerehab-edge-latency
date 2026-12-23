"""Controlli di finto_visore.py: ricevute corrette, ritardo simulato preciso, porte sbagliate."""

from __future__ import annotations

import socket
import threading
import time
import unittest

import numpy as np

from finto_visore import FintoVisore
from orologio import OrologioPreciso
from protocollo import (
    MessaggioGiudizio, MessaggioMano, MessaggioRicevuta, Tipo, codifica_giudizio, codifica_mano, decodifica,
)

_OSSA = np.zeros((20, 7), dtype=np.float32)


class TestFintoVisore(unittest.TestCase):
    def setUp(self) -> None:
        self.pc = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.pc.bind(("127.0.0.1", 0))
        self.pc.settimeout(2.0)

    def tearDown(self) -> None:
        self.pc.close()

    def _avvia(self, ritardo_s: float) -> tuple[FintoVisore, threading.Event, threading.Thread]:
        visore = FintoVisore("127.0.0.1", 0, 0, ritardo_s, True, OrologioPreciso())
        fermo = threading.Event()
        thread = threading.Thread(target=visore.gira, args=(fermo,), daemon=True)
        thread.start()
        return visore, fermo, thread

    def test_ritardo_simulato_preciso(self) -> None:
        visore, fermo, thread = self._avvia(0.005)
        ritardi_ms: list[float] = []
        try:
            for frame_id in range(20):
                mano = codifica_mano(MessaggioMano(frame_id, 1, 2, 3, True, True, _OSSA))
                self.pc.sendto(mano, ("127.0.0.1", visore.porte[0]))
                ricevuta = decodifica(self.pc.recvfrom(4096)[0])
                assert isinstance(ricevuta, MessaggioRicevuta)
                self.assertEqual((ricevuta.frame_id, ricevuta.tipo_ricevuto), (frame_id, Tipo.MANO))
                self.assertGreaterEqual(ricevuta.t_invio_ns, ricevuta.t_mostrato_ns)
                ritardi_ms.append((ricevuta.t_mostrato_ns - ricevuta.t_arrivo_ns) / 1e6)
        finally:
            fermo.set()
            thread.join(2.0)
            visore.chiudi()
        self.assertGreaterEqual(min(ritardi_ms), 5.0)
        self.assertLess(float(np.median(ritardi_ms)), 7.0)       # non i ~15 ms delle attese di select
        self.assertEqual(visore.riepilogo()["ricevute_inviate"], 20)

    def test_messaggio_sulla_porta_sbagliata_scartato(self) -> None:
        visore, fermo, thread = self._avvia(0.0)
        try:
            giudizio = codifica_giudizio(MessaggioGiudizio(1, 1, 2, 3, 0, 0, 1, 0.9, True))
            self.pc.sendto(giudizio, ("127.0.0.1", visore.porte[0]))      # sulla porta della MANO
            self.pc.sendto(b"spazzatura", ("127.0.0.1", visore.porte[1]))
            self.pc.sendto(giudizio, ("127.0.0.1", visore.porte[1]))      # questo è giusto
            ricevuta = decodifica(self.pc.recvfrom(4096)[0])
            assert isinstance(ricevuta, MessaggioRicevuta)
            self.assertEqual(ricevuta.tipo_ricevuto, Tipo.GIUDIZIO)
            time.sleep(0.1)                 # il tempo di leggere anche l'altra porta
        finally:
            fermo.set()
            thread.join(2.0)
            visore.chiudi()
        riepilogo = visore.riepilogo()
        self.assertEqual((riepilogo["giudizi_ricevuti"], riepilogo["messaggi_non_validi"]), (1, 2))


if __name__ == "__main__":
    unittest.main()
