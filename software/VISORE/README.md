# VISORE — blocco "HMD" della catena di tele-riabilitazione (app HoloLens passiva)

Il visore diventa un **televisore con la ricevuta di ritorno**:
- mostra la mano e il giudizio che gli arrivano dal PC paziente, senza calcolare nulla;
- per ogni messaggio rimanda al PC una RICEVUTA con tre orari: quando è **arrivato**, quando è
  stato **applicato alla scena** (il campo si chiama t_mostrato) e quando riparte la ricevuta.

```
PC paziente ── UDP 5053: MANO ─────►  visore: muove la mano virtuale
PC paziente ── UDP 5054: GIUDIZIO ─►  visore: esercizio + riquadro verde / rosso / bianco
PC paziente ◄── RICEVUTA (37 byte) ──  visore: t_arrivo, t_mostrato, t_invio (orologio del visore)
```

I formati dei messaggi sono in `..\SERVER IA\README.md`; RICEVUTA e formule dei tempi sono in
`..\PC PAZIENTE\README.md`.

## Tre scene: Menu, Passive, Active (dal 23/11)

Fino al 22/11 l'app era una scena sola (`SampleScene`) con dentro le due versioni, una accesa e una spenta; per
passare dall'una all'altra serviva una build nuova. Ora l'app parte da un **menu** e il paziente sceglie:

```
Menu  ── ACTIVE ──►  Active   (il visore segue la mano sana: HandTracking + mano realistica)
      ── PASSIVE ─►  Passive  (mano e giudizio dal PC paziente: VisorePassivo)
      ── EXIT ────►  l'app si chiude
Active / Passive ── pulsante "Menu" (casetta, inizio della barra del titolo) ──► Menu
```

- **Tutte le scritte che vede il paziente sono in inglese**: menu ("Choose a mode", ACTIVE, PASSIVE, EXIT), pannello
  passivo ("Which hand do you want to see?", LEFT / RIGHT, SMOOTH / DIRECT, "Waiting for the server...", nomi degli
  esercizi, riga di stato), pannello attivo ("Active mode: choose an exercise", poi "Ex 1: Thumb to index finger"...).
  Restano in italiano i commenti del codice, il log dell'app e i nomi degli oggetti nella scena (gli strumenti
  dell'Editor li cercano per nome).
- **La stessa mano nelle due modalità**: la mano realistica con la pelle dipinta (stessi modelli e materiali). Nella
  scena Active la muove `ManoRealisticaAttiva` (specchio della mano sana vista dal visore), nella Passive `VisorePassivo`.
- **Pannello passivo più basso**: barra del titolo 0,10 m sopra la linea dello sguardo a 1 m (circa +5,7 gradi; prima
  0,19 m, +10,8 gradi). Misurato in Play con una vista di 29 gradi come HoloLens 2: barra da +7,6 a +3,8 gradi, mano di
  esempio da +1,5 a −6,4 gradi (prima circa da +6,6 a −1,8): tutto dentro il campo visivo (±14,5). Il pannello del
  menu e quello attivo usano la stessa altezza.
- **Pannello attivo davanti agli occhi**: entrando nella scena Active il pannello viene messo una volta davanti allo
  sguardo (prima restava fisso nella stanza, a circa 1,4 m da terra); dopo un secondo resta fermo e si può afferrare o
  far seguire con Follow Me, come prima.
- **Porte UDP liberate**: uscendo da Passive si chiudono 5053/5054 (`VisorePassivo.OnDestroy`), uscendo da Active la
  5052 (`HandTracking.OnDestroy`, nuovo: prima il thread di ricezione restava aperto e rientrando in Active la porta
  sarebbe risultata occupata).
- **Attenzione per le misure**: il PC paziente funziona solo con il visore nella scena **Passive** (prima premere
  PASSIVE nel menu).
- **Il pulsante Menu è spento (grigio) mentre dal PC arrivano messaggi**, e torna a funzionare circa 2 s dopo che il PC
  si ferma. Motivo (revisione del 23/11): l'esercizio "Thumb to index finger" è proprio il gesto di selezione di MRTK
  (air-tap); con il raggio della mano sul pulsante, un pizzico chiuderebbe la scena a metà prova (porte chiuse, ricevute
  perse). Provato in Play: un tocco su Menu durante l'invio viene ignorato (240 + 240 ricevute), a PC fermo riporta al menu.
- **Specchio della versione attiva**: `HandTracking` e `ManoRealisticaAttiva` specchiano la mano sana rispetto al piano
  x = 0 del mondo, cioè la testa quando l'app è PARTITA. Prima l'app partiva direttamente nella versione attiva; ora in
  mezzo c'è il menu e il paziente può essersi girato. Entrando nella scena Active, `ActiveModePanel` gira e sposta una
  volta lo spazio di MRTK (playspace) in modo che la testa sia in x = 0 e guardi lungo +z: lo specchio passa di nuovo per
  la testa di quel momento. Provato nell'Editor: testa girata di 50 gradi e spostata, dopo l'allineamento testa in
  (0; 1,5; 0) rivolta a +z, mano sana ferma rispetto alla testa, mano specchiata a +0,15 / −0,35 / +0,40 m come atteso.
  Si spegne con **Align Mirror To Head** = no.

| Scena | Cosa c'è | Come è fatta |
|---|---|---|
| `Assets/Scenes/Menu.unity` (prima della lista di build) | MRTK, camera, pannello `ModeMenu`, oggetto `MAIN MENU` (`MainMenu.cs`) | copia di SampleScene senza mani, app e oggetti inutili |
| `Assets/Scenes/Passive.unity` | come SampleScene (VISORE PASSIVO acceso, HandTracking spento) + pulsante Menu (`BackToMenuButton.cs`) | copia di SampleScene |
| `Assets/Scenes/Active.unity` | HandTracking acceso, VISORE PASSIVO spento, MANO REALISTICA ATTIVA + pulsante Menu + `ACTIVE MODE PANEL` (`ActiveModePanel.cs`) | copia di SampleScene |
| `Assets/Scenes/SampleScene.unity` | la vecchia scena unica, **non più nella build**: resta come riferimento | — |

Le tre scene le crea il menu dell'Editor **PLP > Scenes > 1** (`Assets/Scripts/Scenes/Editor/AppScenesBuilder.cs`),
che copia SampleScene e la sistema; **PLP > Scenes > 2** rimette la lista di build Menu, Passive, Active. Il passo 1
**sovrascrive** le tre scene: le modifiche fatte a mano in quelle scene andrebbero perse. Se il passo 1 si ferma per un
errore, cancella le scene fatte a metà (e il passo 2 della build si rifiuta se una scena della lista non c'è). Ogni scena ha la sua copia
della mano realistica: dopo il menu **PLP > Visore passivo > 3** va rifatto in Passive e in Active.

Nelle scene nuove il pannello non è più collegato al prefab MRTK (scollegato apposta: le modifiche fatte da uno script a
un'istanza di prefab non si salvano se non vengono registrate una per una; il 23/11 titolo ed etichette erano spariti
riaprendo la scena). I pulsanti tondi restano istanze del prefab MRTK, con le modifiche registrate.

**Controlli (23/11, nell'Editor):** scene riaperte dal disco (pulsanti collegati, testi, altezza 0,10 m); in Play con
Holographic Remoting spento: Menu → PASSIVE → RIGHT con la mano finta (360 MANO + 360 GIUDIZI → 360 + 360 ricevute, nessuna
persa né con tempi negativi) → Menu → ACTIVE → Ex1 (titolo in inglese) → Menu → ACTIVE di nuovo → Menu → PASSIVE di
nuovo → Menu → EXIT; a ogni passaggio le porte UDP si aprono e si chiudono come previsto, nessun errore nella Console;
test di VISORE: 18 OK (la compilazione con le librerie della build HoloLens ora comprende anche `Assets/Scripts/Scenes`).
**È un'app nuova: "PLP 2.0" (dal 23/11).** Nome del pacchetto `PLP2.0`, versione 2.0.0.0, nome sul visore "PLP 2.0".
La vecchia si chiama PLP-XR (pacchetto `Vuforia.Engine.HoloLens`, 10.16.10.0). Per il visore conta il nome del
pacchetto: con uno diverso la nuova si installa **accanto** alla vecchia, invece di sostituirla, e ha i suoi dati.
Il nome lo rimette a ogni build il menu PLP > Visore passivo > 2 (`ImpostaNomeApp` in `ConfiguraVisorePassivo.cs`),
che costruisce nella cartella nuova `Builds\WSAPlayer_PLP2`. Nelle Player Settings sono cambiati solo productName,
nome e versione del pacchetto, descrizione e nome breve del riquadro. Copia di prima:
`copia_di_sicurezza_20261123\prima_di_PLP2\`.

**Build fatta il 23/11 alle 15:17.** Unity: "Result: Success" in 27 s, scene Menu, Passive, Active, permessi di rete e nome
giusti nel manifest. Poi MSBuild Release ARM64: 0 errori, 0 avvisi, 4 min 24 s.
- Pacchetto: `Builds\WSAPlayer_PLP2\AppPackages\PLP 2.0\PLP 2.0_2.0.0.0_ARM64_Test\PLP 2.0_2.0.0.0_ARM64.appx`.
- Controllato dentro il pacchetto: `Identity Name="PLP2.0" Version="2.0.0.0"`, DisplayName "PLP 2.0", gli stessi permessi
  della vecchia app, level0 = Menu ("Choose a mode"), level1 = Passive, level2 = Active.
- Deploy: aprire `Builds\WSAPlayer_PLP2\PLP 2.0.sln` (vedi "Come si prova", A).
- **Non ancora sul visore**: manca il deploy.

La vecchia cartella `Builds\WSAPlayer_passivo` ha di nuovo il pacchetto del 16/11 (scena unica). Il pacchetto con le tre
scene e il nome vecchio, fatto la mattina del 23/11, l'ho cancellato. Il progetto di Visual Studio di quella cartella,
però, Unity l'ha rifatto la mattina del 23/11 con le tre scene: **da lì non va fatto il deploy**, perché sostituirebbe
la vecchia app. Spiega tutto il `LEGGIMI_ATTENZIONE.txt` in quella cartella.

Le due app usano le stesse porte UDP (5053/5054 per la passiva, 5052 per l'attiva). Se la vecchia resta aperta o in
pausa, la nuova può trovare le porte occupate (`ERROR: UDP ports ... are busy` sul pannello): va chiusa la vecchia.

Revisione del codice del 23/11, nessun problema grave. Due cose da sapere:
- **Permessi al primo avvio.** Per il visore PLP 2.0 è un'app nuova, quindi al primo avvio chiede di nuovo i permessi
  (videocamera, microfono, sguardo). Va aperta una volta e vanno accettati, prima delle misure.
- **PhoneProductId.** Nel manifest le due app hanno ancora lo stesso `PhoneProductId` (viene dal `productGUID` delle
  Player Settings, che dal codice non si può cambiare). HoloLens e Windows desktop non lo usano: serviva solo ai
  telefoni. Va guardato solo se un giorno il deploy di PLP 2.0 dovesse togliere la vecchia app.

## Cosa vede il paziente

0. **All'avvio** (dal 23/11): il menu "Choose a mode"; per il visore passivo si preme **PASSIVE**.
1. **Nella scena Passive**: "Which hand do you want to see?" con i pulsanti **LEFT** e **RIGHT** (fino al 22/11
   SINISTRA e DESTRA). Sotto il titolo c'è una riga con l'**IP del visore** (quello da dare a
   `pc_paziente.py --visore`). Il pannello compare davanti agli occhi (dal 05/11, vedi "Mano realistica e pannello").
   All'inizio della barra c'è il pulsante **Menu** per tornare al menu.
   - Il pulsante tra i due dice come si muoverà la mano: **SMOOTH** (fluida, di default) o **DIRECT** (diretta).
     Premendolo si passa dall'una all'altra.
   - Va scelto **prima** della mano: dopo la scelta della mano non si cambia più (vedi "Mano fluida").
2. **Dopo la scelta**:
   - la mano virtuale sta, **come nella versione attiva**, nel punto specchiato della mano sana che il
     visore vede, ferma nella stanza (dal 10/11, vedi "Mano simmetrica nel visore passivo"); dita e forma
     arrivano dalla rete. Con **Riferimento = Testa** invece spunta dal bordo basso del campo visivo e
     segue la testa (06/11, vedi "Posto della mano"), con **Stanza** resta ferma dove compare. Dal 05/11 è
     una mano umana con la pelle (vedi sotto); con la vecchia mano protesica avambraccio e gomito restano
     nascosti con la mano legata alla testa;
   - i pulsanti degli esercizi spariscono, perché l'esercizio lo sceglie il server;
   - il titolo dice l'esercizio in corso e la mano di esempio ne fa l'animazione;
   - il riquadro colorato dà il giudizio: **verde** = gesto corretto, **rosso** = sbagliato,
     **bianco** = nessun giudizio;
   - la riga in basso dice la mano scelta, come si muove e se i messaggi arrivano
     ("Mano DESTRA fluida. Dal PC …: mano 30/s, giudizio 30/s").
3. Se il server non trova la mano (MANO con "mano presente" = 0), la mano virtuale si nasconde.

La mano realistica ha due modelli, destro e sinistro; la vecchia mano protesica è una mano **destra**
che per la sinistra l'app specchia. La mano virtuale è la copia speculare di quella sana: per vedere
la destra, davanti alla webcam va la mano **sinistra**, e viceversa.

**Sul pannello va scelto il lato opposto alla mano sana.** Il visore non può controllare la scelta:
il messaggio MANO non dice di che lato è la mano. Se si sceglie il lato sbagliato, la mano si muove
ma con pollice e palmo dalla parte sbagliata, mentre i tempi restano validi. Per questo la mano finta
scrive nel terminale quale pulsante premere, e la riga di stato ricorda la scelta. In futuro il
server potrebbe mandare il lato dentro MANO, ricavandolo da MediaPipe, che riconosce destra e sinistra.

## Mano realistica e pannello (dal 05/11)

**La mano.** Al posto dei 15 pezzi rigidi blu della mano protesica c'è una mano umana fatta di una sola
pelle che si piega alle nocche (`ManoRealistica.cs`). I modelli sono quelli del pacchetto XR Hands
(`Assets/XR Hands/1.1.0/HandVisualizer/Models/RightHand.fbx` e `LeftHand.fbx`), con le articolazioni
di OpenXR, che corrispondono una per una ai 21 punti di MediaPipe.
- Dati: per ogni osso il server manda il punto medio e la rotazione. Il polso si ricava esatto dai
  punti medi (P0 = 5·m0 − (m4 + m8 + m12 + m16)); le dita prendono le rotazioni dei dati e le
  lunghezze del modello, ingrandito o rimpicciolito come la mano del paziente (mediana delle prime 60
  pose, poi ferma).
- Niente taratura a occhio: all'avvio l'app applica le regole del server (`scena_mano.py`) alle
  articolazioni del modello fermo e ne ricava le correzioni. Il porting in C# coincide con il Python
  (10 pose × 20 ossa, differenza 0,0000 gradi) e il polso cade nel punto giusto (errore 0,0 mm).
- I 4 metacarpi puntano esattamente sulla nocca dei dati: nel modello girano attorno a un perno diverso
  dal polso da cui li misura il server (senza questa correzione, con il palmo incurvato le nocche
  finirebbero a qualche millimetro).
- Aspetto: pelle chiara (materiale MRTK/Standard, adatto a HoloLens) e **4 ossa per vertice**, così le
  nocche si piegano come la pelle e non a scalini. Attenzione: il livello di qualità della build per
  HoloLens ("Very Low") limitava tutte le mesh a 1 osso e quel limite vince sull'impostazione della
  singola mano (provato: immagini identiche con 4 e con 1 osso). Il menu passo 3 alza a 4 solo quel
  livello (Project Settings > Quality > Skin Weights; il file prima della modifica è in
  `copia_di_sicurezza_20261105\QualitySettings.asset`). Il polso si dissolve: la parte oltre il polso è
  disegnata "additiva" e sfuma verso il nero, che sul visore non si vede. Visto da dietro il polso, un
  tappo scuro (quindi semitrasparente sul visore) chiude la mano.
- Per tornare alla vecchia mano: Inspector di `VISORE PASSIVO` > **Usa Mano Realistica** = no.
- Scena: oggetto `MANO REALISTICA` (modelli spenti, li accende l'app), risorse in
  `Assets/VisorePassivo_Risorse`; si rifà con il menu **PLP > Visore passivo > 3**.

**Il pannello** (`PannelloVisore.cs`, `PannelloCheSegue.cs`; la scena salvata non cambia, il riordino è
fatto dall'app all'avvio):
- si mette **davanti agli occhi** all'inizio di ogni fase: barra del titolo a 1 m, 19 cm sopra la
  linea dello sguardo (circa +11 gradi, sopra le dita della mano virtuale), e per mezzo secondo segue la
  testa da vicino. Poi resta fermo e scivola davanti al nuovo sguardo quando lo sguardo si sposta di più
  di 10 gradi di lato, di 2 gradi in giù (la barra è a meno di 2 gradi dal bordo alto del campo visivo:
  con una tolleranza più larga un piccolo cenno della testa farebbe sparire il giudizio) o di 6 gradi in
  su. Prima restava dove era disegnato nella scena, e da seduti il titolo poteva finire sopra il campo
  visivo;
- con il pannello che segue, le maniglie MRTK per afferrare o ridimensionare il pannello sono spente
  (si sarebbero contese la posizione con il pannello);
- il titolo non passa più sotto il riquadro del giudizio (il riquadro è in fondo alla barra e il testo
  si ferma prima, rimpicciolendosi se serve); i titoli degli esercizi sono più corti
  ("Tocca l'indice con il pollice" invece di "Esercizio: tocca l'indice con il pollice");
- il pulsante "Fai seguire" non c'è più (nel visore passivo non serve);
- la riga di stato è subito sotto il titolo, piccola e grigia;
- i tre pulsanti SINISTRA, FLUIDA, DESTRA sono in fila e centrati;
- la mano di esempio è azzurra (si distingue da quella del paziente), più piccola, dalla parte
  opposta alla mano virtuale e dello stesso lato (il modello è sinistro: per la destra si specchia).
- Inspector di `VISORE PASSIVO`: **Pannello Segue Lo Sguardo** (no = come prima), **Distanza Pannello**,
  **Altezza Pannello**, **Soglia Pannello Gradi** (di lato), **Soglia Pannello Verticale Gradi**.

**Controlli fatti (05/11, nell'Editor):**
- porting C# delle regole del server = Python (10 pose × 20 ossa, 0,0000 gradi);
- catena completa (modello messo in posa → regole del server → mano realistica su un modello fermo):
  mano spostata e girata 0,000 mm; tutte le dita piegate fino a 80 gradi ≤ 0,003 mm; con anche il
  palmo che si incurva nocche ≤ 0,9 mm, punte ≤ 3,5 mm;
- `tests\test_mano_realistica.py` (polso, nocche e grandezza ricavati dai punti medi, 300 mani a caso);
  tutti i test di VISORE: 11 OK, compresa la compilazione con le librerie della build HoloLens;
- Play con la mano finta (destra e sinistra, FLUIDA): menu, sessione, cambio esercizio, giudizio,
  pannello che segue lo sguardo.

Spenta anche `Plane (1)`, una striscia rossa di 5 cm × 24 m rimasta nella scena (nessuno script la usa),
che nel campo visivo si vedeva come una lama rossa.

Provato nell'Editor (05/11) con la mano finta su 127.0.0.1, mano destra e sinistra, modo FLUIDA: menu,
sessione, cambio di esercizio, giudizio rosso/verde, mano di esempio specchiata. Sul visore dal 06/11
(build fatta alle 17:24): la mano era troppo in alto, vedi la sezione seguente.

## Posto della mano: spunta da sotto (dal 06/11)

**Perché.** Sul visore la mano finta (palmo in giù, dita in avanti) galleggiava davanti al mento: il
centro della mano era 4,5 cm sotto gli occhi e da dietro si vedeva il polso tagliato. Una mano vera è
attaccata all'avambraccio, che arriva da sotto, e quando la si guarda la si vede un po' dall'alto.

**Cosa cambia** (`PostoMano.cs`; vale anche per la vecchia mano protesica):
- l'ancora della mano è il **polso**, non più il centro della mano: la mano gira attorno al polso come
  una mano vera. Il polso dei dati si ricava dai punti medi, con la stessa formula di prima;
- con la mano che segue la testa, il polso sta in un "corpo virtuale": 35 cm avanti, 30 cm sotto gli
  occhi e 10 cm verso il lato scelto, visto da una testa che guarda in giù di 24 gradi. Nella vista il
  polso è 16,6 gradi sotto il centro, cioè 2 gradi sotto il bordo basso del campo visivo di HoloLens 2
  (circa ±14,5 gradi): la mano entra dal bordo basso e il taglio del polso non si vede;
- i dati del server restano negli assi del corpo. Così la mano in giù si vede dall'alto (il dorso) e la
  mano alzata verso la videocamera si vede in piedi, un po' inclinata, come quando si abbassa lo sguardo;
- con la mano ferma nella stanza (Riferimento = Stanza), Avanti / Sotto / Lato dicono dove sta il polso
  (valori non ritarati: erano stati scelti per il centro della mano, quindi la mano sta qualche centimetro
  più in là di prima).

**Quanto si vede** (Editor, vista di 29 × 43 gradi come HoloLens 2, mano destra e sinistra):

| Posa | Polso | Punto più alto della mano | Di lato, dalla parte scelta |
|---|---|---|---|
| in giù, aperta (come la mano finta) | −16,6° | −5,4° (punta del medio) | da 2 a 15 gradi |
| alzata verso la videocamera | −16,6° | +5,3° (punta del medio) | da 3 a 19 gradi |
| pugno alzato | −16,6° | −2,8° (nocche) | da 7 a 18 gradi |

Il bordo laterale del campo visivo è a circa 21,5 gradi: con la mano alzata il mignolo gli è vicino.
Immagini: `immagini_collaudo\14_20261106_mano_da_sotto.png` (prima e dopo, e la vista di lato con i
bordi del campo visivo).

**Taratura** (Inspector di `VISORE PASSIVO`; nell'Editor in Play si vede subito, sul visore serve una
build nuova):
- tutta la mano più in alto o più in basso nella vista: **Inclinazione Testa** (meno gradi = più in
  basso). Se sul visore in fondo alla vista si vede il taglio del polso, 1 o 2 gradi in meno;
- più al centro o più di lato: **Lato Testa** (0,10 m; con 0,08 il mignolo ha più margine);
- più vicina (più grande) o più lontana: **Avanti Testa** e **Sotto Testa** cambiati nella stessa
  proporzione, così il polso resta allo stesso angolo.

Il campo visivo vero di HoloLens 2 non è centrato con precisione (ogni occhio ha la sua proiezione). Per
questo, alla scelta della mano, il log dell'app scrive il bordo basso vero dei due occhi e l'angolo del
polso: `bordo basso del campo visivo (gradi): occhio sinistro …, destro …; polso a -16,6`. Il polso deve
stare almeno un grado sotto il più basso dei due bordi; nell'Editor la riga dice `camera -30,0`, perché la
sua camera vede più largo.

**Controlli (06/11):**
- Play nell'Editor con pose ferme (in giù, alzata, pugno), mano destra e sinistra: il polso resta a
  (±0,100; −0,132; 0,442) m dagli occhi in tutte le pose e la mano gira attorno a lui (tabella sopra);
- test di VISORE: 16 OK. Nuovi: `tests\test_posto_mano.py` (dove finisce il polso, angolo del log, bordo
  basso della proiezione); `tests\test_formule_mano.py` ora controlla anche il polso nell'ancora della
  vecchia mano protesica (prima si toglie il polso, poi si specchia);
- revisione del codice (un agente): nessun errore grave. Applicate le sue proposte: test aggiornato,
  commenti vecchi corretti, limiti nell'Inspector (Inclinazione Testa 0–45 gradi, distanze non negative),
  riga del log con il bordo basso vero;
- copia di prima in `copia_di_sicurezza_20261106\`: scena e script vanno rimessi **insieme** (vedi il suo
  `LEGGIMI.md`).

Sul visore con la build delle 18:18 del 06/11. Dopo sono venute la pelle dipinta e la mano nella versione
attiva (sezione seguente).

## Pelle dipinta e mano nella versione attiva (dal 06/11 sera)

**La pelle.** Prima la mano era di un colore solo. Ora ha una texture di colore e una di rilievo (normal map)
per mano, dipinte da `strumenti\pelle_mano\pelle_mano.py` partendo dalla forma 3D del modello:
- unghie sul dorso delle ultime falangi (letto rosa, bordo libero sottile, lunula leggera, cuticola);
- nocche e polpastrelli un po' più rossi, palmo più chiaro, piccole variazioni di colore;
- poche rughe irregolari sul dorso delle nocche, pieghe delle dita e tre linee sul lato del palmo;
- ombra tra le dita (occlusione calcolata con raggi sulla mesh);
- un riflesso leggero della pelle (in MRTK/Standard il riflesso c'è solo con un po' di "metallo": 0,08,
  lucidità 0,45).

Ogni dito è dipinto rispetto al suo osso (asse +Y = dorso). Il pollice è girato di circa 90 gradi rispetto
alle altre dita: fino al 06/11 era dipinto rispetto al dorso della mano e la sua unghia finiva sul fianco
(trovato dalla revisione del 09/11, corretto).

Sul visore: il livello di qualità della build ("Very Low") dimezza tutte le texture; la pelle no (Ignore
Mipmap Limit), perché a 2048 ha circa 5 texel per mm, quanto vede il visore a 40-50 cm. Nello stesso livello il
filtro anisotropico passa da spento a "per texture" (lo usa solo la pelle, anisoLevel 4).

Immagini: `immagini_collaudo\15_20261106_pelle_e_versione_attiva.png`.

Per dipingerla sono servite due correzioni alla mesh (menu passo 3, `Editor\PreparaManoRealistica.cs`):
- **UV nuove.** Le UV del modello XR Hands sono una proiezione piatta: dorso e palmo usano gli stessi punti
  della texture, quindi le unghie finivano anche sul palmo (e il palmo le copriva). Il passo 3 usa la
  disposizione senza sovrapposizioni che Unity calcola per le luci (`Unwrapping.GenerateSecondaryUVSet`).
  Alcuni vertici si sdoppiano sulle cuciture (destra 2089, sinistra 2327 con il tappo), con gli stessi pesi
  delle ossa. Rifare il passo 3 dà le stesse UV (provato), quindi le texture restano giuste.
- **Mesh ricostruita.** La mesh con più vertici, salvata con `EditorUtility.CopySerialized`, non veniva
  disegnata dallo SkinnedMeshRenderer ("does not match the expected mesh data size and vertex stride"),
  anche se le ossa la calcolavano giusta. Ora il passo 3 riempie la mesh con l'API di Unity (pesi delle ossa
  con `SetBoneWeights`) e la mano si disegna.

Le due mani hanno UV diverse, quindi ci sono due coppie di materiali (`PelleMano`/`PelleManoPolso` per la
destra, `PelleManoSinistra`/`PelleManoPolsoSinistra` per la sinistra) e quattro immagini
`Pelle_<RightHand|LeftHand>_<Colore|Rilievo>.png` (2048 x 2048, compresse; circa 22 MB in memoria in tutto).
Per rifarle (per esempio dopo aver cambiato un colore in `pelle_mano.py`):
1. menu **PLP > Visore passivo > 3** (crea le mesh con le UV nuove);
2. `python strumenti\umcp.py code strumenti\pelle_mano\esporta_mesh.cs` (dalla cartella VISORE);
3. `python strumenti\pelle_mano\pelle_mano.py` (circa 3 minuti, serve Python con numpy, scipy e Pillow);
4. di nuovo il menu **3**: importa le immagini e le mette nei materiali.
Se le immagini non ci sono, il passo 3 lascia la pelle di un colore solo, come prima. Accanto alle immagini
`pelle_mano.py` scrive `Pelle_<mano>_Impronta.txt` (impronta di UV e triangoli): se la mesh non ha più quelle UV
(per esempio un altro Unity le calcola diverse) il passo 3 toglie la pelle e scrive un errore, invece di metterla
nei posti sbagliati (provato il 09/11).

**La mano nella versione attiva.** Nella versione con il visore attivo (`HandTracking`) è il visore a seguire la
mano sana, e prima si muoveva la mano protesica blu. Ora c'è la stessa mano realistica (`ManoRealisticaAttiva.cs`,
oggetto `MANO REALISTICA ATTIVA`, lo crea il passo 3):
- legge da MRTK i 21 punti della mano sana (la **sinistra**, come `HandTracking`; si cambia con **Mano Sana**);
- li specchia come `HandTracking` (x -> -x, rispetto al piano verticale x = 0 del mondo, cioè il piano di mezzo
  della testa quando parte l'app) e muove la mano realistica destra con le regole del server;
- la mano sta ferma nella stanza, dove sarebbe quella mancante, e ha la grandezza della mano sana;
- lavora solo se `HandTracking` è acceso (e non c'è VISORE PASSIVO acceso): nella versione passiva resta
  ferma; la mano protesica viene spenta. Per tornare alla mano protesica: **Usa Mano Realistica** = no
  nell'Inspector di `MANO REALISTICA ATTIVA`;
- se il visore perde la mano sana per poco (bordo della vista, pugno) la mano resta ferma per 0,25 s
  (**Secondi Prima Di Nascondere**) invece di sparire e ricomparire a scatti.

Per la build della versione attiva: menu **PLP > Visore passivo > Torna alla versione attiva (vecchia)**, poi il
passo **2**, poi deploy. Per tornare alla versione passiva: menu **1 - Configura la scena**.

Limiti:
- nella versione attiva la mano è ferma nella stanza, quindi da certi punti di vista si vede la fine del polso
  (anello che sfuma e tappo scuro; sul visore il nero è trasparente);
- i pallini blu sulla mano sana sono quelli che `HandTracking` mostrava già prima.

**Controlli (06/11 sera):**
- versione attiva, nell'Editor su copie temporanee dei modelli: mano sinistra del modello messa in 3 pose a caso
  con le dita piegate, specchiata, mano realistica destra mossa con `ApplicaNelMondo`: polso, nocche, punte a
  ≤ 0,002 mm dai punti specchiati;
- versione attiva in Play, con la mano sinistra simulata da MRTK: polso sinistro (-0,061; -0,117; 0,408) m, polso
  della mano realistica (0,061; -0,117; 0,408) m; mano protesica spenta;
- versione passiva in Play, destra e sinistra, 4 pose (in giù, alzata, pugno, palmo verso gli occhi): la mano si
  disegna con la pelle dipinta, posto della mano invariato (polso a -16,6 gradi);
- test di VISORE: 16 OK.

**Revisione del codice (09/11, un agente)**: nessun errore grave. Corretti: l'unghia del pollice sul fianco (vedi
sopra); nella versione attiva la mano che spariva a ogni breve perdita della mano sana (ora resta 0,25 s) e la
mano sana cercata 21 volte per immagine (ora una); texture dimezzate sul visore e filtro anisotropico spento;
controllo dell'impronta delle UV; piccole sicurezze (componente riacceso a mano, dati mancanti, VISORE PASSIVO
acceso insieme). Controlli dopo le correzioni: unghia del pollice sul dorso (primi piani in Play); impronta
sbagliata -> pelle tolta con errore, impronta giusta -> pelle rimessa; versione attiva in Play con la mano
simulata, poi tolta: la mano realistica sparisce; test di VISORE: 16 OK. La copia di `QualitySettings.asset`
prima del filtro anisotropico è in `copia_di_sicurezza_20261106_sera\`.

Provato sul visore il 09-10/11: l'app funziona.

## Mano simmetrica nel visore passivo (dal 10/11)

**Perché.** Nella versione attiva la mano virtuale è lo specchio della mano sana: se la mano sana si sposta, la
virtuale si sposta dall'altra parte, ferma nella stanza. Nel visore passivo la mano spuntava sempre dallo stesso
punto della vista, perché dalla rete arriva solo la forma della mano (dita, orientamento), non dove si trova.
Scelta del 10/11: la posizione la prende il visore, come nella versione attiva; la forma resta quella della rete.

**Le regole** (`Riferimento = Specchio`, ora quello della scena):
1. lo **specchio** è il piano verticale che passa per la testa nel momento in cui il paziente sceglie la mano sul
   pannello, diretto come lo sguardo (in orizzontale): il piano in mezzo al corpo. Nella versione attiva è il piano
   x = 0 del mondo, cioè la testa quando parte l'app: se il paziente non si sposta tra l'avvio e la scelta, è lo stesso;
2. il **polso** della mano virtuale va, a ogni immagine, nel punto simmetrico del polso della mano sana, che il
   visore vede con il suo hand tracking (MRTK, `PolsoSanoDalVisore.cs`, la stessa fonte della versione attiva);
3. **dita, orientamento e grandezza** arrivano dalla rete, come prima: il server specchia già la mano sana in quella
   mancante e la grandezza è quella della mano del paziente. Gli assi sono quelli del corpo al momento della scelta;
4. la mano è **ferma nella stanza**: non segue la testa, il paziente la può guardare girandosi;
5. se il visore **non vede la mano sana** (mano troppo in basso o fuori dai suoi sensori), la mano virtuale resta
   dov'era; all'inizio, finché non la vede, sta 0,40 m avanti, 0,25 m sotto e 0,15 m di lato (valori di Stanza).

Il log dell'app scrive ogni 5 s in che modo era la mano (`RIFERIMENTO: Specchio`) e quante immagini il visore ha
visto la mano sana (`SPECCHIO: mano sana vista dal visore in N immagini su M`): se N è spesso 0, la mano sana è
fuori dalla vista dei sensori del visore. Una mano più lontana di 0,8 m dalla testa (per esempio quella di chi
assiste il paziente) non viene presa per la mano sana. Per tornare alla mano che spunta da sotto: Inspector di
`VISORE PASSIVO` > **Riferimento** = Testa.

**Attenzione per le misure.** I tempi misurati non cambiano: i MANO si applicano e le ricevute partono come prima,
il visore sposta solo l'ancora. Cambia però quello che vede il paziente: con Specchio la **posizione** della mano
arriva dal visore (un'immagine di ritardo), mentre **dita e orientamento** arrivano dalla rete (cattura, server, rete
e mano fluida: circa 100 ms). Nelle prove con ritardi o perdite di rete (netem) la posizione non ne risente, solo
dita e orientamento; muovendo e girando la mano insieme, la posizione può arrivare un po' prima dell'orientamento.
Per confrontare il ritardo percepito tra prove si tiene lo stesso modo in tutta una campagna (prima del 10/11 era
Testa).

**Revisione del codice (10/11, un agente)**: nessun errore grave; matematica dello specchio e assi controllati su
2000 pose della testa a caso. Corretti: un errore nel cercare la mano sana non può più fermare MANO, GIUDIZIO e
ricevute; la fonte della mano sana si cerca anche sullo stesso oggetto se il campo è sbagliato; assi della stanza e
piano dello specchio da un'unica funzione; mano sana più lontana di 0,8 m scartata; modo scritto nel riepilogo;
avambraccio della vecchia mano protesica visibile anche con Specchio (è ferma nella stanza); nuovo test con la testa
girata e spostata.

**Controlli (10/11):** in Play, con una mano sinistra simulata da MRTK come mano sana e le pose che arrivano dalla
rete: polso della mano sana (-0,061; -0,117; 0,408) m, polso della mano virtuale destra (0,061; -0,117; 0,408) m
(specchio esatto, gli stessi numeri della versione attiva), anche dopo le correzioni della revisione; test di
VISORE: 18 OK (nuovi: lo specchio, anche con la testa girata e spostata).

**Non ancora sul visore**: serve una build nuova (menu PLP > Visore passivo > 2, poi deploy da Visual Studio).

## Mano fluida (dal 21/10)

**Il problema.** Il server manda la mano 30 volte al secondo, il visore disegna 60 immagini al secondo.
- **Mano diretta:** ogni MANO si applica appena arriva, quindi la mano cambia posa solo ogni 2 immagini,
  a scatti.
- **Arrivi irregolari:** i MANO non arrivano a intervalli regolari (calcolo del server, rete), così la
  mano a tratti accelera e a tratti si ferma. Con netem, cioè con la rete peggiorata apposta, va peggio.

**La strategia** (`RiproduzioneFluida.cs`) è quella dei video in streaming: i MANO si mettono in fila e
si riproducono a ritmo costante, con un piccolo ritardo.

1. **Tempo giusto.** Ogni MANO porta t1, l'istante in cui il PC ha spedito il frame. I frame partono a
   ritmo regolare, quindi t1 dice *quando* mostrare ogni posa, comunque arrivi il messaggio.
2. **Pose di mezzo.** A ogni immagine si mostra la posa dell'istante "adesso − ritardo": se cade tra due
   MANO, è la posa a metà strada (posizioni in linea retta, rotazioni lungo l'arco più corto). Così la
   mano cambia a ogni immagine, cioè 60 volte al secondo, a velocità costante.
3. **Ritardo minimo, ricalcolato da solo** sugli ultimi 3 s. È la somma di:
   - un intervallo tra due MANO (33 ms): per disegnare la posa di mezzo serve già quella dopo;
   - le irregolarità di arrivo (95° percentile);
   - 3 ms di margine.

   Quando cambia, il ritardo si sposta piano, al massimo del 5% del tempo che passa, così la mano non
   accelera né frena di colpo.

   Un MANO più lento del solito di oltre 100 ms è un **blocco della rete**, non irregolarità: resta fuori
   dal calcolo. Altrimenti un solo blocco alzerebbe il ritardo per secondi (prima della revisione: da 36 a
   203 ms per 3 s).
4. **Se un MANO tarda**, la mano si ferma sull'ultima posa e la riproduzione aspetta con lei. Quando il
   MANO arriva, la mano riparte da lì **senza saltare**. Oltre 100 ms di attesa è un'interruzione: quando i
   MANO tornano, la mano salta alla posa giusta.

**Il prezzo è un ritardo in più**, misurato nella simulazione:

| Caso | Ritardo aggiunto |
|---|---|
| Dati regolari | circa 36 ms |
| Arrivi irregolari di ±15 ms | circa 50 ms |
| MANO a coppie | circa 66 ms |

Ogni 5 s il log del visore scrive la riga `FLUIDA:`, con:
- il ritardo in uso;
- i MANO mostrati, in ritardo e saltati;
- le interruzioni;
- le immagini in cui la mano era ferma ad aspettare;
- le ripartenze.

Mano diretta e mano fluida vanno misurate tutte e due.

**Ricevute oneste.**
- Con la mano fluida, t_mostrato è l'immagine in cui la riproduzione **arriva** alla posa di quel MANO.
  Quindi "arrivo → mano applicata" e "t1 → mano applicata" comprendono il ritardo di riproduzione: il PC
  lo misura senza modifiche.
- Ricevuta con t_mostrato = 0, come gli scavalcati, per i MANO **mai disegnati**:
  - quelli più vecchi dell'ultima posa raggiunta quando arrivano;
  - quelli superati nella stessa immagine da uno più nuovo, dopo un blocco della rete o un'immagine
    lunga: si disegna solo l'ultimo.
- Un MANO in ritardo, ma più nuovo dell'ultima posa raggiunta, si mostra appena arriva.
- Il ricevitore tiene i MANO in fila (fino a 64), quindi non ci sono scavalcati come nella mano diretta.
- Anche chiudendo l'app, i MANO in attesa ricevono la loro ricevuta (con 0).

**Se l'orologio del PC salta** (correzione dell'ora durante una prova), la riproduzione riparte da zero:
- **avanti:** subito, al primo MANO;
- **indietro:** dopo 10 MANO in ritardo tutti dello stesso scarto, circa 330 ms di mano ferma, con quei
  MANO non mostrati.

Resta comunque la regola: non cambiare l'ora durante le prove.

**Nomi delle prove.** Nel nome della prova conviene scrivere il modo, per esempio `normale_fluida_01` e
`normale_diretta_01`. L'analisi della giornata li tratta già come due scenari diversi, perché lo scenario
è il nome senza il numero finale.

**Cosa non fa (ancora).** Non filtra il tremolio dei punti di MediaPipe, cioè le dita che "vibrano" con
la mano ferma.
- Un filtro (per esempio One Euro) aggiungerebbe un ritardo che le ricevute non vedono.
- Andrebbe tarato su una registrazione vera della webcam, che non abbiamo ancora.
- Da valutare dopo la prima prova con la webcam vera.

**Immagini saltate.** Anche un'immagine disegnata in ritardo fa andare la mano a scatti. Nel log, ogni
5 s, la riga `IMMAGINI:` dice:
- quante immagini sono state disegnate;
- quante hanno superato 25 ms, cioè ne hanno saltata almeno una a 60 Hz;
- la più lunga.

Sul visore vero va guardata: se le immagini lunghe sono molte, il prossimo passo è alleggerire la scena,
per esempio spegnendo Vuforia, che oggi è ancora acceso.

## Cosa c'è

| Dove | Cosa fa |
|---|---|
| `PLP-XR\Assets\Scripts\VisorePassivo\VisorePassivo.cs` | l'app passiva: riceve, mostra, rimanda le ricevute (oggetto "VISORE PASSIVO" della scena) |
| `…\RicevitoreUdp.cs` | le due porte UDP, un thread di ricezione per porta, la "casella" con il messaggio più recente (o la fila dei MANO, con la mano fluida), le ricevute |
| `…\RiproduzioneFluida.cs` | la mano fluida: fila dei MANO, ritardo calcolato da solo, pose di mezzo (vedi "Mano fluida") |
| `…\ProtocolloPL.cs` | lettura di MANO e GIUDIZIO, scrittura della RICEVUTA (copia in C# di `protocollo.py`) |
| `…\OrologioVisore.cs` | cronometro preciso (Stopwatch, 10 MHz) per gli orari della ricevuta |
| `…\ManoVirtuale.cs` | muove i 15 pezzi della mano protesica, sceglie destra/sinistra, lega l'ancora alla testa (o alla stanza) |
| `…\PannelloVisore.cs` | il pannello: scelta della mano, esercizio, riquadro colorato, riga di stato |
| `…\IndirizziLocali.cs` | gli IP del visore da mostrare sul pannello |
| `PLP-XR\Assets\Scripts\Scenes\AppScenes.cs` | dal 23/11: nomi delle tre scene, cambio di scena, uscita dall'app |
| `…\Scenes\MainMenu.cs` | il menu: ACTIVE, PASSIVE, EXIT; pannello davanti agli occhi che segue lo sguardo |
| `…\Scenes\BackToMenuButton.cs` | il pulsante "Menu" delle scene Passive e Active |
| `…\Scenes\ActiveModePanel.cs` | titolo in inglese e posto iniziale del pannello nella scena Active |
| `…\Scenes\PanelLayout.cs` | misure comuni del pannello MRTK (barra del titolo, testi, altezza 0,10 m) |
| `…\Scenes\Editor\AppScenesBuilder.cs` | menu **PLP > Scenes**: crea Menu, Passive e Active da SampleScene e la lista di build |
| `copia_di_sicurezza_20261123\` | scena, lista di build, script e test **prima** delle tre scene (23/11) |
| `…\Editor\ConfiguraVisorePassivo.cs` | menu **PLP > Visore passivo** dell'Editor (vedi sotto) |
| `..\PC PAZIENTE\mano_finta.py` | **mano finta**: fa le veci di server e webcam, manda una mano che si apre e si chiude e raccoglie le ricevute |
| `tests\` | 8 controlli: il ricevitore C# compilato fuori da Unity e provato con messaggi veri da Python, anche con la fila della mano fluida; la mano fluida simulata in 13 casi (vedi "Revisione della mano fluida"); tutti gli script della cartella compilati con le stesse librerie della build per HoloLens (.NET 4.x, anche il ramo con le API di Windows); i conti di mano destra e sinistra; il polso ricavato dai punti medi (`test_mano_realistica.py`) e il posto del polso nella vista (`test_posto_mano.py`) |
| `prova_cs\ProvaRicevitore.cs` | il programmino C# usato dal controllo del ricevitore |
| `prova_cs\ProvaRiproduzione.cs` | la simulazione della mano fluida: PC finto a 30 MANO/s, visore finto a 60 immagini/s, senza rete né attese |
| `copia_di_sicurezza_20261014\` | scena, impostazioni del progetto e impostazioni OpenXR **prima** delle modifiche del 14/10 |

La vecchia app "attiva" (`HandTracking.cs`, con l'hand tracking del visore) **non è stata cancellata**:
è solo spenta.

## Il menu PLP > Visore passivo (in Unity)

| Voce | Cosa fa |
|---|---|
| **1 - Configura la scena** | aggiunge "VISORE PASSIVO" con i suoi collegamenti, spegne `HandTracking`, accende i permessi di rete per ricevere UDP (`privateNetworkClientServer`, `internetClientServer`), l'opzione **Sync Capabilities** e il garbage collector incrementale (la memoria si pulisce a piccoli passi, senza pause lunghe che finirebbero nei tempi), poi salva. **Già fatto il 14/10.** |
| **2 - Prepara la build UWP (cartella nuova)** | dal 23/11 rimette il nome dell'app **PLP 2.0** (pacchetto `PLP2.0`, versione 2.0.0.0) nelle Player Settings, costruisce in `PLP-XR\Builds\WSAPlayer_PLP2` e controlla che permessi e nome siano nel `Package.appxmanifest`. Fino al 22/11 costruiva in `Builds\WSAPlayer_passivo` la vecchia app PLP-XR |
| **3 - Prepara la mano realistica** | modelli XR Hands sotto "MANO REALISTICA" (UV nuove, polso che sfuma, tappo), materiali con la pelle dipinta, oggetto "MANO REALISTICA ATTIVA" per la versione attiva; salva. Dal 23/11 va fatto in Passive **e** in Active |
| ~~Torna alla versione attiva (vecchia)~~ | tolto il 23/11: la versione attiva ora è la scena Active (vedi "Tre scene") |

Dal 23/11: il passo **1** si rifiuta di girare nelle scene Active e Menu; il passo **2** costruisce le scene della lista
di build e controlla che siano Menu, Passive, Active (altrimenti dice di usare PLP > Scenes).

**I permessi e "Sync Capabilities".** In questa versione di Unity (2022.3), con "Sync Capabilities" spento
la build scrive un `Package.appxmanifest` senza nessun permesso, nemmeno quelli che c'erano prima
(rete, webcam, microfono). Così il visore non riceverebbe niente. Acceso, Unity riscrive la sezione
dei permessi a ogni build, anche in una cartella già usata. L'opzione è in Player Settings >
Publishing Settings ed è stata accesa dal menu il 14/10. La build va comunque in una cartella a
parte, così la vecchia `Builds\WSAPlayer` resta com'era.

## Come si prova

### A. Sul visore (la prova vera)

1. In Unity: **PLP > Visore passivo > 2 - Prepara la build UWP**. Aspettare il messaggio "build pronta"
   nella Console (alcuni minuti).
2. Aprire `PLP-XR\Builds\WSAPlayer_PLP2\PLP 2.0.sln` in Visual Studio 2022 (non più `WSAPlayer_passivo\PLP-XR.sln`:
   quella è la vecchia app, vedi il `LEGGIMI_ATTENZIONE.txt` in quella cartella).
3. In alto scegliere **Release**, **ARM64** e **Dispositivo**, collegare il visore con il cavo USB-C, poi
   **Debug > Avvia senza eseguire debug** (come le altre volte). Sul visore compare l'app nuova **PLP 2.0**, accanto
   alla vecchia PLP-XR, che resta installata.
4. Sul visore si apre l'app sul menu: premere **PASSIVE**, poi leggere l'**IP** sul pannello e scegliere la mano
   (LEFT o RIGHT).
5. Sul PC, dalla cartella `PC PAZIENTE`:
   ```
   .venv\Scripts\python.exe mano_finta.py --visore <IP del visore> --secondi 30
   ```
   - Nel visore la mano deve aprirsi e chiudersi a pugno ogni 3 s, girando un poco il polso.
   - Il riquadro passa tra bianco, verde e rosso; l'esercizio cambia ogni 10 s.
   - Nel terminale deve comparire "ricevute N + N". Con **0 ricevute** il programma esce con codice 2:
     IP sbagliato, app non avviata, rete diversa o permessi mancanti.
   - Con `--movimento fermo` la mano resta aperta, palmo in giù e dita in avanti: serve per
     controllare a occhio che pollice e palmo siano dal lato giusto.
6. Poi la catena vera, con il SERVER IA acceso (vedi il suo README):
   ```
   .venv\Scripts\python.exe pc_paziente.py --camera 1 --visore <IP del visore> --nome-prova lab_cavo --secondi 120
   ```

### B. Nell'Editor di Unity, senza visore

L'Editor riceve l'UDP come il visore, quindi tutta la catena si prova su un PC solo, con
`--visore 127.0.0.1`.

- **Attenzione:** nel progetto è acceso "Holographic Remoting for Play Mode", con il visore a
  172.25.53.14. Premendo Play senza visore acceso, Unity non si collega e chiude il Play.
  - Per provare senza visore va spento: **Mixed Reality > Remoting > Holographic Remoting for Play Mode**,
    togliendo la spunta. Dopo la prova va rimesso.
  - Con il remoting acceso l'app gira sul PC e il visore fa solo da schermo, quindi l'UDP lo riceve il
    PC: **quei tempi non valgono per le misure**.
- Nell'Editor la camera parte ad altezza 0, mentre il pannello sta a 1,39 m (sul visore è all'altezza
  degli occhi): per vederlo bisogna alzare la camera, per esempio con i tasti della simulazione di MRTK.
  La mano invece segue la camera, quindi si vede subito.
- Il campo **Scelta All Avvio** del componente "VISORE PASSIVO" (Destra o Sinistra) salta il pannello
  di scelta: comodo per le prove ripetute.

## Taratura (se la mano sembra girata)

Si fa nell'Inspector del componente "VISORE PASSIVO".
- **Riferimento e distanze:** nell'Editor si possono cambiare anche durante il Play, e la mano si sposta
  subito. Funziona anche con Holographic Remoting, che è il modo comodo per tarare la posizione guardando
  nel visore.
- **Correzioni:** si leggono all'avvio del Play.
- Sul visore, senza Editor, ogni cambio richiede una build nuova.

| Campo | Default | Significato |
|---|---|---|
| Mano Fluida | sì | scelta iniziale del pulsante FLUIDA/DIRETTA (vale quella del pannello al momento della scelta della mano) |
| Margine Fluida Ms | 3 | margine aggiunto al ritardo di riproduzione calcolato |
| Riferimento | Specchio | **Specchio** = simmetrica alla mano sana vista dal visore, ferma nella stanza (come la versione attiva); **Testa** = segue lo sguardo e spunta da sotto; **Stanza** = resta ferma dove è comparsa |
| Fonte Polso Sano | PolsoSanoDalVisore | chi dice dove il visore vede la mano sana (lo mette il menu 3) |
| Avanti / Sotto / Lato Testa | 0,35 / 0,30 / 0,10 m | dove sta il **polso** nel corpo virtuale, con Riferimento = Testa (vedi "Posto della mano") |
| Inclinazione Testa | 24 gradi | quanto la testa "guarda in giù" verso la mano: meno gradi = mano più in basso nella vista |
| Avanti / Sotto / Lato | 0,40 / 0,25 / 0,15 m | dove compare il polso rispetto agli occhi nell'istante della scelta, con Riferimento = Stanza |
| Correzione Dita | (0, 180, 0) | rotazione fissa dei pezzi di dita e palmo |
| Correzione Pollice | (0, −90, 0) | rotazione fissa dei due pezzi del pollice |
| Porta Mano / Porta Giudizio | 5053 / 5054 | come `pc_paziente.py` |

Le correzioni vengono dalla posa di riposo del modello. Sono state verificate con i conti
(`tests\test_formule_mano.py`) e a occhio nell'Editor, per mano destra e sinistra, aperta e a pugno.
Se con una mano vera tutta la mano risultasse capovolta, sul server c'è anche `--inverti-normale-palmo`.

## Collaudo (14/10/2026, Editor di Unity al posto del visore, tutto su 127.0.0.1)

Mediane, tra parentesi il 95° percentile.

| Prova | Messaggi → ricevute | Rete PC ↔ visore (andata + ritorno) | Arrivo → mano applicata alla scena |
|---|---|---|---|
| Mano finta, destra, pugno, 25 s | 750 + 750 → 750 + 750 (34 + 34 scavalcati) | 0,20 ms (0,32) | 1,15 ms (2,27) |
| Mano finta, destra, ferma, 30 s | 900 + 900 → 900 + 900 | 0,20 ms (0,30) | — |
| Mano finta, sinistra, ferma, 8 s | 240 + 240 → 240 + 240 | 0,20 ms (0,24) | 1,16 ms (2,10) |
| Mano finta, sinistra, pugno, 10 s | 300 + 300 → 300 + 300 | 0,21 ms (0,29) | 1,27 ms (2,95) |
| **Catena vera**: SERVER IA + `pc_paziente.py --sorgente sintetica`, 20 s | 601 MANO + 542 GIUDIZI → 601 + 542, nessuno scavalcato | 0,20 ms (0,22) | 1,29 ms (2,35) |
| Dopo le correzioni della revisione: mano finta, destra, pugno, 10 s | 300 + 300 → 300 + 300 (2 + 2 scavalcati, 0 turni saltati) | 0,21 ms (0,24) | 1,20 ms (2,28) |

Nella catena vera, da t1 (il frame parte dal PC) alla mano applicata nel visore: **16,9 ms (18,4)**;
al giudizio applicato: **36,6 ms (38,5)**. Cartelle: `..\PC PAZIENTE\misure\collaudo_visore_unity_paziente_*`
e `..\SERVER IA\misure\collaudo_visore_unity_*`.

Tutte le ricevute sono state abbinate, nessuna con tempi negativi. Il 14/10 il Play è stato
controllato anche a occhio: mano destra e sinistra, aperta e a pugno, pollice e palmo dal lato giusto.
Il codice è stato rivisto da un agente di revisione, e le correzioni sono elencate in fondo.

## Limiti noti

- **Mai provato sul visore vero.** Su questo PC il 14/10 la build è stata completata fino in fondo:
  - progetto Visual Studio generato da Unity;
  - compilazione per HoloLens (Release, ARM64) senza errori;
  - pacchetto `Builds\WSAPlayer_passivo\AppPackages\PLP-XR\PLP-XR_10.16.10.0_ARM64_Test\PLP-XR_10.16.10.0_ARM64.appx`,
    con i 7 permessi nel manifest.

  Manca solo l'installazione sul visore. In alternativa a Visual Studio, quel pacchetto si può
  installare dal Device Portal del visore (Apps > Deploy apps). La cartella della build occupa circa 6 GB.

  **Dal 21/10 quel pacchetto non basta più.** Ha la mano ferma nella stanza, e la cartella `Builds`
  è stata cancellata il 21/10. Serve una build nuova (menu PLP, passo 2).
- **"Arrivo → applicata" nell'Editor non vale per il visore.** L'Editor disegna centinaia di
  fotogrammi al secondo; HoloLens 2 ne disegna 60, quindi sul visore l'attesa va da 0 a 16,7 ms
  (circa 8 ms in media).
- **"Mostrato" vuol dire "applicato alla scena".** t_mostrato si prende quando l'app ha mosso la mano.
  Il fotogramma viene disegnato dopo e arriva all'occhio **almeno un fotogramma più tardi** (16,7 ms a
  60 Hz, forse due). Quel tratto con questo metodo non si misura. Nel report va chiamato "mano
  applicata nel visore", non "mano vista dal paziente". Se serve il tempo fino all'occhio, si può
  misurare a parte, per esempio filmando insieme la mano vera e il visore con un telefono al rallentatore
  (240 fotogrammi al secondo).
- **Messaggi scavalcati.** Se in un fotogramma arrivano due MANO, il primo non viene mai mostrato e la
  sua ricevuta ha t_mostrato = 0. Il PC lo conta come "non mostrato".
- **Pause dell'app.** Se l'app va in pausa (visore tolto, menu di sistema), i messaggi in attesa vengono
  dati come non mostrati, e il log del visore segna inizio e fine della pausa con l'orologio del visore.
  Le misure di quei momenti vanno escluse. Le pause lunghe si vedono anche come valori molto alti di
  "rete PC ↔ visore".
- **Mano che segue la testa: posizione da provare sul visore.**
  - HoloLens 2 vede circa 43° in orizzontale e 29° in verticale, cioè circa ±14° sopra e sotto il
    centro (*stima dai dati del visore*).
  - Con la mano legata alla testa, la vecchia posizione (25 cm sotto gli occhi, circa 32° in basso)
    resterebbe sempre fuori dal campo visivo. Per questo ci sono valori a parte: 8 cm sotto e 5 cm di
    lato a 45 cm, cioè circa 10° in basso e 6° di lato.
  - Sono una proposta, non valori clinici. A 45 cm la mano è vicina agli occhi: va controllato che
    non stanchi la vista.
  - Nel modo Stanza resta la vecchia posizione: il paziente abbassa lo sguardo, come per guardarsi
    la mano su un tavolo.
  - **La mano si inclina con la testa** (scelta confermata il 21/10). È legata alla testa anche nella rotazione: se il paziente
    guarda in basso di 30°, nella stanza la mano risulta inclinata di 30°, anche se la mano vera non si
    è mossa. Nel campo visivo invece resta sempre uguale. Il controllo "palmo in giù"
    (`--movimento fermo`) va quindi fatto con la testa dritta.
  - **Pannello coperto.** Guardando il pannello, la mano (circa 10° sotto il centro) può coprirne la
    parte bassa, compreso il riquadro colorato. Va controllato nell'Editor o sul visore.
  - I collider dei pallini della mano sono spenti: altrimenti il cursore dello sguardo di MRTK si
    fermerebbe sulla mano.
- **Lunghezza delle dita.** Le falangi del modello non hanno la lunghezza delle dita vere: tra i pezzi
  possono comparire piccoli spazi.
- **Oggetti rimasti dalla vecchia app.** Vuforia è ancora attivo sulla camera (usa la camera e un po'
  di calcolo del visore). Sotto `MixedRealityPlayspace` c'è un piano rosso ("Plane (1)"). Non sono
  stati toccati.
- **Più indirizzi sul pannello.** Sul PC l'elenco degli IP comprende anche reti virtuali. Sul
  visore, 169.254.x.x = cavo USB-C, gli altri = Wi-Fi. Finché non arrivano messaggi l'elenco si
  rilegge ogni 5 s, così compare anche il cavo collegato dopo l'avvio dell'app.

## Revisione del codice (14/10/2026)

Un agente di revisione ha controllato tutto il codice del blocco. Non ha trovato errori che fermano
l'app o rovinano i dati, e la gestione dei thread è corretta: ogni messaggio riceve una e una sola
ricevuta. Correzioni applicate:

- **Ricevuta:**
  - parte sempre, anche se mostrare la mano dà un errore;
  - il thread di ricezione non si ferma per un errore inatteso.
- **Pause dell'app:** caselle svuotate e log con l'orologio del visore.
- **IP:** riletti finché non arrivano messaggi.
- **Mano senza pannello:** se manca il pannello, l'app sceglie la mano destra invece di restare ferma.
- **Meno rumore nelle misure:**
  - garbage collector incrementale;
  - la ricevuta riusa sempre lo stesso pacchetto;
  - log senza la pila delle chiamate.
- **"Mostrata" diventa "applicata"** nelle scritte (vedi sopra).
- **Mano finta:**
  - salta i turni persi invece di spedirli di fila;
  - controlla che le due porte siano diverse;
  - stampa le ricevute con tempi negativi;
  - dice quale pulsante premere.
- **Test:**
  - nuovo controllo di compilazione con le librerie .NET 4.x della build per HoloLens;
  - margini di tempo più larghi;
  - il test C# ascolta solo su 127.0.0.1.

Lasciati come proposta: il lato della mano dentro il messaggio MANO (vedi "Cosa vede il paziente").

## Revisione della mano fluida (21/10/2026)

**Simulazione** (`prova_cs\ProvaRiproduzione.cs`): PC finto a 30 MANO/s, visore finto a 60 immagini/s.
Ogni MANO porta nella posa il proprio istante, quindi si vede quale istante è disegnato a ogni immagine.
"Fluida" vuol dire che avanza di 16,7 ms a ogni immagine, senza fermarsi né saltare.

13 casi, tutti superati:
- dati regolari;
- arrivi irregolari;
- MANO a coppie;
- un MANO in ritardo di 400 ms;
- mano assente;
- orologio del PC che deriva;
- nuova prova;
- rotazioni con il segno opposto;
- app in pausa;
- blocco della rete di 270 ms;
- immagine lunga 67 ms;
- orologio del PC avanti e indietro di 300 ms.

In tutti, ogni MANO ha una e una sola ricevuta.

**Un agente di revisione** ha confermato:
- una sola ricevuta per MANO in ogni caso;
- nessun problema tra i thread;
- niente memoria nuova a ogni immagine;
- mano diretta uguale a prima.

Ha trovato cinque punti, tutti corretti e coperti dai casi qui sopra:
- **grave:** dopo un blocco, i MANO superati nella stessa immagine ricevevano un t_mostrato pur non essendo
  mai stati disegnati;
- **medio:** un solo blocco alzava il ritardo per secondi;
- **lievi:**
  - salti dell'orologio del PC sotto 1 s;
  - nessuna ricevuta alla chiusura dell'app;
  - una frase del README.

Il modo (fluida o diretta) non viaggia nella ricevuta: va scritto nel nome della prova.

**Non ancora provato nel Play di Unity né sul visore.**

## Revisione della mano che segue la testa (21/10/2026)

Un agente di revisione ha controllato la modifica. Non ha trovato errori gravi:
- la camera della scena non viene mai ricreata, e Vuforia non la sposta;
- mano destra e sinistra sono orientate bene;
- legare la mano alla camera non aggiunge ritardo: Unity aggiorna la camera appena prima di disegnare,
  e la mano la segue;
- t_mostrato si prende come prima.

Correzioni applicate:
- avambraccio e gomito nascosti con la mano sulla testa;
- collider della mano spenti;
- nell'Editor, durante il Play, riferimento e distanze cambiati nell'Inspector spostano subito la mano.

Il 21/10 è stato deciso che la mano resta inclinata con la testa, com'era. Resta da controllare
nell'Editor o sul visore se la mano copre il pannello (vedi "Limiti noti").

Verificato su questo PC: i 6 test passano, più una compilazione degli script con il codice solo per
l'Editor. **Non ancora provato nel Play di Unity né sul visore.**
