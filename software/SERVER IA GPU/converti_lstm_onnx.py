"""
CONVERTI_LSTM_ONNX.PY - La LSTM dei gesti da Keras (.h5) a ONNX, per farla girare con ONNX Runtime
==================================================================================================
TensorFlow su Windows non usa la GPU (dalla versione 2.11). ONNX Runtime sì: con il pacchetto
onnxruntime-gpu la stessa rete gira sulla RTX A6000 (CUDA), oppure sulla CPU ma molto più in fretta
di TensorFlow. Per farlo la rete va scritta nel formato ONNX.

Qui la conversione si fa "a mano", senza tf2onnx e senza TensorFlow: si leggono i pesi dal file .h5
con h5py e si scrive lo stesso calcolo con gli operatori standard di ONNX (LSTM, MatMul, Add, Relu,
Softmax). La rete è piccola e semplice (5 LSTM + 4 Dense, vedi leggi_modello_h5), quindi è facile
controllare che il calcolo sia identico. In più c'è predici_numpy: lo stesso calcolo scritto in numpy,
riga per riga come nelle formule di Keras, che fa da arbitro nei test.

Unica differenza tra Keras e ONNX: l'ordine delle quattro "porte" della cella LSTM.
Keras le mette in fila come i, f, c, o; ONNX vuole i, o, f, c. _porte_keras_a_onnx le riordina.

Uso (dalla cartella SERVER IA GPU, con il Python del venv GPU):
    .venv_gpu\\Scripts\\python.exe converti_lstm_onnx.py
    .venv_gpu\\Scripts\\python.exe converti_lstm_onnx.py --h5 modelli\\model_real_4p_best.h5 --onnx modelli\\lstm_gesti.onnx
Il file .onnx porta con sé l'impronta (SHA-256) del .h5 da cui viene: motore_lstm.py la controlla e,
se il .h5 cambia, rifà la conversione da solo.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np

logger = logging.getLogger("converti_lstm_onnx")

CARTELLA_BASE = Path(__file__).resolve().parent
H5_PREDEFINITO = CARTELLA_BASE / "modelli" / "model_real_4p_best.h5"
ONNX_PREDEFINITO = CARTELLA_BASE / "modelli" / "lstm_gesti.onnx"
NOME_INGRESSO = "finestra"           # (lotto, 60, 63) float32
NOME_USCITA = "probabilita"          # (lotto, 7) float32
CHIAVE_IMPRONTA = "sha256_h5"        # nei metadati del file .onnx
CHIAVE_VERSIONE = "versione_conversione"
VERSIONE_CONVERSIONE = "1"           # da cambiare se cambia il modo di convertire: i .onnx vecchi si rifanno
OPSET = 17
_ATTIVAZIONI_ONNX = {"relu": "Relu", "tanh": "Tanh", "sigmoid": "Sigmoid"}
_ATTIVAZIONI_DENSE = ("relu", "softmax", "sigmoid", "tanh", "linear")


@dataclass(frozen=True)
class StratoLstm:
    """Uno strato LSTM di Keras: pesi nell'ordine di Keras (porte i, f, c, o)."""

    nome: str
    unita: int
    kernel: np.ndarray           # (ingressi, 4 * unita)
    ricorrente: np.ndarray       # (unita, 4 * unita)
    bias: np.ndarray             # (4 * unita,)
    attivazione: str             # per la porta c e per l'uscita (qui "relu")
    attivazione_ricorrente: str  # per le porte i, f, o (qui "sigmoid")
    restituisce_sequenza: bool


@dataclass(frozen=True)
class StratoDenso:
    """Uno strato Dense di Keras (il Dropout in uso non fa nulla e viene saltato)."""

    nome: str
    kernel: np.ndarray           # (ingressi, uscite)
    bias: np.ndarray             # (uscite,)
    attivazione: str


@dataclass(frozen=True)
class StrutturaLstm:
    """Tutto quello che serve per rifare il calcolo della rete fuori da Keras."""

    lunghezza: int               # frame nella finestra (60)
    dim_ingresso: int            # numeri per frame (63)
    lstm: tuple[StratoLstm, ...]
    densi: tuple[StratoDenso, ...]
    versione_keras: str
    impronta_h5: str             # SHA-256 del file .h5


def impronta_file(percorso: Path) -> str:
    """SHA-256 del file, per riconoscere un .onnx nato da un .h5 diverso."""
    sha = hashlib.sha256()
    with open(percorso, "rb") as f:
        for pezzo in iter(lambda: f.read(1 << 20), b""):
            sha.update(pezzo)
    return sha.hexdigest()


def _pesi(gruppo: Any, nome_strato: str) -> list[np.ndarray]:
    """I pesi di uno strato nell'ordine scritto da Keras (attributo weight_names)."""
    strato = gruppo[nome_strato]
    nomi = [n.decode() if isinstance(n, bytes) else str(n) for n in strato.attrs["weight_names"]]
    return [np.asarray(strato[n], dtype=np.float32) for n in nomi]


def leggi_modello_h5(percorso: Path) -> StrutturaLstm:
    """Legge struttura e pesi della LSTM dal file .h5 (Keras 2, modello Sequential).

    Raises:
        FileNotFoundError: se il file non esiste.
        ValueError: se la rete contiene qualcosa che la conversione non sa trattare.
    """
    import h5py   # qui dentro: il server lo importa solo quando deve convertire

    if not percorso.is_file():
        raise FileNotFoundError(f"Modello LSTM non trovato: {percorso}")
    with h5py.File(percorso, "r") as f:
        config = json.loads(f.attrs["model_config"])
        versione = str(f.attrs.get("keras_version", "?"))
        if config.get("class_name") != "Sequential":
            raise ValueError(f"Atteso un modello Sequential, trovato {config.get('class_name')}")
        lstm: list[StratoLstm] = []
        densi: list[StratoDenso] = []
        forma: list[Any] | None = None
        for strato in config["config"]["layers"]:
            tipo, c = strato["class_name"], strato["config"]
            forma = forma or c.get("batch_input_shape")
            if tipo in ("InputLayer", "Dropout"):
                continue                       # il Dropout lavora solo in addestramento
            if tipo == "LSTM":
                if densi:
                    raise ValueError("Uno strato LSTM dopo un Dense non è previsto")
                for chiave, atteso in (("go_backwards", False), ("stateful", False), ("time_major", False),
                                       ("use_bias", True)):
                    if c.get(chiave, atteso) != atteso:
                        raise ValueError(f"{c['name']}: {chiave}={c.get(chiave)} non previsto")
                if c["activation"] not in _ATTIVAZIONI_ONNX or c["recurrent_activation"] not in _ATTIVAZIONI_ONNX:
                    raise ValueError(f"{c['name']}: attivazioni {c['activation']}/{c['recurrent_activation']} non previste")
                kernel, ricorrente, bias = _pesi(f["model_weights"], c["name"])
                lstm.append(StratoLstm(c["name"], int(c["units"]), kernel, ricorrente, bias, c["activation"],
                                       c["recurrent_activation"], bool(c["return_sequences"])))
            elif tipo == "Dense":
                if c["activation"] not in _ATTIVAZIONI_DENSE:
                    raise ValueError(f"{c['name']}: attivazione {c['activation']} non prevista")
                kernel, bias = _pesi(f["model_weights"], c["name"])
                densi.append(StratoDenso(c["name"], kernel, bias, c["activation"]))
            else:
                raise ValueError(f"Strato {tipo} ({c.get('name')}) non previsto dalla conversione")
    if not lstm or forma is None or len(forma) != 3 or forma[1] is None or forma[2] is None:
        raise ValueError("Servono almeno uno strato LSTM e una forma d'ingresso (None, frame, valori)")
    if lstm[-1].restituisce_sequenza or any(not s.restituisce_sequenza for s in lstm[:-1]):
        raise ValueError("Previsto: tutte le LSTM con return_sequences=True tranne l'ultima")
    return StrutturaLstm(int(forma[1]), int(forma[2]), tuple(lstm), tuple(densi), versione, impronta_file(percorso))


# ---------------------------------------------------------------------------------------------
# Il calcolo in numpy (arbitro dei test): le formule della cella LSTM di Keras, passo per passo
# ---------------------------------------------------------------------------------------------

def _attiva(nome: str, x: np.ndarray) -> np.ndarray:
    if nome == "relu":
        return np.maximum(x, 0)
    if nome == "tanh":
        return np.tanh(x)
    if nome == "sigmoid":
        with np.errstate(over="ignore"):     # exp(-x) enorme per x molto negativo: il risultato 0 è giusto
            return 1.0 / (1.0 + np.exp(-x))
    if nome == "softmax":
        e = np.exp(x - x.max(axis=-1, keepdims=True))
        return e / e.sum(axis=-1, keepdims=True)
    if nome == "linear":
        return x
    raise ValueError(f"Attivazione sconosciuta: {nome}")


def predici_numpy(struttura: StrutturaLstm, lotto: np.ndarray, tipo: type = np.float64) -> np.ndarray:
    """Le probabilità dei gesti calcolate in numpy, per un lotto di finestre (lotto, 60, 63).

    Per ogni strato e ogni istante t (come la cella LSTM di Keras):
        z = x_t · kernel + h · ricorrente + bias,   diviso in i, f, c~, o
        c = sigmoid(f) * c + sigmoid(i) * relu(c~);   h = sigmoid(o) * relu(c)
    In float64 fa da riferimento "esatto" per Keras e ONNX, che lavorano in float32.
    """
    x = np.asarray(lotto, dtype=tipo)
    for strato in struttura.lstm:
        n, passi, _ = x.shape
        h = np.zeros((n, strato.unita), dtype=tipo)
        c = np.zeros((n, strato.unita), dtype=tipo)
        xw = x @ strato.kernel.astype(tipo) + strato.bias.astype(tipo)     # tutti gli istanti insieme
        ricorrente = strato.ricorrente.astype(tipo)
        uscite = []
        for t in range(passi):
            z_i, z_f, z_c, z_o = np.split(xw[:, t] + h @ ricorrente, 4, axis=-1)
            c = (_attiva(strato.attivazione_ricorrente, z_f) * c
                 + _attiva(strato.attivazione_ricorrente, z_i) * _attiva(strato.attivazione, z_c))
            h = _attiva(strato.attivazione_ricorrente, z_o) * _attiva(strato.attivazione, c)
            uscite.append(h)
        x = np.stack(uscite, axis=1) if strato.restituisce_sequenza else h
    for denso in struttura.densi:
        x = _attiva(denso.attivazione, x @ denso.kernel.astype(tipo) + denso.bias.astype(tipo))
    return x


# ---------------------------------------------------------------------------------------------
# Il calcolo scritto in ONNX
# ---------------------------------------------------------------------------------------------

def _porte_keras_a_onnx(matrice: np.ndarray) -> np.ndarray:
    """Riordina le quattro porte lungo l'ultimo asse: Keras i, f, c, o → ONNX i, o, f, c."""
    i, f, c, o = np.split(matrice, 4, axis=-1)
    return np.concatenate([i, o, f, c], axis=-1)


def costruisci_onnx(struttura: StrutturaLstm, opset: int = OPSET) -> Any:
    """Il modello ONNX equivalente: Transpose → LSTM × 5 → MatMul/Add/Relu × 3 → MatMul/Add/Softmax.

    Ingresso "finestra" (lotto, 60, 63), uscita "probabilita" (lotto, 7), entrambi float32.
    Il lotto è libero: il server usa 1, i controlli ne passano molti insieme.
    """
    import onnx
    from onnx import TensorProto, helper, numpy_helper

    nodi: list[Any] = []
    pesi: list[Any] = []

    def costante(nome: str, valore: np.ndarray) -> str:
        pesi.append(numpy_helper.from_array(np.ascontiguousarray(valore), nome))
        return nome

    costante("asse_0", np.array([0], dtype=np.int64))
    costante("asse_1", np.array([1], dtype=np.int64))
    nodi.append(helper.make_node("Transpose", [NOME_INGRESSO], ["sequenza_0"], perm=[1, 0, 2]))  # (60, lotto, 63)
    corrente = "sequenza_0"
    for k, strato in enumerate(struttura.lstm):
        u = strato.unita
        w = costante(f"{strato.nome}_W", _porte_keras_a_onnx(strato.kernel).T[np.newaxis])          # (1, 4u, in)
        r = costante(f"{strato.nome}_R", _porte_keras_a_onnx(strato.ricorrente).T[np.newaxis])      # (1, 4u, u)
        b = costante(f"{strato.nome}_B", np.concatenate(
            [_porte_keras_a_onnx(strato.bias), np.zeros(4 * u, dtype=np.float32)])[np.newaxis])    # (1, 8u)
        a, g = _ATTIVAZIONI_ONNX[strato.attivazione_ricorrente], _ATTIVAZIONI_ONNX[strato.attivazione]
        y, y_h = f"{strato.nome}_Y", f"{strato.nome}_Yh"
        nodi.append(helper.make_node("LSTM", [corrente, w, r, b], [y, y_h], name=strato.nome, hidden_size=u,
                                     direction="forward", activations=[a, g, g]))
        if strato.restituisce_sequenza:     # Y (60, 1, lotto, u) → (60, lotto, u)
            corrente = f"sequenza_{k + 1}"
            nodi.append(helper.make_node("Squeeze", [y, "asse_1"], [corrente]))
        else:                               # Y_h (1, lotto, u) → (lotto, u): l'ultimo istante
            corrente = f"{strato.nome}_ultimo"
            nodi.append(helper.make_node("Squeeze", [y_h, "asse_0"], [corrente]))
    for k, denso in enumerate(struttura.densi):
        ultimo = k == len(struttura.densi) - 1
        prodotto, somma = f"{denso.nome}_mm", f"{denso.nome}_lin"
        nodi.append(helper.make_node("MatMul", [corrente, costante(f"{denso.nome}_K", denso.kernel)], [prodotto]))
        uscita_lineare = NOME_USCITA if ultimo and denso.attivazione == "linear" else somma
        nodi.append(helper.make_node("Add", [prodotto, costante(f"{denso.nome}_b", denso.bias)], [uscita_lineare]))
        corrente = uscita_lineare
        if denso.attivazione != "linear":
            uscita = NOME_USCITA if ultimo else f"{denso.nome}_out"
            operatore = {"relu": "Relu", "softmax": "Softmax", "sigmoid": "Sigmoid", "tanh": "Tanh"}[denso.attivazione]
            extra = {"axis": -1} if operatore == "Softmax" else {}
            nodi.append(helper.make_node(operatore, [somma], [uscita], **extra))
            corrente = uscita
    n_uscite = struttura.densi[-1].kernel.shape[1] if struttura.densi else struttura.lstm[-1].unita
    grafo = helper.make_graph(
        nodi, "lstm_gesti",
        [helper.make_tensor_value_info(NOME_INGRESSO, TensorProto.FLOAT,
                                       ["lotto", struttura.lunghezza, struttura.dim_ingresso])],
        [helper.make_tensor_value_info(NOME_USCITA, TensorProto.FLOAT, ["lotto", n_uscite])],
        initializer=pesi,
    )
    modello = helper.make_model(grafo, opset_imports=[helper.make_opsetid("", opset)],
                                producer_name="SERVER IA GPU - converti_lstm_onnx.py")
    modello.ir_version = min(modello.ir_version, 8)     # leggibile anche da ONNX Runtime meno recenti
    helper.set_model_props(modello, {
        CHIAVE_IMPRONTA: struttura.impronta_h5,
        CHIAVE_VERSIONE: VERSIONE_CONVERSIONE,
        "keras_version": struttura.versione_keras,
        "convertito": datetime.now().isoformat(timespec="seconds"),
    })
    onnx.checker.check_model(modello, full_check=True)
    return modello


def impronta_onnx(percorso: Path) -> str | None:
    """L'impronta del .h5 scritta nel .onnx (None se manca o il file non si legge)."""
    try:
        import onnx

        modello = onnx.load(str(percorso), load_external_data=False)
    except Exception as errore:   # file rovinato o onnx mancante: si riconverte
        logger.debug("Impronta non leggibile da %s: %r", percorso, errore)
        return None
    return {p.key: p.value for p in modello.metadata_props}.get(CHIAVE_IMPRONTA)


def converti(percorso_h5: Path, percorso_onnx: Path) -> StrutturaLstm:
    """Legge il .h5, scrive il .onnx (prima in un file temporaneo, poi lo rinomina) e restituisce la struttura."""
    import onnx

    struttura = leggi_modello_h5(percorso_h5)
    modello = costruisci_onnx(struttura)
    percorso_onnx.parent.mkdir(parents=True, exist_ok=True)
    temporaneo = percorso_onnx.with_name(f"{percorso_onnx.name}.{os.getpid()}.tmp")   # uno per processo
    try:
        onnx.save(modello, str(temporaneo))
        temporaneo.replace(percorso_onnx)
    finally:
        temporaneo.unlink(missing_ok=True)
    logger.info("LSTM convertita: %s → %s (%d LSTM, %d Dense, Keras %s)", percorso_h5.name, percorso_onnx,
                len(struttura.lstm), len(struttura.densi), struttura.versione_keras)
    return struttura


def onnx_aggiornato(percorso_h5: Path, percorso_onnx: Path) -> bool:
    """Vero se il .onnx esiste ed è nato proprio da questo .h5 (serve il pacchetto onnx; il server usa
    invece motore_lstm.metadati_onnx, che basta onnxruntime)."""
    return percorso_onnx.is_file() and impronta_onnx(percorso_onnx) == impronta_file(percorso_h5)


def main() -> None:
    """Converte il .h5 in .onnx e confronta subito ONNX Runtime (CPU) con il calcolo in numpy."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    parser = argparse.ArgumentParser(description="Converte la LSTM dei gesti da .h5 (Keras) a .onnx")
    parser.add_argument("--h5", type=Path, default=H5_PREDEFINITO)
    parser.add_argument("--onnx", type=Path, default=ONNX_PREDEFINITO)
    args = parser.parse_args()
    try:
        struttura = converti(args.h5, args.onnx)
    except (OSError, ValueError) as errore:
        logger.error("%s", errore)
        sys.exit(1)
    try:
        import onnxruntime as ort
    except ImportError:
        logger.warning("onnxruntime non installato: controllo rapido saltato")
        return
    sessione = ort.InferenceSession(str(args.onnx), providers=["CPUExecutionProvider"])
    finestre = np.random.default_rng(0).uniform(0, 1, (16, struttura.lunghezza, struttura.dim_ingresso))
    finestre = finestre.astype(np.float32)
    differenza = np.abs(sessione.run(None, {NOME_INGRESSO: finestre})[0] - predici_numpy(struttura, finestre)).max()
    logger.info("Controllo rapido su 16 finestre casuali: ONNX Runtime (CPU) contro numpy, differenza massima "
                "delle probabilità %.2e", differenza)
    logger.info("Il confronto completo con Keras si fa con controllo_lstm.py")


if __name__ == "__main__":
    main()
