"""Controlli di finto_gateway.py: byte girati identici, catture scritte, prove di collegamento ignorate."""

from __future__ import annotations

import asyncio
import tempfile
import unittest
from pathlib import Path

from finto_gateway import ConfigFintoGateway, FintoGateway
from flussi_tcp import TabellaFlussi
from leggi_pcap import Cattura
from orologio import OrologioPreciso
from pacchetti_tcp import LettoreTcp


async def _eco(lettore: asyncio.StreamReader, scrittore: asyncio.StreamWriter) -> None:
    """Server che rimanda indietro tutto quello che riceve."""
    while True:
        dati = await lettore.read(65536)
        if not dati:
            break
        scrittore.write(dati)
        await scrittore.drain()
    scrittore.close()


class TestFintoGateway(unittest.IsolatedAsyncioTestCase):
    async def test_prova_di_collegamento_e_connessione_vera(self) -> None:
        with tempfile.TemporaryDirectory() as cartella:
            eco = await asyncio.start_server(_eco, "127.0.0.1", 0)
            porta_eco = eco.sockets[0].getsockname()[1]
            gateway = FintoGateway(ConfigFintoGateway(Path(cartella), porta_ascolto=0, porta_server=porta_eco),
                                   OrologioPreciso())
            ascolto = await asyncio.start_server(gateway.gestisci, "127.0.0.1", 0)
            porta = ascolto.sockets[0].getsockname()[1]
            try:
                # 1) una prova di collegamento: si apre e si chiude senza dire niente
                _, scrittore = await asyncio.open_connection("127.0.0.1", porta)
                scrittore.close()
                for _ in range(500):                     # aspetta che il finto gateway l'abbia chiusa
                    if gateway.connessioni == 1 and not gateway.aperte:
                        break
                    await asyncio.sleep(0.01)
                self.assertEqual((gateway.connessioni, gateway.aperte), (1, 0))
                self.assertFalse(gateway.connessione_finita.is_set())
                # 2) una connessione vera: i byte tornano identici
                messaggio = bytes(range(256)) * 40
                lettore, scrittore = await asyncio.open_connection("127.0.0.1", porta)
                scrittore.write(messaggio)
                await scrittore.drain()
                ricevuti = await asyncio.wait_for(lettore.readexactly(len(messaggio)), 5)
                scrittore.close()
                await asyncio.wait_for(gateway.connessione_finita.wait(), 5)
                await gateway.aspetta_connessioni()
            finally:
                ascolto.close()
                eco.close()
                gateway.chiudi()
            self.assertEqual(ricevuti, messaggio)
            self.assertEqual((gateway.connessioni, gateway.byte_verso_server), (2, len(messaggio)))
            for nome in ("lato_paziente.pcap", "lato_server.pcap"):
                with self.subTest(cattura=nome):
                    lettore_tcp = LettoreTcp(porta_eco)
                    tabella = TabellaFlussi()
                    tabella.aggiungi_tutti(s for s in map(lettore_tcp.segmento, Cattura(Path(cartella) / nome).pacchetti())
                                           if s is not None)
                    verso_server = [f for f in tabella.flussi if f.verso.porta_destinazione == porta_eco and not f.vuoto]
                    self.assertEqual([f.byte(0, f.lunghezza) for f in verso_server], [messaggio])


if __name__ == "__main__":
    unittest.main()
