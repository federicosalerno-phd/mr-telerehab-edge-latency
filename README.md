<h1 align="center">Latency of mixed-reality tele-rehabilitation with edge AI</h1>

<p align="center">
  <b>Per-frame measurements and measurement software</b><br>
  A HoloLens 2, a patient PC and an edge server with hand tracking and a gesture classifier,<br>
  timed frame by frame on emulated and real networks.
</p>

<p align="center">
  <a href="LICENSE-DATA"><img alt="Data: CC BY 4.0" src="https://img.shields.io/badge/data-CC%20BY%204.0-4f7a94"></a>
  <a href="LICENSE"><img alt="Code: MIT" src="https://img.shields.io/badge/code-MIT-4f7a94"></a>
  <a href="#cite"><img alt="Article: in preparation" src="https://img.shields.io/badge/article-in%20preparation-8a8781"></a>
</p>

<p align="center">
  <a href="#what-is-measured">What is measured</a> ·
  <a href="#campaigns">Campaigns</a> ·
  <a href="#repository">Repository</a> ·
  <a href="#use-the-data">Use the data</a> ·
  <a href="#cite">Cite</a>
</p>

<table align="center">
  <tr>
    <td align="center" width="150"><h3>7</h3>campaign days</td>
    <td align="center" width="150"><h3>145</h3>runs</td>
    <td align="center" width="150"><h3>364,494</h3>frames</td>
    <td align="center" width="150"><h3>355,909</h3>judgements</td>
    <td align="center" width="150"><h3>18</h3>network profiles</td>
  </tr>
</table>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/overview_dark.png">
    <img src="assets/overview_light.png" width="100%" alt="Overview of the system: a camera films the hand, the patient PC sends each image as a FRAME to the edge server through the network under test (campus Wi-Fi, cellular hotspot or lab gateway with netem); the server returns a HAND from MediaPipe, which the PC forwards to the HoloLens 2, and a JUDGEMENT from the LSTM classifier. The patient PC, the gateway and the server each write their own folders of data/<campaign>/">
  </picture>
</p>

A patient PC films the hand at 30 frames/s and sends each image to an edge server as a `FRAME`. The server tracks
the hand with MediaPipe and returns its 21 landmarks as a `HAND`, which the PC forwards to a HoloLens 2. A long
short-term memory (LSTM) network classifies the last 60 frames as one of six exercise gestures and returns a
`JUDGEMENT`. The three messages share one connection, over TCP or over SRT.

## What is measured

Every frame is stamped at up to twelve points, t<sub>1</sub> to t<sub>12</sub>, on the PC, on both sides of the
gateway and on the server. The headset returns a receipt for every hand it shows.

| Latency | From | To |
|---|---|---|
| Hand | `FRAME` leaves the PC, t<sub>1</sub> | `HAND` reaches the PC, t<sub>11</sub> |
| Perceived | `FRAME` leaves the PC, t<sub>1</sub> | `HAND` reaches the headset |
| Judgement | `FRAME` leaves the PC, t<sub>1</sub> | `JUDGEMENT` reaches the PC, t<sub>12</sub> |

Timestamps, clock synchronisation and derived quantities are described in
[docs/measurement_method.md](docs/measurement_method.md).

## Campaigns

Seven days in the lab, from 23 October to 11 November 2026. The operator's hand follows the exercises that the
server proposes in turn, 30 s each.

| Day | Link | What changes between runs | Runs |
|---|---|---|---:|
| 23&nbsp;Oct | lab cable | headset mode, DIRECT or SMOOTH | 9 |
| 26&nbsp;Oct | lab gateway | first pass through the gateway, server and gateway data only | 2 |
| 5&nbsp;Nov | lab gateway with `netem` | four inference settings; delay, jitter, loss; TCP and SRT | 32 |
| 6&nbsp;Nov | campus Wi-Fi, cellular hotspot | TCP and SRT through Tailscale | 8 |
| 9&nbsp;Nov | campus Wi-Fi, cellular hotspot | second session, hotspot also without Tailscale | 6 |
| 10&nbsp;Nov | cellular hotspot | with and without Tailscale; SRT receive buffers | 18 |
| 11&nbsp;Nov | lab gateway with `netem` | 18 network profiles, TCP and SRT, two runs each | 72 |

The 145 runs are those with patient-side data, all days but 26 October. Run names, profiles and the runs left out
are listed in [docs/campaigns.md](docs/campaigns.md).

On 5 and 11 November a Linux gateway between the PC and the server applied `netem` to the video traffic in both
directions: delay of 5 to 50 ms, jitter of ±5 to ±20 ms, random loss of 0.1 to 2%, Gilbert-Elliott loss and rate
limits of 20, 10 and 8 Mbit/s in the 18 profiles of 11 November. The configuration applied is saved with every run.

The scheme shows two consecutive camera images, each cut into the 25 packets of its `FRAME`, as they reach the
gateway and as they leave it under profiles 07 (jitter), 12 and 13 (loss), 15 and 17 (rate limit) of 11 November.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/netem_dark.png">
    <img src="assets/netem_light.png" width="90%" alt="Effect of the netem conditions on a FRAME, on a time axis in milliseconds. Each FRAME is a camera image of the hand cut into 25 horizontal strips, one per packet, each drawn at the instant at which its packet passes. Arrival: all packets together, 33.3 ms between two FRAMEs. Jitter of 10 ms on a delay of 25 ms: the packets leave in blocks, in order. Loss, random at 2% and Gilbert-Elliott: the strips of the dropped packets are missing. Rate limits of 20 and 8 Mbit/s: the packets leave one after the other from a queue, over 13.4 and 33.6 ms">
  </picture>
</p>

## Repository

| Folder | Content | Licence |
|---|---|---|
| [`data/`](data/) | CSV and JSON files of every run (464 MB); [`MANIFEST.csv`](data/MANIFEST.csv) with size and SHA-256 of each file | CC&nbsp;BY&nbsp;4.0 |
| [`software/`](software/) | code that ran the measurements: patient PC, edge server, SRT bridges, gateway, headset scripts | MIT |
| [`docs/`](docs/) | measurement method, campaigns, data dictionary, CSV columns, software map | CC&nbsp;BY&nbsp;4.0 |
| [`reports/`](reports/) | lab reports written during the campaigns, in Italian | CC&nbsp;BY&nbsp;4.0 |
| [`examples/`](examples/) | Python loader that pairs the folders of a run, with one example | MIT |

```
data/2026-11-11_gateway_72-runs/
├── patient_pc/             frames sent, messages received, headset receipts, clock pings
├── ai_server/              server times of every frame, judgements
├── srt_bridge_client/      SRT statistics per second, patient side
├── srt_bridge_server/      SRT statistics per second, server side
├── gateway_analysis/       timestamps of every message on the two sides of the gateway
└── gateway_capture_meta/   netem configuration applied to each run
```

Code identifiers, CSV columns and lab reports are in Italian, as they were produced.
[docs/data_dictionary.md](docs/data_dictionary.md) and [docs/csv_columns.md](docs/csv_columns.md) translate every
column.

## Use the data

```
pip install -r requirements.txt
python examples/latency_per_run.py 2026-11-11
```

```
run                                transport  frames  median (ms)  p95 (ms)
srt_normale_01                     SRT          2694         57.5      60.8
srt_normale_02                     SRT          2693         57.8      62.0
srt_p02-r5_01                      SRT          2696         80.1      84.4
...
```

The loader pairs the patient, server, bridge and gateway folders of a run and returns its tables with times in
milliseconds:

```python
import sys
sys.path.insert(0, "examples")
import telerehab_data as td

# one run with 25 ms of delay and 1% loss, over SRT
run = next(r for r in td.load_runs() if r.name == "srt_p11-r25p1_01")
hands = run.hands()   # one row per HAND received by the PC
print(run.transport, run.netem.loss_pct, hands["perceived_ms"].median())
```

## Not included

| Item | Reason | In its place |
|---|---|---|
| Packet captures of the gateway, 20.6 GB | they hold the video of the operator's hand | SHA-256 of each capture and the timestamps extracted from it |
| Model weights and the SRT library | third-party files | description in [docs/software.md](docs/software.md) |
| Unity project of the headset app | third-party assets | own C# scripts in `software/VISORE/` |

No patient took part in the measurements: the hand in the video is the operator's. Addresses, host names and
personal names were replaced in every text file before publication, as described in
[docs/privacy.md](docs/privacy.md).

## Cite

The article is in preparation for *Computers* (MDPI). Its reference and the DOI of this repository will be added
here.

> Salerno, F.; Parato, C.; Ulrich, L.; Marullo, G.; Moos, S.; Vezzetti, E. Network and inference latency in mixed-reality
> tele-rehabilitation with edge artificial intelligence. *Computers*, in preparation.

Metadata for reference managers are in [CITATION.cff](CITATION.cff).

## Licence and credits

Data, reports and documentation are released under [CC BY 4.0](LICENSE-DATA), code under the [MIT licence](LICENSE).
Carlo Parato wrote the measurement software and carried out the campaigns.

This work is co-funded by the European Union under Grant Agreement 101191936 (SUSTAIN-6G). Views and opinions
expressed are those of the authors only and do not necessarily reflect those of the European Union or the SNS-JU
(granting authority). Neither the European Union nor the granting authority can be held responsible for them.
