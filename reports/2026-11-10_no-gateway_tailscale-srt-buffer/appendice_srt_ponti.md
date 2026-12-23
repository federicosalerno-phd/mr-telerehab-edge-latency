# Appendice: le statistiche dei ponti SRT

Ogni prova SRT ha due ponti: quello del PC paziente manda il video e riceve MANO e GIUDIZIO, quello del server fa il contrario. È una sola sessione SRT, aperta dal ponte del PC paziente: andata e ritorno viaggiano sulla stessa sessione. SRT viaggia su UDP 1234. Prima di collegarsi il ponte del PC paziente misura l'RTT con tre collegamenti di prova. Il buffer del video è 2,5 × RTT sul Wi-Fi (minimo 20 ms) e fisso sull'hotspot (75, 100 o 125 ms: colonna "Buffer"). Il buffer del ritorno è 20 ms, 75 ms nelle prove `B75R75`. Quando c'è il GW, le sue catture vedono solo pacchetti UDP; qui c'è quello che SRT ne ha fatto.

- **mandati**: i pacchetti diversi mandati, senza contare i rinvii (le percentuali sono su questi);
- **mancanti**: i pacchetti che chi riceve ha visto mancare (persi in rete, o buttati da netem) e ha richiesto;
- **rinvii**: quante volte chi invia ha rimandato un pacchetto. Chi riceve ripete la richiesta finché il pacchetto non arriva, quindi lo stesso pacchetto può essere rimandato più di una volta;
- **rinvii per mancante**: rinvii / mancanti, cioè quante volte in media è stato rimandato ogni pacchetto mancante.

SRT qui non butta mai un pacchetto (TLPKTDROP spento: dentro c'è un flusso TCP, un buco lo romperebbe). Un pacchetto che arriva dopo la scadenza del buffer ferma il flusso finché arriva: non si conta qui, si vede nei tempi dell'app, come una coda (p95) più lunga.

## Video (PC paziente → server)

| Prova | RTT misurato (ms) | Buffer (ms) | Pacchetti mandati | Mancanti | Rinvii | Rinvii per mancante |
|---|---|---|---|---|---|---|
| hotspot5g_senzats_srt_B100_01 | 56,4 | 100 | 45 918 | 84 (0,18 %) | 170 (0,37 %) | 2,0 |
| hotspot5g_senzats_srt_B100_02 | 60,8 | 100 | 45 095 | 6 (0,0133 %) | 9 (0,02 %) | 1,5 |
| hotspot5g_senzats_srt_B125_01 | 54,6 | 125 | 44 417 | 31 (0,0698 %) | 64 (0,14 %) | 2,1 |
| hotspot5g_senzats_srt_B125_02 | 51,3 | 125 | 45 144 | 0 (0 %) | 0 (0 %) | — |
| hotspot5g_senzats_srt_B75R75_01 | 59,6 | 75 | 44 883 | 40 (0,0891 %) | 84 (0,19 %) | 2,1 |
| hotspot5g_senzats_srt_B75R75_02 | 58,7 | 75 | 45 657 | 7 (0,0153 %) | 7 (0,0153 %) | 1,0 |
| hotspot5g_senzats_srt_B75_01 | 48,6 | 75 | 45 918 | 20 (0,0436 %) | 27 (0,0588 %) | 1,4 |
| hotspot5g_senzats_srt_B75_02 | 58,6 | 75 | 43 771 | 57 (0,13 %) | 141 (0,32 %) | 2,5 |
| hotspot5g_srt_B125_01 | 52,0 | 125 | 51 137 | 8 (0,0156 %) | 12 (0,0235 %) | 1,5 |
| hotspot5g_srt_B125_02 | 59,8 | 125 | 48 603 | 70 (0,14 %) | 159 (0,33 %) | 2,3 |
| wifits_srt_03 | 67,8 | 169 | 48 879 | 289 (0,59 %) | 627 (1,28 %) | 2,2 |
| wifits_srt_04 | 67,4 | 168 | 50 246 | 45 (0,0896 %) | 52 (0,1 %) | 1,2 |

## Ritorno (server → PC paziente: MANO e GIUDIZIO)

| Prova | Buffer (ms) | Pacchetti mandati | Mancanti | Rinvii | Rinvii per mancante |
|---|---|---|---|---|---|
| hotspot5g_senzats_srt_B100_01 | 20 | 5 345 | 1 (0,0187 %) | 1 (0,0187 %) | 1,0 |
| hotspot5g_senzats_srt_B100_02 | 20 | 5 343 | 0 (0 %) | 0 (0 %) | — |
| hotspot5g_senzats_srt_B125_01 | 20 | 5 345 | 2 (0,0374 %) | 3 (0,0561 %) | 1,5 |
| hotspot5g_senzats_srt_B125_02 | 20 | 5 337 | 0 (0 %) | 0 (0 %) | — |
| hotspot5g_senzats_srt_B75R75_01 | 75 | 5 335 | 0 (0 %) | 0 (0 %) | — |
| hotspot5g_senzats_srt_B75R75_02 | 75 | 5 341 | 0 (0 %) | 0 (0 %) | — |
| hotspot5g_senzats_srt_B75_01 | 20 | 5 345 | 1 (0,0187 %) | 1 (0,0187 %) | 1,0 |
| hotspot5g_senzats_srt_B75_02 | 20 | 5 337 | 0 (0 %) | 0 (0 %) | — |
| hotspot5g_srt_B125_01 | 20 | 5 345 | 0 (0 %) | 0 (0 %) | — |
| hotspot5g_srt_B125_02 | 20 | 5 343 | 0 (0 %) | 0 (0 %) | — |
| wifits_srt_03 | 20 | 5 343 | 0 (0 %) | 0 (0 %) | — |
| wifits_srt_04 | 20 | 5 345 | 0 (0 %) | 0 (0 %) | — |
