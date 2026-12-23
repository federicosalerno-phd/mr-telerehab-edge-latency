# Appendice: i rinvii di TCP del PC paziente

Senza GW non ci sono catture, quindi la perdita delle prove TCP si stima dai contatori TCP di Windows sul PC paziente (`netstat -s`), letti subito prima e subito dopo ogni prova TCP. **Ritrasmessi / trasmessi** è la parte di segmenti che TCP ha dovuto rimandare: la perdita vista da TCP in salita, cioè sul video.

- I contatori sono di tutto il PC: contano anche altro traffico TCP (durante le prove browser e Telegram erano da tenere chiusi).
- Quando Tailscale passa da un ripetitore DERP, il ripetitore porta i pacchetti dentro una sua connessione TCP, che i contatori contano insieme a quella dell'app. Quando Tailscale va diretto (in UDP), il TCP contato è in pratica solo quello dell'app.

| Prova | Inizio | Durata (s) | Segmenti trasmessi | Ritrasmessi | Segmenti ricevuti |
|---|---|---|---|---|---|
| wifits_srt_03 | 17:08:25 | 95 | 143 813 | 26 (0,0181 %) | 92 175 |
| wifits_tcp_03 | 17:18:39 | 94 | 176 795 | 31 (0,0175 %) | 143 414 |
| wifits_srt_04 | 17:22:15 | 95 | 145 928 | 1 (0,000685 %) | 96 228 |
| hotspot5g_tcp_02 | 17:44:44 | 94 | 70 303 | 32 (0,0455 %) | 71 493 |
| hotspot5g_srt_B125_01 | 17:50:48 | 95 | 34 506 | 0 (0 %) | 34 426 |
| hotspot5g_senzats_tcp_01 | 17:58:14 | 94 | 66 377 | 28 (0,0422 %) | 47 932 |
| hotspot5g_senzats_srt_B75_01 | 18:01:24 | 94 | 34 639 | 0 (0 %) | 34 665 |
| hotspot5g_senzats_srt_B100_01 | 18:08:18 | 95 | 34 479 | 1 (0,0029 %) | 34 484 |
| hotspot5g_senzats_srt_B125_01 | 18:17:07 | 95 | 34 981 | 0 (0 %) | 35 033 |
| hotspot5g_tcp_03 | 18:21:50 | 95 | 70 587 | 12 (0,017 %) | 70 932 |
| hotspot5g_srt_B125_02 | 18:25:12 | 95 | 35 070 | 0 (0 %) | 35 240 |
| hotspot5g_senzats_tcp_02 | 18:28:41 | 94 | 65 035 | 1 (0,00154 %) | 48 917 |
| hotspot5g_senzats_srt_B75_02 | 18:31:12 | 95 | 35 122 | 0 (0 %) | 35 193 |
| hotspot5g_senzats_srt_B100_02 | 18:33:52 | 95 | 34 967 | 0 (0 %) | 35 061 |
| hotspot5g_senzats_srt_B125_02 | 18:37:33 | 95 | 34 750 | 0 (0 %) | 34 797 |
| hotspot5g_senzats_srt_B75R75_01 | 18:41:09 | 95 | 34 720 | 0 (0 %) | 34 750 |
| hotspot5g_senzats_srt_B75R75_02 | 18:44:22 | 95 | 34 498 | 0 (0 %) | 34 504 |
