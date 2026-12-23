"""
PERDITA_GATEWAY.PY - La perdita davvero applicata da netem, contata dalle catture del gateway
=============================================================================================
netem butta i pacchetti nella coda di uscita, prima del punto in cui tcpdump li registra. Quindi un
pacchetto dell'app che entra da una scheda del GW e non esce mai dall'altra l'ha buttato netem:

    verso il server: entra da eno1 (lato_paziente_eno1.pcap), esce da ens1 (lato_server_ens1.pcap)
    verso il PC:     entra da ens1, esce da eno1

Un pacchetto si riconosce dalla sua firma: IP sorgente e destinazione, porte, IP id, seq TCP (per UDP:
l'intestazione di SRT, vedi _ipv4) e lunghezza dei dati. Un pacchetto che TCP rimanda ha un altro IP id,
quindi è un pacchetto nuovo: l'originale buttato resta contato come buttato. Due pacchetti con la stessa
firma nella stessa cattura si segnalano nel log: renderebbero il conteggio sbagliato. Si contano a parte i pacchetti con dati e gli ACK puri (senza dati), e si
guarda quanto ci mette ogni pacchetto ad attraversare il GW. Contano solo i pacchetti entrati mentre la
cattura d'uscita registrava: tra il suo primo e il suo ultimo pacchetto, spostati indietro di un margine
(l'attraversamento più lungo visto + 10 ms), perché un pacchetto entrato proprio alla fine può essere ancora
nella coda di netem.

- conta_perdita(): una prova, per porta e per verso (scheda d'uscita);
- somma_conti(): le prove di uno scenario messe insieme;
- esito_perdita(): la perdita contata è quella impostata? Con p impostata e n pacchetti netem ne butta in
  media n·p, con deviazione standard √(n·p·(1−p)): va bene entro 3 deviazioni standard + 1 pacchetto.
  Con le perdite a raffica (dal 10/11) la varianza si moltiplica per il fattore del modello di
  Gilbert-Elliott (netem_gateway.fattore_varianza_raffica). Senza perdita impostata non deve sparire
  nessun pacchetto. Con la banda limitata netem butta anche i pacchetti che trovano la coda piena: se ne
  sparisce più del previsto l'esito è ESITO_CODA, non un errore della perdita;
- spiega_controlli(): negli scenari con perdita, se il giro PC ↔ GW è cresciuto e la perdita applicata è
  quella impostata, "da controllare" diventa ESITO_TCP: non è un errore di misura, è TCP che non regge;
- massimo_tcp_mbit(): il massimo che TCP può portare con quella perdita e quell'RTT (formula di Mathis).
"""

from __future__ import annotations

import logging
import math
import statistics
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from leggi_pcap import Cattura, PacchettoGrezzo
from netem_gateway import NON_APPLICABILE
from pacchetti_tcp import LINKTYPE_ETHERNET, LINKTYPE_IPV4, LINKTYPE_RAW

logger = logging.getLogger("perdita")

FILE_LATI = {"eno1": "lato_paziente_eno1.pcap", "ens1": "lato_server_ens1.pcap"}
VERSI = (("ens1", "eno1", "verso il server"), ("eno1", "ens1", "verso il PC"))   # (uscita, ingresso, nome)
MARGINE_NS = 10_000_000                # alla fine: + l'attraversamento più lungo visto
ESITO_COME = "come impostata"
ESITO_PIU = "più del previsto"
ESITO_MENO = "meno del previsto"
ESITO_VUOTO = "nessun pacchetto"
ESITO_NESSUNO = "nessuno buttato"
ESITO_CODA = "più del previsto: anche la coda piena (banda limitata)"
ESITO_TCP = "TCP non regge: le immagini si accodano nel PC"
ESITO_TCP_ATTESE = "TCP rimanda i pacchetti persi: le immagini aspettano nel PC"
ESITI_TCP = (ESITO_TCP, ESITO_TCP_ATTESE)
SIGMA = 3.0
MSS_BYTE = 1460                        # pezzo TCP pieno su Ethernet
MATHIS_C = math.sqrt(1.5)              # ≈ 1,22: costante della formula di Mathis (ACK non ritardati)
_CRESCONO_CON_TCP = ("giro_pc_gateway", "rete_gateway")
_ETHERTYPE_IPV4 = 0x0800
TCP, UDP = 6, 17
BYTE_FIRMA_UDP = 16                    # intestazione di SRT: al posto del seq TCP nella firma dei pacchetti UDP
_ETHERTYPE_VLAN = (0x8100, 0x88A8, 0x9100)

Firma = Tuple[str, str, int, int, int, int, int]      # IP sorgente, destinazione, porte, IP id, seq, byte di dati


@dataclass
class ContoVerso:
    """I pacchetti di un verso: quanti sono entrati nel GW, quanti ne sono usciti, quanto ci hanno messo."""

    dati_entrati: int = 0
    dati_buttati: int = 0
    ack_entrati: int = 0
    ack_buttati: int = 0
    attraversamento_dati_us: List[float] = field(default_factory=list)
    attraversamento_ack_us: List[float] = field(default_factory=list)
    byte_entrati: int = 0                   # byte di dati (TCP o UDP) entrati nel GW in questo verso
    durata_ns: int = 0                      # dal primo all'ultimo pacchetto contato

    @property
    def entrati(self) -> int:
        return self.dati_entrati + self.ack_entrati

    @property
    def buttati(self) -> int:
        return self.dati_buttati + self.ack_buttati

    def riassunto(self) -> Dict[str, Any]:
        """I numeri per report_netem.json (percentuali con 3 decimali, mediane in µs)."""
        return {"dati_entrati": self.dati_entrati, "dati_buttati": self.dati_buttati,
                "dati_pct": _pct(self.dati_buttati, self.dati_entrati),
                "ack_entrati": self.ack_entrati, "ack_buttati": self.ack_buttati,
                "ack_pct": _pct(self.ack_buttati, self.ack_entrati),
                "entrati": self.entrati, "buttati": self.buttati, "pct": _pct(self.buttati, self.entrati),
                "attraversamento_dati_us": _mediana(self.attraversamento_dati_us),
                "attraversamento_ack_us": _mediana(self.attraversamento_ack_us),
                "mbit_s": round(self.byte_entrati * 8 / (self.durata_ns / 1e9) / 1e6, 3) if self.durata_ns else None}


Conti = Dict[int, Dict[str, ContoVerso]]       # porta → scheda d'uscita → conto


def conta_perdita(cartella: Path, porte: Sequence[int], protocollo: int = 6) -> Conti:
    """I pacchetti buttati nel GW in una prova, per porta e per verso (protocollo: TCP = 6 o UDP = 17).

    Verso il server = verso la porta (il server ascolta lì: 8765, 8766, e 1234 per il video su SRT; 8767 fino al 09/11).

    Raises:
        OSError, ValueError: se una delle due catture manca o è rovinata.
    """
    viste = {scheda: _firme(Path(cartella) / nome, porte, protocollo) for scheda, nome in FILE_LATI.items()}
    for scheda, (_, (primo, _)) in viste.items():
        if primo is None:           # una cattura vuota farebbe sembrare buttato tutto
            raise ValueError(f"{FILE_LATI[scheda]}: nessun pacchetto")
    conti: Conti = {}
    for porta in porte:
        for uscita, ingresso, _ in VERSI:
            verso_server = uscita == "ens1"
            entrati = viste[ingresso][0].get((porta, verso_server), {})
            usciti = viste[uscita][0].get((porta, verso_server), {})
            inizio, fine = viste[uscita][1]
            conti.setdefault(porta, {})[uscita] = _confronta(entrati, usciti, inizio, fine)
    return conti


def somma_conti(prove: Iterable[Conti]) -> Conti:
    """Le prove di uno scenario messe insieme, porta per porta e verso per verso."""
    totale: Conti = {}
    for conti in prove:
        for porta, per_scheda in conti.items():
            for scheda, conto in per_scheda.items():
                somma = totale.setdefault(porta, {}).setdefault(scheda, ContoVerso())
                somma.dati_entrati += conto.dati_entrati
                somma.dati_buttati += conto.dati_buttati
                somma.ack_entrati += conto.ack_entrati
                somma.ack_buttati += conto.ack_buttati
                somma.attraversamento_dati_us.extend(conto.attraversamento_dati_us)
                somma.attraversamento_ack_us.extend(conto.attraversamento_ack_us)
                somma.byte_entrati += conto.byte_entrati
                somma.durata_ns += conto.durata_ns
    return totale


def perdita_scenario(cartelle: Sequence[Path], porta_app: int, porta_ping: Optional[int],
                     impostata_pct: Optional[Dict[str, float]], protocollo_app: int = 6,
                     fattori_varianza: Optional[Dict[str, float]] = None, banda_mbit: Optional[float] = None
                     ) -> Tuple[Dict[str, Any], List[str]]:
    """(la perdita di uno scenario per report_netem.json, avvisi), dalle catture delle sue prove usate.

    impostata_pct: scheda → perdita di netem in % (None = netem non noto: niente esito). I PING degli
    orologi (porta_ping, sempre TCP) sono fuori da netem: lì non si deve perdere niente. protocollo_app: UDP
    (17) per il video su SRT (porta 1234; 8767 fino al 09/11). fattori_varianza: scheda → quanto è più variabile il conto dei persi
    rispetto a perdite indipendenti (perdite a raffica, netem_gateway.fattore_varianza_raffica); 1 se manca.
    banda_mbit: la banda limitata da netem (None = no): i buttati in più vengono anche dalla coda piena.
    """
    conti, contate, avvisi = [], [], []
    for cartella in cartelle:
        try:
            della_prova = conta_perdita(cartella, [porta_app], protocollo_app)
            if porta_ping:
                della_prova.update(conta_perdita(cartella, [porta_ping]))
            conti.append(della_prova)
            contate.append(Path(cartella).name)
        except (OSError, ValueError) as errore:      # ErroreCattura è un ValueError
            avvisi.append(f"{Path(cartella).name}: perdita non contata ({type(errore).__name__}: {errore})")
    somma = somma_conti(conti)
    risultato: Dict[str, Any] = {"impostata_pct": dict(impostata_pct or {}), "prove_contate": contate,
                                 "protocollo": "UDP" if protocollo_app == UDP else "TCP", "porta": porta_app,
                                 "app": {}, "ping": {}, "banda_mbit": banda_mbit,
                                 "a_raffica": any(f > 1.0 for f in (fattori_varianza or {}).values())}
    for chiave, porta, impostata in (("app", porta_app, impostata_pct), ("ping", porta_ping, {})):
        for scheda, conto in (somma.get(porta) or {}).items() if porta else ():
            if chiave == "ping" and not conto.entrati:
                continue
            percentuale = None if impostata is None else impostata.get(scheda, 0.0)
            fattore = (fattori_varianza or {}).get(scheda, 1.0) if chiave == "app" else 1.0
            esito = "netem non noto" if percentuale is None else esito_perdita(conto.buttati, conto.entrati,
                                                                               percentuale, fattore)
            if chiave == "app" and banda_mbit and esito == ESITO_PIU:
                esito = ESITO_CODA
            voce = {**conto.riassunto(), "impostata_pct": percentuale, "esito": esito}
            if fattore != 1.0:
                voce["fattore_varianza"] = round(fattore, 3)
            risultato[chiave][scheda] = voce
            verso = dict((u, n) for u, _, n in VERSI)[scheda]
            if esito in (ESITO_PIU, ESITO_MENO):
                avvisi.append(f"{'PING degli orologi' if chiave == 'ping' else 'app'} {verso}: netem ha buttato "
                              f"{testo_pct(voce['pct'])} dei pacchetti ({conto.buttati} su {conto.entrati}), impostata "
                              f"{testo_pct(percentuale)} ({esito})")
            elif esito == ESITO_CODA:
                avvisi.append(f"app {verso}: netem ha buttato {testo_pct(voce['pct'])} dei pacchetti ({conto.buttati} su "
                              f"{conto.entrati}), impostata {testo_pct(percentuale)}: con la banda limitata a "
                              f"{banda_mbit:g} Mbit/s butta anche i pacchetti che trovano la coda piena")
    return risultato, avvisi


def esito_perdita(buttati: int, entrati: int, impostata_pct: float, fattore_varianza: float = 1.0) -> str:
    """ESITO_COME se i pacchetti buttati sono quanti ne butta in media netem con quella perdita.

    fattore_varianza: con le perdite a raffica il conto dei persi varia di più (1 = perdite indipendenti).
    """
    if entrati <= 0:
        return ESITO_VUOTO
    p = max(0.0, min(impostata_pct, 100.0)) / 100
    if p == 0:                      # senza perdita impostata non deve sparire niente
        return ESITO_NESSUNO if buttati == 0 else ESITO_PIU
    attesi = entrati * p
    if abs(buttati - attesi) <= SIGMA * math.sqrt(entrati * p * (1 - p) * max(1.0, fattore_varianza)) + 1:
        return ESITO_COME
    return ESITO_PIU if buttati > attesi else ESITO_MENO


def massimo_tcp_mbit(rtt_ms: float, perdita_pct: float) -> Optional[float]:
    """Il massimo (Mbit/s) che una connessione TCP porta con quell'RTT e quella perdita (Mathis, 1997).

    massimo ≈ MSS / RTT × 1,22 / √p. È una stima di ordine di grandezza: vale per perdite piccole e TCP
    "classico" (Reno/CUBIC con perdite a caso); None senza perdita o senza RTT.
    """
    if perdita_pct <= 0 or rtt_ms <= 0:
        return None
    return round(MSS_BYTE * 8 / (rtt_ms / 1000) * MATHIS_C / math.sqrt(perdita_pct / 100) / 1e6, 2)


def spiega_controlli(controlli: Sequence[Dict[str, Any]], perdite: Dict[str, Dict[str, Any]]
                     ) -> Tuple[List[Dict[str, Any]], Dict[str, str]]:
    """(controlli con l'esito spiegato, scenario → spiegazione) per gli scenari con perdita.

    perdite: scenario → {"impostata_pct": {scheda: %}, "app": {scheda: {..., "esito": ...}}, "tcp": {"regge": ...}}
    (vedi report_netem). Nei controlli "da controllare" del giro PC ↔ GW e di rete + GW: se il giro PC ↔ GW è
    cresciuto e la perdita applicata è quella impostata, l'esito diventa ESITO_TCP; ESITO_TCP_ATTESE se per la
    stima di Mathis il video ci starebbe ("tcp"."regge" vero): allora non manca la banda, ma ogni pacchetto perso
    ferma quelli dietro finché TCP non lo rimanda. Gli altri controlli non cambiano.
    """
    spiegazioni: Dict[str, str] = {}
    tcp: Dict[str, str] = {}
    for nome, perdita in perdite.items():
        impostata = {s: p for s, p in (perdita.get("impostata_pct") or {}).items() if p}
        if not impostata:
            continue
        giro = next((c for c in controlli if c["scenario"] == nome and c["chiave"] == "giro_pc_gateway"), None)
        cresciuto = giro is not None and giro["esito"] == "da controllare" and (giro.get("crescita_ms") or 0) > 0
        esiti = {s: ((perdita.get("app") or {}).get(s) or {}).get("esito") for s in impostata}
        verificata = all(e == ESITO_COME for e in esiti.values())
        if cresciuto and verificata:
            banda = (perdita.get("tcp") or {}).get("regge") is True
            tcp[nome] = ESITO_TCP_ATTESE if banda else ESITO_TCP
            spiegazioni[nome] = (f"il giro PC ↔ GW è cresciuto di {_n(giro['crescita_ms'])} ms e netem ha buttato "
                                 "quanto impostato: le immagini aspettano nel PC che TCP rimandi i pacchetti persi"
                                 + ("; la banda basterebbe (Mathis), quindi il ritardo viene dalle attese delle "
                                    "ritrasmissioni, non dalla velocità" if banda else ""))
        elif cresciuto:
            spiegazioni[nome] = ("il giro PC ↔ GW è cresciuto, ma la perdita applicata non è verificata ("
                                 + ", ".join(f"{s}: {e or 'non contata'}" for s, e in esiti.items()) + ")")
        elif giro is not None and giro.get("esito") == NON_APPLICABILE:     # per esempio con la banda limitata
            spiegazioni[nome] = ("il giro PC ↔ GW non si giudica"
                                 + (f": {giro['nota']}" if giro.get("nota") else "")
                                 + ". Quindi qui non si può dire se TCP regge la perdita")
        elif giro is None or giro.get("crescita_ms") is None:
            spiegazioni[nome] = "il giro PC ↔ GW non si confronta (manca lo scenario di riferimento o i dati)"
        else:
            spiegazioni[nome] = "TCP regge: il giro PC ↔ GW non è cresciuto oltre la tolleranza"
    nuovi = [{**c, "esito": tcp[c["scenario"]]} if c["scenario"] in tcp and c["chiave"] in _CRESCONO_CON_TCP
             and c["esito"] == "da controllare" else dict(c) for c in controlli]
    return nuovi, spiegazioni


def _confronta(entrati: Dict[Firma, int], usciti: Dict[Firma, int], inizio: Optional[int],
               fine: Optional[int]) -> ContoVerso:
    conto = ContoVerso()
    primo: Optional[int] = None
    ultimo: Optional[int] = None
    margine = max((usciti[f] - t for f, t in entrati.items() if f in usciti), default=0) + MARGINE_NS
    for firma, tempo in entrati.items():
        if inizio is not None and fine is not None and not inizio <= tempo <= fine - margine:
            continue                                # la cattura d'uscita non registrava: non si può dire
        con_dati = firma[6] > 0
        uscita = usciti.get(firma)
        conto.byte_entrati += firma[6]
        primo = tempo if primo is None else min(primo, tempo)
        ultimo = tempo if ultimo is None else max(ultimo, tempo)
        if con_dati:
            conto.dati_entrati += 1
        else:
            conto.ack_entrati += 1
        if uscita is None:
            if con_dati:
                conto.dati_buttati += 1
            else:
                conto.ack_buttati += 1
            continue
        (conto.attraversamento_dati_us if con_dati else conto.attraversamento_ack_us).append((uscita - tempo) / 1000)
    conto.durata_ns = (ultimo - primo) if primo is not None and ultimo is not None else 0
    return conto


def _firme(percorso: Path, porte: Sequence[int], protocollo: int = 6
           ) -> Tuple[Dict[Tuple[int, bool], Dict[Firma, int]], Tuple[Optional[int], Optional[int]]]:
    """((porta, verso il server) → firma → primo istante, (primo, ultimo istante di tutta la cattura))."""
    per_verso: Dict[Tuple[int, bool], Dict[Firma, int]] = {}
    primo: Optional[int] = None
    ultimo: Optional[int] = None
    doppie = 0
    insieme = set(porte)
    for pacchetto in Cattura(percorso).pacchetti():
        primo = pacchetto.tempo_ns if primo is None else min(primo, pacchetto.tempo_ns)
        ultimo = pacchetto.tempo_ns if ultimo is None else max(ultimo, pacchetto.tempo_ns)
        aperto = _ipv4(pacchetto, protocollo)
        if aperto is None:
            continue
        firma, porta_sorgente, porta_destinazione = aperto
        for porta in insieme.intersection((porta_sorgente, porta_destinazione)):
            firme = per_verso.setdefault((porta, porta_destinazione == porta), {})
            if firma in firme:
                doppie += 1
            else:
                firme[firma] = pacchetto.tempo_ns
    if doppie:
        logger.warning("%s: %d pacchetti con la stessa firma di uno precedente: il conteggio della perdita "
                       "può essere sbagliato", Path(percorso).name, doppie)
    return per_verso, (primo, ultimo)


def _ipv4(pacchetto: PacchettoGrezzo, protocollo: int = 6) -> Optional[Tuple[Firma, int, int]]:
    """(firma, porta sorgente, porta destinazione) di un pacchetto IPv4 TCP (6) o UDP (17); None per il resto.

    Per UDP non c'è il seq di TCP: al suo posto vanno i primi 16 byte dei dati (BYTE_FIRMA_UDP), presi solo
    fino alla lunghezza IP (il riempimento Ethernet dei pacchetti corti c'è da un lato solo). Per SRT sono
    tutta l'intestazione: numero di sequenza (o tipo del pacchetto di controllo), numero del messaggio (con il
    flag R dei rinvii), istante e socket di destinazione. Così due pacchetti diversi non si confondono neanche
    quando l'IP id (16 bit) ricomincia da capo: in una prova SRT di 90 s passano più di 65 536 pacchetti
    (05/11, srt_perdita1: firme uguali, conteggio sbagliato). Un rinvio di SRT ha un altro IP id e il flag R:
    è un pacchetto nuovo, e l'originale buttato resta contato come buttato (come con TCP).
    """
    dati = pacchetto.dati
    if pacchetto.collegamento == LINKTYPE_ETHERNET:
        if len(dati) < 14:
            return None
        tipo, posizione = int.from_bytes(dati[12:14], "big"), 14
        while tipo in _ETHERTYPE_VLAN and len(dati) >= posizione + 4:
            tipo, posizione = int.from_bytes(dati[posizione + 2:posizione + 4], "big"), posizione + 4
        if tipo != _ETHERTYPE_IPV4:
            return None
        ip = dati[posizione:]
    elif pacchetto.collegamento in (LINKTYPE_RAW, LINKTYPE_IPV4):
        ip = dati
    else:
        return None
    if len(ip) < 20 or ip[0] >> 4 != 4 or ip[9] != protocollo:
        return None
    intestazione = (ip[0] & 0x0F) * 4
    totale = int.from_bytes(ip[2:4], "big")
    if protocollo == UDP:
        udp = ip[intestazione:]
        if len(udp) < 8 or totale < intestazione + 8:
            return None
        porta_sorgente, porta_destinazione = int.from_bytes(udp[0:2], "big"), int.from_bytes(udp[2:4], "big")
        fine = totale - intestazione                        # fine dei dati UDP: senza il riempimento Ethernet
        firma = (".".join(str(b) for b in ip[12:16]), ".".join(str(b) for b in ip[16:20]), porta_sorgente,
                 porta_destinazione, int.from_bytes(ip[4:6], "big"),
                 int.from_bytes(udp[8:min(8 + BYTE_FIRMA_UDP, fine)], "big"), fine - 8)
        return firma, porta_sorgente, porta_destinazione
    tcp = ip[intestazione:]
    if len(tcp) < 20 or totale < intestazione + 20:
        return None
    porta_sorgente, porta_destinazione = int.from_bytes(tcp[0:2], "big"), int.from_bytes(tcp[2:4], "big")
    lunghezza = totale - intestazione - (tcp[12] >> 4) * 4
    firma = (".".join(str(b) for b in ip[12:16]), ".".join(str(b) for b in ip[16:20]), porta_sorgente,
             porta_destinazione, int.from_bytes(ip[4:6], "big"), int.from_bytes(tcp[4:8], "big"), max(lunghezza, 0))
    return firma, porta_sorgente, porta_destinazione


def _pct(parte: int, tutto: int) -> Optional[float]:
    """Percentuale con 4 decimali: con lo 0,01 % ne butta 1 su 10 000, quindi servono."""
    return round(100 * parte / tutto, 4) if tutto else None


def testo_pct(valore: Optional[float]) -> str:
    """Una percentuale con la virgola: "1,19 %", "0,01 %", "0,0017 %", "0 %"; "—" se manca."""
    if valore is None:
        return "—"
    if valore == 0:
        return "0 %"
    testo = f"{valore:.3g}" if abs(valore) < 0.1 else f"{valore:.2f}".rstrip("0").rstrip(".")
    return testo.replace(".", ",") + " %"


def _mediana(valori: Sequence[float]) -> Optional[float]:
    return round(statistics.median(valori), 1) if valori else None


def _n(valore: float) -> str:
    if abs(valore) >= 10:
        return f"{valore:.0f}"
    return f"{valore:.1f}".replace(".", ",")
