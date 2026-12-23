"""
SCENARI_SOLO_PC.PY - Gli scenari che si misurano solo con PC e server (video su SRT, Wi-Fi, hotspot)
===================================================================================================
Dal 05/11 ci sono prove in cui le catture del gateway non danno i tempi:
- srt_*: il video viaggia su UDP (con il GW: 8767 dal 05/11 al 09/11, 1234 dal 10/11) in un ponte SRT, quindi il lettore delle catture (solo WebSocket su
  TCP) non trova i FRAME. Dalle catture si prendono solo bitrate e perdita UDP (perdita_gateway.py);
- wifi, wifits, hotspot5g: PC paziente e server collegati senza il gateway, quindi senza catture (dal 06/11
  wifits = Wi-Fi + Tailscale, hotspot5g = hotspot del telefono raggiunto via Wi-Fi + Tailscale; il nome può
  dire anche il trasporto: <rete>_tcp_01, <rete>_srt_01).

La porta UDP di SRT non sta nell'etichetta: dal 09/11 cambia (8767, poi 1234) e la dice l'appendice dei ponti.

Per questi scenari i tempi vengono dalle cartelle del PC (come tabella_risultati.py --senza-gateway):
t1 → t11, t1 → t12, il server (t4 → t5, t4 → t6, scritti dal server nei messaggi) e la rete PC ↔ server =
(t11 − t1) − (t5 − t4), la stessa formula di "rete + gateway". Le prove non si scartano perché il gateway
non trova i FRAME: valgono se il PC ha finito per durata. Non entrano nel controllo di netem (con SRT il
ponte aggiunge il suo buffer di latenza, quindi l'attesa non è più "il ritardo di netem").
"""

from __future__ import annotations

from typing import Dict, List, Sequence

from grafici_report import Tratto
from netem_gateway import RETE_GATEWAY

PREFISSI_SOLO_PC = ("srt", "wifi", "wifits", "hotspot5g")
PORTA_SRT = 1234            # video su SRT con il GW dal 10/11 (prima 8767: report_netem la legge dal filtro)
COLLEGAMENTI = {"srt": "cavo + GW, video su SRT (UDP)", "wifi": "Wi-Fi, senza GW",
                "wifits": "Wi-Fi + Tailscale, senza GW",
                "hotspot5g": "hotspot del telefono (Wi-Fi + rete mobile) + Tailscale, senza GW"}
TRASPORTI = {"tcp": "video su TCP", "srt": "video su SRT (UDP)"}
COLLEGAMENTO_GW = "cavo + GW, video su TCP"
SENZA_TAILSCALE = "senzats"     # nel nome (es. hotspot5g_senzats_srt_01): diretto su Internet, senza Tailscale (09/11)
# chiave del report (come per gli scenari con il gateway) → chiave di tabella_risultati.VOCI_PC
_MAPPA = {"frame.totale_us": "mano.totale_us", "giudizi.totale_us": "giudizio.totale_us",
          "frame.server_us": "mano.server_us", "giudizi.server_us": "giudizio.server_us", RETE_GATEWAY: "mano.rete_us"}
TRATTI_PC = {
    "grafica": (
        Tratto("t1 → t4  PC → server", "rete_pc", "mano.rete_us", 0.5),
        Tratto("t4 → t5  server", "server", "mano.server_us"),
        Tratto("t5 → t11  server → PC", "rete_pc", "mano.rete_us", 0.5),
        Tratto("t11 → mano applicata nel visore", "visore", "visore.stima_mostrato_us", meno="mano.totale_us"),
    ),
    "rete_neurale": (
        Tratto("t1 → t4  PC → server", "rete_pc", "giudizio.rete_us", 0.5),
        Tratto("t4 → t6  server", "server", "giudizio.server_us"),
        Tratto("t6 → t12  server → PC", "rete_pc", "giudizio.rete_us", 0.5),
    ),
}


# Con il video su SRT i due versi hanno buffer diversi (andata 2,5 × RTT, ritorno 20 ms): metà del giro per verso
# sarebbe sbagliata (andata più corta del suo stesso buffer). Il giro resta intero: è esatto (t11 − t1 e t5 − t4 sono
# ognuno su un solo orologio).
TRATTI_PC_SRT = {
    "grafica": (
        Tratto("rete PC ↔ server, andata + ritorno con i buffer SRT", "rete_srt", "mano.rete_us"),
        Tratto("t4 → t5  server", "server", "mano.server_us"),
        Tratto("t11 → mano applicata nel visore", "visore", "visore.stima_mostrato_us", meno="mano.totale_us"),
    ),
    "rete_neurale": (
        Tratto("rete PC ↔ server, andata + ritorno con i buffer SRT", "rete_srt", "giudizio.rete_us"),
        Tratto("t4 → t6  server", "server", "giudizio.server_us"),
    ),
}


def tratti_pc(nome: str, prefissi: Sequence[str] = PREFISSI_SOLO_PC) -> Dict[str, Sequence[Tratto]]:
    """I tratti delle barre impilate di uno scenario "solo PC": interi per SRT, metà del giro per verso per TCP."""
    return TRATTI_PC_SRT if trasporto(nome, prefissi) == "srt" else TRATTI_PC


def prefisso(nome: str, prefissi: Sequence[str] = PREFISSI_SOLO_PC) -> str:
    """Il prefisso "solo PC" dello scenario ("srt", "wifi", ...), oppure "" se lo scenario usa il gateway."""
    return next((p for p in prefissi if nome == p or nome.startswith(f"{p}_")), "")


def trasporto(nome: str, prefissi: Sequence[str] = PREFISSI_SOLO_PC) -> str:
    """ "tcp" o "srt" se il nome lo dice (srt_..., <rete>_srt, <rete>_tcp), altrimenti ""."""
    trovato = prefisso(nome, prefissi)
    if trovato == "srt":
        return "srt"
    parti = nome[len(trovato):].split("_") if trovato else []
    return next((parte for parte in parti if parte in TRASPORTI), "")


def collegamento(nome: str, prefissi: Sequence[str] = PREFISSI_SOLO_PC) -> str:
    """Come erano collegati PC paziente e server in quello scenario, in parole (con il trasporto, se il nome lo dice)."""
    trovato = prefisso(nome, prefissi)
    if not trovato:
        return COLLEGAMENTO_GW
    testo = COLLEGAMENTI.get(trovato, f"{trovato}, senza i tempi del GW")
    via = trasporto(nome, prefissi)
    if trovato != "srt" and via:
        rete, _, resto = testo.partition(", ")
        testo = f"{rete}, {TRASPORTI[via]}" + (f", {resto}" if resto else "")
    if SENZA_TAILSCALE in nome.split("_"):
        testo = testo.replace(" + Tailscale", ", senza Tailscale (diretto su Internet)", 1)
    return testo


def valori_solo_pc(valori_pc: Dict[str, List[float]]) -> Dict[str, List[float]]:
    """I valori del PC (chiavi di VOCI_PC) con in più le chiavi usate dal report per gli scenari con il GW."""
    return {**valori_pc, **{chiave: list(valori_pc.get(da, [])) for chiave, da in _MAPPA.items()}}


def nome_cartella(usata: str) -> str:
    """"wifi_01_paziente_20261105_101010 (non valida: ...)" → il nome della cartella."""
    return usata.split(" (non valida", 1)[0]
