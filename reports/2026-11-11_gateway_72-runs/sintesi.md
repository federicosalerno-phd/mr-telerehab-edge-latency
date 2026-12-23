# Sintesi

**Punto 3 delle istruzioni del prof (obiettivo O2), 11/11/2026.** 72 prove da 90 s in laboratorio sulla catena con GW
(PC 10.66.1.1 → GW `eno1` 10.66.1.2 / `ens1` 10.66.2.1 → server 10.66.2.2), 18 profili netem × TCP e SRT ×
2 ripetizioni, in ordine alternato, tutte nello stesso pomeriggio (14:41–18:07). Tutte le 72 prove sono complete;
due tentativi falliti sono stati rifatti subito e non entrano nei conti (prova 1 con il visore spento; prova 48 con
una prima connessione al ponte scaduta dopo 9 s).

## Cosa dicono i numeri (fatti)

- **Laboratorio senza disturbi (profilo 01):** latenza percepita 15,3 ms con TCP e 57,6 ms con SRT. La differenza
  viene dai due buffer minimi di SRT (20 ms all'andata e 20 ms al ritorno).
- **Ritardo (profili 01–05):** con TCP la latenza cresce di circa **1 ms per ogni ms di RTT aggiunto** (15 → 116 ms
  da 0 a +100 ms di RTT); con SRT di circa **3,4 ms per ms** (58 → 395 ms), perché il buffer d'andata è 2,5 × RTT e
  si somma all'RTT stesso. TCP resta "inavvertibile" fino a +20 ms di RTT e "avvertibile, usabile" a +50 ms; SRT è
  già "utilizzo difficoltoso" a +20 ms e "inutilizzabile" da +50 ms.
- **Jitter (25 ms ± 5/10/20 ms per verso):** TCP 76 / 90 / 136 ms, SRT 234 / 245 / 311 ms. Con SRT le due ripetizioni
  differiscono di più (es. 261 e 226 ms con ± 10 ms), perché il buffer viene dalle tre sonde, che il jitter fa variare.
- **Perdita casuale (0,1 / 0,5 / 1 / 2 %):** TCP regge solo allo 0,1 % (mediana 68 ms, ma p95 439 ms); dallo 0,5 % la
  mediana va a 284–503 ms e le immagini scendono a 15 / 12 / 10 al secondo, il resto lo butta il PC. **SRT non si
  accorge della perdita:** 221 ms (come senza perdita), 30 immagini al secondo, nessuna immagine buttata; i pacchetti
  mancanti (fino a 1383 per prova) vengono tutti rimandati in tempo.
- **Perdita a raffica (Gilbert-Elliott, 2,35 % e 6,45 % di media):** TCP 435 ms con la prima; con la seconda **la
  sessione cade** in tutte e due le prove (dopo 50,6 s e 17,9 s: per più di 10 s non arriva niente al server, che chiude).
  SRT 222 ms in tutte e due, p95 283 ms con la raffica più forte.
- **Banda (20 / 10 / 8 Mbit/s; il video oggi è circa 8,0 Mbit/s di dati, 8,6 sul filo):** a 20 e 10 Mbit/s nessun
  problema (TCP 78 / 92 ms, SRT 224 / 231 ms). A **8 Mbit/s**, sotto il flusso: TCP tiene la mediana a 100 ms (p95
  612 ms) e butta poche immagini (28 e 19); **SRT arriva a 11,5 s di mediana** (p95 14,3 s), con circa 800 000 rinvii
  per prova, e netem butta il 91 % dei pacchetti SRT verso il server.
- **Caso composito (± 10 ms e 1 % di perdita):** TCP 516 ms e 9 immagini al secondo; SRT 244 ms e 30 immagini al secondo.

## Cosa se ne ricava (interpretazione)

- Con una rete pulita e poco ritardo **TCP è nettamente meglio**: la regola del buffer SRT (2,5 × RTT) costa più di
  tutto il resto della catena. Con questa regola SRT non scende sotto 150 ms appena l'RTT supera circa 25 ms.
- Con la perdita, anche solo dello 0,5 %, **TCP diventa inutilizzabile** (ritrasmissioni in fila, blocco in testa) e
  perde immagini; SRT mantiene il ritmo pieno a un costo fisso. Il collo di bottiglia di SRT è quindi il buffer,
  non la perdita: è il punto 6 del prof (buffer più piccolo).
- Con la banda sotto il flusso, **SRT così configurato non è utilizzabile**: con TLPKTDROP spento non butta mai niente,
  quindi il ritardo si accumula; i rinvii in massa occupano la banda che manca. Servono TLPKTDROP acceso, un limite di
  banda in SRT o un video più leggero. Questa è un'ipotesi da verificare con una prova, non ancora misurata.

## Come sono state fatte le prove (metodo)

- **netem sul GW**, solo sul video: TCP 8765 e UDP 1234 (SRT); i PING degli orologi (8766) restano fuori. Il ritardo è
  **per verso** (RTT aggiunto = 2 × delay). Con il jitter i pacchetti **restano in ordine** (`rate 10gbit`, coda FIFO),
  come negli script del gruppo: per questo il ritardo medio cresce un po' più del valore nominale (il controllo di
  netem del report segnala +29 e +42 ms invece di +25 ms al ritorno con ± 10 e ± 20 ms).
- **Code di netem con la banda:** `limit` = banda · (2,5 · RTT + delay + 4 · jitter) / (1374 B · 8), arrotondato per
  eccesso, con RTT = 2 · delay + 2 ms: 283 / 142 / 113 pacchetti a 20 / 10 / 8 Mbit/s (formula del gruppo, k = 2,5,
  pacchetti da 1374 B).
- **SRT:** buffer d'andata 2,5 × mediana delle tre sonde (minimo 20 ms), ritorno 20 ms, TLPKTDROP spento. Regola delle
  sonde rispettata: in nessuna prova una sonda supera 3 volte la mediana delle altre due.
- **Latenza percepita:** stima dalle ricevute del visore (vedi la sezione in testa); mediana e p95 sulle immagini delle
  due prove insieme, calcolate da `report_netem.py` come per il 9/11. Le catture del GW danno i tempi dentro il GW
  solo per TCP: per SRT i tempi vengono da PC e server, le catture danno bitrate e perdita.
- **Nomi delle prove:** nel report ci sono i nomi dei file (`vid-onnx_pNN-…` = TCP, `srt_pNN-…` = SRT); i nomi del
  prof (`lab_tcp_pNN_RR`, `lab_srt_pNN_RR`) sono nell'appendice "Punto 3: le 72 prove una per una".

## Limiti

- Due ripetizioni per profilo: bastano per differenze di decine di ms, non per pochi ms.
- Le due prove TCP del profilo 14 sono finite prima: `report_netem.py` le esclude, quindi in tabella i valori (†)
  vengono dalle singole prove e contano solo 50 s e 18 s di video.
- I rinvii TCP sono i contatori di tutto il PC (`netstat -s`), non solo della connessione del video.
- La latenza percepita non comprende il disegno sullo schermo del visore (almeno un fotogramma, 16,7 ms a 60 Hz).

## Cosa fare dopo

1. **Punto 6 (buffer SRT più piccolo)** in laboratorio, sugli stessi profili con perdita (09–14), per trovare il buffer
   più piccolo che tiene ancora 30 immagini al secondo.
2. **Una prova SRT a 8 Mbit/s con TLPKTDROP acceso** (o con un limite di banda in SRT), per vedere se il ritardo si
   ferma invece di accumularsi.
3. Usare la tabella che segue per il D5.3 (5.1.6 e 5.1.8).

## Punto 3: la tabella del prof (§3.5)

Una riga per profilo netem, TCP e SRT affiancati. Latenza percepita = t1 → MANO arrivata nel visore (la stessa stima della sezione in testa al report): mediana (p95) in ms sulle immagini delle **due prove insieme**, calcolata da report_netem.py come il 9/11; tra parentesi quadre le mediane delle due prove da sole. Fasce del prof sulla mediana. Il ritardo netem vale **per verso**: l'RTT aggiunto è il doppio.

| Profilo | netem per verso (RTT aggiunto) | TCP: mediana (p95) [prova 1; prova 2] | Fascia TCP | SRT: mediana (p95) [prova 1; prova 2] | Fascia SRT |
|---|---|---|---|---|---|
| 01 | nessuno (+0) | **15,3** (17,8) [15,0; 15,5] | inavvertibile | **57,6** (61,5) [57,5; 57,8] | avvertibile, usabile |
| 02 | delay 5ms (+10) | **25,4** (28,5) [25,3; 25,4] | inavvertibile | **80,6** (85,1) [80,1; 80,9] | avvertibile, usabile |
| 03 | delay 10ms (+20) | **35,5** (38,7) [35,5; 35,6] | inavvertibile | **117,2** (122,3) [117,1; 117,4] | utilizzo difficoltoso |
| 04 | delay 25ms (+50) | **65,9** (70,2) [66,2; 65,6] | avvertibile, usabile | **221,7** (226,0) [221,7; 221,8] | inutilizzabile |
| 05 | delay 50ms (+100) | **115,6** (119,1) [115,6; 115,6] | utilizzo difficoltoso | **395,4** (399,5) [394,9; 395,9] | inutilizzabile |
| 06 | delay 25ms 5ms distribution normal (+50) | **75,7** (85,6) [75,6; 75,9] | avvertibile, usabile | **233,7** (245,2) [219,3; 242,8] | inutilizzabile |
| 07 | delay 25ms 10ms distribution normal (+50) | **90,4** (118,2) [91,3; 89,6] | avvertibile, usabile | **244,8** (265,1) [261,4; 225,5] | inutilizzabile |
| 08 | delay 25ms 20ms distribution normal (+50) | **136,0** (174,8) [136,5; 135,3] | utilizzo difficoltoso | **310,7** (336,1) [309,3; 328,6] | inutilizzabile |
| 09 | delay 25ms loss 0.1% (+50) | **67,7** (439,2) [67,0; 82,9] | avvertibile, usabile | **222,2** (226,1) [222,6; 221,6] | inutilizzabile |
| 10 | delay 25ms loss 0.5% (+50) | **284,2** (601,3) [392,3; 204,4] | inutilizzabile | **220,6** (225,1) [220,5; 220,6] | inutilizzabile |
| 11 | delay 25ms loss 1% (+50) | **502,6** (1 036,1) [361,8; 811,4] | inutilizzabile | **220,6** (225,6) [220,7; 220,5] | inutilizzabile |
| 12 | delay 25ms loss 2% (+50) | **474,6** (664,5) [488,7; 472,0] | inutilizzabile | **220,4** (233,9) [220,0; 220,7] | inutilizzabile |
| 13 | delay 25ms loss gemodel 1% 30% 70% 0.1% (+50) | **434,8** (818,4) [509,5; 397,9] | inutilizzabile | **221,7** (235,1) [221,5; 221,9] | inutilizzabile |
| 14 | delay 25ms loss gemodel 2% 20% 70% 0.1% (+50) | **642,5** (3 323,3) † [830,6; 454,4] | inutilizzabile | **222,6** (282,6) [222,9; 222,3] | inutilizzabile |
| 15 | delay 25ms rate 20mbit (+50) | **78,3** (81,5) [77,8; 78,7] | avvertibile, usabile | **223,8** (227,3) [222,6; 224,6] | inutilizzabile |
| 16 | delay 25ms rate 10mbit (+50) | **92,1** (95,3) [91,7; 92,8] | avvertibile, usabile | **231,1** (234,2) [230,7; 231,5] | inutilizzabile |
| 17 | delay 25ms rate 8mbit (+50) | **100,4** (612,0) [100,4; 100,4] | utilizzo difficoltoso | **11 495,9** (14 273,2) [11 513,1; 11 472,3] | inutilizzabile |
| 18 | delay 25ms 10ms loss 1% (+50) | **516,1** (866,2) [409,0; 668,7] | inutilizzabile | **244,3** (260,4) [254,9; 219,5] | inutilizzabile |

Immagini e perdite, prova 1 / prova 2. *Img/s*: immagini al secondo inviate dal PC (per una prova finita prima: immagini inviate / durata della prova). *Buttate*: immagini che il PC non è riuscito a spedire in tempo. *Rinvii TCP*: segmenti ritrasmessi su quelli trasmessi da tutto il PC durante la prova (`netstat -s`). *Mancanti SRT*: pacchetti del video che il ponte del server ha visto mancare (rimandati dal ponte del PC tra parentesi); SRT li recupera tutti, perché i ponti non buttano mai un pacchetto (TLPKTDROP spento).

| Profilo | TCP img/s | TCP buttate | Rinvii TCP | SRT img/s | SRT buttate | Mancanti SRT (rimandati) |
|---|---|---|---|---|---|---|
| 01 | 30,0 / 30,0 | 0 / 0 | 0 % / 0 % | 30,0 / 30,0 | 0 / 0 | 0 (0) / 0 (0) |
| 02 | 30,0 / 30,0 | 0 / 0 | 0 % / 0 % | 30,0 / 30,0 | 0 / 0 | 0 (0) / 0 (0) |
| 03 | 30,0 / 30,0 | 0 / 0 | 0 % / 0 % | 30,0 / 30,0 | 0 / 0 | 0 (0) / 0 (0) |
| 04 | 30,0 / 30,0 | 0 / 0 | 0 % / 0 % | 30,0 / 30,0 | 0 / 0 | 0 (0) / 0 (0) |
| 05 | 30,0 / 30,0 | 4 / 3 | 0 % / 0 % | 30,0 / 30,0 | 0 / 0 | 0 (0) / 0 (0) |
| 06 | 30,0 / 30,0 | 0 / 0 | 0 % / 0 % | 30,0 / 30,0 | 0 / 0 | 0 (0) / 0 (0) |
| 07 | 30,0 / 30,0 | 1 / 0 | 0 % / 0 % | 30,0 / 30,0 | 0 / 0 | 0 (0) / 0 (0) |
| 08 | 30,0 / 30,0 | 3 / 3 | 0 % / 0 % | 30,0 / 30,0 | 0 / 0 | 0 (0) / 0 (0) |
| 09 | 29,6 / 28,9 | 38 / 103 | 0,062 % / 0,0888 % | 30,0 / 30,0 | 0 / 0 | 70 (140) / 69 (136) |
| 10 | 15,2 / 15,8 | 1 324 / 1 278 | 0,4 % / 0,34 % | 30,0 / 30,0 | 0 / 0 | 336 (670) / 326 (657) |
| 11 | 11,9 / 12,2 | 1 628 / 1 599 | 0,65 % / 0,65 % | 30,0 / 30,0 | 0 / 0 | 691 (1 385) / 687 (1 373) |
| 12 | 9,4 / 10,2 | 1 849 / 1 780 | 1,35 % / 1,34 % | 30,0 / 30,0 | 0 / 0 | 1 383 (2 816) / 1 282 (2 606) |
| 13 | 11,0 / 11,6 | 1 704 / 1 654 | 1,53 % / 1,53 % | 30,0 / 30,0 | 0 / 0 | 1 543 (3 197) / 1 440 (2 996) |
| 14 | 3,0 / 3,4 | 1 358 / 460 | 3,21 % / 3,86 % | 30,0 / 30,0 | 0 / 0 | 4 111 (8 845) / 4 158 (8 820) |
| 15 | 30,0 / 30,0 | 0 / 0 | 0,00127 % / 0 % | 30,0 / 30,0 | 0 / 0 | 0 (0) / 0 (0) |
| 16 | 30,0 / 30,0 | 0 / 0 | 0 % / 0 % | 30,0 / 30,0 | 0 / 0 | 0 (0) / 0 (0) |
| 17 | 29,7 / 29,8 | 28 / 19 | 2,38 % / 1,88 % | 28,8 / 28,8 | 108 / 108 | 38 345 (804 318) / 37 704 (794 314) |
| 18 | 9,6 / 9,0 | 1 816 / 1 874 | 0,7 % / 0,68 % | 30,0 / 29,9 | 0 / 0 | 711 (1 490) / 669 (1 408) |

Prove con qualcosa da sapere:

- lab_tcp_p14_01 (`vid-onnx_p14-r25ge2_01`): chiusa dal server dopo 50,6 s (img/s = inviate / durata della prova).
- lab_tcp_p14_02 (`vid-onnx_p14-r25ge2_02`): chiusa dal server dopo 17,9 s (img/s = inviate / durata della prova).
- vid-onnx_p14-r25ge2_01: esclusa da report_netem.py (prova finita prima del tempo (motivo: server)).
- vid-onnx_p14-r25ge2_02: esclusa da report_netem.py (prova finita prima del tempo (motivo: server)).
- † report_netem.py ha escluso tutte le prove dello scenario perché finite prima: mediana = media delle mediane delle singole prove, p95 = il più alto (dal run_info.json del PC paziente).

![Latenza percepita in funzione dell'RTT aggiunto (profili 01-05): punto = mediana, barretta = p95, sfondi = fasce del prof.](grafico_punto3_rtt.png)

![Latenza percepita con jitter, perdita e banda (25 ms per verso; scala logaritmica): punto = mediana, barretta = p95. Il profilo 18 (jitter e perdita insieme) è solo in tabella.](grafico_punto3_disturbi.png)

![Immagini al secondo inviate dal PC, per profilo: barra = media delle due prove, trattini = le due prove.](grafico_punto3_immagini.png)
