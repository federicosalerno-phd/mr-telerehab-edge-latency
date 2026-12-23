# Appendice: le statistiche dei ponti SRT

Ogni prova SRT ha due ponti: quello del PC paziente manda il video e riceve MANO e GIUDIZIO, quello del server fa il contrario. È una sola sessione SRT, aperta dal ponte del PC paziente: andata e ritorno viaggiano sulla stessa sessione. SRT viaggia su UDP 1234. Prima di collegarsi il ponte del PC paziente misura l'RTT con tre collegamenti di prova e sceglie il buffer del video: 2,5 × RTT, almeno 20 ms. Il buffer del ritorno è 20 ms. Quando c'è il GW, le sue catture vedono solo pacchetti UDP; qui c'è quello che SRT ne ha fatto.

- **mandati**: i pacchetti diversi mandati, senza contare i rinvii (le percentuali sono su questi);
- **mancanti**: i pacchetti che chi riceve ha visto mancare (persi in rete, o buttati da netem) e ha richiesto;
- **rinvii**: quante volte chi invia ha rimandato un pacchetto. Chi riceve ripete la richiesta finché il pacchetto non arriva, quindi lo stesso pacchetto può essere rimandato più di una volta;
- **rinvii per mancante**: rinvii / mancanti, cioè quante volte in media è stato rimandato ogni pacchetto mancante.

SRT qui non butta mai un pacchetto (TLPKTDROP spento: dentro c'è un flusso TCP, un buco lo romperebbe). Un pacchetto che arriva dopo la scadenza del buffer ferma il flusso finché arriva: non si conta qui, si vede nei tempi dell'app, come una coda (p95) più lunga.

## Video (PC paziente → server)

| Prova | RTT misurato (ms) | Buffer (ms) | Pacchetti mandati | Mancanti | Rinvii | Rinvii per mancante |
|---|---|---|---|---|---|---|
| srt_normale_01 | 2,8 | 20 | 70 724 | 0 (0 %) | 0 (0 %) | — |
| srt_normale_02 | 2,2 | 20 | 68 470 | 0 (0 %) | 0 (0 %) | — |
| srt_p02-r5_01 | 12,8 | 32 | 73 899 | 0 (0 %) | 0 (0 %) | — |
| srt_p02-r5_02 | 13,1 | 33 | 76 275 | 0 (0 %) | 0 (0 %) | — |
| srt_p03-r10_01 | 23,5 | 59 | 78 048 | 0 (0 %) | 0 (0 %) | — |
| srt_p03-r10_02 | 23,5 | 59 | 74 227 | 0 (0 %) | 0 (0 %) | — |
| srt_p04-r25_01 | 53,8 | 134 | 73 665 | 0 (0 %) | 0 (0 %) | — |
| srt_p04-r25_02 | 53,5 | 134 | 72 717 | 0 (0 %) | 0 (0 %) | — |
| srt_p05-r50_01 | 102,8 | 257 | 72 339 | 0 (0 %) | 0 (0 %) | — |
| srt_p05-r50_02 | 103,0 | 258 | 73 441 | 0 (0 %) | 0 (0 %) | — |
| srt_p06-r25j5_01 | 50,8 | 127 | 71 708 | 0 (0 %) | 0 (0 %) | — |
| srt_p06-r25j5_02 | 60,8 | 152 | 74 302 | 0 (0 %) | 0 (0 %) | — |
| srt_p07-r25j10_01 | 63,9 | 160 | 73 612 | 0 (0 %) | 0 (0 %) | — |
| srt_p07-r25j10_02 | 49,7 | 124 | 74 230 | 0 (0 %) | 0 (0 %) | — |
| srt_p08-r25j20_01 | 72,5 | 181 | 74 944 | 0 (0 %) | 0 (0 %) | — |
| srt_p08-r25j20_02 | 80,6 | 201 | 73 597 | 0 (0 %) | 0 (0 %) | — |
| srt_p09-r25p01_01 | 53,8 | 135 | 67 444 | 70 (0,1 %) | 140 (0,21 %) | 2,0 |
| srt_p09-r25p01_02 | 53,8 | 134 | 64 729 | 69 (0,11 %) | 136 (0,21 %) | 2,0 |
| srt_p10-r25p05_01 | 53,4 | 133 | 67 886 | 336 (0,49 %) | 670 (0,99 %) | 2,0 |
| srt_p10-r25p05_02 | 53,3 | 133 | 67 876 | 326 (0,48 %) | 657 (0,97 %) | 2,0 |
| srt_p11-r25p1_01 | 53,4 | 133 | 68 558 | 691 (1,01 %) | 1 385 (2,02 %) | 2,0 |
| srt_p11-r25p1_02 | 53,4 | 133 | 68 710 | 687 (1 %) | 1 373 (2 %) | 2,0 |
| srt_p12-r25p2_01 | 52,7 | 132 | 67 667 | 1 383 (2,04 %) | 2 816 (4,16 %) | 2,0 |
| srt_p12-r25p2_02 | 53,2 | 133 | 65 509 | 1 282 (1,96 %) | 2 606 (3,98 %) | 2,0 |
| srt_p13-r25ge1_01 | 53,6 | 134 | 65 376 | 1 543 (2,36 %) | 3 197 (4,89 %) | 2,1 |
| srt_p13-r25ge1_02 | 53,7 | 134 | 66 015 | 1 440 (2,18 %) | 2 996 (4,54 %) | 2,1 |
| srt_p14-r25ge2_01 | 53,8 | 135 | 64 682 | 4 111 (6,36 %) | 8 845 (13,67 %) | 2,2 |
| srt_p14-r25ge2_02 | 53,4 | 134 | 63 788 | 4 158 (6,52 %) | 8 820 (13,83 %) | 2,1 |
| srt_p15-r25b20_01 | 53,3 | 133 | 66 861 | 0 (0 %) | 0 (0 %) | — |
| srt_p15-r25b20_02 | 53,9 | 135 | 67 132 | 0 (0 %) | 0 (0 %) | — |
| srt_p16-r25b10_01 | 53,6 | 134 | 67 513 | 0 (0 %) | 0 (0 %) | — |
| srt_p16-r25b10_02 | 54,0 | 135 | 67 146 | 0 (0 %) | 0 (0 %) | — |
| srt_p17-r25b8_01 | 53,5 | 134 | 63 259 | 38 345 (60,62 %) | 804 318 (1271,47 %) | 21,0 |
| srt_p17-r25b8_02 | 53,9 | 135 | 62 949 | 37 704 (59,9 %) | 794 314 (1261,84 %) | 21,1 |
| srt_p18-r25j10p1_01 | 61,8 | 155 | 70 774 | 711 (1 %) | 1 490 (2,11 %) | 2,1 |
| srt_p18-r25j10p1_02 | 47,1 | 118 | 73 033 | 669 (0,92 %) | 1 408 (1,93 %) | 2,1 |

## Ritorno (server → PC paziente: MANO e GIUDIZIO)

| Prova | Buffer (ms) | Pacchetti mandati | Mancanti | Rinvii | Rinvii per mancante |
|---|---|---|---|---|---|
| srt_normale_01 | 20 | 5 331 | 0 (0 %) | 0 (0 %) | — |
| srt_normale_02 | 20 | 5 329 | 0 (0 %) | 0 (0 %) | — |
| srt_p02-r5_01 | 20 | 5 335 | 0 (0 %) | 0 (0 %) | — |
| srt_p02-r5_02 | 20 | 5 335 | 0 (0 %) | 0 (0 %) | — |
| srt_p03-r10_01 | 20 | 5 343 | 0 (0 %) | 0 (0 %) | — |
| srt_p03-r10_02 | 20 | 5 345 | 0 (0 %) | 0 (0 %) | — |
| srt_p04-r25_01 | 20 | 5 345 | 0 (0 %) | 0 (0 %) | — |
| srt_p04-r25_02 | 20 | 5 343 | 0 (0 %) | 0 (0 %) | — |
| srt_p05-r50_01 | 20 | 5 343 | 0 (0 %) | 0 (0 %) | — |
| srt_p05-r50_02 | 20 | 5 343 | 0 (0 %) | 0 (0 %) | — |
| srt_p06-r25j5_01 | 20 | 5 343 | 0 (0 %) | 0 (0 %) | — |
| srt_p06-r25j5_02 | 20 | 5 345 | 0 (0 %) | 0 (0 %) | — |
| srt_p07-r25j10_01 | 20 | 5 345 | 0 (0 %) | 0 (0 %) | — |
| srt_p07-r25j10_02 | 20 | 5 345 | 0 (0 %) | 0 (0 %) | — |
| srt_p08-r25j20_01 | 20 | 5 345 | 0 (0 %) | 0 (0 %) | — |
| srt_p08-r25j20_02 | 20 | 5 345 | 0 (0 %) | 0 (0 %) | — |
| srt_p09-r25p01_01 | 20 | 5 345 | 5 (0,0935 %) | 10 (0,19 %) | 2,0 |
| srt_p09-r25p01_02 | 20 | 5 345 | 7 (0,13 %) | 13 (0,24 %) | 1,9 |
| srt_p10-r25p05_01 | 20 | 5 343 | 27 (0,51 %) | 55 (1,03 %) | 2,0 |
| srt_p10-r25p05_02 | 20 | 5 347 | 34 (0,64 %) | 76 (1,42 %) | 2,2 |
| srt_p11-r25p1_01 | 20 | 5 343 | 57 (1,07 %) | 118 (2,21 %) | 2,1 |
| srt_p11-r25p1_02 | 20 | 5 345 | 54 (1,01 %) | 114 (2,13 %) | 2,1 |
| srt_p12-r25p2_01 | 20 | 5 345 | 97 (1,81 %) | 216 (4,04 %) | 2,2 |
| srt_p12-r25p2_02 | 20 | 5 347 | 109 (2,04 %) | 235 (4,39 %) | 2,2 |
| srt_p13-r25ge1_01 | 20 | 5 345 | 113 (2,11 %) | 253 (4,73 %) | 2,2 |
| srt_p13-r25ge1_02 | 20 | 5 345 | 130 (2,43 %) | 296 (5,54 %) | 2,3 |
| srt_p14-r25ge2_01 | 20 | 5 345 | 380 (7,11 %) | 904 (16,91 %) | 2,4 |
| srt_p14-r25ge2_02 | 20 | 5 345 | 317 (5,93 %) | 702 (13,13 %) | 2,2 |
| srt_p15-r25b20_01 | 20 | 5 343 | 0 (0 %) | 0 (0 %) | — |
| srt_p15-r25b20_02 | 20 | 5 343 | 0 (0 %) | 0 (0 %) | — |
| srt_p16-r25b10_01 | 20 | 5 343 | 0 (0 %) | 0 (0 %) | — |
| srt_p16-r25b10_02 | 20 | 5 341 | 0 (0 %) | 0 (0 %) | — |
| srt_p17-r25b8_01 | 20 | 5 111 | 0 (0 %) | 0 (0 %) | — |
| srt_p17-r25b8_02 | 20 | 5 127 | 0 (0 %) | 0 (0 %) | — |
| srt_p18-r25j10p1_01 | 20 | 5 335 | 32 (0,6 %) | 60 (1,12 %) | 1,9 |
| srt_p18-r25j10p1_02 | 20 | 5 329 | 50 (0,94 %) | 97 (1,82 %) | 1,9 |
