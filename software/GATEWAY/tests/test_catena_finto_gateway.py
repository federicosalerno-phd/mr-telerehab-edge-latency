"""Prova completa in locale: server finto + finto gateway + programma VERO del PC paziente, poi l'analisi.

Il finto gateway aggiunge un ritardo noto in ogni verso, come farebbe netem:
l'analisi delle catture lo deve ritrovare nell'attraversamento del gateway.
Qui server, gateway e PC usano lo stesso orologio, quindi si può controllare
anche l'ordine di tutti gli istanti, da t1 a t11.
"""

from __future__ import annotations

import asyncio
import csv
import importlib.util
import socket
import statistics
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any, Dict, List

_PC_PAZIENTE = Path(__file__).resolve().parents[2] / "PC PAZIENTE"
_PRONTO = _PC_PAZIENTE.is_dir() and all(importlib.util.find_spec(m) is not None
                                        for m in ("websockets", "numpy", "cv2"))
if _PRONTO and str(_PC_PAZIENTE) not in sys.path:
    sys.path.append(str(_PC_PAZIENTE))         # in fondo: i moduli del GATEWAY restano i primi

_RITARDO_VERSO_SERVER_MS = 8.0
_RITARDO_VERSO_PAZIENTE_MS = 3.0
_MARGINE_MS = 6.0                              # attese di asyncio e lavoro del finto gateway


class ServerFinto:
    """Risponde subito come il SERVER IA: MANO e GIUDIZIO per ogni immagine, PONG per ogni PING."""

    def __init__(self) -> None:
        from orologio import OrologioPreciso
        self.orologio = OrologioPreciso()

    async def gestisci(self, connessione: Any) -> None:
        import numpy as np
        from protocollo import (
            MessaggioFrame, MessaggioGiudizio, MessaggioMano, MessaggioPing, MessaggioPong, codifica_giudizio,
            codifica_mano, codifica_pong, decodifica,
        )
        from websockets.exceptions import ConnectionClosed
        ossa = np.zeros((20, 7), dtype=np.float32)
        try:
            async for dati in connessione:
                t4 = self.orologio.ora_ns()
                messaggio = decodifica(dati)
                if isinstance(messaggio, MessaggioFrame):
                    await connessione.send(codifica_mano(MessaggioMano(
                        messaggio.frame_id, messaggio.t1_ns, t4, self.orologio.ora_ns(), True, True, ossa)))
                    await connessione.send(codifica_giudizio(MessaggioGiudizio(
                        messaggio.frame_id, messaggio.t1_ns, t4, self.orologio.ora_ns(), 0, 0, 1, 0.9, True)))
                elif isinstance(messaggio, MessaggioPing):
                    await connessione.send(codifica_pong(MessaggioPong(
                        messaggio.seq, messaggio.t_a_ns, t4, self.orologio.ora_ns())))
        except ConnectionClosed:
            pass


def _porta_tcp_chiusa() -> int:
    """Una porta TCP locale su cui non ascolta nessuno (la si prende e la si lascia subito)."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as presa:
        presa.bind(("127.0.0.1", 0))
        return presa.getsockname()[1]


@unittest.skipUnless(_PRONTO, "servono la cartella PC PAZIENTE e i pacchetti websockets, numpy e opencv")
class TestCatenaConFintoGateway(unittest.IsolatedAsyncioTestCase):
    async def _prova(self, cartella: Path, secondi: float, nat: bool) -> Dict[str, Any]:
        from websockets.asyncio.server import serve
        from analisi_gateway import ConfigAnalisi, analizza
        from config import ConfigPaziente
        from finto_gateway import ConfigFintoGateway, FintoGateway
        from orologio import OrologioPreciso
        from pc_paziente import esegui

        async with serve(ServerFinto().gestisci, "127.0.0.1", 0, compression=None, ping_interval=None) as server:
            porta_server = next(iter(server.sockets)).getsockname()[1]
            gateway = FintoGateway(ConfigFintoGateway(
                cartella / "catture", porta_ascolto=0, porta_server=porta_server,
                ritardo_verso_server_ms=_RITARDO_VERSO_SERVER_MS,
                ritardo_verso_paziente_ms=_RITARDO_VERSO_PAZIENTE_MS, nat=nat), OrologioPreciso())
            ascolto = await asyncio.start_server(gateway.gestisci, "127.0.0.1", 0)
            porta_gateway = ascolto.sockets[0].getsockname()[1]
            try:
                riepilogo = await esegui(ConfigPaziente(
                    server=f"ws://127.0.0.1:{porta_gateway}/paziente", sorgente="sintetica", secondi=secondi,
                    porta_locale=0, nome_prova="catena", cartella_misure=cartella / "pc", attesa_connessione_s=5.0,
                    # i PING devono passare dal finto gateway: niente servizio dell'orologio (06/11: con il server IA
                    # vero acceso sulla 8766 i PING andavano a lui e il test falliva)
                    porta_orologio=_porta_tcp_chiusa()))
            finally:
                ascolto.close()
                await gateway.aspetta_connessioni()
                gateway.chiudi()
        cartella_pc = next((cartella / "pc").glob("catena_paziente_*"))
        risultati = await asyncio.to_thread(analizza, ConfigAnalisi(
            cartella / "catture" / "lato_paziente.pcap", cartella / "catture" / "lato_server.pcap", cartella_pc,
            porta_server, "catena", cartella / "misure"))
        return {"pc": riepilogo, "frame": _righe(risultati / "gateway_frame.csv"),
                "giudizi": _righe(risultati / "gateway_giudizi.csv"), "ping": _righe(risultati / "gateway_ping.csv")}

    async def test_ritardi_ritrovati_e_istanti_in_ordine(self) -> None:
        with tempfile.TemporaryDirectory() as cartella:
            esito = await self._prova(Path(cartella), 2.0, nat=False)
        frame, giudizi, ping = esito["frame"], esito["giudizi"], esito["ping"]
        self.assertEqual(len(frame), esito["pc"]["frame_inviati"])
        self.assertGreater(len(frame), 40)
        for riga in frame:
            istanti = [int(riga[f"t{n}_ns"]) for n in (1, 2, 3, 4, 5, 7, 9, 11)]
            self.assertEqual(istanti, sorted(istanti), f"istanti fuori ordine nel frame {riga['frame_id']}")
            somma = sum(float(riga[c]) for c in ("rete_lato_paziente_us", "gateway_andata_us", "rete_lato_server_us",
                                                 "server_us", "gateway_ritorno_us"))
            self.assertAlmostEqual(somma, float(riga["totale_us"]), delta=0.6)
        andata_ms = statistics.median(float(r["gateway_andata_us"]) for r in frame) / 1000
        ritorno_ms = statistics.median(float(r["gateway_ritorno_us"]) for r in frame) / 1000
        self.assertGreaterEqual(andata_ms, _RITARDO_VERSO_SERVER_MS - 0.1)
        self.assertLess(andata_ms, _RITARDO_VERSO_SERVER_MS + _MARGINE_MS)
        self.assertGreaterEqual(ritorno_ms, _RITARDO_VERSO_PAZIENTE_MS - 0.1)
        self.assertLess(ritorno_ms, _RITARDO_VERSO_PAZIENTE_MS + _MARGINE_MS)
        self.assertEqual(len(giudizi), len(frame))
        self.assertTrue(all(r["t12_ns"] for r in giudizi))
        completi = [r for r in ping if r["scarto_gateway_pc_us"]]   # l'ultimo PONG può arrivare a prova finita
        self.assertGreaterEqual(len(completi), len(ping) - 1)
        self.assertGreater(len(completi), 0)
        for riga in completi:                  # stesso orologio: lo scarto stimato sta nel margine di NTP
            self.assertLessEqual(abs(float(riga["scarto_gateway_pc_us"])),
                                 float(riga["giro_lato_paziente_us"]) / 2 + 0.1)

    async def test_con_nat_i_messaggi_si_abbinano_lo_stesso(self) -> None:
        with tempfile.TemporaryDirectory() as cartella:
            esito = await self._prova(Path(cartella), 1.0, nat=True)
        self.assertEqual(len(esito["frame"]), esito["pc"]["frame_inviati"])
        self.assertTrue(all(r["t3_ns"] and r["t7_ns"] and r["t11_ns"] for r in esito["frame"]))


def _righe(percorso: Path) -> List[Dict[str, str]]:
    with percorso.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


if __name__ == "__main__":
    unittest.main()
