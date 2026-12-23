# Data dictionary

## Layout of a campaign folder

```
data/<campaign>/
  patient_pc/<run>_paziente_<ts>/        patient PC: paziente_frame.csv, paziente_messaggi.csv,
                                         paziente_ricevute.csv, paziente_ping.csv, run_info.json
  ai_server/<variant>_<date>_<ts>/       AI server: server_frame.csv, server_giudizi.csv, run_info.json
  srt_bridge_client/<run>_ponte_zbook_<ts>/   patient-side SRT bridge: ponte_srt.csv, ponte_info.json
  srt_bridge_server/<run>_ponte_server_<ts>/  server-side SRT bridge: ponte_srt.csv, ponte_info.json
  gateway_analysis/                      results extracted from the gateway captures (gateway days)
      <run>_gateway_<ts>/                gateway_frame.csv, gateway_giudizi.csv, gateway_messaggi.csv,
                                         gateway_ping.csv, run_info.json (with the SHA-256 of the captures)
      riepilogo_prove.csv / riepilogo_scenari.csv / riepilogo.json / riepilogo.md   day summary
      tabella_risultati.csv / .md        results table t1–t12 per scenario
  gateway_capture_meta/<run>_gateway_<ts>/    capture log, tcpdump output, stato_gateway.txt (tc, iptables, routes)
  automation_logs/                       11 Nov only: logs of the automated director
  clock_check/, summary/                 23 Oct only
```

`data/MANIFEST.csv` lists every file with its size and SHA-256.

## Conventions

- `*_ns`: wall-clock instant in nanoseconds since the Unix epoch, taken on the clock of the machine that wrote the
  file (instants copied from a message keep the clock of the machine that stamped them; see
  [measurement_method.md](measurement_method.md)).
- `*_us`: interval in microseconds. `*_ms`: milliseconds.
- `frame_id` joins the files of the same run across machines.
- `tipo` (message type): `mano` = HAND, `giudizio` = JUDGEMENT, `ping` / `pong` = clock pings.
- Empty cell = not applicable or not observed.
- `run_info.json`: parameters, command line, software and library versions, camera, clock offsets, summary statistics,
  end reason (`motivo_fine`) and warnings (`avvisi`).

## Patient PC

### `paziente_frame.csv` — one row per frame sent

| Column | Meaning |
|---|---|
| `frame_id` | frame number |
| `t_cattura_ns` | frame captured from the camera |
| `t_pronta_ns` | JPEG ready |
| `t1_ns` | FRAME sent (t1) |
| `jpeg_byte` | JPEG size in bytes |
| `compressione_us` | JPEG compression time |
| `attesa_invio_us` | wait in the send queue |

### `paziente_messaggi.csv` — one row per HAND / JUDGEMENT received

| Column | Meaning |
|---|---|
| `tipo`, `frame_id` | message type and frame it refers to |
| `t1_ns` | FRAME sent (PC clock) |
| `t4_ns`, `t_server_ns` | FRAME received and reply sent at the server (t4, t5/t6; server clock) |
| `t_arrivo_ns` | reply received at the PC (t11/t12) |
| `t_inoltro_ns` | HAND forwarded to the headset |
| `totale_us` | t_arrivo − t1 (graphics or neural-network loop) |
| `server_us` | t_server − t4 |
| `rete_us` | totale − server (network share of the loop) |
| `inoltro_us` | t_inoltro − t_arrivo |
| `mano_presente` | a hand was detected in the frame |
| `esercizio`, `gesto`, `esito`, `confidenza` | exercise, gesture, outcome and confidence of the judgement |

### `paziente_ricevute.csv` — one row per headset receipt

| Column | Meaning |
|---|---|
| `t_inoltro_ns`, `t_ricevuta_ns` | HAND forwarded, receipt received (PC clock) |
| `t_arrivo_visore_ns`, `t_mostrato_visore_ns`, `t_invio_visore_ns` | HAND arrived, shown, receipt sent (headset clock) |
| `giro_us` | t_ricevuta − t_inoltro (PC clock) |
| `dentro_visore_us` | t_invio − t_arrivo (headset clock) |
| `rete_visore_us` | giro − dentro: PC ↔ headset round trip |
| `mostrato_us` | arrival → shown inside the headset |
| `stima_arrivo_us` | estimated t1 → arrival in the headset (**perceived latency**) = (t_inoltro − t1) + rete_visore / 2 |
| `stima_mostrato_us` | estimated t1 → hand shown in the headset |

### `paziente_ping.csv` — clock pings (TCP 8766)

`t_a_ns` PC send, `t_b_ns` server receive, `t_c_ns` server send, `t_d_ns` PC receive; `rtt_us` =
(t_d − t_a) − (t_c − t_b); `scarto_us` = estimated server − PC clock offset.

## AI server

### `server_frame.csv` — one row per frame

`t1_ns` (copied from the FRAME), `t4_ns` received, `inizio_ns` processing start, `attesa_us` wait before processing,
`decodifica_us` JPEG decode, `mediapipe_us` hand landmarker, `scena_us` building the HAND message, `t5_ns` HAND sent,
`mano_presente` hand detected, `lato` / `punteggio_lato` handedness and its score, `lstm_avviata` an LSTM inference
started on this frame.

### `server_giudizi.csv` — one row per judgement

`avvio_lstm_ns` LSTM start, `lstm_us` LSTM inference time, `t6_ns` JUDGEMENT sent, `esercizio`, `gesto`,
`confidenza`, `esito`, `stabile` (judgement stable over consecutive windows).

## Gateway analysis

### `gateway_frame.csv` / `gateway_giudizi.csv` — one row per frame / judgement seen on both NICs

| Column | Meaning |
|---|---|
| `t1_ns` … `t12_ns` | the instants of [measurement_method.md](measurement_method.md), each on its own clock |
| `t2_primo_ns`, `t3_primo_ns` | first packet of the FRAME in and out (the plain columns are the last packet) |
| `byte_frame` | FRAME size on the wire |
| `ripetuti_lato_paziente`, `ripetuti_lato_server` | repeated (retransmitted) TCP segments seen on each side |
| `durata_passaggio_us` | time between first and last packet of the FRAME at the gateway |
| `gateway_andata_us`, `gateway_ritorno_us` | crossing time towards the server (t3 − t2) and back (t9 − t7 or t10 − t8), netem included |
| `server_us` | server time |
| `rete_lato_paziente_us`, `rete_lato_server_us` | network round trip on the patient side and on the server side |
| `totale_us` | whole loop |
| `tratto_pc_gateway_us`, `tratto_gateway_server_us`, `tratto_server_gateway_us`, `tratto_gateway_pc_us` | one-way segment estimates (half round trips) |

### `gateway_messaggi.csv` — one row per application message

`tipo`, `frame_id`, `orario_ns` (timestamp carried in the message), `verso` (direction), `entrata_primo_ns` /
`entrata_ns` and `uscita_primo_ns` / `uscita_ns` (first/last packet entering and leaving the gateway),
`attraversamento_us` (crossing time), `byte`, `ripetuti_entrata` / `ripetuti_uscita` (repeated segments),
`visto_entrata` / `visto_uscita` (seen on each NIC).

### `gateway_ping.csv`

Ping stamps `t_a` … `t_d` plus the gateway stamps `g1` … `g4` on the two NICs; `gateway_andata_us`,
`gateway_ritorno_us`, `giro_lato_paziente_us`, `giro_lato_server_us` (round trips per side) and the clock offsets
`scarto_gateway_pc_us`, `scarto_server_gateway_us`.

### Day summaries

- `riepilogo_prove.csv`: one row per run: scenario, `valida` / `esclusione`, frames sent and matched, receipts,
  losses per side, network rules found on the gateway, warnings, median and p95 of every interval.
- `riepilogo_scenari.csv`: the same per scenario (runs pooled), with n, median, p95, maximum and the range of the
  per-run medians.
- `tabella_risultati.csv`: `scenario`, `pacchetto` (message), `tratta` (interval), `numero_campioni`, `media_ms`,
  `mediana_ms`, `dev_std_ms`, `p95_ms`, `note`.

## SRT bridges

### `ponte_srt.csv` — one row per second, from the libsrt statistics

`t_s` (seconds from start), `ora` (local time), `pacchetti_inviati` / `pacchetti_ricevuti` (packets sent/received),
`persi_visti_da_chi_invia` / `persi_visti_da_chi_riceve` (losses seen by sender/receiver), `ritrasmessi`
(retransmitted), `nak_inviati` / `nak_ricevuti`, `buttati_in_invio_troppo_tardi` /
`buttati_in_ricezione_troppo_tardi` (dropped as too late; 0 with TLPKTDROP off), `rtt_ms`, `latenza_ricezione_ms` /
`latenza_invio_ms` (configured SRT latency), `fec_recuperati` / `fec_non_recuperabili` / `fec_pacchetti_extra`,
`buffer_ricezione_ms` / `buffer_invio_ms`, `byte_da_tcp` / `byte_da_srt`.

`ponte_info.json`: bridge role, ports, probes and the latency chosen, final statistics.

## Clock check (23 Oct)

`controllo_orologi.csv`: per run, pings total / fast / unusable, offset and its uncertainty, offset at start and end,
drift (µs/s), jumps, and the PC → server and server → PC medians before and after the offset correction.

## Glossary of recurring Italian terms

| Italian | English | Italian | English |
|---|---|---|---|
| prova | run | scenario | scenario |
| mano | hand (HAND message) | giudizio | judgement |
| esercizio / gesto / esito | exercise / gesture / outcome | confidenza | confidence |
| visore | headset | ricevuta | receipt |
| inoltro | forwarding | giro | round trip |
| andata / ritorno | towards the server / back | lato paziente / lato server | patient side / server side |
| tratto, tratta | segment, interval | rete | network |
| attesa | wait | decodifica | decoding |
| scarto | clock offset | incertezza | uncertainty |
| deriva | drift | salti | jumps |
| ritardo | delay | perdita | loss |
| banda | bandwidth | ritrasmessi, rinvii | retransmissions |
| buttati, scartati | dropped | ripetuti | repeated |
| valida / esclusione | valid / exclusion reason | avvisi | warnings |
| media / mediana / dev_std | mean / median / standard deviation | numero_campioni | sample count |
| ponte | bridge | catture | captures |
