"""
ABBINA.PY - Dai messaggi visti sulle due schede ai tempi t1-t12 della catena
============================================================================
Il gateway ha due schede: il "lato paziente" (verso il PC paziente, eno1) e il
"lato server" (verso il server IA, ens1). Ogni messaggio le attraversa tutte e due:

    FRAME     entra dal lato paziente (t2)   esce dal lato server   (t3)
    MANO      entra dal lato server   (t7)   esce dal lato paziente (t9)
    GIUDIZIO  entra dal lato server   (t8)   esce dal lato paziente (t10)
    PING      entra dal lato paziente (g1)   esce dal lato server   (g2)
    PONG      entra dal lato server   (g3)   esce dal lato paziente (g4)

Lo stesso messaggio si riconosce sulle due schede dal contenuto: tipo, frame_id
e primo orario scritto dentro (t1, oppure t_a per PING e PONG). Funziona anche
se il gateway facesse NAT e cambiasse indirizzi e porte.

Per t2, t3 e t7-t10 vale l'istante in cui il messaggio è passato TUTTO: in
pratica il passaggio dell'ultimo byte (conta di più solo se un pezzo perso
viene rimandato dopo). Anche il server prende t4 quando il messaggio è arrivato
tutto. L'istante del primo byte si salva a parte.

Ogni tempo usa UN SOLO orologio, quindi non serve sincronizzare niente:

    gateway, andata      t3 − t2                   orologio del gateway
    gateway, ritorno     t9 − t7   (t10 − t8)      orologio del gateway
    server               t5 − t4   (t6 − t4)       orologio del server
    totale               t11 − t1  (t12 − t1)      orologio del PC paziente
    rete lato paziente   (t11 − t1) − (t9 − t2)    andata + ritorno PC ↔ gateway
    rete lato server     (t7 − t3) − (t5 − t4)     andata + ritorno gateway ↔ server

e la somma torna: totale = rete lato paziente + gateway andata + rete lato
server + server + gateway ritorno. Le due "reti" comprendono anche il tempo
dentro i sistemi operativi dei due PC (dal programma alla scheda e ritorno).

I tratti in un solo verso usano DUE orologi, quindi contengono anche lo scarto
tra i due (colonne tratto_*):

    PC paziente → gateway   t2 − t1        gateway → server   t4 − t3
    server → gateway        t7 − t5 (t8 − t6)
    gateway → PC paziente   t11 − t9 (t12 − t10)

Come ritardi valgono solo con orologi sincronizzati. Il loro jitter invece vale
anche senza: uno scarto costante si cancella nella differenza tra due messaggi
vicini (vedi jitter(), anche per i limiti).
"""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from websocket_pl import (
    NOMI_TIPI, TIPO_FRAME, TIPO_GIUDIZIO, TIPO_MANO, TIPO_PING, TIPO_PONG, MessaggioVisto,
)

Chiave = Tuple[int, int, int]
Riga = Dict[str, Any]

FILE_MESSAGGI_PAZIENTE = "paziente_messaggi.csv"
FILE_PING_PAZIENTE = "paziente_ping.csv"
COLONNE_FRAME = (
    "frame_id", "t1_ns", "t2_ns", "t3_ns", "t4_ns", "t5_ns", "t7_ns", "t9_ns", "t11_ns",
    "t2_primo_ns", "t3_primo_ns", "byte_frame", "ripetuti_lato_paziente", "ripetuti_lato_server",
    "durata_passaggio_us", "gateway_andata_us", "server_us", "gateway_ritorno_us",
    "rete_lato_paziente_us", "rete_lato_server_us", "totale_us",
    "tratto_pc_gateway_us", "tratto_gateway_server_us", "tratto_server_gateway_us", "tratto_gateway_pc_us",
)
COLONNE_GIUDIZI = (
    "frame_id", "t1_ns", "t2_ns", "t3_ns", "t4_ns", "t6_ns", "t8_ns", "t10_ns", "t12_ns",
    "gateway_andata_us", "server_us", "gateway_ritorno_us", "rete_lato_paziente_us",
    "rete_lato_server_us", "totale_us",
    "tratto_pc_gateway_us", "tratto_gateway_server_us", "tratto_server_gateway_us", "tratto_gateway_pc_us",
)
COLONNE_PING = (
    "seq", "t_a_ns", "g1_ns", "g2_ns", "t_b_ns", "t_c_ns", "g3_ns", "g4_ns", "t_d_ns",
    "gateway_andata_us", "gateway_ritorno_us", "giro_lato_paziente_us", "scarto_gateway_pc_us",
    "giro_lato_server_us", "scarto_server_gateway_us",
)
COLONNE_MESSAGGI = (
    "tipo", "frame_id", "orario_ns", "verso", "entrata_primo_ns", "entrata_ns", "uscita_primo_ns",
    "uscita_ns", "attraversamento_us", "byte", "ripetuti_entrata", "ripetuti_uscita",
    "visto_entrata", "visto_uscita",
)
_DAL_LATO_PAZIENTE = (TIPO_FRAME, TIPO_PING)       # gli altri tipi entrano dal lato server
_TIPI_DAL_NOME = {"mano": TIPO_MANO, "giudizio": TIPO_GIUDIZIO}
_QUOTA_PING_VELOCI = 10                            # % di PING più veloci per stimare gli scarti


@dataclass
class Abbinamento:
    """I messaggi visti sulle due schede, ritrovati per chiave."""

    paziente: Dict[Chiave, MessaggioVisto]
    server: Dict[Chiave, MessaggioVisto]
    doppioni: int

    def entrata(self, chiave: Chiave) -> Optional[MessaggioVisto]:
        """Il messaggio visto sulla scheda da cui entra nel gateway."""
        lato = self.paziente if chiave[0] in _DAL_LATO_PAZIENTE else self.server
        return lato.get(chiave)

    def uscita(self, chiave: Chiave) -> Optional[MessaggioVisto]:
        """Il messaggio visto sulla scheda da cui esce dal gateway."""
        lato = self.server if chiave[0] in _DAL_LATO_PAZIENTE else self.paziente
        return lato.get(chiave)

    def chiavi(self, tipo: int) -> List[Chiave]:
        """Le chiavi di un tipo viste su almeno una scheda, in ordine di orario."""
        tutte = {c for c in self.paziente if c[0] == tipo} | {c for c in self.server if c[0] == tipo}
        return sorted(tutte, key=lambda c: (c[2], c[1]))


@dataclass(frozen=True)
class ArriviPaziente:
    """Gli arrivi al PC paziente, letti dai suoi file di misura."""

    messaggi: Dict[Chiave, int]      # (MANO o GIUDIZIO, frame_id, t1) → t11 o t12
    pong: Dict[Chiave, int]          # (PONG, seq, t_a) → t_d


def abbina(lato_paziente: Iterable[MessaggioVisto], lato_server: Iterable[MessaggioVisto]) -> Abbinamento:
    """Mette in tabella i messaggi delle due schede (un doppione si conta e si ignora)."""
    paziente, doppioni_p = _per_chiave(lato_paziente)
    server, doppioni_s = _per_chiave(lato_server)
    return Abbinamento(paziente, server, doppioni_p + doppioni_s)


def leggi_arrivi_paziente(cartella: Path) -> ArriviPaziente:
    """Legge t11, t12 e t_d dalla cartella di una prova del PC paziente.

    Raises:
        FileNotFoundError: se mancano paziente_messaggi.csv o paziente_ping.csv.
    """
    # Una riga rovinata (per esempio l'ultima, se il PC si è spento mentre scriveva) si salta
    messaggi: Dict[Chiave, int] = {}
    with (Path(cartella) / FILE_MESSAGGI_PAZIENTE).open(encoding="utf-8", newline="") as file:
        for riga in csv.DictReader(file):
            tipo = _TIPI_DAL_NOME.get(riga.get("tipo") or "")
            try:
                if tipo is not None:
                    messaggi[(tipo, int(riga["frame_id"]), int(riga["t1_ns"]))] = int(riga["t_arrivo_ns"])
            except (KeyError, TypeError, ValueError):
                continue
    pong: Dict[Chiave, int] = {}
    with (Path(cartella) / FILE_PING_PAZIENTE).open(encoding="utf-8", newline="") as file:
        for riga in csv.DictReader(file):
            try:
                pong[(TIPO_PONG, int(riga["seq"]), int(riga["t_a_ns"]))] = int(riga["t_d_ns"])
            except (KeyError, TypeError, ValueError):
                continue
    return ArriviPaziente(messaggi, pong)


def righe_frame(abb: Abbinamento, arrivi: Optional[ArriviPaziente]) -> List[Riga]:
    """Una riga per FRAME: t1-t11 e i tempi calcolati (vedi l'inizio del file)."""
    righe = []
    for chiave in abb.chiavi(TIPO_FRAME):
        _, frame_id, t1 = chiave
        entra, esce = abb.entrata(chiave), abb.uscita(chiave)
        chiave_mano = (TIPO_MANO, frame_id, t1)
        mano = abb.entrata(chiave_mano) or abb.uscita(chiave_mano)
        t4, t5 = (mano.orari[1], mano.orari[2]) if mano is not None else (None, None)
        t2, t3 = _ultimo(entra), _ultimo(esce)
        t7, t9 = _ultimo(abb.entrata(chiave_mano)), _ultimo(abb.uscita(chiave_mano))
        t11 = arrivi.messaggi.get(chiave_mano) if arrivi is not None else None
        righe.append({
            "frame_id": frame_id, "t1_ns": t1, "t2_ns": _o(t2), "t3_ns": _o(t3), "t4_ns": _o(t4),
            "t5_ns": _o(t5), "t7_ns": _o(t7), "t9_ns": _o(t9), "t11_ns": _o(t11),
            "t2_primo_ns": _o(_primo(entra)), "t3_primo_ns": _o(_primo(esce)),
            "byte_frame": _o(entra.byte if entra is not None else esce.byte if esce is not None else None),
            "ripetuti_lato_paziente": _o(entra.ripetizioni if entra is not None else None),
            "ripetuti_lato_server": _o(esce.ripetizioni if esce is not None else None),
            "durata_passaggio_us": _us(_primo(entra), t2),
            **_tempi_catena(t1, t2, t3, t4, t5, t7, t9, t11),
        })
    return righe


def righe_giudizi(abb: Abbinamento, arrivi: Optional[ArriviPaziente]) -> List[Riga]:
    """Una riga per GIUDIZIO (frame_id = ultimo frame della finestra della LSTM)."""
    righe = []
    for chiave in abb.chiavi(TIPO_GIUDIZIO):
        _, frame_id, t1 = chiave
        giudizio = abb.entrata(chiave) or abb.uscita(chiave)
        t4, t6 = (giudizio.orari[1], giudizio.orari[2]) if giudizio is not None else (None, None)
        chiave_frame = (TIPO_FRAME, frame_id, t1)
        t2, t3 = _ultimo(abb.entrata(chiave_frame)), _ultimo(abb.uscita(chiave_frame))
        t8, t10 = _ultimo(abb.entrata(chiave)), _ultimo(abb.uscita(chiave))
        t12 = arrivi.messaggi.get(chiave) if arrivi is not None else None
        righe.append({
            "frame_id": frame_id, "t1_ns": t1, "t2_ns": _o(t2), "t3_ns": _o(t3), "t4_ns": _o(t4),
            "t6_ns": _o(t6), "t8_ns": _o(t8), "t10_ns": _o(t10), "t12_ns": _o(t12),
            **_tempi_catena(t1, t2, t3, t4, t6, t8, t10, t12),
        })
    return righe


def righe_ping(abb: Abbinamento, arrivi: Optional[ArriviPaziente]) -> List[Riga]:
    """Una riga per PING: i suoi passaggi dal gateway e gli scarti tra gli orologi (alla NTP)."""
    righe = []
    for chiave in abb.chiavi(TIPO_PING):
        _, seq, t_a = chiave
        chiave_pong = (TIPO_PONG, seq, t_a)
        pong = abb.entrata(chiave_pong) or abb.uscita(chiave_pong)
        t_b, t_c = (pong.orari[1], pong.orari[2]) if pong is not None else (None, None)
        g1, g2 = _ultimo(abb.entrata(chiave)), _ultimo(abb.uscita(chiave))
        g3, g4 = _ultimo(abb.entrata(chiave_pong)), _ultimo(abb.uscita(chiave_pong))
        t_d = arrivi.pong.get(chiave_pong) if arrivi is not None else None
        righe.append({
            "seq": seq, "t_a_ns": t_a, "g1_ns": _o(g1), "g2_ns": _o(g2), "t_b_ns": _o(t_b),
            "t_c_ns": _o(t_c), "g3_ns": _o(g3), "g4_ns": _o(g4), "t_d_ns": _o(t_d),
            "gateway_andata_us": _us(g1, g2), "gateway_ritorno_us": _us(g3, g4),
            "giro_lato_paziente_us": _differenza_us(t_a, t_d, g1, g4),
            "scarto_gateway_pc_us": _scarto_us(t_a, g1, g4, t_d),
            "giro_lato_server_us": _differenza_us(g2, g3, t_b, t_c),
            "scarto_server_gateway_us": _scarto_us(g2, t_b, t_c, g3),
        })
    return righe


def righe_messaggi(abb: Abbinamento) -> List[Riga]:
    """Una riga per ogni messaggio visto sul gateway, di qualsiasi tipo."""
    righe = []
    for tipo in sorted(NOMI_TIPI):
        for chiave in abb.chiavi(tipo):
            entra, esce = abb.entrata(chiave), abb.uscita(chiave)
            visto = entra if entra is not None else esce
            righe.append({
                "tipo": NOMI_TIPI[tipo], "frame_id": chiave[1], "orario_ns": chiave[2],
                "verso": "al_server" if tipo in _DAL_LATO_PAZIENTE else "al_paziente",
                "entrata_primo_ns": _o(_primo(entra)), "entrata_ns": _o(_ultimo(entra)),
                "uscita_primo_ns": _o(_primo(esce)), "uscita_ns": _o(_ultimo(esce)),
                "attraversamento_us": _us(_ultimo(entra), _ultimo(esce)),
                "byte": _o(visto.byte if visto is not None else None),
                "ripetuti_entrata": _o(entra.ripetizioni if entra is not None else None),
                "ripetuti_uscita": _o(esce.ripetizioni if esce is not None else None),
                "visto_entrata": int(entra is not None), "visto_uscita": int(esce is not None),
            })
    return righe


def conteggi(abb: Abbinamento) -> Dict[str, Dict[str, int]]:
    """Per ogni tipo: quanti visti su ciascuna scheda, abbinati, incompleti."""
    risultato = {}
    for tipo, nome in NOMI_TIPI.items():
        chiavi = abb.chiavi(tipo)
        entrate = [abb.entrata(c) for c in chiavi]
        uscite = [abb.uscita(c) for c in chiavi]
        risultato[nome] = {
            "visti_in_entrata": sum(m is not None for m in entrate),
            "visti_in_uscita": sum(m is not None for m in uscite),
            "abbinati": sum(e is not None and u is not None for e, u in zip(entrate, uscite)),
            "incompleti": sum(m is not None and m.t_ultimo_ns is None for m in entrate + uscite),
            "con_ripetizioni": sum(m is not None and m.ripetizioni > 0 for m in entrate + uscite),
        }
    return risultato


def scarti_orologi(righe: Sequence[Riga]) -> Dict[str, Optional[float]]:
    """Scarti tra gli orologi dai PING più veloci (come fa NTP), con l'incertezza.

    Per ogni coppia di macchine si tengono i PING con il giro più corto (il 10%
    più veloce): quelli non rimasti in coda dietro un'immagine. Lo scarto è la
    loro mediana. Ogni PING sbaglia al massimo di metà del suo giro, quindi
    l'incertezza è metà del giro più lungo tra quelli tenuti.
    """
    risultato: Dict[str, Optional[float]] = {}
    for coppia, giro, scarto in (("gateway_pc", "giro_lato_paziente_us", "scarto_gateway_pc_us"),
                                 ("server_gateway", "giro_lato_server_us", "scarto_server_gateway_us")):
        coppie = [(r[giro], r[scarto]) for r in righe if r[giro] != "" and r[scarto] != ""]
        if not coppie:
            risultato[f"scarto_{coppia}_us"] = risultato[f"incertezza_{coppia}_us"] = None
            continue
        soglia = _percentile(sorted(g for g, _ in coppie), _QUOTA_PING_VELOCI)
        veloci = [(g, s) for g, s in coppie if g <= soglia]
        risultato[f"scarto_{coppia}_us"] = round(_percentile(sorted(s for _, s in veloci), 50), 1)
        risultato[f"incertezza_{coppia}_us"] = round(max(max(g for g, _ in veloci), 0.0) / 2, 1)
    return risultato


def statistiche(valori: Sequence[float]) -> Dict[str, Optional[float]]:
    """Numero di valori, mediana, 95° percentile, massimo e media (come registro_misure.py)."""
    if not valori:
        return {"n": 0, "mediana": None, "p95": None, "massimo": None, "media": None}
    ordinati = sorted(float(v) for v in valori)
    return {
        "n": len(ordinati),
        "mediana": round(_percentile(ordinati, 50), 3),
        "p95": round(_percentile(ordinati, 95), 3),
        "massimo": round(ordinati[-1], 3),
        "media": round(math.fsum(ordinati) / len(ordinati), 3),
    }


def jitter(valori: Sequence[Optional[float]], con_pdv: bool = True) -> Dict[str, Any]:
    """Quanto cambia un tempo da un messaggio al successivo (valori in µs in ordine di t1; None = manca).

    - jitter_medio, jitter_p95: media e 95° percentile di |IPDV| = |d(i) − d(i−1)|
      (valore assoluto dell'IPDV di RFC 3393 / RFC 5481) tra due messaggi vicini,
      entrambi presenti. La media è il jitter di RFC 3550 senza lo smorzamento 1/16.
    - pdv_p95 (solo con con_pdv): 95° percentile − minimo (PDV, RFC 5481).

    Uno scarto costante tra due orologi si cancella nelle differenze, quindi il
    jitter vale anche per i tratti tra due macchine non sincronizzate. Con orologi
    lasciati liberi la deriva aggiunge pochi µs ogni 33 ms (10-100 ppm). Una
    correzione dell'orologio durante la prova (NTP o chrony che lo rallentano, o un
    salto) entra invece nel jitter dei tratti: un salto è una sola differenza enorme,
    che alza la media e il massimo ma sposta poco il p95. Il PDV, che usa tutta la
    prova, vale solo per i tempi a un orologio.
    """
    differenze = salti(valori)
    risultato: Dict[str, Any] = {
        "n_coppie": len(differenze),
        "jitter_medio": round(math.fsum(differenze) / len(differenze), 3) if differenze else None,
        "jitter_p95": round(_percentile(sorted(differenze), 95), 3) if differenze else None,
    }
    if con_pdv:
        presenti = sorted(v for v in valori if v is not None)
        risultato["pdv_p95"] = round(_percentile(presenti, 95) - presenti[0], 3) if presenti else None
    return risultato


def jitter_rfc3550(differenze: Sequence[float]) -> Tuple[Optional[float], Optional[float]]:
    """(J finale, media di J) del jitter di RFC 3550 (§6.4.1, A.8), dalle |D| di salti() in ordine.

    J parte da 0 e a ogni coppia di messaggi vicini si avvicina di 1/16 alla nuova |D|:
    J(i) = J(i−1) + (|D(i−1, i)| − J(i−1)) / 16. È una media che "dimentica": pesa soprattutto le
    ultime ~16 coppie (mezzo secondo a 30 img/s). La media di J sulla prova parte da 0, quindi le prime
    decine di coppie la abbassano un po' (in una prova da 90 s, con 2700 coppie, conta poco).
    """
    if not differenze:
        return None, None
    stima, somma = 0.0, 0.0
    for differenza in differenze:
        stima += (differenza - stima) / 16
        somma += stima
    return round(stima, 3), round(somma / len(differenze), 3)


def salti(valori: Sequence[Optional[float]]) -> List[float]:
    """|d(i) − d(i−1)| per ogni coppia di messaggi vicini con entrambi i valori."""
    return [abs(dopo - prima) for prima, dopo in zip(valori, valori[1:]) if prima is not None and dopo is not None]


def colonna(righe: Sequence[Riga], nome: str) -> List[float]:
    """I valori numerici di una colonna (le celle vuote si saltano)."""
    return [r[nome] for r in righe if r[nome] != ""]


def serie(righe: Sequence[Riga], nome: str, solo_consecutivi: bool = False) -> List[Optional[float]]:
    """I valori di una colonna riga per riga, con None dove la cella è vuota (per il jitter).

    Con solo_consecutivi (tabella dei frame) si mette un None in più tra due righe il
    cui frame_id non è il successivo: un frame sparito da tutte e due le catture, o una
    connessione nuova che riparte da 0. Così quella coppia non conta. I GIUDIZI no:
    il server li manda solo quando la LSTM è libera, quindi saltano frame per natura.
    """
    valori: List[Optional[float]] = []
    precedente: Optional[int] = None
    for r in righe:
        if solo_consecutivi:
            frame_id = int(r["frame_id"])
            if precedente is not None and frame_id != precedente + 1:
                valori.append(None)
            precedente = frame_id
        valori.append(None if r[nome] == "" else float(r[nome]))
    return valori


def _per_chiave(messaggi: Iterable[MessaggioVisto]) -> Tuple[Dict[Chiave, MessaggioVisto], int]:
    tabella: Dict[Chiave, MessaggioVisto] = {}
    doppioni = 0
    for messaggio in messaggi:
        if messaggio.chiave in tabella:
            doppioni += 1
        else:
            tabella[messaggio.chiave] = messaggio
    return tabella, doppioni


def _tempi_catena(t1: int, t2: Optional[int], t3: Optional[int], t4: Optional[int], t_server: Optional[int],
                  t_entrata: Optional[int], t_uscita: Optional[int], t_arrivo: Optional[int]) -> Riga:
    """I tempi di un messaggio di ritorno (MANO o GIUDIZIO): a un orologio, più i tratti in un solo verso."""
    totale = _us(t1, t_arrivo)
    andata_ritorno_gateway = _us(t2, t_uscita)
    rete_server = _us(t3, t_entrata)
    server = _us(t4, t_server)
    return {
        "gateway_andata_us": _us(t2, t3),
        "server_us": server,
        "gateway_ritorno_us": _us(t_entrata, t_uscita),
        "rete_lato_paziente_us": "" if "" in (totale, andata_ritorno_gateway) else round(totale - andata_ritorno_gateway, 1),
        "rete_lato_server_us": "" if "" in (rete_server, server) else round(rete_server - server, 1),
        "totale_us": totale,
        "tratto_pc_gateway_us": _us(t1, t2),
        "tratto_gateway_server_us": _us(t3, t4),
        "tratto_server_gateway_us": _us(t_server, t_entrata),
        "tratto_gateway_pc_us": _us(t_uscita, t_arrivo),
    }


def _ultimo(messaggio: Optional[MessaggioVisto]) -> Optional[int]:
    return messaggio.t_ultimo_ns if messaggio is not None else None


def _primo(messaggio: Optional[MessaggioVisto]) -> Optional[int]:
    return messaggio.t_primo_ns if messaggio is not None else None


def _o(valore: Optional[int]) -> Any:
    """Cella del CSV: vuota se il valore non c'è."""
    return "" if valore is None else valore


def _us(da_ns: Optional[int], a_ns: Optional[int]) -> Any:
    """(a − da) in µs con un decimale; vuoto se manca uno dei due."""
    if da_ns is None or a_ns is None:
        return ""
    return round((a_ns - da_ns) / 1000, 1)


def _differenza_us(da1: Optional[int], a1: Optional[int], da2: Optional[int], a2: Optional[int]) -> Any:
    """(a1 − da1) − (a2 − da2) in µs: il giro di andata e ritorno senza la sosta dall'altra parte."""
    if None in (da1, a1, da2, a2):
        return ""
    return round(((a1 - da1) - (a2 - da2)) / 1000, 1)


def _scarto_us(partenza: Optional[int], arrivo: Optional[int], risposta: Optional[int],
               ritorno: Optional[int]) -> Any:
    """Scarto alla NTP (orologio di chi risponde − orologio di chi chiede), in µs."""
    if None in (partenza, arrivo, risposta, ritorno):
        return ""
    return round(((arrivo - partenza) + (risposta - ritorno)) / 2000, 1)


def _percentile(ordinati: Sequence[float], percento: float) -> float:
    """Percentile con interpolazione lineare (lo stesso risultato di numpy.percentile)."""
    posizione = (len(ordinati) - 1) * percento / 100
    basso = math.floor(posizione)
    alto = min(basso + 1, len(ordinati) - 1)
    return ordinati[basso] + (ordinati[alto] - ordinati[basso]) * (posizione - basso)
