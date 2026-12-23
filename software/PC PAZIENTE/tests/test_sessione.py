"""Controlli di pc_paziente.SessionePaziente: abbinamento delle ricevute e invio interrotto."""

from __future__ import annotations

import asyncio
import unittest
from typing import Any, Mapping, cast

from websockets.asyncio.client import ClientConnection

from misure_paziente import FILE_FRAME, FILE_RICEVUTE
from orologio import OrologioPreciso
from pc_paziente import SessionePaziente
from protocollo import MessaggioPing, MessaggioRicevuta, Tipo, codifica_ping, codifica_ricevuta
from registro_misure import RegistroMisure
from sorgenti import FotoPronta


class RegistroFinto:
    """Al posto di RegistroMisure: tiene le righe in memoria."""

    def __init__(self) -> None:
        self.righe: dict[str, list[dict[str, Any]]] = {}

    def scrivi(self, tabella: str, riga: Mapping[str, Any]) -> None:
        self.righe.setdefault(tabella, []).append(dict(riga))


class WebSocketFinto:
    """Come websockets: send() consegna subito i byte e poi aspetta (qui per sempre)."""

    def __init__(self) -> None:
        self.inviati: list[bytes] = []

    async def send(self, dati: bytes) -> None:
        self.inviati.append(dati)
        await asyncio.Event().wait()


def _sessione(registro: RegistroFinto) -> SessionePaziente:
    return SessionePaziente(OrologioPreciso(), cast(RegistroMisure, registro), None)


class TestRicevute(unittest.TestCase):
    def setUp(self) -> None:
        self.registro = RegistroFinto()
        self.sessione = _sessione(self.registro)

    def test_ricevuta_abbinata(self) -> None:
        self.sessione.inoltri.ricorda(Tipo.MANO, 7, 1_000, 2_000)
        self.sessione.ricevuta_arrivata(5_000, codifica_ricevuta(MessaggioRicevuta(7, Tipo.MANO, 10, 0, 20)))
        self.assertEqual(self.sessione.stato.ricevute["mano"], 1)
        self.assertEqual(len(self.registro.righe[FILE_RICEVUTE]), 1)

    def test_ricevute_sbagliate_contate_e_non_registrate(self) -> None:
        self.sessione.ricevuta_arrivata(1, b"spazzatura")                                   # illeggibile
        self.sessione.ricevuta_arrivata(1, codifica_ping(MessaggioPing(1, 1)))              # non è una ricevuta
        self.sessione.ricevuta_arrivata(1, codifica_ricevuta(MessaggioRicevuta(99, Tipo.MANO, 1, 0, 2)))
        stato = self.sessione.stato
        self.assertEqual((stato.ricevute_non_valide, stato.ricevute_non_abbinate), (2, 1))
        self.assertNotIn(FILE_RICEVUTE, self.registro.righe)


class TestInvioInterrotto(unittest.IsolatedAsyncioTestCase):
    async def test_frame_partito_e_poi_annullato_viene_annotato(self) -> None:
        registro = RegistroFinto()
        sessione = _sessione(registro)
        ws = WebSocketFinto()
        compito = asyncio.create_task(sessione.invia_immagini(cast(ClientConnection, ws)))
        sessione.coda.metti(FotoPronta(0, 1, 2, b"\xff\xd8finto"))
        for _ in range(100):
            if ws.inviati:
                break
            await asyncio.sleep(0)
        self.assertEqual(len(ws.inviati), 1)
        compito.cancel()                    # fine della prova mentre send() aspetta
        with self.assertRaises(asyncio.CancelledError):
            await compito
        self.assertEqual(sessione.stato.frame_inviati, 1)
        self.assertEqual(len(registro.righe[FILE_FRAME]), 1)


if __name__ == "__main__":
    unittest.main()
