"""
REPORT_TESTO_PERDITA.PY - La sezione 5 del report (perdita) e i formati dei numeri
================================================================================
- sezione_perdita(): quanta perdita ha applicato davvero netem (contata dalle catture, vedi
  perdita_gateway.py), i PING degli orologi fuori da netem, cosa fa TCP negli scenari con perdita
  (formula di Mathis) e quanto aspettano le immagini dalla cattura;
- numero(), cella(), md(): i formati usati in tutto il testo del report (report_netem_testo.py).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from perdita_gateway import ESITI_TCP, VERSI, testo_pct

_NOMI_VERSI = {uscita: nome for uscita, _, nome in VERSI}


def sezione_perdita(dati: Dict[str, Any]) -> str:
    """La sezione 5: perdita applicata, PING, TCP e tempi dalla cattura."""
    righe = ["## 5. Perdita: quanto ha buttato netem e cosa fa TCP", "",
             "netem butta i pacchetti nella coda di uscita, prima del punto in cui tcpdump li registra: un pacchetto "
             f"dell'app (porta {dati.get('porte', {}).get('app', 8765)}) entrato da una scheda del GW e mai uscito "
             "dall'altra l'ha buttato netem. Il pacchetto si riconosce da IP, porte, IP id, seq TCP e lunghezza; quello "
             "che TCP rimanda ha un altro IP id, quindi conta a parte. Esito «come impostata» se i buttati sono quelli "
             "attesi entro 3 deviazioni standard (n·p ± 3·√(n·p·(1−p)), + 1 pacchetto); senza perdita impostata non "
             "deve sparire niente («nessuno buttato»). Con le perdite a raffica p è la perdita media del modello e "
             "la varianza si moltiplica per il suo fattore (le perdite vicine si somigliano); con la banda limitata "
             "netem butta anche i pacchetti che trovano la coda piena («anche la coda piena»). Contano solo i "
             "pacchetti entrati mentre registravano tutte e due le catture."]
    scenari = [s for s in dati["scenari"] if (s.get("perdita") or {}).get("app")]
    if not scenari:
        return "\n".join(righe + ["", "Nessuna cattura contata."])
    righe += ["", "| Scenario | Verso | Perdita impostata | Con dati: buttati / entrati | ACK puri: buttati / entrati "
              "| Tutti: buttati / entrati | Esito |", "|---|---|---|---|---|---|---|"]
    for s in scenari:
        for scheda, v in s["perdita"]["app"].items():
            verso = _NOMI_VERSI.get(scheda, scheda) + (" (UDP, SRT)" if s["perdita"].get("protocollo") == "UDP" else "")
            righe.append(f"| {md(s['nome'])} | {verso} | {testo_pct(v.get('impostata_pct'))} | "
                         f"{_conto(v, 'dati')} | {_conto(v, 'ack')} | {_conto(v, '')} | **{v['esito']}** |")
    ping = [s for s in dati["scenari"] if (s.get("perdita") or {}).get("ping")]
    if ping:
        porta = dati.get("porte", {}).get("orologio") or 8766
        righe += ["", f"PING degli orologi (porta {porta}, fuori da netem): non deve sparire nessun pacchetto, "
                  "nemmeno negli scenari con perdita.", "",
                  "| Scenario | Verso | Buttati / entrati | Esito |", "|---|---|---|---|"]
        righe += [f"| {md(s['nome'])} | {_NOMI_VERSI.get(scheda, scheda)} | {v['buttati']} / {v['entrati']} | "
                  f"**{v['esito']}** |" for s in ping for scheda, v in s["perdita"]["ping"].items()]
    righe += _attraversamento(scenari)
    righe += _tcp(dati)
    righe += _dalla_cattura(dati)
    return "\n".join(righe)


def numero(valore: Any) -> str:
    """Un numero con la virgola: 3 decimali sotto 1, altrimenti 2; "—" se manca."""
    if valore is None or valore == "":
        return "—"
    try:
        valore_float = float(valore)
    except (TypeError, ValueError):
        return str(valore)
    return (f"{valore_float:.3f}" if abs(valore_float) < 1 else f"{valore_float:.2f}").replace(".", ",")


def cella(statistica: Dict[str, Any]) -> str:
    """"mediana (p95)" in ms, oppure "—"."""
    mediana, p95 = statistica.get("mediana_ms"), statistica.get("p95_ms")
    return "—" if mediana is None else f"{numero(mediana)} ({numero(p95)})"


def md(testo: Any) -> str:
    """Testo sicuro dentro una tabella Markdown (la barra verticale chiuderebbe la cella)."""
    return str(testo).replace("|", "\\|")


def _attraversamento(scenari: List[Dict[str, Any]]) -> List[str]:
    righe = ["", "Quanto ci mette un pacchetto ad attraversare il GW (mediana, ms; con netem dentro c'è il ritardo). "
             "I pacchetti piccoli (ACK) dicono quanto costa il GW da solo nei due versi; quelli con dati verso il "
             "server sono i pezzi dei FRAME, che arrivano a raffica e si mettono in fila.", "",
             "| Scenario | Verso il server: con dati / ACK | Verso il PC: con dati / ACK |", "|---|---|---|"]
    for s in scenari:
        celle = []
        for scheda in ("ens1", "eno1"):
            v = s["perdita"]["app"].get(scheda) or {}
            celle.append(f"{_us(v.get('attraversamento_dati_us'))} / {_us(v.get('attraversamento_ack_us'))}")
        righe.append(f"| {md(s['nome'])} | " + " | ".join(celle) + " |")
    return righe


def _tcp(dati: Dict[str, Any]) -> List[str]:
    con_perdita = [s for s in dati["scenari"] if any(((s.get("perdita") or {}).get("impostata_pct") or {}).values())]
    if not con_perdita:
        return []
    righe = ["", "### Cosa fa TCP con la perdita", "",
             "A ogni pacchetto perso TCP lo rimanda e dimezza la quantità di dati che può avere in viaggio; poi la "
             "fa ricrescere un po' a ogni giro. Con perdita e RTT lunghi resta piccola: TCP porta al massimo circa "
             "MSS / RTT × 1,22 / √perdita (formula di Mathis, stima di ordine di grandezza; MSS = 1460 byte, RTT = "
             "rete + GW senza netem + i ritardi di netem, perdita verso il server). Se il video chiede di più, le "
             "immagini aspettano nel PC (cresce il giro PC ↔ GW e l'attesa prima di t1) e il PC ne butta una parte.",
             "", "| Scenario | RTT senza code (ms) | Perdita | Massimo di TCP (Mbit/s) | Video offerto (Mbit/s) | "
             "Spedito (Mbit/s) | Ci sta? | Esito del controllo |", "|---|---|---|---|---|---|---|---|"]
    for s in con_perdita:
        perdita, video = s["perdita"], s.get("video") or {}
        tcp = perdita.get("tcp") or {}
        regge = {True: "sì", False: "**no**", None: "—"}[tcp.get("regge")]
        esiti = sorted({c["esito"] for c in dati["controlli"] if c["scenario"] == s["nome"]
                        and c["chiave"] in ("giro_pc_gateway", "rete_gateway")})
        righe.append(f"| {md(s['nome'])} | {numero(tcp.get('rtt_ms'))} | {testo_pct(tcp.get('perdita_pct'))} | "
                     f"{numero(tcp.get('massimo_mbit_s'))} | {numero(tcp.get('offerto_mbit_s'))} | "
                     f"{numero(video.get('bitrate_mbit_s'))} | {regge} | {md(', '.join(esiti) or '—')} |")
    con_banda = [s["nome"] for s in con_perdita if ((s["perdita"].get("tcp") or {}).get("banda_mbit_s"))]
    a_raffica = [s["nome"] for s in con_perdita if ((s["perdita"].get("tcp") or {}).get("a_raffica"))]
    if con_banda:
        righe += ["", f"Con la banda limitata da netem ({md(', '.join(con_banda))}) «Ci sta?» confronta il video con il "
                  "più piccolo tra il massimo di TCP e la banda. netem conta anche le intestazioni dei pacchetti "
                  "(qualche %) e la stessa banda la dividono TCP e SRT: con la banda vicina al video, «sì» può essere "
                  "ottimista. Il giro PC ↔ GW lì non si giudica, quindi l'esito «TCP non regge» non si assegna."]
    if a_raffica:
        righe += ["", f"Con le perdite a raffica ({md(', '.join(a_raffica))}) la stima usa la perdita media: è "
                  "pessimista, perché TCP rallenta una volta per raffica, non per ogni pacchetto perso."]
    righe += [""]
    for s in con_perdita:
        spiegazione = (s.get("perdita") or {}).get("spiegazione")
        if spiegazione:
            esito = next((c["esito"] for c in dati["controlli"] if c["scenario"] == s["nome"]
                          and c["esito"] in ESITI_TCP), None)
            righe.append(f"- **{md(s['nome'])}**: {'**' + esito + '**: ' if esito else ''}{md(spiegazione)}.")
    return righe


def _dalla_cattura(dati: Dict[str, Any]) -> List[str]:
    scenari = [s for s in dati["scenari"] if s["misure"].get("cattura_mano", {}).get("mediana_ms") is not None]
    if not scenari:
        return []
    riferimento = next((s for s in scenari if s["nome"] == dati.get("riferimento")), None)
    righe = ["", "### Dalla cattura dell'immagine, non solo da t1", "",
             "Con la perdita le immagini aspettano anche **prima di t1**, nella coda di invio del PC: il ritardo vero "
             "visto dal paziente parte dalla cattura. Mediana (95° percentile) in ms, orologio del PC.", "",
             "| Scenario | cattura → t1 (attesa nel PC) | t1 → t11 | cattura → MANO al PC (t11) | cattura → mano "
             "applicata nel visore (stima) |", "|---|---|---|---|---|"]
    righe += [f"| {md(s['nome'])} | {cella(s['misure']['attesa_prima_t1'])} | {cella(s['misure']['totale_mano'])} | "
              f"{cella(s['misure']['cattura_mano'])} | {cella(s['misure']['cattura_visore'])} |" for s in scenari]
    if riferimento is not None:
        base = riferimento["misure"]["attesa_prima_t1"].get("mediana_ms")
        lunghe = [s for s in scenari if base is not None and (s["misure"]["attesa_prima_t1"].get("mediana_ms") or 0)
                  > base + 5]
        if lunghe:
            righe += ["", "Attesa prima di t1 molto più lunga che in " + md(riferimento["nome"]) + f" ({numero(base)} ms): "
                      + "; ".join(f"{md(s['nome'])} {numero(s['misure']['attesa_prima_t1']['mediana_ms'])} ms"
                                  for s in lunghe) + "."]
    return righe


def _conto(voce: Dict[str, Any], tipo: str) -> str:
    """"buttati / entrati (percentuale)" dei pacchetti con dati, degli ACK puri o di tutti (tipo "")."""
    prefisso = f"{tipo}_" if tipo else ""
    entrati = voce.get(f"{prefisso}entrati") or 0
    if not entrati:
        return "—"
    return f"{voce.get(f'{prefisso}buttati', 0)} / {entrati} ({testo_pct(voce.get(f'{prefisso}pct'))})"



def _us(valore_us: Optional[float]) -> str:
    """Un tempo in µs scritto in ms, come il resto del report."""
    return "—" if valore_us is None else numero(valore_us / 1000)
