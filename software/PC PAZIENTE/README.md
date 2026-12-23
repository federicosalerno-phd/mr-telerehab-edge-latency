# PC PAZIENTE — blocco "Patient PC" della catena di tele-riabilitazione

Il PC paziente fa da **postino**: porta al server 30 foto al secondo e gira al visore le
risposte (MANO e GIUDIZIO) **senza aprirle**. Intanto annota quando parte e quando arriva
ogni cosa.

```
webcam → JPEG → FRAME (t1) ──────────────────────────► SERVER IA   (ws://<server>:8765/paziente)
visore ◄── UDP ── MANO (t11), GIUDIZIO (t12) ◄──────── SERVER IA
visore ── RICEVUTA ──► PC        (misura il tratto PC → visore)
PC ── PING ──► SERVER IA ── PONG ──► PC                           (ws://<server>:8766/orologio)
```

Dal 03/11 i PING (scarto tra gli orologi) viaggiano su una **connessione a parte**, porta 8766, e non
più insieme alle immagini sulla 8765: il netem del gateway ritarda solo la 8765 (video e grafica), così i
PING non vengono toccati. Se la connessione dell'orologio non si apre o cade, i PING tornano da soli sulla
connessione principale (vedi "Connessione dell'orologio" più sotto).

Il visore è **passivo**: riceve la mano già specchiata e il giudizio già pronti (vedi
`..\SERVER IA\README.md`). Il PC non ricodifica nulla: i byte arrivati dal server ripartono
uguali verso il visore.

## Cosa c'è nella cartella

| File | Cosa fa |
|---|---|
| `pc_paziente.py` | il programma: webcam → server, server → visore, PING, misure |
| `ping_orologio.py` | i PING sulla connessione a parte dell'orologio (porta 8766), con la ricaduta sulla principale |
| `controlla_webcam.py` | **da usare per primo**: elenca le webcam, inquadra la mano, misura le immagini al secondo vere |
| `latenza_webcam.py` | ritardo della webcam (esposizione, USB, driver) con un orologio ArUco sullo schermo dello ZBOOK: la webcam inquadra lo schermo; stima per eccesso, per la latenza percepita |
| `registra_video_mano.py` | registra un video della mano guidando gli esercizi 0-5, per le prove ripetibili del server (es. MediaPipe immagine/video): stesse immagini che il PC paziente manderebbe dal vivo, più un `.json` che dice quale esercizio c'è in ogni immagine |
| `finto_visore.py` | visore finto per le prove senza HoloLens; è anche l'esempio per il ricevitore in Unity |
| `mano_finta.py` | **mano finta** per provare il visore vero senza server e senza webcam: manda una mano che si apre e si chiude e un giudizio che cambia, e raccoglie le ricevute (vedi `..\VISORE\README.md`) |
| `sorgenti.py` | webcam, video o immagini sintetiche; il thread che comprime le foto |
| `inoltro_visore.py` | inoltro UDP al visore e raccolta delle ricevute |
| `misure_paziente.py` | file CSV, formule dei tempi, riepilogo |
| `config.py` | tutti i parametri, con i controlli |
| `config_registrazione.py` | parametri, riga di comando e programma degli esercizi di `registra_video_mano.py` |
| `protocollo.py`, `orologio.py`, `registro_misure.py`, `scena_mano.py` | **copie identiche** di quelli in `..\SERVER IA\` (un test controlla che lo restino); `scena_mano.py` serve solo alla mano finta |
| `tests\` | 102 controlli automatici, comprese prove complete con un server finto (PING in banda, PING sulla connessione dell'orologio, orologio che rifiuta o cade), una con la mano finta e la registrazione del video con webcam e orologio finti |
| `misure\` | una cartella per ogni prova; `collaudo_*` sono le prove di collaudo del 14/10 |

## Installazione sul PC paziente (Windows 11)

1. Copiare tutta la cartella `PC PAZIENTE` sul PC (per esempio sul Desktop).
2. Serve Python 3.11 o più recente (consigliato 3.12, come sul server). Per controllare: `py --version`.
3. Dentro la cartella `PC PAZIENTE`, una volta sola:
   ```
   py -3.12 -m venv .venv
   .venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
   Se `py -3.12` non esiste, usare la versione installata: `py -m venv .venv`.
4. Controllo: `.venv\Scripts\python.exe -m unittest discover -s tests` deve finire con `OK`
   (il test delle copie viene saltato, perché sul PC paziente manca `SERVER IA`).

## Passo 1 — la webcam, prima di tutto

```
.venv\Scripts\python.exe controlla_webcam.py --elenca
.venv\Scripts\python.exe controlla_webcam.py --camera 1
```

- La webcam esterna di solito è la **1**; la 0 è quella del portatile. Alcuni portatili hanno anche
  una camera a infrarossi per lo sblocco del viso, che dà immagini in bianco e nero: non va usata.
- La finestra serve a inquadrare la mano sana; si chiude con Q o Esc.
- Alla fine compare `OK: 30.0 immagini/s` oppure `TROPPO LENTA`, con cosa provare: più luce,
  l'altro `--backend` (`dshow` o `msmf`), chiudere gli altri programmi che usano la webcam.
  Con poca luce molte webcam scendono a 15 immagini al secondo, e la LSTM ne vuole 30.
- Il `--backend` e la `--camera` che danno 30 immagini al secondo vanno usati anche con `pc_paziente.py`.

## Passo 2 — prova senza visore (finto visore sullo stesso PC)

Il SERVER IA deve essere acceso (vedi il suo README). Poi, in due terminali:

```
.venv\Scripts\python.exe finto_visore.py
.venv\Scripts\python.exe pc_paziente.py --camera 1 --visore 127.0.0.1 --nome-prova prova_finto --secondi 60
```

## Passo 3 — prova con il visore

```
.venv\Scripts\python.exe pc_paziente.py --camera 1 --visore <IP del visore> --nome-prova lab_cavo --secondi 120
```

- L'app del visore ascolta MANO sulla porta UDP 5053 e GIUDIZIO sulla 5054 e rimanda la RICEVUTA
  (vedi sotto). È la versione passiva del blocco visore: build, installazione e IP del visore sono in
  `..\VISORE\README.md`. Il visore mostra il suo IP sul pannello.
- Prima della catena vera conviene provare il visore da solo con la mano finta:
  `.venv\Scripts\python.exe mano_finta.py --visore <IP del visore> --secondi 30`.
- Senza `--visore` il programma misura solo il tratto PC ↔ server.
- `--sorgente sintetica` manda immagini senza mano (prova della sola catena);
  `--sorgente video.mp4` manda un video registrato, sempre uguale da una prova all'altra.
- Camera a 60 fps: `--fps 60` qui e `--passo-finestra 2` sul server (la LSTM vede comunque 30 immagini al
  secondo, vedi `..\SERVER IA\README.md`). Prima controllare con `controlla_webcam.py` che la webcam li dia davvero.
- Codice di uscita: **0** prova completa (o fermata con Ctrl+C); **1** prova non partita (webcam,
  server o porta UDP: in questo caso non si crea nessuna cartella di misure); **2** prova finita prima
  del tempo (server che chiude, webcam che si ferma). Il motivo è anche in `run_info.json`
  (`motivo_fine`), insieme alla durata vera (`durata_s`).

### Connessione dell'orologio (PING, porta 8766)

- Il PC apre `ws://<stesso indirizzo di --server>:8766/orologio` e ci manda un PING al secondo; il server
  risponde con il PONG come prima. La porta del PC per questa connessione la sceglie Windows (solo la
  connessione delle immagini usa `--porta-tcp-locale`). A fine prova si chiude con il saluto WebSocket.
- Nel terminale: `PING sulla connessione dell'orologio ws://...:8766/orologio, dalla porta TCP ... del PC`.
- Se non si apre entro 3 s (server vecchio, firewall del server che blocca la 8766), se cade, o se per 5 PING
  di fila non arriva il PONG, compare un **WARNING** e i PING passano sulla connessione principale: la prova
  continua. In quel caso i PING ritornano nel netem del gateway insieme alle immagini.
- `paziente_ping.csv` resta uguale (stesse colonne). Quale strada hanno fatto i PING è in `run_info.json`,
  `riepilogo` → `ping`: `connessione` (`separata`, `principale`, `mista` se è caduta a metà, `nessuna`),
  `porta_orologio`, `url_orologio`, `ricadute`, `ping_inviati`, `messaggi_non_validi` e `tratti` (per ogni tratto:
  connessione, porta del server, porta del PC, primo e ultimo numero di sequenza).
- `--porta-orologio 0` = PING sempre sulla connessione principale, come prima del 03/11. Anche se la porta
  dell'orologio coincide con quella di `--server` (es. con il finto gateway sulla 8766) i PING restano sulla
  principale, con un avviso.
- La connessione principale resta aperta grazie alle immagini: il server la chiude dopo 10 s senza messaggi.

### Collegare il visore: cavo USB-C (consigliato) o Wi-Fi

| | Cavo USB-C | Wi-Fi |
|---|---|---|
| Da preparare | niente: il visore ha un indirizzo diretto 169.254.x.x | PC e visore sulla stessa rete e "visibili" tra loro; sulle reti dell'università spesso non lo sono, quindi servirebbe un router o access point dedicato |
| Ritardo | basso e stabile | più alto e più variabile |
| Il Wi-Fi del PC | resta tutto per il server | porta sia il video al server sia i messaggi al visore: i due flussi si disturbano |
| Contro | il paziente è legato a un cavo (va bene da seduto); l'indirizzo può cambiare se si scollega | — |

- Indirizzo del visore con il cavo: dal PC, `arp -a` mostra un indirizzo 169.254.x.x sulla scheda
  di rete USB; di solito lo mostra anche il visore nelle impostazioni per sviluppatori (Device Portal).
- Firewall: le ricevute sono risposte a pacchetti partiti dal PC e di solito passano. Se Windows chiede
  il permesso per Python, consentire anche le reti **pubbliche**: la rete del cavo USB-C di solito è
  "rete non identificata", cioè pubblica.

## Registrare un video della mano (per le prove ripetibili)

```
.venv\Scripts\python.exe registra_video_mano.py
```

Guida a schermo: 1 s di preparazione (non salvato), 5 s senza mano, gli esercizi 0-5 per 15 s l'uno, 5 s senza
mano. Il video (`video\mano_<data>.avi`, stesse immagini che il PC paziente manderebbe al server) e il `.json` con i
tratti servono alle prove del server con `--sorgente <video>` e ai confronti fuori linea tra due versioni del server.
Q o Esc fermano prima: il video resta valido fino a lì. Se la webcam dà meno di 27 immagini al secondo il programma
avvisa (la LSTM ne vuole 30).

## Cosa viene misurato

| Orario | Dove | Significato |
|---|---|---|
| t_cattura | PC | l'immagine arriva dalla webcam al programma |
| t1 | PC | il frame compresso parte (come nel disegno della catena) |
| t4, t5, t6 | server | viaggiano dentro MANO e GIUDIZIO |
| t11 / t12 | PC | arrivano MANO / GIUDIZIO (come nel disegno) |
| t_inoltro | PC | MANO o GIUDIZIO ripartono verso il visore (preso subito prima dell'invio, come t1) |
| t_arrivo, t_mostrato, t_invio | visore, con il suo orologio | viaggiano dentro la RICEVUTA |
| t_ricevuta | PC | arriva la RICEVUTA |

Nessuna formula ha bisogno di orologi sincronizzati: ogni differenza usa un orologio solo.

```
rete PC↔server (andata+ritorno) = (t11 − t1) − (t5 − t4)                 per GIUDIZIO: t12 e t6
inoltro (tempo dentro il PC)    =  t_inoltro − t11
rete PC↔visore (andata+ritorno) = (t_ricevuta − t_inoltro) − (t_invio − t_arrivo)
stima t1 → mano nel visore      = (t_inoltro − t1) + rete PC↔visore / 2   (tratto supposto simmetrico)
stima t1 → mano applicata       = stima precedente + (t_mostrato − t_arrivo)
```

"Mostrato" (t_mostrato) vuol dire **applicato alla scena**: il visore ha mosso la mano o cambiato il
colore. Il fotogramma viene disegnato dopo e arriva all'occhio almeno un fotogramma più tardi (16,7 ms
a 60 Hz). Quel tratto finale non è compreso, e si può misurare a parte, per esempio con una
telecamera ad alta velocità.

Con la **mano fluida** (dal 21/10, pulsante di mezzo del pannello del visore: SMOOTH = fluida, DIRECT = diretta, in inglese dal 23/11), il visore riproduce i MANO a ritmo
costante con un piccolo ritardo. t_mostrato è l'immagine in cui la riproduzione arriva a quella posa.
"Arrivo → applicata" (circa 36–66 ms invece di circa 1 ms) comprende quindi il ritardo di
riproduzione: è il prezzo della fluidità, e si misura senza modifiche al PC. Anche "dentro il visore"
cresce, perché la ricevuta parte quando la posa viene raggiunta. La rete PC↔visore resta giusta, perché
quel tempo si sottrae. Dettagli in `..\VISORE\README.md`, "Mano fluida".

File di una prova, in `misure\<prova>_paziente_<data_ora>\` (si uniscono con `frame_id`):
- `paziente_frame.csv`: una riga per immagine spedita (t_cattura, t1, peso del JPEG, compressione);
- `paziente_messaggi.csv`: una riga per MANO o GIUDIZIO arrivato (t1, t4, t5/t6, t11/t12, t_inoltro);
- `paziente_ricevute.csv`: una riga per RICEVUTA del visore, con i tempi già calcolati;
- `paziente_ping.csv`: una riga per PING (per lo scarto tra gli orologi del PC e del server), su qualunque
  connessione sia passato;
- `run_info.json`: parametri, versioni dei programmi, webcam, orologio e riepilogo (mediana e 95° percentile),
  con la strada dei PING (`riepilogo` → `ping`).

Il finto visore scrive `misure\<prova>_finto_visore_<data_ora>\visore_messaggi.csv`. Sullo stesso PC
l'orologio è uno solo, quindi si può confrontare il tratto PC → visore vero con la stima.

## Messaggio RICEVUTA (per il blocco visore)

37 byte, little-endian, come gli altri messaggi:

| Byte | Contenuto |
|---|---|
| 0–11 | intestazione: `"PL"`, versione 1, tipo 6, frame_id (uint64) **del messaggio ricevuto** |
| 12 | tipo ricevuto: 2 = MANO, 3 = GIUDIZIO |
| 13–20 | t_arrivo (int64, ns): il messaggio è arrivato al visore |
| 21–28 | t_mostrato (int64, ns): il visore lo ha applicato alla scena (0 = non misurato) |
| 29–36 | t_invio (int64, ns): parte la ricevuta |

- Gli orari vengono dall'orologio del visore e contano solo le loro differenze: va bene un orologio
  qualsiasi purché preciso, per esempio `System.Diagnostics.Stopwatch` in C# (non `DateTime` e non
  il tempo dei fotogrammi di Unity, che scatta a passi).
- t_arrivo va preso nel thread che riceve, subito dopo `Receive`, non dentro `Update()`: altrimenti il
  tempo di attesa del fotogramma finisce nel tempo di rete.
- La ricevuta va rimandata all'indirizzo e alla porta da cui è arrivato il messaggio, usando lo stesso
  socket su cui il visore l'ha ricevuto (così il firewall del PC la riconosce come risposta).
- `finto_visore.py` fa esattamente questo: è il modello da copiare.

## Parametri principali

| Parametro | Default | Significato |
|---|---|---|
| `--server` | ws://192.0.2.117:8765/paziente | indirizzo del SERVER IA |
| `--sorgente` | webcam | `webcam`, `sintetica` o il percorso di un video |
| `--camera` / `--backend` | 0 / auto | quale webcam e come leggerla (`auto`, `dshow`, `msmf`) |
| `--risoluzione` | 640x480 | dimensioni delle immagini; se la webcam ha altre proporzioni si ritaglia il centro |
| `--fps` | 30 | massimo di immagini al secondo (la LSTM è addestrata a 30; con 60 serve `--passo-finestra 2` sul server) |
| `--qualita` | 70 | qualità JPEG |
| `--secondi` | 60 | durata della prova (0 = fino a Ctrl+C) |
| `--visore` | nessuno | IP del visore; senza, niente inoltro |
| `--porta-mano` / `--porta-giudizio` | 5053 / 5054 | porte UDP del visore |
| `--porta-locale` | 5055 | porta UDP del PC per inoltri e ricevute |
| `--porta-tcp-locale` | 0 | porta TCP fissa del PC verso il server (0 = la sceglie Windows, diversa a ogni prova). Con una porta fissa, es. `40000`, il flusso si riconosce sul gateway. A fine prova il PC chiude con un reset invece del saluto WebSocket: così la prova dopo riparte subito dalla stessa porta (con il saluto il server la teneva ferma per 2 minuti). Se la porta è riservata da Windows o in uso, il programma lo dice e si ferma |
| `--porta-orologio` | 8766 | porta del server per i PING su una connessione a parte (`ws://<server>:<porta>/orologio`), così il netem sulla porta delle immagini non li tocca. Se non va, i PING tornano sulla connessione principale. 0 = PING sempre sulla principale, come prima |
| `--nome-prova` | prova | etichetta della cartella delle misure |

## Controlli automatici

```
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

I 102 controlli coprono:
- registrazione del video della mano: tratti ed etichette esatti al fotogramma, tetto di immagini al secondo e
  ritaglio come dal vivo, fermate (Q, Ctrl+C vero, finestra chiusa, webcam che si ferma), PC bloccato, codici di uscita;
- parametri; ritaglio e ritmo delle immagini (webcam a 30, 40 e 60 immagini/s, tetto più basso della
  webcam, video più lento o più veloce); thread delle immagini e coda che butta le foto vecchie;
- inoltro con byte identici, ricevute, porte del visore chiuse, pacchetti grandi o estranei;
- formule dei tempi, ricevute non valide o con tempi negativi, frame annullato a metà invio;
- finto visore (ritardo simulato preciso, messaggi sulla porta sbagliata); copie identiche al server;
- due prove complete con server finto e finto visore: una normale e una in cui il server chiude prima;
- connessione dell'orologio: PING e PONG con i tempi giusti, nessun PING tra le immagini, porta del PC scelta da
  Windows mentre le immagini partono dalla porta fissa, chiusura con il saluto, e ricaduta sulla principale se
  l'orologio rifiuta, non risponde al collegamento, ha la porta chiusa, cade o smette di rispondere;
- mano finta: mano destra e sinistra costruite bene (pollice dal lato giusto, dita che si piegano verso
  il palmo), giudizi finti, parametri, una prova completa con il finto visore.

## Prova di collaudo (14/10/2026)

Su questo PC (il server), tutto su 127.0.0.1: SERVER IA vero, `pc_paziente.py`, `finto_visore.py`
con 5 ms di "disegno" finto. Cartelle in `misure\collaudo_*` e in `..\SERVER IA\misure\collaudo_*`.
Mediane, tra parentesi il 95° percentile.

| | A: immagini sintetiche, 30 s | B: webcam virtuale (OBS, DirectShow), 20 s |
|---|---|---|
| Immagini spedite / MANO tornate | 900 / 900, a 30,0 al secondo | 600 / 600, a 29,98 al secondo |
| GIUDIZI / ricevute del visore | 841 / 900 + 841 | 541 / 600 + 541 |
| Compressione JPEG nel PC | 0,7 ms (1,1) | 1,1 ms (1,4) |
| t11 − t1 (MANO) | 13,9 ms (14,4) | 14,4 ms (15,6) |
| rete PC ↔ server, andata + ritorno | 0,53 ms (0,60) | 0,55 ms (0,87) |
| t12 − t1 (GIUDIZIO) | 31,4 ms (32,7) | 32,7 ms (35,9) |
| Inoltro dentro il PC | 0,04 ms | 0,04 ms |
| rete PC ↔ visore, andata + ritorno | 0,26 ms (0,33) | 0,26 ms (0,31) |
| Stima t1 → mano nel visore | 14,1 ms (14,6) | 14,6 ms (15,8) |
| Stima t1 → mano mostrata (5 ms di disegno finto) | 19,6 ms (20,2) | 20,0 ms (21,2) |

- Nessuna immagine buttata, nessuna ricevuta persa, non abbinata o con tempi negativi; server e finto
  visore confermano gli stessi numeri. Codice di uscita 0 in tutte e due.
- In B la webcam virtuale non accetta MJPG e resta nel suo formato (NV12): nessun problema. Il
  limitatore ha saltato 1 immagine in 20 s (la webcam virtuale va appena sopra le 30 al secondo).
- Tratto PC → visore vero (stesso orologio) contro la stima "metà andata e ritorno": 0,128 ms contro
  0,133 ms in A, 0,132 contro 0,138 in B. La stima sbaglia di circa 0,005 ms.

## Limiti noti

- **Mai provato con una webcam vera**: il PC server non ne ha. È la prima cosa da fare sul PC paziente
  (`controlla_webcam.py`, poi una prova con la mano vera).
- **Visore vero**: l'app passiva è pronta e provata nell'Editor di Unity (vedi `..\VISORE\README.md`),
  ma non ancora sul visore.
- **La stima "metà dell'andata e ritorno"** suppone il tratto PC → visore uguale al ritorno.
  In locale la stima differisce dal valore vero di circa 0,005 ms. Con il visore in Wi-Fi e il
  risparmio energetico attivo, l'access point può trattenere i pacchetti verso il visore ma non la
  ricevuta: lì la stima viene troppo bassa. Con il cavo USB-C il tratto è più simmetrico.
- **Pavimento del programma**: anche senza rete, sullo stesso PC, la rete PC ↔ visore risulta
  0,2–0,5 ms (tempo dei programmi, non dei cavi). Prima di ogni campagna conviene misurarlo sullo
  ZBook con il finto visore (Passo 2) e riportarlo insieme ai risultati.
- **t_cattura** è l'istante in cui il programma ha l'immagine pronta (dopo la lettura e l'eventuale
  ritaglio), non lo scatto della webcam: il ritardo interno della webcam non è misurato. La catena del
  disegno della catena parte da t1.
- **Formato della webcam**: il programma chiede MJPG, che permette 30 immagini al secondo anche sopra
  640x480; se la webcam non lo accetta resta il suo formato. Quello ottenuto è in `run_info.json`
  (`formato_webcam`).
- **PC in Wi-Fi**: molto probabilmente il traffico verso il server non passa dal gateway del disegno
  (`eno1`/`ens1`). Va deciso nel blocco rete; il PC paziente (HP ZBook Power G10) ha anche la presa di
  rete via cavo.
- Se il PC non riesce a spedire in tempo, la foto più vecchia si butta invece di fare coda (come nel
  server): il ritardo non si accumula, le foto buttate si contano e lasciano un buco nei `frame_id`.
