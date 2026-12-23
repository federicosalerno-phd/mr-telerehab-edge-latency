"""ping_orologio.py: PING sulla connessione a parte dell'orologio e ricaduta sulla principale.

Server finti in locale (127.0.0.1, porte scelte dal sistema), come in test_catena_locale.py:
- un orologio finto che risponde ai PING come il SERVER IA, e che può chiudere o tacere;
- prove complete con esegui(): immagini sulla connessione principale, PING sull'altra.
"""

from __future__ import annotations

import asyncio
import csv
import json
import shutil
import socket
import tempfile
import time
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

import numpy as np
from websockets.asyncio.server import ServerConnection, serve
from websockets.exceptions import ConnectionClosed

import ping_orologio
import pc_paziente
from config import ConfigPaziente
from misure_paziente import FILE_PING, TABELLE
from orologio import OrologioPreciso
from pc_paziente import esegui
from ping_orologio import PRINCIPALE, SEPARATA, PingOrologio
from protocollo import (
    MessaggioFrame, MessaggioGiudizio, MessaggioMano, MessaggioPing, MessaggioPong, codifica_giudizio,
    codifica_mano, codifica_pong, decodifica,
)

_OSSA = np.zeros((20, 7), dtype=np.float32)
_INTERVALLO_VELOCE_S = 0.02


def _porta_libera() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as prova:
        prova.bind(("127.0.0.1", 0))
        return prova.getsockname()[1]


class OrologioFinto:
    """Risponde ai PING come servizio_orologio.py del SERVER IA; può chiudere o tacere dopo N PING."""

    def __init__(self, chiudi_dopo: int | None = None, tace_dopo: int | None = None,
                 spazzatura: bool = False) -> None:
        self.orologio = OrologioPreciso()
        self.ping = 0
        self.porte_pc: list[int] = []
        self.codici_chiusura: list[int | None] = []
        self._chiudi_dopo, self._tace_dopo, self._spazzatura = chiudi_dopo, tace_dopo, spazzatura

    async def gestisci(self, connessione: ServerConnection) -> None:
        self.porte_pc.append(connessione.remote_address[1])
        try:
            async for dati in connessione:
                t_b_ns = self.orologio.ora_ns()
                ping = decodifica(dati)                                     # type: ignore[arg-type]
                assert isinstance(ping, MessaggioPing)
                self.ping += 1
                if self._tace_dopo is not None and self.ping > self._tace_dopo:
                    continue
                if self._spazzatura:
                    await connessione.send(b"spazzatura")
                await connessione.send(codifica_pong(MessaggioPong(ping.seq, ping.t_a_ns, t_b_ns,
                                                                   self.orologio.ora_ns())))
                if self._chiudi_dopo is not None and self.ping >= self._chiudi_dopo:
                    await connessione.close(1011, "prova: orologio giù")
                    break
        except ConnectionClosed:
            pass
        self.codici_chiusura.append(connessione.close_code)


class PrincipaleFinta:
    """Al posto della connessione principale: tiene i PING spediti."""

    remote_address = ("127.0.0.1", 8765)
    local_address = ("127.0.0.1", 40000)

    def __init__(self) -> None:
        self.ping: list[MessaggioPing] = []

    async def send(self, dati: bytes) -> None:
        messaggio = decodifica(dati)
        assert isinstance(messaggio, MessaggioPing)
        self.ping.append(messaggio)


class TestPingOrologio(unittest.IsolatedAsyncioTestCase):
    """PingOrologio da solo, con PING ogni 20 ms per fare in fretta."""

    async def asyncSetUp(self) -> None:
        self.orologio = OrologioPreciso()
        self.pong: list[tuple[MessaggioPong, int]] = []
        self.principale = PrincipaleFinta()
        intervallo = mock.patch.object(ping_orologio, "INTERVALLO_PING_S", _INTERVALLO_VELOCE_S)
        intervallo.start()
        self.addCleanup(intervallo.stop)

    def _ping(self, url: str | None, porta: int = 8766) -> PingOrologio:
        return PingOrologio(self.orologio, url, porta, lambda pong, t_d: self.pong.append((pong, t_d)))

    async def _gira(self, ping: PingOrologio, secondi: float) -> None:
        compito = asyncio.create_task(ping.gira(self.principale))   # type: ignore[arg-type]
        await asyncio.sleep(secondi)
        compito.cancel()
        await ping.chiudi()
        await asyncio.gather(compito, return_exceptions=True)

    async def _con_orologio(self, finto: OrologioFinto, secondi: float) -> PingOrologio:
        async with serve(finto.gestisci, "127.0.0.1", 0, compression=None, ping_interval=None) as server:
            porta = next(iter(server.sockets)).getsockname()[1]
            ping = self._ping(f"ws://127.0.0.1:{porta}/orologio", porta)
            await self._gira(ping, secondi)
            await asyncio.sleep(0.05)                                   # il server finto registra la chiusura
        return ping

    async def test_ping_e_pong_sulla_connessione_separata(self) -> None:
        finto = OrologioFinto()
        ping = await self._con_orologio(finto, 0.3)
        self.assertEqual(self.principale.ping, [])                      # niente sulla principale
        self.assertGreaterEqual(len(self.pong), 5)
        self.assertEqual([pong.seq for pong, _ in self.pong], list(range(len(self.pong))))
        for pong, t_d_ns in self.pong:
            self.assertTrue(pong.t_a_ns <= pong.t_b_ns <= pong.t_c_ns <= t_d_ns)     # stesso orologio di sistema
        info = ping.info()
        self.assertEqual((info["connessione"], info["ricadute"], info["messaggi_non_validi"]), (SEPARATA, 0, 0))
        self.assertEqual(len(info["tratti"]), 1)
        self.assertEqual(info["tratti"][0]["porta_pc"], finto.porte_pc[0])     # porta scelta da Windows
        self.assertEqual(finto.codici_chiusura, [1000])                 # chiusa con il saluto WebSocket

    async def test_orologio_che_cade_durante_la_prova(self) -> None:
        with self.assertLogs("pc_paziente", "WARNING") as registro:
            ping = await self._con_orologio(OrologioFinto(chiudi_dopo=3), 0.4)
        self.assertIn("da qui i PING vanno sulla connessione principale", "\n".join(registro.output))
        info = ping.info()
        self.assertEqual((info["connessione"], info["ricadute"]), ("mista", 1))
        separata, principale = info["tratti"]
        self.assertEqual((separata["connessione"], separata["primo_seq"]), (SEPARATA, 0))
        self.assertIn(separata["ultimo_seq"], (2, 3))
        self.assertEqual((principale["connessione"], principale["primo_seq"]), (PRINCIPALE, separata["ultimo_seq"] + 1))
        self.assertEqual(self.principale.ping[0].seq, principale["primo_seq"])     # nessun numero perso
        self.assertGreater(len(self.principale.ping), 5)

    async def test_orologio_che_tace(self) -> None:
        """Connessione aperta ma senza risposte: dopo 5 PING senza PONG si ripiega sulla principale."""
        with self.assertLogs("pc_paziente", "WARNING") as registro:
            ping = await self._con_orologio(OrologioFinto(tace_dopo=2), 0.4)
        self.assertIn("Nessun PONG", "\n".join(registro.output))
        separata, principale = ping.info()["tratti"]
        self.assertEqual((separata["primo_seq"], separata["ultimo_seq"]), (0, 6))     # 2 risposte + 5 senza
        self.assertEqual(principale["primo_seq"], 7)
        self.assertEqual(ping.ricadute, 1)

    async def test_messaggi_estranei_contati(self) -> None:
        with self.assertLogs("pc_paziente", "WARNING"):
            ping = await self._con_orologio(OrologioFinto(spazzatura=True), 0.2)
        self.assertGreater(ping.non_validi, 0)
        self.assertLessEqual(abs(len(self.pong) - ping.non_validi), 1)  # ogni PONG arriva lo stesso
        self.assertEqual(ping.ricadute, 0)

    async def test_orologio_che_rifiuta_ricade_subito(self) -> None:
        async def rifiuta(connessione: ServerConnection, richiesta: Any) -> Any:
            return connessione.respond(404, "niente orologio qui\n")

        async with serve(OrologioFinto().gestisci, "127.0.0.1", 0, process_request=rifiuta) as server:
            porta = next(iter(server.sockets)).getsockname()[1]
            with self.assertLogs("pc_paziente", "WARNING") as registro:
                ping = self._ping(f"ws://127.0.0.1:{porta}/orologio", porta)
                await self._gira(ping, 0.2)
        self.assertIn("non aperta", "\n".join(registro.output))
        self.assertEqual(self.principale.ping[0].seq, 0)
        self.assertEqual(ping.info()["connessione"], PRINCIPALE)
        self.assertEqual(ping.ricadute, 0)                              # mai aperta: non è una ricaduta

    async def test_porta_chiusa_ricade(self) -> None:
        """Il caso del server vecchio, senza porta dell'orologio (su Windows il rifiuto arriva dopo ~2 s)."""
        porta = _porta_libera()
        with self.assertLogs("pc_paziente", "WARNING"):
            ping = self._ping(f"ws://127.0.0.1:{porta}/orologio", porta)
            await self._gira(ping, 3.5)
        self.assertEqual(ping.info()["connessione"], PRINCIPALE)
        self.assertGreater(len(self.principale.ping), 0)

    async def test_server_che_non_risponde_al_collegamento(self) -> None:
        """Come un firewall che scarta: si aspetta al massimo _ATTESA_APERTURA_S, poi principale."""
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as muto:
            muto.bind(("127.0.0.1", 0))
            muto.listen()                                              # accetta TCP ma non risponde mai
            with mock.patch.object(ping_orologio, "_ATTESA_APERTURA_S", 0.3), \
                    self.assertLogs("pc_paziente", "WARNING"):
                ping = self._ping(f"ws://127.0.0.1:{muto.getsockname()[1]}/orologio")
                await self._gira(ping, 0.6)
        self.assertEqual(ping.info()["connessione"], PRINCIPALE)
        self.assertEqual(self.principale.ping[0].seq, 0)

    async def test_senza_orologio(self) -> None:
        ping = self._ping(None, 0)
        await self._gira(ping, 0.1)
        await ping.chiudi()                                             # due volte: nessun problema
        info = ping.info()
        self.assertEqual((info["connessione"], info["porta_orologio"], info["url_orologio"]), (PRINCIPALE, 0, None))
        self.assertEqual(info["tratti"][0]["porta_server"], 8765)


class ServerFinto:
    """Connessione principale: MANO e GIUDIZIO per ogni immagine, PONG per i PING (contati)."""

    def __init__(self) -> None:
        self.orologio = OrologioPreciso()
        self.ping = 0
        self.porte_pc: list[int] = []

    async def gestisci(self, connessione: ServerConnection) -> None:
        self.porte_pc.append(connessione.remote_address[1])
        try:
            async for dati in connessione:
                t4_ns = self.orologio.ora_ns()
                messaggio = decodifica(dati)                                 # type: ignore[arg-type]
                if isinstance(messaggio, MessaggioFrame):
                    await connessione.send(codifica_mano(MessaggioMano(
                        messaggio.frame_id, messaggio.t1_ns, t4_ns, self.orologio.ora_ns(), True, True, _OSSA)))
                    await connessione.send(codifica_giudizio(MessaggioGiudizio(
                        messaggio.frame_id, messaggio.t1_ns, t4_ns, self.orologio.ora_ns(), 0, 0, 1, 0.9, True)))
                elif isinstance(messaggio, MessaggioPing):
                    self.ping += 1
                    await connessione.send(codifica_pong(MessaggioPong(
                        messaggio.seq, messaggio.t_a_ns, t4_ns, self.orologio.ora_ns())))
        except ConnectionClosed:
            pass


def _info(cartella: str, nome: str) -> dict[str, Any]:
    return json.loads(next(Path(cartella).glob(f"{nome}_paziente_*/run_info.json")).read_text(encoding="utf-8"))


def _righe_ping(cartella: str, nome: str) -> tuple[list[str], list[dict[str, str]]]:
    with next(Path(cartella).glob(f"{nome}_paziente_*/{FILE_PING}")).open(encoding="utf-8") as file:
        lettore = csv.DictReader(file)
        return list(lettore.fieldnames or []), list(lettore)


class TestProvaConOrologio(unittest.IsolatedAsyncioTestCase):
    """Prove complete con esegui(): server finto sulla principale, orologio finto a parte."""

    async def _prove(self, orologio_finto: OrologioFinto | None, nomi: tuple[str, ...], secondi: float,
                     porta_pc: int = 0, porta_orologio: int | None = None) -> tuple[ServerFinto, str]:
        server_finto = ServerFinto()
        cartella = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, cartella, True)
        async with serve(server_finto.gestisci, "127.0.0.1", 0, compression=None, ping_interval=None) as server:
            porta = next(iter(server.sockets)).getsockname()[1]
            if orologio_finto is not None:
                orologio = await serve(orologio_finto.gestisci, "127.0.0.1", 0, compression=None, ping_interval=None)
                porta_orologio = next(iter(orologio.sockets)).getsockname()[1]
            assert porta_orologio is not None
            try:
                for nome in nomi:
                    inizio = time.monotonic()
                    riepilogo = await esegui(ConfigPaziente(
                        server=f"ws://127.0.0.1:{porta}/paziente", sorgente="sintetica", secondi=secondi,
                        porta_tcp_locale=porta_pc, porta_orologio=porta_orologio, nome_prova=nome,
                        cartella_misure=Path(cartella), attesa_connessione_s=0.0))
                    self.assertEqual(riepilogo["motivo_fine"], "durata")
                    self.assertLess(time.monotonic() - inizio, secondi + 3.0)
            finally:
                if orologio_finto is not None:
                    orologio.close()
                    await orologio.wait_closed()
        return server_finto, cartella

    async def test_ping_sulla_connessione_separata_dalla_porta_fissa(self) -> None:
        """Come domani: immagini dalla porta 40000 (qui una libera), PING dall'orologio con porta di Windows."""
        porta_pc = _porta_libera()
        orologio_finto = OrologioFinto()
        nomi = ("prima", "seconda")
        with mock.patch.object(pc_paziente, "_ATTESA_PORTA_FERMA_S", 0.0):
            server_finto, cartella = await self._prove(orologio_finto, nomi, 1.5, porta_pc=porta_pc)
        self.assertEqual(server_finto.ping, 0)                          # nessun PING tra le immagini
        self.assertEqual(server_finto.porte_pc, [porta_pc] * 2)
        self.assertGreaterEqual(orologio_finto.ping, 4)
        self.assertEqual(orologio_finto.codici_chiusura, [1000, 1000])  # chiusa bene a ogni prova
        for indice, nome in enumerate(nomi):
            colonne, righe = _righe_ping(cartella, nome)
            self.assertEqual(colonne, list(TABELLE[FILE_PING]))         # stesse colonne di sempre
            self.assertGreaterEqual(len(righe), 2)
            ping = _info(cartella, nome)["riepilogo"]["ping"]
            self.assertEqual((ping["connessione"], ping["ricadute"]), (SEPARATA, 0))
            self.assertEqual(ping["porta_orologio"], ping["tratti"][0]["porta_server"])
            self.assertEqual(ping["tratti"][0]["porta_pc"], orologio_finto.porte_pc[indice])
            self.assertNotEqual(ping["tratti"][0]["porta_pc"], porta_pc)
            self.assertEqual(_info(cartella, nome)["config"]["porta_orologio"], ping["porta_orologio"])

    async def test_orologio_che_rifiuta_ping_sulla_principale(self) -> None:
        async def rifiuta(connessione: ServerConnection, richiesta: Any) -> Any:
            return connessione.respond(404, "niente orologio qui\n")

        async with serve(OrologioFinto().gestisci, "127.0.0.1", 0, process_request=rifiuta) as server:
            porta_orologio = next(iter(server.sockets)).getsockname()[1]
            with self.assertLogs("pc_paziente", "WARNING") as registro:
                server_finto, cartella = await self._prove(None, ("rifiutata",), 2.0, porta_orologio=porta_orologio)
        self.assertIn("non aperta", "\n".join(registro.output))
        self.assertGreater(server_finto.ping, 0)
        _, righe = _righe_ping(cartella, "rifiutata")
        self.assertGreater(len(righe), 0)
        self.assertEqual(_info(cartella, "rifiutata")["riepilogo"]["ping"]["connessione"], PRINCIPALE)

    async def test_orologio_che_cade_la_prova_continua(self) -> None:
        orologio_finto = OrologioFinto(chiudi_dopo=1)
        with self.assertLogs("pc_paziente", "WARNING"):
            server_finto, cartella = await self._prove(orologio_finto, ("caduta",), 2.5)
        ping = _info(cartella, "caduta")["riepilogo"]["ping"]
        self.assertEqual((ping["connessione"], ping["ricadute"]), ("mista", 1))
        self.assertGreater(server_finto.ping, 0)
        _, righe = _righe_ping(cartella, "caduta")
        self.assertEqual([int(riga["seq"]) for riga in righe], list(range(len(righe))))   # nessun buco


if __name__ == "__main__":
    unittest.main()
