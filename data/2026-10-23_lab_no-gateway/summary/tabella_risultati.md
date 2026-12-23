# Tabella dei risultati

Dalle sole cartelle del PC paziente del 20261023 (senza le catture del gateway: niente t2, t3, t7-t10), 23/10/2026 17:34.

- **esatto**: inizio e fine li segna lo stesso orologio, quindi non serve sincronizzare niente;
- **stima**: tratto in un solo verso tra due macchine. Vale metà del giro di andata e ritorno di quel
  tratto (si suppone andata = ritorno). Il FRAME porta un'immagine intera, il ritorno pochi byte:
  l'andata vera è un po' più lunga della stima, il ritorno un po' più corto;
- deviazione standard campionaria (n − 1); p95 = 95° percentile.

## Scenario `catena`

Prove usate (1): catena_01_paziente_20261023_170737

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t4  PC → server | 1733 | 0,981 | 0,907 | 0,385 | 1,405 | stima: metà del giro PC ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 1733 | 22,018 | 23,382 | 3,543 | 24,457 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 1673 | 40,466 | 41,373 | 3,487 | 43,620 | esatto: orologio del server |
| MANO (grafica) | t5 → t11  server → PC | 1733 | 0,981 | 0,907 | 0,385 | 1,405 | stima: metà del giro PC ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t12  server → PC | 1673 | 0,932 | 0,916 | 0,209 | 1,181 | stima: metà del giro PC ↔ server (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 1733 | 23,980 | 25,227 | 3,700 | 26,963 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 1673 | 42,330 | 43,286 | 3,594 | 45,594 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ server: (t11 − t1) − (t5 − t4) | 1733 | 1,962 | 1,813 | 0,770 | 2,810 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 1733 | 3,652 | 2,840 | 2,407 | 8,274 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 1733 | 25,945 | 26,864 | 3,930 | 30,429 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 1729 | 78,104 | 77,091 | 9,090 | 94,660 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `prima_sincro`

Prove usate (1): prima_sincro_02_paziente_20261023_163514

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t4  PC → server | 1801 | 0,764 | 0,741 | 0,162 | 1,027 | stima: metà del giro PC ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 1801 | 13,598 | 13,572 | 0,351 | 13,988 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 1742 | 31,207 | 31,085 | 1,011 | 32,250 | esatto: orologio del server |
| MANO (grafica) | t5 → t11  server → PC | 1801 | 0,764 | 0,741 | 0,162 | 1,027 | stima: metà del giro PC ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t12  server → PC | 1742 | 0,758 | 0,735 | 0,163 | 1,049 | stima: metà del giro PC ↔ server (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 1801 | 15,125 | 15,076 | 0,482 | 15,837 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 1742 | 32,723 | 32,587 | 1,036 | 33,878 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ server: (t11 − t1) − (t5 − t4) | 1801 | 1,527 | 1,481 | 0,325 | 2,054 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 0 | — | — | — | — | non misurato; esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 0 | — | — | — | — | non misurato; stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 0 | — | — | — | — | non misurato; stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `sincro_diretta`

Prove usate (3): sincro_diretta_01_paziente_20261023_172325, sincro_diretta_02_paziente_20261023_172554, sincro_diretta_03_paziente_20261023_172814

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t4  PC → server | 10417 | 1,005 | 0,945 | 0,323 | 1,337 | stima: metà del giro PC ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 10417 | 22,396 | 22,986 | 2,373 | 23,726 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 10234 | 40,168 | 40,652 | 2,366 | 41,871 | esatto: orologio del server |
| MANO (grafica) | t5 → t11  server → PC | 10417 | 1,005 | 0,945 | 0,323 | 1,337 | stima: metà del giro PC ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t12  server → PC | 10234 | 0,956 | 0,933 | 0,227 | 1,212 | stima: metà del giro PC ↔ server (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 10417 | 24,405 | 24,893 | 2,481 | 26,022 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 10234 | 42,080 | 42,547 | 2,447 | 43,927 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ server: (t11 − t1) − (t5 − t4) | 10417 | 2,010 | 1,891 | 0,646 | 2,674 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 10417 | 3,652 | 2,768 | 2,598 | 8,647 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 10417 | 26,393 | 26,527 | 2,801 | 30,144 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 10397 | 34,568 | 34,082 | 6,423 | 45,597 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `sincro_fluida`

Prove usate (3): sincro_fluida_01_paziente_20261023_171417, sincro_fluida_02_paziente_20261023_171725, sincro_fluida_03_paziente_20261023_172003

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t4  PC → server | 10417 | 1,003 | 0,939 | 0,330 | 1,394 | stima: metà del giro PC ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 10417 | 22,214 | 22,926 | 2,589 | 23,670 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 10237 | 39,950 | 40,554 | 2,612 | 41,747 | esatto: orologio del server |
| MANO (grafica) | t5 → t11  server → PC | 10417 | 1,003 | 0,939 | 0,330 | 1,394 | stima: metà del giro PC ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t12  server → PC | 10237 | 0,952 | 0,930 | 0,200 | 1,201 | stima: metà del giro PC ↔ server (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 10417 | 24,220 | 24,824 | 2,689 | 26,051 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 10237 | 41,855 | 42,449 | 2,681 | 43,807 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ server: (t11 − t1) − (t5 − t4) | 10417 | 2,007 | 1,878 | 0,659 | 2,787 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 10417 | 3,628 | 2,801 | 2,443 | 8,354 | esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 10417 | 26,184 | 26,466 | 3,000 | 29,970 | stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 10412 | 78,448 | 77,188 | 8,656 | 94,884 | stima: come sopra + attesa nel visore; senza il disegno sullo schermo |

## Scenario `webcam`

Prove usate (1): webcam_02_paziente_20261023_170059

Prove escluse:
- webcam_01_paziente_20261023_165754: prova finita prima del tempo (motivo: interrotta)

| Pacchetto | Tratta | Numero di campioni | Media (ms) | Mediana (ms) | Deviazione standard (ms) | p95 (ms) | Note |
|---|---|---|---|---|---|---|---|
| FRAME (video) | t1 → t4  PC → server | 1732 | 1,001 | 0,971 | 0,231 | 1,296 | stima: metà del giro PC ↔ server (andata = ritorno) |
| server | t4 → t5  posa + scena: MANO pronta | 1732 | 23,003 | 22,984 | 0,394 | 23,665 | esatto: orologio del server |
| server | t4 → t6  posa + valutazione: GIUDIZIO pronto | 1673 | 40,683 | 40,650 | 0,639 | 41,743 | esatto: orologio del server |
| MANO (grafica) | t5 → t11  server → PC | 1732 | 1,001 | 0,971 | 0,231 | 1,296 | stima: metà del giro PC ↔ server (andata = ritorno) |
| GIUDIZIO (controllo) | t6 → t12  server → PC | 1673 | 0,975 | 0,960 | 0,164 | 1,251 | stima: metà del giro PC ↔ server (andata = ritorno) |
| MANO (grafica) | t1 → t11  totale: immagine → mano | 1732 | 25,005 | 24,951 | 0,605 | 25,878 | esatto: orologio del PC paziente |
| GIUDIZIO (controllo) | t1 → t12  totale: immagine → giudizio | 1673 | 42,634 | 42,600 | 0,748 | 43,902 | esatto: orologio del PC paziente |
| FRAME + MANO | giro PC ↔ server: (t11 − t1) − (t5 − t4) | 1732 | 2,002 | 1,942 | 0,463 | 2,591 | esatto: andata + ritorno, da due tempi presi ognuno con un solo orologio |
| MANO → visore | giro PC ↔ visore (ricevuta) | 0 | — | — | — | — | non misurato; esatto: orologio del PC, tolto il tempo dentro il visore |
| MANO → visore | t1 → mano arrivata nel visore | 0 | — | — | — | — | non misurato; stima: (inoltro − t1) + metà del giro PC ↔ visore |
| MANO → visore | t1 → mano applicata nel visore | 0 | — | — | — | — | non misurato; stima: come sopra + attesa nel visore; senza il disegno sullo schermo |
