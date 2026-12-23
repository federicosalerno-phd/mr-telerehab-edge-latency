"""
BENCHMARK_SERVER.PY - Le fasi del server con la LSTM su TensorFlow, ONNX CPU o ONNX GPU
======================================================================================
Accende la copia del server (porte di prova 8775/8776, mai 8765/8766) con un motore della LSTM,
le manda per --secondi le immagini di un video con client_prova.py (stesso PC, 30 img/s, JPEG 70),
poi la spegne e passa al motore successivo. I giri sono in ordine A B C, poi C B A, ...: la
deriva del PC (temperatura, altri programmi) pesa allo stesso modo su tutti.

Per ogni motore mette insieme i frame di tutti i giri (saltando i primi --riscaldamento di ogni giro)
e dà mediana e p95 di: attesa in coda, decodifica, MediaPipe, scena, t5−t4 (MANO), LSTM,
t6−t4 (GIUDIZIO) e, dal client, t11−t1 e t12−t1. Così si vede anche quanto la LSTM rallenta
MediaPipe quando lavorano insieme sulla CPU.

Uso (dalla cartella SERVER IA GPU, a server delle misure SPENTO):
    .venv_gpu\\Scripts\\python.exe genera_video_mano.py
    .venv_gpu\\Scripts\\python.exe benchmark_server.py --video video\\mano_disegnata.avi --secondi 30
    .venv_gpu\\Scripts\\python.exe benchmark_server.py --video "<video vero>.avi" --modalita-mano video
Il motore tf gira con il Python di rete6g (--python-tf), gli altri con quello del venv GPU (--python-onnx).
Risultati: misure\\benchmark_server_<nome>_<data_ora>\\ (riepilogo.md/.json e le cartelle di ogni giro).
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import os
import queue
import re
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Sequence

import numpy as np

from config import MODALITA_MANO, MOTORI_LSTM, nome_valido
from sicurezza_misure import PORTE_PROVA, porte_in_ascolto, via_libera

logger = logging.getLogger("benchmark_server")

CARTELLA_BASE = Path(__file__).resolve().parent
PYTHON_TF = CARTELLA_BASE.parent / "rete6g" / "venv" / "Scripts" / "python.exe"
PYTHON_ONNX = CARTELLA_BASE / ".venv_gpu" / "Scripts" / "python.exe"
_PRONTO = "SERVER IA pronto"
FASI_FRAME = ("attesa_us", "decodifica_us", "mediapipe_us", "scena_us", "t5_meno_t4_us")
FASI_GIUDIZIO = ("lstm_us", "t6_meno_t4_us")
FASI_CLIENT = ("t11_meno_t1_us", "t12_meno_t1_us")


@dataclass(frozen=True)
class Giro:
    """Una prova: un motore, un Python, un numero d'ordine."""

    motore: str
    python: Path
    numero: int

    @property
    def nome(self) -> str:
        """Etichetta della cartella delle misure (lettere, numeri, '-' e '_')."""
        return f"bench_{self.motore}_{self.numero}"


def ordine_giri(motori: Sequence[str], giri: int) -> list[tuple[str, int]]:
    """A B C, C B A, A B C, ...: (motore, numero del giro)."""
    ordine: list[tuple[str, int]] = []
    for g in range(giri):
        sequenza = list(motori) if g % 2 == 0 else list(reversed(motori))
        ordine += [(m, g) for m in sequenza]
    return ordine


def leggi_frame(cartella: Path, riscaldamento: int) -> dict[str, list[float]]:
    """Le durate per frame e per giudizio dai CSV del server, senza i primi frame (riscaldamento)."""
    valori: dict[str, list[float]] = {fase: [] for fase in FASI_FRAME + FASI_GIUDIZIO}
    with open(cartella / "server_frame.csv", newline="", encoding="utf-8") as f:
        for riga in csv.DictReader(f):
            if int(riga["frame_id"]) < riscaldamento:
                continue
            for fase in FASI_FRAME[:-1]:
                valori[fase].append(float(riga[fase]))
            valori["t5_meno_t4_us"].append((int(riga["t5_ns"]) - int(riga["t4_ns"])) / 1000)
    with open(cartella / "server_giudizi.csv", newline="", encoding="utf-8") as f:
        for riga in csv.DictReader(f):
            if int(riga["frame_id"]) < riscaldamento:
                continue
            valori["lstm_us"].append(float(riga["lstm_us"]))
            valori["t6_meno_t4_us"].append((int(riga["t6_ns"]) - int(riga["t4_ns"])) / 1000)
    return valori


def leggi_client(cartella: Path, riscaldamento: int) -> dict[str, list[float]]:
    """t11−t1 (MANO) e t12−t1 (GIUDIZIO) visti dal client, senza i primi frame."""
    valori: dict[str, list[float]] = {fase: [] for fase in FASI_CLIENT}
    with open(cartella / "client_messaggi.csv", newline="", encoding="utf-8") as f:
        for riga in csv.DictReader(f):
            if int(riga["frame_id"]) < riscaldamento:
                continue
            chiave = "t11_meno_t1_us" if riga["tipo"] == "mano" else "t12_meno_t1_us"
            valori[chiave].append(float(riga["totale_us"]))
    return valori


def statistiche_ms(valori: Sequence[float]) -> dict[str, float | int | None]:
    """n, mediana e p95 in millisecondi."""
    if not valori:
        return {"n": 0, "mediana": None, "p95": None}
    v = np.asarray(valori, dtype=np.float64) / 1000
    return {"n": int(v.size), "mediana": round(float(np.median(v)), 2), "p95": round(float(np.percentile(v, 95)), 2)}


def _cartella_di(base: Path, prefisso: str) -> Path:
    """La cartella creata da RegistroMisure per questa prova: esattamente prefisso_AAAAMMGG_HHMMSS[_n]."""
    schema = re.compile(rf"{re.escape(prefisso)}_\d{{8}}_\d{{6}}(_\d+)?")
    trovate = sorted(p for p in base.iterdir()
                     if p.is_dir() and schema.fullmatch(p.name) and (p / "run_info.json").is_file())
    if not trovate:
        raise RuntimeError(f"Nessuna cartella di misure {prefisso}_* in {base}")
    return trovate[-1]


def _leggi_uscita(processo: subprocess.Popen[str], file_log: Path, righe: queue.Queue[str]) -> None:
    """Copia l'uscita del server nel suo log e la passa al thread principale (per vedere "pronto")."""
    with open(file_log, "w", encoding="utf-8") as log:
        assert processo.stdout is not None
        for riga in processo.stdout:
            log.write(riga)
            log.flush()
            righe.put(riga)


def _spegni(processo: subprocess.Popen[str]) -> None:
    """Chiude il server di prova se è ancora acceso: prima con garbo, poi d'autorità."""
    if processo.poll() is not None:
        return
    processo.terminate()
    try:
        processo.wait(timeout=30)
    except subprocess.TimeoutExpired:
        processo.kill()
        processo.wait(timeout=30)


def esegui_giro(giro: Giro, args: argparse.Namespace, cartella: Path) -> dict[str, Any]:
    """Accende il server, manda il video con il client, spegne il server; restituisce le cartelle e l'esito."""
    porta, porta_orologio = args.porta, args.porta + 1
    occupate = (porte_in_ascolto() or set()) & {porta, porta_orologio}
    if occupate:
        raise RuntimeError(f"Porte di prova già occupate: {sorted(occupate)} (un server di prova rimasto acceso?)")
    comando = [str(giro.python), "-B", str(CARTELLA_BASE / "server_ia.py"), "--host", "127.0.0.1",
               "--porta", str(porta), "--porta-orologio", str(porta_orologio), "--una-sessione", "--nome-prova", giro.nome,
               "--motore-lstm", giro.motore, "--modalita-mano", args.modalita_mano,
               "--passo-lstm", str(args.passo_lstm), "--thread-lstm", str(args.thread_lstm),
               "--cartella-misure", str(cartella)]
    logger.info("Giro %s: avvio del server (%s)", giro.nome, giro.python)
    righe: queue.Queue[str] = queue.Queue()
    ambiente = {**os.environ, "PYTHONIOENCODING": "utf-8"}     # il log del server ha "→" e lettere accentate
    server = subprocess.Popen(comando, cwd=CARTELLA_BASE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              text=True, encoding="utf-8", errors="replace", env=ambiente)
    lettore = threading.Thread(target=_leggi_uscita, args=(server, cartella / f"{giro.nome}_server.log", righe),
                               daemon=True)
    lettore.start()
    try:
        limite = time.monotonic() + args.attesa_avvio
        while True:
            if server.poll() is not None:
                raise RuntimeError(f"Il server {giro.nome} si è chiuso durante l'avvio (vedi il suo log)")
            try:
                if _PRONTO in righe.get(timeout=1.0):
                    break
            except queue.Empty:
                pass
            if time.monotonic() > limite:
                raise RuntimeError(f"Il server {giro.nome} non è pronto dopo {args.attesa_avvio} s")
        cliente = [str(args.python_client), "-B", str(CARTELLA_BASE / "client_prova.py"),
                   "--server", f"ws://127.0.0.1:{porta}/paziente", "--sorgente", str(args.video),
                   "--secondi", str(args.secondi), "--nome-prova", giro.nome,   # il client aggiunge "_client"
                   "--cartella-misure", str(cartella)]
        with open(cartella / f"{giro.nome}_client.log", "w", encoding="utf-8") as log:
            subprocess.run(cliente, cwd=CARTELLA_BASE, stdout=log, stderr=subprocess.STDOUT, check=True,
                           timeout=args.secondi + 120, env=ambiente)
        server.wait(timeout=60)                   # --una-sessione: si chiude da solo
    finally:
        _spegni(server)
        lettore.join(timeout=10)
    return {"giro": giro.nome, "motore": giro.motore,
            "server": str(_cartella_di(cartella, giro.nome)),
            "client": str(_cartella_di(cartella, f"{giro.nome}_client"))}


def descrivi_motore(info: dict[str, Any] | None) -> str:
    """Il motore che ha girato davvero, da run_info.json: es. "onnx-cpu, CPUExecutionProvider, LSTM su CPU"."""
    if not info:
        return "sconosciuto"
    provider = (info.get("provider") or ["TensorFlow"])[0]
    testo = f"{info.get('motore_effettivo', '?')}, {provider}, LSTM su {str(info.get('dispositivo_lstm', '?')).upper()}"
    return testo + (f" (RICADUTA: {info['ricaduta']})" if info.get("ricaduta") else "")


def riassumi(esiti: Sequence[dict[str, Any]], riscaldamento: int) -> dict[str, dict[str, Any]]:
    """Per motore: statistiche di tutte le fasi, mettendo insieme i giri riusciti, e il motore effettivo di ogni giro."""
    per_motore: dict[str, dict[str, Any]] = {}
    for esito in esiti:
        voce = per_motore.setdefault(esito["motore"], {"valori": {f: [] for f in FASI_FRAME + FASI_GIUDIZIO + FASI_CLIENT},
                                                       "saltate": [], "mani": [], "effettivi": [], "errori": []})
        if "errore" in esito:
            voce["errori"].append(f"{esito['giro']}: {esito['errore']}")
            continue
        for fase, dati in {**leggi_frame(Path(esito["server"]), riscaldamento),
                           **leggi_client(Path(esito["client"]), riscaldamento)}.items():
            voce["valori"][fase] += dati
        info = json.loads((Path(esito["server"]) / "run_info.json").read_text(encoding="utf-8"))
        voce["effettivi"].append(descrivi_motore(info.get("motore_lstm")))
        riepilogo = info.get("riepilogo", {})
        voce["saltate"].append(riepilogo.get("lstm_saltate", 0))
        voce["mani"].append(riepilogo.get("mani_trovate_percento", 0))
    return {m: {"fasi": {f: statistiche_ms(v) for f, v in voce["valori"].items()},
                "lstm_saltate": int(sum(voce["saltate"])),
                "mani_trovate_percento": round(float(np.mean(voce["mani"])), 1) if voce["mani"] else None,
                "motore_effettivo": sorted(set(voce["effettivi"])), "errori": voce["errori"]}
            for m, voce in per_motore.items()}


def testo_riepilogo(sintesi: dict[str, dict[str, Any]], args: argparse.Namespace) -> str:
    """Tabella in markdown: una riga per fase, una colonna per motore (mediana / p95 in ms)."""
    motori = list(sintesi)
    etichette = {"attesa_us": "attesa in coda", "decodifica_us": "decodifica JPEG", "mediapipe_us": "MediaPipe",
                 "scena_us": "scena", "t5_meno_t4_us": "**t5−t4 (MANO)**", "lstm_us": "LSTM",
                 "t6_meno_t4_us": "**t6−t4 (GIUDIZIO)**", "t11_meno_t1_us": "t11−t1 client (MANO)",
                 "t12_meno_t1_us": "t12−t1 client (GIUDIZIO)"}
    righe = [f"# Benchmark del server per motore LSTM — {datetime.now():%d/%m/%Y %H:%M}", "",
             f"Video `{Path(args.video).name}`, {args.secondi:g} s per giro, {args.giri} giri per motore "
             f"(ordine alternato), MediaPipe `{args.modalita_mano}`, --passo-lstm {args.passo_lstm}, "
             f"--thread-lstm {args.thread_lstm}; primi {args.riscaldamento} frame di ogni giro esclusi. "
             "Client e server sullo stesso PC (porte 8775/8776).", "",
             "Mediana / p95 in ms.", "",
             "| Fase | " + " | ".join(motori) + " |", "|---|" + "---|" * len(motori)]
    for fase, etichetta in etichette.items():
        celle = []
        for m in motori:
            s = sintesi[m]["fasi"][fase]
            celle.append("n/d" if s["mediana"] is None else f"{s['mediana']} / {s['p95']}")
        righe.append(f"| {etichetta} | " + " | ".join(celle) + " |")
    righe.append("| giudizi (n) | " + " | ".join(str(sintesi[m]["fasi"]["lstm_us"]["n"]) for m in motori) + " |")
    righe.append("| LSTM saltate | " + " | ".join(str(sintesi[m]["lstm_saltate"]) for m in motori) + " |")
    righe.append("| mano trovata % | " + " | ".join(str(sintesi[m]["mani_trovate_percento"]) for m in motori) + " |")
    righe.append("| motore effettivo | " + " | ".join("; ".join(sintesi[m]["motore_effettivo"]) or "n/d"
                                                       for m in motori) + " |")
    errori = [e for m in motori for e in sintesi[m]["errori"]]
    if errori:
        righe += ["", "**Giri non riusciti** (esclusi dalla tabella):", *[f"- {e}" for e in errori]]
    return "\n".join(righe) + "\n"


def _argomenti(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fasi del server con i diversi motori della LSTM")
    parser.add_argument("--video", type=Path, default=CARTELLA_BASE / "video" / "mano_disegnata.avi")
    parser.add_argument("--motori", default="tf,onnx-cpu,onnx-gpu")
    parser.add_argument("--secondi", type=float, default=30.0)
    parser.add_argument("--giri", type=int, default=2)
    parser.add_argument("--riscaldamento", type=int, default=60, help="frame iniziali esclusi da ogni giro")
    parser.add_argument("--modalita-mano", choices=MODALITA_MANO, default="immagine")
    parser.add_argument("--passo-lstm", type=int, default=1)
    parser.add_argument("--thread-lstm", type=int, default=1)
    parser.add_argument("--porta", type=int, default=PORTE_PROVA[0], help="porta del server di prova (+1 orologio)")
    parser.add_argument("--python-tf", type=Path, default=PYTHON_TF)
    parser.add_argument("--python-onnx", type=Path, default=PYTHON_ONNX)
    parser.add_argument("--python-client", type=Path, default=Path(sys.executable))
    parser.add_argument("--attesa-avvio", type=float, default=120.0)
    parser.add_argument("--nome", default="prova")
    parser.add_argument("--cartella-misure", type=Path, default=CARTELLA_BASE / "misure")
    parser.add_argument("--forza", action="store_true")
    args = parser.parse_args(argv)
    args.motori = [m.strip() for m in args.motori.split(",") if m.strip()]
    if not args.motori or any(m not in MOTORI_LSTM for m in args.motori):
        parser.error(f"--motori: valori tra {MOTORI_LSTM}")
    if args.porta in (8765, 8766) or args.porta + 1 in (8765, 8766):
        parser.error("le porte 8765 e 8766 sono del server delle misure: usare --porta 8775")
    if not args.video.is_file():
        parser.error(f"--video: file non trovato: {args.video} (crearlo con genera_video_mano.py)")
    if args.secondi < 5 or args.giri < 1 or args.riscaldamento < 0 or not nome_valido(args.nome):
        parser.error("--secondi >= 5, --giri >= 1, --riscaldamento >= 0, --nome semplice")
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
    cartella = args.cartella_misure / f"benchmark_server_{args.nome}_{datetime.now():%Y%m%d_%H%M%S}"
    cartella.mkdir(parents=True)
    esiti: list[dict[str, Any]] = []
    for motore, numero in ordine_giri(args.motori, args.giri):
        if not via_libera(args.forza):            # il server delle misure può essere stato acceso nel frattempo
            logger.error("Benchmark interrotto: riepilogo parziale dei giri già fatti")
            break
        giro = Giro(motore, args.python_tf if motore == "tf" else args.python_onnx, numero)
        try:
            esiti.append(esegui_giro(giro, args, cartella))
        except (RuntimeError, OSError, subprocess.SubprocessError) as errore:
            logger.error("Giro %s non riuscito: %s", giro.nome, errore)
            esiti.append({"giro": giro.nome, "motore": motore, "errore": str(errore)})
    if not esiti:
        sys.exit(3)
    sintesi = riassumi(esiti, args.riscaldamento)
    testo = testo_riepilogo(sintesi, args)
    (cartella / "riepilogo.md").write_text(testo, encoding="utf-8")
    (cartella / "riepilogo.json").write_text(json.dumps(
        {"argomenti": {k: str(v) for k, v in vars(args).items()}, "giri": esiti, "sintesi": sintesi},
        indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    print(testo)
    logger.info("Risultati in %s", cartella)


if __name__ == "__main__":
    main()
