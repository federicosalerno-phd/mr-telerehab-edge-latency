"""
LATENZA_PERCEPITA.PY - La latenza percepita (punto 5 del prof), in testa al report di report_netem.py
====================================================================================================
Il prof la definisce così: dal pacchetto emesso dal PC (t1) all'arrivo del pacchetto della grafica (MANO) al
visore. Si stima dalle ricevute del visore (tabella_risultati.py, "t1 → mano arrivata nel visore"):

    (inoltro del PC − t1) + metà del giro PC ↔ visore

perché l'orologio del visore non è sincronizzato con quello del PC. Il giro PC ↔ visore sul cavo USB-C è di
circa 2 ms, quindi la stima sbaglia al massimo di circa 1 ms (se andata e ritorno non sono uguali).

Fasce del prof (ultime, 09/11): sotto 50 ms inavvertibile, 50–100 ms avvertibile e usabile, 100–150 ms utilizzo
difficoltoso, oltre 150 ms inutilizzabile (il business plan v4 mette "inaccettabile" solo oltre 200 ms). Accanto si dà la "mano applicata nel visore", che comprende anche l'attesa dentro
il visore (in modo FLUIDA il suo buffer anti-jitter).
"""

from __future__ import annotations

import statistics
from typing import Any, Dict, List, Optional, Tuple

FILE_LATENZA = "grafico_latenza_percepita.png"
SEZIONE = "## Latenza percepita (punto 5 del prof)"
# (limite superiore in ms, nome della fascia, colore di stato: good / warning / serious / critical)
FASCE: Tuple[Tuple[float, str, str], ...] = (
    (50.0, "inavvertibile", "#0ca30c"),
    (100.0, "avvertibile, usabile", "#fab219"),
    (150.0, "utilizzo difficoltoso", "#ec835a"),
    (float("inf"), "inutilizzabile", "#d03b3b"),
)


def fascia(ms: Optional[float]) -> str:
    """La fascia del prof per una latenza in ms ("—" se manca)."""
    if ms is None:
        return "—"
    return next(nome for limite, nome, _ in FASCE if ms < limite)


def sezione(dati: Dict[str, Any], figura: List[str], numero: Any, cella: Any, md: Any) -> str:
    """Il testo della sezione, da mettere subito dopo l'intestazione del report.

    figura: le righe dell'immagine (o la nota se manca); numero, cella, md: i formati del report.
    """
    scenari = [s for s in dati["scenari"] if s["misure"].get("visore_arrivata", {}).get("mediana_ms") is not None]
    giri = [s["misure"]["visore_giro"]["mediana_ms"] for s in dati["scenari"]
            if s["misure"].get("visore_giro", {}).get("mediana_ms") is not None]
    giro = (f"circa {numero(statistics.median(giri))} ms (mediana; tra {numero(min(giri))} e {numero(max(giri))} ms "
            "secondo lo scenario)") if giri else "di circa 2 ms"
    righe = [SEZIONE, "",
             "**Latenza percepita = dal pacchetto emesso dal PC (t1) all'arrivo del pacchetto della grafica (MANO) "
             "al visore.** È una **stima**: (inoltro del PC − t1) + metà del giro PC ↔ visore, dalle ricevute che il "
             "visore rimanda al PC, perché l'orologio del visore non è sincronizzato con quello del PC. Il giro "
             f"PC ↔ visore (cavo USB-C) è {giro}, quindi la stima può sbagliare al massimo di circa 1 ms.", "",
             "Fasce del prof: " + "; ".join(_testo_fascia(i) for i in range(len(FASCE))) + ". Il business plan v4 "
             "è più largo: \"inaccettabile\" solo oltre 200 ms.", ""]
    if not scenari:
        return "\n".join(righe + ["Nessuna ricevuta del visore: la latenza percepita non si può stimare."])
    righe += ["| Scenario | Collegamento | Latenza percepita, mediana (p95) in ms | Fascia della mediana | "
              "Fascia del p95 | Mano applicata nel visore, mediana (p95) in ms |", "|---|---|---|---|---|---|"]
    for s in scenari:
        arrivo = s["misure"]["visore_arrivata"]
        righe.append(f"| {md(s['nome'])} | {md(s.get('collegamento') or '—')} | {cella(arrivo)} | "
                     f"**{fascia(arrivo['mediana_ms'])}** | {fascia(arrivo['p95_ms'])} | "
                     f"{cella(s['misure'].get('visore_applicata', {}))} |")
    righe += figura
    righe += ["", "\"Mano applicata\" comprende anche l'attesa dentro il visore prima di metterla nella scena: in modo "
              "DIRETTA è solo l'attesa del prossimo aggiornamento della scena; in modo FLUIDA (scenari "
              "`vid-onnx-fluida_*`) l'arrivo **non** comprende il buffer anti-jitter del visore, \"applicata\" sì. Il disegno sullo schermo aggiunge almeno un "
              "fotogramma (16,7 ms a 60 Hz), che qui non è misurato. Vale anche per le prove su SRT, Wi-Fi e hotspot, che "
              "usano le stesse ricevute."]
    return "\n".join(righe)


def _testo_fascia(indice: int) -> str:
    sotto = 0.0 if indice == 0 else FASCE[indice - 1][0]
    limite, nome, _ = FASCE[indice]
    if indice == 0:
        return f"sotto {limite:g} ms {nome}"
    if limite == float("inf"):
        return f"oltre {sotto:g} ms {nome}"
    return f"{sotto:g}–{limite:g} ms {nome}"
