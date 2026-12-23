"""Controlli di flussi_tcp.py: byte rimessi in fila, orario di prima vista, ripetizioni e buchi."""

from __future__ import annotations

import random
import unittest

from flussi_tcp import FlussoTcp, TabellaFlussi, Verso
from pacchetti_tcp import FLAG_ACK, FLAG_SYN, SegmentoTcp

_VERSO = Verso("10.10.1.2", 50000, "10.10.2.2", 8765)
_DATI = bytes(range(256)) * 16                    # 4096 byte riconoscibili


def _segmento(tempo_ns: int, seq: int, dati: bytes = b"", flag: int = FLAG_ACK,
              porta_sorgente: int = 50000, ttl: int = 64) -> SegmentoTcp:
    return SegmentoTcp(tempo_ns, "10.10.1.2", porta_sorgente, "10.10.2.2", 8765, seq & 0xFFFFFFFF, flag,
                       memoryview(dati), len(dati), ttl)


def _flusso(*segmenti: SegmentoTcp) -> FlussoTcp:
    flusso = FlussoTcp(_VERSO, 0)
    for segmento in segmenti:
        flusso.aggiungi(segmento)
    return flusso


class TestInFila(unittest.TestCase):
    def test_in_ordine_con_syn(self) -> None:
        flusso = _flusso(_segmento(1, 999, flag=FLAG_SYN), _segmento(10, 1000, _DATI[:1000]),
                         _segmento(20, 2000, _DATI[1000:2500]))
        self.assertEqual(flusso.lunghezza, 2500)
        self.assertEqual(flusso.byte(0, 2500), _DATI[:2500])
        self.assertEqual(flusso.byte(990, 20), _DATI[990:1010])               # a cavallo di due pacchetti
        self.assertEqual((flusso.tempo_byte(999), flusso.tempo_byte(1000)), (10, 20))
        self.assertEqual(flusso.tempo_completo(0, 1000), 10)
        self.assertEqual(flusso.tempo_completo(0, 1001), 20)
        self.assertEqual(flusso.ripetuti, 0)

    def test_fuori_ordine(self) -> None:
        flusso = _flusso(_segmento(1, 999, flag=FLAG_SYN), _segmento(20, 2000, _DATI[1000:2000]),
                         _segmento(30, 1000, _DATI[:1000]))
        self.assertEqual(flusso.byte(0, 2000), _DATI[:2000])
        self.assertEqual(flusso.tempo_completo(0, 2000), 30)
        self.assertEqual(flusso.tempo_byte(1500), 20)

    def test_ripetizione_unita_non_cambia_gli_orari(self) -> None:
        # Due pacchetti, poi TCP li rimanda insieme in uno solo: contano le prime volte
        flusso = _flusso(_segmento(1, 0, _DATI[:1000]), _segmento(2, 1000, _DATI[1000:2000]),
                         _segmento(10, 0, _DATI[:2000]))
        self.assertEqual((flusso.tempo_byte(500), flusso.tempo_byte(1500)), (1, 2))
        self.assertEqual(flusso.tempo_completo(0, 2000), 2)
        self.assertEqual(flusso.ripetuti, 1)
        self.assertEqual(flusso.ripetizioni(0, 2000), 1)
        self.assertEqual(flusso.ripetizioni(2000, 3000), 0)

    def test_ripetizione_che_riempie_un_buco(self) -> None:
        flusso = _flusso(_segmento(1, 0, _DATI[:1000]), _segmento(3, 2000, _DATI[2000:3000]),
                         _segmento(9, 500, _DATI[500:2500]))       # copre il buco e un po' dei vicini
        self.assertEqual(flusso.byte(0, 3000), _DATI[:3000])
        self.assertEqual((flusso.tempo_byte(800), flusso.tempo_byte(1500), flusso.tempo_byte(2200)), (1, 9, 3))
        self.assertEqual(flusso.tempo_completo(0, 3000), 9)
        self.assertEqual(flusso.ripetuti, 1)

    def test_buco_nella_cattura(self) -> None:
        flusso = _flusso(_segmento(1, 0, _DATI[:1000]), _segmento(3, 2000, _DATI[2000:3000]))
        self.assertIsNone(flusso.tempo_completo(0, 3000))
        self.assertEqual(flusso.tempo_completo(2000, 3000), 3)
        self.assertIsNone(flusso.byte(900, 200))
        self.assertEqual(flusso.contiguo(0, 5000), _DATI[:1000])
        self.assertEqual(flusso.prossimo_coperto(1200), 2000)
        self.assertEqual(flusso.prossimo_coperto(500), 500)
        self.assertIsNone(flusso.prossimo_coperto(3000))
        self.assertIsNone(flusso.tempo_byte(1500))

    def test_numeri_di_sequenza_che_ripartono_da_zero(self) -> None:
        isn = (1 << 32) - 600
        flusso = _flusso(_segmento(1, isn, flag=FLAG_SYN), _segmento(2, isn + 1, _DATI[:1000]),
                         _segmento(3, isn + 1001, _DATI[1000:2000]))       # questo supera 2^32
        self.assertEqual(flusso.lunghezza, 2000)
        self.assertEqual(flusso.byte(0, 2000), _DATI[:2000])

    def test_cattura_partita_a_connessione_aperta(self) -> None:
        flusso = _flusso(_segmento(5, 77_000, _DATI[100:600]), _segmento(4, 76_900, _DATI[:100]))
        self.assertEqual(flusso.byte(0, 600), _DATI[:600])      # si conta dal primo byte visto

    def test_pacchetto_tagliato_dalla_cattura(self) -> None:
        tagliato = SegmentoTcp(1, "10.10.1.2", 50000, "10.10.2.2", 8765, 0, FLAG_ACK, memoryview(_DATI[:100]), 1448)
        flusso = _flusso(tagliato)
        self.assertEqual((flusso.troncati, flusso.lunghezza), (1, 100))


class TestConfrontoCasuale(unittest.TestCase):
    """Pacchetti a caso (fuori ordine, ripetuti, sovrapposti, con buchi) contro un modello byte per byte."""

    def test_contro_il_modello(self) -> None:
        caso = random.Random(20261020)
        for prova in range(150):
            with self.subTest(prova=prova):
                lunghezza = caso.randint(1, 6000)
                dati = bytes(caso.getrandbits(8) for _ in range(lunghezza))
                isn = caso.choice([caso.getrandbits(32), (1 << 32) - caso.randint(1, 3000)])
                pezzi = []
                for _ in range(caso.randint(1, 40)):
                    inizio = caso.randint(0, lunghezza - 1)
                    pezzi.append((inizio, min(lunghezza, inizio + caso.randint(1, 1500)), caso.randint(1, 1000)))
                prima_vista = [None] * lunghezza       # il modello: orario di prima vista di ogni byte
                for inizio, fine, tempo in sorted(pezzi, key=lambda p: p[2]):
                    for posizione in range(inizio, fine):
                        if prima_vista[posizione] is None:
                            prima_vista[posizione] = tempo
                segmenti = [_segmento(0, isn, flag=FLAG_SYN)] + [
                    _segmento(t, isn + 1 + a, dati[a:b]) for a, b, t in pezzi]
                tabella = TabellaFlussi()
                tabella.aggiungi_tutti(segmenti)
                flusso = tabella.flussi[0]
                for posizione in range(lunghezza):
                    self.assertEqual(flusso.tempo_byte(posizione), prima_vista[posizione])
                a, b = sorted(caso.sample(range(lunghezza + 1), 2)) if lunghezza > 1 else (0, 1)
                attesi = prima_vista[a:b]
                self.assertEqual(flusso.tempo_completo(a, b), None if None in attesi else max(attesi))
                self.assertEqual(flusso.byte(a, b - a), None if None in attesi else dati[a:b])


class TestTrafficoAU(unittest.TestCase):
    def test_stesso_verso_con_due_ttl(self) -> None:
        tabella = TabellaFlussi()
        tabella.aggiungi_tutti([_segmento(1, 0, b"abc", ttl=127), _segmento(2, 0, b"abc", ttl=126),
                                _segmento(3, 5, b"x", porta_sorgente=50001, ttl=127)])
        self.assertEqual(tabella.versi_a_u(), ["10.10.1.2:50000 > 10.10.2.2:8765 (TTL 126, 127)"])

    def test_traffico_normale(self) -> None:
        tabella = TabellaFlussi()
        tabella.aggiungi_tutti([_segmento(1, 0, b"abc"), _segmento(2, 3, b"def")])
        self.assertEqual(tabella.versi_a_u(), [])


class TestTabella(unittest.TestCase):
    def test_connessioni_distinte_e_syn_ripetuto(self) -> None:
        tabella = TabellaFlussi()
        tabella.aggiungi_tutti([
            _segmento(1, 100, flag=FLAG_SYN), _segmento(2, 100, flag=FLAG_SYN),     # SYN ripetuto: stessa connessione
            _segmento(3, 101, b"abc"),
            _segmento(9, 5000, flag=FLAG_SYN), _segmento(10, 5001, b"defg"),        # nuova connessione, stesse porte
            _segmento(4, 7, b"altro", porta_sorgente=50001),
        ])
        self.assertEqual(len(tabella.flussi), 3)
        self.assertEqual([f.byte(0, f.lunghezza) for f in tabella.flussi], [b"abc", b"altro", b"defg"])

    def test_ordine_di_orario_anche_se_il_file_e_mescolato(self) -> None:
        tabella = TabellaFlussi()
        tabella.aggiungi_tutti([_segmento(50, 0, _DATI[:1000]), _segmento(10, 0, _DATI[:1000])])
        self.assertEqual(tabella.flussi[0].tempo_completo(0, 1000), 10)


if __name__ == "__main__":
    unittest.main()
