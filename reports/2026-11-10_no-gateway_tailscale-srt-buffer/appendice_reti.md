# Appendice: reti, subnet e percorsi delle prove senza GW

Fotografie della rete fatte sul PC paziente all'inizio di ogni blocco (comando `Rete` della procedura). **Diretto** vuol dire che Tailscale va dal PC paziente al server senza passare da un suo ripetitore (ma sempre attraverso la rete del Politecnico o dell'operatore e Internet); **ripetitore DERP** vuol dire che passa da un server di Tailscale, che porta i pacchetti dentro una connessione TCP. Con il ripetitore il video su SRT viaggia quindi dentro TCP: non è una prova di SRT su UDP, e i pacchetti che SRT vede mancare non sono perdite della rete d'accesso.

## Da dove il server ha visto arrivare ogni prova

Per le prove su SRT l'app arriva al server dal ponte locale (127.0.0.1): l'indirizzo del PC paziente è quello visto dal ponte server.

| Prova | Ora (PC paziente) | Visto dal server IA | Visto dal ponte SRT del server |
|---|---|---|---|
| wifits_srt_03 | 17:08:28 | 127.0.0.1:61102 | 100.64.0.2:62906 |
| wifits_tcp_03 | 17:18:42 | 100.64.0.2:40000 | — |
| wifits_srt_04 | 17:22:19 | 127.0.0.1:60615 | 100.64.0.2:55426 |
| hotspot5g_tcp_02 | 17:44:47 | 100.64.0.2:40000 | — |
| hotspot5g_srt_B125_01 | 17:50:51 | 127.0.0.1:60216 | 100.64.0.2:51113 |
| hotspot5g_senzats_tcp_01 | 17:58:17 | 203.0.113.1:32274 | — |
| hotspot5g_senzats_srt_B75_01 | 18:01:27 | 127.0.0.1:62050 | 203.0.113.1:32280 |
| hotspot5g_senzats_srt_B100_01 | 18:08:22 | 127.0.0.1:64559 | 203.0.113.1:32375 |
| hotspot5g_senzats_srt_B125_01 | 18:11:10 | 127.0.0.1:63139 | 203.0.113.1:32381 |
| hotspot5g_senzats_srt_B125_01 | 18:17:10 | 127.0.0.1:49427 | 203.0.113.1:32451 |
| hotspot5g_tcp_03 | 18:21:53 | 100.64.0.2:40000 | — |
| hotspot5g_srt_B125_02 | 18:25:15 | 127.0.0.1:64826 | 100.64.0.2:51020 |
| hotspot5g_senzats_tcp_02 | 18:28:44 | 203.0.113.1:32704 | — |
| hotspot5g_senzats_srt_B75_02 | 18:31:16 | 127.0.0.1:56744 | 203.0.113.1:32727 |
| hotspot5g_senzats_srt_B100_02 | 18:33:56 | 127.0.0.1:52643 | 203.0.113.1:32769 |
| hotspot5g_senzats_srt_B125_02 | 18:37:36 | 127.0.0.1:59504 | 203.0.113.1:32800 |
| hotspot5g_senzats_srt_B75R75_01 | 18:41:13 | 127.0.0.1:55466 | 203.0.113.1:32841 |
| hotspot5g_senzats_srt_B75R75_02 | 18:44:26 | 127.0.0.1:61831 | 203.0.113.1:32863 |
