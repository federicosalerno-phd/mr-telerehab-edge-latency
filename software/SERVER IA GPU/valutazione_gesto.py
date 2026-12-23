"""
VALUTAZIONE_GESTO.PY - Blocco "Movement Assessment": valutare il gesto
======================================================================
Quattro pezzi:
1. FinestraGesti: tiene gli ultimi 60 frame di punti (2 secondi a 30 fps),
   la "finestra scorrevole" con cui è stata addestrata la LSTM. RitmoFinestra
   decide quali frame ci entrano e quando far girare la LSTM.
2. ModelloGesti: la LSTM già addestrata (model_real_4p_best.h5) che guarda
   la finestra e dà la probabilità di ognuno dei 7 gesti.
3. ProgrammaEsercizi: è il SERVER a decidere quale esercizio proporre
   (scorre una lista, cambiando ogni N secondi).
4. ValutatoreEsercizio: confronta il gesto con l'esercizio e dà l'esito
   (corretto / sbagliato / nessun giudizio). Prima lo faceva il visore.

NB: la LSTM vuole 30 frame al secondo, come in addestramento. Con un altro
ritmo la finestra di 60 frame non durerebbe più 2 secondi. Con la camera a
60 fps si fa entrare nella finestra un frame su due (RitmoFinestra, opzione
--passo-finestra 2 del server): la finestra resta a 30 Hz e dura 2 secondi.
"""

from __future__ import annotations

import os
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

import numpy as np

from protocollo import ESITO_CORRETTO, ESITO_NESSUNO, ESITO_SBAGLIATO

GESTI = (
    "Pollice → Indice",
    "Pollice → Medio",
    "Pollice → Anulare",
    "Pollice → Mignolo",
    "Chiusura Pugno",
    "Flessione/Estensione Pollice",
    "Nessun Gesto",
)
NESSUN_GESTO = 6
LUNGHEZZA_FINESTRA = 60
DIM_PUNTI = 63
FPS_ADDESTRAMENTO = 30
DURATA_FINESTRA_S = LUNGHEZZA_FINESTRA / FPS_ADDESTRAMENTO     # 2 secondi


class FinestraGesti:
    """Gli ultimi N vettori di 63 numeri (finestra scorrevole)."""

    def __init__(self, lunghezza: int = LUNGHEZZA_FINESTRA) -> None:
        self._dati: deque[np.ndarray] = deque(maxlen=lunghezza)

    def aggiungi(self, normalizzati: np.ndarray) -> None:
        """Aggiunge un frame; se la finestra è piena esce il più vecchio."""
        if normalizzati.shape != (DIM_PUNTI,):
            raise ValueError(f"Attesi {DIM_PUNTI} valori, ricevuto {normalizzati.shape}")
        self._dati.append(normalizzati)

    def piena(self) -> bool:
        """Vero quando ci sono abbastanza frame per la LSTM."""
        return len(self._dati) == self._dati.maxlen

    def come_batch(self) -> np.ndarray:
        """La finestra nella forma che vuole la LSTM: (1, 60, 63), float32."""
        return np.stack(self._dati)[np.newaxis].astype(np.float32)


class RitmoFinestra:
    """Quali frame entrano nella finestra e a quali aggiornamenti della finestra gira la LSTM.

    - passo_finestra K: entra solo il frame con frame_id divisibile per K. Con la camera
      a 60 fps e K = 2 la finestra resta a 30 Hz (60 frame = 2 s), come nell'addestramento.
    - passo_lstm M: a finestra piena la LSTM gira al primo aggiornamento e poi uno ogni M.
      Meno giudizi, ma la LSTM toglie meno CPU a MediaPipe.
    Con K = M = 1 entra ogni frame e la LSTM gira a ogni frame, come prima del 03/11.
    """

    def __init__(self, passo_finestra: int = 1, passo_lstm: int = 1) -> None:
        """Prepara il ritmo.

        Args:
            passo_finestra: un frame ogni quanti entra nella finestra (K, almeno 1).
            passo_lstm: a finestra piena, la LSTM gira ogni quanti aggiornamenti (M, almeno 1).

        Raises:
            ValueError: se un passo è minore di 1.
        """
        if passo_finestra < 1 or passo_lstm < 1:
            raise ValueError("passo_finestra e passo_lstm devono essere almeno 1")
        self.passo_finestra = passo_finestra
        self.passo_lstm = passo_lstm
        self._aggiornamenti_a_finestra_piena = 0

    def entra(self, frame_id: int) -> bool:
        """Vero se questo frame va nella finestra della LSTM."""
        return frame_id % self.passo_finestra == 0

    def tocca_alla_lstm(self) -> bool:
        """Da chiamare a ogni aggiornamento con la finestra piena: vero una volta ogni passo_lstm."""
        turno = self._aggiornamenti_a_finestra_piena % self.passo_lstm == 0
        self._aggiornamenti_a_finestra_piena += 1
        return turno


def conferme_con_passo(conferme: int, passo_lstm: int) -> int:
    """Quante predizioni uguali di fila servono quando la LSTM gira ogni passo_lstm aggiornamenti.

    --conferme-giudizio N è pensato con una predizione a ogni aggiornamento della finestra:
    N predizioni uguali coprono N - 1 aggiornamenti, cioè (N - 1) / 30 s con la finestra a
    30 Hz. Con la LSTM ogni M aggiornamenti si chiedono le predizioni che coprono almeno gli
    stessi aggiornamenti, quindi lo stesso tempo: 1 + (N - 1) / M arrotondato in su.
    Con M = 1, oppure con N = 1 (il predefinito), resta N: nessun cambiamento.

    Esempi: N = 3, M = 2 → 2; N = 3, M = 3 → 2; N = 5, M = 2 → 3.
    """
    if conferme < 1 or passo_lstm < 1:
        raise ValueError("conferme e passo_lstm devono essere almeno 1")
    return 1 + (conferme - 1 + passo_lstm - 1) // passo_lstm


class ModelloGesti:
    """La LSTM addestrata: caricata una volta, poi usata a ogni frame."""

    def __init__(self, percorso: Path) -> None:
        """Carica la rete e la "riscalda" (la prima chiamata è sempre lenta).

        Args:
            percorso: file .h5 della LSTM.

        Raises:
            FileNotFoundError: se il file non esiste.
        """
        if not percorso.exists():
            raise FileNotFoundError(f"Modello LSTM non trovato: {percorso}")
        os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
        # Import qui dentro: TensorFlow è lento da caricare e i test non lo usano
        import tensorflow as tf
        import tf_keras

        modello = tf_keras.models.load_model(str(percorso), compile=False)
        # La chiamata viene compilata una volta in un grafo TensorFlow. Misurato
        # sulla CPU del PC server (13/10/2026), stesso risultato numerico:
        # grafo 16 ms, model.predict() 57 ms, chiamata diretta 480 ms.
        self._inferenza = tf.function(
            lambda finestra: modello(finestra, training=False),
            input_signature=[tf.TensorSpec([1, LUNGHEZZA_FINESTRA, DIM_PUNTI], tf.float32)],
        )
        self.predici(np.zeros((1, LUNGHEZZA_FINESTRA, DIM_PUNTI), dtype=np.float32))

    def predici(self, batch: np.ndarray) -> np.ndarray:
        """Probabilità dei 7 gesti per la finestra data, forma (1, 60, 63)."""
        return self._inferenza(batch).numpy()[0]


@dataclass(frozen=True)
class Giudizio:
    """Esito della valutazione di una finestra.

    Attributes:
        esercizio: esercizio proposto dal server (0-5).
        gesto: gesto riconosciuto dalla LSTM (0-6).
        confidenza: probabilità del gesto riconosciuto.
        esito: ESITO_CORRETTO, ESITO_SBAGLIATO o ESITO_NESSUNO.
        stabile: vero se il gesto è stato confermato abbastanza volte di fila.
    """

    esercizio: int
    gesto: int
    confidenza: float
    esito: int
    stabile: bool


class ProgrammaEsercizi:
    """Decide quale esercizio proporre: la lista scorre ogni durata_s secondi."""

    def __init__(self, esercizi: Sequence[int], durata_s: float) -> None:
        if not esercizi:
            raise ValueError("Serve almeno un esercizio")
        self._esercizi = tuple(esercizi)
        self._durata_s = durata_s

    def corrente(self, secondi_trascorsi: float) -> int:
        """Esercizio da proporre dopo tot secondi dall'inizio della sessione."""
        if self._durata_s <= 0:
            return self._esercizi[0]
        indice = int(secondi_trascorsi // self._durata_s) % len(self._esercizi)
        return self._esercizi[indice]

    def secondi_dal_cambio(self, secondi_trascorsi: float) -> float:
        """Da quanti secondi è iniziato l'esercizio attuale (infinito se non cambia mai)."""
        if self._durata_s <= 0 or len(self._esercizi) == 1:
            return float("inf")
        return secondi_trascorsi % self._durata_s


class ValutatoreEsercizio:
    """Confronta il gesto riconosciuto con l'esercizio proposto."""

    def __init__(self, soglia: float, conferme: int) -> None:
        """Prepara un valutatore senza storia.

        Args:
            soglia: confidenza minima perché un gesto conti.
            conferme: quante predizioni uguali di fila servono (1 = subito).
        """
        self._soglia = soglia
        self._conferme = conferme
        self._esercizio: int | None = None
        self._ultimo: int | None = None
        self._di_fila = 0

    def valuta(self, esercizio: int, probabilita: np.ndarray, in_transizione: bool = False) -> Giudizio:
        """Dà l'esito per le probabilità appena calcolate dalla LSTM.

        Args:
            esercizio: esercizio proposto in questo momento.
            probabilita: le 7 probabilità della LSTM.
            in_transizione: vero nei primi 2 secondi dopo un cambio di esercizio,
                quando la finestra contiene ancora il gesto precedente: in quel
                caso non si giudica (sarebbe "sbagliato" senza colpa del paziente).
        """
        if esercizio != self._esercizio:
            self._esercizio, self._ultimo, self._di_fila = esercizio, None, 0
        gesto = int(np.argmax(probabilita))
        confidenza = float(probabilita[gesto])
        if in_transizione:
            self._ultimo, self._di_fila = None, 0
            return Giudizio(esercizio, gesto, confidenza, ESITO_NESSUNO, False)
        if confidenza >= self._soglia:
            self._di_fila = self._di_fila + 1 if gesto == self._ultimo else 1
            self._ultimo = gesto
        else:
            self._ultimo = None
            self._di_fila = 0

        stabile = self._di_fila >= self._conferme
        if not stabile or gesto == NESSUN_GESTO:
            esito = ESITO_NESSUNO
        elif gesto == esercizio:
            esito = ESITO_CORRETTO
        else:
            esito = ESITO_SBAGLIATO
        return Giudizio(esercizio, gesto, confidenza, esito, stabile)
