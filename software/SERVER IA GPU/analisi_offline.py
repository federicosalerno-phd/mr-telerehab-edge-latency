"""
ANALISI_OFFLINE.PY - I conti di prova_offline_mano.py (funzioni pure, senza modelli)
====================================================================================
Date le durate di MediaPipe, i 63 numeri per immagine e le etichette degli
esercizi, calcola: tempi (mediana, p95), mani trovate, differenze tra due
modalità, finestre per la LSTM e accordo dei gesti, stima della catena t1→t11.
Niente MediaPipe né TensorFlow qui dentro: tutto si prova con numeri finti.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Sequence

import numpy as np

from valutazione_gesto import DIM_PUNTI, LUNGHEZZA_FINESTRA, NESSUN_GESTO

NUM_PUNTI_MANO = DIM_PUNTI // 3   # 21 punti, 3 coordinate l'uno
SENZA_MANO = -1          # etichetta dei tratti senza mano (come registra_video_mano.py)
SCONOSCIUTO = -2         # immagini senza etichetta (fuori dai tratti, o nessun .json)
OBIETTIVO_MS = 15.0      # t1→t11 da stare sotto, gateway compreso


@dataclass(frozen=True)
class CostantiCatena:
    """Pezzi della catena che la prova offline non misura, in ms.

    Attributes:
        rete_andata_ritorno_ms: t1→t4 più t5→t11, mediane del 23/10 (0,95 + 0,95).
        altro_server_ms: attesa in coda 0,07 + scena 0,58 + resto del server ~0,35 (23/10).
        gateway_ms: [ipotesi] un PC Linux che instrada, andata e ritorno, senza ritardi aggiunti.
    """

    rete_andata_ritorno_ms: float = 1.9
    altro_server_ms: float = 1.0
    gateway_ms: float = 0.5


def etichette_per_frame(tratti: Sequence[dict[str, Any]] | None, n_frame: int) -> np.ndarray:
    """Un'etichetta per immagine: esercizio 0-5, SENZA_MANO, oppure SCONOSCIUTO."""
    etichette = np.full(n_frame, SCONOSCIUTO, dtype=np.int64)
    for tratto in tratti or ():
        inizio = max(int(tratto["frame_inizio"]), 0)
        fine = min(int(tratto["frame_fine"]), n_frame)
        etichette[inizio:fine] = int(tratto["esercizio"])
    return etichette


def statistiche_ms(valori_us: np.ndarray) -> dict[str, float | int | None]:
    """n, mediana, p95, media e massimo in ms di durate in µs (serie vuota → None, come registro_misure)."""
    valori = np.asarray(valori_us, dtype=np.float64) / 1000
    if valori.size == 0:
        return {"n": 0, "mediana_ms": None, "p95_ms": None, "media_ms": None, "max_ms": None}
    return {"n": int(valori.size), "mediana_ms": float(np.median(valori)),
            "p95_ms": float(np.percentile(valori, 95)), "media_ms": float(valori.mean()),
            "max_ms": float(valori.max())}


def _percento(maschera: np.ndarray) -> float | None:
    return float(100 * maschera.mean()) if maschera.size else None


def riepilogo_modalita(mediapipe_us: np.ndarray, decodifica_us: np.ndarray, presente: np.ndarray,
                       etichette: np.ndarray, riscaldamento: int) -> dict[str, Any]:
    """Tempi e mani trovate di una modalità, escluse le prime 'riscaldamento' immagini."""
    valide = np.arange(len(presente)) >= riscaldamento
    con_esercizio = valide & (etichette >= 0)
    vuoti = valide & (etichette == SENZA_MANO)
    esercizi = sorted(set(etichette[con_esercizio].tolist()))
    return {
        "immagini": int(valide.sum()),
        "mediapipe": statistiche_ms(mediapipe_us[valide]),
        "mediapipe_mano": statistiche_ms(mediapipe_us[valide & presente]),
        "mediapipe_senza_mano": statistiche_ms(mediapipe_us[valide & ~presente]),
        "decodifica": statistiche_ms(decodifica_us[valide]),
        "mani_trovate_percento": _percento(presente[con_esercizio]),
        "mani_trovate_percento_tutte": _percento(presente[valide]),
        "false_mani_percento": _percento(presente[vuoti]),
        "mani_trovate_per_esercizio": {int(e): _percento(presente[valide & (etichette == e)]) for e in esercizi},
    }


def confronto_punti(prima: np.ndarray, seconda: np.ndarray, presente_prima: np.ndarray,
                    presente_seconda: np.ndarray, riscaldamento: int,
                    larghezza: int = 640, altezza: int = 480) -> dict[str, Any]:
    """Differenze tra i 63 numeri delle due modalità, sulle immagini in cui entrambe trovano la mano."""
    valide = np.arange(len(presente_prima)) >= riscaldamento
    entrambe = valide & presente_prima & presente_seconda
    esito: dict[str, Any] = {
        "immagini_con_mano_in_entrambe": int(entrambe.sum()),
        "solo_prima": int((valide & presente_prima & ~presente_seconda).sum()),
        "solo_seconda": int((valide & presente_seconda & ~presente_prima).sum()),
    }
    if not entrambe.any():
        return esito
    differenza = np.abs(prima[entrambe] - seconda[entrambe])
    xy_prima = prima[entrambe].reshape(-1, NUM_PUNTI_MANO, 3)[:, :, :2]
    xy_seconda = seconda[entrambe].reshape(-1, NUM_PUNTI_MANO, 3)[:, :, :2]
    pixel = (xy_prima - xy_seconda) * np.array([larghezza, altezza], dtype=np.float64)
    distanza_px = np.linalg.norm(pixel, axis=2)                   # (immagini, 21)
    esito.update({
        "differenza_mediana": float(np.median(differenza)),
        "differenza_p95": float(np.percentile(differenza, 95)),
        "differenza_max": float(differenza.max()),
        "distanza_media_px": float(distanza_px.mean()),
        "distanza_p95_px": float(np.percentile(distanza_px, 95)),
        "distanza_max_px": float(distanza_px.max()),
    })
    return esito


def finestre(etichette: np.ndarray, lunghezza: int = LUNGHEZZA_FINESTRA,
             passo: int = 1) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Le finestre scorrevoli per la LSTM.

    Returns:
        (indici di fine esclusa, etichetta dell'ultima immagine, "pulita" = tutta nello stesso tratto).
    """
    fini = np.arange(lunghezza, len(etichette) + 1, passo)
    etichetta = etichette[fini - 1] if fini.size else np.array([], dtype=np.int64)
    pulite = np.array([bool(np.all(etichette[f - lunghezza:f] == etichette[f - 1])) for f in fini], dtype=bool)
    return fini, etichetta, pulite


def accordo_lstm(prob_prima: np.ndarray, prob_seconda: np.ndarray, etichetta: np.ndarray,
                 pulite: np.ndarray, soglia: float) -> dict[str, Any]:
    """Accordo tra i gesti delle due modalità e giudizi come li darebbe il server (soglia di confidenza).

    Le finestre "pulite" stanno tutte dentro un solo tratto. Quelle con esercizio (0-5)
    contano per accordo e accuratezza; quelle senza mano servono a contare i falsi
    giudizi, cioè un gesto diverso da "Nessun Gesto" dato con confidenza sopra la soglia.
    """
    if len(etichetta) == 0:
        return {"finestre": 0}
    gesto_prima, gesto_seconda = prob_prima.argmax(axis=1), prob_seconda.argmax(axis=1)
    sicura_prima, sicura_seconda = prob_prima.max(axis=1) >= soglia, prob_seconda.max(axis=1) >= soglia
    accordo = gesto_prima == gesto_seconda
    con_esercizio = pulite & (etichetta >= 0)
    vuote = pulite & (etichetta == SENZA_MANO)
    giusto_prima, giusto_seconda = gesto_prima == etichetta, gesto_seconda == etichetta
    per_esercizio = {}
    for esercizio in sorted(set(etichetta[con_esercizio].tolist())):
        m = con_esercizio & (etichetta == esercizio)
        per_esercizio[int(esercizio)] = {
            "finestre": int(m.sum()),
            "prima": _percento(giusto_prima[m]), "seconda": _percento(giusto_seconda[m]),
            "prima_con_soglia": _percento((giusto_prima & sicura_prima)[m]),
            "seconda_con_soglia": _percento((giusto_seconda & sicura_seconda)[m]),
        }
    return {
        "finestre": int(len(etichetta)),
        "soglia": soglia,
        "accordo_percento": _percento(accordo),
        "accordo_percento_esercizi": _percento(accordo[con_esercizio]),
        "differenza_probabilita_media": float(np.abs(prob_prima - prob_seconda).mean()),
        "differenza_probabilita_max": float(np.abs(prob_prima - prob_seconda).max()),
        "finestre_pulite_con_esercizio": int(con_esercizio.sum()),
        "accuratezza_prima_percento": _percento(giusto_prima[con_esercizio]),
        "accuratezza_seconda_percento": _percento(giusto_seconda[con_esercizio]),
        "giudizio_giusto_prima_percento": _percento((giusto_prima & sicura_prima)[con_esercizio]),
        "giudizio_giusto_seconda_percento": _percento((giusto_seconda & sicura_seconda)[con_esercizio]),
        "finestre_pulite_senza_mano": int(vuote.sum()),
        "falsi_giudizi_senza_mano_prima_percento": _percento((sicura_prima & (gesto_prima != NESSUN_GESTO))[vuote]),
        "falsi_giudizi_senza_mano_seconda_percento":
            _percento((sicura_seconda & (gesto_seconda != NESSUN_GESTO))[vuote]),
        "accuratezza_per_esercizio": per_esercizio,
    }


def stima_catena(mediapipe_us: np.ndarray, decodifica_us: np.ndarray, presente: np.ndarray,
                 riscaldamento: int, costanti: CostantiCatena) -> dict[str, Any]:
    """t4→t5 e t1→t11 stimati, in ms, sulle immagini con la mano (mediana, p95, quota sotto l'obiettivo).

    La rete e il gateway entrano con un valore fisso: il p95 racconta solo la
    variabilità del server (il 23/10 un verso di rete al p95 faceva 1,34 ms invece di 0,95).
    """
    maschera = (np.arange(len(presente)) >= riscaldamento) & presente
    esito: dict[str, Any] = {"immagini_con_mano": int(maschera.sum()), "costanti": asdict(costanti)}
    if not maschera.any():
        return esito
    server_ms = (mediapipe_us[maschera] + decodifica_us[maschera]) / 1000 + costanti.altro_server_ms
    catena_ms = server_ms + costanti.rete_andata_ritorno_ms + costanti.gateway_ms
    esito.update({
        "t4_t5_mediana_ms": float(np.median(server_ms)), "t4_t5_p95_ms": float(np.percentile(server_ms, 95)),
        "t1_t11_mediana_ms": float(np.median(catena_ms)), "t1_t11_p95_ms": float(np.percentile(catena_ms, 95)),
        "sotto_obiettivo_percento": float(100 * (catena_ms < OBIETTIVO_MS).mean()),
    })
    return esito


def _cifra(valore: Any, decimali: int = 2) -> str:
    if valore is None or (isinstance(valore, float) and np.isnan(valore)):
        return "—"
    return f"{valore:.{decimali}f}"


def _due(d: dict[str, Any], chiave_a: str, chiave_b: str) -> str:
    return f"{_cifra(d.get(chiave_a))} / {_cifra(d.get(chiave_b))}"


def _testo_lstm(lstm: dict[str, Any], modalita: Sequence[str]) -> list[str]:
    """Il paragrafo e la tabellina della LSTM."""
    prima, seconda = modalita[0], modalita[-1]
    righe = ["", f"**LSTM** su {lstm['finestre']} finestre: stesso gesto nel "
             f"{_cifra(lstm['accordo_percento_esercizi'], 1)}% delle {lstm['finestre_pulite_con_esercizio']} "
             f"finestre dentro un solo esercizio ({_cifra(lstm['accordo_percento'], 1)}% su tutte); differenza "
             f"media delle probabilità {_cifra(lstm['differenza_probabilita_media'], 4)}, massima "
             f"{_cifra(lstm['differenza_probabilita_max'], 3)}. Gesto giusto: {prima} "
             f"{_cifra(lstm['accuratezza_prima_percento'], 1)}%, {seconda} "
             f"{_cifra(lstm['accuratezza_seconda_percento'], 1)}%; giudizio giusto come lo darebbe il server "
             f"(confidenza ≥ {lstm['soglia']:g}): {prima} {_cifra(lstm['giudizio_giusto_prima_percento'], 1)}%, "
             f"{seconda} {_cifra(lstm['giudizio_giusto_seconda_percento'], 1)}%."]
    if lstm["finestre_pulite_senza_mano"]:
        righe[-1] += (f" Falsi giudizi nelle {lstm['finestre_pulite_senza_mano']} finestre senza mano: {prima} "
                      f"{_cifra(lstm['falsi_giudizi_senza_mano_prima_percento'], 1)}%, {seconda} "
                      f"{_cifra(lstm['falsi_giudizi_senza_mano_seconda_percento'], 1)}%.")
    if lstm["accuratezza_per_esercizio"]:
        righe += ["", f"| esercizio | finestre | {prima} giusto (%) | {seconda} giusto (%) | "
                  f"{prima} con soglia (%) | {seconda} con soglia (%) |", "|---|---|---|---|---|---|"]
        for esercizio, v in lstm["accuratezza_per_esercizio"].items():
            righe.append(f"| {esercizio} | {v['finestre']} | {_cifra(v['prima'], 1)} | "
                         f"{_cifra(v['seconda'], 1)} | {_cifra(v['prima_con_soglia'], 1)} | "
                         f"{_cifra(v['seconda_con_soglia'], 1)} |")
    return righe


def testo_riepilogo(titolo: str, modalita: Sequence[str], riepiloghi: dict[str, dict[str, Any]],
                    catene: dict[str, dict[str, Any]], confronto: dict[str, Any] | None,
                    lstm: dict[str, Any] | None, note: Sequence[str] = ()) -> str:
    """La tabella Markdown della prova, una colonna per modalità."""
    righe = [f"# {titolo}", "", "| | " + " | ".join(modalita) + " |", "|---|" + "---|" * len(modalita)]

    def riga(nome: str, valori: Sequence[str]) -> None:
        righe.append(f"| {nome} | " + " | ".join(valori) + " |")

    riga("immagini analizzate (dopo il riscaldamento)", [str(riepiloghi[m]["immagini"]) for m in modalita])
    riga("MediaPipe con mano: mediana / p95 (ms)",
         [_due(riepiloghi[m]["mediapipe_mano"], "mediana_ms", "p95_ms") for m in modalita])
    riga("MediaPipe senza mano: mediana / p95 (ms)",
         [_due(riepiloghi[m]["mediapipe_senza_mano"], "mediana_ms", "p95_ms") for m in modalita])
    riga("decodifica JPEG: mediana (ms)", [_cifra(riepiloghi[m]["decodifica"]["mediana_ms"]) for m in modalita])
    riga("mani trovate negli esercizi (%)", [_cifra(riepiloghi[m]["mani_trovate_percento"], 1) for m in modalita])
    riga("false mani nei tratti senza mano (%)", [_cifra(riepiloghi[m]["false_mani_percento"], 1) for m in modalita])
    riga("t4→t5 stimato, con mano: mediana / p95 (ms)",
         [_due(catene[m], "t4_t5_mediana_ms", "t4_t5_p95_ms") for m in modalita])
    riga("**t1→t11 stimato con gateway: mediana / p95 (ms; p95 solo del server)**",
         [f"**{_due(catene[m], 't1_t11_mediana_ms', 't1_t11_p95_ms')}**" for m in modalita])
    riga(f"immagini sotto i {OBIETTIVO_MS:g} ms stimati (%)",
         [_cifra(catene[m].get("sotto_obiettivo_percento"), 1) for m in modalita])
    if confronto is not None:
        righe += ["", f"**Punti della mano, {modalita[0]} contro {modalita[-1]}** (immagini con la mano in "
                  f"entrambe: {confronto['immagini_con_mano_in_entrambe']}; solo nella prima: "
                  f"{confronto['solo_prima']}, solo nella seconda: {confronto['solo_seconda']}): differenza sui "
                  f"63 numeri mediana {_cifra(confronto.get('differenza_mediana'), 4)}, p95 "
                  f"{_cifra(confronto.get('differenza_p95'), 4)}, massima "
                  f"{_cifra(confronto.get('differenza_max'), 4)}; distanza dei punti nell'immagine media "
                  f"{_cifra(confronto.get('distanza_media_px'), 1)} px, "
                  f"p95 {_cifra(confronto.get('distanza_p95_px'), 1)} px, massima "
                  f"{_cifra(confronto.get('distanza_max_px'), 1)} px."]
    if lstm is not None and lstm.get("finestre"):
        righe += _testo_lstm(lstm, modalita)
    costanti = next(iter(catene.values())).get("costanti", {})
    righe += ["", "Stime: t4→t5 = decodifica + MediaPipe + "
              f"{costanti.get('altro_server_ms', '?')} ms (coda, scena, resto del server, 23/10); "
              f"t1→t11 = t4→t5 + {costanti.get('rete_andata_ritorno_ms', '?')} ms di rete (mediane del 23/10) + "
              f"{costanti.get('gateway_ms', '?')} ms di gateway [ipotesi]. Il p95 non comprende la variabilità "
              "della rete (il 23/10 fino a ~0,8 ms in più sul giro)."]
    righe += [f"- {nota}" for nota in note]
    return "\n".join(righe) + "\n"
