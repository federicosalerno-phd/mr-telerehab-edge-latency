**Cosa si è misurato.** Il 10/11 abbiamo fatto le prove senza GW chieste dal prof nelle istruzioni del 10/11
(punti 4, 5, 6 e 7c):
- 18 prove valide da 90 secondi: 3 sul Wi-Fi eduroam e 15 sull'hotspot del telefono;
- la diagnosi di eduroam senza Tailscale.

Sempre lo stesso server IA (`vid-onnx`), la videocamera USB a 640 × 480 e 30 img/s, il visore sul cavo USB-C in
DIRETTA. SRT su UDP 1234. Nessuna immagine è andata persa in nessuna prova. Il punto 7b (dati radio) non è stato fatto:
non c'era un telefono Android.

Tutti i numeri sono la latenza **t1 → MANO al PC**, mediana in ms. Per ogni prova si prende la sua mediana; per ogni
scenario si riportano la **mediana delle mediane** e l'**intervallo tra le prove** (minimo–massimo), come chiede il prof.

![Punti 5 e 6: un punto per prova (mediana), barretta fino al p95; in rosso i fermi di andata/ritorno per prova](grafico_punti_5_6.png)

### 1. Punto 5: il costo del solo Tailscale (hotspot, percorso diretto)

| Trasporto | Con Tailscale | Senza Tailscale | Differenza (senza − con) |
|---|---|---|---|
| SRT, buffer fisso 125 ms | 214,5 · 219,0 → **216,8** | 214,7 · 215,1 · 218,1 → **215,1** | **−1,7 ms** |
| TCP | 70,0 · 79,6 → **74,8** | 72,7 · 71,2 → **72,0** | **−2,8 ms** |

- **A parità di buffer Tailscale non costa niente di misurabile.** Le differenze (1–3 ms) sono più piccole della
  variazione tra due prove uguali (fino a 10 ms in TCP).
- Il 09/11 il confronto era 273 ms (con) contro 230 ms (senza): i 43 ms venivano dal buffer, 167 contro 125 ms.
- L'RTT dei PING è di circa 5 ms più alto con Tailscale nelle prove TCP (51–54 contro 47–49 ms), ma in latenza non si
  vede. Anche i pacchetti più piccoli con Tailscale (1200 contro 1316 byte) non lasciano traccia.
- **Le porte TCP 8765 e 8766 del server si raggiungono da Internet** (verificato oggi): il confronto si è potuto fare anche
  in TCP, e senza Tailscale i PING hanno la loro connessione (punto 5.5), quindi non serve chiedere niente all'Area IT.

### 2. Punto 6: il buffer SRT più piccolo (hotspot, senza Tailscale)

| Buffer andata / ritorno | Circa × RTT | Prove | Mediana delle mediane (intervallo) | Fermi andata / ritorno, per prova |
|---|---|---|---|---|
| 75 / 20 ms | 1,3–1,5 | 163,9 · 170,7 | **167,3** (163,9–170,7) | 10 / 30 · 5 / 15 |
| **100 / 20 ms** | 1,6–2,1 | 194,3 · 193,6 | **194,0** (193,6–194,3) | 0 / 1 · 0 / 0 |
| 125 / 20 ms | 2,1–2,6 | 215,1 · 214,7 · 218,1 | **215,1** (214,7–218,1) | 0 / 0 · 0 / 0 · 1 / 0 |
| 75 / 75 ms | 1,3 | 219,7 · 216,2 | **218,0** (216,2–219,7) | 0 / 0 · 0 / 0 |

"Fermo" = una o più MANO arrivate in ritardo di oltre 50 ms rispetto al solito, contato immagine per immagine,
separando andata (video) e ritorno (MANO). Il metodo è nell'appendice "fermi del flusso".

- **Buffer minimo = 100 ms (circa 2 × RTT).** È il più piccolo senza immagini perse e senza fermi, in tutte e due le
  prove. A 75 ms non si perde nessuna immagine, ma ci sono fermi in tutte e due le prove: in andata fino a 69 ms, in
  ritorno fino a 118 ms. Sono concentrati in un periodo di circa 8 secondi in cui la rete mobile è stata irregolare.
- **Ogni 0,5 × RTT di buffer vale circa 25 ms di latenza**, come previsto: da 75 a 100 ms +26,7 ms, da 100 a 125 ms
  +21,1 ms. Passare da 2,5 a 2 × RTT fa risparmiare circa 21 ms.
- **Ritorno a 75 ms**: niente fermi, ma +50 ms di latenza (218 ms). Rispetto a 100 / 20 (194 ms, anch'esso senza fermi)
  costa di più e non porta niente: **conviene 100 / 20**.
- [ipotesi] 75 ms è al limite perché un pacchetto perso si recupera in circa 1,5 RTT: 73–88 ms con l'RTT di oggi.
- **Limite**: 2 prove per valore. Che i periodi irregolari siano capitati tutti e due a 75 ms potrebbe essere un caso:
  per confermare il minimo servono altre ripetizioni a 75 e 100 ms.

### 3. Punto 4: le ripetizioni, insieme al 09/11

| Scenario | 09/11 | 10/11 | Mediana delle mediane (intervallo), n |
|---|---|---|---|
| Wi-Fi + Tailscale (ripetitore DERP), TCP | 91,4 · 89,6 | 83,0 | **89,6** (83,0–91,4), 3 |
| Wi-Fi + Tailscale (ripetitore DERP), SRT, buffer 2,5 × RTT | 290,9 | 281,4 · 274,5 | **281,4** (274,5–290,9), 3 |
| hotspot + Tailscale, TCP | 78,7 | 70,0 · 79,6 | **78,7** (70,0–79,6), 3 |
| hotspot + Tailscale, SRT | 272,3 (buffer 167 ms, dalle sonde) | 214,5 · 219,0 (buffer 125 fisso) | non si sommano: buffer diversi |
| hotspot senza Tailscale, SRT, buffer 125 ms | 229,0 | 215,1 · 214,7 · 218,1 | **216,6** (214,7–229,0), 4 |
| hotspot senza Tailscale, TCP | — | 72,7 · 71,2 | **72,0** (71,2–72,7), 2 |

Le mediane del 09/11 sono ricalcolate prova per prova con lo stesso metodo di oggi: possono differire di circa 1 ms da
quelle del report del 09/11, che metteva insieme le immagini di tutte le prove.

- Le differenze di pochi ms tra prove uguali sono normali: fino a 10 ms in TCP sull'hotspot, 7–16 ms in SRT sul Wi-Fi.
- **Wi-Fi via ripetitore DERP, affidabilità** (il prof chiede di contarla):
  - su 7 prove Wi-Fi tra il 09/11 e oggi, **1** ha avuto un blocco lungo (circa 30 s, `wifits_srt_01` del 09/11);
  - **4** hanno avuto blocchi brevi, con ritardi fino a 0,8–2,1 s (`wifits_tcp_01`, `wifits_tcp_02` e `wifits_srt_02`
    del 09/11, `wifits_srt_03` di oggi);
  - **1** ha avuto solo rallentamenti fino a 0,3 s (`wifits_tcp_03`);
  - **1** è stata pulita (`wifits_srt_04`).
- **Fasce del prof:**
  - TCP sull'hotspot (70–80 ms) e sul Wi-Fi (83–91 ms): "avvertibile, usabile";
  - SRT sempre sopra 150 ms, anche con il buffer minimo (167 ms a 75 ms, 194 ms a 100 ms): "inutilizzabile". SRT costa
    sempre il suo buffer più circa 70 ms di RTT e ponti.

### 4. Punto 7c: eduroam senza Tailscale

**Esito: nessun collegamento.**
- **Diretto**: il 09/11 erano bloccate tutte le porte provate (TCP e UDP). Oggi sono bloccati di nuovo la TCP 8765/8766
  e SRT su UDP 1234.
- **Con eduVPN** (profilo "VPN PoliTO", WireGuard su TCP): TCP 8765/8766 bloccati, SRT `connection time out`. Al ponte
  del server non è arrivato niente.
- Da eduroam non risponde nemmeno OME (192.0.2.112) sulle porte 22, 80, 443 e 3389. Eduroam non lascia passare né ping
  né traceroute (nessun salto risponde), quindi non si vede dove sta il filtro.

L'unica strada da eduroam resta Tailscale attraverso il ripetitore DERP. Le 4 prove "eduroam senza Tailscale" previste
al 7c.5 non si possono fare. Per farle servirebbe chiedere all'Area IT di aprire eduroam (o eduVPN) verso 192.0.2.117.

### 5. Punto 7a (sui dati del 09/11, senza misure nuove)

Verificato: le MANO senza "applicata" sono **sostituite** prima di essere disegnate.
- In `hotspot5g_tcp_01` del 09/11, 134 MANO su 2694 (5,0 %) sono arrivate al visore ma non sono state disegnate.
- Il 94 % di queste è seguito da un'altra MANO entro 16,7 ms, cioè un fotogramma del visore.
- In SRT succede allo 0,5 % delle MANO.
- In TCP le MANO arrivano "a coppie" 6 volte più spesso che in SRT (15,4 % contro 2,6 % degli intervalli sotto 16,7 ms).

Il visore registra già ricevuta e "mostrato": per il D5.3 l'indicatore si può chiamare "MANO mostrate" senza modificare
niente.

### 6. Le reti

| Rete | Indirizzo del PC paziente (subnet, gateway) | Verso il server | Il server vede |
|---|---|---|---|
| Wi-Fi eduroam | 172.26.53.7 /23, gateway 172.26.52.1 | Tailscale via ripetitore DERP Parigi | 100.64.0.2 (Tailscale del PC paziente) |
| hotspot del telefono | 172.20.10.3 /28, gateway 172.20.10.1 | Tailscale diretto, 192.0.2.117:41641 | 100.64.0.2 |
| hotspot del telefono, senza Tailscale | 172.20.10.3 /28, gateway 172.20.10.1 | diretto su 192.0.2.117 (TCP 8765, UDP 1234) | 203.0.113.1 (indirizzo pubblico dell'operatore) |

### 7. Da sapere su questa giornata

- **Bitrate più basso del 09/11**: 5,1 Mbit/s invece di 8,5–8,8 (JPEG di circa 21 KiB invece di 35; dipende da
  inquadratura e luce). Con meno traffico la rete lavora più leggera: va tenuto presente nei confronti con il 09/11 e
  nella scelta dei profili di banda del punto 3.
- **Prima `hotspot5g_srt_B125_01` esclusa**: dopo 4–5 s la rete mobile non ha più portato niente verso il PC per
  qualche secondo; il ponte ha chiuso la sessione a 9 s. Rifatta subito.
- **`hotspot5g_senzats_srt_B125`** ha una prova in più (18:11), completa e uguale alle altre: è tenuta.
- **`wifits_srt_03`**: nei primi 30 secondi circa 413 ms invece di 276, con il ponte del server normale. Non spiegato.
- **Dati del Wi-Fi**: la posizione di Windows sul PC paziente è bloccata da un criterio dell'organizzazione, quindi
  rete, banda e segnale non ci sono.

### 8. Prossimi passi

- **Punto 3** (laboratorio con GW e netem): procedura pronta in `plan/procedura_gw_netem_punto3.md`. Prima vanno
  aggiornati gli script del GW: porta 1234, perdite a raffica, limite di banda.
- **Punto 6**: altre ripetizioni a 75 e 100 ms per confermare il buffer minimo.
- **Punto 7b**: una misura con un telefono Android.
