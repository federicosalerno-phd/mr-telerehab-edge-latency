"""
ISPEZIONA_MEDIAPIPE.PY - Cosa c'è dentro hand_landmarker.task e quanto costano le sue due reti da sole
=====================================================================================================
Il file .task di MediaPipe è un archivio zip con due reti TensorFlow Lite:
- hand_detector.tflite: trova il palmo nell'immagine intera (ingresso 192x192);
- hand_landmarks_detector.tflite: trova i 21 punti nel ritaglio della mano (ingresso 224x224).
Questo programma (con il Python di rete6g, che ha TensorFlow; si usa solo in lettura) elenca per
ogni rete ingressi, uscite, operatori usati e quanto tempo costa una chiamata da sola sulla CPU
(interprete TFLite con XNNPACK, 1 thread e più thread). Serve a capire quanta parte dei ~21 ms di
MediaPipe (modo immagine) è calcolo delle reti e quanta è il resto (preparazione dell'immagine,
ritaglio, filtri): solo la prima parte si sposterebbe sulla GPU.

Uso:  ..\\rete6g\\venv\\Scripts\\python.exe -B ispeziona_mediapipe.py [--ripetizioni 300]
"""

from __future__ import annotations

import argparse
import collections
import json
import logging
import sys
import time
import zipfile
from pathlib import Path
from typing import Any

import numpy as np

from sicurezza_misure import via_libera

logger = logging.getLogger("ispeziona_mediapipe")
CARTELLA_BASE = Path(__file__).resolve().parent


def reti_nel_task(percorso: Path) -> dict[str, bytes]:
    """Le reti .tflite contenute nel file .task (zip), per nome."""
    with zipfile.ZipFile(percorso) as archivio:
        return {nome: archivio.read(nome) for nome in archivio.namelist() if nome.endswith(".tflite")}


def descrivi(contenuto: bytes, ripetizioni: int, thread: tuple[int, ...]) -> dict[str, Any]:
    """Ingressi, uscite, operatori e tempo di una chiamata (mediana, p95) per numero di thread."""
    import tensorflow as tf

    interprete = tf.lite.Interpreter(model_content=contenuto, num_threads=1)
    interprete.allocate_tensors()
    operatori = collections.Counter(op["op_name"] for op in interprete._get_ops_details())
    tipi_pesi = collections.Counter(str(t["dtype"].__name__) for t in interprete.get_tensor_details())
    info: dict[str, Any] = {
        "ingressi": [(d["name"], list(d["shape"]), d["dtype"].__name__) for d in interprete.get_input_details()],
        "uscite": [(d["name"], list(d["shape"]), d["dtype"].__name__) for d in interprete.get_output_details()],
        "operatori": dict(operatori.most_common()), "tipi_tensori": dict(tipi_pesi), "tempi_ms": {},
    }
    for n in thread:
        interprete = tf.lite.Interpreter(model_content=contenuto, num_threads=n)
        interprete.allocate_tensors()
        ingresso = interprete.get_input_details()[0]
        dati = np.random.default_rng(0).uniform(0, 1, ingresso["shape"]).astype(ingresso["dtype"])
        tempi = []
        for k in range(ripetizioni + 20):
            interprete.set_tensor(ingresso["index"], dati)
            inizio = time.perf_counter_ns()
            interprete.invoke()
            if k >= 20:
                tempi.append((time.perf_counter_ns() - inizio) / 1e6)
        info["tempi_ms"][f"{n} thread"] = {"mediana": round(float(np.median(tempi)), 3),
                                           "p95": round(float(np.percentile(tempi, 95)), 3)}
    return info


def main() -> None:
    """Punto di ingresso da riga di comando."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    parser = argparse.ArgumentParser(description="Le due reti di hand_landmarker.task: struttura e tempi su CPU")
    parser.add_argument("--task", type=Path, default=CARTELLA_BASE / "modelli" / "hand_landmarker.task")
    parser.add_argument("--ripetizioni", type=int, default=300)
    parser.add_argument("--forza", action="store_true")
    args = parser.parse_args()
    if not via_libera(args.forza):
        sys.exit(3)
    risultati = {nome: descrivi(contenuto, args.ripetizioni, (1, 4)) for nome, contenuto in reti_nel_task(args.task).items()}
    print(json.dumps(risultati, indent=2, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
