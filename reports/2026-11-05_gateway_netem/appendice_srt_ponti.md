# Appendice: le statistiche dei ponti SRT

Ogni prova SRT ha due ponti: quello dello ZBOOK manda il video e riceve MANO e GIUDIZIO, quello del server fa il contrario. Prima di collegarsi il ponte dello ZBOOK misura l'RTT con tre collegamenti di prova e sceglie il buffer del video: 2,5 × RTT, almeno 20 ms. Il buffer del ritorno è 20 ms. Le catture del GW vedono solo pacchetti UDP; qui c'è quello che SRT ne ha fatto.

- **mandati**: i pacchetti diversi mandati, senza contare i rinvii (le percentuali sono su questi);
- **mancanti**: i pacchetti che chi riceve ha visto mancare (buttati da netem) e ha richiesto;
- **rinvii**: quante volte chi invia ha rimandato un pacchetto. Chi riceve ripete la richiesta finché il pacchetto non arriva: con un RTT lungo la ripete prima che arrivi il primo rinvio, quindi lo stesso pacchetto viene rimandato 2–3 volte (circa una volta sola con un RTT di pochi ms).

SRT qui non butta mai un pacchetto (TLPKTDROP spento: dentro c'è un flusso TCP, un buco lo romperebbe). Un pacchetto che arriva dopo la scadenza del buffer ferma il flusso finché arriva: non si conta qui, si vede nei tempi dell'app, come una coda (p95) più lunga.

## Video (ZBOOK → server)

| Prova | RTT misurato (ms) | Buffer (ms) | Pacchetti mandati | Mancanti | Rinvii |
|---|---|---|---|---|---|
| srt_normale_01 | 2,2 | 20 | 63 460 | 0 (0 %) | 0 (0 %) |
| srt_normale_02 | 2,0 | 20 | 66 474 | 0 (0 %) | 0 (0 %) |
| srt_perdita001_01 | 107,3 | 268 | 56 510 | 5 (0,00885 %) | 9 (0,0159 %) |
| srt_perdita01_01 | 103,9 | 260 | 56 565 | 53 (0,0937 %) | 107 (0,19 %) |
| srt_perdita1_01 | 95,5 | 239 | 59 329 | 617 (1,04 %) | 1 437 (2,42 %) |
| srt_perdita1_02 | 99,0 | 247 | 59 354 | 612 (1,03 %) | 1 429 (2,41 %) |
| srt_ritardo10-perdita1_01 | 23,9 | 60 | 55 796 | 540 (0,97 %) | 889 (1,59 %) |
| srt_ritardo50j5_01 | 105,3 | 263 | 62 912 | 0 (0 %) | 0 (0 %) |
| srt_ritardo50j5_02 | 104,8 | 262 | 62 031 | 0 (0 %) | 0 (0 %) |
| srt_solo-perdita1_01 | 3,6 | 20 | 56 082 | 534 (0,95 %) | 537 (0,96 %) |

## Ritorno (server → ZBOOK: MANO e GIUDIZIO)

| Prova | Buffer (ms) | Pacchetti mandati | Mancanti | Rinvii |
|---|---|---|---|---|
| srt_normale_01 | 20 | 5 331 | 0 (0 %) | 0 (0 %) |
| srt_normale_02 | 20 | 5 329 | 0 (0 %) | 0 (0 %) |
| srt_perdita001_01 | 20 | 5 331 | 0 (0 %) | 0 (0 %) |
| srt_perdita01_01 | 20 | 5 335 | 7 (0,13 %) | 13 (0,24 %) |
| srt_perdita1_01 | 20 | 5 343 | 62 (1,16 %) | 129 (2,41 %) |
| srt_perdita1_02 | 20 | 5 345 | 62 (1,16 %) | 125 (2,34 %) |
| srt_ritardo10-perdita1_01 | 20 | 5 331 | 40 (0,75 %) | 65 (1,22 %) |
| srt_ritardo50j5_01 | 20 | 5 345 | 0 (0 %) | 0 (0 %) |
| srt_ritardo50j5_02 | 20 | 5 345 | 0 (0 %) | 0 (0 %) |
| srt_solo-perdita1_01 | 20 | 5 327 | 51 (0,96 %) | 51 (0,96 %) |
