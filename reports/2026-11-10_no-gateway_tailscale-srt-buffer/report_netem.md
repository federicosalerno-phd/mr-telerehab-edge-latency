# Report delle misure senza GW del 10/11/2026: punti 4, 5, 6 e 7c delle istruzioni del prof

Creato il 10/11/2026 da `report_netem.py` (tempi da PC paziente e server IA) e ripulito per una giornata senza GW: non
ci sono catture né netem. Prove valide: 18 da 90 secondi (3 sul Wi-Fi, 15 sull'hotspot del telefono), più la diagnosi
di eduroam (punto 7c). Escluse: la prova generale di 15 s e la prima `hotspot5g_srt_B125_01`, interrotta dopo 9 s dalla
rete mobile (sezione 4). **Leggi prima la sezione 4, "Da controllare".**

## Latenza percepita (definizione del prof)


**Latenza percepita = dal pacchetto emesso dal PC (t1) all'arrivo del pacchetto della grafica (MANO) al visore.** È una **stima**: (inoltro del PC − t1) + metà del giro PC ↔ visore, dalle ricevute che il visore rimanda al PC, perché l'orologio del visore non è sincronizzato con quello del PC. Il giro PC ↔ visore (cavo USB-C) è circa 2,23 ms (mediana; tra 1,79 e 2,50 ms secondo lo scenario), quindi la stima può sbagliare al massimo di circa 1 ms.

Fasce del prof: sotto 50 ms inavvertibile; 50–100 ms avvertibile, usabile; 100–150 ms utilizzo difficoltoso; oltre 150 ms inutilizzabile. Il business plan v4 è più largo: "inaccettabile" solo oltre 200 ms.

| Scenario | Collegamento | Latenza percepita, mediana (p95) in ms | Fascia della mediana | Fascia del p95 | Mano applicata nel visore, mediana (p95) in ms |
|---|---|---|---|---|---|
| hotspot5g_senzats_srt_B100 | hotspot del telefono (Wi-Fi + rete mobile), senza Tailscale (diretto su Internet), video su SRT (UDP), senza GW | 195,61 (205,26) | **inutilizzabile** | inutilizzabile | 202,25 (216,47) |
| hotspot5g_senzats_srt_B125 | hotspot del telefono (Wi-Fi + rete mobile), senza Tailscale (diretto su Internet), video su SRT (UDP), senza GW | 217,34 (230,69) | **inutilizzabile** | inutilizzabile | 226,18 (241,02) |
| hotspot5g_senzats_srt_B75 | hotspot del telefono (Wi-Fi + rete mobile), senza Tailscale (diretto su Internet), video su SRT (UDP), senza GW | 169,06 (185,48) | **inutilizzabile** | inutilizzabile | 177,10 (191,87) |
| hotspot5g_senzats_srt_B75R75 | hotspot del telefono (Wi-Fi + rete mobile), senza Tailscale (diretto su Internet), video su SRT (UDP), senza GW | 219,88 (228,97) | **inutilizzabile** | inutilizzabile | 228,30 (241,76) |
| hotspot5g_senzats_tcp | hotspot del telefono (Wi-Fi + rete mobile), senza Tailscale (diretto su Internet), video su TCP, senza GW | 73,34 (88,40) | **avvertibile, usabile** | avvertibile, usabile | 82,24 (97,85) |
| hotspot5g_srt_B125 | hotspot del telefono (Wi-Fi + rete mobile) + Tailscale, video su SRT (UDP), senza GW | 218,10 (232,17) | **inutilizzabile** | inutilizzabile | 227,77 (244,29) |
| hotspot5g_tcp | hotspot del telefono (Wi-Fi + rete mobile) + Tailscale, video su TCP, senza GW | 76,50 (93,71) | **avvertibile, usabile** | avvertibile, usabile | 85,45 (103,11) |
| wifits_srt | Wi-Fi + Tailscale, video su SRT (UDP), senza GW | 278,29 (419,38) | **inutilizzabile** | inutilizzabile | 286,41 (427,25) |
| wifits_tcp | Wi-Fi + Tailscale, video su TCP, senza GW | 84,43 (123,05) | **avvertibile, usabile** | utilizzo difficoltoso | 91,88 (112,10) |

![Latenza percepita per scenario: mediana (barra), p95 (barretta), mano applicata (rombo), sulle fasce del prof](grafico_latenza_percepita.png)

"Mano applicata" comprende anche l'attesa dentro il visore prima di metterla nella scena: in modo DIRETTA è solo l'attesa del prossimo aggiornamento della scena. Il disegno sullo schermo aggiunge almeno un fotogramma (16,7 ms a 60 Hz), che qui non è misurato. Vale anche per le prove su SRT, Wi-Fi e hotspot, che usano le stesse ricevute.

## 1. Cosa è stato misurato

```
Wi-Fi:      PC paziente ──eduroam──► Politecnico ──► ripetitore Tailscale (DERP, Parigi) ──► SERVER IA (Tailscale)
hotspot TS: PC paziente ──Wi-Fi──► iPhone ──rete mobile──► Internet ──► Tailscale diretto ──► SERVER IA (Tailscale)
senza TS:   PC paziente ──Wi-Fi──► iPhone ──rete mobile──► Internet ──► 192.0.2.117 (TCP 8765, SRT su UDP 1234)
            (videocamera USB e visore sul cavo USB-C del PC paziente)
```

Il PC paziente manda le immagini della videocamera al server IA, che rimanda la MANO (i punti della mano da disegnare)
e il GIUDIZIO (esercizio fatto bene o no); il PC gira la MANO al visore. Server sempre `vid-onnx` (MediaPipe in modo
video + rete neurale con ONNX). Le prove seguono le istruzioni del prof del 10/11 (punti 3–7):

- **punto 4, ripetizioni**: una TCP e due SRT sul Wi-Fi, due TCP e due SRT sull'hotspot con Tailscale, da mettere
  insieme a quelle del 09/11;
- **punto 5, costo del solo Tailscale**: sull'hotspot, a parità di buffer SRT (125 ms fisso), con e senza Tailscale,
  alternate; in più lo stesso confronto in TCP, perché la porta 8765 risulta aperta da Internet;
- **punto 6, buffer SRT**: sull'hotspot senza Tailscale, buffer di andata fisso a 75, 100 e 125 ms (circa 1,5 / 2 /
  2,5 × RTT), alternati, 2 prove ciascuno; in più la variante con il ritorno a 75 ms;
- **punto 7c**: da eduroam il server non si raggiunge senza Tailscale, né diretto né con eduVPN (sezione 4).

Dettagli dei collegamenti:

- **Wi-Fi (eduroam)**: Tailscale non si collega diretto e passa dal ripetitore di Parigi (64–70 ms di andata e
  ritorno). Il ripetitore porta i pacchetti dentro una connessione TCP: **le prove SRT su Wi-Fi sono SRT dentro TCP**.
- **Hotspot + Tailscale**: diretto (192.0.2.117:41641 visto dal PC; il server vede il PC da 203.0.113.1).
- **Hotspot senza Tailscale**: il server ha visto arrivare il PC da **203.0.113.1**, l'indirizzo pubblico
  dell'operatore. **La porta TCP 8765 (app) e la 8766 (orologi) si raggiungono da Internet**: verificato con
  `Test-NetConnection` e con le prove. Per questo, senza Tailscale, i PING degli orologi viaggiano sulla loro
  connessione e si hanno anche i tratti (punto 5.5).
- **Buffer SRT**: sul Wi-Fi 2,5 × RTT dalle sonde (168–169 ms); sull'hotspot fisso (`--latenza-ms`), così il confronto
  del punto 5 non dipende dalle sonde. Ritorno 20 ms (75 ms nelle prove `B75R75`).
- I dati radio del telefono (punto 7b) mancano: non c'era un Android, e il Field Test dell'iPhone dà errore.
- Reti, indirizzi e percorsi sono nell'appendice "reti, subnet e percorsi".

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
| hotspot5g_senzats_srt_B100 | hotspot5g_senzats_srt_B100_01, hotspot5g_senzats_srt_B100_02 | 5401 |
| hotspot5g_senzats_srt_B125 | hotspot5g_senzats_srt_B125_01, hotspot5g_senzats_srt_B125_01, hotspot5g_senzats_srt_B125_02 | 8098 |
| hotspot5g_senzats_srt_B75 | hotspot5g_senzats_srt_B75_01, hotspot5g_senzats_srt_B75_02 | 5398 |
| hotspot5g_senzats_srt_B75R75 | hotspot5g_senzats_srt_B75R75_01, hotspot5g_senzats_srt_B75R75_02 | 5395 |
| hotspot5g_senzats_tcp | hotspot5g_senzats_tcp_01, hotspot5g_senzats_tcp_02 | 5383 |
| hotspot5g_srt_B125 | hotspot5g_srt_B125_01, hotspot5g_srt_B125_02 | 5401 |
| hotspot5g_tcp | hotspot5g_tcp_02, hotspot5g_tcp_03 | 5391 |
| wifits_srt | wifits_srt_03, wifits_srt_04 | 5401 |
| wifits_tcp | wifits_tcp_03 | 2696 |

`hotspot5g_senzats_srt_B125` mette insieme 3 prove: le due previste (18:17 e 18:37) e una in più alle 18:11, completa e con la stessa mediana (sezione 4).


### Video: immagini al secondo e bitrate

Da `paziente_frame.csv` del PC (peso di ogni JPEG): bitrate = byte dei JPEG / durata (solo le immagini, senza le intestazioni di WebSocket, TCP e IP, circa il 3 % in più). "Offerto" = quello che la videocamera dava, contando anche le immagini buttate dal PC perché la rete non le portava via (bitrate spedito × immagini spedite e buttate / spedite). MANO e GIUDIZIO pesano poche centinaia di byte: il ritorno è sotto 0,3 Mbit/s.

| Scenario | Risoluzione | Immagini al secondo spedite | ... date dalla videocamera | Buttate dal PC | Peso mediano (KiB) | Bitrate spedito (Mbit/s) | Bitrate offerto (Mbit/s) |
|---|---|---|---|---|---|---|---|
| hotspot5g_senzats_srt_B100 | 640×480 | 30,00 | 30,00 | 0 | 20,80 | **5,10** | 5,10 |
| hotspot5g_senzats_srt_B125 | 640×480 | 29,99 | 29,99 | 0 | 20,60 | **5,06** | 5,06 |
| hotspot5g_senzats_srt_B75 | 640×480 | 29,98 | 29,98 | 0 | 20,70 | **5,09** | 5,09 |
| hotspot5g_senzats_srt_B75R75 | 640×480 | 29,96 | 29,96 | 0 | 20,70 | **5,08** | 5,08 |
| hotspot5g_senzats_tcp | 640×480 | 29,97 | 29,97 | 0 | 20,90 | **5,13** | 5,13 |
| hotspot5g_srt_B125 | 640×480 | 30,00 | 30,00 | 0 | 20,90 | **5,16** | 5,16 |
| hotspot5g_tcp | 640×480 | 30,00 | 30,00 | 0 | 21,00 | **5,16** | 5,16 |
| wifits_srt | 640×480 | 30,00 | 30,00 | 0 | 21,00 | **5,15** | 5,15 |
| wifits_tcp | 640×480 | 30,00 | 30,01 | 1 | 20,80 | **5,09** | 5,09 |

Bitrate 5,1–5,2 Mbit/s (JPEG di 20,6–21,0 KiB), più basso del 09/11 (8,5–8,8 Mbit/s, JPEG di 35 KiB): il peso di un JPEG dipende da cosa inquadra la videocamera e dalla luce.

## 3. Risultati principali


Mediana (95° percentile) in ms, con i frame di tutte le prove usate di ogni scenario.

### I due anelli affiancati

| Scenario | GRAFICA: immagine → MANO al PC (t1 → t11) | GRAFICA: immagine → mano applicata nel visore (stima) | RETE NEURALE: immagine → GIUDIZIO al PC (t1 → t12) | server, grafica: MANO pronta (t4 → t5) | server, rete neurale: GIUDIZIO pronto (t4 → t6) |
|---|---|---|---|---|---|
| hotspot5g_senzats_srt_B100 | 193,96 (203,64) | 202,25 (216,47) | 197,56 (207,23) | 11,16 (11,90) | 15,23 (16,21) |
| hotspot5g_senzats_srt_B125 | 215,79 (229,10) | 226,18 (241,02) | 219,55 (232,37) | 11,05 (11,82) | 15,07 (16,09) |
| hotspot5g_senzats_srt_B75 | 167,63 (183,37) | 177,10 (191,87) | 171,57 (187,49) | 11,21 (12,26) | 15,30 (16,87) |
| hotspot5g_senzats_srt_B75R75 | 218,06 (226,79) | 228,30 (241,76) | 222,16 (230,23) | 11,13 (11,79) | 15,17 (16,04) |
| hotspot5g_senzats_tcp | 71,95 (86,75) | 82,24 (97,85) | 76,15 (90,75) | 11,23 (12,56) | 15,29 (16,84) |
| hotspot5g_srt_B125 | 216,82 (230,76) | 227,77 (244,29) | 220,56 (234,34) | 11,11 (11,84) | 15,14 (16,12) |
| hotspot5g_tcp | 75,12 (92,42) | 85,45 (103,11) | 79,35 (96,42) | 11,31 (12,79) | 15,38 (17,15) |
| wifits_srt | 277,14 (417,81) | 286,41 (427,25) | 281,32 (420,84) | 11,04 (11,76) | 15,04 (15,69) |
| wifits_tcp | 83,02 (121,83) | 91,88 (112,10) | 86,79 (125,11) | 11,03 (12,53) | 15,03 (16,37) |

### Tutti i tempi principali

**Hotspot senza Tailscale**

| Misura | hotspot5g_senzats_srt_B75 | hotspot5g_senzats_srt_B100 | hotspot5g_senzats_srt_B125 | hotspot5g_senzats_srt_B75R75 | hotspot5g_senzats_tcp |
|---|---|---|---|---|---|
| t1 → t11  immagine → mano tornata al PC | 167,63 (183,37) | 193,96 (203,64) | 215,79 (229,10) | 218,06 (226,79) | 71,95 (86,75) |
| t1 → t12  immagine → giudizio | 171,57 (187,49) | 197,56 (207,23) | 219,55 (232,37) | 222,16 (230,23) | 76,15 (90,75) |
| rete PC ↔ server: (t11 − t1) − (t5 − t4) | 156,30 (171,32) | 182,72 (192,05) | 204,64 (217,84) | 206,90 (215,58) | 60,53 (75,37) |
| server, MANO pronta (t4 → t5) | 11,21 (12,26) | 11,16 (11,90) | 11,05 (11,82) | 11,13 (11,79) | 11,23 (12,56) |
| server, GIUDIZIO pronto (t4 → t6) | 15,30 (16,87) | 15,23 (16,21) | 15,07 (16,09) | 15,17 (16,04) | 15,29 (16,84) |
| t1 → MANO arrivata nel visore: latenza percepita (stima) | 169,06 (185,48) | 195,61 (205,26) | 217,34 (230,69) | 219,88 (228,97) | 73,34 (88,40) |
| t1 → mano applicata nel visore (stima) | 177,10 (191,87) | 202,25 (216,47) | 226,18 (241,02) | 228,30 (241,76) | 82,24 (97,85) |
| giro PC ↔ visore (ricevuta) | 2,24 (6,26) | 2,28 (7,32) | 2,25 (6,72) | 2,50 (8,73) | 2,01 (6,19) |
| cattura → t1: attesa nel PC prima di partire | 1,35 (2,62) | 1,43 (2,62) | 1,35 (2,44) | 1,37 (2,28) | 1,41 (3,14) |
| cattura → MANO al PC (t11) | 169,16 (184,89) | 195,48 (205,36) | 217,30 (230,77) | 219,73 (228,40) | 73,70 (88,41) |
| cattura → GIUDIZIO al PC (t12) | 173,18 (189,89) | 199,07 (208,82) | 221,05 (234,11) | 223,68 (231,91) | 77,84 (92,31) |
| cattura → mano applicata nel visore (stima) | 178,51 (193,55) | 203,77 (218,08) | 227,57 (242,52) | 229,79 (243,22) | 83,80 (99,60) |

**Hotspot con Tailscale e Wi-Fi**

| Misura | hotspot5g_srt_B125 | hotspot5g_tcp | wifits_srt | wifits_tcp |
|---|---|---|---|---|
| t1 → t11  immagine → mano tornata al PC | 216,82 (230,76) | 75,12 (92,42) | 277,14 (417,81) | 83,02 (121,83) |
| t1 → t12  immagine → giudizio | 220,56 (234,34) | 79,35 (96,42) | 281,32 (420,84) | 86,79 (125,11) |
| rete PC ↔ server: (t11 − t1) − (t5 − t4) | 205,66 (219,46) | 63,67 (80,28) | 265,96 (405,93) | 71,97 (106,67) |
| server, MANO pronta (t4 → t5) | 11,11 (11,84) | 11,31 (12,79) | 11,04 (11,76) | 11,03 (12,53) |
| server, GIUDIZIO pronto (t4 → t6) | 15,14 (16,12) | 15,38 (17,15) | 15,04 (15,69) | 15,03 (16,37) |
| t1 → MANO arrivata nel visore: latenza percepita (stima) | 218,10 (232,17) | 76,50 (93,71) | 278,29 (419,38) | 84,43 (123,05) |
| t1 → mano applicata nel visore (stima) | 227,77 (244,29) | 85,45 (103,11) | 286,41 (427,25) | 91,88 (112,10) |
| giro PC ↔ visore (ricevuta) | 2,01 (5,76) | 1,89 (5,62) | 1,79 (4,45) | 2,23 (6,08) |
| cattura → t1: attesa nel PC prima di partire | 1,48 (2,80) | 1,36 (2,63) | 1,71 (2,92) | 1,60 (2,94) |
| cattura → MANO al PC (t11) | 218,55 (232,63) | 76,73 (93,91) | 279,04 (419,72) | 84,78 (123,54) |
| cattura → GIUDIZIO al PC (t12) | 222,19 (236,09) | 80,92 (98,14) | 283,03 (422,90) | 88,52 (126,96) |
| cattura → mano applicata nel visore (stima) | 229,37 (246,00) | 87,06 (104,67) | 288,22 (429,03) | 93,64 (114,09) |


"cattura" = l'immagine esce dalla videocamera (`t_cattura_ns` del PC): da lì a t1 il PC la comprime e la mette in coda per l'invio. La videocamera aggiunge prima il suo ritardo (esposizione, elaborazione, USB), non misurato qui. Tutti questi tempi sono presi con l'orologio del PC.

### Grafico a barre

![Mediana (barra) e 95° percentile (barretta) dei tempi principali, per scenario; gli scenari con perdita hanno un pannello con la loro scala](grafico_barre_tempi.png)

### Barre impilate: da dove viene il tempo

![Ogni barra è la catena di uno scenario, tratto per tratto (media in ms). A righe i tratti stimati come metà del giro](grafico_barre_impilate.png)

Per le barre impilate si usa la **media** di ogni tratto: la somma dei pezzi è proprio la media del totale (con la mediana non tornerebbe). I tratti tra PC e server (andata e ritorno) sono **stime**: metà del giro, andata = ritorno; dentro il server i tempi sono esatti (un solo orologio). Con SRT il giro resta intero: i due versi hanno buffer diversi. PC → visore: da t11 alla mano applicata, anch'esso stimato. I numeri:

**Anello GRAFICA: immagine → MANO al PC → visore** — senza i tempi del GW (SRT, Wi-Fi, hotspot) (media, ms)

| Scenario | rete PC ↔ server, andata + ritorno con i buffer SRT | t4 → t5  server | t11 → mano applicata nel visore (stima) | somma |
|---|---|---|---|---|
| hotspot5g_senzats_srt_B100 | 182,67 | 11,26 | 9,40 | 203,33 |
| hotspot5g_senzats_srt_B125 | 205,23 | 11,18 | 10,00 | 226,40 |
| hotspot5g_senzats_srt_B75 | 158,00 | 11,45 | 7,48 | 176,93 |
| hotspot5g_senzats_srt_B75R75 | 206,95 | 11,21 | 10,41 | 228,57 |
| hotspot5g_srt_B125 | 206,06 | 11,20 | 10,38 | 227,64 |
| wifits_srt | 299,45 | 15,54 | 4,30 | 319,29 |

**Anello GRAFICA: immagine → MANO al PC → visore** — senza i tempi del GW (SRT, Wi-Fi, hotspot) (media, ms)

| Scenario | t1 → t4  PC → server (stima) | t4 → t5  server | t5 → t11  server → PC (stima) | t11 → mano applicata nel visore (stima) | somma |
|---|---|---|---|---|---|
| hotspot5g_senzats_tcp | 30,76 | 11,49 | 30,76 | 9,58 | 82,59 |
| hotspot5g_tcp | 32,19 | 11,55 | 32,19 | 10,02 | 85,95 |
| wifits_tcp | 38,34 | 11,60 | 38,34 | 6,49 | 94,77 |

**Anello RETE NEURALE: immagine → GIUDIZIO al PC (t1 → t12)** — senza i tempi del GW (SRT, Wi-Fi, hotspot) (media, ms)

| Scenario | rete PC ↔ server, andata + ritorno con i buffer SRT | t4 → t6  server | somma |
|---|---|---|---|
| hotspot5g_senzats_srt_B100 | 182,25 | 15,36 | 197,62 |
| hotspot5g_senzats_srt_B125 | 204,80 | 15,23 | 220,03 |
| hotspot5g_senzats_srt_B75 | 158,06 | 15,60 | 173,66 |
| hotspot5g_senzats_srt_B75R75 | 206,65 | 15,28 | 221,93 |
| hotspot5g_srt_B125 | 205,69 | 15,25 | 220,94 |
| wifits_srt | 298,59 | 19,55 | 318,14 |

**Anello RETE NEURALE: immagine → GIUDIZIO al PC (t1 → t12)** — senza i tempi del GW (SRT, Wi-Fi, hotspot) (media, ms)

| Scenario | t1 → t4  PC → server (stima) | t4 → t6  server | t6 → t12  server → PC (stima) | somma |
|---|---|---|---|---|
| hotspot5g_senzats_tcp | 30,73 | 15,57 | 30,73 | 77,03 |
| hotspot5g_tcp | 32,14 | 15,65 | 32,14 | 79,93 |
| wifits_tcp | 38,15 | 15,54 | 38,15 | 91,83 |

Colori delle barre impilate: server (esatto); rete lato PC: PC ↔ GW, o PC ↔ server senza GW (stima: metà del giro); PC → visore, mano applicata (stima); rete PC ↔ server con SRT (esatto, intero).

### Collegamenti a confronto: Wi-Fi e hotspot, TCP e SRT, con e senza Tailscale

Tutti i tempi vengono da PC e server. "Rete" = (t11 − t1) − (t5 − t4), frame per frame: la rete PC ↔ server; con SRT comprende anche i due ponti e i buffer di SRT. Sul Wi-Fi (ripetitore DERP) SRT viaggia dentro TCP. Mediana (95° percentile) in ms; bitrate dal PC (solo JPEG).

| Scenario | Collegamento | Rete | t1 → t11 | cattura → MANO al PC | t1 → t12 | Immagini al secondo | Bitrate (Mbit/s) |
|---|---|---|---|---|---|---|---|
| hotspot5g_senzats_srt_B100 | hotspot del telefono (Wi-Fi + rete mobile), senza Tailscale (diretto su Internet), video su SRT (UDP), senza GW | 182,72 (192,05) | 193,96 (203,64) | 195,48 (205,36) | 197,56 (207,23) | 30,00 | 5,10 |
| hotspot5g_senzats_srt_B125 | hotspot del telefono (Wi-Fi + rete mobile), senza Tailscale (diretto su Internet), video su SRT (UDP), senza GW | 204,64 (217,84) | 215,79 (229,10) | 217,30 (230,77) | 219,55 (232,37) | 29,99 | 5,06 |
| hotspot5g_senzats_srt_B75 | hotspot del telefono (Wi-Fi + rete mobile), senza Tailscale (diretto su Internet), video su SRT (UDP), senza GW | 156,30 (171,32) | 167,63 (183,37) | 169,16 (184,89) | 171,57 (187,49) | 29,98 | 5,09 |
| hotspot5g_senzats_srt_B75R75 | hotspot del telefono (Wi-Fi + rete mobile), senza Tailscale (diretto su Internet), video su SRT (UDP), senza GW | 206,90 (215,58) | 218,06 (226,79) | 219,73 (228,40) | 222,16 (230,23) | 29,96 | 5,08 |
| hotspot5g_senzats_tcp | hotspot del telefono (Wi-Fi + rete mobile), senza Tailscale (diretto su Internet), video su TCP, senza GW | 60,53 (75,37) | 71,95 (86,75) | 73,70 (88,41) | 76,15 (90,75) | 29,97 | 5,13 |
| hotspot5g_srt_B125 | hotspot del telefono (Wi-Fi + rete mobile) + Tailscale, video su SRT (UDP), senza GW | 205,66 (219,46) | 216,82 (230,76) | 218,55 (232,63) | 220,56 (234,34) | 30,00 | 5,16 |
| hotspot5g_tcp | hotspot del telefono (Wi-Fi + rete mobile) + Tailscale, video su TCP, senza GW | 63,67 (80,28) | 75,12 (92,42) | 76,73 (93,91) | 79,35 (96,42) | 30,00 | 5,16 |
| wifits_srt | Wi-Fi + Tailscale, video su SRT (UDP), senza GW | 265,96 (405,93) | 277,14 (417,81) | 279,04 (419,72) | 281,32 (420,84) | 30,00 | 5,15 |
| wifits_tcp | Wi-Fi + Tailscale, video su TCP, senza GW | 71,97 (106,67) | 83,02 (121,83) | 84,78 (123,54) | 86,79 (125,11) | 30,00 | 5,09 |

### Il server: configurazioni e dove va il tempo

Dai file del server IA (`server_frame.csv`, `server_giudizi.csv`), abbinati alle prove del PC con il t1 della prima immagine. Mediana in ms; tutti i tempi con l'orologio del server. MANO pronta (t4 → t5) = attesa in coda + decodifica + MediaPipe + scena (più pochi µs); la LSTM gira su un secondo thread, quindi il GIUDIZIO (t4 → t6) = attesa fino all'avvio della LSTM + LSTM. Il server è lo stesso in tutte le prove (`vid-onnx`): i suoi tempi non dipendono dalla rete.

| Scenario | Configurazione del server | Immagini al secondo in ingresso | attesa in coda | decodifica JPEG | MediaPipe (21 giunti) | ossa e scena | MANO pronta (t4 → t5) | t4 → avvio della LSTM | LSTM | GIUDIZIO pronto (t4 → t6) |
|---|---|---|---|---|---|---|---|---|---|---|
| hotspot5g_senzats_srt_B100 | MediaPipe video, LSTM onnx-cpu | 30,01 | 0,067 | 0,969 | 9,24 | 0,572 | 11,16 | 11,48 | 3,44 | 15,23 |
| hotspot5g_senzats_srt_B125 | MediaPipe video, LSTM onnx-cpu | 30,00 | 0,065 | 0,974 | 9,14 | 0,566 | 11,05 | 11,36 | 3,38 | 15,07 |
| hotspot5g_senzats_srt_B75 | MediaPipe video, LSTM onnx-cpu | 29,98 | 0,068 | 0,969 | 9,26 | 0,574 | 11,21 | 11,53 | 3,44 | 15,30 |
| hotspot5g_senzats_srt_B75R75 | MediaPipe video, LSTM onnx-cpu | 29,96 | 0,067 | 0,983 | 9,20 | 0,570 | 11,13 | 11,44 | 3,41 | 15,17 |
| hotspot5g_senzats_tcp | MediaPipe video, LSTM onnx-cpu | 29,99 | 0,071 | 0,971 | 9,22 | 0,574 | 11,23 | 11,52 | 3,41 | 15,29 |
| hotspot5g_srt_B125 | MediaPipe video, LSTM onnx-cpu | 30,01 | 0,066 | 0,996 | 9,19 | 0,565 | 11,11 | 11,43 | 3,40 | 15,14 |
| hotspot5g_tcp | MediaPipe video, LSTM onnx-cpu | 30,02 | 0,070 | 0,991 | 9,30 | 0,575 | 11,31 | 11,60 | 3,45 | 15,38 |
| wifits_srt | MediaPipe video, LSTM onnx-cpu | 30,01 | 0,064 | 1,00 | 9,12 | 0,555 | 11,04 | 11,34 | 3,39 | 15,04 |
| wifits_tcp | MediaPipe video, LSTM onnx-cpu | 30,02 | 0,067 | 1,02 | 9,05 | 0,557 | 11,03 | 11,31 | 3,40 | 15,03 |

![Dentro il server, per scenario: i pezzi della MANO e del GIUDIZIO (media, ms)](grafico_server.png)

## 4. Da controllare

- **Prima `hotspot5g_srt_B125_01` (17:47), esclusa**: dopo 4–5 secondi il ritorno (server → PC) si è fermato: l'RTT
  del ponte non si è più aggiornato, i PING sono arrivati a 4,5 s, al PC sono tornate 94 MANO. Un pacchetto del video
  perso non è stato più rimandato e, dopo 5 s senza notizie dal server, il ponte del PC ha chiuso la sessione (9 s di
  prova). [ipotesi] Qualche secondo senza niente in discesa sulla rete mobile, come il 06/11. Rifatta subito con lo
  stesso nome. Cartelle in `escluse_20261110\`.
- **`hotspot5g_senzats_srt_B125` ha 3 prove**: una in più alle 18:11, completa (2700 frame, 215,1 ms), oltre alle due
  previste. È tenuta: non cambia la mediana. Nell'appendice dei ponti vale quella delle 18:17.
- **`wifits_srt_03`**: un episodio del ripetitore DERP dal secondo 76 all'81 (RTT del ponte a 373 ms, 268 pacchetti
  mancanti), da cui il p95 di 421 ms; e nei primi 30 secondi una latenza di circa 413 ms invece di 276, con RTT e buffer
  del ponte del server normali. Il secondo fatto non è spiegato.
- **Wi-Fi via ripetitore: quante prove hanno blocchi** (punto 4): su 7 prove Wi-Fi tra il 09/11 e oggi, **1** ha avuto
  un blocco lungo (circa 30 s, `wifits_srt_01` del 09/11, esclusa allora); **4** blocchi brevi con ritardi fino a
  0,8–2,1 s (`wifits_tcp_01`, `wifits_tcp_02`, `wifits_srt_02` del 09/11; `wifits_srt_03` di oggi); **1** solo
  rallentamenti fino a 0,3 s (`wifits_tcp_03`); **1** pulita (`wifits_srt_04`). Conteggio dall'appendice dei fermi.
- **Bitrate più basso del 09/11**: 5,1 Mbit/s invece di 8,5–8,8 (JPEG di circa 21 KiB invece di 35). Il peso dipende da
  cosa inquadra la videocamera e dalla luce. Con meno traffico TCP e SRT lavorano più leggeri: i confronti con il 09/11
  vanno letti con questa differenza.
- **Sonde RTT**: nessuna prova a buffer automatico ha avuto una sonda oltre 3 × la mediana delle altre due (regola del
  prof). Sull'hotspot l'RTT delle sonde è salito durante la serie, da 48,6 a 60,7 ms: i buffer 75 / 100 / 125 sono stati
  tenuti uguali per non rendere le prove non confrontabili.
- **Punto 7c, eduroam senza Tailscale**: nessun collegamento. Diretto: TCP 8765/8766 e SRT su UDP 1234 bloccati (come il
  09/11, quando erano bloccate anche le porte 80, 443, 3478, 8080, 8443, 9999, 22 e 3389). Con **eduVPN** (profilo "VPN
  PoliTO", WireGuard su TCP): TCP 8765/8766 bloccati, SRT `connection time out`; al ponte del server non è arrivato
  niente. Da eduroam non risponde nemmeno OME (192.0.2.112) su 22, 80, 443 e 3389, ed eduroam non lascia passare né
  ping né traceroute (nessun salto risponde, nemmeno il primo).
- **Orologi**: fuori dal laboratorio PC paziente e server non condividono l'orologio. Non cambia i tempi totali né il
  server, che usano un solo orologio; sono invece stime i tratti in un verso delle barre impilate (metà del giro).
- **Dati del Wi-Fi** (rete, banda, segnale): la posizione di Windows sul PC paziente è bloccata da un criterio
  dell'organizzazione, quindi non ci sono.
- **Rinvii TCP**: contati sul PC paziente prima e dopo ogni prova (anche SRT); sono nell'appendice "rinvii di TCP".

## 5. Note di metodo

- **Esatti e stime.** Esatto = inizio e fine presi dallo stesso orologio: dentro il server (t5 − t4), i totali t11 − t1
  e t12 − t1, i tempi dalla cattura (orologio del PC) e i giri di andata e ritorno. I tratti in un solo verso (barre
  impilate) sono stime: metà del giro.
- **Rete.** "Rete" = (t11 − t1) − (t5 − t4), frame per frame: senza GW è la rete PC ↔ server; con SRT comprende anche i
  due ponti e i buffer di SRT.
- **Tailscale e pacchetti.** Tailscale porta pacchetti IP fino a 1280 byte: con Tailscale i ponti SRT mandano pacchetti
  da 1200 byte; senza Tailscale quelli normali da 1316 byte.
- **SRT.** Su UDP 1234. Una sola sessione per prova, aperta dal ponte del PC paziente verso il ponte del server: andata e
  ritorno viaggiano sulla stessa sessione, con buffer diversi nei due versi.
- **Fermi del flusso.** Contati immagine per immagine, separando andata e ritorno: appendice "fermi del flusso".
- **Statistiche.** Le mediane per scenario mettono insieme le immagini di tutte le prove dello scenario; per il punto 4 e
  per i confronti si usano anche le mediane prova per prova (mediana delle mediane e intervallo). Con 2 prove per
  condizione non si fanno test di significatività: le immagini di una prova non sono indipendenti tra loro.
- **Rinvii TCP.** Contatori di Windows (`netstat -s`) letti prima e dopo ogni prova: ritrasmessi / trasmessi. Sono di
  tutto il PC e, con il ripetitore DERP, contano anche la connessione TCP verso il ripetitore.
- **Visore.** "Applicata" = quando il visore mette la mano nella scena; disegno e schermo aggiungono almeno un
  fotogramma (16,7 ms a 60 Hz), non misurato. Oggi sempre in DIRETTA.

## 6. File

- `report_netem.json`: tutti i numeri di questo report; `fermi_srt.json`: i fermi prova per prova
- grafici: `grafico_punti_5_6.png`, `grafico_latenza_percepita.png`, `grafico_barre_tempi.png`,
  `grafico_barre_impilate.png`, `grafico_server.png`
- schema dei punti di misura: `schema_punti_misura.md` (con il GW e senza GW)

PC paziente: `temp\pcpaziente_20261110_misure` (escluse in `escluse_20261110\`); server IA:
`SERVER IA GPU\misure\vid-onnx_20261110_*`; ponte SRT del server: `PONTE SRT\misure\*_ponte_server_20261110_*`.

## Appendici

In fondo al PDF, ognuna su una pagina nuova:

- [i fermi del flusso, prova per prova](appendice_fermi_srt.md)
- [reti, subnet e percorsi](appendice_reti.md)
- [i rinvii di TCP del PC paziente](appendice_rinvii_tcp.md)
- [le statistiche dei ponti SRT](appendice_srt_ponti.md)
