"""
PROVA_MEDIAPIPE_ONNX.PY - Prototipo: le reti di MediaPipe in ONNX danno gli stessi numeri? Quanto costano su GPU?
================================================================================================================
Due passi (come controllo_lstm.py):

1. riferimento (Python di rete6g, ha TensorFlow; solo lettura): immagini di prova (a caso e con la mano
   disegnata) passate alle due reti .tflite originali con l'interprete TFLite; ingressi e uscite in
   modelli\\riferimento_mediapipe.npz.
       ..\\rete6g\\venv\\Scripts\\python.exe -B prova_mediapipe_onnx.py riferimento
2. confronta (venv GPU): le stesse immagini alle reti ONNX (tflite_a_onnx.py) con ONNX Runtime su CPU e su
   CUDA: differenza dalle uscite di TFLite e tempo di una chiamata (mediana, p95) al ritmo del server.
       .venv_gpu\\Scripts\\python.exe prova_mediapipe_onnx.py confronta

È solo la parte "reti": la preparazione dell'immagine, il ritaglio della mano, le ancore del palmo e i
filtri di MediaPipe non ci sono. Serve a sapere quanto si guadagnerebbe portando le reti sulla GPU.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
import time
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any, Sequence

import cv2
import numpy as np

from sicurezza_misure import via_libera

logger = logging.getLogger("prova_mediapipe_onnx")
CARTELLA_BASE = Path(__file__).resolve().parent
RIFERIMENTO = CARTELLA_BASE / "modelli" / "riferimento_mediapipe.npz"
RETI = {"rilevatore": ("hand_detector.tflite", "mano_rilevatore.onnx", 192),
        "punti": ("hand_landmarks_detector.tflite", "mano_punti.onnx", 224)}


def immagini_di_prova(lato: int, seme: int = 0) -> np.ndarray:
    """(n, lato, lato, 3) float32 in [0, 1]: 4 a caso e 6 con la mano disegnata (intera o ritagliata)."""
    sys.path.insert(0, str(CARTELLA_BASE / "tests"))
    from mano_disegnata import disegna_mano

    rng = np.random.default_rng(seme)
    immagini = [rng.uniform(0, 1, (lato, lato, 3)) for _ in range(4)]
    for k in range(6):
        bgr = disegna_mano(cx=300 + 10 * k, angolo=-0.2 + 0.08 * k, scala=0.9, seme=k)
        if lato == 224:                                    # la rete dei punti vede il ritaglio della mano
            bgr = bgr[100:460, 140:500]
        rgb = cv2.cvtColor(cv2.resize(bgr, (lato, lato), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)
        immagini.append(rgb.astype(np.float32) / 255.0)
    return np.asarray(immagini, dtype=np.float32)


def crea_riferimento(task: Path, uscita: Path) -> None:
    """Uscite delle reti .tflite originali (interprete TFLite) sulle immagini di prova."""
    import tensorflow as tf

    dati: dict[str, np.ndarray] = {}
    with zipfile.ZipFile(task) as archivio:
        for chiave, (nome_tflite, _, lato) in RETI.items():
            interprete = tf.lite.Interpreter(model_content=archivio.read(nome_tflite), num_threads=1)
            interprete.allocate_tensors()
            ingresso = interprete.get_input_details()[0]["index"]
            immagini = immagini_di_prova(lato)
            dati[f"{chiave}_ingressi"] = immagini
            uscite: list[list[np.ndarray]] = []
            for immagine in immagini:
                interprete.set_tensor(ingresso, immagine[np.newaxis])
                interprete.invoke()
                uscite.append([interprete.get_tensor(d["index"]).copy() for d in interprete.get_output_details()])
            for j in range(len(uscite[0])):
                dati[f"{chiave}_uscita{j}"] = np.concatenate([u[j] for u in uscite])
    np.savez_compressed(uscita, **dati)
    logger.info("Riferimento TFLite salvato in %s", uscita)


def _sessione(percorso: Path, provider: str, thread: int) -> Any:
    import onnxruntime as ort

    if provider == "CUDAExecutionProvider" and hasattr(ort, "preload_dlls"):
        ort.preload_dlls()
    opzioni = ort.SessionOptions()
    opzioni.intra_op_num_threads = thread
    opzioni.add_session_config_entry("session.intra_op.allow_spinning", "0")
    # Su questa scheda (Ampere) CUDA usa di base TF32, più approssimato: 0,1 px di scarto sul palmo.
    # Senza TF32 lo scarto torna 2e-4 come sulla CPU e il tempo non cambia (misurato il 04/11).
    scelta: Any = ("CUDAExecutionProvider", {"use_tf32": "0"}) if provider == "CUDAExecutionProvider" else provider
    return ort.InferenceSession(str(percorso), sess_options=opzioni, providers=[scelta, "CPUExecutionProvider"])


def _tempi(sessione: Any, immagine: np.ndarray, ripetizioni: int, ritmo_hz: float) -> dict[str, float]:
    nome = sessione.get_inputs()[0].name
    for _ in range(30):
        sessione.run(None, {nome: immagine})
    tempi = []
    prossima = time.perf_counter()
    for _ in range(ripetizioni):
        if ritmo_hz:
            attesa = prossima - time.perf_counter()
            if attesa > 0:
                time.sleep(attesa)
            prossima += 1 / ritmo_hz
        inizio = time.perf_counter_ns()
        sessione.run(None, {nome: immagine})
        tempi.append((time.perf_counter_ns() - inizio) / 1e6)
    return {"mediana": round(float(np.median(tempi)), 3), "p95": round(float(np.percentile(tempi, 95)), 3)}


def confronta(riferimento: Path, ripetizioni: int) -> dict[str, Any]:
    """Differenze dalle uscite di TFLite e tempi, per rete e per provider."""
    import onnxruntime as ort

    dati = np.load(riferimento)
    provider = [p for p in ("CUDAExecutionProvider", "DmlExecutionProvider") if p in ort.get_available_providers()]
    configurazioni = [("CPU 1 thread", "CPUExecutionProvider", 1), ("CPU 4 thread", "CPUExecutionProvider", 4)]
    configurazioni += [(p.replace("ExecutionProvider", ""), p, 1) for p in provider]
    esito: dict[str, Any] = {}
    for chiave, (_, nome_onnx, _) in RETI.items():
        immagini = dati[f"{chiave}_ingressi"]
        attese = [dati[k] for k in sorted(dati.files) if k.startswith(f"{chiave}_uscita")]
        for etichetta, prov, thread in configurazioni:
            sessione = _sessione(CARTELLA_BASE / "modelli" / nome_onnx, prov, thread)
            nome = sessione.get_inputs()[0].name
            uscite = [sessione.run(None, {nome: immagini[i:i + 1]}) for i in range(len(immagini))]
            differenze = [float(np.abs(np.concatenate([u[j] for u in uscite]) - attese[j]).max())
                          for j in range(len(attese))]
            prova = immagini[-1:]
            esito[f"{chiave} | {etichetta}"] = {
                "provider_sessione": sessione.get_providers()[0], "diff_max_per_uscita": differenze,
                "tempo_ms_libero": _tempi(sessione, prova, ripetizioni, 0),
                "tempo_ms_30hz": _tempi(sessione, prova, ripetizioni, 30)}
    for etichetta, prov, thread in configurazioni:          # modo "immagine": le due reti per ogni immagine
        coppia = _Coppia(*(_sessione(CARTELLA_BASE / "modelli" / RETI[k][1], prov, thread) for k in RETI),
                         *(dati[f"{k}_ingressi"][-1:] for k in RETI))
        esito[f"rilevatore + punti | {etichetta}"] = {
            "provider_sessione": prov, "diff_max_per_uscita": [],
            "tempo_ms_libero": _tempi(coppia, coppia.immagine, ripetizioni, 0),
            "tempo_ms_30hz": _tempi(coppia, coppia.immagine, ripetizioni, 30)}
    return esito


class _Coppia:
    """Le due reti una dopo l'altra, con la stessa interfaccia di una sessione (per _tempi)."""

    def __init__(self, rilevatore: Any, punti: Any, img_rilevatore: np.ndarray, img_punti: np.ndarray) -> None:
        self._r, self._p = rilevatore, punti
        self._ingressi = ({rilevatore.get_inputs()[0].name: img_rilevatore}, {punti.get_inputs()[0].name: img_punti})
        self.immagine = img_rilevatore

    def get_inputs(self) -> list[Any]:
        return self._r.get_inputs()

    def run(self, _uscite: Any, _ingressi: Any) -> None:
        self._r.run(None, self._ingressi[0])
        self._p.run(None, self._ingressi[1])


def _argomenti(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Reti di MediaPipe in ONNX: numeri e tempi (prototipo)")
    sotto = parser.add_subparsers(dest="comando", required=True)
    rif = sotto.add_parser("riferimento")
    rif.add_argument("--task", type=Path, default=CARTELLA_BASE / "modelli" / "hand_landmarker.task")
    con = sotto.add_parser("confronta")
    con.add_argument("--ripetizioni", type=int, default=300)
    con.add_argument("--forza", action="store_true")
    return parser.parse_args(argv)


def main() -> None:
    """Punto di ingresso da riga di comando."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    args = _argomenti()
    if args.comando == "riferimento":
        crea_riferimento(args.task, RIFERIMENTO)
        return
    if not via_libera(args.forza):
        sys.exit(3)
    esito = confronta(RIFERIMENTO, args.ripetizioni)
    righe = [f"# Reti di MediaPipe in ONNX — {datetime.now():%d/%m/%Y %H:%M}", "",
             "| Rete e calcolo | Provider usato | Diff. max da TFLite (per uscita) | ms una dopo l'altra (mediana / p95) "
             "| ms a 30 Hz (mediana / p95) |", "|---|---|---|---|---|"]
    for nome, r in esito.items():
        diff = ", ".join(f"{d:.1e}" for d in r["diff_max_per_uscita"])
        righe.append(f"| {nome} | {r['provider_sessione']} | {diff} | {r['tempo_ms_libero']['mediana']} / "
                     f"{r['tempo_ms_libero']['p95']} | {r['tempo_ms_30hz']['mediana']} / {r['tempo_ms_30hz']['p95']} |")
    testo = "\n".join(righe) + "\n"
    cartella = CARTELLA_BASE / "misure" / f"prova_mediapipe_onnx_{datetime.now():%Y%m%d_%H%M%S}"
    cartella.mkdir(parents=True, exist_ok=True)
    (cartella / "riepilogo.md").write_text(testo, encoding="utf-8")
    (cartella / "riepilogo.json").write_text(json.dumps(esito, indent=2), encoding="utf-8")
    print(testo)


if __name__ == "__main__":
    main()
