**Cosa si è misurato.** 32 prove valide da 90 secondi, con la catena completa: videocamera USB → ZBOOK → GW (netem) → server IA → ZBOOK → visore (cavo USB-C, modo DIRETTA). Ogni prova ha circa 2690 immagini a 30 img/s (meno solo dove TCP crolla). Due blocchi:

- **le configurazioni del server, senza netem**: come il 03/11 (`imm-tf`), poi una cosa cambiata alla volta;
- **la rete con netem**, con il server più veloce (`vid-onnx`): video su TCP (come sempre) e video su SRT (UDP, buffer = 2,5 × RTT come chiesto).

Fino alle 17:10 ogni prova è stata fatta due volte: le due ripetizioni sono venute quasi uguali (meno di 1 ms di differenza a rete stabile). Dopo, per i tempi, una prova sola per scenario.

### 1. Il server: da 32,5 a 15 ms di latenza percepita

| Configurazione | MediaPipe | Rete neurale (LSTM) | Latenza percepita (t1 → MANO al visore) | GIUDIZIO al PC (t1 → t12) |
|---|---|---|---|---|
| `imm-tf` (come il 03/11) | modo immagine, 26,3 ms | TensorFlow, 23,0 ms | 32,5 ms | 54,9 ms |
| `vid-tf` | **modo video, 9,3 ms** | TensorFlow, 20,7 ms | 15,0 ms | 35,2 ms |
| `imm-onnx` | modo immagine, 20,8 ms | **ONNX su CPU, 3,3 ms** | 26,6 ms | 29,4 ms |
| **`vid-onnx`** | **modo video, 9,3 ms** | **ONNX su CPU, 3,3 ms** | **15,0 ms** | **17,6 ms** |

Mediane. Le due leve si sommano: il modo video taglia MediaPipe da 26 a 9 ms, ONNX taglia la LSTM da circa 21 a 3 ms (stesse decisioni della rete originale, verificato il 04/11). Con `vid-onnx` la latenza percepita è 15 ms (p95 19 ms), dentro l'obiettivo dei 15 ms fissato il 24/10, e il GIUDIZIO arriva in 17,6 ms invece di 54,9.

- **GPU**: provata il 04/11 e oggi all'avvio. Con CUDA gli strati LSTM (con attivazione relu) restano sulla CPU e servono 10 copie CPU ↔ GPU; con DirectML la rete va tutta sulla GPU ma impiega 11,5–13 ms invece di 3,3. La rete è piccola e arriva un'immagine ogni 33 ms: la GPU passa più tempo a ricevere i dati e a "svegliarsi" che a calcolare. Per questo le prove `gpu` non sono state fatte: per questo carico la GPU non conviene.
- **Visore in FLUIDA**: la MANO arriva sempre in 15 ms, ma il visore la tiene nel suo buffer anti-jitter: mano applicata nella scena 64 ms invece di 24 (circa 40 ms in più per avere un movimento regolare).

### 2. La rete: TCP contro SRT

Latenza percepita, mediana (95° percentile) in ms, e immagini al secondo arrivate al server:

| netem (su andata e ritorno) | TCP | SRT (buffer 2,5 × RTT) |
|---|---|---|
| nessuno (RTT 2 ms) | **15,0** (19,1), 30 img/s | 71,3 (83,5), 30 img/s |
| solo perdita 1 % | **16,2** (30,7), 30 img/s | 71,4 (83,6), 30 img/s |
| 10 ms | 35,3 (38,9), 30 img/s | — |
| 10 ms + perdita 1 % | **97,6** (195,1), 29,5 img/s | 131,6 (**143,5**), 30 img/s |
| 50 ± 5 ms | **124,9** (135,3), 30 img/s | 416,8 (429,2), 30 img/s |
| 50 ± 5 ms + perdita 0,01 % | **125,0** (136,3), 29,9 img/s | 424,7 (437,8), 29,9 img/s |
| 50 ± 5 ms + perdita 0,1 % | 457,9 (673,8), **22,9 img/s** | **416,8** (429,1), 30 img/s |
| 50 ± 5 ms + perdita 1 % | 907,1 (2107,6), **7,4 img/s** | **399,4** (435,6), 30 img/s |
| 50 ± 5 ms + perdita 1 %, immagini 320×240 | 642,2 (1006,2), 19,7 img/s | — |

**TCP.** Il ritardo di netem si somma due volte (andata e ritorno): 10 ms → +20 ms, 50 ms → +110 ms (10 ms in più per il jitter: un'immagine viaggia in circa 20 pacchetti e TCP la consegna quando arriva il più lento). La perdita da sola quasi non pesa (16 ms): con RTT di 2 ms un pacchetto perso si rimanda subito. **TCP crolla quando perdita e RTT si sommano**: il massimo che TCP regge è circa MSS / RTT × 1,22 / √p (formula di Mathis). Il video chiede circa 7,5 Mbit/s:

- RTT 100 ms e 0,01 % → circa 14 Mbit/s: regge (125 ms, come senza perdita);
- RTT 100 ms e 0,1 % → circa 4,5 Mbit/s: non regge, il PC ne ha spedite 5,0 e ha buttato un'immagine su quattro;
- RTT 100 ms e 1 % → circa 1,4 Mbit/s: crollo, 1,7 Mbit/s spediti, 7 img/s, quasi un secondo di latenza; anche a 320×240 (2,4 Mbit/s richiesti) non basta;
- RTT 22 ms e 1 % → circa 6,5 Mbit/s: al limite, mediana 98 ms ma code fino a 195 ms.

**SRT.** Porta sempre tutte le 30 immagini al secondo, senza buttarne nessuna, e la latenza resta stabile: i pacchetti persi vengono richiesti e rimandati (in appendice: con l'1 % il server ne ha visti mancare circa 615 su 59 000 per prova). Con la perdita la coda cresce di poco: il p95 sta 12 ms sopra la mediana senza perdita e 36 ms sopra con l'1 %, perché qualche rinvio arriva dopo la scadenza del buffer e fa aspettare il flusso. Il prezzo è il buffer: circa 2,5 × RTT più circa 16 ms dei ponti, cioè +56 ms senza netem e circa +290 ms con 50 ± 5 ms. **SRT conviene solo dove TCP crolla** (perdita da 0,1 % in su con RTT di 100 ms): lì dimezza la latenza e tiene il ritmo. Con RTT corto (10 ms + 1 %) TCP ha la mediana più bassa, SRT la coda più corta.

Con le fasce del prof (sotto 50 ms non percepibile, oltre 150 ms inaccettabile), con 50 ms di ritardo per verso nessuna delle due soluzioni resta sotto i 150 ms: con il buffer a 2,5 × RTT SRT parte già da circa 400 ms. Una prova utile: SRT con un buffer più piccolo (per esempio 1,5 × RTT, o con FEC) negli scenari con perdita.

### 3. Da sapere su questa giornata

- **Videocamera** (SV-USB8MP02G-SFV, USB 2.0): arriva al massimo a 30 img/s, quindi la configurazione a 60 img/s è saltata. Con l'esposizione automatica scendeva a 12,5 img/s (come il 26/10 e il 03/11): con l'esposizione manuale (-5, circa 31 ms) e la compensazione della luce scarsa spenta dà 30 img/s fissi. Sopra 640×480 resta non compressa (YUY2) e scende a 9 img/s: il video per lo studio della risoluzione è rimandato, dopo una correzione del programma per forzare MJPG.
- **Visore**: dopo l'installazione di Tailscale sullo ZBOOK i pacchetti per il visore uscivano dalla scheda di Tailscale. Risolto con una rotta per l'indirizzo del visore sul cavo USB-C. La prima prova `imm-tf_normale_01` (visore senza dati, mano inquadrata solo nel 40 % delle immagini) è esclusa e rifatta.
- **Nomi**: la prova delle 15:09 è stata lanciata con il nome `imm-tf_normale_02` ma con il server `vid-tf`: è stata rinominata `vid-tf_normale_01` (originale conservato).
- **Saltati**: la serie netem con `imm-tf` (non serve più: il crollo di TCP dipende dalla rete, non dal server), le prove Wi-Fi e 5G (domani).
- **"Da controllare" (sezione 8)**: la crescita di circa 1 ms di "rete + GW" con la sola perdita è reale (i pacchetti ritrasmessi); l'avviso sugli orologi di `imm-tf_normale_01` tocca solo le stime in un verso, non i tempi totali.
