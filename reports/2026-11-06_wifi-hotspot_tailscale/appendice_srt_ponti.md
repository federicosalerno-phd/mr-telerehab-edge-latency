# Appendice: le statistiche dei ponti SRT

Ogni prova SRT ha due ponti: quello del PC paziente manda il video e riceve MANO e GIUDIZIO, quello del server fa il contrario. È una sola sessione SRT, aperta dal ponte del PC paziente: andata e ritorno viaggiano sulla stessa sessione. SRT viaggia su UDP 8767. Prima di collegarsi il ponte del PC paziente misura l'RTT con tre collegamenti di prova e sceglie il buffer del video: 2,5 × RTT, almeno 20 ms. Il buffer del ritorno è 20 ms. Quando c'è il GW, le sue catture vedono solo pacchetti UDP; qui c'è quello che SRT ne ha fatto.

- **mandati**: i pacchetti diversi mandati, senza contare i rinvii (le percentuali sono su questi);
- **mancanti**: i pacchetti che chi riceve ha visto mancare (persi in rete, o buttati da netem) e ha richiesto;
- **rinvii**: quante volte chi invia ha rimandato un pacchetto. Chi riceve ripete la richiesta finché il pacchetto non arriva, quindi lo stesso pacchetto può essere rimandato più di una volta;
- **rinvii per mancante**: rinvii / mancanti, cioè quante volte in media è stato rimandato ogni pacchetto mancante.

SRT qui non butta mai un pacchetto (TLPKTDROP spento: dentro c'è un flusso TCP, un buco lo romperebbe). Un pacchetto che arriva dopo la scadenza del buffer ferma il flusso finché arriva: non si conta qui, si vede nei tempi dell'app, come una coda (p95) più lunga.

## Video (PC paziente → server)

| Prova | RTT misurato (ms) | Buffer (ms) | Pacchetti mandati | Mancanti | Rinvii | Rinvii per mancante |
|---|---|---|---|---|---|---|
| hotspot5g_srt_01 | 51,3 | 128 | 83 689 | 164 (0,2 %) | 351 (0,42 %) | 2,1 |
| hotspot5g_srt_02 | 56,0 | 140 | 81 325 | 104 (0,13 %) | 198 (0,24 %) | 1,9 |
| wifits_srt_01 | 67,4 | 168 | 86 380 | 2 017 (2,34 %) | 8 213 (9,51 %) | 4,1 |
| wifits_srt_02 | 69,0 | 173 | 86 393 | 124 (0,14 %) | 248 (0,29 %) | 2,0 |

## Ritorno (server → PC paziente: MANO e GIUDIZIO)

| Prova | Buffer (ms) | Pacchetti mandati | Mancanti | Rinvii | Rinvii per mancante |
|---|---|---|---|---|---|
| hotspot5g_srt_01 | 20 | 5 345 | 0 (0 %) | 0 (0 %) | — |
| hotspot5g_srt_02 | 20 | 5 345 | 0 (0 %) | 0 (0 %) | — |
| wifits_srt_01 | 20 | 5 343 | 0 (0 %) | 0 (0 %) | — |
| wifits_srt_02 | 20 | 5 345 | 0 (0 %) | 0 (0 %) | — |
