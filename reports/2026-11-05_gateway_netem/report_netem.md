# Report delle misure con netem — 05/11/2026

Creato il 05/11/2026 18:42 da `report_netem.py`. Prove trovate: 32, usate: 32. **Leggi prima la sezione 8, "Da controllare".**

## Latenza percepita (punto 5 del prof)

**Latenza percepita = dal pacchetto emesso dal PC (t1) all'arrivo del pacchetto della grafica (MANO) al visore.** È una **stima**: (inoltro del PC − t1) + metà del giro PC ↔ visore, dalle ricevute che il visore rimanda al PC, perché l'orologio del visore non è sincronizzato con quello del PC. Il giro PC ↔ visore (cavo USB-C) è circa 2,21 ms (mediana; tra 1,97 e 2,75 ms secondo lo scenario), quindi la stima può sbagliare al massimo di circa 1 ms.

Fasce: sotto 50 ms non percepibile; 50–100 ms percepibile; 100–150 ms sempre più difficile da usare; oltre 150 ms inaccettabile.

| Scenario | Collegamento | Latenza percepita, mediana (p95) in ms | Fascia della mediana | Fascia del p95 | Mano applicata nel visore, mediana (p95) in ms |
|---|---|---|---|---|---|
| imm-tf_normale | cavo + GW, video su TCP | 32,48 (35,93) | **non percepibile** | non percepibile | 40,38 (50,75) |
| vid-tf_normale | cavo + GW, video su TCP | 14,95 (17,94) | **non percepibile** | non percepibile | 23,15 (33,33) |
| imm-onnx_normale | cavo + GW, video su TCP | 26,59 (31,66) | **non percepibile** | non percepibile | 35,05 (45,78) |
| vid-onnx_normale | cavo + GW, video su TCP | 14,97 (19,09) | **non percepibile** | non percepibile | 23,73 (34,03) |
| vid-onnx-fluida_normale | cavo + GW, video su TCP | 14,93 (18,00) | **non percepibile** | non percepibile | 64,25 (74,94) |
| vid-onnx_ritardo10 | cavo + GW, video su TCP | 35,33 (38,86) | **non percepibile** | non percepibile | 44,30 (53,38) |
| vid-onnx_ritardo50j5 | cavo + GW, video su TCP | 124,86 (135,27) | **sempre più difficile da usare** | sempre più difficile da usare | 132,90 (146,55) |
| vid-onnx_perdita1 | cavo + GW, video su TCP | 907,09 (2107,55) | **inaccettabile** | inaccettabile | 914,46 (2120,09) |
| vid-onnx_solo-perdita1 | cavo + GW, video su TCP | 16,16 (30,67) | **non percepibile** | non percepibile | 24,24 (39,38) |
| vid-onnx_perdita01 | cavo + GW, video su TCP | 457,86 (673,78) | **inaccettabile** | inaccettabile | 464,62 (687,08) |
| vid-onnx_perdita001 | cavo + GW, video su TCP | 124,95 (136,28) | **sempre più difficile da usare** | sempre più difficile da usare | 132,33 (147,09) |
| vid-onnx_ritardo10-perdita1 | cavo + GW, video su TCP | 97,63 (195,06) | **percepibile** | inaccettabile | 103,27 (203,86) |
| vid-onnx_perdita1-leggero | cavo + GW, video su TCP | 642,16 (1006,23) | **inaccettabile** | inaccettabile | 636,13 (997,36) |
| srt_normale | cavo + GW, video su SRT (UDP 8767) | 71,32 (83,47) | **percepibile** | percepibile | 79,44 (94,17) |
| srt_perdita001 | cavo + GW, video su SRT (UDP 8767) | 424,65 (437,82) | **inaccettabile** | inaccettabile | 431,85 (447,67) |
| srt_perdita01 | cavo + GW, video su SRT (UDP 8767) | 416,79 (429,13) | **inaccettabile** | inaccettabile | 425,20 (439,61) |
| srt_perdita1 | cavo + GW, video su SRT (UDP 8767) | 399,38 (435,64) | **inaccettabile** | inaccettabile | 405,77 (422,74) |
| srt_ritardo10-perdita1 | cavo + GW, video su SRT (UDP 8767) | 131,62 (143,49) | **sempre più difficile da usare** | sempre più difficile da usare | 140,28 (156,15) |
| srt_ritardo50j5 | cavo + GW, video su SRT (UDP 8767) | 416,80 (429,16) | **inaccettabile** | inaccettabile | 425,29 (440,11) |
| srt_solo-perdita1 | cavo + GW, video su SRT (UDP 8767) | 71,39 (83,57) | **percepibile** | percepibile | 79,17 (94,02) |

![Latenza percepita per scenario: mediana (barra), p95 (barretta), mano applicata (rombo), sulle fasce del prof](grafico_latenza_percepita.png)

"Mano applicata" comprende anche l'attesa dentro il visore prima di metterla nella scena: in modo DIRETTA è solo l'attesa del prossimo aggiornamento della scena; in modo FLUIDA (scenari `vid-onnx-fluida_*`) l'arrivo **non** comprende il buffer anti-jitter del visore, "applicata" sì. Il disegno sullo schermo aggiunge almeno un fotogramma (16,7 ms a 60 Hz), che qui non è misurato. Vale anche per le prove su SRT, Wi-Fi e 5G, che usano le stesse ricevute.

## 1. Cosa è stato misurato

```
ZBOOK (PC paziente) ──► GW eno1 ──[netem]──► GW ens1 ──► SERVER IA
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

Note: 05/11: videocamera USB SV-USB8MP02G-SFV 640x480 30 img/s; visore DIRETTA (FLUIDA in vid-onnx-fluida); server SERVER IA GPU (imm-tf/vid-tf con rete6g, le altre con .venv_gpu); SRT con buffer 2,5 x RTT

## 2. Scenari e prove

Il netem è quello che il GW aveva davvero alla fine di ogni prova (letto da `stato_gateway.txt`).

| Scenario | netem verso il server (ens1) | netem verso il PC (eno1) | Prove usate | Prove escluse (motivo) | Frame |
|---|---|---|---|---|---|
| imm-tf_normale | nessuno | nessuno | imm-tf_normale_01, imm-tf_normale_02 | — | 5381 |
| vid-tf_normale | nessuno | nessuno | vid-tf_normale_01, vid-tf_normale_02 | — | 5382 |
| imm-onnx_normale | nessuno | nessuno | imm-onnx_normale_01, imm-onnx_normale_02 | — | 5381 |
| vid-onnx_normale | nessuno | nessuno | vid-onnx_normale_01, vid-onnx_normale_02 | — | 5380 |
| vid-onnx-fluida_normale | nessuno | nessuno | vid-onnx-fluida_normale_01, vid-onnx-fluida_normale_02 | — | 5383 |
| vid-onnx_ritardo10 | 10 ms | 10 ms | vid-onnx_ritardo10_01, vid-onnx_ritardo10_02 | — | 5386 |
| vid-onnx_ritardo50j5 | 50 ± 5 ms | 50 ± 5 ms | vid-onnx_ritardo50j5_01, vid-onnx_ritardo50j5_02 | — | 5389 |
| vid-onnx_perdita1 | 50 ± 5 ms, perdita 1 % | 50 ± 5 ms, perdita 1 % | vid-onnx_perdita1_01, vid-onnx_perdita1_02 | — | 1321 |
| vid-onnx_solo-perdita1 | perdita 1 %, nessun ritardo | perdita 1 %, nessun ritardo | vid-onnx_solo-perdita1_01, vid-onnx_solo-perdita1_02 | — | 5368 |
| vid-onnx_perdita01 | 50 ± 5 ms, perdita 0,1 % | 50 ± 5 ms, perdita 0,1 % | vid-onnx_perdita01_01 | — | 2061 |
| vid-onnx_perdita001 | 50 ± 5 ms, perdita 0,01 % | 50 ± 5 ms, perdita 0,01 % | vid-onnx_perdita001_01 | — | 2683 |
| vid-onnx_ritardo10-perdita1 | 10 ms, perdita 1 % | 10 ms, perdita 1 % | vid-onnx_ritardo10-perdita1_01 | — | 2648 |
| vid-onnx_perdita1-leggero | 50 ± 5 ms, perdita 1 % | 50 ± 5 ms, perdita 1 % | vid-onnx_perdita1-leggero_01 | — | 1769 |
| srt_normale | nessuno | nessuno | srt_normale_01, srt_normale_02 | — | 5387 |
| srt_perdita001 | 50 ± 5 ms, perdita 0,01 % | 50 ± 5 ms, perdita 0,01 % | srt_perdita001_01 | — | 2694 |
| srt_perdita01 | 50 ± 5 ms, perdita 0,1 % | 50 ± 5 ms, perdita 0,1 % | srt_perdita01_01 | — | 2696 |
| srt_perdita1 | 50 ± 5 ms, perdita 1 % | 50 ± 5 ms, perdita 1 % | srt_perdita1_01, srt_perdita1_02 | — | 5401 |
| srt_ritardo10-perdita1 | 10 ms, perdita 1 % | 10 ms, perdita 1 % | srt_ritardo10-perdita1_01 | — | 2694 |
| srt_ritardo50j5 | 50 ± 5 ms | 50 ± 5 ms | srt_ritardo50j5_01, srt_ritardo50j5_02 | — | 5402 |
| srt_solo-perdita1 | perdita 1 %, nessun ritardo | perdita 1 %, nessun ritardo | srt_solo-perdita1_01 | — | 2692 |

Filtro di netem (quali pacchetti trattiene, da `stato_gateway.txt`): vid-onnx_ritardo10: netem solo sull'app: TCP 8765 e UDP 8767: PING degli orologi, ICMP e NTP fuori da netem; vid-onnx_ritardo50j5: netem solo sull'app: TCP 8765 e UDP 8767: PING degli orologi, ICMP e NTP fuori da netem; vid-onnx_perdita1: netem solo sull'app: TCP 8765 e UDP 8767: PING degli orologi, ICMP e NTP fuori da netem; vid-onnx_solo-perdita1: netem solo sull'app: TCP 8765 e UDP 8767: PING degli orologi, ICMP e NTP fuori da netem; vid-onnx_perdita01: netem solo sull'app: TCP 8765 e UDP 8767: PING degli orologi, ICMP e NTP fuori da netem; vid-onnx_perdita001: netem solo sull'app: TCP 8765 e UDP 8767: PING degli orologi, ICMP e NTP fuori da netem; vid-onnx_ritardo10-perdita1: netem solo sull'app: TCP 8765 e UDP 8767: PING degli orologi, ICMP e NTP fuori da netem; vid-onnx_perdita1-leggero: netem solo sull'app: TCP 8765 e UDP 8767: PING degli orologi, ICMP e NTP fuori da netem; srt_perdita001: netem solo sull'app: TCP 8765 e UDP 8767: PING degli orologi, ICMP e NTP fuori da netem; srt_perdita01: netem solo sull'app: TCP 8765 e UDP 8767: PING degli orologi, ICMP e NTP fuori da netem; srt_perdita1: netem solo sull'app: TCP 8765 e UDP 8767: PING degli orologi, ICMP e NTP fuori da netem; srt_ritardo10-perdita1: netem solo sull'app: TCP 8765 e UDP 8767: PING degli orologi, ICMP e NTP fuori da netem; srt_ritardo50j5: netem solo sull'app: TCP 8765 e UDP 8767: PING degli orologi, ICMP e NTP fuori da netem; srt_solo-perdita1: netem solo sull'app: TCP 8765 e UDP 8767: PING degli orologi, ICMP e NTP fuori da netem.

### Video: immagini al secondo e bitrate

Da `paziente_frame.csv` del PC (peso di ogni JPEG): bitrate = byte dei JPEG / durata (solo le immagini, senza le intestazioni di WebSocket, TCP e IP, circa il 3 % in più). "Offerto" = quello che la videocamera dava, contando anche le immagini buttate dal PC perché la rete non le portava via (bitrate spedito × immagini spedite e buttate / spedite). MANO e GIUDIZIO pesano poche centinaia di byte: il ritorno è sotto 0,3 Mbit/s.

| Scenario | Risoluzione | Immagini al secondo spedite | ... date dalla videocamera | Buttate dal PC | Peso mediano (KiB) | Bitrate spedito (Mbit/s) | Bitrate offerto (Mbit/s) |
|---|---|---|---|---|---|---|---|
| imm-tf_normale | 640×480 | 30,01 | 30,01 | 0 | 31,10 | **7,67** | 7,67 |
| vid-tf_normale | 640×480 | 30,01 | 30,01 | 0 | 33,00 | **8,04** | 8,04 |
| imm-onnx_normale | 640×480 | 30,01 | 30,01 | 0 | 32,60 | **7,99** | 7,99 |
| vid-onnx_normale | 640×480 | 30,00 | 30,00 | 0 | 30,50 | **7,54** | 7,54 |
| vid-onnx-fluida_normale | 640×480 | 30,01 | 30,01 | 0 | 31,20 | **7,64** | 7,64 |
| vid-onnx_ritardo10 | 640×480 | 30,01 | 30,01 | 0 | 29,90 | **7,38** | 7,38 |
| vid-onnx_ritardo50j5 | 640×480 | 29,98 | 30,01 | 6 | 29,30 | **7,20** | 7,21 |
| vid-onnx_perdita1 | 640×480 | 7,35 | 30,02 | 4073 | 27,70 | **1,67** | 6,82 |
| vid-onnx_solo-perdita1 | 640×480 | 29,94 | 30,01 | 12 | 26,40 | **6,48** | 6,49 |
| vid-onnx_perdita01 | 640×480 | 22,94 | 29,92 | 627 | 26,60 | **5,00** | 6,52 |
| vid-onnx_perdita001 | 640×480 | 29,85 | 29,90 | 4 | 26,60 | **6,47** | 6,48 |
| vid-onnx_ritardo10-perdita1 | 640×480 | 29,51 | 29,92 | 37 | 26,50 | **6,39** | 6,48 |
| vid-onnx_perdita1-leggero | 320×240 | 19,67 | 29,99 | 928 | 9,90 | **1,59** | 2,43 |
| srt_normale | 640×480 | 30,01 | 30,01 | 0 | 29,90 | **7,40** | 7,40 |
| srt_perdita001 | 640×480 | 29,93 | 29,93 | 0 | 26,40 | **6,45** | 6,45 |
| srt_perdita01 | 640×480 | 29,95 | 29,95 | 0 | 26,60 | **6,51** | 6,51 |
| srt_perdita1 | 640×480 | 30,00 | 30,00 | 0 | 27,30 | **6,76** | 6,76 |
| srt_ritardo10-perdita1 | 640×480 | 29,94 | 29,94 | 0 | 26,60 | **6,43** | 6,43 |
| srt_ritardo50j5 | 640×480 | 30,01 | 30,01 | 0 | 29,10 | **7,16** | 7,16 |
| srt_solo-perdita1 | 640×480 | 29,98 | 29,98 | 0 | 25,80 | **6,32** | 6,32 |

## 3. Risultati principali

Mediana (95° percentile) in ms, con i frame di tutte le prove usate di ogni scenario. La tabella completa da t1 a t12 (media, mediana, deviazione standard, p95) è in `tabella_risultati.md` (sezione 10; nel PDF è in appendice).

### I due anelli affiancati

| Scenario | GRAFICA: immagine → MANO al PC (t1 → t11) | GRAFICA: immagine → mano applicata nel visore (stima) | RETE NEURALE: immagine → GIUDIZIO al PC (t1 → t12) | server, grafica: MANO pronta (t4 → t5) | server, rete neurale: GIUDIZIO pronto (t4 → t6) |
|---|---|---|---|---|---|
| imm-tf_normale | 31,16 (33,86) | 40,38 (50,75) | 54,93 (58,52) | 28,91 (31,43) | 52,79 (56,15) |
| vid-tf_normale | 13,74 (15,84) | 23,15 (33,33) | 35,15 (38,58) | 11,48 (13,55) | 32,92 (36,36) |
| imm-onnx_normale | 25,35 (30,05) | 35,05 (45,78) | 29,40 (34,80) | 23,07 (27,17) | 27,19 (31,82) |
| vid-onnx_normale | 13,74 (17,23) | 23,73 (34,03) | 17,62 (22,31) | 11,49 (14,61) | 15,43 (19,76) |
| vid-onnx-fluida_normale | 13,70 (15,00) | 64,25 (74,94) | 17,52 (18,92) | 11,46 (12,40) | 15,35 (16,49) |
| vid-onnx_ritardo10 | 33,99 (35,80) | 44,30 (53,38) | 37,95 (40,51) | 11,67 (13,21) | 15,72 (18,02) |
| vid-onnx_ritardo50j5 | 123,40 (133,57) | 132,90 (146,55) | 128,76 (137,84) | 11,63 (13,23) | 15,62 (17,82) |
| vid-onnx_perdita1 | 904,11 (2105,37) | 914,46 (2120,09) | 967,55 (2144,28) | 11,95 (22,75) | 16,06 (20,55) |
| vid-onnx_solo-perdita1 | 14,82 (29,18) | 24,24 (39,38) | 18,73 (35,09) | 11,54 (12,99) | 15,49 (17,50) |
| vid-onnx_perdita01 | 455,89 (672,90) | 464,62 (687,08) | 463,74 (678,17) | 11,65 (23,85) | 15,65 (27,94) |
| vid-onnx_perdita001 | 123,09 (133,65) | 132,33 (147,09) | 128,21 (137,74) | 11,42 (12,30) | 15,33 (16,42) |
| vid-onnx_ritardo10-perdita1 | 96,30 (194,04) | 103,27 (203,86) | 101,53 (199,81) | 11,44 (14,73) | 15,35 (18,95) |
| vid-onnx_perdita1-leggero | 639,77 (1003,78) | 636,13 (997,36) | 654,03 (1015,56) | 20,85 (41,81) | 24,87 (45,74) |
| srt_normale | 69,95 (81,97) | 79,44 (94,17) | 73,09 (85,59) | 11,63 (15,25) | 15,83 (20,58) |
| srt_perdita001 | 422,99 (435,54) | 431,85 (447,67) | 426,97 (439,44) | 11,35 (12,00) | 15,37 (16,34) |
| srt_perdita01 | 415,17 (427,05) | 425,20 (439,61) | 418,53 (430,39) | 11,40 (12,05) | 15,44 (16,48) |
| srt_perdita1 | 397,84 (434,03) | 405,77 (422,74) | 401,52 (455,00) | 11,45 (12,39) | 15,56 (16,87) |
| srt_ritardo10-perdita1 | 130,11 (141,88) | 140,28 (156,15) | 133,72 (145,10) | 11,40 (12,51) | 15,42 (17,00) |
| srt_ritardo50j5 | 415,36 (427,48) | 425,29 (440,11) | 419,10 (431,38) | 11,81 (16,27) | 16,12 (20,56) |
| srt_solo-perdita1 | 69,76 (81,74) | 79,17 (94,02) | 73,60 (85,90) | 11,42 (12,12) | 15,56 (16,55) |

### Tutti i tempi principali

| Misura | imm-tf_normale | vid-tf_normale | imm-onnx_normale | vid-onnx_normale | vid-onnx-fluida_normale | vid-onnx_ritardo10 | vid-onnx_ritardo50j5 | vid-onnx_perdita1 | vid-onnx_solo-perdita1 | vid-onnx_perdita01 | vid-onnx_perdita001 | vid-onnx_ritardo10-perdita1 | vid-onnx_perdita1-leggero | srt_normale | srt_perdita001 | srt_perdita01 | srt_perdita1 | srt_ritardo10-perdita1 | srt_ritardo50j5 | srt_solo-perdita1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| t1 → t11  immagine → mano tornata al PC | 31,16 (33,86) | 13,74 (15,84) | 25,35 (30,05) | 13,74 (17,23) | 13,70 (15,00) | 33,99 (35,80) | 123,40 (133,57) | 904,11 (2105,37) | 14,82 (29,18) | 455,89 (672,90) | 123,09 (133,65) | 96,30 (194,04) | 639,77 (1003,78) | 69,95 (81,97) | 422,99 (435,54) | 415,17 (427,05) | 397,84 (434,03) | 130,11 (141,88) | 415,36 (427,48) | 69,76 (81,74) |
| t1 → t12  immagine → giudizio | 54,93 (58,52) | 35,15 (38,58) | 29,40 (34,80) | 17,62 (22,31) | 17,52 (18,92) | 37,95 (40,51) | 128,76 (137,84) | 967,55 (2144,28) | 18,73 (35,09) | 463,74 (678,17) | 128,21 (137,74) | 101,53 (199,81) | 654,03 (1015,56) | 73,09 (85,59) | 426,97 (439,44) | 418,53 (430,39) | 401,52 (455,00) | 133,72 (145,10) | 419,10 (431,38) | 73,60 (85,90) |
| rete + gateway: (t11 − t1) − (t5 − t4) | 2,25 (2,77) | 2,20 (2,66) | 2,25 (2,67) | 2,20 (2,63) | 2,22 (2,61) | 22,27 (22,79) | 111,64 (121,63) | 892,24 (2093,56) | 3,26 (14,83) | 442,27 (660,78) | 111,60 (121,96) | 84,74 (181,98) | 619,60 (979,82) | 58,00 (69,65) | 411,54 (423,97) | 403,67 (415,45) | 386,28 (422,67) | 118,51 (129,63) | 403,11 (415,13) | 58,24 (70,05) |
| giro PC ↔ gateway (senza il gateway) | 1,35 (1,77) | 1,25 (1,58) | 1,27 (1,57) | 1,25 (1,58) | 1,26 (1,58) | 1,26 (1,68) | 1,24 (1,63) | 771,70 (1975,10) | 2,24 (3,94) | 329,49 (548,57) | 1,22 (1,73) | 57,55 (156,11) | 462,41 (793,02) | — | — | — | — | — | — | — |
| giro gateway ↔ server (senza il server) | 0,758 (1,01) | 0,805 (1,11) | 0,845 (1,07) | 0,815 (1,02) | 0,832 (1,03) | 0,814 (1,06) | 0,843 (1,10) | 0,956 (14,38) | 0,812 (1,03) | 0,975 (13,37) | 0,898 (1,11) | 0,900 (1,18) | 5,17 (142,85) | — | — | — | — | — | — | — |
| dentro il gateway, andata FRAME (t2 → t3) | 0,084 (0,142) | 0,091 (0,148) | 0,090 (0,119) | 0,083 (0,117) | 0,082 (0,111) | 10,07 (10,22) | 59,20 (63,95) | 54,24 (158,15) | 0,086 (10,34) | 55,52 (62,73) | 59,01 (63,95) | 10,11 (42,85) | 53,62 (151,17) | — | — | — | — | — | — | — |
| dentro il gateway, ritorno MANO (t7 → t9) | 0,032 (0,043) | 0,032 (0,043) | 0,032 (0,043) | 0,033 (0,043) | 0,032 (0,043) | 10,08 (10,10) | 50,22 (58,21) | 50,94 (59,11) | 0,037 (0,048) | 51,44 (58,84) | 50,28 (58,16) | 10,08 (10,10) | 51,10 (59,58) | — | — | — | — | — | — | — |
| server, MANO pronta (t4 → t5) | 28,91 (31,43) | 11,48 (13,55) | 23,07 (27,17) | 11,49 (14,61) | 11,46 (12,40) | 11,67 (13,21) | 11,63 (13,23) | 11,95 (22,75) | 11,54 (12,99) | 11,65 (23,85) | 11,42 (12,30) | 11,44 (14,73) | 20,85 (41,81) | 11,63 (15,25) | 11,35 (12,00) | 11,40 (12,05) | 11,45 (12,39) | 11,40 (12,51) | 11,81 (16,27) | 11,42 (12,12) |
| server, GIUDIZIO pronto (t4 → t6) | 52,79 (56,15) | 32,92 (36,36) | 27,19 (31,82) | 15,43 (19,76) | 15,35 (16,49) | 15,72 (18,02) | 15,62 (17,82) | 16,06 (20,55) | 15,49 (17,50) | 15,65 (27,94) | 15,33 (16,42) | 15,35 (18,95) | 24,87 (45,74) | 15,83 (20,58) | 15,37 (16,34) | 15,44 (16,48) | 15,56 (16,87) | 15,42 (17,00) | 16,12 (20,56) | 15,56 (16,55) |
| t1 → MANO arrivata nel visore: latenza percepita (stima) | 32,48 (35,93) | 14,95 (17,94) | 26,59 (31,66) | 14,97 (19,09) | 14,93 (18,00) | 35,33 (38,86) | 124,86 (135,27) | 907,09 (2107,55) | 16,16 (30,67) | 457,86 (673,78) | 124,95 (136,28) | 97,63 (195,06) | 642,16 (1006,23) | 71,32 (83,47) | 424,65 (437,82) | 416,79 (429,13) | 399,38 (435,64) | 131,62 (143,49) | 416,80 (429,16) | 71,39 (83,57) |
| t1 → mano applicata nel visore (stima) | 40,38 (50,75) | 23,15 (33,33) | 35,05 (45,78) | 23,73 (34,03) | 64,25 (74,94) | 44,30 (53,38) | 132,90 (146,55) | 914,46 (2120,09) | 24,24 (39,38) | 464,62 (687,08) | 132,33 (147,09) | 103,27 (203,86) | 636,13 (997,36) | 79,44 (94,17) | 431,85 (447,67) | 425,20 (439,61) | 405,77 (422,74) | 140,28 (156,15) | 425,29 (440,11) | 79,17 (94,02) |
| giro PC ↔ visore (ricevuta) | 2,02 (5,62) | 1,97 (5,32) | 2,02 (6,04) | 2,00 (6,19) | 2,10 (5,96) | 2,21 (6,78) | 2,25 (6,46) | 2,37 (7,42) | 2,17 (6,45) | 2,43 (9,69) | 2,37 (9,09) | 2,01 (5,84) | 2,75 (9,01) | 2,16 (5,96) | 2,29 (7,36) | 2,48 (8,06) | 2,30 (7,11) | 2,21 (7,04) | 2,21 (6,87) | 2,36 (7,69) |
| cattura → t1: attesa nel PC prima di partire | 1,55 (2,81) | 1,51 (2,88) | 1,59 (2,73) | 1,55 (2,73) | 1,54 (2,71) | 1,57 (2,99) | 1,58 (2,75) | 33,57 (64,47) | 1,50 (2,61) | 22,55 (62,39) | 1,45 (2,56) | 1,56 (39,58) | 1,59 (60,17) | 1,43 (2,64) | 1,44 (2,41) | 1,39 (2,22) | 1,46 (2,69) | 1,46 (2,62) | 1,48 (2,53) | 1,43 (2,39) |
| cattura → MANO al PC (t11) | 32,90 (35,64) | 15,41 (17,80) | 27,05 (31,88) | 15,38 (18,93) | 15,29 (17,45) | 35,73 (38,02) | 125,07 (135,41) | 934,33 (2143,72) | 16,42 (30,83) | 484,87 (710,96) | 124,81 (135,65) | 98,25 (216,14) | 654,57 (1013,60) | 71,43 (83,38) | 424,77 (437,30) | 416,69 (428,62) | 399,38 (435,50) | 131,68 (143,60) | 416,86 (429,02) | 71,29 (83,24) |
| cattura → GIUDIZIO al PC (t12) | 56,63 (60,52) | 36,84 (40,29) | 31,09 (36,44) | 19,27 (24,16) | 19,14 (21,22) | 39,72 (42,59) | 130,53 (139,66) | 991,77 (2165,63) | 20,34 (36,68) | 493,75 (718,69) | 129,78 (139,54) | 103,96 (220,70) | 669,86 (1018,67) | 74,58 (87,19) | 428,45 (441,01) | 420,09 (431,88) | 403,16 (456,57) | 135,44 (146,82) | 420,72 (432,93) | 75,15 (87,41) |
| cattura → mano applicata nel visore (stima) | 42,03 (52,52) | 24,83 (35,10) | 36,75 (47,73) | 25,32 (35,81) | 66,03 (76,56) | 46,11 (55,09) | 134,66 (148,44) | 942,19 (2147,78) | 25,82 (40,91) | 494,90 (723,92) | 133,98 (148,95) | 105,16 (224,63) | 650,80 (1007,22) | 81,01 (95,73) | 433,61 (449,31) | 426,71 (441,20) | 407,30 (424,31) | 141,97 (157,81) | 426,89 (441,74) | 80,77 (95,64) |

"cattura" = l'immagine esce dalla videocamera (`t_cattura_ns` del PC): da lì a t1 il PC la comprime e la mette in coda per l'invio. La videocamera aggiunge prima il suo ritardo (esposizione, elaborazione, USB), non misurato qui. Tutti questi tempi sono presi con l'orologio del PC.

### Grafico a barre

![Mediana (barra) e 95° percentile (barretta) dei tempi principali, per scenario; gli scenari con perdita hanno un pannello con la loro scala](grafico_barre_tempi.png)

### Barre impilate: da dove viene il tempo

![Ogni barra è la catena di uno scenario, tratto per tratto (media in ms). A righe i tratti stimati come metà del giro](grafico_barre_impilate.png)

Per le barre impilate si usa la **media** di ogni tratto: la somma dei pezzi è proprio la media del totale (con la mediana non tornerebbe). I tratti tra due macchine (PC → GW, GW → server e ritorno) sono **stime**: metà del giro, andata = ritorno; dentro il GW e dentro il server i tempi sono esatti (un solo orologio). PC → visore: da t11 alla mano applicata, anch'esso stimato. I numeri:

**Anello GRAFICA: immagine → MANO al PC → visore** (media, ms)

| Scenario | t1 → t2  PC → GW (stima) | t2 → t3  dentro il GW | t3 → t4  GW → server (stima) | t4 → t5  server | t5 → t7  server → GW (stima) | t7 → t9  dentro il GW | t9 → t11  GW → PC (stima) | t11 → mano applicata nel visore (stima) | somma |
|---|---|---|---|---|---|---|---|---|---|
| imm-tf_normale | 0,688 | 0,087 | 0,393 | 28,80 | 0,393 | 0,034 | 0,688 | 9,67 | 40,75 |
| vid-tf_normale | 0,635 | 0,091 | 0,422 | 11,78 | 0,422 | 0,035 | 0,635 | 9,63 | 23,64 |
| imm-onnx_normale | 0,642 | 0,091 | 0,463 | 23,55 | 0,463 | 0,035 | 0,642 | 9,67 | 35,56 |
| vid-onnx_normale | 0,636 | 0,088 | 0,444 | 11,79 | 0,444 | 0,035 | 0,636 | 9,98 | 24,06 |
| vid-onnx-fluida_normale | 0,637 | 0,082 | 0,445 | 11,67 | 0,445 | 0,035 | 0,637 | 50,62 | 64,57 |
| vid-onnx_ritardo10 | 0,651 | 10,11 | 0,444 | 11,88 | 0,444 | 10,08 | 0,651 | 10,07 | 44,33 |
| vid-onnx_ritardo50j5 | 0,842 | 59,41 | 0,461 | 11,85 | 0,461 | 50,33 | 0,842 | 9,42 | 133,61 |
| vid-onnx_perdita1 | 484,89 | 65,58 | 2,82 | 13,05 | 2,82 | 52,89 | 484,89 | 14,62 | 1121,58 |
| vid-onnx_solo-perdita1 | 1,68 | 1,41 | 0,425 | 12,13 | 0,425 | 0,105 | 1,68 | 8,70 | 26,55 |
| vid-onnx_perdita01 | 157,56 | 56,91 | 2,16 | 13,33 | 2,16 | 51,72 | 157,56 | 10,50 | 451,92 |
| vid-onnx_perdita001 | 0,957 | 59,27 | 0,502 | 11,64 | 0,502 | 50,46 | 0,957 | 9,18 | 133,48 |
| vid-onnx_ritardo10-perdita1 | 32,81 | 13,98 | 0,897 | 11,94 | 0,897 | 10,56 | 32,81 | 8,72 | 112,63 |
| vid-onnx_perdita1-leggero | 230,72 | 61,33 | 18,46 | 20,74 | 18,46 | 53,42 | 230,72 | -6,42 | 627,44 |

**Anello GRAFICA: immagine → MANO al PC → visore** — senza i tempi del GW (SRT, Wi-Fi, 5G) (media, ms)

| Scenario | t1 → t4  PC → server (stima) | t4 → t5  server | t5 → t11  server → PC (stima) | t11 → mano applicata nel visore (stima) | somma |
|---|---|---|---|---|---|
| srt_normale | 29,03 | 12,11 | 29,03 | 9,63 | 79,80 |
| srt_perdita001 | 205,93 | 11,46 | 205,93 | 9,45 | 432,77 |
| srt_perdita01 | 202,04 | 11,51 | 202,04 | 9,47 | 425,07 |
| srt_perdita1 | 194,71 | 11,61 | 194,71 | 5,77 | 406,79 |
| srt_ritardo10-perdita1 | 59,27 | 11,72 | 59,27 | 9,49 | 139,75 |
| srt_ritardo50j5 | 201,49 | 12,33 | 201,49 | 9,56 | 424,87 |
| srt_solo-perdita1 | 29,22 | 11,58 | 29,22 | 9,67 | 79,69 |

**Anello RETE NEURALE: immagine → GIUDIZIO al PC (t1 → t12)** (media, ms)

| Scenario | t1 → t2  PC → GW (stima) | t2 → t3  dentro il GW | t3 → t4  GW → server (stima) | t4 → t6  server | t6 → t8  server → GW (stima) | t8 → t10  dentro il GW | t10 → t12  GW → PC (stima) | somma |
|---|---|---|---|---|---|---|---|---|
| imm-tf_normale | 0,624 | 0,088 | 0,396 | 52,84 | 0,396 | 0,034 | 0,624 | 55,01 |
| vid-tf_normale | 0,643 | 0,091 | 0,405 | 33,26 | 0,405 | 0,035 | 0,643 | 35,48 |
| imm-onnx_normale | 0,641 | 0,091 | 0,442 | 27,74 | 0,442 | 0,035 | 0,641 | 30,03 |
| vid-onnx_normale | 0,619 | 0,089 | 0,430 | 15,88 | 0,430 | 0,035 | 0,619 | 18,10 |
| vid-onnx-fluida_normale | 0,620 | 0,083 | 0,428 | 15,52 | 0,428 | 0,035 | 0,620 | 17,73 |
| vid-onnx_ritardo10 | 0,613 | 10,11 | 0,428 | 16,05 | 0,428 | 10,08 | 0,613 | 38,31 |
| vid-onnx_ritardo50j5 | 0,684 | 59,42 | 0,435 | 15,88 | 0,435 | 51,39 | 0,684 | 128,93 |
| vid-onnx_perdita1 | 509,55 | 64,64 | 2,33 | 16,70 | 2,33 | 53,80 | 509,55 | 1158,90 |
| vid-onnx_solo-perdita1 | 1,67 | 1,41 | 0,411 | 16,14 | 0,411 | 0,376 | 1,67 | 22,09 |
| vid-onnx_perdita01 | 159,79 | 56,89 | 2,09 | 17,40 | 2,09 | 52,64 | 159,79 | 450,68 |
| vid-onnx_perdita001 | 0,847 | 59,29 | 0,486 | 15,55 | 0,486 | 51,42 | 0,847 | 128,93 |
| vid-onnx_ritardo10-perdita1 | 33,23 | 13,97 | 0,891 | 15,90 | 0,891 | 10,66 | 33,23 | 108,76 |
| vid-onnx_perdita1-leggero | 239,45 | 61,17 | 18,84 | 25,38 | 18,84 | 53,15 | 239,45 | 656,27 |

**Anello RETE NEURALE: immagine → GIUDIZIO al PC (t1 → t12)** — senza i tempi del GW (SRT, Wi-Fi, 5G) (media, ms)

| Scenario | t1 → t4  PC → server (stima) | t4 → t6  server | t6 → t12  server → PC (stima) | somma |
|---|---|---|---|---|
| srt_normale | 28,86 | 16,35 | 28,86 | 74,07 |
| srt_perdita001 | 205,80 | 15,50 | 205,80 | 427,11 |
| srt_perdita01 | 201,87 | 15,57 | 201,87 | 419,32 |
| srt_perdita1 | 195,27 | 15,75 | 195,27 | 406,28 |
| srt_ritardo10-perdita1 | 59,08 | 15,76 | 59,08 | 133,93 |
| srt_ritardo50j5 | 201,26 | 16,62 | 201,26 | 419,14 |
| srt_solo-perdita1 | 29,25 | 15,74 | 29,25 | 74,24 |

Colori delle barre impilate: server (esatto); rete GW ↔ server (stima: metà del giro); dentro il GW, con netem (esatto); rete lato PC: PC ↔ GW, o PC ↔ server senza GW (stima: metà del giro); PC → visore, mano applicata (stima).

### Collegamenti a confronto: cavo + GW, SRT, Wi-Fi, 5G

Per SRT, Wi-Fi e hotspot 5G i tempi vengono solo da PC e server (le catture del GW non vedono le immagini su UDP, o non ci sono). "Rete" = (t11 − t1) − (t5 − t4), frame per frame: con il GW è rete + GW, senza GW è la sola rete PC ↔ server, con SRT comprende anche il ponte SRT e il suo buffer. Mediana (95° percentile) in ms; bitrate dal PC (solo JPEG) e, per SRT, entrato nel GW (UDP).

| Scenario | Collegamento | netem | Rete | t1 → t11 | cattura → MANO al PC | t1 → t12 | Immagini al secondo | Bitrate (Mbit/s) |
|---|---|---|---|---|---|---|---|---|
| imm-tf_normale | cavo + GW, video su TCP | nessuno | 2,25 (2,77) | 31,16 (33,86) | 32,90 (35,64) | 54,93 (58,52) | 30,01 | 7,67 |
| vid-tf_normale | cavo + GW, video su TCP | nessuno | 2,20 (2,66) | 13,74 (15,84) | 15,41 (17,80) | 35,15 (38,58) | 30,01 | 8,04 |
| imm-onnx_normale | cavo + GW, video su TCP | nessuno | 2,25 (2,67) | 25,35 (30,05) | 27,05 (31,88) | 29,40 (34,80) | 30,01 | 7,99 |
| vid-onnx_normale | cavo + GW, video su TCP | nessuno | 2,20 (2,63) | 13,74 (17,23) | 15,38 (18,93) | 17,62 (22,31) | 30,00 | 7,54 |
| vid-onnx-fluida_normale | cavo + GW, video su TCP | nessuno | 2,22 (2,61) | 13,70 (15,00) | 15,29 (17,45) | 17,52 (18,92) | 30,01 | 7,64 |
| vid-onnx_ritardo10 | cavo + GW, video su TCP | 10 ms | 22,27 (22,79) | 33,99 (35,80) | 35,73 (38,02) | 37,95 (40,51) | 30,01 | 7,38 |
| vid-onnx_ritardo50j5 | cavo + GW, video su TCP | 50 ± 5 ms | 111,64 (121,63) | 123,40 (133,57) | 125,07 (135,41) | 128,76 (137,84) | 29,98 | 7,20 |
| vid-onnx_perdita1 | cavo + GW, video su TCP | 50 ± 5 ms, perdita 1 % | 892,24 (2093,56) | 904,11 (2105,37) | 934,33 (2143,72) | 967,55 (2144,28) | 7,35 | 1,67 |
| vid-onnx_solo-perdita1 | cavo + GW, video su TCP | perdita 1 %, nessun ritardo | 3,26 (14,83) | 14,82 (29,18) | 16,42 (30,83) | 18,73 (35,09) | 29,94 | 6,48 |
| vid-onnx_perdita01 | cavo + GW, video su TCP | 50 ± 5 ms, perdita 0,1 % | 442,27 (660,78) | 455,89 (672,90) | 484,87 (710,96) | 463,74 (678,17) | 22,94 | 5,00 |
| vid-onnx_perdita001 | cavo + GW, video su TCP | 50 ± 5 ms, perdita 0,01 % | 111,60 (121,96) | 123,09 (133,65) | 124,81 (135,65) | 128,21 (137,74) | 29,85 | 6,47 |
| vid-onnx_ritardo10-perdita1 | cavo + GW, video su TCP | 10 ms, perdita 1 % | 84,74 (181,98) | 96,30 (194,04) | 98,25 (216,14) | 101,53 (199,81) | 29,51 | 6,39 |
| vid-onnx_perdita1-leggero | cavo + GW, video su TCP | 50 ± 5 ms, perdita 1 % | 619,60 (979,82) | 639,77 (1003,78) | 654,57 (1013,60) | 654,03 (1015,56) | 19,67 | 1,59 |
| srt_normale | cavo + GW, video su SRT (UDP 8767) | nessuno | 58,00 (69,65) | 69,95 (81,97) | 71,43 (83,38) | 73,09 (85,59) | 30,01 | 7,40 (UDP 7,40) |
| srt_perdita001 | cavo + GW, video su SRT (UDP 8767) | 50 ± 5 ms, perdita 0,01 % | 411,54 (423,97) | 422,99 (435,54) | 424,77 (437,30) | 426,97 (439,44) | 29,93 | 6,45 (UDP 6,39) |
| srt_perdita01 | cavo + GW, video su SRT (UDP 8767) | 50 ± 5 ms, perdita 0,1 % | 403,67 (415,45) | 415,17 (427,05) | 416,69 (428,62) | 418,53 (430,39) | 29,95 | 6,51 (UDP 6,46) |
| srt_perdita1 | cavo + GW, video su SRT (UDP 8767) | 50 ± 5 ms, perdita 1 % | 386,28 (422,67) | 397,84 (434,03) | 399,38 (435,50) | 401,52 (455,00) | 30,00 | 6,76 (UDP 6,86) |
| srt_ritardo10-perdita1 | cavo + GW, video su SRT (UDP 8767) | 10 ms, perdita 1 % | 118,51 (129,63) | 130,11 (141,88) | 131,68 (143,60) | 133,72 (145,10) | 29,94 | 6,43 (UDP 6,46) |
| srt_ritardo50j5 | cavo + GW, video su SRT (UDP 8767) | 50 ± 5 ms | 403,11 (415,13) | 415,36 (427,48) | 416,86 (429,02) | 419,10 (431,38) | 30,01 | 7,16 (UDP 7,09) |
| srt_solo-perdita1 | cavo + GW, video su SRT (UDP 8767) | perdita 1 %, nessun ritardo | 58,24 (70,05) | 69,76 (81,74) | 71,29 (83,24) | 73,60 (85,90) | 29,98 | 6,32 (UDP 6,39) |

### Il server: configurazioni e dove va il tempo

Dai file del server IA (`server_frame.csv`, `server_giudizi.csv`), abbinati alle prove del PC con il t1 della prima immagine. Mediana in ms; tutti i tempi con l'orologio del server. MANO pronta (t4 → t5) = attesa in coda + decodifica + MediaPipe + scena (più pochi µs); la LSTM gira su un secondo thread, quindi il GIUDIZIO (t4 → t6) = attesa fino all'avvio della LSTM + LSTM. Gli scenari senza netem confrontano le configurazioni del server; negli altri il server lavora come nel suo scenario di base.

| Scenario | Configurazione del server | Immagini al secondo in ingresso | attesa in coda | decodifica JPEG | MediaPipe (21 giunti) | ossa e scena | MANO pronta (t4 → t5) | t4 → avvio della LSTM | LSTM | GIUDIZIO pronto (t4 → t6) |
|---|---|---|---|---|---|---|---|---|---|---|
| imm-tf_normale | MediaPipe immagine, LSTM tf | 30,01 | 0,096 | 1,50 | 26,34 | 0,595 | 28,91 | 29,25 | 22,96 | 52,79 |
| vid-tf_normale | MediaPipe video, LSTM tf | 30,01 | 0,074 | 1,06 | 9,27 | 0,586 | 11,48 | 11,77 | 20,68 | 32,92 |
| imm-onnx_normale | MediaPipe immagine, LSTM onnx-cpu | 30,01 | 0,064 | 1,06 | 20,78 | 0,631 | 23,07 | 23,41 | 3,34 | 27,19 |
| vid-onnx_normale | MediaPipe video, LSTM onnx-cpu | 30,01 | 0,067 | 1,08 | 9,31 | 0,602 | 11,49 | 11,78 | 3,25 | 15,43 |
| vid-onnx-fluida_normale | MediaPipe video, LSTM onnx-cpu | 30,01 | 0,066 | 1,09 | 9,29 | 0,600 | 11,46 | 11,73 | 3,20 | 15,35 |
| vid-onnx_ritardo10 | MediaPipe video, LSTM onnx-cpu | 30,02 | 0,065 | 1,07 | 9,51 | 0,615 | 11,67 | 11,96 | 3,36 | 15,72 |
| vid-onnx_ritardo50j5 | MediaPipe video, LSTM onnx-cpu | 30,01 | 0,067 | 1,07 | 9,44 | 0,611 | 11,63 | 11,92 | 3,31 | 15,62 |
| vid-onnx_perdita1 | MediaPipe video, LSTM onnx-cpu | 7,28 | 0,079 | 1,10 | 9,62 | 0,634 | 11,95 | 12,26 | 3,38 | 16,06 |
| vid-onnx_solo-perdita1 | MediaPipe video, LSTM onnx-cpu | 29,95 | 0,073 | 1,05 | 9,35 | 0,611 | 11,54 | 11,83 | 3,25 | 15,49 |
| vid-onnx_perdita01 | MediaPipe video, LSTM onnx-cpu | 22,88 | 0,096 | 1,09 | 9,38 | 0,610 | 11,65 | 11,95 | 3,27 | 15,65 |
| vid-onnx_perdita001 | MediaPipe video, LSTM onnx-cpu | 29,89 | 0,067 | 1,04 | 9,27 | 0,601 | 11,42 | 11,71 | 3,22 | 15,33 |
| vid-onnx_ritardo10-perdita1 | MediaPipe video, LSTM onnx-cpu | 29,50 | 0,075 | 1,04 | 9,30 | 0,602 | 11,44 | 11,73 | 3,23 | 15,35 |
| vid-onnx_perdita1-leggero | MediaPipe video, LSTM onnx-cpu | 19,51 | 10,48 | 0,431 | 9,14 | 0,606 | 20,85 | 21,24 | 3,37 | 24,87 |
| srt_normale | MediaPipe video, LSTM onnx-cpu | 30,01 | 0,067 | 1,12 | 9,45 | 0,612 | 11,63 | 12,01 | 3,45 | 15,83 |
| srt_perdita001 | MediaPipe video, LSTM onnx-cpu | 29,93 | 0,065 | 1,06 | 9,26 | 0,599 | 11,35 | 11,71 | 3,28 | 15,37 |
| srt_perdita01 | MediaPipe video, LSTM onnx-cpu | 29,95 | 0,065 | 1,07 | 9,29 | 0,603 | 11,40 | 11,77 | 3,31 | 15,44 |
| srt_perdita1 | MediaPipe video, LSTM onnx-cpu | 30,00 | 0,065 | 1,07 | 9,32 | 0,609 | 11,45 | 11,82 | 3,36 | 15,56 |
| srt_ritardo10-perdita1 | MediaPipe video, LSTM onnx-cpu | 29,94 | 0,065 | 1,07 | 9,29 | 0,599 | 11,40 | 11,77 | 3,29 | 15,42 |
| srt_ritardo50j5 | MediaPipe video, LSTM onnx-cpu | 30,01 | 0,067 | 1,10 | 9,60 | 0,621 | 11,81 | 12,19 | 3,47 | 16,12 |
| srt_solo-perdita1 | MediaPipe video, LSTM onnx-cpu | 29,98 | 0,065 | 1,06 | 9,30 | 0,602 | 11,42 | 11,79 | 3,41 | 15,56 |

![Dentro il server, per scenario: i pezzi della MANO e del GIUDIZIO (media, ms)](grafico_server.png)

## 4. Controllo di netem

tcpdump registra i pacchetti in uscita **dopo** la coda di netem, quindi il ritardo compare dentro il gateway: l'andata t2 → t3 cresce del ritardo verso il server, il ritorno t7 → t9 del ritardo verso il PC, "rete + gateway" = (t11 − t1) − (t5 − t4) della somma (è l'RTT che stampa lo ZBOOK). I due giri senza il gateway non devono crescere: se crescono, netem è sulla scheda o sul filtro sbagliato. Crescita = mediana dello scenario − mediana del riferimento (uno scenario senza netem, scelto tempo per tempo: t2 → t3 e t7 → t9 bastano le catture del GW).

Esito OK se la crescita è entro la tolleranza dall'attesa: max(1 ms, 10 % dell'attesa); per i tempi del FRAME (t2 → t3 e rete + gateway) almeno 2,5 × il jitter di ens1, perché con `rate 10gbit` netem non riordina e l'ultimo pezzo TCP di un FRAME porta circa il massimo di più ritardi a caso. t1 → t11 è solo informazione: contiene anche il server, che cambia con o senza la mano davanti alla videocamera. Gli scenari con il video su SRT (e quelli senza GW) non entrano: il ponte SRT aggiunge il suo buffer. Negli scenari con perdita «TCP non regge» vuol dire: il giro PC ↔ GW è cresciuto e netem ha buttato quanto impostato (sezione 5), quindi non è un errore di misura; «TCP rimanda i pacchetti persi» è lo stesso quando la banda basterebbe (stima di Mathis): il ritardo viene dalle attese delle ritrasmissioni.

Giro PING (porta 8766): dal 04/11 i PING degli orologi viaggiano su una connessione a parte, che netem non tocca (richiesta del prof: netem solo sui flussi dell'app). Il loro giro, (t_d − t_a) − (t_c − t_b) da `paziente_ping.csv`, non deve crescere, nemmeno con la sola perdita. «non applicabile» = in quelle prove i PING viaggiavano ancora sulla connessione delle immagini (porta 8765), quindi dentro netem.

Riferimento principale (senza netem): **vid-onnx_normale**.

| Scenario | Tempo | Attesa (ms) | Tolleranza (± ms) | Mediana (ms) | Riferimento (ms) | Crescita (ms) | Esito |
|---|---|---|---|---|---|---|---|
| vid-onnx_ritardo10 | dentro il gateway, andata FRAME (t2 → t3) | 10,00 | 1,00 | 10,07 | 0,083 (vid-onnx_normale) | 9,99 | **OK** |
| vid-onnx_ritardo10 | dentro il gateway, ritorno MANO (t7 → t9) | 10,00 | 1,00 | 10,08 | 0,033 (vid-onnx_normale) | 10,05 | **OK** |
| vid-onnx_ritardo10 | rete + gateway: (t11 − t1) − (t5 − t4) | 20,00 | 2,00 | 22,27 | 2,20 (vid-onnx_normale) | 20,07 | **OK** |
| vid-onnx_ritardo10 | giro PC ↔ gateway (senza il gateway) | 0,000 | 2,00 | 1,26 | 1,25 (vid-onnx_normale) | 0,008 | **OK** |
| vid-onnx_ritardo10 | giro gateway ↔ server (senza il server) | 0,000 | 2,00 | 0,814 | 0,815 (vid-onnx_normale) | -0,001 | **OK** |
| vid-onnx_ritardo10 | t1 → t11 (contiene anche il server) | 20,00 | — | 33,99 | 13,74 (vid-onnx_normale) | 20,25 | **solo informazione** |
| vid-onnx_ritardo10 | giro PING (porta 8766, fuori da netem) | 0,000 | 2,00 | 1,78 | 1,93 (vid-onnx_normale) | -0,155 | **OK** |
| vid-onnx_ritardo50j5 | dentro il gateway, andata FRAME (t2 → t3) | 50,00 | 12,50 | 59,20 | 0,083 (vid-onnx_normale) | 59,11 | **OK** |
| vid-onnx_ritardo50j5 | dentro il gateway, ritorno MANO (t7 → t9) | 50,00 | 5,00 | 50,22 | 0,033 (vid-onnx_normale) | 50,18 | **OK** |
| vid-onnx_ritardo50j5 | rete + gateway: (t11 − t1) − (t5 − t4) | 100,00 | 12,50 | 111,64 | 2,20 (vid-onnx_normale) | 109,44 | **OK** |
| vid-onnx_ritardo50j5 | giro PC ↔ gateway (senza il gateway) | 0,000 | 10,00 | 1,24 | 1,25 (vid-onnx_normale) | -0,010 | **OK** |
| vid-onnx_ritardo50j5 | giro gateway ↔ server (senza il server) | 0,000 | 10,00 | 0,843 | 0,815 (vid-onnx_normale) | 0,028 | **OK** |
| vid-onnx_ritardo50j5 | t1 → t11 (contiene anche il server) | 100,00 | — | 123,40 | 13,74 (vid-onnx_normale) | 109,66 | **solo informazione** |
| vid-onnx_ritardo50j5 | giro PING (porta 8766, fuori da netem) | 0,000 | 10,00 | 1,78 | 1,93 (vid-onnx_normale) | -0,153 | **OK** |
| vid-onnx_perdita1 | dentro il gateway, andata FRAME (t2 → t3) | 50,00 | 12,50 | 54,24 | 0,083 (vid-onnx_normale) | 54,15 | **OK** |
| vid-onnx_perdita1 | dentro il gateway, ritorno MANO (t7 → t9) | 50,00 | 5,00 | 50,94 | 0,033 (vid-onnx_normale) | 50,90 | **OK** |
| vid-onnx_perdita1 | rete + gateway: (t11 − t1) − (t5 − t4) | 100,00 | 12,50 | 892,24 | 2,20 (vid-onnx_normale) | 890,04 | **TCP non regge: le immagini si accodano nel PC** |
| vid-onnx_perdita1 | giro PC ↔ gateway (senza il gateway) | 0,000 | 10,00 | 771,70 | 1,25 (vid-onnx_normale) | 770,45 | **TCP non regge: le immagini si accodano nel PC** |
| vid-onnx_perdita1 | giro gateway ↔ server (senza il server) | 0,000 | 10,00 | 0,956 | 0,815 (vid-onnx_normale) | 0,141 | **OK** |
| vid-onnx_perdita1 | t1 → t11 (contiene anche il server) | 100,00 | — | 904,11 | 13,74 (vid-onnx_normale) | 890,37 | **solo informazione** |
| vid-onnx_perdita1 | giro PING (porta 8766, fuori da netem) | 0,000 | 10,00 | 1,82 | 1,93 (vid-onnx_normale) | -0,116 | **OK** |
| vid-onnx_solo-perdita1 | dentro il gateway, andata FRAME (t2 → t3) | 0,000 | 1,00 | 0,086 | 0,083 (vid-onnx_normale) | 0,003 | **OK** |
| vid-onnx_solo-perdita1 | dentro il gateway, ritorno MANO (t7 → t9) | 0,000 | 1,00 | 0,037 | 0,033 (vid-onnx_normale) | 0,004 | **OK** |
| vid-onnx_solo-perdita1 | rete + gateway: (t11 − t1) − (t5 − t4) | 0,000 | 1,00 | 3,26 | 2,20 (vid-onnx_normale) | 1,06 | **da controllare** |
| vid-onnx_solo-perdita1 | giro PC ↔ gateway (senza il gateway) | 0,000 | 1,00 | 2,24 | 1,25 (vid-onnx_normale) | 0,988 | **OK** |
| vid-onnx_solo-perdita1 | giro gateway ↔ server (senza il server) | 0,000 | 1,00 | 0,812 | 0,815 (vid-onnx_normale) | -0,003 | **OK** |
| vid-onnx_solo-perdita1 | giro PING (porta 8766, fuori da netem) | 0,000 | 1,00 | 1,76 | 1,93 (vid-onnx_normale) | -0,175 | **OK** |
| vid-onnx_perdita01 | dentro il gateway, andata FRAME (t2 → t3) | 50,00 | 12,50 | 55,52 | 0,083 (vid-onnx_normale) | 55,44 | **OK** |
| vid-onnx_perdita01 | dentro il gateway, ritorno MANO (t7 → t9) | 50,00 | 5,00 | 51,44 | 0,033 (vid-onnx_normale) | 51,41 | **OK** |
| vid-onnx_perdita01 | rete + gateway: (t11 − t1) − (t5 − t4) | 100,00 | 12,50 | 442,27 | 2,20 (vid-onnx_normale) | 440,08 | **TCP non regge: le immagini si accodano nel PC** |
| vid-onnx_perdita01 | giro PC ↔ gateway (senza il gateway) | 0,000 | 10,00 | 329,49 | 1,25 (vid-onnx_normale) | 328,24 | **TCP non regge: le immagini si accodano nel PC** |
| vid-onnx_perdita01 | giro gateway ↔ server (senza il server) | 0,000 | 10,00 | 0,975 | 0,815 (vid-onnx_normale) | 0,160 | **OK** |
| vid-onnx_perdita01 | t1 → t11 (contiene anche il server) | 100,00 | — | 455,89 | 13,74 (vid-onnx_normale) | 442,15 | **solo informazione** |
| vid-onnx_perdita01 | giro PING (porta 8766, fuori da netem) | 0,000 | 10,00 | 1,84 | 1,93 (vid-onnx_normale) | -0,096 | **OK** |
| vid-onnx_perdita001 | dentro il gateway, andata FRAME (t2 → t3) | 50,00 | 12,50 | 59,01 | 0,083 (vid-onnx_normale) | 58,93 | **OK** |
| vid-onnx_perdita001 | dentro il gateway, ritorno MANO (t7 → t9) | 50,00 | 5,00 | 50,28 | 0,033 (vid-onnx_normale) | 50,24 | **OK** |
| vid-onnx_perdita001 | rete + gateway: (t11 − t1) − (t5 − t4) | 100,00 | 12,50 | 111,60 | 2,20 (vid-onnx_normale) | 109,40 | **OK** |
| vid-onnx_perdita001 | giro PC ↔ gateway (senza il gateway) | 0,000 | 10,00 | 1,22 | 1,25 (vid-onnx_normale) | -0,036 | **OK** |
| vid-onnx_perdita001 | giro gateway ↔ server (senza il server) | 0,000 | 10,00 | 0,898 | 0,815 (vid-onnx_normale) | 0,083 | **OK** |
| vid-onnx_perdita001 | t1 → t11 (contiene anche il server) | 100,00 | — | 123,09 | 13,74 (vid-onnx_normale) | 109,35 | **solo informazione** |
| vid-onnx_perdita001 | giro PING (porta 8766, fuori da netem) | 0,000 | 10,00 | 1,86 | 1,93 (vid-onnx_normale) | -0,076 | **OK** |
| vid-onnx_ritardo10-perdita1 | dentro il gateway, andata FRAME (t2 → t3) | 10,00 | 1,00 | 10,11 | 0,083 (vid-onnx_normale) | 10,03 | **OK** |
| vid-onnx_ritardo10-perdita1 | dentro il gateway, ritorno MANO (t7 → t9) | 10,00 | 1,00 | 10,08 | 0,033 (vid-onnx_normale) | 10,05 | **OK** |
| vid-onnx_ritardo10-perdita1 | rete + gateway: (t11 − t1) − (t5 − t4) | 20,00 | 2,00 | 84,74 | 2,20 (vid-onnx_normale) | 82,55 | **TCP non regge: le immagini si accodano nel PC** |
| vid-onnx_ritardo10-perdita1 | giro PC ↔ gateway (senza il gateway) | 0,000 | 2,00 | 57,55 | 1,25 (vid-onnx_normale) | 56,29 | **TCP non regge: le immagini si accodano nel PC** |
| vid-onnx_ritardo10-perdita1 | giro gateway ↔ server (senza il server) | 0,000 | 2,00 | 0,900 | 0,815 (vid-onnx_normale) | 0,085 | **OK** |
| vid-onnx_ritardo10-perdita1 | t1 → t11 (contiene anche il server) | 20,00 | — | 96,30 | 13,74 (vid-onnx_normale) | 82,56 | **solo informazione** |
| vid-onnx_ritardo10-perdita1 | giro PING (porta 8766, fuori da netem) | 0,000 | 2,00 | 1,91 | 1,93 (vid-onnx_normale) | -0,022 | **OK** |
| vid-onnx_perdita1-leggero | dentro il gateway, andata FRAME (t2 → t3) | 50,00 | 12,50 | 53,62 | 0,083 (vid-onnx_normale) | 53,54 | **OK** |
| vid-onnx_perdita1-leggero | dentro il gateway, ritorno MANO (t7 → t9) | 50,00 | 5,00 | 51,10 | 0,033 (vid-onnx_normale) | 51,06 | **OK** |
| vid-onnx_perdita1-leggero | rete + gateway: (t11 − t1) − (t5 − t4) | 100,00 | 12,50 | 619,60 | 2,20 (vid-onnx_normale) | 617,40 | **TCP non regge: le immagini si accodano nel PC** |
| vid-onnx_perdita1-leggero | giro PC ↔ gateway (senza il gateway) | 0,000 | 10,00 | 462,41 | 1,25 (vid-onnx_normale) | 461,15 | **TCP non regge: le immagini si accodano nel PC** |
| vid-onnx_perdita1-leggero | giro gateway ↔ server (senza il server) | 0,000 | 10,00 | 5,17 | 0,815 (vid-onnx_normale) | 4,36 | **OK** |
| vid-onnx_perdita1-leggero | t1 → t11 (contiene anche il server) | 100,00 | — | 639,77 | 13,74 (vid-onnx_normale) | 626,03 | **solo informazione** |
| vid-onnx_perdita1-leggero | giro PING (porta 8766, fuori da netem) | 0,000 | 10,00 | 2,26 | 1,93 (vid-onnx_normale) | 0,331 | **OK** |

![Controllo di netem: crescita misurata e attesa (scenari senza perdita)](grafico_controllo_netem.png)

Jitter di netem: deviazione standard dell'andata dentro il GW (t2 → t3) e jitter impostato. Non è un esito: un FRAME si misura sul suo ultimo pezzo TCP, che porta circa il massimo di più ritardi a caso, quindi la deviazione misurata viene di solito più piccola.

| Scenario | Jitter impostato (ms) | Deviazione standard t2 → t3 (ms) |
|---|---|---|
| vid-onnx_ritardo50j5 | 5,00 | 2,55 |
| vid-onnx_perdita1 | 5,00 | 33,49 |
| vid-onnx_perdita01 | 5,00 | 13,51 |
| vid-onnx_perdita001 | 5,00 | 4,08 |
| vid-onnx_perdita1-leggero | 5,00 | 29,16 |
| srt_perdita001 | 5,00 | — |
| srt_perdita01 | 5,00 | — |
| srt_perdita1 | 5,00 | — |
| srt_ritardo50j5 | 5,00 | — |

## 5. Perdita: quanto ha buttato netem e cosa fa TCP

netem butta i pacchetti nella coda di uscita, prima del punto in cui tcpdump li registra: un pacchetto dell'app (porta 8765) entrato da una scheda del GW e mai uscito dall'altra l'ha buttato netem. Il pacchetto si riconosce da IP, porte, IP id, seq TCP e lunghezza; quello che TCP rimanda ha un altro IP id, quindi conta a parte. Esito «come impostata» se i buttati sono quelli attesi entro 3 deviazioni standard (n·p ± 3·√(n·p·(1−p)), + 1 pacchetto); senza perdita impostata non deve sparire niente («nessuno buttato»). Contano solo i pacchetti entrati mentre registravano tutte e due le catture.

| Scenario | Verso | Perdita impostata | Con dati: buttati / entrati | ACK puri: buttati / entrati | Tutti: buttati / entrati | Esito |
|---|---|---|---|---|---|---|
| imm-tf_normale | verso il server | 0 % | 0 / 120078 (0 %) | 0 / 5014 (0 %) | 0 / 125092 (0 %) | **nessuno buttato** |
| imm-tf_normale | verso il PC | 0 % | 0 / 10646 (0 %) | 0 / 20756 (0 %) | 0 / 31402 (0 %) | **nessuno buttato** |
| vid-tf_normale | verso il server | 0 % | 0 / 126979 (0 %) | 0 / 4400 (0 %) | 0 / 131379 (0 %) | **nessuno buttato** |
| vid-tf_normale | verso il PC | 0 % | 0 / 10646 (0 %) | 0 / 20369 (0 %) | 0 / 31015 (0 %) | **nessuno buttato** |
| imm-onnx_normale | verso il server | 0 % | 0 / 124329 (0 %) | 0 / 5118 (0 %) | 0 / 129447 (0 %) | **nessuno buttato** |
| imm-onnx_normale | verso il PC | 0 % | 0 / 10646 (0 %) | 0 / 15220 (0 %) | 0 / 25866 (0 %) | **nessuno buttato** |
| vid-onnx_normale | verso il server | 0 % | 0 / 119197 (0 %) | 0 / 5265 (0 %) | 0 / 124462 (0 %) | **nessuno buttato** |
| vid-onnx_normale | verso il PC | 0 % | 0 / 10644 (0 %) | 0 / 15499 (0 %) | 0 / 26143 (0 %) | **nessuno buttato** |
| vid-onnx-fluida_normale | verso il server | 0 % | 0 / 119173 (0 %) | 0 / 5269 (0 %) | 0 / 124442 (0 %) | **nessuno buttato** |
| vid-onnx-fluida_normale | verso il PC | 0 % | 0 / 10650 (0 %) | 0 / 14944 (0 %) | 0 / 25594 (0 %) | **nessuno buttato** |
| vid-onnx_ritardo10 | verso il server | 0 % | 0 / 115781 (0 %) | 0 / 4921 (0 %) | 0 / 120702 (0 %) | **nessuno buttato** |
| vid-onnx_ritardo10 | verso il PC | 0 % | 0 / 10656 (0 %) | 0 / 17959 (0 %) | 0 / 28615 (0 %) | **nessuno buttato** |
| vid-onnx_ritardo50j5 | verso il server | 0 % | 0 / 113111 (0 %) | 0 / 5773 (0 %) | 0 / 118884 (0 %) | **nessuno buttato** |
| vid-onnx_ritardo50j5 | verso il PC | 0 % | 0 / 10662 (0 %) | 0 / 29752 (0 %) | 0 / 40414 (0 %) | **nessuno buttato** |
| vid-onnx_perdita1 | verso il server | 1 % | 256 / 26043 (0,98 %) | 10 / 806 (1,24 %) | 266 / 26849 (0,99 %) | **come impostata** |
| vid-onnx_perdita1 | verso il PC | 1 % | 24 / 2556 (0,94 %) | 131 / 14046 (0,93 %) | 155 / 16602 (0,93 %) | **come impostata** |
| vid-onnx_solo-perdita1 | verso il server | 1 % | 1028 / 102810 (1 %) | 50 / 5225 (0,96 %) | 1078 / 108035 (1 %) | **come impostata** |
| vid-onnx_solo-perdita1 | verso il PC | 1 % | 108 / 10727 (1,01 %) | 166 / 20920 (0,79 %) | 274 / 31647 (0,87 %) | **come impostata** |
| vid-onnx_perdita01 | verso il server | 0,1 % | 35 / 38627 (0,0906 %) | 0 / 949 (0 %) | 35 / 39576 (0,0884 %) | **come impostata** |
| vid-onnx_perdita01 | verso il PC | 0,1 % | 5 / 4069 (0,12 %) | 13 / 15441 (0,0842 %) | 18 / 19510 (0,0923 %) | **come impostata** |
| vid-onnx_perdita001 | verso il server | 0,01 % | 2 / 50712 (0,0039 %) | 0 / 2938 (0 %) | 2 / 53650 (0,0037 %) | **come impostata** |
| vid-onnx_perdita001 | verso il PC | 0,01 % | 2 / 5314 (0,0376 %) | 3 / 12624 (0,0238 %) | 5 / 17938 (0,0279 %) | **come impostata** |
| vid-onnx_ritardo10-perdita1 | verso il server | 1 % | 515 / 50097 (1,03 %) | 14 / 2175 (0,64 %) | 529 / 52272 (1,01 %) | **come impostata** |
| vid-onnx_ritardo10-perdita1 | verso il PC | 1 % | 52 / 5305 (0,98 %) | 119 / 13298 (0,89 %) | 171 / 18603 (0,92 %) | **come impostata** |
| vid-onnx_perdita1-leggero | verso il server | 1 % | 129 / 12485 (1,03 %) | 10 / 1295 (0,77 %) | 139 / 13780 (1,01 %) | **come impostata** |
| vid-onnx_perdita1-leggero | verso il PC | 1 % | 41 / 3531 (1,16 %) | 69 / 7193 (0,96 %) | 110 / 10724 (1,03 %) | **come impostata** |
| srt_normale | verso il server (UDP, SRT) | 0 % | 0 / 145309 (0 %) | — | 0 / 145309 (0 %) | **nessuno buttato** |
| srt_normale | verso il PC (UDP, SRT) | 0 % | 0 / 26008 (0 %) | — | 0 / 26008 (0 %) | **nessuno buttato** |
| srt_perdita001 | verso il server (UDP, SRT) | 0,01 % | 5 / 64296 (0,0078 %) | — | 5 / 64296 (0,0078 %) | **come impostata** |
| srt_perdita001 | verso il PC (UDP, SRT) | 0,01 % | 1 / 13651 (0,0073 %) | — | 1 / 13651 (0,0073 %) | **come impostata** |
| srt_perdita01 | verso il server (UDP, SRT) | 0,1 % | 62 / 64247 (0,0965 %) | — | 62 / 64247 (0,0965 %) | **come impostata** |
| srt_perdita01 | verso il PC (UDP, SRT) | 0,1 % | 12 / 13491 (0,0889 %) | — | 12 / 13491 (0,0889 %) | **come impostata** |
| srt_perdita1 | verso il server (UDP, SRT) | 1 % | 1357 / 133849 (1,01 %) | — | 1357 / 133849 (1,01 %) | **come impostata** |
| srt_perdita1 | verso il PC (UDP, SRT) | 1 % | 243 / 25461 (0,95 %) | — | 243 / 25461 (0,95 %) | **come impostata** |
| srt_ritardo10-perdita1 | verso il server (UDP, SRT) | 1 % | 636 / 64868 (0,98 %) | — | 636 / 64868 (0,98 %) | **come impostata** |
| srt_ritardo10-perdita1 | verso il PC (UDP, SRT) | 1 % | 138 / 14387 (0,96 %) | — | 138 / 14387 (0,96 %) | **come impostata** |
| srt_ritardo50j5 | verso il server (UDP, SRT) | 0 % | 0 / 140647 (0 %) | — | 0 / 140647 (0 %) | **nessuno buttato** |
| srt_ritardo50j5 | verso il PC (UDP, SRT) | 0 % | 0 / 27338 (0 %) | — | 0 / 27338 (0 %) | **nessuno buttato** |
| srt_solo-perdita1 | verso il server (UDP, SRT) | 1 % | 625 / 64365 (0,97 %) | — | 625 / 64365 (0,97 %) | **come impostata** |
| srt_solo-perdita1 | verso il PC (UDP, SRT) | 1 % | 118 / 13613 (0,87 %) | — | 118 / 13613 (0,87 %) | **come impostata** |

PING degli orologi (porta 8766, fuori da netem): non deve sparire nessun pacchetto, nemmeno negli scenari con perdita.

| Scenario | Verso | Buttati / entrati | Esito |
|---|---|---|---|
| imm-tf_normale | verso il server | 0 / 370 | **nessuno buttato** |
| imm-tf_normale | verso il PC | 0 / 186 | **nessuno buttato** |
| vid-tf_normale | verso il server | 0 / 370 | **nessuno buttato** |
| vid-tf_normale | verso il PC | 0 / 186 | **nessuno buttato** |
| imm-onnx_normale | verso il server | 0 / 370 | **nessuno buttato** |
| imm-onnx_normale | verso il PC | 0 / 186 | **nessuno buttato** |
| vid-onnx_normale | verso il server | 0 / 370 | **nessuno buttato** |
| vid-onnx_normale | verso il PC | 0 / 186 | **nessuno buttato** |
| vid-onnx-fluida_normale | verso il server | 0 / 370 | **nessuno buttato** |
| vid-onnx-fluida_normale | verso il PC | 0 / 186 | **nessuno buttato** |
| vid-onnx_ritardo10 | verso il server | 0 / 377 | **nessuno buttato** |
| vid-onnx_ritardo10 | verso il PC | 0 / 186 | **nessuno buttato** |
| vid-onnx_ritardo50j5 | verso il server | 0 / 377 | **nessuno buttato** |
| vid-onnx_ritardo50j5 | verso il PC | 0 / 186 | **nessuno buttato** |
| vid-onnx_perdita1 | verso il server | 0 / 377 | **nessuno buttato** |
| vid-onnx_perdita1 | verso il PC | 0 / 189 | **nessuno buttato** |
| vid-onnx_solo-perdita1 | verso il server | 0 / 370 | **nessuno buttato** |
| vid-onnx_solo-perdita1 | verso il PC | 0 / 186 | **nessuno buttato** |
| vid-onnx_perdita01 | verso il server | 0 / 189 | **nessuno buttato** |
| vid-onnx_perdita01 | verso il PC | 0 / 93 | **nessuno buttato** |
| vid-onnx_perdita001 | verso il server | 0 / 189 | **nessuno buttato** |
| vid-onnx_perdita001 | verso il PC | 0 / 93 | **nessuno buttato** |
| vid-onnx_ritardo10-perdita1 | verso il server | 0 / 189 | **nessuno buttato** |
| vid-onnx_ritardo10-perdita1 | verso il PC | 0 / 93 | **nessuno buttato** |
| vid-onnx_perdita1-leggero | verso il server | 0 / 189 | **nessuno buttato** |
| vid-onnx_perdita1-leggero | verso il PC | 0 / 93 | **nessuno buttato** |
| srt_normale | verso il server | 0 / 378 | **nessuno buttato** |
| srt_normale | verso il PC | 0 / 195 | **nessuno buttato** |
| srt_perdita001 | verso il server | 0 / 188 | **nessuno buttato** |
| srt_perdita001 | verso il PC | 0 / 96 | **nessuno buttato** |
| srt_perdita01 | verso il server | 0 / 189 | **nessuno buttato** |
| srt_perdita01 | verso il PC | 0 / 98 | **nessuno buttato** |
| srt_perdita1 | verso il server | 0 / 377 | **nessuno buttato** |
| srt_perdita1 | verso il PC | 0 / 194 | **nessuno buttato** |
| srt_ritardo10-perdita1 | verso il server | 0 / 188 | **nessuno buttato** |
| srt_ritardo10-perdita1 | verso il PC | 0 / 96 | **nessuno buttato** |
| srt_ritardo50j5 | verso il server | 0 / 378 | **nessuno buttato** |
| srt_ritardo50j5 | verso il PC | 0 / 195 | **nessuno buttato** |
| srt_solo-perdita1 | verso il server | 0 / 188 | **nessuno buttato** |
| srt_solo-perdita1 | verso il PC | 0 / 96 | **nessuno buttato** |

Quanto ci mette un pacchetto ad attraversare il GW (mediana, ms; con netem dentro c'è il ritardo). I pacchetti piccoli (ACK) dicono quanto costa il GW da solo nei due versi; quelli con dati verso il server sono i pezzi dei FRAME, che arrivano a raffica e si mettono in fila.

| Scenario | Verso il server: con dati / ACK | Verso il PC: con dati / ACK |
|---|---|---|
| imm-tf_normale | 0,049 / 0,033 | 0,032 / 0,036 |
| vid-tf_normale | 0,050 / 0,033 | 0,033 / 0,036 |
| imm-onnx_normale | 0,050 / 0,033 | 0,033 / 0,034 |
| vid-onnx_normale | 0,048 / 0,033 | 0,033 / 0,034 |
| vid-onnx-fluida_normale | 0,048 / 0,033 | 0,032 / 0,033 |
| vid-onnx_ritardo10 | 10,07 / 10,08 | 10,08 / 10,06 |
| vid-onnx_ritardo50j5 | 57,48 / 50,49 | 50,77 / 52,87 |
| vid-onnx_perdita1 | 53,37 / 51,42 | 51,22 / 51,31 |
| vid-onnx_solo-perdita1 | 0,081 / 0,037 | 0,037 / 0,040 |
| vid-onnx_perdita01 | 55,19 / 51,69 | 51,85 / 52,39 |
| vid-onnx_perdita001 | 57,24 / 50,51 | 50,79 / 52,54 |
| vid-onnx_ritardo10-perdita1 | 10,10 / 10,08 | 10,08 / 10,08 |
| vid-onnx_perdita1-leggero | 53,03 / 51,38 | 51,21 / 51,57 |
| srt_normale | 0,045 / — | 0,031 / — |
| srt_perdita001 | 57,22 / — | 51,41 / — |
| srt_perdita01 | 57,03 / — | 51,43 / — |
| srt_perdita1 | 57,30 / — | 51,38 / — |
| srt_ritardo10-perdita1 | 10,07 / — | 10,08 / — |
| srt_ritardo50j5 | 57,34 / — | 51,35 / — |
| srt_solo-perdita1 | 0,061 / — | 0,036 / — |

### Cosa fa TCP con la perdita

A ogni pacchetto perso TCP lo rimanda e dimezza la quantità di dati che può avere in viaggio; poi la fa ricrescere un po' a ogni giro. Con perdita e RTT lunghi resta piccola: TCP porta al massimo circa MSS / RTT × 1,22 / √perdita (formula di Mathis, stima di ordine di grandezza; MSS = 1460 byte, RTT = rete + GW senza netem + i ritardi di netem, perdita verso il server). Se il video chiede di più, le immagini aspettano nel PC (cresce il giro PC ↔ GW e l'attesa prima di t1) e il PC ne butta una parte.

| Scenario | RTT senza code (ms) | Perdita | Massimo di TCP (Mbit/s) | Video offerto (Mbit/s) | Spedito (Mbit/s) | Ci sta? | Esito del controllo |
|---|---|---|---|---|---|---|---|
| vid-onnx_perdita1 | 102,20 | 1 % | 1,40 | 6,82 | 1,67 | **no** | TCP non regge: le immagini si accodano nel PC |
| vid-onnx_solo-perdita1 | 2,20 | 1 % | 65,02 | 6,49 | 6,48 | sì | OK, da controllare |
| vid-onnx_perdita01 | 102,20 | 0,1 % | 4,43 | 6,52 | 5,00 | **no** | TCP non regge: le immagini si accodano nel PC |
| vid-onnx_perdita001 | 102,20 | 0,01 % | 14,00 | 6,48 | 6,47 | sì | OK |
| vid-onnx_ritardo10-perdita1 | 22,20 | 1 % | 6,44 | 6,48 | 6,39 | **no** | TCP non regge: le immagini si accodano nel PC |
| vid-onnx_perdita1-leggero | 102,20 | 1 % | 1,40 | 2,43 | 1,59 | **no** | TCP non regge: le immagini si accodano nel PC |
| srt_perdita001 | 102,20 | 0,01 % | 14,00 | 6,45 | 6,45 | sì | — |
| srt_perdita01 | 102,20 | 0,1 % | 4,43 | 6,51 | 6,51 | **no** | — |
| srt_perdita1 | 102,20 | 1 % | 1,40 | 6,76 | 6,76 | **no** | — |
| srt_ritardo10-perdita1 | 22,20 | 1 % | 6,44 | 6,43 | 6,43 | sì | — |
| srt_solo-perdita1 | 2,20 | 1 % | 65,02 | 6,32 | 6,32 | sì | — |

- **vid-onnx_perdita1**: **TCP non regge: le immagini si accodano nel PC**: il giro PC ↔ GW è cresciuto di 770 ms e netem ha buttato quanto impostato: le immagini aspettano nel PC che TCP rimandi i pacchetti persi.
- **vid-onnx_solo-perdita1**: TCP regge: il giro PC ↔ GW non è cresciuto oltre la tolleranza.
- **vid-onnx_perdita01**: **TCP non regge: le immagini si accodano nel PC**: il giro PC ↔ GW è cresciuto di 328 ms e netem ha buttato quanto impostato: le immagini aspettano nel PC che TCP rimandi i pacchetti persi.
- **vid-onnx_perdita001**: TCP regge: il giro PC ↔ GW non è cresciuto oltre la tolleranza.
- **vid-onnx_ritardo10-perdita1**: **TCP non regge: le immagini si accodano nel PC**: il giro PC ↔ GW è cresciuto di 56 ms e netem ha buttato quanto impostato: le immagini aspettano nel PC che TCP rimandi i pacchetti persi.
- **vid-onnx_perdita1-leggero**: **TCP non regge: le immagini si accodano nel PC**: il giro PC ↔ GW è cresciuto di 461 ms e netem ha buttato quanto impostato: le immagini aspettano nel PC che TCP rimandi i pacchetti persi.
- **srt_perdita001**: il giro PC ↔ GW non si confronta (manca lo scenario di riferimento o i dati).
- **srt_perdita01**: il giro PC ↔ GW non si confronta (manca lo scenario di riferimento o i dati).
- **srt_perdita1**: il giro PC ↔ GW non si confronta (manca lo scenario di riferimento o i dati).
- **srt_ritardo10-perdita1**: il giro PC ↔ GW non si confronta (manca lo scenario di riferimento o i dati).
- **srt_solo-perdita1**: il giro PC ↔ GW non si confronta (manca lo scenario di riferimento o i dati).

### Dalla cattura dell'immagine, non solo da t1

Con la perdita le immagini aspettano anche **prima di t1**, nella coda di invio del PC: il ritardo vero visto dal paziente parte dalla cattura. Mediana (95° percentile) in ms, orologio del PC.

| Scenario | cattura → t1 (attesa nel PC) | t1 → t11 | cattura → MANO al PC (t11) | cattura → mano applicata nel visore (stima) |
|---|---|---|---|---|
| imm-tf_normale | 1,55 (2,81) | 31,16 (33,86) | 32,90 (35,64) | 42,03 (52,52) |
| vid-tf_normale | 1,51 (2,88) | 13,74 (15,84) | 15,41 (17,80) | 24,83 (35,10) |
| imm-onnx_normale | 1,59 (2,73) | 25,35 (30,05) | 27,05 (31,88) | 36,75 (47,73) |
| vid-onnx_normale | 1,55 (2,73) | 13,74 (17,23) | 15,38 (18,93) | 25,32 (35,81) |
| vid-onnx-fluida_normale | 1,54 (2,71) | 13,70 (15,00) | 15,29 (17,45) | 66,03 (76,56) |
| vid-onnx_ritardo10 | 1,57 (2,99) | 33,99 (35,80) | 35,73 (38,02) | 46,11 (55,09) |
| vid-onnx_ritardo50j5 | 1,58 (2,75) | 123,40 (133,57) | 125,07 (135,41) | 134,66 (148,44) |
| vid-onnx_perdita1 | 33,57 (64,47) | 904,11 (2105,37) | 934,33 (2143,72) | 942,19 (2147,78) |
| vid-onnx_solo-perdita1 | 1,50 (2,61) | 14,82 (29,18) | 16,42 (30,83) | 25,82 (40,91) |
| vid-onnx_perdita01 | 22,55 (62,39) | 455,89 (672,90) | 484,87 (710,96) | 494,90 (723,92) |
| vid-onnx_perdita001 | 1,45 (2,56) | 123,09 (133,65) | 124,81 (135,65) | 133,98 (148,95) |
| vid-onnx_ritardo10-perdita1 | 1,56 (39,58) | 96,30 (194,04) | 98,25 (216,14) | 105,16 (224,63) |
| vid-onnx_perdita1-leggero | 1,59 (60,17) | 639,77 (1003,78) | 654,57 (1013,60) | 650,80 (1007,22) |
| srt_normale | 1,43 (2,64) | 69,95 (81,97) | 71,43 (83,38) | 81,01 (95,73) |
| srt_perdita001 | 1,44 (2,41) | 422,99 (435,54) | 424,77 (437,30) | 433,61 (449,31) |
| srt_perdita01 | 1,39 (2,22) | 415,17 (427,05) | 416,69 (428,62) | 426,71 (441,20) |
| srt_perdita1 | 1,46 (2,69) | 397,84 (434,03) | 399,38 (435,50) | 407,30 (424,31) |
| srt_ritardo10-perdita1 | 1,46 (2,62) | 130,11 (141,88) | 131,68 (143,60) | 141,97 (157,81) |
| srt_ritardo50j5 | 1,48 (2,53) | 415,36 (427,48) | 416,86 (429,02) | 426,89 (441,74) |
| srt_solo-perdita1 | 1,43 (2,39) | 69,76 (81,74) | 71,29 (83,24) | 80,77 (95,64) |

Attesa prima di t1 molto più lunga che in vid-onnx_normale (1,55 ms): vid-onnx_perdita1 33,57 ms; vid-onnx_perdita01 22,55 ms.

## 6. Jitter

Quanto cambia ogni tempo da un frame al successivo: |differenza| tra frame consecutivi, media (95° percentile) in ms, da `riepilogo.md` della giornata. I tratti in un solo verso valgono anche senza orologi sincronizzati (lo scarto costante si cancella).

| Jitter | imm-tf_normale | vid-tf_normale | imm-onnx_normale | vid-onnx_normale | vid-onnx-fluida_normale | vid-onnx_ritardo10 | vid-onnx_ritardo50j5 | vid-onnx_perdita1 | vid-onnx_solo-perdita1 | vid-onnx_perdita01 | vid-onnx_perdita001 | vid-onnx_ritardo10-perdita1 | vid-onnx_perdita1-leggero |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| verso il server: PC → gateway (t2 − t1) | 0,096 (0,243) | 0,097 (0,252) | 0,095 (0,243) | 0,106 (0,259) | 0,105 (0,261) | 0,126 (0,318) | 0,259 (0,285) | 133,16 (221,72) | 0,994 (2,12) | 33,49 (79,95) | 0,195 (0,213) | 12,86 (41,82) | 35,71 (88,77) |
| gateway, andata FRAME (t3 − t2) | 0,030 (0,080) | 0,040 (0,098) | 0,029 (0,076) | 0,031 (0,068) | 0,022 (0,063) | 0,051 (0,155) | 2,86 (7,21) | 27,32 (116,94) | 2,56 (16,23) | 7,98 (15,10) | 3,14 (7,45) | 7,16 (36,11) | 18,56 (109,44) |
| verso il server: gateway → server (t4 − t3) | 0,104 (0,469) | 0,168 (0,426) | 0,241 (0,371) | 0,235 (0,329) | 0,221 (0,331) | 0,228 (0,354) | 0,249 (0,371) | 9,08 (47,64) | 0,220 (0,390) | 6,01 (29,64) | 0,286 (0,368) | 1,89 (14,12) | 55,93 (160,89) |
| server, MANO (t5 − t4) | 1,23 (3,02) | 0,593 (1,65) | 0,888 (4,17) | 0,578 (2,37) | 0,493 (1,32) | 0,531 (1,80) | 0,620 (2,21) | 2,17 (12,57) | 0,932 (3,66) | 2,79 (12,50) | 0,565 (1,29) | 1,16 (6,93) | 10,56 (24,48) |
| verso il paziente: server → gateway (t7 − t5) | 0,022 (0,072) | 0,020 (0,060) | 0,019 (0,058) | 0,020 (0,063) | 0,020 (0,064) | 0,020 (0,065) | 0,023 (0,071) | 0,023 (0,064) | 0,020 (0,062) | 0,024 (0,074) | 0,023 (0,067) | 0,025 (0,077) | 0,024 (0,070) |
| gateway, ritorno MANO (t9 − t7) | 0,003 (0,015) | 0,003 (0,014) | 0,003 (0,014) | 0,003 (0,013) | 0,004 (0,013) | 0,015 (0,041) | 5,19 (12,58) | 8,85 (13,37) | 0,133 (0,018) | 5,05 (11,85) | 5,35 (12,69) | 0,982 (0,055) | 9,09 (13,71) |
| verso il paziente: gateway → PC (t11 − t9) | 0,219 (0,531) | 0,130 (0,337) | 0,135 (0,346) | 0,138 (0,339) | 0,127 (0,318) | 0,196 (0,527) | 0,165 (0,441) | 3,61 (0,597) | 0,162 (0,366) | 0,885 (1,39) | 0,595 (0,800) | 1,23 (6,73) | 5,60 (20,45) |
| totale MANO (t11 − t1) | 1,32 (3,23) | 0,660 (1,76) | 1,04 (4,86) | 0,777 (2,98) | 0,665 (1,94) | 0,732 (2,52) | 6,27 (15,48) | 134,32 (244,77) | 3,65 (18,47) | 35,33 (83,92) | 6,55 (15,85) | 15,53 (45,74) | 51,81 (194,44) |
| totale GIUDIZIO (t12 − t1) | 1,44 (3,55) | 1,13 (2,93) | 1,15 (5,08) | 0,899 (3,54) | 0,734 (2,34) | 0,827 (2,89) | 5,96 (14,47) | 146,00 (293,37) | 4,34 (21,98) | 40,75 (94,06) | 6,25 (14,71) | 16,65 (50,33) | 70,21 (213,13) |

### Jitter come in RFC 3550 (RTP)

Le differenze sono le stesse della tabella sopra (D = differenza tra i tempi di due messaggi vicini). Cambia come si fa la media:

- **|D| medio** (sopra, IPDV di RFC 3393): la media semplice, ogni coppia di messaggi conta uguale;
- **J di RFC 3550**: una media che "dimentica". A ogni messaggio J fa 1/16 della strada verso la nuova |D|: J = J + (|D| − J) / 16. Quindi J segue soprattutto gli ultimi ~16 messaggi (mezzo secondo a 30 img/s): è il numero che un ricevitore RTP mette nei suoi rapporti.

Per ogni prova: **J medio** = la media di J lungo la prova (per una prova stabile è circa |D| medio), **J finale** = J a fine prova. Se J finale è lontano da J medio, il jitter è cambiato durante la prova. Qui sotto la media delle prove di ogni scenario: J medio (J finale), in ms.

| Jitter RFC 3550 | imm-tf_normale | vid-tf_normale | imm-onnx_normale | vid-onnx_normale | vid-onnx-fluida_normale | vid-onnx_ritardo10 | vid-onnx_ritardo50j5 | vid-onnx_perdita1 | vid-onnx_solo-perdita1 | vid-onnx_perdita01 | vid-onnx_perdita001 | vid-onnx_ritardo10-perdita1 | vid-onnx_perdita1-leggero |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| verso il server: PC → gateway (t2 − t1) | 0,095 (0,124) | 0,097 (0,090) | 0,095 (0,075) | 0,106 (0,103) | 0,104 (0,092) | 0,126 (0,120) | 0,258 (0,126) | 128,82 (109,84) | 0,992 (0,472) | 33,21 (30,41) | 0,195 (0,077) | 12,80 (10,52) | 35,22 (47,84) |
| gateway, andata FRAME (t3 − t2) | 0,029 (0,022) | 0,040 (0,036) | 0,028 (0,069) | 0,030 (0,123) | 0,022 (0,032) | 0,051 (0,075) | 2,85 (2,48) | 26,31 (24,48) | 2,53 (4,56) | 7,94 (4,41) | 3,12 (3,21) | 7,09 (12,86) | 18,32 (23,14) |
| verso il server: gateway → server (t4 − t3) | 0,104 (0,096) | 0,167 (0,204) | 0,240 (0,141) | 0,234 (0,160) | 0,219 (0,355) | 0,228 (0,158) | 0,248 (0,167) | 8,55 (8,45) | 0,219 (0,165) | 5,96 (5,92) | 0,285 (0,140) | 1,89 (0,460) | 55,22 (70,22) |
| server, MANO (t5 − t4) | 1,23 (1,20) | 0,591 (0,369) | 0,885 (0,474) | 0,576 (0,397) | 0,489 (0,679) | 0,529 (0,369) | 0,617 (0,522) | 2,03 (2,28) | 0,926 (0,988) | 2,75 (4,56) | 0,563 (0,389) | 1,16 (0,812) | 10,46 (9,77) |
| verso il paziente: server → gateway (t7 − t5) | 0,022 (0,017) | 0,020 (0,017) | 0,019 (0,016) | 0,020 (0,019) | 0,021 (0,023) | 0,020 (0,022) | 0,024 (0,015) | 0,022 (0,023) | 0,020 (0,017) | 0,024 (0,026) | 0,023 (0,025) | 0,025 (0,025) | 0,024 (0,021) |
| gateway, ritorno MANO (t9 − t7) | 0,003 (0,001) | 0,003 (0,004) | 0,003 (0,003) | 0,004 (0,004) | 0,004 (0,005) | 0,014 (0,017) | 5,16 (4,45) | 8,22 (14,43) | 0,134 (0,009) | 5,01 (4,59) | 5,32 (4,64) | 0,978 (0,686) | 9,02 (6,13) |
| verso il paziente: gateway → PC (t11 − t9) | 0,217 (0,212) | 0,130 (0,104) | 0,135 (0,116) | 0,137 (0,136) | 0,126 (0,150) | 0,195 (0,185) | 0,164 (0,141) | 3,28 (5,83) | 0,161 (0,133) | 0,837 (5,25) | 0,594 (0,105) | 1,23 (0,575) | 5,59 (0,839) |
| totale MANO (t11 − t1) | 1,31 (1,27) | 0,657 (0,431) | 1,03 (0,543) | 0,774 (0,536) | 0,659 (1,02) | 0,730 (0,500) | 6,24 (5,86) | 129,46 (120,52) | 3,62 (4,89) | 35,02 (33,81) | 6,52 (5,16) | 15,45 (14,14) | 51,20 (59,73) |
| totale GIUDIZIO (t12 − t1) | 1,43 (1,32) | 1,12 (0,808) | 1,14 (0,613) | 0,896 (0,595) | 0,728 (1,09) | 0,824 (0,562) | 5,92 (6,27) | 142,63 (132,12) | 4,31 (5,10) | 40,47 (37,95) | 6,22 (5,74) | 16,57 (14,45) | 69,51 (79,65) |

## 7. Orologi del PC paziente e del server

Da `controllo_orologi.py`, con i PING dell'app (una volta al secondo). Dal 04/11 i PING viaggiano su una connessione a parte, fuori da netem, e l'incertezza non deve crescere con netem. Prima viaggiavano con le immagini: con netem ci mettevano di più e l'incertezza cresceva almeno quanto il ritardo (lì "non si può dire" era normale, contava lo scenario senza netem). I tempi del report sono quasi tutti presi con un orologio solo (sezione 9).

| Prova | Scenario | Scarto server − PC (ms) | Incertezza (ms) | Deriva (µs/s) | Giudizio |
|---|---|---|---|---|---|
| imm-tf_normale_01 | imm-tf_normale | -1,60 | 0,811 | 30,87 | non si può dire: scarto -1,604 ± 0,811 ms (da -2,644 a 0,135 ms durante la prova), incertezza troppo grande (PING lenti, o andata e ritorno molto diversi). Valgono solo la metà del giro e i tempi a un orologio. ATTENZIONE: gli orologi si allontanano di 30,9 µs al secondo (3,7 ms in 2 minuti): NTP non li tiene ancora insieme |
| imm-tf_normale_02 | imm-tf_normale | -1,65 | 0,778 | -7,69 | non si può dire: scarto -1,654 ± 0,778 ms, incertezza troppo grande (PING lenti, o andata e ritorno molto diversi). Valgono solo la metà del giro e i tempi a un orologio |
| vid-tf_normale_01 | vid-tf_normale | -1,26 | 0,783 | -4,61 | non si può dire: scarto -1,26 ± 0,783 ms, incertezza troppo grande (PING lenti, o andata e ritorno molto diversi). Valgono solo la metà del giro e i tempi a un orologio |
| vid-tf_normale_02 | vid-tf_normale | -0,335 | 0,790 | -4,32 | d'accordo entro 2 ms (al massimo 1,19 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| imm-onnx_normale_01 | imm-onnx_normale | -0,788 | 0,868 | 0,820 | d'accordo entro 2 ms (al massimo 1,67 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| imm-onnx_normale_02 | imm-onnx_normale | -0,682 | 0,858 | 4,19 | d'accordo entro 2 ms (al massimo 1,72 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_normale_01 | vid-onnx_normale | -0,011 | 0,798 | 6,12 | d'accordo entro 2 ms (al massimo 1,12 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_normale_02 | vid-onnx_normale | 0,091 | 0,819 | 1,43 | d'accordo entro 2 ms (al massimo 0,97 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx-fluida_normale_01 | vid-onnx-fluida_normale | -0,069 | 0,836 | 3,32 | d'accordo entro 2 ms (al massimo 1,03 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx-fluida_normale_02 | vid-onnx-fluida_normale | 0,033 | 0,829 | 1,24 | d'accordo entro 2 ms (al massimo 0,96 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_ritardo10_01 | vid-onnx_ritardo10 | -0,014 | 0,751 | -1,47 | d'accordo entro 2 ms (al massimo 0,88 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_ritardo10_02 | vid-onnx_ritardo10 | -0,084 | 0,732 | 1,42 | d'accordo entro 2 ms (al massimo 0,86 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_ritardo50j5_01 | vid-onnx_ritardo50j5 | -0,034 | 0,751 | -2,28 | d'accordo entro 2 ms (al massimo 0,91 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_ritardo50j5_02 | vid-onnx_ritardo50j5 | 0,009 | 0,757 | -1,03 | d'accordo entro 2 ms (al massimo 0,81 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_perdita1_01 | vid-onnx_perdita1 | 0,089 | 0,723 | 0,400 | d'accordo entro 2 ms (al massimo 0,81 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_perdita1_02 | vid-onnx_perdita1 | 0,097 | 0,792 | -0,730 | d'accordo entro 2 ms (al massimo 0,89 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_solo-perdita1_01 | vid-onnx_solo-perdita1 | 0,163 | 0,760 | -2,45 | d'accordo entro 2 ms (al massimo 1,03 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_solo-perdita1_02 | vid-onnx_solo-perdita1 | 0,043 | 0,761 | -0,780 | d'accordo entro 2 ms (al massimo 0,81 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_perdita01_01 | vid-onnx_perdita01 | 0,015 | 0,770 | -0,040 | d'accordo entro 2 ms (al massimo 0,78 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_perdita001_01 | vid-onnx_perdita001 | 0,290 | 0,800 | -7,45 | d'accordo entro 2 ms (al massimo 1,3 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_ritardo10-perdita1_01 | vid-onnx_ritardo10-perdita1 | 0,208 | 0,789 | -0,920 | d'accordo entro 2 ms (al massimo 1,03 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |
| vid-onnx_perdita1-leggero_01 | vid-onnx_perdita1-leggero | -0,225 | 0,870 | -0,010 | d'accordo entro 2 ms (al massimo 1,09 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro |

## 8. Da controllare

- controllo netem, scenario vid-onnx_solo-perdita1: rete + gateway: (t11 − t1) − (t5 − t4) cresciuto di 1.062 ms invece di circa 0 ms
- imm-tf_normale_01: orologi: non si può dire: scarto -1,604 ± 0,811 ms (da -2,644 a 0,135 ms durante la prova), incertezza troppo grande (PING lenti, o andata e ritorno molto diversi). Valgono solo la metà del giro e i tempi a un orologio. ATTENZIONE: gli orologi si allontanano di 30,9 µs al secondo (3,7 ms in 2 minuti): NTP non li tiene ancora insieme

## 9. Note di metodo

- **Esatti e stime.** Esatto = inizio e fine presi dallo stesso orologio: dentro il gateway (t3 − t2, t9 − t7, orologio del GW), dentro il server (t5 − t4), i totali t11 − t1 e t12 − t1 e i tempi dalla cattura (orologio del PC) e i giri di andata e ritorno. I tratti in un solo verso tra due macchine (tabella completa e barre impilate) sono stime: metà del giro.
- **Dove si vede netem.** Il ritardo sta dentro l'attraversamento del gateway, quindi i giri "PC ↔ gateway" e "gateway ↔ server" (che lo escludono) non crescono; crescono t2 → t3, t7 → t9, rete + gateway, t1 → t11 e t1 → t12. "Rete + gateway" = (t11 − t1) − (t5 − t4), frame per frame, è l'RTT che stampa lo ZBOOK ("rete PC-server andata+ritorno").
- **Jitter e perdita.** Con il jitter netem non riordina i pacchetti (`rate 10gbit`): la mediana di un FRAME (t2 → t3, rete + gateway) viene sopra il ritardo impostato, di circa 1-2 volte il jitter. Con la perdita TCP rimanda i pacchetti persi e rallenta l'invio: se la rete non basta più per il video, le immagini si accodano già nel PC (cresce il giro PC ↔ gateway, e anche l'attesa prima di t1) e il ritardo arriva a centinaia di ms. Il report lo riconosce («TCP non regge», sezione 5) contando dalle catture i pacchetti buttati da netem.
- **Il netem di altro utente e il filtro.** `02G-netem-vr.sh` usa la stessa coda `30: parent 1:3` del nostro: li distingue solo il filtro di tc, che `stato_gateway.txt` contiene dal 04/11 (prima no: per quelle catture il report non può distinguerli). Dal 04/11 `02G-netem-plp.sh` manda in netem solo la connessione TCP dell'app (porta 8765) e dal 05/11 anche il video su SRT (UDP 8767): due filtri u32 per scheda. `gw_netem.sh` e `02G-netem-plp.sh` si rifiutano di partire sopra un netem che non è il nostro.
- **Validità.** Una prova vale se il PC ha finito per durata, tcpdump non ha perso pacchetti, netem non è cambiato durante la prova e la cattura contiene quasi tutti i FRAME: dettagli in `riepilogo.md`.
- **Visore.** "Applicata" = quando il visore mette la mano nella scena, non quando l'occhio la vede: disegno e schermo aggiungono almeno un fotogramma (16,7 ms a 60 Hz), non misurato. In modo DIRETTA la mano si applica appena arriva; in FLUIDA passa da un buffer (circa 36–50 ms in più).

## 10. File

- [riepilogo della giornata](giornata_20261105_183936/riepilogo.md): prove, validità, misure e jitter per scenario
- [tabella dei risultati](giornata_20261105_183936/tabella_risultati.md): da t1 a t12, per scenario
- `giornata_20261105_183936/`: i risultati completi di ogni prova (CSV per frame)
- `report_netem.json`: tutti i numeri di questo report
- `report_netem_20261105.pdf`: questo report in PDF, con le immagini e la tabella completa in appendice
- `schema_punti_misura.png`
- `grafico_latenza_percepita.png`
- `grafico_barre_tempi.png`
- `grafico_barre_impilate.png`
- `grafico_server.png`
- `grafico_controllo_netem.png`

Catture: `C:\Users\user\Desktop\PLP-XR\GATEWAY\catture`  
PC paziente: `..\temp\zbook_20261105_misure`

## Appendici

In fondo al PDF, ognuna su una pagina nuova:

- [il jitter di netem](appendice_jitter_netem.md)
