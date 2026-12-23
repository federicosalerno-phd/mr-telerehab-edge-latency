# Appendice: reti, subnet e percorsi delle prove senza GW

Fotografie della rete fatte sul PC paziente all'inizio di ogni blocco (comando `Rete` della procedura). **Diretto** vuol dire che Tailscale va dal PC paziente al server senza passare da un suo ripetitore (ma sempre attraverso la rete del Politecnico o dell'operatore e Internet); **ripetitore DERP** vuol dire che passa da un server di Tailscale, che porta i pacchetti dentro una connessione TCP. Con il ripetitore il video su SRT viaggia quindi dentro TCP: non è una prova di SRT su UDP, e i pacchetti che SRT vede mancare non sono perdite della rete d'accesso.

## wifits_inizio (2026-11-06 16:18:16)

- Tailscale verso il server: **ripetitore DERP nue**; `tailscale ping`: 53–113 ms (3 risposte);
- connessione all'app: dalla scheda Tailscale, indirizzo 100.64.0.2, riuscita: True;
- tracert verso 100.64.0.1: 1 salto con risposta (dentro Tailscale il percorso vero non si vede);
- dati del Wi-Fi (rete, banda, segnale) non disponibili: Windows li dà solo con la posizione attiva;

| Scheda | IPv4 | Subnet | Gateway |
|---|---|---|---|
| Ethernet 2 | 169.254.25.5 | /16 | — |
| Tailscale | 100.64.0.2 | /32 | — |
| Wi-Fi | 172.26.53.7 | /23 | 172.26.52.1 |

## hotspot5g_inizio (2026-11-06 16:39:54)

- Tailscale verso il server: **diretto 192.0.2.117:41641**; `tailscale ping`: 62 ms (1 risposta);
- connessione all'app: dalla scheda Tailscale, indirizzo 100.64.0.2, riuscita: True;
- tracert verso 100.64.0.1: 1 salto con risposta (dentro Tailscale il percorso vero non si vede);
- dati del Wi-Fi (rete, banda, segnale) non disponibili: Windows li dà solo con la posizione attiva;

| Scheda | IPv4 | Subnet | Gateway |
|---|---|---|---|
| Ethernet 2 | 169.254.25.5 | /16 | — |
| Tailscale | 100.64.0.2 | /32 | — |
| Wi-Fi | 172.20.10.3 | /28 | 172.20.10.1 |

## Da dove il server ha visto arrivare ogni prova

Per le prove su SRT l'app arriva al server dal ponte locale (127.0.0.1): l'indirizzo del PC paziente è quello visto dal ponte server.

| Prova | Ora (PC paziente) | Visto dal server IA | Visto dal ponte SRT del server |
|---|---|---|---|
| wifits_tcp_01 | 16:25:25 | 100.64.0.2:40000 | — |
| wifits_tcp_02 | 16:28:11 | 100.64.0.2:40000 | — |
| wifits_srt_01 | 16:30:27 | 127.0.0.1:50284 | 100.64.0.2:52045 |
| wifits_srt_02 | 16:32:36 | 127.0.0.1:61359 | 100.64.0.2:62002 |
| hotspot5g_tcp_01 | 16:41:38 | 100.64.0.2:40000 | — |
| hotspot5g_tcp_02 | 16:43:34 | 100.64.0.2:40000 | — |
| hotspot5g_srt_01 | 16:45:49 | 127.0.0.1:52554 | 100.64.0.2:61354 |
| hotspot5g_srt_02 | 16:48:12 | 127.0.0.1:62480 | 100.64.0.2:63207 |
