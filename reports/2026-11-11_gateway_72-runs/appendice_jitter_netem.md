# Appendice: il jitter di netem

Che cos'è, perché c'è, come l'abbiamo usato e misurato. I numeri di esempio vengono dalle catture del
gateway del 03/11 (scenario 50 ± 5 ms).

## 1. Che cos'è il jitter

Il **ritardo** è quanto impiega un pacchetto ad arrivare. Il **jitter** è quanto questo ritardo **cambia
da un pacchetto all'altro**.

Esempio con un autobus. Se arriva sempre 10 minuti dopo l'orario, il ritardo è 10 minuti e il jitter è
zero: basta partire 10 minuti dopo. Se arriva una volta dopo 5 minuti e una volta dopo 15, il ritardo
medio è sempre 10, ma non si sa mai quando arriva: quello è il jitter.

Per la nostra applicazione il ritardo fisso si sente come "la mano virtuale è in ritardo"; il jitter si
sente come "la mano virtuale scatta". Le immagini partono regolari ogni 33 ms, ma arrivano a intervalli
irregolari: una dopo 20 ms, la successiva dopo 46.

## 2. Perché nelle reti vere c'è jitter

- **Code nei router e negli switch.** Se altri flussi passano dallo stesso collegamento, ogni pacchetto
  trova una coda diversa davanti a sé e aspetta un tempo diverso.
- **Accesso radio.**
  - **Wi-Fi:** i dispositivi si contendono il canale; se un pacchetto si perde, la scheda lo rimanda
    (ritrasmissione) e quel pacchetto arriva più tardi.
  - **4G e 5G:** la stazione radio assegna a ogni utente intervalli di tempo per trasmettere, e anche
    lì i pacchetti persi vengono rimandati. Il ritardo dipende da quando arriva il proprio turno.
- **Calcolatori alle estremità.** Il sistema operativo, il driver della scheda e il programma
  aggiungono piccole attese variabili.

Le reti cablate scariche, come il nostro laboratorio, hanno jitter quasi nullo. Per studiare come si
comporta l'applicazione su una rete vera, il jitter va **creato apposta**: netem serve a questo.

## 3. Come lo crea netem

netem è una funzione del kernel Linux che sta sul gateway: trattiene i pacchetti in uscita da una scheda
di rete prima di lasciarli andare. Il nostro comando, in `02G-netem-plp.sh`:

```
tc qdisc add ... netem delay 50ms 5ms distribution normal rate 10gbit limit 100000
```

- **`delay 50ms`:** ogni pacchetto aspetta in media 50 ms (per verso, quindi circa 100 ms andata e ritorno).
- **`5ms distribution normal`:** a ogni pacchetto netem aggiunge un pezzo **a caso**, preso da una
  distribuzione **normale (a campana)** con **deviazione standard 5 ms**. Quindi "50 ± 5 ms" non vuol
  dire "sempre tra 45 e 55":
  - circa 2 pacchetti su 3 stanno tra 45 e 55 ms;
  - circa 95 su 100 tra 40 e 60 ms;
  - pochi vanno oltre.
- **Ogni pacchetto è estratto per conto suo:** il ritardo di un pacchetto non dipende da quello prima.
  netem permette di legarli con un parametro di "correlazione", che non abbiamo usato.
- **`rate 10gbit`:** è un trucco per **non fare sorpassi**. Senza, un pacchetto partito dopo ma con un
  ritardo estratto più piccolo uscirebbe prima di quello davanti. Nelle reti vere i pacchetti di uno
  stesso flusso quasi mai si sorpassano, e TCP scambierebbe i sorpassi per pacchetti persi,
  rallentando. Con `rate` netem rispetta l'ordine: **un pacchetto non può uscire prima di quello
  davanti** e, se serve, lo aspetta. Lo stesso fa lo script del prof `02G-netem-vr.sh`.
- **Dove agisce:** su tutte e due le schede del gateway, verso il server (ens1) e verso lo ZBOOK (eno1),
  e solo sui pacchetti dell'applicazione (porta 8765). I PING degli orologi passano fuori, sulla porta
  8766.

Abbiamo scelto 50 ± 5 ms come esempio di collegamento lungo (server lontano, nel cloud) con una
variabilità moderata. I valori si possono cambiare se il prof ne preferisce altri, per esempio presi
dalle nostre misure Wi-Fi e 5G.

## 4. Che cosa abbiamo misurato

**Sui singoli pacchetti** (pacchetti piccoli, abbinati uno per uno tra ingresso e uscita del gateway):

| | Atteso (normale, σ = 5 ms) | Misurato |
|---|---|---|
| deviazione standard | 5 ms | 4,3–4,9 ms |
| 90 % dei pacchetti tra | 41,8 e 58,2 ms | 42,5 e 58,7 ms |
| estremi | — | 30 e 67 ms |

netem fa quello che si chiede.

**Sui messaggi dell'applicazione** c'è una differenza importante tra andata e ritorno:

| Messaggio | Pacchetti | Ritardo nel gateway (mediana) | Deviazione standard |
|---|---|---|---|
| MANO (ritorno) | 1 | 49,99 ms | circa 5 ms |
| FRAME (andata) | circa 21 | 59,35 ms | 2,48 ms |

Un'immagine (FRAME) è una raffica di circa 21 pacchetti, e arriva solo quando arriva l'**ultimo**.
Siccome nessuno sorpassa, l'ultimo si porta dietro il ritardo più lungo della raffica: il massimo di
circa 21 estrazioni a caso, in media circa +9 ms sopra i 50. Il massimo di tante estrazioni varia anche
meno della singola estrazione, per questo la deviazione standard del FRAME viene più piccola. La MANO è
un pacchetto solo e prende esattamente i 50 ± 5 ms.

**Conseguenza pratica:** con il jitter, i messaggi grandi (le immagini) subiscono un ritardo medio più
alto del valore impostato. È un effetto vero: in una rete reale con jitter succederebbe lo stesso a
ogni messaggio diviso in più pacchetti.

## 5. Il jitter impostato e il jitter misurato non sono la stessa cosa

- **Il "5 ms" di netem** è quanto si allarga il ritardo **di ogni pacchetto** (deviazione standard).
- **Il jitter misurato** dalle norme guarda invece la **differenza tra due pacchetti consecutivi**:

  D(i) = (arrivo_i − partenza_i) − (arrivo_i−1 − partenza_i−1)

  cioè quanto è cambiato il tempo di viaggio da un pacchetto al successivo. Due misure ne derivano:
  - **IPDV medio** (RFC 3393 / RFC 5481): la media di |D|. È quella del report del 03/11.
  - **Jitter RFC 3550**, quello di RTP, il protocollo delle videochiamate: una media mobile di |D|, aggiornata a
    ogni pacchetto con

    J(i) = J(i−1) + ( |D(i)| − J(i−1) ) / 16

    Ogni nuovo pacchetto sposta la stima di un sedicesimo: segue i cambiamenti lentamente e smorza i
    picchi isolati. Su una prova lunga e stabile tende allo stesso valore della media di |D|. Il
    report li riporta entrambi (sezione 6).

**Il conto torna.** Se i ritardi sono estratti a caso, indipendenti, da una normale con σ = 5 ms, la
differenza tra due pacchetti ha in media |D| = 2σ/√π ≈ 1,13 × 5 ≈ **5,6 ms**. Il 03/11, per il ritorno
MANO dentro il gateway (scenario 50 ± 5 ms), il jitter misurato è **5,72 ms**. Per l'andata FRAME è
2,80 ms, più basso per l'effetto "ultimo pacchetto" del punto 4.

## 6. Cosa vuol dire per l'applicazione

- In modo **DIRETTA** il visore applica ogni mano appena arriva: il jitter si vede come scatti.
- In modo **FLUIDA** il visore tiene le mani in un piccolo buffer e le mostra a ritmo regolare: niente
  scatti, ma 36–50 ms di ritardo in più. È il classico **buffer anti-jitter**: si scambia ritardo con
  regolarità. SRT fa la stessa cosa con il suo buffer di ricezione (2,5 × RTT).

Le prove misurano tutte e due le modalità del visore.
