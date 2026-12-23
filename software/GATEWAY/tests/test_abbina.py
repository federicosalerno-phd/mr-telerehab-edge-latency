"""Controlli di abbina.py: t1-t12 al posto giusto, formule che tornano, scarti tra gli orologi."""

from __future__ import annotations

import csv
import importlib.util
import tempfile
import unittest
from pathlib import Path
from typing import Optional

from abbina import (
    ArriviPaziente, abbina, conteggi, jitter, jitter_rfc3550, leggi_arrivi_paziente, righe_frame, righe_giudizi,
    righe_messaggi,
    righe_ping, salti, scarti_orologi, serie, statistiche,
)
from websocket_pl import TIPO_FRAME, TIPO_GIUDIZIO, TIPO_MANO, TIPO_PING, TIPO_PONG, MessaggioVisto

MS = 1_000_000
US = 1_000
T1 = 1_760_000_000_000_000_000
# Un frame con orari "veri" (tutti gli orologi d'accordo): vedi la docstring di abbina.py
T2, T3 = T1 + 1 * MS, T1 + 1 * MS + 50 * US
T4, T5 = T3 + 450 * US, T3 + 450 * US + 13_500 * US
T7, T9, T11 = T5 + 400 * US, T5 + 450 * US, T5 + 1_000 * US
T6 = T4 + 30 * MS
T8, T10, T12 = T6 + 400 * US, T6 + 460 * US, T6 + 960 * US


def _visto(tipo: int, frame_id: int, orari: tuple, al_server: bool, t_ultimo: Optional[int],
           t_primo: Optional[int] = None, connessione: str = "a", ripetizioni: int = 0) -> MessaggioVisto:
    return MessaggioVisto(tipo, frame_id, orari, al_server, connessione, 0, 600,
                          t_ultimo if t_primo is None else t_primo, t_ultimo, ripetizioni)


def _un_frame(connessione_server: str = "a") -> tuple:
    """I messaggi di un frame visti sulle due schede (lato server con un'altra connessione = NAT)."""
    paziente = [
        _visto(TIPO_FRAME, 1, (T1,), True, T2, t_primo=T2 - 300 * US),
        _visto(TIPO_MANO, 1, (T1, T4, T5), False, T9),
        _visto(TIPO_GIUDIZIO, 1, (T1, T4, T6), False, T10),
    ]
    server = [
        _visto(TIPO_FRAME, 1, (T1,), True, T3, connessione=connessione_server, ripetizioni=2),
        _visto(TIPO_MANO, 1, (T1, T4, T5), False, T7, connessione=connessione_server),
        _visto(TIPO_GIUDIZIO, 1, (T1, T4, T6), False, T8, connessione=connessione_server),
    ]
    arrivi = ArriviPaziente({(TIPO_MANO, 1, T1): T11, (TIPO_GIUDIZIO, 1, T1): T12}, {})
    return paziente, server, arrivi


class TestRigheFrame(unittest.TestCase):
    def test_orari_e_tempi_di_un_frame(self) -> None:
        paziente, server, arrivi = _un_frame(connessione_server="altra (NAT)")
        [riga] = righe_frame(abbina(paziente, server), arrivi)
        self.assertEqual([riga[f"t{n}_ns"] for n in (1, 2, 3, 4, 5, 7, 9, 11)], [T1, T2, T3, T4, T5, T7, T9, T11])
        self.assertEqual((riga["gateway_andata_us"], riga["server_us"], riga["gateway_ritorno_us"]),
                         (50.0, 13_500.0, 50.0))
        self.assertEqual((riga["rete_lato_paziente_us"], riga["rete_lato_server_us"], riga["totale_us"]),
                         (1_550.0, 850.0, 16_000.0))
        somma = sum(riga[c] for c in ("rete_lato_paziente_us", "gateway_andata_us", "rete_lato_server_us",
                                      "server_us", "gateway_ritorno_us"))
        self.assertAlmostEqual(somma, riga["totale_us"], places=6)
        self.assertEqual((riga["durata_passaggio_us"], riga["ripetuti_lato_server"]), (300.0, 2))
        self.assertEqual([riga[f"tratto_{nome}_us"] for nome in ("pc_gateway", "gateway_server", "server_gateway",
                                                                  "gateway_pc")], [1_000.0, 450.0, 400.0, 550.0])

    def test_giudizio(self) -> None:
        paziente, server, arrivi = _un_frame()
        [riga] = righe_giudizi(abbina(paziente, server), arrivi)
        self.assertEqual([riga[f"t{n}_ns"] for n in (1, 2, 3, 4, 6, 8, 10, 12)], [T1, T2, T3, T4, T6, T8, T10, T12])
        self.assertEqual((riga["server_us"], riga["gateway_ritorno_us"], riga["totale_us"]),
                         (30_000.0, 60.0, 32_460.0))
        self.assertEqual((riga["rete_lato_paziente_us"], riga["rete_lato_server_us"]), (1_500.0, 850.0))
        self.assertEqual((riga["tratto_server_gateway_us"], riga["tratto_gateway_pc_us"]), (400.0, 500.0))

    def test_messaggio_visto_da_un_solo_lato_e_senza_pc(self) -> None:
        paziente, server, _ = _un_frame()
        abb = abbina(paziente, server[1:])                         # FRAME perso dal lato server
        [riga] = righe_frame(abb, None)
        self.assertEqual((riga["t3_ns"], riga["gateway_andata_us"], riga["rete_lato_server_us"]), ("", "", ""))
        self.assertEqual((riga["t11_ns"], riga["totale_us"]), ("", ""))
        self.assertEqual(riga["server_us"], 13_500.0)              # t4 e t5 viaggiano dentro MANO
        numeri = conteggi(abb)
        self.assertEqual((numeri["frame"]["visti_in_entrata"], numeri["frame"]["abbinati"]), (1, 0))
        self.assertEqual(numeri["mano"]["abbinati"], 1)

    def test_doppioni_e_tabella_messaggi(self) -> None:
        paziente, server, _ = _un_frame()
        abb = abbina(paziente + paziente[:1], server)
        self.assertEqual(abb.doppioni, 1)
        righe = righe_messaggi(abb)
        self.assertEqual([r["tipo"] for r in righe], ["frame", "mano", "giudizio"])
        self.assertEqual(righe[0]["attraversamento_us"], 50.0)
        self.assertEqual(righe[1]["verso"], "al_paziente")


class TestPing(unittest.TestCase):
    @staticmethod
    def _ping(seq: int, t_a: int, andata_us: int, ritorno_us: int) -> tuple:
        """Un PING con orologi sfasati: gateway +5 ms, server −2 ms rispetto al PC."""
        g1 = t_a + andata_us * US
        g2 = g1 + 20 * US
        t_b = g2 + 150 * US
        t_c = t_b + 30 * US
        g3 = t_c + 150 * US
        g4 = g3 + 20 * US
        t_d = g4 + ritorno_us * US
        gw, srv = 5 * MS, -2 * MS
        paziente = [_visto(TIPO_PING, seq, (t_a,), True, g1 + gw),
                    _visto(TIPO_PONG, seq, (t_a, t_b + srv, t_c + srv), False, g4 + gw)]
        server = [_visto(TIPO_PING, seq, (t_a,), True, g2 + gw),
                  _visto(TIPO_PONG, seq, (t_a, t_b + srv, t_c + srv), False, g3 + gw)]
        return paziente, server, ((TIPO_PONG, seq, t_a), t_d)

    def test_scarti_e_giri(self) -> None:
        paziente, server, (chiave, t_d) = self._ping(0, T1, 100, 100)
        [riga] = righe_ping(abbina(paziente, server), ArriviPaziente({}, {chiave: t_d}))
        self.assertEqual((riga["scarto_gateway_pc_us"], riga["giro_lato_paziente_us"]), (5_000.0, 200.0))
        self.assertEqual((riga["scarto_server_gateway_us"], riga["giro_lato_server_us"]), (-7_000.0, 300.0))
        self.assertEqual((riga["gateway_andata_us"], riga["gateway_ritorno_us"]), (20.0, 20.0))

    def test_solo_i_ping_veloci_contano(self) -> None:
        paziente, server, arrivi_pong = [], [], {}
        for seq in range(20):
            lento = seq % 4 == 0                                   # in coda dietro un'immagine: andata lunga
            p, s, (chiave, t_d) = self._ping(seq, T1 + seq * 1_000 * MS, 3_000 if lento else 100 + seq, 100 + seq)
            paziente += p
            server += s
            arrivi_pong[chiave] = t_d
        scarti = scarti_orologi(righe_ping(abbina(paziente, server), ArriviPaziente({}, arrivi_pong)))
        self.assertAlmostEqual(scarti["scarto_gateway_pc_us"], 5_000.0, delta=1.0)
        self.assertEqual(scarti["incertezza_gateway_pc_us"], 102.0)   # tenuti i giri da 202 e 204 µs
        self.assertAlmostEqual(scarti["scarto_server_gateway_us"], -7_000.0, delta=1.0)

    def test_l_incertezza_contiene_lo_scarto_vero(self) -> None:
        # Tra i PING veloci: uno simmetrico (giro 200 µs) e tre con tutto il ritardo in andata
        # (giro 210 µs). La mediana si sposta di 105 µs, ma lo scarto vero (5000 µs) deve
        # restare dentro l'incertezza. Gli altri 16 PING sono lenti e non contano.
        paziente, server, arrivi_pong = [], [], {}
        ritardi = [(100, 100), (210, 0), (210, 0), (210, 0)] + [(3_000, 100)] * 16
        for seq, (andata, ritorno) in enumerate(ritardi):
            p, s, (chiave, t_d) = self._ping(seq, T1 + seq * 1_000 * MS, andata, ritorno)
            paziente += p
            server += s
            arrivi_pong[chiave] = t_d
        scarti = scarti_orologi(righe_ping(abbina(paziente, server), ArriviPaziente({}, arrivi_pong)))
        self.assertLessEqual(abs(scarti["scarto_gateway_pc_us"] - 5_000.0), scarti["incertezza_gateway_pc_us"])

    def test_senza_ping(self) -> None:
        self.assertEqual(scarti_orologi([])["scarto_gateway_pc_us"], None)


class TestFileDelPaziente(unittest.TestCase):
    def test_lettura_dei_csv(self) -> None:
        with tempfile.TemporaryDirectory() as cartella:
            with (Path(cartella) / "paziente_messaggi.csv").open("w", newline="", encoding="utf-8") as file:
                scrittore = csv.writer(file)
                scrittore.writerow(["tipo", "frame_id", "t1_ns", "t4_ns", "t_arrivo_ns"])
                scrittore.writerow(["mano", 1, T1, T4, T11])
                scrittore.writerow(["giudizio", 1, T1, T4, T12])
            with (Path(cartella) / "paziente_ping.csv").open("w", newline="", encoding="utf-8") as file:
                scrittore = csv.writer(file)
                scrittore.writerow(["seq", "t_a_ns", "t_d_ns"])
                scrittore.writerow([0, 5, 9])
            arrivi = leggi_arrivi_paziente(Path(cartella))
        self.assertEqual(arrivi.messaggi, {(TIPO_MANO, 1, T1): T11, (TIPO_GIUDIZIO, 1, T1): T12})
        self.assertEqual(arrivi.pong, {(TIPO_PONG, 0, 5): 9})


class TestJitter(unittest.TestCase):
    def test_valori_noti_e_buchi(self) -> None:
        # Coppie vicine con entrambi i valori: (10, 12) e (15, 11). Il buco spezza le altre due.
        risultato = jitter([10.0, 12.0, None, 15.0, 11.0])
        self.assertEqual(risultato, {"n_coppie": 2, "jitter_medio": 3.0, "jitter_p95": 3.9, "pdv_p95": 4.55})
        self.assertEqual(salti([10.0, 12.0, None, 15.0, 11.0]), [2.0, 4.0])

    def test_lo_scarto_tra_gli_orologi_si_cancella(self) -> None:
        # Tratto in un solo verso: ritardo vero + 5 s di scarto tra gli orologi. Il jitter non cambia.
        veri = [1_000.0, 1_300.0, 1_000.0, 1_050.0]
        con_scarto = [v + 5_000_000.0 for v in veri]
        self.assertEqual(jitter(con_scarto, con_pdv=False), jitter(veri, con_pdv=False))
        self.assertNotIn("pdv_p95", jitter(veri, con_pdv=False))

    def test_pochi_valori(self) -> None:
        self.assertEqual(jitter([]), {"n_coppie": 0, "jitter_medio": None, "jitter_p95": None, "pdv_p95": None})
        self.assertEqual(jitter([5.0]), {"n_coppie": 0, "jitter_medio": None, "jitter_p95": None, "pdv_p95": 0.0})

    def test_serie_dalle_righe(self) -> None:
        righe = [{"x": 1.5}, {"x": ""}, {"x": "2"}]
        self.assertEqual(serie(righe, "x"), [1.5, None, 2.0])

    def test_frame_sparito_o_connessione_nuova(self) -> None:
        # Frame 3 sparito da tutte e due le catture; poi una connessione nuova riparte da 0
        righe = [{"frame_id": i, "x": v} for i, v in ((1, 10.0), (2, 12.0), (4, 30.0), (5, 31.0), (0, 50.0), (1, 52.0))]
        valori = serie(righe, "x", solo_consecutivi=True)
        self.assertEqual(valori, [10.0, 12.0, None, 30.0, 31.0, None, 50.0, 52.0])
        self.assertEqual(salti(valori), [2.0, 1.0, 2.0])               # niente 2→4 né 5→0
        self.assertEqual(jitter(valori)["pdv_p95"], jitter(serie(righe, "x"))["pdv_p95"])   # il PDV non cambia


    def test_jitter_rfc3550(self) -> None:
        # J parte da 0: con |D| = 16, 16 → J = 1, poi 1 + 15/16 = 1,9375; media di J = 1,46875
        self.assertEqual(jitter_rfc3550([16.0, 16.0]), (1.938, 1.469))
        # con |D| sempre uguale J tende a |D|: dopo 200 coppie è a meno dello 0,1 % (15/16)^200 ≈ 2,5e-6
        finale, media = jitter_rfc3550([800.0] * 200)
        self.assertAlmostEqual(finale, 800.0, places=2)
        self.assertLess(media, 800.0)                       # la partenza da 0 abbassa un po' la media
        self.assertGreater(media, 0.9 * 800.0)
        # un salto solo alza J di 1/16 del salto, poi J torna giù: il J finale "dimentica"
        finale, _ = jitter_rfc3550([100.0] * 300 + [16_100.0] + [100.0] * 100)
        self.assertAlmostEqual(finale, 100.0 + 16_000 / 16 * (15 / 16) ** 100, places=2)
        self.assertEqual(jitter_rfc3550([]), (None, None))


class TestStatistiche(unittest.TestCase):
    def test_vuota(self) -> None:
        self.assertEqual(statistiche([])["mediana"], None)

    @unittest.skipUnless(importlib.util.find_spec("numpy") is not None, "serve numpy per il confronto")
    def test_come_numpy(self) -> None:
        import numpy as np
        valori = [3.2, 1.0, 7.5, 2.25, 9.0, 4.4, 4.4]
        risultato = statistiche(valori)
        self.assertAlmostEqual(risultato["mediana"], round(float(np.median(valori)), 3))
        self.assertAlmostEqual(risultato["p95"], round(float(np.percentile(valori, 95)), 3))
        self.assertAlmostEqual(risultato["media"], round(float(np.mean(valori)), 3))
        self.assertEqual(risultato["massimo"], 9.0)


if __name__ == "__main__":
    unittest.main()
