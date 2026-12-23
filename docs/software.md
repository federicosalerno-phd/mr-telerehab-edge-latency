# Software

Snapshot of the code used to run and analyse the campaigns. Folder names are the original ones, so the relative
paths inside the code still work. Identifiers and comments are in Italian.

## Folder map

| Folder | Runs on | Role | Main entry points |
|---|---|---|---|
| `PC PAZIENTE` | patient PC (Windows) | camera capture, JPEG, FRAME over WebSocket/TCP 8765 (or to the local SRT bridge), HAND/JUDGEMENT reception, forwarding to the headset (UDP 5053/5054), clock pings (TCP 8766), per-run CSV | `pc_paziente.py`; `mano_finta.py` (headset check), `finto_visore.py` (headset emulator), `controlla_webcam.py`, `registra_video_mano.py` |
| `SERVER IA GPU` | AI server (Windows) | server used from 5 Nov: JPEG decode, MediaPipe Hand Landmarker in IMAGE or VIDEO mode, LSTM on TensorFlow or ONNX Runtime, clock service, per-run CSV | `server_ia.py --modalita-mano immagine\|video --motore-lstm tf\|onnx-cpu`; `client_prova.py`, `benchmark_server.py`, `benchmark_lstm.py`, `converti_lstm_onnx.py`, `tflite_a_onnx.py` |
| `SERVER IA` | AI server | earlier server, used up to 3 Nov (23 and 26 Oct campaigns): same protocol, IMAGE mode, TensorFlow LSTM | `server_ia.py` |
| `PONTE SRT` | patient PC and server | TCP ↔ SRT bridge (libsrt through `ctypes`), per-second SRT statistics | `ponte_srt.py zbook …` (patient side, listens on 127.0.0.1:8865), `ponte_srt.py server …` |
| `GATEWAY` | gateway (Linux) and analysis PC | gateway preparation, netem profiles, `tcpdump` captures; pcap parsing, matching of messages across NICs, day analysis, results tables, reports | on the gateway: `gw_controllo.sh`, `gw_prepara.sh`, `gw_netem.sh`, `02G-netem-plp.sh`, `cattura_gateway.sh`, `gw_ripristina.sh`; analysis: `analisi_gateway.py`, `analisi_giornata.py`, `tabella_risultati.py`, `report_netem.py` |
| `AUTOMATICO` | patient PC + gateway | director of the 72-run day: reads the run sheet, sets netem on the gateway for each run, starts bridges and patient runs | `giornata_automatica.ps1`, `gw_segue.py` (gateway side), `ponte_automatico.py`, `prove_punto3.csv`, `prove_senza_gw.csv` |
| `ORCHESTRATORE` | all | NTP set-up and per-run clock check | `configura_ntp.ps1`, `controllo_orologi.py` |
| `VISORE` | HoloLens 2 (Unity) | own C# scripts of the headset app: UDP receiver and protocol, DIRECT/SMOOTH playback, hand rendering, panel, menu scenes | `unity/Assets/Scripts/VisorePassivo/*.cs`, `unity/Assets/Scripts/Scenes/*.cs` |
| `environment` | — | pinned dependencies of the server/patient environment (Windows and Linux) | `requirements_server_cpu.txt`, `requirements_server_linux.txt`, `requirements_mediapipe.txt` |

Each Python module also has its own `requirements.txt`, a `README.md` (in Italian) and a `tests/` folder.

## Environments used

| Machine | OS | Python | Notes |
|---|---|---|---|
| AI server | Windows 11 | 3.12 | `SERVER IA GPU/requirements*.txt`; ONNX Runtime CPU for the `onnx` variants |
| Patient PC | Windows 11 | 3.12 | `PC PAZIENTE/requirements.txt`; OpenCV with DirectShow |
| Gateway | Linux Mint | system Python 3 | `iproute2` (`tc`, `ip`), `iptables`, `tcpdump`, `ethtool`, `chrony` |
| Analysis | Windows 11 | 3.12 | standard library for pcap parsing; `matplotlib` for figures |

## Running the tests

```powershell
cd "software/GATEWAY"
python -m unittest discover -s tests
```

The same works in `PC PAZIENTE`, `SERVER IA GPU`, `PONTE SRT`, `AUTOMATICO` and `ORCHESTRATORE`. Tests that need the
model weights, the SRT DLLs, a camera or the Unity project fail or are skipped without them.

## Models

The server loads its models from `SERVER IA GPU/modelli/` (not included):

| File | What | How to obtain |
|---|---|---|
| `hand_landmarker.task` | MediaPipe Hand Landmarker | Google MediaPipe model page (Apache 2.0) |
| `mano_rilevatore.onnx`, `mano_punti.onnx` | the two networks of the hand landmarker in ONNX | `tflite_a_onnx.py` from `hand_landmarker.task` |
| `model_real_4p_best.h5` | gesture LSTM: 5 LSTM layers (64-128-256-256-128, ReLU) + 4 Dense, 1.28 M parameters, window of 60 frames | project model, not yet cleared for publication |
| `lstm_gesti.onnx` | the same LSTM in ONNX | `converti_lstm_onnx.py` from the `.h5` |
| `riferimento_*.npz` | reference outputs for the conversion checks | `controllo_lstm.py`, `prova_mediapipe_onnx.py` |

## SRT library

`PONTE SRT/libreria_srt.py` loads `libsrt` 1.4.x from `PONTE SRT/srt_dll/` (Windows; the campaigns used the build
shipped with OBS Studio) or the system `libsrt*.so*` on Linux (environment variable `PLP_SRT_DLL` to override).
The binaries are not included.

## Headset app

The HoloLens 2 app is a Unity project (MRTK, XR Hands, Vuforia, Unity WebRTC packages). Only the scripts written for
this project are included. The passive mode used in the measurements is `VisorePassivo.cs`: it listens on UDP
5053/5054 on all interfaces, applies each HAND message either at the next scene update (DIRECT) or through an
anti-jitter buffer (SMOOTH, `RiproduzioneFluida.cs`), and returns a receipt with its own arrival/shown/send stamps.
