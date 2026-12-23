"""Controlli di analisi_gateway.py: dalle catture ai file dei risultati, con orari noti in anticipo."""

from __future__ import annotations

import csv
import json
import tempfile
import unittest
from pathlib import Path
from typing import List, Sequence, Tuple

from analisi_gateway import ConfigAnalisi, analizza, da_riga_di_comando
from messaggi_finti import (
    PAZIENTE, PAZIENTE_OROLOGIO, RICHIESTA_HTTP, RISPOSTA_HTTP, SERVER, SERVER_OROLOGIO, Pezzo, busta, frame,
    giudizio, mano, ping, pong, scrivi_cattura, scrivi_connessioni,
)
from scrivi_pcap import ScrittoreCattura, pacchetto_tcp

US = 1_000
T1 = 1_760_000_000_000_000_000
T2_PRIMO, T2 = T1 + 600 * US, T1 + 900 * US
T3_PRIMO, T3 = T2_PRIMO + 40 * US, T2 + 40 * US
T4, T5, T6 = T3 + 500 * US, T3 + 14_000 * US, T3 + 31_000 * US
T7, T9, T11 = T5 + 300 * US, T5 + 330 * US, T5 + 800 * US
T8, T10, T12 = T6 + 300 * US, T6 + 335 * US, T6 + 800 * US
T_A = T1 + 2_000 * US
G1, G2, T_B, T_C, G3, G4, T_D = (T_A + d * US for d in (100, 120, 300, 320, 500, 520, 620))


def _pezzi(blocchi: Sequence[Tuple[int, int, int]]) -> List[Pezzo]:
    """Blocchi consecutivi (lunghezza, primo orario, ultimo orario) → pacchetti da 1448 byte."""
    pezzi: List[Pezzo] = []
    posizione = 0
    for lunghezza, primo, ultimo in blocchi:
        inizi = list(range(posizione, posizione + lunghezza, 1448))
        for indice, inizio in enumerate(inizi):
            tempo = primo + (ultimo - primo) * indice // max(len(inizi) - 1, 1)
            pezzi.append((inizio, min(inizio + 1448, posizione + lunghezza), tempo))
        posizione += lunghezza
    return pezzi


class TestAnalisiCompleta(unittest.TestCase):
    def setUp(self) -> None:
        self._cartella = tempfile.TemporaryDirectory()
        self.addCleanup(self._cartella.cleanup)
        self.base = Path(self._cartella.name)
        self.catture = self.base / "lab_prova_gateway_20261022_101500"
        self.catture.mkdir()
        al_server = [busta(frame(1, T1, 5000), True), busta(ping(0, T_A), True)]
        al_paziente = [busta(mano(1, T1, T4, T5), False), busta(giudizio(1, T1, T4, T6), False),
                       busta(pong(0, T_A, T_B, T_C), False)]
        dati_s = RICHIESTA_HTTP + b"".join(al_server)
        dati_p = RISPOSTA_HTTP + b"".join(al_paziente)
        lunghezze_s = [len(RICHIESTA_HTTP)] + [len(b) for b in al_server]
        lunghezze_p = [len(RISPOSTA_HTTP)] + [len(b) for b in al_paziente]
        scrivi_cattura(self.catture / "lato_paziente_eno1.pcap",
                       (dati_s, _pezzi(list(zip(lunghezze_s, (10, T2_PRIMO, G1), (10, T2, G1))))),
                       (dati_p, _pezzi(list(zip(lunghezze_p, (20, T9, T10, G4), (20, T9, T10, G4))))))
        scrivi_cattura(self.catture / "lato_server_ens1.pcapng",
                       (dati_s, _pezzi(list(zip(lunghezze_s, (11, T3_PRIMO, G2), (11, T3, G2))))),
                       (dati_p, _pezzi(list(zip(lunghezze_p, (19, T7, T8, G3), (19, T7, T8, G3))))),
                       isn=(4_294_967_000, 77), formato="pcapng")      # numerazione che riparte da zero
        self.pc = self.base / "lab_prova_paziente_20261022_101503"
        self.pc.mkdir()
        with (self.pc / "paziente_messaggi.csv").open("w", newline="", encoding="utf-8") as file:
            scrittore = csv.writer(file)
            scrittore.writerow(["tipo", "frame_id", "t1_ns", "t_arrivo_ns"])
            scrittore.writerows([["mano", 1, T1, T11], ["giudizio", 1, T1, T12]])
        with (self.pc / "paziente_ping.csv").open("w", newline="", encoding="utf-8") as file:
            scrittore = csv.writer(file)
            scrittore.writerow(["seq", "t_a_ns", "t_d_ns"])
            scrittore.writerow([0, T_A, T_D])

    def _leggi(self, cartella: Path, nome: str) -> List[dict]:
        with (cartella / nome).open(encoding="utf-8", newline="") as file:
            return list(csv.DictReader(file))

    def test_dalla_riga_di_comando_ai_risultati(self) -> None:
        cfg = da_riga_di_comando(["--catture", str(self.catture), "--paziente", str(self.pc),
                                  "--cartella-misure", str(self.base / "misure")])
        self.assertEqual(cfg.nome_prova, "lab_prova")
        risultati = analizza(cfg)
        self.assertTrue(risultati.name.startswith("lab_prova_gateway_"))

        [riga] = self._leggi(risultati, "gateway_frame.csv")
        attesi = {"t1_ns": T1, "t2_ns": T2, "t3_ns": T3, "t4_ns": T4, "t5_ns": T5, "t7_ns": T7, "t9_ns": T9,
                  "t11_ns": T11, "t2_primo_ns": T2_PRIMO, "t3_primo_ns": T3_PRIMO}
        self.assertEqual({nome: int(riga[nome]) for nome in attesi}, attesi)
        self.assertEqual(float(riga["gateway_andata_us"]), 40.0)
        self.assertEqual(float(riga["gateway_ritorno_us"]), 30.0)
        self.assertEqual(float(riga["durata_passaggio_us"]), 300.0)
        self.assertEqual(float(riga["totale_us"]), (T11 - T1) / 1000)

        [giudizio_riga] = self._leggi(risultati, "gateway_giudizi.csv")
        self.assertEqual([int(giudizio_riga[f"t{n}_ns"]) for n in (6, 8, 10, 12)], [T6, T8, T10, T12])

        [ping_riga] = self._leggi(risultati, "gateway_ping.csv")
        self.assertEqual([int(ping_riga[c]) for c in ("g1_ns", "g2_ns", "g3_ns", "g4_ns", "t_d_ns")],
                         [G1, G2, G3, G4, T_D])
        self.assertEqual(float(ping_riga["giro_lato_paziente_us"]), 200.0)

        info = json.loads((risultati / "run_info.json").read_text(encoding="utf-8"))
        self.assertEqual(info["catture"]["lato_paziente"]["formato"], "pcap")
        self.assertEqual(info["catture"]["lato_server"]["formato"], "pcapng")
        self.assertEqual(len(info["catture"]["lato_server"]["sha256"]), 64)
        messaggi = info["riepilogo"]["messaggi"]
        self.assertEqual({nome: numeri["abbinati"] for nome, numeri in messaggi.items()},
                         {"frame": 1, "mano": 1, "giudizio": 1, "ping": 1, "pong": 1})
        self.assertEqual(info["riepilogo"]["arrivi_dal_pc_paziente"], {"t11": 1, "t12": 1, "t_d": 1})
        self.assertEqual(info["riepilogo"]["tempi_us"]["gateway_andata_us"]["mediana"], 40.0)
        self.assertEqual(float(riga["tratto_pc_gateway_us"]), (T2 - T1) / 1000)
        variazioni = info["riepilogo"]["jitter_us"]
        self.assertEqual(variazioni["totale_mano_us"], {"n_coppie": 0, "jitter_medio": None, "jitter_p95": None,
                                                        "pdv_p95": 0.0})       # un frame solo: nessuna coppia
        self.assertNotIn("pdv_p95", variazioni["tratto_gateway_pc_mano_us"])  # due orologi: solo il jitter
        self.assertEqual(info["riepilogo"]["avvisi"], [])
        self.assertEqual(len(self._leggi(risultati, "gateway_messaggi.csv")), 5)

    def test_traffico_a_u_segnalato(self) -> None:
        # Sul lato paziente il verso server → PC passa due volte: entra (TTL 64) ed esce (TTL 63)
        dati = RISPOSTA_HTTP + busta(mano(1, T1, T4, T5), False)
        percorso = self.base / "a_u.pcap"
        with ScrittoreCattura(percorso) as scrittore:
            for ttl, ritardo in ((64, 0), (63, 5_000 * US)):
                scrittore.scrivi(T9 + ritardo, pacchetto_tcp(*SERVER, *PAZIENTE, 9001, dati, ttl=ttl))
        cfg = ConfigAnalisi(percorso, self.catture / "lato_server_ens1.pcapng", nome_prova="a_u",
                            cartella_misure=self.base / "misure")
        info = json.loads((analizza(cfg) / "run_info.json").read_text(encoding="utf-8"))
        self.assertTrue(any("traffico a U" in avviso for avviso in info["riepilogo"]["avvisi"]))
        self.assertEqual(len(info["catture"]["lato_paziente"]["versi_a_u"]), 1)

    def test_senza_cartella_del_pc(self) -> None:
        cfg = ConfigAnalisi(self.catture / "lato_paziente_eno1.pcap", self.catture / "lato_server_ens1.pcapng",
                            nome_prova="solo_gateway", cartella_misure=self.base / "misure")
        [riga] = self._leggi(analizza(cfg), "gateway_frame.csv")
        self.assertEqual((riga["t11_ns"], riga["totale_us"]), ("", ""))
        self.assertEqual(float(riga["rete_lato_server_us"]), ((T7 - T3) - (T5 - T4)) / 1000)

    def _due_connessioni(self) -> Path:
        """Le catture di setUp, ma con PING e PONG su una connessione a parte (porta 8766), come dal 04/11."""
        cartella = self.base / "lab_orologio_gateway_20261104_101500"
        cartella.mkdir()

        def verso(blocchi: Sequence[bytes], primi: Sequence[int], ultimi: Sequence[int], risposta: bool
                  ) -> Tuple[bytes, List[Pezzo]]:
            testa = RISPOSTA_HTTP if risposta else RICHIESTA_HTTP
            lunghezze = [len(testa)] + [len(b) for b in blocchi]
            return testa + b"".join(blocchi), _pezzi(list(zip(lunghezze, primi, ultimi)))

        app_s, app_p = [busta(frame(1, T1, 5000), True)], [busta(mano(1, T1, T4, T5), False),
                                                          busta(giudizio(1, T1, T4, T6), False)]
        orologio_s, orologio_p = [busta(ping(0, T_A), True)], [busta(pong(0, T_A, T_B, T_C), False)]
        scrivi_connessioni(cartella / "lato_paziente_eno1.pcap", [
            (PAZIENTE, SERVER, verso(app_s, (10, T2_PRIMO), (10, T2), False),
             verso(app_p, (20, T9, T10), (20, T9, T10), True)),
            (PAZIENTE_OROLOGIO, SERVER_OROLOGIO, verso(orologio_s, (12, G1), (12, G1), False),
             verso(orologio_p, (22, G4), (22, G4), True))])
        scrivi_connessioni(cartella / "lato_server_ens1.pcap", [
            (PAZIENTE, SERVER, verso(app_s, (11, T3_PRIMO), (11, T3), False),
             verso(app_p, (19, T7, T8), (19, T7, T8), True)),
            (PAZIENTE_OROLOGIO, SERVER_OROLOGIO, verso(orologio_s, (13, G2), (13, G2), False),
             verso(orologio_p, (21, G3), (21, G3), True))])
        return cartella

    def test_ping_su_una_connessione_a_parte(self) -> None:
        # due connessioni tra gli stessi PC: ognuna si legge da sola, il verso lo dice la porta del server
        cartella = self._due_connessioni()
        cfg = da_riga_di_comando(["--catture", str(cartella), "--paziente", str(self.pc),
                                  "--cartella-misure", str(self.base / "misure")])
        self.assertEqual(cfg.porte, (8765, 8766))
        risultati = analizza(cfg)
        [ping_riga] = self._leggi(risultati, "gateway_ping.csv")
        self.assertEqual([int(ping_riga[c]) for c in ("g1_ns", "g2_ns", "g3_ns", "g4_ns", "t_d_ns")],
                         [G1, G2, G3, G4, T_D])
        [riga] = self._leggi(risultati, "gateway_frame.csv")
        self.assertEqual([int(riga[c]) for c in ("t2_ns", "t3_ns", "t7_ns", "t9_ns", "t11_ns")], [T2, T3, T7, T9, T11])
        info = json.loads((risultati / "run_info.json").read_text(encoding="utf-8"))
        for lato in ("lato_paziente", "lato_server"):
            self.assertEqual(info["catture"][lato]["messaggi_per_porta"],
                             {"8765": {"frame": 1, "giudizio": 1, "mano": 1}, "8766": {"ping": 1, "pong": 1}})
            self.assertEqual(info["catture"][lato]["versi_tcp"], 4)
        self.assertEqual({nome: numeri["abbinati"] for nome, numeri in info["riepilogo"]["messaggi"].items()},
                         {"frame": 1, "mano": 1, "giudizio": 1, "ping": 1, "pong": 1})
        self.assertEqual(info["riepilogo"]["avvisi"], [])
        # con la sola porta dell'app (come prima del 04/11) i PING sulla 8766 non si leggono
        vecchia = da_riga_di_comando(["--catture", str(cartella), "--porta-orologio", "0",
                                      "--cartella-misure", str(self.base / "misure_vecchie")])
        self.assertIsNone(vecchia.porta_orologio)
        info = json.loads((analizza(vecchia) / "run_info.json").read_text(encoding="utf-8"))
        self.assertEqual(info["riepilogo"]["messaggi"]["ping"]["abbinati"], 0)
        self.assertGreater(info["catture"]["lato_paziente"]["pacchetti_scartati"]["altra_porta"], 0)

    def test_catture_vecchie_danno_gli_stessi_risultati(self) -> None:
        # catture con la sola porta 8765 (PING con le immagini): leggere anche la 8766 non cambia niente
        cartelle = []
        for porta_orologio, nome in ((8766, "con_orologio"), (None, "senza_orologio")):
            cfg = ConfigAnalisi(self.catture / "lato_paziente_eno1.pcap", self.catture / "lato_server_ens1.pcapng",
                                self.pc, nome_prova=nome, cartella_misure=self.base / nome, porta_orologio=porta_orologio)
            cartelle.append(analizza(cfg))
        for nome_file in ("gateway_frame.csv", "gateway_giudizi.csv", "gateway_ping.csv", "gateway_messaggi.csv"):
            self.assertEqual((cartelle[0] / nome_file).read_text(encoding="utf-8"),
                             (cartelle[1] / nome_file).read_text(encoding="utf-8"), nome_file)
        info = json.loads((cartelle[0] / "run_info.json").read_text(encoding="utf-8"))
        self.assertEqual(info["catture"]["lato_paziente"]["messaggi_per_porta"],
                         {"8765": {"frame": 1, "giudizio": 1, "mano": 1, "ping": 1, "pong": 1}})

    def test_parametri_sbagliati(self) -> None:
        with self.assertRaises(ValueError):
            ConfigAnalisi(self.base / "non_esiste.pcap", self.catture / "lato_server_ens1.pcapng")
        with self.assertRaises(ValueError):
            ConfigAnalisi(self.catture / "lato_paziente_eno1.pcap", self.catture / "lato_server_ens1.pcapng",
                          nome_prova="con spazi")
        vuota = self.base / "cartella_vuota"
        vuota.mkdir()
        with self.assertRaises(ValueError):                 # cartella del PC senza i suoi file
            ConfigAnalisi(self.catture / "lato_paziente_eno1.pcap", self.catture / "lato_server_ens1.pcapng", vuota)
        with self.assertRaises(ValueError):
            ConfigAnalisi(self.catture / "lato_paziente_eno1.pcap", self.catture / "lato_server_ens1.pcapng",
                          porta_orologio=70000)


if __name__ == "__main__":
    unittest.main()
