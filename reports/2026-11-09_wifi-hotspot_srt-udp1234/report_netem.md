# Report delle misure senza GW del 09/11/2026: Wi-Fi eduroam e hotspot del telefono, con e senza Tailscale

Creato il 09/11/2026 da `report_netem.py` (tempi da PC paziente e server IA) e ripulito per una giornata senza GW: non
ci sono catture né netem. Prove: 7 da 90 secondi, 6 usate. `wifits_srt_01` è esclusa dalle tabelle per un blocco di
circa 30 secondi (sezione 4); le sue statistiche SRT restano nell'appendice dei ponti. **Leggi prima la sezione 4,
"Da controllare".**

## Latenza percepita (punto 5 del prof)


**Latenza percepita = dal pacchetto emesso dal PC (t1) all'arrivo del pacchetto della grafica (MANO) al visore.** È una **stima**: (inoltro del PC − t1) + metà del giro PC ↔ visore, dalle ricevute che il visore rimanda al PC, perché l'orologio del visore non è sincronizzato con quello del PC. Il giro PC ↔ visore (cavo USB-C) è circa 1,80 ms (mediana; tra 1,62 e 2,01 ms secondo lo scenario), quindi la stima può sbagliare al massimo di circa 1 ms.

Fasce del prof: sotto 50 ms inavvertibile; 50–100 ms avvertibile, usabile; 100–150 ms utilizzo difficoltoso; oltre 150 ms inutilizzabile. Il business plan v4 è più largo: "inaccettabile" solo oltre 200 ms.

| Scenario | Collegamento | Latenza percepita, mediana (p95) in ms | Fascia della mediana | Fascia del p95 | Mano applicata nel visore, mediana (p95) in ms |
|---|---|---|---|---|---|
| hotspot5g_senzats_srt | hotspot del telefono (Wi-Fi + rete mobile), senza Tailscale (diretto su Internet), video su SRT (UDP), senza GW | 230,32 (242,65) | **inutilizzabile** | inutilizzabile | 240,23 (252,28) |
| hotspot5g_srt | hotspot del telefono (Wi-Fi + rete mobile) + Tailscale, video su SRT (UDP), senza GW | 273,46 (286,28) | **inutilizzabile** | inutilizzabile | 282,74 (299,14) |
| hotspot5g_tcp | hotspot del telefono (Wi-Fi + rete mobile) + Tailscale, video su TCP, senza GW | 79,81 (101,60) | **avvertibile, usabile** | utilizzo difficoltoso | 88,45 (108,57) |
| wifits_srt | Wi-Fi + Tailscale, video su SRT (UDP), senza GW | 291,98 (337,59) | **inutilizzabile** | inutilizzabile | 301,93 (334,93) |
| wifits_tcp | Wi-Fi + Tailscale, video su TCP, senza GW | 91,65 (298,05) | **avvertibile, usabile** | inutilizzabile | 101,20 (275,28) |

![Latenza percepita per scenario: mediana (barra), p95 (barretta), mano applicata (rombo), sulle fasce del prof](grafico_latenza_percepita.png)

"Mano applicata" comprende anche l'attesa dentro il visore prima di metterla nella scena: in modo DIRETTA è solo l'attesa del prossimo aggiornamento della scena. Il disegno sullo schermo aggiunge almeno un fotogramma (16,7 ms a 60 Hz), che qui non è misurato. Vale anche per le prove su SRT, Wi-Fi e hotspot, che usano le stesse ricevute.

## 1. Cosa è stato misurato

```
Wi-Fi:     PC paziente ──eduroam──► Politecnico ──► ripetitore Tailscale (DERP, Parigi) ──► SERVER IA (Tailscale)
hotspot:   PC paziente ──Wi-Fi──► telefono ──rete mobile──► Internet ──► Tailscale diretto ──► SERVER IA (Tailscale)
senza TS:  PC paziente ──Wi-Fi──► telefono ──rete mobile──► Internet ──► SRT su UDP 1234 ──► SERVER IA 192.0.2.117
           (videocamera USB e visore sul cavo USB-C del PC paziente)
```

Il PC paziente manda le immagini della videocamera al server IA, che rimanda la MANO (i punti della mano da disegnare)
e il GIUDIZIO (esercizio fatto bene o no); il PC gira la MANO al visore. È la ripetizione delle prove del 06/11, con
SRT su **UDP 1234** (era 8767), i rinvii di TCP contati sul PC paziente e, in più, una prova SRT dall'hotspot
**senza Tailscale**. Il server è sempre `vid-onnx` (MediaPipe in modo video + rete neurale con ONNX).

- **Wi-Fi (eduroam)**: Tailscale non si collega diretto e passa dal ripetitore di Parigi (il 06/11 era Norimberga):
  andata e ritorno 66–69 ms (mediana dei PING per prova). Il ripetitore porta i pacchetti dentro una connessione TCP:
  **le prove SRT su Wi-Fi sono SRT dentro TCP**, non SRT su UDP.
- **Hotspot del telefono + Tailscale**: Tailscale va diretto al server (192.0.2.117, porta 41641); RTT 54–55 ms
  dai PING. La tecnologia radio (5G o 4G, SA o NSA), la banda e il segnale non sono disponibili: il Field Test
  dell'iPhone dà errore.
- **Hotspot senza Tailscale** (`hotspot5g_senzats_srt`): Tailscale spento, il ponte del PC paziente apre la sessione
  SRT direttamente verso 192.0.2.117:1234. Il server ha visto arrivare il PC da 203.0.113.2:47465, l'indirizzo
  pubblico dell'operatore (NAT). RTT 49,8 ms (sonde del ponte). È la prova dell'UC2 senza tunnel.
- Reti, subnet, indirizzi e percorsi sono nell'appendice "reti, subnet e percorsi".

**I due anelli.** Ogni immagine (FRAME) fa partire due risposte del server, che lavorano in parallelo:

```
FRAME arriva (t4) → MediaPipe: 21 giunti ─┬─► MANO subito          (t5)  anello GRAFICA
                                          └─► LSTM su 60 immagini  (t6)  anello RETE NEURALE
```

- **anello GRAFICA**: immagine → MANO al PC (t1 → t11) → mano nel visore: il ritardo tra la mano vera e quella virtuale;
- **anello RETE NEURALE**: immagine → GIUDIZIO al PC (t1 → t12).

Lo schema dei punti di misura (t1–t12) è in `schema_punti_misura.md`.

## 2. Scenari e prove



| Scenario | Prove usate | Frame |
|---|---|---|
| hotspot5g_senzats_srt | hotspot5g_senzats_srt_01 | 2701 |
| hotspot5g_srt | hotspot5g_srt_01 | 2700 |
| hotspot5g_tcp | hotspot5g_tcp_01 | 2694 |
| wifits_srt | wifits_srt_02 | 2700 |
| wifits_tcp | wifits_tcp_01, wifits_tcp_02 | 5263 |


### Video: immagini al secondo e bitrate

Da `paziente_frame.csv` del PC (peso di ogni JPEG): bitrate = byte dei JPEG / durata (solo le immagini, senza le intestazioni di WebSocket, TCP e IP, circa il 3 % in più). "Offerto" = quello che la videocamera dava, contando anche le immagini buttate dal PC perché la rete non le portava via (bitrate spedito × immagini spedite e buttate / spedite). MANO e GIUDIZIO pesano poche centinaia di byte: il ritorno è sotto 0,3 Mbit/s.

| Scenario | Risoluzione | Immagini al secondo spedite | ... date dalla videocamera | Buttate dal PC | Peso mediano (KiB) | Bitrate spedito (Mbit/s) | Bitrate offerto (Mbit/s) |
|---|---|---|---|---|---|---|---|
| hotspot5g_senzats_srt | 640×480 | 30,01 | 30,01 | 0 | 34,70 | **8,52** | 8,52 |
| hotspot5g_srt | 640×480 | 30,00 | 30,00 | 0 | 34,80 | **8,54** | 8,54 |
| hotspot5g_tcp | 640×480 | 30,00 | 30,01 | 1 | 34,90 | **8,56** | 8,56 |
| wifits_srt | 640×480 | 30,00 | 30,00 | 0 | 35,80 | **8,79** | 8,79 |
| wifits_tcp | 640×480 | 29,29 | 30,01 | 129 | 35,80 | **8,60** | 8,81 |

Bitrate 8,5–8,8 Mbit/s (JPEG di 34,7–35,8 KiB), tra il 05/11 (7,5–8,0 Mbit/s, in laboratorio) e il 06/11 (8,3–9,1 Mbit/s): il peso di un JPEG dipende da cosa inquadra la videocamera e dalla luce.

## 3. Risultati principali


Mediana (95° percentile) in ms, con i frame di tutte le prove usate di ogni scenario.

### I due anelli affiancati

| Scenario | GRAFICA: immagine → MANO al PC (t1 → t11) | GRAFICA: immagine → mano applicata nel visore (stima) | RETE NEURALE: immagine → GIUDIZIO al PC (t1 → t12) | server, grafica: MANO pronta (t4 → t5) | server, rete neurale: GIUDIZIO pronto (t4 → t6) |
|---|---|---|---|---|---|
| hotspot5g_senzats_srt | 228,97 (240,73) | 240,23 (252,28) | 233,10 (245,21) | 11,89 (13,38) | 16,48 (18,39) |
| hotspot5g_srt | 272,28 (285,05) | 282,74 (299,14) | 275,99 (288,19) | 12,07 (14,87) | 16,75 (19,38) |
| hotspot5g_tcp | 78,68 (100,10) | 88,45 (108,57) | 84,92 (104,46) | 12,01 (16,17) | 16,45 (21,06) |
| wifits_srt | 290,89 (336,57) | 301,93 (334,93) | 294,95 (353,88) | 12,01 (16,62) | 16,71 (21,06) |
| wifits_tcp | 90,69 (297,07) | 101,20 (275,28) | 95,14 (308,68) | 11,99 (15,26) | 16,42 (20,29) |

### Tutti i tempi principali

| Misura | hotspot5g_senzats_srt | hotspot5g_srt | hotspot5g_tcp | wifits_srt | wifits_tcp |
|---|---|---|---|---|---|
| t1 → t11  immagine → mano tornata al PC | 228,97 (240,73) | 272,28 (285,05) | 78,68 (100,10) | 290,89 (336,57) | 90,69 (297,07) |
| t1 → t12  immagine → giudizio | 233,10 (245,21) | 275,99 (288,19) | 84,92 (104,46) | 294,95 (353,88) | 95,14 (308,68) |
| rete PC ↔ server: (t11 − t1) − (t5 − t4) | 216,94 (228,46) | 259,83 (272,47) | 66,00 (86,47) | 278,64 (312,05) | 78,48 (282,21) |
| server, MANO pronta (t4 → t5) | 11,89 (13,38) | 12,07 (14,87) | 12,01 (16,17) | 12,01 (16,62) | 11,99 (15,26) |
| server, GIUDIZIO pronto (t4 → t6) | 16,48 (18,39) | 16,75 (19,38) | 16,45 (21,06) | 16,71 (21,06) | 16,42 (20,29) |
| t1 → MANO arrivata nel visore: latenza percepita (stima) | 230,32 (242,65) | 273,46 (286,28) | 79,81 (101,60) | 291,98 (337,59) | 91,65 (298,05) |
| t1 → mano applicata nel visore (stima) | 240,23 (252,28) | 282,74 (299,14) | 88,45 (108,57) | 301,93 (334,93) | 101,20 (275,28) |
| giro PC ↔ visore (ricevuta) | 2,01 (6,96) | 1,84 (4,95) | 1,69 (4,74) | 1,80 (4,22) | 1,62 (4,41) |
| cattura → t1: attesa nel PC prima di partire | 1,57 (2,71) | 1,76 (3,09) | 1,49 (2,68) | 1,65 (3,03) | 1,54 (3,98) |
| cattura → MANO al PC (t11) | 230,63 (242,23) | 274,20 (286,91) | 80,33 (101,52) | 292,92 (338,46) | 92,36 (311,70) |
| cattura → GIUDIZIO al PC (t12) | 235,09 (246,93) | 278,03 (290,21) | 86,48 (106,31) | 296,88 (355,62) | 96,75 (325,47) |
| cattura → mano applicata nel visore (stima) | 242,00 (253,93) | 284,71 (301,26) | 90,08 (110,31) | 303,79 (336,11) | 102,93 (288,13) |

"cattura" = l'immagine esce dalla videocamera (`t_cattura_ns` del PC): da lì a t1 il PC la comprime e la mette in coda per l'invio. La videocamera aggiunge prima il suo ritardo (esposizione, elaborazione, USB), non misurato qui. Tutti questi tempi sono presi con l'orologio del PC.

### Grafico a barre

![Mediana (barra) e 95° percentile (barretta) dei tempi principali, per scenario; gli scenari con perdita hanno un pannello con la loro scala](grafico_barre_tempi.png)

### Barre impilate: da dove viene il tempo

![Ogni barra è la catena di uno scenario, tratto per tratto (media in ms). A righe i tratti stimati come metà del giro](grafico_barre_impilate.png)

Per le barre impilate si usa la **media** di ogni tratto: la somma dei pezzi è proprio la media del totale (con la mediana non tornerebbe). I tratti tra PC e server (andata e ritorno) sono **stime**: metà del giro, andata = ritorno; dentro il server i tempi sono esatti (un solo orologio). Con SRT il giro resta intero: i due versi hanno buffer diversi (andata 2,5 × RTT, ritorno 20 ms). PC → visore: da t11 alla mano applicata, anch'esso stimato. I numeri:

**Anello GRAFICA: immagine → MANO al PC → visore** — senza i tempi del GW (SRT, Wi-Fi, hotspot) (media, ms)

| Scenario | rete PC ↔ server, andata + ritorno con i buffer SRT | t4 → t5  server | t11 → mano applicata nel visore (stima) | somma |
|---|---|---|---|---|
| hotspot5g_senzats_srt | 217,24 | 12,08 | 10,26 | 239,58 |
| hotspot5g_srt | 260,44 | 12,38 | 9,58 | 282,40 |
| wifits_srt | 303,95 | 19,28 | 6,62 | 329,85 |

**Anello GRAFICA: immagine → MANO al PC → visore** — senza i tempi del GW (SRT, Wi-Fi, hotspot) (media, ms)

| Scenario | t1 → t4  PC → server (stima) | t4 → t5  server | t5 → t11  server → PC (stima) | t11 → mano applicata nel visore (stima) | somma |
|---|---|---|---|---|---|
| hotspot5g_tcp | 34,13 | 12,73 | 34,13 | 8,51 | 89,51 |
| wifits_tcp | 54,37 | 12,88 | 54,37 | 5,92 | 127,53 |

**Anello RETE NEURALE: immagine → GIUDIZIO al PC (t1 → t12)** — senza i tempi del GW (SRT, Wi-Fi, hotspot) (media, ms)

| Scenario | rete PC ↔ server, andata + ritorno con i buffer SRT | t4 → t6  server | somma |
|---|---|---|---|
| hotspot5g_senzats_srt | 217,22 | 16,75 | 233,97 |
| hotspot5g_srt | 259,45 | 17,07 | 276,52 |
| wifits_srt | 303,72 | 24,11 | 327,83 |

**Anello RETE NEURALE: immagine → GIUDIZIO al PC (t1 → t12)** — senza i tempi del GW (SRT, Wi-Fi, hotspot) (media, ms)

| Scenario | t1 → t4  PC → server (stima) | t4 → t6  server | t6 → t12  server → PC (stima) | somma |
|---|---|---|---|---|
| hotspot5g_tcp | 34,61 | 17,21 | 34,61 | 86,44 |
| wifits_tcp | 54,59 | 17,38 | 54,59 | 126,55 |

Colori delle barre impilate: server (esatto); rete lato PC: PC ↔ GW, o PC ↔ server senza GW (stima: metà del giro); PC → visore, mano applicata (stima); rete PC ↔ server con SRT (esatto, intero). Le medie di `wifits_tcp` sono storte dai blocchi brevi tra il secondo 10 e il 30 (rete PC → server 54,4 ms di media contro 39,2 ms di metà mediana): per questo scenario valgono le mediane (sezione 4).

### Collegamenti a confronto: Wi-Fi e hotspot, TCP e SRT, con e senza Tailscale

Tutti i tempi vengono da PC e server. "Rete" = (t11 − t1) − (t5 − t4), frame per frame: la rete PC ↔ server; con SRT comprende anche i due ponti e il buffer di SRT. Sul Wi-Fi (ripetitore DERP) SRT viaggia dentro TCP. Mediana (95° percentile) in ms; bitrate dal PC (solo JPEG).

| Scenario | Collegamento | Rete | t1 → t11 | cattura → MANO al PC | t1 → t12 | Immagini al secondo | Bitrate (Mbit/s) |
|---|---|---|---|---|---|---|---|
| hotspot5g_senzats_srt | hotspot del telefono (Wi-Fi + rete mobile), senza Tailscale (diretto su Internet), video su SRT (UDP), senza GW | 216,94 (228,46) | 228,97 (240,73) | 230,63 (242,23) | 233,10 (245,21) | 30,01 | 8,52 |
| hotspot5g_srt | hotspot del telefono (Wi-Fi + rete mobile) + Tailscale, video su SRT (UDP), senza GW | 259,83 (272,47) | 272,28 (285,05) | 274,20 (286,91) | 275,99 (288,19) | 30,00 | 8,54 |
| hotspot5g_tcp | hotspot del telefono (Wi-Fi + rete mobile) + Tailscale, video su TCP, senza GW | 66,00 (86,47) | 78,68 (100,10) | 80,33 (101,52) | 84,92 (104,46) | 30,00 | 8,56 |
| wifits_srt | Wi-Fi + Tailscale, video su SRT (UDP), senza GW | 278,64 (312,05) | 290,89 (336,57) | 292,92 (338,46) | 294,95 (353,88) | 30,00 | 8,79 |
| wifits_tcp | Wi-Fi + Tailscale, video su TCP, senza GW | 78,48 (282,21) | 90,69 (297,07) | 92,36 (311,70) | 95,14 (308,68) | 29,29 | 8,60 |

### Il server: configurazioni e dove va il tempo

Dai file del server IA (`server_frame.csv`, `server_giudizi.csv`), abbinati alle prove del PC con il t1 della prima immagine. Mediana in ms; tutti i tempi con l'orologio del server. MANO pronta (t4 → t5) = attesa in coda + decodifica + MediaPipe + scena (più pochi µs); la LSTM gira su un secondo thread, quindi il GIUDIZIO (t4 → t6) = attesa fino all'avvio della LSTM + LSTM. Il server è lo stesso in tutte le prove (`vid-onnx`): i suoi tempi non dipendono dalla rete.

| Scenario | Configurazione del server | Immagini al secondo in ingresso | attesa in coda | decodifica JPEG | MediaPipe (21 giunti) | ossa e scena | MANO pronta (t4 → t5) | t4 → avvio della LSTM | LSTM | GIUDIZIO pronto (t4 → t6) |
|---|---|---|---|---|---|---|---|---|---|---|
| hotspot5g_senzats_srt | MediaPipe video, LSTM onnx-cpu | 30,01 | 0,070 | 1,16 | 9,66 | 0,613 | 11,89 | 12,26 | 3,83 | 16,48 |
| hotspot5g_srt | MediaPipe video, LSTM onnx-cpu | 30,00 | 0,070 | 1,16 | 9,82 | 0,611 | 12,07 | 12,45 | 3,89 | 16,75 |
| hotspot5g_tcp | MediaPipe video, LSTM onnx-cpu | 30,02 | 0,070 | 1,16 | 9,74 | 0,609 | 12,01 | 12,31 | 3,71 | 16,45 |
| wifits_srt | MediaPipe video, LSTM onnx-cpu | 29,99 | 0,070 | 1,17 | 9,76 | 0,611 | 12,01 | 12,40 | 3,90 | 16,71 |
| wifits_tcp | MediaPipe video, LSTM onnx-cpu | 29,32 | 0,071 | 1,15 | 9,72 | 0,604 | 11,99 | 12,29 | 3,72 | 16,42 |

![Dentro il server, per scenario: i pezzi della MANO e del GIUDIZIO (media, ms)](grafico_server.png)

## 4. Da controllare

- **`wifits_srt_01`, esclusa dalle tabelle**: tra il secondo 10 e il secondo 40 il flusso si è bloccato (ritardi
  fino a 12 s; mediana della prova 372 ms, p95 11,4 s; PING con mediana 348 ms). SRT ha visto mancare il 17,6 % dei
  pacchetti (14 162 su 80 506) e ne ha rimandati 66 015 (4,7 per mancante). Il Wi-Fi passava dal ripetitore DERP
  (SRT dentro TCP): il blocco è nel percorso attraverso il ripetitore, non è una perdita misurata della rete Wi-Fi.
  Le sue statistiche SRT sono nell'appendice dei ponti; per `wifits_srt` vale `wifits_srt_02`.
- **`wifits_tcp`**: in tutte e due le prove blocchi brevi tra il secondo 10 e il 30 (ritardi fino a 0,8 s in
  `wifits_tcp_01` e 1,5 s in `wifits_tcp_02`); il PC ha buttato 129 immagini. La mediana (90,7 ms) è come il 06/11,
  il p95 (297 ms) no: per questo il p95 è in fascia "inutilizzabile". Anche le **medie** delle barre impilate ne
  escono storte: per questo scenario valgono le mediane.
- **`hotspot5g_srt`**: una delle tre sonde RTT del ponte è venuta 581 ms; la mediana delle sonde (66,7 ms) ha portato
  il buffer a 167 ms, contro 128–140 ms del 06/11. Per questo la latenza è 273 ms invece di 242.
- **Prova senza Tailscale**: i PING degli orologi viaggiavano sulla connessione principale, quindi dentro SRT
  (`--porta-orologio 0`): il loro giro (217 ms) comprende i buffer di SRT. Lo scarto tra gli orologi e i tratti in un
  solo verso di questa prova non sono affidabili; i tempi totali (t1 → t11, t1 → t12, latenza percepita) sì.
- **Orologi**: fuori dal laboratorio PC paziente e server non condividono l'orologio. Non cambia i tempi totali né
  il server, che usano un solo orologio; sono invece stime i tratti in un verso delle barre impilate (metà del giro).
- **Dati del Wi-Fi** (rete, banda, segnale): la posizione di Windows era spenta, quindi non ci sono.
- **Dati radio del telefono**: il Field Test dell'iPhone dà errore; tecnologia, banda e RSRP/SINR non sono disponibili.
- **Rinvii TCP**: contati sul PC paziente prima e dopo ogni prova TCP; sono nell'appendice "rinvii di TCP".

## 5. Note di metodo

- **Esatti e stime.** Esatto = inizio e fine presi dallo stesso orologio: dentro il server (t5 − t4), i totali t11 − t1
  e t12 − t1, i tempi dalla cattura (orologio del PC) e i giri di andata e ritorno. I tratti in un solo verso (barre
  impilate) sono stime: metà del giro.
- **Rete.** "Rete" = (t11 − t1) − (t5 − t4), frame per frame: senza GW è la rete PC ↔ server; con SRT comprende anche i
  due ponti e il buffer di SRT.
- **Tailscale e pacchetti.** Tailscale porta pacchetti IP fino a 1280 byte (non 1500): con Tailscale i ponti SRT
  mandano pacchetti da 1200 byte; senza Tailscale quelli normali da 1316 byte. Verificato nelle statistiche del ponte
  del server.
- **SRT.** Su UDP 1234. Una sola sessione per prova, aperta dal ponte del PC paziente (caller) verso il ponte del server
  (listener): andata e ritorno viaggiano sulla stessa sessione, con buffer diversi nei due versi (andata 2,5 × RTT,
  ritorno 20 ms).
- **Rinvii TCP.** Contatori di Windows (`netstat -s`) letti prima e dopo ogni prova TCP: ritrasmessi / trasmessi.
  Sono di tutto il PC e, con il ripetitore DERP, contano anche la connessione TCP verso il ripetitore.
- **Visore.** "Applicata" = quando il visore mette la mano nella scena; disegno e schermo aggiungono almeno un
  fotogramma (16,7 ms a 60 Hz), non misurato. Oggi sempre in DIRETTA.

## 6. File

- `report_netem.json`: tutti i numeri di questo report
- grafici: `grafico_latenza_percepita.png`, `grafico_barre_tempi.png`, `grafico_barre_impilate.png`, `grafico_server.png`
- schema dei punti di misura: `schema_punti_misura.md` (con il GW e senza GW)

PC paziente: `temp\pcpaziente_20261109_misure` (`wifits_srt_01` in `escluse_20261109\`); server IA:
`SERVER IA GPU\misure\vid-onnx_20261109_*`; ponte SRT del server: `PONTE SRT\misure\*_ponte_server_20261109_*`.

## Appendici

In fondo al PDF, ognuna su una pagina nuova:

- [reti, subnet e percorsi](appendice_reti.md)
- [i rinvii di TCP del PC paziente](appendice_rinvii_tcp.md)
- [le statistiche dei ponti SRT](appendice_srt_ponti.md)
