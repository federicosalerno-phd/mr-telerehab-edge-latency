"""
REPORT_PDF.PY - Il report delle misure con netem in PDF, con le immagini
=======================================================================
Dalla cartella di report_netem.py fa un PDF A4 con:
- in testa la latenza percepita (la sezione "Latenza percepita" del report), poi la sintesi scritta a mano,
  se nella cartella c'è sintesi.md;
- report_netem.md, con i grafici e lo schema dentro (le righe "![...](file.png)");
- in appendice la tabella completa da t1 a t12 (tabella_risultati.md della giornata), con gli scenari
  nello stesso ordine del report;
- in fondo le appendici, appendice_<nome>.md della cartella del report, in ordine di nome, ognuna su una
  pagina nuova.

Serve reportlab (con i font Arial di Windows). Il Python del progetto (rete6g\\venv) non lo ha: report_netem.py
alla fine lancia questo file con il Python di anaconda (crea_pdf_esterno). A mano, dalla cartella GATEWAY:
    C:\\Users\\user\\anaconda3\\python.exe report_pdf.py misure\\report_netem_20261104_20261104_190000
    ... report_pdf.py <cartella> --uscita report.pdf
Uscita: 0 = PDF scritto, 1 = non scritto.

La lettura del Markdown (blocchi(), inline()) non usa reportlab: si controlla anche senza.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import logging
import re
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple
from xml.sax.saxutils import escape

logger = logging.getLogger("pdf")

PYTHON_PDF = Path(r"C:\Users\user\anaconda3\python.exe")    # ha reportlab (rete6g\venv no)
FILE_SINTESI = "sintesi.md"
FILE_REPORT = "report_netem.md"
FILE_DATI = "report_netem.json"
TITOLO_LATENZA = "## Latenza percepita"
TITOLO_PDF = "Misure con netem: catena di tele-riabilitazione PLP-XR"
SOTTOTITOLO_PDF = "Politecnico di Torino. PC paziente → gateway con netem → server IA → visore HoloLens 2"
PIEDE_PDF = "PLP-XR: misure con netem"
PREFISSO_APPENDICE = "appendice_"            # appendice_<nome>.md, copiate da report_netem.py (cartella appendici)         # la sezione che va in testa (vedi latenza_percepita.py)
FONT = Path(r"C:\Windows\Fonts")
ATTESA_S = 600
_VOCE = re.compile(r"(\s*)(- |\d+\. )(.*)")
_INIZIO_BLOCCO = re.compile(r"(#{1,4} |```|\s*\||\s*- |\d+\. |!\[)")
_SOSTITUZIONI_CODICE = (("──►", "-->"), ("◄──", "<--"), ("─", "-"), ("►", ">"), ("◄", "<"), ("┬", "+"),
                        ("└", "+"), ("┘", "+"), ("┐", "+"), ("┌", "+"), ("│", "|"))


@dataclass(frozen=True)
class Blocco:
    """Un pezzo del Markdown: titolo, paragrafo, tabella, immagine, elenco o codice.

    righe: per la tabella le celle (riga per riga, la prima è l'intestazione); per l'elenco le voci, ognuna
    (testo, sotto-voci...).
    """

    tipo: str
    testo: str = ""
    livello: int = 0
    righe: Tuple[Tuple[str, ...], ...] = ()
    numerato: bool = False


def blocchi(testo: str) -> List[Blocco]:
    """Il Markdown del report diviso in blocchi (solo quello che report_netem_testo.py scrive)."""
    risultato: List[Blocco] = []
    righe = testo.splitlines()
    i = 0
    while i < len(righe):
        riga = righe[i]
        if not riga.strip():
            i += 1
        elif riga.startswith("```"):
            fine = next((j for j in range(i + 1, len(righe)) if righe[j].startswith("```")), len(righe))
            risultato.append(Blocco("codice", "\n".join(righe[i + 1:fine])))
            i = fine + 1
        elif re.match(r"#{1,4} ", riga):
            livello = len(riga) - len(riga.lstrip("#"))
            risultato.append(Blocco("titolo", riga[livello:].strip(), livello))
            i += 1
        elif re.fullmatch(r"\s*!\[[^\]]*\]\([^)]+\)\s*", riga):
            figura = re.match(r"\s*!\[([^\]]*)\]\(([^)]+)\)", riga)
            risultato.append(Blocco("immagine", figura.group(2), righe=((figura.group(1),),)))
            i += 1
        elif riga.lstrip().startswith("|"):
            fine = i
            while fine < len(righe) and righe[fine].lstrip().startswith("|"):
                fine += 1
            risultato.append(Blocco("tabella", righe=_celle(righe[i:fine])))
            i = fine
        elif _VOCE.match(riga):
            blocco, i = _elenco(righe, i)
            risultato.append(blocco)
        else:
            rientro = len(riga) - len(riga.lstrip(" "))       # rientrato: formula o seguito di un elenco
            paragrafo = [riga.strip().lstrip("> ").strip()]
            i += 1
            while i < len(righe) and righe[i].strip() and not _INIZIO_BLOCCO.match(righe[i]):
                paragrafo.append(righe[i].strip().lstrip("> ").strip())
                i += 1
            risultato.append(Blocco("paragrafo", " ".join(paragrafo), min(rientro, 8)))
    return risultato


def inline(testo: str) -> str:
    """Markdown di una riga → markup di reportlab: grassetto, corsivo, codice; i link restano solo testo.

    Il codice si mette da parte prima (al suo posto un segnaposto), così un grassetto può contenere del codice
    (**`delay 50ms`:**) e dentro il codice non si cercano grassetti o corsivi.
    """
    testo = testo.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    testo = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", testo)
    codici: List[str] = []

    def da_parte(trovato: "re.Match[str]") -> str:
        codici.append(f'<font name="Mono">{trovato.group(1)}</font>')
        return f"\x00{len(codici) - 1}\x00"

    testo = re.sub(r"`([^`]+)`", da_parte, testo)
    testo = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", testo)
    testo = re.sub(r"(?<!\w)_(?!\s)(.+?)(?<!\s)_(?!\w)", r"<i>\1</i>", testo)
    return re.sub("\x00(\\d+)\x00", lambda trovato: codici[int(trovato.group(1))], testo)


def senza_sezione(testo: str, titolo: str) -> str:
    """Toglie la sezione "## <titolo>" fino alla sezione dopo (o alla fine)."""
    return re.sub(rf"\n## {re.escape(titolo)}.*?(?=\n## |\Z)", "\n", testo, flags=re.S)


def ordina_scenari(testo: str, ordine: Sequence[str]) -> str:
    """Le sezioni "## Scenario `x`" di tabella_risultati.md nell'ordine dato (le altre in fondo)."""
    pezzi = re.split(r"(?=\n## Scenario )", testo)
    testa, sezioni = pezzi[0], pezzi[1:]

    def chiave(sezione: str) -> int:
        nome = re.search(r"## Scenario `([^`]+)`", sezione)
        return list(ordine).index(nome.group(1)) if nome and nome.group(1) in ordine else len(ordine)

    return testa + "".join(sorted(sezioni, key=chiave))


def testi_del_report(cartella: Path) -> Dict[str, Any]:
    """Quello che va nel PDF: sintesi (se c'è), report, tabella completa (se c'è) e la data delle prove.

    Raises:
        OSError: se report_netem.md manca.
    """
    cartella = Path(cartella)
    report = (cartella / FILE_REPORT).read_text(encoding="utf-8")
    try:
        dati = json.loads((cartella / FILE_DATI).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        dati = {}
    nome_giornata = (dati.get("cartelle") or {}).get("giornata")
    giornata = cartella / nome_giornata if nome_giornata else None
    if giornata is None or not (giornata / "tabella_risultati.md").is_file():
        giornata = next((g for g in sorted(cartella.glob("giornata_*")) if (g / "tabella_risultati.md").is_file()), None)
    tabella = None
    if giornata is not None:
        ordine = [s["nome"] for s in dati.get("scenari") or []]
        tabella = ordina_scenari(_senza_titolo((giornata / "tabella_risultati.md").read_text(encoding="utf-8")), ordine)
    sintesi = (cartella / FILE_SINTESI).read_text(encoding="utf-8") if (cartella / FILE_SINTESI).is_file() else None
    report = senza_sezione(_senza_titolo(report), "10. File")
    latenza = re.search(rf"^{re.escape(TITOLO_LATENZA)}.*?(?=\n## |\Z)", report, flags=re.S | re.M)
    if latenza is not None:                     # va in testa al PDF, anche prima della sintesi
        report = report[:latenza.start()] + report[latenza.end():]
    appendici = [p.read_text(encoding="utf-8") for p in sorted(cartella.glob(f"{PREFISSO_APPENDICE}*.md"))]
    return {"sintesi": _senza_titolo(sintesi) if sintesi else None, "report": report, "tabella": tabella,
            "appendici": appendici,
            "latenza": latenza.group(0) if latenza is not None else None,
            "giornata": giornata, "data": dati.get("data") or _data_dal_nome(cartella.name),
            # dal 06/11 (giornate senza GW): titolo, sottotitolo e piè di pagina da report_netem.json, se ci sono
            "titolo": dati.get("titolo_pdf") or TITOLO_PDF, "sottotitolo": dati.get("sottotitolo_pdf") or SOTTOTITOLO_PDF,
            "piede": dati.get("piede_pdf") or PIEDE_PDF}


def crea_pdf(cartella: Path, uscita: Path) -> Path:
    """Scrive il PDF (serve reportlab); restituisce il percorso."""
    (A4,), (cm,) = _rl("lib.pagesizes", "A4"), _rl("lib.units", "cm")
    PageBreak, Paragraph, SimpleDocTemplate = _rl("platypus", "PageBreak", "Paragraph", "SimpleDocTemplate")

    testi = testi_del_report(cartella)
    stili, larghezza = _stili(), A4[0] - 3.0 * cm
    giorno = datetime.strptime(testi["data"], "%Y%m%d").strftime("%d/%m/%Y") if testi["data"] else ""
    storia: List[Any] = [
        Paragraph(escape(testi["titolo"]), stili["titolo"]),
        Paragraph(escape(f"{giorno}, {testi['sottotitolo']}"), stili["sottotitolo"]),
    ]
    if testi["latenza"]:
        storia += _flowable(testi["latenza"], Path(cartella), stili, larghezza)
    if testi["sintesi"]:
        storia += [Paragraph("Sintesi", stili["h1"]), *_flowable(testi["sintesi"], Path(cartella), stili, larghezza),
                   PageBreak()]
    storia += _flowable(testi["report"], Path(cartella), stili, larghezza)
    if testi["tabella"]:
        storia += [PageBreak(), Paragraph("Appendice: tabella completa da t1 a t12, per scenario", stili["h1"]),
                   *_flowable(testi["tabella"], testi["giornata"], stili, larghezza)]
    for appendice in testi["appendici"]:        # in fondo, ognuna su una pagina nuova
        storia += [PageBreak(), *_flowable(appendice, Path(cartella), stili, larghezza, livelli=1)]

    def piede(canvas: Any, documento: Any) -> None:
        canvas.saveState()
        canvas.setFont(stili["corpo"].fontName, 7.5)
        canvas.drawString(1.5 * cm, 1.0 * cm, f"{testi['piede']}, {giorno}")
        canvas.drawRightString(A4[0] - 1.5 * cm, 1.0 * cm, f"pagina {documento.page}")
        canvas.restoreState()

    uscita = Path(uscita)
    documento = SimpleDocTemplate(str(uscita), pagesize=A4, leftMargin=1.5 * cm, rightMargin=1.5 * cm,
                                  topMargin=1.5 * cm, bottomMargin=1.6 * cm, author="PLP-XR",
                                  title=f"{testi['piede']} - {giorno}")
    documento.build(storia, onFirstPage=piede, onLaterPages=piede)
    return uscita


def crea_pdf_esterno(cartella: Path, uscita: Path, python: Optional[Path] = PYTHON_PDF) -> Path:
    """Il PDF con questo Python se ha reportlab, altrimenti lanciando questo file con `python`.

    Raises:
        RuntimeError: se reportlab non c'è da nessuna parte o il PDF non viene scritto.
    """
    if importlib.util.find_spec("reportlab") is not None:
        return crea_pdf(cartella, uscita)
    if python is None or not Path(python).is_file():
        raise RuntimeError(f"reportlab non c'è in questo Python e il Python per il PDF non esiste ({python}): "
                           "lancia report_pdf.py a mano con un Python che ha reportlab")
    comando = [str(python), str(Path(__file__).resolve()), str(Path(cartella).resolve()), "--uscita",
               str(Path(uscita).resolve())]
    esito = subprocess.run(comando, capture_output=True, text=True, timeout=ATTESA_S, check=False)
    if esito.returncode != 0 or not Path(uscita).is_file():
        coda = (esito.stderr or esito.stdout or "").strip().splitlines()[-3:]
        raise RuntimeError(f"PDF non scritto da {python} (uscita {esito.returncode}): {' | '.join(coda)}")
    return Path(uscita)


def _rl(modulo: str, *nomi: str) -> Tuple[Any, ...]:
    """Pezzi di reportlab.<modulo> (caricato solo qui: il resto della cartella GATEWAY non lo vuole)."""
    caricato = importlib.import_module(f"reportlab.{modulo}")
    return tuple(getattr(caricato, nome) for nome in nomi)


def _celle(righe: Sequence[str]) -> Tuple[Tuple[str, ...], ...]:
    """Le celle di una tabella Markdown, senza la riga |---| (una \\| resta dentro la cella)."""
    celle = []
    for riga in righe:
        pezzi = re.split(r"(?<!\\)\|", riga.strip().strip("|"))
        cella = tuple(p.strip().replace("\\|", "|") for p in pezzi)
        if not re.fullmatch(r"[-: ]*", "".join(cella)):
            celle.append(cella)
    return tuple(celle)


def _elenco(righe: Sequence[str], i: int) -> Tuple[Blocco, int]:
    primo = _VOCE.match(righe[i])
    rientro, numerato = len(primo.group(1)), primo.group(2).strip().endswith(".")
    voci = []
    while i < len(righe):
        voce = _VOCE.match(righe[i])
        if not voce or len(voce.group(1)) > rientro or voce.group(2).strip().endswith(".") != numerato:
            break
        testo, sotto = voce.group(3), []
        i += 1
        while i < len(righe) and righe[i].startswith(" ") and righe[i].strip():
            altra = _VOCE.match(righe[i])
            if altra is not None and len(altra.group(1)) <= rientro:
                break                                   # una voce dello stesso livello (elenco già rientrato)
            if altra is not None:
                sotto.append(altra.group(3))
            elif sotto:
                sotto[-1] += " " + righe[i].strip()
            else:
                testo += " " + righe[i].strip()
            i += 1
        voci.append((testo, *sotto))
    return Blocco("elenco", righe=tuple(voci), numerato=numerato), i


def _senza_titolo(testo: str) -> str:
    return re.sub(r"\A# .*\n", "", testo)


def _data_dal_nome(nome: str) -> Optional[str]:
    trovato = re.search(r"(\d{8})", nome)
    return trovato.group(1) if trovato else None


def _stili() -> Dict[str, Any]:
    (colors,), (ParagraphStyle,) = _rl("lib", "colors"), _rl("lib.styles", "ParagraphStyle")
    (pdfmetrics,), (TTFont,) = _rl("pdfbase", "pdfmetrics"), _rl("pdfbase.ttfonts", "TTFont")

    nomi = {"Arial": "arial.ttf", "Arial-Bold": "arialbd.ttf", "Arial-Italic": "ariali.ttf",
            "Arial-BoldItalic": "arialbi.ttf", "Mono": "consola.ttf"}
    if all((FONT / file).is_file() for file in nomi.values()):
        for nome, file in nomi.items():
            pdfmetrics.registerFont(TTFont(nome, str(FONT / file)))
        pdfmetrics.registerFontFamily("Arial", normal="Arial", bold="Arial-Bold", italic="Arial-Italic",
                                      boldItalic="Arial-BoldItalic")
        normale, grassetto = "Arial", "Arial-Bold"
    else:       # senza Arial le frecce non si vedono: meglio saperlo
        logger.warning("Font Arial non trovati in %s: uso Helvetica (frecce e simboli possono mancare)", FONT)
        normale, grassetto = "Helvetica", "Helvetica-Bold"
        pdfmetrics.registerFont(pdfmetrics.Font("Mono", "Courier", "WinAnsiEncoding"))     # per inline()
        nomi = {}
    blu, grigio = colors.HexColor("#1f3b5c"), colors.HexColor("#444444")
    return {
        "titolo": ParagraphStyle("titolo", fontName=grassetto, fontSize=19, leading=23, spaceAfter=4),
        "sottotitolo": ParagraphStyle("sottotitolo", fontName=normale, fontSize=10.5, leading=14, textColor=grigio,
                                      spaceAfter=12),
        "h1": ParagraphStyle("h1", fontName=grassetto, fontSize=14.5, leading=18, spaceBefore=8, spaceAfter=6,
                             textColor=blu, keepWithNext=1),
        "h2": ParagraphStyle("h2", fontName=grassetto, fontSize=11.5, leading=15, spaceBefore=8, spaceAfter=4,
                             textColor=blu, keepWithNext=1),
        "h3": ParagraphStyle("h3", fontName=grassetto, fontSize=10, leading=13, spaceBefore=6, spaceAfter=3,
                             keepWithNext=1),
        "corpo": ParagraphStyle("corpo", fontName=normale, fontSize=9, leading=12, spaceAfter=4),
        "rientrato": ParagraphStyle("rientrato", fontName=normale, fontSize=9, leading=12, spaceAfter=4, leftIndent=18),
        "corpo_unito": ParagraphStyle("corpo_unito", fontName=normale, fontSize=9, leading=12, spaceAfter=4,
                                      keepWithNext=1),
        "rientrato_unito": ParagraphStyle("rientrato_unito", fontName=normale, fontSize=9, leading=12, spaceAfter=4,
                                          leftIndent=18, keepWithNext=1),
        "didascalia": ParagraphStyle("didascalia", fontName=normale, fontSize=8, leading=10, textColor=grigio,
                                     spaceAfter=8),
        "cella": ParagraphStyle("cella", fontName=normale, fontSize=7.3, leading=8.6),
        "cella_testa": ParagraphStyle("cella_testa", fontName=grassetto, fontSize=7.3, leading=8.6,
                                      textColor=colors.white),
        "codice": ParagraphStyle("codice", fontName="Mono" if nomi else "Courier", fontSize=7.5, leading=9.5,
                                 leftIndent=6, backColor=colors.HexColor("#f3f3f3"), borderPadding=4, spaceAfter=6),
    }


def _flowable(testo: str, cartella: Path, stili: Dict[str, Any], larghezza: float, livelli: int = 0) -> List[Any]:
    """I blocchi del Markdown come oggetti di reportlab ("##" → h1, "###" → h2, "####" → h3).

    livelli: 1 per le appendici, che hanno il loro titolo "#": allora "#" → h1, "##" → h2, "###" → h3.
    """
    (cm,) = _rl("lib.units", "cm")
    Image, KeepTogether, ListFlowable, ListItem, Paragraph, Preformatted, Spacer = _rl(
        "platypus", "Image", "KeepTogether", "ListFlowable", "ListItem", "Paragraph", "Preformatted", "Spacer")

    storia: List[Any] = []
    for blocco in blocchi(testo):
        if blocco.tipo == "titolo":
            storia.append(Paragraph(inline(blocco.testo), stili[f"h{min(max(blocco.livello - 1 + livelli, 1), 3)}"]))
        elif blocco.tipo == "codice":
            codice = blocco.testo
            for prima, dopo in _SOSTITUZIONI_CODICE:
                codice = codice.replace(prima, dopo)
            storia.append(Preformatted(codice, stili["codice"]))
        elif blocco.tipo == "immagine":
            percorso = Path(cartella) / blocco.testo
            if not percorso.is_file():
                storia.append(Paragraph(f"(immagine mancante: {inline(blocco.testo)})", stili["didascalia"]))
                continue
            figura = Image(str(percorso))
            scala = min(larghezza / figura.imageWidth, 20 * cm / figura.imageHeight)
            figura.drawWidth, figura.drawHeight = figura.imageWidth * scala, figura.imageHeight * scala
            storia.append(KeepTogether([figura, Spacer(1, 3),
                                        Paragraph(inline(blocco.righe[0][0]), stili["didascalia"])]))
        elif blocco.tipo == "tabella":
            storia += [_tabella(blocco.righe, stili, larghezza), Spacer(1, 6)]
        elif blocco.tipo == "elenco":
            voci = []
            for testo_voce, *sotto in blocco.righe:
                contenuto: List[Any] = [Paragraph(inline(testo_voce), stili["corpo"])]
                if sotto:
                    contenuto.append(ListFlowable([ListItem(Paragraph(inline(s), stili["corpo"])) for s in sotto],
                                                  bulletType="bullet", start="–", leftIndent=12,
                                                  bulletFontName=stili["corpo"].fontName, bulletFontSize=8.5))
                voci.append(ListItem(contenuto))
            storia += [ListFlowable(voci, bulletType="1" if blocco.numerato else "bullet",
                                    start="1" if blocco.numerato else "•", leftIndent=14,
                                    bulletFontName=stili["corpo"].fontName, bulletFontSize=8.5), Spacer(1, 4)]
        else:
            stile = stili["rientrato" if blocco.livello >= 2 else "corpo"]
            if blocco.testo.rstrip().endswith(":"):     # introduce quello che segue (una tabella): restano insieme
                stile = stili["rientrato_unito" if blocco.livello >= 2 else "corpo_unito"]
            storia.append(Paragraph(inline(blocco.testo), stile))
    return storia


def _tabella(celle: Sequence[Sequence[str]], stili: Dict[str, Any], larghezza: float) -> Any:
    (colors,), (pdfmetrics,) = _rl("lib", "colors"), _rl("pdfbase", "pdfmetrics")
    Paragraph, Table, TableStyle = _rl("platypus", "Paragraph", "Table", "TableStyle")

    n = max(len(riga) for riga in celle)
    dati = [[Paragraph(inline(c), stili["cella_testa" if i == 0 else "cella"]) for c in riga] + [""] * (n - len(riga))
            for i, riga in enumerate(celle)]
    font = stili["cella_testa"].fontName
    minimi, pesi = [], []
    for j in range(n):          # ogni colonna larga almeno quanto la sua parola più lunga
        colonna = [re.sub(r"[*`]", "", riga[j]) for riga in celle if j < len(riga)]
        parole = [p for c in colonna for p in c.split()] or [""]
        minimi.append(max(pdfmetrics.stringWidth(p, font, 7.3) for p in parole) + 7)
        pesi.append(min(max(len(c) for c in colonna), 70) or 1)
    resto = larghezza - sum(minimi)
    larghezze = ([larghezza * m / sum(minimi) for m in minimi] if resto <= 0
                 else [m + resto * p / sum(pesi) for m, p in zip(minimi, pesi)])
    tabella = Table(dati, colWidths=larghezze, repeatRows=1)
    tabella.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3b5c")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#eef2f7")]),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#b8c2cc")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 1.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
    ]))
    return tabella


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Punto di ingresso da riga di comando."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    parser = argparse.ArgumentParser(description="Il report delle misure con netem in PDF (serve reportlab)")
    parser.add_argument("cartella", type=Path, help="la cartella scritta da report_netem.py")
    parser.add_argument("--uscita", type=Path, help="il PDF da scrivere (default: report_netem_<data>.pdf nella "
                                                     "cartella)")
    args = parser.parse_args(argv)
    try:
        uscita = args.uscita or args.cartella / f"report_netem_{testi_del_report(args.cartella)['data'] or 'senza_data'}.pdf"
        logger.info("PDF scritto: %s", crea_pdf(args.cartella, uscita))
    except ImportError as errore:
        logger.error("Serve reportlab (%s): usa il Python di anaconda, %s", errore, PYTHON_PDF)
        return 1
    except (OSError, ValueError) as errore:
        logger.error("PDF non scritto: %s", errore)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
