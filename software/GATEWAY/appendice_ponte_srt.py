"""
APPENDICE_PONTE_SRT.PY - Le statistiche dei due ponti SRT, come appendice del report
====================================================================================
Ogni prova SRT lascia due cartelle, una per ponte (ponte_srt.py):

    sul PC paziente  <prova>_ponte_zbook_<data_ora>\\ponte_info.json    (manda il video, riceve MANO e GIUDIZIO)
    sul server       <prova>_ponte_server_<data_ora>\\ponte_info.json   (riceve il video, manda MANO e GIUDIZIO)

Il report delle catture non le legge: il GW vede solo pacchetti UDP, non quello che SRT ne ha fatto. Da qui:
- l'RTT misurato prima di collegarsi (tre "sonde") e il buffer scelto per l'andata (il video) e il ritorno;
- per ogni verso: i pacchetti mandati (senza i rinvii), quanti ne ha visti mancare chi riceve e quanti rinvii
  ha fatto chi invia, e quanti rinvii in media per ogni pacchetto mancante;
- la porta UDP di SRT (dalla configurazione dei ponti: 8767 fino al 06/11, poi 1234).

Non c'è una colonna "arrivati troppo tardi": i ponti tengono TLPKTDROP spento, quindi SRT non butta mai un
pacchetto e i suoi contatori dei pacchetti saltati restano sempre 0. Un pacchetto arrivato dopo la scadenza
del buffer ferma il flusso finché arriva: si vede nei tempi dell'app (la coda, il p95), non qui.

Scrive appendice_srt_ponti.md nella cartella del report: report_pdf.py lo mette in fondo al PDF (va lanciato
dopo questo file).

Uso (dalla cartella GATEWAY):
    ..\\rete6g\\venv\\Scripts\\python.exe appendice_ponte_srt.py --data 20261105
        --zbook ..\\temp\\zbook_20261105_misure --server "..\\PONTE SRT\\misure" --uscita <cartella del report>
Uscita: 0 = appendice scritta, 1 = nessuna prova SRT trovata, 2 = parametri sbagliati (argparse).
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from perdita_gateway import testo_pct

logger = logging.getLogger("ponte_srt")

FILE_INFO = "ponte_info.json"
FILE_APPENDICE = "appendice_srt_ponti.md"
_CARTELLA = re.compile(r"(?P<prova>[A-Za-z0-9_-]{1,64})_ponte_(?P<lato>zbook|server)_(?P<data>\d{8})_(?P<ora>\d{6})")


@dataclass(frozen=True)
class Ponti:
    """Le due metà di una prova SRT (una delle due può mancare)."""

    prova: str
    zbook: Optional[Dict[str, Any]]
    server: Optional[Dict[str, Any]]


def trova_ponti(cartella_zbook: Path, cartella_server: Path, data: str) -> List[Ponti]:
    """Abbina per nome di prova le cartelle dei due ponti di un giorno.

    Il lato viene dalla cartella in cui si cerca (PC paziente o server), non dal nome. Se un nome si ripete sullo
    stesso lato (ponte non riavviato tra due prove), vale l'ultima cartella e il log lo dice.
    """
    lati: Dict[str, Dict[str, Dict[str, Any]]] = {}
    for lato, base in (("zbook", cartella_zbook), ("server", cartella_server)):
        for cartella in sorted(Path(base).glob(f"*_ponte_{lato}_{data}_*")):
            nome = _CARTELLA.fullmatch(cartella.name)
            if nome is None or not (cartella / FILE_INFO).is_file():
                continue
            try:
                info = json.loads((cartella / FILE_INFO).read_text(encoding="utf-8"))
            except (OSError, ValueError) as errore:
                logger.warning("%s illeggibile: %s", cartella / FILE_INFO, errore)
                continue
            if lato in lati.get(nome["prova"], {}):
                logger.warning("prova %s: più cartelle del ponte %s, uso l'ultima (%s)", nome["prova"], lato,
                               cartella.name)
            lati.setdefault(nome["prova"], {})[lato] = info
    return [Ponti(prova, per_lato.get("zbook"), per_lato.get("server")) for prova, per_lato in sorted(lati.items())]


def riga_prova(ponti: Ponti) -> Dict[str, Any]:
    """I numeri di una prova: RTT, buffer e, per verso, mandati (senza rinvii) / mancanti / rinvii."""
    z = ponti.zbook or {}
    s = ponti.server or {}
    zt, st = z.get("totali") or {}, s.get("totali") or {}
    latenze = z.get("latenze_concordate") or s.get("latenze_concordate") or {}
    config = z.get("config") or s.get("config") or {}
    return {
        "prova": ponti.prova,
        "rtt_ms": z.get("rtt_ms"),
        "sonde_ms": z.get("rtt_sonde_ms"),
        "buffer_andata_ms": latenze.get("andata_ms"),
        "buffer_ritorno_ms": latenze.get("ritorno_ms"),
        "porta_srt": config.get("porta_srt"),
        # video: lo manda il PC paziente, lo riceve il server
        "video_mandati": _senza_rinvii(zt),
        "video_mancanti": st.get("persi_visti_da_chi_riceve"),
        "video_rimandati": zt.get("ritrasmessi"),
        "video_rinvii_per_mancante": _rapporto(zt.get("ritrasmessi"), st.get("persi_visti_da_chi_riceve")),
        # ritorno: MANO e GIUDIZIO, li manda il server
        "ritorno_mandati": _senza_rinvii(st),
        "ritorno_mancanti": zt.get("persi_visti_da_chi_riceve"),
        "ritorno_rimandati": st.get("ritrasmessi"),
        "ritorno_rinvii_per_mancante": _rapporto(st.get("ritrasmessi"), zt.get("persi_visti_da_chi_riceve")),
        "manca": [lato for lato, info in (("PC paziente", ponti.zbook), ("server", ponti.server)) if info is None],
    }


def testo_appendice(righe: Sequence[Dict[str, Any]], config: Optional[Dict[str, Any]] = None) -> str:
    """L'appendice in Markdown: una tabella per il video, una per il ritorno, e cosa vuol dire.

    Args:
        righe: una per prova (riga_prova).
        config: la configurazione del ponte del PC paziente (per descrivere come si sceglie il buffer).
    """
    cfg = config or {}
    multiplo, minimo, ritorno = cfg.get("multiplo_rtt"), cfg.get("latenza_minima_ms"), cfg.get("latenza_ritorno_ms")
    if cfg.get("latenza_ms"):
        regola = f"il buffer del video è fisso a {_n(cfg['latenza_ms'])} ms"
    elif multiplo:
        regola = f"sceglie il buffer del video: {_n(multiplo, 1)} × RTT, almeno {_n(minimo)} ms"
    else:
        regola = "sceglie il buffer del video in base all'RTT"
    ritorno_testo = ("Il ritorno usa lo stesso buffer." if cfg.get("ritorno_come_andata")
                     else f"Il buffer del ritorno è {_n(ritorno)} ms." if ritorno else "")
    porta_testo = _testo_porte(righe)
    testo = [
        "# Appendice: le statistiche dei ponti SRT", "",
        "Ogni prova SRT ha due ponti: quello del PC paziente manda il video e riceve MANO e GIUDIZIO, quello del "
        "server fa il contrario. È una sola sessione SRT, aperta dal ponte del PC paziente: andata e ritorno "
        f"viaggiano sulla stessa sessione.{porta_testo} Prima di collegarsi il ponte del PC paziente misura l'RTT "
        f"con tre collegamenti di prova e {regola}. {ritorno_testo} Quando c'è il GW, le sue catture vedono solo "
        "pacchetti UDP; qui c'è quello che SRT ne ha fatto.", "",
        "- **mandati**: i pacchetti diversi mandati, senza contare i rinvii (le percentuali sono su questi);",
        "- **mancanti**: i pacchetti che chi riceve ha visto mancare (persi in rete, o buttati da netem) e ha richiesto;",
        "- **rinvii**: quante volte chi invia ha rimandato un pacchetto. Chi riceve ripete la richiesta finché "
        "il pacchetto non arriva, quindi lo stesso pacchetto può essere rimandato più di una volta;",
        "- **rinvii per mancante**: rinvii / mancanti, cioè quante volte in media è stato rimandato ogni pacchetto "
        "mancante.", "",
        "SRT qui non butta mai un pacchetto (TLPKTDROP spento: dentro c'è un flusso TCP, un buco lo romperebbe). "
        "Un pacchetto che arriva dopo la scadenza del buffer ferma il flusso finché arriva: non si conta qui, si "
        "vede nei tempi dell'app, come una coda (p95) più lunga.",
        "", "## Video (PC paziente → server)", "",
        "| Prova | RTT misurato (ms) | Buffer (ms) | Pacchetti mandati | Mancanti | Rinvii | Rinvii per mancante |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in righe:
        testo.append(f"| {r['prova']} | {_n(r['rtt_ms'], 1)} | {_n(r['buffer_andata_ms'])} | "
                     f"{_n(r['video_mandati'])} | {_conta(r['video_mancanti'], r['video_mandati'])} | "
                     f"{_conta(r['video_rimandati'], r['video_mandati'])} | "
                     f"{_n(r['video_rinvii_per_mancante'], 1)} |")
    testo += ["", "## Ritorno (server → PC paziente: MANO e GIUDIZIO)", "",
              "| Prova | Buffer (ms) | Pacchetti mandati | Mancanti | Rinvii | Rinvii per mancante |",
              "|---|---|---|---|---|---|"]
    for r in righe:
        testo.append(f"| {r['prova']} | {_n(r['buffer_ritorno_ms'])} | {_n(r['ritorno_mandati'])} | "
                     f"{_conta(r['ritorno_mancanti'], r['ritorno_mandati'])} | "
                     f"{_conta(r['ritorno_rimandati'], r['ritorno_mandati'])} | "
                     f"{_n(r['ritorno_rinvii_per_mancante'], 1)} |")
    incomplete = [f"{r['prova']} (manca il ponte {' e '.join(r['manca'])})" for r in righe if r["manca"]]
    if incomplete:
        testo += ["", "Prove con un ponte solo (i numeri dell'altro lato mancano): " + "; ".join(incomplete) + "."]
    return "\n".join(testo) + "\n"


def scrivi_appendice(cartella_zbook: Path, cartella_server: Path, data: str, uscita: Path) -> Optional[Path]:
    """Scrive appendice_srt_ponti.md (e i numeri in appendice_srt_ponti.json) in uscita; None se non c'è SRT."""
    ponti = trova_ponti(cartella_zbook, cartella_server, data)
    righe = [riga_prova(p) for p in ponti]
    if not righe:
        return None
    config = next((p.zbook.get("config") for p in ponti if p.zbook and p.zbook.get("config")), None)
    uscita.mkdir(parents=True, exist_ok=True)
    percorso = uscita / FILE_APPENDICE
    percorso.write_text(testo_appendice(righe, config), encoding="utf-8")
    percorso.with_suffix(".json").write_text(json.dumps(righe, ensure_ascii=False, indent=2), encoding="utf-8")
    return percorso


def _senza_rinvii(totali: Dict[str, Any]) -> Optional[float]:
    """Pacchetti diversi mandati: tutti i mandati meno i rinvii (None se il ponte manca)."""
    inviati, rinvii = totali.get("pacchetti_inviati"), totali.get("ritrasmessi")
    if not isinstance(inviati, (int, float)):
        return None
    return inviati - (rinvii if isinstance(rinvii, (int, float)) else 0)


def _rapporto(rinvii: Any, mancanti: Any) -> Optional[float]:
    """Rinvii per pacchetto mancante (None se non ci sono mancanti o un ponte manca)."""
    if not isinstance(rinvii, (int, float)) or not isinstance(mancanti, (int, float)) or mancanti <= 0:
        return None
    return round(rinvii / mancanti, 4)        # nel testo con 1 decimale: qui non si arrotonda due volte


def _testo_porte(righe: Sequence[Dict[str, Any]]) -> str:
    """La frase con la porta UDP di SRT; se nel giorno ce n'è più di una, quali prove usano ciascuna."""
    per_porta: Dict[int, List[str]] = {}
    for r in righe:
        if isinstance(r.get("porta_srt"), int):
            per_porta.setdefault(r["porta_srt"], []).append(r["prova"])
    if not per_porta:
        return ""
    if len(per_porta) == 1:
        return f" SRT viaggia su UDP {next(iter(per_porta))}."
    parti = [f"UDP {porta} ({', '.join(prove)})" for porta, prove in sorted(per_porta.items())]
    return " SRT viaggia su " + "; ".join(parti) + "."


def _n(valore: Any, decimali: int = 0) -> str:
    if not isinstance(valore, (int, float)):
        return "—"
    return f"{valore:,.{decimali}f}".replace(",", " ").replace(".", ",")


def _conta(parte: Any, tutto: Any) -> str:
    if not isinstance(parte, (int, float)):
        return "—"
    if not isinstance(tutto, (int, float)) or tutto <= 0:
        return _n(parte)
    return f"{_n(parte)} ({testo_pct(100 * parte / tutto)})"


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Punto di ingresso da riga di comando."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    parser = argparse.ArgumentParser(description="Le statistiche dei ponti SRT come appendice del report")
    parser.add_argument("--data", required=True, help="il giorno delle prove, AAAAMMGG")
    parser.add_argument("--zbook", type=Path, required=True, help="cartella con le <prova>_ponte_zbook_*")
    parser.add_argument("--server", type=Path, required=True, help="cartella con le <prova>_ponte_server_*")
    parser.add_argument("--uscita", type=Path, required=True, help="la cartella del report")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"\d{8}", args.data):
        parser.error("--data deve essere AAAAMMGG")
    percorso = scrivi_appendice(args.zbook, args.server, args.data, args.uscita)
    if percorso is None:
        logger.error("Nessuna prova SRT del %s in %s e %s", args.data, args.zbook, args.server)
        return 1
    logger.info("Appendice scritta: %s", percorso)
    return 0


if __name__ == "__main__":
    sys.exit(main())
