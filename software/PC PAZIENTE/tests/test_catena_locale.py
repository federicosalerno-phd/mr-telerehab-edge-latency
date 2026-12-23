"""Prova completa in locale, senza modelli: server finto + programma del PC paziente + finto visore.

Il server finto risponde come il SERVER IA (MANO e GIUDIZIO per ogni immagine,
PONG per ogni PING), ma subito e senza MediaPipe né LSTM: così la prova dura
pochi secondi e si può fare anche sul PC paziente.

Qui i PING viaggiano sulla connessione principale (porta_orologio=0, come prima
del 03/11); la connessione a parte dell'orologio è provata in test_ping_orologio.py.
"""

from __future__ import annotations

import asyncio
import csv
import json
import socket
import tempfile
import threading
import time
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

import numpy as np
from websockets.asyncio.server import ServerConnection, serve
from websockets.exceptions import ConnectionClosed

import pc_paziente
from config import ConfigPaziente
from finto_visore import FintoVisore
from orologio import OrologioPreciso
from pc_paziente import _connetti, esegui
from protocollo import (
    MessaggioFrame, MessaggioGiudizio, MessaggioMano, MessaggioPing, MessaggioPong, Tipo, codifica_giudizio,
    codifica_mano, codifica_ping, codifica_pong, decodifica,
)

_OSSA = np.zeros((20, 7), dtype=np.float32)


class ServerFinto:
    """Risponde come il SERVER IA, ma subito; con 'chiudi_dopo' chiude la connessione dopo N immagini."""

    def __init__(self, chiudi_dopo: int | None = None) -> None:
        self.orologio = OrologioPreciso()
        self.frame = 0
        self.ping = 0                          # PING arrivati sulla connessione principale
        self.porte_pc: list[int] = []          # da quale porta TCP si è collegato il PC, connessione per connessione
        self._chiudi_dopo = chiudi_dopo

    async def gestisci(self, connessione: ServerConnection) -> None:
        self.porte_pc.append(connessione.remote_address[1])
        try:
            async for dati in connessione:
                t4_ns = self.orologio.ora_ns()
                assert isinstance(dati, bytes)
                messaggio = decodifica(dati)
                if isinstance(messaggio, MessaggioFrame):
                    self.frame += 1
                    await connessione.send(codifica_mano(MessaggioMano(
                        messaggio.frame_id, messaggio.t1_ns, t4_ns, self.orologio.ora_ns(), True, True, _OSSA)))
                    await connessione.send(codifica_giudizio(MessaggioGiudizio(
                        messaggio.frame_id, messaggio.t1_ns, t4_ns, self.orologio.ora_ns(), 0, 0, 1, 0.9, True)))
                    if self._chiudi_dopo is not None and self.frame >= self._chiudi_dopo:
                        await connessione.close(1013, "prova: server occupato")
                        return
                elif isinstance(messaggio, MessaggioPing):
                    self.ping += 1
                    await connessione.send(codifica_pong(MessaggioPong(
                        messaggio.seq, messaggio.t_a_ns, t4_ns, self.orologio.ora_ns())))
        except ConnectionClosed:
            pass


class TestCatenaLocale(unittest.IsolatedAsyncioTestCase):
    async def _catena(self, server_finto: ServerFinto, cartella: str,
                      secondi: float) -> tuple[dict[str, Any], FintoVisore]:
        """Server finto + finto visore + esegui(): restituisce il riepilogo e il finto visore."""
        visore = FintoVisore("127.0.0.1", 0, 0, 0.0, True, OrologioPreciso())
        fermo = threading.Event()
        thread = threading.Thread(target=visore.gira, args=(fermo,), daemon=True)
        thread.start()
        try:
            async with serve(server_finto.gestisci, "127.0.0.1", 0, compression=None, ping_interval=None) as server:
                porta = next(iter(server.sockets)).getsockname()[1]
                porta_mano, porta_giudizio = visore.porte
                cfg = ConfigPaziente(
                    server=f"ws://127.0.0.1:{porta}/paziente", sorgente="sintetica", secondi=secondi,
                    visore="127.0.0.1", porta_mano=porta_mano, porta_giudizio=porta_giudizio,
                    porta_locale=0, porta_orologio=0, nome_prova="test", cartella_misure=Path(cartella),
                    attesa_connessione_s=5.0)
                riepilogo = await esegui(cfg)
        finally:
            fermo.set()
            await asyncio.to_thread(thread.join, 2.0)
            visore.chiudi()
        return riepilogo, visore

    async def test_prova_di_due_secondi(self) -> None:
        with tempfile.TemporaryDirectory() as cartella:
            server_finto = ServerFinto()
            riepilogo, visore = await self._catena(server_finto, cartella, 2.0)

            inviati = riepilogo["frame_inviati"]
            self.assertEqual(riepilogo["motivo_fine"], "durata")
            self.assertGreaterEqual(inviati, 50)                          # ~60 in 2 s
            self.assertEqual(riepilogo["frame_scartati_coda"], 0)
            self.assertEqual(server_finto.frame, inviati)
            self.assertEqual(riepilogo["mani_ricevute"], inviati)
            self.assertEqual(riepilogo["giudizi_ricevuti"], inviati)
            self.assertEqual(riepilogo["inoltri"]["mano"], inviati)
            self.assertEqual(visore.ricevuti[Tipo.MANO], inviati)
            self.assertEqual(riepilogo["ricevute"]["mano"], inviati)
            self.assertEqual(riepilogo["ricevute"]["giudizio"], inviati)
            self.assertEqual((riepilogo["ricevute"]["non_abbinate"], riepilogo["ricevute"]["anomale"]), (0, 0))
            self.assertLess(riepilogo["tempi_us"]["visore_rete_mano_us"]["mediana"], 5_000)
            self.assertGreater(riepilogo["tempi_us"]["ping_rtt_us"]["n"], 0)
            self.assertGreater(riepilogo["ping"]["ping_inviati"], 0)
            self.assertGreaterEqual(server_finto.ping, riepilogo["ping"]["ping_inviati"])     # tutti in banda
            self.assertEqual((riepilogo["ping"]["connessione"], riepilogo["ping"]["ricadute"]), ("principale", 0))

            cartella_prova = next(Path(cartella).glob("test_paziente_*"))
            with (cartella_prova / "paziente_frame.csv").open(encoding="utf-8") as file:
                self.assertEqual(len(list(csv.DictReader(file))), inviati)
            with (cartella_prova / "paziente_ricevute.csv").open(encoding="utf-8") as file:
                self.assertEqual(len(list(csv.DictReader(file))), 2 * inviati)
            info = json.loads((cartella_prova / "run_info.json").read_text(encoding="utf-8"))
            self.assertEqual(info["riepilogo"]["frame_inviati"], inviati)
            self.assertEqual(info["config"]["sorgente"], "sintetica")

    async def test_il_server_chiude_prima_del_tempo(self) -> None:
        with tempfile.TemporaryDirectory() as cartella:
            riepilogo, _ = await self._catena(ServerFinto(chiudi_dopo=10), cartella, 30.0)
            self.assertEqual(riepilogo["motivo_fine"], "server")
            self.assertLess(riepilogo["durata_s"], 10.0)                  # non aspetta i 30 s
            self.assertGreaterEqual(riepilogo["mani_ricevute"], 10)
            info = json.loads(next(Path(cartella).glob("test_paziente_*/run_info.json")).read_text(encoding="utf-8"))
            self.assertEqual(info["riepilogo"]["motivo_fine"], "server")


def _porta_libera() -> int:
    """Una porta TCP libera in questo momento (la sceglie il sistema)."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as prova:
        prova.bind(("0.0.0.0", 0))
        return prova.getsockname()[1]


class TestPortaTcpFissa(unittest.IsolatedAsyncioTestCase):
    """--porta-tcp-locale: il PC parte sempre dalla stessa porta TCP (per riconoscere il flusso sul gateway)."""

    async def test_prove_di_fila_dalla_stessa_porta(self) -> None:
        """Come nella giornata col gateway: ogni prova riparte subito dalla stessa porta.

        Con la chiusura normale di WebSocket la seconda restava appesa (TIME_WAIT sul server): il test
        lo ripete tre volte perché il difetto si vedeva una prova sì e una no.
        """
        porta_pc = _porta_libera()
        server_finto = ServerFinto()
        nomi = ("prima", "seconda", "terza")
        with tempfile.TemporaryDirectory() as cartella, \
                mock.patch.object(pc_paziente, "_ATTESA_PORTA_FERMA_S", 0.0):    # se si bloccasse: errore subito
            async with serve(server_finto.gestisci, "127.0.0.1", 0, compression=None, ping_interval=None) as server:
                porta = next(iter(server.sockets)).getsockname()[1]
                for nome in nomi:
                    cfg = ConfigPaziente(
                        server=f"ws://127.0.0.1:{porta}/paziente", sorgente="sintetica", secondi=1.0,
                        porta_tcp_locale=porta_pc, porta_orologio=0, nome_prova=nome, cartella_misure=Path(cartella),
                        attesa_connessione_s=0.0)
                    inizio = time.monotonic()
                    riepilogo = await esegui(cfg)
                    self.assertEqual(riepilogo["motivo_fine"], "durata")
                    self.assertLess(time.monotonic() - inizio, 4.0)            # niente attese di collegamento
                    self.assertEqual(riepilogo["mani_ricevute"], riepilogo["frame_inviati"])   # il reset non perde niente
            self.assertEqual(server_finto.porte_pc, [porta_pc] * len(nomi))
            for nome in nomi:
                info = json.loads(next(Path(cartella).glob(f"{nome}_paziente_*/run_info.json"))
                                  .read_text(encoding="utf-8"))
                self.assertEqual((info["porta_tcp_pc"], info["config"]["porta_tcp_locale"]), (porta_pc, porta_pc))

    async def test_porta_scelta_da_windows_registrata(self) -> None:
        with tempfile.TemporaryDirectory() as cartella:
            server_finto = ServerFinto()
            await self._una_prova(server_finto, cartella)
            info = json.loads(next(Path(cartella).glob("test_paziente_*/run_info.json")).read_text(encoding="utf-8"))
            self.assertEqual(info["porta_tcp_pc"], server_finto.porte_pc[0])
            self.assertEqual(info["config"]["porta_tcp_locale"], 0)

    async def _una_prova(self, server_finto: ServerFinto, cartella: str) -> None:
        async with serve(server_finto.gestisci, "127.0.0.1", 0, compression=None, ping_interval=None) as server:
            porta = next(iter(server.sockets)).getsockname()[1]
            await esegui(ConfigPaziente(server=f"ws://127.0.0.1:{porta}/paziente", sorgente="sintetica",
                                        secondi=0.5, porta_orologio=0, nome_prova="test",
                                        cartella_misure=Path(cartella), attesa_connessione_s=0.0))

    def test_socket_della_porta_fissa(self) -> None:
        presa = pc_paziente._presa_con_porta_fissa(_porta_libera())
        try:
            self.assertTrue(presa.getsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY))    # niente Nagle
            linger = presa.getsockopt(socket.SOL_SOCKET, socket.SO_LINGER, len(pc_paziente._LINGER_ZERO))
            self.assertEqual(linger, pc_paziente._LINGER_ZERO)                           # chiusura con reset
        finally:
            presa.close()

    async def test_porta_occupata_spiegata_subito(self) -> None:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as occupante:
            occupante.bind(("0.0.0.0", 0))
            occupante.listen()
            inizio = time.monotonic()
            with self.assertRaisesRegex(pc_paziente.PortaNonUtilizzabile, "già in uso"):
                await _connetti("ws://127.0.0.1:9/paziente", 5.0, occupante.getsockname()[1])
            self.assertLess(time.monotonic() - inizio, 1.0)                   # non riprova: non servirebbe

    async def test_programma_chiuso_male_la_porta_resta_usabile(self) -> None:
        """Come un pc_paziente ucciso: il socket si chiude senza saluto, e la prova dopo riparte subito."""
        porta_pc = _porta_libera()
        server_finto = ServerFinto()
        async with serve(server_finto.gestisci, "127.0.0.1", 0, compression=None, ping_interval=None) as server:
            url = f"ws://127.0.0.1:{next(iter(server.sockets)).getsockname()[1]}/paziente"
            for seq in range(3):
                ws, presa = await _connetti(url, 0.0, porta_pc)
                self.assertIsNotNone(presa)
                self.assertTrue(ws.transport.get_extra_info("socket").getsockopt(socket.IPPROTO_TCP,
                                                                                 socket.TCP_NODELAY))
                await ws.send(codifica_ping(MessaggioPing(seq, 0)))
                self.assertIsInstance(decodifica(await ws.recv()), MessaggioPong)
                presa.close()                      # quello che fa Windows con un processo ucciso
                await ws.wait_closed()
        self.assertEqual(server_finto.porte_pc, [porta_pc] * 3)

    async def test_server_che_non_risponde_dalla_porta_fissa(self) -> None:
        """Collegamento appeso (il server tiene ferma la connessione di prima): lo dice, poi si arrende."""
        async def appeso(url: str, porta: int) -> Any:
            raise TimeoutError

        with mock.patch.object(pc_paziente, "_collega_da_porta_fissa", appeso), \
                mock.patch.object(pc_paziente, "_ATTESA_PORTA_FERMA_S", 0.0), \
                self.assertLogs("pc_paziente", "WARNING") as registro, \
                self.assertRaisesRegex(ConnectionError, "il server non risponde"):
            await _connetti("ws://127.0.0.1:9/paziente", 0.5, 40000)
        self.assertIn("--porta-tcp-locale 40001", "\n".join(registro.output))


if __name__ == "__main__":
    unittest.main()
