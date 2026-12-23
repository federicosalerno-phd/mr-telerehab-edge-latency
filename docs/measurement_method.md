# Measurement method

## Message flow

The patient PC sends one **FRAME** per camera image (JPEG). For every frame the AI server returns a **HAND** message
(21 MediaPipe joints, the graphics loop) and, when the LSTM window is full, a **JUDGEMENT** message (exercise,
gesture, outcome, confidence; the neural-network loop). The patient PC forwards each HAND to the HoloLens 2 over the
USB-C link (UDP 5053/5054); the headset answers with a receipt.

In the original code and data the messages are called `FRAME`, `MANO` (hand) and `GIUDIZIO` (judgement).

## Timestamps

Every interval is computed on **one clock**. Each machine stamps its own events with a nanosecond wall clock
(`*_ns` columns); intervals are stored in microseconds (`*_us`).

| Instant | Where | Clock | Event |
|---|---|---|---|
| t1 | patient PC | PC | FRAME leaves (after capture, compression and the send queue) |
| t2 | gateway, patient-side NIC (`eno1`) | gateway | FRAME enters the gateway |
| t3 | gateway, server-side NIC (`ens1`) | gateway | FRAME leaves towards the server, after `netem` |
| t4 | AI server | server | FRAME received |
| t5 | AI server | server | HAND sent (MediaPipe, 21 joints) |
| t6 | AI server | server | JUDGEMENT sent (LSTM over 60 frames) |
| t7 / t8 | gateway, `ens1` | gateway | HAND / JUDGEMENT enter the gateway |
| t9 / t10 | gateway, `eno1` | gateway | HAND / JUDGEMENT leave towards the PC, after `netem` |
| t11 / t12 | patient PC | PC | HAND / JUDGEMENT received |
| shown | headset | estimated | hand placed in the scene |

Additional patient-side instants: `t_cattura_ns` (frame captured), `t_pronta_ns` (JPEG ready), `t_inoltro_ns`
(hand forwarded to the headset), `t_ricevuta_ns` (headset receipt received).

`tcpdump` sees outgoing packets **after** `netem`, so the emulated delay falls inside t2 → t3 (towards the server) and
t7 → t9 (towards the PC), and packets dropped by `netem` never appear in the captures.

Without the gateway (6, 9, 10 Nov) only t1, t4–t6 and t11/t12 exist.

## Derived quantities

| Quantity | Definition |
|---|---|
| graphics loop | t11 − t1 (PC clock) |
| neural-network loop | t12 − t1 (PC clock) |
| server time | t5 − t4 (HAND) and t6 − t4 (JUDGEMENT), server clock; split into wait, JPEG decode, MediaPipe, scene and LSTM in `server_frame.csv` / `server_giudizi.csv` |
| gateway crossing | t3 − t2 and t9 − t7 (gateway clock) |
| one-way segments (PC → gateway, gateway → server, ...) | **estimates**: half of the round trip measured on the same clock pair; they assume symmetric paths |
| perceived latency | (t_inoltro − t1) + ½ · (PC ↔ headset round trip from the receipts). The headset clock is not synchronised, so this is an estimate; the USB-C round trip is about 2.5 ms, so the error is at most about 1 ms |
| hand shown in the headset | perceived latency + the wait inside the headset before the hand enters the scene. In DIRECT mode this is the wait for the next scene update; in SMOOTH mode it also includes the anti-jitter buffer. Rendering adds at least one display frame (16.7 ms at 60 Hz), not measured |

Statistics in the reports are median, p95, mean and standard deviation over all frames of the runs of a scenario.

## Clocks

- **NTP.** On the gateway days the gateway runs `chrony` as master; the server and the patient PC are its clients
  (`software/ORCHESTRATORE/configura_ntp.ps1`).
- **Per-run offset.** During each run the patient PC sends clock pings to the server on a separate TCP connection
  (port 8766) that bypasses `netem`. Each ping has four stamps t_a (PC send), t_b (server receive), t_c (server
  send), t_d (PC receive): round trip = (t_d − t_a) − (t_c − t_b), offset = ((t_b − t_a) + (t_c − t_d)) / 2
  (`paziente_ping.csv`). The gateway sees the same pings and derives its offsets to both ends (`gateway_ping.csv`).
  `software/ORCHESTRATORE/controllo_orologi.py` reports offset, uncertainty and drift per run.
- Before 23 Oct the server clock was 1.8 s off; runs before the correction are excluded.

## Network emulation (gateway days)

- `netem` on both gateway NICs, filtered to the application traffic only: TCP 8765 (video over TCP) and the SRT UDP
  port (8767 on 5–6 Nov, 1234 from 9 Nov). The clock pings (8766) are never delayed.
- Delay is **per direction**: added RTT = 2 × delay.
- Jitter keeps packets in order (`rate 10gbit`, FIFO), as in the group's scripts; for this reason the mean delay grows
  slightly more than the nominal value with large jitter.
- Loss: random (`loss p%`) or Gilbert-Elliott bursts (`loss gemodel`).
- Rate limit: `rate N mbit` with queue `limit` = rate · (2.5 · RTT + delay + 4 · jitter) / (1374 B · 8), rounded up,
  RTT = 2 · delay + 2 ms.
- The `tc` and `iptables` state actually applied is saved with every capture (`gateway_capture_meta/*/stato_gateway.txt`)
  and checked by the report ("netem check").

The 18 profiles of 11 Nov are in `software/AUTOMATICO/prove_punto3.csv`.

## Video transport

- **TCP**: WebSocket over TCP 8765, Nagle disabled.
- **SRT**: a TCP ↔ SRT bridge on each side (`software/PONTE SRT`). The patient-side bridge listens on
  127.0.0.1:8865 and opens one SRT session (caller) to the server-side bridge (listener); the same session carries
  FRAMEs one way and HAND/JUDGEMENT the other. Receive latency towards the server = 2.5 × median RTT of three
  probes (minimum 20 ms); return latency 20 ms; TLPKTDROP off; payload 1200 B when crossing Tailscale.

## Run validity

Every run folder has a `run_info.json` with parameters, software versions, camera, clock offsets, a summary and an
`avvisi` (warnings) list. The day analysis (`analisi_giornata.py`) marks a run invalid when, for example, traffic
appears in only one direction, a side has no messages, gateway times are negative, captures are truncated or files
are missing. `riepilogo_prove.csv` in `gateway_analysis/` gives `valida` and `esclusione` per run. Read the warnings
before the numbers.

## Known limits

- The camera's internal delay is not measured: the chain starts at capture (`t_cattura_ns`) or at t1.
- One-way segments are estimates and assume symmetric paths; with asymmetric impairment they are biased.
- Display rendering in the headset (at least one frame at 60 Hz) is not included in the perceived latency.
- Without the gateway the network path is not observed directly; Tailscale on campus Wi-Fi was relayed (DERP).
