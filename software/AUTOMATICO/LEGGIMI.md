# AUTOMATICO: le 72 prove del punto 3 in automatico

Alternativa alla guida a mano (`plan/guida_punto3_passo_passo.md`): stessi programmi, stessi nomi, dati identici.
Guida d'uso: `plan/guida_punto3_automatica.md` (e `.pdf`). Niente qui modifica PC PAZIENTE, PONTE SRT o GATEWAY.

| File | Dove va | Cosa fa |
|---|---|---|
| `gw_segue.py` | GW, `~/plp/` (scp dal server) | aspetta i biglietti UDP del PC paziente (letti con tcpdump, porta 8799) e lancia `02G-netem-plp.sh`, `gw_netem.sh togli-netem/prova`, `cattura_gateway.sh`; Python 3.6+ |
| `giornata_automatica.ps1` | PC paziente, `C:\PLP\AUTOMATICO\` | il direttore (Windows PowerShell 5.1): per ogni prova cattura, ponte, `pc_paziente.py`, contatori TCP, controlli, foglio |
| `ponte_automatico.py` | PC paziente, `C:\PLP\AUTOMATICO\` | lancia `ponte_srt.py` com'è e lo ferma con un Ctrl+C simulato (file di stop) |
| `prove_punto3.csv` | PC paziente, `C:\PLP\AUTOMATICO\` | le 72 prove (rigenerabile con `genera_elenco.py`) |
| `finti/` | solo qui | `pc_paziente.py` e ponte finti per i collaudi |
| `tests/` | solo qui | collaudi |

**Dal 12/11 (Remoto):**
- `giornata_automatica.ps1 -SenzaGw -Rete <nome> -Server <ip> -Visore <ip>`: niente GW e niente catture, elenco
  `prove_senza_gw.csv` (4 prove, `{rete}_tcp_01`, `{rete}_srt_01`, ...); con un server Tailscale (100.64/10) i
  pacchetti SRT diventano da 1200 byte da soli (`-PacchettoByte` per sceglierli); colonna facoltativa `opzioni_ponte`.
- Cartelle del PC paziente e del ponte: per default quelle accanto alla cartella dello script (sul PC paziente
  `C:\PLP\...` come prima); Python = `.venv` del PC paziente, altrimenti `C:\PLP\PC PAZIENTE\.venv`.
- Foglio: `foglio_<nome dell'elenco senza "prove_">_<data>.csv` (con `prove_punto3.csv` resta `foglio_punto3_<data>.csv`).
- `gw_segue.py` prende le schede da `plp_gw.conf` accanto a sé (vedi `GATEWAY/plp_gw.conf.esempio`), se c'è.
- Guida e pacchetto per Remoto: `PACCHETTO\GUIDA_REMOTO.md`.

Biglietto `PLP1 <sessione> <numero> <ORDINE> [argomenti]`, risposta `PLP1 <sessione> <numero> OK|ERRORE <testo>`;
ordini `STATO`, `RETE togli|<argomenti 02G>`, `VERIFICA`, `CATTURA <nome> <secondi>`, `FINE <nome>`.

Collaudi (da questa cartella, circa un minuto; la parte PowerShell solo su Windows):

```powershell
..\rete6g\venv\Scripts\python.exe -m unittest discover -s tests -v
```

Prova a mano senza GW: in una finestra `python gw_segue.py --finto --ascolto presa --pc 127.0.0.1 --gw 127.0.0.1`,
nell'altra `giornata_automatica.ps1 -Gw 127.0.0.1 -Locale 127.0.0.1 -Secondi 2 -DurataCattura 4 ...` con
`-CartellaPaziente`/`-ScriptPonte` puntati ai finti (vedi `tests/test_ponte_e_giornata.py`).
