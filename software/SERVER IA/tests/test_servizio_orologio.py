"""servizio_orologio.py: PING e PONG sulla connessione a parte (porta 8766), senza modelli.

C'è anche una prova di avvia() di server_ia.py con un ServerIA finto: le due porte
(immagini e orologio) si aprono insieme e l'orologio funziona senza /paziente.
"""

from __future__ import annotations

import asyncio
import socket
import unittest
from typing import Any
from unittest import mock

from websockets.asyncio.client import ClientConnection, connect
from websockets.asyncio.server import ServerConnection
from websockets.exceptions import ConnectionClosed

import servizio_orologio
from config import ConfigServer
from orologio import OrologioPreciso
from protocollo import (
    MessaggioFrame, MessaggioPing, MessaggioPong, codifica_frame, codifica_ping, codifica_pong, decodifica,
)
from servizio_orologio import PERCORSO_OROLOGIO, servizio_orologio as apri_orologio


def _porta_libera() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as prova:
        prova.bind(("127.0.0.1", 0))
        return prova.getsockname()[1]


async def _ping(ws: ClientConnection, orologio: OrologioPreciso, seq: int) -> tuple[MessaggioPong, int, int]:
    """Manda un PING e aspetta il PONG: (pong, t_a, t_d)."""
    t_a_ns = orologio.ora_ns()
    await ws.send(codifica_ping(MessaggioPing(seq, t_a_ns)))
    pong = decodifica(await asyncio.wait_for(ws.recv(), 5))
    t_d_ns = orologio.ora_ns()
    assert isinstance(pong, MessaggioPong)
    return pong, t_a_ns, t_d_ns


class TestServizioOrologio(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.orologio = OrologioPreciso()
        self.porta = _porta_libera()
        self._servizio = apri_orologio("127.0.0.1", self.porta, self.orologio)
        self.url = await self._servizio.__aenter__()

    async def asyncTearDown(self) -> None:
        await self._servizio.__aexit__(None, None, None)

    async def test_un_pong_per_ogni_ping_con_i_tempi_giusti(self) -> None:
        self.assertEqual(self.url, f"ws://127.0.0.1:{self.porta}{PERCORSO_OROLOGIO}")
        async with connect(self.url, compression=None, ping_interval=None) as ws:
            for seq in range(5):
                pong, t_a_ns, t_d_ns = await _ping(ws, self.orologio, seq)
                self.assertEqual((pong.seq, pong.t_a_ns), (seq, t_a_ns))          # rimandati tali e quali
                self.assertLessEqual(t_a_ns, pong.t_b_ns)                           # stesso orologio di sistema
                self.assertLessEqual(pong.t_b_ns, pong.t_c_ns)
                self.assertLessEqual(pong.t_c_ns, t_d_ns)

    async def test_spegne_nagle_sulla_connessione_accettata(self) -> None:
        """Come su /paziente (rete_tcp.py): su Windows le connessioni accettate nascono con Nagle acceso."""
        esiti: list[bool] = []
        originale = servizio_orologio.spegni_nagle

        def spia(trasporto: Any) -> bool:
            esiti.append(originale(trasporto))
            return esiti[-1]

        with mock.patch.object(servizio_orologio, "spegni_nagle", spia):
            async with connect(self.url, compression=None, ping_interval=None) as ws:
                await _ping(ws, self.orologio, 0)
        self.assertEqual(esiti, [True])

    async def test_percorso_sbagliato_rifiutato(self) -> None:
        url = f"ws://127.0.0.1:{self.porta}/paziente"
        with self.assertLogs("server_ia", "WARNING"):
            async with connect(url, compression=None, ping_interval=None) as ws:
                with self.assertRaises(ConnectionClosed):
                    await asyncio.wait_for(ws.recv(), 5)
                self.assertEqual(ws.close_code, 1008)

    async def test_messaggi_estranei_scartati_la_connessione_resta(self) -> None:
        async with connect(self.url, compression=None, ping_interval=None) as ws:
            with self.assertLogs("server_ia", "WARNING") as registro:
                await ws.send(b"spazzatura")
                await ws.send("testo")
                await ws.send(codifica_frame(MessaggioFrame(1, 2, b"\xff\xd8jpeg")))
                await ws.send(codifica_pong(MessaggioPong(1, 2, 3, 4)))
                pong, _, _ = await _ping(ws, self.orologio, 7)                   # risponde ancora
            self.assertEqual(pong.seq, 7)
            self.assertEqual(len(registro.output), 4)

    async def test_piu_pc_insieme(self) -> None:
        async with connect(self.url, compression=None, ping_interval=None) as primo, \
                connect(self.url, compression=None, ping_interval=None) as secondo:
            risposte = await asyncio.gather(_ping(primo, self.orologio, 1), _ping(secondo, self.orologio, 2))
        self.assertEqual([pong.seq for pong, _, _ in risposte], [1, 2])

    async def test_silenzio_chiude_la_connessione(self) -> None:
        with mock.patch.object(servizio_orologio, "SILENZIO_MAX_S", 0.2), self.assertLogs("server_ia", "WARNING"):
            async with connect(self.url, compression=None, ping_interval=None) as ws:
                with self.assertRaises(ConnectionClosed):
                    await asyncio.wait_for(ws.recv(), 5)
                self.assertEqual(ws.close_code, 1001)


class TestAperturaOrologio(unittest.IsolatedAsyncioTestCase):
    async def test_porta_zero_spento(self) -> None:
        with self.assertLogs("server_ia", "INFO"):
            async with apri_orologio("127.0.0.1", 0, OrologioPreciso()) as url:
                self.assertIsNone(url)

    async def test_porta_occupata_il_server_va_avanti(self) -> None:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as occupante:
            occupante.setsockopt(socket.SOL_SOCKET, getattr(socket, "SO_EXCLUSIVEADDRUSE", socket.SO_REUSEADDR), 1)
            occupante.bind(("127.0.0.1", 0))
            occupante.listen()
            with self.assertLogs("server_ia", "ERROR"):
                async with apri_orologio("127.0.0.1", occupante.getsockname()[1], OrologioPreciso()) as url:
                    self.assertIsNone(url)

    async def test_la_porta_si_libera_alla_fine(self) -> None:
        porta = _porta_libera()
        async with apri_orologio("127.0.0.1", porta, OrologioPreciso()) as url:
            self.assertIsNotNone(url)
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as prova:
            prova.bind(("127.0.0.1", porta))                  # riuscirebbe solo a porta chiusa


_NON_ANCORA = "non ancora impostato"


class _ServerIAFinto:
    """Al posto di ServerIA (niente MediaPipe né LSTM): su /paziente risponde ai PING come il vero."""

    ultimo: "_ServerIAFinto | None" = None

    def __init__(self, cfg: ConfigServer, orologio: OrologioPreciso) -> None:
        self._orologio = orologio
        self.sessione_finita = asyncio.Event()
        self.url_orologio: str | None = _NON_ANCORA       # avvia() lo imposta quando le porte sono aperte
        self.chiuso = False
        _ServerIAFinto.ultimo = self

    async def gestisci(self, connessione: ServerConnection) -> None:
        try:
            async for dati in connessione:
                t_b_ns = self._orologio.ora_ns()
                ping = decodifica(dati)                                     # type: ignore[arg-type]
                assert isinstance(ping, MessaggioPing)
                await connessione.send(codifica_pong(MessaggioPong(ping.seq, ping.t_a_ns, t_b_ns,
                                                                   self._orologio.ora_ns())))
        except ConnectionClosed:
            pass
        self.sessione_finita.set()

    def chiudi(self) -> None:
        self.chiuso = True


class TestAvviaConOrologio(unittest.IsolatedAsyncioTestCase):
    server_ia: Any = None

    @classmethod
    def setUpClass(cls) -> None:
        import server_ia                    # importa MediaPipe (qualche secondo): fuori dal ciclo asyncio

        cls.server_ia = server_ia

    def setUp(self) -> None:
        _ServerIAFinto.ultimo = None

    async def _server_pronto(self) -> _ServerIAFinto:
        """Aspetta che avvia() abbia aperto le porte (su Windows collegarsi a una porta chiusa costa 2 s)."""
        for _ in range(500):
            finto = _ServerIAFinto.ultimo
            if finto is not None and finto.url_orologio != _NON_ANCORA:
                return finto
            await asyncio.sleep(0.01)
        raise AssertionError("avvia() non ha aperto le porte")

    async def _collega(self, url: str) -> ClientConnection:
        return await connect(url, compression=None, ping_interval=None, open_timeout=5)

    async def test_due_porte_orologio_indipendente_da_paziente(self) -> None:
        server_ia = self.server_ia
        porta, porta_orologio = _porta_libera(), _porta_libera()
        cfg = ConfigServer(host="127.0.0.1", porta=porta, porta_orologio=porta_orologio, una_sessione=True)
        orologio = OrologioPreciso()
        with mock.patch.object(server_ia, "ServerIA", _ServerIAFinto):
            compito = asyncio.create_task(server_ia.avvia(cfg))
            try:
                finto = await self._server_pronto()
                self.assertEqual(finto.url_orologio, f"ws://127.0.0.1:{porta_orologio}{PERCORSO_OROLOGIO}")
                # l'orologio prima di /paziente: deve funzionare da solo
                orologio_ws = await self._collega(f"ws://127.0.0.1:{porta_orologio}{PERCORSO_OROLOGIO}")
                pong, _, _ = await _ping(orologio_ws, orologio, 0)
                self.assertEqual(pong.seq, 0)
                # il PING sulla connessione principale funziona ancora (PC vecchi, ricaduta)
                principale = await self._collega(f"ws://127.0.0.1:{porta}/paziente")
                self.assertEqual((await _ping(principale, orologio, 1))[0].seq, 1)
                self.assertEqual((await _ping(orologio_ws, orologio, 2))[0].seq, 2)
                await principale.close()                   # fine della sessione: con --una-sessione il server esce
                await asyncio.wait_for(compito, 10)
                self.assertTrue(finto.chiuso)
                with self.assertRaises(ConnectionClosed):  # e chiude anche la connessione dell'orologio
                    await asyncio.wait_for(orologio_ws.recv(), 5)
            finally:
                compito.cancel()
                await asyncio.gather(compito, return_exceptions=True)

    async def test_porta_orologio_zero(self) -> None:
        server_ia = self.server_ia
        porta = _porta_libera()
        cfg = ConfigServer(host="127.0.0.1", porta=porta, porta_orologio=0, una_sessione=True)
        with mock.patch.object(server_ia, "ServerIA", _ServerIAFinto):
            compito = asyncio.create_task(server_ia.avvia(cfg))
            try:
                finto = await self._server_pronto()
                self.assertIsNone(finto.url_orologio)
                principale = await self._collega(f"ws://127.0.0.1:{porta}/paziente")
                await principale.close()
                await asyncio.wait_for(compito, 10)
            finally:
                compito.cancel()
                await asyncio.gather(compito, return_exceptions=True)


if __name__ == "__main__":
    unittest.main()
