# Measurement campaigns

All runs were made in the lab in Turin between 23 October and 11 November 2026. Each campaign folder under `data/`
follows the same layout (see [data_dictionary.md](data_dictionary.md)); `data/campaigns.json` gives the run counts
and the excluded runs in machine-readable form.

## Run naming

`<variant>_<scenario>_<repetition>_<role>_<YYYYMMDD>_<HHMMSS>`, for example
`vid-onnx_p04-r25_01_paziente_20261111_153040`.

| Part | Values |
|---|---|
| server variant | `imm` = MediaPipe IMAGE mode, `vid` = VIDEO mode; `tf` = LSTM on TensorFlow, `onnx` = LSTM on ONNX Runtime (CPU); `-fluida` = headset in SMOOTH mode (default DIRECT) |
| transport | names starting with `srt_` use SRT; all others use TCP |
| network (no-gateway days) | `wifits` = campus Wi-Fi + Tailscale; `hotspot5g` = 5G phone hotspot + Tailscale; `hotspot5g_senzats` = 5G hotspot without Tailscale (server public address) |
| SRT buffer | `B75`, `B100`, `B125` = fixed receive latency in ms; `R75` = return latency 75 ms |
| netem (5 Nov) | `normale` = none; `ritardo10` = 10 ms; `ritardo50j5` = 50 ms ± 5 ms; `perdita1` / `perdita01` / `perdita001` = 1 / 0.1 / 0.01 % loss; `solo-perdita1` = loss only; `ritardo10-perdita1` = both |
| netem (11 Nov) | `pNN-…` profile number and content: `r25` = 25 ms delay, `j10` = ± 10 ms jitter, `p1` = 1 % loss, `ge1`/`ge2` = Gilbert-Elliott bursts, `b8` = 8 Mbit/s rate |
| role | `paziente` = patient PC, `ponte_zbook` = patient-side SRT bridge, `ponte_server` = server-side SRT bridge, `gateway` = gateway analysis; server folders are named `<variant>_<date>_<timestamp>` |

Server and bridge folders are matched to a patient run by timestamp (within 6 s).

## Campaigns

### 2026-10-23 — lab, no gateway

First complete chain: patient PC, AI server and headset on the lab cable. The gateway carried no traffic and served
only as NTP master (`chrony`, stratum 2); clock offset went from 1.8 s down to 0.03–0.20 ms. Nagle's algorithm was
found and disabled. Integrated laptop camera; the operator's left hand (mirrored as right hand in the headset).

| Run | Content | Duration |
|---|---|---|
| `prima_sincro_02` | synthetic images, no headset, clocks not yet synchronised | 60 s |
| `webcam_02` | camera and real hand, no headset | 60 s |
| `catena_01` | full chain with headset (SMOOTH) | 60 s |
| `sincro_fluida_01–03` | full chain, synchronised clocks, headset SMOOTH | 3 × 120 s |
| `sincro_diretta_01–03` | full chain, synchronised clocks, headset DIRECT | 3 × 120 s |

`clock_check/` has the offsets of all runs; `summary/` the results table of the day.

Results (median, p95 in brackets): frame → HAND at the PC (t1 → t11) 24.9 (26.0) ms; frame → JUDGEMENT
(t1 → t12) 42.5 (43.9) ms; server 23.0 ms (MediaPipe alone about 21 ms); PC ↔ server round trip 1.9 ms; hand shown
in the headset 34.1 ms (DIRECT) and 77.2 ms (SMOOTH).

### 2026-10-26 — gateway verification

First pass through the gateway (private alias addresses 10.66.x), no impairment. Gateway crossing about 0.03 ms;
camera limited to 12.5 frames/s. Only server-side and gateway-side data are available (the patient-side folders of
this day are not in the archive), so this day documents the gateway path and is not used for latency results.

### 2026-11-05 — gateway with netem

32 runs, 15:00–17:56. Server variants on the clean link (`imm-tf`, `imm-onnx`, `vid-tf`, `vid-onnx`,
`vid-onnx-fluida`), then `vid-onnx` over TCP and SRT (UDP 8767) with delay, jitter and loss. External USB camera
(SV-USB8MP02G-SFV, USB 2, 30 frames/s).

### 2026-11-06 — campus Wi-Fi and 5G hotspot, via Tailscale

No gateway. TCP and SRT over campus Wi-Fi (Tailscale relayed through DERP) and over a 5G phone hotspot (Tailscale
direct). 2 runs per network and transport.

### 2026-11-09 — second remote session

No gateway. Hotspot and Wi-Fi again, SRT on UDP 1234; first run without Tailscale (`hotspot5g_senzats_srt_01`).
Campus Wi-Fi without Tailscale had no direct path to the server.

### 2026-11-10 — Tailscale cost and SRT buffer

No gateway, 18 valid runs. 5G hotspot with and without Tailscale (cost of Tailscale ≈ 0), SRT receive latency fixed
at 75 / 100 / 125 ms and return 75 ms, repetitions on Wi-Fi. Minimum usable SRT buffer: 100 ms.

### 2026-11-11 — 72 automated runs through the gateway

18 netem profiles × {TCP, SRT} × 2 repetitions, alternating, 90 s each, 14:41–18:07, driven by
`software/AUTOMATICO/giornata_automatica.ps1`. Profiles in `software/AUTOMATICO/prove_punto3.csv`:

| Profile | netem (per direction) |
|---|---|
| 01 | none |
| 02 / 03 / 04 / 05 | delay 5 / 10 / 25 / 50 ms |
| 06 / 07 / 08 | delay 25 ms, jitter ± 5 / 10 / 20 ms |
| 09 / 10 / 11 / 12 | delay 25 ms, random loss 0.1 / 0.5 / 1 / 2 % |
| 13 / 14 | delay 25 ms, Gilbert-Elliott loss (mean 2.35 % / 6.45 %) |
| 15 / 16 / 17 | delay 25 ms, rate 20 / 10 / 8 Mbit/s |
| 18 | delay 25 ms, jitter ± 10 ms, loss 1 % |

All 72 runs are complete. `automation_logs/` holds the director's logs. With profile 14 the TCP session dropped in
both repetitions (no data reached the server for more than 10 s).

## Excluded runs

Not copied into `data/`; listed for transparency.

| Day | Run | Reason |
|---|---|---|
| 23 Oct | `prima_sincro_01` | made before the Nagle fix, server clock 1.8 s ahead |
| 23 Oct | `webcam_01` | interrupted |
| 5 Nov | `imm-tf_normale_01` (14:44) | first attempt, repeated at 15:00 (the repeat is kept) |
| 9 Nov | `wifits_srt_01` | session blocked for about 30 s |
| 10 Nov | `hotspot5g_srt_B125_01` (17:47) | after 4–5 s the mobile network carried nothing towards the PC for a few seconds and the bridge closed the session at 9 s; repeated at 17:50 (kept) |
| 10 Nov | `provagenerale` | rehearsal of the procedure, not a measurement |
| 11 Nov | `vid-onnx_normale_01` (14:34) | headset switched off; repeated immediately |
| 11 Nov | `srt_p12-r25p2_01` bridge at 17:08 | first bridge connection timed out after 9 s; repeated immediately |

Also excluded as a whole:

- **3 Nov** (preliminary netem tests): TCP only and a non-selective filter that also delayed the clock pings.
- **14–21 Oct**: development and acceptance tests on localhost and with a simulated gateway.
- **4 Nov**: development day (GPU/ONNX benchmarks, SRT prototype, loop-back tests).
- **12–13 Nov**: distribution package and rehearsal with swapped roles.
