"""
VERIFICA_GPU.PY - Quali strade per usare la GPU funzionano su questo PC, e con quali versioni
============================================================================================
Controlla, una per una, senza installare nulla:
1. scheda e driver NVIDIA (nvidia-smi);
2. ONNX Runtime nel Python che esegue questo file: versione, provider (CUDA, DirectML, CPU) e una
   prova vera: una piccola rete con un'operazione LSTM con relu (come la nostra) e una convoluzione
   (come le reti di MediaPipe), per vedere su quale provider girano davvero e se il risultato è giusto;
3. ONNX Runtime negli altri venv della copia (.venv_gpu = CUDA, .venv_dml = DirectML), se ci sono;
4. TensorFlow nel venv rete6g: vede la GPU? (su Windows, dalla 2.11, no);
5. MediaPipe: il delegato GPU si può creare? (su Windows, per Python, no);
6. WSL2 (Linux dentro Windows): c'è una distribuzione installata?

Uso:  .venv_gpu\\Scripts\\python.exe verifica_gpu.py            (riepilogo in tabella)
      .venv_gpu\\Scripts\\python.exe verifica_gpu.py --json      (tutto in JSON)
Le prove sono piccole (frazioni di secondo); i benchmark veri sono in benchmark_lstm.py e benchmark_server.py.
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import numpy as np

from sicurezza_misure import via_libera

logger = logging.getLogger("verifica_gpu")

CARTELLA_BASE = Path(__file__).resolve().parent
PYTHON_RETE6G = CARTELLA_BASE.parent / "rete6g" / "venv" / "Scripts" / "python.exe"
ALTRI_VENV = {"venv CUDA (.venv_gpu)": CARTELLA_BASE / ".venv_gpu" / "Scripts" / "python.exe",
              "venv DirectML (.venv_dml)": CARTELLA_BASE / ".venv_dml" / "Scripts" / "python.exe"}
MODELLO_MANO = CARTELLA_BASE / "modelli" / "hand_landmarker.task"


def _esegui(comando: list[str], timeout: float = 120) -> tuple[int, str]:
    """Esegue un comando e restituisce codice d'uscita e testo (uscita + errori)."""
    try:
        r = subprocess.run(comando, capture_output=True, timeout=timeout, check=False)
    except (OSError, subprocess.TimeoutExpired) as errore:
        return -1, str(errore)
    testo = (r.stdout + r.stderr).decode("utf-8", errors="replace")
    if "\x00" in testo:                                   # wsl.exe scrive in UTF-16
        testo = (r.stdout + r.stderr).decode("utf-16-le", errors="replace")
    return r.returncode, testo.strip()


def scheda_nvidia() -> dict[str, Any]:
    """Nome, driver, memoria e versione CUDA massima del driver (nvidia-smi)."""
    codice, testo = _esegui(["nvidia-smi", "--query-gpu=name,driver_version,memory.total,pstate",
                             "--format=csv,noheader"])
    if codice != 0:
        return {"ok": False, "errore": testo[:300]}
    nome, driver, memoria, stato = [p.strip() for p in testo.splitlines()[0].split(",")]
    _, completo = _esegui(["nvidia-smi"])
    trovato = re.search(r"CUDA Version:\s*([\d.]+)", completo)
    cuda = trovato.group(1) if trovato else None
    return {"ok": True, "nome": nome, "driver": driver, "memoria": memoria, "stato_energia": stato,
            "cuda_massima_driver": cuda}


def _rete_di_prova(percorso: Path) -> None:
    """Una rete minuscola: LSTM con relu (come la nostra) e una convoluzione 3x3 (come MediaPipe)."""
    import onnx
    from onnx import TensorProto, helper, numpy_helper

    rng = np.random.default_rng(0)
    pesi = [numpy_helper.from_array(rng.normal(0, 0.3, (1, 16, 3)).astype(np.float32), "W"),
            numpy_helper.from_array(rng.normal(0, 0.3, (1, 16, 4)).astype(np.float32), "R"),
            numpy_helper.from_array(rng.normal(0, 0.3, (8, 3, 3, 3)).astype(np.float32), "K")]
    nodi = [helper.make_node("LSTM", ["x", "W", "R"], ["y"], name="lstm_relu", hidden_size=4,
                             activations=["Sigmoid", "Relu", "Relu"]),
            helper.make_node("Conv", ["img", "K"], ["conv"], name="conv3x3", pads=[1, 1, 1, 1])]
    grafo = helper.make_graph(nodi, "prova", [helper.make_tensor_value_info("x", TensorProto.FLOAT, [5, 1, 3]),
                                               helper.make_tensor_value_info("img", TensorProto.FLOAT, [1, 3, 8, 8])],
                              [helper.make_tensor_value_info("y", TensorProto.FLOAT, None),
                               helper.make_tensor_value_info("conv", TensorProto.FLOAT, None)], initializer=pesi)
    modello = helper.make_model(grafo, opset_imports=[helper.make_opsetid("", 17)])
    modello.ir_version = 8
    onnx.save(modello, str(percorso))


def onnxruntime_qui(percorso: Path | None) -> dict[str, Any]:
    """ONNX Runtime nel Python corrente: versione, provider e dove girano davvero LSTM relu e convoluzione.

    Args:
        percorso: la rete di prova (_rete_di_prova); None se non è stato possibile crearla.
    """
    try:
        import onnxruntime as ort
    except ImportError:
        return {"installato": False}
    from motore_lstm import PROVIDER_CPU, nodi_dal_profilo, scegli_provider_gpu

    info: dict[str, Any] = {"installato": True, "versione": ort.__version__,
                            "pacchetto": _pacchetto_ort(), "provider_disponibili": ort.get_available_providers()}
    gpu = scegli_provider_gpu(info["provider_disponibili"])
    if gpu is None:
        info["prova"] = "nessun provider GPU in questo pacchetto"
        return info
    if gpu == "CUDAExecutionProvider" and hasattr(ort, "preload_dlls"):
        ort.preload_dlls()
    if percorso is None:
        info["prova"] = "rete di prova non disponibile (manca il pacchetto onnx): prova saltata"
        return info
    # ignore_cleanup_errors: se il provider fallisce a metà, il profilo può restare aperto e Windows
    # non lo lascerebbe cancellare, nascondendo l'errore vero
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as cartella:
        ingressi = {"x": np.random.default_rng(1).normal(size=(5, 1, 3)).astype(np.float32),
                    "img": np.random.default_rng(2).normal(size=(1, 3, 8, 8)).astype(np.float32)}
        cpu = ort.InferenceSession(str(percorso), providers=[PROVIDER_CPU]).run(None, ingressi)
        opzioni = ort.SessionOptions()
        opzioni.enable_profiling = True
        opzioni.profile_file_prefix = str(Path(cartella) / "profilo")
        if gpu == "DmlExecutionProvider":
            opzioni.enable_mem_pattern = False
        try:
            sessione = ort.InferenceSession(str(percorso), sess_options=opzioni, providers=[gpu, PROVIDER_CPU])
            uscite = sessione.run(None, ingressi)
            with open(sessione.end_profiling(), encoding="utf-8") as f:
                nodi = nodi_dal_profilo(json.load(f))
        except Exception as errore:   # qualunque errore del provider va riportato, non deve fermare la verifica
            info["prova"] = f"errore con {gpu}: {errore!r}"[:400]
            return info
    differenza = max(float(np.abs(a - b).max()) for a, b in zip(uscite, cpu))
    per_tipo = {tipo: provider for _, tipo, provider in nodi}       # si guarda il tipo di operatore, non il nome
    # DirectML compila insieme i nodi che sa fare in un "DmlFusedNode": la convoluzione finisce lì dentro
    fusi = [f"{provider} (nodo fuso {tipo})" for _, tipo, provider in nodi if tipo.startswith("DmlFusedNode")]
    info["prova"] = {"provider": gpu, "provider_sessione": sessione.get_providers(),
                     "lstm_relu_su": per_tipo.get("LSTM"),
                     "convoluzione_su": per_tipo.get("Conv") or (fusi[0] if fusi else None),
                     "nodi": nodi, "differenza_dalla_cpu": differenza}
    if gpu == "CUDAExecutionProvider":
        info["librerie_cuda"] = _librerie_nvidia()
    return info


def _pacchetto_ort() -> str | None:
    """Quale pacchetto di ONNX Runtime è installato (onnxruntime, -gpu o -directml)."""
    from importlib import metadata

    for nome in ("onnxruntime-gpu", "onnxruntime-directml", "onnxruntime"):
        try:
            return f"{nome} {metadata.version(nome)}"
        except metadata.PackageNotFoundError:
            continue
    return None


def _librerie_nvidia() -> dict[str, str]:
    """Versioni dei pacchetti nvidia-* (CUDA, cuDNN, cuBLAS...) installati nel venv."""
    from importlib import metadata

    return {d.metadata["Name"]: d.version for d in metadata.distributions()
            if (d.metadata["Name"] or "").lower().startswith("nvidia-")}


def onnxruntime_altrove(python: Path, percorso: Path | None) -> dict[str, Any]:
    """Lo stesso controllo, eseguito con un altro Python (un altro venv della copia)."""
    if not python.is_file() or Path(sys.executable).resolve() == python.resolve():
        return {"presente": python.is_file(), "nota": "è il Python corrente" if python.is_file() else "venv assente"}
    comando = [str(python), "-B", str(Path(__file__).resolve()), "--solo-onnxruntime"]
    codice, testo = _esegui(comando + ([str(percorso)] if percorso else []))
    return _ultimo_json(testo) or {"presente": True, "errore": testo[-400:], "codice": codice}


def _ultimo_json(testo: str) -> dict[str, Any] | None:
    """L'ultima riga che è un oggetto JSON (gli avvisi di TensorFlow e simili si mescolano all'uscita)."""
    for riga in reversed(testo.splitlines()):
        if riga.strip().startswith("{"):
            try:
                return json.loads(riga)
            except ValueError:
                continue
    return None


def tensorflow_rete6g() -> dict[str, Any]:
    """TensorFlow nel venv rete6g (solo lettura): versione e GPU viste."""
    if not PYTHON_RETE6G.is_file():
        return {"presente": False}
    codice, testo = _esegui([str(PYTHON_RETE6G), "-B", "-c",
                             "import os; os.environ['TF_CPP_MIN_LOG_LEVEL']='3'; import json, tensorflow as tf; "
                             "print(json.dumps({'versione': tf.__version__, 'cuda': tf.test.is_built_with_cuda(), "
                             "'gpu': [d.name for d in tf.config.list_physical_devices('GPU')]}))"])
    return _ultimo_json(testo) or {"errore": testo[-300:], "codice": codice}


def mediapipe_gpu() -> dict[str, Any]:
    """MediaPipe nel Python corrente: si può creare HandLandmarker con il delegato GPU?"""
    try:
        import mediapipe as mp
        from mediapipe.tasks import python as mp_tasks
        from mediapipe.tasks.python import vision
    except ImportError:
        return {"installato": False}
    info: dict[str, Any] = {"installato": True, "versione": mp.__version__}
    try:
        opzioni = vision.HandLandmarkerOptions(base_options=mp_tasks.BaseOptions(
            model_asset_path=str(MODELLO_MANO), delegate=mp_tasks.BaseOptions.Delegate.GPU))
        vision.HandLandmarker.create_from_options(opzioni).close()
        info["delegato_gpu"] = "creato"
    except Exception as errore:   # su Windows è atteso un errore: lo si riporta
        info["delegato_gpu"] = f"non disponibile: {str(errore).splitlines()[0][:200]}"
    return info


def wsl() -> dict[str, Any]:
    """WSL2: c'è una distribuzione Linux installata?"""
    codice, testo = _esegui(["wsl.exe", "-l", "-v"], timeout=30)
    distribuzioni = [r.strip(" *") for r in testo.splitlines()[1:] if r.strip()] if codice == 0 else []
    return {"comando_presente": codice != -1, "distribuzioni": distribuzioni,
            "nota": None if distribuzioni else "nessuna distribuzione installata"}


def verifica() -> dict[str, Any]:
    """Tutti i controlli."""
    risultati: dict[str, Any] = {"python": sys.executable, "scheda_nvidia": scheda_nvidia()}
    with tempfile.TemporaryDirectory() as cartella:
        percorso: Path | None = Path(cartella) / "prova.onnx"
        try:
            _rete_di_prova(percorso)
        except ImportError:
            percorso = None
        risultati["onnxruntime_qui"] = onnxruntime_qui(percorso)
        for nome, python in ALTRI_VENV.items():
            risultati[f"onnxruntime {nome}"] = onnxruntime_altrove(python, percorso)
    risultati["tensorflow_rete6g"] = tensorflow_rete6g()
    risultati["mediapipe"] = mediapipe_gpu()
    risultati["wsl2"] = wsl()
    return risultati


def _sintesi_ort(info: dict[str, Any]) -> str:
    if info.get("nota") == "è il Python corrente":
        return "è il Python corrente (vedi la riga sopra)"
    if not info.get("installato", info.get("presente", False)):
        return "non installato"
    prova = info.get("prova")
    base = f"{info.get('pacchetto') or info.get('versione')}; provider: {', '.join(info.get('provider_disponibili', []))}"
    if isinstance(prova, dict):
        return (f"{base}. Prova: LSTM relu su {prova['lstm_relu_su']}, convoluzione su {prova['convoluzione_su']}, "
                f"differenza dalla CPU {prova['differenza_dalla_cpu']:.1e}")
    return f"{base}. {prova or info.get('nota') or info.get('errore', '')}"


def testo(risultati: dict[str, Any]) -> str:
    """Riepilogo leggibile."""
    s = risultati["scheda_nvidia"]
    righe = ["VERIFICA GPU", "============",
             f"Scheda: {s.get('nome')} ({s.get('memoria')}), driver {s.get('driver')}, CUDA fino a "
             f"{s.get('cuda_massima_driver')}" if s.get("ok") else f"Scheda NVIDIA: non trovata ({s.get('errore')})",
             f"ONNX Runtime qui ({risultati['python']}): {_sintesi_ort(risultati['onnxruntime_qui'])}"]
    for nome in ALTRI_VENV:
        righe.append(f"ONNX Runtime {nome}: {_sintesi_ort(risultati[f'onnxruntime {nome}'])}")
    tf = risultati["tensorflow_rete6g"]
    righe.append(f"TensorFlow (rete6g): {tf.get('versione')}, GPU viste: {tf.get('gpu')} "
                 "(su Windows TensorFlow usa solo la CPU dalla 2.11)" if "versione" in tf else f"TensorFlow: {tf}")
    mp = risultati["mediapipe"]
    righe.append(f"MediaPipe {mp.get('versione')}: delegato GPU {mp.get('delegato_gpu')}" if mp.get("installato")
                 else "MediaPipe: non installato in questo Python")
    w = risultati["wsl2"]
    righe.append(f"WSL2: {', '.join(w['distribuzioni']) or w['nota']}")
    return "\n".join(righe)


def main() -> None:
    """Punto di ingresso da riga di comando."""
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")
    for flusso in (sys.stdout, sys.stderr):
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(errors="replace")
    parser = argparse.ArgumentParser(description="Quali strade GPU funzionano su questo PC")
    parser.add_argument("--json", action="store_true", help="stampa tutto in JSON")
    parser.add_argument("--forza", action="store_true", help="verifica anche se il server delle misure è acceso")
    parser.add_argument("--solo-onnxruntime", nargs="?", const="", default=None,
                        help=argparse.SUPPRESS)          # usato per gli altri venv: percorso della rete di prova
    args = parser.parse_args()
    if args.solo_onnxruntime is not None:
        print(json.dumps(onnxruntime_qui(Path(args.solo_onnxruntime) if args.solo_onnxruntime else None),
                         default=str))
        return
    # Le prove sono brevi, ma caricano TensorFlow e MediaPipe: qualche secondo di CPU piena
    if not via_libera(args.forza):
        sys.exit(3)
    risultati = verifica()
    print(json.dumps(risultati, indent=2, ensure_ascii=False, default=str) if args.json else testo(risultati))


if __name__ == "__main__":
    main()
