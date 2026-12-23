# Appendice: i rinvii di TCP del PC paziente

Senza GW non ci sono catture, quindi la perdita delle prove TCP si stima dai contatori TCP di Windows sul PC paziente (`netstat -s`), letti subito prima e subito dopo ogni prova TCP. **Ritrasmessi / trasmessi** è la parte di segmenti che TCP ha dovuto rimandare: la perdita vista da TCP in salita, cioè sul video.

- I contatori sono di tutto il PC: contano anche altro traffico TCP (durante le prove browser e Telegram erano da tenere chiusi).
- Quando Tailscale passa da un ripetitore DERP, il ripetitore porta i pacchetti dentro una sua connessione TCP, che i contatori contano insieme a quella dell'app. Quando Tailscale va diretto (in UDP), il TCP contato è in pratica solo quello dell'app.

| Prova | Inizio | Durata (s) | Segmenti trasmessi | Ritrasmessi | Segmenti ricevuti |
|---|---|---|---|---|---|
| wifits_tcp_01 | 15:04:53 | 94 | 274 625 | 154 (0,0561 %) | 179 659 |
| wifits_tcp_02 | 15:13:11 | 94 | 272 270 | 137 (0,0503 %) | 178 461 |
| hotspot5g_tcp_01 | 15:29:42 | 94 | 101 280 | 209 (0,21 %) | 101 190 |
