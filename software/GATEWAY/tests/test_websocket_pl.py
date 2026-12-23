"""Controlli di websocket_pl.py: messaggi PL ritrovati nel flusso, anche con buchi e stranezze."""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

from messaggi_finti import (
    RICHIESTA_HTTP, RISPOSTA_HTTP, busta, flusso, frame, giudizio, mano, pezzi_regolari, ping, pong, tempo_di,
)
from websocket_pl import (
    TIPO_FRAME, TIPO_GIUDIZIO, TIPO_MANO, TIPO_PING, TIPO_PONG, ContatoriLettura, leggi_intestazione_pl,
    leggi_messaggi,
)

_PROTOCOLLO_SERVER = Path(__file__).resolve().parents[2] / "SERVER IA" / "protocollo.py"


def _leggi(dati: bytes, pezzi: list, al_server: bool, isn: object = 1000) -> tuple:
    contatori = ContatoriLettura()
    messaggi = leggi_messaggi(flusso(dati, pezzi, isn), al_server, contatori)  # type: ignore[arg-type]
    return messaggi, contatori


class TestVersoServer(unittest.TestCase):
    """Dal PC al server: messaggi mascherati, FRAME spezzati in tanti pacchetti."""

    def setUp(self) -> None:
        self.buste = [busta(frame(1, 111, 3000), True), busta(ping(0, 222), True), busta(frame(2, 333, 2000), True)]
        self.dati = RICHIESTA_HTTP + b"".join(self.buste)
        self.inizi = []
        posizione = len(RICHIESTA_HTTP)
        for b in self.buste:
            self.inizi.append(posizione)
            posizione += len(b)

    def test_tre_messaggi_spezzati(self) -> None:
        pezzi = pezzi_regolari(len(self.dati), 1448, 1_000, 10)
        messaggi, contatori = _leggi(self.dati, pezzi, True)
        self.assertEqual([m.chiave for m in messaggi], [(TIPO_FRAME, 1, 111), (TIPO_PING, 0, 222), (TIPO_FRAME, 2, 333)])
        for messaggio, inizio, b in zip(messaggi, self.inizi, self.buste):
            self.assertEqual((messaggio.inizio, messaggio.fine), (inizio, inizio + len(b)))
            self.assertEqual(messaggio.t_primo_ns, tempo_di(pezzi, inizio))
            self.assertEqual(messaggio.t_ultimo_ns, tempo_di(pezzi, inizio + len(b) - 1))
            self.assertTrue(messaggio.al_server)
            self.assertEqual(messaggio.ripetizioni, 0)
        self.assertEqual((contatori.strette_di_mano, contatori.risincronizzazioni, contatori.incompleti), (1, 0, 0))

    def test_buco_sull_intestazione_poi_si_ritrova_la_fila(self) -> None:
        dati = self.dati + busta(frame(3, 444, 2500), True)
        inizi = self.inizi + [len(self.dati)]
        chiavi = [(TIPO_FRAME, 1, 111), (TIPO_PING, 0, 222), (TIPO_FRAME, 2, 333), (TIPO_FRAME, 3, 444)]
        pezzi = pezzi_regolari(len(dati), 1000, 1_000, 10)
        perso = next(p for p in pezzi if p[0] <= inizi[1] < p[1])        # il pacchetto con l'inizio del PING
        messaggi, contatori = _leggi(dati, [p for p in pezzi if p != perso], True)
        attese = [c for c, inizio in zip(chiavi, inizi) if not perso[0] <= inizio < perso[1]]
        self.assertEqual([m.chiave for m in messaggi], attese)
        self.assertIn((TIPO_FRAME, 3, 444), attese)                       # dopo il buco la fila si ritrova
        self.assertIsNone(messaggi[0].t_ultimo_ns)                        # la fine del FRAME 1 era nel pezzo perso
        self.assertIsNotNone(messaggi[-1].t_ultimo_ns)
        self.assertEqual(contatori.risincronizzazioni, 1)
        self.assertGreaterEqual(contatori.incompleti, 1)

    def test_buco_dentro_un_jpeg_non_fa_perdere_la_fila(self) -> None:
        pezzi = pezzi_regolari(len(self.dati), 500, 1_000, 10)
        centro = self.inizi[0] + 1500
        senza = [p for p in pezzi if not p[0] <= centro < p[1]]
        messaggi, contatori = _leggi(self.dati, senza, True)
        self.assertEqual(len(messaggi), 3)
        self.assertIsNone(messaggi[0].t_ultimo_ns)
        self.assertTrue(all(m.t_ultimo_ns is not None for m in messaggi[1:]))
        self.assertEqual(contatori.risincronizzazioni, 0)

    def test_cattura_partita_a_meta_messaggio(self) -> None:
        da = self.inizi[0] + 700
        dati = self.dati[da:]
        pezzi = pezzi_regolari(len(dati), 1448, 5_000, 10)
        messaggi, contatori = _leggi(dati, pezzi, True, isn=None)
        self.assertEqual([m.chiave for m in messaggi], [(TIPO_PING, 0, 222), (TIPO_FRAME, 2, 333)])
        self.assertEqual(contatori.risincronizzazioni, 1)

    def test_intestazione_letta_in_parte_basta(self) -> None:
        # Manca un pezzo subito dopo t1: il FRAME si riconosce lo stesso (bastano 20 byte), ma è incompleto
        inizio_dati = self.inizi[0] + 8                     # dopo intestazione WebSocket (2 + 2) e chiave (4)
        pezzi = [(0, inizio_dati + 24, 10), (inizio_dati + 40, len(self.dati), 20)]
        messaggi, contatori = _leggi(self.dati, pezzi, True)
        self.assertEqual(messaggi[0].chiave, (TIPO_FRAME, 1, 111))
        self.assertIsNone(messaggi[0].t_ultimo_ns)
        self.assertEqual(messaggi[0].t_primo_ns, 10)
        self.assertEqual(contatori.illeggibili, 0)

    def test_ritrasmissione_contata_nel_messaggio(self) -> None:
        pezzi = pezzi_regolari(len(self.dati), 1448, 1_000, 10)
        ripetuto = (pezzi[2][0], pezzi[2][1], 999_999)                    # un pacchetto rimandato molto dopo
        messaggi, _ = _leggi(self.dati, pezzi + [ripetuto], True)
        colpito = next(m for m in messaggi if m.inizio <= ripetuto[0] < m.fine)
        self.assertEqual(colpito.ripetizioni, 1)
        self.assertNotEqual(colpito.t_ultimo_ns, 999_999)                 # conta la prima volta


class TestVersoPaziente(unittest.TestCase):
    """Dal server al PC: messaggi piccoli, spesso nello stesso pacchetto."""

    def test_messaggi_piccoli_nello_stesso_pacchetto(self) -> None:
        dati = RISPOSTA_HTTP + busta(mano(5, 10, 20, 30), False) + busta(giudizio(5, 10, 20, 40), False) \
            + busta(pong(3, 50, 60, 70), False)
        messaggi, _ = _leggi(dati, [(0, len(dati), 777)], False)
        self.assertEqual([(m.tipo, m.frame_id, m.orari) for m in messaggi],
                         [(TIPO_MANO, 5, (10, 20, 30)), (TIPO_GIUDIZIO, 5, (10, 20, 40)), (TIPO_PONG, 3, (50, 60, 70))])
        self.assertTrue(all(m.t_primo_ns == m.t_ultimo_ns == 777 and not m.al_server for m in messaggi))

    def test_frammenti_e_controllo_in_mezzo(self) -> None:
        corpo = mano(8, 1, 2, 3)
        dati = (RISPOSTA_HTTP + busta(corpo[:20], False, fin=False) + busta(b"x", False, codice=0x9)
                + busta(corpo[20:], False, codice=0x0))
        messaggi, contatori = _leggi(dati, [(0, len(dati), 5)], False)
        self.assertEqual([m.chiave for m in messaggi], [(TIPO_MANO, 8, 1)])
        self.assertEqual((messaggi[0].inizio, messaggi[0].fine), (len(RISPOSTA_HTTP), len(dati)))
        self.assertEqual(contatori.controllo, 1)

    def test_messaggi_estranei_compressi_e_di_testo(self) -> None:
        dati = (RISPOSTA_HTTP + busta(b"binario ma non PL", False) + busta(pong(1, 2, 3, 4), False, rsv=0x40)
                + busta(b"ciao", False, codice=0x1) + busta(mano(9, 1, 2, 3), False))
        messaggi, contatori = _leggi(dati, [(0, len(dati), 5)], False)
        self.assertEqual([m.chiave for m in messaggi], [(TIPO_MANO, 9, 1)])
        self.assertEqual((contatori.non_pl, contatori.compressi), (2, 1))

    def test_maschera_nel_verso_sbagliato(self) -> None:
        dati = RISPOSTA_HTTP + busta(mano(9, 1, 2, 3), True)         # il server non maschera mai
        messaggi, contatori = _leggi(dati, [(0, len(dati), 5)], False)
        self.assertEqual(messaggi, [])
        self.assertGreaterEqual(contatori.risincronizzazioni, 1)


class TestIntestazionePL(unittest.TestCase):
    def test_casi_non_validi(self) -> None:
        self.assertIsNone(leggi_intestazione_pl(b""))
        self.assertIsNone(leggi_intestazione_pl(b"XX\x01\x01" + b"\x00" * 30))
        self.assertIsNone(leggi_intestazione_pl(b"PL\x02\x01" + b"\x00" * 30))        # versione 2
        self.assertIsNone(leggi_intestazione_pl(b"PL\x01\x06" + b"\x00" * 30))        # RICEVUTA: mai su TCP
        self.assertIsNone(leggi_intestazione_pl(mano(1, 2, 3, 4)[:30]))               # orari incompleti

    @unittest.skipUnless(_PROTOCOLLO_SERVER.is_file() and importlib.util.find_spec("numpy") is not None,
                         "serve ..\\SERVER IA\\protocollo.py con numpy")
    def test_d_accordo_con_il_protocollo_del_server(self) -> None:
        import numpy as np
        specifica = importlib.util.spec_from_file_location("protocollo_del_server", _PROTOCOLLO_SERVER)
        assert specifica is not None and specifica.loader is not None
        protocollo = importlib.util.module_from_spec(specifica)
        sys.modules[specifica.name] = protocollo              # le dataclass cercano il modulo qui
        self.addCleanup(sys.modules.pop, specifica.name, None)
        specifica.loader.exec_module(protocollo)
        casi = (
            (protocollo.codifica_frame(protocollo.MessaggioFrame(7, 11, b"\xff\xd8jpeg")), (TIPO_FRAME, 7, (11,))),
            (protocollo.codifica_mano(protocollo.MessaggioMano(
                8, 11, 12, 13, True, True, np.zeros((20, 7), dtype=np.float32))), (TIPO_MANO, 8, (11, 12, 13))),
            (protocollo.codifica_giudizio(protocollo.MessaggioGiudizio(9, 11, 12, 16, 1, 2, 1, 0.5, True)),
             (TIPO_GIUDIZIO, 9, (11, 12, 16))),
            (protocollo.codifica_ping(protocollo.MessaggioPing(3, 21)), (TIPO_PING, 3, (21,))),
            (protocollo.codifica_pong(protocollo.MessaggioPong(3, 21, 22, 23)), (TIPO_PONG, 3, (21, 22, 23))),
        )
        for dati, atteso in casi:
            with self.subTest(tipo=atteso[0]):
                self.assertEqual(leggi_intestazione_pl(dati[:40]), atteso)


if __name__ == "__main__":
    unittest.main()
