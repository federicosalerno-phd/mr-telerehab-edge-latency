# Appendice: i fermi del flusso, prova per prova (punto 6)

Con SRT e TLPKTDROP spento nessun pacchetto viene buttato: un pacchetto che arriva dopo la scadenza del buffer **ferma il flusso** finché arriva, poi le immagini (o le MANO) dietro di lui escono tutte insieme. Il contatore "buttati" dei ponti è quindi sempre 0. I fermi si vedono nei tempi, immagine per immagine.

**Come si contano.** Senza GW gli orologi di PC e server non sono allineati, ma dentro una prova lo scarto resta costante. Per ogni MANO:

- **andata** (video, PC → server) = (t4 − t1) meno la mediana della prova: quanto l'immagine è arrivata al server più tardi del solito;
- **ritorno** (MANO, server → PC) = (t11 − t5) meno la mediana della prova.

**Fermo** = una o più MANO di fila in ritardo di oltre **50 ms** (circa un RTT, il minimo che costa un rinvio arrivato tardi). **Ritardo breve** = oltre 20 ms. Fra parentesi: MANO coinvolte e ritardo massimo. Script: `temp\script_report_senza_gw\fermi_srt.py`.

## Le prove del 10/11

| Prova | Frame inviati / al server / MANO al PC | t1 → MANO al PC: mediana (p95, max) ms | Andata: fermi (MANO, max ms) | Andata: ritardi brevi | Ritorno: fermi (MANO, max ms) | Ritorno: ritardi brevi |
|---|---|---|---|---|---|---|
| wifits_srt_03 | 2700 / 2700 / 2700 | 281,4 (420,6, 2066) | 1 (91, 1787) | 3 | 3 (833, 142) | 8 |
| wifits_tcp_03 | 2696 / 2696 / 2696 | 83,0 (121,8, 298) | 16 (38, 177) | 55 | 15 (42, 118) | 55 |
| wifits_srt_04 | 2701 / 2701 / 2701 | 274,5 (282,1, 350) | 0 | 1 | 2 (2, 75) | 10 |
| hotspot5g_tcp_02 | 2694 / 2694 / 2694 | 70,0 (84,3, 166) | 3 (7, 93) | 24 | 0 | 3 |
| hotspot5g_srt_B125_01 | 2701 / 2701 / 2701 | 214,5 (230,8, 275) | 1 (1, 55) | 1 | 0 | 0 |
| hotspot5g_senzats_tcp_01 | 2695 / 2695 / 2695 | 72,7 (88,3, 150) | 4 (4, 77) | 38 | 1 (1, 63) | 2 |
| **hotspot5g_senzats_srt_B75_01** | 2701 / 2701 / 2701 | 163,9 (187,6, 306) | **10 (10, 69)** | 30 | **30 (71, 114)** | 42 |
| hotspot5g_senzats_srt_B100_01 | 2701 / 2701 / 2701 | 194,3 (203,9, 254) | 0 | 1 | 1 (1, 54) | 2 |
| hotspot5g_senzats_srt_B125_01 (18:11) | 2700 / 2700 / 2700 | 215,1 (229,8, 262) | 0 | 1 | 0 | 0 |
| hotspot5g_senzats_srt_B125_01 (18:17) | 2701 / 2701 / 2701 | 214,7 (225,1, 251) | 0 | 1 | 0 | 3 |
| hotspot5g_tcp_03 | 2697 / 2697 / 2697 | 79,6 (95,5, 146) | 4 (4, 65) | 31 | 1 (1, 52) | 1 |
| hotspot5g_srt_B125_02 | 2700 / 2700 / 2700 | 219,0 (230,6, 273) | 0 | 1 | 0 | 0 |
| hotspot5g_senzats_tcp_02 | 2688 / 2688 / 2688 | 71,2 (85,6, 185) | 3 (5, 113) | 31 | 0 | 6 |
| **hotspot5g_senzats_srt_B75_02** | 2697 / 2697 / 2697 | 170,7 (182,7, 344) | **5 (5, 67)** | 23 | **15 (38, 118)** | 18 |
| hotspot5g_senzats_srt_B100_02 | 2700 / 2700 / 2700 | 193,6 (203,4, 229) | 0 | 1 | 0 | 7 |
| hotspot5g_senzats_srt_B125_02 | 2697 / 2697 / 2697 | 218,1 (231,7, 276) | 1 (1, 55) | 2 | 0 | 5 |
| hotspot5g_senzats_srt_B75R75_01 | 2696 / 2696 / 2696 | 219,7 (228,0, 264) | 0 | 4 | 0 | 5 |
| hotspot5g_senzats_srt_B75R75_02 | 2699 / 2699 / 2699 | 216,2 (225,4, 256) | 0 | 2 | 0 | 2 |

**Tutte le immagini mandate sono arrivate al server**, in tutte le prove: nessuna perdita, nemmeno a 75 ms.

## Cosa si legge

- **A 75 ms (ritorno 20 ms)**, in tutte e due le prove ci sono fermi in andata (5–10, fino a 69 ms) e in ritorno (15–30, fino a 118 ms). Si concentrano in **un solo periodo di circa 8 secondi per prova** (dal secondo 11 al 19 in `_01`, dal 30 al 38 in `_02`), negli stessi secondi in tutti e due i versi: per qualche secondo la rete mobile è stata irregolare e i buffer da 75 e 20 ms non sono bastati. Fuori da quei periodi ci sono comunque più ritardi brevi che a 100 e 125 ms (23–30 contro 1–2).
- **A 100 e 125 ms** non ci sono fermi in andata, tranne una sola MANO a 55 ms in due prove, e quasi nessuno in ritorno. Eppure i pacchetti mancanti non erano pochi (fino allo 0,18 % in `B100_01`, appendice dei ponti): sono stati rimandati in tempo.
- **A 75 ms con ritorno a 75 ms**, nessun fermo in tutte e due le prove, ma la latenza sale di circa 50 ms (216–220 ms), più che a 100/20 (194 ms).
- **Perché 75 ms è al limite** [ipotesi]: un pacchetto perso si recupera in circa 1,5 RTT (il buco si vede all'arrivo del pacchetto dopo, la richiesta torna al PC, il rinvio rifà la strada). Con RTT di 49–59 ms sono 73–88 ms: già sopra 75. A 100 ms resta un margine di 10–25 ms per il jitter.

## Limiti

- **2 prove per valore.** I periodi irregolari sono capitati tutti e due nelle prove a 75 ms. Con così poche prove non si può escludere che sia un caso: per dirlo servono altre ripetizioni a 75 e a 100 ms.
- **La soglia di 50 ms è una scelta**, non una definizione del prof. Con 20 ms la tabella cambia nei numeri, ma non nell'ordine: 75 ms ha sempre più ritardi.
- L'RTT delle sonde è salito durante la serie (da 48,6 a 60,7 ms): a 75 ms il buffer è stato circa 1,3–1,5 × RTT, a 100 ms circa 1,6–2,1 × RTT.
- Le prove TCP sono nella tabella solo come riferimento: per TCP "fermo" vuol dire un segmento rimandato, non il buffer di SRT.
