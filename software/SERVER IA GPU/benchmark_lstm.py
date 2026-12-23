"""
BENCHMARK_LSTM.PY - Quanto costa una finestra della LSTM con ogni motore (da sola, senza server)
================================================================================================
Misura il tempo di una chiamata predici() come la misura il server (lstm_us), su finestre
realistiche (modelli\\riferimento_keras.npz, se c'è), e quanta CPU consuma ogni chiamata:
la CPU usata dalla LSTM è tolta a MediaPipe, che lavora in parallelo nel server.

Le chiamate arrivano al ritmo del server (--ritmo-hz 30: una ogni 33 ms, con pause in mezzo
come nella realtà; 0 = una dopo l'altra). Ogni motore gira nel Python che lo possiede:
    ..\\rete6g\\venv\\Scripts\\python.exe -B benchmark_lstm.py --motori tf
    .venv_gpu\\Scripts\\python.exe benchmark_lstm.py --motori onnx-cpu,onnx-gpu --thread 1,2
    .venv_dml\\Scripts\\python.exe benchmark_lstm.py --motori onnx-gpu
Prima di partire controlla che il server delle misure sia spento (sicurezza_misure.py).
Risultati: misure\\benchmark_lstm_<nome>_<data_ora>\\ (riepilogo.md, riepilogo.json, tempi.csv).
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import platform
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Sequence

import numpy as np

from config import MOTORI_LSTM, nome_valido
from controllo_lstm import RIFERIMENTO_PREDEFINITO, finestre_casuali
from converti_lstm_onnx import H5_PREDEFINITO, ONNX_PREDEFINITO
from motore_lstm import crea_modello_gesti
from sicurezza_misure import via_libera

logger = logging.getLogger("benchmark_lstm")
CARTELLA_BASE = Path(__file__).resolve().parent


def statistiche_ms(valori_us: Sequence[float]) -> dict[str, float]:
    """Mediana, p95, p99, media e massimo in millisecondi."""
    v = np.asarray(valori_us, dtype=np.float64) / 1000
    return {"n": int(v.size), "mediana": round(float(np.median(v)), 3), "p95": round(float(np.percentile(v, 95)), 3),
            "p99": round(float(np.percentile(v, 99)), 3), "media": round(float(v.mean()), 3),
            "massimo": round(float(v.max()), 3)}


def finestre_di_misura(riferimento: Path) -> np.ndarray:
    """Finestre realistiche dal riferimento Keras (mano disegnata), altrimenti casuali."""
    if riferimento.is_file():
        dati = np.load(riferimento)
        scelte = dati["finestre"][np.char.startswith(dati["gruppi"].astype(str), "mano")]
        if len(scelte):
            return scelte
    return finestre_casuali(0, 16)


def misura(modello: Any, finestre: np.ndarray, ripetizioni: int, riscaldamento: int,
           ritmo_hz: float) -> tuple[list[float], float]:
    """Tempo (µs) di ogni chiamata, al ritmo richiesto, e CPU media del processo per chiamata (ms).

    La CPU si misura sull'intera serie e si divide per le chiamate: su Windows il contatore della
    CPU avanza a scatti di 15,6 ms, troppo grossi per una chiamata sola. Nelle pause tra una
    chiamata e l'altra il processo dorme, quindi la media è la CPU spesa dalla LSTM (tutti i thread).
    """
    for k in range(riscaldamento):
        modello.predici(finestre[k % len(finestre)][np.newaxis])
    periodo = 1.0 / ritmo_hz if ritmo_hz > 0 else 0.0
    tempi = []
    prossima = time.perf_counter()
    cpu_inizio = time.process_time_ns()
    for k in range(ripetizioni):
        if periodo:
            attesa = prossima - time.perf_counter()
            if attesa > 0:
                time.sleep(attesa)
            prossima += periodo
        batch = finestre[k % len(finestre)][np.newaxis]
        t0 = time.perf_counter_ns()
        modello.predici(batch)
        tempi.append((time.perf_counter_ns() - t0) / 1000)
    cpu_ms = (time.process_time_ns() - cpu_inizio) / 1e6 / ripetizioni
    return tempi, round(cpu_ms, 3)


def _argomenti(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Tempo della LSTM per motore (da sola)")
    parser.add_argument("--motori", default="onnx-cpu,onnx-gpu", help=f"tra {', '.join(MOTORI_LSTM)}")
    parser.add_argument("--thread", default="1", help="thread CPU di ONNX Runtime da provare, es. 1,2")
    parser.add_argument("--ripetizioni", type=int, default=600)
    parser.add_argument("--riscaldamento", type=int, default=50)
    parser.add_argument("--ritmo-hz", type=float, default=30.0, help="chiamate al secondo, 0 = una dopo l'altra")
    parser.add_argument("--riferimento", type=Path, default=RIFERIMENTO_PREDEFINITO)
    parser.add_argument("--h5", type=Path, default=H5_PREDEFINITO)
    parser.add_argument("--onnx", type=Path, default=ONNX_PREDEFINITO)
    parser.add_argument("--nome", default="prova")
    parser.add_argument("--cartella-misure", type=Path, default=CARTELLA_BASE / "misure")
    parser.add_argument("--forza", action="store_true", help="misura anche se il server delle misure è acceso")
    args = parser.parse_args(argv)
    args.motori = [m.strip() for m in args.motori.split(",") if m.strip()]
    if not args.motori or any(m not in MOTORI_LSTM for m in args.motori):
        parser.error(f"--motori: valori tra {MOTORI_LSTM}")
    try:
        args.thread = [int(t) for t in args.thread.split(",")]
    except ValueError:
        parser.error("--thread: numeri separati da virgole, es. 1,2")
    if args.ripetizioni < 10 or args.riscaldamento < 1 or args.ritmo_hz < 0 or not nome_valido(args.nome):
        parser.error("--ripetizioni >= 10, --riscaldamento >= 1, --ritmo-hz >= 0, --nome semplice")
    return args


def main() -> None:
    """Punto di ingresso da riga di comando."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    for flusso in (sys.stdout, sys.stderr):
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(errors="replace")
    args = _argomenti()
    if not via_libera(args.forza):
        sys.exit(3)
    finestre = finestre_di_misura(args.riferimento)
    risultati: list[dict[str, Any]] = []
    tempi_csv: list[tuple[str, int, float]] = []
    for motore in args.motori:
        for thread in (args.thread if motore != "tf" else [0]):
            if not via_libera(args.forza):        # il server delle misure può essere stato acceso nel frattempo
                sys.exit(3)
            # niente ricadute: se il motore chiesto non c'è, errore invece di tempi con l'etichetta sbagliata
            modello, info = crea_modello_gesti(motore, args.h5, args.onnx, max(thread, 1), consenti_ricadute=False)
            etichetta = motore if motore == "tf" else (
                f"{motore} ({info['provider'][0]}, LSTM su {info['dispositivo_lstm'].upper()}, {thread} thread)")
            logger.info("Misuro %s: %d chiamate a %s", etichetta, args.ripetizioni,
                        f"{args.ritmo_hz:g} Hz" if args.ritmo_hz else "ritmo libero")
            tempi, cpu_ms = misura(modello, finestre, args.ripetizioni, args.riscaldamento, args.ritmo_hz)
            risultati.append({"motore": etichetta, "info": info, "tempo_ms": statistiche_ms(tempi),
                              "cpu_media_ms": cpu_ms})
            tempi_csv += [(etichetta, k, round(t, 1)) for k, t in enumerate(tempi)]
            del modello
    cartella = args.cartella_misure / f"benchmark_lstm_{args.nome}_{datetime.now():%Y%m%d_%H%M%S}"
    cartella.mkdir(parents=True, exist_ok=True)
    righe = [f"# Benchmark LSTM — {datetime.now():%d/%m/%Y %H:%M} — Python {sys.executable}", "",
             f"{len(finestre)} finestre, {args.ripetizioni} chiamate per motore, ritmo "
             f"{args.ritmo_hz:g} Hz, riscaldamento {args.riscaldamento}.", "",
             "| Motore | Mediana ms | p95 ms | p99 ms | Max ms | CPU media per chiamata ms |",
             "|---|---|---|---|---|---|"]
    for r in risultati:
        t = r["tempo_ms"]
        righe.append(f"| {r['motore']} | {t['mediana']} | {t['p95']} | {t['p99']} | {t['massimo']} | {r['cpu_media_ms']} |")
    testo = "\n".join(righe) + "\n"
    (cartella / "riepilogo.md").write_text(testo, encoding="utf-8")
    (cartella / "riepilogo.json").write_text(json.dumps(
        {"argomenti": {k: str(v) for k, v in vars(args).items()}, "python": sys.executable,
         "sistema": platform.platform(), "risultati": risultati}, indent=2, ensure_ascii=False, default=str),
        encoding="utf-8")
    with open(cartella / "tempi.csv", "w", newline="", encoding="utf-8") as f:
        scrittore = csv.writer(f)
        scrittore.writerow(("motore", "chiamata", "tempo_us"))
        scrittore.writerows(tempi_csv)
    print(testo)
    logger.info("Risultati in %s", cartella)


if __name__ == "__main__":
    main()
