"""Controlli di latenza_webcam.py: abbinamento dei numeri, lettura dei marcatori, misura completa finta."""

from __future__ import annotations

import contextlib
import io
import tempfile
import threading
import time
import unittest
from datetime import datetime
from pathlib import Path
from typing import Optional

import cv2
import numpy as np

from latenza_webcam import (
    _ANTEPRIMA, Campione, LettoreWebcam, TabellaDisegni, campione, cartella_libera, codice_uscita,
    con_anteprima, crea_rilevatore, leggi_argomenti, leggi_numero, misura, riepilogo, salva, tela_con_numero,
)
from orologio import OrologioPreciso
from sorgenti import SorgenteWebcam

MS = 1_000_000
DIZIONARIO = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_1000)


def foto_dello_schermo(tela: np.ndarray, larghezza: int = 600) -> np.ndarray:
    """Come la vedrebbe la webcam: la tela rimpicciolita (senza deformarla) su uno sfondo bianco 640x480."""
    altezza = round(tela.shape[0] * larghezza / tela.shape[1])
    foto = np.full((480, 640, 3), 255, np.uint8)
    piccola = cv2.resize(tela, (larghezza, altezza), interpolation=cv2.INTER_AREA)
    y, x = (480 - altezza) // 2, (640 - larghezza) // 2
    foto[y:y + altezza, x:x + larghezza] = piccola
    return foto


class TestTabella(unittest.TestCase):
    def test_ultimo_disegno_prima_della_foto(self) -> None:
        tabella = TabellaDisegni(storia_ns=10_000 * MS)
        tabella.registra(7, 100 * MS)
        tabella.registra(7, 3_000 * MS)         # stesso numero al giro successivo
        self.assertEqual(tabella.ora_di(7, 3_050 * MS), 3_000 * MS)
        self.assertEqual(tabella.ora_di(7, 200 * MS), 100 * MS)
        self.assertIsNone(tabella.ora_di(7, 50 * MS))      # disegnato dopo la foto: impossibile
        self.assertIsNone(tabella.ora_di(8, 3_050 * MS))   # mai disegnato

    def test_dimentica_i_disegni_vecchi(self) -> None:
        tabella = TabellaDisegni(storia_ns=1_000 * MS)
        tabella.registra(3, 0)
        tabella.registra(3, 5_000 * MS)
        self.assertIsNone(tabella.ora_di(3, 4_000 * MS))


class TestCampione(unittest.TestCase):
    def test_ritardo_credibile(self) -> None:
        tabella = TabellaDisegni()
        tabella.registra(5, 1_000 * MS)
        c = campione(0, "misura", 1_080 * MS, 5, tabella)
        self.assertEqual(c.t_disegno_ns, 1_000 * MS)
        self.assertAlmostEqual(c.ritardo_ms, 80.0)

    def test_ritardo_non_credibile_o_numero_mancante(self) -> None:
        tabella = TabellaDisegni()
        tabella.registra(5, 1_000 * MS)
        self.assertIsNone(campione(0, "misura", 1_900 * MS, 5, tabella).ritardo_ms)   # oltre 0,5 s
        self.assertIsNone(campione(0, "misura", 1_080 * MS, None, tabella).ritardo_ms)
        self.assertIsNone(campione(0, "misura", 1_080 * MS, 6, tabella).ritardo_ms)


class TestLettura(unittest.TestCase):
    def setUp(self) -> None:
        self.rilevatore = crea_rilevatore()

    def test_legge_il_numero_anche_storto_e_sfocato(self) -> None:
        for numero in (0, 123, 999):
            with self.subTest(numero=numero):
                foto = foto_dello_schermo(tela_con_numero(numero, DIZIONARIO))
                da = np.float32([[0, 0], [639, 0], [639, 479], [0, 479]])
                a = np.float32([[40, 20], [600, 0], [639, 479], [10, 460]])
                storta = cv2.warpPerspective(foto, cv2.getPerspectiveTransform(da, a), (640, 480),
                                             borderValue=(255, 255, 255))
                sfocata = cv2.GaussianBlur(storta, (5, 5), 1.0)
                self.assertEqual(leggi_numero(sfocata, self.rilevatore), numero)

    def test_nessun_marcatore(self) -> None:
        self.assertIsNone(leggi_numero(np.full((480, 640, 3), 200, np.uint8), self.rilevatore))

    def test_con_l_anteprima_si_legge_il_numero_giusto(self) -> None:
        # l'anteprima mostra un numero vecchio (9): non deve coprire il marcatore né essere letta
        vista = foto_dello_schermo(tela_con_numero(9, DIZIONARIO))
        schermata = con_anteprima(tela_con_numero(5, DIZIONARIO), vista, 0.5, 3.0)
        self.assertEqual(leggi_numero(schermata, self.rilevatore), 5)
        self.assertEqual(leggi_numero(foto_dello_schermo(schermata), self.rilevatore), 5)

    def test_l_anteprima_in_negativo_non_si_legge(self) -> None:
        vista = foto_dello_schermo(tela_con_numero(9, DIZIONARIO), larghezza=640)
        bianca = np.full_like(tela_con_numero(0, DIZIONARIO), 255)
        self.assertIsNone(leggi_numero(con_anteprima(bianca.copy(), vista, 0.0, 1.0), self.rilevatore))
        # controllo del controllo: in positivo, nello stesso posto, il 9 si leggerebbe
        x, y, larghezza, altezza = _ANTEPRIMA
        bianca[y:y + altezza, x:x + larghezza] = cv2.resize(vista, (larghezza, altezza), interpolation=cv2.INTER_AREA)
        self.assertEqual(leggi_numero(bianca, self.rilevatore), 9)


class TestRiepilogo(unittest.TestCase):
    def test_statistiche_e_codice(self) -> None:
        campioni = [Campione(0, "inquadratura", 0, None, None, None)]
        campioni += [Campione(i + 1, "misura", (i + 1) * 33 * MS, i, 0, 50.0 + i % 10) for i in range(40)]
        campioni += [Campione(41, "misura", 41 * 33 * MS, None, None, None)]
        sintesi = riepilogo(campioni, cambio_ms=70.0)
        self.assertEqual((sintesi["foto"], sintesi["numeri_letti"], sintesi["ritardi_validi"]), (41, 40, 40))
        self.assertAlmostEqual(sintesi["ritardo_ms"]["mediana"], 54.5)
        self.assertEqual(sintesi["ritardo_ms"]["minimo"], 50.0)
        self.assertAlmostEqual(sintesi["stima_ritardo_ms"]["mediana_meno_meta_cambio"], 19.5)
        self.assertAlmostEqual(sintesi["fps_webcam"], 30.3, places=1)
        self.assertEqual(codice_uscita(sintesi), 0)

    def test_poche_foto_lette(self) -> None:
        campioni = [Campione(i, "misura", i * 33 * MS, None, None, None) for i in range(60)]
        campioni += [Campione(60 + i, "misura", (60 + i) * 33 * MS, i, 0, 50.0) for i in range(40)]
        self.assertEqual(codice_uscita(riepilogo(campioni, 70.0)), 2)        # 40 su 100: meno della metà
        vuoto = riepilogo([], 70.0)
        self.assertEqual(codice_uscita(vuoto), 2)
        self.assertIsNone(vuoto["stima_ritardo_ms"]["mediana_meno_meta_cambio"])

    def test_salva_e_cartella_libera(self) -> None:
        campioni = [Campione(0, "misura", 33 * MS, 1, 0, 33.0), Campione(1, "misura", 66 * MS, None, None, None)]
        with tempfile.TemporaryDirectory() as base:
            quando = datetime(2026, 11, 4, 15, 0, 0)
            prima = cartella_libera(Path(base), "30fps", quando)
            salva(prima, campioni, riepilogo(campioni, 70.0), {"ruolo": "latenza_webcam"})
            righe = (prima / "latenza_webcam.csv").read_text(encoding="utf-8").splitlines()
            self.assertEqual(righe[0], "foto,fase,t_cattura_ns,numero,t_disegno_ns,ritardo_ms")
            self.assertEqual(righe[2], "1,misura,66000000,,,")
            self.assertIn('"ritardi_validi": 1', (prima / "riepilogo.json").read_text(encoding="utf-8"))
            seconda = cartella_libera(Path(base), "30fps", quando)          # stesso secondo: non sovrascrive
            self.assertEqual(seconda.name, "latenza_webcam_30fps_20261104_150000_2")


class TestArgomenti(unittest.TestCase):
    def test_valori_sbagliati_rifiutati(self) -> None:
        sbagliati = (["--secondi", "nan"], ["--secondi", "inf"], ["--secondi", "0"], ["--cambio-ms", "5"],
                     ["--nome", "con spazio"], ["--risoluzione", "8x8"], ["--fps", "0"])
        for argomenti in sbagliati:
            with self.subTest(argomenti=argomenti), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit):
                    leggi_argomenti(argomenti)

    def test_predefiniti(self) -> None:
        args = leggi_argomenti([])
        self.assertEqual((args.camera, args.backend, args.risoluzione, args.fps, args.cambio_ms),
                         (0, "dshow", (640, 480), 30.0, 70.0))


class SchermoFinto:
    """Ricorda cosa ha mostrato e quando (perf_counter)."""

    def __init__(self) -> None:
        self.storia: list[tuple[float, np.ndarray]] = []
        self.lucchetto = threading.Lock()

    def mostra(self, immagine: np.ndarray) -> int:
        with self.lucchetto:
            self.storia.append((time.perf_counter(), immagine.copy()))
        time.sleep(0.003)
        return -1

    def aperta(self) -> bool:
        return True

    def chiudi(self) -> None:
        pass

    def visto_a(self, istante: float) -> Optional[np.ndarray]:
        with self.lucchetto:
            prima = [immagine for t, immagine in self.storia if t <= istante]
        return prima[-1] if prima else None


class WebcamFinta:
    """Una foto ogni 33 ms di quello che lo schermo mostrava RITARDO secondi prima."""

    RITARDO = 0.050

    def __init__(self, schermo: SchermoFinto) -> None:
        self.schermo = schermo
        self.prossima = time.perf_counter()

    def read(self) -> tuple[bool, Optional[np.ndarray]]:
        self.prossima += 1 / 30
        time.sleep(max(0.0, self.prossima - time.perf_counter()))
        visto = self.schermo.visto_a(time.perf_counter() - self.RITARDO)
        bianca = np.full((480, 640, 3), 255, np.uint8)
        return True, (bianca if visto is None else foto_dello_schermo(visto))

    def set(self, proprieta: int, valore: float) -> bool:
        return True

    def get(self, proprieta: int) -> float:
        return 0.0

    def release(self) -> None:
        pass


class TabellaContata(TabellaDisegni):
    """Come TabellaDisegni, ma conta le registrazioni."""

    def __init__(self) -> None:
        super().__init__()
        self.registrati: list[int] = []

    def registra(self, numero: int, t_ns: int) -> None:
        self.registrati.append(numero)
        super().registra(numero, t_ns)


class TestMisuraFinta(unittest.TestCase):
    def test_misura_il_ritardo_della_webcam_finta(self) -> None:
        schermo = SchermoFinto()
        sorgente = SorgenteWebcam(WebcamFinta(schermo), 640, 480, 30.0, {"tipo": "finta"})
        tabella = TabellaContata()
        lettore = LettoreWebcam(sorgente, OrologioPreciso(), tabella)
        lettore.start()
        try:
            motivo = misura(schermo, lettore, tabella, OrologioPreciso(), secondi_inquadratura=0.3, secondi=2.0,
                            cambio_s=0.070)
        finally:
            lettore.ferma()
            lettore.join(timeout=3.0)
        self.assertEqual(motivo, "durata")
        self.assertIsNone(lettore.errore)
        # ogni numero si registra UNA volta sola (la prima volta a schermo), non a ogni ridisegno
        self.assertEqual(len(tabella.registrati), len(set(tabella.registrati)))
        self.assertLess(len(tabella.registrati) * 5, len(schermo.storia))
        sintesi = riepilogo(lettore.campioni(), 70.0)
        self.assertGreaterEqual(sintesi["ritardi_validi"], 40, sintesi)
        self.assertEqual(codice_uscita(sintesi), 0)
        # ritardo finto 50 ms: mai meno (stima per eccesso); la foto cade a caso nei 70 ms del numero
        self.assertGreaterEqual(sintesi["ritardo_ms"]["minimo"], 50.0)
        self.assertLessEqual(sintesi["ritardo_ms"]["p5"], 62.0)
        self.assertGreaterEqual(sintesi["stima_ritardo_ms"]["mediana_meno_meta_cambio"], 40.0)
        self.assertLessEqual(sintesi["stima_ritardo_ms"]["mediana_meno_meta_cambio"], 65.0)
        self.assertTrue(any(c.fase == "inquadratura" for c in lettore.campioni()))


if __name__ == "__main__":
    unittest.main()
