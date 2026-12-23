"""Genera prove_punto3.csv: le 72 prove del punto 3 in ordine, per giornata_automatica.ps1.

Stesso ordine e stessi nomi della guida a mano (plan/guida_punto3_passo_passo.md): lo controlla
tests/test_elenco.py. Colonne:
    numero, blocco, profilo, tipo (TCP/SRT), ripetizione, nome,
    rete           "togli" oppure gli argomenti di 02G-netem-plp.sh ("25ms 0ms 1%"),
    rtt_min_ms     sotto questo RTT (misurato dal ponte SRT) netem non tocca SRT: la prova si ferma,
    rtt_max_ms     sopra questo RTT solo una nota (vuoto = nessun limite),
    soglia_frame   frame inviati minimi (0 = nessuna soglia: TCP con perdita o banda stretta),
    descrizione    cosa simula, in parole semplici.
"""
from __future__ import annotations

import csv
from pathlib import Path
from typing import NamedTuple

CARTELLA = Path(__file__).resolve().parent
USCITA = CARTELLA / "prove_punto3.csv"
SOGLIA_FRAME = 2650
COLONNE = ("numero", "blocco", "profilo", "tipo", "ripetizione", "nome", "rete", "rtt_min_ms", "rtt_max_ms",
           "soglia_frame", "descrizione")


class Blocco(NamedTuple):
    """Una situazione di rete: un comando netem e le sue prove."""

    profilo: str
    descrizione: str
    rete: str
    etichetta: str
    ripetizioni: tuple[str, ...]
    rtt_min_ms: float
    rtt_max_ms: float | None
    tcp_con_soglia: bool          # False: in TCP pochi frame sono il risultato (perdita o banda stretta)


ENTRAMBE = ("01", "02")
BLOCCHI = (
    Blocco("01", "nessun disturbo (riferimento)", "togli", "normale", ("01",), 0, 10, True),
    Blocco("02", "ritardo 5 ms", "5ms", "p02-r5", ENTRAMBE, 9, 20, True),
    Blocco("03", "ritardo 10 ms", "10ms", "p03-r10", ENTRAMBE, 19, 30, True),
    Blocco("04", "ritardo 25 ms", "25ms", "p04-r25", ENTRAMBE, 49, 62, True),
    Blocco("05", "ritardo 50 ms", "50ms", "p05-r50", ENTRAMBE, 99, 115, True),
    Blocco("06", "ritardo 25 ms +/- 5 ms (jitter)", "25ms 5ms", "p06-r25j5", ENTRAMBE, 39, 75, True),
    Blocco("07", "ritardo 25 ms +/- 10 ms (jitter)", "25ms 10ms", "p07-r25j10", ENTRAMBE, 29, 90, True),
    Blocco("08", "ritardo 25 ms +/- 20 ms (jitter)", "25ms 20ms", "p08-r25j20", ENTRAMBE, 9, 130, True),
    Blocco("18", "ritardo 25 ms +/- 10 ms e perdita 1 %", "25ms 10ms 1%", "p18-r25j10p1", ENTRAMBE, 29, 90, False),
    Blocco("09", "ritardo 25 ms e perdita 0,1 %", "25ms 0ms 0.1%", "p09-r25p01", ENTRAMBE, 49, 70, False),
    Blocco("10", "ritardo 25 ms e perdita 0,5 %", "25ms 0ms 0.5%", "p10-r25p05", ENTRAMBE, 49, 70, False),
    Blocco("11", "ritardo 25 ms e perdita 1 %", "25ms 0ms 1%", "p11-r25p1", ENTRAMBE, 49, 70, False),
    Blocco("12", "ritardo 25 ms e perdita 2 %", "25ms 0ms 2%", "p12-r25p2", ENTRAMBE, 49, 70, False),
    Blocco("13", "ritardo 25 ms e perdite a raffica (media 2,35 %)", "25ms 0ms ge:1%,30%,70%,0.1%", "p13-r25ge1",
           ENTRAMBE, 49, 70, False),
    Blocco("14", "ritardo 25 ms e perdite a raffica (media 6,45 %)", "25ms 0ms ge:2%,20%,70%,0.1%", "p14-r25ge2",
           ENTRAMBE, 49, 70, False),
    Blocco("15", "ritardo 25 ms e banda 20 Mbit/s", "25ms 0ms 0% 20mbit", "p15-r25b20", ENTRAMBE, 49, 65, False),
    Blocco("16", "ritardo 25 ms e banda 10 Mbit/s", "25ms 0ms 0% 10mbit", "p16-r25b10", ENTRAMBE, 49, 80, False),
    Blocco("17", "ritardo 25 ms e banda 8 Mbit/s", "25ms 0ms 0% 8mbit", "p17-r25b8", ENTRAMBE, 49, None, False),
    Blocco("01", "nessun disturbo, seconda volta (controllo di fine giornata)", "togli", "normale", ("02",), 0, 10,
           True),
)


def righe() -> list[dict[str, str]]:
    """Le 72 prove, nell'ordine della giornata."""
    elenco: list[dict[str, str]] = []
    for numero_blocco, blocco in enumerate(BLOCCHI, start=1):
        for ripetizione in blocco.ripetizioni:
            for tipo, prefisso in (("TCP", "vid-onnx"), ("SRT", "srt")):
                soglia = SOGLIA_FRAME if (tipo == "SRT" or blocco.tcp_con_soglia) else 0
                elenco.append({
                    "numero": str(len(elenco) + 1), "blocco": str(numero_blocco), "profilo": blocco.profilo,
                    "tipo": tipo, "ripetizione": ripetizione, "nome": f"{prefisso}_{blocco.etichetta}_{ripetizione}",
                    "rete": blocco.rete, "rtt_min_ms": f"{blocco.rtt_min_ms:g}",
                    "rtt_max_ms": "" if blocco.rtt_max_ms is None else f"{blocco.rtt_max_ms:g}",
                    "soglia_frame": str(soglia), "descrizione": blocco.descrizione,
                })
    return elenco


def scrivi(percorso: Path = USCITA) -> int:
    """Scrive il CSV (UTF-8 con BOM, letto da Import-Csv di PowerShell 5.1) e dice quante prove contiene."""
    elenco = righe()
    with percorso.open("w", encoding="utf-8-sig", newline="") as file:
        scrittore = csv.DictWriter(file, fieldnames=COLONNE)
        scrittore.writeheader()
        scrittore.writerows(elenco)
    return len(elenco)


if __name__ == "__main__":
    print(f"{USCITA}: {scrivi()} prove")
