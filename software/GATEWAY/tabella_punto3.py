"""
TABELLA_PUNTO3.PY - La tabella e i grafici del punto 3 del prof (§3.5), dalle 72 prove in laboratorio
=====================================================================================================
Il prof chiede (istruzioni UC2 punti 3-7, §3.5):
- una tabella profilo × trasporto con latenza percepita mediana (p95), immagini al secondo, immagini buttate dal
  PC, rinvii TCP o pacchetti SRT mancanti;
- un grafico della latenza percepita in funzione dell'RTT aggiunto (profili 01-05), TCP contro SRT.

Fonti (nessuna misura nuova, solo lettura):
- plan\\nomi_prove_punto3.csv: le 72 prove (nome del prof, nome nei file, profilo, trasporto, netem, RTT aggiunto);
- report_netem.json di report_netem.py (lo stesso script del report del 9/11): la latenza percepita di ogni
  scenario, sulle immagini delle due ripetizioni insieme, e le prove che il report ha usato o escluso;
- run_info.json di ogni prova del PC paziente: immagini inviate e buttate, immagini al secondo, durata, motivo
  della fine e la latenza percepita della singola prova (le due mediane tra parentesi quadre);
- tcp_ritrasmessi.txt (ritrasmessi_tcp.py): segmenti trasmessi e ritrasmessi dal PC durante le prove TCP;
- ponte_info.json dei due ponti SRT (appendice_ponte_srt.py): pacchetti del video mancanti e rimandati.

Scrive nella cartella del report: punto3.md (la sezione con le due tabelle e i grafici), punto3.json,
appendice_punto3_prove.md (una riga per prova, con i nomi del prof) e i grafici di grafici_punto3.py.

Uso (dalla cartella GATEWAY):
    ..\\rete6g\\venv\\Scripts\\python.exe tabella_punto3.py --data 20261111 --nomi ..\\plan\\nomi_prove_punto3.csv
        --paziente ..\\temp\\pcpaziente_20261111_misure\\estratto --report ..\\temp\\report_20261111\\report
Uscita: 0 = scritto, 1 = mancano dati (report_netem.json o le prove), 2 = parametri sbagliati (argparse).
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import ritrasmessi_tcp
from appendice_ponte_srt import riga_prova, trova_ponti
from grafici_punto3 import disegna_punto3
from latenza_percepita import fascia
from perdita_gateway import testo_pct
from report_testo_perdita import md

logger = logging.getLogger("punto3")

FILE_MD = "punto3.md"
FILE_JSON = "punto3.json"
FILE_APPENDICE = "appendice_punto3_prove.md"
FILE_REPORT_JSON = "report_netem.json"
PONTI_SERVER = Path(__file__).resolve().parent.parent / "PONTE SRT" / "misure"
FINE = {"durata": "", "server": "chiusa dal server"}      # motivo_fine di pc_paziente.py → nota
MOTIVO_FINITA_PRIMA = "prova finita prima del tempo"     # prove_giornata.motivo_esclusione: l'unico caso per il †


@dataclass(frozen=True)
class Prova:
    """Una riga di nomi_prove_punto3.csv."""

    numero: int
    nome_prof: str
    nome_file: str
    profilo: str
    trasporto: str
    ripetizione: str
    netem_prof: str
    tc_sul_gw: str
    rtt_aggiunto_ms: float

    @property
    def scenario(self) -> str:
        """Lo scenario di report_netem.py: il nome nei file senza la ripetizione (_NN)."""
        return self.nome_file.rsplit("_", 1)[0]


def leggi_elenco(percorso: Path) -> List[Prova]:
    """Le prove di nomi_prove_punto3.csv (UTF-8 con BOM, separatore ";")."""
    with Path(percorso).open(encoding="utf-8-sig", newline="") as file:
        return [Prova(int(r["numero"]), r["nome_prof"], r["nome_nei_file"], r["profilo"], r["trasporto"],
                      r["ripetizione"], r["netem_prof"], r["tc_sul_gw"], float(r["rtt_aggiunto_ms"]))
                for r in csv.DictReader(file, delimiter=";")]


def cartella_paziente(base: Path, nome: str, data: str) -> Optional[Path]:
    """La cartella <nome>_paziente_<data>_<ora>; se ce n'è più di una vale l'ultima (e il log lo dice)."""
    trovate = sorted(p for p in Path(base).glob(f"{nome}_paziente_{data}_*") if p.is_dir())
    if len(trovate) > 1:
        logger.warning("%s: %d cartelle del PC paziente, uso l'ultima (%s)", nome, len(trovate), trovate[-1].name)
    return trovate[-1] if trovate else None


def misure_prova(prova: Prova, cartella: Optional[Path], rinvii: Dict[str, Dict[str, Any]],
                 ponti: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    """I numeri di una prova dal PC paziente, dai contatori TCP o dai ponti SRT."""
    riga: Dict[str, Any] = {"numero": prova.numero, "nome_prof": prova.nome_prof, "nome_file": prova.nome_file,
                            "profilo": prova.profilo, "trasporto": prova.trasporto,
                            "cartella": cartella.name if cartella else None}
    try:
        info = json.loads((cartella / "run_info.json").read_text(encoding="utf-8")) if cartella else None
    except (OSError, ValueError) as errore:
        logger.warning("%s: run_info.json illeggibile: %s", prova.nome_file, errore)
        info = None
    if info is None:
        riga["manca"] = "misure del PC paziente"
        return riga
    riepilogo = info.get("riepilogo") or {}
    latenza = (riepilogo.get("tempi_us") or {}).get("stima_t1_al_visore_mano_us") or {}
    riga.update(frame_inviati=riepilogo.get("frame_inviati"), buttate=riepilogo.get("frame_scartati_coda"),
                img_s=riepilogo.get("fps_invio"), img_s_su_tutta_la_prova=False, durata_s=riepilogo.get("durata_s"),
                motivo_fine=riepilogo.get("motivo_fine"), latenza_mediana_ms=_ms(latenza.get("mediana")),
                latenza_p95_ms=_ms(latenza.get("p95")), latenza_n=latenza.get("n"))
    if riga["motivo_fine"] not in (None, "durata") and riga["durata_s"] and riga["frame_inviati"] is not None:
        # fps_invio vale solo finché le immagini passavano: per una prova finita prima, inviate / durata
        riga.update(img_s=round(riga["frame_inviati"] / riga["durata_s"], 2), img_s_su_tutta_la_prova=True)
    if prova.trasporto == "TCP":
        tcp = rinvii.get(prova.nome_file)
        riga["tcp"] = None if tcp is None else {k: tcp[k] for k in ("trasmessi", "ritrasmessi", "percento")}
    else:
        srt = ponti.get(prova.nome_file)
        riga["srt"] = None if srt is None else {k: srt.get(k) for k in (
            "sonde_ms", "rtt_ms", "buffer_andata_ms", "buffer_ritorno_ms", "video_mandati", "video_mancanti",
            "video_rimandati", "manca")}
    return riga


def righe_profilo(elenco: Sequence[Prova], misure: Sequence[Dict[str, Any]],
                  scenari: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Una riga per profilo × trasporto: la latenza del report (prove insieme) e le misure delle singole prove."""
    gruppi: Dict[Tuple[str, str], List[Tuple[Prova, Dict[str, Any]]]] = {}
    for prova, riga in zip(elenco, misure):
        gruppi.setdefault((prova.profilo, prova.trasporto), []).append((prova, riga))
    righe = []
    for (profilo, trasporto), coppie in sorted(gruppi.items(), key=lambda v: (v[0][0], v[0][1] != "TCP")):
        prima = coppie[0][0]
        prove = [riga for _, riga in sorted(coppie, key=lambda c: c[0].ripetizione)]
        if prima.scenario not in scenari:
            logger.warning("%s: lo scenario non è in report_netem.json: latenza lasciata vuota", prima.scenario)
        scenario = scenari.get(prima.scenario) or {}
        righe.append({
            "profilo": profilo, "trasporto": trasporto, "nome_prof": prima.nome_prof.rsplit("_", 1)[0],
            "scenario": prima.scenario, "netem_prof": prima.netem_prof, "tc_sul_gw": prima.tc_sul_gw,
            "rtt_aggiunto_ms": prima.rtt_aggiunto_ms, "latenza": _latenza_scenario(scenario, prove),
            "prove_usate_dal_report": scenario.get("prove_usate", []),
            "prove_escluse_dal_report": scenario.get("prove_escluse", []),
            "prove": prove,
        })
    return righe


def _latenza_scenario(scenario: Dict[str, Any], prove: Sequence[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """La latenza della riga: quella del report (prove insieme; "solo_alcune" se il report non le ha usate tutte),
    oppure, se il report ha escluso tutte le prove perché finite prima, quella delle singole prove (†). Ogni altro
    caso (scenario mancante, prove escluse per altri motivi): None, nella tabella "—"."""
    arrivo = (scenario.get("misure") or {}).get("visore_arrivata") or {}
    if arrivo.get("mediana_ms") is not None:
        usate = scenario.get("prove_usate") or []
        return {**{k: arrivo.get(k) for k in ("mediana_ms", "p95_ms", "n")}, "da_prove_singole": False,
                "solo_alcune": 0 < len(usate) < len(prove)}
    finite_prima = {nome for nome, motivo in scenario.get("prove_escluse") or []
                    if str(motivo).startswith(MOTIVO_FINITA_PRIMA)}
    if scenario.get("prove_usate") or not finite_prima:
        return None
    return _latenza_singole([p for p in prove if p["nome_file"] in finite_prima])


def _latenza_singole(prove: Sequence[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Le prove finite prima, escluse dal report: la media delle mediane delle singole prove e il p95 più alto,
    segnati come "da_prove_singole" (nella tabella con †)."""
    mediane = [p["latenza_mediana_ms"] for p in prove if p.get("latenza_mediana_ms") is not None]
    p95 = [p["latenza_p95_ms"] for p in prove if p.get("latenza_p95_ms") is not None]
    if not mediane:
        return None
    return {"mediana_ms": round(sum(mediane) / len(mediane), 3), "p95_ms": max(p95) if p95 else None,
            "n": sum(p.get("latenza_n") or 0 for p in prove), "da_prove_singole": True}


def testo_sezione(righe: Sequence[Dict[str, Any]], grafici: Sequence[str]) -> str:
    """La sezione del punto 3: le due tabelle del §3.5 e i grafici."""
    per_profilo = _per_profilo(righe)
    testo = [
        "## Punto 3: la tabella del prof (§3.5)", "",
        "Una riga per profilo netem, TCP e SRT affiancati. Latenza percepita = t1 → MANO arrivata nel visore (la "
        "stessa stima della sezione in testa al report): mediana (p95) in ms sulle immagini delle **due prove "
        "insieme**, calcolata da report_netem.py come il 9/11; tra parentesi quadre le mediane delle due prove "
        "da sole. Fasce del prof sulla mediana. Il ritardo netem vale **per verso**: l'RTT aggiunto è il doppio.", "",
        "| Profilo | netem per verso (RTT aggiunto) | TCP: mediana (p95) [prova 1; prova 2] | Fascia TCP | "
        "SRT: mediana (p95) [prova 1; prova 2] | Fascia SRT |", "|---|---|---|---|---|---|"]
    for profilo, coppia in per_profilo:
        tcp, srt = coppia.get("TCP"), coppia.get("SRT")
        base = tcp or srt or {}
        testo.append(f"| {profilo} | {md(base.get('netem_prof', '—'))} (+{_n(base.get('rtt_aggiunto_ms'), 0)}) | "
                     f"{_latenza(tcp)} | {_fascia(tcp)} | {_latenza(srt)} | {_fascia(srt)} |")
    testo += ["", "Immagini e perdite, prova 1 / prova 2. *Img/s*: immagini al secondo inviate dal PC (per una prova "
              "finita prima: immagini inviate / durata della prova). *Buttate*: "
              "immagini che il PC non è riuscito a spedire in tempo. *Rinvii TCP*: segmenti ritrasmessi su quelli "
              "trasmessi da tutto il PC durante la prova (`netstat -s`). *Mancanti SRT*: pacchetti del video che il "
              "ponte del server ha visto mancare (rimandati dal ponte del PC tra parentesi); SRT li recupera "
              "tutti, perché i ponti non buttano mai un pacchetto (TLPKTDROP spento).", "",
              "| Profilo | TCP img/s | TCP buttate | Rinvii TCP | SRT img/s | SRT buttate | Mancanti SRT (rimandati) |",
              "|---|---|---|---|---|---|---|"]
    for profilo, coppia in per_profilo:
        tcp, srt = coppia.get("TCP") or {}, coppia.get("SRT") or {}
        testo.append(f"| {profilo} | {_coppia(tcp, 'img_s', 1)} | {_coppia(tcp, 'buttate', 0)} | {_rinvii(tcp)} | "
                     f"{_coppia(srt, 'img_s', 1)} | {_coppia(srt, 'buttate', 0)} | {_mancanti(srt)} |")
    testo += _note_prove(righe)
    for nome, didascalia in grafici:              # report_pdf.py scrive il testo dell'immagine come didascalia
        testo += ["", f"![{didascalia}]({nome})"]
    return "\n".join(testo)


def testo_appendice(righe: Sequence[Dict[str, Any]]) -> str:
    """Una riga per prova, in ordine di esecuzione, con il nome del prof accanto al nome nei file."""
    prove = sorted((p for r in righe for p in r["prove"]), key=lambda p: p["numero"])
    testo = ["# Punto 3: le 72 prove una per una", "",
             "Nome del prof (`<scenario>_<trasporto>_<variante>_<NN>`, scenario `lab`, sempre senza Tailscale) "
             "accanto al nome usato nei file. Latenza percepita della singola prova, mediana (p95) in ms.", "",
             "| N. | Prova (prof) | Nome nei file | Latenza percepita | Img/s | Inviate / buttate | "
             "Rinvii TCP / mancanti SRT | Note |", "|---|---|---|---|---|---|---|---|"]
    for p in prove:
        perdite = (_rinvio_singolo(p.get("tcp")) if p["trasporto"] == "TCP" else _mancanti_singolo(p.get("srt")))
        testo.append(f"| {p['numero']} | {md(p['nome_prof'])} | {md(p['nome_file'])} | "
                     f"{_n(p.get('latenza_mediana_ms'), 1)} ({_n(p.get('latenza_p95_ms'), 1)}) | "
                     f"{_n(p.get('img_s'), 1)} | {_n(p.get('frame_inviati'), 0)} / {_n(p.get('buttate'), 0)} | "
                     f"{perdite} | {md(_nota(p))} |")
    return "\n".join(testo)


def scrivi(cartella_report: Path, elenco: Sequence[Prova], paziente: Path, ritrasmessi: Path, data: str,
           ponti_server: Path = PONTI_SERVER) -> int:
    """Legge tutto, scrive punto3.md, punto3.json, l'appendice e i grafici. 0 = fatto, 1 = mancano dati."""
    percorso_report = Path(cartella_report) / FILE_REPORT_JSON
    if not percorso_report.is_file():
        logger.error("manca %s: lanciare prima report_netem.py", percorso_report)
        return 1
    dati_report = json.loads(percorso_report.read_text(encoding="utf-8"))
    if str(dati_report.get("data", data)) != data:
        logger.error("%s è del giorno %s, non del %s", percorso_report, dati_report.get("data"), data)
        return 1
    scenari = {s["nome"]: s for s in dati_report.get("scenari", [])}
    try:
        rinvii = {c["prova"]: c for c in ritrasmessi_tcp.coppie(ritrasmessi_tcp.leggi(ritrasmessi), data)}
    except OSError as errore:
        logger.warning("rinvii TCP non letti (%s): colonna vuota", errore)
        rinvii = {}
    ponti = {p.prova: riga_prova(p) for p in trova_ponti(paziente, ponti_server, data)}
    misure = [misure_prova(p, cartella_paziente(paziente, p.nome_file, data), rinvii, ponti) for p in elenco]
    mancano = [m["nome_file"] for m in misure if m.get("manca")]
    if len(mancano) == len(misure):
        logger.error("nessuna prova trovata in %s", paziente)
        return 1
    for nome in mancano:
        logger.warning("%s: mancano le misure del PC paziente", nome)
    righe = righe_profilo(elenco, misure, scenari)
    grafici = disegna_punto3(Path(cartella_report), righe)
    (Path(cartella_report) / FILE_MD).write_text(testo_sezione(righe, grafici) + "\n", encoding="utf-8")
    (Path(cartella_report) / FILE_APPENDICE).write_text(testo_appendice(righe) + "\n", encoding="utf-8")
    (Path(cartella_report) / FILE_JSON).write_text(json.dumps(
        {"data": data, "righe": righe, "grafici": [nome for nome, _ in grafici], "mancano": mancano},
        ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("Punto 3: %d righe, %d grafici, %d prove senza misure", len(righe), len(grafici), len(mancano))
    return 0


def _per_profilo(righe: Sequence[Dict[str, Any]]) -> List[Tuple[str, Dict[str, Dict[str, Any]]]]:
    profili: Dict[str, Dict[str, Dict[str, Any]]] = {}
    for riga in righe:
        profili.setdefault(riga["profilo"], {})[riga["trasporto"]] = riga
    return sorted(profili.items())


def _latenza(riga: Optional[Dict[str, Any]]) -> str:
    if not riga:
        return "—"
    mediane = "; ".join(_n(p.get("latenza_mediana_ms"), 1) for p in riga["prove"])
    lat = riga.get("latenza")
    principale = "—" if lat is None else f"**{_n(lat['mediana_ms'], 1)}** ({_n(lat['p95_ms'], 1)})"
    segno = " †" if lat and lat.get("da_prove_singole") else " ‡" if lat and lat.get("solo_alcune") else ""
    return f"{principale}{segno} [{mediane}]"


def _fascia(riga: Optional[Dict[str, Any]]) -> str:
    lat = (riga or {}).get("latenza")
    return "—" if lat is None else fascia(round(lat["mediana_ms"], 1))     # la fascia del numero scritto in tabella


def _coppia(riga: Dict[str, Any], chiave: str, decimali: int) -> str:
    return " / ".join(_n(p.get(chiave), decimali) for p in riga.get("prove", [])) or "—"


def _rinvii(riga: Dict[str, Any]) -> str:
    return " / ".join(_rinvio_singolo(p.get("tcp")) for p in riga.get("prove", [])) or "—"


def _mancanti(riga: Dict[str, Any]) -> str:
    return " / ".join(_mancanti_singolo(p.get("srt")) for p in riga.get("prove", [])) or "—"


def _rinvio_singolo(tcp: Optional[Dict[str, Any]]) -> str:
    return "—" if not tcp else testo_pct(tcp.get("percento"))


def _mancanti_singolo(srt: Optional[Dict[str, Any]]) -> str:
    if not srt:
        return "—"
    return f"{_n(srt.get('video_mancanti'), 0)} ({_n(srt.get('video_rimandati'), 0)})"


def _nota(prova: Dict[str, Any]) -> str:
    if prova.get("manca"):
        return f"mancano le {prova['manca']}"
    note = []
    motivo = prova.get("motivo_fine")
    if motivo not in (None, "durata"):
        note.append(f"{FINE.get(motivo, motivo)} dopo {_n(prova.get('durata_s'), 1)} s "
                    "(img/s = inviate / durata della prova)")
    lati = (prova.get("srt") or {}).get("manca") or []
    if lati:
        note.append("manca il ponte SRT del " + " e del ".join(lati))
    elif prova.get("trasporto") == "SRT" and prova.get("srt") is None:
        note.append("mancano le statistiche dei ponti SRT")
    return "; ".join(note)


def _note_prove(righe: Sequence[Dict[str, Any]]) -> List[str]:
    note = []
    for riga in righe:
        for prova in riga["prove"]:
            if _nota(prova):
                note.append(f"- {md(prova['nome_prof'])} (`{md(prova['nome_file'])}`): {md(_nota(prova))}.")
        for nome, motivo in riga.get("prove_escluse_dal_report") or []:
            note.append(f"- {md(nome)}: esclusa da report_netem.py ({md(motivo)}).")
    if any((r.get("latenza") or {}).get("da_prove_singole") for r in righe):
        note.append("- † report_netem.py ha escluso tutte le prove dello scenario perché finite prima: mediana = "
                    "media delle mediane delle singole prove, p95 = il più alto (dal run_info.json del PC paziente).")
    if any((r.get("latenza") or {}).get("solo_alcune") for r in righe):
        note.append("- ‡ report_netem.py ha usato solo una parte delle prove dello scenario (le escluse sono "
                    "elencate qui sopra): la mediana (p95) è solo su quelle.")
    return ["", "Prove con qualcosa da sapere:", "", *note] if note else []


def _ms(microsecondi: Any) -> Optional[float]:
    return None if microsecondi is None else round(float(microsecondi) / 1000, 3)


def _n(valore: Any, decimali: int) -> str:
    """Un numero con la virgola e le cifre decimali chieste; "—" se manca."""
    if valore is None or valore == "":
        return "—"
    try:
        testo = f"{float(valore):,.{decimali}f}"
    except (TypeError, ValueError):
        return str(valore)
    return testo.replace(",", " ").replace(".", ",")


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Punto di ingresso da riga di comando."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    parser = argparse.ArgumentParser(description="Tabella e grafici del punto 3 (§3.5) dalle prove in laboratorio")
    parser.add_argument("--data", required=True, help="il giorno delle prove, AAAAMMGG")
    parser.add_argument("--nomi", type=Path, required=True, help="plan\\nomi_prove_punto3.csv")
    parser.add_argument("--paziente", type=Path, required=True, help="cartella con le misure del PC paziente")
    parser.add_argument("--report", type=Path, required=True, help="cartella del report di report_netem.py")
    parser.add_argument("--ritrasmessi", type=Path, help="tcp_ritrasmessi.txt (default: nella cartella --paziente)")
    parser.add_argument("--ponti-server", type=Path, default=PONTI_SERVER,
                        help="misure dei ponti SRT del server (default: %(default)s)")
    args = parser.parse_args(argv)
    try:
        ritrasmessi_tcp.giorno_valido(args.data)
    except ValueError as errore:
        parser.error(str(errore))
    return scrivi(args.report, leggi_elenco(args.nomi), args.paziente,
                  args.ritrasmessi or args.paziente / "tcp_ritrasmessi.txt", args.data, args.ponti_server)


if __name__ == "__main__":
    sys.exit(main())
