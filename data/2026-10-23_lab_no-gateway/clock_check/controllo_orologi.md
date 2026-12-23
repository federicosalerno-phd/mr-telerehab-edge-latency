# Controllo degli orologi PC paziente ↔ server (23/10/2026 17:32)

Prove lette da `C:\PLP\PC PAZIENTE\misure`. Scarto = orologio del server − orologio del PC, stimato dai PING più veloci come fa NTP; il valore vero sta di sicuro dentro scarto ± incertezza. I tratti "diretti" sono differenze tra orari di due PC: contengono lo scarto e valgono solo con orologi sincronizzati. I "corretti" tolgono lo scarto dei PING (con la deriva, se c'è) e valgono ± l'incertezza. La metà del giro non dipende dagli orologi.

## `prima_sincro_01`

**NON d'accordo: scarto 1802,342 ± 0,638 ms (da 1802,814 a 1802,044 ms durante la prova). I tratti diretti non valgono; anche i corretti hanno un errore fino a 0,638 ms: usa la metà del giro. ATTENZIONE: gli orologi si allontanano di -12,6 µs al secondo (1,51 ms in 2 minuti): NTP non li tiene ancora insieme**

| | valore |
|---|---|
| cartella | `prima_sincro_01_paziente_20261023_162246` (fine del PC: durata) |
| PING usati / totali / impossibili | 7 / 62 / 0 |
| scarto server − PC | 1802,342 ± 0,638 ms |
| scarto all'inizio → alla fine | 1802,814 → 1802,044 ms |
| deriva | -12,62 µs al secondo |
| salti dell'orologio | 0 |
| PC → server diretto (t4 − t1), mediana / p95 | 1803,217 / 1803,582 ms |
| server → PC diretto, MANO (t11 − t5), mediana / p95 | -1784,289 / -1782,754 ms |
| server → PC diretto, GIUDIZIO (t12 − t6), mediana | -1773,634 ms |
| PC → server corretto, mediana | 0,783 ms (± 0,638) |
| server → PC corretto, MANO / GIUDIZIO, mediana | 18,175 / 28,821 ms (± 0,638) |
| metà del giro, MANO, mediana | 9,486 ms |

## `prima_sincro_02`

**NON d'accordo: scarto 1792,613 ± 0,456 ms (da 1793,14 a 1792,292 ms durante la prova). I tratti diretti non valgono; i corretti valgono, ± 0,456 ms. ATTENZIONE: gli orologi si allontanano di -13,9 µs al secondo (1,67 ms in 2 minuti): NTP non li tiene ancora insieme**

| | valore |
|---|---|
| cartella | `prima_sincro_02_paziente_20261023_163514` (fine del PC: durata) |
| PING usati / totali / impossibili | 7 / 62 / 0 |
| scarto server − PC | 1792,613 ± 0,456 ms |
| scarto all'inizio → alla fine | 1793,14 → 1792,292 ms |
| deriva | -13,92 µs al secondo |
| salti dell'orologio | 0 |
| PC → server diretto (t4 − t1), mediana / p95 | 1793,308 / 1793,722 ms |
| server → PC diretto, MANO (t11 − t5), mediana / p95 | -1791,813 / -1791,223 ms |
| server → PC diretto, GIUDIZIO (t12 − t6), mediana | -1791,821 ms |
| PC → server corretto, mediana | 0,574 ms (± 0,456) |
| server → PC corretto, MANO / GIUDIZIO, mediana | 0,863 / 0,856 ms (± 0,456) |
| metà del giro, MANO, mediana | 0,741 ms |

## `webcam_01`

**d'accordo entro 2 ms (al massimo 1,12 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro**

| | valore |
|---|---|
| cartella | `webcam_01_paziente_20261023_165754` (fine del PC: interrotta) |
| PING usati / totali / impossibili | 4 / 36 / 0 |
| scarto server − PC | 0,599 ± 0,517 ms |
| scarto all'inizio → alla fine | — → — ms |
| deriva | — µs al secondo |
| salti dell'orologio | 0 |
| PC → server diretto (t4 − t1), mediana / p95 | 1,368 / 1,65 ms |
| server → PC diretto, MANO (t11 − t5), mediana / p95 | 0,491 / 1,068 ms |
| server → PC diretto, GIUDIZIO (t12 − t6), mediana | 0,446 ms |
| PC → server corretto, mediana | 0,769 ms (± 0,517) |
| server → PC corretto, MANO / GIUDIZIO, mediana | 1,09 / 1,044 ms (± 0,517) |
| metà del giro, MANO, mediana | 0,946 ms |

## `webcam_02`

**d'accordo entro 2 ms (al massimo 1,94 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro**

| | valore |
|---|---|
| cartella | `webcam_02_paziente_20261023_170059` (fine del PC: durata) |
| PING usati / totali / impossibili | 7 / 62 / 0 |
| scarto server − PC | 1,285 ± 0,597 ms |
| scarto all'inizio → alla fine | 1,17 → 1,34 ms |
| deriva | 2,79 µs al secondo |
| salti dell'orologio | 0 |
| PC → server diretto (t4 − t1), mediana / p95 | 2,123 / 2,351 ms |
| server → PC diretto, MANO (t11 − t5), mediana / p95 | -0,189 / 0,395 ms |
| server → PC diretto, GIUDIZIO (t12 − t6), mediana | -0,231 ms |
| PC → server corretto, mediana | 0,858 ms (± 0,597) |
| server → PC corretto, MANO / GIUDIZIO, mediana | 1,064 / 1,032 ms (± 0,597) |
| metà del giro, MANO, mediana | 0,971 ms |

## `catena_01`

**d'accordo entro 2 ms (al massimo 1,26 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro**

| | valore |
|---|---|
| cartella | `catena_01_paziente_20261023_170737` (fine del PC: durata) |
| PING usati / totali / impossibili | 7 / 62 / 0 |
| scarto server − PC | 0,677 ± 0,546 ms |
| scarto all'inizio → alla fine | 0,59 → 0,713 ms |
| deriva | 2,01 µs al secondo |
| salti dell'orologio | 0 |
| PC → server diretto (t4 − t1), mediana / p95 | 1,453 / 1,635 ms |
| server → PC diretto, MANO (t11 − t5), mediana / p95 | 0,36 / 1,321 ms |
| server → PC diretto, GIUDIZIO (t12 − t6), mediana | 0,375 ms |
| PC → server corretto, mediana | 0,791 ms (± 0,546) |
| server → PC corretto, MANO / GIUDIZIO, mediana | 1,014 / 1,031 ms (± 0,546) |
| metà del giro, MANO, mediana | 0,907 ms |

## `sincro_fluida_01`

**d'accordo entro 2 ms (al massimo 0,73 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro**

| | valore |
|---|---|
| cartella | `sincro_fluida_01_paziente_20261023_171417` (fine del PC: durata) |
| PING usati / totali / impossibili | 13 / 122 / 0 |
| scarto server − PC | 0,147 ± 0,558 ms |
| scarto all'inizio → alla fine | 0,018 → 0,175 ms |
| deriva | 1,3 µs al secondo |
| salti dell'orologio | 0 |
| PC → server diretto (t4 − t1), mediana / p95 | 0,944 / 1,21 ms |
| server → PC diretto, MANO (t11 − t5), mediana / p95 | 0,913 / 1,792 ms |
| server → PC diretto, GIUDIZIO (t12 − t6), mediana | 0,902 ms |
| PC → server corretto, mediana | 0,843 ms (± 0,558) |
| server → PC corretto, MANO / GIUDIZIO, mediana | 1,007 / 0,998 ms (± 0,558) |
| metà del giro, MANO, mediana | 0,934 ms |

## `sincro_fluida_02`

**d'accordo entro 2 ms (al massimo 0,85 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro**

| | valore |
|---|---|
| cartella | `sincro_fluida_02_paziente_20261023_171725` (fine del PC: durata) |
| PING usati / totali / impossibili | 13 / 122 / 0 |
| scarto server − PC | 0,113 ± 0,592 ms |
| scarto all'inizio → alla fine | 0,256 → -0,067 ms |
| deriva | -2,67 µs al secondo |
| salti dell'orologio | 0 |
| PC → server diretto (t4 − t1), mediana / p95 | 0,89 / 1,192 ms |
| server → PC diretto, MANO (t11 − t5), mediana / p95 | 0,985 / 1,835 ms |
| server → PC diretto, GIUDIZIO (t12 − t6), mediana | 0,963 ms |
| PC → server corretto, mediana | 0,804 ms (± 0,592) |
| server → PC corretto, MANO / GIUDIZIO, mediana | 1,068 / 1,05 ms (± 0,592) |
| metà del giro, MANO, mediana | 0,942 ms |

## `sincro_fluida_03`

**d'accordo entro 2 ms (al massimo 0,83 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro**

| | valore |
|---|---|
| cartella | `sincro_fluida_03_paziente_20261023_172003` (fine del PC: durata) |
| PING usati / totali / impossibili | 13 / 122 / 0 |
| scarto server − PC | 0,041 ± 0,596 ms |
| scarto all'inizio → alla fine | -0,019 → 0,234 ms |
| deriva | 2,09 µs al secondo |
| salti dell'orologio | 0 |
| PC → server diretto (t4 − t1), mediana / p95 | 0,868 / 1,126 ms |
| server → PC diretto, MANO (t11 − t5), mediana / p95 | 0,995 / 1,931 ms |
| server → PC diretto, GIUDIZIO (t12 − t6), mediana | 0,974 ms |
| PC → server corretto, mediana | 0,764 ms (± 0,596) |
| server → PC corretto, MANO / GIUDIZIO, mediana | 1,092 / 1,088 ms (± 0,596) |
| metà del giro, MANO, mediana | 0,94 ms |

## `sincro_diretta_01`

**d'accordo entro 2 ms (al massimo 0,66 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro**

| | valore |
|---|---|
| cartella | `sincro_diretta_01_paziente_20261023_172325` (fine del PC: durata) |
| PING usati / totali / impossibili | 13 / 122 / 0 |
| scarto server − PC | 0,025 ± 0,603 ms |
| scarto all'inizio → alla fine | 0,042 → 0,059 ms |
| deriva | 0,13 µs al secondo |
| salti dell'orologio | 0 |
| PC → server diretto (t4 − t1), mediana / p95 | 0,864 / 1,121 ms |
| server → PC diretto, MANO (t11 − t5), mediana / p95 | 0,993 / 1,786 ms |
| server → PC diretto, GIUDIZIO (t12 − t6), mediana | 0,983 ms |
| PC → server corretto, mediana | 0,813 ms (± 0,603) |
| server → PC corretto, MANO / GIUDIZIO, mediana | 1,042 / 1,035 ms (± 0,603) |
| metà del giro, MANO, mediana | 0,94 ms |

## `sincro_diretta_02`

**d'accordo entro 2 ms (al massimo 0,78 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro**

| | valore |
|---|---|
| cartella | `sincro_diretta_02_paziente_20261023_172554` (fine del PC: durata) |
| PING usati / totali / impossibili | 13 / 121 / 0 |
| scarto server − PC | 0,139 ± 0,578 ms |
| scarto all'inizio → alla fine | 0,036 → 0,203 ms |
| deriva | 1,4 µs al secondo |
| salti dell'orologio | 0 |
| PC → server diretto (t4 − t1), mediana / p95 | 0,949 / 1,212 ms |
| server → PC diretto, MANO (t11 − t5), mediana / p95 | 0,925 / 1,827 ms |
| server → PC diretto, GIUDIZIO (t12 − t6), mediana | 0,915 ms |
| PC → server corretto, mediana | 0,83 ms (± 0,578) |
| server → PC corretto, MANO / GIUDIZIO, mediana | 1,046 / 1,037 ms (± 0,578) |
| metà del giro, MANO, mediana | 0,95 ms |

## `sincro_diretta_03`

**d'accordo entro 2 ms (al massimo 0,86 ms): i tratti diretti hanno un errore simile ai tratti stessi, meglio la metà del giro**

| | valore |
|---|---|
| cartella | `sincro_diretta_03_paziente_20261023_172814` (fine del PC: durata) |
| PING usati / totali / impossibili | 13 / 122 / 0 |
| scarto server − PC | 0,2 ± 0,586 ms |
| scarto all'inizio → alla fine | 0,126 → 0,274 ms |
| deriva | 1,22 µs al secondo |
| salti dell'orologio | 0 |
| PC → server diretto (t4 − t1), mediana / p95 | 1,048 / 1,307 ms |
| server → PC diretto, MANO (t11 − t5), mediana / p95 | 0,827 / 1,468 ms |
| server → PC diretto, GIUDIZIO (t12 − t6), mediana | 0,792 ms |
| PC → server corretto, mediana | 0,847 ms (± 0,586) |
| server → PC corretto, MANO / GIUDIZIO, mediana | 1,023 / 0,992 ms (± 0,586) |
| metà del giro, MANO, mediana | 0,946 ms |
