"""
APPENDICE_RETI.PY - Reti, subnet e percorsi delle prove senza GW, come appendice del report
==========================================================================================
Nelle prove senza GW (Wi-Fi, hotspot del telefono, dal 06/11 sempre con Tailscale) il PC paziente cambia rete e indirizzo a ogni
blocco. Per capire i numeri servono tre cose che il report delle catture non vede:

1. le "fotografie" della rete fatte sul PC paziente con il comando `Rete` della procedura (misure\\rete_<nome>.txt,
   scritte da Tee-Object di PowerShell 5.1, quindi in UTF-16): indirizzo, prefisso (subnet) e gateway di ogni
   scheda, se Tailscale arriva al server diretto o passando da un ripetitore (DERP), i tempi di `tailscale ping`,
   da quale scheda e indirizzo parte la connessione all'app, il percorso (tracert);
2. da quale indirizzo il server ha visto arrivare ogni prova (run_info.json del server IA: "paziente"; per SRT
   l'app arriva dal ponte locale, 127.0.0.1, e l'indirizzo vero è nel ponte_info.json del ponte server: "da");
3. l'abbinamento tra le cartelle del server e le prove del PC, per ora di inizio (entro TOLLERANZA_S: gli orologi
   di PC paziente e server fuori dal lab possono essere sfasati di qualche decimo di secondo).

Scrive appendice_reti.md nella cartella del report (report_pdf.py lo mette in fondo al PDF).

Uso (dalla cartella GATEWAY):
    ..\\rete6g\\venv\\Scripts\\python.exe appendice_reti.py --data 20261106 --zbook ..\\temp\\zbook_20261106_misure
        --server "..\\SERVER IA GPU\\misure" --ponte "..\\PONTE SRT\\misure" --uscita <cartella del report>
Uscita: 0 = appendice scritta, 1 = niente da scrivere, 2 = parametri sbagliati (argparse).
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

logger = logging.getLogger("reti")

FILE_APPENDICE = "appendice_reti.md"
TOLLERANZA_S = 10.0
_TESTA = re.compile(r"^=== (\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})\s+(\S+)\s+server\s+(\S+)")
_IP = r"\d{1,3}(?:\.\d{1,3}){3}"
# una scheda può avere più indirizzi, prefissi e gateway (Rete li unisce con uno spazio): si prendono tutti
_SCHEDA = re.compile(rf"^(.+?)\s+((?:{_IP} ?)+?)\s+((?:\d{{1,2}} ?)+?)(?:\s+((?:{_IP} ?)+))?\s*$")
_FINE = r"(\[?[0-9a-fA-F:.]+\]?:\d+)"          # IPv4:porta o [IPv6]:porta
_PONG = re.compile(rf"pong from \S+ \([0-9a-fA-F:.]+\) via (DERP\((\w+)\)|{_FINE[1:-1]}) in (\d+(?:\.\d+)?)ms")
_PEER = re.compile(rf"active;\s*(direct {_FINE}|relay \"(\w+)\")")
_WIFI_NEGATO = re.compile(r"WlanQueryInterface|errore 5\b")
_CAMPO = re.compile(r"^(SourceAddress|InterfaceAlias|TcpTestSucceeded)\s*:\s*(\S.*)$")
_HOP = re.compile(r"^\s*(\d+)\s+((?:[<\d]+ ms|\*)\s+){3}(\[?[0-9a-fA-F:.]+\]?)\s*$")   # solo i salti con un indirizzo
_PC = re.compile(r"(?P<prova>[A-Za-z0-9_-]+)_paziente_(?P<data>\d{8})_(?P<ora>\d{6})")
_SERVER = re.compile(r".+_(?P<data>\d{8})_(?P<ora>\d{6})$")
_PONTE = re.compile(r"(?P<prova>[A-Za-z0-9_-]+)_ponte_server_(?P<data>\d{8})_(?P<ora>\d{6})")


@dataclass
class Fotografia:
    """Una fotografia della rete (un blocco "=== ..." di un file rete_<nome>.txt)."""

    nome: str
    ora: str
    server: str
    schede: List[Tuple[str, str, str, str]] = field(default_factory=list)   # scheda, IPv4, prefisso, gateway
    percorso_tailscale: str = ""                     # "diretto 1.2.3.4:41641" o "ripetitore DERP nue"
    ping_ms: List[float] = field(default_factory=list)
    uscita: Dict[str, str] = field(default_factory=dict)                    # da Test-NetConnection
    salti: int = 0
    wifi_negato: bool = False


def leggi_testo(percorso: Path) -> str:
    """Il testo di un file scritto da PowerShell: UTF-16 con BOM (Tee-Object 5.1), oppure UTF-8."""
    dati = Path(percorso).read_bytes()
    if dati[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return dati.decode("utf-16", errors="replace")      # un file copiato a metà non ferma tutto
    return dati.decode("utf-8-sig", errors="replace")


def leggi_fotografie(testo: str) -> List[Fotografia]:
    """Le fotografie contenute nel testo di un file rete_*.txt (uno o più blocchi "=== ...")."""
    foto: List[Fotografia] = []
    in_tabella = False
    for riga in testo.splitlines():
        testa = _TESTA.match(riga.strip())
        if testa:
            foto.append(Fotografia(nome=testa[2], ora=testa[1], server=testa[3]))
            in_tabella = False
            continue
        if not foto:
            continue
        f = foto[-1]
        pulita = riga.rstrip()
        if pulita.startswith("InterfaceAlias") and "Prefisso" in pulita:
            in_tabella = True
            continue
        if in_tabella:
            if pulita.startswith("-"):             # la riga dei trattini sotto le intestazioni
                continue
            if not pulita.strip():                 # la prima riga vuota dopo i trattini chiude la tabella
                in_tabella = False
                continue
            scheda = _SCHEDA.match(pulita)
            if scheda:
                f.schede.append((scheda[1].strip(), scheda[2].strip(), scheda[3].strip(), (scheda[4] or "").strip()))
            else:
                logger.warning("fotografia %s: riga della tabella delle schede non letta: %r", f.nome, pulita)
            continue
        if _WIFI_NEGATO.search(pulita):
            f.wifi_negato = True
        peer = _PEER.search(pulita)
        if peer and not f.percorso_tailscale:
            f.percorso_tailscale = f"diretto {peer[2]}" if peer[2] else f"ripetitore DERP {peer[3]}"
        for pong in _PONG.finditer(pulita):
            f.ping_ms.append(float(pong[3]))
            if pong[2]:
                f.percorso_tailscale = f"ripetitore DERP {pong[2]}"
            elif not f.percorso_tailscale.startswith("diretto"):
                f.percorso_tailscale = f"diretto {pong[1]}"
        campo = _CAMPO.match(pulita.strip())
        if campo:
            f.uscita[campo[1]] = campo[2].strip()
        salto = _HOP.match(pulita)
        if salto:
            f.salti = max(f.salti, int(salto[1]))
    return foto


def fotografie_del_giorno(cartella_zbook: Path, data: str) -> List[Fotografia]:
    """Le fotografie complete dei file rete_*.txt della cartella, del giorno data (AAAAMMGG), in ordine di ora.

    Quelle "veloci" (Rete ... -Veloce: solo il Wi-Fi) senza schede né ping si lasciano fuori.
    """
    giorno = f"{data[:4]}-{data[4:6]}-{data[6:]}"
    tutte: List[Fotografia] = []
    for file in sorted(Path(cartella_zbook).glob("rete_*.txt")):
        try:
            tutte += [f for f in leggi_fotografie(leggi_testo(file))
                      if f.ora.startswith(giorno) and (f.schede or f.ping_ms or f.uscita)]
        except (OSError, ValueError) as errore:
            logger.warning("%s illeggibile: %s", file, errore)
    return sorted(tutte, key=lambda f: f.ora)


def arrivi_al_server(cartella_zbook: Path, cartella_server: Path, cartella_ponte: Optional[Path],
                     data: str) -> List[Dict[str, str]]:
    """Per ogni prova del PC: da quale indirizzo l'ha vista il server (e, per SRT, il ponte server)."""
    sessioni = []
    for cartella in Path(cartella_server).glob(f"*_{data}_*"):
        nome = _SERVER.fullmatch(cartella.name)
        info = cartella / "run_info.json"
        if nome is None or nome["data"] != data or not info.is_file():
            continue
        try:
            paziente = json.loads(info.read_text(encoding="utf-8")).get("paziente", "")
        except (OSError, ValueError):
            continue
        sessioni.append((_secondi(nome["ora"]), str(paziente)))
    ponti: Dict[str, str] = {}
    if cartella_ponte is not None:
        for cartella in Path(cartella_ponte).glob(f"*_ponte_server_{data}_*"):
            nome = _PONTE.fullmatch(cartella.name)
            if nome and (cartella / "ponte_info.json").is_file():
                try:
                    ponti[nome["prova"]] = json.loads((cartella / "ponte_info.json").read_text(encoding="utf-8")).get("da", "")
                except (OSError, ValueError):
                    pass
    righe = []
    for cartella in sorted(Path(cartella_zbook).glob(f"*_paziente_{data}_*")):
        nome = _PC.fullmatch(cartella.name)
        if nome is None:
            continue
        inizio = _secondi(nome["ora"])
        vicina = min(sessioni, key=lambda s: abs(s[0] - inizio), default=None)
        visto = vicina[1] if vicina and abs(vicina[0] - inizio) <= TOLLERANZA_S else "—"
        righe.append({"prova": nome["prova"], "ora": f"{nome['ora'][:2]}:{nome['ora'][2:4]}:{nome['ora'][4:]}",
                      "server": _pulisci(visto), "ponte": ponti.get(nome["prova"], "")})
    return sorted(righe, key=lambda r: r["ora"])


def testo_appendice(foto: Sequence[Fotografia], arrivi: Sequence[Dict[str, str]]) -> str:
    """L'appendice in Markdown."""
    righe = [
        "# Appendice: reti, subnet e percorsi delle prove senza GW", "",
        "Fotografie della rete fatte sul PC paziente all'inizio di ogni blocco (comando `Rete` della procedura). "
        "**Diretto** vuol dire che Tailscale va dal PC paziente al server senza passare da un suo ripetitore (ma "
        "sempre attraverso la rete del Politecnico o dell'operatore e Internet); **ripetitore DERP** vuol dire che "
        "passa da un server di Tailscale, che porta i pacchetti dentro una connessione TCP. Con il ripetitore il "
        "video su SRT viaggia quindi dentro TCP: non è una prova di SRT su UDP, e i pacchetti che SRT vede mancare "
        "non sono perdite della rete d'accesso.", "",
    ]
    for f in foto:
        risposte = f"{len(f.ping_ms)} rispost{'a' if len(f.ping_ms) == 1 else 'e'}"
        ping = (f"{min(f.ping_ms):.0f}–{max(f.ping_ms):.0f} ms ({risposte})" if len(f.ping_ms) > 1
                else f"{f.ping_ms[0]:.0f} ms ({risposte})" if f.ping_ms else "—")
        righe += [f"## {f.nome} ({f.ora.replace('T', ' ')})", "",
                  f"- Tailscale verso il server: **{f.percorso_tailscale or 'non letto'}**; `tailscale ping`: {ping};",
                  f"- connessione all'app: dalla scheda {f.uscita.get('InterfaceAlias', '—')}, indirizzo "
                  f"{f.uscita.get('SourceAddress', '—')}, riuscita: {f.uscita.get('TcpTestSucceeded', '—')};",
                  f"- tracert verso {f.server}: {_salti(f.salti)} (dentro Tailscale il percorso vero non si vede);"]
        if f.wifi_negato:
            righe.append("- dati del Wi-Fi (rete, banda, segnale) non disponibili: Windows li dà solo con la "
                         "posizione attiva;")
        righe += ["", "| Scheda | IPv4 | Subnet | Gateway |", "|---|---|---|---|"]
        righe += [f"| {s} | {ip} | /{pref} | {gw or '—'} |" for s, ip, pref, gw in f.schede]
        righe.append("")
    if arrivi:
        righe += ["## Da dove il server ha visto arrivare ogni prova", "",
                  "Per le prove su SRT l'app arriva al server dal ponte locale (127.0.0.1): l'indirizzo del PC paziente "
                  "è quello visto dal ponte server.", "",
                  "| Prova | Ora (PC paziente) | Visto dal server IA | Visto dal ponte SRT del server |", "|---|---|---|---|"]
        righe += [f"| {a['prova']} | {a['ora']} | {a['server']} | {a['ponte'] or '—'} |" for a in arrivi]
    return "\n".join(righe) + "\n"


def scrivi_appendice(cartella_zbook: Path, cartella_server: Path, cartella_ponte: Optional[Path], data: str,
                     uscita: Path) -> Optional[Path]:
    """Scrive appendice_reti.md in uscita; None se non ci sono né fotografie né prove."""
    foto = fotografie_del_giorno(cartella_zbook, data)
    arrivi = arrivi_al_server(cartella_zbook, cartella_server, cartella_ponte, data)
    if not foto and not arrivi:
        return None
    uscita.mkdir(parents=True, exist_ok=True)
    percorso = uscita / FILE_APPENDICE
    percorso.write_text(testo_appendice(foto, arrivi), encoding="utf-8")
    return percorso


def _salti(n: int) -> str:
    return "nessun salto con risposta" if not n else f"{n} salt{'o' if n == 1 else 'i'} con risposta"


def _secondi(ora: str) -> float:
    t = datetime.strptime(ora, "%H%M%S")
    return t.hour * 3600 + t.minute * 60 + t.second


def _pulisci(indirizzo: str) -> str:
    """"('100.64.0.2', 40000)" → "100.64.0.2:40000"."""
    trovato = re.fullmatch(r"\('?([^',]+)'?,\s*(\d+)\)", indirizzo.strip())
    return f"{trovato[1]}:{trovato[2]}" if trovato else indirizzo


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Punto di ingresso da riga di comando."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    parser = argparse.ArgumentParser(description="Reti, subnet e percorsi delle prove senza GW, come appendice")
    parser.add_argument("--data", required=True, help="il giorno delle prove, AAAAMMGG")
    parser.add_argument("--zbook", type=Path, required=True, help="cartella con le prove del PC e i file rete_*.txt")
    parser.add_argument("--server", type=Path, required=True, help="cartella misure del server IA")
    parser.add_argument("--ponte", type=Path, help="cartella misure del ponte SRT del server")
    parser.add_argument("--uscita", type=Path, required=True, help="la cartella del report")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"\d{8}", args.data):
        parser.error("--data deve essere AAAAMMGG")
    percorso = scrivi_appendice(args.zbook, args.server, args.ponte, args.data, args.uscita)
    if percorso is None:
        logger.error("Niente da scrivere per il %s", args.data)
        return 1
    logger.info("Appendice scritta: %s", percorso)
    return 0


if __name__ == "__main__":
    sys.exit(main())
