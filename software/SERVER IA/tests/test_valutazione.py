"""Controlli di valutazione_gesto.py (senza caricare TensorFlow)."""

from __future__ import annotations

import unittest

import numpy as np

from protocollo import ESITO_CORRETTO, ESITO_NESSUNO, ESITO_SBAGLIATO
from valutazione_gesto import (
    DIM_PUNTI, LUNGHEZZA_FINESTRA, NESSUN_GESTO, FinestraGesti, ProgrammaEsercizi, RitmoFinestra,
    ValutatoreEsercizio, conferme_con_passo,
)


def probabilita(gesto: int, confidenza: float = 0.9) -> np.ndarray:
    """7 probabilità con il gesto indicato in testa."""
    valori = np.full(7, (1.0 - confidenza) / 6)
    valori[gesto] = confidenza
    return valori


class TestValutatore(unittest.TestCase):
    def test_gesto_giusto_sbagliato_e_nessuno(self) -> None:
        valutatore = ValutatoreEsercizio(soglia=0.6, conferme=1)
        self.assertEqual(valutatore.valuta(2, probabilita(2)).esito, ESITO_CORRETTO)
        self.assertEqual(valutatore.valuta(2, probabilita(3)).esito, ESITO_SBAGLIATO)
        self.assertEqual(valutatore.valuta(2, probabilita(NESSUN_GESTO)).esito, ESITO_NESSUNO)

    def test_confidenza_bassa_nessun_giudizio(self) -> None:
        giudizio = ValutatoreEsercizio(soglia=0.6, conferme=1).valuta(2, probabilita(2, 0.4))
        self.assertEqual(giudizio.esito, ESITO_NESSUNO)
        self.assertFalse(giudizio.stabile)

    def test_servono_tre_conferme(self) -> None:
        valutatore = ValutatoreEsercizio(soglia=0.6, conferme=3)
        esiti = [valutatore.valuta(1, probabilita(1)).esito for _ in range(3)]
        self.assertEqual(esiti, [ESITO_NESSUNO, ESITO_NESSUNO, ESITO_CORRETTO])

    def test_cambio_di_gesto_azzera_le_conferme(self) -> None:
        valutatore = ValutatoreEsercizio(soglia=0.6, conferme=2)
        valutatore.valuta(1, probabilita(1))
        self.assertFalse(valutatore.valuta(1, probabilita(4)).stabile)
        self.assertEqual(valutatore.valuta(1, probabilita(4)).esito, ESITO_SBAGLIATO)


    def test_in_transizione_nessun_giudizio(self) -> None:
        valutatore = ValutatoreEsercizio(soglia=0.6, conferme=1)
        giudizio = valutatore.valuta(2, probabilita(3), in_transizione=True)
        self.assertEqual(giudizio.esito, ESITO_NESSUNO)
        self.assertFalse(giudizio.stabile)

    def test_cambio_di_esercizio_azzera_le_conferme(self) -> None:
        valutatore = ValutatoreEsercizio(soglia=0.6, conferme=2)
        valutatore.valuta(1, probabilita(1))
        self.assertTrue(valutatore.valuta(1, probabilita(1)).stabile)
        self.assertFalse(valutatore.valuta(2, probabilita(1)).stabile)   # nuovo esercizio: si riparte


class TestProgramma(unittest.TestCase):
    def test_durata_zero_resta_sul_primo(self) -> None:
        programma = ProgrammaEsercizi((3, 1), durata_s=0)
        self.assertEqual([programma.corrente(t) for t in (0, 50, 500)], [3, 3, 3])
        self.assertEqual(programma.secondi_dal_cambio(50), float("inf"))

    def test_la_lista_scorre_e_ricomincia(self) -> None:
        programma = ProgrammaEsercizi((0, 1, 2), durata_s=10)
        self.assertEqual([programma.corrente(t) for t in (0, 9.9, 10, 25, 30)], [0, 0, 1, 2, 0])
        self.assertAlmostEqual(programma.secondi_dal_cambio(31.5), 1.5)


class TestFinestra(unittest.TestCase):
    def test_piena_dopo_60_frame_e_scorre(self) -> None:
        finestra = FinestraGesti()
        for indice in range(LUNGHEZZA_FINESTRA + 5):
            self.assertEqual(finestra.piena(), indice >= LUNGHEZZA_FINESTRA)
            finestra.aggiungi(np.full(DIM_PUNTI, indice, dtype=np.float32))
        batch = finestra.come_batch()
        self.assertEqual(batch.shape, (1, LUNGHEZZA_FINESTRA, DIM_PUNTI))
        self.assertEqual(batch.dtype, np.float32)
        self.assertEqual(batch[0, 0, 0], 5)          # i primi 5 frame sono usciti
        self.assertEqual(batch[0, -1, 0], LUNGHEZZA_FINESTRA + 4)

    def test_forma_sbagliata(self) -> None:
        with self.assertRaises(ValueError):
            FinestraGesti().aggiungi(np.zeros(42))


class TestRitmoFinestra(unittest.TestCase):
    def test_predefinito_tutto_entra_lstm_sempre(self) -> None:
        ritmo = RitmoFinestra()
        self.assertTrue(all(ritmo.entra(indice) for indice in range(10)))
        self.assertTrue(all(ritmo.tocca_alla_lstm() for _ in range(10)))

    def test_passi(self) -> None:
        ritmo = RitmoFinestra(passo_finestra=2, passo_lstm=3)
        self.assertEqual([indice for indice in range(8) if ritmo.entra(indice)], [0, 2, 4, 6])
        self.assertEqual([ritmo.tocca_alla_lstm() for _ in range(7)], [True, False, False, True, False, False, True])

    def test_passi_non_validi(self) -> None:
        for passi in ((0, 1), (1, 0), (-2, 1)):
            with self.subTest(passi=passi), self.assertRaises(ValueError):
                RitmoFinestra(*passi)


class TestConfermeConPasso(unittest.TestCase):
    def test_stesso_tempo_coperto(self) -> None:
        """N predizioni a ogni aggiornamento coprono N-1 aggiornamenti: con M si copre almeno lo stesso."""
        casi = {(1, 1): 1, (1, 5): 1, (3, 1): 3, (3, 2): 2, (3, 3): 2, (3, 4): 2, (5, 2): 3, (4, 3): 2}
        for (conferme, passo), attese in casi.items():
            with self.subTest(conferme=conferme, passo=passo):
                ottenute = conferme_con_passo(conferme, passo)
                self.assertEqual(ottenute, attese)
                self.assertGreaterEqual((ottenute - 1) * passo, conferme - 1)        # mai meno tempo

    def test_valori_non_validi(self) -> None:
        for valori in ((0, 1), (1, 0)):
            with self.subTest(valori=valori), self.assertRaises(ValueError):
                conferme_con_passo(*valori)


if __name__ == "__main__":
    unittest.main()
