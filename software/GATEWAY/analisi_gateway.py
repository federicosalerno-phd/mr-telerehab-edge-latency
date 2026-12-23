"""
ANALISI_GATEWAY.PY - Tempi della catena dalle catture del gateway
=================================================================
Legge le due catture fatte sul gateway con cattura_gateway.sh (una per scheda)
e, se c'è, la cartella delle misure del PC paziente. Scrive in
misure/<prova>_gateway_<data_ora>/:

    gateway_frame.csv     una riga per FRAME: t1 ... t11 e i tempi calcolati (vedi abbina.py)
    gateway_giudizi.csv   una riga per GIUDIZIO: t1 ... t12
    gateway_ping.csv      una riga per PING: passaggi dal gateway e scarti tra gli orologi
    gateway_messaggi.csv  una riga per ogni messaggio visto, di qualsiasi tipo
    run_info.json         file letti (con impronta SHA-256), contatori e riepilogo (tempi e jitter)

Usa solo la libreria standard di Python: gira sul server, sul PC paziente o
sul gateway stesso.

Esempi:
    python analisi_gateway.py --catture catture/lab_normale_gateway_20261022_101500 --paziente "../PC PAZIENTE/misure/lab_normale_paziente_20261022_101503"
    python analisi_gateway.py --lato-paziente eno1.pcap --lato-server ens1.pcap --nome-prova prova_breve
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import logging
import platform
import re
import socket
import sys
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple, Union

from abbina import (
    COLONNE_FRAME, COLONNE_GIUDIZI, COLONNE_MESSAGGI, COLONNE_PING, FILE_MESSAGGI_PAZIENTE, FILE_PING_PAZIENTE,
    Abbinamento, Riga, abbina, colonna, conteggi, jitter, leggi_arrivi_paziente, righe_frame, righe_giudizi,
    righe_messaggi, righe_ping, scarti_orologi, serie, statistiche,
)
from flussi_tcp import TabellaFlussi
from leggi_pcap import Cattura, ErroreCattura
from pacchetti_tcp import LettoreTcp
from websocket_pl import NOMI_TIPI, ContatoriLettura, MessaggioVisto, leggi_messaggi

logger = logging.getLogger("gateway")

CARTELLA_BASE = Path(__file__).resolve().parent
PORTA_PREDEFINITA = 8765            # app: FRAME, MANO, GIUDIZIO (e i PING fino al 03/11)
PORTA_OROLOGIO = 8766               # dal 04/11: i PING degli orologi su una connessione a parte, fuori da netem
FILE_FRAME = "gateway_frame.csv"
FILE_GIUDIZI = "gateway_giudizi.csv"
FILE_PING = "gateway_ping.csv"
FILE_MESSAGGI = "gateway_messaggi.csv"
_NOME_VALIDO = re.compile(r"[A-Za-z0-9_-]{1,64}")
NOME_CARTELLA_CATTURE = re.compile(r"([A-Za-z0-9_-]{1,64})_gateway_(\d{8})_(\d{6})")   # nome, data, ora
_BLOCCO_IMPRONTA = 1 << 20


@dataclass(frozen=True)
class ConfigAnalisi:
    """Cosa analizzare e dove scrivere i risultati.

    Attributes:
        lato_paziente: cattura della scheda verso il PC paziente (eno1).
        lato_server: cattura della scheda verso il server IA (ens1).
        cartella_paziente: cartella di una prova del PC paziente (per t11, t12 e t_d), facoltativa.
        porta: porta dell'app sul server IA (per capire il verso dei messaggi).
        nome_prova: etichetta della prova (finisce nel nome della cartella).
        cartella_misure: dove creare la cartella dei risultati.
        porta_orologio: porta della connessione dei PING degli orologi sul server IA, letta insieme
            a quella dell'app (None = solo la porta dell'app). Le catture vecchie, con la sola 8765,
            danno gli stessi risultati.
    """

    lato_paziente: Path
    lato_server: Path
    cartella_paziente: Optional[Path] = None
    porta: int = PORTA_PREDEFINITA
    nome_prova: str = "prova"
    cartella_misure: Path = CARTELLA_BASE / "misure"
    porta_orologio: Optional[int] = PORTA_OROLOGIO

    @property
    def porte(self) -> Tuple[int, ...]:
        """Le porte del server IA da leggere: l'app e, se c'è, quella degli orologi."""
        return porte_server(self.porta, self.porta_orologio)

    def __post_init__(self) -> None:
        """Controlla i valori prima di leggere file grandi."""
        for nome in ("lato_paziente", "lato_server"):
            if not Path(getattr(self, nome)).is_file():
                raise ValueError(f"{nome}: file non trovato: {getattr(self, nome)}")
        if self.cartella_paziente is not None:
            for nome_file in (FILE_MESSAGGI_PAZIENTE, FILE_PING_PAZIENTE):
                if not (Path(self.cartella_paziente) / nome_file).is_file():
                    raise ValueError(f"nella cartella del PC paziente '{self.cartella_paziente}' manca {nome_file}")
        if not 1 <= self.porta <= 65535:
            raise ValueError(f"porta non valida: {self.porta}")
        if self.porta_orologio is not None and not 1 <= self.porta_orologio <= 65535:
            raise ValueError(f"porta degli orologi non valida: {self.porta_orologio}")
        if _NOME_VALIDO.fullmatch(self.nome_prova) is None:
            raise ValueError("nome_prova: da 1 a 64 caratteri tra lettere, numeri, '_' e '-'")


@dataclass
class LatoLetto:
    """I messaggi visti su una scheda, con i dati della cattura."""

    messaggi: List[MessaggioVisto]
    info: Dict[str, Any]


def porte_server(porta: int, porta_orologio: Optional[int] = None) -> Tuple[int, ...]:
    """(app,) oppure (app, orologi): le porte del server IA da leggere nelle catture."""
    return (porta,) if porta_orologio is None or porta_orologio == porta else (porta, porta_orologio)


def leggi_lato(percorso: Path, porte: Union[int, Iterable[int]]) -> LatoLetto:
    """Cattura di una scheda → messaggi PL con il loro orario di passaggio.

    Args:
        percorso: la cattura.
        porte: la porta del server IA, o le sue porte (app e orologi). Ogni connessione si legge da
            sola: il verso di un messaggio lo dice la porta di destinazione (una del server = va al server).

    Raises:
        ErroreCattura: se il file non è una cattura leggibile.
    """
    del_server = frozenset([porte] if isinstance(porte, int) else porte)
    cattura = Cattura(percorso)
    lettore = LettoreTcp(del_server)
    pacchetti = 0
    primo_ns: Optional[int] = None
    ultimo_ns: Optional[int] = None
    segmenti = []
    for pacchetto in cattura.pacchetti():
        pacchetti += 1
        primo_ns = pacchetto.tempo_ns if primo_ns is None else min(primo_ns, pacchetto.tempo_ns)
        ultimo_ns = pacchetto.tempo_ns if ultimo_ns is None else max(ultimo_ns, pacchetto.tempo_ns)
        segmento = lettore.segmento(pacchetto)
        if segmento is not None:
            segmenti.append(segmento)
    tabella = TabellaFlussi()
    tabella.aggiungi_tutti(segmenti)
    contatori = ContatoriLettura()
    messaggi: List[MessaggioVisto] = []
    per_porta: Dict[str, Counter] = {}
    for flusso in tabella.flussi:
        if not flusso.vuoto:
            al_server = flusso.verso.porta_destinazione in del_server
            letti = leggi_messaggi(flusso, al_server, contatori)
            porta_server = flusso.verso.porta_destinazione if al_server else flusso.verso.porta_sorgente
            per_porta.setdefault(str(porta_server), Counter()).update(NOMI_TIPI[m.tipo] for m in letti)
            messaggi.extend(letti)
    info = {
        "file": str(percorso), "byte": Path(percorso).stat().st_size, "sha256": _impronta(Path(percorso)),
        **cattura.info(),
        "pacchetti": pacchetti, "primo_pacchetto_ns": primo_ns, "ultimo_pacchetto_ns": ultimo_ns,
        "segmenti_tcp": len(segmenti), "segmenti_tagliati": lettore.troncati,
        "pacchetti_scartati": dict(lettore.scartati), "versi_tcp": len(tabella.flussi),
        "versi_a_u": tabella.versi_a_u(), "pacchetti_ripetuti": sum(f.ripetuti for f in tabella.flussi),
        "lettura": asdict(contatori), "messaggi": len(messaggi),
        # porta del server → messaggi per tipo: dice su quale connessione viaggiavano i PING (8765 o 8766)
        "messaggi_per_porta": {porta: dict(sorted(tipi.items())) for porta, tipi in sorted(per_porta.items())},
    }
    return LatoLetto(messaggi, info)


def avvisi(paziente: LatoLetto, server: LatoLetto, riepilogo: Dict[str, Any]) -> List[str]:
    """I segni che la prova non è andata come doveva: vanno letti prima dei numeri."""
    elenco = []
    for nome, lato in (("lato paziente", paziente), ("lato server", server)):
        info = lato.info
        if info["versi_a_u"]:
            elenco.append(f"{nome}: lo stesso traffico entra ed esce da questa scheda (traffico a U: "
                          f"{'; '.join(info['versi_a_u'])}). L'altra scheda non lo vede e i tempi non valgono: "
                          "controllare arp_ignore/arp_announce e le rotte, poi ripetere la prova")
        if info["messaggi"] == 0:
            elenco.append(f"{nome}: nessun messaggio trovato. Cattura della scheda giusta? Il traffico passa "
                          "dal gateway? Porta giusta (--porta)?")
        if info["segmenti_tagliati"]:
            elenco.append(f"{nome}: {info['segmenti_tagliati']} pacchetti tagliati dalla cattura: usare tcpdump -s 0")
        if info["file_troncato"]:
            elenco.append(f"{nome}: il file finisce a metà di un pacchetto (cattura fermata di colpo?)")
        if info["lettura"]["compressi"]:
            elenco.append(f"{nome}: {info['lettura']['compressi']} messaggi compressi: server o PC hanno la "
                          "compressione del WebSocket accesa")
    for nome, numeri in riepilogo["messaggi"].items():
        visti = max(numeri["visti_in_entrata"], numeri["visti_in_uscita"])
        if visti and numeri["abbinati"] < 0.9 * visti:
            elenco.append(f"{nome.upper()}: solo {numeri['abbinati']} abbinati su {visti} visti. Parte del traffico "
                          "non passa da tutte e due le schede, o una cattura è partita tardi")
    for chiave in ("gateway_andata_us", "gateway_ritorno_mano_us", "gateway_ritorno_giudizio_us"):
        mediana = riepilogo["tempi_us"][chiave]["mediana"]
        if mediana is not None and mediana < 0:
            elenco.append(f"{chiave}: mediana negativa ({mediana} µs). Lato paziente e lato server sono scambiati?")
    if riepilogo["doppioni"]:
        elenco.append(f"{riepilogo['doppioni']} messaggi visti due volte dalla stessa scheda")
    return elenco


def analizza(cfg: ConfigAnalisi) -> Path:
    """Legge le catture, abbina i messaggi, scrive tabelle e riepilogo.

    Returns:
        La cartella con i risultati.
    """
    logger.info("Lettura del lato paziente: %s", cfg.lato_paziente)
    paziente = leggi_lato(cfg.lato_paziente, cfg.porte)
    logger.info("Lettura del lato server: %s", cfg.lato_server)
    server = leggi_lato(cfg.lato_server, cfg.porte)
    abb = abbina(paziente.messaggi, server.messaggi)
    arrivi = leggi_arrivi_paziente(cfg.cartella_paziente) if cfg.cartella_paziente is not None else None
    tabelle = {
        FILE_FRAME: (COLONNE_FRAME, righe_frame(abb, arrivi)),
        FILE_GIUDIZI: (COLONNE_GIUDIZI, righe_giudizi(abb, arrivi)),
        FILE_PING: (COLONNE_PING, righe_ping(abb, arrivi)),
        FILE_MESSAGGI: (COLONNE_MESSAGGI, righe_messaggi(abb)),
    }
    riepilogo = _riepilogo(abb, tabelle[FILE_FRAME][1], tabelle[FILE_GIUDIZI][1], tabelle[FILE_PING][1])
    riepilogo["avvisi"] = avvisi(paziente, server, riepilogo)
    cartella = nuova_cartella(cfg.cartella_misure, f"{cfg.nome_prova}_gateway")
    for nome_file, (colonne, righe) in tabelle.items():
        with (cartella / nome_file).open("w", newline="", encoding="utf-8") as file:
            scrittore = csv.DictWriter(file, fieldnames=list(colonne))
            scrittore.writeheader()
            scrittore.writerows(righe)
    info = {
        "ruolo": "gateway",
        "config": {nome: str(valore) if isinstance(valore, Path) else valore for nome, valore in asdict(cfg).items()},
        "ambiente": {"computer": socket.gethostname(), "sistema": platform.platform(),
                     "python": platform.python_version()},
        "catture": {"lato_paziente": paziente.info, "lato_server": server.info},
        "righe_registrate": {nome: len(righe) for nome, (_, righe) in tabelle.items()},
        "riepilogo": riepilogo,
    }
    (cartella / "run_info.json").write_text(json.dumps(info, indent=2, ensure_ascii=False, default=str),
                                            encoding="utf-8")
    stampa_riepilogo(riepilogo, cartella)
    return cartella


def _riepilogo(abb: Abbinamento, frame: Sequence[Riga], giudizi: Sequence[Riga], ping: Sequence[Riga]) -> Dict[str, Any]:
    # nome nel riepilogo → (tabella, colonna). I tempi a un orologio hanno statistiche e jitter (con il PDV);
    # i tratti in un solo verso solo il jitter, perché i loro valori contengono lo scarto tra due orologi;
    # i PING solo le statistiche (sono pochi e lontani tra loro).
    tempi = {
        "gateway_andata_us": (frame, "gateway_andata_us"),
        "gateway_ritorno_mano_us": (frame, "gateway_ritorno_us"),
        "gateway_ritorno_giudizio_us": (giudizi, "gateway_ritorno_us"),
        "server_mano_us": (frame, "server_us"),
        "server_giudizio_us": (giudizi, "server_us"),
        "rete_lato_paziente_mano_us": (frame, "rete_lato_paziente_us"),
        "rete_lato_server_mano_us": (frame, "rete_lato_server_us"),
        "rete_lato_paziente_giudizio_us": (giudizi, "rete_lato_paziente_us"),
        "rete_lato_server_giudizio_us": (giudizi, "rete_lato_server_us"),
        "totale_mano_us": (frame, "totale_us"),
        "totale_giudizio_us": (giudizi, "totale_us"),
        "durata_passaggio_frame_us": (frame, "durata_passaggio_us"),
    }
    tempi_ping = {
        "ping_gateway_andata_us": (ping, "gateway_andata_us"),
        "ping_gateway_ritorno_us": (ping, "gateway_ritorno_us"),
    }
    tratti = {
        "tratto_pc_gateway_us": (frame, "tratto_pc_gateway_us"),
        "tratto_gateway_server_us": (frame, "tratto_gateway_server_us"),
        "tratto_server_gateway_mano_us": (frame, "tratto_server_gateway_us"),
        "tratto_gateway_pc_mano_us": (frame, "tratto_gateway_pc_us"),
        "tratto_server_gateway_giudizio_us": (giudizi, "tratto_server_gateway_us"),
        "tratto_gateway_pc_giudizio_us": (giudizi, "tratto_gateway_pc_us"),
    }
    # Nella tabella dei frame le coppie valgono solo tra frame_id consecutivi; tra i GIUDIZI, tra due consecutivi
    variazioni = {nome: jitter(serie(righe, col, solo_consecutivi=righe is frame))
                  for nome, (righe, col) in tempi.items()}
    variazioni.update({nome: jitter(serie(righe, col, solo_consecutivi=righe is frame), con_pdv=False)
                       for nome, (righe, col) in tratti.items()})
    return {
        "messaggi": conteggi(abb),
        "doppioni": abb.doppioni,
        "arrivi_dal_pc_paziente": {"t11": len(colonna(frame, "t11_ns")), "t12": len(colonna(giudizi, "t12_ns")),
                                   "t_d": len(colonna(ping, "t_d_ns"))},
        "orologi": scarti_orologi(ping),
        "tempi_us": {nome: statistiche(colonna(righe, col)) for nome, (righe, col) in {**tempi, **tempi_ping}.items()},
        "jitter_us": variazioni,
    }


def stampa_riepilogo(riepilogo: Dict[str, Any], cartella: Path) -> None:
    """Scrive nel terminale i numeri principali (mediana e 95° percentile, in ms)."""
    tempi = riepilogo["tempi_us"]

    def ms(nome: str) -> str:
        valori = tempi[nome]
        if valori["mediana"] is None:
            return "     n/d      n/d"
        return f"{valori['mediana'] / 1000:8.3f} {valori['p95'] / 1000:8.3f}"

    for nome, numeri in riepilogo["messaggi"].items():
        logger.info("%-8s visti in entrata %5d, in uscita %5d, abbinati %5d, incompleti %d, con ripetizioni %d",
                    nome.upper(), numeri["visti_in_entrata"], numeri["visti_in_uscita"], numeri["abbinati"],
                    numeri["incompleti"], numeri["con_ripetizioni"])
    logger.info("%-46s %8s %8s   (ms)", "", "mediana", "p95")
    for etichetta, chiave in (
        ("gateway, andata FRAME (t3 - t2)", "gateway_andata_us"),
        ("gateway, ritorno MANO (t9 - t7)", "gateway_ritorno_mano_us"),
        ("gateway, ritorno GIUDIZIO (t10 - t8)", "gateway_ritorno_giudizio_us"),
        ("server, MANO (t5 - t4)", "server_mano_us"),
        ("rete lato paziente, andata+ritorno (MANO)", "rete_lato_paziente_mano_us"),
        ("rete lato server, andata+ritorno (MANO)", "rete_lato_server_mano_us"),
        ("totale MANO (t11 - t1)", "totale_mano_us"),
        ("totale GIUDIZIO (t12 - t1)", "totale_giudizio_us"),
        ("passaggio di un FRAME dal lato paziente", "durata_passaggio_frame_us"),
    ):
        logger.info("%-46s %s", etichetta, ms(chiave))
    variazioni = riepilogo["jitter_us"]
    logger.info("%-46s %8s %8s   (ms, tra frame vicini)", "jitter", "medio", "p95")
    for etichetta, chiave in (
        ("verso il server: PC -> gateway (t2 - t1)", "tratto_pc_gateway_us"),
        ("gateway, andata FRAME (t3 - t2)", "gateway_andata_us"),
        ("verso il server: gateway -> server (t4 - t3)", "tratto_gateway_server_us"),
        ("server, MANO (t5 - t4)", "server_mano_us"),
        ("verso il paziente: server -> gateway (t7 - t5)", "tratto_server_gateway_mano_us"),
        ("gateway, ritorno MANO (t9 - t7)", "gateway_ritorno_mano_us"),
        ("verso il paziente: gateway -> PC (t11 - t9)", "tratto_gateway_pc_mano_us"),
        ("totale MANO (t11 - t1)", "totale_mano_us"),
    ):
        valori = variazioni[chiave]
        testo = ("     n/d      n/d" if valori["jitter_medio"] is None
                 else f"{valori['jitter_medio'] / 1000:8.3f} {valori['jitter_p95'] / 1000:8.3f}")
        logger.info("%-46s %s", etichetta, testo)
    orologi = riepilogo["orologi"]
    for coppia, testo in (("gateway_pc", "gateway - PC paziente"), ("server_gateway", "server - gateway")):
        scarto = orologi[f"scarto_{coppia}_us"]
        if scarto is not None:
            logger.info("scarto orologi %-24s %10.3f ms  (± %.3f ms, dai PING più veloci)", testo, scarto / 1000,
                        orologi[f"incertezza_{coppia}_us"] / 1000)
    for avviso in riepilogo.get("avvisi", []):
        logger.warning("ATTENZIONE - %s", avviso)
    logger.info("Risultati salvati in %s", cartella)


def _impronta(percorso: Path) -> str:
    """SHA-256 del file: dice con certezza quale cattura è stata analizzata."""
    impronta = hashlib.sha256()
    with percorso.open("rb") as file:
        for blocco in iter(lambda: file.read(_BLOCCO_IMPRONTA), b""):
            impronta.update(blocco)
    return impronta.hexdigest()


def nuova_cartella(base: Path, nome: str) -> Path:
    """Crea <base>/<nome>_<AAAAMMGG_HHMMSS> senza mai sovrascrivere."""
    stampa = datetime.now().strftime("%Y%m%d_%H%M%S")
    for tentativo in range(100):
        suffisso = "" if tentativo == 0 else f"_{tentativo}"
        cartella = Path(base) / f"{nome}_{stampa}{suffisso}"
        try:
            cartella.mkdir(parents=True, exist_ok=False)
            return cartella
        except FileExistsError:
            continue
    raise RuntimeError(f"Impossibile creare una cartella dei risultati in {base}")


def trova_cattura(cartella: Path, lato: str) -> Path:
    """L'unico file lato_<lato>*.pcap / .pcapng nella cartella delle catture."""
    trovati = sorted(p for p in Path(cartella).glob(f"lato_{lato}*") if p.suffix in (".pcap", ".pcapng"))
    if len(trovati) != 1:
        raise ValueError(f"in {cartella} serve esattamente un file lato_{lato}*.pcap (trovati: {len(trovati)})")
    return trovati[0]


def da_riga_di_comando(argv: Optional[Sequence[str]] = None) -> ConfigAnalisi:
    """Legge i parametri dalla riga di comando."""
    parser = argparse.ArgumentParser(description="Tempi della catena (t2, t3, t7-t10) dalle catture del gateway")
    parser.add_argument("--catture", type=Path,
                        help="cartella creata da cattura_gateway.sh (dentro: lato_paziente_*.pcap e lato_server_*.pcap)")
    parser.add_argument("--lato-paziente", type=Path, help="cattura della scheda verso il PC paziente (eno1)")
    parser.add_argument("--lato-server", type=Path, help="cattura della scheda verso il server IA (ens1)")
    parser.add_argument("--paziente", type=Path,
                        help="cartella di misure del PC paziente della stessa prova (per t11, t12 e t_d)")
    parser.add_argument("--porta", type=int, default=PORTA_PREDEFINITA,
                        help="porta dell'app sul server (default: %(default)s)")
    parser.add_argument("--porta-orologio", type=int, default=PORTA_OROLOGIO,
                        help="porta dei PING degli orologi sul server, letta insieme a --porta; 0 = solo --porta "
                             "(default: %(default)s)")
    parser.add_argument("--nome-prova", help="etichetta (default: dal nome della cartella delle catture)")
    parser.add_argument("--cartella-misure", type=Path, default=CARTELLA_BASE / "misure")
    args = parser.parse_args(argv)
    try:
        if args.catture is not None:
            lato_paziente = args.lato_paziente or trova_cattura(args.catture, "paziente")
            lato_server = args.lato_server or trova_cattura(args.catture, "server")
            trovato = NOME_CARTELLA_CATTURE.fullmatch(Path(args.catture).name)
            nome = args.nome_prova or (trovato.group(1) if trovato else "prova")
        elif args.lato_paziente is not None and args.lato_server is not None:
            lato_paziente, lato_server, nome = args.lato_paziente, args.lato_server, args.nome_prova or "prova"
        else:
            raise ValueError("servono --catture oppure --lato-paziente e --lato-server")
        return ConfigAnalisi(lato_paziente, lato_server, args.paziente, args.porta, nome, args.cartella_misure,
                             args.porta_orologio or None)
    except ValueError as errore:
        parser.error(str(errore))
        raise  # parser.error esce dal programma: qui non si arriva mai


def main() -> None:
    """Punto di ingresso da riga di comando."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    cfg = da_riga_di_comando()
    try:
        analizza(cfg)
    except (ErroreCattura, OSError, KeyError, ValueError) as errore:
        logger.error("Analisi non riuscita: %s", errore)
        sys.exit(1)


if __name__ == "__main__":
    main()
