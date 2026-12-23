# Tabella dei risultati

Dalla giornata `giornata_20261111_182953` (con le catture del gateway), 11/11/2026 18:32.

- **esatto**: inizio e fine li segna lo stesso orologio, quindi non serve sincronizzare niente;
- **stima**: tratto in un solo verso tra due macchine. Vale metà del giro di andata e ritorno di quel
  tratto (si suppone andata = ritorno). Il FRAME porta un'immagine intera, il ritorno pochi byte:
  l'andata vera è un po' più lunga della stima, il ritorno un po' più corto;
- deviazione standard campionaria (n − 1); p95 = 95° percentile.

## Scenario `srt_normale`

Prove usate (0): nessuna

Prove escluse:
- srt_normale_01_gateway_20261111_182958: cattura incompleta: 0 FRAME abbinati su 2694 inviati dal PC (cattura partita tardi o fermata presto?)
- srt_normale_02_gateway_20261111_183257: cattura incompleta: 0 FRAME abbinati su 2693 inviati dal PC (cattura partita tardi o fermata presto?)

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 0 | — | — | — | — | non misurato; esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 0 | — | — | — | — | non misurato; stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 0 | — | — | — | — | non misurato; stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `srt_p02-r5`

Prove usate (0): nessuna

Prove escluse:
- srt_p02-r5_01_gateway_20261111_183004: cattura incompleta: 0 FRAME abbinati su 2696 inviati dal PC (cattura partita tardi o fermata presto?)
- srt_p02-r5_02_gateway_20261111_183009: cattura incompleta: 0 FRAME abbinati su 2696 inviati dal PC (cattura partita tardi o fermata presto?)

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 0 | — | — | — | — | non misurato; esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 0 | — | — | — | — | non misurato; stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 0 | — | — | — | — | non misurato; stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `srt_p03-r10`

Prove usate (0): nessuna

Prove escluse:
- srt_p03-r10_01_gateway_20261111_183015: cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?)
- srt_p03-r10_02_gateway_20261111_183020: cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?)

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 0 | — | — | — | — | non misurato; esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 0 | — | — | — | — | non misurato; stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 0 | — | — | — | — | non misurato; stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `srt_p04-r25`

Prove usate (0): nessuna

Prove escluse:
- srt_p04-r25_01_gateway_20261111_183026: cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?)
- srt_p04-r25_02_gateway_20261111_183031: cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?)

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 0 | — | — | — | — | non misurato; esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 0 | — | — | — | — | non misurato; stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 0 | — | — | — | — | non misurato; stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `srt_p05-r50`

Prove usate (0): nessuna

Prove escluse:
- srt_p05-r50_01_gateway_20261111_183037: cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?)
- srt_p05-r50_02_gateway_20261111_183042: cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?)

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 0 | — | — | — | — | non misurato; esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 0 | — | — | — | — | non misurato; stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 0 | — | — | — | — | non misurato; stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `srt_p06-r25j5`

Prove usate (0): nessuna

Prove escluse:
- srt_p06-r25j5_01_gateway_20261111_183048: cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?)
- srt_p06-r25j5_02_gateway_20261111_183054: cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?)

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 0 | — | — | — | — | non misurato; esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 0 | — | — | — | — | non misurato; stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 0 | — | — | — | — | non misurato; stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `srt_p07-r25j10`

Prove usate (0): nessuna

Prove escluse:
- srt_p07-r25j10_01_gateway_20261111_183059: cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?)
- srt_p07-r25j10_02_gateway_20261111_183105: cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?)

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 0 | — | — | — | — | non misurato; esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 0 | — | — | — | — | non misurato; stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 0 | — | — | — | — | non misurato; stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `srt_p08-r25j20`

Prove usate (0): nessuna

Prove escluse:
- srt_p08-r25j20_01_gateway_20261111_183111: cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?)
- srt_p08-r25j20_02_gateway_20261111_183117: cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?)

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 0 | — | — | — | — | non misurato; esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 0 | — | — | — | — | non misurato; stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 0 | — | — | — | — | non misurato; stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `srt_p09-r25p01`

Prove usate (0): nessuna

Prove escluse:
- srt_p09-r25p01_01_gateway_20261111_183127: cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?)
- srt_p09-r25p01_02_gateway_20261111_183132: cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?)

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 0 | — | — | — | — | non misurato; esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 0 | — | — | — | — | non misurato; stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 0 | — | — | — | — | non misurato; stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `srt_p10-r25p05`

Prove usate (0): nessuna

Prove escluse:
- srt_p10-r25p05_01_gateway_20261111_183136: cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?)
- srt_p10-r25p05_02_gateway_20261111_183140: cattura incompleta: 0 FRAME abbinati su 2702 inviati dal PC (cattura partita tardi o fermata presto?)

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 0 | — | — | — | — | non misurato; esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 0 | — | — | — | — | non misurato; stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 0 | — | — | — | — | non misurato; stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `srt_p11-r25p1`

Prove usate (0): nessuna

Prove escluse:
- srt_p11-r25p1_01_gateway_20261111_183143: cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?)
- srt_p11-r25p1_02_gateway_20261111_183146: cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?)

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 0 | — | — | — | — | non misurato; esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 0 | — | — | — | — | non misurato; stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 0 | — | — | — | — | non misurato; stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `srt_p12-r25p2`

Prove usate (0): nessuna

Prove escluse:
- srt_p12-r25p2_01_gateway_20261111_183149: cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?)
- srt_p12-r25p2_02_gateway_20261111_183151: cattura incompleta: 0 FRAME abbinati su 2702 inviati dal PC (cattura partita tardi o fermata presto?)

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 0 | — | — | — | — | non misurato; esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 0 | — | — | — | — | non misurato; stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 0 | — | — | — | — | non misurato; stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `srt_p13-r25ge1`

Prove usate (0): nessuna

Prove escluse:
- srt_p13-r25ge1_01_gateway_20261111_183154: cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?)
- srt_p13-r25ge1_02_gateway_20261111_183157: cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?)

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 0 | — | — | — | — | non misurato; esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 0 | — | — | — | — | non misurato; stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 0 | — | — | — | — | non misurato; stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `srt_p14-r25ge2`

Prove usate (0): nessuna

Prove escluse:
- srt_p14-r25ge2_01_gateway_20261111_183159: cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?)
- srt_p14-r25ge2_02_gateway_20261111_183201: cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?)

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 0 | — | — | — | — | non misurato; esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 0 | — | — | — | — | non misurato; stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 0 | — | — | — | — | non misurato; stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `srt_p15-r25b20`

Prove usate (0): nessuna

Prove escluse:
- srt_p15-r25b20_01_gateway_20261111_183207: cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?)
- srt_p15-r25b20_02_gateway_20261111_183213: cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?)

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 0 | — | — | — | — | non misurato; esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 0 | — | — | — | — | non misurato; stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 0 | — | — | — | — | non misurato; stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `srt_p16-r25b10`

Prove usate (0): nessuna

Prove escluse:
- srt_p16-r25b10_01_gateway_20261111_183220: cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?)
- srt_p16-r25b10_02_gateway_20261111_183226: cattura incompleta: 0 FRAME abbinati su 2699 inviati dal PC (cattura partita tardi o fermata presto?)

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 0 | — | — | — | — | non misurato; esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 0 | — | — | — | — | non misurato; stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 0 | — | — | — | — | non misurato; stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `srt_p17-r25b8`

Prove usate (0): nessuna

Prove escluse:
- srt_p17-r25b8_01_gateway_20261111_183239: cattura incompleta: 0 FRAME abbinati su 2592 inviati dal PC (cattura partita tardi o fermata presto?)
- srt_p17-r25b8_02_gateway_20261111_183252: cattura incompleta: 0 FRAME abbinati su 2593 inviati dal PC (cattura partita tardi o fermata presto?)

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 0 | — | — | — | — | non misurato; esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 0 | — | — | — | — | non misurato; stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 0 | — | — | — | — | non misurato; stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `srt_p18-r25j10p1`

Prove usate (0): nessuna

Prove escluse:
- srt_p18-r25j10p1_01_gateway_20261111_183119: cattura incompleta: 0 FRAME abbinati su 2696 inviati dal PC (cattura partita tardi o fermata presto?)
- srt_p18-r25j10p1_02_gateway_20261111_183122: cattura incompleta: 0 FRAME abbinati su 2693 inviati dal PC (cattura partita tardi o fermata presto?)

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 0 | — | — | — | — | non misurato; esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 0 | — | — | — | — | non misurato; stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 0 | — | — | — | — | non misurato; stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `vid-onnx_normale`

Prove usate (2): vid-onnx_normale_01_gateway_20261111_182956, vid-onnx_normale_02_gateway_20261111_183256

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 5384 | 0,658 | 0,640 | 0,191 | 0,789 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 5384 | 0,075 | 0,082 | 0,051 | 0,116 | esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 5384 | 0,417 | 0,412 | 0,060 | 0,512 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 5384 | 11,939 | 11,766 | 1,131 | 12,626 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 5266 | 15,883 | 15,756 | 0,704 | 16,743 | esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 5384 | 0,417 | 0,412 | 0,060 | 0,512 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 5384 | 0,034 | 0,032 | 0,006 | 0,043 | esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 5384 | 0,658 | 0,640 | 0,191 | 0,789 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 5266 | 0,400 | 0,396 | 0,060 | 0,494 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 5266 | 0,034 | 0,033 | 0,005 | 0,043 | esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 5266 | 0,636 | 0,622 | 0,204 | 0,773 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 5384 | 14,198 | 14,017 | 1,211 | 15,087 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 5266 | 18,064 | 17,939 | 0,829 | 19,029 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 5384 | 1,315 | 1,280 | 0,382 | 1,578 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 5384 | 0,835 | 0,824 | 0,119 | 1,024 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 5384 | 2,710 | 2,193 | 1,859 | 5,897 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 5384 | 15,604 | 15,266 | 1,559 | 17,781 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 5382 | 24,002 | 23,063 | 6,108 | 35,278 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `vid-onnx_p02-r5`

Prove usate (2): vid-onnx_p02-r5_01_gateway_20261111_183002, vid-onnx_p02-r5_02_gateway_20261111_183007

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 5382 | 0,654 | 0,645 | 0,164 | 0,776 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 5382 | 5,140 | 5,141 | 0,067 | 5,215 | esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 5382 | 0,415 | 0,411 | 0,061 | 0,512 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 5382 | 12,029 | 11,799 | 1,364 | 12,780 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 5264 | 15,927 | 15,773 | 0,809 | 16,839 | esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 5382 | 0,415 | 0,411 | 0,061 | 0,512 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 5382 | 5,078 | 5,080 | 0,013 | 5,093 | esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 5382 | 0,654 | 0,645 | 0,164 | 0,776 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 5264 | 0,398 | 0,394 | 0,061 | 0,493 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 5264 | 5,075 | 5,077 | 0,013 | 5,091 | esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 5264 | 0,646 | 0,631 | 0,189 | 0,790 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 5382 | 24,384 | 24,156 | 1,449 | 25,254 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 5264 | 28,230 | 28,080 | 0,934 | 29,264 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 5382 | 1,307 | 1,290 | 0,328 | 1,552 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 5382 | 0,830 | 0,822 | 0,122 | 1,023 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 5382 | 2,761 | 2,111 | 2,118 | 6,543 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 5382 | 25,816 | 25,379 | 1,778 | 28,453 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 5378 | 34,138 | 33,914 | 5,488 | 43,704 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `vid-onnx_p03-r10`

Prove usate (2): vid-onnx_p03-r10_01_gateway_20261111_183013, vid-onnx_p03-r10_02_gateway_20261111_183019

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 5386 | 0,687 | 0,646 | 0,492 | 0,833 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 5386 | 10,098 | 10,089 | 0,068 | 10,175 | esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 5386 | 0,419 | 0,413 | 0,177 | 0,522 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 5386 | 11,970 | 11,830 | 0,982 | 12,740 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 5268 | 15,947 | 15,802 | 1,014 | 16,830 | esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 5386 | 0,419 | 0,413 | 0,177 | 0,522 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 5386 | 10,076 | 10,079 | 0,014 | 10,094 | esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 5386 | 0,687 | 0,646 | 0,492 | 0,833 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 5268 | 0,403 | 0,396 | 0,178 | 0,507 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 5268 | 10,075 | 10,077 | 0,013 | 10,090 | esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 5268 | 0,653 | 0,621 | 0,374 | 0,774 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 5386 | 34,355 | 34,168 | 1,495 | 35,251 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 5268 | 38,230 | 38,053 | 1,329 | 39,239 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 5386 | 1,373 | 1,292 | 0,984 | 1,667 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 5386 | 0,838 | 0,826 | 0,354 | 1,045 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 5386 | 3,105 | 2,358 | 2,437 | 7,589 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 5386 | 35,960 | 35,521 | 1,919 | 38,691 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 5377 | 43,946 | 43,214 | 6,025 | 54,256 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `vid-onnx_p04-r25`

Prove usate (2): vid-onnx_p04-r25_01_gateway_20261111_183024, vid-onnx_p04-r25_02_gateway_20261111_183030

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 5388 | 0,751 | 0,684 | 1,222 | 0,907 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 5388 | 25,123 | 25,123 | 0,066 | 25,212 | esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 5388 | 0,415 | 0,410 | 0,062 | 0,514 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 5388 | 11,951 | 11,823 | 0,790 | 12,684 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 5270 | 15,949 | 15,819 | 0,705 | 16,850 | esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 5388 | 0,415 | 0,410 | 0,062 | 0,514 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 5388 | 25,077 | 25,080 | 0,013 | 25,093 | esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 5388 | 0,751 | 0,684 | 1,222 | 0,907 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 5270 | 0,398 | 0,393 | 0,062 | 0,497 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 5270 | 25,072 | 25,075 | 0,014 | 25,091 | esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 5270 | 0,679 | 0,621 | 0,607 | 0,806 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 5388 | 64,483 | 64,251 | 2,765 | 65,380 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 5270 | 68,299 | 68,098 | 1,397 | 69,265 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 5388 | 1,502 | 1,369 | 2,444 | 1,814 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 5388 | 0,830 | 0,820 | 0,125 | 1,029 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 5388 | 3,972 | 2,741 | 3,489 | 10,957 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 5388 | 66,531 | 65,878 | 3,268 | 70,168 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 5375 | 75,086 | 74,563 | 5,844 | 84,113 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `vid-onnx_p05-r50`

Prove usate (2): vid-onnx_p05-r50_01_gateway_20261111_183035, vid-onnx_p05-r50_02_gateway_20261111_183041

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 5387 | 0,841 | 0,643 | 3,797 | 0,808 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 5387 | 50,093 | 50,077 | 0,079 | 50,201 | esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 5387 | 0,415 | 0,410 | 0,067 | 0,522 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 5387 | 11,974 | 11,814 | 1,327 | 12,678 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 5269 | 15,929 | 15,808 | 0,698 | 16,820 | esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 5387 | 0,415 | 0,410 | 0,067 | 0,522 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 5387 | 50,079 | 50,081 | 0,012 | 50,093 | esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 5387 | 0,841 | 0,643 | 3,797 | 0,808 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 5269 | 0,393 | 0,388 | 0,065 | 0,498 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 5269 | 50,067 | 50,071 | 0,032 | 50,092 | esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 5269 | 0,633 | 0,618 | 0,124 | 0,782 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 5387 | 114,659 | 114,120 | 8,046 | 115,191 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 5269 | 118,139 | 118,016 | 0,752 | 119,200 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 5387 | 1,683 | 1,286 | 7,595 | 1,616 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 5387 | 0,830 | 0,819 | 0,134 | 1,045 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 5387 | 3,426 | 2,543 | 2,770 | 8,709 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 5387 | 116,426 | 115,575 | 8,207 | 119,108 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 5380 | 125,409 | 125,231 | 9,078 | 133,805 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `vid-onnx_p06-r25j5`

Prove usate (2): vid-onnx_p06-r25j5_01_gateway_20261111_183046, vid-onnx_p06-r25j5_02_gateway_20261111_183052

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 5388 | 0,755 | 0,653 | 1,582 | 0,835 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 5388 | 34,744 | 34,613 | 2,493 | 39,027 | esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 5388 | 0,443 | 0,436 | 0,308 | 0,546 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 5388 | 11,952 | 11,827 | 0,768 | 12,725 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 5270 | 15,945 | 15,814 | 0,724 | 16,855 | esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 5388 | 0,443 | 0,436 | 0,308 | 0,546 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 5388 | 25,318 | 25,208 | 4,629 | 33,003 | esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 5388 | 0,755 | 0,653 | 1,582 | 0,835 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 5270 | 0,421 | 0,420 | 0,189 | 0,528 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 5270 | 26,347 | 26,274 | 4,197 | 33,426 | esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 5270 | 0,730 | 0,683 | 0,359 | 0,981 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 5388 | 74,411 | 74,060 | 6,295 | 83,517 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 5270 | 79,340 | 79,223 | 5,020 | 87,805 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 5388 | 1,509 | 1,307 | 3,165 | 1,669 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 5388 | 0,887 | 0,872 | 0,616 | 1,093 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 5388 | 3,220 | 2,569 | 2,219 | 7,609 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 5388 | 76,076 | 75,734 | 6,428 | 85,568 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 5358 | 84,859 | 83,529 | 8,679 | 98,261 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `vid-onnx_p07-r25j10`

Prove usate (2): vid-onnx_p07-r25j10_01_gateway_20261111_183058, vid-onnx_p07-r25j10_02_gateway_20261111_183103

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 5388 | 0,766 | 0,663 | 1,647 | 0,903 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 5388 | 44,407 | 43,951 | 5,052 | 53,553 | esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 5388 | 1,323 | 0,450 | 3,470 | 11,003 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 5388 | 12,861 | 11,914 | 3,248 | 23,747 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 5270 | 16,952 | 15,965 | 3,255 | 27,629 | esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 5388 | 1,323 | 0,450 | 3,470 | 11,003 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 5388 | 29,580 | 29,177 | 7,825 | 43,234 | esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 5388 | 0,766 | 0,663 | 1,647 | 0,903 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 5270 | 1,279 | 0,434 | 3,387 | 10,870 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 5270 | 31,303 | 31,007 | 7,586 | 44,345 | esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 5270 | 0,753 | 0,715 | 0,296 | 1,030 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 5388 | 91,025 | 89,005 | 13,238 | 116,137 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 5270 | 96,746 | 94,830 | 12,711 | 121,669 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 5388 | 1,531 | 1,327 | 3,295 | 1,805 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 5388 | 2,646 | 0,900 | 6,941 | 22,005 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 5388 | 3,144 | 2,549 | 2,005 | 6,991 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 5388 | 92,654 | 90,397 | 13,325 | 118,196 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 4978 | 99,590 | 98,596 | 12,890 | 121,516 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `vid-onnx_p08-r25j20`

Prove usate (2): vid-onnx_p08-r25j20_01_gateway_20261111_183109, vid-onnx_p08-r25j20_02_gateway_20261111_183115

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 5382 | 0,924 | 0,717 | 2,951 | 1,034 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 5382 | 64,070 | 63,196 | 10,137 | 82,106 | esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 5382 | 5,283 | 0,544 | 7,952 | 22,147 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 5382 | 16,752 | 12,299 | 6,439 | 26,666 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 5264 | 21,225 | 17,475 | 6,290 | 31,071 | esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 5382 | 5,283 | 0,544 | 7,952 | 22,147 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 5382 | 42,135 | 41,592 | 13,552 | 65,112 | esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 5382 | 0,924 | 0,717 | 2,951 | 1,034 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 5264 | 5,219 | 0,528 | 7,882 | 21,748 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 5264 | 43,841 | 43,227 | 13,163 | 66,849 | esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 5264 | 0,805 | 0,765 | 0,348 | 1,100 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 5382 | 135,372 | 134,392 | 22,589 | 173,124 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 5264 | 141,217 | 140,231 | 22,110 | 179,859 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 5382 | 1,849 | 1,434 | 5,903 | 2,068 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 5382 | 10,567 | 1,088 | 15,904 | 44,294 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 5382 | 3,396 | 2,612 | 2,460 | 8,315 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 5382 | 137,124 | 136,023 | 22,676 | 174,779 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 4001 | 139,161 | 138,703 | 20,547 | 174,071 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `vid-onnx_p09-r25p01`

Prove usate (2): vid-onnx_p09-r25p01_01_gateway_20261111_183126, vid-onnx_p09-r25p01_02_gateway_20261111_183131

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 5247 | 33,220 | 0,752 | 64,276 | 186,568 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 5247 | 26,311 | 25,116 | 8,866 | 25,225 | esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 5247 | 0,756 | 0,426 | 2,708 | 0,587 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 5247 | 12,650 | 11,834 | 3,271 | 20,083 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 5129 | 16,749 | 15,870 | 3,286 | 23,385 | esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 5247 | 0,756 | 0,426 | 2,708 | 0,587 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 5247 | 25,142 | 25,082 | 2,310 | 25,098 | esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 5247 | 33,220 | 0,752 | 64,276 | 186,568 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 5129 | 0,741 | 0,409 | 2,725 | 0,569 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 5129 | 25,286 | 25,078 | 6,562 | 25,095 | esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 5129 | 33,877 | 0,624 | 64,852 | 187,087 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 5247 | 132,054 | 64,726 | 128,843 | 437,907 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 5129 | 137,586 | 68,557 | 130,227 | 447,669 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 5247 | 66,439 | 1,504 | 128,553 | 373,135 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 5247 | 1,512 | 0,852 | 5,416 | 1,173 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 5247 | 3,730 | 2,811 | 2,752 | 9,063 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 5247 | 133,985 | 67,664 | 128,775 | 439,161 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 5101 | 140,370 | 78,737 | 129,468 | 451,232 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `vid-onnx_p10-r25p05`

Prove usate (2): vid-onnx_p10-r25p05_01_gateway_20261111_183134, vid-onnx_p10-r25p05_02_gateway_20261111_183138

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 2781 | 119,646 | 106,480 | 74,106 | 262,301 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 2781 | 29,693 | 25,097 | 15,566 | 75,817 | esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 2781 | 1,169 | 0,450 | 4,951 | 0,600 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 2781 | 12,657 | 12,004 | 2,717 | 15,829 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 2663 | 16,746 | 16,090 | 2,589 | 19,710 | esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 2781 | 1,169 | 0,450 | 4,951 | 0,600 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 2781 | 25,520 | 25,077 | 6,828 | 25,094 | esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 2781 | 119,646 | 106,480 | 74,106 | 262,301 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 2663 | 1,131 | 0,435 | 4,856 | 0,585 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 2663 | 25,688 | 25,078 | 9,374 | 25,093 | esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 2663 | 121,785 | 108,165 | 73,257 | 263,681 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 2781 | 309,500 | 281,413 | 148,427 | 599,916 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 2663 | 317,931 | 288,846 | 147,266 | 608,536 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 2781 | 239,292 | 212,959 | 148,212 | 524,603 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 2781 | 2,338 | 0,900 | 9,901 | 1,199 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 2781 | 3,537 | 2,657 | 2,622 | 8,767 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 2781 | 311,330 | 284,168 | 148,397 | 601,322 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 2705 | 320,722 | 295,322 | 148,719 | 611,838 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `vid-onnx_p11-r25p1`

Prove usate (2): vid-onnx_p11-r25p1_01_gateway_20261111_183141, vid-onnx_p11-r25p1_02_gateway_20261111_183144

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 2160 | 249,976 | 210,665 | 139,231 | 483,957 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 2160 | 32,070 | 25,104 | 19,074 | 76,675 | esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 2160 | 1,857 | 0,460 | 7,386 | 0,644 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 2160 | 12,594 | 12,088 | 2,393 | 14,389 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 2042 | 16,620 | 16,192 | 2,070 | 18,454 | esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 2160 | 1,857 | 0,460 | 7,386 | 0,644 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 2160 | 25,509 | 25,079 | 6,804 | 25,095 | esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 2160 | 249,976 | 210,665 | 139,231 | 483,957 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 2042 | 1,836 | 0,443 | 7,473 | 0,600 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 2042 | 26,458 | 25,078 | 14,957 | 25,092 | esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 2042 | 259,251 | 229,327 | 136,166 | 484,511 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 2160 | 573,840 | 501,368 | 278,408 | 1034,002 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 2042 | 597,095 | 528,574 | 273,419 | 1046,990 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 2160 | 499,952 | 421,329 | 278,462 | 967,915 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 2160 | 3,715 | 0,919 | 14,772 | 1,288 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 2160 | 3,380 | 2,678 | 2,463 | 7,875 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 2160 | 575,593 | 502,561 | 278,368 | 1036,099 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 2121 | 586,428 | 513,139 | 278,325 | 1045,794 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `vid-onnx_p12-r25p2`

Prove usate (2): vid-onnx_p12-r25p2_01_gateway_20261111_183147, vid-onnx_p12-r25p2_02_gateway_20261111_183150

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 1758 | 197,296 | 196,746 | 57,688 | 285,747 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 1758 | 38,050 | 25,111 | 31,096 | 98,215 | esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 1758 | 2,834 | 0,453 | 10,460 | 26,052 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 1758 | 12,595 | 12,087 | 2,370 | 14,495 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 1640 | 16,772 | 16,214 | 2,389 | 19,407 | esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 1758 | 2,834 | 0,453 | 10,460 | 26,052 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 1758 | 27,792 | 25,078 | 19,473 | 25,097 | esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 1758 | 197,296 | 196,746 | 57,688 | 285,747 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 1640 | 2,857 | 0,439 | 10,570 | 26,385 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 1640 | 28,413 | 25,078 | 24,668 | 25,093 | esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 1640 | 200,357 | 201,414 | 57,662 | 287,278 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 1758 | 478,698 | 472,189 | 122,372 | 662,885 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 1640 | 489,376 | 486,262 | 125,326 | 677,521 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 1758 | 394,592 | 393,492 | 115,375 | 571,494 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 1758 | 5,669 | 0,906 | 20,920 | 52,104 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 1758 | 3,354 | 2,617 | 2,391 | 8,015 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 1758 | 480,440 | 474,644 | 122,400 | 664,490 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 1698 | 486,546 | 483,954 | 119,517 | 666,475 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `vid-onnx_p13-r25ge1`

Prove usate (2): vid-onnx_p13-r25ge1_01_gateway_20261111_183153, vid-onnx_p13-r25ge1_02_gateway_20261111_183156

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 2026 | 196,551 | 178,687 | 108,191 | 356,528 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 2026 | 34,746 | 25,105 | 38,612 | 92,560 | esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 2026 | 2,761 | 0,460 | 11,157 | 0,863 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 2026 | 12,689 | 12,067 | 2,681 | 15,620 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 1908 | 16,753 | 16,151 | 2,491 | 19,570 | esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 2026 | 2,761 | 0,460 | 11,157 | 0,863 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 2026 | 29,632 | 25,080 | 34,248 | 25,099 | esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 2026 | 196,551 | 178,687 | 108,191 | 356,528 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 1908 | 2,790 | 0,445 | 11,371 | 0,731 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 1908 | 29,877 | 25,080 | 35,049 | 25,096 | esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 1908 | 202,363 | 178,933 | 107,838 | 357,262 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 2026 | 475,692 | 432,752 | 225,580 | 815,141 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 1908 | 491,682 | 443,616 | 224,663 | 832,126 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 2026 | 393,103 | 357,374 | 216,382 | 713,056 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 2026 | 5,522 | 0,921 | 22,314 | 1,727 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 2026 | 3,646 | 2,696 | 3,474 | 8,971 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 2026 | 477,578 | 434,780 | 225,658 | 818,443 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 1941 | 481,604 | 440,425 | 219,248 | 806,127 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `vid-onnx_p14-r25ge2`

Prove usate (0): nessuna

Prove escluse:
- vid-onnx_p14-r25ge2_01_gateway_20261111_183158: prova finita prima del tempo (motivo: server)
- vid-onnx_p14-r25ge2_02_gateway_20261111_183159: prova finita prima del tempo (motivo: server)

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 0 | — | — | — | — | non misurato; esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 0 | — | — | — | — | non misurato; stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 0 | — | — | — | — | non misurato; esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 0 | — | — | — | — | non misurato; stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 0 | — | — | — | — | non misurato; esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 0 | — | — | — | — | non misurato; esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 0 | — | — | — | — | non misurato; esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 0 | — | — | — | — | non misurato; stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 0 | — | — | — | — | non misurato; stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `vid-onnx_p15-r25b20`

Prove usate (2): vid-onnx_p15-r25b20_01_gateway_20261111_183205, vid-onnx_p15-r25b20_02_gateway_20261111_183212

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 5387 | 0,604 | 0,536 | 1,276 | 0,667 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 5387 | 37,772 | 37,579 | 0,664 | 38,592 | esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 5387 | 0,373 | 0,383 | 0,342 | 0,432 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 5387 | 11,948 | 11,848 | 0,656 | 12,679 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 5269 | 15,944 | 15,836 | 0,693 | 16,789 | esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 5387 | 0,373 | 0,383 | 0,342 | 0,432 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 5387 | 25,338 | 25,340 | 0,016 | 25,358 | esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 5387 | 0,604 | 0,536 | 1,276 | 0,667 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 5269 | 0,354 | 0,364 | 0,345 | 0,414 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 5269 | 25,117 | 25,120 | 0,016 | 25,136 | esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 5269 | 0,541 | 0,530 | 0,117 | 0,664 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 5387 | 77,010 | 76,792 | 2,664 | 78,152 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 5269 | 80,648 | 80,539 | 1,212 | 81,932 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 5387 | 1,208 | 1,072 | 2,552 | 1,334 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 5387 | 0,746 | 0,765 | 0,684 | 0,865 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 5387 | 3,299 | 2,491 | 2,440 | 8,574 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 5387 | 78,716 | 78,313 | 2,973 | 81,462 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 5383 | 89,044 | 89,397 | 6,444 | 98,653 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `vid-onnx_p16-r25b10`

Prove usate (2): vid-onnx_p16-r25b10_01_gateway_20261111_183218, vid-onnx_p16-r25b10_02_gateway_20261111_183224

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 5389 | 0,708 | 0,630 | 1,432 | 0,792 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 5389 | 50,965 | 51,145 | 1,417 | 52,672 | esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 5389 | 0,363 | 0,375 | 0,067 | 0,433 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 5389 | 11,954 | 11,857 | 0,616 | 12,708 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 5271 | 16,002 | 15,896 | 0,678 | 16,904 | esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 5389 | 0,363 | 0,375 | 0,067 | 0,433 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 5389 | 25,602 | 25,604 | 0,019 | 25,636 | esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 5389 | 0,708 | 0,630 | 1,432 | 0,792 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 5271 | 0,346 | 0,359 | 0,055 | 0,417 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 5271 | 25,145 | 25,148 | 0,022 | 25,174 | esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 5271 | 0,606 | 0,596 | 0,154 | 0,759 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 5389 | 90,662 | 90,605 | 2,784 | 92,612 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 5271 | 94,061 | 94,101 | 1,479 | 96,196 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 5389 | 1,416 | 1,261 | 2,865 | 1,584 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 5389 | 0,726 | 0,750 | 0,133 | 0,867 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 5389 | 3,213 | 2,506 | 2,412 | 7,088 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 5389 | 92,323 | 92,073 | 3,090 | 95,327 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 5386 | 101,775 | 101,518 | 7,057 | 113,384 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `vid-onnx_p17-r25b8`

Prove usate (2): vid-onnx_p17-r25b8_01_gateway_20261111_183231, vid-onnx_p17-r25b8_02_gateway_20261111_183244

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 5339 | 31,873 | 0,682 | 78,312 | 246,086 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 5339 | 75,172 | 58,022 | 47,208 | 144,348 | esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 5339 | 1,073 | 0,376 | 9,105 | 0,459 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 5339 | 12,520 | 11,935 | 4,669 | 12,984 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 5221 | 16,590 | 15,969 | 4,821 | 17,237 | esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 5339 | 1,073 | 0,376 | 9,105 | 0,459 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 5339 | 25,726 | 25,726 | 0,026 | 25,765 | esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 5339 | 31,873 | 0,682 | 78,312 | 246,086 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 5221 | 1,074 | 0,364 | 9,207 | 0,443 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 5221 | 25,164 | 25,164 | 0,022 | 25,196 | esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 5221 | 32,473 | 0,624 | 79,063 | 246,353 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 5339 | 179,310 | 98,290 | 178,686 | 611,125 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 5221 | 184,191 | 101,543 | 180,428 | 616,500 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 5339 | 63,746 | 1,363 | 156,623 | 492,171 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 5339 | 2,145 | 0,752 | 18,209 | 0,918 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 5339 | 3,728 | 2,878 | 2,688 | 9,091 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 5339 | 181,234 | 100,385 | 178,668 | 611,951 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 5304 | 188,109 | 111,634 | 175,494 | 622,627 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `vid-onnx_p18-r25j10p1`

Prove usate (2): vid-onnx_p18-r25j10p1_01_gateway_20261111_183118, vid-onnx_p18-r25j10p1_02_gateway_20261111_183121

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 1665 | 220,995 | 212,620 | 94,449 | 387,161 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 1665 | 40,357 | 36,149 | 19,167 | 87,654 | esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 1665 | 4,118 | 0,490 | 11,532 | 17,632 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 1665 | 12,779 | 12,156 | 2,631 | 15,989 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 1547 | 16,875 | 16,284 | 2,502 | 19,756 | esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 1665 | 4,118 | 0,490 | 11,532 | 17,632 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 1665 | 29,662 | 28,033 | 15,279 | 43,862 | esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 1665 | 220,995 | 212,620 | 94,449 | 387,161 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 1547 | 4,174 | 0,473 | 11,807 | 22,279 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 1547 | 32,143 | 30,571 | 17,895 | 43,408 | esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 1547 | 227,484 | 219,228 | 93,222 | 392,036 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 1665 | 533,023 | 514,380 | 189,836 | 864,388 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 1547 | 552,650 | 538,822 | 187,444 | 875,417 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 1665 | 441,989 | 425,241 | 188,898 | 774,323 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 1665 | 8,235 | 0,981 | 23,065 | 35,265 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 1665 | 4,077 | 2,973 | 3,441 | 10,626 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 1665 | 535,142 | 516,105 | 189,880 | 866,190 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 1610 | 543,807 | 525,827 | 189,237 | 876,157 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |
