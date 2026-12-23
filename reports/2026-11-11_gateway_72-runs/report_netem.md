# Report delle misure con netem — 11/11/2026

Creato il 11/11/2026 18:36 da `report_netem.py`. Prove trovate: 72, usate: 70. **Leggi prima la sezione 8, "Da controllare".**

## Latenza percepita (punto 5 del prof)

**Latenza percepita = dal pacchetto emesso dal PC (t1) all'arrivo del pacchetto della grafica (MANO) al visore.** È una **stima**: (inoltro del PC − t1) + metà del giro PC ↔ visore, dalle ricevute che il visore rimanda al PC, perché l'orologio del visore non è sincronizzato con quello del PC. Il giro PC ↔ visore (cavo USB-C) è circa 2,51 ms (mediana; tra 2,11 e 2,97 ms secondo lo scenario), quindi la stima può sbagliare al massimo di circa 1 ms.

Fasce del prof: sotto 50 ms inavvertibile; 50–100 ms avvertibile, usabile; 100–150 ms utilizzo difficoltoso; oltre 150 ms inutilizzabile. Il business plan v4 è più largo: "inaccettabile" solo oltre 200 ms.

| Scenario | Collegamento | Latenza percepita, mediana (p95) in ms | Fascia della mediana | Fascia del p95 | Mano applicata nel visore, mediana (p95) in ms |
|---|---|---|---|---|---|
| vid-onnx_normale | cavo + GW, video su TCP | 15,27 (17,78) | **inavvertibile** | inavvertibile | 23,06 (35,28) |
| vid-onnx_p02-r5 | cavo + GW, video su TCP | 25,38 (28,45) | **inavvertibile** | inavvertibile | 33,91 (43,70) |
| vid-onnx_p03-r10 | cavo + GW, video su TCP | 35,52 (38,69) | **inavvertibile** | inavvertibile | 43,21 (54,26) |
| vid-onnx_p04-r25 | cavo + GW, video su TCP | 65,88 (70,17) | **avvertibile, usabile** | avvertibile, usabile | 74,56 (84,11) |
| vid-onnx_p05-r50 | cavo + GW, video su TCP | 115,58 (119,11) | **utilizzo difficoltoso** | utilizzo difficoltoso | 125,23 (133,81) |
| vid-onnx_p06-r25j5 | cavo + GW, video su TCP | 75,73 (85,57) | **avvertibile, usabile** | avvertibile, usabile | 83,53 (98,26) |
| vid-onnx_p07-r25j10 | cavo + GW, video su TCP | 90,40 (118,20) | **avvertibile, usabile** | utilizzo difficoltoso | 98,60 (121,52) |
| vid-onnx_p08-r25j20 | cavo + GW, video su TCP | 136,02 (174,78) | **utilizzo difficoltoso** | inutilizzabile | 138,70 (174,07) |
| vid-onnx_p18-r25j10p1 | cavo + GW, video su TCP | 516,11 (866,19) | **inutilizzabile** | inutilizzabile | 525,83 (876,16) |
| vid-onnx_p09-r25p01 | cavo + GW, video su TCP | 67,66 (439,16) | **avvertibile, usabile** | inutilizzabile | 78,74 (451,23) |
| vid-onnx_p10-r25p05 | cavo + GW, video su TCP | 284,17 (601,32) | **inutilizzabile** | inutilizzabile | 295,32 (611,84) |
| vid-onnx_p11-r25p1 | cavo + GW, video su TCP | 502,56 (1036,10) | **inutilizzabile** | inutilizzabile | 513,14 (1045,79) |
| vid-onnx_p12-r25p2 | cavo + GW, video su TCP | 474,64 (664,49) | **inutilizzabile** | inutilizzabile | 483,95 (666,48) |
| vid-onnx_p13-r25ge1 | cavo + GW, video su TCP | 434,78 (818,44) | **inutilizzabile** | inutilizzabile | 440,43 (806,13) |
| vid-onnx_p15-r25b20 | cavo + GW, video su TCP | 78,31 (81,46) | **avvertibile, usabile** | avvertibile, usabile | 89,40 (98,65) |
| vid-onnx_p16-r25b10 | cavo + GW, video su TCP | 92,07 (95,33) | **avvertibile, usabile** | avvertibile, usabile | 101,52 (113,38) |
| vid-onnx_p17-r25b8 | cavo + GW, video su TCP | 100,39 (611,95) | **utilizzo difficoltoso** | inutilizzabile | 111,63 (622,63) |
| srt_normale | cavo + GW, video su SRT (UDP) | 57,63 (61,48) | **avvertibile, usabile** | avvertibile, usabile | 65,65 (78,84) |
| srt_p02-r5 | cavo + GW, video su SRT (UDP) | 80,56 (85,11) | **avvertibile, usabile** | avvertibile, usabile | 88,61 (100,49) |
| srt_p03-r10 | cavo + GW, video su SRT (UDP) | 117,19 (122,28) | **utilizzo difficoltoso** | utilizzo difficoltoso | 126,19 (136,16) |
| srt_p04-r25 | cavo + GW, video su SRT (UDP) | 221,73 (226,03) | **inutilizzabile** | inutilizzabile | 229,93 (240,74) |
| srt_p05-r50 | cavo + GW, video su SRT (UDP) | 395,44 (399,47) | **inutilizzabile** | inutilizzabile | 402,59 (414,83) |
| srt_p06-r25j5 | cavo + GW, video su SRT (UDP) | 233,72 (245,16) | **inutilizzabile** | inutilizzabile | 242,56 (257,65) |
| srt_p07-r25j10 | cavo + GW, video su SRT (UDP) | 244,84 (265,14) | **inutilizzabile** | inutilizzabile | 249,29 (276,92) |
| srt_p08-r25j20 | cavo + GW, video su SRT (UDP) | 310,70 (336,09) | **inutilizzabile** | inutilizzabile | 320,79 (347,34) |
| srt_p09-r25p01 | cavo + GW, video su SRT (UDP) | 222,19 (226,11) | **inutilizzabile** | inutilizzabile | 229,26 (240,64) |
| srt_p10-r25p05 | cavo + GW, video su SRT (UDP) | 220,57 (225,13) | **inutilizzabile** | inutilizzabile | 229,79 (238,00) |
| srt_p11-r25p1 | cavo + GW, video su SRT (UDP) | 220,55 (225,59) | **inutilizzabile** | inutilizzabile | 230,42 (240,16) |
| srt_p12-r25p2 | cavo + GW, video su SRT (UDP) | 220,38 (233,90) | **inutilizzabile** | inutilizzabile | 227,73 (240,61) |
| srt_p13-r25ge1 | cavo + GW, video su SRT (UDP) | 221,68 (235,07) | **inutilizzabile** | inutilizzabile | 232,23 (241,01) |
| srt_p14-r25ge2 | cavo + GW, video su SRT (UDP) | 222,60 (282,56) | **inutilizzabile** | inutilizzabile | 232,61 (246,99) |
| srt_p15-r25b20 | cavo + GW, video su SRT (UDP) | 223,82 (227,27) | **inutilizzabile** | inutilizzabile | 230,21 (241,99) |
| srt_p16-r25b10 | cavo + GW, video su SRT (UDP) | 231,06 (234,18) | **inutilizzabile** | inutilizzabile | 238,81 (249,66) |
| srt_p17-r25b8 | cavo + GW, video su SRT (UDP) | 11495,94 (14273,20) | **inutilizzabile** | inutilizzabile | 11499,74 (14279,75) |
| srt_p18-r25j10p1 | cavo + GW, video su SRT (UDP) | 244,27 (260,43) | **inutilizzabile** | inutilizzabile | 247,30 (273,31) |

![Latenza percepita per scenario: mediana (barra), p95 (barretta), mano applicata (rombo), sulle fasce del prof](grafico_latenza_percepita.png)

"Mano applicata" comprende anche l'attesa dentro il visore prima di metterla nella scena: in modo DIRETTA è solo l'attesa del prossimo aggiornamento della scena; in modo FLUIDA (scenari `vid-onnx-fluida_*`) l'arrivo **non** comprende il buffer anti-jitter del visore, "applicata" sì. Il disegno sullo schermo aggiunge almeno un fotogramma (16,7 ms a 60 Hz), che qui non è misurato. Vale anche per le prove su SRT, Wi-Fi e hotspot, che usano le stesse ricevute.

## 1. Cosa è stato misurato

```
PC paziente ──► GW eno1 ──[netem]──► GW ens1 ──► SERVER IA
  videocamera, visore       ◄──[netem]── eno1 ◄── ens1 ◄──   (MANO e GIUDIZIO)
```

Il PC paziente manda le immagini della videocamera al server IA passando dal gateway (GW). Il server rimanda la MANO (i punti della mano da disegnare) e il GIUDIZIO (esercizio fatto bene o no); il PC gira la MANO al visore. Sul GW netem trattiene i pacchetti in uscita verso il server (ens1) e verso il PC (eno1): ogni scenario è un'impostazione diversa di netem. Dal 04/11 netem tocca solo la connessione dell'app (porta 8765); i PING degli orologi viaggiano a parte (porta 8766).

![Schema dei punti di misura: t1-t12, dove agisce netem, la connessione dei PING](schema_punti_misura.png)

**I due anelli.** Ogni immagine (FRAME) fa partire due risposte del server, che lavorano in parallelo e si misurano separatamente:

```
FRAME arriva (t4) → MediaPipe: 21 giunti ─┬─► MANO subito          (t5)  anello GRAFICA
                                          └─► LSTM su 60 immagini  (t6)  anello RETE NEURALE
```

- **anello GRAFICA**: immagine → MANO al PC (t1 → t11) → mano applicata nel visore: è il ritardo che il paziente vede tra la mano vera e quella virtuale;
- **anello RETE NEURALE**: immagine → GIUDIZIO al PC (t1 → t12): la valutazione del movimento, che può arrivare più tardi.

Note: Punto 3 del prof (O2): 72 prove di 90 s in laboratorio con GW e netem, 18 profili x TCP/SRT x 2 ripetizioni, ordine alternato; visore DIRETTA su USB-C, videocamera esterna SV-USB8MP02G, server IA vid-onnx (MediaPipe video + LSTM onnx-cpu)

## 2. Scenari e prove

Il netem è quello che il GW aveva davvero alla fine di ogni prova (letto da `stato_gateway.txt`).

| Scenario | netem verso il server (ens1) | netem verso il PC (eno1) | Prove usate | Prove escluse (motivo) | Frame |
|---|---|---|---|---|---|
| vid-onnx_normale | nessuno | nessuno | vid-onnx_normale_01, vid-onnx_normale_02 | — | 5384 |
| vid-onnx_p02-r5 | 5 ms | 5 ms | vid-onnx_p02-r5_01, vid-onnx_p02-r5_02 | — | 5382 |
| vid-onnx_p03-r10 | 10 ms | 10 ms | vid-onnx_p03-r10_01, vid-onnx_p03-r10_02 | — | 5386 |
| vid-onnx_p04-r25 | 25 ms | 25 ms | vid-onnx_p04-r25_01, vid-onnx_p04-r25_02 | — | 5388 |
| vid-onnx_p05-r50 | 50 ms | 50 ms | vid-onnx_p05-r50_01, vid-onnx_p05-r50_02 | — | 5387 |
| vid-onnx_p06-r25j5 | 25 ± 5 ms | 25 ± 5 ms | vid-onnx_p06-r25j5_01, vid-onnx_p06-r25j5_02 | — | 5388 |
| vid-onnx_p07-r25j10 | 25 ± 10 ms | 25 ± 10 ms | vid-onnx_p07-r25j10_01, vid-onnx_p07-r25j10_02 | — | 5388 |
| vid-onnx_p08-r25j20 | 25 ± 20 ms | 25 ± 20 ms | vid-onnx_p08-r25j20_01, vid-onnx_p08-r25j20_02 | — | 5382 |
| vid-onnx_p18-r25j10p1 | 25 ± 10 ms, perdita 1 % | 25 ± 10 ms, perdita 1 % | vid-onnx_p18-r25j10p1_01, vid-onnx_p18-r25j10p1_02 | — | 1665 |
| vid-onnx_p09-r25p01 | 25 ms, perdita 0,1 % | 25 ms, perdita 0,1 % | vid-onnx_p09-r25p01_01, vid-onnx_p09-r25p01_02 | — | 5247 |
| vid-onnx_p10-r25p05 | 25 ms, perdita 0,5 % | 25 ms, perdita 0,5 % | vid-onnx_p10-r25p05_01, vid-onnx_p10-r25p05_02 | — | 2781 |
| vid-onnx_p11-r25p1 | 25 ms, perdita 1 % | 25 ms, perdita 1 % | vid-onnx_p11-r25p1_01, vid-onnx_p11-r25p1_02 | — | 2160 |
| vid-onnx_p12-r25p2 | 25 ms, perdita 2 % | 25 ms, perdita 2 % | vid-onnx_p12-r25p2_01, vid-onnx_p12-r25p2_02 | — | 1758 |
| vid-onnx_p13-r25ge1 | 25 ms, perdita a raffica in media 2,35 % (Gilbert-Elliott: p 1 %, r 30 %, 1-h 70 %, 1-k 0,1 %) | 25 ms, perdita a raffica in media 2,35 % (Gilbert-Elliott: p 1 %, r 30 %, 1-h 70 %, 1-k 0,1 %) | vid-onnx_p13-r25ge1_01, vid-onnx_p13-r25ge1_02 | — | 2026 |
| vid-onnx_p14-r25ge2 | 25 ms, perdita a raffica in media 6,45 % (Gilbert-Elliott: p 2 %, r 20 %, 1-h 70 %, 1-k 0,1 %) | 25 ms, perdita a raffica in media 6,45 % (Gilbert-Elliott: p 2 %, r 20 %, 1-h 70 %, 1-k 0,1 %) | — | vid-onnx_p14-r25ge2_01: prova finita prima del tempo (motivo: server); vid-onnx_p14-r25ge2_02: prova finita prima del tempo (motivo: server) | 0 |
| vid-onnx_p15-r25b20 | 25 ms, banda 20 Mbit/s | 25 ms, banda 20 Mbit/s | vid-onnx_p15-r25b20_01, vid-onnx_p15-r25b20_02 | — | 5387 |
| vid-onnx_p16-r25b10 | 25 ms, banda 10 Mbit/s | 25 ms, banda 10 Mbit/s | vid-onnx_p16-r25b10_01, vid-onnx_p16-r25b10_02 | — | 5389 |
| vid-onnx_p17-r25b8 | 25 ms, banda 8 Mbit/s | 25 ms, banda 8 Mbit/s | vid-onnx_p17-r25b8_01, vid-onnx_p17-r25b8_02 | — | 5339 |
| srt_normale | nessuno | nessuno | srt_normale_01, srt_normale_02 | — | 5387 |
| srt_p02-r5 | 5 ms | 5 ms | srt_p02-r5_01, srt_p02-r5_02 | — | 5392 |
| srt_p03-r10 | 10 ms | 10 ms | srt_p03-r10_01, srt_p03-r10_02 | — | 5401 |
| srt_p04-r25 | 25 ms | 25 ms | srt_p04-r25_01, srt_p04-r25_02 | — | 5401 |
| srt_p05-r50 | 50 ms | 50 ms | srt_p05-r50_01, srt_p05-r50_02 | — | 5400 |
| srt_p06-r25j5 | 25 ± 5 ms | 25 ± 5 ms | srt_p06-r25j5_01, srt_p06-r25j5_02 | — | 5401 |
| srt_p07-r25j10 | 25 ± 10 ms | 25 ± 10 ms | srt_p07-r25j10_01, srt_p07-r25j10_02 | — | 5402 |
| srt_p08-r25j20 | 25 ± 20 ms | 25 ± 20 ms | srt_p08-r25j20_01, srt_p08-r25j20_02 | — | 5402 |
| srt_p09-r25p01 | 25 ms, perdita 0,1 % | 25 ms, perdita 0,1 % | srt_p09-r25p01_01, srt_p09-r25p01_02 | — | 5402 |
| srt_p10-r25p05 | 25 ms, perdita 0,5 % | 25 ms, perdita 0,5 % | srt_p10-r25p05_01, srt_p10-r25p05_02 | — | 5402 |
| srt_p11-r25p1 | 25 ms, perdita 1 % | 25 ms, perdita 1 % | srt_p11-r25p1_01, srt_p11-r25p1_02 | — | 5401 |
| srt_p12-r25p2 | 25 ms, perdita 2 % | 25 ms, perdita 2 % | srt_p12-r25p2_01, srt_p12-r25p2_02 | — | 5403 |
| srt_p13-r25ge1 | 25 ms, perdita a raffica in media 2,35 % (Gilbert-Elliott: p 1 %, r 30 %, 1-h 70 %, 1-k 0,1 %) | 25 ms, perdita a raffica in media 2,35 % (Gilbert-Elliott: p 1 %, r 30 %, 1-h 70 %, 1-k 0,1 %) | srt_p13-r25ge1_01, srt_p13-r25ge1_02 | — | 5402 |
| srt_p14-r25ge2 | 25 ms, perdita a raffica in media 6,45 % (Gilbert-Elliott: p 2 %, r 20 %, 1-h 70 %, 1-k 0,1 %) | 25 ms, perdita a raffica in media 6,45 % (Gilbert-Elliott: p 2 %, r 20 %, 1-h 70 %, 1-k 0,1 %) | srt_p14-r25ge2_01, srt_p14-r25ge2_02 | — | 5402 |
| srt_p15-r25b20 | 25 ms, banda 20 Mbit/s | 25 ms, banda 20 Mbit/s | srt_p15-r25b20_01, srt_p15-r25b20_02 | — | 5400 |
| srt_p16-r25b10 | 25 ms, banda 10 Mbit/s | 25 ms, banda 10 Mbit/s | srt_p16-r25b10_01, srt_p16-r25b10_02 | — | 5399 |
| srt_p17-r25b8 | 25 ms, banda 8 Mbit/s | 25 ms, banda 8 Mbit/s | srt_p17-r25b8_01, srt_p17-r25b8_02 | — | 5176 |
| srt_p18-r25j10p1 | 25 ± 10 ms, perdita 1 % | 25 ± 10 ms, perdita 1 % | srt_p18-r25j10p1_01, srt_p18-r25j10p1_02 | — | 5389 |

Filtro di netem (quali pacchetti trattiene, da `stato_gateway.txt`): vid-onnx_p02-r5: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; vid-onnx_p03-r10: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; vid-onnx_p04-r25: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; vid-onnx_p05-r50: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; vid-onnx_p06-r25j5: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; vid-onnx_p07-r25j10: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; vid-onnx_p08-r25j20: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; vid-onnx_p18-r25j10p1: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; vid-onnx_p09-r25p01: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; vid-onnx_p10-r25p05: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; vid-onnx_p11-r25p1: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; vid-onnx_p12-r25p2: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; vid-onnx_p13-r25ge1: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; vid-onnx_p14-r25ge2: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; vid-onnx_p15-r25b20: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; vid-onnx_p16-r25b10: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; vid-onnx_p17-r25b8: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; srt_p02-r5: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; srt_p03-r10: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; srt_p04-r25: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; srt_p05-r50: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; srt_p06-r25j5: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; srt_p07-r25j10: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; srt_p08-r25j20: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; srt_p09-r25p01: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; srt_p10-r25p05: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; srt_p11-r25p1: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; srt_p12-r25p2: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; srt_p13-r25ge1: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; srt_p14-r25ge2: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; srt_p15-r25b20: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; srt_p16-r25b10: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; srt_p17-r25b8: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem; srt_p18-r25j10p1: netem solo sull'app: TCP 8765 e UDP 1234: PING degli orologi, ICMP e NTP fuori da netem.

### Video: immagini al secondo e bitrate

Da `paziente_frame.csv` del PC (peso di ogni JPEG): bitrate = byte dei JPEG / durata (solo le immagini, senza le intestazioni di WebSocket, TCP e IP, circa il 3 % in più). "Offerto" = quello che la videocamera dava, contando anche le immagini buttate dal PC perché la rete non le portava via (bitrate spedito × immagini spedite e buttate / spedite). MANO e GIUDIZIO pesano poche centinaia di byte: il ritorno è sotto 0,3 Mbit/s.

| Scenario | Risoluzione | Immagini al secondo spedite | ... date dalla videocamera | Buttate dal PC | Peso mediano (KiB) | Bitrate spedito (Mbit/s) | Bitrate offerto (Mbit/s) |
|---|---|---|---|---|---|---|---|
| vid-onnx_normale | 640×480 | 30,01 | 30,01 | 0 | 31,90 | **8,04** | 8,04 |
| vid-onnx_p02-r5 | 640×480 | 30,01 | 30,01 | 0 | 35,20 | **8,67** | 8,67 |
| vid-onnx_p03-r10 | 640×480 | 30,01 | 30,01 | 0 | 35,80 | **8,79** | 8,79 |
| vid-onnx_p04-r25 | 640×480 | 30,01 | 30,01 | 0 | 35,20 | **8,53** | 8,53 |
| vid-onnx_p05-r50 | 640×480 | 29,97 | 30,01 | 7 | 34,20 | **8,41** | 8,42 |
| vid-onnx_p06-r25j5 | 640×480 | 30,01 | 30,01 | 0 | 34,30 | **8,38** | 8,38 |
| vid-onnx_p07-r25j10 | 640×480 | 30,00 | 30,01 | 1 | 32,90 | **8,12** | 8,12 |
| vid-onnx_p08-r25j20 | 640×480 | 29,98 | 30,01 | 6 | 34,60 | **8,48** | 8,49 |
| vid-onnx_p18-r25j10p1 | 640×480 | 9,26 | 29,81 | 3690 | 33,60 | **2,55** | 8,21 |
| vid-onnx_p09-r25p01 | 640×480 | 29,22 | 30,01 | 141 | 30,50 | **7,30** | 7,50 |
| vid-onnx_p10-r25p05 | 640×480 | 15,50 | 30,01 | 2602 | 33,00 | **4,14** | 8,03 |
| vid-onnx_p11-r25p1 | 640×480 | 12,03 | 30,02 | 3227 | 32,50 | **3,17** | 7,90 |
| vid-onnx_p12-r25p2 | 640×480 | 9,78 | 30,01 | 3629 | 30,40 | **2,46** | 7,54 |
| vid-onnx_p13-r25ge1 | 640×480 | 11,28 | 30,00 | 3358 | 30,90 | **2,91** | 7,73 |
| vid-onnx_p15-r25b20 | 640×480 | 30,01 | 30,01 | 0 | 29,90 | **7,49** | 7,49 |
| vid-onnx_p16-r25b10 | 640×480 | 30,01 | 30,01 | 0 | 30,90 | **7,55** | 7,55 |
| vid-onnx_p17-r25b8 | 640×480 | 29,73 | 29,99 | 47 | 30,60 | **7,45** | 7,52 |
| srt_normale | 640×480 | 30,01 | 30,01 | 0 | 32,60 | **8,00** | 8,00 |
| srt_p02-r5 | 640×480 | 30,01 | 30,01 | 0 | 35,60 | **8,65** | 8,65 |
| srt_p03-r10 | 640×480 | 30,00 | 30,00 | 0 | 35,80 | **8,72** | 8,72 |
| srt_p04-r25 | 640×480 | 30,00 | 30,00 | 0 | 33,90 | **8,37** | 8,37 |
| srt_p05-r50 | 640×480 | 30,00 | 30,00 | 0 | 34,40 | **8,39** | 8,39 |
| srt_p06-r25j5 | 640×480 | 30,00 | 30,00 | 0 | 34,30 | **8,38** | 8,38 |
| srt_p07-r25j10 | 640×480 | 30,01 | 30,01 | 0 | 34,80 | **8,47** | 8,47 |
| srt_p08-r25j20 | 640×480 | 30,01 | 30,01 | 0 | 35,20 | **8,55** | 8,55 |
| srt_p09-r25p01 | 640×480 | 30,01 | 30,01 | 0 | 30,70 | **7,53** | 7,53 |
| srt_p10-r25p05 | 640×480 | 30,01 | 30,01 | 0 | 31,60 | **7,78** | 7,78 |
| srt_p11-r25p1 | 640×480 | 30,00 | 30,00 | 0 | 32,10 | **7,84** | 7,84 |
| srt_p12-r25p2 | 640×480 | 30,01 | 30,01 | 0 | 30,80 | **7,62** | 7,62 |
| srt_p13-r25ge1 | 640×480 | 30,01 | 30,01 | 0 | 30,40 | **7,54** | 7,54 |
| srt_p14-r25ge2 | 640×480 | 30,00 | 30,00 | 0 | 29,80 | **7,35** | 7,35 |
| srt_p15-r25b20 | 640×480 | 30,00 | 30,00 | 0 | 31,30 | **7,65** | 7,65 |
| srt_p16-r25b10 | 640×480 | 30,00 | 30,00 | 0 | 31,40 | **7,70** | 7,70 |
| srt_p17-r25b8 | 640×480 | 28,80 | 30,00 | 216 | 30,40 | **7,27** | 7,58 |
| srt_p18-r25j10p1 | 640×480 | 29,93 | 29,93 | 0 | 33,90 | **8,24** | 8,24 |

## 3. Risultati principali

Mediana (95° percentile) in ms, con i frame di tutte le prove usate di ogni scenario. La tabella completa da t1 a t12 (media, mediana, deviazione standard, p95) è in `tabella_risultati.md` (sezione 10; nel PDF è in appendice).

### I due anelli affiancati

| Scenario | GRAFICA: immagine → MANO al PC (t1 → t11) | GRAFICA: immagine → mano applicata nel visore (stima) | RETE NEURALE: immagine → GIUDIZIO al PC (t1 → t12) | server, grafica: MANO pronta (t4 → t5) | server, rete neurale: GIUDIZIO pronto (t4 → t6) |
|---|---|---|---|---|---|
| vid-onnx_normale | 14,02 (15,09) | 23,06 (35,28) | 17,94 (19,03) | 11,77 (12,63) | 15,76 (16,74) |
| vid-onnx_p02-r5 | 24,16 (25,25) | 33,91 (43,70) | 28,08 (29,26) | 11,80 (12,78) | 15,77 (16,84) |
| vid-onnx_p03-r10 | 34,17 (35,25) | 43,21 (54,26) | 38,05 (39,24) | 11,83 (12,74) | 15,80 (16,83) |
| vid-onnx_p04-r25 | 64,25 (65,38) | 74,56 (84,11) | 68,10 (69,27) | 11,82 (12,68) | 15,82 (16,85) |
| vid-onnx_p05-r50 | 114,12 (115,19) | 125,23 (133,81) | 118,02 (119,20) | 11,81 (12,68) | 15,81 (16,82) |
| vid-onnx_p06-r25j5 | 74,06 (83,52) | 83,53 (98,26) | 79,22 (87,81) | 11,83 (12,72) | 15,81 (16,86) |
| vid-onnx_p07-r25j10 | 89,00 (116,14) | 98,60 (121,52) | 94,83 (121,67) | 11,91 (23,75) | 15,96 (27,63) |
| vid-onnx_p08-r25j20 | 134,39 (173,12) | 138,70 (174,07) | 140,23 (179,86) | 12,30 (26,67) | 17,48 (31,07) |
| vid-onnx_p18-r25j10p1 | 514,38 (864,39) | 525,83 (876,16) | 538,82 (875,42) | 12,16 (15,99) | 16,28 (19,76) |
| vid-onnx_p09-r25p01 | 64,73 (437,91) | 78,74 (451,23) | 68,56 (447,67) | 11,83 (20,08) | 15,87 (23,39) |
| vid-onnx_p10-r25p05 | 281,41 (599,92) | 295,32 (611,84) | 288,85 (608,54) | 12,00 (15,83) | 16,09 (19,71) |
| vid-onnx_p11-r25p1 | 501,37 (1034,00) | 513,14 (1045,79) | 528,57 (1046,99) | 12,09 (14,39) | 16,19 (18,45) |
| vid-onnx_p12-r25p2 | 472,19 (662,88) | 483,95 (666,48) | 486,26 (677,52) | 12,09 (14,49) | 16,21 (19,41) |
| vid-onnx_p13-r25ge1 | 432,75 (815,14) | 440,43 (806,13) | 443,62 (832,13) | 12,07 (15,62) | 16,15 (19,57) |
| vid-onnx_p14-r25ge2 | — | — | — | — | — |
| vid-onnx_p15-r25b20 | 76,79 (78,15) | 89,40 (98,65) | 80,54 (81,93) | 11,85 (12,68) | 15,84 (16,79) |
| vid-onnx_p16-r25b10 | 90,61 (92,61) | 101,52 (113,38) | 94,10 (96,20) | 11,86 (12,71) | 15,90 (16,90) |
| vid-onnx_p17-r25b8 | 98,29 (611,12) | 111,63 (622,63) | 101,54 (616,50) | 11,94 (12,98) | 15,97 (17,24) |
| srt_normale | 56,24 (59,42) | 65,65 (78,84) | 60,40 (63,55) | 11,80 (12,73) | 15,98 (17,05) |
| srt_p02-r5 | 79,10 (82,84) | 88,61 (100,49) | 82,99 (85,55) | 11,85 (12,79) | 15,93 (16,99) |
| srt_p03-r10 | 115,48 (119,24) | 126,19 (136,16) | 119,56 (122,72) | 11,98 (12,80) | 16,09 (17,11) |
| srt_p04-r25 | 220,19 (223,81) | 229,93 (240,74) | 224,21 (227,01) | 11,83 (12,70) | 15,93 (16,98) |
| srt_p05-r50 | 393,94 (396,56) | 402,59 (414,83) | 398,03 (400,91) | 11,95 (12,78) | 16,06 (17,06) |
| srt_p06-r25j5 | 232,74 (243,24) | 242,56 (257,65) | 236,73 (247,83) | 11,87 (12,70) | 16,03 (17,04) |
| srt_p07-r25j10 | 243,79 (262,63) | 249,29 (276,92) | 247,77 (268,57) | 11,87 (12,73) | 16,04 (17,08) |
| srt_p08-r25j20 | 309,35 (334,56) | 320,79 (347,34) | 314,18 (342,79) | 11,88 (12,76) | 16,00 (17,05) |
| srt_p09-r25p01 | 220,51 (224,02) | 229,26 (240,64) | 224,57 (226,94) | 11,74 (12,52) | 15,84 (16,78) |
| srt_p10-r25p05 | 219,07 (223,08) | 229,79 (238,00) | 223,20 (226,28) | 11,82 (12,80) | 15,93 (17,27) |
| srt_p11-r25p1 | 219,09 (223,17) | 230,42 (240,16) | 223,20 (227,39) | 11,79 (12,57) | 15,89 (16,83) |
| srt_p12-r25p2 | 218,84 (232,05) | 227,73 (240,61) | 222,93 (254,15) | 11,76 (12,62) | 15,88 (16,86) |
| srt_p13-r25ge1 | 220,12 (233,13) | 232,23 (241,01) | 224,24 (260,85) | 11,82 (15,06) | 15,93 (20,46) |
| srt_p14-r25ge2 | 221,16 (281,37) | 232,61 (246,99) | 225,27 (296,79) | 11,75 (12,64) | 15,87 (16,96) |
| srt_p15-r25b20 | 222,19 (224,47) | 230,21 (241,99) | 226,35 (228,72) | 12,20 (12,97) | 16,31 (17,30) |
| srt_p16-r25b10 | 229,55 (231,96) | 238,81 (249,66) | 233,97 (236,56) | 12,02 (12,83) | 16,29 (17,26) |
| srt_p17-r25b8 | 11493,42 (14271,19) | 11499,74 (14279,75) | 11523,81 (14287,74) | 27,67 (102,07) | 33,59 (107,46) |
| srt_p18-r25j10p1 | 243,20 (258,37) | 247,30 (273,31) | 247,40 (265,56) | 11,85 (12,69) | 15,97 (16,99) |

### Tutti i tempi principali

| Misura | vid-onnx_normale | vid-onnx_p02-r5 | vid-onnx_p03-r10 | vid-onnx_p04-r25 | vid-onnx_p05-r50 | vid-onnx_p06-r25j5 |
|---|---|---|---|---|---|---|
| t1 → t11  immagine → mano tornata al PC | 14,02 (15,09) | 24,16 (25,25) | 34,17 (35,25) | 64,25 (65,38) | 114,12 (115,19) | 74,06 (83,52) |
| t1 → t12  immagine → giudizio | 17,94 (19,03) | 28,08 (29,26) | 38,05 (39,24) | 68,10 (69,27) | 118,02 (119,20) | 79,22 (87,81) |
| rete + gateway: (t11 − t1) − (t5 − t4) | 2,23 (2,59) | 12,34 (12,68) | 22,30 (22,76) | 52,40 (52,91) | 102,28 (102,70) | 62,14 (71,42) |
| giro PC ↔ gateway (senza il gateway) | 1,28 (1,58) | 1,29 (1,55) | 1,29 (1,67) | 1,37 (1,81) | 1,29 (1,62) | 1,31 (1,67) |
| giro gateway ↔ server (senza il server) | 0,824 (1,02) | 0,822 (1,02) | 0,826 (1,04) | 0,820 (1,03) | 0,819 (1,04) | 0,872 (1,09) |
| dentro il gateway, andata FRAME (t2 → t3) | 0,082 (0,116) | 5,14 (5,21) | 10,09 (10,18) | 25,12 (25,21) | 50,08 (50,20) | 34,61 (39,03) |
| dentro il gateway, ritorno MANO (t7 → t9) | 0,032 (0,043) | 5,08 (5,09) | 10,08 (10,09) | 25,08 (25,09) | 50,08 (50,09) | 25,21 (33,00) |
| server, MANO pronta (t4 → t5) | 11,77 (12,63) | 11,80 (12,78) | 11,83 (12,74) | 11,82 (12,68) | 11,81 (12,68) | 11,83 (12,72) |
| server, GIUDIZIO pronto (t4 → t6) | 15,76 (16,74) | 15,77 (16,84) | 15,80 (16,83) | 15,82 (16,85) | 15,81 (16,82) | 15,81 (16,86) |
| t1 → MANO arrivata nel visore: latenza percepita (stima) | 15,27 (17,78) | 25,38 (28,45) | 35,52 (38,69) | 65,88 (70,17) | 115,58 (119,11) | 75,73 (85,57) |
| t1 → mano applicata nel visore (stima) | 23,06 (35,28) | 33,91 (43,70) | 43,21 (54,26) | 74,56 (84,11) | 125,23 (133,81) | 83,53 (98,26) |
| giro PC ↔ visore (ricevuta) | 2,19 (5,90) | 2,11 (6,54) | 2,36 (7,59) | 2,74 (10,96) | 2,54 (8,71) | 2,57 (7,61) |
| cattura → t1: attesa nel PC prima di partire | 1,51 (2,57) | 1,44 (2,59) | 1,49 (2,85) | 1,59 (2,91) | 1,58 (2,72) | 1,62 (2,75) |
| cattura → MANO al PC (t11) | 15,59 (17,32) | 25,70 (27,52) | 35,78 (37,63) | 65,88 (67,72) | 115,78 (117,41) | 75,81 (85,28) |
| cattura → GIUDIZIO al PC (t12) | 19,52 (21,18) | 29,63 (31,41) | 39,67 (41,56) | 69,77 (71,55) | 119,67 (121,36) | 80,95 (89,65) |
| cattura → mano applicata nel visore (stima) | 24,55 (37,17) | 35,51 (45,37) | 44,92 (55,97) | 76,33 (85,76) | 126,89 (135,56) | 85,21 (100,04) |

| Misura | vid-onnx_p07-r25j10 | vid-onnx_p08-r25j20 | vid-onnx_p18-r25j10p1 | vid-onnx_p09-r25p01 | vid-onnx_p10-r25p05 | vid-onnx_p11-r25p1 |
|---|---|---|---|---|---|---|
| t1 → t11  immagine → mano tornata al PC | 89,00 (116,14) | 134,39 (173,12) | 514,38 (864,39) | 64,73 (437,91) | 281,41 (599,92) | 501,37 (1034,00) |
| t1 → t12  immagine → giudizio | 94,83 (121,67) | 140,23 (179,86) | 538,82 (875,42) | 68,56 (447,67) | 288,85 (608,54) | 528,57 (1046,99) |
| rete + gateway: (t11 − t1) − (t5 − t4) | 76,34 (102,64) | 116,21 (159,53) | 501,66 (851,97) | 52,64 (424,98) | 269,20 (587,51) | 489,47 (1021,49) |
| giro PC ↔ gateway (senza il gateway) | 1,33 (1,80) | 1,43 (2,07) | 425,24 (774,32) | 1,50 (373,13) | 212,96 (524,60) | 421,33 (967,91) |
| giro gateway ↔ server (senza il server) | 0,900 (22,00) | 1,09 (44,29) | 0,981 (35,27) | 0,852 (1,17) | 0,900 (1,20) | 0,919 (1,29) |
| dentro il gateway, andata FRAME (t2 → t3) | 43,95 (53,55) | 63,20 (82,11) | 36,15 (87,65) | 25,12 (25,23) | 25,10 (75,82) | 25,10 (76,67) |
| dentro il gateway, ritorno MANO (t7 → t9) | 29,18 (43,23) | 41,59 (65,11) | 28,03 (43,86) | 25,08 (25,10) | 25,08 (25,09) | 25,08 (25,09) |
| server, MANO pronta (t4 → t5) | 11,91 (23,75) | 12,30 (26,67) | 12,16 (15,99) | 11,83 (20,08) | 12,00 (15,83) | 12,09 (14,39) |
| server, GIUDIZIO pronto (t4 → t6) | 15,96 (27,63) | 17,48 (31,07) | 16,28 (19,76) | 15,87 (23,39) | 16,09 (19,71) | 16,19 (18,45) |
| t1 → MANO arrivata nel visore: latenza percepita (stima) | 90,40 (118,20) | 136,02 (174,78) | 516,11 (866,19) | 67,66 (439,16) | 284,17 (601,32) | 502,56 (1036,10) |
| t1 → mano applicata nel visore (stima) | 98,60 (121,52) | 138,70 (174,07) | 525,83 (876,16) | 78,74 (451,23) | 295,32 (611,84) | 513,14 (1045,79) |
| giro PC ↔ visore (ricevuta) | 2,55 (6,99) | 2,61 (8,31) | 2,97 (10,63) | 2,81 (9,06) | 2,66 (8,77) | 2,68 (7,88) |
| cattura → t1: attesa nel PC prima di partire | 1,64 (2,75) | 1,68 (2,82) | 51,39 (67,53) | 2,20 (34,63) | 47,67 (66,67) | 49,33 (66,67) |
| cattura → MANO al PC (t11) | 90,73 (118,10) | 136,24 (175,10) | 563,23 (918,32) | 67,06 (471,27) | 332,92 (638,86) | 544,43 (1087,01) |
| cattura → GIUDIZIO al PC (t12) | 96,58 (123,69) | 142,09 (181,56) | 588,64 (928,37) | 70,88 (477,56) | 338,86 (652,20) | 581,36 (1098,28) |
| cattura → mano applicata nel visore (stima) | 100,46 (123,28) | 140,56 (175,70) | 577,48 (928,30) | 80,84 (479,31) | 345,14 (650,10) | 560,09 (1100,01) |

| Misura | vid-onnx_p12-r25p2 | vid-onnx_p13-r25ge1 | vid-onnx_p14-r25ge2 | vid-onnx_p15-r25b20 | vid-onnx_p16-r25b10 | vid-onnx_p17-r25b8 |
|---|---|---|---|---|---|---|
| t1 → t11  immagine → mano tornata al PC | 472,19 (662,88) | 432,75 (815,14) | — | 76,79 (78,15) | 90,61 (92,61) | 98,29 (611,12) |
| t1 → t12  immagine → giudizio | 486,26 (677,52) | 443,62 (832,13) | — | 80,54 (81,93) | 94,10 (96,20) | 101,54 (616,50) |
| rete + gateway: (t11 − t1) − (t5 − t4) | 459,81 (650,06) | 420,62 (802,50) | — | 64,78 (65,82) | 78,73 (80,38) | 86,12 (595,78) |
| giro PC ↔ gateway (senza il gateway) | 393,49 (571,49) | 357,37 (713,06) | — | 1,07 (1,33) | 1,26 (1,58) | 1,36 (492,17) |
| giro gateway ↔ server (senza il server) | 0,906 (52,10) | 0,921 (1,73) | — | 0,765 (0,865) | 0,750 (0,867) | 0,752 (0,918) |
| dentro il gateway, andata FRAME (t2 → t3) | 25,11 (98,22) | 25,11 (92,56) | — | 37,58 (38,59) | 51,15 (52,67) | 58,02 (144,35) |
| dentro il gateway, ritorno MANO (t7 → t9) | 25,08 (25,10) | 25,08 (25,10) | — | 25,34 (25,36) | 25,60 (25,64) | 25,73 (25,77) |
| server, MANO pronta (t4 → t5) | 12,09 (14,49) | 12,07 (15,62) | — | 11,85 (12,68) | 11,86 (12,71) | 11,94 (12,98) |
| server, GIUDIZIO pronto (t4 → t6) | 16,21 (19,41) | 16,15 (19,57) | — | 15,84 (16,79) | 15,90 (16,90) | 15,97 (17,24) |
| t1 → MANO arrivata nel visore: latenza percepita (stima) | 474,64 (664,49) | 434,78 (818,44) | — | 78,31 (81,46) | 92,07 (95,33) | 100,39 (611,95) |
| t1 → mano applicata nel visore (stima) | 483,95 (666,48) | 440,43 (806,13) | — | 89,40 (98,65) | 101,52 (113,38) | 111,63 (622,63) |
| giro PC ↔ visore (ricevuta) | 2,62 (8,02) | 2,70 (8,97) | — | 2,49 (8,57) | 2,51 (7,09) | 2,88 (9,09) |
| cattura → t1: attesa nel PC prima di partire | 36,97 (65,77) | 44,00 (66,05) | — | 1,92 (2,48) | 1,49 (2,65) | 1,65 (34,91) |
| cattura → MANO al PC (t11) | 513,60 (687,21) | 476,87 (861,07) | — | 78,74 (80,21) | 92,18 (94,53) | 100,34 (653,31) |
| cattura → GIUDIZIO al PC (t12) | 522,02 (701,29) | 487,23 (870,84) | — | 82,47 (83,99) | 95,70 (98,12) | 103,56 (658,13) |
| cattura → mano applicata nel visore (stima) | 522,56 (690,03) | 484,86 (862,37) | — | 91,34 (100,61) | 103,15 (115,12) | 113,51 (663,63) |

| Misura | srt_normale | srt_p02-r5 | srt_p03-r10 | srt_p04-r25 | srt_p05-r50 | srt_p06-r25j5 |
|---|---|---|---|---|---|---|
| t1 → t11  immagine → mano tornata al PC | 56,24 (59,42) | 79,10 (82,84) | 115,48 (119,24) | 220,19 (223,81) | 393,94 (396,56) | 232,74 (243,24) |
| t1 → t12  immagine → giudizio | 60,40 (63,55) | 82,99 (85,55) | 119,56 (122,72) | 224,21 (227,01) | 398,03 (400,91) | 236,73 (247,83) |
| rete + gateway: (t11 − t1) − (t5 − t4) | 44,37 (46,86) | 67,14 (70,58) | 103,38 (106,92) | 208,25 (211,62) | 381,90 (384,08) | 221,24 (231,20) |
| giro PC ↔ gateway (senza il gateway) | — | — | — | — | — | — |
| giro gateway ↔ server (senza il server) | — | — | — | — | — | — |
| dentro il gateway, andata FRAME (t2 → t3) | — | — | — | — | — | — |
| dentro il gateway, ritorno MANO (t7 → t9) | — | — | — | — | — | — |
| server, MANO pronta (t4 → t5) | 11,80 (12,73) | 11,85 (12,79) | 11,98 (12,80) | 11,83 (12,70) | 11,95 (12,78) | 11,87 (12,70) |
| server, GIUDIZIO pronto (t4 → t6) | 15,98 (17,05) | 15,93 (16,99) | 16,09 (17,11) | 15,93 (16,98) | 16,06 (17,06) | 16,03 (17,04) |
| t1 → MANO arrivata nel visore: latenza percepita (stima) | 57,63 (61,48) | 80,56 (85,11) | 117,19 (122,28) | 221,73 (226,03) | 395,44 (399,47) | 233,72 (245,16) |
| t1 → mano applicata nel visore (stima) | 65,65 (78,84) | 88,61 (100,49) | 126,19 (136,16) | 229,93 (240,74) | 402,59 (414,83) | 242,56 (257,65) |
| giro PC ↔ visore (ricevuta) | 2,18 (6,23) | 2,28 (7,21) | 2,44 (9,64) | 2,41 (7,55) | 2,45 (8,08) | 2,21 (6,04) |
| cattura → t1: attesa nel PC prima di partire | 1,50 (2,57) | 1,54 (2,72) | 1,54 (2,71) | 1,47 (2,61) | 1,45 (2,58) | 1,41 (2,49) |
| cattura → MANO al PC (t11) | 57,88 (61,26) | 80,72 (84,66) | 117,18 (121,24) | 221,85 (225,50) | 395,48 (398,43) | 234,13 (245,01) |
| cattura → GIUDIZIO al PC (t12) | 62,02 (65,54) | 84,59 (87,68) | 121,22 (124,73) | 225,82 (228,81) | 399,56 (402,75) | 238,05 (249,54) |
| cattura → mano applicata nel visore (stima) | 67,31 (80,49) | 90,30 (102,30) | 127,85 (138,01) | 231,55 (242,46) | 404,08 (416,55) | 244,22 (259,14) |

| Misura | srt_p07-r25j10 | srt_p08-r25j20 | srt_p09-r25p01 | srt_p10-r25p05 | srt_p11-r25p1 | srt_p12-r25p2 |
|---|---|---|---|---|---|---|
| t1 → t11  immagine → mano tornata al PC | 243,79 (262,63) | 309,35 (334,56) | 220,51 (224,02) | 219,07 (223,08) | 219,09 (223,17) | 218,84 (232,05) |
| t1 → t12  immagine → giudizio | 247,77 (268,57) | 314,18 (342,79) | 224,57 (226,94) | 223,20 (226,28) | 223,20 (227,39) | 222,93 (254,15) |
| rete + gateway: (t11 − t1) − (t5 − t4) | 231,84 (250,46) | 297,33 (322,51) | 208,66 (212,03) | 207,17 (210,60) | 207,23 (210,96) | 206,99 (220,19) |
| giro PC ↔ gateway (senza il gateway) | — | — | — | — | — | — |
| giro gateway ↔ server (senza il server) | — | — | — | — | — | — |
| dentro il gateway, andata FRAME (t2 → t3) | — | — | — | — | — | — |
| dentro il gateway, ritorno MANO (t7 → t9) | — | — | — | — | — | — |
| server, MANO pronta (t4 → t5) | 11,87 (12,73) | 11,88 (12,76) | 11,74 (12,52) | 11,82 (12,80) | 11,79 (12,57) | 11,76 (12,62) |
| server, GIUDIZIO pronto (t4 → t6) | 16,04 (17,08) | 16,00 (17,05) | 15,84 (16,78) | 15,93 (17,27) | 15,89 (16,83) | 15,88 (16,86) |
| t1 → MANO arrivata nel visore: latenza percepita (stima) | 244,84 (265,14) | 310,70 (336,09) | 222,19 (226,11) | 220,57 (225,13) | 220,55 (225,59) | 220,38 (233,90) |
| t1 → mano applicata nel visore (stima) | 249,29 (276,92) | 320,79 (347,34) | 229,26 (240,64) | 229,79 (238,00) | 230,42 (240,16) | 227,73 (240,61) |
| giro PC ↔ visore (ricevuta) | 2,31 (7,80) | 2,38 (5,85) | 2,71 (7,78) | 2,42 (6,86) | 2,35 (6,98) | 2,42 (6,54) |
| cattura → t1: attesa nel PC prima di partire | 1,41 (2,48) | 1,42 (2,44) | 2,18 (2,75) | 2,19 (2,76) | 2,17 (2,72) | 2,15 (2,70) |
| cattura → MANO al PC (t11) | 245,04 (264,66) | 310,95 (336,00) | 222,71 (226,24) | 221,27 (225,28) | 221,28 (225,37) | 221,01 (234,14) |
| cattura → GIUDIZIO al PC (t12) | 249,03 (270,19) | 315,82 (344,62) | 226,77 (229,15) | 225,42 (228,60) | 225,39 (229,53) | 225,10 (256,70) |
| cattura → mano applicata nel visore (stima) | 251,11 (278,44) | 322,32 (348,94) | 231,49 (242,85) | 232,03 (240,21) | 232,67 (242,26) | 229,83 (242,67) |

| Misura | srt_p13-r25ge1 | srt_p14-r25ge2 | srt_p15-r25b20 | srt_p16-r25b10 | srt_p17-r25b8 | srt_p18-r25j10p1 |
|---|---|---|---|---|---|---|
| t1 → t11  immagine → mano tornata al PC | 220,12 (233,13) | 221,16 (281,37) | 222,19 (224,47) | 229,55 (231,96) | 11493,42 (14271,19) | 243,20 (258,37) |
| t1 → t12  immagine → giudizio | 224,24 (260,85) | 225,27 (296,79) | 226,35 (228,72) | 233,97 (236,56) | 11523,81 (14287,74) | 247,40 (265,56) |
| rete + gateway: (t11 − t1) − (t5 − t4) | 208,10 (221,28) | 209,31 (267,96) | 209,93 (212,02) | 217,47 (219,71) | 11451,37 (14241,81) | 231,39 (246,07) |
| giro PC ↔ gateway (senza il gateway) | — | — | — | — | — | — |
| giro gateway ↔ server (senza il server) | — | — | — | — | — | — |
| dentro il gateway, andata FRAME (t2 → t3) | — | — | — | — | — | — |
| dentro il gateway, ritorno MANO (t7 → t9) | — | — | — | — | — | — |
| server, MANO pronta (t4 → t5) | 11,82 (15,06) | 11,75 (12,64) | 12,20 (12,97) | 12,02 (12,83) | 27,67 (102,07) | 11,85 (12,69) |
| server, GIUDIZIO pronto (t4 → t6) | 15,93 (20,46) | 15,87 (16,96) | 16,31 (17,30) | 16,29 (17,26) | 33,59 (107,46) | 15,97 (16,99) |
| t1 → MANO arrivata nel visore: latenza percepita (stima) | 221,68 (235,07) | 222,60 (282,56) | 223,82 (227,27) | 231,06 (234,18) | 11495,94 (14273,20) | 244,27 (260,43) |
| t1 → mano applicata nel visore (stima) | 232,23 (241,01) | 232,61 (246,99) | 230,21 (241,99) | 238,81 (249,66) | 11499,74 (14279,75) | 247,30 (273,31) |
| giro PC ↔ visore (ricevuta) | 2,40 (8,37) | 2,51 (7,93) | 2,62 (8,23) | 2,54 (6,95) | 2,58 (9,13) | 2,59 (9,19) |
| cattura → t1: attesa nel PC prima di partire | 2,17 (2,73) | 2,18 (2,78) | 1,96 (2,64) | 1,59 (2,79) | 1,46 (3,09) | 1,46 (2,36) |
| cattura → MANO al PC (t11) | 222,32 (235,45) | 223,37 (283,63) | 224,02 (226,63) | 231,22 (234,07) | 11494,53 (14272,25) | 244,69 (259,95) |
| cattura → GIUDIZIO al PC (t12) | 226,43 (262,61) | 227,50 (298,82) | 228,14 (230,80) | 235,65 (238,63) | 11525,40 (14288,86) | 248,88 (267,18) |
| cattura → mano applicata nel visore (stima) | 234,48 (243,26) | 234,87 (249,35) | 232,09 (244,12) | 240,47 (251,42) | 11501,54 (14280,94) | 249,07 (274,95) |

"cattura" = l'immagine esce dalla videocamera (`t_cattura_ns` del PC): da lì a t1 il PC la comprime e la mette in coda per l'invio. La videocamera aggiunge prima il suo ritardo (esposizione, elaborazione, USB), non misurato qui. Tutti questi tempi sono presi con l'orologio del PC.

### Grafico a barre

![Mediana (barra) e 95° percentile (barretta) dei tempi principali, per scenario; gli scenari con perdita hanno un pannello con la loro scala](grafico_barre_tempi.png)

### Barre impilate: da dove viene il tempo

![Ogni barra è la catena di uno scenario, tratto per tratto (media in ms). A righe i tratti stimati come metà del giro](grafico_barre_impilate.png)

Per le barre impilate si usa la **media** di ogni tratto: la somma dei pezzi è proprio la media del totale (con la mediana non tornerebbe). I tratti tra due macchine (PC → GW, GW → server e ritorno) sono **stime**: metà del giro, andata = ritorno; dentro il GW e dentro il server i tempi sono esatti (un solo orologio). PC → visore: da t11 alla mano applicata, anch'esso stimato. I numeri:

**Anello GRAFICA: immagine → MANO al PC → visore** (media, ms)

| Scenario | t1 → t2  PC → GW (stima) | t2 → t3  dentro il GW | t3 → t4  GW → server (stima) | t4 → t5  server | t5 → t7  server → GW (stima) | t7 → t9  dentro il GW | t9 → t11  GW → PC (stima) | t11 → mano applicata nel visore (stima) | somma |
|---|---|---|---|---|---|---|---|---|---|
| vid-onnx_normale | 0,658 | 0,075 | 0,417 | 11,94 | 0,417 | 0,034 | 0,658 | 9,80 | 24,00 |
| vid-onnx_p02-r5 | 0,654 | 5,14 | 0,415 | 12,03 | 0,415 | 5,08 | 0,654 | 9,75 | 34,14 |
| vid-onnx_p03-r10 | 0,687 | 10,10 | 0,419 | 11,97 | 0,419 | 10,08 | 0,687 | 9,59 | 43,95 |
| vid-onnx_p04-r25 | 0,751 | 25,12 | 0,415 | 11,95 | 0,415 | 25,08 | 0,751 | 10,60 | 75,09 |
| vid-onnx_p05-r50 | 0,841 | 50,09 | 0,415 | 11,97 | 0,415 | 50,08 | 0,841 | 10,75 | 125,41 |
| vid-onnx_p06-r25j5 | 0,755 | 34,74 | 0,443 | 11,95 | 0,443 | 25,32 | 0,755 | 10,45 | 84,86 |
| vid-onnx_p07-r25j10 | 0,766 | 44,41 | 1,32 | 12,86 | 1,32 | 29,58 | 0,766 | 8,56 | 99,59 |
| vid-onnx_p08-r25j20 | 0,924 | 64,07 | 5,28 | 16,75 | 5,28 | 42,13 | 0,924 | 3,79 | 139,16 |
| vid-onnx_p18-r25j10p1 | 221,00 | 40,36 | 4,12 | 12,78 | 4,12 | 29,66 | 221,00 | 10,78 | 543,81 |
| vid-onnx_p09-r25p01 | 33,22 | 26,31 | 0,756 | 12,65 | 0,756 | 25,14 | 33,22 | 8,32 | 140,37 |
| vid-onnx_p10-r25p05 | 119,65 | 29,69 | 1,17 | 12,66 | 1,17 | 25,52 | 119,65 | 11,22 | 320,72 |
| vid-onnx_p11-r25p1 | 249,98 | 32,07 | 1,86 | 12,59 | 1,86 | 25,51 | 249,98 | 12,59 | 586,43 |
| vid-onnx_p12-r25p2 | 197,30 | 38,05 | 2,83 | 12,60 | 2,83 | 27,79 | 197,30 | 7,85 | 486,54 |
| vid-onnx_p13-r25ge1 | 196,55 | 34,75 | 2,76 | 12,69 | 2,76 | 29,63 | 196,55 | 5,91 | 481,60 |
| vid-onnx_p14-r25ge2 | — | — | — | — | — | — | — | — | — |
| vid-onnx_p15-r25b20 | 0,604 | 37,77 | 0,373 | 11,95 | 0,373 | 25,34 | 0,604 | 12,03 | 89,05 |
| vid-onnx_p16-r25b10 | 0,708 | 50,97 | 0,363 | 11,95 | 0,363 | 25,60 | 0,708 | 11,11 | 101,78 |
| vid-onnx_p17-r25b8 | 31,87 | 75,17 | 1,07 | 12,52 | 1,07 | 25,73 | 31,87 | 8,80 | 188,11 |

**Anello GRAFICA: immagine → MANO al PC → visore** — senza i tempi del GW (SRT, Wi-Fi, hotspot) (media, ms)

| Scenario | rete PC ↔ server, andata + ritorno con i buffer SRT | t4 → t5  server | t11 → mano applicata nel visore (stima) | somma |
|---|---|---|---|---|
| srt_normale | 44,64 | 11,92 | 10,55 | 67,11 |
| srt_p02-r5 | 67,43 | 11,99 | 9,91 | 89,32 |
| srt_p03-r10 | 103,90 | 12,09 | 10,33 | 126,33 |
| srt_p04-r25 | 208,64 | 11,95 | 9,89 | 230,48 |
| srt_p05-r50 | 382,03 | 12,06 | 9,81 | 403,90 |
| srt_p06-r25j5 | 217,95 | 11,97 | 10,19 | 240,11 |
| srt_p07-r25j10 | 228,62 | 11,98 | 9,51 | 250,11 |
| srt_p08-r25j20 | 296,15 | 12,00 | 9,38 | 317,53 |
| srt_p09-r25p01 | 209,00 | 11,85 | 9,46 | 230,31 |
| srt_p10-r25p05 | 207,92 | 11,97 | 9,66 | 229,55 |
| srt_p11-r25p1 | 208,40 | 11,89 | 9,96 | 230,25 |
| srt_p12-r25p2 | 209,09 | 11,87 | 8,06 | 229,03 |
| srt_p13-r25ge1 | 211,02 | 12,13 | 8,56 | 231,71 |
| srt_p14-r25ge2 | 217,22 | 12,04 | 4,52 | 233,77 |
| srt_p15-r25b20 | 209,91 | 12,30 | 8,97 | 231,19 |
| srt_p16-r25b10 | 216,90 | 12,12 | 10,01 | 239,03 |
| srt_p17-r25b8 | 10510,39 | 38,67 | -37,58 | 10511,48 |
| srt_p18-r25j10p1 | 222,77 | 11,95 | 9,23 | 243,95 |

**Anello RETE NEURALE: immagine → GIUDIZIO al PC (t1 → t12)** (media, ms)

| Scenario | t1 → t2  PC → GW (stima) | t2 → t3  dentro il GW | t3 → t4  GW → server (stima) | t4 → t6  server | t6 → t8  server → GW (stima) | t8 → t10  dentro il GW | t10 → t12  GW → PC (stima) | somma |
|---|---|---|---|---|---|---|---|---|
| vid-onnx_normale | 0,636 | 0,075 | 0,400 | 15,88 | 0,400 | 0,034 | 0,636 | 18,06 |
| vid-onnx_p02-r5 | 0,646 | 5,14 | 0,398 | 15,93 | 0,398 | 5,08 | 0,646 | 28,23 |
| vid-onnx_p03-r10 | 0,653 | 10,10 | 0,403 | 15,95 | 0,403 | 10,07 | 0,653 | 38,23 |
| vid-onnx_p04-r25 | 0,679 | 25,12 | 0,398 | 15,95 | 0,398 | 25,07 | 0,679 | 68,30 |
| vid-onnx_p05-r50 | 0,633 | 50,09 | 0,393 | 15,93 | 0,393 | 50,07 | 0,633 | 118,14 |
| vid-onnx_p06-r25j5 | 0,730 | 34,75 | 0,421 | 15,95 | 0,421 | 26,35 | 0,730 | 79,34 |
| vid-onnx_p07-r25j10 | 0,753 | 44,43 | 1,28 | 16,95 | 1,28 | 31,30 | 0,753 | 96,75 |
| vid-onnx_p08-r25j20 | 0,805 | 64,10 | 5,22 | 21,23 | 5,22 | 43,84 | 0,805 | 141,22 |
| vid-onnx_p18-r25j10p1 | 227,48 | 40,31 | 4,17 | 16,88 | 4,17 | 32,14 | 227,48 | 552,65 |
| vid-onnx_p09-r25p01 | 33,88 | 26,31 | 0,741 | 16,75 | 0,741 | 25,29 | 33,88 | 137,59 |
| vid-onnx_p10-r25p05 | 121,78 | 29,66 | 1,13 | 16,75 | 1,13 | 25,69 | 121,78 | 317,93 |
| vid-onnx_p11-r25p1 | 259,25 | 31,84 | 1,84 | 16,62 | 1,84 | 26,46 | 259,25 | 597,09 |
| vid-onnx_p12-r25p2 | 200,36 | 37,76 | 2,86 | 16,77 | 2,86 | 28,41 | 200,36 | 489,38 |
| vid-onnx_p13-r25ge1 | 202,36 | 34,75 | 2,79 | 16,75 | 2,79 | 29,88 | 202,36 | 491,68 |
| vid-onnx_p14-r25ge2 | — | — | — | — | — | — | — | — |
| vid-onnx_p15-r25b20 | 0,541 | 37,80 | 0,354 | 15,94 | 0,354 | 25,12 | 0,541 | 80,65 |
| vid-onnx_p16-r25b10 | 0,606 | 51,01 | 0,346 | 16,00 | 0,346 | 25,14 | 0,606 | 94,06 |
| vid-onnx_p17-r25b8 | 32,47 | 75,34 | 1,07 | 16,59 | 1,07 | 25,16 | 32,47 | 184,19 |

**Anello RETE NEURALE: immagine → GIUDIZIO al PC (t1 → t12)** — senza i tempi del GW (SRT, Wi-Fi, hotspot) (media, ms)

| Scenario | rete PC ↔ server, andata + ritorno con i buffer SRT | t4 → t6  server | somma |
|---|---|---|---|
| srt_normale | 44,56 | 16,13 | 60,69 |
| srt_p02-r5 | 67,07 | 16,07 | 83,13 |
| srt_p03-r10 | 103,69 | 16,23 | 119,91 |
| srt_p04-r25 | 208,42 | 16,06 | 224,49 |
| srt_p05-r50 | 382,06 | 16,18 | 398,24 |
| srt_p06-r25j5 | 218,09 | 16,15 | 234,24 |
| srt_p07-r25j10 | 229,43 | 16,17 | 245,60 |
| srt_p08-r25j20 | 297,59 | 16,14 | 313,73 |
| srt_p09-r25p01 | 208,86 | 15,96 | 224,83 |
| srt_p10-r25p05 | 208,15 | 16,13 | 224,28 |
| srt_p11-r25p1 | 208,92 | 16,01 | 224,93 |
| srt_p12-r25p2 | 209,96 | 16,00 | 225,96 |
| srt_p13-r25ge1 | 211,29 | 16,38 | 227,67 |
| srt_p14-r25ge2 | 218,66 | 16,05 | 234,70 |
| srt_p15-r25b20 | 209,93 | 16,43 | 226,36 |
| srt_p16-r25b10 | 217,20 | 16,39 | 233,59 |
| srt_p17-r25b8 | 10750,50 | 44,31 | 10794,81 |
| srt_p18-r25j10p1 | 224,28 | 16,10 | 240,38 |

Colori delle barre impilate: server (esatto); rete GW ↔ server (stima: metà del giro); dentro il GW, con netem (esatto); rete lato PC: PC ↔ GW, o PC ↔ server senza GW (stima: metà del giro); PC → visore, mano applicata (stima); rete PC ↔ server con SRT (esatto, intero).

### Collegamenti a confronto: cavo + GW, SRT, Wi-Fi, hotspot

Per SRT, Wi-Fi e hotspot i tempi vengono solo da PC e server (le catture del GW non vedono le immagini su UDP, o non ci sono). "Rete" = (t11 − t1) − (t5 − t4), frame per frame: con il GW è rete + GW, senza GW è la sola rete PC ↔ server, con SRT comprende anche il ponte SRT e il suo buffer. Mediana (95° percentile) in ms; bitrate dal PC (solo JPEG) e, per SRT, entrato nel GW (UDP).

| Scenario | Collegamento | netem | Rete | t1 → t11 | cattura → MANO al PC | t1 → t12 | Immagini al secondo | Bitrate (Mbit/s) |
|---|---|---|---|---|---|---|---|---|
| vid-onnx_normale | cavo + GW, video su TCP | nessuno | 2,23 (2,59) | 14,02 (15,09) | 15,59 (17,32) | 17,94 (19,03) | 30,01 | 8,04 |
| vid-onnx_p02-r5 | cavo + GW, video su TCP | 5 ms | 12,34 (12,68) | 24,16 (25,25) | 25,70 (27,52) | 28,08 (29,26) | 30,01 | 8,67 |
| vid-onnx_p03-r10 | cavo + GW, video su TCP | 10 ms | 22,30 (22,76) | 34,17 (35,25) | 35,78 (37,63) | 38,05 (39,24) | 30,01 | 8,79 |
| vid-onnx_p04-r25 | cavo + GW, video su TCP | 25 ms | 52,40 (52,91) | 64,25 (65,38) | 65,88 (67,72) | 68,10 (69,27) | 30,01 | 8,53 |
| vid-onnx_p05-r50 | cavo + GW, video su TCP | 50 ms | 102,28 (102,70) | 114,12 (115,19) | 115,78 (117,41) | 118,02 (119,20) | 29,97 | 8,41 |
| vid-onnx_p06-r25j5 | cavo + GW, video su TCP | 25 ± 5 ms | 62,14 (71,42) | 74,06 (83,52) | 75,81 (85,28) | 79,22 (87,81) | 30,01 | 8,38 |
| vid-onnx_p07-r25j10 | cavo + GW, video su TCP | 25 ± 10 ms | 76,34 (102,64) | 89,00 (116,14) | 90,73 (118,10) | 94,83 (121,67) | 30,00 | 8,12 |
| vid-onnx_p08-r25j20 | cavo + GW, video su TCP | 25 ± 20 ms | 116,21 (159,53) | 134,39 (173,12) | 136,24 (175,10) | 140,23 (179,86) | 29,98 | 8,48 |
| vid-onnx_p18-r25j10p1 | cavo + GW, video su TCP | 25 ± 10 ms, perdita 1 % | 501,66 (851,97) | 514,38 (864,39) | 563,23 (918,32) | 538,82 (875,42) | 9,26 | 2,55 |
| vid-onnx_p09-r25p01 | cavo + GW, video su TCP | 25 ms, perdita 0,1 % | 52,64 (424,98) | 64,73 (437,91) | 67,06 (471,27) | 68,56 (447,67) | 29,22 | 7,30 |
| vid-onnx_p10-r25p05 | cavo + GW, video su TCP | 25 ms, perdita 0,5 % | 269,20 (587,51) | 281,41 (599,92) | 332,92 (638,86) | 288,85 (608,54) | 15,50 | 4,14 |
| vid-onnx_p11-r25p1 | cavo + GW, video su TCP | 25 ms, perdita 1 % | 489,47 (1021,49) | 501,37 (1034,00) | 544,43 (1087,01) | 528,57 (1046,99) | 12,03 | 3,17 |
| vid-onnx_p12-r25p2 | cavo + GW, video su TCP | 25 ms, perdita 2 % | 459,81 (650,06) | 472,19 (662,88) | 513,60 (687,21) | 486,26 (677,52) | 9,78 | 2,46 |
| vid-onnx_p13-r25ge1 | cavo + GW, video su TCP | 25 ms, perdita a raffica in media 2,35 % (Gilbert-Elliott: p 1 %, r 30 %, 1-h 70 %, 1-k 0,1 %) | 420,62 (802,50) | 432,75 (815,14) | 476,87 (861,07) | 443,62 (832,13) | 11,28 | 2,91 |
| vid-onnx_p14-r25ge2 | cavo + GW, video su TCP | 25 ms, perdita a raffica in media 6,45 % (Gilbert-Elliott: p 2 %, r 20 %, 1-h 70 %, 1-k 0,1 %) | — | — | — | — | — | — |
| vid-onnx_p15-r25b20 | cavo + GW, video su TCP | 25 ms, banda 20 Mbit/s | 64,78 (65,82) | 76,79 (78,15) | 78,74 (80,21) | 80,54 (81,93) | 30,01 | 7,49 |
| vid-onnx_p16-r25b10 | cavo + GW, video su TCP | 25 ms, banda 10 Mbit/s | 78,73 (80,38) | 90,61 (92,61) | 92,18 (94,53) | 94,10 (96,20) | 30,01 | 7,55 |
| vid-onnx_p17-r25b8 | cavo + GW, video su TCP | 25 ms, banda 8 Mbit/s | 86,12 (595,78) | 98,29 (611,12) | 100,34 (653,31) | 101,54 (616,50) | 29,73 | 7,45 |
| srt_normale | cavo + GW, video su SRT (UDP) | nessuno | 44,37 (46,86) | 56,24 (59,42) | 57,88 (61,26) | 60,40 (63,55) | 30,01 | 8,00 (UDP 8,00) |
| srt_p02-r5 | cavo + GW, video su SRT (UDP) | 5 ms | 67,14 (70,58) | 79,10 (82,84) | 80,72 (84,66) | 82,99 (85,55) | 30,01 | 8,65 (UDP 8,64) |
| srt_p03-r10 | cavo + GW, video su SRT (UDP) | 10 ms | 103,38 (106,92) | 115,48 (119,24) | 117,18 (121,24) | 119,56 (122,72) | 30,00 | 8,72 (UDP 8,72) |
| srt_p04-r25 | cavo + GW, video su SRT (UDP) | 25 ms | 208,25 (211,62) | 220,19 (223,81) | 221,85 (225,50) | 224,21 (227,01) | 30,00 | 8,37 (UDP 8,34) |
| srt_p05-r50 | cavo + GW, video su SRT (UDP) | 50 ms | 381,90 (384,08) | 393,94 (396,56) | 395,48 (398,43) | 398,03 (400,91) | 30,00 | 8,39 (UDP 8,31) |
| srt_p06-r25j5 | cavo + GW, video su SRT (UDP) | 25 ± 5 ms | 221,24 (231,20) | 232,74 (243,24) | 234,13 (245,01) | 236,73 (247,83) | 30,00 | 8,38 (UDP 8,35) |
| srt_p07-r25j10 | cavo + GW, video su SRT (UDP) | 25 ± 10 ms | 231,84 (250,46) | 243,79 (262,63) | 245,04 (264,66) | 247,77 (268,57) | 30,01 | 8,47 (UDP 8,44) |
| srt_p08-r25j20 | cavo + GW, video su SRT (UDP) | 25 ± 20 ms | 297,33 (322,51) | 309,35 (334,56) | 310,95 (336,00) | 314,18 (342,79) | 30,01 | 8,55 (UDP 8,50) |
| srt_p09-r25p01 | cavo + GW, video su SRT (UDP) | 25 ms, perdita 0,1 % | 208,66 (212,03) | 220,51 (224,02) | 222,71 (226,24) | 224,57 (226,94) | 30,01 | 7,53 (UDP 7,53) |
| srt_p10-r25p05 | cavo + GW, video su SRT (UDP) | 25 ms, perdita 0,5 % | 207,17 (210,60) | 219,07 (223,08) | 221,27 (225,28) | 223,20 (226,28) | 30,01 | 7,78 (UDP 7,82) |
| srt_p11-r25p1 | cavo + GW, video su SRT (UDP) | 25 ms, perdita 1 % | 207,23 (210,96) | 219,09 (223,17) | 221,28 (225,37) | 223,20 (227,39) | 30,00 | 7,84 (UDP 7,96) |
| srt_p12-r25p2 | cavo + GW, video su SRT (UDP) | 25 ms, perdita 2 % | 206,99 (220,19) | 218,84 (232,05) | 221,01 (234,14) | 222,93 (254,15) | 30,01 | 7,62 (UDP 7,42) |
| srt_p13-r25ge1 | cavo + GW, video su SRT (UDP) | 25 ms, perdita a raffica in media 2,35 % (Gilbert-Elliott: p 1 %, r 30 %, 1-h 70 %, 1-k 0,1 %) | 208,10 (221,28) | 220,12 (233,13) | 222,32 (235,45) | 224,24 (260,85) | 30,01 | 7,54 (UDP 7,38) |
| srt_p14-r25ge2 | cavo + GW, video su SRT (UDP) | 25 ms, perdita a raffica in media 6,45 % (Gilbert-Elliott: p 2 %, r 20 %, 1-h 70 %, 1-k 0,1 %) | 209,31 (267,96) | 221,16 (281,37) | 223,37 (283,63) | 225,27 (296,79) | 30,00 | 7,35 (UDP 8,33) |
| srt_p15-r25b20 | cavo + GW, video su SRT (UDP) | 25 ms, banda 20 Mbit/s | 209,93 (212,02) | 222,19 (224,47) | 224,02 (226,63) | 226,35 (228,72) | 30,00 | 7,65 (UDP 7,63) |
| srt_p16-r25b10 | cavo + GW, video su SRT (UDP) | 25 ms, banda 10 Mbit/s | 217,47 (219,71) | 229,55 (231,96) | 231,22 (234,07) | 233,97 (236,56) | 30,00 | 7,70 (UDP 7,68) |
| srt_p17-r25b8 | cavo + GW, video su SRT (UDP) | 25 ms, banda 8 Mbit/s | 11451,37 (14241,81) | 11493,42 (14271,19) | 11494,53 (14272,25) | 11523,81 (14287,74) | 28,80 | 7,27 (UDP 88,39) |
| srt_p18-r25j10p1 | cavo + GW, video su SRT (UDP) | 25 ± 10 ms, perdita 1 % | 231,39 (246,07) | 243,20 (258,37) | 244,69 (259,95) | 247,40 (265,56) | 29,93 | 8,24 (UDP 8,37) |

### Il server: configurazioni e dove va il tempo

Dai file del server IA (`server_frame.csv`, `server_giudizi.csv`), abbinati alle prove del PC con il t1 della prima immagine. Mediana in ms; tutti i tempi con l'orologio del server. MANO pronta (t4 → t5) = attesa in coda + decodifica + MediaPipe + scena (più pochi µs); la LSTM gira su un secondo thread, quindi il GIUDIZIO (t4 → t6) = attesa fino all'avvio della LSTM + LSTM. Gli scenari senza netem confrontano le configurazioni del server; negli altri il server lavora come nel suo scenario di base.

| Scenario | Configurazione del server | Immagini al secondo in ingresso | attesa in coda | decodifica JPEG | MediaPipe (21 giunti) | ossa e scena | MANO pronta (t4 → t5) | t4 → avvio della LSTM | LSTM | GIUDIZIO pronto (t4 → t6) |
|---|---|---|---|---|---|---|---|---|---|---|
| vid-onnx_normale | MediaPipe video, LSTM onnx-cpu | 30,01 | 0,067 | 1,12 | 9,54 | 0,605 | 11,77 | 12,05 | 3,30 | 15,76 |
| vid-onnx_p02-r5 | MediaPipe video, LSTM onnx-cpu | 30,01 | 0,067 | 1,15 | 9,55 | 0,604 | 11,80 | 12,08 | 3,30 | 15,77 |
| vid-onnx_p03-r10 | MediaPipe video, LSTM onnx-cpu | 30,02 | 0,067 | 1,17 | 9,56 | 0,606 | 11,83 | 12,11 | 3,29 | 15,80 |
| vid-onnx_p04-r25 | MediaPipe video, LSTM onnx-cpu | 30,02 | 0,067 | 1,16 | 9,56 | 0,609 | 11,82 | 12,11 | 3,30 | 15,82 |
| vid-onnx_p05-r50 | MediaPipe video, LSTM onnx-cpu | 30,01 | 0,067 | 1,15 | 9,56 | 0,609 | 11,81 | 12,10 | 3,30 | 15,81 |
| vid-onnx_p06-r25j5 | MediaPipe video, LSTM onnx-cpu | 30,03 | 0,067 | 1,14 | 9,56 | 0,609 | 11,83 | 12,11 | 3,30 | 15,81 |
| vid-onnx_p07-r25j10 | MediaPipe video, LSTM onnx-cpu | 30,02 | 0,078 | 1,13 | 9,62 | 0,607 | 11,91 | 12,22 | 3,33 | 15,96 |
| vid-onnx_p08-r25j20 | MediaPipe video, LSTM onnx-cpu | 30,02 | 0,141 | 1,18 | 9,65 | 0,608 | 12,30 | 12,73 | 3,46 | 17,48 |
| vid-onnx_p18-r25j10p1 | MediaPipe video, LSTM onnx-cpu | 9,21 | 0,079 | 1,17 | 9,78 | 0,626 | 12,16 | 12,48 | 3,37 | 16,28 |
| vid-onnx_p09-r25p01 | MediaPipe video, LSTM onnx-cpu | 29,23 | 0,068 | 1,10 | 9,58 | 0,610 | 11,83 | 12,13 | 3,32 | 15,87 |
| vid-onnx_p10-r25p05 | MediaPipe video, LSTM onnx-cpu | 15,45 | 0,077 | 1,15 | 9,67 | 0,621 | 12,00 | 12,32 | 3,36 | 16,09 |
| vid-onnx_p11-r25p1 | MediaPipe video, LSTM onnx-cpu | 11,97 | 0,078 | 1,17 | 9,73 | 0,623 | 12,09 | 12,40 | 3,37 | 16,19 |
| vid-onnx_p12-r25p2 | MediaPipe video, LSTM onnx-cpu | 9,76 | 0,077 | 1,13 | 9,75 | 0,629 | 12,09 | 12,40 | 3,39 | 16,21 |
| vid-onnx_p13-r25ge1 | MediaPipe video, LSTM onnx-cpu | 11,25 | 0,076 | 1,15 | 9,72 | 0,624 | 12,07 | 12,38 | 3,35 | 16,15 |
| vid-onnx_p15-r25b20 | MediaPipe video, LSTM onnx-cpu | 30,02 | 0,089 | 1,13 | 9,54 | 0,612 | 11,85 | 12,13 | 3,29 | 15,84 |
| vid-onnx_p16-r25b10 | MediaPipe video, LSTM onnx-cpu | 30,02 | 0,086 | 1,12 | 9,58 | 0,615 | 11,86 | 12,14 | 3,34 | 15,90 |
| vid-onnx_p17-r25b8 | MediaPipe video, LSTM onnx-cpu | 29,75 | 0,083 | 1,13 | 9,63 | 0,615 | 11,94 | 12,23 | 3,33 | 15,97 |
| srt_normale | MediaPipe video, LSTM onnx-cpu | 30,01 | 0,066 | 1,12 | 9,58 | 0,618 | 11,80 | 12,17 | 3,42 | 15,98 |
| srt_p02-r5 | MediaPipe video, LSTM onnx-cpu | 30,01 | 0,067 | 1,17 | 9,61 | 0,605 | 11,85 | 12,21 | 3,33 | 15,93 |
| srt_p03-r10 | MediaPipe video, LSTM onnx-cpu | 30,00 | 0,066 | 1,15 | 9,76 | 0,606 | 11,98 | 12,35 | 3,35 | 16,09 |
| srt_p04-r25 | MediaPipe video, LSTM onnx-cpu | 30,01 | 0,066 | 1,15 | 9,59 | 0,608 | 11,83 | 12,19 | 3,34 | 15,93 |
| srt_p05-r50 | MediaPipe video, LSTM onnx-cpu | 30,01 | 0,066 | 1,15 | 9,74 | 0,609 | 11,95 | 12,32 | 3,34 | 16,06 |
| srt_p06-r25j5 | MediaPipe video, LSTM onnx-cpu | 30,01 | 0,066 | 1,14 | 9,66 | 0,613 | 11,87 | 12,24 | 3,39 | 16,03 |
| srt_p07-r25j10 | MediaPipe video, LSTM onnx-cpu | 30,01 | 0,067 | 1,14 | 9,64 | 0,613 | 11,87 | 12,24 | 3,39 | 16,04 |
| srt_p08-r25j20 | MediaPipe video, LSTM onnx-cpu | 29,99 | 0,066 | 1,15 | 9,66 | 0,608 | 11,88 | 12,25 | 3,35 | 16,00 |
| srt_p09-r25p01 | MediaPipe video, LSTM onnx-cpu | 30,01 | 0,066 | 1,09 | 9,58 | 0,608 | 11,74 | 12,11 | 3,34 | 15,84 |
| srt_p10-r25p05 | MediaPipe video, LSTM onnx-cpu | 30,01 | 0,067 | 1,12 | 9,60 | 0,614 | 11,82 | 12,19 | 3,35 | 15,93 |
| srt_p11-r25p1 | MediaPipe video, LSTM onnx-cpu | 30,00 | 0,067 | 1,13 | 9,57 | 0,612 | 11,79 | 12,15 | 3,34 | 15,89 |
| srt_p12-r25p2 | MediaPipe video, LSTM onnx-cpu | 30,01 | 0,066 | 1,13 | 9,55 | 0,610 | 11,76 | 12,12 | 3,35 | 15,88 |
| srt_p13-r25ge1 | MediaPipe video, LSTM onnx-cpu | 30,01 | 0,066 | 1,10 | 9,63 | 0,616 | 11,82 | 12,18 | 3,36 | 15,93 |
| srt_p14-r25ge2 | MediaPipe video, LSTM onnx-cpu | 30,00 | 0,066 | 1,09 | 9,59 | 0,610 | 11,75 | 12,11 | 3,35 | 15,87 |
| srt_p15-r25b20 | MediaPipe video, LSTM onnx-cpu | 30,00 | 0,067 | 1,16 | 9,95 | 0,618 | 12,20 | 12,57 | 3,34 | 16,31 |
| srt_p16-r25b10 | MediaPipe video, LSTM onnx-cpu | 29,99 | 0,067 | 1,14 | 9,79 | 0,635 | 12,02 | 12,39 | 3,49 | 16,29 |
| srt_p17-r25b8 | MediaPipe video, LSTM onnx-cpu | 25,88 | 14,83 | 1,21 | 10,01 | 0,625 | 27,67 | 28,79 | 3,84 | 33,59 |
| srt_p18-r25j10p1 | MediaPipe video, LSTM onnx-cpu | 29,94 | 0,067 | 1,13 | 9,64 | 0,610 | 11,85 | 12,21 | 3,35 | 15,97 |

![Dentro il server, per scenario: i pezzi della MANO e del GIUDIZIO (media, ms)](grafico_server.png)

## 4. Controllo di netem

tcpdump registra i pacchetti in uscita **dopo** la coda di netem, quindi il ritardo compare dentro il gateway: l'andata t2 → t3 cresce del ritardo verso il server, il ritorno t7 → t9 del ritardo verso il PC, "rete + gateway" = (t11 − t1) − (t5 − t4) della somma (è l'RTT che stampa il PC paziente). I due giri senza il gateway non devono crescere: se crescono, netem è sulla scheda o sul filtro sbagliato. Crescita = mediana dello scenario − mediana del riferimento (uno scenario senza netem, scelto tempo per tempo: t2 → t3 e t7 → t9 bastano le catture del GW).

Esito OK se la crescita è entro la tolleranza dall'attesa: max(1 ms, 10 % dell'attesa); per i tempi del FRAME (t2 → t3 e rete + gateway) almeno 2,5 × il jitter di ens1, perché con `rate 10gbit` netem non riordina e l'ultimo pezzo TCP di un FRAME porta circa il massimo di più ritardi a caso. t1 → t11 è solo informazione: contiene anche il server, che cambia con o senza la mano davanti alla videocamera. Gli scenari con il video su SRT (e quelli senza GW) non entrano: il ponte SRT aggiunge il suo buffer. Negli scenari con perdita «TCP non regge» vuol dire: il giro PC ↔ GW è cresciuto e netem ha buttato quanto impostato (sezione 5), quindi non è un errore di misura; «TCP rimanda i pacchetti persi» è lo stesso quando la banda basterebbe (stima di Mathis): il ritardo viene dalle attese delle ritrasmissioni.

Giro PING (porta 8766): dal 04/11 i PING degli orologi viaggiano su una connessione a parte, che netem non tocca (richiesta del prof: netem solo sui flussi dell'app). Il loro giro, (t_d − t_a) − (t_c − t_b) da `paziente_ping.csv`, non deve crescere, nemmeno con la sola perdita. «non applicabile» = il controllo non vale per quello scenario: il motivo è sotto la tabella (per il giro PING: in quelle prove i PING viaggiavano ancora sulla connessione delle immagini, porta 8765, quindi dentro netem).

Riferimento principale (senza netem): **vid-onnx_normale**.

| Scenario | Tempo | Attesa (ms) | Tolleranza (± ms) | Mediana (ms) | Riferimento (ms) | Crescita (ms) | Esito |
|---|---|---|---|---|---|---|---|
| vid-onnx_p02-r5 | dentro il gateway, andata FRAME (t2 → t3) | 5,00 | 1,00 | 5,14 | 0,082 (vid-onnx_normale) | 5,06 | **OK** |
| vid-onnx_p02-r5 | dentro il gateway, ritorno MANO (t7 → t9) | 5,00 | 1,00 | 5,08 | 0,032 (vid-onnx_normale) | 5,05 | **OK** |
| vid-onnx_p02-r5 | rete + gateway: (t11 − t1) − (t5 − t4) | 10,00 | 1,00 | 12,34 | 2,23 (vid-onnx_normale) | 10,11 | **OK** |
| vid-onnx_p02-r5 | giro PC ↔ gateway (senza il gateway) | 0,000 | 1,00 | 1,29 | 1,28 (vid-onnx_normale) | 0,010 | **OK** |
| vid-onnx_p02-r5 | giro gateway ↔ server (senza il server) | 0,000 | 1,00 | 0,822 | 0,824 (vid-onnx_normale) | -0,002 | **OK** |
| vid-onnx_p02-r5 | t1 → t11 (contiene anche il server) | 10,00 | — | 24,16 | 14,02 (vid-onnx_normale) | 10,14 | **solo informazione** |
| vid-onnx_p02-r5 | giro PING (porta 8766, fuori da netem) | 0,000 | 1,00 | 1,99 | 1,86 (vid-onnx_normale) | 0,125 | **OK** |
| vid-onnx_p03-r10 | dentro il gateway, andata FRAME (t2 → t3) | 10,00 | 1,00 | 10,09 | 0,082 (vid-onnx_normale) | 10,01 | **OK** |
| vid-onnx_p03-r10 | dentro il gateway, ritorno MANO (t7 → t9) | 10,00 | 1,00 | 10,08 | 0,032 (vid-onnx_normale) | 10,05 | **OK** |
| vid-onnx_p03-r10 | rete + gateway: (t11 − t1) − (t5 − t4) | 20,00 | 2,00 | 22,30 | 2,23 (vid-onnx_normale) | 20,07 | **OK** |
| vid-onnx_p03-r10 | giro PC ↔ gateway (senza il gateway) | 0,000 | 2,00 | 1,29 | 1,28 (vid-onnx_normale) | 0,012 | **OK** |
| vid-onnx_p03-r10 | giro gateway ↔ server (senza il server) | 0,000 | 2,00 | 0,826 | 0,824 (vid-onnx_normale) | 0,002 | **OK** |
| vid-onnx_p03-r10 | t1 → t11 (contiene anche il server) | 20,00 | — | 34,17 | 14,02 (vid-onnx_normale) | 20,15 | **solo informazione** |
| vid-onnx_p03-r10 | giro PING (porta 8766, fuori da netem) | 0,000 | 2,00 | 1,84 | 1,86 (vid-onnx_normale) | -0,025 | **OK** |
| vid-onnx_p04-r25 | dentro il gateway, andata FRAME (t2 → t3) | 25,00 | 2,50 | 25,12 | 0,082 (vid-onnx_normale) | 25,04 | **OK** |
| vid-onnx_p04-r25 | dentro il gateway, ritorno MANO (t7 → t9) | 25,00 | 2,50 | 25,08 | 0,032 (vid-onnx_normale) | 25,05 | **OK** |
| vid-onnx_p04-r25 | rete + gateway: (t11 − t1) − (t5 − t4) | 50,00 | 5,00 | 52,40 | 2,23 (vid-onnx_normale) | 50,17 | **OK** |
| vid-onnx_p04-r25 | giro PC ↔ gateway (senza il gateway) | 0,000 | 5,00 | 1,37 | 1,28 (vid-onnx_normale) | 0,089 | **OK** |
| vid-onnx_p04-r25 | giro gateway ↔ server (senza il server) | 0,000 | 5,00 | 0,820 | 0,824 (vid-onnx_normale) | -0,004 | **OK** |
| vid-onnx_p04-r25 | t1 → t11 (contiene anche il server) | 50,00 | — | 64,25 | 14,02 (vid-onnx_normale) | 50,23 | **solo informazione** |
| vid-onnx_p04-r25 | giro PING (porta 8766, fuori da netem) | 0,000 | 5,00 | 1,87 | 1,86 (vid-onnx_normale) | 0,008 | **OK** |
| vid-onnx_p05-r50 | dentro il gateway, andata FRAME (t2 → t3) | 50,00 | 5,00 | 50,08 | 0,082 (vid-onnx_normale) | 49,99 | **OK** |
| vid-onnx_p05-r50 | dentro il gateway, ritorno MANO (t7 → t9) | 50,00 | 5,00 | 50,08 | 0,032 (vid-onnx_normale) | 50,05 | **OK** |
| vid-onnx_p05-r50 | rete + gateway: (t11 − t1) − (t5 − t4) | 100,00 | 10,00 | 102,28 | 2,23 (vid-onnx_normale) | 100,06 | **OK** |
| vid-onnx_p05-r50 | giro PC ↔ gateway (senza il gateway) | 0,000 | 10,00 | 1,29 | 1,28 (vid-onnx_normale) | 0,006 | **OK** |
| vid-onnx_p05-r50 | giro gateway ↔ server (senza il server) | 0,000 | 10,00 | 0,819 | 0,824 (vid-onnx_normale) | -0,005 | **OK** |
| vid-onnx_p05-r50 | t1 → t11 (contiene anche il server) | 100,00 | — | 114,12 | 14,02 (vid-onnx_normale) | 100,10 | **solo informazione** |
| vid-onnx_p05-r50 | giro PING (porta 8766, fuori da netem) | 0,000 | 10,00 | 1,79 | 1,86 (vid-onnx_normale) | -0,073 | **OK** |
| vid-onnx_p06-r25j5 | dentro il gateway, andata FRAME (t2 → t3) | 25,00 | 12,50 | 34,61 | 0,082 (vid-onnx_normale) | 34,53 | **OK** |
| vid-onnx_p06-r25j5 | dentro il gateway, ritorno MANO (t7 → t9) | 25,00 | 2,50 | 25,21 | 0,032 (vid-onnx_normale) | 25,18 | **OK** |
| vid-onnx_p06-r25j5 | rete + gateway: (t11 − t1) − (t5 − t4) | 50,00 | 12,50 | 62,14 | 2,23 (vid-onnx_normale) | 59,91 | **OK** |
| vid-onnx_p06-r25j5 | giro PC ↔ gateway (senza il gateway) | 0,000 | 5,00 | 1,31 | 1,28 (vid-onnx_normale) | 0,027 | **OK** |
| vid-onnx_p06-r25j5 | giro gateway ↔ server (senza il server) | 0,000 | 5,00 | 0,872 | 0,824 (vid-onnx_normale) | 0,048 | **OK** |
| vid-onnx_p06-r25j5 | t1 → t11 (contiene anche il server) | 50,00 | — | 74,06 | 14,02 (vid-onnx_normale) | 60,04 | **solo informazione** |
| vid-onnx_p06-r25j5 | giro PING (porta 8766, fuori da netem) | 0,000 | 5,00 | 1,77 | 1,86 (vid-onnx_normale) | -0,091 | **OK** |
| vid-onnx_p07-r25j10 | dentro il gateway, andata FRAME (t2 → t3) | 25,00 | 25,00 | 43,95 | 0,082 (vid-onnx_normale) | 43,87 | **OK** |
| vid-onnx_p07-r25j10 | dentro il gateway, ritorno MANO (t7 → t9) | 25,00 | 2,50 | 29,18 | 0,032 (vid-onnx_normale) | 29,14 | **da controllare** |
| vid-onnx_p07-r25j10 | rete + gateway: (t11 − t1) − (t5 − t4) | 50,00 | 25,00 | 76,34 | 2,23 (vid-onnx_normale) | 74,11 | **OK** |
| vid-onnx_p07-r25j10 | giro PC ↔ gateway (senza il gateway) | 0,000 | 5,00 | 1,33 | 1,28 (vid-onnx_normale) | 0,047 | **OK** |
| vid-onnx_p07-r25j10 | giro gateway ↔ server (senza il server) | 0,000 | 5,00 | 0,900 | 0,824 (vid-onnx_normale) | 0,076 | **OK** |
| vid-onnx_p07-r25j10 | t1 → t11 (contiene anche il server) | 50,00 | — | 89,00 | 14,02 (vid-onnx_normale) | 74,99 | **solo informazione** |
| vid-onnx_p07-r25j10 | giro PING (porta 8766, fuori da netem) | 0,000 | 5,00 | 1,82 | 1,86 (vid-onnx_normale) | -0,041 | **OK** |
| vid-onnx_p08-r25j20 | dentro il gateway, andata FRAME (t2 → t3) | 25,00 | 50,00 | 63,20 | 0,082 (vid-onnx_normale) | 63,11 | **OK** |
| vid-onnx_p08-r25j20 | dentro il gateway, ritorno MANO (t7 → t9) | 25,00 | 2,50 | 41,59 | 0,032 (vid-onnx_normale) | 41,56 | **da controllare** |
| vid-onnx_p08-r25j20 | rete + gateway: (t11 − t1) − (t5 − t4) | 50,00 | 50,00 | 116,21 | 2,23 (vid-onnx_normale) | 113,98 | **da controllare** |
| vid-onnx_p08-r25j20 | giro PC ↔ gateway (senza il gateway) | 0,000 | 5,00 | 1,43 | 1,28 (vid-onnx_normale) | 0,154 | **OK** |
| vid-onnx_p08-r25j20 | giro gateway ↔ server (senza il server) | 0,000 | 5,00 | 1,09 | 0,824 (vid-onnx_normale) | 0,264 | **OK** |
| vid-onnx_p08-r25j20 | t1 → t11 (contiene anche il server) | 50,00 | — | 134,39 | 14,02 (vid-onnx_normale) | 120,38 | **solo informazione** |
| vid-onnx_p08-r25j20 | giro PING (porta 8766, fuori da netem) | 0,000 | 5,00 | 1,89 | 1,86 (vid-onnx_normale) | 0,022 | **OK** |
| vid-onnx_p18-r25j10p1 | dentro il gateway, andata FRAME (t2 → t3) | 25,00 | 25,00 | 36,15 | 0,082 (vid-onnx_normale) | 36,07 | **OK** |
| vid-onnx_p18-r25j10p1 | dentro il gateway, ritorno MANO (t7 → t9) | 25,00 | 2,50 | 28,03 | 0,032 (vid-onnx_normale) | 28,00 | **da controllare** |
| vid-onnx_p18-r25j10p1 | rete + gateway: (t11 − t1) − (t5 − t4) | 50,00 | 25,00 | 501,66 | 2,23 (vid-onnx_normale) | 499,43 | **TCP non regge: le immagini si accodano nel PC** |
| vid-onnx_p18-r25j10p1 | giro PC ↔ gateway (senza il gateway) | 0,000 | 5,00 | 425,24 | 1,28 (vid-onnx_normale) | 423,96 | **TCP non regge: le immagini si accodano nel PC** |
| vid-onnx_p18-r25j10p1 | giro gateway ↔ server (senza il server) | 0,000 | 5,00 | 0,981 | 0,824 (vid-onnx_normale) | 0,157 | **OK** |
| vid-onnx_p18-r25j10p1 | t1 → t11 (contiene anche il server) | 50,00 | — | 514,38 | 14,02 (vid-onnx_normale) | 500,36 | **solo informazione** |
| vid-onnx_p18-r25j10p1 | giro PING (porta 8766, fuori da netem) | 0,000 | 5,00 | 1,81 | 1,86 (vid-onnx_normale) | -0,050 | **OK** |
| vid-onnx_p09-r25p01 | dentro il gateway, andata FRAME (t2 → t3) | 25,00 | 2,50 | 25,12 | 0,082 (vid-onnx_normale) | 25,03 | **OK** |
| vid-onnx_p09-r25p01 | dentro il gateway, ritorno MANO (t7 → t9) | 25,00 | 2,50 | 25,08 | 0,032 (vid-onnx_normale) | 25,05 | **OK** |
| vid-onnx_p09-r25p01 | rete + gateway: (t11 − t1) − (t5 − t4) | 50,00 | 5,00 | 52,64 | 2,23 (vid-onnx_normale) | 50,41 | **OK** |
| vid-onnx_p09-r25p01 | giro PC ↔ gateway (senza il gateway) | 0,000 | 5,00 | 1,50 | 1,28 (vid-onnx_normale) | 0,224 | **OK** |
| vid-onnx_p09-r25p01 | giro gateway ↔ server (senza il server) | 0,000 | 5,00 | 0,852 | 0,824 (vid-onnx_normale) | 0,028 | **OK** |
| vid-onnx_p09-r25p01 | t1 → t11 (contiene anche il server) | 50,00 | — | 64,73 | 14,02 (vid-onnx_normale) | 50,71 | **solo informazione** |
| vid-onnx_p09-r25p01 | giro PING (porta 8766, fuori da netem) | 0,000 | 5,00 | 1,71 | 1,86 (vid-onnx_normale) | -0,155 | **OK** |
| vid-onnx_p10-r25p05 | dentro il gateway, andata FRAME (t2 → t3) | 25,00 | 2,50 | 25,10 | 0,082 (vid-onnx_normale) | 25,02 | **OK** |
| vid-onnx_p10-r25p05 | dentro il gateway, ritorno MANO (t7 → t9) | 25,00 | 2,50 | 25,08 | 0,032 (vid-onnx_normale) | 25,05 | **OK** |
| vid-onnx_p10-r25p05 | rete + gateway: (t11 − t1) − (t5 − t4) | 50,00 | 5,00 | 269,20 | 2,23 (vid-onnx_normale) | 266,97 | **TCP non regge: le immagini si accodano nel PC** |
| vid-onnx_p10-r25p05 | giro PC ↔ gateway (senza il gateway) | 0,000 | 5,00 | 212,96 | 1,28 (vid-onnx_normale) | 211,68 | **TCP non regge: le immagini si accodano nel PC** |
| vid-onnx_p10-r25p05 | giro gateway ↔ server (senza il server) | 0,000 | 5,00 | 0,900 | 0,824 (vid-onnx_normale) | 0,076 | **OK** |
| vid-onnx_p10-r25p05 | t1 → t11 (contiene anche il server) | 50,00 | — | 281,41 | 14,02 (vid-onnx_normale) | 267,40 | **solo informazione** |
| vid-onnx_p10-r25p05 | giro PING (porta 8766, fuori da netem) | 0,000 | 5,00 | 1,56 | 1,86 (vid-onnx_normale) | -0,303 | **OK** |
| vid-onnx_p11-r25p1 | dentro il gateway, andata FRAME (t2 → t3) | 25,00 | 2,50 | 25,10 | 0,082 (vid-onnx_normale) | 25,02 | **OK** |
| vid-onnx_p11-r25p1 | dentro il gateway, ritorno MANO (t7 → t9) | 25,00 | 2,50 | 25,08 | 0,032 (vid-onnx_normale) | 25,05 | **OK** |
| vid-onnx_p11-r25p1 | rete + gateway: (t11 − t1) − (t5 − t4) | 50,00 | 5,00 | 489,47 | 2,23 (vid-onnx_normale) | 487,24 | **TCP non regge: le immagini si accodano nel PC** |
| vid-onnx_p11-r25p1 | giro PC ↔ gateway (senza il gateway) | 0,000 | 5,00 | 421,33 | 1,28 (vid-onnx_normale) | 420,05 | **TCP non regge: le immagini si accodano nel PC** |
| vid-onnx_p11-r25p1 | giro gateway ↔ server (senza il server) | 0,000 | 5,00 | 0,919 | 0,824 (vid-onnx_normale) | 0,095 | **OK** |
| vid-onnx_p11-r25p1 | t1 → t11 (contiene anche il server) | 50,00 | — | 501,37 | 14,02 (vid-onnx_normale) | 487,35 | **solo informazione** |
| vid-onnx_p11-r25p1 | giro PING (porta 8766, fuori da netem) | 0,000 | 5,00 | 1,67 | 1,86 (vid-onnx_normale) | -0,194 | **OK** |
| vid-onnx_p12-r25p2 | dentro il gateway, andata FRAME (t2 → t3) | 25,00 | 2,50 | 25,11 | 0,082 (vid-onnx_normale) | 25,03 | **OK** |
| vid-onnx_p12-r25p2 | dentro il gateway, ritorno MANO (t7 → t9) | 25,00 | 2,50 | 25,08 | 0,032 (vid-onnx_normale) | 25,05 | **OK** |
| vid-onnx_p12-r25p2 | rete + gateway: (t11 − t1) − (t5 − t4) | 50,00 | 5,00 | 459,81 | 2,23 (vid-onnx_normale) | 457,58 | **TCP non regge: le immagini si accodano nel PC** |
| vid-onnx_p12-r25p2 | giro PC ↔ gateway (senza il gateway) | 0,000 | 5,00 | 393,49 | 1,28 (vid-onnx_normale) | 392,21 | **TCP non regge: le immagini si accodano nel PC** |
| vid-onnx_p12-r25p2 | giro gateway ↔ server (senza il server) | 0,000 | 5,00 | 0,906 | 0,824 (vid-onnx_normale) | 0,082 | **OK** |
| vid-onnx_p12-r25p2 | t1 → t11 (contiene anche il server) | 50,00 | — | 472,19 | 14,02 (vid-onnx_normale) | 458,17 | **solo informazione** |
| vid-onnx_p12-r25p2 | giro PING (porta 8766, fuori da netem) | 0,000 | 5,00 | 1,62 | 1,86 (vid-onnx_normale) | -0,245 | **OK** |
| vid-onnx_p13-r25ge1 | dentro il gateway, andata FRAME (t2 → t3) | 25,00 | 2,50 | 25,11 | 0,082 (vid-onnx_normale) | 25,02 | **OK** |
| vid-onnx_p13-r25ge1 | dentro il gateway, ritorno MANO (t7 → t9) | 25,00 | 2,50 | 25,08 | 0,032 (vid-onnx_normale) | 25,05 | **OK** |
| vid-onnx_p13-r25ge1 | rete + gateway: (t11 − t1) − (t5 − t4) | 50,00 | 5,00 | 420,62 | 2,23 (vid-onnx_normale) | 418,39 | **TCP non regge: le immagini si accodano nel PC** |
| vid-onnx_p13-r25ge1 | giro PC ↔ gateway (senza il gateway) | 0,000 | 5,00 | 357,37 | 1,28 (vid-onnx_normale) | 356,09 | **TCP non regge: le immagini si accodano nel PC** |
| vid-onnx_p13-r25ge1 | giro gateway ↔ server (senza il server) | 0,000 | 5,00 | 0,921 | 0,824 (vid-onnx_normale) | 0,097 | **OK** |
| vid-onnx_p13-r25ge1 | t1 → t11 (contiene anche il server) | 50,00 | — | 432,75 | 14,02 (vid-onnx_normale) | 418,74 | **solo informazione** |
| vid-onnx_p13-r25ge1 | giro PING (porta 8766, fuori da netem) | 0,000 | 5,00 | 1,70 | 1,86 (vid-onnx_normale) | -0,168 | **OK** |
| vid-onnx_p14-r25ge2 | dentro il gateway, andata FRAME (t2 → t3) | 25,00 | 2,50 | — | 0,082 (vid-onnx_normale) | — | **nessun dato** |
| vid-onnx_p14-r25ge2 | dentro il gateway, ritorno MANO (t7 → t9) | 25,00 | 2,50 | — | 0,032 (vid-onnx_normale) | — | **nessun dato** |
| vid-onnx_p14-r25ge2 | rete + gateway: (t11 − t1) − (t5 − t4) | 50,00 | 5,00 | — | 2,23 (vid-onnx_normale) | — | **nessun dato** |
| vid-onnx_p14-r25ge2 | giro PC ↔ gateway (senza il gateway) | 0,000 | 5,00 | — | 1,28 (vid-onnx_normale) | — | **nessun dato** |
| vid-onnx_p14-r25ge2 | giro gateway ↔ server (senza il server) | 0,000 | 5,00 | — | 0,824 (vid-onnx_normale) | — | **nessun dato** |
| vid-onnx_p14-r25ge2 | t1 → t11 (contiene anche il server) | 50,00 | — | — | 14,02 (vid-onnx_normale) | — | **solo informazione** |
| vid-onnx_p14-r25ge2 | giro PING (porta 8766, fuori da netem) | 0,000 | 5,00 | — | 1,86 (vid-onnx_normale) | — | **nessun dato** |
| vid-onnx_p15-r25b20 | dentro il gateway, andata FRAME (t2 → t3) | 25,00 | 2,50 | — | — | — | **non applicabile** |
| vid-onnx_p15-r25b20 | dentro il gateway, ritorno MANO (t7 → t9) | 25,00 | 2,50 | 25,34 | 0,032 (vid-onnx_normale) | 25,31 | **OK** |
| vid-onnx_p15-r25b20 | rete + gateway: (t11 − t1) − (t5 − t4) | 50,00 | 5,00 | — | — | — | **non applicabile** |
| vid-onnx_p15-r25b20 | giro PC ↔ gateway (senza il gateway) | 0,000 | 5,00 | — | — | — | **non applicabile** |
| vid-onnx_p15-r25b20 | giro gateway ↔ server (senza il server) | 0,000 | 5,00 | 0,765 | 0,824 (vid-onnx_normale) | -0,059 | **OK** |
| vid-onnx_p15-r25b20 | t1 → t11 (contiene anche il server) | 50,00 | — | 76,79 | 14,02 (vid-onnx_normale) | 62,77 | **solo informazione** |
| vid-onnx_p15-r25b20 | giro PING (porta 8766, fuori da netem) | 0,000 | 5,00 | 1,42 | 1,86 (vid-onnx_normale) | -0,445 | **OK** |
| vid-onnx_p16-r25b10 | dentro il gateway, andata FRAME (t2 → t3) | 25,00 | 2,50 | — | — | — | **non applicabile** |
| vid-onnx_p16-r25b10 | dentro il gateway, ritorno MANO (t7 → t9) | 25,00 | 2,50 | 25,60 | 0,032 (vid-onnx_normale) | 25,57 | **OK** |
| vid-onnx_p16-r25b10 | rete + gateway: (t11 − t1) − (t5 − t4) | 50,00 | 5,00 | — | — | — | **non applicabile** |
| vid-onnx_p16-r25b10 | giro PC ↔ gateway (senza il gateway) | 0,000 | 5,00 | — | — | — | **non applicabile** |
| vid-onnx_p16-r25b10 | giro gateway ↔ server (senza il server) | 0,000 | 5,00 | 0,750 | 0,824 (vid-onnx_normale) | -0,074 | **OK** |
| vid-onnx_p16-r25b10 | t1 → t11 (contiene anche il server) | 50,00 | — | 90,61 | 14,02 (vid-onnx_normale) | 76,59 | **solo informazione** |
| vid-onnx_p16-r25b10 | giro PING (porta 8766, fuori da netem) | 0,000 | 5,00 | 1,71 | 1,86 (vid-onnx_normale) | -0,152 | **OK** |
| vid-onnx_p17-r25b8 | dentro il gateway, andata FRAME (t2 → t3) | 25,00 | 2,50 | — | — | — | **non applicabile** |
| vid-onnx_p17-r25b8 | dentro il gateway, ritorno MANO (t7 → t9) | 25,00 | 2,50 | 25,73 | 0,032 (vid-onnx_normale) | 25,69 | **OK** |
| vid-onnx_p17-r25b8 | rete + gateway: (t11 − t1) − (t5 − t4) | 50,00 | 5,00 | — | — | — | **non applicabile** |
| vid-onnx_p17-r25b8 | giro PC ↔ gateway (senza il gateway) | 0,000 | 5,00 | — | — | — | **non applicabile** |
| vid-onnx_p17-r25b8 | giro gateway ↔ server (senza il server) | 0,000 | 5,00 | 0,752 | 0,824 (vid-onnx_normale) | -0,072 | **OK** |
| vid-onnx_p17-r25b8 | t1 → t11 (contiene anche il server) | 50,00 | — | 98,29 | 14,02 (vid-onnx_normale) | 84,27 | **solo informazione** |
| vid-onnx_p17-r25b8 | giro PING (porta 8766, fuori da netem) | 0,000 | 5,00 | 1,64 | 1,86 (vid-onnx_normale) | -0,222 | **OK** |

- **vid-onnx_p15-r25b20**, «non applicabile»: con la banda limitata da netem a 20 Mbit/s un'immagine impiega anche il tempo per passare (circa 35 KB in 14 ms) e, se la banda non basta, aspetta in coda o nel PC: la crescita non è solo il ritardo.
- **vid-onnx_p16-r25b10**, «non applicabile»: con la banda limitata da netem a 10 Mbit/s un'immagine impiega anche il tempo per passare (circa 35 KB in 29 ms) e, se la banda non basta, aspetta in coda o nel PC: la crescita non è solo il ritardo.
- **vid-onnx_p17-r25b8**, «non applicabile»: con la banda limitata da netem a 8 Mbit/s un'immagine impiega anche il tempo per passare (circa 35 KB in 36 ms) e, se la banda non basta, aspetta in coda o nel PC: la crescita non è solo il ritardo.

![Controllo di netem: crescita misurata e attesa (scenari senza perdita)](grafico_controllo_netem.png)

Jitter di netem: deviazione standard dell'andata dentro il GW (t2 → t3) e jitter impostato. Non è un esito: un FRAME si misura sul suo ultimo pezzo TCP, che porta circa il massimo di più ritardi a caso, quindi la deviazione misurata viene di solito più piccola.

| Scenario | Jitter impostato (ms) | Deviazione standard t2 → t3 (ms) |
|---|---|---|
| vid-onnx_p06-r25j5 | 5,00 | 2,49 |
| vid-onnx_p07-r25j10 | 10,00 | 5,05 |
| vid-onnx_p08-r25j20 | 20,00 | 10,14 |
| vid-onnx_p18-r25j10p1 | 10,00 | 19,17 |
| srt_p06-r25j5 | 5,00 | — |
| srt_p07-r25j10 | 10,00 | — |
| srt_p08-r25j20 | 20,00 | — |
| srt_p18-r25j10p1 | 10,00 | — |

## 5. Perdita: quanto ha buttato netem e cosa fa TCP

netem butta i pacchetti nella coda di uscita, prima del punto in cui tcpdump li registra: un pacchetto dell'app (porta 8765) entrato da una scheda del GW e mai uscito dall'altra l'ha buttato netem. Il pacchetto si riconosce da IP, porte, IP id, seq TCP e lunghezza; quello che TCP rimanda ha un altro IP id, quindi conta a parte. Esito «come impostata» se i buttati sono quelli attesi entro 3 deviazioni standard (n·p ± 3·√(n·p·(1−p)), + 1 pacchetto); senza perdita impostata non deve sparire niente («nessuno buttato»). Con le perdite a raffica p è la perdita media del modello e la varianza si moltiplica per il suo fattore (le perdite vicine si somigliano); con la banda limitata netem butta anche i pacchetti che trovano la coda piena («anche la coda piena»). Contano solo i pacchetti entrati mentre registravano tutte e due le catture.

| Scenario | Verso | Perdita impostata | Con dati: buttati / entrati | ACK puri: buttati / entrati | Tutti: buttati / entrati | Esito |
|---|---|---|---|---|---|---|
| vid-onnx_normale | verso il server | 0 % | 0 / 126589 (0 %) | 0 / 5270 (0 %) | 0 / 131859 (0 %) | **nessuno buttato** |
| vid-onnx_normale | verso il PC | 0 % | 0 / 10652 (0 %) | 0 / 16528 (0 %) | 0 / 27180 (0 %) | **nessuno buttato** |
| vid-onnx_p02-r5 | verso il server | 0 % | 0 / 135468 (0 %) | 0 / 5245 (0 %) | 0 / 140713 (0 %) | **nessuno buttato** |
| vid-onnx_p02-r5 | verso il PC | 0 % | 0 / 10648 (0 %) | 0 / 17679 (0 %) | 0 / 28327 (0 %) | **nessuno buttato** |
| vid-onnx_p03-r10 | verso il server | 0 % | 0 / 138636 (0 %) | 0 / 5187 (0 %) | 0 / 143823 (0 %) | **nessuno buttato** |
| vid-onnx_p03-r10 | verso il PC | 0 % | 0 / 10656 (0 %) | 0 / 19106 (0 %) | 0 / 29762 (0 %) | **nessuno buttato** |
| vid-onnx_p04-r25 | verso il server | 0 % | 0 / 134366 (0 %) | 0 / 4907 (0 %) | 0 / 139273 (0 %) | **nessuno buttato** |
| vid-onnx_p04-r25 | verso il PC | 0 % | 0 / 10660 (0 %) | 0 / 18450 (0 %) | 0 / 29110 (0 %) | **nessuno buttato** |
| vid-onnx_p05-r50 | verso il server | 0 % | 0 / 131906 (0 %) | 0 / 7077 (0 %) | 0 / 138983 (0 %) | **nessuno buttato** |
| vid-onnx_p05-r50 | verso il PC | 0 % | 0 / 10658 (0 %) | 0 / 18360 (0 %) | 0 / 29018 (0 %) | **nessuno buttato** |
| vid-onnx_p06-r25j5 | verso il server | 0 % | 0 / 132070 (0 %) | 0 / 6097 (0 %) | 0 / 138167 (0 %) | **nessuno buttato** |
| vid-onnx_p06-r25j5 | verso il PC | 0 % | 0 / 10660 (0 %) | 0 / 32150 (0 %) | 0 / 42810 (0 %) | **nessuno buttato** |
| vid-onnx_p07-r25j10 | verso il server | 0 % | 0 / 128276 (0 %) | 0 / 5349 (0 %) | 0 / 133625 (0 %) | **nessuno buttato** |
| vid-onnx_p07-r25j10 | verso il PC | 0 % | 0 / 10660 (0 %) | 0 / 30587 (0 %) | 0 / 41247 (0 %) | **nessuno buttato** |
| vid-onnx_p08-r25j20 | verso il server | 0 % | 0 / 132814 (0 %) | 0 / 4259 (0 %) | 0 / 137073 (0 %) | **nessuno buttato** |
| vid-onnx_p08-r25j20 | verso il PC | 0 % | 0 / 10648 (0 %) | 0 / 27506 (0 %) | 0 / 38154 (0 %) | **nessuno buttato** |
| vid-onnx_p18-r25j10p1 | verso il server | 1 % | 417 / 39751 (1,05 %) | 0 / 694 (0 %) | 417 / 40445 (1,03 %) | **come impostata** |
| vid-onnx_p18-r25j10p1 | verso il PC | 1 % | 38 / 3265 (1,16 %) | 153 / 15631 (0,98 %) | 191 / 18896 (1,01 %) | **come impostata** |
| vid-onnx_p09-r25p01 | verso il server | 0,1 % | 111 / 114430 (0,097 %) | 0 / 4592 (0 %) | 111 / 119022 (0,0933 %) | **come impostata** |
| vid-onnx_p09-r25p01 | verso il PC | 0,1 % | 12 / 10392 (0,12 %) | 23 / 23310 (0,0987 %) | 35 / 33702 (0,1 %) | **come impostata** |
| vid-onnx_p10-r25p05 | verso il server | 0,5 % | 322 / 64185 (0,5 %) | 10 / 2204 (0,45 %) | 332 / 66389 (0,5 %) | **come impostata** |
| vid-onnx_p10-r25p05 | verso il PC | 0,5 % | 24 / 5475 (0,44 %) | 96 / 19392 (0,49 %) | 120 / 24867 (0,48 %) | **come impostata** |
| vid-onnx_p11-r25p1 | verso il server | 1 % | 471 / 49253 (0,96 %) | 15 / 1663 (0,9 %) | 486 / 50916 (0,95 %) | **come impostata** |
| vid-onnx_p11-r25p1 | verso il PC | 1 % | 29 / 4238 (0,68 %) | 161 / 15166 (1,06 %) | 190 / 19404 (0,98 %) | **come impostata** |
| vid-onnx_p12-r25p2 | verso il server | 2 % | 800 / 38724 (2,07 %) | 27 / 1330 (2,03 %) | 827 / 40054 (2,06 %) | **come impostata** |
| vid-onnx_p12-r25p2 | verso il PC | 2 % | 81 / 3482 (2,33 %) | 260 / 13352 (1,95 %) | 341 / 16834 (2,03 %) | **come impostata** |
| vid-onnx_p13-r25ge1 | verso il server | 2,35 % | 976 / 45822 (2,13 %) | 39 / 1780 (2,19 %) | 1015 / 47602 (2,13 %) | **come impostata** |
| vid-onnx_p13-r25ge1 | verso il PC | 2,35 % | 103 / 4023 (2,56 %) | 303 / 13087 (2,32 %) | 406 / 17110 (2,37 %) | **come impostata** |
| vid-onnx_p15-r25b20 | verso il server | 0 % | 0 / 117595 (0 %) | 0 / 7067 (0 %) | 0 / 124662 (0 %) | **nessuno buttato** |
| vid-onnx_p15-r25b20 | verso il PC | 0 % | 0 / 10658 (0 %) | 0 / 112866 (0 %) | 0 / 123524 (0 %) | **nessuno buttato** |
| vid-onnx_p16-r25b10 | verso il server | 0 % | 0 / 118219 (0 %) | 0 / 7058 (0 %) | 0 / 125277 (0 %) | **nessuno buttato** |
| vid-onnx_p16-r25b10 | verso il PC | 0 % | 0 / 10662 (0 %) | 0 / 115221 (0 %) | 0 / 125883 (0 %) | **nessuno buttato** |
| vid-onnx_p17-r25b8 | verso il server | 0 % | 1771 / 120104 (1,47 %) | 2 / 4482 (0,0446 %) | 1773 / 124586 (1,42 %) | **più del previsto: anche la coda piena (banda limitata)** |
| vid-onnx_p17-r25b8 | verso il PC | 0 % | 0 / 10562 (0 %) | 0 / 116438 (0 %) | 0 / 127000 (0 %) | **nessuno buttato** |
| srt_normale | verso il server (UDP, SRT) | 0 % | 0 / 153093 (0 %) | — | 0 / 153093 (0 %) | **nessuno buttato** |
| srt_normale | verso il PC (UDP, SRT) | 0 % | 0 / 24571 (0 %) | — | 0 / 24571 (0 %) | **nessuno buttato** |
| srt_p02-r5 | verso il server (UDP, SRT) | 0 % | 0 / 165120 (0 %) | — | 0 / 165120 (0 %) | **nessuno buttato** |
| srt_p02-r5 | verso il PC (UDP, SRT) | 0 % | 0 / 25616 (0 %) | — | 0 / 25616 (0 %) | **nessuno buttato** |
| srt_p03-r10 | verso il server (UDP, SRT) | 0 % | 0 / 166371 (0 %) | — | 0 / 166371 (0 %) | **nessuno buttato** |
| srt_p03-r10 | verso il PC (UDP, SRT) | 0 % | 0 / 24737 (0 %) | — | 0 / 24737 (0 %) | **nessuno buttato** |
| srt_p04-r25 | verso il server (UDP, SRT) | 0 % | 0 / 160420 (0 %) | — | 0 / 160420 (0 %) | **nessuno buttato** |
| srt_p04-r25 | verso il PC (UDP, SRT) | 0 % | 0 / 24718 (0 %) | — | 0 / 24718 (0 %) | **nessuno buttato** |
| srt_p05-r50 | verso il server (UDP, SRT) | 0 % | 0 / 159905 (0 %) | — | 0 / 159905 (0 %) | **nessuno buttato** |
| srt_p05-r50 | verso il PC (UDP, SRT) | 0 % | 0 / 24817 (0 %) | — | 0 / 24817 (0 %) | **nessuno buttato** |
| srt_p06-r25j5 | verso il server (UDP, SRT) | 0 % | 0 / 161794 (0 %) | — | 0 / 161794 (0 %) | **nessuno buttato** |
| srt_p06-r25j5 | verso il PC (UDP, SRT) | 0 % | 0 / 27560 (0 %) | — | 0 / 27560 (0 %) | **nessuno buttato** |
| srt_p07-r25j10 | verso il server (UDP, SRT) | 0 % | 0 / 162385 (0 %) | — | 0 / 162385 (0 %) | **nessuno buttato** |
| srt_p07-r25j10 | verso il PC (UDP, SRT) | 0 % | 0 / 27305 (0 %) | — | 0 / 27305 (0 %) | **nessuno buttato** |
| srt_p08-r25j20 | verso il server (UDP, SRT) | 0 % | 0 / 160287 (0 %) | — | 0 / 160287 (0 %) | **nessuno buttato** |
| srt_p08-r25j20 | verso il PC (UDP, SRT) | 0 % | 0 / 24992 (0 %) | — | 0 / 24992 (0 %) | **nessuno buttato** |
| srt_p09-r25p01 | verso il server (UDP, SRT) | 0,1 % | 155 / 146391 (0,11 %) | — | 155 / 146391 (0,11 %) | **come impostata** |
| srt_p09-r25p01 | verso il PC (UDP, SRT) | 0,1 % | 31 / 24908 (0,12 %) | — | 31 / 24908 (0,12 %) | **come impostata** |
| srt_p10-r25p05 | verso il server (UDP, SRT) | 0,5 % | 727 / 150714 (0,48 %) | — | 727 / 150714 (0,48 %) | **come impostata** |
| srt_p10-r25p05 | verso il PC (UDP, SRT) | 0,5 % | 130 / 25581 (0,51 %) | — | 130 / 25581 (0,51 %) | **come impostata** |
| srt_p11-r25p1 | verso il server (UDP, SRT) | 1 % | 1558 / 153109 (1,02 %) | — | 1558 / 153109 (1,02 %) | **come impostata** |
| srt_p11-r25p1 | verso il PC (UDP, SRT) | 1 % | 285 / 26366 (1,08 %) | — | 285 / 26366 (1,08 %) | **come impostata** |
| srt_p12-r25p2 | verso il server (UDP, SRT) | 2 % | 3035 / 151274 (2,01 %) | — | 3035 / 151274 (2,01 %) | **come impostata** |
| srt_p12-r25p2 | verso il PC (UDP, SRT) | 2 % | 532 / 28237 (1,88 %) | — | 532 / 28237 (1,88 %) | **come impostata** |
| srt_p13-r25ge1 | verso il server (UDP, SRT) | 2,35 % | 3434 / 150644 (2,28 %) | — | 3434 / 150644 (2,28 %) | **come impostata** |
| srt_p13-r25ge1 | verso il PC (UDP, SRT) | 2,35 % | 613 / 26948 (2,27 %) | — | 613 / 26948 (2,27 %) | **come impostata** |
| srt_p14-r25ge2 | verso il server (UDP, SRT) | 6,45 % | 10179 / 158364 (6,43 %) | — | 10179 / 158364 (6,43 %) | **come impostata** |
| srt_p14-r25ge2 | verso il PC (UDP, SRT) | 6,45 % | 1942 / 29933 (6,49 %) | — | 1942 / 29933 (6,49 %) | **come impostata** |
| srt_p15-r25b20 | verso il server (UDP, SRT) | 0 % | 0 / 153306 (0 %) | — | 0 / 153306 (0 %) | **nessuno buttato** |
| srt_p15-r25b20 | verso il PC (UDP, SRT) | 0 % | 0 / 29570 (0 %) | — | 0 / 29570 (0 %) | **nessuno buttato** |
| srt_p16-r25b10 | verso il server (UDP, SRT) | 0 % | 0 / 157328 (0 %) | — | 0 / 157328 (0 %) | **nessuno buttato** |
| srt_p16-r25b10 | verso il PC (UDP, SRT) | 0 % | 0 / 32309 (0 %) | — | 0 / 32309 (0 %) | **nessuno buttato** |
| srt_p17-r25b8 | verso il server (UDP, SRT) | 0 % | 1464655 / 1610826 (90,93 %) | — | 1464655 / 1610826 (90,93 %) | **più del previsto: anche la coda piena (banda limitata)** |
| srt_p17-r25b8 | verso il PC (UDP, SRT) | 0 % | 0 / 24300 (0 %) | — | 0 / 24300 (0 %) | **nessuno buttato** |
| srt_p18-r25j10p1 | verso il server (UDP, SRT) | 1 % | 1524 / 159355 (0,96 %) | — | 1524 / 159355 (0,96 %) | **come impostata** |
| srt_p18-r25j10p1 | verso il PC (UDP, SRT) | 1 % | 237 / 26518 (0,89 %) | — | 237 / 26518 (0,89 %) | **come impostata** |

PING degli orologi (porta 8766, fuori da netem): non deve sparire nessun pacchetto, nemmeno negli scenari con perdita.

| Scenario | Verso | Buttati / entrati | Esito |
|---|---|---|---|
| vid-onnx_normale | verso il server | 0 / 371 | **nessuno buttato** |
| vid-onnx_normale | verso il PC | 0 / 187 | **nessuno buttato** |
| vid-onnx_p02-r5 | verso il server | 0 / 371 | **nessuno buttato** |
| vid-onnx_p02-r5 | verso il PC | 0 / 187 | **nessuno buttato** |
| vid-onnx_p03-r10 | verso il server | 0 / 378 | **nessuno buttato** |
| vid-onnx_p03-r10 | verso il PC | 0 / 186 | **nessuno buttato** |
| vid-onnx_p04-r25 | verso il server | 0 / 377 | **nessuno buttato** |
| vid-onnx_p04-r25 | verso il PC | 0 / 186 | **nessuno buttato** |
| vid-onnx_p05-r50 | verso il server | 0 / 377 | **nessuno buttato** |
| vid-onnx_p05-r50 | verso il PC | 0 / 186 | **nessuno buttato** |
| vid-onnx_p06-r25j5 | verso il server | 0 / 378 | **nessuno buttato** |
| vid-onnx_p06-r25j5 | verso il PC | 0 / 186 | **nessuno buttato** |
| vid-onnx_p07-r25j10 | verso il server | 0 / 376 | **nessuno buttato** |
| vid-onnx_p07-r25j10 | verso il PC | 0 / 186 | **nessuno buttato** |
| vid-onnx_p08-r25j20 | verso il server | 0 / 374 | **nessuno buttato** |
| vid-onnx_p08-r25j20 | verso il PC | 0 / 186 | **nessuno buttato** |
| vid-onnx_p18-r25j10p1 | verso il server | 0 / 378 | **nessuno buttato** |
| vid-onnx_p18-r25j10p1 | verso il PC | 0 / 186 | **nessuno buttato** |
| vid-onnx_p09-r25p01 | verso il server | 0 / 378 | **nessuno buttato** |
| vid-onnx_p09-r25p01 | verso il PC | 0 / 186 | **nessuno buttato** |
| vid-onnx_p10-r25p05 | verso il server | 0 / 376 | **nessuno buttato** |
| vid-onnx_p10-r25p05 | verso il PC | 0 / 186 | **nessuno buttato** |
| vid-onnx_p11-r25p1 | verso il server | 0 / 377 | **nessuno buttato** |
| vid-onnx_p11-r25p1 | verso il PC | 0 / 186 | **nessuno buttato** |
| vid-onnx_p12-r25p2 | verso il server | 0 / 377 | **nessuno buttato** |
| vid-onnx_p12-r25p2 | verso il PC | 0 / 186 | **nessuno buttato** |
| vid-onnx_p13-r25ge1 | verso il server | 0 / 377 | **nessuno buttato** |
| vid-onnx_p13-r25ge1 | verso il PC | 0 / 186 | **nessuno buttato** |
| vid-onnx_p15-r25b20 | verso il server | 0 / 378 | **nessuno buttato** |
| vid-onnx_p15-r25b20 | verso il PC | 0 / 186 | **nessuno buttato** |
| vid-onnx_p16-r25b10 | verso il server | 0 / 377 | **nessuno buttato** |
| vid-onnx_p16-r25b10 | verso il PC | 0 / 187 | **nessuno buttato** |
| vid-onnx_p17-r25b8 | verso il server | 0 / 378 | **nessuno buttato** |
| vid-onnx_p17-r25b8 | verso il PC | 0 / 186 | **nessuno buttato** |
| srt_normale | verso il server | 0 / 377 | **nessuno buttato** |
| srt_normale | verso il PC | 0 / 193 | **nessuno buttato** |
| srt_p02-r5 | verso il server | 0 / 376 | **nessuno buttato** |
| srt_p02-r5 | verso il PC | 0 / 192 | **nessuno buttato** |
| srt_p03-r10 | verso il server | 0 / 377 | **nessuno buttato** |
| srt_p03-r10 | verso il PC | 0 / 193 | **nessuno buttato** |
| srt_p04-r25 | verso il server | 0 / 378 | **nessuno buttato** |
| srt_p04-r25 | verso il PC | 0 / 195 | **nessuno buttato** |
| srt_p05-r50 | verso il server | 0 / 377 | **nessuno buttato** |
| srt_p05-r50 | verso il PC | 0 / 193 | **nessuno buttato** |
| srt_p06-r25j5 | verso il server | 0 / 378 | **nessuno buttato** |
| srt_p06-r25j5 | verso il PC | 0 / 196 | **nessuno buttato** |
| srt_p07-r25j10 | verso il server | 0 / 376 | **nessuno buttato** |
| srt_p07-r25j10 | verso il PC | 0 / 192 | **nessuno buttato** |
| srt_p08-r25j20 | verso il server | 0 / 378 | **nessuno buttato** |
| srt_p08-r25j20 | verso il PC | 0 / 195 | **nessuno buttato** |
| srt_p09-r25p01 | verso il server | 0 / 378 | **nessuno buttato** |
| srt_p09-r25p01 | verso il PC | 0 / 195 | **nessuno buttato** |
| srt_p10-r25p05 | verso il server | 0 / 376 | **nessuno buttato** |
| srt_p10-r25p05 | verso il PC | 0 / 192 | **nessuno buttato** |
| srt_p11-r25p1 | verso il server | 0 / 377 | **nessuno buttato** |
| srt_p11-r25p1 | verso il PC | 0 / 194 | **nessuno buttato** |
| srt_p12-r25p2 | verso il server | 0 / 378 | **nessuno buttato** |
| srt_p12-r25p2 | verso il PC | 0 / 194 | **nessuno buttato** |
| srt_p13-r25ge1 | verso il server | 0 / 377 | **nessuno buttato** |
| srt_p13-r25ge1 | verso il PC | 0 / 193 | **nessuno buttato** |
| srt_p14-r25ge2 | verso il server | 0 / 377 | **nessuno buttato** |
| srt_p14-r25ge2 | verso il PC | 0 / 194 | **nessuno buttato** |
| srt_p15-r25b20 | verso il server | 0 / 378 | **nessuno buttato** |
| srt_p15-r25b20 | verso il PC | 0 / 193 | **nessuno buttato** |
| srt_p16-r25b10 | verso il server | 0 / 376 | **nessuno buttato** |
| srt_p16-r25b10 | verso il PC | 0 / 192 | **nessuno buttato** |
| srt_p17-r25b8 | verso il server | 0 / 376 | **nessuno buttato** |
| srt_p17-r25b8 | verso il PC | 0 / 192 | **nessuno buttato** |
| srt_p18-r25j10p1 | verso il server | 0 / 378 | **nessuno buttato** |
| srt_p18-r25j10p1 | verso il PC | 0 / 196 | **nessuno buttato** |

Quanto ci mette un pacchetto ad attraversare il GW (mediana, ms; con netem dentro c'è il ritardo). I pacchetti piccoli (ACK) dicono quanto costa il GW da solo nei due versi; quelli con dati verso il server sono i pezzi dei FRAME, che arrivano a raffica e si mettono in fila.

| Scenario | Verso il server: con dati / ACK | Verso il PC: con dati / ACK |
|---|---|---|
| vid-onnx_normale | 0,050 / 0,034 | 0,033 / 0,034 |
| vid-onnx_p02-r5 | 5,07 / 5,08 | 5,08 / 5,05 |
| vid-onnx_p03-r10 | 10,07 / 10,08 | 10,08 / 10,05 |
| vid-onnx_p04-r25 | 25,07 / 25,08 | 25,08 / 25,05 |
| vid-onnx_p05-r50 | 50,07 / 50,07 | 50,08 / 50,05 |
| vid-onnx_p06-r25j5 | 32,79 / 27,39 | 25,78 / 27,95 |
| vid-onnx_p07-r25j10 | 40,50 / 30,84 | 30,13 / 31,86 |
| vid-onnx_p08-r25j20 | 56,46 / 49,41 | 42,38 / 42,79 |
| vid-onnx_p18-r25j10p1 | 34,31 / 29,21 | 29,14 / 28,88 |
| vid-onnx_p09-r25p01 | 25,08 / 25,08 | 25,08 / 25,07 |
| vid-onnx_p10-r25p05 | 25,09 / 25,08 | 25,08 / 25,08 |
| vid-onnx_p11-r25p1 | 25,10 / 25,08 | 25,08 / 25,08 |
| vid-onnx_p12-r25p2 | 25,10 / 25,08 | 25,08 / 25,08 |
| vid-onnx_p13-r25ge1 | 25,10 / 25,08 | 25,08 / 25,08 |
| vid-onnx_p15-r25b20 | 31,68 / 25,11 | 25,29 / 25,09 |
| vid-onnx_p16-r25b10 | 38,36 / 25,13 | 25,55 / 25,11 |
| vid-onnx_p17-r25b8 | 48,48 / 27,65 | 25,68 / 25,12 |
| srt_normale | 0,045 / — | 0,031 / — |
| srt_p02-r5 | 5,07 / — | 5,08 / — |
| srt_p03-r10 | 10,07 / — | 10,08 / — |
| srt_p04-r25 | 25,07 / — | 25,08 / — |
| srt_p05-r50 | 50,07 / — | 50,08 / — |
| srt_p06-r25j5 | 32,81 / — | 26,40 / — |
| srt_p07-r25j10 | 40,80 / — | 29,48 / — |
| srt_p08-r25j20 | 57,30 / — | 37,77 / — |
| srt_p09-r25p01 | 25,07 / — | 25,08 / — |
| srt_p10-r25p05 | 25,07 / — | 25,08 / — |
| srt_p11-r25p1 | 25,07 / — | 25,08 / — |
| srt_p12-r25p2 | 25,07 / — | 25,08 / — |
| srt_p13-r25ge1 | 25,07 / — | 25,08 / — |
| srt_p14-r25ge2 | 25,07 / — | 25,08 / — |
| srt_p15-r25b20 | 31,55 / — | 25,11 / — |
| srt_p16-r25b10 | 38,21 / — | 25,14 / — |
| srt_p17-r25b8 | 135,65 / — | 25,16 / — |
| srt_p18-r25j10p1 | 40,69 / — | 29,17 / — |

### Cosa fa TCP con la perdita

A ogni pacchetto perso TCP lo rimanda e dimezza la quantità di dati che può avere in viaggio; poi la fa ricrescere un po' a ogni giro. Con perdita e RTT lunghi resta piccola: TCP porta al massimo circa MSS / RTT × 1,22 / √perdita (formula di Mathis, stima di ordine di grandezza; MSS = 1460 byte, RTT = rete + GW senza netem + i ritardi di netem, perdita verso il server). Se il video chiede di più, le immagini aspettano nel PC (cresce il giro PC ↔ GW e l'attesa prima di t1) e il PC ne butta una parte.

| Scenario | RTT senza code (ms) | Perdita | Massimo di TCP (Mbit/s) | Video offerto (Mbit/s) | Spedito (Mbit/s) | Ci sta? | Esito del controllo |
|---|---|---|---|---|---|---|---|
| vid-onnx_p18-r25j10p1 | 52,23 | 1 % | 2,74 | 8,21 | 2,55 | **no** | TCP non regge: le immagini si accodano nel PC |
| vid-onnx_p09-r25p01 | 52,23 | 0,1 % | 8,66 | 7,50 | 7,30 | sì | OK |
| vid-onnx_p10-r25p05 | 52,23 | 0,5 % | 3,87 | 8,03 | 4,14 | **no** | TCP non regge: le immagini si accodano nel PC |
| vid-onnx_p11-r25p1 | 52,23 | 1 % | 2,74 | 7,90 | 3,17 | **no** | TCP non regge: le immagini si accodano nel PC |
| vid-onnx_p12-r25p2 | 52,23 | 2 % | 1,94 | 7,54 | 2,46 | **no** | TCP non regge: le immagini si accodano nel PC |
| vid-onnx_p13-r25ge1 | 52,23 | 2,35 % | 1,78 | 7,73 | 2,91 | **no** | TCP non regge: le immagini si accodano nel PC |
| vid-onnx_p14-r25ge2 | 52,23 | 6,45 % | 1,08 | — | — | — | nessun dato |
| srt_p09-r25p01 | 94,37 | 0,1 % | 4,79 | 7,53 | 7,53 | **no** | — |
| srt_p10-r25p05 | 94,37 | 0,5 % | 2,14 | 7,78 | 7,78 | **no** | — |
| srt_p11-r25p1 | 94,37 | 1 % | 1,52 | 7,84 | 7,84 | **no** | — |
| srt_p12-r25p2 | 94,37 | 2 % | 1,07 | 7,62 | 7,62 | **no** | — |
| srt_p13-r25ge1 | 94,37 | 2,35 % | 0,990 | 7,54 | 7,54 | **no** | — |
| srt_p14-r25ge2 | 94,37 | 6,45 % | 0,600 | 7,35 | 7,35 | **no** | — |
| srt_p18-r25j10p1 | 94,37 | 1 % | 1,52 | 8,24 | 8,24 | **no** | — |

Con le perdite a raffica (vid-onnx_p13-r25ge1, vid-onnx_p14-r25ge2, srt_p13-r25ge1, srt_p14-r25ge2) la stima usa la perdita media: è pessimista, perché TCP rallenta una volta per raffica, non per ogni pacchetto perso.

- **vid-onnx_p18-r25j10p1**: **TCP non regge: le immagini si accodano nel PC**: il giro PC ↔ GW è cresciuto di 424 ms e netem ha buttato quanto impostato: le immagini aspettano nel PC che TCP rimandi i pacchetti persi.
- **vid-onnx_p09-r25p01**: TCP regge: il giro PC ↔ GW non è cresciuto oltre la tolleranza.
- **vid-onnx_p10-r25p05**: **TCP non regge: le immagini si accodano nel PC**: il giro PC ↔ GW è cresciuto di 212 ms e netem ha buttato quanto impostato: le immagini aspettano nel PC che TCP rimandi i pacchetti persi.
- **vid-onnx_p11-r25p1**: **TCP non regge: le immagini si accodano nel PC**: il giro PC ↔ GW è cresciuto di 420 ms e netem ha buttato quanto impostato: le immagini aspettano nel PC che TCP rimandi i pacchetti persi.
- **vid-onnx_p12-r25p2**: **TCP non regge: le immagini si accodano nel PC**: il giro PC ↔ GW è cresciuto di 392 ms e netem ha buttato quanto impostato: le immagini aspettano nel PC che TCP rimandi i pacchetti persi.
- **vid-onnx_p13-r25ge1**: **TCP non regge: le immagini si accodano nel PC**: il giro PC ↔ GW è cresciuto di 356 ms e netem ha buttato quanto impostato: le immagini aspettano nel PC che TCP rimandi i pacchetti persi.
- **vid-onnx_p14-r25ge2**: il giro PC ↔ GW non si confronta (manca lo scenario di riferimento o i dati).
- **srt_p09-r25p01**: il giro PC ↔ GW non si confronta (manca lo scenario di riferimento o i dati).
- **srt_p10-r25p05**: il giro PC ↔ GW non si confronta (manca lo scenario di riferimento o i dati).
- **srt_p11-r25p1**: il giro PC ↔ GW non si confronta (manca lo scenario di riferimento o i dati).
- **srt_p12-r25p2**: il giro PC ↔ GW non si confronta (manca lo scenario di riferimento o i dati).
- **srt_p13-r25ge1**: il giro PC ↔ GW non si confronta (manca lo scenario di riferimento o i dati).
- **srt_p14-r25ge2**: il giro PC ↔ GW non si confronta (manca lo scenario di riferimento o i dati).
- **srt_p18-r25j10p1**: il giro PC ↔ GW non si confronta (manca lo scenario di riferimento o i dati).

### Dalla cattura dell'immagine, non solo da t1

Con la perdita le immagini aspettano anche **prima di t1**, nella coda di invio del PC: il ritardo vero visto dal paziente parte dalla cattura. Mediana (95° percentile) in ms, orologio del PC.

| Scenario | cattura → t1 (attesa nel PC) | t1 → t11 | cattura → MANO al PC (t11) | cattura → mano applicata nel visore (stima) |
|---|---|---|---|---|
| vid-onnx_normale | 1,51 (2,57) | 14,02 (15,09) | 15,59 (17,32) | 24,55 (37,17) |
| vid-onnx_p02-r5 | 1,44 (2,59) | 24,16 (25,25) | 25,70 (27,52) | 35,51 (45,37) |
| vid-onnx_p03-r10 | 1,49 (2,85) | 34,17 (35,25) | 35,78 (37,63) | 44,92 (55,97) |
| vid-onnx_p04-r25 | 1,59 (2,91) | 64,25 (65,38) | 65,88 (67,72) | 76,33 (85,76) |
| vid-onnx_p05-r50 | 1,58 (2,72) | 114,12 (115,19) | 115,78 (117,41) | 126,89 (135,56) |
| vid-onnx_p06-r25j5 | 1,62 (2,75) | 74,06 (83,52) | 75,81 (85,28) | 85,21 (100,04) |
| vid-onnx_p07-r25j10 | 1,64 (2,75) | 89,00 (116,14) | 90,73 (118,10) | 100,46 (123,28) |
| vid-onnx_p08-r25j20 | 1,68 (2,82) | 134,39 (173,12) | 136,24 (175,10) | 140,56 (175,70) |
| vid-onnx_p18-r25j10p1 | 51,39 (67,53) | 514,38 (864,39) | 563,23 (918,32) | 577,48 (928,30) |
| vid-onnx_p09-r25p01 | 2,20 (34,63) | 64,73 (437,91) | 67,06 (471,27) | 80,84 (479,31) |
| vid-onnx_p10-r25p05 | 47,67 (66,67) | 281,41 (599,92) | 332,92 (638,86) | 345,14 (650,10) |
| vid-onnx_p11-r25p1 | 49,33 (66,67) | 501,37 (1034,00) | 544,43 (1087,01) | 560,09 (1100,01) |
| vid-onnx_p12-r25p2 | 36,97 (65,77) | 472,19 (662,88) | 513,60 (687,21) | 522,56 (690,03) |
| vid-onnx_p13-r25ge1 | 44,00 (66,05) | 432,75 (815,14) | 476,87 (861,07) | 484,86 (862,37) |
| vid-onnx_p15-r25b20 | 1,92 (2,48) | 76,79 (78,15) | 78,74 (80,21) | 91,34 (100,61) |
| vid-onnx_p16-r25b10 | 1,49 (2,65) | 90,61 (92,61) | 92,18 (94,53) | 103,15 (115,12) |
| vid-onnx_p17-r25b8 | 1,65 (34,91) | 98,29 (611,12) | 100,34 (653,31) | 113,51 (663,63) |
| srt_normale | 1,50 (2,57) | 56,24 (59,42) | 57,88 (61,26) | 67,31 (80,49) |
| srt_p02-r5 | 1,54 (2,72) | 79,10 (82,84) | 80,72 (84,66) | 90,30 (102,30) |
| srt_p03-r10 | 1,54 (2,71) | 115,48 (119,24) | 117,18 (121,24) | 127,85 (138,01) |
| srt_p04-r25 | 1,47 (2,61) | 220,19 (223,81) | 221,85 (225,50) | 231,55 (242,46) |
| srt_p05-r50 | 1,45 (2,58) | 393,94 (396,56) | 395,48 (398,43) | 404,08 (416,55) |
| srt_p06-r25j5 | 1,41 (2,49) | 232,74 (243,24) | 234,13 (245,01) | 244,22 (259,14) |
| srt_p07-r25j10 | 1,41 (2,48) | 243,79 (262,63) | 245,04 (264,66) | 251,11 (278,44) |
| srt_p08-r25j20 | 1,42 (2,44) | 309,35 (334,56) | 310,95 (336,00) | 322,32 (348,94) |
| srt_p09-r25p01 | 2,18 (2,75) | 220,51 (224,02) | 222,71 (226,24) | 231,49 (242,85) |
| srt_p10-r25p05 | 2,19 (2,76) | 219,07 (223,08) | 221,27 (225,28) | 232,03 (240,21) |
| srt_p11-r25p1 | 2,17 (2,72) | 219,09 (223,17) | 221,28 (225,37) | 232,67 (242,26) |
| srt_p12-r25p2 | 2,15 (2,70) | 218,84 (232,05) | 221,01 (234,14) | 229,83 (242,67) |
| srt_p13-r25ge1 | 2,17 (2,73) | 220,12 (233,13) | 222,32 (235,45) | 234,48 (243,26) |
| srt_p14-r25ge2 | 2,18 (2,78) | 221,16 (281,37) | 223,37 (283,63) | 234,87 (249,35) |
| srt_p15-r25b20 | 1,96 (2,64) | 222,19 (224,47) | 224,02 (226,63) | 232,09 (244,12) |
| srt_p16-r25b10 | 1,59 (2,79) | 229,55 (231,96) | 231,22 (234,07) | 240,47 (251,42) |
| srt_p17-r25b8 | 1,46 (3,09) | 11493,42 (14271,19) | 11494,53 (14272,25) | 11501,54 (14280,94) |
| srt_p18-r25j10p1 | 1,46 (2,36) | 243,20 (258,37) | 244,69 (259,95) | 249,07 (274,95) |

Attesa prima di t1 molto più lunga che in vid-onnx_normale (1,51 ms): vid-onnx_p18-r25j10p1 51,39 ms; vid-onnx_p10-r25p05 47,67 ms; vid-onnx_p11-r25p1 49,33 ms; vid-onnx_p12-r25p2 36,97 ms; vid-onnx_p13-r25ge1 44,00 ms.

## 6. Jitter

Quanto cambia ogni tempo da un frame al successivo: |differenza| tra frame consecutivi, media (95° percentile) in ms, da `riepilogo.md` della giornata. I tratti in un solo verso valgono anche senza orologi sincronizzati (lo scarto costante si cancella).

| Jitter | vid-onnx_normale | vid-onnx_p02-r5 | vid-onnx_p03-r10 | vid-onnx_p04-r25 | vid-onnx_p05-r50 | vid-onnx_p06-r25j5 |
|---|---|---|---|---|---|---|
| verso il server: PC → gateway (t2 − t1) | 0,100 (0,246) | 0,098 (0,254) | 0,125 (0,307) | 0,164 (0,295) | 0,291 (0,332) | 0,205 (0,329) |
| gateway, andata FRAME (t3 − t2) | 0,024 (0,064) | 0,048 (0,125) | 0,057 (0,129) | 0,055 (0,145) | 0,068 (0,165) | 2,78 (6,98) |
| verso il server: gateway → server (t4 − t3) | 0,129 (0,309) | 0,132 (0,313) | 0,148 (0,342) | 0,135 (0,318) | 0,140 (0,337) | 0,179 (0,366) |
| server, MANO (t5 − t4) | 0,464 (1,17) | 0,485 (1,25) | 0,493 (1,27) | 0,489 (1,22) | 0,506 (1,25) | 0,510 (1,30) |
| verso il paziente: server → gateway (t7 − t5) | 0,019 (0,058) | 0,020 (0,062) | 0,020 (0,060) | 0,020 (0,062) | 0,021 (0,065) | 0,022 (0,065) |
| gateway, ritorno MANO (t9 − t7) | 0,003 (0,013) | 0,011 (0,036) | 0,014 (0,037) | 0,011 (0,035) | 0,010 (0,034) | 5,27 (12,82) |
| verso il paziente: gateway → PC (t11 − t9) | 0,163 (0,321) | 0,124 (0,293) | 0,257 (0,474) | 0,229 (0,538) | 0,148 (0,334) | 0,219 (0,382) |
| totale MANO (t11 − t1) | 0,586 (1,56) | 0,570 (1,41) | 0,684 (1,59) | 0,689 (1,59) | 0,696 (1,51) | 6,11 (14,82) |
| totale GIUDIZIO (t12 − t1) | 0,635 (1,60) | 0,653 (1,71) | 0,726 (1,75) | 0,795 (1,79) | 0,629 (1,67) | 5,64 (13,71) |

| Jitter | vid-onnx_p07-r25j10 | vid-onnx_p08-r25j20 | vid-onnx_p18-r25j10p1 | vid-onnx_p09-r25p01 | vid-onnx_p10-r25p05 | vid-onnx_p11-r25p1 |
|---|---|---|---|---|---|---|
| verso il server: PC → gateway (t2 − t1) | 0,186 (0,329) | 0,263 (0,320) | 79,27 (146,63) | 7,14 (36,17) | 33,08 (101,55) | 49,91 (115,16) |
| gateway, andata FRAME (t3 − t2) | 5,73 (14,11) | 11,47 (28,86) | 21,37 (75,28) | 2,39 (0,250) | 9,69 (62,35) | 13,86 (66,92) |
| verso il server: gateway → server (t4 − t3) | 3,61 (28,63) | 18,08 (48,94) | 13,90 (84,88) | 1,32 (0,571) | 3,38 (30,05) | 5,42 (52,41) |
| server, MANO (t5 − t4) | 2,06 (12,55) | 8,40 (14,80) | 2,56 (12,72) | 1,68 (12,03) | 1,99 (12,54) | 2,07 (12,08) |
| verso il paziente: server → gateway (t7 − t5) | 0,023 (0,069) | 0,025 (0,073) | 0,024 (0,072) | 0,023 (0,067) | 0,029 (0,087) | 0,027 (0,075) |
| gateway, ritorno MANO (t9 − t7) | 8,77 (21,53) | 14,18 (34,90) | 14,12 (29,46) | 0,144 (0,042) | 0,781 (0,050) | 0,562 (0,047) |
| verso il paziente: gateway → PC (t11 − t9) | 0,205 (0,535) | 0,287 (0,679) | 4,13 (29,56) | 0,427 (0,450) | 0,931 (0,354) | 1,61 (0,387) |
| totale MANO (t11 − t1) | 12,65 (32,06) | 23,17 (52,74) | 82,79 (160,72) | 8,27 (41,67) | 36,24 (101,91) | 52,94 (138,12) |
| totale GIUDIZIO (t12 − t1) | 12,82 (32,61) | 23,65 (53,00) | 53,21 (147,88) | 9,86 (50,37) | 36,25 (101,89) | 44,58 (121,06) |

| Jitter | vid-onnx_p12-r25p2 | vid-onnx_p13-r25ge1 | vid-onnx_p14-r25ge2 | vid-onnx_p15-r25b20 | vid-onnx_p16-r25b10 | vid-onnx_p17-r25b8 |
|---|---|---|---|---|---|---|
| verso il server: PC → gateway (t2 − t1) | 101,27 (160,62) | 71,21 (152,74) | — | 0,168 (0,322) | 0,174 (0,343) | 1,67 (5,17) |
| gateway, andata FRAME (t3 − t2) | 21,80 (78,14) | 15,74 (87,87) | — | 0,123 (0,287) | 0,144 (0,312) | 2,75 (2,61) |
| verso il server: gateway → server (t4 − t3) | 9,82 (73,49) | 9,03 (90,75) | — | 0,120 (0,264) | 0,104 (0,266) | 1,57 (0,298) |
| server, MANO (t5 − t4) | 1,33 (12,04) | 1,77 (12,13) | — | 0,477 (1,16) | 0,489 (1,26) | 0,829 (1,64) |
| verso il paziente: server → gateway (t7 − t5) | 0,026 (0,076) | 0,032 (0,082) | — | 0,024 (0,072) | 0,038 (0,103) | 0,039 (0,104) |
| gateway, ritorno MANO (t9 − t7) | 5,01 (0,065) | 8,35 (0,071) | — | 0,015 (0,039) | 0,019 (0,051) | 0,025 (0,064) |
| verso il paziente: gateway → PC (t11 − t9) | 3,69 (46,05) | 3,06 (12,94) | — | 0,078 (0,197) | 0,131 (0,310) | 0,206 (0,490) |
| totale MANO (t11 − t1) | 101,25 (200,83) | 74,83 (178,30) | — | 0,570 (1,29) | 0,597 (1,44) | 2,85 (10,53) |
| totale GIUDIZIO (t12 − t1) | 106,19 (221,03) | 80,16 (193,20) | — | 0,605 (1,44) | 0,652 (1,65) | 3,30 (16,27) |

### Jitter come in RFC 3550 (RTP)

Le differenze sono le stesse della tabella sopra (D = differenza tra i tempi di due messaggi vicini). Cambia come si fa la media:

- **|D| medio** (sopra, IPDV di RFC 3393): la media semplice, ogni coppia di messaggi conta uguale;
- **J di RFC 3550**: una media che "dimentica". A ogni messaggio J fa 1/16 della strada verso la nuova |D|: J = J + (|D| − J) / 16. Quindi J segue soprattutto gli ultimi ~16 messaggi (mezzo secondo a 30 img/s): è il numero che un ricevitore RTP mette nei suoi rapporti.

Per ogni prova: **J medio** = la media di J lungo la prova (per una prova stabile è circa |D| medio), **J finale** = J a fine prova. Se J finale è lontano da J medio, il jitter è cambiato durante la prova. Qui sotto la media delle prove di ogni scenario: J medio (J finale), in ms.

| Jitter RFC 3550 | vid-onnx_normale | vid-onnx_p02-r5 | vid-onnx_p03-r10 | vid-onnx_p04-r25 | vid-onnx_p05-r50 | vid-onnx_p06-r25j5 |
|---|---|---|---|---|---|---|
| verso il server: PC → gateway (t2 − t1) | 0,100 (0,082) | 0,098 (0,075) | 0,124 (0,142) | 0,163 (0,159) | 0,290 (0,123) | 0,204 (0,149) |
| gateway, andata FRAME (t3 − t2) | 0,024 (0,055) | 0,048 (0,041) | 0,056 (0,058) | 0,054 (0,052) | 0,068 (0,061) | 2,77 (2,40) |
| verso il server: gateway → server (t4 − t3) | 0,128 (0,157) | 0,131 (0,155) | 0,147 (0,152) | 0,134 (0,128) | 0,140 (0,137) | 0,178 (0,163) |
| server, MANO (t5 − t4) | 0,462 (0,373) | 0,483 (0,330) | 0,491 (0,465) | 0,486 (0,368) | 0,503 (0,504) | 0,508 (0,421) |
| verso il paziente: server → gateway (t7 − t5) | 0,018 (0,021) | 0,020 (0,018) | 0,019 (0,016) | 0,020 (0,021) | 0,021 (0,021) | 0,021 (0,028) |
| gateway, ritorno MANO (t9 − t7) | 0,003 (0,003) | 0,011 (0,013) | 0,014 (0,013) | 0,010 (0,010) | 0,010 (0,011) | 5,23 (6,06) |
| verso il paziente: gateway → PC (t11 − t9) | 0,162 (0,181) | 0,120 (0,648) | 0,254 (0,523) | 0,222 (1,23) | 0,147 (0,122) | 0,216 (0,372) |
| totale MANO (t11 − t1) | 0,583 (0,586) | 0,565 (0,917) | 0,678 (0,938) | 0,680 (1,58) | 0,692 (0,532) | 6,08 (6,05) |
| totale GIUDIZIO (t12 − t1) | 0,629 (1,05) | 0,649 (0,803) | 0,721 (0,901) | 0,788 (1,35) | 0,625 (0,636) | 5,60 (6,19) |

| Jitter RFC 3550 | vid-onnx_p07-r25j10 | vid-onnx_p08-r25j20 | vid-onnx_p18-r25j10p1 | vid-onnx_p09-r25p01 | vid-onnx_p10-r25p05 | vid-onnx_p11-r25p1 |
|---|---|---|---|---|---|---|
| verso il server: PC → gateway (t2 − t1) | 0,185 (0,120) | 0,263 (0,116) | 62,76 (77,78) | 7,17 (8,48) | 32,04 (25,01) | 46,95 (40,64) |
| gateway, andata FRAME (t3 − t2) | 5,70 (4,88) | 11,40 (12,23) | 17,81 (19,62) | 2,39 (2,08) | 9,32 (15,03) | 13,10 (13,49) |
| verso il server: gateway → server (t4 − t3) | 3,59 (2,49) | 18,00 (13,54) | 11,12 (16,89) | 1,31 (1,22) | 3,35 (1,83) | 4,99 (7,40) |
| server, MANO (t5 − t4) | 2,05 (1,42) | 8,35 (8,04) | 2,37 (2,25) | 1,68 (2,01) | 1,95 (2,00) | 2,03 (1,49) |
| verso il paziente: server → gateway (t7 − t5) | 0,024 (0,017) | 0,025 (0,027) | 0,020 (0,027) | 0,022 (0,031) | 0,028 (0,028) | 0,026 (0,028) |
| gateway, ritorno MANO (t9 − t7) | 8,72 (7,88) | 14,11 (12,61) | 12,88 (9,96) | 0,141 (0,023) | 0,786 (0,259) | 0,515 (0,061) |
| verso il paziente: gateway → PC (t11 − t9) | 0,203 (0,349) | 0,286 (0,225) | 3,51 (5,13) | 0,425 (0,149) | 0,934 (0,253) | 1,55 (0,803) |
| totale MANO (t11 − t1) | 12,59 (10,92) | 23,04 (22,17) | 66,72 (76,17) | 8,29 (8,64) | 35,15 (29,00) | 49,43 (48,13) |
| totale GIUDIZIO (t12 − t1) | 12,76 (11,69) | 23,52 (22,95) | 52,13 (48,06) | 9,79 (20,95) | 36,12 (29,68) | 43,88 (49,85) |

| Jitter RFC 3550 | vid-onnx_p12-r25p2 | vid-onnx_p13-r25ge1 | vid-onnx_p15-r25b20 | vid-onnx_p16-r25b10 | vid-onnx_p17-r25b8 |
|---|---|---|---|---|---|
| verso il server: PC → gateway (t2 − t1) | 98,60 (88,16) | 62,47 (69,09) | 0,167 (0,090) | 0,173 (0,122) | 1,67 (0,118) |
| gateway, andata FRAME (t3 − t2) | 21,13 (21,53) | 14,41 (23,77) | 0,122 (0,081) | 0,144 (0,107) | 2,74 (0,468) |
| verso il server: gateway → server (t4 − t3) | 9,35 (15,11) | 8,35 (13,29) | 0,119 (0,113) | 0,103 (0,095) | 1,57 (0,174) |
| server, MANO (t5 − t4) | 1,26 (1,85) | 1,82 (1,66) | 0,475 (0,327) | 0,485 (0,678) | 0,826 (0,478) |
| verso il paziente: server → gateway (t7 − t5) | 0,025 (0,026) | 0,031 (0,037) | 0,024 (0,035) | 0,038 (0,028) | 0,038 (0,038) |
| gateway, ritorno MANO (t9 − t7) | 5,08 (0,712) | 7,30 (21,94) | 0,015 (0,016) | 0,019 (0,017) | 0,025 (0,022) |
| verso il paziente: gateway → PC (t11 − t9) | 3,52 (2,66) | 2,69 (1,28) | 0,077 (0,084) | 0,126 (0,957) | 0,205 (0,243) |
| totale MANO (t11 − t1) | 98,04 (94,94) | 65,81 (81,17) | 0,568 (0,374) | 0,588 (1,54) | 2,85 (0,827) |
| totale GIUDIZIO (t12 − t1) | 104,29 (101,09) | 78,46 (82,79) | 0,603 (0,395) | 0,640 (2,14) | 3,29 (1,72) |

## 7. Orologi del PC paziente e del server

Da `controllo_orologi.py`, con i PING dell'app (una volta al secondo). Dal 04/11 i PING viaggiano su una connessione a parte, fuori da netem, e l'incertezza non deve crescere con netem. Prima viaggiavano con le immagini: con netem ci mettevano di più e l'incertezza cresceva almeno quanto il ritardo (lì "non si può dire" era normale, contava lo scenario senza netem). I tempi del report sono quasi tutti presi con un orologio solo (sezione 9).

| Prova | Scenario | Scarto server − PC (ms) | Incertezza (ms) | Deriva (µs/s) | Giudizio |
|---|---|---|---|---|---|
| vid-onnx_normale_01 | vid-onnx_normale | -0,566 | 0,811 | -7,25 | d'accordo entro 2 ms (al massimo 1,69 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_p02-r5_01 | vid-onnx_p02-r5 | 0,178 | 0,839 | -0,250 | d'accordo entro 2 ms (al massimo 1,04 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_p02-r5_02 | vid-onnx_p02-r5 | 0,189 | 0,844 | 0,590 | d'accordo entro 2 ms (al massimo 1,03 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_p03-r10_01 | vid-onnx_p03-r10 | -0,108 | 0,769 | 2,28 | d'accordo entro 2 ms (al massimo 0,93 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_p03-r10_02 | vid-onnx_p03-r10 | 0,077 | 0,753 | 2,63 | d'accordo entro 2 ms (al massimo 0,95 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_p04-r25_01 | vid-onnx_p04-r25 | 0,197 | 0,804 | 0,690 | d'accordo entro 2 ms (al massimo 1,02 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_p04-r25_02 | vid-onnx_p04-r25 | 0,115 | 0,804 | -0,150 | d'accordo entro 2 ms (al massimo 0,93 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_p05-r50_01 | vid-onnx_p05-r50 | 0,202 | 0,725 | 0,340 | d'accordo entro 2 ms (al massimo 0,95 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_p05-r50_02 | vid-onnx_p05-r50 | 0,021 | 0,772 | 2,92 | d'accordo entro 2 ms (al massimo 0,93 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_p06-r25j5_01 | vid-onnx_p06-r25j5 | 0,031 | 0,751 | 0,250 | d'accordo entro 2 ms (al massimo 0,78 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_p06-r25j5_02 | vid-onnx_p06-r25j5 | 0,263 | 0,764 | 2,52 | d'accordo entro 2 ms (al massimo 1,1 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_p07-r25j10_01 | vid-onnx_p07-r25j10 | 0,011 | 0,773 | 0,540 | d'accordo entro 2 ms (al massimo 0,93 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_p07-r25j10_02 | vid-onnx_p07-r25j10 | 0,076 | 0,757 | 1,64 | d'accordo entro 2 ms (al massimo 0,9 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_p08-r25j20_01 | vid-onnx_p08-r25j20 | -0,004 | 0,827 | 0,430 | d'accordo entro 2 ms (al massimo 0,86 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_p08-r25j20_02 | vid-onnx_p08-r25j20 | -0,023 | 0,770 | -5,27 | d'accordo entro 2 ms (al massimo 1,07 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_p18-r25j10p1_01 | vid-onnx_p18-r25j10p1 | 0,038 | 0,756 | 2,19 | d'accordo entro 2 ms (al massimo 0,87 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_p18-r25j10p1_02 | vid-onnx_p18-r25j10p1 | 0,062 | 0,800 | -0,340 | d'accordo entro 2 ms (al massimo 0,91 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_p09-r25p01_01 | vid-onnx_p09-r25p01 | 0,180 | 0,712 | -1,70 | d'accordo entro 2 ms (al massimo 0,98 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_p09-r25p01_02 | vid-onnx_p09-r25p01 | 0,083 | 0,672 | 0,300 | d'accordo entro 2 ms (al massimo 0,8 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_p10-r25p05_01 | vid-onnx_p10-r25p05 | 0,167 | 0,684 | 0,950 | d'accordo entro 2 ms (al massimo 0,9 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_p10-r25p05_02 | vid-onnx_p10-r25p05 | 0,228 | 0,661 | 0,440 | d'accordo entro 2 ms (al massimo 0,92 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_p11-r25p1_01 | vid-onnx_p11-r25p1 | 0,153 | 0,704 | 0,300 | d'accordo entro 2 ms (al massimo 0,89 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_p11-r25p1_02 | vid-onnx_p11-r25p1 | 0,107 | 0,699 | -0,270 | d'accordo entro 2 ms (al massimo 0,81 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_p12-r25p2_01 | vid-onnx_p12-r25p2 | 0,237 | 0,736 | -1,44 | d'accordo entro 2 ms (al massimo 0,99 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_p12-r25p2_02 | vid-onnx_p12-r25p2 | 0,102 | 0,710 | -0,210 | d'accordo entro 2 ms (al massimo 0,82 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_p13-r25ge1_01 | vid-onnx_p13-r25ge1 | 0,153 | 0,691 | 2,96 | d'accordo entro 2 ms (al massimo 1,0 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_p13-r25ge1_02 | vid-onnx_p13-r25ge1 | 0,036 | 0,737 | -0,540 | d'accordo entro 2 ms (al massimo 0,79 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_p15-r25b20_01 | vid-onnx_p15-r25b20 | 0,103 | 0,584 | 1,36 | d'accordo entro 2 ms (al massimo 0,78 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_p15-r25b20_02 | vid-onnx_p15-r25b20 | 0,178 | 0,605 | 1,22 | d'accordo entro 2 ms (al massimo 0,8 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_p16-r25b10_01 | vid-onnx_p16-r25b10 | 0,095 | 0,715 | -3,07 | d'accordo entro 2 ms (al massimo 1,0 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_p16-r25b10_02 | vid-onnx_p16-r25b10 | -0,139 | 0,729 | 1,90 | d'accordo entro 2 ms (al massimo 0,9 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_p17-r25b8_01 | vid-onnx_p17-r25b8 | 0,032 | 0,687 | 1,35 | d'accordo entro 2 ms (al massimo 0,75 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_p17-r25b8_02 | vid-onnx_p17-r25b8 | 0,006 | 0,668 | 1,26 | d'accordo entro 2 ms (al massimo 0,77 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_normale_02 | vid-onnx_normale | 0,271 | 0,848 | -2,82 | d'accordo entro 2 ms (al massimo 1,25 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |

## 8. Da controllare

- vid-onnx_p14-r25ge2_01: esclusa (prova finita prima del tempo (motivo: server))
- vid-onnx_p14-r25ge2_02: esclusa (prova finita prima del tempo (motivo: server))
- scenario vid-onnx_p17-r25b8: app verso il server: netem ha buttato 1,42 % dei pacchetti (1773 su 124586), impostata 0 %: con la banda limitata a 8 Mbit/s butta anche i pacchetti che trovano la coda piena
- scenario srt_p17-r25b8: app verso il server: netem ha buttato 90,93 % dei pacchetti (1464655 su 1610826), impostata 0 %: con la banda limitata a 8 Mbit/s butta anche i pacchetti che trovano la coda piena
- controllo netem, scenario vid-onnx_p07-r25j10: dentro il gateway, ritorno MANO (t7 → t9) cresciuto di 29.145 ms invece di circa 25 ms
- controllo netem, scenario vid-onnx_p08-r25j20: dentro il gateway, ritorno MANO (t7 → t9) cresciuto di 41.56 ms invece di circa 25 ms
- controllo netem, scenario vid-onnx_p08-r25j20: rete + gateway: (t11 − t1) − (t5 − t4) cresciuto di 113.979 ms invece di circa 50 ms
- controllo netem, scenario vid-onnx_p18-r25j10p1: dentro il gateway, ritorno MANO (t7 → t9) cresciuto di 28.001 ms invece di circa 25 ms

## 9. Note di metodo

- **Esatti e stime.** Esatto = inizio e fine presi dallo stesso orologio: dentro il gateway (t3 − t2, t9 − t7, orologio del GW), dentro il server (t5 − t4), i totali t11 − t1 e t12 − t1 e i tempi dalla cattura (orologio del PC) e i giri di andata e ritorno. I tratti in un solo verso tra due macchine (tabella completa e barre impilate) sono stime: metà del giro.
- **Dove si vede netem.** Il ritardo sta dentro l'attraversamento del gateway, quindi i giri "PC ↔ gateway" e "gateway ↔ server" (che lo escludono) non crescono; crescono t2 → t3, t7 → t9, rete + gateway, t1 → t11 e t1 → t12. "Rete + gateway" = (t11 − t1) − (t5 − t4), frame per frame, è l'RTT che stampa il PC paziente ("rete PC-server andata+ritorno").
- **Jitter e perdita.** Con il jitter netem non riordina i pacchetti (`rate 10gbit`): la mediana di un FRAME (t2 → t3, rete + gateway) viene sopra il ritardo impostato, di circa 1-2 volte il jitter. Con la perdita TCP rimanda i pacchetti persi e rallenta l'invio: se la rete non basta più per il video, le immagini si accodano già nel PC (cresce il giro PC ↔ gateway, e anche l'attesa prima di t1) e il ritardo arriva a centinaia di ms. Il report lo riconosce («TCP non regge», sezione 5) contando dalle catture i pacchetti buttati da netem.
- **Il netem di altro utente e il filtro.** `02G-netem-vr.sh` usa la stessa coda `30: parent 1:3` del nostro: li distingue solo il filtro di tc, che `stato_gateway.txt` contiene dal 04/11 (prima no: per quelle catture il report non può distinguerli). Dal 04/11 `02G-netem-plp.sh` manda in netem solo la connessione TCP dell'app (porta 8765) e dal 05/11 anche il video su SRT (UDP 8767 fino al 09/11, UDP 1234 dal 10/11): due filtri u32 per scheda. `gw_netem.sh` e `02G-netem-plp.sh` si rifiutano di partire sopra un netem che non è il nostro.
- **Validità.** Una prova vale se il PC ha finito per durata, tcpdump non ha perso pacchetti, netem non è cambiato durante la prova e la cattura contiene quasi tutti i FRAME: dettagli in `riepilogo.md`.
- **Visore.** "Applicata" = quando il visore mette la mano nella scena, non quando l'occhio la vede: disegno e schermo aggiungono almeno un fotogramma (16,7 ms a 60 Hz), non misurato. In modo DIRETTA la mano si applica appena arriva; in FLUIDA passa da un buffer (circa 36–50 ms in più).

## 10. File

- [riepilogo della giornata](giornata_20261111_182953/riepilogo.md): prove, validità, misure e jitter per scenario
- [tabella dei risultati](giornata_20261111_182953/tabella_risultati.md): da t1 a t12, per scenario
- `giornata_20261111_182953/`: i risultati completi di ogni prova (CSV per frame)
- `report_netem.json`: tutti i numeri di questo report
- `report_punto3_20261111.pdf`: questo report in PDF, con le immagini e la tabella completa in appendice
- `schema_punti_misura.png`
- `grafico_latenza_percepita.png`
- `grafico_barre_tempi.png`
- `grafico_barre_impilate.png`
- `grafico_server.png`
- `grafico_controllo_netem.png`

Catture: `..\temp\report_20261111\catture_valide`  
PC paziente: `..\temp\pcpaziente_20261111_misure\estratto`

## Appendici

In fondo al PDF, ognuna su una pagina nuova:

- [il jitter di netem](appendice_jitter_netem.md)
