"""
REPORT_NETEM_TESTO.PY - Il testo del report di report_netem.py
=============================================================
- testo_report(): il report in Markdown, dai dati che report_netem.py salva anche in report_netem.json;
  la sezione 5 (perdita) è in report_testo_perdita.py, i grafici in grafici_report.py;
- ascii_terminale(): un testo che il terminale di Windows sa scrivere (niente frecce né meno tipografico).

Nel Markdown i numeri hanno la virgola, come negli altri riepiloghi: 3 decimali sotto 1 ms, altrimenti 2.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List

from grafici_report import (FILE_BARRE, FILE_IMPILATE, FILE_NETEM, FILE_SCHEMA, FILE_SERVER, GRUPPI, TITOLI_ANELLI,
                            gruppi_usati)
from latenza_percepita import FILE_LATENZA, sezione
from report_testo_perdita import cella, md, numero, sezione_perdita
from server_report import PEZZI

_PEZZI_SERVER = tuple((chiave, etichetta) for chiave, etichetta, *_ in PEZZI)
MAX_COLONNE_SCENARI = 6     # tabelle "una colonna per scenario": oltre, si spezzano (vedi a_gruppi)

_SOSTITUZIONI = (("↔", "<->"), ("→", "->"), ("−", "-"), ("≤", "<="), ("≈", "~"), ("«", '"'), ("»", '"'),
                 ("×", "x"), ("±", "+/-"))
_ANELLI = (
    ("totale_mano", "GRAFICA: immagine → MANO al PC (t1 → t11)"),
    ("visore_applicata", "GRAFICA: immagine → mano applicata nel visore (stima)"),
    ("totale_giudizio", "RETE NEURALE: immagine → GIUDIZIO al PC (t1 → t12)"),
    ("server_mano", "server, grafica: MANO pronta (t4 → t5)"),
    ("server_giudizio", "server, rete neurale: GIUDIZIO pronto (t4 → t6)"),
)


def testo_report(dati: Dict[str, Any]) -> str:
    """Il report completo, sezione per sezione."""
    testa = _intestazione(dati)
    inizio = testa.index("## 1. ")             # la latenza percepita va subito dopo l'intestazione
    latenza = sezione(dati, _figura(dati, FILE_LATENZA, "Latenza percepita per scenario: mediana (barra), p95 "
                                                        "(barretta), mano applicata (rombo), sulle fasce del prof"),
                      numero, cella, md)
    parti = [testa[:inizio] + latenza + "\n\n" + testa[inizio:], _scenari(dati), _risultati(dati), _controllo(dati),
             sezione_perdita(dati), _jitter(dati), _orologi(dati), _da_controllare(dati), _metodo(dati), _file(dati)]
    return "\n\n".join(parti) + "\n"


def a_gruppi(scenari: List[Dict[str, Any]], quanti: int = MAX_COLONNE_SCENARI) -> List[List[Dict[str, Any]]]:
    """Gli scenari a gruppi di `quanti`: le tabelle con una colonna per scenario si spezzano in più tabelle, perché
    nel PDF oltre circa 6 colonne il testo va a capo lettera per lettera (36 scenari l'11/11)."""
    return [scenari[i:i + quanti] for i in range(0, len(scenari), quanti)]


def ascii_terminale(testo: str) -> str:
    """Il testo con frecce e simboli che il terminale di Windows (cp1252) non sa scrivere sostituiti."""
    for prima, dopo in _SOSTITUZIONI:
        testo = testo.replace(prima, dopo)
    return testo.encode("cp1252", errors="replace").decode("cp1252")


def _figura(dati: Dict[str, Any], file: str, didascalia: str) -> List[str]:
    """La riga dell'immagine e la sua didascalia (o una nota se il grafico non c'è)."""
    if file in (dati.get("grafici") or []):
        return ["", f"![{didascalia}]({file})"]
    return ["", f"_(grafico {file} non disponibile: {dati.get('nota_grafici') or 'nessun dato'})_"]


def _intestazione(dati: Dict[str, Any]) -> str:
    giorno = datetime.strptime(dati["data"], "%Y%m%d").strftime("%d/%m/%Y")
    prove = dati["prove"]
    righe = [f"# Report delle misure con netem — {giorno}", "",
             f"Creato il {dati['creato']} da `report_netem.py`. Prove trovate: {len(prove)}, usate: "
             f"{sum(1 for p in prove if p['usata'])}. **Leggi prima la sezione 8, \"Da controllare\".**", "",
             "## 1. Cosa è stato misurato", "",
             "```", "PC paziente ──► GW eno1 ──[netem]──► GW ens1 ──► SERVER IA",
             "  videocamera, visore       ◄──[netem]── eno1 ◄── ens1 ◄──   (MANO e GIUDIZIO)", "```", "",
             "Il PC paziente manda le immagini della videocamera al server IA passando dal gateway (GW). Il server "
             "rimanda la MANO (i punti della mano da disegnare) e il GIUDIZIO (esercizio fatto bene o no); il PC "
             "gira la MANO al visore. Sul GW netem trattiene i pacchetti in uscita verso il server (ens1) e verso "
             "il PC (eno1): ogni scenario è un'impostazione diversa di netem. Dal 04/11 netem tocca solo la "
             "connessione dell'app (porta 8765); i PING degli orologi viaggiano a parte (porta 8766)."]
    righe += _figura(dati, FILE_SCHEMA, "Schema dei punti di misura: t1-t12, dove agisce netem, la connessione dei "
                                        "PING")
    righe += ["", "**I due anelli.** Ogni immagine (FRAME) fa partire due risposte del server, che lavorano in "
              "parallelo e si misurano separatamente:", "",
              "```", "FRAME arriva (t4) → MediaPipe: 21 giunti ─┬─► MANO subito          (t5)  anello GRAFICA",
              "                                          └─► LSTM su 60 immagini  (t6)  anello RETE NEURALE", "```",
              "", "- **anello GRAFICA**: immagine → MANO al PC (t1 → t11) → mano applicata nel visore: è il ritardo "
              "che il paziente vede tra la mano vera e quella virtuale;",
              "- **anello RETE NEURALE**: immagine → GIUDIZIO al PC (t1 → t12): la valutazione del movimento, che "
              "può arrivare più tardi."]
    if dati.get("note"):
        righe += ["", f"Note: {dati['note']}"]
    if dati.get("includi_tutte"):
        righe += ["", "**Attenzione: dentro ci sono anche le prove che non valgono (--includi-tutte).**"]
    if not prove:
        righe += ["", "**Nessuna prova trovata per questo giorno**: controlla le cartelle in \"Da controllare\"."]
    return "\n".join(righe)


def _scenari(dati: Dict[str, Any]) -> str:
    righe = ["## 2. Scenari e prove", "",
             "Il netem è quello che il GW aveva davvero alla fine di ogni prova (letto da `stato_gateway.txt`).", "",
             "| Scenario | netem verso il server (ens1) | netem verso il PC (eno1) | Prove usate | Prove escluse (motivo) "
             "| Frame |", "|---|---|---|---|---|---|"]
    for s in dati["scenari"]:
        escluse = "; ".join(f"{nome}: {motivo}" for nome, motivo in s["prove_escluse"]) or "—"
        righe.append(f"| {md(s['nome'])} | {md(s['netem']['ens1'])} | {md(s['netem']['eno1'])} | "
                     f"{md(', '.join(s['prove_usate']) or '—')} | {md(escluse)} | {s['frame']} |")
    if not dati["scenari"]:
        righe.append("| — | — | — | — | — | 0 |")
    filtri = [s for s in dati["scenari"] if s.get("filtro_netem") and s["filtro_netem"] != "nessun netem"]
    if filtri:
        righe += ["", "Filtro di netem (quali pacchetti trattiene, da `stato_gateway.txt`): "
                  + "; ".join(f"{md(s['nome'])}: {md(s['filtro_netem'])}" for s in filtri) + "."]
    video = [s for s in dati["scenari"] if (s.get("video") or {}).get("immagini")]
    if video:
        righe += ["", "### Video: immagini al secondo e bitrate", "",
                  "Da `paziente_frame.csv` del PC (peso di ogni JPEG): bitrate = byte dei JPEG / durata (solo le "
                  "immagini, senza le intestazioni di WebSocket, TCP e IP, circa il 3 % in più). \"Offerto\" = quello "
                  "che la videocamera dava, contando anche le immagini buttate dal PC perché la rete non le portava via "
                  "(bitrate spedito × immagini spedite e buttate / spedite). MANO e GIUDIZIO pesano poche centinaia di "
                  "byte: il ritorno è sotto 0,3 Mbit/s.", "",
                  "| Scenario | Risoluzione | Immagini al secondo spedite | ... date dalla videocamera | Buttate dal PC | "
                  "Peso mediano (KiB) | Bitrate spedito (Mbit/s) | Bitrate offerto (Mbit/s) |",
                  "|---|---|---|---|---|---|---|---|"]
        for s in video:
            v = s["video"]
            righe.append(f"| {md(s['nome'])} | {md(v.get('risoluzione') or '—')} | {numero(v.get('immagini_s'))} | "
                         f"{numero(v.get('immagini_webcam_s'))} | {v.get('scartate') if v.get('scartate') is not None else '—'} | "
                         f"{numero(v.get('peso_mediano_kib'))} | **{numero(v.get('bitrate_mbit_s'))}** | "
                         f"{numero(v.get('bitrate_offerto_mbit_s'))} |")
    return "\n".join(righe)


def _risultati(dati: Dict[str, Any]) -> str:
    scenari = dati["scenari"]
    righe = ["## 3. Risultati principali", "",
             "Mediana (95° percentile) in ms, con i frame di tutte le prove usate di ogni scenario. La tabella "
             "completa da t1 a t12 (media, mediana, deviazione standard, p95) è in `tabella_risultati.md` "
             "(sezione 10; nel PDF è in appendice)."]
    if not scenari:
        return "\n".join(righe + ["", "Nessuno scenario con prove usate."])
    righe += ["", "### I due anelli affiancati", "",
              "| Scenario | " + " | ".join(etichetta for _, etichetta in _ANELLI) + " |", "|---|" + "---|" * len(_ANELLI)]
    righe += [f"| {md(s['nome'])} | " + " | ".join(cella(s["misure"][chiave]) for chiave, _ in _ANELLI) + " |"
              for s in scenari]
    righe += ["", "### Tutti i tempi principali"]
    for gruppo in a_gruppi(scenari):
        righe += ["", "| Misura | " + " | ".join(md(s["nome"]) for s in gruppo) + " |", "|---|" + "---|" * len(gruppo)]
        for chiave, etichetta in dati["etichette_misure"]:
            righe.append(f"| {etichetta} | " + " | ".join(cella(s["misure"][chiave]) for s in gruppo) + " |")
    righe += ["", "\"cattura\" = l'immagine esce dalla videocamera (`t_cattura_ns` del PC): da lì a t1 il PC la comprime e "
              "la mette in coda per l'invio. La videocamera aggiunge prima il suo ritardo (esposizione, elaborazione, USB), non misurato "
              "qui. Tutti questi tempi sono presi con l'orologio del PC."]
    righe += ["", "### Grafico a barre"]
    righe += _figura(dati, FILE_BARRE, "Mediana (barra) e 95° percentile (barretta) dei tempi principali, per "
                                       "scenario; gli scenari con perdita hanno un pannello con la loro scala")
    righe += ["", "### Barre impilate: da dove viene il tempo"]
    righe += _figura(dati, FILE_IMPILATE, "Ogni barra è la catena di uno scenario, tratto per tratto (media in ms). "
                                          "A righe i tratti stimati come metà del giro")
    righe += ["", "Per le barre impilate si usa la **media** di ogni tratto: la somma dei pezzi è proprio la media del "
              "totale (con la mediana non tornerebbe). I tratti tra due macchine (PC → GW, GW → server e ritorno) "
              "sono **stime**: metà del giro, andata = ritorno; dentro il GW e dentro il server i tempi sono esatti "
              "(un solo orologio). PC → visore: da t11 alla mano applicata, anch'esso stimato. I numeri:"]
    for anello, titolo in TITOLI_ANELLI.items():
        gruppi: Dict[tuple, List[Dict[str, Any]]] = {}       # scenari con gli stessi tratti (con o senza GW)
        for s in scenari:
            tratti = (s.get("scomposizione") or {}).get(anello, [])
            if tratti:
                gruppi.setdefault(tuple((t["tratto"], t["stima"]) for t in tratti), []).append(s)
        for tratti, del_gruppo in gruppi.items():
            intestazione = [f"{nome}{' (stima)' if stima else ''}" for nome, stima in tratti] + ["somma"]
            senza_gw = " — senza i tempi del GW (SRT, Wi-Fi, hotspot)" if del_gruppo[0].get("solo_pc") else ""
            righe += ["", f"**{titolo}**{senza_gw} (media, ms)", "",
                      "| Scenario | " + " | ".join(md(h) for h in intestazione) + " |",
                      "|---|" + "---|" * len(intestazione)]
            for s in del_gruppo:
                valori = [t["media_ms"] for t in s["scomposizione"][anello]]
                somma = sum(v for v in valori if v is not None) if any(v is not None for v in valori) else None
                righe.append(f"| {md(s['nome'])} | " + " | ".join(numero(v) for v in valori + [somma]) + " |")
    legenda = "; ".join(GRUPPI[g][0] for g in gruppi_usati(scenari))
    righe += ["", f"Colori delle barre impilate: {legenda}."]
    return "\n".join(righe + _collegamenti(dati) + _server(dati))


def _collegamenti(dati: Dict[str, Any]) -> List[str]:
    """Il confronto cavo + GW / SRT / Wi-Fi / hotspot (solo se ci sono scenari "solo PC")."""
    if not any(s.get("solo_pc") for s in dati["scenari"]):
        return []
    righe = ["", "### Collegamenti a confronto: cavo + GW, SRT, Wi-Fi, hotspot", "",
             "Per SRT, Wi-Fi e hotspot i tempi vengono solo da PC e server (le catture del GW non vedono le "
             "immagini su UDP, o non ci sono). \"Rete\" = (t11 − t1) − (t5 − t4), frame per frame: con il GW "
             "è rete + GW, senza GW è la sola rete PC ↔ server, con SRT comprende anche il ponte SRT e il suo buffer. "
             "Mediana (95° percentile) in ms; bitrate dal PC (solo JPEG) e, per SRT, entrato nel GW (UDP).", "",
             "| Scenario | Collegamento | netem | Rete | t1 → t11 | cattura → MANO al PC | t1 → t12 | Immagini al "
             "secondo | Bitrate (Mbit/s) |", "|---|---|---|---|---|---|---|---|---|"]
    for s in dati["scenari"]:
        video = s.get("video") or {}
        udp = ((s.get("perdita") or {}).get("app") or {}).get("ens1", {}).get("mbit_s") \
            if (s.get("perdita") or {}).get("protocollo") == "UDP" else None
        bitrate = numero(video.get("bitrate_mbit_s")) + (f" (UDP {numero(udp)})" if udp is not None else "")
        righe.append(f"| {md(s['nome'])} | {md(s.get('collegamento') or '—')} | {md(s['netem']['ens1'])} | "
                     f"{cella(s['misure']['rete_gateway'])} | {cella(s['misure']['totale_mano'])} | "
                     f"{cella(s['misure']['cattura_mano'])} | {cella(s['misure']['totale_giudizio'])} | "
                     f"{numero(video.get('immagini_s'))} | {bitrate} |")
    return righe


def _server(dati: Dict[str, Any]) -> List[str]:
    """Il confronto delle configurazioni del server: dove va il tempo tra t4 e t5 / t6."""
    scenari = [s for s in dati["scenari"] if (s.get("server") or {}).get("cartelle")]
    if not scenari:
        return []
    righe = ["", "### Il server: configurazioni e dove va il tempo", "",
             "Dai file del server IA (`server_frame.csv`, `server_giudizi.csv`), abbinati alle prove del PC con il t1 "
             "della prima immagine. Mediana in ms; tutti i tempi con l'orologio del server. MANO pronta (t4 → t5) = "
             "attesa in coda + decodifica + MediaPipe + scena (più pochi µs); la LSTM gira su un secondo thread, "
             "quindi il GIUDIZIO (t4 → t6) = attesa fino all'avvio della LSTM + LSTM. Gli scenari senza netem "
             "confrontano le configurazioni del server; negli altri il server lavora come nel suo scenario di base.",
             "", "| Scenario | Configurazione del server | Immagini al secondo in ingresso | "
             + " | ".join(etichetta for _, etichetta in _PEZZI_SERVER) + " |",
             "|---|---|---|" + "---|" * len(_PEZZI_SERVER)]
    for s in scenari:
        server = s["server"]
        righe.append(f"| {md(s['nome'])} | {md(server.get('configurazione') or '—')} | "
                     f"{numero(server.get('immagini_s'))} | "
                     + " | ".join(numero(server["mediane_ms"].get(chiave)) for chiave, _ in _PEZZI_SERVER) + " |")
    righe += _figura(dati, FILE_SERVER, "Dentro il server, per scenario: i pezzi della MANO e del GIUDIZIO (media, ms)")
    return righe


def _controllo(dati: Dict[str, Any]) -> str:
    riferimento = dati.get("riferimento")
    righe = ["## 4. Controllo di netem", "",
             "tcpdump registra i pacchetti in uscita **dopo** la coda di netem, quindi il ritardo compare dentro il "
             "gateway: l'andata t2 → t3 cresce del ritardo verso il server, il ritorno t7 → t9 del ritardo verso il "
             "PC, \"rete + gateway\" = (t11 − t1) − (t5 − t4) della somma (è l'RTT che stampa il PC paziente). I due giri "
             "senza il gateway non devono crescere: se crescono, netem è sulla scheda o sul filtro sbagliato. "
             "Crescita = mediana dello scenario − mediana del riferimento (uno scenario senza netem, scelto tempo per "
             "tempo: t2 → t3 e t7 → t9 bastano le catture del GW).", "",
             "Esito OK se la crescita è entro la tolleranza dall'attesa: max(1 ms, 10 % dell'attesa); per i tempi del "
             "FRAME (t2 → t3 e rete + gateway) almeno 2,5 × il jitter di ens1, perché con `rate 10gbit` netem non "
             "riordina e l'ultimo pezzo TCP di un FRAME porta circa il massimo di più ritardi a caso. t1 → t11 è solo "
             "informazione: contiene anche il server, che cambia con o senza la mano davanti alla videocamera. Gli scenari "
             "con il video su SRT (e quelli senza GW) non entrano: il ponte SRT aggiunge il suo buffer. Negli "
             "scenari con perdita «TCP non regge» vuol dire: il giro PC ↔ GW è cresciuto e netem ha buttato quanto "
             "impostato (sezione 5), quindi non è un errore di misura; «TCP rimanda i pacchetti persi» è lo stesso "
             "quando la banda basterebbe (stima di Mathis): il ritardo viene dalle attese delle ritrasmissioni.", "",
             "Giro PING (porta 8766): dal 04/11 i PING degli orologi viaggiano su una connessione a parte, che netem "
             "non tocca (richiesta del prof: netem solo sui flussi dell'app). Il loro giro, (t_d − t_a) − (t_c − t_b) "
             "da `paziente_ping.csv`, non deve crescere, nemmeno con la sola perdita. «non applicabile» = il controllo "
             "non vale per quello scenario: il motivo è sotto la tabella (per il giro PING: in quelle prove i PING "
             "viaggiavano ancora sulla connessione delle immagini, porta 8765, quindi dentro netem).", "",
             f"Riferimento principale (senza netem): **{md(riferimento)}**." if riferimento else
             "**Nessuno scenario senza netem con dei dati**: si danno solo i valori assoluti, da confrontare a mano "
             "con l'attesa."]
    if not dati["controlli"]:
        return "\n".join(righe + ["", "Nessuno scenario con netem noto: niente da controllare."])
    righe += ["", "| Scenario | Tempo | Attesa (ms) | Tolleranza (± ms) | Mediana (ms) | Riferimento (ms) | "
              "Crescita (ms) | Esito |", "|---|---|---|---|---|---|---|---|"]
    for c in dati["controlli"]:
        base = "—" if c.get("riferimento") is None else f"{numero(c['riferimento_ms'])} ({md(c['riferimento'])})"
        righe.append(f"| {md(c['scenario'])} | {c['misura']} | {numero(c['atteso_ms'])} | "
                     f"{numero(c.get('tolleranza_ms'))} | {numero(c['misurato_ms'])} | {base} | "
                     f"{numero(c['crescita_ms'])} | **{c['esito']}** |")
    note = dict.fromkeys((c["scenario"], c["nota"]) for c in dati["controlli"] if c.get("nota"))
    if note:
        righe += [""] + [f"- **{md(scenario)}**, «non applicabile»: {md(nota)}." for scenario, nota in note]
    righe += _figura(dati, FILE_NETEM, "Controllo di netem: crescita misurata e attesa (scenari senza perdita)")
    con_jitter = [s for s in dati["scenari"] if s.get("jitter_nominale_ms")]
    if con_jitter:
        righe += ["", "Jitter di netem: deviazione standard dell'andata dentro il GW (t2 → t3) e jitter impostato. "
                  "Non è un esito: un FRAME si misura sul suo ultimo pezzo TCP, che porta circa il massimo di più "
                  "ritardi a caso, quindi la deviazione misurata viene di solito più piccola.", "",
                  "| Scenario | Jitter impostato (ms) | Deviazione standard t2 → t3 (ms) |", "|---|---|---|"]
        righe += [f"| {md(s['nome'])} | {numero(s['jitter_nominale_ms'])} | {numero(s['dev_std_andata_ms'])} |"
                  for s in con_jitter]
    return "\n".join(righe)


def _jitter(dati: Dict[str, Any]) -> str:
    scenari = [s for s in dati["scenari"] if s.get("jitter")]
    righe = ["## 6. Jitter", "",
             "Quanto cambia ogni tempo da un frame al successivo: |differenza| tra frame consecutivi, media "
             "(95° percentile) in ms, da `riepilogo.md` della giornata. I tratti in un solo verso valgono anche "
             "senza orologi sincronizzati (lo scarto costante si cancella)."]
    if not scenari:
        return "\n".join(righe + ["", "Nessun jitter calcolato."])
    for gruppo in a_gruppi(scenari):
        righe += ["", "| Jitter | " + " | ".join(md(s["nome"]) for s in gruppo) + " |", "|---|" + "---|" * len(gruppo)]
        for chiave, etichetta in dati["etichette_jitter"]:
            celle = [s["jitter"].get(chiave, {}) for s in gruppo]
            righe.append(f"| {etichetta} | " + " | ".join(
                cella({"mediana_ms": c.get("medio"), "p95_ms": c.get("p95")}) for c in celle) + " |")
    rfc = [s for s in dati["scenari"] if s.get("jitter_rfc3550")]
    if rfc:
        righe += ["", "### Jitter come in RFC 3550 (RTP)", "",
                  "Le differenze sono le stesse della tabella sopra (D = differenza tra i tempi di due messaggi "
                  "vicini). Cambia come si fa la media:", "",
                  "- **|D| medio** (sopra, IPDV di RFC 3393): la media semplice, ogni coppia di messaggi conta uguale;",
                  "- **J di RFC 3550**: una media che \"dimentica\". A ogni messaggio J fa 1/16 della strada verso la "
                  "nuova |D|: J = J + (|D| − J) / 16. Quindi J segue soprattutto gli ultimi ~16 messaggi (mezzo "
                  "secondo a 30 img/s): è il numero che un ricevitore RTP mette nei suoi rapporti.", "",
                  "Per ogni prova: **J medio** = la media di J lungo la prova (per una prova stabile è circa |D| "
                  "medio), **J finale** = J a fine prova. Se J finale è lontano da J medio, il jitter è cambiato "
                  "durante la prova. Qui sotto la media delle prove di ogni scenario: J medio (J finale), in ms."]
        for gruppo in a_gruppi(rfc):
            righe += ["", "| Jitter RFC 3550 | " + " | ".join(md(s["nome"]) for s in gruppo) + " |",
                      "|---|" + "---|" * len(gruppo)]
            for chiave, etichetta in dati["etichette_jitter"]:
                celle = [s["jitter_rfc3550"].get(chiave, {}) for s in gruppo]
                righe.append(f"| {etichetta} | " + " | ".join(
                    cella({"mediana_ms": c.get("media_ms"), "p95_ms": c.get("finale_ms")}) for c in celle) + " |")
    return "\n".join(righe)


def _orologi(dati: Dict[str, Any]) -> str:
    righe = ["## 7. Orologi del PC paziente e del server", "",
             "Da `controllo_orologi.py`, con i PING dell'app (una volta al secondo). Dal 04/11 i PING viaggiano su "
             "una connessione a parte, fuori da netem, e l'incertezza non deve crescere con netem. Prima viaggiavano "
             "con le immagini: con netem ci mettevano di più e l'incertezza cresceva almeno quanto il ritardo (lì "
             "\"non si può dire\" era normale, contava lo scenario senza netem). I tempi del report sono quasi tutti "
             "presi con un orologio solo (sezione 9)."]
    if not dati["orologi"]:
        return "\n".join(righe + ["", "Nessuna prova usata con la cartella del PC paziente."])
    righe += ["", "| Prova | Scenario | Scarto server − PC (ms) | Incertezza (ms) | Deriva (µs/s) | Giudizio |",
              "|---|---|---|---|---|---|"]
    righe += [f"| {md(o['prova'])} | {md(o['scenario'])} | {numero(o['scarto_ms'])} | {numero(o['incertezza_ms'])} "
              f"| {numero(o['deriva_us_s'])} | {md(o['giudizio'])} |" for o in dati["orologi"]]
    return "\n".join(righe)


def _da_controllare(dati: Dict[str, Any]) -> str:
    avvisi = list(dict.fromkeys(dati["avvisi"]))
    righe = ["## 8. Da controllare", ""]
    return "\n".join(righe + ([f"- {md(a)}" for a in avvisi] if avvisi else ["Niente da segnalare."]))


def _metodo(dati: Dict[str, Any]) -> str:
    return "\n".join([
        "## 9. Note di metodo", "",
        "- **Esatti e stime.** Esatto = inizio e fine presi dallo stesso orologio: dentro il gateway (t3 − t2, "
        "t9 − t7, orologio del GW), dentro il server (t5 − t4), i totali t11 − t1 e t12 − t1 e i tempi dalla cattura "
        "(orologio del PC) e i giri di andata e ritorno. I tratti in un solo verso tra due macchine (tabella completa "
        "e barre impilate) sono stime: metà del giro.",
        "- **Dove si vede netem.** Il ritardo sta dentro l'attraversamento del gateway, quindi i giri \"PC ↔ gateway\""
        " e \"gateway ↔ server\" (che lo escludono) non crescono; crescono t2 → t3, t7 → t9, rete + gateway, t1 → t11 "
        "e t1 → t12. \"Rete + gateway\" = (t11 − t1) − (t5 − t4), frame per frame, è l'RTT che stampa il PC paziente "
        "(\"rete PC-server andata+ritorno\").",
        "- **Jitter e perdita.** Con il jitter netem non riordina i pacchetti (`rate 10gbit`): la mediana di un FRAME "
        "(t2 → t3, rete + gateway) viene sopra il ritardo impostato, di circa 1-2 volte il jitter. Con la perdita TCP "
        "rimanda i pacchetti persi e rallenta l'invio: se la rete non basta più per il video, le immagini si accodano "
        "già nel PC (cresce il giro PC ↔ gateway, e anche l'attesa prima di t1) e il ritardo arriva a centinaia di ms. "
        "Il report lo riconosce («TCP non regge», sezione 5) contando dalle catture i pacchetti buttati da netem.",
        "- **Il netem di altro utente e il filtro.** `02G-netem-vr.sh` usa la stessa coda `30: parent 1:3` del nostro: li "
        "distingue solo il filtro di tc, che `stato_gateway.txt` contiene dal 04/11 (prima no: per quelle catture il "
        "report non può distinguerli). Dal 04/11 `02G-netem-plp.sh` manda in netem solo la connessione TCP dell'app "
        "(porta 8765) e dal 05/11 anche il video su SRT (UDP 8767 fino al 09/11, UDP 1234 dal 10/11): due filtri u32 per scheda. `gw_netem.sh` e "
        "`02G-netem-plp.sh` si rifiutano di partire sopra un netem che non è il nostro.",
        "- **Validità.** Una prova vale se il PC ha finito per durata, tcpdump non ha perso pacchetti, netem non è "
        "cambiato durante la prova e la cattura contiene quasi tutti i FRAME: dettagli in `riepilogo.md`.",
        "- **Visore.** \"Applicata\" = quando il visore mette la mano nella scena, non quando l'occhio la vede: "
        "disegno e schermo aggiungono almeno un fotogramma (16,7 ms a 60 Hz), non misurato. In modo DIRETTA la "
        "mano si applica appena arriva; in FLUIDA passa da un buffer (circa 36–50 ms in più).",
    ])


def _file(dati: Dict[str, Any]) -> str:
    giornata = dati["cartelle"].get("giornata")
    righe = ["## 10. File", ""]
    if giornata:
        righe += [f"- [riepilogo della giornata]({giornata}/riepilogo.md): prove, validità, misure e jitter per scenario",
                  f"- [tabella dei risultati]({giornata}/tabella_risultati.md): da t1 a t12, per scenario",
                  f"- `{giornata}/`: i risultati completi di ogni prova (CSV per frame)"]
    righe += ["- `report_netem.json`: tutti i numeri di questo report"]
    if dati.get("pdf"):
        righe += [f"- `{dati['pdf']}`: questo report in PDF, con le immagini e la tabella completa in appendice"]
    righe += [f"- `{f}`" for f in dati.get("grafici") or []]
    righe += ["", f"Catture: `{dati['cartelle']['catture']}`  ", f"PC paziente: `{dati['cartelle']['paziente']}`"]
    if dati.get("appendici"):
        righe += ["", "## Appendici", "",
                  "In fondo al PDF, ognuna su una pagina nuova:", ""]
        righe += [f"- [{md(titolo)}]({file})" for file, titolo in dati["appendici"]]
    return "\n".join(righe)
