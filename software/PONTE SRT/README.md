# PONTE SRT — il WebSocket dell'app dentro SRT (UDP 1234), senza cambiare l'app

Due piccoli programmi "ponte", uno sullo ZBOOK e uno sul server IA, portano la connessione
dell'app (FRAME, MANO, GIUDIZIO) dentro un collegamento **SRT** (UDP + buffer di ricezione +
ritrasmissione dei pacchetti persi). L'app non cambia: `pc_paziente.py` si collega al ponte
locale invece che al server, `server_ia.py` riceve dal ponte come da un PC qualsiasi.

```
ZBOOK                                                          SERVER IA (10.66.2.2)
pc_paziente.py ─TCP─► ponte zbook ══════ SRT, UDP 1234 ══════► ponte server ─TCP─► server_ia.py
ws://127.0.0.1:8865/paziente                                                      (127.0.0.1:8765)
pc_paziente.py ──────── PING, TCP 8766, diretti (--host-orologio 10.66.2.2) ─────► server_ia.py
```

- **Buffer SRT = 2,5 × RTT** (`--multiplo-rtt`), minimo 20 ms (`--latenza-minima-ms`): l'RTT si
  misura a ogni prova con 3 collegamenti di prova e si scrive nel terminale. `--latenza-ms N` lo fissa.
- **Nessun pacchetto buttato**: dentro c'è un flusso TCP. Un pacchetto in ritardo ferma il flusso
  finché arriva (niente immagini rotte).
- Il ritorno (MANO, GIUDIZIO) ha un buffer suo, 20 ms di base (`--latenza-ritorno-ms`,
  `--ritorno-come-andata`).
- Statistiche SRT ogni secondo: `misure\<prova>_ponte_<zbook|server>_<data_ora>\ponte_srt.csv`
  (RTT, pacchetti persi, ritrasmessi, buffer, byte) + `ponte_info.json` (RTT misurato, latenze, totali).

Serve solo Python 3.11+ (nessun pacchetto) e `srt_dll\libsrt.dll` + `srt_dll\libmbedcrypto.dll`
(libsrt 1.4.2, copiate da OBS Studio del server, licenze MPL-2.0 e Apache-2.0).

## Comandi (dettagli e scenari: `plan\srt_20261104.md`, §11)

Server IA (prima `server_ia.py` come sempre, sulla 8765):

    cd "C:\Users\user\Desktop\PLP-XR\PONTE SRT"
    ..\rete6g\venv\Scripts\python.exe ponte_srt.py server --ascolta 10.66.2.2

ZBOOK (una volta per prova, con il nome della prova):

    cd "C:\PLP\PONTE SRT"
    "C:\PLP\PC PAZIENTE\.venv\Scripts\python.exe" ponte_srt.py zbook --server 10.66.2.2 --nome-prova srt_perdita1_01

ZBOOK, poi l'app (cartella `C:\PLP\PC PAZIENTE`):

    .venv\Scripts\python.exe pc_paziente.py --server ws://127.0.0.1:8865/paziente --host-orologio 10.66.2.2 --camera 0 --backend dshow --visore 169.254.58.146 --nome-prova srt_perdita1_01 --secondi 90

Controllo: `python -m unittest discover -s tests` → `OK` (i test veri usano la dll di `srt_dll\`).
