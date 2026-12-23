"""
CONTROLLO_LSTM.PY - La LSTM in ONNX dà gli stessi numeri di Keras?
==================================================================
Due passi, in due Python diversi (il venv GPU non ha TensorFlow):

1. riferimento  (con il Python di rete6g, che ha TensorFlow e MediaPipe; si usa solo in lettura):
   prepara finestre di prova e salva le probabilità calcolate da Keras, con la stessa chiamata
   del server (valutazione_gesto.ModelloGesti), in modelli\\riferimento_keras.npz.
       ..\\rete6g\\venv\\Scripts\\python.exe -B controllo_lstm.py riferimento
       ..\\rete6g\\venv\\Scripts\\python.exe -B controllo_lstm.py riferimento --punti misure\\offline_...\\punti_video.npy

2. confronta  (con il Python del venv GPU o DirectML): passa le stesse finestre a ONNX Runtime
   (CPU e GPU) e al calcolo in numpy, e confronta con Keras.
       .venv_gpu\\Scripts\\python.exe controllo_lstm.py confronta

Finestre di prova (gruppi):
- casuali: 64 finestre di numeri a caso tra 0 e 1 (prova dura, fuori dall'addestramento);
- zeri: finestre senza mano (63 zeri per frame), come all'inizio di ogni sessione;
- mano_disegnata: la mano finta dei test (tests/mano_disegnata.py) che ruota e si sposta,
  passata a MediaPipe: punti veri di MediaPipe con un movimento lento; anche con un po' di rumore
  e con la mano che compare a metà finestra;
- reali (se si passa --punti): i punti salvati da prova_offline_mano.py su un video vero.
Per ogni gruppo: differenza massima delle probabilità, gesto uguale (argmax) e "decisione" uguale
(stesso gesto e stessa risposta alla soglia di confidenza 0,6 del server).
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Sequence

import numpy as np

from converti_lstm_onnx import H5_PREDEFINITO, ONNX_PREDEFINITO, impronta_file, leggi_modello_h5, predici_numpy
from sicurezza_misure import via_libera
from valutazione_gesto import DIM_PUNTI as DIM
from valutazione_gesto import LUNGHEZZA_FINESTRA as LUNGHEZZA

logger = logging.getLogger("controllo_lstm")

CARTELLA_BASE = Path(__file__).resolve().parent
RIFERIMENTO_PREDEFINITO = CARTELLA_BASE / "modelli" / "riferimento_keras.npz"
SOGLIA_SERVER = 0.6
TOLLERANZA = 1e-4


def finestre_casuali(seme: int, quante: int = 64) -> np.ndarray:
    """Finestre di numeri a caso tra 0 e 1, forma (quante, 60, 63)."""
    return np.random.default_rng(seme).uniform(0, 1, (quante, LUNGHEZZA, DIM)).astype(np.float32)


def finestre_scorrevoli(punti: np.ndarray, passo: int, massimo: int | None = None) -> np.ndarray:
    """Finestre di 60 frame consecutivi da una sequenza di punti (frame, 63), una ogni `passo` frame."""
    if punti.ndim != 2 or punti.shape[1] != DIM:
        raise ValueError(f"Attesi punti di forma (frame, {DIM}), ricevuto {punti.shape}")
    inizi = list(range(0, len(punti) - LUNGHEZZA + 1, passo))[:massimo]
    if not inizi:
        return np.zeros((0, LUNGHEZZA, DIM), dtype=np.float32)
    return np.stack([punti[i:i + LUNGHEZZA] for i in inizi]).astype(np.float32)


def sequenza_mano_disegnata(rileva: Callable[[np.ndarray], np.ndarray], frame: int = 120) -> np.ndarray:
    """I punti (frame, 63) della mano disegnata che ruota, si rimpicciolisce e si sposta piano.

    Args:
        rileva: dall'immagine BGR ai 63 numeri normalizzati (MediaPipe, oppure un finto nei test).
    """
    sys.path.insert(0, str(CARTELLA_BASE / "tests"))
    from mano_disegnata import disegna_mano

    punti = []
    for k in range(frame):
        frazione = k / max(frame - 1, 1)
        immagine = disegna_mano(cx=int(290 + 60 * frazione), cy=280, scala=1.0 - 0.15 * frazione,
                                angolo=-0.25 + 0.5 * frazione, seme=k)
        punti.append(rileva(immagine))
    return np.asarray(punti, dtype=np.float32)


def gruppi_mano_disegnata(sequenza: np.ndarray, seme: int) -> dict[str, np.ndarray]:
    """Dalla sequenza della mano disegnata: finestre così come sono, con rumore, con la mano che compare."""
    rng = np.random.default_rng(seme)
    base = finestre_scorrevoli(sequenza, passo=8)
    rumore = (base + rng.normal(0, 0.003, base.shape) * (base != 0)).astype(np.float32)
    compare = base[: min(4, len(base))].copy()
    compare[:, :20] = 0.0                       # i primi 20 frame senza mano
    return {"mano_disegnata": base, "mano_disegnata_rumore": rumore, "mano_compare": compare}


def confronta_probabilita(prob: np.ndarray, riferimento: np.ndarray, soglia: float = SOGLIA_SERVER) -> dict[str, Any]:
    """Quanto due serie di probabilità (finestre, 7) sono uguali."""
    differenza = np.abs(prob.astype(np.float64) - riferimento.astype(np.float64))
    gesto, gesto_rif = prob.argmax(axis=1), riferimento.argmax(axis=1)
    sopra, sopra_rif = prob.max(axis=1) >= soglia, riferimento.max(axis=1) >= soglia
    return {
        "finestre": int(len(prob)),
        "diff_max": float(differenza.max()) if differenza.size else 0.0,
        "diff_media": float(differenza.mean()) if differenza.size else 0.0,
        "gesto_uguale_percento": round(100 * float(np.mean(gesto == gesto_rif)), 2) if len(prob) else 100.0,
        "decisione_uguale_percento": round(100 * float(np.mean((gesto == gesto_rif) & (sopra == sopra_rif))), 2)
        if len(prob) else 100.0,
    }


# ------------------------------------------------------------------ passo 1: riferimento Keras

def crea_riferimento(args: argparse.Namespace) -> Path:
    """Finestre di prova + probabilità di Keras (stessa chiamata del server) in un file .npz."""
    import tensorflow as tf
    from valutazione_gesto import ModelloGesti
    from punti_mano import RilevatoreMano

    gruppi: dict[str, np.ndarray] = {"casuali": finestre_casuali(args.seme),
                                     "zeri": np.zeros((2, LUNGHEZZA, DIM), dtype=np.float32)}
    rilevatore = RilevatoreMano(args.modello_mano, "immagine")
    try:
        sequenza = sequenza_mano_disegnata(lambda img: rilevatore.rileva(img).normalizzati)
    finally:
        rilevatore.chiudi()
    trovati = int((np.abs(sequenza).sum(axis=1) > 0).sum())
    logger.info("Mano disegnata: MediaPipe l'ha trovata in %d frame su %d", trovati, len(sequenza))
    gruppi.update(gruppi_mano_disegnata(sequenza, args.seme))
    for file in args.punti or []:
        gruppi[f"reali_{file.stem}"] = finestre_scorrevoli(np.load(file).astype(np.float32), passo=15, massimo=200)

    modello = ModelloGesti(args.h5)
    nomi, finestre = [], []
    for nome, blocco in gruppi.items():
        nomi += [nome] * len(blocco)
        finestre.append(blocco)
    tutte = np.concatenate(finestre)
    prob = np.stack([modello.predici(tutte[i:i + 1]) for i in range(len(tutte))]).astype(np.float32)
    args.uscita.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(args.uscita, finestre=tutte, gruppi=np.array(nomi), probabilita_keras=prob,
                        info=json.dumps({"tensorflow": tf.__version__, "creato": datetime.now().isoformat(timespec="seconds"),
                                         "h5": str(args.h5), "sha256_h5": impronta_file(args.h5), "seme": args.seme}))
    logger.info("Riferimento Keras: %d finestre in %d gruppi → %s", len(tutte), len(gruppi), args.uscita)
    return args.uscita


# ------------------------------------------------------------------ passo 2: confronto

def _motori_onnx(percorso_h5: Path, percorso_onnx: Path, solo_cpu: bool) -> dict[str, Any]:
    """I motori ONNX da provare in questo Python: CPU sempre, GPU se c'è (stesso caricamento del server)."""
    from motore_lstm import ErroreMotoreLstm, crea_modello_gesti

    modello, _ = crea_modello_gesti("onnx-cpu", percorso_h5, percorso_onnx, consenti_ricadute=False)
    motori: dict[str, Any] = {"onnx-cpu": modello}
    if not solo_cpu:
        try:
            modello, info = crea_modello_gesti("onnx-gpu", percorso_h5, percorso_onnx, consenti_ricadute=False)
            motori[f"onnx-gpu ({info['provider'][0]}, LSTM su {info['dispositivo_lstm'].upper()})"] = modello
        except ErroreMotoreLstm as errore:
            logger.info("Nessuna GPU per ONNX Runtime in questo Python (%s): solo CPU", errore)
    return motori


def esegui_confronto(args: argparse.Namespace) -> dict[str, Any]:
    """Confronta numpy (float64) e i motori ONNX con le probabilità di Keras salvate.

    Raises:
        RuntimeError: se il riferimento è stato fatto con un altro .h5.
    """
    dati = np.load(args.riferimento)
    impronta = json.loads(str(dati["info"])).get("sha256_h5")
    if impronta is not None and impronta != impronta_file(args.h5):
        raise RuntimeError(f"{args.riferimento.name} è stato fatto con un altro .h5: rifare il passo 'riferimento'")
    finestre, gruppi, keras = dati["finestre"], dati["gruppi"], dati["probabilita_keras"]
    risultati: dict[str, dict[str, Any]] = {}
    calcoli: dict[str, np.ndarray] = {"numpy float64": predici_numpy(leggi_modello_h5(args.h5), finestre)}
    for nome, modello in _motori_onnx(args.h5, args.onnx, args.solo_cpu).items():
        calcoli[nome] = np.stack([modello.predici(finestre[i:i + 1]) for i in range(len(finestre))])
    for nome, prob in calcoli.items():
        risultati[nome] = {g: confronta_probabilita(prob[gruppi == g], keras[gruppi == g])
                           for g in dict.fromkeys(gruppi.tolist())}
        risultati[nome]["tutte"] = confronta_probabilita(prob, keras)
    return {"riferimento": str(args.riferimento), "info_riferimento": json.loads(str(dati["info"])),
            "tolleranza": args.tolleranza, "risultati": risultati}


def testo_confronto(esito: dict[str, Any]) -> str:
    """Tabella in markdown: una riga per motore e gruppo."""
    righe = [f"# Controllo LSTM ONNX contro Keras — {datetime.now():%d/%m/%Y %H:%M}", "",
             f"Riferimento: `{Path(esito['riferimento']).name}` (TensorFlow "
             f"{esito['info_riferimento'].get('tensorflow')}). Tolleranza: {esito['tolleranza']:.0e}.", "",
             "| Calcolo | Gruppo | Finestre | Diff. max | Diff. media | Gesto uguale | Decisione uguale |",
             "|---|---|---|---|---|---|---|"]
    for nome, gruppi in esito["risultati"].items():
        for gruppo, r in gruppi.items():
            righe.append(f"| {nome} | {gruppo} | {r['finestre']} | {r['diff_max']:.2e} | {r['diff_media']:.2e} | "
                         f"{r['gesto_uguale_percento']}% | {r['decisione_uguale_percento']}% |")
    return "\n".join(righe) + "\n"


def superato(esito: dict[str, Any]) -> bool:
    """Vero se ogni calcolo resta entro la tolleranza su tutte le finestre."""
    return all(r["tutte"]["diff_max"] <= esito["tolleranza"] for r in esito["risultati"].values())


def _argomenti(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="La LSTM in ONNX dà gli stessi numeri di Keras?")
    parser.add_argument("--forza", action="store_true", help="anche se il server delle misure è acceso")
    sotto = parser.add_subparsers(dest="comando", required=True)
    rif = sotto.add_parser("riferimento", help="finestre + probabilità di Keras (Python con TensorFlow)")
    rif.add_argument("--h5", type=Path, default=H5_PREDEFINITO)
    rif.add_argument("--modello-mano", type=Path, default=CARTELLA_BASE / "modelli" / "hand_landmarker.task")
    rif.add_argument("--punti", type=Path, nargs="*", help="punti_*.npy di prova_offline_mano.py (video veri)")
    rif.add_argument("--seme", type=int, default=0)
    rif.add_argument("--uscita", type=Path, default=RIFERIMENTO_PREDEFINITO)
    con = sotto.add_parser("confronta", help="ONNX Runtime e numpy contro Keras (Python con onnxruntime)")
    con.add_argument("--riferimento", type=Path, default=RIFERIMENTO_PREDEFINITO)
    con.add_argument("--h5", type=Path, default=H5_PREDEFINITO)
    con.add_argument("--onnx", type=Path, default=ONNX_PREDEFINITO)
    con.add_argument("--tolleranza", type=float, default=TOLLERANZA)
    con.add_argument("--solo-cpu", action="store_true")
    con.add_argument("--cartella-misure", type=Path, default=CARTELLA_BASE / "misure")
    return parser.parse_args(argv)


def main() -> None:
    """Punto di ingresso da riga di comando."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    for flusso in (sys.stdout, sys.stderr):
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(errors="replace")
    args = _argomenti()
    if not via_libera(args.forza):             # TensorFlow, MediaPipe e la LSTM: qualche secondo di CPU piena
        sys.exit(3)
    if args.comando == "riferimento":
        crea_riferimento(args)
        return
    try:
        esito = esegui_confronto(args)
    except RuntimeError as errore:
        logger.error("%s", errore)
        sys.exit(1)
    testo = testo_confronto(esito)
    cartella = args.cartella_misure / f"controllo_lstm_{datetime.now():%Y%m%d_%H%M%S}"
    cartella.mkdir(parents=True, exist_ok=True)
    (cartella / "riepilogo.md").write_text(testo, encoding="utf-8")
    (cartella / "riepilogo.json").write_text(json.dumps(esito, indent=2, ensure_ascii=False), encoding="utf-8")
    print(testo)
    logger.info("Risultati in %s", cartella)
    if not superato(esito):
        logger.error("Differenze oltre la tolleranza %.0e", args.tolleranza)
        sys.exit(1)


if __name__ == "__main__":
    main()
