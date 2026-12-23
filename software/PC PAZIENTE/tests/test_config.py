"""Controlli di config.py: i parametri sbagliati vengono rifiutati subito."""

from __future__ import annotations

import contextlib
import io
import unittest

from config import ConfigPaziente, da_riga_di_comando, nome_valido


class TestConfig(unittest.TestCase):
    def test_valori_predefiniti(self) -> None:
        cfg = ConfigPaziente()
        self.assertEqual(cfg.server, "ws://192.0.2.117:8765/paziente")
        self.assertEqual((cfg.larghezza, cfg.altezza, cfg.fps), (640, 480, 30.0))
        self.assertEqual((cfg.porta_mano, cfg.porta_giudizio, cfg.porta_locale), (5053, 5054, 5055))
        self.assertEqual(cfg.porta_tcp_locale, 0)                      # la sceglie Windows, come prima
        self.assertIsNone(cfg.visore)
        self.assertTrue(cfg.usa_webcam)

    def test_valori_sbagliati_rifiutati(self) -> None:
        sbagliati = (
            {"server": "http://192.0.2.117:8765"}, {"sorgente": "video_che_non_esiste.mp4"},
            {"camera": -1}, {"backend": "v4l2"}, {"larghezza": 4000, "altezza": 3000}, {"larghezza": 8},
            {"fps": 0.0}, {"fps": float("nan")}, {"qualita": 0}, {"qualita": 101}, {"secondi": -1.0},
            {"secondi": float("inf")}, {"visore": "hololens.local"}, {"visore": "300.1.1.1"},
            {"porta_mano": 0}, {"porta_giudizio": 5053}, {"porta_locale": 70000},
            {"porta_tcp_locale": -1}, {"porta_tcp_locale": 70000}, {"nome_prova": "con spazio"}, {"attesa_connessione_s": float("nan")},
        )
        for valori in sbagliati:
            with self.subTest(valori=valori), self.assertRaises(ValueError):
                ConfigPaziente(**valori)

    def test_nomi_di_prova(self) -> None:
        self.assertTrue(nome_valido("lab_cavo-1"))
        for nome in ("", "a" * 65, "../fuori", "città", "con spazio"):
            with self.subTest(nome=nome):
                self.assertFalse(nome_valido(nome))

    def test_riga_di_comando_corretta(self) -> None:
        cfg = da_riga_di_comando(["--sorgente", "sintetica", "--risoluzione", "1280x720",
                                  "--visore", "169.254.58.146", "--secondi", "0", "--camera", "1",
                                  "--porta-tcp-locale", "40000"])
        self.assertEqual((cfg.larghezza, cfg.altezza), (1280, 720))
        self.assertEqual(cfg.porta_tcp_locale, 40000)
        self.assertEqual(cfg.visore, "169.254.58.146")
        self.assertEqual((cfg.secondi, cfg.camera), (0.0, 1))
        self.assertFalse(cfg.usa_webcam)

    def test_orologio_predefinito(self) -> None:
        cfg = ConfigPaziente()
        self.assertEqual(cfg.porta_orologio, 8766)
        self.assertEqual(cfg.url_orologio, "ws://192.0.2.117:8766/orologio")     # stesso server di --server

    def test_indirizzo_dell_orologio(self) -> None:
        casi = {
            ("ws://127.0.0.1:8765/paziente", 9000): "ws://127.0.0.1:9000/orologio",
            ("ws://server.lab:8765/paziente", 8766): "ws://server.lab:8766/orologio",
            ("wss://10.0.0.5:8443/paziente", 8766): "wss://10.0.0.5:8766/orologio",
            ("ws://[::1]:8765/paziente", 8766): "ws://[::1]:8766/orologio",
            ("ws://127.0.0.1:8765/paziente", 0): None,                       # PING sulla principale, come prima
            ("ws://127.0.0.1:8766/paziente", 8766): None,                    # stessa porta del server (finto gateway)
            ("ws://127.0.0.1/paziente", 80): None,                           # porta predefinita di ws://
        }
        for (server, porta), atteso in casi.items():
            with self.subTest(server=server, porta=porta):
                self.assertEqual(ConfigPaziente(server=server, porta_orologio=porta).url_orologio, atteso)

    def test_orologio_da_riga_di_comando(self) -> None:
        self.assertEqual(da_riga_di_comando(["--porta-orologio", "0"]).porta_orologio, 0)
        self.assertEqual(da_riga_di_comando(["--porta-orologio", "9100"]).url_orologio,
                         "ws://192.0.2.117:9100/orologio")
        for valore in (-1, 70000):
            with self.subTest(valore=valore), self.assertRaises(ValueError):
                ConfigPaziente(porta_orologio=valore)

    def test_orologio_su_un_altro_host(self) -> None:
        # ponte SRT: le immagini vanno al ponte locale, i PING diretti al server vero
        cfg = da_riga_di_comando(["--server", "ws://127.0.0.1:8865/paziente", "--host-orologio", "10.66.2.2"])
        self.assertEqual(cfg.url_orologio, "ws://10.66.2.2:8766/orologio")
        stesso = ConfigPaziente(server="ws://127.0.0.1:8766/paziente", host_orologio="10.66.2.2")
        self.assertEqual(stesso.url_orologio, "ws://10.66.2.2:8766/orologio")     # stessa porta ma host diverso
        self.assertIsNone(ConfigPaziente(server="ws://10.66.2.2:8766/paziente", host_orologio="10.66.2.2").url_orologio)
        self.assertIsNone(ConfigPaziente(host_orologio="10.66.2.2", porta_orologio=0).url_orologio)
        for sbagliato in ("server.lab", "300.1.1.1", ""):
            with self.subTest(sbagliato=sbagliato), self.assertRaises(ValueError):
                ConfigPaziente(host_orologio=sbagliato)

    def test_riga_di_comando_sbagliata_esce_con_errore(self) -> None:
        for argomenti in (["--risoluzione", "640per480"], ["--visore", "abc"], ["--qualita", "101"],
                          ["--porta-giudizio", "5053"], ["--porta-tcp-locale", "70000"],
                          ["--porta-orologio", "70000"]):
            with self.subTest(argomenti=argomenti), contextlib.redirect_stderr(io.StringIO()), \
                    self.assertRaises(SystemExit):
                da_riga_di_comando(argomenti)


if __name__ == "__main__":
    unittest.main()
