# Report delle misure senza GW: Wi-Fi e hotspot del telefono con Tailscale — 06/11/2026

Creato il 06/11/2026 da `report_netem.py` (tempi da PC paziente e server IA) e ripulito per una giornata senza GW: non
ci sono catture né netem. Prove: 8 da 90 secondi, tutte usate. **Rivisto il 09/11** con le osservazioni del prof
(elenco delle modifiche in fondo alla sintesi). **Leggi prima la sezione 4, "Da controllare".**

## Latenza percepita (punto 5 del prof)


**Latenza percepita = dal pacchetto emesso dal PC (t1) all'arrivo del pacchetto della grafica (MANO) al visore.** È una **stima**: (inoltro del PC − t1) + metà del giro PC ↔ visore, dalle ricevute che il visore rimanda al PC, perché l'orologio del visore non è sincronizzato con quello del PC. Il giro PC ↔ visore (cavo USB-C) è circa 1,80 ms (mediana; tra 1,68 e 1,83 ms secondo lo scenario), quindi la stima può sbagliare al massimo di circa 1 ms.

Fasce del prof: sotto 50 ms inavvertibile; 50–100 ms avvertibile, usabile; 100–150 ms utilizzo difficoltoso; oltre 150 ms inutilizzabile. Il business plan v4 è più largo: "inaccettabile" solo oltre 200 ms.

| Scenario | Collegamento | Latenza percepita, mediana (p95) in ms | Fascia della mediana | Fascia del p95 | Mano applicata nel visore, mediana (p95) in ms |
|---|---|---|---|---|---|
| hotspot5g_srt | hotspot del telefono (Wi-Fi + rete mobile) + Tailscale, video su SRT (UDP), senza GW | 242,45 (258,54) | **inutilizzabile** | inutilizzabile | 251,18 (268,93) |
| hotspot5g_tcp | hotspot del telefono (Wi-Fi + rete mobile) + Tailscale, video su TCP, senza GW | 87,59 (110,41) | **avvertibile, usabile** | utilizzo difficoltoso | 96,13 (114,58) |
| wifits_srt | Wi-Fi + Tailscale, video su SRT (UDP), senza GW | 289,75 (320,27) | **inutilizzabile** | inutilizzabile | 297,86 (322,70) |
| wifits_tcp | Wi-Fi + Tailscale, video su TCP, senza GW | 90,03 (125,73) | **avvertibile, usabile** | utilizzo difficoltoso | 98,25 (121,68) |

![Latenza percepita per scenario: mediana (barra), p95 (barretta), mano applicata (rombo), sulle fasce del prof](grafico_latenza_percepita.png)

"Mano applicata" comprende anche l'attesa dentro il visore prima di metterla nella scena: in modo DIRETTA è solo l'attesa del prossimo aggiornamento della scena. Il disegno sullo schermo aggiunge almeno un fotogramma (16,7 ms a 60 Hz), che qui non è misurato. Vale anche per le prove su SRT, Wi-Fi e hotspot, che usano le stesse ricevute.

## 1. Cosa è stato misurato

```
Wi-Fi:    PC paziente ──eduroam──► rete del Politecnico ──► ripetitore Tailscale (DERP, Norimberga) ──► SERVER IA
hotspot:  PC paziente ──Wi-Fi──► telefono ──rete mobile──► Internet ──► Tailscale diretto ─────────────► SERVER IA
          (server IA: 100.64.0.1 su Tailscale; videocamera USB e visore sul cavo USB-C del PC paziente)
```

Il PC paziente manda le immagini della videocamera al server IA, che rimanda la MANO (i punti della mano da disegnare)
e il GIUDIZIO (esercizio fatto bene o no); il PC gira la MANO al visore. Oggi PC paziente e server non sono sullo
stesso cavo: il PC è su una rete senza fili e arriva al server con **Tailscale** (una rete privata cifrata sopra
Internet), perché da eduroam e dall'hotspot la rete del laboratorio non si raggiunge. Ogni rete si prova con il video
su **TCP** (come sempre) e su **SRT** (UDP 8767, dentro i due ponti, con il buffer di 2,5 × RTT). Il server è sempre
`vid-onnx` (MediaPipe in modo video + rete neurale con ONNX), lo stesso del blocco E del 05/11 (cavo + GW, con netem).

- **Wi-Fi (eduroam)**: Tailscale non riesce a collegarsi diretto e passa dal suo ripetitore di Norimberga: andata e
  ritorno 66–70 ms (mediana dei PING per prova). Il ripetitore trasporta i pacchetti dentro una connessione TCP:
  **le prove SRT su Wi-Fi sono SRT dentro TCP**, non SRT su UDP. Il blocco non è sulla porta del server (dall'hotspot
  Tailscale ci arriva diretto) ma sul percorso eduroam → rete del laboratorio.
- **Hotspot del telefono**: il PC è in Wi-Fi sull'hotspot dell'iPhone (172.20.10.x), il telefono va in rete mobile e
  Tailscale va diretto al server (192.0.2.117, porta 41641). RTT: 56–60 ms dai PING, 51,3–56,0 ms dai ponti SRT,
  62 ms da `tailscale ping`. La tecnologia radio (5G o 4G, SA o NSA), la banda e il segnale non sono stati registrati.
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
| hotspot5g_srt | hotspot5g_srt_01, hotspot5g_srt_02 | 5402 |
| hotspot5g_tcp | hotspot5g_tcp_01, hotspot5g_tcp_02 | 5063 |
| wifits_srt | wifits_srt_01, wifits_srt_02 | 5401 |
| wifits_tcp | wifits_tcp_01, wifits_tcp_02 | 5384 |


### Video: immagini al secondo e bitrate

Da `paziente_frame.csv` del PC (peso di ogni JPEG): bitrate = byte dei JPEG / durata (solo le immagini, senza le intestazioni di WebSocket, TCP e IP, circa il 3 % in più). "Offerto" = quello che la videocamera dava, contando anche le immagini buttate dal PC perché la rete non le portava via (bitrate spedito × immagini spedite e buttate / spedite). MANO e GIUDIZIO pesano poche centinaia di byte: il ritorno è sotto 0,3 Mbit/s.

| Scenario | Risoluzione | Immagini al secondo spedite | ... date dalla videocamera | Buttate dal PC | Peso mediano (KiB) | Bitrate spedito (Mbit/s) | Bitrate offerto (Mbit/s) |
|---|---|---|---|---|---|---|---|
| hotspot5g_srt | 640×480 | 30,01 | 30,01 | 0 | 35,50 | **8,67** | 8,67 |
| hotspot5g_tcp | 640×480 | 28,19 | 30,01 | 327 | 36,00 | **8,29** | 8,83 |
| wifits_srt | 640×480 | 30,01 | 30,01 | 0 | 36,80 | **9,05** | 9,05 |
| wifits_tcp | 640×480 | 29,94 | 30,00 | 10 | 36,90 | **9,01** | 9,03 |

Il bitrate è più alto del ≈ 7,5 Mbit/s del business plan (prove in laboratorio del 03/11 e del 05/11, JPEG di 30,5–33 KiB): il peso di un JPEG dipende da cosa inquadra la videocamera e dalla luce. Dettagli nella sintesi, sezione 4.

## 3. Risultati principali


Mediana (95° percentile) in ms, con i frame di tutte le prove usate di ogni scenario.

### I due anelli affiancati

| Scenario | GRAFICA: immagine → MANO al PC (t1 → t11) | GRAFICA: immagine → mano applicata nel visore (stima) | RETE NEURALE: immagine → GIUDIZIO al PC (t1 → t12) | server, grafica: MANO pronta (t4 → t5) | server, rete neurale: GIUDIZIO pronto (t4 → t6) |
|---|---|---|---|---|---|
| hotspot5g_srt | 241,23 (257,33) | 251,18 (268,93) | 245,78 (261,30) | 12,08 (15,83) | 16,57 (20,98) |
| hotspot5g_tcp | 86,37 (109,17) | 96,13 (114,58) | 91,60 (109,93) | 12,11 (16,57) | 16,51 (21,62) |
| wifits_srt | 288,38 (319,03) | 297,86 (322,70) | 292,45 (322,59) | 11,54 (15,33) | 15,79 (20,69) |
| wifits_tcp | 88,93 (124,67) | 98,25 (121,68) | 92,78 (125,51) | 11,49 (14,00) | 15,45 (17,43) |

### Tutti i tempi principali

| Misura | hotspot5g_srt | hotspot5g_tcp | wifits_srt | wifits_tcp |
|---|---|---|---|---|
| t1 → t11  immagine → mano tornata al PC | 241,23 (257,33) | 86,37 (109,17) | 288,38 (319,03) | 88,93 (124,67) |
| t1 → t12  immagine → giudizio | 245,78 (261,30) | 91,60 (109,93) | 292,45 (322,59) | 92,78 (125,51) |
| rete PC ↔ server: (t11 − t1) − (t5 − t4) | 228,81 (244,56) | 73,72 (94,88) | 276,67 (301,63) | 77,39 (104,53) |
| server, MANO pronta (t4 → t5) | 12,08 (15,83) | 12,11 (16,57) | 11,54 (15,33) | 11,49 (14,00) |
| server, GIUDIZIO pronto (t4 → t6) | 16,57 (20,98) | 16,51 (21,62) | 15,79 (20,69) | 15,45 (17,43) |
| t1 → MANO arrivata nel visore: latenza percepita (stima) | 242,45 (258,54) | 87,59 (110,41) | 289,75 (320,27) | 90,03 (125,73) |
| t1 → mano applicata nel visore (stima) | 251,18 (268,93) | 96,13 (114,58) | 297,86 (322,70) | 98,25 (121,68) |
| giro PC ↔ visore (ricevuta) | 1,82 (4,79) | 1,78 (4,80) | 1,83 (4,96) | 1,68 (4,99) |
| cattura → t1: attesa nel PC prima di partire | 1,72 (3,10) | 1,64 (3,00) | 1,75 (3,25) | 1,59 (3,15) |
| cattura → MANO al PC (t11) | 243,11 (259,39) | 88,22 (112,16) | 290,37 (321,42) | 90,80 (126,40) |
| cattura → GIUDIZIO al PC (t12) | 247,66 (263,60) | 93,44 (111,97) | 294,57 (324,78) | 94,67 (127,17) |
| cattura → mano applicata nel visore (stima) | 253,08 (270,99) | 97,99 (116,71) | 299,72 (324,31) | 100,01 (123,50) |

"cattura" = l'immagine esce dalla videocamera (`t_cattura_ns` del PC): da lì a t1 il PC la comprime e la mette in coda per l'invio. La videocamera aggiunge prima il suo ritardo (esposizione, elaborazione, USB), non misurato qui. Tutti questi tempi sono presi con l'orologio del PC.

### Grafico a barre

![Mediana (barra) e 95° percentile (barretta) dei tempi principali, per scenario; gli scenari con perdita hanno un pannello con la loro scala](grafico_barre_tempi.png)

### Barre impilate: da dove viene il tempo

![Ogni barra è la catena di uno scenario, tratto per tratto (media in ms). A righe i tratti stimati come metà del giro](grafico_barre_impilate.png)

Per le barre impilate si usa la **media** di ogni tratto: la somma dei pezzi è proprio la media del totale (con la mediana non tornerebbe). I tratti tra PC e server (andata e ritorno) sono **stime**: metà del giro, andata = ritorno; dentro il server i tempi sono esatti (un solo orologio). Con SRT il giro resta intero: i due versi hanno buffer diversi (andata 2,5 × RTT, ritorno 20 ms). PC → visore: da t11 alla mano applicata, anch'esso stimato. I numeri:

**Anello GRAFICA: immagine → MANO al PC → visore** — senza i tempi del GW (SRT, Wi-Fi, hotspot) (media, ms)

| Scenario | rete PC ↔ server, andata + ritorno con i buffer SRT | t4 → t5  server | t11 → mano applicata nel visore (stima) | somma |
|---|---|---|---|---|
| hotspot5g_srt | 228,74 | 12,56 | 9,62 | 250,91 |
| wifits_srt | 337,35 | 44,85 | -10,98 | 371,22 |

**Anello GRAFICA: immagine → MANO al PC → visore** — senza i tempi del GW (SRT, Wi-Fi, hotspot) (media, ms)

| Scenario | t1 → t4  PC → server (stima) | t4 → t5  server | t5 → t11  server → PC (stima) | t11 → mano applicata nel visore (stima) | somma |
|---|---|---|---|---|---|
| hotspot5g_tcp | 43,74 | 12,92 | 43,74 | 7,64 | 108,03 |
| wifits_tcp | 42,97 | 12,61 | 42,97 | 7,95 | 106,50 |

**Anello RETE NEURALE: immagine → GIUDIZIO al PC (t1 → t12)** — senza i tempi del GW (SRT, Wi-Fi, hotspot) (media, ms)

| Scenario | rete PC ↔ server, andata + ritorno con i buffer SRT | t4 → t6  server | somma |
|---|---|---|---|
| hotspot5g_srt | 228,70 | 17,19 | 245,89 |
| wifits_srt | 338,46 | 49,91 | 388,37 |

**Anello RETE NEURALE: immagine → GIUDIZIO al PC (t1 → t12)** — senza i tempi del GW (SRT, Wi-Fi, hotspot) (media, ms)

| Scenario | t1 → t4  PC → server (stima) | t4 → t6  server | t6 → t12  server → PC (stima) | somma |
|---|---|---|---|---|
| hotspot5g_tcp | 38,66 | 17,47 | 38,66 | 94,79 |
| wifits_tcp | 42,92 | 16,60 | 42,92 | 102,45 |

Colori delle barre impilate: server (esatto); rete lato PC: PC ↔ GW, o PC ↔ server senza GW (stima: metà del giro); PC → visore, mano applicata (stima); rete PC ↔ server con SRT (esatto, intero). Le medie sono storte in due scenari (sezione 4): `wifits_srt`, dal blocco di 2 secondi di `wifits_srt_01`, e `hotspot5g_tcp`, dai 10 secondi iniziali di `hotspot5g_tcp_01` (rete PC → server 43,7 ms per la MANO contro 38,7 per il GIUDIZIO). Per questi due valgono le mediane.

### Collegamenti a confronto: Wi-Fi e hotspot, TCP e SRT

Tutti i tempi vengono da PC e server. "Rete" = (t11 − t1) − (t5 − t4), frame per frame: la rete PC ↔ server con Tailscale; con SRT comprende anche i due ponti e il buffer di SRT. Sul Wi-Fi (ripetitore DERP) SRT viaggia dentro TCP. Mediana (95° percentile) in ms; bitrate dal PC (solo JPEG).

| Scenario | Collegamento | Rete | t1 → t11 | cattura → MANO al PC | t1 → t12 | Immagini al secondo | Bitrate (Mbit/s) |
|---|---|---|---|---|---|---|---|
| hotspot5g_srt | hotspot del telefono (Wi-Fi + rete mobile) + Tailscale, video su SRT (UDP), senza GW | 228,81 (244,56) | 241,23 (257,33) | 243,11 (259,39) | 245,78 (261,30) | 30,01 | 8,67 |
| hotspot5g_tcp | hotspot del telefono (Wi-Fi + rete mobile) + Tailscale, video su TCP, senza GW | 73,72 (94,88) | 86,37 (109,17) | 88,22 (112,16) | 91,60 (109,93) | 28,19 | 8,29 |
| wifits_srt | Wi-Fi + Tailscale, video su SRT (UDP), senza GW | 276,67 (301,63) | 288,38 (319,03) | 290,37 (321,42) | 292,45 (322,59) | 30,01 | 9,05 |
| wifits_tcp | Wi-Fi + Tailscale, video su TCP, senza GW | 77,39 (104,53) | 88,93 (124,67) | 90,80 (126,40) | 92,78 (125,51) | 29,94 | 9,01 |

### Il server: configurazioni e dove va il tempo

Dai file del server IA (`server_frame.csv`, `server_giudizi.csv`), abbinati alle prove del PC con il t1 della prima immagine. Mediana in ms; tutti i tempi con l'orologio del server. MANO pronta (t4 → t5) = attesa in coda + decodifica + MediaPipe + scena (più pochi µs); la LSTM gira su un secondo thread, quindi il GIUDIZIO (t4 → t6) = attesa fino all'avvio della LSTM + LSTM. Il server è lo stesso in tutte le prove (`vid-onnx`): i suoi tempi non dipendono dalla rete.

| Scenario | Configurazione del server | Immagini al secondo in ingresso | attesa in coda | decodifica JPEG | MediaPipe (21 giunti) | ossa e scena | MANO pronta (t4 → t5) | t4 → avvio della LSTM | LSTM | GIUDIZIO pronto (t4 → t6) |
|---|---|---|---|---|---|---|---|---|---|---|
| hotspot5g_srt | MediaPipe video, LSTM onnx-cpu | 30,01 | 0,068 | 1,17 | 9,78 | 0,611 | 12,08 | 12,49 | 3,61 | 16,57 |
| hotspot5g_tcp | MediaPipe video, LSTM onnx-cpu | 29,79 | 0,070 | 1,15 | 9,69 | 0,617 | 12,11 | 12,45 | 3,49 | 16,51 |
| wifits_srt | MediaPipe video, LSTM onnx-cpu | 30,01 | 0,065 | 1,18 | 9,33 | 0,595 | 11,54 | 11,92 | 3,50 | 15,79 |
| wifits_tcp | MediaPipe video, LSTM onnx-cpu | 29,98 | 0,066 | 1,16 | 9,26 | 0,589 | 11,49 | 11,77 | 3,33 | 15,45 |

Le immagini al secondo del server sono contate dal primo all'ultimo arrivo di ogni prova (media delle due prove): in `hotspot5g_tcp` il blocco iniziale di `hotspot5g_tcp_01` resta fuori, per questo il server ne conta 29,79 e il PC 28,19 (sezione 4).

![Dentro il server, per scenario: i pezzi della MANO e del GIUDIZIO (media, ms)](grafico_server.png)

## 4. Da controllare

- **`hotspot5g_tcp_01`**: nei primi 10 secondi la rete mobile non portava il video (il PC ha buttato 325 immagini, la
  connessione dei PING non si è aperta e i PING sono andati sulla connessione principale); poi regolare. Ha 2370
  immagini invece di circa 2690. È tenuta: è un comportamento reale alla partenza. `hotspot5g_tcp_02` è pulita.
  Le **medie** di `hotspot5g_tcp` ne escono storte: le prime 59 immagini di ogni prova non hanno GIUDIZIO (avvio della
  LSTM) e in `hotspot5g_tcp_01` cadono proprio nel blocco (rete media 998 ms contro 78 ms delle altre). Per questo il
  tratto di rete stimato vale 43,7 ms nelle barre della MANO e 38,7 ms in quelle del GIUDIZIO: per questo scenario
  valgono le mediane.
- **`wifits_srt_01`**: verso le 16:31 un blocco di circa 2 secondi (il ponte del PC paziente ha rimandato 8213
  pacchetti invece dei soliti 200–350): con SRT il flusso aspetta i pacchetti mancanti. La mediana non cambia, il p95
  sì; anche le **medie** delle barre impilate di `wifits_srt` ne escono storte (server 44,9 ms, tratto PC → visore
  negativo): per questo scenario valgono le mediane. Il Wi-Fi passava dal ripetitore DERP (SRT dentro TCP): questi
  pacchetti mancanti non sono perdite della rete Wi-Fi.
- **Immagini al secondo, PC e server**: in `hotspot5g_tcp` il server conta 29,79 immagini al secondo in ingresso, il PC
  28,19 spedite. Il server le conta dal primo all'ultimo arrivo di ogni prova e fa la media delle due prove; in
  `hotspot5g_tcp_01` il primo arrivo è circa 10 s dopo la partenza, quindi il blocco resta fuori. Il PC conta tutte le
  immagini spedite sul tempo totale delle due prove.
- **Orologi**: fuori dal laboratorio PC paziente e server non condividono l'orologio: oggi erano sfasati di circa
  0,45 s (stimato dai PING a ogni prova). Non cambia i tempi totali (t1 → t11, t1 → t12, latenza percepita) né il
  server, che usano un solo orologio; sono invece stime i tratti in un verso delle barre impilate (metà del giro).
- **Dati del Wi-Fi** (rete, banda, segnale): Windows li dà solo con la posizione attiva, che era spenta: non ci sono.
- **Dati radio del telefono** (5G o 4G, SA o NSA, banda, RSRP/SINR): non registrati; si recuperano con il Field Test
  dell'iPhone alla prossima sessione.
- **Perdita nelle prove TCP**: non misurata (senza GW non ci sono catture). Le perdite viste da SRT valgono per le prove
  SRT; alla prossima sessione si contano le ritrasmissioni TCP sul PC paziente.

## 5. Note di metodo

- **Esatti e stime.** Esatto = inizio e fine presi dallo stesso orologio: dentro il server (t5 − t4), i totali t11 − t1
  e t12 − t1, i tempi dalla cattura (orologio del PC) e i giri di andata e ritorno. I tratti in un solo verso (barre
  impilate) sono stime: metà del giro.
- **Rete.** "Rete" = (t11 − t1) − (t5 − t4), frame per frame: senza GW è la rete PC ↔ server (con Tailscale); con SRT
  comprende anche i due ponti e il buffer di SRT.
- **Tailscale e pacchetti.** Tailscale porta pacchetti IP fino a 1280 byte (non 1500): un'immagine viaggia in più
  pacchetti. Per SRT i ponti mandano pacchetti da 1200 byte (con i 1316 di base Tailscale li avrebbe spezzati in due);
  il ponte del server ha registrato messaggi da 1200 byte in tutte e 4 le prove SRT.
- **SRT.** Una sola sessione per prova, aperta dal ponte del PC paziente (caller) verso il ponte del server
  (listener), su UDP 8767: andata e ritorno viaggiano sulla stessa sessione, con buffer diversi nei due versi.
- **Visore.** "Applicata" = quando il visore mette la mano nella scena; disegno e schermo aggiungono almeno un
  fotogramma (16,7 ms a 60 Hz), non misurato. Oggi sempre in DIRETTA.

## 6. File

- `report_netem.json`: tutti i numeri di questo report
- grafici: `grafico_latenza_percepita.png`, `grafico_barre_tempi.png`, `grafico_barre_impilate.png`, `grafico_server.png`
- schema dei punti di misura: `schema_punti_misura.md` (con il GW e senza GW)

PC paziente: `temp\zbook_20261106_misure`; server IA: `SERVER IA GPU\misure\vid-onnx_20261106_*`; ponte SRT del
server: `PONTE SRT\misure\*_ponte_server_20261106_*`.

## Appendici

In fondo al PDF, ognuna su una pagina nuova:

- [reti, subnet e percorsi](appendice_reti.md)
- [le statistiche dei ponti SRT](appendice_srt_ponti.md)
