# SERVER IA — blocco "AI Server" della catena di tele-riabilitazione

> **QUESTA È LA COPIA GPU (`SERVER IA GPU`, 04/11/2026).** Il server delle misure resta `..\SERVER IA` con il
> venv `..\rete6g\venv`: qui niente lo tocca. Le novità della copia sono nella sezione
> [Copia GPU](#copia-gpu-la-lstm-con-onnx-runtime) qui sotto; il resto del README è quello del server originale.

## Copia GPU: la LSTM con ONNX Runtime

### Avvio con un comando

Dalla cartella `SERVER IA GPU`:

```
.venv_gpu\Scripts\python.exe server_ia.py --nome-prova veloce_30fps --motore-lstm onnx-cpu --modalita-mano video   (consigliato)
.venv_gpu\Scripts\python.exe server_ia.py --nome-prova gpu_30fps --motore-lstm onnx-cpu
.venv_gpu\Scripts\python.exe server_ia.py --nome-prova gpu_30fps --motore-lstm onnx-gpu
..\rete6g\venv\Scripts\python.exe server_ia.py --nome-prova tf_30fps          (come oggi: --motore-lstm tf)
```

| `--motore-lstm` | Chi calcola la LSTM | Dove | Python da usare |
|---|---|---|---|
| `tf` (predefinito) | TensorFlow + tf_keras, file `.h5`: identico al server in uso | CPU | `..\rete6g\venv` |
| `onnx-cpu` (**consigliato**) | ONNX Runtime, file `modelli\lstm_gesti.onnx` | CPU, 1 thread (`--thread-lstm`) | `.venv_gpu` |
| `onnx-gpu` | ONNX Runtime con la scheda NVIDIA. Con CUDA (`.venv_gpu`) gli strati LSTM restano sulla CPU (vedi sotto); con DirectML (`.venv_dml`) va tutto sulla GPU | GPU, CPU se manca la GPU (con un avviso) | `.venv_gpu` |

- Il file `.onnx` si crea da solo all'avvio se manca, o se il `.h5` è cambiato: dentro c'è l'impronta (SHA-256)
  del `.h5`. A mano: `.venv_gpu\Scripts\python.exe converti_lstm_onnx.py`.
- All'avvio ogni motore ONNX viene confrontato con il calcolo in numpy su due finestre. Se la differenza supera
  1e-4 il server non parte.
- Nel terminale compare `LSTM pronta: motore ..., provider ..., LSTM sulla GPU: sì/no`. In `run_info.json` la
  voce `motore_lstm` dice motore, provider, nodi del grafo per provider, versione di ONNX Runtime e
  l'eventuale ricaduta.
- Si usano le stesse porte del server vero (8765/8766). **Non avviare la copia mentre il server delle misure è
  acceso**: le porte sarebbero occupate. Per le prove in parallelo: `--porta 8775 --porta-orologio 8776`.

### Perché `onnx-cpu` e non la GPU, per la LSTM (misurato il 04/11 su questo PC)

La nostra LSTM usa l'attivazione **relu**:
- **CUDA** (onnxruntime-gpu) sa fare la LSTM solo con tanh. ONNX Runtime quindi rimanda da solo i 5 strati LSTM
  sulla CPU e sulla GPU lascia solo i 4 Dense, con copie avanti e indietro.
- **DirectML** (onnxruntime-directml, venv `.venv_dml`) la fa tutta sulla GPU e dà numeri giusti, ma è più lento:
  - per una finestra sola servono più passi in fila che lavoro in parallelo, e la GPU qui conviene poco;
  - tra una chiamata e l'altra (33 ms) la scheda torna al minimo, 210 MHz in P8;
  - DirectML tiene occupato un core della CPU mentre aspetta la GPU.
- Una prova con la stessa rete in **tanh** (riaddestrata) su CUDA/cuDNN: 7,2 ms contro 1,9 ms della CPU. Anche
  riaddestrare la rete non renderebbe conveniente la GPU per la LSTM.

**LSTM da sola** (`benchmark_lstm.py`, 600 chiamate a 30 al secondo, finestre della mano disegnata):

| Motore | Mediana | p95 | CPU usata per chiamata |
|---|---|---|---|
| TensorFlow (`tf`, come oggi) | 20,5 ms | 25,5 ms | ~49 ms (≈ 2,5 core occupati) |
| ONNX Runtime CPU, 1 thread (`onnx-cpu`) | 3,3 ms | 4,2 ms | ~3 ms (1 core) |
| ONNX Runtime CPU, 2 thread | 2,6 ms | 3,0 ms | — |
| ONNX Runtime CUDA (`onnx-gpu`, LSTM sulla CPU) | 6,7 ms | 9,3 ms | ~3,4 ms |
| ONNX Runtime DirectML (`onnx-gpu`, tutto sulla GPU) | 11,5–13,1 ms | 14,1 ms | ~10 ms (attesa attiva) |

Uguaglianza dei numeri (`controllo_lstm.py`, 86 finestre: casuali, senza mano, mano disegnata vista da MediaPipe):
differenza massima delle probabilità rispetto a Keras 4,7e-6 (CPU), 4,8e-6 (CUDA), 1,2e-5 (DirectML); gesto e
decisione con la soglia 0,6 uguali nel 100% delle finestre.

**Server intero** (`benchmark_server.py`): video della mano disegnata, 30 img/s, client sullo stesso PC,
2 giri da 30 s per motore in ordine alternato, `--passo-lstm 1`. Mediana / p95 in ms:

| Fase | MediaPipe `immagine`: tf | `immagine`: onnx-cpu | `immagine`: onnx-gpu (CUDA) | MediaPipe `video`: tf | `video`: onnx-cpu | `video`: onnx-gpu (CUDA) |
|---|---|---|---|---|---|---|
| MediaPipe | 23,7 / 28,3 | 20,9 / 23,4 | 20,6 / 21,6 | 9,3 / 10,2 | 9,2 / 9,7 | 9,2 / 9,7 |
| **t5−t4 (MANO)** | 26,1 / 31,0 | 22,8 / 26,0 | 22,5 / 23,5 | 11,1 / 12,1 | **11,0 / 11,6** | 11,1 / 11,6 |
| LSTM | 21,2 / 23,9 | 3,3 / 4,0 | 7,6 / 9,8 | 16,7 / 18,2 | 3,3 / 3,5 | 8,2 / 10,2 |
| **t6−t4 (GIUDIZIO)** | 48,6 / 55,1 | 26,8 / 30,4 | 31,0 / 33,4 | 28,5 / 31,1 | **15,0 / 15,7** | 20,0 / 22,3 |
| t11−t1 al client (MANO, stesso PC) | 26,7 / 31,6 | 23,4 / 26,6 | 23,1 / 24,1 | 11,7 / 12,7 | 11,6 / 12,2 | 11,7 / 12,3 |
| LSTM saltate | 5 | 0 | 0 | 6 | 0 | 0 |

Circa 1680 giudizi per motore, mano trovata nel 100% delle immagini. In sintesi:
- con `onnx-cpu` il GIUDIZIO arriva circa 22 ms prima in modo `immagine` e circa 13 ms prima in modo `video`;
- in modo `immagine` anche la MANO guadagna circa 3 ms, perché la LSTM non toglie più CPU a MediaPipe;
- MediaPipe resta la voce più grande: circa 21 ms in modo `immagine`, circa 9 ms in modo `video`.

Attenzione, la mano è disegnata: con una mano vera MediaPipe può costare un po' di più. Va ripetuto con un video
vero.

### File nuovi della copia

| File | Cosa fa | Python |
|---|---|---|
| `motore_lstm.py` | sceglie il motore della LSTM (`--motore-lstm`), le ricadute, il controllo d'avvio | tutti |
| `converti_lstm_onnx.py` | `.h5` → `.onnx` scritto a mano (h5py + onnx, senza TensorFlow) e lo stesso calcolo in numpy | `.venv_gpu` |
| `controllo_lstm.py` | `riferimento`: finestre e probabilità di Keras; `confronta`: ONNX (CPU/GPU) e numpy contro Keras | rete6g / `.venv_gpu`, `.venv_dml` |
| `benchmark_lstm.py` | tempo e CPU della LSTM da sola, per motore, al ritmo del server | tutti |
| `benchmark_server.py` | il server intero con ogni motore (porte 8775/8776) e `client_prova.py` con un video | `.venv_gpu` |
| `genera_video_mano.py` | video con la mano disegnata che si muove (per le prove senza webcam) | `.venv_gpu` |
| `sicurezza_misure.py` | i benchmark non partono se il server delle misure è acceso (processo o porte 8765/8766) | tutti |
| `verifica_gpu.py` | quali strade GPU funzionano qui (CUDA, DirectML, TensorFlow, MediaPipe, WSL2) e con quali versioni | `.venv_gpu` |
| `ispeziona_mediapipe.py` | le due reti dentro `hand_landmarker.task`: operatori e tempi sulla CPU | rete6g |
| `tflite_a_onnx.py` | **prototipo**: le due reti di MediaPipe riscritte in ONNX (`modelli\mano_rilevatore.onnx`, `modelli\mano_punti.onnx`), senza il contorno di MediaPipe | `.venv_gpu` (legge lo schema TFLite da rete6g) |
| `prova_mediapipe_onnx.py` | `riferimento`: uscite delle reti TFLite originali; `confronta`: le reti ONNX su CPU e CUDA, numeri e tempi | rete6g / `.venv_gpu` |
| `requirements_gpu.txt` | pacchetti di `.venv_gpu` (stesse versioni del server + onnxruntime-gpu con CUDA 13 e cuDNN 9) | — |
| `modelli\lstm_gesti.onnx`, `modelli\riferimento_keras.npz` | la LSTM in ONNX; finestre e probabilità di Keras per i controlli | — |

I due venv (nessuna installazione di sistema, tutto da PyPI):
- `.venv_gpu`: `requirements_gpu.txt` (circa 3 GB per via delle librerie NVIDIA).
- `.venv_dml`: solo per le prove con DirectML: `onnxruntime-directml==1.24.4 numpy==2.4.4 protobuf==7.34.1
  h5py==3.14.0`. Non ha MediaPipe: il server non gira lì.

### Comandi delle prove

```
.venv_gpu\Scripts\python.exe verifica_gpu.py
..\rete6g\venv\Scripts\python.exe -B controllo_lstm.py riferimento
.venv_gpu\Scripts\python.exe controllo_lstm.py confronta
.venv_dml\Scripts\python.exe controllo_lstm.py confronta
..\rete6g\venv\Scripts\python.exe -B benchmark_lstm.py --motori tf
.venv_gpu\Scripts\python.exe benchmark_lstm.py --motori onnx-cpu,onnx-gpu --thread 1,2
.venv_gpu\Scripts\python.exe genera_video_mano.py
.venv_gpu\Scripts\python.exe benchmark_server.py --secondi 30 --giri 2 --modalita-mano immagine
.venv_gpu\Scripts\python.exe -m unittest discover -s tests
```

### MediaPipe sulla GPU (prototipo delle sole reti)

Le due reti di `hand_landmarker.task` riscritte in ONNX danno le stesse uscite di TFLite: 2e-4 px. Su CUDA si
toglie il TF32 (`use_tf32=0`). Tempi della sola parte "reti" (rilevatore + punti):
- ONNX Runtime CPU con 4 thread: 12,4 ms;
- CUDA con la GPU "calda" (una chiamata dopo l'altra): 5,3 ms;
- CUDA al ritmo vero di 30 Hz: 9,6–12,3 ms.

A 30 Hz la scheda non resta pronta tra un'immagine e l'altra.
Il contorno di MediaPipe non c'è ancora: ancore, ritaglio, inseguimento e filtri. Strade, impegno, rischi e
raccomandazione sono in `..\plan\gpu_server_20261104.md`.

```
..\rete6g\venv\Scripts\python.exe -B ispeziona_mediapipe.py
.venv_gpu\Scripts\python.exe tflite_a_onnx.py
..\rete6g\venv\Scripts\python.exe -B prova_mediapipe_onnx.py riferimento
.venv_gpu\Scripts\python.exe prova_mediapipe_onnx.py confronta
```

### Controlli automatici della copia

167 test con `.venv_gpu\Scripts\python.exe -m unittest discover -s tests`: i 120 del server più quelli nuovi
(conversione, motori, ricadute, file .onnx rovinati, sicurezza delle misure, benchmark, prototipo MediaPipe).
Con il Python di rete6g i test di ONNX vengono saltati. In `.venv_dml` gira anche il test DirectML:
`.venv_dml\Scripts\python.exe -m unittest discover -s tests -p "test_motore_lstm.py"`.

### Video vero

Con un video vero della mano (registrato sullo ZBOOK con `registra_video_mano.py` e copiato qui):
`benchmark_server.py --video "<percorso>.avi"`. I benchmark controllano da soli che il server delle misure sia
spento: se è acceso non partono (`--forza` solo d'accordo con chi misura).

---

Il server riceve le immagini dal PC paziente, trova i punti della mano, la specchia,
valuta il gesto e rimanda al visore, che è **passivo**, due messaggi già pronti:
**MANO** (flusso verde del disegno) e **GIUDIZIO** (flusso viola).

```
arriva il frame (t4) → decodifica JPEG → MediaPipe: 21 punti della mano
   ├─► specchia + calcola le ossa → manda MANO              (t5, flusso verde)
   └─► finestra di 60 frame → LSTM → esito → manda GIUDIZIO (t6, flusso viola)
```

I due rami lavorano in parallelo, come Scene Update e Movement Assessment nel disegno.
La mano parte sempre subito dopo MediaPipe. La LSTM gira su un thread suo: se è ancora
occupata con la finestra precedente, quel giro si salta invece di fare coda, così il
ritardo non si accumula mai.

Due porte (dal 03/11):

| Porta | Indirizzo | Cosa passa |
|---|---|---|
| 8765 (`--porta`) | `ws://<IP del server>:8765/paziente` | immagini, MANO, GIUDIZIO (ed eventuali PING dei PC vecchi o in ricaduta) |
| 8766 (`--porta-orologio`) | `ws://<IP del server>:8766/orologio` | solo PING e PONG per lo scarto tra gli orologi |

Il netem del gateway ritarda solo la 8765 (video e grafica): i PING sulla 8766 non vengono toccati.

## Cosa c'è nella cartella

| File | Cosa fa | Blocco del disegno |
|---|---|---|
| `server_ia.py` | il server: riceve, elabora, risponde | AI Server |
| `sessione.py` | stato di una sessione, righe dei CSV, riepilogo; quali frame entrano nella finestra della LSTM e quando la LSTM gira | AI Server |
| `servizio_orologio.py` | la porta a parte dell'orologio (8766): un PONG per ogni PING, come sulla connessione principale | cronometri |
| `punti_mano.py` | trova i 21 punti della mano con MediaPipe; modalità `immagine` (predefinita, come l'addestramento) o `video` (mano seguita tra un'immagine e l'altra, più veloce) | Joint Pose Estimation |
| `scena_mano.py` | specchia la mano, calcola posizione e rotazione di ogni osso | Scene Update |
| `valutazione_gesto.py` | LSTM, esercizio scelto dal server, esito | Movement Assessment |
| `protocollo.py` | formato binario dei messaggi e controllo delle immagini in arrivo | flussi blu, verde, viola |
| `orologio.py` | orologio preciso per i timestamp | cronometri t1…t12 |
| `registro_misure.py` | salva i CSV delle misure e le informazioni della prova | — |
| `config.py` | tutti i parametri del server, con i controlli | — |
| `client_prova.py` | finto PC paziente, per provare il server da solo | (solo prove) |
| `prova_offline_mano.py`, `analisi_offline.py` | confronto fuori linea delle due modalità di MediaPipe sulle stesse immagini di un video registrato: tempi, mani trovate, punti, gesti della LSTM, stima di t1→t11 con il gateway | (solo prove) |
| `modelli/` | `model_real_4p_best.h5` (LSTM) e `hand_landmarker.task` (MediaPipe), copiati da `rete6g` | — |
| `tests/` | 120 controlli automatici (`mano_disegnata.py` è una mano finta che MediaPipe riconosce, per i test) | — |
| `misure/` | una cartella per ogni prova; `verifica_*` è il collaudo del server (13/10), `collaudo_pc_paziente_*` le prove con il PC paziente (14/10) | — |

## Come si avvia

Si usa l'ambiente Python già pronto in `rete6g\venv`. Dalla cartella `SERVER IA`:

```
..\rete6g\venv\Scripts\python.exe server_ia.py --nome-prova lab_30fps
..\rete6g\venv\Scripts\python.exe server_ia.py --nome-prova lab_60fps --passo-finestra 2 --passo-lstm 2
```

- Al primo avvio Windows chiede il permesso del firewall: consentire su rete privata/dominio.
  **Il firewall deve lasciar entrare anche la porta TCP 8766** (orologio). Se la regola è per il programma
  (python.exe) va già bene; se è per la porta 8765, va aggiunta la 8766, altrimenti i PC paziente ripiegano
  sui PING nella connessione principale (lo dicono con un WARNING e in `run_info.json`).
- Il caricamento richiede circa 5 secondi; quando compaiono `Orologio pronto: ws://...:8766/orologio` e poi
  `SERVER IA pronto` si può collegare il paziente. Se la porta 8766 è occupata il server lo dice (ERROR) e va
  avanti senza orologio a parte.
- Il PC paziente si collega a `ws://192.0.2.117:8765/paziente` e il server accetta un paziente alla volta.
  La connessione dell'orologio (`/orologio`) è indipendente: si apre prima o dopo, anche da più PC insieme.
- **Il paziente deve mandare qualcosa (immagini o PING) almeno ogni 10 s**, altrimenti la sessione
  si chiude. Così un collegamento caduto non blocca il server per sempre. Con i PING sulla 8766 la sessione
  delle immagini resta aperta grazie alle immagini; anche la connessione dell'orologio si chiude dopo 10 s
  senza PING.
- Camera a 60 fps: `--passo-finestra 2` (vedi "Finestra della LSTM a 60 fps" più sotto).
- Le immagini più grandi di 1920×1080 vengono scartate senza decodificarle. È una protezione:
  un'intestazione JPEG falsa di pochi byte potrebbe altrimenti occupare gigabyte di memoria.
- `Ctrl+C` chiude il server e le connessioni aperte; `--una-sessione` lo chiude da solo quando
  il paziente si scollega (una prova = un avvio).

## Prova senza visore

Con il server acceso, in un secondo terminale:

```
..\rete6g\venv\Scripts\python.exe client_prova.py --sorgente sintetica --secondi 20
..\rete6g\venv\Scripts\python.exe client_prova.py --sorgente webcam --secondi 60
```

- `sintetica`: immagini senza mano. Prova solo la catena: MediaPipe non trova nulla.
- `webcam`: tieni la mano sana davanti alla camera. È la prova realistica.
- Da un altro PC: aggiungere `--server ws://192.0.2.117:8765/paziente`.
- Il programma vero del PC paziente, che gira anche MANO e GIUDIZIO al visore, è in
  `..\PC PAZIENTE\` (vedi il suo README). `client_prova.py` resta per provare il server da solo.

## Cosa viene misurato

| Orario | Dove | Significato |
|---|---|---|
| t1 | PC paziente | il frame compresso parte |
| t4 | server | il frame è arrivato (livello applicazione) |
| t5 | server | parte il messaggio MANO |
| t6 | server | parte il messaggio GIUDIZIO |
| t11 / t12 | PC paziente | arrivano MANO / GIUDIZIO |

File di una prova del server, in `misure/<prova>_<data_ora>/`:
- `server_frame.csv`: una riga per frame, con t1, t4, attesa in coda, decodifica, MediaPipe, scena e t5.
- `server_giudizi.csv`: una riga per giudizio, con durata della LSTM, t6, esercizio, gesto, esito.
- `run_info.json`: parametri, versioni dei programmi, orologio e riepilogo con mediane e 95° percentili.

Il client di prova scrive in `misure/<prova>_client_<data_ora>/`: `client_messaggi.csv` e `client_ping.csv`.

**Tempo di rete senza sincronizzare gli orologi:**

```
rete (andata + ritorno) = (t11 − t1) − (t5 − t4)
```

`t11 − t1` usa solo l'orologio del PC paziente, `t5 − t4` solo quello del server.

**Scarto tra gli orologi:** per separare andata e ritorno serve. Il client manda un PING al
secondo e lo stima come NTP, usando solo il 10% di PING più veloci: gli altri sono rimasti in
coda dietro le immagini e darebbero una stima distorta. Sullo stesso PC risulta 0,02 ms,
contro 0,3 ms prima di questo filtro. Dal 03/11 il PC paziente manda i PING sulla porta 8766
(`servizio_orologio.py`): niente coda dietro le immagini e niente netem. La risposta è identica
a quella della connessione principale: t_b preso all'arrivo del PING, t_c subito prima di spedire
il PONG, nel ciclo asyncio e non nei thread di calcolo; TCP_NODELAY attivo anche qui.
`client_prova.py` manda ancora i PING sulla connessione principale, che continua a rispondere.

**Perché un orologio speciale:** su Windows con Python 3.12, `time.time()` avanza a scatti di
circa 15,6 ms. `orologio.py` legge direttamente `GetSystemTimePreciseAsFileTime`, la funzione
di Windows che usa Python 3.13, con risoluzione sotto il microsecondo. Questa funzione segue
anche le correzioni della sincronizzazione dell'orologio di sistema.

### Prova di collaudo (13/10/2026, questo PC, client e server sullo stesso PC, immagini sintetiche)

| Passo | Mediana | p95 |
|---|---|---|
| Attesa in coda | 0,1 ms | 0,1 ms |
| Decodifica JPEG | 0,7 ms | 0,8 ms |
| MediaPipe (senza mano) | 12,5 ms | 12,9 ms |
| Scena (20 ossa; misurata a parte, con una mano sintetica) | 0,4 ms | — |
| LSTM | 17,4 ms | 18,7 ms |
| Server → MANO (t5 − t4) | 13,6 ms | 14,1 ms |
| Server → GIUDIZIO (t6 − t4) | 31,6 ms | 33,3 ms |
| Totale MANO visto dal client (t11 − t1) | 14,1 ms | 14,7 ms |

Risultato: 600 frame su 600 a 30 immagini/s, nessun giro della LSTM saltato.
**Con una mano vera MediaPipe lavora di più: va rimisurato con la webcam.**

Prima della correzione, chiamando la LSTM direttamente, ogni giudizio richiedeva 480 ms e il
server accumulava secondi di ritardo. Con `model.predict` (il metodo del vecchio server) servono
57 ms. Con il grafo compilato `tf.function` ne bastano 16, con lo stesso risultato numerico.

## Formato dei messaggi (binario, little-endian)

Tutti iniziano con 12 byte: `"PL"` (2) · versione = 1 (1) · tipo (1) · frame_id (uint64).

| Tipo | Dopo l'intestazione | Totale |
|---|---|---|
| 1 FRAME (paziente → server) | t1 (int64) + byte del JPEG | 20 + JPEG |
| 2 MANO (server → paziente → visore) | t1, t4, t5 (int64) · flag (uint8: bit0 mano presente, bit1 specchiata) · n_ossa (uint8) · n_ossa × 7 float32 | 598 byte con 20 ossa |
| 3 GIUDIZIO (server → paziente → visore) | t1, t4, t6 (int64) · esercizio, gesto, esito (int8) · flag (uint8: bit0 stabile) · confidenza (float32) | 44 byte |
| 4 PING (paziente → server) | t_a (int64); il frame_id fa da numero di sequenza | 20 byte |
| 5 PONG (server → paziente) | t_a, t_b, t_c (int64) | 36 byte |
| 6 RICEVUTA (visore → PC paziente) | tipo ricevuto (uint8: 2 MANO, 3 GIUDIZIO) · t_arrivo, t_mostrato, t_invio (int64, orologio del visore; t_mostrato = 0 se non misurato); il frame_id è quello del messaggio ricevuto | 37 byte |

- Orari in nanosecondi dal 1/1/1970.
- Esito: 1 = corretto, 0 = sbagliato, −1 = nessun giudizio. Si ha "nessun giudizio" con un gesto
  incerto, con "nessun gesto" e nei 2 secondi dopo ogni cambio di esercizio, quando la finestra
  contiene ancora il gesto precedente.
- Gesti ed esercizi (numerazione della LSTM): 0 pollice→indice, 1 pollice→medio, 2 pollice→anulare,
  3 pollice→mignolo, 4 chiusura pugno, 5 flessione/estensione pollice, 6 nessun gesto.
  Attenzione: il vecchio sistema mandava al visore i numeri da 1 a 7.

## Per il blocco visore (Unity)

- Unità: metri. Assi Unity: x = destra del paziente, y = su, z = avanti. La mano arriva già specchiata.
- Le posizioni sono relative al centro della mano. Il visore decide dove farla comparire:
  ```csharp
  osso.position = ancora.TransformPoint(new Vector3(x, y, z));
  osso.rotation = ancora.rotation * new Quaternion(qx, qy, qz, qw) * correzione[i];
  ```
- Ogni osso ha l'asse Y lungo l'osso, verso la punta. L'asse Z è verso il lato del palmo,
  perpendicolare all'osso:
  - dita e palmo: Z = osso × asse trasversale della mano (dalla base dell'indice a quella
    del mignolo). Il dito si piega attorno a quell'asse, quindi Z segue la flessione anche nel
    pugno; un controllo automatico lo verifica fino a 170° di flessione;
  - pollice: Z = normale del palmo resa perpendicolare all'osso. In posizioni estreme, con il
    pollice quasi perpendicolare al palmo, può girarsi: va controllato nel visore.
- `correzione[i]` è una rotazione fissa per adattare il modello 3D: si tara una volta.
  Se la mano risulta girata di 180°, c'è anche `--inverti-normale-palmo`.
- `--posizione-camera` dice dove sta la webcam: `frontale` (davanti al paziente, come un portatile)
  o `dall_alto` (sopra la mano). Va verificato guardando nel visore.

Ordine delle 20 ossa nel messaggio MANO e oggetti corrispondenti in `HandTracking.cs`:

| # | Osso | Punti MediaPipe | Oggetto Unity attuale |
|---|---|---|---|
| 0 | palmo | polso → centro del palmo | `palm` |
| 1 | pollice_metacarpo | 1 → 2 | — |
| 2 | pollice_prossimale | 2 → 3 | `thumbDistal` |
| 3 | pollice_distale | 3 → 4 | `thumbtip` |
| 4 | indice_metacarpo | 0 → 5 | — |
| 5 | indice_prossimale | 5 → 6 | `indexMiddle` |
| 6 | indice_intermedia | 6 → 7 | `indexDistal` |
| 7 | indice_distale | 7 → 8 | `indextip` |
| 8 | medio_metacarpo | 0 → 9 | — |
| 9 | medio_prossimale | 9 → 10 | `middleMiddles` |
| 10 | medio_intermedia | 10 → 11 | `middleDistal` |
| 11 | medio_distale | 11 → 12 | `middletip` |
| 12 | anulare_metacarpo | 0 → 13 | — |
| 13 | anulare_prossimale | 13 → 14 | `ringMiddle` |
| 14 | anulare_intermedia | 14 → 15 | `ringDistal` |
| 15 | anulare_distale | 15 → 16 | `ringtip` |
| 16 | mignolo_metacarpo | 0 → 17 | — |
| 17 | mignolo_prossimale | 17 → 18 | `pinkyMiddle` |
| 18 | mignolo_intermedia | 18 → 19 | `pinkyDistal` |
| 19 | mignolo_distale | 19 → 20 | `pinkytip` |

## Parametri principali del server

| Parametro | Default | Significato |
|---|---|---|
| `--host` / `--porta` | 0.0.0.0 / 8765 | dove ascolta |
| `--porta-orologio` | 8766 | porta a parte per i PING del PC paziente (`ws://<host>:<porta>/orologio`); 0 = spenta (i PING sulla 8765 funzionano comunque) |
| `--passo-finestra` | 1 | nella finestra della LSTM entra un frame ogni K (`frame_id` divisibile per K); **2 con la camera a 60 fps** |
| `--passo-lstm` | 1 | a finestra piena la LSTM gira ogni M aggiornamenti della finestra (meno GIUDIZI, più CPU per MediaPipe) |
| `--nome-prova` | prova | etichetta della cartella delle misure (lettere, numeri, `_`, `-`) |
| `--posizione-camera` | frontale | `frontale` o `dall_alto` |
| `--modalita-mano` | immagine | `immagine` = palmo cercato in ogni immagine, come nell'addestramento della LSTM; `video` = mano seguita tra un'immagine e l'altra, più veloce (a fine sessione la mano seguita viene dimenticata, così il paziente successivo parte pulito). Va verificata con `prova_offline_mano.py` (vedi `..\plan\latenza_15ms_20261024.md`) |
| `--esercizi` | 0,1,2,3,4,5 | esercizi proposti a turno dal server |
| `--durata-esercizio` | 30 | secondi per esercizio (0 = sempre il primo) |
| `--soglia-confidenza` | 0.6 | sotto questa soglia il gesto non conta |
| `--conferme-giudizio` | 1 | predizioni uguali di fila prima di giudicare (1 = come il vecchio sistema); con `--passo-lstm` > 1 si adatta da solo (vedi sotto) |
| `--inverti-normale-palmo` | no | gira di 180° l'asse Z delle ossa |
| `--una-sessione` | no | chiude il server alla fine della prova |

### Finestra della LSTM a 60 fps (`--passo-finestra`, `--passo-lstm`)

La LSTM è addestrata su finestre di 60 frame a 30 fps (2 s). Con la camera a 60 fps:

- `--passo-finestra 2`: nella finestra entrano solo i frame con `frame_id` pari, quindi la finestra resta a
  30 Hz e dura 2 s. La MANO parte comunque per **ogni** frame (grafica a 60 fps). Dopo ~3 s il server
  controlla il ritmo: avvisa se immagini al secondo / K non è circa 30 (es. 60 fps senza passo, o 30 fps
  con passo 2).
- `--passo-lstm M`: a finestra piena la LSTM gira al primo aggiornamento e poi ogni M aggiornamenti della
  finestra. I frame senza LSTM non hanno GIUDIZIO, come quando la LSTM è occupata. Se tocca alla LSTM ma è
  ancora occupata il giro si salta (`lstm_saltate`) e si aspetta il turno dopo.
  Esempio, 60 fps con K = 2 e M = 2: un GIUDIZIO ogni 4 frame, 15 al secondo, sempre su `frame_id` pari.
- `--conferme-giudizio N` conta predizioni uguali di fila ed è pensato con la LSTM a ogni aggiornamento:
  N predizioni coprono N − 1 aggiornamenti, cioè (N − 1)/30 s. Con M > 1 il server chiede le predizioni che
  coprono almeno lo stesso tempo: 1 + (N − 1)/M arrotondato in su (N = 3, M = 2 → 2). Con N = 1 (predefinito)
  o M = 1 non cambia nulla. La pausa di 2 s dopo il cambio di esercizio resta giusta, perché la finestra dura
  sempre 2 s quando K è adatto alla camera.
- Con K = M = 1 (predefinito) il comportamento è identico a prima del 03/11.
- All'avvio il server scrive i passi nel terminale; in `run_info.json` sono in `config` e nel `riepilogo`:
  `passo_finestra`, `passo_lstm`, `conferme_effettive`, `finestra_aggiornamenti`, `lstm_fuori_turno`,
  `ritmo_finestra_hz`. In `run_info.json` c'è anche `orologio_separato` (indirizzo dell'orologio, o null).

Provato il 03/11 su questo PC (server vero, PC paziente con immagini sintetiche a 60 fps, K = 2, M = 2, 8 s):
480 frame, 91 GIUDIZI tutti su `frame_id` pari a passo 4, finestra a 30,0 Hz, nessuna LSTM saltata, 10 PING
sulla 8766 e nessuno sulla 8765. Con `--porta-orologio 0` sul server il PC paziente è ripiegato da solo sui
PING nella connessione principale.

## Controlli automatici

```
..\rete6g\venv\Scripts\python.exe -m unittest discover -s tests -v
```

I 120 controlli coprono:
- protocollo: ogni messaggio torna identico (anche la RICEVUTA del visore), quelli malformati vengono scartati, le intestazioni JPEG false vengono riconosciute;
- punti della mano: il modello MediaPipe vero su immagini vuote e sulla mano disegnata nelle due modalità, gli istanti passati a MediaPipe in modalità `video`, l'azzeramento tra una sessione e l'altra;
- prova offline: etichette per immagine, tempi, mani trovate, confronto dei punti, finestre e accordo della LSTM con la soglia del server, stima della catena, parametri rifiutati, due prove intere su video finti;
- matematica: quaternioni uguali a quelli di Unity, specchiatura, dito piegato fino a 170° senza capovolgersi;
- valutazione: finestra della LSTM, esiti, pausa dopo il cambio di esercizio, frame che entrano nella finestra
  e turni della LSTM con `--passo-finestra` e `--passo-lstm`, conferme adattate, avviso sul ritmo;
- porta dell'orologio: un PONG per ogni PING con i tempi in ordine, TCP_NODELAY, percorso sbagliato, messaggi
  estranei, più PC insieme, chiusura dopo 10 s di silenzio, porta 0 o occupata; `avvia()` con un server finto:
  le due porte insieme, orologio senza `/paziente`, PING ancora sulla principale, chiusura con `--una-sessione`;
- parametri e orologio.

Sul server acceso sono stati verificati anche: scarto di un'immagine con intestazione falsa,
chiusura dopo 10 s di silenzio (codice 1001) e la prova completa riportata sopra.

## Prova offline: MediaPipe "immagine" contro "video"

```
..\rete6g\venv\Scripts\python.exe prova_offline_mano.py --video "..\PC PAZIENTE\video\mano_<data>.avi"
```

Legge un video registrato con `..\PC PAZIENTE\registra_video_mano.py`, ricomprime ogni immagine in JPEG come il PC
paziente e la passa a MediaPipe nelle due modalità, con i tempi presi come nel server. Scrive in
`misure\offline_<nome>_<data_ora>\` un `riepilogo.md` con tempi (mediana, p95), mani trovate per esercizio, differenze
tra i punti, accordo dei gesti della LSTM (con la soglia di confidenza del server) e la stima di t1→t11 con il
gateway. Le due modalità lavorano a blocchi di 150 immagini in ordine alternato, così i tempi sono quelli del server.
Opzioni: `--senza-lstm`, `--passo-lstm`, `--riscaldamento`, `--soglia-confidenza`, `--gateway-ms`. Obiettivo e
procedura in `..\plan\latenza_15ms_20261024.md`.

## Limiti noti e prossimi passi

- **Mano vera mai provata:** il percorso completo con una mano vera (MediaPipe che trova i punti,
  MANO con 20 ossa) non è ancora stato provato dall'inizio alla fine. La scena è verificata solo
  con mani sintetiche: serve la prova con la webcam.
- **30 immagini al secondo:** la LSTM è addestrata a 30 e il server avvisa se il ritmo della finestra è
  diverso. Con la camera a 60 fps si usa `--passo-finestra 2` (la LSTM vede 30 frame al secondo). Una LSTM
  che usi davvero tutti i 60 frame al secondo andrebbe riaddestrata con video ad almeno 60 fps (il dataset
  attuale è stato estratto a 30).
- **Solo CPU:** su Windows TensorFlow e MediaPipe usano la CPU e la RTX A6000 resta ferma.
- **Trasporto:** MANO e GIUDIZIO tornano sullo stesso WebSocket (TCP). Il passaggio a UDP
  (flussi separati, comodo per cronometrare al gateway) si decide nel blocco rete.
- **TCP_NODELAY (corretto il 23/10, `rete_tcp.py`):** su Windows asyncio lasciava acceso l'algoritmo
  di Nagle sulle connessioni accettate dal server. In rete vera MANO, GIUDIZIO e PONG aspettavano
  la conferma che il PC manda con l'immagine dopo: circa 18 ms in più per MANO (0,87 ms all'andata,
  18 ms al ritorno nella prova `prima_sincro_01` delle 16:22). In locale non si vedeva. Ora ogni
  sessione lo spegne, lo scrive nel terminale ("TCP_NODELAY attivo") e in `run_info.json`
  (`tcp_nodelay`). Le prove tra due PC fatte prima delle 16:31 del 23/10 hanno quei ritardi in più.
- **"Nessun gesto"** è riconosciuto male (circa 43% in validazione): a mano ferma il giudizio
  può essere instabile, e `--conferme-giudizio 3` aiuta.
- **Taratura:** assi della camera, correzioni delle ossa e pollice vanno verificati guardando nel visore.
- **Ctrl+C:** la chiusura pulita durante una sessione è stata verificata dall'agente di revisione,
  non ancora da noi.
- **Dashboard:** in questa versione non c'è la dashboard del medico (non serve per le misure).
