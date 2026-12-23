**Cosa si è misurato.** Il 09/11 abbiamo ripetuto le prove senza GW del 06/11, con le correzioni chieste dal prof:
- SRT su **UDP 1234**;
- i **rinvii di TCP** contati sul PC paziente;
- in più, una prova SRT dall'hotspot **senza Tailscale**: la prova pratica dell'UC2 senza tunnel.

In tutto 7 prove da 90 secondi, con il server IA `vid-onnx`, la videocamera USB e il visore sul cavo USB-C.
`wifits_srt_01` è esclusa dalle tabelle per un blocco di circa 30 secondi (sezione 4).

### 1. Il risultato in una tabella

Latenza percepita (dal pacchetto emesso dal PC, t1, all'arrivo della MANO al visore), mediana (95° percentile) in ms.
Tra parentesi quadre il 06/11.

| Collegamento | RTT | TCP | SRT (buffer scelto) |
|---|---|---|---|
| Wi-Fi eduroam + Tailscale, **via ripetitore DERP** (Parigi): SRT dentro TCP | PING 66–69 ms | **91,7** (298,1) [90,0 (125,7)] | **292,0** (337,6), buffer 171 ms [289,8] |
| hotspot del telefono + Tailscale, **diretto** | PING 54–55 ms | **79,8** (101,6) [87,6 (110,4)] | **273,5** (286,3), buffer 167 ms [242,5] |
| hotspot del telefono **senza Tailscale** (diretto su Internet) | sonde del ponte 49,8 ms | — | **230,3** (242,7), buffer 125 ms |

Fasce del prof:
- < 50 ms: inavvertibile;
- 50–100 ms: avvertibile, usabile;
- 100–150 ms: utilizzo difficoltoso;
- > 150 ms: inutilizzabile.

Il server pesa sempre circa 12 ms (MANO) e 16–17 ms (GIUDIZIO).

### 2. Cosa vuol dire

- **L'UC2 funziona senza tunnel.** Dall'hotspot, con Tailscale spento, il ponte del PC paziente ha aperto la sessione
  SRT verso 192.0.2.117:1234.
  - Il server ha visto arrivare il PC da 203.0.113.2, l'indirizzo pubblico dell'operatore, quindi dietro il NAT.
  - Sono passate tutte le 2701 immagini e sono tornati tutti i 2701 MANO e i 2642 GIUDIZI: il ritorno viaggia sulla
    stessa sessione aperta dal PC e rientra dal NAT.
  - SRT ha visto mancare lo 0,18 % dei pacchetti.
  - Il firewall del laboratorio lascia quindi entrare UDP 1234 da Internet.
- **Senza Tailscale è anche più veloce**: 230 ms contro 273 ms. Il guadagno viene quasi tutto dal buffer più piccolo
  (125 contro 167 ms). Senza Tailscale le sonde hanno misurato 49,8 ms; con Tailscale una sonda anomala (581 ms) aveva
  alzato l'RTT a 66,7 ms. In più, senza Tailscale i pacchetti sono da 1316 byte invece di 1200. Con un solo confronto
  non si può dire quanto costi Tailscale da solo.
- **TCP sull'hotspot: mediana 79,8 ms**, nella fascia "avvertibile, usabile"; il p95 (101,6 ms) è appena dentro
  "utilizzo difficoltoso".
  - Il PC ha ritrasmesso lo **0,21 %** dei segmenti TCP.
  - Con questa perdita, e circa 55 ms di RTT, il TCP ha tenuto tutte le 30 immagini al secondo.
  - Sull'hotspot Tailscale va diretto in UDP, quindi il conto è in pratica solo quello del TCP dell'app.
- **Il Wi-Fi via ripetitore è poco affidabile.**
  - La mediana del TCP (90,7 ms) è uguale al 06/11, ma il p95 è salito a 297 ms (fascia "inutilizzabile") per blocchi
    brevi tra il secondo 10 e il 30.
  - Una delle due prove SRT si è bloccata per circa 30 secondi.
  - Qui i rinvii TCP (0,05–0,06 %) contano anche la connessione TCP verso il ripetitore, quindi non sono confrontabili
    con l'hotspot.
- **Il confronto TCP / SRT con Tailscale si fa sull'hotspot**: SRT 273,5 ms contro TCP 79,8 ms. Sono circa 190 ms in
  più, quasi tutti di buffer (167 ms all'andata, 20 al ritorno). Sul Wi-Fi SRT viaggia dentro TCP, quindi non è un
  confronto SRT/TCP.
- **Bitrate**: 8,5–8,8 Mbit/s di soli JPEG a 640 × 480 e 30 immagini al secondo (34,7–35,8 KiB per immagine).

### 3. Le reti (subnet)

| Rete | Indirizzo del PC paziente (subnet, gateway) | Verso il server | Il server vede |
|---|---|---|---|
| Wi-Fi eduroam | 172.26.53.13 /23, gateway 172.26.52.1 | Tailscale via ripetitore DERP Parigi | 100.64.0.2 (Tailscale del PC paziente) |
| hotspot del telefono | 172.20.10.3 /28, gateway 172.20.10.1 | Tailscale diretto, 192.0.2.117:41641 | 100.64.0.2 |
| hotspot del telefono, senza Tailscale | 172.20.10.3 /28, gateway 172.20.10.1 | SRT diretto su 192.0.2.117:1234 | 203.0.113.2:47465 (indirizzo pubblico dell'operatore) |

Dettagli nell'appendice "reti, subnet e percorsi".

### 4. Da sapere su questa giornata

- **`wifits_srt_01`, esclusa.** Dal secondo 10 al 40 i ritardi sono arrivati fino a 12 s. SRT ha visto mancare il
  17,6 % dei pacchetti e li ha rimandati in media 4,7 volte. Il percorso passava dal ripetitore DERP.
  - Le sue statistiche sono nell'appendice dei ponti.
  - Per il Wi-Fi su SRT vale `wifits_srt_02`.
- **Dati radio del telefono**: il Field Test dell'iPhone dà errore, quindi tecnologia (5G o 4G, SA o NSA), banda e
  RSRP/SINR non sono disponibili. Si potrebbero leggere con un telefono Android con la stessa SIM.
- **Dati del Wi-Fi**: la posizione di Windows era spenta, quindi non ci sono.
- **eduroam diretto**: non provato in questa giornata. Dal nostro lato, da eduroam la rete del laboratorio non si
  raggiunge. Ma ora sappiamo che UDP 1234 entra da Internet: una diagnosi da 5 minuti dirà se da eduroam passa
  diretto, con eduVPN o in nessun modo.
- La prova generale di 15 secondi (prima delle misure) è stata spostata fuori dalle cartelle delle misure.

### 5. Prossimi passi

- La diagnosi eduroam → server (5 minuti, con il PC paziente su eduroam).
- Se si vogliono i dati radio: una misura con un telefono Android e la stessa SIM, nello stesso punto.
