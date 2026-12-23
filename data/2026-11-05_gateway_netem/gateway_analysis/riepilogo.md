# Riepilogo delle prove (05/11/2026 18:41)

Prove del 20261105. Nel riepilogo degli scenari entrano solo le prove valide, con i frame di tutte le prove insieme. Mediana / 95° percentile, in ms.

## Scenari

| Misura | imm-tf_normale | vid-tf_normale | imm-onnx_normale | vid-onnx_normale | vid-onnx-fluida_normale | srt_normale | vid-onnx_ritardo10 | vid-onnx_ritardo50j5 | srt_ritardo50j5 | vid-onnx_perdita1 | srt_perdita1 | vid-onnx_solo-perdita1 | srt_solo-perdita1 | vid-onnx_perdita01 | srt_perdita01 | vid-onnx_perdita001 | srt_perdita001 | vid-onnx_ritardo10-perdita1 | srt_ritardo10-perdita1 | vid-onnx_perdita1-leggero |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| prove usate (valide su totali) | 2 (2 su 2) | 2 (2 su 2) | 2 (2 su 2) | 2 (2 su 2) | 2 (2 su 2) | 0 (0 su 2) | 2 (2 su 2) | 2 (2 su 2) | 0 (0 su 2) | 2 (2 su 2) | 0 (0 su 2) | 2 (2 su 2) | 0 (0 su 1) | 1 (1 su 1) | 0 (0 su 1) | 1 (1 su 1) | 0 (0 su 1) | 1 (1 su 1) | 0 (0 su 1) | 1 (1 su 1) |
| regole di rete (tc) | nessuna | nessuna | nessuna | nessuna | nessuna | — | netem dev ens1 parent 1:3 limit 100000 delay 10ms rate 10Gbit; netem dev eno1 parent 1:3 limit 100000 delay 10ms rate 10Gbit | netem dev ens1 parent 1:3 limit 100000 delay 50ms 5ms rate 10Gbit; netem dev eno1 parent 1:3 limit 100000 delay 50ms 5ms rate 10Gbit | — | netem dev ens1 parent 1:3 limit 100000 delay 50ms 5ms loss 1% rate 10Gbit; netem dev eno1 parent 1:3 limit 100000 delay 50ms 5ms loss 1% rate 10Gbit | — | netem dev ens1 parent 1:3 limit 100000 loss 1% rate 10Gbit; netem dev eno1 parent 1:3 limit 100000 loss 1% rate 10Gbit | — | netem dev ens1 parent 1:3 limit 100000 delay 50ms 5ms loss 0.1% rate 10Gbit; netem dev eno1 parent 1:3 limit 100000 delay 50ms 5ms loss 0.1% rate 10Gbit | — | netem dev ens1 parent 1:3 limit 100000 delay 50ms 5ms loss 0.01% rate 10Gbit; netem dev eno1 parent 1:3 limit 100000 delay 50ms 5ms loss 0.01% rate 10Gbit | — | netem dev ens1 parent 1:3 limit 100000 delay 10ms loss 1% rate 10Gbit; netem dev eno1 parent 1:3 limit 100000 delay 10ms loss 1% rate 10Gbit | — | netem dev ens1 parent 1:3 limit 100000 delay 50ms 5ms loss 1% rate 10Gbit; netem dev eno1 parent 1:3 limit 100000 delay 50ms 5ms loss 1% rate 10Gbit |
| frame usati (MANO / GIUDIZIO / ricevute) | 5381 / 5263 / 5381 | 5382 / 5262 / 5382 | 5381 / 5263 / 5381 | 5380 / 5262 / 5380 | 5383 / 5265 / 5383 | 0 / 0 / 0 | 5386 / 5268 / 5386 | 5389 / 5271 / 5389 | 0 / 0 / 0 | 1321 / 1203 / 1321 | 0 / 0 / 0 | 5368 / 5250 / 5368 | 0 / 0 / 0 | 2061 / 2002 / 2061 | 0 / 0 / 0 | 2683 / 2624 / 2683 | 0 / 0 / 0 | 2648 / 2589 / 2648 | 0 / 0 / 0 | 1769 / 1710 / 1769 |
| totale MANO (t11 − t1) | 31,16 / 33,86 | 13,74 / 15,84 | 25,35 / 30,05 | 13,74 / 17,23 | 13,70 / 15,00 | — | 33,99 / 35,80 | 123,40 / 133,57 | — | 904,11 / 2105,37 | — | 14,82 / 29,18 | — | 455,89 / 672,90 | — | 123,09 / 133,65 | — | 96,30 / 194,04 | — | 639,77 / 1003,78 |
| totale GIUDIZIO (t12 − t1) | 54,93 / 58,52 | 35,15 / 38,58 | 29,40 / 34,80 | 17,62 / 22,31 | 17,52 / 18,92 | — | 37,95 / 40,51 | 128,76 / 137,84 | — | 967,55 / 2144,28 | — | 18,73 / 35,09 | — | 463,74 / 678,17 | — | 128,21 / 137,74 | — | 101,53 / 199,81 | — | 654,03 / 1015,56 |
| rete lato paziente, andata + ritorno | 1,35 / 1,77 | 1,25 / 1,58 | 1,27 / 1,57 | 1,25 / 1,58 | 1,26 / 1,58 | — | 1,26 / 1,68 | 1,24 / 1,63 | — | 771,70 / 1975,10 | — | 2,24 / 3,94 | — | 329,49 / 548,57 | — | 1,22 / 1,73 | — | 57,55 / 156,11 | — | 462,41 / 793,02 |
| gateway, andata FRAME (t3 − t2) | 0,084 / 0,142 | 0,091 / 0,148 | 0,090 / 0,119 | 0,083 / 0,117 | 0,082 / 0,111 | — | 10,07 / 10,22 | 59,20 / 63,95 | — | 54,24 / 158,15 | — | 0,086 / 10,34 | — | 55,52 / 62,73 | — | 59,01 / 63,95 | — | 10,11 / 42,85 | — | 53,62 / 151,17 |
| rete lato server, andata + ritorno | 0,758 / 1,01 | 0,805 / 1,11 | 0,845 / 1,07 | 0,815 / 1,02 | 0,832 / 1,03 | — | 0,814 / 1,06 | 0,843 / 1,10 | — | 0,956 / 14,38 | — | 0,812 / 1,03 | — | 0,975 / 13,37 | — | 0,898 / 1,11 | — | 0,900 / 1,18 | — | 5,17 / 142,85 |
| server, MANO (t5 − t4) | 28,91 / 31,43 | 11,48 / 13,55 | 23,07 / 27,17 | 11,49 / 14,61 | 11,46 / 12,40 | — | 11,67 / 13,21 | 11,63 / 13,23 | — | 11,95 / 22,75 | — | 11,54 / 12,99 | — | 11,65 / 23,85 | — | 11,42 / 12,30 | — | 11,44 / 14,73 | — | 20,85 / 41,81 |
| server, GIUDIZIO (t6 − t4) | 52,79 / 56,15 | 32,92 / 36,36 | 27,19 / 31,82 | 15,43 / 19,76 | 15,35 / 16,49 | — | 15,72 / 18,02 | 15,62 / 17,82 | — | 16,06 / 20,55 | — | 15,49 / 17,50 | — | 15,65 / 27,94 | — | 15,33 / 16,42 | — | 15,35 / 18,95 | — | 24,87 / 45,74 |
| gateway, ritorno MANO (t9 − t7) | 0,032 / 0,043 | 0,032 / 0,043 | 0,032 / 0,043 | 0,033 / 0,043 | 0,032 / 0,043 | — | 10,08 / 10,10 | 50,22 / 58,21 | — | 50,94 / 59,11 | — | 0,037 / 0,048 | — | 51,44 / 58,84 | — | 50,28 / 58,16 | — | 10,08 / 10,10 | — | 51,10 / 59,58 |
| gateway, ritorno GIUDIZIO (t10 − t8) | 0,033 / 0,043 | 0,033 / 0,048 | 0,033 / 0,043 | 0,033 / 0,043 | 0,033 / 0,043 | — | 10,08 / 10,10 | 51,31 / 58,67 | — | 51,77 / 59,01 | — | 0,037 / 0,047 | — | 52,35 / 59,38 | — | 51,26 / 58,57 | — | 10,08 / 10,10 | — | 51,45 / 58,70 |
| PC ↔ visore, andata + ritorno | 2,02 / 5,62 | 1,97 / 5,32 | 2,02 / 6,04 | 2,00 / 6,19 | 2,10 / 5,96 | — | 2,21 / 6,78 | 2,25 / 6,46 | — | 2,37 / 7,42 | — | 2,17 / 6,45 | — | 2,43 / 9,69 | — | 2,37 / 9,09 | — | 2,01 / 5,84 | — | 2,75 / 9,01 |
| t1 → mano nel visore (stima) | 32,48 / 35,93 | 14,95 / 17,94 | 26,59 / 31,66 | 14,97 / 19,09 | 14,93 / 18,00 | — | 35,33 / 38,86 | 124,86 / 135,27 | — | 907,09 / 2107,55 | — | 16,16 / 30,67 | — | 457,86 / 673,78 | — | 124,95 / 136,28 | — | 97,63 / 195,06 | — | 642,16 / 1006,23 |
| t1 → mano applicata nel visore (stima) | 40,38 / 50,75 | 23,15 / 33,33 | 35,05 / 45,78 | 23,73 / 34,03 | 64,25 / 74,94 | — | 44,30 / 53,38 | 132,90 / 146,55 | — | 914,46 / 2120,09 | — | 24,24 / 39,38 | — | 464,62 / 687,08 | — | 132,33 / 147,09 | — | 103,27 / 203,86 | — | 636,13 / 997,36 |

## Jitter

Quanto cambia ogni tempo da un frame al successivo: |differenza| tra due frame consecutivi (per il GIUDIZIO tra due GIUDIZI consecutivi), media / 95° percentile, in ms. Nei tratti in un solo verso lo scarto costante tra gli orologi si cancella, quindi valgono anche senza sincronizzazione; una correzione dell'orologio durante la prova (NTP, chrony) però ci entra, e un salto alza la media più del p95. I jitter dei tratti non si sommano: il totale va letto a parte.

| Jitter | imm-tf_normale | vid-tf_normale | imm-onnx_normale | vid-onnx_normale | vid-onnx-fluida_normale | srt_normale | vid-onnx_ritardo10 | vid-onnx_ritardo50j5 | srt_ritardo50j5 | vid-onnx_perdita1 | srt_perdita1 | vid-onnx_solo-perdita1 | srt_solo-perdita1 | vid-onnx_perdita01 | srt_perdita01 | vid-onnx_perdita001 | srt_perdita001 | vid-onnx_ritardo10-perdita1 | srt_ritardo10-perdita1 | vid-onnx_perdita1-leggero |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| verso il server: PC → gateway (t2 − t1) | 0,096 / 0,243 | 0,097 / 0,252 | 0,095 / 0,243 | 0,106 / 0,259 | 0,105 / 0,261 | — | 0,126 / 0,318 | 0,259 / 0,285 | — | 133,16 / 221,72 | — | 0,994 / 2,12 | — | 33,49 / 79,95 | — | 0,195 / 0,213 | — | 12,86 / 41,82 | — | 35,71 / 88,77 |
| gateway, andata FRAME (t3 − t2) | 0,030 / 0,080 | 0,040 / 0,098 | 0,029 / 0,076 | 0,031 / 0,068 | 0,022 / 0,063 | — | 0,051 / 0,155 | 2,86 / 7,21 | — | 27,32 / 116,94 | — | 2,56 / 16,23 | — | 7,98 / 15,10 | — | 3,14 / 7,45 | — | 7,16 / 36,11 | — | 18,56 / 109,44 |
| verso il server: gateway → server (t4 − t3) | 0,104 / 0,469 | 0,168 / 0,426 | 0,241 / 0,371 | 0,235 / 0,329 | 0,221 / 0,331 | — | 0,228 / 0,354 | 0,249 / 0,371 | — | 9,08 / 47,64 | — | 0,220 / 0,390 | — | 6,01 / 29,64 | — | 0,286 / 0,368 | — | 1,89 / 14,12 | — | 55,93 / 160,89 |
| server, MANO (t5 − t4) | 1,23 / 3,02 | 0,593 / 1,65 | 0,888 / 4,17 | 0,578 / 2,37 | 0,493 / 1,32 | — | 0,531 / 1,80 | 0,620 / 2,21 | — | 2,17 / 12,57 | — | 0,932 / 3,66 | — | 2,79 / 12,50 | — | 0,565 / 1,29 | — | 1,16 / 6,93 | — | 10,56 / 24,48 |
| verso il paziente: server → gateway (t7 − t5) | 0,022 / 0,072 | 0,020 / 0,060 | 0,019 / 0,058 | 0,020 / 0,063 | 0,020 / 0,064 | — | 0,020 / 0,065 | 0,023 / 0,071 | — | 0,023 / 0,064 | — | 0,020 / 0,062 | — | 0,024 / 0,074 | — | 0,023 / 0,067 | — | 0,025 / 0,077 | — | 0,024 / 0,070 |
| gateway, ritorno MANO (t9 − t7) | 0,003 / 0,015 | 0,003 / 0,014 | 0,003 / 0,014 | 0,003 / 0,013 | 0,004 / 0,013 | — | 0,015 / 0,041 | 5,19 / 12,58 | — | 8,85 / 13,37 | — | 0,133 / 0,018 | — | 5,05 / 11,85 | — | 5,35 / 12,69 | — | 0,982 / 0,055 | — | 9,09 / 13,71 |
| verso il paziente: gateway → PC (t11 − t9) | 0,219 / 0,531 | 0,130 / 0,337 | 0,135 / 0,346 | 0,138 / 0,339 | 0,127 / 0,318 | — | 0,196 / 0,527 | 0,165 / 0,441 | — | 3,61 / 0,597 | — | 0,162 / 0,366 | — | 0,885 / 1,39 | — | 0,595 / 0,800 | — | 1,23 / 6,73 | — | 5,60 / 20,45 |
| totale MANO (t11 − t1) | 1,32 / 3,23 | 0,660 / 1,76 | 1,04 / 4,86 | 0,777 / 2,98 | 0,665 / 1,94 | — | 0,732 / 2,52 | 6,27 / 15,48 | — | 134,32 / 244,77 | — | 3,65 / 18,47 | — | 35,33 / 83,92 | — | 6,55 / 15,85 | — | 15,53 / 45,74 | — | 51,81 / 194,44 |
| totale GIUDIZIO (t12 − t1) | 1,44 / 3,55 | 1,13 / 2,93 | 1,15 / 5,08 | 0,899 / 3,54 | 0,734 / 2,34 | — | 0,827 / 2,89 | 5,96 / 14,47 | — | 146,00 / 293,37 | — | 4,34 / 21,98 | — | 40,75 / 94,06 | — | 6,25 / 14,71 | — | 16,65 / 50,33 | — | 70,21 / 213,13 |

## Prove

| Prova | Scenario | Vale | Frame inviati | Persi (paziente / server) | Totale MANO, mediana (ms) | Motivo |
|---|---|---|---|---|---|---|
| imm-tf_normale_01 | imm-tf_normale | sì | 2691 | 0 / 0 | 31,16 | — |
| imm-tf_normale_02 | imm-tf_normale | sì | 2690 | 0 / 0 | 31,16 | — |
| vid-tf_normale_01 | vid-tf_normale | sì | 2690 | 0 / 0 | 13,74 | — |
| vid-tf_normale_02 | vid-tf_normale | sì | 2692 | 0 / 0 | 13,73 | — |
| imm-onnx_normale_01 | imm-onnx_normale | sì | 2691 | 0 / 0 | 25,41 | — |
| imm-onnx_normale_02 | imm-onnx_normale | sì | 2690 | 0 / 0 | 25,29 | — |
| vid-onnx_normale_01 | vid-onnx_normale | sì | 2690 | 0 / 0 | 13,76 | — |
| vid-onnx_normale_02 | vid-onnx_normale | sì | 2690 | 0 / 0 | 13,72 | — |
| vid-onnx-fluida_normale_01 | vid-onnx-fluida_normale | sì | 2692 | 0 / 0 | 13,65 | — |
| vid-onnx-fluida_normale_02 | vid-onnx-fluida_normale | sì | 2691 | 0 / 0 | 13,74 | — |
| srt_normale_01 | srt_normale | no | 2694 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2694 inviati dal PC (cattura partita tardi o fermata presto?) |
| srt_normale_02 | srt_normale | no | 2693 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2693 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_ritardo10_01 | vid-onnx_ritardo10 | sì | 2692 | 0 / 0 | 34,00 | — |
| vid-onnx_ritardo10_02 | vid-onnx_ritardo10 | sì | 2694 | 0 / 0 | 33,99 | — |
| vid-onnx_ritardo50j5_01 | vid-onnx_ritardo50j5 | sì | 2695 | 0 / 0 | 123,30 | — |
| vid-onnx_ritardo50j5_02 | vid-onnx_ritardo50j5 | sì | 2694 | 0 / 0 | 123,44 | — |
| srt_ritardo50j5_01 | srt_ritardo50j5 | no | 2701 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?) |
| srt_ritardo50j5_02 | srt_ritardo50j5 | no | 2701 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_perdita1_01 | vid-onnx_perdita1 | sì | 685 | 0 / 0 | 1617,06 | — |
| vid-onnx_perdita1_02 | vid-onnx_perdita1 | sì | 638 | 0 / 0 | 651,51 | — |
| srt_perdita1_01 | srt_perdita1 | no | 2700 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?) |
| srt_perdita1_02 | srt_perdita1 | no | 2701 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_solo-perdita1_01 | vid-onnx_solo-perdita1 | sì | 2681 | 0 / 0 | 14,86 | — |
| vid-onnx_solo-perdita1_02 | vid-onnx_solo-perdita1 | sì | 2687 | 0 / 0 | 14,80 | — |
| srt_solo-perdita1_01 | srt_solo-perdita1 | no | 2692 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2692 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_perdita01_01 | vid-onnx_perdita01 | sì | 2061 | 0 / 0 | 455,89 | — |
| srt_perdita01_01 | srt_perdita01 | no | 2696 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2696 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_perdita001_01 | vid-onnx_perdita001 | sì | 2683 | 0 / 0 | 123,09 | — |
| srt_perdita001_01 | srt_perdita001 | no | 2694 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2694 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_ritardo10-perdita1_01 | vid-onnx_ritardo10-perdita1 | sì | 2648 | 0 / 0 | 96,30 | — |
| srt_ritardo10-perdita1_01 | srt_ritardo10-perdita1 | no | 2694 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2694 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_perdita1-leggero_01 | vid-onnx_perdita1-leggero | sì | 1769 | 0 / 0 | 639,77 | — |

## Da controllare

- srt_normale_01: esclusa (cattura incompleta: 0 FRAME abbinati su 2694 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_normale_02: esclusa (cattura incompleta: 0 FRAME abbinati su 2693 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_ritardo50j5_01: esclusa (cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_ritardo50j5_02: esclusa (cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_perdita1_01: esclusa (cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_perdita1_02: esclusa (cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_solo-perdita1_01: esclusa (cattura incompleta: 0 FRAME abbinati su 2692 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_perdita01_01: esclusa (cattura incompleta: 0 FRAME abbinati su 2696 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_perdita001_01: esclusa (cattura incompleta: 0 FRAME abbinati su 2694 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_ritardo10-perdita1_01: esclusa (cattura incompleta: 0 FRAME abbinati su 2694 inviati dal PC (cattura partita tardi o fermata presto?))
