"""Test di appendice_reti.py: fotografie della rete (UTF-16 di PowerShell), indirizzi visti dal server."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import appendice_reti as ar  # noqa: E402

FOTO_DERP = """=== 2026-11-06T16:18:16  wifits_inizio  server 100.64.0.1

La funzione WlanQueryInterface restituisce l'errore 5:
Accesso negato.



InterfaceAlias IPv4           Prefisso Gateway
-------------- ----           -------- -------
Ethernet 2     169.254.25.5   16
Tailscale      100.64.0.2 32
Wi-Fi          172.26.53.7    23       172.26.52.1


100.64.0.1  server-pc          user@  windows  active; relay "nue", tx 988 rx 476
pong from server-pc (100.64.0.1) via DERP(nue) in 113ms
pong from server-pc (100.64.0.1) via DERP(nue) in 56ms

RemoteAddress    : 100.64.0.1
InterfaceAlias   : Tailscale
SourceAddress    : 100.64.0.2
TcpTestSucceeded : True

  1     *      341 ms    71 ms  100.64.0.1
"""
FOTO_DIRETTA = """=== 2026-11-06T16:39:54  hotspot5g_inizio  server 100.64.0.1
InterfaceAlias IPv4           Prefisso Gateway
-------------- ----           -------- -------
Wi-Fi          172.20.10.3    28       172.20.10.1

100.64.0.1  server-pc  user@  windows  active; direct 192.0.2.117:41641, tx 4 rx 2
pong from server-pc (100.64.0.1) via 192.0.2.117:41641 in 62ms
"""
FOTO_VELOCE = "=== 2026-11-06T16:27:24  wifits_tcp_01  server 100.64.0.1\nAccesso negato.\n"


class TestAppendiceReti(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.zbook, self.server, self.ponte = self.base / "zbook", self.base / "server", self.base / "ponte"
        for cartella in (self.zbook, self.server, self.ponte):
            cartella.mkdir()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_fotografie_utf16_derp_e_diretta(self) -> None:
        # come le scrive Tee-Object di PowerShell 5.1: UTF-16 con BOM, righe CRLF
        (self.zbook / "rete_wifits_inizio.txt").write_bytes(FOTO_DERP.replace("\n", "\r\n").encode("utf-16"))
        (self.zbook / "rete_hotspot5g_inizio.txt").write_text(FOTO_DIRETTA, encoding="utf-8")
        (self.zbook / "rete_wifits_tcp_01.txt").write_bytes(FOTO_VELOCE.encode("utf-16"))
        foto = ar.fotografie_del_giorno(self.zbook, "20261106")
        self.assertEqual([f.nome for f in foto], ["wifits_inizio", "hotspot5g_inizio"])     # la veloce no
        wifi, cinque_g = foto
        self.assertEqual(wifi.schede[2], ("Wi-Fi", "172.26.53.7", "23", "172.26.52.1"))
        self.assertEqual(wifi.schede[0], ("Ethernet 2", "169.254.25.5", "16", ""))
        self.assertEqual(wifi.percorso_tailscale, "ripetitore DERP nue")
        self.assertEqual(wifi.ping_ms, [113.0, 56.0])
        self.assertEqual(wifi.uscita, {"InterfaceAlias": "Tailscale", "SourceAddress": "100.64.0.2",
                                       "TcpTestSucceeded": "True"})
        self.assertEqual((wifi.salti, wifi.wifi_negato), (1, True))
        self.assertEqual(cinque_g.percorso_tailscale, "diretto 192.0.2.117:41641")
        self.assertEqual(cinque_g.schede, [("Wi-Fi", "172.20.10.3", "28", "172.20.10.1")])
        self.assertFalse(cinque_g.wifi_negato)

    def test_arrivi_al_server(self) -> None:
        for nome in ("wifits_tcp_01_paziente_20261106_162525", "wifits_srt_01_paziente_20261106_163027"):
            (self.zbook / nome).mkdir()
        for nome, paziente in (("vid-onnx_20261106_20261106_162524", "('100.64.0.2', 40000)"),
                               ("vid-onnx_20261106_20261106_163027", "('127.0.0.1', 50284)")):
            (self.server / nome).mkdir()
            (self.server / nome / "run_info.json").write_text(json.dumps({"paziente": paziente}), encoding="utf-8")
        ponte = self.ponte / "wifits_srt_01_ponte_server_20261106_163027"
        ponte.mkdir()
        (ponte / "ponte_info.json").write_text(json.dumps({"da": "100.64.0.2:52045"}), encoding="utf-8")
        arrivi = ar.arrivi_al_server(self.zbook, self.server, self.ponte, "20261106")
        self.assertEqual(arrivi, [
            {"prova": "wifits_tcp_01", "ora": "16:25:25", "server": "100.64.0.2:40000", "ponte": ""},
            {"prova": "wifits_srt_01", "ora": "16:30:27", "server": "127.0.0.1:50284",
             "ponte": "100.64.0.2:52045"}])

    def test_casi_difficili(self) -> None:
        """Più indirizzi su una scheda, ping via IPv6, salti senza risposta, "errore 53" che non è il Wi-Fi."""
        testo = """=== 2026-11-06T17:00:00  difficile  server 100.64.0.1
La funzione restituisce l'errore 53

InterfaceAlias IPv4                     Prefisso Gateway
-------------- ----                     -------- -------
Ethernet 2     192.0.2.90 10.66.1.2  26 24    192.0.2.126

100.64.0.1  server-pc  user@  windows  active; direct [2001:db8::1]:41641, tx 1 rx 2
pong from server-pc (100.64.0.1) via [2001:db8::1]:41641 in 40ms
  1     *        *        *     Richiesta scaduta.
  2    12 ms    11 ms    13 ms  100.64.0.1
"""
        [f] = ar.leggi_fotografie(testo)
        self.assertEqual(f.schede, [("Ethernet 2", "192.0.2.90 10.66.1.2", "26 24", "192.0.2.126")])
        self.assertEqual((f.percorso_tailscale, f.ping_ms), ("diretto [2001:db8::1]:41641", [40.0]))
        self.assertEqual((f.salti, f.wifi_negato), (2, False))
        senza = ar.leggi_fotografie(testo.replace("  2    12 ms    11 ms    13 ms  100.64.0.1\n", ""))[0]
        self.assertEqual(senza.salti, 0)                      # il salto senza risposta non conta
        self.assertEqual(ar._salti(1), "1 salto con risposta")

    def test_server_di_un_altro_giorno(self) -> None:
        (self.zbook / "wifits_tcp_01_paziente_20261106_162525").mkdir()
        cartella = self.server / "vid-onnx_20261106_20261107_162524"     # stessa ora, giorno dopo
        cartella.mkdir()
        (cartella / "run_info.json").write_text(json.dumps({"paziente": "('1.2.3.4', 1)"}), encoding="utf-8")
        self.assertEqual(ar.arrivi_al_server(self.zbook, self.server, None, "20261106")[0]["server"], "—")

    def test_file_utf16_a_meta(self) -> None:
        (self.zbook / "rete_x.txt").write_bytes(FOTO_DIRETTA.encode("utf-16")[:-1])    # numero dispari di byte
        self.assertEqual([f.nome for f in ar.fotografie_del_giorno(self.zbook, "20261106")], ["hotspot5g_inizio"])

    def test_testo_e_niente_da_scrivere(self) -> None:
        self.assertIsNone(ar.scrivi_appendice(self.zbook, self.server, self.ponte, "20261106", self.base / "r"))
        (self.zbook / "rete_hotspot5g_inizio.txt").write_text(FOTO_DIRETTA, encoding="utf-8")
        percorso = ar.scrivi_appendice(self.zbook, self.server, None, "20261106", self.base / "r")
        testo = percorso.read_text(encoding="utf-8")
        self.assertIn("**diretto 192.0.2.117:41641**; `tailscale ping`: 62 ms (1 risposta)", testo)
        self.assertIn("| Wi-Fi | 172.20.10.3 | /28 | 172.20.10.1 |", testo)


if __name__ == "__main__":
    unittest.main()
