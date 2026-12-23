"""rete_tcp.spegni_nagle: TCP_NODELAY sulle connessioni accettate dal server (anche su Windows)."""

from __future__ import annotations

import ast
import asyncio
import socket
import unittest
from pathlib import Path
from typing import Any, Dict, Optional

from rete_tcp import spegni_nagle

_SERVER = Path(__file__).resolve().parents[1] / "server_ia.py"


class _TrasportoFinto:
    def __init__(self, sock: Optional[Any]) -> None:
        self._sock = sock

    def get_extra_info(self, nome: str, predefinito: Any = None) -> Any:
        return self._sock if nome == "socket" else predefinito


class TestSpegniNagle(unittest.TestCase):
    def test_connessione_accettata_da_un_server_asyncio(self) -> None:
        """Il caso del server IA: asyncio accetta la connessione, spegni_nagle la sistema."""
        async def prova() -> Dict[str, Any]:
            esito: Dict[str, Any] = {}
            pronto = asyncio.Event()

            async def gestisci(_lettore: asyncio.StreamReader, scrittore: asyncio.StreamWriter) -> None:
                sock = scrittore.transport.get_extra_info("socket")
                sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 0)    # come su Windows, anche altrove
                esito["riuscito"] = spegni_nagle(scrittore.transport)
                esito["nodelay"] = sock.getsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY)
                pronto.set()
                scrittore.close()

            server = await asyncio.start_server(gestisci, "127.0.0.1", 0)
            porta = server.sockets[0].getsockname()[1]
            _, scrittore = await asyncio.open_connection("127.0.0.1", porta)
            await asyncio.wait_for(pronto.wait(), 5)
            scrittore.close()
            server.close()
            await server.wait_closed()
            return esito

        esito = asyncio.run(prova())
        self.assertTrue(esito["riuscito"])
        self.assertTrue(esito["nodelay"])

    def test_il_server_lo_chiama_a_ogni_sessione(self) -> None:
        """Senza caricare MediaPipe e la LSTM: _sessione di server_ia.py deve chiamare spegni_nagle."""
        albero = ast.parse(_SERVER.read_text(encoding="utf-8"))
        sessione = next(n for n in ast.walk(albero) if isinstance(n, ast.AsyncFunctionDef) and n.name == "_sessione")
        chiamate = [c for c in ast.walk(sessione) if isinstance(c, ast.Call)]
        self.assertTrue(any(getattr(c.func, "id", "") == "spegni_nagle" for c in chiamate))

    def test_senza_socket(self) -> None:
        with self.assertLogs("server_ia", "WARNING"):
            self.assertFalse(spegni_nagle(_TrasportoFinto(None)))
        with self.assertLogs("server_ia", "WARNING"):
            self.assertFalse(spegni_nagle(None))

    def test_socket_che_rifiuta(self) -> None:
        class SocketRotto:
            def setsockopt(self, *argomenti: Any) -> None:
                raise OSError("operazione non permessa")

        with self.assertLogs("server_ia", "WARNING"):
            self.assertFalse(spegni_nagle(_TrasportoFinto(SocketRotto())))

    def test_socket_che_resta_spento(self) -> None:
        class SocketTestardo:
            def setsockopt(self, *argomenti: Any) -> None:
                pass

            def getsockopt(self, *argomenti: Any) -> int:
                return 0

        with self.assertLogs("server_ia", "WARNING"):
            self.assertFalse(spegni_nagle(_TrasportoFinto(SocketTestardo())))


if __name__ == "__main__":
    unittest.main()
