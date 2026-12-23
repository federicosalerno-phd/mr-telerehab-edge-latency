"""
MOTORE_LSTM.PY - Chi fa il calcolo della LSTM dei gesti: TensorFlow (come oggi) o ONNX Runtime
==============================================================================================
Tre "motori" per la stessa rete, scelti con --motore-lstm (config.py):

- "tf" (predefinito, come il server in uso): TensorFlow + tf_keras sul file .h5. Solo CPU:
  su Windows TensorFlow non usa la GPU. Circa 20 ms per finestra (misurato il 04/11).
- "onnx-cpu": ONNX Runtime sulla CPU, con il file .onnx (converti_lstm_onnx.py). Stessi numeri
  (differenze da Keras fino a ~1e-5), ma l'operatore LSTM di ONNX Runtime è molto più veloce del
  ciclo di TensorFlow: circa 3 ms con un thread.
- "onnx-gpu": ONNX Runtime sulla scheda NVIDIA. Il venv decide come:
    * con onnxruntime-directml (venv .venv_dml) tutta la rete gira sulla GPU (DirectML);
    * con onnxruntime-gpu (venv .venv_gpu, CUDA) i 5 strati LSTM restano sulla CPU, perché CUDA
      sa fare la LSTM solo con tanh e la nostra usa relu: sulla GPU vanno solo i 4 Dense.
  Il server lo scrive nel terminale e in run_info.json ("motore_lstm": "dispositivo_lstm",
  "nodi_per_provider"). Se la GPU non c'è, ricade su onnx-cpu con un avviso.

Il file .onnx porta l'impronta del .h5 e la versione della conversione: se non corrispondono (o se
il file è rovinato) la conversione si rifà da sola. All'avvio ogni motore ONNX viene confrontato con
il calcolo in numpy su due finestre: se la differenza supera 1e-4 il server non parte (meglio
fermarsi che misurare con una rete sbagliata).

La sessione di ONNX Runtime va usata da un thread alla volta (DirectML lo richiede): nel server
la usa solo il thread "gesti", che ha un solo lavoratore.
"""

from __future__ import annotations

import json
import logging
import os
import tempfile
import uuid
from pathlib import Path
from typing import Any, Protocol, Sequence

import numpy as np

from config import MOTORI_LSTM
from converti_lstm_onnx import (
    CHIAVE_IMPRONTA, CHIAVE_VERSIONE, NOME_INGRESSO, NOME_USCITA, VERSIONE_CONVERSIONE, converti, impronta_file,
    leggi_modello_h5, predici_numpy,
)
from valutazione_gesto import DIM_PUNTI, LUNGHEZZA_FINESTRA

logger = logging.getLogger("motore_lstm")

PROVIDER_GPU = ("DmlExecutionProvider", "CUDAExecutionProvider")   # in ordine di preferenza
PROVIDER_CPU = "CPUExecutionProvider"
TOLLERANZA_AVVIO = 1e-4          # differenza massima delle probabilità accettata al controllo d'avvio


class ModelloLstm(Protocol):
    """Quello che il server chiede alla LSTM: le 7 probabilità di una finestra (1, 60, 63)."""

    def predici(self, batch: np.ndarray) -> np.ndarray:
        """Probabilità dei 7 gesti, forma (7,)."""
        ...


class ErroreMotoreLstm(RuntimeError):
    """La LSTM non si può caricare con il motore chiesto (né con quello di riserva, se permesso)."""


def scegli_provider_gpu(disponibili: Sequence[str]) -> str | None:
    """Il primo provider GPU disponibile (DirectML prima di CUDA: solo DirectML fa la LSTM relu sulla GPU)."""
    for provider in PROVIDER_GPU:
        if provider in disponibili:
            return provider
    return None


def nodi_dal_profilo(eventi: Sequence[dict[str, Any]]) -> list[tuple[str, str, str]]:
    """Da un profilo di ONNX Runtime: (nodo, tipo di operatore, provider) di ogni nodo che ha girato."""
    visti: dict[str, tuple[str, str, str]] = {}
    for evento in eventi:
        nome = str(evento.get("name", ""))
        if evento.get("cat") != "Node" or not nome.endswith("_kernel_time"):
            continue
        argomenti = evento.get("args", {})
        nodo = nome[: -len("_kernel_time")]
        visti.setdefault(nodo, (nodo, str(argomenti.get("op_name", "?")), str(argomenti.get("provider", "?"))))
    return list(visti.values())


def nodi_per_provider(nodi: Sequence[tuple[str, str, str]]) -> dict[str, list[str]]:
    """I nomi dei nodi raggruppati per provider (per il log e run_info.json)."""
    gruppi: dict[str, list[str]] = {}
    for nodo, _, provider in nodi:
        gruppi.setdefault(provider, []).append(nodo)
    return gruppi


def lstm_sulla_gpu(nodi: Sequence[tuple[str, str, str]]) -> bool:
    """Vero se c'è almeno un nodo LSTM e tutti i nodi LSTM hanno girato su un provider GPU."""
    lstm = [provider for nodo, tipo, provider in nodi if tipo == "LSTM" or nodo.lower().startswith("lstm")]
    return bool(lstm) and all(p in PROVIDER_GPU for p in lstm)


class ModelloGestiOnnx:
    """La LSTM con ONNX Runtime, su CPU o GPU; stessa interfaccia di valutazione_gesto.ModelloGesti."""

    def __init__(self, percorso_onnx: Path, usa_gpu: bool, thread_cpu: int = 1) -> None:
        """Crea la sessione di ONNX Runtime, guarda dove girano i nodi e la "riscalda".

        Args:
            percorso_onnx: file .onnx della LSTM.
            usa_gpu: prova la GPU (DirectML o CUDA); se non c'è, CPU con un avviso.
            thread_cpu: thread della CPU per il calcolo (1 = non toglie altri core a MediaPipe).

        Raises:
            ImportError: se onnxruntime non è installato.
        """
        import onnxruntime as ort

        self.versione_ort = ort.__version__
        disponibili = ort.get_available_providers()
        provider_gpu = scegli_provider_gpu(disponibili) if usa_gpu else None
        if usa_gpu and provider_gpu is None:
            logger.warning("GPU chiesta ma ONNX Runtime non ne vede (provider disponibili: %s): "
                           "la LSTM gira sulla CPU", ", ".join(disponibili))
        if provider_gpu == "CUDAExecutionProvider" and hasattr(ort, "preload_dlls"):
            ort.preload_dlls()             # carica CUDA e cuDNN dai pacchetti nvidia-* del venv
        opzioni = ort.SessionOptions()
        opzioni.intra_op_num_threads = thread_cpu
        opzioni.inter_op_num_threads = 1
        opzioni.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        opzioni.add_session_config_entry("session.intra_op.allow_spinning", "0")   # niente core occupati a vuoto
        if provider_gpu == "DmlExecutionProvider":
            opzioni.enable_mem_pattern = False                                     # richiesto da DirectML
        opzioni.enable_profiling = True       # solo per il primo giro: dice dove gira ogni nodo
        opzioni.profile_file_prefix = os.path.join(tempfile.gettempdir(), f"lstm_onnx_{uuid.uuid4().hex}")
        provider: list[Any] = [PROVIDER_CPU]
        if provider_gpu == "CUDAExecutionProvider":     # niente TF32: sulle schede Ampere è più approssimato
            provider.insert(0, (provider_gpu, {"use_tf32": "0"}))
        elif provider_gpu:
            provider.insert(0, provider_gpu)
        self._sessione = ort.InferenceSession(str(percorso_onnx), sess_options=opzioni, providers=provider)
        self.provider_attivi = list(self._sessione.get_providers())
        zeri = np.zeros((1, LUNGHEZZA_FINESTRA, DIM_PUNTI), dtype=np.float32)
        try:
            self.predici(zeri)                                               # primo giro (profilato)
        finally:
            self.nodi = _leggi_e_cancella_profilo(self._sessione.end_profiling())
        self.predici(zeri)                                                   # riscaldamento

    def predici(self, batch: np.ndarray) -> np.ndarray:
        """Probabilità dei 7 gesti per la finestra data, forma (1, 60, 63) → (7,)."""
        return self._sessione.run([NOME_USCITA], {NOME_INGRESSO: np.ascontiguousarray(batch, dtype=np.float32)})[0][0]

    def lstm_sulla_gpu(self) -> bool:
        """Vero se tutti i nodi LSTM hanno girato su un provider GPU."""
        return lstm_sulla_gpu(self.nodi)


def _leggi_e_cancella_profilo(percorso: str) -> list[tuple[str, str, str]]:
    """Legge il profilo JSON scritto da ONNX Runtime e lo cancella (serve solo all'avvio)."""
    try:
        with open(percorso, encoding="utf-8") as f:
            return nodi_dal_profilo(json.load(f))
    except (OSError, ValueError) as errore:
        logger.warning("Profilo di ONNX Runtime non leggibile (%s): non so dove girano i nodi", errore)
        return []
    finally:
        try:
            os.remove(percorso)
        except OSError:
            pass


def metadati_onnx(percorso: Path) -> dict[str, str] | None:
    """I metadati del .onnx letti con una sessione CPU leggera; None se il file non si apre."""
    import onnxruntime as ort

    try:
        sessione = ort.InferenceSession(str(percorso), providers=[PROVIDER_CPU])
    except Exception as errore:       # file rovinato o di un altro formato: lo si riconverte
        logger.warning("%s non si apre (%s): lo riconverto", percorso.name, str(errore).splitlines()[0][:160])
        return None
    return dict(sessione.get_modelmeta().custom_metadata_map)


def _controllo_avvio(modello: ModelloLstm, percorso_h5: Path) -> float | None:
    """Differenza massima tra il motore e il calcolo in numpy su due finestre (None se h5py manca)."""
    try:
        struttura = leggi_modello_h5(percorso_h5)
    except ImportError:
        logger.warning("h5py non installato: controllo numerico d'avvio della LSTM saltato")
        return None
    finestre = np.random.default_rng(4).uniform(0, 1, (2, LUNGHEZZA_FINESTRA, DIM_PUNTI)).astype(np.float32)
    attese = predici_numpy(struttura, finestre)
    return max(float(np.abs(modello.predici(finestre[i:i + 1]) - attese[i]).max()) for i in range(2))


def _riconverti(percorso_h5: Path, percorso_onnx: Path) -> None:
    try:
        converti(percorso_h5, percorso_onnx)
    except ImportError as errore:
        raise ErroreMotoreLstm(f"Per convertire {percorso_h5.name} in ONNX servono h5py e onnx ({errore}); "
                               f"in alternativa copiare un {percorso_onnx.name} aggiornato") from errore


def _carica_onnx(percorso_h5: Path, percorso_onnx: Path, usa_gpu: bool,
                 thread_cpu: int) -> tuple[ModelloGestiOnnx, float | None]:
    """Sessione ONNX sul file giusto (riconvertito se serve) e differenza del controllo d'avvio.

    Raises:
        ErroreMotoreLstm: se anche dopo la riconversione il controllo d'avvio fallisce.
    """
    attesi = {CHIAVE_IMPRONTA: impronta_file(percorso_h5), CHIAVE_VERSIONE: VERSIONE_CONVERSIONE}
    metadati = metadati_onnx(percorso_onnx) if percorso_onnx.is_file() else None
    riconvertito = metadati is None or any(metadati.get(k) != v for k, v in attesi.items())
    if riconvertito:
        if metadati is not None:
            logger.warning("%s non viene da questo %s o da questa conversione: lo riconverto",
                           percorso_onnx.name, percorso_h5.name)
        _riconverti(percorso_h5, percorso_onnx)
    modello = ModelloGestiOnnx(percorso_onnx, usa_gpu, thread_cpu)
    differenza = _controllo_avvio(modello, percorso_h5)
    if differenza is not None and not differenza <= TOLLERANZA_AVVIO and not riconvertito:
        logger.warning("Controllo d'avvio fallito (differenza %.2e): riconverto %s e riprovo",
                       differenza, percorso_onnx.name)
        del modello
        _riconverti(percorso_h5, percorso_onnx)
        modello = ModelloGestiOnnx(percorso_onnx, usa_gpu, thread_cpu)
        differenza = _controllo_avvio(modello, percorso_h5)
    if differenza is not None and not differenza <= TOLLERANZA_AVVIO:
        raise ErroreMotoreLstm(f"La LSTM ONNX non dà gli stessi numeri del calcolo di riferimento "
                               f"(differenza {differenza:.2e} > {TOLLERANZA_AVVIO:.0e})")
    return modello, differenza


def _carica_tf(percorso_h5: Path, motore_chiesto: str) -> tuple[ModelloLstm, dict[str, Any]]:
    from valutazione_gesto import ModelloGesti    # TensorFlow: lento da importare, solo se serve

    return ModelloGesti(percorso_h5), {"motore_chiesto": motore_chiesto, "motore_effettivo": "tf",
                                       "dispositivo_lstm": "cpu", "file": str(percorso_h5)}


def crea_modello_gesti(motore: str, percorso_h5: Path, percorso_onnx: Path, thread_cpu: int = 1,
                       consenti_ricadute: bool = True) -> tuple[ModelloLstm, dict[str, Any]]:
    """Carica la LSTM con il motore chiesto; restituisce il modello e una descrizione per run_info.json.

    Ricadute (sempre con un avviso nel log): onnx-gpu senza GPU → CPU di ONNX Runtime;
    onnxruntime non installato → TensorFlow, se c'è. I benchmark passano consenti_ricadute=False:
    meglio un errore che tempi attribuiti al motore sbagliato.

    Raises:
        ValueError: motore sconosciuto.
        ErroreMotoreLstm: nessun motore utilizzabile, ricaduta non consentita o controllo d'avvio fallito.
    """
    if motore not in MOTORI_LSTM:
        raise ValueError(f"motore_lstm deve essere uno tra {MOTORI_LSTM}, non '{motore}'")
    if motore == "tf":
        return _carica_tf(percorso_h5, motore)
    try:
        import onnxruntime  # noqa: F401  (solo per sapere se c'è)
    except ImportError as errore:
        if not consenti_ricadute:
            raise ErroreMotoreLstm("onnxruntime non installato in questo Python") from errore
        logger.warning("onnxruntime non installato in questo Python: la LSTM gira con TensorFlow (motore tf)")
        try:
            modello, info = _carica_tf(percorso_h5, motore)
        except ImportError as errore_tf:
            raise ErroreMotoreLstm("Né onnxruntime né TensorFlow sono installati in questo Python") from errore_tf
        return modello, {**info, "ricaduta": "onnxruntime non installato: TensorFlow"}

    onnx_modello, differenza = _carica_onnx(percorso_h5, percorso_onnx, motore == "onnx-gpu", thread_cpu)
    provider = onnx_modello.provider_attivi[0]
    sulla_gpu = onnx_modello.lstm_sulla_gpu()
    info: dict[str, Any] = {
        "motore_chiesto": motore, "motore_effettivo": "onnx-gpu" if provider in PROVIDER_GPU else "onnx-cpu",
        "file": str(percorso_onnx), "onnxruntime": onnx_modello.versione_ort, "provider": onnx_modello.provider_attivi,
        "nodi_per_provider": nodi_per_provider(onnx_modello.nodi), "lstm_sulla_gpu": sulla_gpu,
        "dispositivo_lstm": "gpu" if sulla_gpu else "cpu", "thread_cpu": thread_cpu, "differenza_avvio": differenza,
    }
    if motore == "onnx-gpu" and provider not in PROVIDER_GPU:
        if not consenti_ricadute:
            raise ErroreMotoreLstm("onnx-gpu chiesto ma nessuna GPU disponibile per ONNX Runtime")
        info["ricaduta"] = "GPU non disponibile: CPU"
    elif motore == "onnx-gpu" and not sulla_gpu:
        logger.warning("Con %s gli strati LSTM restano sulla CPU (questo provider non sa fare la LSTM con relu); "
                       "sulla GPU vanno solo: %s. Per la LSTM tutta sulla GPU serve onnxruntime-directml.",
                       provider, ", ".join(info["nodi_per_provider"].get(provider, [])) or "nulla")
    logger.info("LSTM pronta: motore %s, provider %s, LSTM sulla GPU: %s, controllo d'avvio %s",
                info["motore_effettivo"], provider, "sì" if sulla_gpu else "no",
                "saltato" if differenza is None else f"differenza {differenza:.1e}")
    return onnx_modello, info
