"""
PROVA_OFFLINE_MANO.PY - MediaPipe "immagine" contro "video" sulle stesse immagini, senza rete
=============================================================================================
Legge un video della mano registrato con ..\\PC PAZIENTE\\registra_video_mano.py, ricomprime
ogni immagine in JPEG come fa il PC paziente (qualità 70) e la passa a RilevatoreMano in ogni
modalità richiesta, misurando decodifica e MediaPipe come fa il server. Le modalità lavorano a
blocchi di 150 immagini (5 s) in ordine alternato (A B, B A, ...): così ognuna lavora a lungo
da sola, come nel server, e la deriva del PC si compensa. Con il .json dei tratti conta le
mani trovate per esercizio; poi passa le finestre di 60 immagini alla LSTM per ogni modalità
e confronta i gesti riconosciuti, con la stessa soglia di confidenza del server. Infine stima
t4→t5 e t1→t11 con i pezzi misurati il 23/10 e un'ipotesi per il gateway
(analisi_offline.CostantiCatena).

Uso (dalla cartella SERVER IA, con il Python del progetto):
    ..\\rete6g\\venv\\Scripts\\python.exe prova_offline_mano.py --video "..\\PC PAZIENTE\\video\\<nome>.avi"
Opzioni utili: --etichette <file.json> (predefinito: stesso nome del video), --qualita 70,
--modalita immagine,video, --riscaldamento 30, --passo-lstm 1, --senza-lstm, --soglia-confidenza 0.6,
--nome prova, --rete-ms 1.9 --altro-ms 1.0 --gateway-ms 0.5.
Risultato: misure\\offline_<nome>_<data_ora>\\ con frame_<modalita>.csv, punti_<modalita>.npy,
lstm_<modalita>.csv, riepilogo.md e riepilogo.json. Il riepilogo viene anche stampato.
Codice di uscita: 0 fatto, 1 errore (video, etichette o modelli), 2 parametri sbagliati.
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import math
import sys
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Sequence

import cv2
import numpy as np

from analisi_offline import (
    CostantiCatena, accordo_lstm, confronto_punti, etichette_per_frame, finestre, riepilogo_modalita,
    stima_catena, testo_riepilogo,
)
from config import CARTELLA_BASE, MODALITA_MANO, ConfigServer, nome_valido
from punti_mano import DIM_NORMALIZZATI, RilevatoreMano
from registro_misure import info_ambiente
from valutazione_gesto import GESTI, LUNGHEZZA_FINESTRA, ModelloGesti

logger = logging.getLogger("prova_offline_mano")
_LOG_OGNI = 300
_BLOCCO = 150           # 5 s a 30 fps. Alternare le modalità a ogni immagine costava ~0,6 ms alla modalità
                        # video (cache del processore), misurato il 24/10: a blocchi il tempo è quello del server.
_CHIAVI_TRATTO = ("esercizio", "frame_inizio", "frame_fine")


@dataclass(frozen=True)
class RisultatoModalita:
    """Tutto quello che una modalità produce sulle immagini del video, nell'ordine del video."""

    modalita: str
    decodifica_us: np.ndarray
    mediapipe_us: np.ndarray
    presente: np.ndarray
    normalizzati: np.ndarray        # (immagini, 63)
    lato: tuple[str | None, ...]


@dataclass(frozen=True)
class Dati:
    """Il video pronto per la prova: immagini JPEG, dimensioni, etichette e file delle etichette (o None)."""

    jpeg: tuple[bytes, ...]
    larghezza: int
    altezza: int
    etichette: np.ndarray
    file_etichette: Path | None


def carica_jpeg(video: Path, qualita: int) -> tuple[list[bytes], tuple[int, int]]:
    """Le immagini del video compresse in JPEG come farebbe il PC paziente, e le dimensioni (larghezza, altezza).

    Raises:
        RuntimeError: se il video non si apre o non contiene immagini.
    """
    cattura = cv2.VideoCapture(str(video))
    if not cattura.isOpened():
        raise RuntimeError(f"Impossibile aprire il video {video}")
    parametri = [cv2.IMWRITE_JPEG_QUALITY, qualita]
    immagini: list[bytes] = []
    dimensioni = (0, 0)
    try:
        while True:
            ok, immagine = cattura.read()
            if not ok or immagine is None:
                break
            dimensioni = (immagine.shape[1], immagine.shape[0])
            ok, buffer = cv2.imencode(".jpg", immagine, parametri)
            if not ok:
                raise RuntimeError(f"Compressione JPEG fallita sull'immagine {len(immagini)}")
            immagini.append(buffer.tobytes())
    finally:
        cattura.release()
    if not immagini:
        raise RuntimeError(f"Il video {video} non contiene immagini leggibili")
    return immagini, dimensioni


def carica_tratti(file_etichette: Path) -> tuple[list[dict[str, int]], int | None]:
    """I tratti del .json della registrazione e, se c'è, il numero di immagini che dichiara.

    Raises:
        RuntimeError: se il file non ha la forma attesa.
    """
    try:
        dati = json.loads(file_etichette.read_text(encoding="utf-8"))
        tratti = [{chiave: int(t[chiave]) for chiave in _CHIAVI_TRATTO} for t in dati["tratti"]]
        n_frame = int(dati["n_frame"]) if "n_frame" in dati else None
    except (OSError, ValueError, KeyError, TypeError) as errore:
        raise RuntimeError(f"File delle etichette non valido ({file_etichette}): {errore!r}") from errore
    return tratti, n_frame


def analizza_tutte(jpeg: Sequence[bytes], modello: Path, modalita: Sequence[str]) -> dict[str, RisultatoModalita]:
    """Decodifica e MediaPipe su ogni immagine, a blocchi in ordine alternato, tempi presi come nel server."""
    n = len(jpeg)
    rilevatori = {m: RilevatoreMano(modello, m) for m in modalita}
    decodifica = {m: np.zeros(n) for m in modalita}
    mediapipe = {m: np.zeros(n) for m in modalita}
    presente = {m: np.zeros(n, dtype=bool) for m in modalita}
    normalizzati = {m: np.zeros((n, DIM_NORMALIZZATI), dtype=np.float32) for m in modalita}
    lati: dict[str, dict[int, str | None]] = {m: {} for m in modalita}
    try:
        for blocco, inizio in enumerate(range(0, n, _BLOCCO)):
            fine = min(inizio + _BLOCCO, n)
            ordine = tuple(modalita) if blocco % 2 == 0 else tuple(reversed(modalita))
            for m in ordine:
                rilevatore = rilevatori[m]
                for i in range(inizio, fine):
                    p0 = time.perf_counter_ns()
                    immagine = cv2.imdecode(np.frombuffer(jpeg[i], dtype=np.uint8), cv2.IMREAD_COLOR)
                    p1 = time.perf_counter_ns()
                    if immagine is None:
                        raise RuntimeError(f"Immagine {i} non decodificabile")
                    punti = rilevatore.rileva(immagine)
                    p2 = time.perf_counter_ns()
                    decodifica[m][i], mediapipe[m][i] = (p1 - p0) / 1000, (p2 - p1) / 1000
                    presente[m][i], normalizzati[m][i] = punti.presente, punti.normalizzati
                    lati[m][i] = punti.lato
            if fine % _LOG_OGNI == 0 or fine == n:
                stato = ", ".join(f"{m} {np.median(mediapipe[m][:fine]) / 1000:.1f} ms "
                                  f"(mani {100 * presente[m][:fine].mean():.0f}%)" for m in modalita)
                logger.info("%d/%d immagini; MediaPipe mediana finora: %s", fine, n, stato)
    finally:
        for rilevatore in rilevatori.values():
            rilevatore.chiudi()
    return {m: RisultatoModalita(m, decodifica[m], mediapipe[m], presente[m], normalizzati[m],
                                 tuple(lati[m][i] for i in range(n))) for m in modalita}


def valuta_lstm(modello_lstm: Path, risultati: dict[str, RisultatoModalita],
                fini: np.ndarray) -> dict[str, np.ndarray]:
    """Probabilità dei 7 gesti per ogni finestra, per ogni modalità (stessa LSTM del server)."""
    modello = ModelloGesti(modello_lstm)              # carica tf_keras e il .h5: qualche secondo
    probabilita: dict[str, np.ndarray] = {}
    for modalita, risultato in risultati.items():
        prob = np.zeros((len(fini), len(GESTI)), dtype=np.float32)
        for k, fine in enumerate(fini):
            batch = risultato.normalizzati[fine - LUNGHEZZA_FINESTRA:fine][np.newaxis].astype(np.float32)
            prob[k] = modello.predici(batch)
            if (k + 1) % _LOG_OGNI == 0:
                logger.info("LSTM %s: %d/%d finestre", modalita, k + 1, len(fini))
        probabilita[modalita] = prob
    return probabilita


def _scrivi_frame_csv(percorso: Path, risultato: RisultatoModalita, etichette: np.ndarray) -> None:
    with open(percorso, "w", newline="", encoding="utf-8") as f:
        scrittore = csv.writer(f)
        scrittore.writerow(("frame", "esercizio", "decodifica_us", "mediapipe_us", "mano_presente", "lato"))
        for i in range(len(etichette)):
            scrittore.writerow((i, int(etichette[i]), round(risultato.decodifica_us[i], 1),
                                round(risultato.mediapipe_us[i], 1), int(risultato.presente[i]),
                                risultato.lato[i] or ""))


def _scrivi_lstm_csv(percorso: Path, fini: np.ndarray, etichetta: np.ndarray, pulite: np.ndarray,
                     prob: np.ndarray) -> None:
    """Una riga per finestra; ultimo_frame è l'ultima immagine della finestra, come frame_id in server_giudizi.csv."""
    with open(percorso, "w", newline="", encoding="utf-8") as f:
        scrittore = csv.writer(f)
        scrittore.writerow(("ultimo_frame", "esercizio", "pulita", "gesto", "confidenza",
                            *(f"p{g}" for g in range(prob.shape[1]))))
        for k in range(len(fini)):
            gesto = int(prob[k].argmax())
            scrittore.writerow((int(fini[k]) - 1, int(etichetta[k]), int(pulite[k]), gesto,
                                round(float(prob[k, gesto]), 4), *(round(float(p), 4) for p in prob[k])))


def _nuova_cartella(base: Path, nome: str) -> Path:
    """Crea base/<nome>_<AAAAMMGG_HHMMSS> senza mai sovrascrivere (stesso schema di registro_misure).

    Copia volutamente le poche righe di registro_misure: quel modulo è condiviso con il PC
    paziente, byte per byte, e non si tocca prima delle misure di lunedì.
    """
    stampa = datetime.now().strftime("%Y%m%d_%H%M%S")
    for tentativo in range(100):
        cartella = base / f"{nome}_{stampa}{'' if tentativo == 0 else f'_{tentativo}'}"
        try:
            cartella.mkdir(parents=True, exist_ok=False)
            return cartella
        except FileExistsError:
            continue
    raise RuntimeError(f"Impossibile creare una cartella dei risultati in {base}")


def _lista_modalita(testo: str) -> tuple[str, ...]:
    modalita = tuple(parte.strip() for parte in testo.split(",") if parte.strip())
    if not modalita or len(set(modalita)) != len(modalita) or any(m not in MODALITA_MANO for m in modalita):
        raise argparse.ArgumentTypeError(f"--modalita vuole valori distinti tra {MODALITA_MANO}, es. immagine,video")
    return modalita


def _argomenti(argv: Sequence[str] | None = None) -> argparse.Namespace:
    base = ConfigServer()
    costanti = CostantiCatena()
    parser = argparse.ArgumentParser(description="MediaPipe immagine/video sulle stesse immagini, con tempi e LSTM")
    parser.add_argument("--video", type=Path, required=True, help="video della mano (registra_video_mano.py)")
    parser.add_argument("--etichette", type=Path, default=None,
                        help="il .json dei tratti (default: stesso nome del video)")
    parser.add_argument("--modalita", type=_lista_modalita, default=MODALITA_MANO,
                        help="modalità da provare (default: immagine,video)")
    parser.add_argument("--qualita", type=int, default=70, help="qualità JPEG del PC paziente (default: %(default)s)")
    parser.add_argument("--riscaldamento", type=int, default=30,
                        help="prime immagini escluse dai conti (default: %(default)s)")
    parser.add_argument("--passo-lstm", type=int, default=1, help="una finestra ogni tanto (default: %(default)s)")
    parser.add_argument("--senza-lstm", action="store_true", help="salta la LSTM (solo tempi e punti)")
    parser.add_argument("--modello-mano", type=Path, default=base.modello_mano)
    parser.add_argument("--modello-lstm", type=Path, default=base.modello_lstm)
    parser.add_argument("--soglia-confidenza", type=float, default=base.soglia_confidenza,
                        help="soglia dei giudizi del server (default: %(default)s)")
    parser.add_argument("--rete-ms", type=float, default=costanti.rete_andata_ritorno_ms)
    parser.add_argument("--altro-ms", type=float, default=costanti.altro_server_ms)
    parser.add_argument("--gateway-ms", type=float, default=costanti.gateway_ms)
    parser.add_argument("--nome", default="prova", help="etichetta della cartella dei risultati")
    parser.add_argument("--cartella-misure", type=Path, default=CARTELLA_BASE / "misure")
    args = parser.parse_args(argv)
    for nome, file in (("--video", args.video), ("--etichette", args.etichette), ("--modello-mano", args.modello_mano),
                       ("--modello-lstm", None if args.senza_lstm else args.modello_lstm)):
        if file is not None and not file.is_file():
            parser.error(f"{nome}: file non trovato: {file}")
    if not 1 <= args.qualita <= 100 or args.riscaldamento < 0 or args.passo_lstm < 1 or not nome_valido(args.nome):
        parser.error("valori non validi: --qualita 1-100, --riscaldamento >= 0, --passo-lstm >= 1, "
                     "--nome con lettere, numeri, '_' e '-'")
    ms = (args.rete_ms, args.altro_ms, args.gateway_ms)
    if not all(math.isfinite(v) and v >= 0 for v in ms) or not 0 < args.soglia_confidenza <= 1:
        parser.error("--rete-ms, --altro-ms e --gateway-ms devono essere numeri finiti non negativi; "
                     "--soglia-confidenza in (0, 1]")
    return args


def _carica_dati(args: argparse.Namespace) -> Dati:
    """Immagini JPEG, dimensioni ed etichette del video (controlli sugli ingressi prima di creare cartelle)."""
    jpeg, (larghezza, altezza) = carica_jpeg(args.video, args.qualita)
    if args.riscaldamento >= len(jpeg):
        raise RuntimeError(f"--riscaldamento {args.riscaldamento} ma il video ha solo {len(jpeg)} immagini")
    file_etichette = args.etichette or args.video.with_suffix(".json")
    tratti = None
    if file_etichette.is_file():
        tratti, n_dichiarate = carica_tratti(file_etichette)
        if n_dichiarate is not None and n_dichiarate != len(jpeg):
            logger.warning("Il .json dichiara %d immagini, il video ne ha %d: etichette forse spostate",
                           n_dichiarate, len(jpeg))
    else:
        logger.warning("Nessun file di etichette (%s): niente conti per esercizio", file_etichette)
        file_etichette = None
    logger.info("%d immagini %dx%d da %s (JPEG qualità %d); etichette: %s", len(jpeg), larghezza, altezza,
                args.video.name, args.qualita, file_etichette.name if file_etichette else "nessuna")
    return Dati(tuple(jpeg), larghezza, altezza, etichette_per_frame(tratti, len(jpeg)), file_etichette)


def _parte_lstm(args: argparse.Namespace, risultati: dict[str, RisultatoModalita], etichette: np.ndarray,
                cartella: Path) -> dict[str, object] | None:
    """Finestre, probabilità per modalità (salvate in CSV) e, con due modalità, il confronto dei gesti."""
    if args.senza_lstm:
        logger.info("LSTM saltata (--senza-lstm)")
        return None
    if len(etichette) < LUNGHEZZA_FINESTRA:
        logger.warning("Video troppo corto per la LSTM: servono almeno %d immagini", LUNGHEZZA_FINESTRA)
        return None
    fini, etichetta, pulite = finestre(etichette, passo=args.passo_lstm)
    probabilita = valuta_lstm(args.modello_lstm, risultati, fini)
    for m, prob in probabilita.items():
        _scrivi_lstm_csv(cartella / f"lstm_{m}.csv", fini, etichetta, pulite, prob)
    if len(args.modalita) < 2:
        logger.info("Una sola modalità: nessun confronto dei gesti (probabilità in lstm_%s.csv)", args.modalita[0])
        return None
    return accordo_lstm(probabilita[args.modalita[0]], probabilita[args.modalita[-1]], etichetta, pulite,
                        args.soglia_confidenza)


def esegui(args: argparse.Namespace) -> Path:
    """Tutta la prova; restituisce la cartella dei risultati."""
    dati = _carica_dati(args)                                  # prima i controlli: niente cartelle vuote
    cartella = _nuova_cartella(args.cartella_misure, f"offline_{args.nome}")
    costanti = CostantiCatena(args.rete_ms, args.altro_ms, args.gateway_ms)
    risultati = analizza_tutte(dati.jpeg, args.modello_mano, args.modalita)
    riepiloghi = {m: riepilogo_modalita(r.mediapipe_us, r.decodifica_us, r.presente, dati.etichette,
                                        args.riscaldamento) for m, r in risultati.items()}
    catene = {m: stima_catena(r.mediapipe_us, r.decodifica_us, r.presente, args.riscaldamento, costanti)
              for m, r in risultati.items()}
    prima, ultima = risultati[args.modalita[0]], risultati[args.modalita[-1]]
    confronto = None
    if len(args.modalita) >= 2:
        confronto = confronto_punti(prima.normalizzati, ultima.normalizzati, prima.presente, ultima.presente,
                                    args.riscaldamento, dati.larghezza, dati.altezza)
    for m, r in risultati.items():
        _scrivi_frame_csv(cartella / f"frame_{m}.csv", r, dati.etichette)
        np.save(cartella / f"punti_{m}.npy", r.normalizzati)
    lstm = _parte_lstm(args, risultati, dati.etichette, cartella)

    nome_etichette = dati.file_etichette.name if dati.file_etichette else "nessuna"
    note = [f"video: {args.video.name}, {len(dati.jpeg)} immagini {dati.larghezza}x{dati.altezza}; prime "
            f"{args.riscaldamento} escluse (riscaldamento)",
            f"JPEG qualità {args.qualita} come il PC paziente; etichette: {nome_etichette}",
            f"modalità: {', '.join(args.modalita)}, a blocchi di {_BLOCCO} immagini in ordine alternato, stesso PC"]
    titolo = f"Prova offline MediaPipe — {args.video.name} — {datetime.now():%d/%m/%Y %H:%M}"
    testo = testo_riepilogo(titolo, args.modalita, riepiloghi, catene, confronto, lstm, note)
    (cartella / "riepilogo.md").write_text(testo, encoding="utf-8")
    (cartella / "riepilogo.json").write_text(json.dumps({
        "video": str(args.video), "etichette": str(dati.file_etichette) if dati.file_etichette else None,
        "immagini": len(dati.jpeg), "larghezza": dati.larghezza, "altezza": dati.altezza,
        "qualita_jpeg": args.qualita, "modalita": list(args.modalita), "blocco": _BLOCCO,
        "riscaldamento": args.riscaldamento, "passo_lstm": args.passo_lstm, "soglia_confidenza": args.soglia_confidenza,
        "riepiloghi": riepiloghi, "catene": catene, "confronto_punti": confronto, "lstm": lstm,
        "ambiente": info_ambiente(),
    }, indent=2, ensure_ascii=False, allow_nan=False, default=str), encoding="utf-8")
    print(testo)
    logger.info("Risultati in %s", cartella)
    return cartella


def main() -> None:
    """Punto di ingresso da riga di comando."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    for flusso in (sys.stdout, sys.stderr):      # la console di Windows può non avere "→" o "à": meglio un "?"
        if hasattr(flusso, "reconfigure"):
            flusso.reconfigure(errors="replace")
    try:
        esegui(_argomenti())
    except (RuntimeError, OSError, ValueError) as errore:
        logger.error("%s", errore)
        sys.exit(1)


if __name__ == "__main__":
    main()
