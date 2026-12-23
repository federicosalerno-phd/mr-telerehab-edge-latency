# ORCHESTRATORE — orologi d'accordo (NTP)

Nello schema [schema], l'"orchestratore" ha tre compiti: tenere d'accordo gli orologi di tutte le
macchine (con PTP, "< 50 ns"), dare il "via" insieme alle acquisizioni e battere il tempo a 60 Hz.
Nel nostro sistema [tuoi dati, file del prof del 23/10] resta il primo compito, fatto con **NTP**:
- il **gateway** è l'orologio di riferimento. Il programma `chrony` lo tiene allineato all'ora
  ufficiale italiana (INRiM) e la passa agli altri;
- **server** e **ZBook** (Windows 11) si allineano al gateway con il servizio dell'ora di Windows
  (`w32time`), configurato come nel file del prof;
- `controllo_orologi.py` (in questa cartella) **controlla** quanto sono d'accordo davvero, senza fidarsi
  di quello che dice Windows: usa i PING che il PC paziente manda già al server ogni secondo.

Il "via" comune è il nome della prova, uguale su tutte le macchine; il ritmo è quello della webcam
(30 immagini al secondo), con l'ora di partenza t1 scritta in ogni immagine. Il trigger a 60 Hz e la
QoS dinamica dello schema non ci sono [tuoi dati, decisioni del 13–19/10].

---

## 1. Cos'è un server NTP, in parole semplici

**L'orologio di ogni PC sbaglia.** È un quarzo che va un po' più veloce o più lento: di solito da 1 a
100 milionesimi, cioè fino a 10 ms ogni 100 secondi. Lasciato da solo, dopo giorni sbaglia di secondi.
Oggi, per esempio, l'orologio di questo PC è **avanti** di 1,8 s rispetto all'ora ufficiale (`w32tm
/stripchart` scrive −1,8 s perché dà "riferimento − questo PC"; lo conferma lo scarto dei PING), e in 14
minuti (dalle 12:55 alle 13:09) si è spostato di altri 3,5 ms: circa 4 µs al secondo, cioè mezzo
millisecondo in una prova da 2 minuti [controllo 23/10].

**NTP** (Network Time Protocol) è il modo standard per rimettere l'ora via rete. È come regolare
l'orologio con il segnale orario della radio, con una complicazione: il "segnale" impiega un po' ad
arrivare. NTP fa così:
1. il PC chiede l'ora al **server NTP** e annota quando ha chiesto (t_a) e quando arriva la risposta (t_d);
2. il server scrive nella risposta quando ha ricevuto la domanda (t_b) e quando ha risposto (t_c);
3. con questi quattro orari il PC calcola il **tempo di viaggio** (andata + ritorno) e lo **scarto**
   (di quanto è avanti o indietro), supponendo che andata e ritorno durino uguale;
4. poi corregge piano piano il suo orologio, e ripete ogni tanto (il **polling**: qui ogni 64 s).

I nostri PING fanno lo stesso calcolo (§4).

**Server NTP** = il PC che "dà l'ora" agli altri, come l'orologio della stazione. Prende a sua volta
l'ora da un orologio più preciso. Ogni passaggio si chiama **stratum** (strato):

| Stratum | Chi | Da noi |
|---|---|---|
| 0 | orologio atomico | INRiM, Torino |
| 1 | il server collegato all'orologio atomico | `ntp1.inrim.it` |
| 2 | chi prende l'ora dallo stratum 1 | il **gateway** (chrony) |
| 3 | chi prende l'ora dal gateway | **server** e **ZBook** (w32time) |

Come in una catena di persone che si passano l'ora: ogni passaggio aggiunge un piccolo errore.

**Altre parole utili:**
- **chrony**: il programma NTP del gateway (Linux). Preciso: in laboratorio 0,1–0,4 ms [file del prof].
- **w32time**: il servizio dell'ora di Windows. Meno preciso: con le impostazioni del prof circa 1 ms;
  con quelle di fabbrica chiede l'ora di rado e sbaglia di decine di ms o più [file del prof].
- **Rallentare o saltare.** Un orologio si corregge in due modi:
  - rallentando o accelerando un poco finché torna giusto, senza scatti (in inglese *slew*);
  - spostandolo di colpo (*step*): un **salto**. Un salto durante una prova sbaglia i tempi presi in
    quel momento. Per questo gli orologi si sistemano **prima** delle prove e poi non si toccano.

## 2. A cosa serve qui (e a cosa no)

- **La maggior parte dei nostri tempi non ne ha bisogno.** Se inizio e fine li segna lo stesso PC, il
  tempo è giusto anche con l'orologio sbagliato di 1,8 s. Così sono i totali t11 − t1 e t12 − t1, il
  server t5 − t4, il passaggio dal gateway t3 − t2 e i giri di andata e ritorno.
- **Serve per i tratti in un solo verso tra due macchine**, letti direttamente: PC → server = t4 − t1.
  Lì t1 è dell'orologio del PC e t4 di quello del server: senza sincronizzazione il risultato oggi
  sarebbe "1,8 secondi" invece di mezzo millisecondo.
- **Quanto basta?** Con w32time a circa 1 ms, e tratti di rete in laboratorio da 0,2–0,5 ms, il tratto
  diretto ha un errore grande quanto il tratto stesso [ipotesi, da verificare oggi]. In laboratorio
  conviene quindi ancora la metà del giro. NTP diventa decisivo:
  - quando i ritardi sono grandi (con netem, 10–50 ms): 1 ms di errore allora è poco;
  - per mettere su un'unica linea del tempo i registri di tutte le macchine. Il file del prof parla di
    abbinare pacchetti con una tolleranza di 2 ms (il suo passo "08");
  - per evitare che due orologi lasciati liberi si allontanino di millisecondi durante una prova.
- **PTP** (quello dello schema) arriva sotto il microsecondo, ma richiede schede e programmi particolari.
  Il prof ha scelto NTP.

## 3. Il file del prof, commentato

Il file è `windows11-chrony-client.md` (Download). Va applicato su **server** e **ZBook**, in
PowerShell **amministratore**. Due adattamenti, spiegati sotto: l'indirizzo per il server e una riga
in più per il server.

**In breve, con lo script** `configura_ntp.ps1` (fa i passi 3.0–3.4 qui sotto, nell'ordine; si può
rilanciare senza perdere la copia di sicurezza), da PowerShell amministratore nella cartella
`ORCHESTRATORE`:
```powershell
powershell -ExecutionPolicy Bypass -File .\configura_ntp.ps1 -Gateway 192.0.2.96 -SaltoUnico
```
sul **server**, e sullo **ZBOOK**:
```powershell
powershell -ExecutionPolicy Bypass -File .\configura_ntp.ps1 -Gateway 192.0.2.95
```
`-ExecutionPolicy Bypass` vale solo per quel comando: non cambia le regole di Windows. I passi a mano
restano qui sotto, per capire cosa fa lo script o per farli uno per uno.

### 3.0 Prima di tutto: copia di sicurezza (non c'è nel file del prof)

Sono modifiche **permanenti** (restano dopo il riavvio). Prima si salva com'era:
```powershell
reg export "HKLM\SYSTEM\CurrentControlSet\Services\W32Time" "$env:USERPROFILE\Desktop\w32time_prima_$env:COMPUTERNAME.reg" /y
sc.exe qc w32time > "$env:USERPROFILE\Desktop\w32time_servizio_prima_$env:COMPUTERNAME.txt"
```
Cosa fa: salva sul Desktop la configurazione dell'ora di Windows e il modo di avvio del servizio.
Devi vedere `Operazione completata.` e due file nuovi sul Desktop [provato sul server il 23/10].

In tutta la sezione 3, i messaggi di Windows sono in italiano e possono avere parole un po' diverse
da quelle scritte qui: conta che non compaia "Errore" o "Accesso negato".

### 3.1 Prerequisiti (§0 del file)

- Il gateway accetta richieste solo da `192.0.2.0/24`, `198.51.100.10` e dal Wi-Fi `172.26.x`.
  Server (`.117`) e ZBook (`.90`) ci stanno. Oggi il server ha già avuto risposta da `.95` e da `.96`
  [controllo 23/10]: niente da fare sul gateway.
- Serve la porta UDP 123 in uscita: Windows la lascia aperta.

### 3.2 Il servizio dell'ora (§1 del file)

```powershell
sc.exe config w32time start= auto
Start-Service w32time
```
Il servizio parte sempre con Windows, subito (sul server oggi parte in automatico ma "ritardato",
`AUTO_START (DELAYED)` [controllo 23/10]; sui PC fuori dominio di solito solo "quando serve"). Lo
spazio dopo `start=` è obbligatorio. Devi vedere `[SC] ChangeServiceConfig OPERAZIONI RIUSCITE`.

```powershell
w32tm /config /manualpeerlist:"<indirizzo del gateway>,0x8" /syncfromflags:manual /reliable:no /update
```
Cosa fa: "prendi l'ora solo dal gateway" (`0x8` = come cliente; niente `time.windows.com`). Devi vedere
un messaggio di comando completato. **L'indirizzo è diverso sulle due macchine:**
- **ZBOOK: `192.0.2.95`**, come nel file;
- **SERVER: `192.0.2.96`**. È lo stesso orologio (stesso PC gateway, l'altra scheda), ma
  lunedì serve: se il cavo dello ZBOOK va dritto in `eno1`, dopo `arp_ignore=1` il server non
  raggiunge più `.95`. Con `.96` funziona in tutti i casi.

```powershell
reg add "HKLM\SYSTEM\CurrentControlSet\Services\W32Time\Config" /v UtilizeSslTimeData /t REG_DWORD /d 0 /f
```
Spegne il "Secure Time Seeding": Windows proverebbe a indovinare l'ora dai certificati dei siti web, e
a volte sbaglia di molto, con salti strani. Devi vedere un messaggio di riuscita.

### 3.3 Alta precisione (§2 del file)

```powershell
$cfg = "HKLM:\SYSTEM\CurrentControlSet\Services\W32Time\Config"
$ntp = "HKLM:\SYSTEM\CurrentControlSet\Services\W32Time\TimeProviders\NtpClient"
Set-ItemProperty $cfg MinPollInterval      6
Set-ItemProperty $cfg MaxPollInterval      6
Set-ItemProperty $cfg UpdateInterval       100
Set-ItemProperty $cfg FrequencyCorrectRate 2
Set-ItemProperty $ntp SpecialPollInterval  64
```
- `MinPollInterval`/`MaxPollInterval` 6: chiede l'ora ogni 2^6 = 64 s, sempre. Sul server oggi sono 10 e 15,
  cioè da 17 minuti a 9 ore [controllo 23/10].
- `UpdateInterval` 100: corregge l'orologio ogni secondo, a piccoli passi.
- `FrequencyCorrectRate` 2: quanto in fretta corregge la velocità del quarzo.
- `SpecialPollInterval` 64: vale solo con il segno `0x1`, che qui non c'è. È innocuo.

**Solo sul SERVER, una riga in più** (non c'è nel file del prof):
```powershell
Set-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\W32Time\Config" MaxAllowedPhaseOffset 1
```
Il server oggi ha 300 [controllo 23/10]: con uno scarto sotto i 300 s, Windows corregge rallentando,
e per 1,8 s può volerci molto [ipotesi]. Con 1, uno scarto oltre 1 s si corregge con **un salto solo,
adesso**, prima delle prove. Le correzioni dopo, piccole, restano dolci. Nei PC fuori dominio come lo
ZBOOK il valore di fabbrica è già 1 [ipotesi, dalla documentazione Microsoft]. Per controllare:
`Get-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\W32Time\Config" MaxAllowedPhaseOffset`.

```powershell
Restart-Service w32time
w32tm /config /update
w32tm /resync /force
```
Cosa fa: riparte con le impostazioni nuove e chiede subito l'ora. Devi vedere un messaggio di comando
completato. Se invece dice che non ci sono dati sull'ora disponibili, aspetta un minuto e ripeti
`w32tm /resync /force`.

### 3.4 Controllo (§3 del file)

```powershell
w32tm /query /source
w32tm /query /status
w32tm /stripchart /computer:<indirizzo del gateway> /samples:10 /dataonly
```
Devi vedere:
- `/source`: `192.0.2.96,0x8` sul server, `192.0.2.95,0x8` sullo ZBOOK;
- `/status` (in italiano): `Strato: 3`, `Origine: 192.0.2.9x,0x8`, `Intervallo di polling: 6 (64s)`,
  `Indicatore di secondo intercalare: 0`. Prima era `3(non sincronizzato)` e "Free-running System Clock";
- `/stripchart`: righe come `14:05:12, +00.0004213s`, cioè scarto sotto 1 ms. Subito dopo la
  configurazione può essere più grande: scende nei minuti successivi (§3.5).

Sul gateway, lunedì: `sudo chronyc clients` deve elencare `.117` e `.90`.

### 3.5 Quanto aspettare

Dopo la configurazione, lascia una finestra che ogni 10 s scrive lo scarto, per 10 minuti, e salva
tutto in un file:
```powershell
w32tm /stripchart /computer:<indirizzo del gateway> /dataonly /period:10 /samples:60 | Tee-Object "$env:USERPROFILE\Desktop\orologio_$env:COMPUTERNAME.txt"
```
Quando le ultime righe stanno tutte sotto ±1 ms (`+00.000...` o `-00.000...`), gli orologi sono
pronti per le prove [ipotesi: 10–20 minuti].

### 3.6 Note del file (§4), applicate a noi

- **Precisione**: circa 1 ms con w32time, 0,1–0,4 ms con chrony. Il prof consiglia Meinberg NTP solo per
  i PC che catturano pacchetti ("tap"). I nostri PC non catturano: lo fa il gateway. Quindi basta w32time.
- **PC in un dominio**: il server lo è (`domain.example`) e di solito prende l'ora dal dominio
  (`Type = NT5DS`), che però oggi non risponde: va per conto suo [controllo 23/10]. Non ci sono criteri
  di gruppo (GPO) sull'ora [controllo 23/10], quindi la configurazione dovrebbe restare. Dopo la
  configurazione, `Type` deve valere `NTP`:
  `Get-ItemProperty HKLM:\SYSTEM\CurrentControlSet\Services\W32Time\Parameters Type`.
- **Impostazioni → Data e ora**: lascia "Imposta ora automaticamente" acceso; **non** premere
  "Sincronizza ora", che su alcune versioni rimette `time.windows.com`.

### 3.7 Tornare indietro

PowerShell amministratore, sulla macchina da ripristinare:
```powershell
reg import "$env:USERPROFILE\Desktop\w32time_prima_$env:COMPUTERNAME.reg"
sc.exe config w32time start= <come era prima>
Restart-Service w32time
w32tm /config /update
```
Per `<come era prima>` guarda la riga `TIPO_AVVIO` nel file `w32time_servizio_prima_...txt`:
- `AUTO_START  (DELAYED)` → `delayed-auto` (è il caso del server [controllo 23/10]);
- `AUTO_START` → `auto`;
- `DEMAND_START` → `demand`.

Controllo: `w32tm /query /status` torna come prima.

## 4. Il controllo: `controllo_orologi.py`

Windows dice quanto pensa di essere d'accordo con il gateway. Il nostro controllo misura invece
**quanto sono d'accordo server e ZBook tra loro**, con i PING che il PC paziente manda già al server
una volta al secondo, sulla stessa connessione delle immagini. Così si verifica il risultato vero,
quello che conta per le misure.

```powershell
python controllo_orologi.py --data 20261023
python controllo_orologi.py --data 20261023 --prove prima_sincro sincro_
```
(dalla cartella `ORCHESTRATORE`; di base legge le prove in `..\PC PAZIENTE\misure`; con l'ambiente
del PC paziente: `& "..\PC PAZIENTE\.venv\Scripts\python.exe" controllo_orologi.py ...`)

Scrive in `misure\orologi_<data_ora>\` `controllo_orologi.csv` e `controllo_orologi.md`. Per ogni prova:

| Cosa | Significato |
|---|---|
| scarto ± incertezza | orologio del server − orologio del PC. Il valore vero sta di sicuro dentro: l'incertezza è metà del giro dei PING usati |
| scarto all'inizio → alla fine, deriva (µs al secondo) | quanto gli orologi si allontanano durante la prova. Con NTP che funziona: quasi 0. Solo con almeno 50 PING (prove da 50 s in su): con meno sarebbe rumore |
| salti | correzioni brusche di un orologio durante la prova: la prova va rifatta |
| PING impossibili | giro ≤ 0: un orologio è stato spostato mentre il PING viaggiava. Si scartano; se ce ne sono, meglio rifare la prova |
| tratti diretti | PC → server (t4 − t1), server → PC (t11 − t5, t12 − t6): contengono lo scarto |
| tratti corretti | gli stessi, tolto lo scarto misurato dai PING (con la deriva). Valgono ± l'incertezza |
| metà del giro | (andata + ritorno) / 2: non dipende dagli orologi |
| giudizio | "d'accordo entro 0,5 ms", "entro 2 ms", "NON d'accordo" oppure "non si può dire" (incertezza troppo grande) |

**Come si fa la stima** (come NTP, vedi §1): ogni PING dà uno scarto θ e un giro δ. Il vero sta
dentro θ ± δ/2, comunque siano andata e ritorno. I PING che restano in coda dietro un'immagine hanno
δ grande, quindi:
- lo scarto è la mediana del 10% di PING più veloci, e l'incertezza dichiarata è il loro δ/2 più grande;
- la deriva è una retta tra il PING più veloce di ogni gruppo di 10, con la mediana delle pendenze
  (Theil-Sen): un gruppo senza PING liberi non la sposta;
- c'è un salto quando, tra due PING veloci vicini, lo scarto cambia di sicuro di più di 1 ms, tolti
  incertezza e deriva. Qui la deriva è la mediana delle pendenze tra PING vicini: così un salto non si
  "spalma" in una deriva;
- il giudizio guarda il caso peggiore di tutta la prova (scarto all'inizio e alla fine, più
  l'incertezza), non solo la media.

**Cosa ci si aspetta oggi** [ipotesi]:
- **prima** della configurazione: scarto di circa +1,8 s (server avanti), giudizio "NON d'accordo". Il 23/10
  la prova `prima_sincro_01` ha dato +1802,3 ms: il server era avanti di 1,746 s sul gateway e lo ZBOOK
  indietro di 0,058 s (1,746 + 0,058 = 1,804 s);
- **dopo**: scarto sotto 1 ms, deriva quasi 0, nessun salto. Il tratto diretto PC → server si avvicina
  alla metà del giro.

**Collaudo** (23/10):
- 19 controlli automatici con orologi finti passano: scarto noto, andata e ritorno diversi, deriva,
  deriva al limite su 10 minuti, salto da 5 ms e da 1,5 ms, orologio corretto in fretta (non è un
  salto), PING in coda, PING impossibili, da 1 a 4 PING, prova corta, orologi lontani 1,8 s, p95,
  filtri da riga di comando;
- una revisione indipendente del codice ha trovato 1 problema grave e 3 medi, tutti corretti;
- 10 errori inseriti apposta nel programma (segni, colonne, p95, salti, giudizio) vengono tutti presi;
- prova generale qui, con il server IA e il PC paziente veri su un solo computer (scarto vero 0):
  `0,03 ± 0,25 ms`, "d'accordo entro 0,5 ms";
- prove vere del 21/10, sempre su un solo computer:
  - normali: `0,027 ± 0,397 ms`, "d'accordo entro 0,5 ms";
  - con 5 ms aggiunti all'andata e 2 al ritorno: `1,7 ± 4,5 ms`, "non si può dire". È giusto: con
    andata e ritorno così diversi, i PING non bastano.

```
..\rete6g\venv\Scripts\python.exe -m unittest discover -s tests -v
```

## 5. Limiti

- **L'incertezza non scende sotto metà del giro dei PING** (in laboratorio 0,2–0,4 ms). I PING viaggiano
  sulla stessa connessione delle immagini e a volte restano in coda: un canale PING separato in UDP la
  ridurrebbe, ma cambierebbe server e PC.
- **Il visore** usa un suo cronometro, non l'ora di sistema: per il tratto PC → visore resta la metà
  del giro della ricevuta.
- **Con netem sul gateway** i PING (e NTP stesso) vedono andata e ritorno diversi, e lo scarto stimato
  si sposta di metà della differenza. L'incertezza dichiarata lo contiene, ma diventa grande.
- Solo libreria standard di Python (3.8 o più recente).
