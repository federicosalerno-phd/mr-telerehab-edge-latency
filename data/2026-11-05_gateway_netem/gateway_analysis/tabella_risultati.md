# Tabella dei risultati

Dalla giornata `giornata_20261105_183936` (con le catture del gateway), 05/11/2026 18:41.

- **esatto**: inizio e fine li segna lo stesso orologio, quindi non serve sincronizzare niente;
- **stima**: tratto in un solo verso tra due macchine. Vale metà del giro di andata e ritorno di quel
  tratto (si suppone andata = ritorno). Il FRAME porta un'immagine intera, il ritorno pochi byte:
  l'andata vera è un po' più lunga della stima, il ritorno un po' più corto;
- deviazione standard campionaria (n − 1); p95 = 95° percentile.

## Scenario `imm-onnx_normale`

Prove usate (2): imm-onnx_normale_01_gateway_20261105_183956, imm-onnx_normale_02_gateway_20261105_184000

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 5381 | 0,642 | 0,634 | 0,100 | 0,787 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 5381 | 0,091 | 0,090 | 0,054 | 0,119 | esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 5381 | 0,463 | 0,423 | 0,402 | 0,533 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 5381 | 23,550 | 23,071 | 2,157 | 27,172 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 5263 | 27,738 | 27,186 | 2,413 | 31,820 | esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 5381 | 0,463 | 0,423 | 0,402 | 0,533 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 5381 | 0,035 | 0,032 | 0,006 | 0,043 | esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 5381 | 0,642 | 0,634 | 0,100 | 0,787 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 5263 | 0,442 | 0,402 | 0,406 | 0,513 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 5263 | 0,035 | 0,033 | 0,006 | 0,043 | esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 5263 | 0,641 | 0,623 | 0,124 | 0,840 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 5381 | 25,886 | 25,346 | 2,377 | 30,052 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 5263 | 30,030 | 29,399 | 2,626 | 34,797 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 5381 | 1,284 | 1,268 | 0,199 | 1,574 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 5381 | 0,926 | 0,845 | 0,804 | 1,067 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 5381 | 2,617 | 2,025 | 1,803 | 6,038 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 5381 | 27,250 | 26,585 | 2,551 | 31,659 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 5379 | 35,559 | 35,054 | 5,779 | 45,779 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `imm-tf_normale`

Prove usate (2): imm-tf_normale_01_gateway_20261105_183939, imm-tf_normale_02_gateway_20261105_183943

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 5381 | 0,688 | 0,675 | 0,167 | 0,886 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 5381 | 0,087 | 0,084 | 0,044 | 0,142 | esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 5381 | 0,393 | 0,379 | 0,076 | 0,507 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 5381 | 28,796 | 28,911 | 2,348 | 31,433 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 5263 | 52,844 | 52,791 | 2,395 | 56,152 | esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 5381 | 0,393 | 0,379 | 0,076 | 0,507 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 5381 | 0,034 | 0,032 | 0,006 | 0,043 | esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 5381 | 0,688 | 0,675 | 0,167 | 0,886 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 5263 | 0,396 | 0,382 | 0,077 | 0,483 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 5263 | 0,034 | 0,033 | 0,005 | 0,043 | esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 5263 | 0,624 | 0,617 | 0,095 | 0,751 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 5381 | 31,077 | 31,155 | 2,411 | 33,857 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 5263 | 55,005 | 54,926 | 2,443 | 58,516 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 5381 | 1,375 | 1,350 | 0,334 | 1,772 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 5381 | 0,786 | 0,758 | 0,152 | 1,014 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 5381 | 2,620 | 2,024 | 2,066 | 5,624 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 5381 | 32,446 | 32,476 | 2,564 | 35,932 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 5379 | 40,744 | 40,375 | 5,828 | 50,750 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `srt_normale`

Prove usate (0): nessuna

Prove escluse:
- srt_normale_01_gateway_20261105_184018: cattura incompleta: 0 FRAME abbinati su 2694 inviati dal PC (cattura partita tardi o fermata presto?)
- srt_normale_02_gateway_20261105_184019: cattura incompleta: 0 FRAME abbinati su 2693 inviati dal PC (cattura partita tardi o fermata presto?)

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

## Scenario `srt_perdita001`

Prove usate (0): nessuna

Prove escluse:
- srt_perdita001_01_gateway_20261105_184103: cattura incompleta: 0 FRAME abbinati su 2694 inviati dal PC (cattura partita tardi o fermata presto?)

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

## Scenario `srt_perdita01`

Prove usate (0): nessuna

Prove escluse:
- srt_perdita01_01_gateway_20261105_184058: cattura incompleta: 0 FRAME abbinati su 2696 inviati dal PC (cattura partita tardi o fermata presto?)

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

## Scenario `srt_perdita1`

Prove usate (0): nessuna

Prove escluse:
- srt_perdita1_01_gateway_20261105_184043: cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?)
- srt_perdita1_02_gateway_20261105_184044: cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?)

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

## Scenario `srt_ritardo10-perdita1`

Prove usate (0): nessuna

Prove escluse:
- srt_ritardo10-perdita1_01_gateway_20261105_184109: cattura incompleta: 0 FRAME abbinati su 2694 inviati dal PC (cattura partita tardi o fermata presto?)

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

## Scenario `srt_ritardo50j5`

Prove usate (0): nessuna

Prove escluse:
- srt_ritardo50j5_01_gateway_20261105_184037: cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?)
- srt_ritardo50j5_02_gateway_20261105_184039: cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?)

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

## Scenario `srt_solo-perdita1`

Prove usate (0): nessuna

Prove escluse:
- srt_solo-perdita1_01_gateway_20261105_184053: cattura incompleta: 0 FRAME abbinati su 2692 inviati dal PC (cattura partita tardi o fermata presto?)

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

## Scenario `vid-onnx-fluida_normale`

Prove usate (2): vid-onnx-fluida_normale_01_gateway_20261105_184012, vid-onnx-fluida_normale_02_gateway_20261105_184016

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 5383 | 0,637 | 0,629 | 0,091 | 0,788 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 5383 | 0,082 | 0,082 | 0,040 | 0,111 | esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 5383 | 0,445 | 0,416 | 0,331 | 0,514 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 5383 | 11,667 | 11,455 | 1,265 | 12,398 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 5265 | 15,520 | 15,347 | 0,986 | 16,494 | esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 5383 | 0,445 | 0,416 | 0,331 | 0,514 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 5383 | 0,035 | 0,032 | 0,007 | 0,043 | esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 5383 | 0,637 | 0,629 | 0,091 | 0,788 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 5265 | 0,428 | 0,399 | 0,326 | 0,499 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 5265 | 0,035 | 0,033 | 0,006 | 0,043 | esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 5265 | 0,620 | 0,614 | 0,091 | 0,763 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 5383 | 13,948 | 13,695 | 1,471 | 15,002 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 5265 | 17,734 | 17,520 | 1,201 | 18,922 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 5383 | 1,274 | 1,259 | 0,182 | 1,577 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 5383 | 0,891 | 0,832 | 0,663 | 1,028 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 5383 | 2,708 | 2,100 | 2,058 | 5,963 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 5383 | 15,354 | 14,931 | 1,779 | 17,998 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 5382 | 64,571 | 64,255 | 6,288 | 74,940 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `vid-onnx_normale`

Prove usate (2): vid-onnx_normale_01_gateway_20261105_184004, vid-onnx_normale_02_gateway_20261105_184008

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 5380 | 0,636 | 0,627 | 0,130 | 0,790 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 5380 | 0,088 | 0,083 | 0,072 | 0,117 | esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 5380 | 0,444 | 0,408 | 0,393 | 0,512 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 5380 | 11,792 | 11,495 | 1,152 | 14,610 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 5262 | 15,878 | 15,430 | 1,581 | 19,764 | esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 5380 | 0,444 | 0,408 | 0,393 | 0,512 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 5380 | 0,035 | 0,033 | 0,006 | 0,043 | esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 5380 | 0,636 | 0,627 | 0,130 | 0,790 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 5262 | 0,430 | 0,393 | 0,397 | 0,497 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 5262 | 0,035 | 0,033 | 0,006 | 0,043 | esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 5262 | 0,619 | 0,611 | 0,155 | 0,773 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 5380 | 14,076 | 13,741 | 1,420 | 17,234 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 5262 | 18,099 | 17,622 | 1,789 | 22,311 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 5380 | 1,272 | 1,254 | 0,260 | 1,580 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 5380 | 0,888 | 0,815 | 0,785 | 1,024 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 5380 | 2,678 | 2,004 | 2,119 | 6,189 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 5380 | 15,469 | 14,966 | 1,761 | 19,085 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 5377 | 24,059 | 23,730 | 6,125 | 34,035 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `vid-onnx_perdita001`

Prove usate (1): vid-onnx_perdita001_01_gateway_20261105_184102

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 2683 | 0,957 | 0,609 | 4,289 | 0,864 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 2683 | 59,274 | 59,013 | 4,076 | 63,951 | esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 2683 | 0,502 | 0,449 | 1,322 | 0,555 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 2683 | 11,643 | 11,422 | 1,858 | 12,302 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 2624 | 15,550 | 15,326 | 1,833 | 16,421 | esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 2683 | 0,502 | 0,449 | 1,322 | 0,555 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 2683 | 50,463 | 50,276 | 5,380 | 58,160 | esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 2683 | 0,957 | 0,609 | 4,289 | 0,864 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 2624 | 0,486 | 0,435 | 1,336 | 0,538 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 2624 | 51,418 | 51,264 | 4,960 | 58,568 | esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 2624 | 0,847 | 0,639 | 2,431 | 0,968 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 2683 | 124,297 | 123,094 | 11,597 | 133,650 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 2624 | 128,927 | 128,211 | 8,968 | 137,741 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 2683 | 1,915 | 1,218 | 8,579 | 1,727 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 2683 | 1,003 | 0,898 | 2,644 | 1,111 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 2683 | 3,417 | 2,371 | 3,461 | 9,090 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 2683 | 126,069 | 124,948 | 11,701 | 136,278 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 2643 | 133,476 | 132,329 | 10,098 | 147,085 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `vid-onnx_perdita01`

Prove usate (1): vid-onnx_perdita01_01_gateway_20261105_184056

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 2061 | 157,563 | 164,745 | 84,093 | 274,283 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 2061 | 56,910 | 55,522 | 13,511 | 62,726 | esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 2061 | 2,164 | 0,487 | 6,080 | 6,683 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 2061 | 13,331 | 11,649 | 5,475 | 23,846 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 2002 | 17,399 | 15,648 | 5,479 | 27,940 | esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 2061 | 2,164 | 0,487 | 6,080 | 6,683 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 2061 | 51,719 | 51,444 | 6,004 | 58,840 | esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 2061 | 157,563 | 164,745 | 84,093 | 274,283 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 2002 | 2,094 | 0,476 | 5,864 | 6,394 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 2002 | 52,636 | 52,349 | 8,299 | 59,378 | esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 2002 | 159,786 | 166,332 | 84,269 | 274,768 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 2061 | 441,416 | 455,893 | 166,958 | 672,905 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 2002 | 450,682 | 463,743 | 167,592 | 678,167 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 2061 | 315,127 | 329,490 | 168,186 | 548,567 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 2061 | 4,328 | 0,975 | 12,160 | 13,366 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 2061 | 3,469 | 2,429 | 3,499 | 9,685 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 2061 | 443,220 | 457,856 | 166,789 | 673,777 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 1887 | 451,920 | 464,619 | 170,558 | 687,084 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `vid-onnx_perdita1`

Prove usate (2): vid-onnx_perdita1_01_gateway_20261105_184040, vid-onnx_perdita1_02_gateway_20261105_184041

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 1321 | 484,894 | 385,850 | 296,732 | 987,548 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 1322 | 65,584 | 54,236 | 33,488 | 158,148 | esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 1321 | 2,823 | 0,478 | 10,764 | 7,188 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 1321 | 13,049 | 11,950 | 5,315 | 22,754 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 1203 | 16,696 | 16,059 | 2,480 | 20,547 | esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 1321 | 2,823 | 0,478 | 10,764 | 7,188 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 1321 | 52,889 | 50,937 | 20,947 | 59,109 | esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 1321 | 484,894 | 385,850 | 296,732 | 987,548 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 1203 | 2,335 | 0,464 | 9,601 | 5,737 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 1203 | 53,799 | 51,773 | 23,337 | 59,009 | esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 1203 | 509,545 | 411,947 | 295,500 | 995,828 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 1321 | 1106,893 | 904,112 | 592,220 | 2105,373 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 1203 | 1158,901 | 967,554 | 593,261 | 2144,276 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 1321 | 969,788 | 771,701 | 593,464 | 1975,096 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 1321 | 5,647 | 0,956 | 21,528 | 14,376 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 1321 | 3,117 | 2,369 | 2,501 | 7,420 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 1321 | 1108,517 | 907,088 | 592,095 | 2107,555 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 1275 | 1121,516 | 914,457 | 591,362 | 2120,093 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `vid-onnx_perdita1-leggero`

Prove usate (1): vid-onnx_perdita1-leggero_01_gateway_20261105_184110

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 1769 | 230,722 | 231,203 | 104,178 | 396,512 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 1769 | 61,332 | 53,622 | 29,157 | 151,171 | esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 1769 | 18,462 | 2,585 | 25,811 | 71,427 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 1769 | 20,743 | 20,847 | 11,651 | 41,807 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 1710 | 25,383 | 24,868 | 11,456 | 45,745 | esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 1769 | 18,462 | 2,585 | 25,811 | 71,427 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 1769 | 53,417 | 51,098 | 20,322 | 59,582 | esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 1769 | 230,722 | 231,203 | 104,178 | 396,512 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 1710 | 18,835 | 2,739 | 26,034 | 71,739 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 1710 | 53,148 | 51,450 | 18,587 | 58,704 | esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 1710 | 239,450 | 236,247 | 97,544 | 401,770 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 1769 | 633,860 | 639,774 | 225,487 | 1003,785 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 1710 | 656,275 | 654,028 | 212,755 | 1015,559 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 1769 | 461,444 | 462,407 | 208,357 | 793,024 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 1769 | 36,924 | 5,170 | 51,622 | 142,853 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 1769 | 3,631 | 2,746 | 2,846 | 9,012 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 1769 | 635,792 | 642,157 | 225,389 | 1006,226 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 1327 | 627,441 | 636,129 | 227,901 | 997,357 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `vid-onnx_ritardo10`

Prove usate (2): vid-onnx_ritardo10_01_gateway_20261105_184023, vid-onnx_ritardo10_02_gateway_20261105_184027

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 5386 | 0,651 | 0,631 | 0,265 | 0,839 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 5386 | 10,105 | 10,075 | 0,083 | 10,224 | esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 5386 | 0,444 | 0,407 | 0,390 | 0,531 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 5386 | 11,884 | 11,674 | 0,896 | 13,212 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 5268 | 16,046 | 15,723 | 1,115 | 18,019 | esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 5386 | 0,444 | 0,407 | 0,390 | 0,531 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 5386 | 10,079 | 10,083 | 0,016 | 10,098 | esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 5386 | 0,651 | 0,631 | 0,265 | 0,839 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 5268 | 0,428 | 0,391 | 0,392 | 0,517 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 5268 | 10,078 | 10,081 | 0,014 | 10,095 | esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 5268 | 0,613 | 0,597 | 0,183 | 0,761 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 5386 | 34,256 | 33,992 | 1,375 | 35,805 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 5268 | 38,313 | 37,955 | 1,415 | 40,506 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 5386 | 1,301 | 1,262 | 0,529 | 1,679 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 5386 | 0,888 | 0,814 | 0,780 | 1,062 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 5386 | 2,956 | 2,209 | 2,499 | 6,780 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 5386 | 35,791 | 35,332 | 1,850 | 38,863 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 5377 | 44,328 | 44,304 | 5,436 | 53,382 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `vid-onnx_ritardo10-perdita1`

Prove usate (1): vid-onnx_ritardo10-perdita1_01_gateway_20261105_184107

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 2648 | 32,815 | 28,774 | 24,499 | 78,056 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 2648 | 13,984 | 10,108 | 10,355 | 42,854 | esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 2648 | 0,897 | 0,450 | 2,928 | 0,591 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 2648 | 11,939 | 11,441 | 2,309 | 14,732 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 2589 | 15,898 | 15,349 | 2,282 | 18,952 | esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 2648 | 0,897 | 0,450 | 2,928 | 0,591 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 2648 | 10,561 | 10,082 | 5,009 | 10,099 | esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 2648 | 32,815 | 28,774 | 24,499 | 78,056 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 2589 | 0,891 | 0,440 | 2,955 | 0,578 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 2589 | 10,658 | 10,084 | 5,735 | 10,098 | esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 2589 | 33,227 | 29,757 | 24,593 | 78,500 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 2648 | 103,908 | 96,299 | 50,274 | 194,038 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 2589 | 108,764 | 101,525 | 50,659 | 199,809 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 2648 | 65,630 | 57,547 | 48,998 | 156,111 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 2648 | 1,793 | 0,900 | 5,856 | 1,181 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 2648 | 2,617 | 2,014 | 2,307 | 5,841 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 2648 | 105,285 | 97,628 | 50,254 | 195,063 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 2551 | 112,628 | 103,266 | 50,425 | 203,856 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `vid-onnx_ritardo50j5`

Prove usate (2): vid-onnx_ritardo50j5_01_gateway_20261105_184031, vid-onnx_ritardo50j5_02_gateway_20261105_184036

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 5389 | 0,842 | 0,622 | 3,874 | 0,815 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 5389 | 59,409 | 59,195 | 2,548 | 63,955 | esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 5389 | 0,461 | 0,422 | 0,714 | 0,550 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 5389 | 11,845 | 11,632 | 1,167 | 13,235 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 5271 | 15,883 | 15,618 | 1,105 | 17,815 | esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 5389 | 0,461 | 0,422 | 0,714 | 0,550 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 5389 | 50,330 | 50,217 | 4,595 | 58,212 | esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 5389 | 0,842 | 0,622 | 3,874 | 0,815 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 5271 | 0,435 | 0,406 | 0,342 | 0,536 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 5271 | 51,392 | 51,307 | 4,251 | 58,667 | esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 5271 | 0,684 | 0,647 | 0,184 | 0,971 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 5389 | 124,188 | 123,402 | 9,916 | 133,573 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 5271 | 128,932 | 128,760 | 5,258 | 137,838 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 5389 | 1,683 | 1,244 | 7,748 | 1,630 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 5389 | 0,922 | 0,843 | 1,428 | 1,101 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 5389 | 2,892 | 2,252 | 2,056 | 6,458 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 5389 | 125,691 | 124,855 | 10,026 | 135,272 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 5346 | 133,605 | 132,902 | 9,971 | 146,548 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `vid-onnx_solo-perdita1`

Prove usate (2): vid-onnx_solo-perdita1_01_gateway_20261105_184048, vid-onnx_solo-perdita1_02_gateway_20261105_184052

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 5368 | 1,675 | 1,121 | 7,744 | 1,973 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 5368 | 1,408 | 0,086 | 6,994 | 10,339 | esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 5368 | 0,425 | 0,406 | 0,389 | 0,516 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 5368 | 12,133 | 11,541 | 4,138 | 12,986 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 5250 | 16,137 | 15,489 | 4,281 | 17,501 | esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 5368 | 0,425 | 0,406 | 0,389 | 0,516 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 5368 | 0,105 | 0,037 | 0,866 | 0,048 | esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 5368 | 1,675 | 1,121 | 7,744 | 1,973 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 5250 | 0,411 | 0,391 | 0,394 | 0,502 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 5250 | 0,376 | 0,037 | 4,468 | 0,047 | esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 5250 | 1,673 | 1,107 | 7,817 | 1,966 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 5368 | 17,846 | 14,822 | 18,544 | 29,179 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 5250 | 22,094 | 18,731 | 19,294 | 35,085 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 5368 | 3,350 | 2,242 | 15,488 | 3,945 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 5368 | 0,851 | 0,812 | 0,779 | 1,031 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 5368 | 2,831 | 2,175 | 2,027 | 6,452 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 5368 | 19,314 | 16,164 | 18,567 | 30,670 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 5316 | 26,549 | 24,237 | 16,948 | 39,383 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `vid-tf_normale`

Prove usate (2): vid-tf_normale_01_gateway_20261105_183948, vid-tf_normale_02_gateway_20261105_183952

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t2  PC → gateway (eno1) | 5382 | 0,635 | 0,626 | 0,094 | 0,790 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| FRAME (video) | t2 → t3  dentro il gateway | 5382 | 0,091 | 0,091 | 0,061 | 0,148 | esatto: orologio del gateway (tcpdump) |
| FRAME (video) | t3 → t4  gateway (ens1) → server | 5382 | 0,422 | 0,402 | 0,194 | 0,557 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 5382 | 11,776 | 11,481 | 1,167 | 13,547 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 5262 | 33,263 | 32,918 | 1,784 | 36,358 | esatto: orologio del server |
| MANO (grafica) | t5 → t7  server → gateway (ens1) | 5382 | 0,422 | 0,402 | 0,194 | 0,557 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| MANO (grafica) | t7 → t9  dentro il gateway | 5382 | 0,035 | 0,032 | 0,006 | 0,043 | esatto: orologio del gateway (tcpdump) |
| MANO (grafica) | t9 → t11  gateway (eno1) → PC | 5382 | 0,635 | 0,626 | 0,094 | 0,790 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t8  server → gateway (ens1) | 5262 | 0,405 | 0,388 | 0,144 | 0,554 | stima: metà del giro gateway ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t8 → t10  dentro il gateway | 5262 | 0,035 | 0,033 | 0,008 | 0,048 | esatto: orologio del gateway (tcpdump) |
| GIUDIZIO (controllo) | t10 → t12  gateway (eno1) → PC | 5262 | 0,643 | 0,629 | 0,139 | 0,821 | stima: metà del giro PC ↔ gateway (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 5382 | 14,014 | 13,741 | 1,252 | 15,840 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 5262 | 35,485 | 35,152 | 1,842 | 38,580 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ gateway: (t11 − t1) − (t9 − t2) | 5382 | 1,270 | 1,252 | 0,189 | 1,581 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| FRAME + MANO | giro gateway ↔ server: (t7 − t3) − (t5 − t4) | 5382 | 0,843 | 0,805 | 0,388 | 1,114 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 5382 | 2,520 | 1,971 | 1,954 | 5,316 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 5382 | 15,326 | 14,954 | 1,626 | 17,941 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 5373 | 23,641 | 23,151 | 5,815 | 33,327 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |
