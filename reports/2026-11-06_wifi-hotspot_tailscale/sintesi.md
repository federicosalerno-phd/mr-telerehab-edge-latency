**Cosa si è misurato.** Il 06/11 ci sono state 8 prove valide da 90 secondi, senza GW.
- Il PC paziente (videocamera USB, visore sul cavo USB-C) raggiunge il server IA (`vid-onnx`) con Tailscale.
- Due reti: il Wi-Fi eduroam e l'hotspot del telefono (raggiunto in Wi-Fi, poi rete mobile).
- Due trasporti per il video: TCP e SRT (buffer 2,5 × RTT). Due prove per caso.

Le due ripetizioni sono venute simili (entro 5 ms sulla mediana), salvo i due episodi della sezione 4.

**Versione rivista il 09/11** con le osservazioni del prof: cosa è cambiato è in fondo, nella sezione 5.

### 1. Il risultato in una tabella

Latenza percepita (dal pacchetto emesso dal PC, t1, all'arrivo della MANO al visore), mediana (95° percentile) in ms:

| Collegamento | RTT (mediana dei PING) | TCP | SRT (buffer scelto) |
|---|---|---|---|
| cavo + GW, senza netem (05/11) | circa 2 ms | **15,0** (19,1) | **71,3** (83,5), buffer 20 ms |
| hotspot del telefono + Tailscale, **diretto** | 56–60 ms | **87,6** (110,4) | **242,5** (258,5), buffer 128–140 ms |
| Wi-Fi eduroam + Tailscale, **via ripetitore DERP** (Norimberga) | 66–70 ms | **90,0** (125,7) | **289,8** (320,3), buffer 168–173 ms: è **SRT dentro TCP**, non SRT su UDP |

Fasce del prof:
- < 50 ms: inavvertibile;
- 50–100 ms: avvertibile, usabile;
- 100–150 ms: utilizzo difficoltoso;
- > 150 ms: inutilizzabile.

Il business plan v4 è più largo: "inaccettabile" solo oltre 200 ms.

Il server pesa sempre circa 12 ms (MANO) e 16 ms (GIUDIZIO), come il 05/11: tutto il resto è rete.

**Da dove viene l'RTT.** La colonna è la mediana dei PING degli orologi, prova per prova:
- Wi-Fi 65,9–69,7 ms, hotspot 55,6–59,7 ms.

Le altre due misure dell'RTT danno numeri vicini:
- ponti SRT (mediana di 3 sonde): Wi-Fi 67,4–69,0 ms; hotspot 51,3–56,0 ms (sonde singole 48,8–74,7);
- `tailscale ping`: Wi-Fi 53–113 ms; hotspot 62 ms.

Messe insieme, per l'hotspot l'RTT sta tra **51 e 62 ms**.

### 2. Cosa vuol dire

- **TCP su rete remota: mediana 88–90 ms**, circa 75 ms più del cavo.
  - La mediana è nella fascia "avvertibile, usabile" (50–100 ms).
  - Il 95° percentile (110–126 ms) è già in "utilizzo difficoltoso": circa un'immagine su 20 torna con un ritardo
    che si nota.
  - La rete, (t11 − t1) − (t5 − t4), vale 74–77 ms. È il giro dei PING più circa 8–17 ms per spedire un'immagine
    di circa 36 KB (circa 30 pacchetti da 1280 byte con Tailscale) sul collegamento in salita.
- **Il confronto TCP / SRT è pulito solo sull'hotspot.** Lì Tailscale va diretto e SRT viaggia davvero su UDP.
  - SRT dà 242,5 ms contro gli 87,6 di TCP: circa 155 ms in più. Quasi tutti sono il buffer di SRT: 128–140 ms
    all'andata, 20 ms al ritorno.
  - SRT è quindi "inutilizzabile" (> 150 ms), ma porta sempre tutte le 30 immagini al secondo.
- **Sul Wi-Fi le prove SRT sono "SRT dentro TCP".** Tailscale passa dal ripetitore DERP di Norimberga, che porta i
  pacchetti dentro una connessione TCP.
  - I 289,8 ms non misurano SRT su UDP: il Wi-Fi vale come confronto solo per il TCP.
  - Anche i pacchetti che SRT ha visto mancare (2 017 in `wifits_srt_01`, 124 in `wifits_srt_02`) non sono perdite
    della rete Wi-Fi. Le perdite radio le recupera il TCP del ripetitore; i buchi visti da SRT nascono altrove lungo
    il percorso (probabilmente nelle code di Tailscale o del ripetitore).
- **Wi-Fi e hotspot danno quasi lo stesso TCP (90,0 e 87,6 ms), per motivi diversi.**
  - Sul Wi-Fi Tailscale non riesce a collegarsi diretto e passa dal ripetitore.
  - Sull'hotspot va diretto, ma la rete mobile aggiunge il suo ritardo.
  - Il blocco non è sulla porta del server: dall'hotspot Tailscale arriva diretto proprio a 192.0.2.117:41641,
    quindi da Internet la porta è aperta. Il blocco è sul percorso eduroam → rete del laboratorio (sezione 4).
- **Perdita e TCP: la perdita delle prove TCP non è misurata**, perché senza GW non ci sono catture.
  - Sappiamo solo che il TCP ha spedito 28–30 immagini al secondo, non con quale perdita ha tenuto.
  - Le perdite viste da SRT sull'hotspot (0,13–0,2 % dei pacchetti) dicono qualcosa di quel percorso, ma non sono
    una misura del TCP.
  - Il 05/11 (cavo + GW, perdita imposta con netem) il TCP crollava già da 0,1 % di perdita con RTT di 100 ms; il
    06/11 non è successo.
  - Con questi dati, dove il TCP tiene il ritmo SRT aggiunge circa 150 ms di buffer senza un vantaggio visibile.
  - Alla prossima sessione si contano le ritrasmissioni TCP sul PC paziente.
- **L'hotspot alla partenza.** In `hotspot5g_tcp_01`, per i primi 10 secondi la rete mobile non portava il video:
  - TCP ha accodato e il PC ha buttato 325 immagini;
  - è un comportamento reale (la rete mobile "si sveglia"): in un uso vero conviene aprire il collegamento qualche
    secondo prima dell'esercizio;
  - le medie di questo scenario ne escono storte (sezione 4 del report): valgono le mediane.

### 3. Le reti (subnet)

| Rete | Indirizzo del PC paziente (subnet, gateway) | Tailscale verso il server | Il server vede |
|---|---|---|---|
| Wi-Fi eduroam | 172.26.53.7 /23, gateway 172.26.52.1 | ripetitore DERP Norimberga | 100.64.0.2 (Tailscale del PC paziente) |
| hotspot del telefono | 172.20.10.3 /28, gateway 172.20.10.1 (rete del telefono) | diretto 192.0.2.117:41641 | 100.64.0.2 |

Il PC paziente cambia indirizzo da una rete all'altra, ma il server lo vede sempre con lo stesso indirizzo Tailscale.
Per SRT l'app arriva dal ponte locale (127.0.0.1), e il ponte del server vede 100.64.0.2. Dettagli nell'appendice
"reti, subnet e percorsi".

**L'"hotspot 5G" non è documentato come 5G.**
- È un hotspot del telefono raggiunto via Wi-Fi (172.20.10.x), quindi il percorso ha anche un tratto Wi-Fi tra PC e
  telefono.
- La tecnologia radio del telefono (5G o 4G, SA o NSA), la banda e il segnale (RSRP/SINR) non sono stati registrati.
  Si recuperano con il Field Test dell'iPhone alla prossima sessione.
- Gli scenari si chiamano ancora `hotspot5g_*` perché è il nome delle cartelle dei dati.

### 4. Da sapere su questa giornata

- **eduroam e laboratorio.** Dal nostro lato eduroam non raggiunge la rete via cavo del laboratorio (era già successo
  in passato). Per questo non ci sono prove Wi-Fi dirette, solo con Tailscale.
  - Nelle prove del flusso 1, invece, un PC su eduroam (172.26.x.x) raggiungeva OME (192.0.2.112): in questa
    campagna non l'abbiamo verificato.
- **Immagini al secondo, PC e server.** In `hotspot5g_tcp` il server conta 29,79 immagini al secondo in ingresso, il
  PC ne ha spedite 28,19. Contano in modo diverso:
  - il server, dal primo all'ultimo arrivo di ogni prova, poi fa la media delle due prove. In `hotspot5g_tcp_01` il
    primo arrivo è circa 10 s dopo la partenza, quindi il blocco iniziale resta fuori;
  - il PC, tutte le immagini spedite sul tempo totale delle due prove.
- **Bitrate: 8,3–9,1 Mbit/s di soli JPEG**, a 640 × 480 e 30 immagini al secondo (peso mediano 35,5–36,9 KiB).
  - Il ≈ 7,5 Mbit/s del business plan viene dalle prove in laboratorio: il 03/11 con la webcam (30,9 KiB,
    7,56 Mbit/s) e il 05/11 con la stessa videocamera USB di oggi (30,5–33,0 KiB, 7,5–8,0 Mbit/s).
  - Il peso di un JPEG dipende da cosa inquadra la videocamera e dalla luce, che cambiano da una giornata all'altra.
  - Per dimensionare la rete conviene tenere un margine: circa 9 Mbit/s a 640 × 480 e 30 immagini al secondo.
- **Una sola sessione SRT, aperta dal PC paziente.** Il ponte del PC paziente apre la sessione (caller), il ponte del
  server la accetta (listener). Andata e ritorno viaggiano sulla stessa sessione, con buffer diversi nei due versi.
  - Lo dicono il codice dei ponti e le porte da cui il server ha visto arrivare il PC (52045, 62002, 61354, 63207):
    porte effimere, tipiche di chi apre la sessione.
  - Per l'UC2 vuol dire che tutti i flussi li apre il PC paziente.
- I ponti SRT hanno usato pacchetti da 1200 byte (Tailscale porta pacchetti fino a 1280 byte): verificato nelle
  statistiche dei ponti. SRT era su UDP 8767; dalle prossime prove sarà su UDP 1234.
- Gli orologi del PC paziente e del server erano sfasati di circa 0,45 s. Questo non tocca i tempi totali, solo le
  stime in un verso.
- **Prossimo passo**: rifare il Wi-Fi eduroam + Tailscale con SRT su UDP 1234, registrare il Field Test del telefono
  e contare le ritrasmissioni TCP.
  - Su eduroam Tailscale passerà probabilmente ancora dal ripetitore, quindi le prove SRT su Wi-Fi resteranno
    "SRT dentro TCP".

### 5. Cosa cambia rispetto alla versione del 06/11

- **SRT su Wi-Fi:** scritto come "SRT dentro TCP". Il confronto TCP/SRT si fa solo sull'hotspot, e le perdite SRT del
  Wi-Fi non sono più attribuite al Wi-Fi.
- **Porta 41641:** tolta la frase che chiedeva di aprirla sul server; il blocco è sul percorso eduroam → laboratorio.
- **Fasce:** quelle ultime del prof, con il p95 accanto alla mediana. Per il TCP: mediana "avvertibile, usabile",
  p95 "utilizzo difficoltoso".
- **RTT dell'hotspot:** citata la fonte di ogni valore (PING 56–60, ponti 51–56, `tailscale ping` 62 ms).
- **Rinvii per pacchetto:** l'appendice dei ponti ora ha la colonna "rinvii per mancante" (1,9–2,1; 4,1 durante il
  blocco di `wifits_srt_01`) al posto di "2–3 volte".
- **Bitrate:** confronto con il business plan; spiegata la differenza tra le immagini al secondo contate da PC e
  server.
- **`hotspot5g_tcp`:** per questo scenario valgono le mediane.
- **Nomi:** "hotspot del telefono" al posto di "hotspot 5G"; "PC paziente" al posto di "ZBOOK".
- **TCP e perdita:** ammorbidita la frase "SRT conviene solo dove TCP crolla", perché la perdita delle prove TCP non è
  misurata.
