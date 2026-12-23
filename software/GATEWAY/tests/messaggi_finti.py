"""Costruttori per i controlli: messaggi PL, buste WebSocket, flussi e catture finte."""

from __future__ import annotations

import csv
import json
import struct
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

from flussi_tcp import FlussoTcp, Verso
from pacchetti_tcp import FLAG_ACK, FLAG_SYN, SegmentoTcp
from scrivi_pcap import ScrittoreCattura, pacchetto_tcp

CHIAVE = b"\x11\x22\x33\x44"
RICHIESTA_HTTP = (b"GET /paziente HTTP/1.1\r\nHost: 10.10.2.2:8765\r\nUpgrade: websocket\r\n"
                  b"Connection: Upgrade\r\n\r\n")
RISPOSTA_HTTP = b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n\r\n"
PAZIENTE = ("10.10.1.2", 50000)
SERVER = ("10.10.2.2", 8765)
PAZIENTE_OROLOGIO = ("10.10.1.2", 50001)          # dal 04/11: i PING su una connessione a parte
SERVER_OROLOGIO = ("10.10.2.2", 8766)
Pezzo = Tuple[int, int, int]                      # (inizio, fine, orario in ns)
Flusso = Tuple[bytes, Sequence[Pezzo]]
Connessione = Tuple[Tuple[str, int], Tuple[str, int], Flusso, Flusso]   # PC, server, verso il server, verso il PC


def pl(tipo: int, frame_id: int, orari: Sequence[int], coda: bytes = b"") -> bytes:
    """Un messaggio PL: intestazione, orari e il resto."""
    return (struct.pack("<2sBBQ", b"PL", 1, tipo, frame_id)
            + struct.pack("<" + "q" * len(orari), *orari) + coda)


def frame(frame_id: int, t1: int, byte_jpeg: int = 3000) -> bytes:
    return pl(1, frame_id, (t1,), bytes((i * 7 + frame_id) % 251 for i in range(byte_jpeg)))


def mano(frame_id: int, t1: int, t4: int, t5: int) -> bytes:
    return pl(2, frame_id, (t1, t4, t5), struct.pack("<BB", 3, 20) + b"\x00" * 560)


def giudizio(frame_id: int, t1: int, t4: int, t6: int) -> bytes:
    return pl(3, frame_id, (t1, t4, t6), struct.pack("<bbbBf", 0, 0, 1, 1, 0.9))


def ping(seq: int, t_a: int) -> bytes:
    return pl(4, seq, (t_a,))


def pong(seq: int, t_a: int, t_b: int, t_c: int) -> bytes:
    return pl(5, seq, (t_a, t_b, t_c))


def busta(dati: bytes, mascherato: bool, codice: int = 0x2, fin: bool = True, rsv: int = 0,
          chiave: bytes = CHIAVE) -> bytes:
    """Un frame WebSocket (RFC 6455) con i dati, mascherati se va dal PC al server."""
    primo = (0x80 if fin else 0) | rsv | codice
    maschera = 0x80 if mascherato else 0
    if len(dati) < 126:
        testa = bytes([primo, maschera | len(dati)])
    elif len(dati) < 65536:
        testa = bytes([primo, maschera | 126]) + struct.pack(">H", len(dati))
    else:
        testa = bytes([primo, maschera | 127]) + struct.pack(">Q", len(dati))
    if not mascherato:
        return testa + dati
    return testa + chiave + bytes(valore ^ chiave[indice % 4] for indice, valore in enumerate(dati))


def pezzi_regolari(lunghezza: int, mss: int, tempo_iniziale: int, passo: int, da: int = 0) -> List[Pezzo]:
    """Taglia [da, lunghezza) in pacchetti da `mss` byte, uno ogni `passo` ns."""
    return [(inizio, min(inizio + mss, lunghezza), tempo_iniziale + indice * passo)
            for indice, inizio in enumerate(range(da, lunghezza, mss))]


def flusso(dati: bytes, pezzi: Sequence[Pezzo], isn: Optional[int] = 1000) -> FlussoTcp:
    """Un flusso fatto con i pezzi dati (isn=None: cattura partita a connessione aperta)."""
    risultato = FlussoTcp(Verso(*PAZIENTE, *SERVER), 0)
    base = 0 if isn is None else isn + 1
    if isn is not None:
        risultato.aggiungi(SegmentoTcp(0, *PAZIENTE, *SERVER, isn, FLAG_SYN, memoryview(b""), 0))
    for inizio, fine, tempo in sorted(pezzi, key=lambda p: p[2]):
        risultato.aggiungi(SegmentoTcp(tempo, *PAZIENTE, *SERVER, (base + inizio) & 0xFFFFFFFF, FLAG_ACK,
                                       memoryview(dati[inizio:fine]), fine - inizio))
    return risultato


def tempo_di(pezzi: Sequence[Pezzo], posizione: int) -> int:
    """L'orario del pezzo che contiene `posizione`."""
    return next(tempo for inizio, fine, tempo in pezzi if inizio <= posizione < fine)


def scrivi_cattura(percorso: Path, verso_server: Tuple[bytes, Sequence[Pezzo]],
                   verso_paziente: Tuple[bytes, Sequence[Pezzo]], isn: Tuple[int, int] = (1000, 9000),
                   formato: str = "pcap") -> None:
    """Una cattura con una connessione intera: SYN, SYN-ACK e i pezzi dei due versi, in ordine di orario."""
    scrivi_connessioni(percorso, [(PAZIENTE, SERVER, verso_server, verso_paziente)], isn, formato)


def scrivi_connessioni(percorso: Path, connessioni: Sequence[Connessione], isn: Tuple[int, int] = (1000, 9000),
                       formato: str = "pcap") -> None:
    """Una cattura con più connessioni intere (per esempio app e orologi tra gli stessi PC), in ordine di orario."""
    eventi = []
    for paziente, server, (dati_s, pezzi_s), (dati_p, pezzi_p) in connessioni:
        eventi += [(t, paziente, server, isn[0] + 1 + a, dati_s[a:b]) for a, b, t in pezzi_s]
        eventi += [(t, server, paziente, isn[1] + 1 + a, dati_p[a:b]) for a, b, t in pezzi_p]
    with ScrittoreCattura(percorso, formato=formato) as scrittore:
        for numero, (paziente, server, _, _) in enumerate(connessioni):
            scrittore.scrivi(1 + 2 * numero, pacchetto_tcp(*paziente, *server, isn[0], flag=FLAG_SYN))
            scrittore.scrivi(2 + 2 * numero, pacchetto_tcp(*server, *paziente, isn[1], flag=FLAG_SYN | FLAG_ACK))
        for tempo, da, verso, seq, dati in sorted(eventi, key=lambda e: e[0]):
            scrittore.scrivi(tempo, pacchetto_tcp(*da, *verso, seq, dati))


def _per_orario(blocchi: Sequence[Tuple[bytes, int]]) -> List[Tuple[bytes, int]]:
    """I messaggi in ordine di orario (i PING dentro la connessione delle immagini si aggiungono in fondo)."""
    return sorted(blocchi, key=lambda blocco: blocco[1])


def _in_fila(blocchi: Sequence[Tuple[bytes, int]]) -> Tuple[bytes, List[Pezzo]]:
    """Messaggi uno dopo l'altro, ognuno in un pacchetto con il suo orario → (flusso, pezzi)."""
    dati, pezzi = b"", []
    for blocco, tempo in blocchi:
        pezzi.append((len(dati), len(dati) + len(blocco), tempo))
        dati += blocco
    return dati, pezzi


def scrivi_prova_finta(catture: Path, pc: Path, nome: str, data_ora: str, frame_n: int = 3,
                       andata_gateway_us: int = 50, ritorno_gateway_us: int = 40, persi: int = 0,
                       netem: Tuple[str, str] = ("", ""), motivo_fine: str = "durata",
                       base_ns: Optional[int] = None, tcpdump: str = "completo", stato: str = "completo",
                       scrivi_catture: bool = True, scrivi_pc: bool = True, scosse_us: Sequence[int] = (),
                       ping_su: Optional[int] = None, ping_n: int = 3) -> None:
    """Una prova finta completa: la cartella delle catture del gateway e quella del PC paziente.

    Args:
        catture, pc: dove creare <nome>_gateway_<data_ora> e <nome>_paziente_<data_ora>.
        frame_n: quanti frame (uno ogni 33 ms), ognuno con MANO e GIUDIZIO.
        andata_gateway_us, ritorno_gateway_us: attraversamento del gateway nei due versi.
        persi: pacchetti persi da tcpdump (scritti nei suoi messaggi).
        netem: regola netem prima e dopo la prova ("" = nessuna).
        motivo_fine: come è finita la prova del PC.
        base_ns: t1 del primo frame; di solito ricavato da data_ora, così ogni prova ha i suoi t1.
        tcpdump: "completo", "senza_conteggi" (fermato di colpo) o "assente" (finto gateway).
        stato: stato del gateway "completo", "senza_dopo" o "assente".
        scrivi_catture, scrivi_pc: quali delle due cartelle creare.
        scosse_us: ritardo in più nel gateway verso il server, frame per frame (si ripete): fa jitter.
        ping_su: dove viaggiano i PING: None = nessun PING; 8765 = con le immagini (dentro netem, come fino al
            03/11: attraversano il gateway come i FRAME e le MANO); 8766 = connessione a parte (fuori da netem:
            50 µs all'andata e 40 al ritorno). Giro (t_d − t_a) − (t_c − t_b) fuori da netem = 2,39 ms.
        ping_n: quanti PING (uno ogni 33 ms, 5 ms dopo ogni frame).
    """
    us, ms = 1_000, 1_000_000
    if base_ns is None:
        base_ns = int(datetime.strptime(data_ora, "%Y%m%d_%H%M%S").replace(tzinfo=timezone.utc).timestamp()) * 10**9
    al_server_p, al_server_s = [(RICHIESTA_HTTP, 10)], [(RICHIESTA_HTTP, 11)]
    al_paziente_p, al_paziente_s = [(RISPOSTA_HTTP, 20)], [(RISPOSTA_HTTP, 19)]
    orologio = {"al_server_p": [(RICHIESTA_HTTP, 12)], "al_server_s": [(RICHIESTA_HTTP, 13)],
                "al_paziente_p": [(RISPOSTA_HTTP, 22)], "al_paziente_s": [(RISPOSTA_HTTP, 21)]}
    frame_pc, messaggi_pc, ricevute, ping_pc = [], [], [], []
    for k in range(frame_n):
        t1 = base_ns + k * 33 * ms
        t2 = t1 + 1 * ms
        t3 = t2 + (andata_gateway_us + (scosse_us[k % len(scosse_us)] if scosse_us else 0)) * us
        t4 = t3 + 500 * us
        t5, t6 = t4 + 14 * ms, t4 + 30 * ms
        t7, t8 = t5 + 300 * us, t6 + 300 * us
        t9, t10 = t7 + ritorno_gateway_us * us, t8 + ritorno_gateway_us * us
        t11, t12 = t9 + 500 * us, t10 + 500 * us
        busta_frame = busta(frame(k, t1, 1500), True)
        al_server_p.append((busta_frame, t2))
        al_server_s.append((busta_frame, t3))
        busta_mano, busta_giudizio = busta(mano(k, t1, t4, t5), False), busta(giudizio(k, t1, t4, t6), False)
        al_paziente_s += [(busta_mano, t7), (busta_giudizio, t8)]
        al_paziente_p += [(busta_mano, t9), (busta_giudizio, t10)]
        frame_pc.append([k, t1])
        messaggi_pc += [["mano", k, t1, t11], ["giudizio", k, t1, t12]]
        arrivo_us = (t11 - t1) / 1000 + 400
        ricevute.append(["mano", k, 800 + k, arrivo_us, arrivo_us + 8_000])
    in_banda = ping_su == SERVER[1]
    andata_ping, ritorno_ping = (andata_gateway_us, ritorno_gateway_us) if in_banda else (50, 40)
    for j in range(ping_n if ping_su is not None else 0):
        t_a = base_ns + j * 33 * ms + 5 * ms
        g1 = t_a + 1 * ms
        g2 = g1 + andata_ping * us
        t_b = g2 + 500 * us
        t_c = t_b + 100 * us
        g3 = t_c + 300 * us
        g4 = g3 + ritorno_ping * us
        t_d = g4 + 500 * us
        busta_ping, busta_pong = busta(ping(j, t_a), True), busta(pong(j, t_a, t_b, t_c), False)
        liste = ({"al_server_p": al_server_p, "al_server_s": al_server_s, "al_paziente_p": al_paziente_p,
                  "al_paziente_s": al_paziente_s} if in_banda else orologio)
        liste["al_server_p"].append((busta_ping, g1))
        liste["al_server_s"].append((busta_ping, g2))
        liste["al_paziente_s"].append((busta_pong, g3))
        liste["al_paziente_p"].append((busta_pong, g4))
        ping_pc.append([j, t_a, t_b, t_c, t_d])
    if scrivi_catture:
        cartella_gw = Path(catture) / f"{nome}_gateway_{data_ora}"
        cartella_gw.mkdir(parents=True)
        lati = {"lato_paziente_eno1.pcap": ("p", al_server_p, al_paziente_p),
                "lato_server_ens1.pcap": ("s", al_server_s, al_paziente_s)}
        for file_cattura, (lato, verso_server, verso_paziente) in lati.items():
            connessioni = [(PAZIENTE, SERVER, _in_fila(_per_orario(verso_server)),
                            _in_fila(_per_orario(verso_paziente)))]
            if ping_su is not None and not in_banda:
                connessioni.append((PAZIENTE_OROLOGIO, SERVER_OROLOGIO, _in_fila(orologio[f"al_server_{lato}"]),
                                    _in_fila(orologio[f"al_paziente_{lato}"])))
            scrivi_connessioni(cartella_gw / file_cattura, connessioni)
        if tcpdump != "assente":
            conteggi = f"{persi} packets dropped by kernel\n" if tcpdump == "completo" else ""
            for lato in ("paziente", "server"):
                (cartella_gw / f"tcpdump_lato_{lato}.txt").write_text(
                    "tcpdump: listening on eno1\n500 packets captured\n" + conteggi, encoding="utf-8")
        if stato != "assente":
            righe_stato = []
            momenti = ("prima",) if stato == "senza_dopo" else ("prima", "dopo")
            for momento, regola in zip(momenti, netem):
                righe_stato += [f"### {momento}: 2026-10-23T10:00:00", "### tc -s qdisc show"]
                if regola:
                    righe_stato += [f"qdisc netem 8001: dev ens1 root refcnt 2 limit 1000 {regola}",
                                    " Sent 0 bytes 0 pkt (dropped 0, overlimits 0 requeues 0)"]
                righe_stato.append("qdisc fq_codel 0: dev eno1 root refcnt 2 limit 10240p flows 1024")
            (cartella_gw / "stato_gateway.txt").write_text("\n".join(righe_stato) + "\n", encoding="utf-8")
    if scrivi_pc:
        cartella_pc = Path(pc) / f"{nome}_paziente_{data_ora}"
        cartella_pc.mkdir(parents=True)
        for nome_file, colonne, righe in (
            ("paziente_frame.csv", ["frame_id", "t1_ns"], frame_pc),
            ("paziente_messaggi.csv", ["tipo", "frame_id", "t1_ns", "t_arrivo_ns"], messaggi_pc),
            ("paziente_ping.csv", ["seq", "t_a_ns", "t_b_ns", "t_c_ns", "t_d_ns"], ping_pc),
            ("paziente_ricevute.csv", ["tipo", "frame_id", "rete_visore_us", "stima_arrivo_us", "stima_mostrato_us"],
             ricevute),
        ):
            with (cartella_pc / nome_file).open("w", newline="", encoding="utf-8") as file:
                scrittore = csv.writer(file)
                scrittore.writerow(colonne)
                scrittore.writerows(righe)
        riepilogo = {"motivo_fine": motivo_fine, "frame_inviati": frame_n, "fps_invio": 30.0,
                     "ricevute": {"mano": frame_n, "giudizio": frame_n}}
        (cartella_pc / "run_info.json").write_text(json.dumps({"riepilogo": riepilogo}), encoding="utf-8")
