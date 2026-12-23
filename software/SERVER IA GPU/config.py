"""
CONFIG.PY - Parametri del SERVER IA
===================================
Tutti i parametri regolabili del server stanno qui, in una struttura
immutabile (dataclass "frozen"): una volta avviato il server non cambiano
più. Così ogni prova è descritta per intero da questi valori, che vengono
anche salvati in run_info.json insieme alle misure.

Ogni parametro si cambia da riga di comando, ad esempio:
    python server_ia.py --nome-prova lab_30fps --esercizi 0,4 --durata-esercizio 20
    python server_ia.py --nome-prova lab_60fps --passo-finestra 2 --passo-lstm 2
"""

from __future__ import annotations

import argparse
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

CARTELLA_BASE = Path(__file__).resolve().parent
_NOME_VALIDO = re.compile(r"[A-Za-z0-9_-]{1,64}")

# Dove può stare la webcam rispetto al paziente (vedi scena_mano.py)
POSIZIONI_CAMERA = ("frontale", "dall_alto")

# Come MediaPipe cerca la mano (vedi punti_mano.py): "immagine" = da capo in ogni immagine,
# come nell'addestramento della LSTM; "video" = la segue da un'immagine alla successiva (più veloce)
MODALITA_MANO = ("immagine", "video")

# Chi fa il calcolo della LSTM (vedi motore_lstm.py): "tf" = TensorFlow, come il server in uso;
# "onnx-cpu" = ONNX Runtime sulla CPU; "onnx-gpu" = ONNX Runtime sulla scheda NVIDIA (CPU se manca)
MOTORI_LSTM = ("tf", "onnx-cpu", "onnx-gpu")

# Gli esercizi sono i gesti 0-5 della LSTM (il 6 è "Nessun Gesto")
NUM_ESERCIZI = 6


@dataclass(frozen=True)
class ConfigServer:
    """Parametri del server IA.

    Attributes:
        host: indirizzo su cui ascoltare ("0.0.0.0" = tutte le schede di rete).
        porta: porta WebSocket a cui si collega il PC paziente.
        porta_orologio: porta WebSocket a parte per i PING del PC paziente
            (ws://<host>:<porta_orologio>/orologio), così il netem del gateway, che
            ritarda solo la porta delle immagini, non li tocca. 0 = spenta; i PING
            sulla porta principale funzionano comunque.
        modello_lstm: file della LSTM che riconosce il gesto (.h5 di Keras).
        motore_lstm: chi fa il calcolo della LSTM: "tf" (come oggi), "onnx-cpu" o "onnx-gpu".
        modello_lstm_onnx: la stessa LSTM in formato ONNX, per i motori onnx-*
            (se manca o viene da un altro .h5 viene riconvertita all'avvio).
        thread_lstm: thread della CPU per la LSTM con ONNX Runtime (1 = non toglie core a MediaPipe).
        modello_mano: file MediaPipe che trova i 21 punti della mano.
        modalita_mano: "immagine" (palmo cercato in ogni immagine, come
            nell'addestramento) o "video" (mano seguita tra un'immagine e l'altra).
        posizione_camera: dove sta la webcam rispetto al paziente.
        inverti_normale_palmo: gira di 180° l'asse "avanti" delle ossa
            (si regola durante la taratura con il visore).
        soglia_confidenza: sotto questa confidenza il gesto non conta.
        conferme_giudizio: quante predizioni uguali di fila servono per dare
            un giudizio (1 = come il sistema originale). È pensato con la LSTM a
            ogni aggiornamento della finestra: con passo_lstm > 1 si adatta da solo
            (vedi valutazione_gesto.conferme_con_passo).
        passo_finestra: nella finestra della LSTM entra un frame ogni tanti
            (quelli con frame_id divisibile per il passo). Con la camera a 60 fps,
            2 = finestra a 30 Hz e 2 secondi, come nell'addestramento.
        passo_lstm: a finestra piena, la LSTM gira una volta ogni tanti
            aggiornamenti della finestra (1 = a ogni aggiornamento, come prima).
        esercizi: sequenza di esercizi (0-5) che il server propone a turno.
        durata_esercizio_s: secondi per esercizio (0 = resta sul primo).
        cartella_misure: dove salvare i file delle misure.
        nome_prova: etichetta della prova (finisce nel nome della cartella).
        una_sessione: se vero, il server si chiude quando il paziente si
            scollega (una prova = un avvio, comodo per le misure).
    """

    host: str = "0.0.0.0"
    porta: int = 8765
    porta_orologio: int = 8766
    modello_lstm: Path = CARTELLA_BASE / "modelli" / "model_real_4p_best.h5"
    motore_lstm: str = "tf"
    modello_lstm_onnx: Path = CARTELLA_BASE / "modelli" / "lstm_gesti.onnx"
    thread_lstm: int = 1
    modello_mano: Path = CARTELLA_BASE / "modelli" / "hand_landmarker.task"
    modalita_mano: str = "immagine"
    posizione_camera: str = "frontale"
    inverti_normale_palmo: bool = False
    soglia_confidenza: float = 0.6
    conferme_giudizio: int = 1
    passo_finestra: int = 1
    passo_lstm: int = 1
    esercizi: tuple[int, ...] = (0, 1, 2, 3, 4, 5)
    durata_esercizio_s: float = 30.0
    cartella_misure: Path = CARTELLA_BASE / "misure"
    nome_prova: str = "prova"
    una_sessione: bool = False

    def __post_init__(self) -> None:
        """Controlla che i valori abbiano senso prima di avviare il server."""
        if not 1 <= self.porta <= 65535:
            raise ValueError(f"Porta non valida: {self.porta}")
        if not 0 <= self.porta_orologio <= 65535:
            raise ValueError(f"porta_orologio non valida: {self.porta_orologio}")
        if self.porta_orologio == self.porta:
            raise ValueError("porta_orologio deve essere diversa dalla porta delle immagini (0 = spenta)")
        if self.posizione_camera not in POSIZIONI_CAMERA:
            raise ValueError(
                f"posizione_camera deve essere una tra {POSIZIONI_CAMERA}, "
                f"non '{self.posizione_camera}'"
            )
        if self.modalita_mano not in MODALITA_MANO:
            raise ValueError(f"modalita_mano deve essere una tra {MODALITA_MANO}, non '{self.modalita_mano}'")
        if self.motore_lstm not in MOTORI_LSTM:
            raise ValueError(f"motore_lstm deve essere uno tra {MOTORI_LSTM}, non '{self.motore_lstm}'")
        if not 1 <= self.thread_lstm <= 64:
            raise ValueError(f"thread_lstm deve essere tra 1 e 64, non {self.thread_lstm}")
        if not 0.0 < self.soglia_confidenza <= 1.0:
            raise ValueError(f"soglia_confidenza fuori da (0, 1]: {self.soglia_confidenza}")
        if self.conferme_giudizio < 1:
            raise ValueError("conferme_giudizio deve essere almeno 1")
        if self.passo_finestra < 1 or self.passo_lstm < 1:
            raise ValueError("passo_finestra e passo_lstm devono essere almeno 1")
        if not self.esercizi or any(not 0 <= e < NUM_ESERCIZI for e in self.esercizi):
            raise ValueError(f"esercizi deve contenere valori tra 0 e {NUM_ESERCIZI - 1}")
        if not math.isfinite(self.durata_esercizio_s) or self.durata_esercizio_s < 0:
            raise ValueError("durata_esercizio_s deve essere un numero finito, zero o positivo")
        if not nome_valido(self.nome_prova):
            raise ValueError("nome_prova: da 1 a 64 caratteri tra lettere, numeri, '_' e '-'")


def nome_valido(nome: str) -> bool:
    """Vero se il nome è sicuro come pezzo di nome di cartella (ASCII, max 64 caratteri)."""
    return _NOME_VALIDO.fullmatch(nome) is not None


def _lista_esercizi(testo: str) -> tuple[int, ...]:
    """Converte "0,1,4" in (0, 1, 4)."""
    try:
        return tuple(int(parte) for parte in testo.split(",") if parte.strip())
    except ValueError as errore:
        raise argparse.ArgumentTypeError(f"Lista di esercizi non valida: '{testo}'") from errore


def da_riga_di_comando(argv: Sequence[str] | None = None) -> ConfigServer:
    """Legge i parametri dalla riga di comando.

    Args:
        argv: argomenti da leggere (None = quelli passati al programma).

    Returns:
        La configurazione del server.
    """
    base = ConfigServer()
    parser = argparse.ArgumentParser(
        description="SERVER IA: trova i punti della mano, la specchia e valuta il gesto"
    )
    parser.add_argument("--host", default=base.host, help="indirizzo di ascolto (default: %(default)s)")
    parser.add_argument("--porta", type=int, default=base.porta, help="porta WebSocket (default: %(default)s)")
    parser.add_argument("--porta-orologio", type=int, default=base.porta_orologio,
                        help="porta a parte per i PING del PC paziente (ws://<host>:<porta>/orologio), "
                             "0 = spenta (default: %(default)s)")
    parser.add_argument("--modello-lstm", type=Path, default=base.modello_lstm)
    parser.add_argument("--motore-lstm", choices=MOTORI_LSTM, default=base.motore_lstm,
                        help="tf = TensorFlow, come oggi; onnx-cpu = ONNX Runtime sulla CPU; onnx-gpu = ONNX Runtime "
                             "sulla scheda NVIDIA, CPU se manca (default: %(default)s)")
    parser.add_argument("--modello-lstm-onnx", type=Path, default=base.modello_lstm_onnx,
                        help="la LSTM in formato ONNX, riconvertita da sola se manca (default: %(default)s)")
    parser.add_argument("--thread-lstm", type=int, default=base.thread_lstm,
                        help="thread della CPU per la LSTM con ONNX Runtime (default: %(default)s)")
    parser.add_argument("--modello-mano", type=Path, default=base.modello_mano)
    parser.add_argument("--modalita-mano", choices=MODALITA_MANO, default=base.modalita_mano,
                        help="immagine = palmo cercato in ogni immagine, come nell'addestramento; "
                             "video = mano seguita tra un'immagine e l'altra, più veloce (default: %(default)s)")
    parser.add_argument("--posizione-camera", choices=POSIZIONI_CAMERA, default=base.posizione_camera)
    parser.add_argument("--inverti-normale-palmo", action="store_true")
    parser.add_argument("--soglia-confidenza", type=float, default=base.soglia_confidenza)
    parser.add_argument("--conferme-giudizio", type=int, default=base.conferme_giudizio)
    parser.add_argument("--passo-finestra", type=int, default=base.passo_finestra,
                        help="nella finestra della LSTM entra un frame ogni K (frame_id divisibile per K): "
                             "2 con la camera a 60 fps (default: %(default)s)")
    parser.add_argument("--passo-lstm", type=int, default=base.passo_lstm,
                        help="a finestra piena la LSTM gira ogni M aggiornamenti della finestra (default: %(default)s)")
    parser.add_argument("--esercizi", type=_lista_esercizi, default=base.esercizi,
                        help="esercizi proposti a turno, es. 0,1,2 (default: tutti)")
    parser.add_argument("--durata-esercizio", type=float, default=base.durata_esercizio_s,
                        help="secondi per esercizio, 0 = sempre il primo (default: %(default)s)")
    parser.add_argument("--cartella-misure", type=Path, default=base.cartella_misure)
    parser.add_argument("--nome-prova", default=base.nome_prova)
    parser.add_argument("--una-sessione", action="store_true",
                        help="chiude il server quando il paziente si scollega")
    args = parser.parse_args(argv)
    try:
        return ConfigServer(
            host=args.host,
            porta=args.porta,
            porta_orologio=args.porta_orologio,
            modello_lstm=args.modello_lstm,
            motore_lstm=args.motore_lstm,
            modello_lstm_onnx=args.modello_lstm_onnx,
            thread_lstm=args.thread_lstm,
            modello_mano=args.modello_mano,
            modalita_mano=args.modalita_mano,
            posizione_camera=args.posizione_camera,
            inverti_normale_palmo=args.inverti_normale_palmo,
            soglia_confidenza=args.soglia_confidenza,
            conferme_giudizio=args.conferme_giudizio,
            passo_finestra=args.passo_finestra,
            passo_lstm=args.passo_lstm,
            esercizi=args.esercizi,
            durata_esercizio_s=args.durata_esercizio,
            cartella_misure=args.cartella_misure,
            nome_prova=args.nome_prova,
            una_sessione=args.una_sessione,
        )
    except ValueError as errore:
        parser.error(str(errore))
        raise  # parser.error esce dal programma: qui non si arriva mai
