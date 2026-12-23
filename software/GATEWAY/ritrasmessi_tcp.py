"""
RITRASMESSI_TCP.PY - I rinvii di TCP del PC paziente, come appendice del report (dal 09/11)
==========================================================================================
Nelle prove senza GW non ci sono catture, quindi la perdita delle prove TCP non si vede. Dal 09/11 la procedura
lancia sul PC paziente, prima e dopo ogni prova TCP, il comando `Tcp <prova>_prima` / `Tcp <prova>_dopo`, che
aggiunge a misure\\tcp_ritrasmessi.txt una riga con i contatori TCP di Windows (`netstat -s -n -p tcp`):

    <nome>;<ora ISO>;<segmenti ricevuti>;<segmenti trasmessi>;<segmenti ritrasmessi>

(PowerShell 5.1 la scrive in UTF-16.) La differenza dopo − prima dice quanti segmenti il PC ha trasmesso e
quanti ne ha dovuti ritrasmettere durante la prova: ritrasmessi / trasmessi è la stima della perdita vista da TCP
in salita (il video). I contatori sono di tutto il PC (IPv4): contano anche altro traffico TCP e, quando Tailscale
passa da un ripetitore DERP, anche la connessione TCP verso il ripetitore.

Scrive appendice_rinvii_tcp.md (e .json) nella cartella del report: report_pdf.py la mette in fondo al PDF.

Uso (dalla cartella GATEWAY):
    ..\\rete6g\\venv\\Scripts\\python.exe ritrasmessi_tcp.py --file ..\\temp\\pcpaziente_20261109_misure\\tcp_ritrasmessi.txt
        --data 20261109 --uscita <cartella del report>
Uscita: 0 = appendice scritta, 1 = nessuna coppia prima/dopo di quel giorno, 2 = parametri sbagliati (argparse).
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from perdita_gateway import testo_pct

logger = logging.getLogger("rinvii_tcp")
FILE_APPENDICE = "appendice_rinvii_tcp.md"


def leggi(percorso: Path) -> List[Dict[str, Any]]:
    """Le righe del file (UTF-16, UTF-8 o pezzi di tutti e due); quelle che non si leggono sono saltate con un avviso."""
    testo = testo_ascii(Path(percorso).read_bytes())
    righe = []
    for numero, riga in enumerate(testo.splitlines(), 1):
        parti = [p.strip() for p in riga.split(";")]
        if not riga.strip():
            continue
        try:
            nome, ora = parti[0], datetime.fromisoformat(parti[1])
            ricevuti, trasmessi, ritrasmessi = (int(p) for p in parti[2:5])
        except (IndexError, ValueError):
            logger.warning("riga %d di %s non letta: %r", numero, percorso, riga)
            continue
        righe.append({"nome": nome, "ora": ora, "ricevuti": ricevuti, "trasmessi": trasmessi,
                      "ritrasmessi": ritrasmessi})
    return righe


def testo_ascii(grezzo: bytes) -> str:
    """Il testo del file anche quando mescola UTF-16 e UTF-8 (11/11: le righe del direttore in UTF-16, a partire da
    un byte dispari, dopo righe UTF-8). Il contenuto è solo ASCII (nomi delle prove, ore, numeri): via i byte nulli
    del UTF-16 e poi i BOM (anche un BOM UTF-8 scritto in UTF-16), il resto si legge come UTF-8."""
    grezzo = grezzo.replace(b"\x00", b"")
    for bom in (b"\xef\xbb\xbf", b"\xff\xfe", b"\xfe\xff"):
        grezzo = grezzo.replace(bom, b"")
    return grezzo.decode("utf-8", errors="replace").replace("﻿", "")


def coppie(righe: Sequence[Dict[str, Any]], data: str) -> List[Dict[str, Any]]:
    """Per ogni prova di quel giorno (AAAAMMGG) con <prova>_prima e <prova>_dopo: le differenze dei contatori.

    Le righe si leggono in ordine di tempo: ogni _dopo si abbina all'ultimo _prima della stessa prova ancora
    aperto. Così un `Tcp` ripetuto per sbaglio non rompe la coppia: un _prima ripetuto vale l'ultimo, un _dopo
    senza _prima aperto è ignorato. Se una prova ha più coppie (prova rifatta) vale l'ultima. Una coppia con
    contatori che scendono (Windows riavviato tra prima e dopo) è saltata. Ogni caso strano dà un avviso.
    """
    giorno = giorno_valido(data)
    aperte: Dict[str, Dict[str, Any]] = {}
    chiuse: Dict[str, Dict[str, Any]] = {}
    for r in sorted((r for r in righe if r["ora"].date() == giorno), key=lambda r: r["ora"]):
        if r["nome"].endswith("_prima"):
            prova = r["nome"][: -len("_prima")]
            if prova in aperte:
                logger.warning("%s: _prima ripetuto alle %s: vale l'ultimo", prova, r["ora"].time())
            aperte[prova] = r
        elif r["nome"].endswith("_dopo"):
            prova = r["nome"][: -len("_dopo")]
            a = aperte.pop(prova, None)
            if a is None:
                logger.warning("%s: _dopo alle %s senza un _prima aperto: ignorato", prova, r["ora"].time())
                continue
            if prova in chiuse:
                logger.warning("%s: prova con più coppie prima/dopo: vale l'ultima", prova)
            chiuse[prova] = _differenza(prova, a, r)
    for prova in sorted(aperte):
        logger.warning("%s: manca la riga _dopo", prova)
    risultato = []
    for prova, riga in sorted(chiuse.items(), key=lambda voce: voce[1]["inizio"]):
        if min(riga[k] for k in ("ricevuti", "trasmessi", "ritrasmessi")) < 0:
            logger.warning("%s: contatori che scendono tra prima e dopo (riavvio?): saltata", prova)
            continue
        risultato.append(riga)
    return risultato


def giorno_valido(data: str) -> date:
    """AAAAMMGG → data; ValueError se non sono 8 cifre di una data vera (strptime da solo accetta "2026119")."""
    if not re.fullmatch(r"\d{8}", data or ""):
        raise ValueError(f"giorno non valido: {data!r} (serve AAAAMMGG)")
    return datetime.strptime(data, "%Y%m%d").date()


def _differenza(prova: str, a: Dict[str, Any], b: Dict[str, Any]) -> Dict[str, Any]:
    delta = {k: b[k] - a[k] for k in ("ricevuti", "trasmessi", "ritrasmessi")}
    return {"prova": prova, "inizio": a["ora"].isoformat(timespec="seconds"),
            "secondi": round((b["ora"] - a["ora"]).total_seconds()), **delta,
            "percento": round(100 * delta["ritrasmessi"] / delta["trasmessi"], 6) if delta["trasmessi"] > 0 else None}


def testo_appendice(righe: Sequence[Dict[str, Any]]) -> str:
    """L'appendice in Markdown."""
    testo = [
        "# Appendice: i rinvii di TCP del PC paziente", "",
        "Senza GW non ci sono catture, quindi la perdita delle prove TCP si stima dai contatori TCP di Windows sul PC "
        "paziente (`netstat -s`), letti subito prima e subito dopo ogni prova TCP. **Ritrasmessi / trasmessi** è la "
        "parte di segmenti che TCP ha dovuto rimandare: la perdita vista da TCP in salita, cioè sul video.", "",
        "- I contatori sono di tutto il PC: contano anche altro traffico TCP (durante le prove browser e Telegram "
        "erano da tenere chiusi).",
        "- Quando Tailscale passa da un ripetitore DERP, il ripetitore porta i pacchetti dentro una sua connessione "
        "TCP, che i contatori contano insieme a quella dell'app. Quando Tailscale va diretto (in UDP), il TCP contato "
        "è in pratica solo quello dell'app.", "",
        "| Prova | Inizio | Durata (s) | Segmenti trasmessi | Ritrasmessi | Segmenti ricevuti |",
        "|---|---|---|---|---|---|",
    ]
    for r in righe:
        quota = f"{_n(r['ritrasmessi'])} ({testo_pct(r['percento'])})" if r["percento"] is not None \
            else _n(r["ritrasmessi"])
        testo.append(f"| {r['prova']} | {r['inizio'][11:]} | {r['secondi']} | {_n(r['trasmessi'])} | {quota} | "
                     f"{_n(r['ricevuti'])} |")
    return "\n".join(testo) + "\n"


def scrivi_appendice(percorso: Path, data: str, uscita: Path) -> Optional[Path]:
    """Scrive appendice_rinvii_tcp.md (e i numeri in .json) in uscita; None se non c'è nessuna coppia."""
    righe = coppie(leggi(percorso), data)
    if not righe:
        return None
    uscita.mkdir(parents=True, exist_ok=True)
    file = uscita / FILE_APPENDICE
    file.write_text(testo_appendice(righe), encoding="utf-8")
    file.with_suffix(".json").write_text(json.dumps(righe, ensure_ascii=False, indent=2), encoding="utf-8")
    return file


def _n(valore: Any) -> str:
    return f"{valore:,}".replace(",", " ") if isinstance(valore, int) else "—"


def _giorno_argomento(testo: str) -> str:
    """Il controllo di --data per argparse (uscita 2 se non va), prima di leggere o scrivere file."""
    try:
        giorno_valido(testo)
    except ValueError as errore:
        raise argparse.ArgumentTypeError(str(errore)) from errore
    return testo


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Punto di ingresso da riga di comando."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    parser = argparse.ArgumentParser(description="I rinvii di TCP del PC paziente come appendice del report")
    parser.add_argument("--file", type=Path, required=True, help="misure\\tcp_ritrasmessi.txt del PC paziente")
    parser.add_argument("--data", required=True, type=_giorno_argomento, help="il giorno delle prove, AAAAMMGG")
    parser.add_argument("--uscita", type=Path, required=True, help="la cartella del report")
    args = parser.parse_args(argv)
    try:
        percorso = scrivi_appendice(args.file, args.data, args.uscita)
    except OSError as errore:
        logger.error("File non letto o appendice non scritta: %s", errore)
        return 1
    if percorso is None:
        logger.error("Nessuna coppia _prima/_dopo del %s in %s", args.data, args.file)
        return 1
    logger.info("Appendice scritta: %s", percorso)
    return 0


if __name__ == "__main__":
    sys.exit(main())
