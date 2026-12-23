# GATEWAY — blocco "Gateway / Router" della catena di tele-riabilitazione

Il gateway è il "casello" tra PC paziente e server IA: ogni messaggio ci entra da una scheda ed
esce dall'altra. Questa cartella serve a **cronometrare il passaggio dal casello**: t2, t3 per le
immagini, t7–t10 per mano e giudizio.

```
PC paziente ──► eno1 ┃ GATEWAY ┃ ens1 ──► SERVER IA
   t1          t2 ◄──┨ tcpdump ┠──► t3        t4, t5, t6
   t11, t12    t9 ◄──┨ tc/netem┠──◄ t7        (MANO)
               t10 ◄─┨         ┠──◄ t8        (GIUDIZIO)
```

Come funziona, in tre passi:
1. **sul gateway** `cattura_gateway.sh` registra con tcpdump i pacchetti delle due schede, con l'ora
   di passaggio (orologio del gateway);
2. **sul server** (o dove si vuole) `analisi_gateway.py` legge le due catture, rimette in fila i
   pacchetti, apre le buste WebSocket e ritrova ogni messaggio (FRAME, MANO, GIUDIZIO, PING, PONG)
   dal suo contenuto: tipo, numero del frame e t1;
3. unisce tutto ai file del PC paziente (t11, t12) e calcola i tempi.

Il programma usa solo la libreria standard di Python (3.8 o più recente): niente Wireshark,
scapy o numpy. Gira quindi anche sul gateway così com'è.

## Cosa c'è nella cartella

| File | A cosa serve |
|---|---|
| `cattura_gateway.sh` | **sul gateway**: avvia i due tcpdump (porta 8765 dell'app **e** 8766 dei PING degli orologi), salva catture e stato del gateway (con code e filtri di tc) |
| `gw_controllo.sh` | **sul gateway**: controllo in sola lettura prima delle misure, elenco OK / ATTENZIONE |
| `gw_prepara.sh` | **sul gateway**: fa passare il traffico ZBook ↔ server (piano B), salvando lo stato di partenza |
| `gw_ripristina.sh` | **sul gateway**: rimette lo stato di partenza salvato da `gw_prepara.sh` |
| `gw_netem.sh` | **sul gateway** (strada alias 10.66, dal 02/11): `prepara` / `stato` / `prova` / `togli-netem` / `chiudi`; controlla le impostazioni di 01G senza cambiarle; `prova` misura l'apertura TCP sulla 8765 e sulla 8766 e dà un verdetto (vedi "netem solo sull'app") |
| `02G-netem-plp.sh` | **sul gateway**: netem solo sui flussi dell'app (TCP 8765 e il video su SRT: UDP 1234 dal 10/11, UDP 8767 dal 05/11 al 09/11) verso 10.66.2.2 (ens1) e 10.66.1.1 (eno1); PING degli orologi (8766), ICMP e NTP fuori. Lo toglie `gw_netem.sh togli-netem` (solo il nostro) o `03G-netem-reset.sh` del prof (tutto) |
| `netem_alias.ps1` | **su server e ZBOOK** (amministratore): mette, controlla e toglie l'alias 10.66 del PC; procedura in `..\plan\procedura_netem_20261103.md` |
| `report_netem.py` | report finale di una giornata con netem: `analisi_giornata` + `tabella_risultati` + `controllo_orologi` + netem e filtro letti dalle catture e controllati (anche: il giro dei PING sulla 8766 non deve crescere) → `misure\report_netem_<data>_<ora>\report_netem.md` + `.json` + `report_netem_<data>.pdf`, con grafici e schema (aiutanti: `netem_gateway.py`, `report_netem_testo.py`, `report_testo_perdita.py`; vedi "Report dal 04/11") |
| `perdita_gateway.py` | perdita davvero applicata da netem, contata dalle catture (pacchetti entrati da una scheda e mai usciti dall'altra), attraversamento del GW pacchetto per pacchetto, esito "TCP non regge" e stima di Mathis |
| `video_paziente.py` | dal PC paziente: immagini al secondo, bitrate del video (spedito e offerto), immagini buttate, tempi dalla cattura dell'immagine (prima di t1) |
| `grafici_report.py`, `schema_misure.py` | grafici del report (barre con mediana e p95, barre impilate dei tratti, controllo netem) e schema dei punti di misura t1–t12 (matplotlib, facoltativo) |
| `report_pdf.py` | il report in PDF con le immagini e la tabella completa in appendice; serve reportlab, quindi `report_netem.py` lo lancia con il Python di anaconda (`--python-pdf`) |
| `jitter_report.py`, `server_report.py`, `scenari_solo_pc.py`, `latenza_percepita.py` | jitter RFC 3550 per prova; tempi dentro il server per configurazione; scenari con i tempi solo da PC e server (SRT, Wi-Fi, 5G) |
| `appendici\` | testi da mettere in fondo al report: ogni `*.md` viene copiato nella cartella del report come `appendice_<nome>.md` e aggiunto in fondo al PDF, in ordine di nome, ognuno su una pagina nuova (oggi: `jitter_netem.md`, il jitter di netem spiegato) |
| `analisi_gateway.py` | il programma: catture (+ file del PC paziente) → tabelle e riepilogo |
| `analisi_giornata.py` | tutte le prove di una giornata in una volta, con il riepilogo per scenario |
| `prove_giornata.py` | abbina le cartelle del gateway a quelle del PC e decide se una prova vale |
| `tabella_risultati.py` | la tabella per il prof: media, mediana, deviazione standard e p95 di ogni tratto, per scenario |
| `leggi_pcap.py` | legge i file di cattura (pcap e pcapng, orari in µs o ns) |
| `pacchetti_tcp.py` | apre le buste Ethernet / IP / TCP |
| `flussi_tcp.py` | rimette in fila i byte di ogni connessione, con l'ora della prima volta che passano |
| `websocket_pl.py` | apre le buste WebSocket (toglie la "maschera") e legge tipo, frame_id e orari |
| `abbina.py` | ritrova lo stesso messaggio sulle due schede e calcola i tempi |
| `finto_gateway.py` | per le prove senza gateway: gira i byte tra PC e server e scrive due catture |
| `scrivi_pcap.py` | scrive catture finte (per il finto gateway e i controlli) |
| `orologio.py` | **copia identica** di quello in `..\SERVER IA\` (un controllo verifica che resti tale) |
| `tests\` | controlli automatici |
| `catture\`, `misure\` | catture del collaudo e risultati delle analisi |

## Cosa viene misurato

| Istante | Dove | Cosa |
|---|---|---|
| t2 | gateway, scheda lato paziente (`eno1`) | il FRAME è entrato tutto |
| t3 | gateway, scheda lato server (`ens1`) | il FRAME è uscito tutto |
| t7 / t8 | gateway, lato server | MANO / GIUDIZIO sono entrati |
| t9 / t10 | gateway, lato paziente | MANO / GIUDIZIO sono usciti |
| t1, t4, t5, t6 | PC e server | si leggono dentro i messaggi stessi |
| t11, t12 | PC paziente | da `paziente_messaggi.csv` |

Per t2, t3 e t7–t10 conta l'istante in cui il messaggio è passato **tutto** (in pratica l'ultimo
byte; conta di più solo se un pezzo perso viene rimandato dopo): anche il server prende t4 quando
il messaggio è arrivato tutto. L'istante del primo byte si salva a parte (`t2_primo_ns`, `t3_primo_ns`).

Ogni tempo usa **un solo orologio**, quindi non serve sincronizzare niente:

```
gateway, andata          t3 − t2                   orologio del gateway
gateway, ritorno         t9 − t7   (t10 − t8)      orologio del gateway
server                   t5 − t4   (t6 − t4)       orologio del server
totale                   t11 − t1  (t12 − t1)      orologio del PC paziente
rete lato paziente       (t11 − t1) − (t9 − t2)    andata + ritorno PC ↔ gateway
rete lato server         (t7 − t3) − (t5 − t4)     andata + ritorno gateway ↔ server
```

e la somma torna: **totale = rete lato paziente + gateway andata + rete lato server + server +
gateway ritorno**. Le due "reti" comprendono anche il tempo dentro i sistemi operativi dei PC.

È come cronometrare una corsa: se partenza e arrivo li segna lo stesso cronometrista, il tempo
è giusto anche se il suo orologio va avanti. Gli orologi devono andare d'accordo solo per i
tratti in un solo verso tra due macchine (PC → gateway, gateway → server): per quelli
`gateway_ping.csv` dà una stima dello scarto tra gli orologi, ricavata dai PING come fa NTP,
con la sua incertezza.

### Jitter

Il jitter dice quanto **cambia** un tempo da un frame al successivo: è la differenza in valore
assoluto tra i tempi di due frame consecutivi (|IPDV|, RFC 3393 / RFC 5481). Per il GIUDIZIO si
usano due GIUDIZI consecutivi: il server li manda solo quando la LSTM è libera, quindi a volte
saltano qualche frame. Se un frame manca da tutte e due le catture, le coppie a cavallo del buco
non contano. Per ogni tempo si danno la media (`jitter_medio`, il jitter di RFC 3550 senza lo
smorzamento) e il 95° percentile (`jitter_p95`). Per i tempi a un orologio c'è anche il PDV di
RFC 5481 (`pdv_p95` = 95° percentile − minimo).

Il jitter si calcola anche per i **tratti in un solo verso**, colonne `tratto_*` dei CSV:

```
verso il server     PC → gateway        t2 − t1      gateway → server   t4 − t3
verso il paziente   server → gateway    t7 − t5      gateway → PC       t11 − t9   (GIUDIZIO: t8 − t6, t12 − t10)
```

Questi valori contengono lo scarto tra due orologi, quindi **come ritardi non valgono**. Il loro
jitter sì: lo scarto è lo stesso per due frame vicini e nella differenza si cancella. È come due
cronometri che segnano ore diverse ma vanno quasi alla stessa velocità: non dicono quanto dura il
tratto, ma dicono di quanto un frame è stato più lento del precedente. Così si vede in quale
tratto, e in quale verso, nasce il jitter (per esempio quello aggiunto da netem). I jitter dei
tratti non si sommano: il totale (t11 − t1) va letto a parte.

Due limiti:
- **orologi lasciati liberi:** vanno a velocità un po' diverse (10–100 parti per milione), cioè
  pochi µs in più ogni 33 ms. È trascurabile;
- **orologio corretto durante una prova:** NTP o chrony lo rallentano o lo accelerano, oppure lo
  fanno saltare. Questo entra nel jitter dei tratti. Un salto si vede come una sola differenza
  enorme, e nello stesso istante una opposta nell'altro verso della stessa macchina: alza la media
  e il massimo, ma sposta poco il p95. Meglio che gli orologi non vengano toccati durante le prove
  (`stato_gateway.txt` salva `chronyc tracking` prima e dopo).

## Come si usa (prova vera)

**Una volta sola.**
1. Far passare il traffico dal gateway: una rotta sullo ZBook (`192.0.2.90`) verso il server
   via `.95`, una sul server verso lo ZBook via `.96`, inoltro acceso sul gateway. Sul gateway lo
   fa `gw_prepara.sh` (sotto); la procedura completa è in `..\plan\procedura_misure_20261026.md`.
2. Copiare gli script sul gateway, da PowerShell (la password la scrivi tu):
   ```
   scp GATEWAY\cattura_gateway.sh GATEWAY\gw_controllo.sh GATEWAY\gw_prepara.sh GATEWAY\gw_ripristina.sh gwuser@192.0.2.95:
   ```

### Un GW diverso da quello di Torino: plp_gw.conf (dal 12/11, per Remoto)

`gw_netem.sh`, `02G-netem-plp.sh` e `../AUTOMATICO/gw_segue.py` leggono, se c'è, `plp_gw.conf` accanto a loro (oppure
il file indicato da `PLP_GW_CONF`); senza il file valgono i valori di Torino e il comportamento non cambia. Modello
commentato: `plp_gw.conf.esempio`. Impostazioni: `SCHEDA_PAZIENTE`, `SCHEDA_SERVER`, `MODO=alias` (server IA su un
cavo del GW, 10.66.2.2) oppure `MODO=nat` (server lontano con IP pubblico, NAT sul GW), `IP_SERVER`, `GW_NOSTRO=1`
(`prepara` accende inoltro, spegne gli offload e mette le regole iptables "plp" e il NAT salvando com'era in
`.stato_gw_nostro` accanto al file; `chiudi` rimette tutto), `RTT_BASE_MS` (coda con la banda e tolleranza della
`prova`), `MAC_PAZIENTE`/`MAC_SERVER` facoltativi. `bash gw_netem.sh schede` elenca le schede. Sui PC Windows la strada
la mette `rete_gw.ps1` (al posto di `netem_alias.ps1`, che resta per Torino). Collaudi: `tests/test_gw_remoto.py`.
Guida d'uso: `../PACCHETTO/GUIDA_REMOTO.md`, capitolo 6.

### Gli script del gateway (dal 26/10)

Tutti e tre girano **sul gateway**, chiedono una volta la password di sudo (non la salvano) e
accettano gli stessi parametri facoltativi: `[scheda_lato_paziente] [scheda_lato_server] [ip_zbook]
[ip_server]`, predefiniti `eno1 ens1 192.0.2.90 192.0.2.117`.

- `bash gw_controllo.sh` non cambia niente. Legge schede (stato, velocità, duplex), ponti, rotte,
  `sysctl`, sudo, firewall (iptables, nft, ufw/docker/firewalld), netem, programmi, disco e chrony.
  Finisce con un elenco OK / ATTENZIONE; ogni ATTENZIONE rimanda a una sigla di
  `..\plan\rischi_gateway_20261026.md`. Esce con 0 se è tutto OK, 2 se c'è qualcosa da guardare.
- `bash gw_prepara.sh` mette il piano B, tutto temporaneo:
  - `ip_forward=1`, `arp_ignore=1`, `arp_announce=2`, `send_redirects=0`;
  - le rotte `/32` dello ZBook su `eno1` e del server su `ens1`;
  - due regole ACCEPT ZBook ↔ server, solo se il firewall può bloccare l'inoltro.
  
  Prima scrive lo stato di partenza in `~/stato_iniziale_<data_ora>.txt` (una riga per valore: `SYSCTL`,
  `QDISC`, `POLITICA_FORWARD`, `ROTTA_PRIMA`, poi `AGGIUNTO` per ciò che aggiunge). Il nome del file
  attivo è in `~/.gw_preparazione_attiva`. Rilanciato, rifà solo quello che manca e tiene lo stato
  della prima volta. Alla fine controlla con `ip route get` e stampa i `route add` per ZBook e server.
- `bash gw_ripristina.sh [file_stato]` toglie solo ciò che risulta `AGGIUNTO` e toglie netem, prio,
  tbf o htb da una scheda che all'inizio non li aveva. Poi rimette i `sysctl` di partenza, anche quelli
  cambiati a mano durante il giorno. Ogni riga del file viene controllata prima di usarla: una riga
  strana ferma tutto senza cambiare niente. Rilanciabile.

**Ogni prova**, sempre con lo stesso nome (es. `lab_rete_normale`):
1. server: `python server_ia.py --nome-prova lab_rete_normale --una-sessione`
2. gateway: `bash cattura_gateway.sh lab_rete_normale eno1 ens1 8765`
   - il quarto valore è la porta TCP dell'app, oppure più porte TCP separate da virgole (`8765,8766`). Si
     catturano **sempre** la porta TCP 8766 dei PING degli orologi e la porta UDP 1234 del video su SRT (8767 fino al 09/11): il
     filtro di tcpdump è `tcp port 8765 or tcp port 8766 or udp port 1234` anche con il comando di prima
     (`... 8765`), e finisce in `stato_gateway.txt` e nel terminale;
   - chiede la password di sudo (la scrivi tu, non viene salvata);
   - qualcuno deve aver fatto il login sul gateway, se no `ens1` è spenta;
   - un quinto numero, facoltativo, è la durata massima in secondi (predefinita 7200): dopo, le
     catture si fermano da sole anche se nessuno preme Ctrl+C;
   - con netem sulla scheda da cui passa l'ssh conviene lanciarlo dentro `tmux` (o dalla console):
     se l'ssh cade, lo script prova comunque a fermare e salvare le catture.
3. PC paziente: `python pc_paziente.py --server ws://<indirizzo del server>:8765/paziente --nome-prova lab_rete_normale ...`
4. a prova finita: **Ctrl+C** nello script del gateway. Lo script dice se tcpdump ha perso
   pacchetti, ed esce con codice 1 se una cattura si era fermata da sola prima del tempo.
5. copiare le catture sul server (PowerShell sul server):
   ```
   scp -r gwuser@192.0.2.95:catture/lab_rete_normale_gateway_<data_ora> GATEWAY\catture\
   ```
   e la cartella delle misure del PC paziente (`PC PAZIENTE\misure\lab_rete_normale_paziente_<data_ora>`).
6. analisi:
   ```
   ..\rete6g\venv\Scripts\python.exe analisi_gateway.py --catture catture\lab_rete_normale_gateway_<data_ora> --paziente "<cartella del PC paziente>"
   ```
   Si leggono insieme la porta dell'app (`--porta`, 8765) e quella degli orologi (`--porta-orologio`,
   8766; `0` = solo l'app): ogni connessione si ricostruisce da sola e il verso di un messaggio lo dice
   la porta del server, quindi i PING sulla 8766 si abbinano come prima (g1–g4). Le catture vecchie, con
   la sola 8765, danno risultati identici. `run_info.json` dice per ogni scheda quanti messaggi di ogni
   tipo sono passati su ciascuna porta (`messaggi_per_porta`). Le stesse due opzioni ci sono in
   `analisi_giornata.py` e `report_netem.py`.

Rete peggiorata: con la strada degli alias 10.66 (dal 02/11) netem lo mette `02G-netem-plp.sh`, solo
sulla connessione dell'app (vedi "netem solo sull'app" qui sotto). tcpdump vede il pacchetto in
uscita **dopo** netem, quindi il ritardo aggiunto compare dentro "gateway, andata" o "gateway,
ritorno". Lo stato di netem viene salvato in `stato_gateway.txt`, prima e dopo la prova: `tc -s qdisc
show` (tutte le schede, con i contatori) e, dal 04/11, `tc qdisc show` e `tc filter show` di ens1 ed eno1.

### netem solo sull'app (dal 04/11; SRT dal 05/11: UDP 8767, dal 10/11 UDP 1234)

Il prof vuole che netem rallenti solo i flussi dell'app (video, comandi della grafica) e non i PING e le
altre misure. Per questo i PING degli orologi viaggiano su una connessione WebSocket a parte
(`ws://10.66.2.2:8766/orologio`) e netem prende solo i flussi dell'app: la connessione TCP della porta 8765
e, dal 05/11, il video su SRT (UDP, porta 1234 del server dal 10/11; 8767 dal 05/11 al 09/11). Su ogni scheda ci sono **due** filtri u32, tutti e
due `prio 2` e `flowid 1:3`:

| Scheda | Filtri u32 di `02G-netem-plp.sh` | Righe che stampa `tc filter show` |
|---|---|---|
| ens1 (verso il server) | TCP: `match ip dst 10.66.2.2/32 match ip protocol 6 0xff match ip dport 8765 0xffff` | `match 0a420202/ffffffff at 16`, `match 00060000/00ff0000 at 8`, `match 0000223d/0000ffff at 20` |
| | UDP: `match ip dst 10.66.2.2/32 match ip protocol 17 0xff match ip dport 1234 0xffff` | `match 0a420202/ffffffff at 16`, `match 00110000/00ff0000 at 8`, `match 000004d2/0000ffff at 20` |
| eno1 (verso il PC) | TCP: `match ip dst 10.66.1.1/32 match ip protocol 6 0xff match ip sport 8765 0xffff` | `match 0a420101/ffffffff at 16`, `match 00060000/00ff0000 at 8`, `match 223d0000/ffff0000 at 20` |
| | UDP: `match ip dst 10.66.1.1/32 match ip protocol 17 0xff match ip sport 1234 0xffff` | `match 0a420101/ffffffff at 16`, `match 00110000/00ff0000 at 8`, `match 04d20000/ffff0000 at 20` |

u32 mette ogni condizione in una parola di 32 bit dell'intestazione IP (8765 = `223d`, 1234 = `04d2`, 8767 = `223f` in
esadecimale; TCP = 6, UDP = 17 = `11`): il protocollo (byte 9) sta nella parola a 8, spostato di 16 bit; la
porta di destinazione (byte 22-23) è la metà bassa della parola a 20, quella di provenienza (byte 20-21) la
metà alta. Il secondo filtro con la stessa priorità finisce nella stessa tabella u32 (`fh 800::800` il TCP,
`fh 800::801` l'UDP), quindi `tc filter show` stampa la testa della tabella una volta sola. Ecco ens1 (eno1 è
uguale con `0a420101`, `223d0000/ffff0000` e `223f0000/ffff0000`):

```
filter parent 1: protocol ip pref 2 u32 chain 0
filter parent 1: protocol ip pref 2 u32 chain 0 fh 800: ht divisor 1
filter parent 1: protocol ip pref 2 u32 chain 0 fh 800::800 order 2048 key ht 800 bkt 0 flowid 1:3 not_in_hw
  match 0a420202/ffffffff at 16
  match 00060000/00ff0000 at 8
  match 0000223d/0000ffff at 20
filter parent 1: protocol ip pref 2 u32 chain 0 fh 800::801 order 2049 key ht 800 bkt 0 flowid 1:3 not_in_hw
  match 0a420202/ffffffff at 16
  match 00110000/00ff0000 at 8
  match 0000223f/0000ffff at 20
```

Restano fuori la 8766, il ping ICMP e NTP. I flussi dell'app sono rallentati nei due versi. tcpdump cattura
`tcp port 8765 or tcp port 8766 or udp port 1234` (l'analisi dei tempi legge solo il TCP: l'UDP di SRT
finisce tra i pacchetti scartati, "non_tcp").

- **Comandi.** `bash 02G-netem-plp.sh <ritardo> [jitter] [perdita] [banda]`: `10ms`; `50ms 5ms`; `50ms 5ms 1%`;
  `0ms 0ms 1%` (solo perdita); `10ms 0ms 1%`; `50ms 5ms 0.1%`.
  - **Perdite a raffica** (dal 10/11): `25ms 0ms ge:1%,30%,70%,0.1%` → `loss gemodel 1% 30% 70% 0.1%`
    (Gilbert-Elliott: buono → cattivo con p, cattivo → buono con r, perdita 1-h nel cattivo e 1-k nel buono).
    Rifiutato r = 0 con p > 0 (dallo stato cattivo non si esce più); p = 0 e 1-k = 0 = nessuna perdita.
    Il report la descrive con la perdita media del modello e allarga la tolleranza del conto dei persi
    (`netem_gateway.fattore_varianza_raffica`); per TCP segnala che Mathis con la perdita media è pessimista.
  - **Banda** (dal 10/11): `25ms 0ms 0% 20mbit` → `rate 20mbit` al posto di `rate 10gbit`, con la coda
    calcolata dalla formula del gruppo: `limit` = ⌈banda · (2,5 · RTT + ritardo + 4 · jitter) / (1374 B · 8)⌉,
    RTT = 2 · ritardo + 2 ms (20 / 10 / 8 Mbit/s con 25 ms → 283 / 142 / 113 pacchetti). Banda da 8kbit a
    meno di 1gbit (unità anche maiuscola); banda e coda si controllano prima di toccare le code. Nel report:
    i controlli dell'immagine e del giro PC ↔ GW diventano "non applicabile", con il motivo sotto la tabella;
    i pacchetti buttati in più sono «anche la coda piena» (non un errore della perdita); «Ci sta?» di TCP
    confronta il video con il più piccolo tra Mathis e la banda.

  Un valore 0 vuol dire "niente": niente
  `distribution normal` con jitter 0 (tc la rifiuterebbe) e niente `delay` con ritardo 0. Rifiutati prima
  di toccare le code: jitter senza ritardo, perdita oltre 100 %, niente da applicare (`0ms`, `0ms 0ms 0%`:
  per lo scenario normale c'è `gw_netem.sh togli-netem`). Se tc rifiuta un comando a metà, o arriva
  Ctrl+C, 02G toglie le code da tutte e due le schede e scrive "netem NON attivo: NON misurare": mai netem
  a metà. Alla fine 02G rilegge i filtri: se tc non stampa i due filtri attesi, toglie il netem appena
  messo e lo dice.
- **Riconoscere il nostro netem.** `gw_netem.sh` e `02G-netem-plp.sh` usano la stessa regola: ogni filtro
  (un nodo con `flowid`) deve essere u32, con `flowid 1:3` e con esattamente le sue righe `match`, in
  qualsiasi ordine e con qualsiasi spaziatura; non deve esserci niente altro. "Nostro di oggi" = i due
  filtri TCP 8765 e UDP 1234. "Nostro più vecchio" = TCP 8765 + UDP 8767 (05/11-09/11: `stato` dice ATTENZIONE
  "filtro del 05/11-09/11"), il solo TCP 8765 (04/11: ATTENZIONE "manca UDP 1234") o il solo indirizzo (03/11: "filtro VECCHIO"); `togli-netem` li toglie e 02G li
  sostituisce. Tutto il resto non si tocca mai: quello di altro utente (`fw`), i nostri con un filtro in più, un UDP
  su un'altra porta, protocolli e porte scambiati, un filtro ripetuto. (`netem_gateway.py`, cioè il
  report, ha la sua copia della regola, aggiornata dalla sessione del report.)
- **`bash gw_netem.sh prova`.** Dal GW apre 5 volte una connessione TCP sulla 8765 e sulla 8766, una
  dopo l'altra, e mette le mediane a confronto. La prova parte dal GW, quindi passa solo dal netem di ens1:
  con `10ms` la 8765 è circa **10 ms** (una volta il ritardo) più lenta della 8766, che resta come senza
  netem. Tolleranza: max(1 ms, 10 % del ritardo, 2 × jitter). eno1 (verso il PC) la prova non lo attraversa:
  si controlla che abbia gli stessi filtri e gli stessi parametri di ens1. L'UDP 1234 non si prova da qui
  (si controlla solo che il suo filtro ci sia). Verdetto in una riga: OK, oppure ATTENZIONE (8766
  rallentata, filtro vecchio o senza la parte UDP, netem di altri, eno1 non messo come ens1, 8766 chiusa perché
  il server IA non ha la connessione degli orologi o un firewall la blocca). Esce con 0 se è tutto a
  posto, 2 se c'è da guardare.
- **Nel report.** `report_netem.py` aggiunge al controllo di netem la riga "giro PING (porta 8766, fuori
  da netem)": giro = (t_d − t_a) − (t_c − t_b) di ogni PING, da `paziente_ping.csv`, crescita attesa 0
  (tolleranza come gli altri giri). Vale anche per gli scenari di sola perdita. Se nella cattura i PING
  viaggiavano sulla 8765 (prove fino al 03/11) la riga è "non applicabile". Se `stato_gateway.txt` ha i
  filtri, la sezione 2 dice se netem era solo sulla porta 8765 (e avvisa se no). Il netem di sola perdita
  si scrive "perdita 1 %, nessun ritardo" e non fa mai da riferimento.

### Report dal 04/11 (richieste del prof, punti 2.3 e 2.7)

Un solo comando (dalla cartella GATEWAY) fa md, JSON, grafici e PDF:

```powershell
..\rete6g\venv\Scripts\python.exe report_netem.py --data 20261104 --paziente ..\temp\zbook_20261104
```

- **Latenza percepita**, in testa al report e al PDF: t1 → MANO arrivata nel visore (stima con metà del giro
  PC ↔ visore), mediana e p95 sulle fasce del prof (50 / 100 / 150 ms), con la mano applicata accanto
  (`latenza_percepita.py`).
- **Schema dei punti di misura** (sezione 1): t1–t12, netem solo sulla porta 8765, PING sulla 8766 fuori da netem.
- **I due anelli affiancati** (sezione 3): grafica (t1 → t11, mano nel visore) e rete neurale (t1 → t12).
- **Grafico a barre**: mediana (barra) e p95 (barretta) di t1 → t11, t1 → mano nel visore, t1 → t12, rete + GW.
- **Barre impilate**: i tratti uno dopo l'altro (media, così la somma è la media del totale); a righe i tratti
  stimati come metà del giro. Gli scenari con perdita (centinaia di ms) hanno un pannello con la loro scala.
- **Bitrate** (sezione 2): byte dei JPEG / durata da `paziente_frame.csv`; "offerto" conta anche le immagini
  buttate dal PC.
- **Perdita applicata** (sezione 5): pacchetti TCP dell'app entrati da una scheda del GW e mai usciti
  dall'altra (firma: IP, porte, IP id, seq, lunghezza; netem butta prima di tcpdump). Esito "come impostata"
  entro 3 deviazioni standard della binomiale + 1 pacchetto; senza perdita impostata non deve sparire niente.
  I PING (8766) non devono perdere niente.
- **"TCP non regge: le immagini si accodano nel PC"**: negli scenari con perdita, al posto di "da controllare"
  per il giro PC ↔ GW e rete + GW, quando il giro PC ↔ GW è cresciuto e la perdita contata è quella impostata.
  Dal 04/11 anche gli scenari di sola perdita controllano i tempi (attesa 0). Con la stima di Mathis
  (massimo di TCP con quell'RTT e quella perdita) e i tempi **dalla cattura** dell'immagine (`t_cattura_ns`):
  con la perdita le immagini aspettano già prima di t1.
- **Jitter RFC 3550** (sezione 6): J = J + (|D| − J)/16 sulle stesse differenze, J medio e J finale per prova
  (`jitter_report.py`, `abbina.jitter_rfc3550`).
- **Server** (sezione 3): attesa, decodifica, MediaPipe, scena, LSTM per scenario e configurazione, dalle
  cartelle di `SERVER IA\misure` e `SERVER IA GPU\misure` abbinate con il t1 della prima immagine
  (`server_report.py`, `--server` per altre cartelle).
- **SRT, Wi-Fi, 5G** (`srt_*`, `wifi`, `hotspot5g`): tempi da PC e server, perdita e bitrate UDP (1234; 8767 dal 05/11 al 09/11, letta dal filtro) dalle
  catture per SRT, tabella "Collegamenti a confronto" (`scenari_solo_pc.py`). Il riferimento del controllo
  netem per `<configurazione>_<scenario>` è `<configurazione>_normale`.
- **Appendici**: ogni `appendici\*.md` va in fondo al report (`## Appendici`, con i link) e al PDF, su una pagina
  nuova, in ordine di nome. Cartella mancante o vuota: niente appendici, nessun errore.
- **PDF**: `report_pdf.py` (reportlab, Python di anaconda). Se nella cartella del report c'è un `sintesi.md`
  scritto a mano, va in testa al PDF: si rifà con
  `C:\Users\user\anaconda3\python.exe report_pdf.py misure\report_netem_<data>_<ora>`.
  `--senza-pdf` lo salta.

## File prodotti

In `misure\<prova>_gateway_<data_ora>\`:
- `gateway_frame.csv`: una riga per FRAME: t1, t2, t3, t4, t5, t7, t9, t11, primi byte, byte,
  pacchetti ripetuti, i tempi calcolati e i tratti in un solo verso `tratto_*` (in µs; vedi "Jitter");
- `gateway_giudizi.csv`: una riga per GIUDIZIO: t1, t2, t3, t4, t6, t8, t10, t12, i tempi e i tratti;
- `gateway_ping.csv`: una riga per PING: t_a, g1, g2, t_b, t_c, g3, g4, t_d, il giro più
  breve di ciascun lato e lo scarto tra gli orologi (gateway − PC, server − gateway);
- `gateway_messaggi.csv`: ogni messaggio visto, di qualsiasi tipo, con entrata, uscita e attraversamento;
- `run_info.json`: catture lette (dimensione, impronta SHA-256, formato, precisione degli orari),
  pacchetti scartati, contatori della lettura, riepilogo (mediana, 95° percentile, massimo, media;
  in `jitter_us` il jitter di ogni tempo e di ogni tratto) e **avvisi**.

Le tabelle si uniscono a quelle di server e PC con `frame_id` e `t1_ns`.

**Gli avvisi vanno letti prima dei numeri** (sono anche nel terminale, con "ATTENZIONE"). Dicono
che la prova non è andata come doveva:
- **traffico "a U"**: lo stesso traffico entra ed esce dalla stessa scheda. Succede se il server o
  lo ZBook mandano i pacchetti alla scheda sbagliata del gateway (le due schede stanno nella stessa
  rete e rispondono l'una per l'altra, "ARP flux"). Allora l'altra scheda non vede niente e i tempi
  non valgono. Si riconosce dal TTL: ogni router lo scala di 1, quindi una scheda che vede lo
  stesso pacchetto con due TTL diversi lo ha visto entrare e uscire. Rimedio: `arp_ignore=1` e
  `arp_announce=2` sul gateway (vedi il piano degli alias), poi ripetere la prova;
- una scheda senza nessun messaggio, molti messaggi visti da una scheda sola, tempi del gateway
  negativi (lato paziente e lato server scambiati), pacchetti tagliati dalla cattura, file
  troncati, messaggi compressi.

## Tutte le prove di una giornata

A fine giornata, con le catture copiate in `catture\` e le cartelle del PC paziente copiate in
`..\PC PAZIENTE\misure\`:

```
..\rete6g\venv\Scripts\python.exe analisi_giornata.py --data 20261023
```

- **Abbinamento.** Ogni cattura `<prova>_gateway_<data_ora>` va con la cartella del PC
  `<prova>_paziente_<data_ora>` con lo stesso nome. Se un nome compare più volte (una prova rifatta
  con lo stesso nome), decide il contenuto. Ogni cattura va con la cartella del PC che ha mandato i
  suoi FRAME: il t1 scritto dal PC dentro ogni FRAME si ritrova nella cattura. Le ore nei nomi
  delle cartelle non servono: vengono da due orologi diversi.
- **Scenario.** È il nome senza il numero finale: `normale_01` e `normale_02` → scenario `normale`.
- **Quando una prova vale.** Entra nel riepilogo del suo scenario solo se:
  - c'è la cartella del PC, è proprio la sua (t11 ritrovato per almeno il 90% dei MANO) e il PC ha
    finito per durata;
  - tcpdump ha scritto i suoi conteggi finali e non ha perso pacchetti;
  - le regole di rete (`tc`: netem, ma anche tbf e htb) erano uguali prima e dopo la prova;
  - la cattura contiene almeno il 90% dei FRAME mandati dal PC;
  - l'analisi non ha dato avvisi.

  Le altre restano nell'elenco, con il motivo. `--includi-tutte` le usa comunque nel riepilogo, e
  `riepilogo.md` lo scrive. Una prova con file rovinati risulta "analisi non riuscita", senza
  fermare le altre.
- **Cosa scrive**, in `misure\giornata_<data_ora>\`:
  - `riepilogo.md`, da leggere per primo:
    - le misure per scenario (mediana / 95° percentile in ms), con le prove usate, le regole di
      rete e quanti frame;
    - il jitter per scenario (medio / 95° percentile in ms), tratto per tratto lungo la catena;
    - l'elenco delle prove;
    - la sezione "Da controllare": prove escluse e perché, file mancanti, nomi ripetuti, cartelle
      del PC senza catture;
  - `riepilogo_scenari.csv`: per ogni scenario e misura, i frame di tutte le prove usate insieme
    (n, mediana, p95, massimo) e la mediana più bassa e più alta tra le prove; per il jitter le
    differenze tra frame vicini, prese dentro ogni prova e poi messe insieme (coppie, media, p95);
  - `riepilogo_prove.csv`: una riga per prova;
  - `riepilogo.json`: cartelle lette, motivi delle esclusioni, cartelle del PC senza catture;
  - una sottocartella per prova, con i risultati completi di `analisi_gateway.py`.
- **Misure riassunte.**
  - Totale MANO e GIUDIZIO, i due tratti di rete, il gateway nei due versi, il server.
  - Dal PC paziente: il tratto PC ↔ visore e le stime "t1 → mano nel visore" e "t1 → mano applicata".
  - Jitter: i quattro tratti in un solo verso, il gateway nei due versi, il server, i due totali.
- Senza `--data` si analizzano tutte le prove nella cartella. Le cartelle si possono cambiare con
  `--catture` e `--paziente`.

### La tabella dei risultati (dal 23/10)

Dopo `analisi_giornata.py`, una riga per ogni tratto della catena (da t1 a t12), per scenario, con
numero di campioni, media, mediana, deviazione standard (n − 1) e p95 in ms, e una nota "esatto"
(un solo orologio) o "stima" (tratto in un solo verso tra due PC = metà del giro di quel tratto):

```
..\rete6g\venv\Scripts\python.exe tabella_risultati.py --giornata misure\giornata_<data_ora>
```

Scrive `tabella_risultati.csv` e `tabella_risultati.md` nella cartella della giornata. Usa solo le prove
valide (`--includi-tutte` per tutte); se la giornata è stata copiata altrove, le ricevute del visore si
cercano per nome in `--paziente`. Senza catture del gateway: `--senza-gateway --data AAAAMMGG` usa solo
le cartelle del PC paziente (totali, server, giro PC ↔ server, visore). `--modello --uscita <cartella>`
scrive il modello vuoto. Sulla giornata del 21/10 dà gli stessi numeri di `riepilogo.md`.

## Prova senza gateway: il finto gateway

Si mette in mezzo tra PC paziente e server su un PC qualsiasi, gira i byte e scrive le due
catture come farebbe tcpdump. Può aggiungere un ritardo fisso in ogni verso (come netem):
l'analisi lo deve ritrovare.

```
..\rete6g\venv\Scripts\python.exe finto_gateway.py --cartella catture\prova_finta --ritardo-verso-server 5 --ritardo-verso-paziente 2 --una-connessione
python pc_paziente.py --server ws://127.0.0.1:8766/paziente --sorgente sintetica --secondi 30
..\rete6g\venv\Scripts\python.exe analisi_gateway.py --catture catture\prova_finta --paziente "<cartella del PC paziente>"
```

Con `--nat` il lato server mostra indirizzo e porta del gateway, come un router con NAT: serve a
controllare che i messaggi si abbinino lo stesso. Con `--una-connessione` si chiude da solo quando
finisce la prima connessione che ha portato dati (una semplice prova di collegamento non conta).

## Controlli automatici

```
..\rete6g\venv\Scripts\python.exe -m unittest discover -s tests -v
```

I controlli coprono:
- lettura di pcap e pcapng (µs, ns, 2^-n s, little e big endian, file troncati o rovinati);
- buste Ethernet, VLAN, IP nudo, Linux cooked, loopback, IPv4 e IPv6; riempimento Ethernet tolto;
  frammenti, UDP, altre porte e pacchetti tagliati;
- flussi TCP: fuori ordine, ritrasmissioni (anche unite in un pacchetto solo), buchi, numerazione
  che riparte da zero, cattura partita a connessione aperta, connessioni con le stesse porte;
  150 flussi a caso confrontati byte per byte con un modello semplice; traffico "a U" (due TTL);
- WebSocket: maschera, messaggi spezzati o uniti, frammenti, messaggi di controllo, messaggi
  estranei, compressi o di testo, buco sull'intestazione con ritorno in fila, intestazione letta
  solo in parte;
- d'accordo con `..\SERVER IA\protocollo.py` (se presente);
- formule dei tempi, somma che torna, scarti tra gli orologi dai PING più veloci (con
  un'incertezza che contiene davvero lo scarto vero), percentili come numpy;
- jitter: valori noti, buchi che spezzano le coppie (anche un frame sparito da tutte e due le
  catture), scarto tra gli orologi che si cancella, nessuna coppia a cavallo tra due prove dello
  stesso scenario;
- analisi completa da catture con orari noti, anche da riga di comando; avvisi (traffico a U);
- giornata finta, analizzata come le giornate vere:
  - abbinamento per nome e, per i nomi ripetuti, dal contenuto (anche una prova rifatta con lo
    stesso nome);
  - prove escluse per: cartella del PC di un'altra prova, pacchetti persi, tcpdump fermato di colpo,
    stato del gateway incompleto, regole di rete cambiate (anche tolte e rimesse uguali), PC finito
    prima, cartella del PC mancante;
  - una prova con file rovinati non ferma le altre;
  - riepilogo per scenario con i valori attesi, `--includi-tutte`, filtro per data;
- tabella dei risultati: statistiche con valori noti (anche la metà del giro), giornata finta con
  tempi noti tratto per tratto, prove escluse e `--includi-tutte`, risultati mancanti, giornata e
  cartelle del PC copiate altrove, prove del solo PC, modello vuoto, parametri sbagliati;
- finto gateway: byte girati identici, catture giuste, una prova di collegamento non lo chiude;
- prova completa: server finto + finto gateway con ritardi noti + programma vero del PC paziente
  (anche con NAT);
- compatibilità: sintassi di Python 3.8, solo libreria standard, `orologio.py` identico al server,
  a capo Linux (LF) in tutti gli script `.sh`;
- script del gateway (`test_script_gateway.py`, con il bash di Git su Windows): `bash -n` su tutti e
  quattro, poi un **gateway finto**. Al posto di `ip`, `sysctl`, `iptables`, `tc`, `sudo`, `chronyc`,
  `systemctl`, `df` ecc. ci sono piccoli script che registrano ogni chiamata e tengono rotte, sysctl,
  firewall e code in file. Si controlla che:
  - `gw_controllo.sh` non scriva mai niente e trovi ogni problema (scheda spenta, 100 Mbit/s,
    FORWARD DROP, NAT, netem, chrony non sincronizzato, disco, rotta di default, docker, tcpdump
    mancante, ponte, rotta /32 diversa, preparazione rimasta, niente sudo);
  - `gw_prepara.sh` scriva lo stato giusto e metta tutto; rilanciato non ripeta niente; apra il
    firewall solo quando serve; con sudo negato o una scheda sbagliata non cambi niente; con una rotta
    di altri o un guasto a metà si fermi;
  - `gw_ripristina.sh` rimetta lo stato **identico**, file per file, anche dopo netem e un `rp_filter`
    cambiato a mano; lasci il netem che c'era già; rifiuti un file di stato manomesso.
- netem solo sull'app (`test_gw_netem.py`, `test_netem_plp.py`, gateway finto con bash di Git). Il `tc`
  finto (`tests\tc_finto.py`) rifiuta e stampa come iproute2: regole di u32 (pack_key8/16, parole unite)
  e di netem ricopiate da `f_u32.c` e `q_netem.c`, compreso il rifiuto di `distribution` con jitter 0. Si
  controlla che:
  - `02G-netem-plp.sh` dia a tc esattamente i due filtri per scheda (TCP 8765 e UDP 1234) e i parametri di netem per `10ms`,
    `50ms 5ms`, `50ms 5ms 1%`, `0ms 0ms 1%`, `10ms 0ms 1%`, `50ms 5ms 0.1%`, `0ms 0ms 100%`; rifiuti
    jitter senza ritardo, perdita oltre 100 % e "niente da applicare"; con tc che rifiuta a metà (anche sopra
    lo scenario di prima) o un'interruzione lasci tutte e due le schede pulite, e rilanciato funzioni;
    sostituisca il filtro vecchio; non tocchi il netem di altro utente, un filtro a metà o il nostro u32 con un altro
    filtro accanto; si fermi se tc stampa il filtro in un altro modo;
  - `gw_netem.sh` riconosca il filtro di oggi (anche con righe in altro ordine e spazi diversi) e quello
    vecchio (segnalato e tolto), e lasci stare tutti gli altri (u32 + fw, UDP, due flowid, ...);
  - `prova` dia il verdetto giusto: senza netem, netem solo sull'app, anche la 8766 rallentata, jitter,
    sola perdita, eno1 non messo come ens1, 8766 o 8765 chiusa, filtro vecchio, netem di altro utente; una prova con aperture TCP vere
    (bash, `/dev/tcp`) verso una porta locale aperta e una chiusa;
- `cattura_gateway.sh` (`test_cattura_gateway.py`, con finti `sudo`, `tcpdump`, `tc`, `ip` e il `timeout`
  vero): filtro di tcpdump con TCP 8765, TCP 8766 e UDP 1234 per ogni forma del quarto parametro, parametri sbagliati, una
  prova intera fino alla durata massima con `stato_gateway.txt` letto da `netem_gateway.py` (filtri
  compresi) e da `prove_giornata.py` (code non contate due volte);
- analisi con due connessioni tra gli stessi PC (app 8765 e orologi 8766): PING abbinati, verso giusto,
  `messaggi_per_porta`; catture vecchie con risultati identici; report con il giro dei PING (OK, cresciuto,
  non applicabile, sola perdita) e il filtro di netem.

Prima del 04/11 `cattura_gateway.sh` era stato provato solo a mano con finti `sudo`, `timeout` e
`tcpdump` (fermata con Ctrl+C, cattura che si ferma da sola, durata massima). Sul gateway vero restano
da vedere: come stampa i filtri il suo `tc` (02G lo controlla da solo alla fine), le aperture TCP di
`prova` e i tre `gw_*.sh` del 26/10.

## Collaudo (20/10/2026, su questo PC)

Su questo PC (tutto su 127.0.0.1, quindi con un solo orologio) hanno girato insieme:
- il SERVER IA vero (MediaPipe + LSTM), con immagini sintetiche senza mano;
- il finto gateway, con 5 ms di ritardo verso il server e 2 ms verso il paziente;
- il programma vero del PC paziente, per 30 s.

Cartelle: `catture\collaudo_finto_gateway_20261020_182510`, `misure\collaudo_finto_gateway_20261020_182551`,
`..\SERVER IA\misure\collaudo_gateway_20261020_182518`, `..\PC PAZIENTE\misure\collaudo_gateway_paziente_20261020_182518`.

| | mediana | p95 |
|---|---|---|
| gateway, andata FRAME (t3 − t2), con 5 ms aggiunti | 5,79 ms | 6,21 ms |
| gateway, ritorno MANO (t9 − t7), con 2 ms aggiunti | 2,54 ms | 2,97 ms |
| server, MANO (t5 − t4) | 15,38 ms | 17,74 ms |
| rete lato paziente, andata + ritorno | 0,59 ms | 0,72 ms |
| rete lato server, andata + ritorno | 0,77 ms | 0,93 ms |
| totale MANO (t11 − t1) | 25,08 ms | 27,75 ms |
| totale GIUDIZIO (t12 − t1) | 48,16 ms | 52,72 ms |

- **Abbinamento.** 901 FRAME, 901 MANO, 842 GIUDIZI e 32 PING: tutti visti su entrambe le schede e
  abbinati. Nessun messaggio incompleto, nessun avviso.
- **Controlli riga per riga.**
  - Gli istanti da t1 a t11 sono in ordine.
  - La somma dei cinque tratti è uguale al totale.
  - t4 e t5 coincidono con il file del server, t11 con quello del PC.
- **Ritardi aggiunti.** Si ritrovano nel "gateway". Il di più (0,5–0,8 ms) è il lavoro del finto
  gateway stesso: è un programma Python, non un router.
- **Scarti tra gli orologi stimati dai PING.**
  - Valori trovati: 0,03 ± 0,32 ms (gateway − PC) e 0,10 ± 0,34 ms (server − gateway).
  - Il valore vero è 0 (un solo orologio), e sta dentro l'incertezza.
- **La stima del PC paziente è sbagliata quando i due versi hanno ritardi diversi.**
  - Il PC stima direttamente lo scarto server − PC e trova 1,74 ms invece di 0.
  - Il motivo: qui i due versi hanno ritardi diversi (5 ms e 2 ms), e la stima alla NTP suppone
    andata e ritorno uguali.
  - La stima tratto per tratto, con le schede del gateway in mezzo, non ha questo problema: il
    ritardo aggiunto nel gateway non entra in nessuno dei due tratti. Con netem vero conviene
    usare quella.

### Una giornata in piccolo (21/10/2026, su questo PC)

Prova di `analisi_giornata.py` con programmi veri, organizzata come nella lista di controllo:
- il SERVER IA è rimasto acceso per tutte le prove, senza `--una-sessione`;
- c'erano due scenari, ognuno con 2 prove da 15 s:
  - `collaudo_normale`: finto gateway senza ritardi;
  - `collaudo_ritardo`: 5 ms aggiunti verso il server e 2 ms verso il paziente.
- Risultati: `misure\giornata_20261021_115649` (catture in `catture\collaudo_*_20261021_*`).

| | collaudo_normale | collaudo_ritardo |
|---|---|---|
| prove valide | 2 su 2 | 2 su 2 |
| totale MANO (t11 − t1), mediana / p95 | 14,89 / 15,97 ms | 23,15 / 24,34 ms |
| gateway, andata (t3 − t2) | 0,173 / 0,297 ms | 5,74 / 6,30 ms |
| gateway, ritorno MANO (t9 − t7) | 0,072 / 0,103 ms | 2,73 / 3,36 ms |
| server, MANO (t5 − t4) | 13,61 / 14,54 ms | 13,54 / 14,08 ms |

- Tutte le prove sono state abbinate per nome e risultano valide.
- Il ritardo aggiunto ricompare nel gateway e nel totale: circa 8,3 ms in più (5 + 2, più il
  lavoro del finto gateway). Il server resta uguale.
- Le regole di rete compaiono come "?" perché il finto gateway non salva lo stato. "Da
  controllare" lo segnala per ogni prova: mancano i file di tcpdump e lo stato del gateway.
- Le misure del visore mancano, perché in questa prova il visore non c'era.

## Limiti noti

- **Orari presi dal sistema operativo del gateway**, non dalla scheda: precisione di qualche
  decina di µs. Le schede possono unire più pacchetti in uno (GRO/TSO): gli orari restano giusti
  per messaggio, ma diventano "a blocchi". Lo script salva lo stato (`ethtool -k`); per orari
  pacchetto per pacchetto si possono spegnere con `ethtool -K <scheda> gro off tso off gso off`
  (serve sudo; da decidere con il prof).
- **Serve la cattura intera** (`tcpdump -s 0`, come fa lo script). Con pacchetti tagliati i
  messaggi risultano incompleti.
- **Con Tailscale o un'altra VPN non funziona**: i pacchetti sono cifrati e il contenuto non si legge.
- **Una scheda per file.** Con `tcpdump -i any` i due lati finirebbero nello stesso file.
- **Ritrasmissioni TCP**: t2, t3, t7–t10 contano la prima volta che ogni byte passa; i
  pacchetti ripetuti si contano nelle colonne `ripetuti_*`.
- **Tratti in un solo verso** (PC → gateway, gateway → server, ...): le colonne `tratto_*`
  contengono lo scarto tra due orologi. Il loro jitter vale; come ritardi servono orologi
  sincronizzati (o la correzione con lo scarto stimato dai PING, ± 0,3 ms circa). Dipende dalla
  risposta del prof su PTP e precisione richiesta.
- **Finto gateway**: i ritardi aggiunti hanno una tolleranza di circa 1 ms (attesa con `time.sleep`).
- **Python 3.8**: la compatibilità è controllata sulla sintassi e sui moduli usati, non con un
  Python 3.8 vero (su questo PC non c'è).
