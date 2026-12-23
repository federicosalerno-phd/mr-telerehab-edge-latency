"""ponte_srt: buffer da RTT, parametri, e i due ponti veri in locale (byte identici, WebSocket, chiusure)."""

from __future__ import annotations

import asyncio
import json
import random
import socket
import tempfile
import threading
import time
import unittest
from pathlib import Path
from typing import Callable

from websockets.asyncio.client import connect
from websockets.asyncio.server import ServerConnection, serve

from libreria_srt import trova_dll
from ponte_srt import ConfigPonte, Ponte, Tubo, avviso_pacchetto, da_riga_di_comando, latenza_da_rtt


def _c_e_la_dll() -> bool:
    try:
        trova_dll()
    except FileNotFoundError:
        return False
    return True


def _porta_udp_libera() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as prova:
        prova.bind(("127.0.0.1", 0))
        return int(prova.getsockname()[1])


def _aspetta(condizione: Callable[[], bool], secondi: float = 8.0) -> bool:
    limite = time.monotonic() + secondi
    while time.monotonic() < limite:
        if condizione():
            return True
        time.sleep(0.05)
    return condizione()


class TestLatenza(unittest.TestCase):
    def test_i_tre_scenari_del_lab(self) -> None:
        """2,5 × RTT con il minimo di 20 ms: senza netem, 10 ms per verso, 50 ± 5 ms per verso."""
        self.assertEqual(latenza_da_rtt(2.4, 2.5, 20), 20)
        self.assertEqual(latenza_da_rtt(22, 2.5, 20), 55)
        self.assertEqual(latenza_da_rtt(112, 2.5, 20), 280)
        self.assertEqual(latenza_da_rtt(2.4, 2.5, 0), 6)


class TestParametri(unittest.TestCase):
    def test_valori_di_base(self) -> None:
        cfg = da_riga_di_comando(["zbook"])
        self.assertEqual((cfg.server, cfg.porta_srt, cfg.porta_locale, cfg.multiplo_rtt), ("10.66.2.2", 1234, 8865, 2.5))
        self.assertEqual((cfg.latenza_ms, cfg.latenza_minima_ms, cfg.latenza_ritorno_ms), (None, 20, 20))
        server = da_riga_di_comando(["server", "--ascolta", "10.66.2.2"])
        self.assertEqual((server.ascolta, server.app), ("10.66.2.2", ("127.0.0.1", 8765)))
        self.assertEqual(cfg.pacchetto_byte, 1316)                                 # come il 05/11
        self.assertEqual(da_riga_di_comando(["zbook", "--pacchetto-byte", "1200"]).pacchetto_byte, 1200)

    def test_avviso_tailscale(self) -> None:
        """Ponte ZBOOK verso Tailscale con i 1316 byte di base: avviso; con 1200, o fuori da Tailscale, niente."""
        self.assertIn("--pacchetto-byte 1200", avviso_pacchetto(ConfigPonte(lato="zbook", server="100.64.0.1")))
        self.assertIsNone(avviso_pacchetto(ConfigPonte(lato="zbook", server="100.64.0.1", pacchetto_byte=1200)))
        self.assertIsNone(avviso_pacchetto(ConfigPonte(lato="zbook", server="192.0.2.117")))
        self.assertIsNone(avviso_pacchetto(ConfigPonte(lato="server")))
        self.assertIsNone(avviso_pacchetto(ConfigPonte(lato="zbook", server="server-pc")))      # nome, non IP

    def test_valori_sbagliati(self) -> None:
        for argomenti in ({"lato": "visore"}, {"lato": "server", "porta_srt": 8765}, {"lato": "zbook", "latenza_ms": -1},
                          {"lato": "zbook", "nome_prova": "a b"}, {"lato": "zbook", "multiplo_rtt": 0},
                          {"lato": "zbook", "sonde": 0}, {"lato": "zbook", "pacchetto_byte": 1400},
                          {"lato": "zbook", "pacchetto_byte": 100}):
            with self.subTest(**argomenti), self.assertRaises(ValueError):
                ConfigPonte(**argomenti)                       # type: ignore[arg-type]


class _SrtFinto:
    """Al posto di PresaSrt: ricorda la lunghezza di ogni pacchetto mandato."""

    def __init__(self) -> None:
        self.pacchetti: list[int] = []

    def invia(self, dati: bytes) -> None:
        self.pacchetti.append(len(dati))

    def da_confermare(self) -> int:
        return 0


class _TcpFinto:
    """Al posto del socket TCP di pc_paziente.py: dà due blocchi di byte, poi chiude."""

    def __init__(self, blocchi: list[bytes]) -> None:
        self._blocchi = list(blocchi)

    def recv(self, _quanti: int) -> bytes:
        return self._blocchi.pop(0) if self._blocchi else b""


class TestPacchetti(unittest.TestCase):
    def test_nessun_pacchetto_oltre_il_limite(self) -> None:
        """Con --pacchetto-byte 1200 (Tailscale) nessun pacchetto supera 1200 byte e i byte sono tutti."""
        for limite in (1200, 1316):
            with self.subTest(limite=limite):
                srt = _SrtFinto()
                tubo = Tubo(_TcpFinto([b"x" * 31_000, b"y" * 2000]), srt, None, 1.0, limite)  # type: ignore[arg-type]
                tubo._da_tcp_a_srt()
                self.assertLessEqual(max(srt.pacchetti), limite)
                self.assertEqual((sum(srt.pacchetti), tubo.byte_da_tcp), (33_000, 33_000))
                if limite == 1200:      # 31 000 = 25 × 1200 + 1000; 2000 = 1200 + 800
                    self.assertEqual(srt.pacchetti, [1200] * 25 + [1000, 1200, 800])


class _Eco:
    """Al posto di server_ia.py: rimanda indietro tutto quello che riceve (TCP)."""

    def __init__(self) -> None:
        self.presa = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.presa.bind(("127.0.0.1", 0))
        self.presa.listen(4)
        self.porta = self.presa.getsockname()[1]
        self.collegamenti = 0
        threading.Thread(target=self._accetta, daemon=True).start()

    def _accetta(self) -> None:
        while True:
            try:
                tcp, _ = self.presa.accept()
            except OSError:
                return
            self.collegamenti += 1
            threading.Thread(target=self._rimanda, args=(tcp,), daemon=True).start()

    @staticmethod
    def _rimanda(tcp: socket.socket) -> None:
        with tcp:
            while dati := tcp.recv(65536):
                tcp.sendall(dati)

    def chiudi(self) -> None:
        self.presa.close()


@unittest.skipUnless(_c_e_la_dll(), "libsrt.dll non trovata (srt_dll\\ o OBS)")
class TestPontiVeri(unittest.TestCase):
    def setUp(self) -> None:
        self.cartella = Path(tempfile.mkdtemp())
        self.porta_srt = _porta_udp_libera()

    def _ponti(self, porta_app: int, con_server: bool = True, pacchetto_byte: int = 1316) -> Ponte:
        if con_server:
            server = Ponte(ConfigPonte(lato="server", ascolta="127.0.0.1", porta_srt=self.porta_srt,
                                       app=("127.0.0.1", porta_app), cartella_misure=self.cartella, intervallo_s=0.2,
                                       pacchetto_byte=pacchetto_byte))
            server.avvia()
            self.addCleanup(server.ferma)
        zbook = Ponte(ConfigPonte(lato="zbook", server="127.0.0.1", porta_srt=self.porta_srt, porta_locale=0,
                                  nome_prova="prova_ponte", cartella_misure=self.cartella, intervallo_s=0.2,
                                  pacchetto_byte=pacchetto_byte))
        zbook.avvia()
        self.addCleanup(zbook.ferma)
        return zbook

    def test_byte_identici_nei_due_versi(self) -> None:
        eco = _Eco()
        self.addCleanup(eco.chiudi)
        zbook = self._ponti(eco.porta)
        dati = random.Random(3).randbytes(300_000)
        with socket.create_connection(("127.0.0.1", zbook.porta), timeout=10) as client:
            threading.Thread(target=lambda: [client.sendall(dati[i:i + 31_000]) for i in range(0, len(dati), 31_000)],
                             daemon=True).start()
            ricevuti = bytearray()
            while len(ricevuti) < len(dati):
                pezzo = client.recv(65536)
                if not pezzo:
                    break
                ricevuti += pezzo
        self.assertEqual(bytes(ricevuti), dati)
        self.assertEqual(eco.collegamenti, 1)                  # le sonde non arrivano a server_ia.py
        self.assertTrue(_aspetta(lambda: len(list(self.cartella.glob("*/ponte_info.json"))) == 2))
        info_zbook = json.loads(next(self.cartella.glob("prova_ponte_ponte_zbook_*/ponte_info.json"))
                                .read_text(encoding="utf-8"))
        info_server = json.loads(next(self.cartella.glob("prova_ponte_ponte_server_*/ponte_info.json"))
                                 .read_text(encoding="utf-8"))
        self.assertEqual(len(info_zbook["rtt_sonde_ms"]), 3)
        self.assertLess(info_zbook["rtt_ms"], 20)                  # in locale: vale il minimo
        self.assertEqual(info_zbook["latenza_scelta_ms"], 20)
        self.assertEqual(info_zbook["latenze_concordate"], {"andata_ms": 20, "ritorno_ms": 20})
        self.assertEqual(info_server["latenze_concordate"], {"andata_ms": 20, "ritorno_ms": 20})
        self.assertEqual(info_zbook["totali"]["byte_da_tcp"], len(dati))
        self.assertEqual(info_zbook["totali"]["buttati_in_ricezione_troppo_tardi"], 0)
        righe = (next(self.cartella.glob("prova_ponte_ponte_zbook_*")) / "ponte_srt.csv").read_text(encoding="utf-8")
        self.assertGreaterEqual(len(righe.splitlines()), 2)        # intestazione + almeno una riga

    def test_pacchetti_da_1200_byte_per_tailscale(self) -> None:
        """06/11: con --pacchetto-byte 1200 sui due ponti i byte arrivano uguali, in più pacchetti."""
        eco = _Eco()
        self.addCleanup(eco.chiudi)
        zbook = self._ponti(eco.porta, pacchetto_byte=1200)
        dati = random.Random(5).randbytes(120_000)
        with socket.create_connection(("127.0.0.1", zbook.porta), timeout=10) as client:
            client.sendall(dati)
            ricevuti = bytearray()
            while len(ricevuti) < len(dati):
                pezzo = client.recv(65536)
                if not pezzo:
                    break
                ricevuti += pezzo
        self.assertEqual(bytes(ricevuti), dati)
        self.assertTrue(_aspetta(lambda: len(list(self.cartella.glob("*/ponte_info.json"))) == 2))
        info_zbook = json.loads(next(self.cartella.glob("prova_ponte_ponte_zbook_*/ponte_info.json"))
                                .read_text(encoding="utf-8"))
        self.assertEqual(info_zbook["config"]["pacchetto_byte"], 1200)
        info_server = json.loads(next(self.cartella.glob("prova_ponte_ponte_server_*/ponte_info.json"))
                                 .read_text(encoding="utf-8"))
        self.assertEqual(info_server["max_messaggio_da_srt"], 1200)      # le immagini arrivate dallo ZBOOK
        self.assertLessEqual(info_zbook["max_messaggio_da_srt"], 1200)
        self.assertGreaterEqual(info_zbook["totali"]["pacchetti_inviati"], 120_000 / 1200)   # 100, con 1316 sarebbero 92

    def test_un_websocket_vero_passa_dal_ponte(self) -> None:
        async def prova() -> tuple[bytes, bytes]:
            async def eco(connessione: ServerConnection) -> None:
                async for messaggio in connessione:
                    await connessione.send(messaggio)

            async with serve(eco, "127.0.0.1", 0, compression=None, ping_interval=None, max_size=None) as server:
                porta_app = next(iter(server.sockets)).getsockname()[1]
                zbook = await asyncio.to_thread(self._ponti, porta_app)
                frame = random.Random(4).randbytes(31_000)
                async with connect(f"ws://127.0.0.1:{zbook.porta}/paziente", compression=None, ping_interval=None,
                                   max_size=None, open_timeout=10) as ws:
                    await ws.send(frame)
                    risposta = await asyncio.wait_for(ws.recv(), 10)
            return frame, risposta                              # type: ignore[return-value]

        frame, risposta = asyncio.run(prova())
        self.assertEqual(risposta, frame)

    def test_senza_ponte_server_la_connessione_si_chiude(self) -> None:
        zbook = self._ponti(1, con_server=False)
        inizio = time.monotonic()
        with socket.create_connection(("127.0.0.1", zbook.porta), timeout=10) as client:
            try:
                fine = client.recv(10)
            except ConnectionResetError:
                fine = b""
        self.assertEqual(fine, b"")
        self.assertLess(time.monotonic() - inizio, 8.0)            # 3 s di attesa del collegamento SRT

    def test_server_ia_spento_la_connessione_si_chiude(self) -> None:
        with socket.socket() as libera:
            libera.bind(("127.0.0.1", 0))
            porta_chiusa = libera.getsockname()[1]
        zbook = self._ponti(porta_chiusa)
        with socket.create_connection(("127.0.0.1", zbook.porta), timeout=15) as client:
            try:
                fine = client.recv(10)
            except ConnectionResetError:
                fine = b""
        self.assertEqual(fine, b"")


if __name__ == "__main__":
    unittest.main()
