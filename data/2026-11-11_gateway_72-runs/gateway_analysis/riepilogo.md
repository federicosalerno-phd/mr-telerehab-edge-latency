# Riepilogo delle prove (11/11/2026 18:32)

Prove del 20261111. Nel riepilogo degli scenari entrano solo le prove valide, con i frame di tutte le prove insieme. Mediana / 95° percentile, in ms.

## Scenari

| Misura | vid-onnx_normale | srt_normale | vid-onnx_p02-r5 | srt_p02-r5 | vid-onnx_p03-r10 | srt_p03-r10 | vid-onnx_p04-r25 | srt_p04-r25 | vid-onnx_p05-r50 | srt_p05-r50 | vid-onnx_p06-r25j5 | srt_p06-r25j5 | vid-onnx_p07-r25j10 | srt_p07-r25j10 | vid-onnx_p08-r25j20 | srt_p08-r25j20 | vid-onnx_p18-r25j10p1 | srt_p18-r25j10p1 | vid-onnx_p09-r25p01 | srt_p09-r25p01 | vid-onnx_p10-r25p05 | srt_p10-r25p05 | vid-onnx_p11-r25p1 | srt_p11-r25p1 | vid-onnx_p12-r25p2 | srt_p12-r25p2 | vid-onnx_p13-r25ge1 | srt_p13-r25ge1 | vid-onnx_p14-r25ge2 | srt_p14-r25ge2 | vid-onnx_p15-r25b20 | srt_p15-r25b20 | vid-onnx_p16-r25b10 | srt_p16-r25b10 | vid-onnx_p17-r25b8 | srt_p17-r25b8 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| prove usate (valide su totali) | 2 (2 su 2) | 0 (0 su 2) | 2 (2 su 2) | 0 (0 su 2) | 2 (2 su 2) | 0 (0 su 2) | 2 (2 su 2) | 0 (0 su 2) | 2 (2 su 2) | 0 (0 su 2) | 2 (2 su 2) | 0 (0 su 2) | 2 (2 su 2) | 0 (0 su 2) | 2 (2 su 2) | 0 (0 su 2) | 2 (2 su 2) | 0 (0 su 2) | 2 (2 su 2) | 0 (0 su 2) | 2 (2 su 2) | 0 (0 su 2) | 2 (2 su 2) | 0 (0 su 2) | 2 (2 su 2) | 0 (0 su 2) | 2 (2 su 2) | 0 (0 su 2) | 0 (0 su 2) | 0 (0 su 2) | 2 (2 su 2) | 0 (0 su 2) | 2 (2 su 2) | 0 (0 su 2) | 2 (2 su 2) | 0 (0 su 2) |
| regole di rete (tc) | nessuna | — | netem dev ens1 parent 1:3 limit 100000 delay 5ms rate 10Gbit; netem dev eno1 parent 1:3 limit 100000 delay 5ms rate 10Gbit | — | netem dev ens1 parent 1:3 limit 100000 delay 10ms rate 10Gbit; netem dev eno1 parent 1:3 limit 100000 delay 10ms rate 10Gbit | — | netem dev ens1 parent 1:3 limit 100000 delay 25ms rate 10Gbit; netem dev eno1 parent 1:3 limit 100000 delay 25ms rate 10Gbit | — | netem dev ens1 parent 1:3 limit 100000 delay 50ms rate 10Gbit; netem dev eno1 parent 1:3 limit 100000 delay 50ms rate 10Gbit | — | netem dev ens1 parent 1:3 limit 100000 delay 25ms 5ms rate 10Gbit; netem dev eno1 parent 1:3 limit 100000 delay 25ms 5ms rate 10Gbit | — | netem dev ens1 parent 1:3 limit 100000 delay 25ms 10ms rate 10Gbit; netem dev eno1 parent 1:3 limit 100000 delay 25ms 10ms rate 10Gbit | — | netem dev ens1 parent 1:3 limit 100000 delay 25ms 20ms rate 10Gbit; netem dev eno1 parent 1:3 limit 100000 delay 25ms 20ms rate 10Gbit | — | netem dev ens1 parent 1:3 limit 100000 delay 25ms 10ms loss 1% rate 10Gbit; netem dev eno1 parent 1:3 limit 100000 delay 25ms 10ms loss 1% rate 10Gbit | — | netem dev ens1 parent 1:3 limit 100000 delay 25ms loss 0.1% rate 10Gbit; netem dev eno1 parent 1:3 limit 100000 delay 25ms loss 0.1% rate 10Gbit | — | netem dev ens1 parent 1:3 limit 100000 delay 25ms loss 0.5% rate 10Gbit; netem dev eno1 parent 1:3 limit 100000 delay 25ms loss 0.5% rate 10Gbit | — | netem dev ens1 parent 1:3 limit 100000 delay 25ms loss 1% rate 10Gbit; netem dev eno1 parent 1:3 limit 100000 delay 25ms loss 1% rate 10Gbit | — | netem dev ens1 parent 1:3 limit 100000 delay 25ms loss 2% rate 10Gbit; netem dev eno1 parent 1:3 limit 100000 delay 25ms loss 2% rate 10Gbit | — | netem dev ens1 parent 1:3 limit 100000 delay 25ms loss gemodel p 1% r 30% 1-h 70% 1-k 0.1% rate 10Gbit; netem dev eno1 parent 1:3 limit 100000 delay 25ms loss gemodel p 1% r 30% 1-h 70% 1-k 0.1% rate 10Gbit | — | — | — | netem dev ens1 parent 1:3 limit 283 delay 25ms rate 20Mbit; netem dev eno1 parent 1:3 limit 283 delay 25ms rate 20Mbit | — | netem dev ens1 parent 1:3 limit 142 delay 25ms rate 10Mbit; netem dev eno1 parent 1:3 limit 142 delay 25ms rate 10Mbit | — | netem dev ens1 parent 1:3 limit 113 delay 25ms rate 8Mbit; netem dev eno1 parent 1:3 limit 113 delay 25ms rate 8Mbit | — |
| frame usati (MANO / GIUDIZIO / ricevute) | 5384 / 5266 / 5384 | 0 / 0 / 0 | 5382 / 5264 / 5382 | 0 / 0 / 0 | 5386 / 5268 / 5386 | 0 / 0 / 0 | 5388 / 5270 / 5388 | 0 / 0 / 0 | 5387 / 5269 / 5387 | 0 / 0 / 0 | 5388 / 5270 / 5388 | 0 / 0 / 0 | 5388 / 5270 / 5388 | 0 / 0 / 0 | 5382 / 5264 / 5382 | 0 / 0 / 0 | 1665 / 1547 / 1665 | 0 / 0 / 0 | 5247 / 5129 / 5247 | 0 / 0 / 0 | 2781 / 2663 / 2781 | 0 / 0 / 0 | 2160 / 2042 / 2160 | 0 / 0 / 0 | 1758 / 1640 / 1758 | 0 / 0 / 0 | 2026 / 1908 / 2026 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 5387 / 5269 / 5387 | 0 / 0 / 0 | 5389 / 5271 / 5389 | 0 / 0 / 0 | 5339 / 5221 / 5339 | 0 / 0 / 0 |
| totale MANO (t11 − t1) | 14,02 / 15,09 | — | 24,16 / 25,25 | — | 34,17 / 35,25 | — | 64,25 / 65,38 | — | 114,12 / 115,19 | — | 74,06 / 83,52 | — | 89,00 / 116,14 | — | 134,39 / 173,12 | — | 514,38 / 864,39 | — | 64,73 / 437,91 | — | 281,41 / 599,92 | — | 501,37 / 1034,00 | — | 472,19 / 662,88 | — | 432,75 / 815,14 | — | — | — | 76,79 / 78,15 | — | 90,61 / 92,61 | — | 98,29 / 611,12 | — |
| totale GIUDIZIO (t12 − t1) | 17,94 / 19,03 | — | 28,08 / 29,26 | — | 38,05 / 39,24 | — | 68,10 / 69,27 | — | 118,02 / 119,20 | — | 79,22 / 87,81 | — | 94,83 / 121,67 | — | 140,23 / 179,86 | — | 538,82 / 875,42 | — | 68,56 / 447,67 | — | 288,85 / 608,54 | — | 528,57 / 1046,99 | — | 486,26 / 677,52 | — | 443,62 / 832,13 | — | — | — | 80,54 / 81,93 | — | 94,10 / 96,20 | — | 101,54 / 616,50 | — |
| rete lato paziente, andata + ritorno | 1,28 / 1,58 | — | 1,29 / 1,55 | — | 1,29 / 1,67 | — | 1,37 / 1,81 | — | 1,29 / 1,62 | — | 1,31 / 1,67 | — | 1,33 / 1,80 | — | 1,43 / 2,07 | — | 425,24 / 774,32 | — | 1,50 / 373,13 | — | 212,96 / 524,60 | — | 421,33 / 967,91 | — | 393,49 / 571,49 | — | 357,37 / 713,06 | — | — | — | 1,07 / 1,33 | — | 1,26 / 1,58 | — | 1,36 / 492,17 | — |
| gateway, andata FRAME (t3 − t2) | 0,082 / 0,116 | — | 5,14 / 5,21 | — | 10,09 / 10,18 | — | 25,12 / 25,21 | — | 50,08 / 50,20 | — | 34,61 / 39,03 | — | 43,95 / 53,55 | — | 63,20 / 82,11 | — | 36,15 / 87,65 | — | 25,12 / 25,23 | — | 25,10 / 75,82 | — | 25,10 / 76,67 | — | 25,11 / 98,22 | — | 25,11 / 92,56 | — | — | — | 37,58 / 38,59 | — | 51,15 / 52,67 | — | 58,02 / 144,35 | — |
| rete lato server, andata + ritorno | 0,824 / 1,02 | — | 0,822 / 1,02 | — | 0,826 / 1,04 | — | 0,820 / 1,03 | — | 0,819 / 1,04 | — | 0,872 / 1,09 | — | 0,900 / 22,00 | — | 1,09 / 44,29 | — | 0,981 / 35,27 | — | 0,852 / 1,17 | — | 0,900 / 1,20 | — | 0,919 / 1,29 | — | 0,906 / 52,10 | — | 0,921 / 1,73 | — | — | — | 0,765 / 0,865 | — | 0,750 / 0,867 | — | 0,752 / 0,918 | — |
| server, MANO (t5 − t4) | 11,77 / 12,63 | — | 11,80 / 12,78 | — | 11,83 / 12,74 | — | 11,82 / 12,68 | — | 11,81 / 12,68 | — | 11,83 / 12,72 | — | 11,91 / 23,75 | — | 12,30 / 26,67 | — | 12,16 / 15,99 | — | 11,83 / 20,08 | — | 12,00 / 15,83 | — | 12,09 / 14,39 | — | 12,09 / 14,49 | — | 12,07 / 15,62 | — | — | — | 11,85 / 12,68 | — | 11,86 / 12,71 | — | 11,94 / 12,98 | — |
| server, GIUDIZIO (t6 − t4) | 15,76 / 16,74 | — | 15,77 / 16,84 | — | 15,80 / 16,83 | — | 15,82 / 16,85 | — | 15,81 / 16,82 | — | 15,81 / 16,86 | — | 15,96 / 27,63 | — | 17,48 / 31,07 | — | 16,28 / 19,76 | — | 15,87 / 23,39 | — | 16,09 / 19,71 | — | 16,19 / 18,45 | — | 16,21 / 19,41 | — | 16,15 / 19,57 | — | — | — | 15,84 / 16,79 | — | 15,90 / 16,90 | — | 15,97 / 17,24 | — |
| gateway, ritorno MANO (t9 − t7) | 0,032 / 0,043 | — | 5,08 / 5,09 | — | 10,08 / 10,09 | — | 25,08 / 25,09 | — | 50,08 / 50,09 | — | 25,21 / 33,00 | — | 29,18 / 43,23 | — | 41,59 / 65,11 | — | 28,03 / 43,86 | — | 25,08 / 25,10 | — | 25,08 / 25,09 | — | 25,08 / 25,09 | — | 25,08 / 25,10 | — | 25,08 / 25,10 | — | — | — | 25,34 / 25,36 | — | 25,60 / 25,64 | — | 25,73 / 25,77 | — |
| gateway, ritorno GIUDIZIO (t10 − t8) | 0,033 / 0,043 | — | 5,08 / 5,09 | — | 10,08 / 10,09 | — | 25,07 / 25,09 | — | 50,07 / 50,09 | — | 26,27 / 33,43 | — | 31,01 / 44,34 | — | 43,23 / 66,85 | — | 30,57 / 43,41 | — | 25,08 / 25,09 | — | 25,08 / 25,09 | — | 25,08 / 25,09 | — | 25,08 / 25,09 | — | 25,08 / 25,10 | — | — | — | 25,12 / 25,14 | — | 25,15 / 25,17 | — | 25,16 / 25,20 | — |
| PC ↔ visore, andata + ritorno | 2,19 / 5,90 | — | 2,11 / 6,54 | — | 2,36 / 7,59 | — | 2,74 / 10,96 | — | 2,54 / 8,71 | — | 2,57 / 7,61 | — | 2,55 / 6,99 | — | 2,61 / 8,31 | — | 2,97 / 10,63 | — | 2,81 / 9,06 | — | 2,66 / 8,77 | — | 2,68 / 7,88 | — | 2,62 / 8,02 | — | 2,70 / 8,97 | — | — | — | 2,49 / 8,57 | — | 2,51 / 7,09 | — | 2,88 / 9,09 | — |
| t1 → mano nel visore (stima) | 15,27 / 17,78 | — | 25,38 / 28,45 | — | 35,52 / 38,69 | — | 65,88 / 70,17 | — | 115,58 / 119,11 | — | 75,73 / 85,57 | — | 90,40 / 118,20 | — | 136,02 / 174,78 | — | 516,11 / 866,19 | — | 67,66 / 439,16 | — | 284,17 / 601,32 | — | 502,56 / 1036,10 | — | 474,64 / 664,49 | — | 434,78 / 818,44 | — | — | — | 78,31 / 81,46 | — | 92,07 / 95,33 | — | 100,39 / 611,95 | — |
| t1 → mano applicata nel visore (stima) | 23,06 / 35,28 | — | 33,91 / 43,70 | — | 43,21 / 54,26 | — | 74,56 / 84,11 | — | 125,23 / 133,81 | — | 83,53 / 98,26 | — | 98,60 / 121,52 | — | 138,70 / 174,07 | — | 525,83 / 876,16 | — | 78,74 / 451,23 | — | 295,32 / 611,84 | — | 513,14 / 1045,79 | — | 483,95 / 666,48 | — | 440,43 / 806,13 | — | — | — | 89,40 / 98,65 | — | 101,52 / 113,38 | — | 111,63 / 622,63 | — |

## Jitter

Quanto cambia ogni tempo da un frame al successivo: |differenza| tra due frame consecutivi (per il GIUDIZIO tra due GIUDIZI consecutivi), media / 95° percentile, in ms. Nei tratti in un solo verso lo scarto costante tra gli orologi si cancella, quindi valgono anche senza sincronizzazione; una correzione dell'orologio durante la prova (NTP, chrony) però ci entra, e un salto alza la media più del p95. I jitter dei tratti non si sommano: il totale va letto a parte.

| Jitter | vid-onnx_normale | srt_normale | vid-onnx_p02-r5 | srt_p02-r5 | vid-onnx_p03-r10 | srt_p03-r10 | vid-onnx_p04-r25 | srt_p04-r25 | vid-onnx_p05-r50 | srt_p05-r50 | vid-onnx_p06-r25j5 | srt_p06-r25j5 | vid-onnx_p07-r25j10 | srt_p07-r25j10 | vid-onnx_p08-r25j20 | srt_p08-r25j20 | vid-onnx_p18-r25j10p1 | srt_p18-r25j10p1 | vid-onnx_p09-r25p01 | srt_p09-r25p01 | vid-onnx_p10-r25p05 | srt_p10-r25p05 | vid-onnx_p11-r25p1 | srt_p11-r25p1 | vid-onnx_p12-r25p2 | srt_p12-r25p2 | vid-onnx_p13-r25ge1 | srt_p13-r25ge1 | vid-onnx_p14-r25ge2 | srt_p14-r25ge2 | vid-onnx_p15-r25b20 | srt_p15-r25b20 | vid-onnx_p16-r25b10 | srt_p16-r25b10 | vid-onnx_p17-r25b8 | srt_p17-r25b8 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| verso il server: PC → gateway (t2 − t1) | 0,100 / 0,246 | — | 0,098 / 0,254 | — | 0,125 / 0,307 | — | 0,164 / 0,295 | — | 0,291 / 0,332 | — | 0,205 / 0,329 | — | 0,186 / 0,329 | — | 0,263 / 0,320 | — | 79,27 / 146,63 | — | 7,14 / 36,17 | — | 33,08 / 101,55 | — | 49,91 / 115,16 | — | 101,27 / 160,62 | — | 71,21 / 152,74 | — | — | — | 0,168 / 0,322 | — | 0,174 / 0,343 | — | 1,67 / 5,17 | — |
| gateway, andata FRAME (t3 − t2) | 0,024 / 0,064 | — | 0,048 / 0,125 | — | 0,057 / 0,129 | — | 0,055 / 0,145 | — | 0,068 / 0,165 | — | 2,78 / 6,98 | — | 5,73 / 14,11 | — | 11,47 / 28,86 | — | 21,37 / 75,28 | — | 2,39 / 0,250 | — | 9,69 / 62,35 | — | 13,86 / 66,92 | — | 21,80 / 78,14 | — | 15,74 / 87,87 | — | — | — | 0,123 / 0,287 | — | 0,144 / 0,312 | — | 2,75 / 2,61 | — |
| verso il server: gateway → server (t4 − t3) | 0,129 / 0,309 | — | 0,132 / 0,313 | — | 0,148 / 0,342 | — | 0,135 / 0,318 | — | 0,140 / 0,337 | — | 0,179 / 0,366 | — | 3,61 / 28,63 | — | 18,08 / 48,94 | — | 13,90 / 84,88 | — | 1,32 / 0,571 | — | 3,38 / 30,05 | — | 5,42 / 52,41 | — | 9,82 / 73,49 | — | 9,03 / 90,75 | — | — | — | 0,120 / 0,264 | — | 0,104 / 0,266 | — | 1,57 / 0,298 | — |
| server, MANO (t5 − t4) | 0,464 / 1,17 | — | 0,485 / 1,25 | — | 0,493 / 1,27 | — | 0,489 / 1,22 | — | 0,506 / 1,25 | — | 0,510 / 1,30 | — | 2,06 / 12,55 | — | 8,40 / 14,80 | — | 2,56 / 12,72 | — | 1,68 / 12,03 | — | 1,99 / 12,54 | — | 2,07 / 12,08 | — | 1,33 / 12,04 | — | 1,77 / 12,13 | — | — | — | 0,477 / 1,16 | — | 0,489 / 1,26 | — | 0,829 / 1,64 | — |
| verso il paziente: server → gateway (t7 − t5) | 0,019 / 0,058 | — | 0,020 / 0,062 | — | 0,020 / 0,060 | — | 0,020 / 0,062 | — | 0,021 / 0,065 | — | 0,022 / 0,065 | — | 0,023 / 0,069 | — | 0,025 / 0,073 | — | 0,024 / 0,072 | — | 0,023 / 0,067 | — | 0,029 / 0,087 | — | 0,027 / 0,075 | — | 0,026 / 0,076 | — | 0,032 / 0,082 | — | — | — | 0,024 / 0,072 | — | 0,038 / 0,103 | — | 0,039 / 0,104 | — |
| gateway, ritorno MANO (t9 − t7) | 0,003 / 0,013 | — | 0,011 / 0,036 | — | 0,014 / 0,037 | — | 0,011 / 0,035 | — | 0,010 / 0,034 | — | 5,27 / 12,82 | — | 8,77 / 21,53 | — | 14,18 / 34,90 | — | 14,12 / 29,46 | — | 0,144 / 0,042 | — | 0,781 / 0,050 | — | 0,562 / 0,047 | — | 5,01 / 0,065 | — | 8,35 / 0,071 | — | — | — | 0,015 / 0,039 | — | 0,019 / 0,051 | — | 0,025 / 0,064 | — |
| verso il paziente: gateway → PC (t11 − t9) | 0,163 / 0,321 | — | 0,124 / 0,293 | — | 0,257 / 0,474 | — | 0,229 / 0,538 | — | 0,148 / 0,334 | — | 0,219 / 0,382 | — | 0,205 / 0,535 | — | 0,287 / 0,679 | — | 4,13 / 29,56 | — | 0,427 / 0,450 | — | 0,931 / 0,354 | — | 1,61 / 0,387 | — | 3,69 / 46,05 | — | 3,06 / 12,94 | — | — | — | 0,078 / 0,197 | — | 0,131 / 0,310 | — | 0,206 / 0,490 | — |
| totale MANO (t11 − t1) | 0,586 / 1,56 | — | 0,570 / 1,41 | — | 0,684 / 1,59 | — | 0,689 / 1,59 | — | 0,696 / 1,51 | — | 6,11 / 14,82 | — | 12,65 / 32,06 | — | 23,17 / 52,74 | — | 82,79 / 160,72 | — | 8,27 / 41,67 | — | 36,24 / 101,91 | — | 52,94 / 138,12 | — | 101,25 / 200,83 | — | 74,83 / 178,30 | — | — | — | 0,570 / 1,29 | — | 0,597 / 1,44 | — | 2,85 / 10,53 | — |
| totale GIUDIZIO (t12 − t1) | 0,635 / 1,60 | — | 0,653 / 1,71 | — | 0,726 / 1,75 | — | 0,795 / 1,79 | — | 0,629 / 1,67 | — | 5,64 / 13,71 | — | 12,82 / 32,61 | — | 23,65 / 53,00 | — | 53,21 / 147,88 | — | 9,86 / 50,37 | — | 36,25 / 101,89 | — | 44,58 / 121,06 | — | 106,19 / 221,03 | — | 80,16 / 193,20 | — | — | — | 0,605 / 1,44 | — | 0,652 / 1,65 | — | 3,30 / 16,27 | — |

## Prove

| Prova | Scenario | Vale | Frame inviati | Persi (paziente / server) | Totale MANO, mediana (ms) | Motivo |
|---|---|---|---|---|---|---|
| vid-onnx_normale_01 | vid-onnx_normale | sì | 2693 | 0 / 0 | 13,98 | — |
| srt_normale_01 | srt_normale | no | 2694 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2694 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p02-r5_01 | vid-onnx_p02-r5 | sì | 2691 | 0 / 0 | 24,15 | — |
| srt_p02-r5_01 | srt_p02-r5 | no | 2696 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2696 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p02-r5_02 | vid-onnx_p02-r5 | sì | 2691 | 0 / 0 | 24,16 | — |
| srt_p02-r5_02 | srt_p02-r5 | no | 2696 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2696 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p03-r10_01 | vid-onnx_p03-r10 | sì | 2694 | 0 / 0 | 34,16 | — |
| srt_p03-r10_01 | srt_p03-r10 | no | 2700 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p03-r10_02 | vid-onnx_p03-r10 | sì | 2692 | 0 / 0 | 34,18 | — |
| srt_p03-r10_02 | srt_p03-r10 | no | 2701 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p04-r25_01 | vid-onnx_p04-r25 | sì | 2694 | 0 / 0 | 64,29 | — |
| srt_p04-r25_01 | srt_p04-r25 | no | 2701 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p04-r25_02 | vid-onnx_p04-r25 | sì | 2694 | 0 / 0 | 64,21 | — |
| srt_p04-r25_02 | srt_p04-r25 | no | 2700 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p05-r50_01 | vid-onnx_p05-r50 | sì | 2693 | 0 / 0 | 114,08 | — |
| srt_p05-r50_01 | srt_p05-r50 | no | 2700 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p05-r50_02 | vid-onnx_p05-r50 | sì | 2694 | 0 / 0 | 114,15 | — |
| srt_p05-r50_02 | srt_p05-r50 | no | 2700 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p06-r25j5_01 | vid-onnx_p06-r25j5 | sì | 2694 | 0 / 0 | 73,85 | — |
| srt_p06-r25j5_01 | srt_p06-r25j5 | no | 2700 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p06-r25j5_02 | vid-onnx_p06-r25j5 | sì | 2694 | 0 / 0 | 74,27 | — |
| srt_p06-r25j5_02 | srt_p06-r25j5 | no | 2701 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p07-r25j10_01 | vid-onnx_p07-r25j10 | sì | 2694 | 0 / 0 | 89,77 | — |
| srt_p07-r25j10_01 | srt_p07-r25j10 | no | 2701 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p07-r25j10_02 | vid-onnx_p07-r25j10 | sì | 2694 | 0 / 0 | 88,27 | — |
| srt_p07-r25j10_02 | srt_p07-r25j10 | no | 2701 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p08-r25j20_01 | vid-onnx_p08-r25j20 | sì | 2692 | 0 / 0 | 134,98 | — |
| srt_p08-r25j20_01 | srt_p08-r25j20 | no | 2701 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p08-r25j20_02 | vid-onnx_p08-r25j20 | sì | 2690 | 0 / 0 | 133,69 | — |
| srt_p08-r25j20_02 | srt_p08-r25j20 | no | 2701 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p18-r25j10p1_01 | vid-onnx_p18-r25j10p1 | sì | 859 | 0 / 0 | 406,35 | — |
| srt_p18-r25j10p1_01 | srt_p18-r25j10p1 | no | 2696 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2696 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p18-r25j10p1_02 | vid-onnx_p18-r25j10p1 | sì | 806 | 0 / 0 | 665,55 | — |
| srt_p18-r25j10p1_02 | srt_p18-r25j10p1 | no | 2693 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2693 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p09-r25p01_01 | vid-onnx_p09-r25p01 | sì | 2656 | 0 / 0 | 64,48 | — |
| srt_p09-r25p01_01 | srt_p09-r25p01 | no | 2701 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p09-r25p01_02 | vid-onnx_p09-r25p01 | sì | 2591 | 0 / 0 | 81,36 | — |
| srt_p09-r25p01_02 | srt_p09-r25p01 | no | 2701 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p10-r25p05_01 | vid-onnx_p10-r25p05 | sì | 1367 | 0 / 0 | 389,37 | — |
| srt_p10-r25p05_01 | srt_p10-r25p05 | no | 2700 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p10-r25p05_02 | vid-onnx_p10-r25p05 | sì | 1414 | 0 / 0 | 202,38 | — |
| srt_p10-r25p05_02 | srt_p10-r25p05 | no | 2702 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2702 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p11-r25p1_01 | vid-onnx_p11-r25p1 | sì | 1066 | 0 / 0 | 359,36 | — |
| srt_p11-r25p1_01 | srt_p11-r25p1 | no | 2700 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p11-r25p1_02 | vid-onnx_p11-r25p1 | sì | 1094 | 0 / 0 | 810,32 | — |
| srt_p11-r25p1_02 | srt_p11-r25p1 | no | 2701 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p12-r25p2_01 | vid-onnx_p12-r25p2 | sì | 844 | 0 / 0 | 486,74 | — |
| srt_p12-r25p2_01 | srt_p12-r25p2 | no | 2701 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p12-r25p2_02 | vid-onnx_p12-r25p2 | sì | 914 | 0 / 0 | 470,56 | — |
| srt_p12-r25p2_02 | srt_p12-r25p2 | no | 2702 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2702 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p13-r25ge1_01 | vid-onnx_p13-r25ge1 | sì | 988 | 0 / 0 | 508,60 | — |
| srt_p13-r25ge1_01 | srt_p13-r25ge1 | no | 2701 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p13-r25ge1_02 | vid-onnx_p13-r25ge1 | sì | 1038 | 0 / 0 | 396,31 | — |
| srt_p13-r25ge1_02 | srt_p13-r25ge1 | no | 2701 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p14-r25ge2_01 | vid-onnx_p14-r25ge2 | no | 153 | 0 / 0 | 828,65 | prova finita prima del tempo (motivo: server) |
| srt_p14-r25ge2_01 | srt_p14-r25ge2 | no | 2701 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p14-r25ge2_02 | vid-onnx_p14-r25ge2 | no | 61 | 0 / 0 | 453,12 | prova finita prima del tempo (motivo: server) |
| srt_p14-r25ge2_02 | srt_p14-r25ge2 | no | 2701 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p15-r25b20_01 | vid-onnx_p15-r25b20 | sì | 2693 | 0 / 0 | 76,37 | — |
| srt_p15-r25b20_01 | srt_p15-r25b20 | no | 2700 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p15-r25b20_02 | vid-onnx_p15-r25b20 | sì | 2694 | 0 / 0 | 77,34 | — |
| srt_p15-r25b20_02 | srt_p15-r25b20 | no | 2700 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p16-r25b10_01 | vid-onnx_p16-r25b10 | sì | 2695 | 0 / 0 | 90,31 | — |
| srt_p16-r25b10_01 | srt_p16-r25b10 | no | 2700 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p16-r25b10_02 | vid-onnx_p16-r25b10 | sì | 2694 | 0 / 0 | 91,55 | — |
| srt_p16-r25b10_02 | srt_p16-r25b10 | no | 2699 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2699 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p17-r25b8_01 | vid-onnx_p17-r25b8 | sì | 2665 | 0 / 0 | 98,73 | — |
| srt_p17-r25b8_01 | srt_p17-r25b8 | no | 2592 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2592 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_p17-r25b8_02 | vid-onnx_p17-r25b8 | sì | 2674 | 0 / 0 | 97,75 | — |
| srt_p17-r25b8_02 | srt_p17-r25b8 | no | 2593 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2593 inviati dal PC (cattura partita tardi o fermata presto?) |
| vid-onnx_normale_02 | vid-onnx_normale | sì | 2691 | 0 / 0 | 14,04 | — |
| srt_normale_02 | srt_normale | no | 2693 | 0 / 0 | — | cattura incompleta: 0 FRAME abbinati su 2693 inviati dal PC (cattura partita tardi o fermata presto?) |

## Da controllare

- srt_normale_01: esclusa (cattura incompleta: 0 FRAME abbinati su 2694 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_p02-r5_01: esclusa (cattura incompleta: 0 FRAME abbinati su 2696 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_p02-r5_02: esclusa (cattura incompleta: 0 FRAME abbinati su 2696 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_p03-r10_01: esclusa (cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_p03-r10_02: esclusa (cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_p04-r25_01: esclusa (cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_p04-r25_02: esclusa (cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_p05-r50_01: esclusa (cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_p05-r50_02: esclusa (cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_p06-r25j5_01: esclusa (cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_p06-r25j5_02: esclusa (cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_p07-r25j10_01: esclusa (cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_p07-r25j10_02: esclusa (cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_p08-r25j20_01: esclusa (cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_p08-r25j20_02: esclusa (cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_p18-r25j10p1_01: esclusa (cattura incompleta: 0 FRAME abbinati su 2696 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_p18-r25j10p1_02: esclusa (cattura incompleta: 0 FRAME abbinati su 2693 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_p09-r25p01_01: esclusa (cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_p09-r25p01_02: esclusa (cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_p10-r25p05_01: esclusa (cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_p10-r25p05_02: esclusa (cattura incompleta: 0 FRAME abbinati su 2702 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_p11-r25p1_01: esclusa (cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_p11-r25p1_02: esclusa (cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_p12-r25p2_01: esclusa (cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_p12-r25p2_02: esclusa (cattura incompleta: 0 FRAME abbinati su 2702 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_p13-r25ge1_01: esclusa (cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_p13-r25ge1_02: esclusa (cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?))
- vid-onnx_p14-r25ge2_01: esclusa (prova finita prima del tempo (motivo: server))
- srt_p14-r25ge2_01: esclusa (cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?))
- vid-onnx_p14-r25ge2_02: esclusa (prova finita prima del tempo (motivo: server))
- srt_p14-r25ge2_02: esclusa (cattura incompleta: 0 FRAME abbinati su 2701 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_p15-r25b20_01: esclusa (cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_p15-r25b20_02: esclusa (cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_p16-r25b10_01: esclusa (cattura incompleta: 0 FRAME abbinati su 2700 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_p16-r25b10_02: esclusa (cattura incompleta: 0 FRAME abbinati su 2699 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_p17-r25b8_01: esclusa (cattura incompleta: 0 FRAME abbinati su 2592 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_p17-r25b8_02: esclusa (cattura incompleta: 0 FRAME abbinati su 2593 inviati dal PC (cattura partita tardi o fermata presto?))
- srt_normale_02: esclusa (cattura incompleta: 0 FRAME abbinati su 2693 inviati dal PC (cattura partita tardi o fermata presto?))
