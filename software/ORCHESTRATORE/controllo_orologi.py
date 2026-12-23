"""
CONTROLLO_OROLOGI.PY - Gli orologi del PC paziente e del server vanno d'accordo?
================================================================================
È il controllo del blocco "orchestratore": dopo aver sincronizzato i due PC con NTP
(vedi README.md), dice di quanto sono ancora sfasati, se si allontanano nel tempo
e se uno dei due ha fatto un salto durante la prova.

Usa i PING che pc_paziente.py manda al server una volta al secondo, sulla stessa
connessione delle immagini (paziente_ping.csv). Ogni PING ha quattro orari:

    t_a  (PC)      il PING parte            t_c  (server)  la risposta (PONG) parte
    t_b  (server)  il PING arriva           t_d  (PC)      il PONG arriva

e da questi, come fa NTP:

    scarto  θ = ((t_b − t_a) + (t_c − t_d)) / 2     orologio del server − orologio del PC
    giro    δ = (t_d − t_a) − (t_c − t_b)          tempo di rete, andata + ritorno

Lo scarto vero sta di sicuro dentro θ ± δ/2, qualunque sia la differenza tra andata e
ritorno: per questo si usano i PING più veloci (δ piccolo) e l'incertezza dichiarata è
il δ/2 più grande tra quelli usati. Un PING con δ ≤ 0 è impossibile (un orologio è stato
spostato mentre viaggiava): si scarta e si conta.

Per ogni prova (cartella <prova>_paziente_<data_ora>) scrive:
- lo scarto, con l'incertezza; con almeno 50 PING anche la retta dello scarto nel tempo
  (deriva, in µs al secondo, cioè parti per milione); i salti dell'orologio;
- i tratti in un solo verso letti direttamente: PC → server (t4 − t1), server → PC
  (t11 − t5 per MANO, t12 − t6 per GIUDIZIO). Contengono lo scarto: valgono solo con
  orologi sincronizzati;
- gli stessi tratti corretti con lo scarto dei PING (valgono ± l'incertezza), e la metà
  del giro per confronto;
- un giudizio: d'accordo entro 0,5 ms, entro 2 ms, NON d'accordo, oppure non si può dire.

Esempio (dalla cartella ORCHESTRATORE, sul PC che ha le cartelle del PC paziente):
    python controllo_orologi.py --data 20261023
    python controllo_orologi.py --data 20261023 --prove prima_sincro sincro_
Scrive controllo_orologi.csv e controllo_orologi.md in misure\\orologi_<data_ora>\\.
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import math
import re
import statistics
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

logger = logging.getLogger("orologi")

CARTELLA_BASE = Path(__file__).resolve().parent
NOME_CARTELLA_PAZIENTE = re.compile(r"([A-Za-z0-9_-]{1,64})_paziente_(\d{8})_(\d{6})(?:_\d+)?")   # come pc_paziente.py
FILE_PING = "paziente_ping.csv"
FILE_MESSAGGI = "paziente_messaggi.csv"
FILE_RUN_INFO = "run_info.json"
QUOTA_VELOCI = 10          # % di PING più veloci per lo scarto e per cercare i salti (come pc_paziente.py)
MINIMO_VELOCI = 5          # ...ma almeno 5 PING per cercare i salti
PING_PER_FINESTRA = 10     # retta nel tempo: il PING più veloce di ogni gruppo di 10...
MINIMO_RETTA = 5           # ...e almeno 5 gruppi, cioè 50 PING: con meno la deriva è solo rumore
SALTO_MINIMO_US = 1000.0   # un cambio sicuro dello scarto oltre questo valore = salto dell'orologio
DERIVA_MASSIMA_US_S = 2.0  # oltre: gli orologi si allontanano (lasciato libero, il server fa ~4 µs/s)
SOGLIE_MS = (0.5, 2.0)     # d'accordo "entro 0,5 ms" (meno dei tratti di rete) / "entro 2 ms" (tolleranza del prof)
COLONNE = (
    "prova", "cartella", "fine_pc", "ping_totali", "ping_veloci", "ping_impossibili", "scarto_ms", "incertezza_ms",
    "scarto_inizio_ms", "scarto_fine_ms", "deriva_us_s", "salti",
    "pc_server_diretto_mediana_ms", "pc_server_diretto_p95_ms",
    "server_pc_mano_diretto_mediana_ms", "server_pc_mano_diretto_p95_ms", "server_pc_giudizio_diretto_mediana_ms",
    "pc_server_corretto_mediana_ms", "server_pc_mano_corretto_mediana_ms", "server_pc_giudizio_corretto_mediana_ms",
    "meta_giro_mano_mediana_ms", "giudizio",
)


@dataclass(frozen=True)
class Ping:
    """Un PING: quando è partito (orologio del PC, ns), scarto θ e giro δ (µs)."""

    t_a_ns: int
    scarto_us: float
    giro_us: float


@dataclass(frozen=True)
class Retta:
    """Scarto nel tempo: θ(t) = scarto_us + deriva_us_s · (t − t0) secondi."""

    t0_ns: int
    scarto_us: float
    deriva_us_s: float

    def a(self, t_ns: int) -> float:
        return self.scarto_us + self.deriva_us_s * (t_ns - self.t0_ns) / 1e9


def leggi_ping(percorso: Path) -> List[Ping]:
    """I PING di paziente_ping.csv, ricalcolati dai quattro orari (righe incomplete saltate), in ordine di tempo."""
    ping = []
    with Path(percorso).open(encoding="utf-8", newline="") as file:
        for riga in csv.DictReader(file):
            try:
                t_a, t_b, t_c, t_d = (int(riga[c]) for c in ("t_a_ns", "t_b_ns", "t_c_ns", "t_d_ns"))
            except (KeyError, TypeError, ValueError):
                continue
            ping.append(Ping(t_a, ((t_b - t_a) + (t_c - t_d)) / 2000, ((t_d - t_a) - (t_c - t_b)) / 1000))
    return sorted(ping, key=lambda p: p.t_a_ns)


def possibili(ping: Sequence[Ping]) -> List[Ping]:
    """Solo i PING con giro δ > 0: un giro nullo o negativo vuol dire un orologio spostato durante il PING."""
    return [p for p in ping if p.giro_us > 0]


def scarto_veloci(ping: Sequence[Ping], quota: float = QUOTA_VELOCI) -> Tuple[Optional[float], Optional[float], int]:
    """(scarto, incertezza, quanti PING): mediana degli scarti dei PING più veloci e il loro δ/2 più grande."""
    veloci = _veloci(possibili(ping), quota)
    if not veloci:
        return None, None, 0
    return statistics.median(p.scarto_us for p in veloci), max(p.giro_us for p in veloci) / 2, len(veloci)


def retta_scarto(ping: Sequence[Ping]) -> Optional[Retta]:
    """Retta dello scarto nel tempo, che non si fa spostare dai PING rimasti in coda.

    I PING si dividono in gruppi consecutivi di circa PING_PER_FINESTRA e di ogni gruppo si
    tiene il più veloce. Su questi punti la pendenza è la mediana delle pendenze tra tutte
    le coppie (Theil-Sen) e lo scarto iniziale la mediana dei resti: un gruppo senza PING
    liberi, ogni tanto, non conta. None con meno di MINIMO_RETTA gruppi pieni (50 PING):
    con gruppi di 1-4 PING i PING in coda decidono la pendenza.
    """
    ordinati = sorted(possibili(ping), key=lambda p: p.t_a_ns)
    gruppi = len(ordinati) // PING_PER_FINESTRA
    if gruppi < MINIMO_RETTA:
        return None
    punti = [min(ordinati[k * len(ordinati) // gruppi:(k + 1) * len(ordinati) // gruppi], key=lambda p: p.giro_us)
             for k in range(gruppi)]
    t0 = punti[0].t_a_ns
    xs = [(p.t_a_ns - t0) / 1e9 for p in punti]
    ys = [p.scarto_us for p in punti]
    pendenze = [(ys[j] - ys[i]) / (xs[j] - xs[i])
                for i in range(len(xs)) for j in range(i + 1, len(xs)) if xs[j] != xs[i]]
    if not pendenze:
        return None
    pendenza = statistics.median(pendenze)
    return Retta(t0, statistics.median(y - pendenza * x for x, y in zip(xs, ys)), pendenza)


def salti(ping: Sequence[Ping]) -> List[Tuple[int, float]]:
    """Salti dell'orologio: [(t_a del PING dopo il salto, ns; salto in µs)].

    Tra due PING veloci vicini lo scarto vero cambia di sicuro di almeno
    |Δθ| − (δ1 + δ2)/2. Se questo supera SALTO_MINIMO_US più quanto può spiegare la
    deriva, un orologio è stato spostato (o corretto bruscamente) in mezzo. La deriva
    qui è la mediana delle pendenze tra PING veloci vicini: un salto ne sposta una sola,
    mentre una retta su tutta la prova lo "spalmerebbe" e lo nasconderebbe.
    """
    veloci = sorted(_veloci(possibili(ping), QUOTA_VELOCI, minimo=MINIMO_VELOCI), key=lambda p: p.t_a_ns)
    coppie = [(prima, dopo) for prima, dopo in zip(veloci, veloci[1:]) if dopo.t_a_ns > prima.t_a_ns]
    if not coppie:
        return []
    deriva = abs(statistics.median((dopo.scarto_us - prima.scarto_us) / ((dopo.t_a_ns - prima.t_a_ns) / 1e9)
                                   for prima, dopo in coppie))
    trovati = []
    for prima, dopo in coppie:
        differenza = dopo.scarto_us - prima.scarto_us
        attesa = deriva * (dopo.t_a_ns - prima.t_a_ns) / 1e9
        if abs(differenza) - (prima.giro_us + dopo.giro_us) / 2 - attesa > SALTO_MINIMO_US:
            trovati.append((dopo.t_a_ns, round(differenza, 1)))
    return trovati


def analizza_prova(cartella: Path) -> Dict[str, Any]:
    """Una riga della tabella per la cartella di una prova del PC paziente."""
    trovato = NOME_CARTELLA_PAZIENTE.fullmatch(cartella.name)
    riga: Dict[str, Any] = {c: "" for c in COLONNE}
    riga.update(prova=trovato.group(1) if trovato else cartella.name, cartella=cartella.name,
                fine_pc=_fine_pc(cartella))
    try:
        tutti = leggi_ping(cartella / FILE_PING)
    except (OSError, ValueError, csv.Error) as errore:
        riga["giudizio"] = f"PING non letti ({errore})"
        return riga
    ping = possibili(tutti)
    scarto, incertezza, quanti = scarto_veloci(ping)
    riga.update(ping_totali=len(tutti), ping_veloci=quanti, ping_impossibili=len(tutti) - len(ping))
    if scarto is None or incertezza is None:
        riga["giudizio"] = "nessun PING valido: non si può dire niente sugli orologi"
        return riga
    retta = retta_scarto(ping)
    trovati = salti(ping)
    riga.update(scarto_ms=_ms(scarto), incertezza_ms=_ms(incertezza), salti=len(trovati))
    scarti = [scarto]
    if retta is not None:
        inizio, fine = retta.a(ping[0].t_a_ns), retta.a(ping[-1].t_a_ns)
        scarti += [inizio, fine]
        riga.update(scarto_inizio_ms=_ms(inizio), scarto_fine_ms=_ms(fine), deriva_us_s=round(retta.deriva_us_s, 2))
    try:
        riga.update(_tratti(cartella / FILE_MESSAGGI, scarto, retta))
    except (OSError, ValueError, csv.Error) as errore:
        logger.warning("%s: %s non letto (%s)", cartella.name, FILE_MESSAGGI, errore)
    riga["giudizio"] = giudizio(scarti, incertezza, retta.deriva_us_s if retta else None, trovati,
                                (ping[-1].t_a_ns - ping[0].t_a_ns) / 1e9, len(tutti) - len(ping))
    return riga


def giudizio(scarti_us: Sequence[float], incertezza_us: float, deriva_us_s: Optional[float],
             trovati: Sequence[Tuple[int, float]], durata_s: float = 0.0, impossibili: int = 0) -> str:
    """Il verdetto in una frase: quanto vanno d'accordo, e cosa c'è da controllare.

    scarti_us: lo scarto della prova e, se c'è la retta, quelli all'inizio e alla fine (il
    primo è quello da scrivere). Lo scarto vero sta, in ogni momento della prova, entro
    l'incertezza da uno di questi valori. Si dice "d'accordo" solo se anche il caso peggiore
    è sotto la soglia, "NON d'accordo" solo se anche il migliore è sopra; in mezzo non si
    può dire. La deriva si segnala solo se in tutta la prova sposta lo scarto più
    dell'incertezza.
    """
    piu_lontano = max(abs(s) for s in scarti_us)
    piu_vicino = 0.0 if min(scarti_us) < 0 < max(scarti_us) else min(abs(s) for s in scarti_us)
    peggio_ms = (piu_lontano + incertezza_us) / 1000
    meglio_ms = (piu_vicino - incertezza_us) / 1000
    incertezza_ms = round(incertezza_us / 1000, 3)
    stima = f"{_virgola(round(scarti_us[0] / 1000, 3))} ± {_virgola(incertezza_ms)} ms"
    if len(scarti_us) == 3 and abs(scarti_us[2] - scarti_us[1]) > incertezza_us:
        stima += (f" (da {_virgola(round(scarti_us[1] / 1000, 3))} a {_virgola(round(scarti_us[2] / 1000, 3))} ms "
                  "durante la prova)")
    if peggio_ms <= SOGLIE_MS[0]:
        testo = (f"d'accordo entro {_virgola(f'{SOGLIE_MS[0]:g}')} ms: i tratti diretti valgono, con un errore "
                 f"fino a {_virgola(round(peggio_ms, 2))} ms")
    elif peggio_ms <= SOGLIE_MS[1]:
        testo = (f"d'accordo entro {_virgola(f'{SOGLIE_MS[1]:g}')} ms (al massimo {_virgola(round(peggio_ms, 2))} ms): "
                 "i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro")
    elif meglio_ms > SOGLIE_MS[1]:
        testo = f"NON d'accordo: scarto {stima}. I tratti diretti non valgono"
        if incertezza_us <= SOGLIE_MS[0] * 1000:
            testo += f"; i corretti valgono, ± {_virgola(incertezza_ms)} ms"
        else:
            testo += f"; anche i corretti hanno un errore fino a {_virgola(incertezza_ms)} ms: usa la metà del giro"
    else:
        testo = (f"non si può dire: scarto {stima}, incertezza troppo grande (PING lenti, o andata e ritorno "
                 "molto diversi). Valgono solo la metà del giro e i tempi a un orologio")
    if trovati:
        orari = ", ".join(datetime.fromtimestamp(t / 1e9).strftime("%H:%M:%S") for t, _ in trovati)
        testo += f". ATTENZIONE: l'orologio è saltato durante la prova (alle {orari}): la prova va rifatta"
    elif impossibili:
        testo += (f". ATTENZIONE: {impossibili} PING impossibili (giro ≤ 0): un orologio è stato spostato "
                  "durante la prova, meglio rifarla")
    elif (deriva_us_s is not None and abs(deriva_us_s) > DERIVA_MASSIMA_US_S
          and abs(deriva_us_s) * durata_s > incertezza_us):
        testo += (f". ATTENZIONE: gli orologi si allontanano di {_virgola(round(deriva_us_s, 1))} µs al secondo "
                  f"({_virgola(round(abs(deriva_us_s) * 0.12, 2))} ms in 2 minuti): NTP non li tiene ancora insieme")
    return testo


def trova_prove(base: Path, data: Optional[str], prove: Sequence[str]) -> List[Path]:
    """Le cartelle <prova>_paziente_<data_ora> di quel giorno e con quei nomi (inizio del nome), in ordine di ora."""
    if not Path(base).is_dir():
        return []
    scelte = []
    for cartella in Path(base).iterdir():
        trovato = NOME_CARTELLA_PAZIENTE.fullmatch(cartella.name) if cartella.is_dir() else None
        if trovato is None or (data is not None and trovato.group(2) != data):
            continue
        if prove and not any(trovato.group(1).startswith(p) for p in prove):
            continue
        scelte.append((trovato.group(2) + trovato.group(3), cartella))
    return [cartella for _, cartella in sorted(scelte)]


def testo_markdown(righe: Sequence[Dict[str, Any]], quando: str, base: Path) -> str:
    """Il riepilogo da leggere: una tabella per prova e la spiegazione dei numeri."""
    testo = [f"# Controllo degli orologi PC paziente ↔ server ({quando})", "",
             f"Prove lette da `{base}`. Scarto = orologio del server − orologio del PC, stimato dai PING più "
             "veloci come fa NTP; il valore vero sta di sicuro dentro scarto ± incertezza. I tratti \"diretti\" "
             "sono differenze tra orari di due PC: contengono lo scarto e valgono solo con orologi sincronizzati. "
             "I \"corretti\" tolgono lo scarto dei PING (con la deriva, se c'è) e valgono ± l'incertezza. La metà "
             "del giro non dipende dagli orologi.", ""]
    for r in righe:
        piu_meno = f" (± {_n(r['incertezza_ms'])})" if r["incertezza_ms"] != "" else ""
        testo += [f"## `{r['prova']}`", "", f"**{r['giudizio']}**", "",
                  "| | valore |", "|---|---|",
                  f"| cartella | `{r['cartella']}` (fine del PC: {r['fine_pc'] or '?'}) |",
                  f"| PING usati / totali / impossibili | {r['ping_veloci']} / {r['ping_totali']} / "
                  f"{r['ping_impossibili'] if r['ping_impossibili'] != '' else '—'} |",
                  f"| scarto server − PC | {_n(r['scarto_ms'])} ± {_n(r['incertezza_ms'])} ms |",
                  f"| scarto all'inizio → alla fine | {_n(r['scarto_inizio_ms'])} → {_n(r['scarto_fine_ms'])} ms |",
                  f"| deriva | {_n(r['deriva_us_s'])} µs al secondo |",
                  f"| salti dell'orologio | {r['salti'] if r['salti'] != '' else '—'} |",
                  f"| PC → server diretto (t4 − t1), mediana / p95 | {_n(r['pc_server_diretto_mediana_ms'])} / "
                  f"{_n(r['pc_server_diretto_p95_ms'])} ms |",
                  f"| server → PC diretto, MANO (t11 − t5), mediana / p95 | {_n(r['server_pc_mano_diretto_mediana_ms'])} / "
                  f"{_n(r['server_pc_mano_diretto_p95_ms'])} ms |",
                  f"| server → PC diretto, GIUDIZIO (t12 − t6), mediana | "
                  f"{_n(r['server_pc_giudizio_diretto_mediana_ms'])} ms |",
                  f"| PC → server corretto, mediana | {_n(r['pc_server_corretto_mediana_ms'])} ms{piu_meno} |",
                  f"| server → PC corretto, MANO / GIUDIZIO, mediana | {_n(r['server_pc_mano_corretto_mediana_ms'])} / "
                  f"{_n(r['server_pc_giudizio_corretto_mediana_ms'])} ms{piu_meno} |",
                  f"| metà del giro, MANO, mediana | {_n(r['meta_giro_mano_mediana_ms'])} ms |", ""]
    return "\n".join(testo)


def _tratti(percorso: Path, scarto_us: float, retta: Optional[Retta]) -> Dict[str, Any]:
    """Tratti in un verso diretti e corretti (con la retta dello scarto, se c'è), e metà del giro."""
    tratti: Dict[str, List[float]] = {nome: [] for nome in (
        "pc_server_diretto", "server_pc_mano_diretto", "server_pc_giudizio_diretto", "pc_server_corretto",
        "server_pc_mano_corretto", "server_pc_giudizio_corretto", "meta_giro_mano")}
    with Path(percorso).open(encoding="utf-8", newline="") as file:
        for riga in csv.DictReader(file):
            tipo = riga.get("tipo")
            if tipo not in ("mano", "giudizio"):
                continue
            try:
                t1, t4, t_server, t_arrivo = (int(riga[c]) for c in ("t1_ns", "t4_ns", "t_server_ns", "t_arrivo_ns"))
            except (KeyError, TypeError, ValueError):
                continue
            theta = retta.a(t1) if retta is not None else scarto_us      # server − PC quando parte il frame
            ritorno = (t_arrivo - t_server) / 1000                      # t11 − t5 o t12 − t6: contiene −θ
            tratti[f"server_pc_{tipo}_diretto"].append(ritorno)
            tratti[f"server_pc_{tipo}_corretto"].append(ritorno + theta)
            if tipo == "mano":
                andata = (t4 - t1) / 1000                               # t4 − t1: contiene +θ
                tratti["pc_server_diretto"].append(andata)
                tratti["pc_server_corretto"].append(andata - theta)
                tratti["meta_giro_mano"].append((andata + ritorno) / 2)
    risultato: Dict[str, Any] = {}
    for nome, valori in tratti.items():
        risultato[f"{nome}_mediana_ms"] = _ms(statistics.median(valori)) if valori else ""
        if f"{nome}_p95_ms" in COLONNE:
            risultato[f"{nome}_p95_ms"] = _ms(_percentile(sorted(valori), 95)) if valori else ""
    return risultato


def _veloci(ping: Sequence[Ping], quota: float, minimo: int = 1) -> List[Ping]:
    """I PING con il giro entro il percentile `quota` (almeno `minimo`, se ce ne sono)."""
    if not ping:
        return []
    soglia = _percentile(sorted(p.giro_us for p in ping), quota)
    veloci = [p for p in ping if p.giro_us <= soglia]
    if len(veloci) < minimo:
        veloci = sorted(ping, key=lambda p: p.giro_us)[:minimo]
    return veloci


def _fine_pc(cartella: Path) -> str:
    try:
        info = json.loads((cartella / FILE_RUN_INFO).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    riepilogo = info.get("riepilogo") if isinstance(info, dict) else None
    return str(riepilogo.get("motivo_fine") or "") if isinstance(riepilogo, dict) else ""


def _percentile(ordinati: Sequence[float], percento: float) -> float:
    """Percentile con interpolazione lineare (lo stesso risultato di numpy.percentile)."""
    posizione = (len(ordinati) - 1) * percento / 100
    basso = math.floor(posizione)
    alto = min(basso + 1, len(ordinati) - 1)
    return ordinati[basso] + (ordinati[alto] - ordinati[basso]) * (posizione - basso)


def _ms(valore_us: float) -> float:
    return round(valore_us / 1000, 3)


def _n(valore: Any) -> str:
    return "—" if valore == "" or valore is None else _virgola(valore)


def _virgola(valore: Any) -> str:
    return str(valore).replace(".", ",")


def _o(valore: Any) -> Any:
    """Per il terminale: "n/d" solo se il valore manca (0 è un valore)."""
    return "n/d" if valore == "" or valore is None else valore


def da_riga_di_comando(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    """Legge i parametri dalla riga di comando."""
    parser = argparse.ArgumentParser(description="Controllo degli orologi PC paziente - server dai PING delle prove")
    parser.add_argument("--paziente", type=Path, default=CARTELLA_BASE.parent / "PC PAZIENTE" / "misure",
                        help="cartella con le prove del PC paziente (default: %(default)s)")
    parser.add_argument("--data", help="solo le prove di questo giorno, AAAAMMGG")
    parser.add_argument("--prove", nargs="*", default=[], help="solo le prove il cui nome comincia così")
    parser.add_argument("--uscita", type=Path, help="dove scrivere (default: misure\\orologi_<data_ora>)")
    args = parser.parse_args(argv)
    if args.data is not None and (len(args.data) != 8 or not args.data.isdigit()):
        parser.error("--data va scritta AAAAMMGG, per esempio 20261023")
    return args


def main(argv: Optional[Sequence[str]] = None) -> Path:
    """Punto di ingresso da riga di comando; restituisce il CSV scritto.

    Raises:
        ValueError: se non c'è nessuna prova da controllare.
    """
    args = da_riga_di_comando(argv)
    cartelle = trova_prove(args.paziente, args.data, args.prove)
    if not cartelle:
        raise ValueError(f"nessuna cartella <prova>_paziente_<data_ora> adatta in {args.paziente}")
    righe = [analizza_prova(c) for c in cartelle]
    uscita = args.uscita or CARTELLA_BASE / "misure" / f"orologi_{datetime.now():%Y%m%d_%H%M%S}"
    uscita.mkdir(parents=True, exist_ok=True)
    percorso = uscita / "controllo_orologi.csv"
    with percorso.open("w", newline="", encoding="utf-8") as file:
        scrittore = csv.DictWriter(file, fieldnames=list(COLONNE))
        scrittore.writeheader()
        scrittore.writerows(righe)
    (uscita / "controllo_orologi.md").write_text(
        testo_markdown(righe, datetime.now().strftime("%d/%m/%Y %H:%M"), Path(args.paziente)), encoding="utf-8")
    for r in righe:
        logger.info("%-28s scarto %s +- %s ms | deriva %s us/s | salti %s", r["prova"], _o(r["scarto_ms"]),
                    _o(r["incertezza_ms"]), _o(r["deriva_us_s"]), _o(r["salti"]))
    logger.info("Scritto %s (e controllo_orologi.md)", percorso)
    return percorso


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    try:
        main()
    except (OSError, ValueError, csv.Error) as errore:
        logger.error("Controllo non riuscito: %s", errore)
        sys.exit(1)
