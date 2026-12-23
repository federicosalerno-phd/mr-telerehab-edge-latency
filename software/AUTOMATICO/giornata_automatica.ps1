<#
.SYNOPSIS
  Le 72 prove del punto 3 in automatico: il PC paziente fa da direttore, il GW (gw_segue.py) esegue.

.DESCRIPTION
  Fa per ogni prova quello che a mano si fa con la guida: cambia netem sul GW a ogni blocco e lo
  controlla, accende il ponte SRT, avvia la cattura sul GW, lancia pc_paziente.py con gli stessi
  argomenti di ProvaTcp/ProvaSrt (contatori TCP prima e dopo), ferma il ponte, aspetta la fine della
  cattura, fa i tre controlli e scrive il foglio. Stessi programmi e stessi nomi della guida a mano:
  i dati sono identici. Si lancia in Z1 dopo la preparazione (passi 1-8 della guida):

      powershell -ExecutionPolicy Bypass -File C:\PLP\AUTOMATICO\giornata_automatica.ps1 -Camera $cam

  Durante le prove: tasto P = pausa alla fine della prova in corso. Se un controllo non torna chiede
  R (ripeti con lo stesso nome), A (avanti) o F (fermati). Per ripartire da una prova: -DaProva 35.

  SENZA GW (-SenzaGw): niente netem e niente catture; per ogni prova del file prove_senza_gw.csv accende il
  ponte SRT, lancia pc_paziente.py verso -Server e fa gli stessi controlli. "{rete}" nei nomi delle prove
  diventa il valore di -Rete (es. -Rete remoto-wifi -> remoto-wifi_tcp_01):

      powershell -ExecutionPolicy Bypass -File giornata_automatica.ps1 -SenzaGw -Camera $cam -Visore $visore -Server $server -Rete remoto-wifi

  Con un server Tailscale (100.64.x-100.127.x) i pacchetti SRT diventano da 1200 byte da soli (-PacchettoByte
  per sceglierli). Con il GW in modo nat (server lontano) -RttBaseMs <RTT di Internet> sposta il controllo
  "netem non tocca SRT?" dell'RTT di base. Le cartelle del PC paziente e del ponte sono quelle accanto alla cartella di questo script
  (sul PC paziente C:\PLP\PC PAZIENTE e C:\PLP\PONTE SRT); il Python è quello del .venv del PC paziente.
#>
param(
    [int]$DaProva = 1,
    [int]$AProva = 0,
    [Parameter(Mandatory = $true)]
    [int]$Camera,
    [int]$Secondi = 90,
    [int]$DurataCattura = 120,
    [string]$Elenco = "",
    [string]$CartellaPaziente = "",
    [string]$CartellaPonte = "",
    [string]$Python = "",
    [string]$ScriptPaziente = "pc_paziente.py",
    [string]$ScriptPonte = "",
    [string]$Gw = "10.66.1.2",
    [string]$Locale = "10.66.1.1",
    [int]$PortaGw = 8799,
    [int]$PortaLocale = 8798,
    [string]$Server = "10.66.2.2",
    [string]$Visore = "169.254.58.146",
    [switch]$SenzaGw,
    [string]$Rete = "",
    [int]$PacchettoByte = 0,
    [double]$RttBaseMs = 0,
    [string]$CartellaRisultati = "",
    [ValidateSet("chiedi", "ferma", "avanti")]
    [string]$SeProblema = "chiedi",
    [switch]$SenzaBip
)

$ErrorActionPreference = "Stop"
$Cartella = $PSScriptRoot
$Radice = Split-Path $Cartella -Parent
if (-not $CartellaPaziente) {
    $CartellaPaziente = if (Test-Path (Join-Path $Radice "PC PAZIENTE")) { Join-Path $Radice "PC PAZIENTE" } else { "C:\PLP\PC PAZIENTE" }
}
if (-not $CartellaPonte) {
    $CartellaPonte = if (Test-Path (Join-Path $Radice "PONTE SRT")) { Join-Path $Radice "PONTE SRT" } else { "C:\PLP\PONTE SRT" }
}
if (-not $Python) {
    # il .venv del PC paziente, poi quello di Server_IA accanto (pacchetto per Remoto: serve anche al PC paziente),
    # poi quello dello ZBook
    $Python = Join-Path $CartellaPaziente ".venv\Scripts\python.exe"
    $diServer = Join-Path (Split-Path $Radice -Parent) "Server_IA\.venv\Scripts\python.exe"
    if (-not (Test-Path $Python) -and (Test-Path $diServer)) { $Python = $diServer }
    if (-not (Test-Path $Python)) { $Python = "C:\PLP\PC PAZIENTE\.venv\Scripts\python.exe" }
}
if (-not $Elenco) { $Elenco = Join-Path $Cartella $(if ($SenzaGw) { "prove_senza_gw.csv" } else { "prove_punto3.csv" }) }
if (-not $ScriptPonte) { $ScriptPonte = Join-Path $CartellaPonte "ponte_srt.py" }
$Oggi = Get-Date -Format "yyyyMMdd"
if (-not $CartellaRisultati) { $CartellaRisultati = $Cartella }
$CartellaRegistri = Join-Path $CartellaRisultati "registri_$Oggi"
$NomeFoglio = [System.IO.Path]::GetFileNameWithoutExtension($Elenco) -replace '^prove_', ''
$Foglio = Join-Path $CartellaRisultati "foglio_$($NomeFoglio)_$Oggi.csv"
# Pacchetti SRT: quelli scelti, oppure 1200 byte verso un indirizzo Tailscale (100.64.0.0/10, MTU 1280)
$PacchettoSrt = $PacchettoByte
$ottetti = $Server.Split('.')
if ($PacchettoSrt -le 0 -and $ottetti.Count -eq 4 -and $ottetti[0] -eq '100' -and [int]$ottetti[1] -ge 64 -and [int]$ottetti[1] -le 127) {
    $PacchettoSrt = 1200
}
$script:ReteBlocco = $null
$FileContatori = Join-Path $CartellaPaziente "misure\tcp_ritrasmessi.txt"
$Sessione = "{0:x8}" -f (Get-Random -Minimum 0 -Maximum 2147483647)
$script:Numero = 0
$script:PausaChiesta = $false
$env:PYTHONIOENCODING = "utf-8"          # i registri dei programmi in UTF-8 (solo per questo script)

# ------------------------------------------------------------------ scrivere sul terminale

function Scrivi([string]$Testo, [string]$Colore = "Gray") {
    Write-Host ("{0}  {1}" -f (Get-Date -Format "HH:mm:ss"), $Testo) -ForegroundColor $Colore
}

function Bip([int[]]$Frequenze, [int]$Durata) {
    if ($SenzaBip) { return }
    foreach ($f in $Frequenze) {
        try { [Console]::Beep($f, $Durata) } catch { }
    }
}

function Guarda-Tasti {
    # P = pausa alla fine della prova; funziona solo con una tastiera vera (non nei collaudi)
    try {
        while ([Console]::KeyAvailable) {
            $tasto = [Console]::ReadKey($true)
            if ($tasto.KeyChar -eq 'p' -or $tasto.KeyChar -eq 'P') {
                $script:PausaChiesta = $true
                Scrivi "Pausa chiesta: mi fermo alla fine di questa prova." "Yellow"
            }
        }
    } catch [System.InvalidOperationException] { }
}

# ------------------------------------------------------------------ biglietti per il GW

$Udp = $null
function Apri-Udp {
    $locale = New-Object System.Net.IPEndPoint ([System.Net.IPAddress]::Parse($Locale)), $PortaLocale
    $script:Udp = New-Object System.Net.Sockets.UdpClient $locale
    $script:Udp.Client.ReceiveTimeout = 1000
    try { [void]$script:Udp.Client.IOControl(-1744830452, [byte[]](0, 0, 0, 0), $null) } catch { }   # niente errori da ICMP
    $script:DestinazioneGw = New-Object System.Net.IPEndPoint ([System.Net.IPAddress]::Parse($Gw)), $PortaGw
}

function Chiedi-Gw([string]$Ordine, [int]$AttesaS) {
    # Manda un ordine al GW e aspetta la risposta; rimanda lo stesso biglietto ogni secondo.
    $script:Numero++
    $biglietto = [System.Text.Encoding]::ASCII.GetBytes("PLP1 $Sessione $($script:Numero) $Ordine")
    while ($script:Udp.Available -gt 0) {          # risposte vecchie (doppioni di ordini lunghi): via
        $da = New-Object System.Net.IPEndPoint ([System.Net.IPAddress]::Any), 0
        try { [void]$script:Udp.Receive([ref]$da) } catch [System.Net.Sockets.SocketException] { break }
    }
    $limite = (Get-Date).AddSeconds($AttesaS)
    $prossimoPunto = (Get-Date).AddSeconds(15)
    while ((Get-Date) -lt $limite) {
        [void]$script:Udp.Send($biglietto, $biglietto.Length, $script:DestinazioneGw)
        try {
            $da = New-Object System.Net.IPEndPoint ([System.Net.IPAddress]::Any), 0
            $dati = $script:Udp.Receive([ref]$da)
            $testo = [System.Text.Encoding]::UTF8.GetString($dati)
            if ($testo -match "^PLP1 $Sessione $($script:Numero) (OK|ERRORE) ?(.*)$") {
                return [pscustomobject]@{ Ok = ($Matches[1] -eq "OK"); Testo = $Matches[2] }
            }
        } catch [System.Net.Sockets.SocketException] { }
        Guarda-Tasti
        if ((Get-Date) -gt $prossimoPunto) {
            Write-Host "." -NoNewline
            $prossimoPunto = (Get-Date).AddSeconds(15)
        }
    }
    return $null
}

function Gw-Obbligatorio([string]$Ordine, [int]$AttesaS) {
    $risposta = Chiedi-Gw $Ordine $AttesaS
    if ($null -eq $risposta) {
        return [pscustomobject]@{ Ok = $false; Testo = "il GW non risponde da $AttesaS s (gw_segue.py e' acceso nella finestra GW?)" }
    }
    return $risposta
}

# ------------------------------------------------------------------ programmi del PC paziente

function Contatori-Tcp([string]$Nome) {
    # identica alla funzione Tcp della guida a mano (stesso file, stessa riga)
    $n = @(netstat -s -n -p tcp | Select-String 'Segment' | ForEach-Object { [int64](($_.Line -split '=')[-1].Trim()) })
    "$Nome;$(Get-Date -Format s);$($n -join ';')" | Tee-Object -FilePath $FileContatori -Append | Out-Null
}

function Avvia([string]$Programma, [string]$Argomenti, [string]$CartellaLavoro, [string]$Registro) {
    $p = Start-Process -FilePath $Programma -ArgumentList $Argomenti -WorkingDirectory $CartellaLavoro `
        -RedirectStandardError $Registro -RedirectStandardOutput "$Registro.out" -NoNewWindow -PassThru
    $null = $p.Handle                    # senza questo PowerShell 5.1 perde il codice di uscita
    return $p
}

function Leggi-Testo([string]$Percorso) {
    if (-not (Test-Path $Percorso)) { return "" }
    $flusso = [System.IO.File]::Open($Percorso, 'Open', 'Read', 'ReadWrite')
    try {
        $lettore = New-Object System.IO.StreamReader ($flusso, [System.Text.Encoding]::UTF8)
        return $lettore.ReadToEnd()
    } finally { $flusso.Close() }
}

function Segui([System.Diagnostics.Process]$Processo, [string]$Registro, [int]$MassimoS) {
    # Mostra le righe del programma mentre gira; lo ferma se supera MassimoS. Restituisce tutto il testo.
    $mostrati = 0
    $limite = (Get-Date).AddSeconds($MassimoS)
    while (-not $Processo.HasExited) {
        Start-Sleep -Milliseconds 300
        $testo = Leggi-Testo $Registro
        $fine = $testo.LastIndexOf("`n")
        if ($fine -ge $mostrati) {
            $nuovo = $testo.Substring($mostrati, $fine + 1 - $mostrati)
            foreach ($riga in ($nuovo -split "`r?`n")) { if ($riga) { Write-Host "    | $riga" } }
            $mostrati = $fine + 1
        }
        Guarda-Tasti
        if ((Get-Date) -gt $limite) {
            Scrivi "Il programma gira da piu' di $MassimoS s: lo fermo." "Red"
            Stop-Process -Id $Processo.Id -Force -ErrorAction SilentlyContinue
            break
        }
    }
    $Processo.WaitForExit()
    $testo = Leggi-Testo $Registro
    if ($testo.Length -gt $mostrati) {
        foreach ($riga in ($testo.Substring($mostrati) -split "`r?`n")) { if ($riga) { Write-Host "    | $riga" } }
    }
    return $testo
}

function Aspetta-Riga([System.Diagnostics.Process]$Processo, [string]$Registro, [string]$Cerca, [int]$MassimoS) {
    $limite = (Get-Date).AddSeconds($MassimoS)
    while ((Get-Date) -lt $limite) {
        if ((Leggi-Testo $Registro).Contains($Cerca)) { return $true }
        if ($Processo.HasExited) { return $false }
        Start-Sleep -Milliseconds 200
    }
    return $false
}

function Ferma-Ponte($Ponte, [string]$FileStop) {
    if ($null -eq $Ponte) { return "" }
    New-Item -ItemType File -Path $FileStop -Force | Out-Null      # = Ctrl+C nella finestra del ponte
    if (-not $Ponte.WaitForExit(20000)) {
        Stop-Process -Id $Ponte.Id -Force -ErrorAction SilentlyContinue
        return "ponte fermato a forza (non ha risposto al Ctrl+C)"
    }
    return ""
}

# ------------------------------------------------------------------ una prova

function Controlla([pscustomobject]$Prova, [string]$TestoPaziente, [string]$TestoPonte, [int]$Codice) {
    $problemi = New-Object System.Collections.Generic.List[string]
    $note = New-Object System.Collections.Generic.List[string]
    $r = [ordered]@{ frame = $null; ricevute = $null; ping = $null; rtt = $null; latenza = $null }
    if ($TestoPaziente -match "Frame inviati (\d+)") { $r.frame = [int]$Matches[1] }
    if ($TestoPaziente -match "ricevute del visore (\d+) \+ (\d+)") { $r.ricevute = [int]$Matches[1] + [int]$Matches[2] }
    if ($TestoPaziente -match "PING: \d+ sulla connessione (\S+)") { $r.ping = $Matches[1] }
    if ($Codice -ne 0) { $problemi.Add("pc_paziente.py finito con codice $Codice (1 = non partito, 2 = prova non completa)") }
    if ($null -eq $r.frame) { $problemi.Add("nessun riepilogo 'Frame inviati'") }
    elseif ($r.frame -lt [int]$Prova.soglia_frame) { $problemi.Add("frame inviati $($r.frame), meno di $($Prova.soglia_frame)") }
    elseif ($r.frame -lt 2650) { $note.Add("frame $($r.frame): normale con perdita o banda stretta in TCP") }
    if ($null -eq $r.ricevute -or $r.ricevute -eq 0) { $problemi.Add("ricevute del visore 0: visore acceso, app PLP 2.0 su PASSIVE (non sul menu), DIRECT, mano scelta, strada del passo 2?") }
    if ($r.ping -ne "separata") { $problemi.Add("riga PING non 'sulla connessione separata' ($($r.ping))") }
    if ($Prova.tipo -eq "SRT") {
        if ($TestoPonte -match "RTT misurato ([\d.]+) ms .*latenza andata (\d+) ms") {
            $r.rtt = $Matches[1]; $r.latenza = [int]$Matches[2]       # testo com'e', col punto
            # -RttBaseMs (GW in modo nat, server lontano): l'RTT di Internet si aggiunge a quello atteso, con il 10 % di tolleranza
            $minimo = [double]$Prova.rtt_min_ms
            if ($RttBaseMs -gt 0 -and $minimo -gt 0) { $minimo = [math]::Round($minimo + 0.9 * $RttBaseMs, 1) }
            $massimo = $null
            if ($Prova.rtt_max_ms -ne "") { $massimo = [double]$Prova.rtt_max_ms + 1.1 * $RttBaseMs }
            if ([double]$r.rtt -lt $minimo) {
                $problemi.Add("RTT del ponte $($r.rtt) ms, atteso almeno $($minimo): netem non tocca SRT?")
            } elseif ($null -ne $massimo -and [double]$r.rtt -gt $massimo) {
                $note.Add("RTT $($r.rtt) ms sopra l'atteso ($([math]::Round($massimo, 1)))")
            }
        } else {
            $problemi.Add("il ponte non ha scritto 'RTT misurato' (SRT non collegato?)")
        }
    }
    return [pscustomobject]@{ Valori = $r; Problemi = $problemi; Note = $note }
}

function Esegui-Prova([pscustomobject]$Prova) {
    $nome = $Prova.nome
    $inizio = Get-Date
    $registro = Join-Path $CartellaRegistri "$($nome)_$(Get-Date -Format HHmmss)"
    $ponte = $null
    $testoPonte = ""
    $problemiProva = New-Object System.Collections.Generic.List[string]
    $fileStop = "$registro.stop"
    try {
        if ($Prova.tipo -eq "SRT") {
            $extra = ""
            if ($PacchettoSrt -gt 0) { $extra += " --pacchetto-byte $PacchettoSrt" }
            if ($Prova.PSObject.Properties['opzioni_ponte'] -and $Prova.opzioni_ponte) { $extra += " $($Prova.opzioni_ponte)" }
            $argomenti = ('"{0}" --ponte "{1}" --file-stop "{2}" -- zbook --server {3} --porta-srt 1234 --nome-prova {4}{5}' -f `
                (Join-Path $Cartella "ponte_automatico.py"), $ScriptPonte, $fileStop, $Server, $nome, $extra)
            $ponte = Avvia $Python $argomenti $CartellaPonte "$registro.ponte.txt"
            if (-not (Aspetta-Riga $ponte "$registro.ponte.txt" "Ponte ZBOOK pronto" 30)) {
                return [pscustomobject]@{ Ok = $false; Motivo = "il ponte SRT non e' partito: $((Leggi-Testo "$registro.ponte.txt").Trim())" }
            }
            Scrivi "Ponte SRT pronto." "DarkGray"
        }
        if (-not $SenzaGw) {
            $cattura = Gw-Obbligatorio "CATTURA $nome $DurataCattura" 40
            if (-not $cattura.Ok) { return [pscustomobject]@{ Ok = $false; Motivo = "cattura sul GW: $($cattura.Testo)" } }
            Scrivi "GW: $($cattura.Testo)" "DarkGray"
        }
        $oraCattura = Get-Date
        Contatori-Tcp "$($nome)_prima"
        if ($Prova.tipo -eq "TCP") {
            $argomenti = "$ScriptPaziente --server ws://$($Server):8765/paziente --camera $Camera --backend dshow --visore $Visore --porta-tcp-locale 40000 --nome-prova $nome --secondi $Secondi"
        } else {
            $argomenti = "$ScriptPaziente --server ws://127.0.0.1:8865/paziente --host-orologio $Server --camera $Camera --backend dshow --visore $Visore --nome-prova $nome --secondi $Secondi"
        }
        Bip @(988, 988, 988) 120
        Scrivi ">>> VIA: esercizi con la mano davanti alla videocamera per $Secondi secondi <<<" "Green"
        $paziente = Avvia $Python $argomenti $CartellaPaziente "$registro.paziente.txt"
        $testoPaziente = Segui $paziente "$registro.paziente.txt" ($Secondi + 60)
        $codice = $paziente.ExitCode
        $dentro = ((Get-Date) - $oraCattura).TotalSeconds
        if (-not $SenzaGw -and $dentro -gt $DurataCattura - 5) {
            $problemiProva.Add(("la prova e' finita {0:N0} s dopo l'inizio della cattura (che dura {1} s): la fine e' fuori dalla cattura" -f $dentro, $DurataCattura))
        }
        Contatori-Tcp "$($nome)_dopo"
        Bip @(523) 700
        Scrivi ">>> STOP: puoi riposare la mano <<<" "Green"
        if ($null -ne $ponte) {
            # come a mano: Ctrl+C solo dopo che il ponte ha salvato la prova ("Statistiche SRT in ...")
            if (-not (Aspetta-Riga $ponte "$registro.ponte.txt" "Statistiche SRT in" 20)) {
                $problemiProva.Add("il ponte non ha scritto 'Statistiche SRT in': statistiche SRT forse incomplete")
            }
            $forzato = Ferma-Ponte $ponte $fileStop
            if ($forzato) { $problemiProva.Add($forzato) }
            $ponte = $null
            $testoPonte = Leggi-Testo "$registro.ponte.txt"
            if ($testoPonte -match "(SRT collegato .*)") { Scrivi "Ponte: $($Matches[1].Trim())" "DarkGray" }
        }
        if ($SenzaGw) {
            $fine = [pscustomobject]@{ Ok = $true; Testo = "senza GW" }
        } else {
            Scrivi "Aspetto la fine della cattura sul GW (si ferma da sola dopo $DurataCattura s)..." "DarkGray"
            $fine = Gw-Obbligatorio "FINE $nome" ($DurataCattura + 60)
            Write-Host ""
        }
        $esame = Controlla $Prova $testoPaziente $testoPonte $codice
        if (-not $fine.Ok) { $esame.Problemi.Add("cattura: $($fine.Testo)") }
        foreach ($a in $problemiProva) { $esame.Problemi.Add($a) }
        return [pscustomobject]@{ Ok = ($esame.Problemi.Count -eq 0); Motivo = ($esame.Problemi -join "; ");
                                  Esame = $esame; Inizio = $inizio; Cattura = $fine.Testo }
    } finally {
        if ($null -ne $ponte) { [void](Ferma-Ponte $ponte $fileStop) }
    }
}

function Scrivi-Foglio([pscustomobject]$Prova, $Risultato, [string]$Esito, [string]$Nota) {
    $v = if ($Risultato.Esame) { $Risultato.Esame.Valori } else { @{ frame = $null; ricevute = $null; ping = $null; rtt = $null; latenza = $null } }
    $note = @()
    if ($Risultato.Esame) { $note += $Risultato.Esame.Note }
    if ($Nota) { $note += $Nota }
    $riga = [pscustomobject][ordered]@{
        numero = $Prova.numero; nome = $Prova.nome; tipo = $Prova.tipo; profilo = $Prova.profilo; esito = $Esito
        frame = $v.frame; ricevute_visore = $v.ricevute; ping = $v.ping; rtt_srt_ms = $v.rtt; latenza_andata_ms = $v.latenza
        cattura = $Risultato.Cattura; ora = (Get-Date -Format "HH:mm:ss"); problemi = $Risultato.Motivo; note = ($note -join "; ")
    }
    try {
        $riga | Export-Csv -Path $Foglio -Append -NoTypeInformation -Encoding UTF8
    } catch [System.IO.IOException] {
        $riserva = $Foglio -replace "\.csv$", "_riserva.csv"
        Scrivi "Il foglio e' aperto (Excel?): scrivo questa riga in $riserva. Chiudi Excel." "Yellow"
        $riga | Export-Csv -Path $riserva -Append -NoTypeInformation -Encoding UTF8
    }
}

function Decidi([string]$Domanda) {
    if ($SeProblema -eq "ferma") { return "F" }
    if ($SeProblema -eq "avanti") { return "A" }
    Bip @(330, 262) 300
    while ($true) {
        $r = (Read-Host "$Domanda  R = ripeti, A = avanti, F = fermati").Trim().ToUpper()
        if ($r -in @("R", "A", "F")) { return $r }
    }
}

function Cambia-Rete([pscustomobject]$Prova) {
    Write-Host ""
    Scrivi ("===== Blocco {0} di {1} - profilo {2}: {3} =====" -f $Prova.blocco, $script:TotaleBlocchi, $Prova.profilo, $Prova.descrizione) "Cyan"
    if ($SenzaGw) {
        # niente netem: se la colonna "rete" cambia fra un blocco e l'altro, si cambia rete a mano
        if ($null -ne $script:ReteBlocco -and $Prova.rete -ne $script:ReteBlocco) {
            Bip @(660) 300
            [void](Read-Host "Passa alla rete '$($Prova.rete)' ($($Prova.descrizione)), poi premi Invio")
        }
        $script:ReteBlocco = $Prova.rete
        return $true
    }
    while ($true) {
        $rete = Gw-Obbligatorio "RETE $($Prova.rete)" 90
        $verifica = $null
        if ($rete.Ok) { $verifica = Gw-Obbligatorio "VERIFICA" 60 }
        if ($rete.Ok -and $verifica.Ok) {
            Scrivi "netem: $($rete.Testo)" "DarkGray"
            Scrivi "$($verifica.Testo)" "DarkGray"
            return $true
        }
        $motivo = if (-not $rete.Ok) { "netem: $($rete.Testo)" } else { "verifica: $($verifica.Testo)" }
        Scrivi "NON MISURARE: $motivo" "Red"
        $scelta = Decidi "Il cambio di rete non e' andato."
        if ($scelta -ne "R") { return $false }
    }
}

# ------------------------------------------------------------------ la giornata

function Controlli-Iniziali {
    foreach ($percorso in @($Elenco, $Python, (Join-Path $CartellaPaziente $ScriptPaziente), $ScriptPonte,
                           (Join-Path $Cartella "ponte_automatico.py"))) {
        if (-not (Test-Path $percorso)) { throw "Manca $percorso" }
    }
    New-Item -ItemType Directory -Force -Path $CartellaRegistri, (Split-Path $FileContatori) | Out-Null
}

function Giornata([object[]]$ElencoProve) {
    # Restituisce 0 se tutte le prove sono state fatte, 1 se ci si e' fermati prima.
    Scrivi "Prove automatiche ($NomeFoglio): dalla $DaProva alla $AProva ($($ElencoProve.Count) prove), videocamera $Camera, visore $Visore." "Cyan"
    Scrivi "Tasto P = pausa alla fine della prova. Foglio: $Foglio" "Cyan"
    if ($SenzaGw) {
        $srt = if ($PacchettoSrt -gt 0) { ", pacchetti SRT da $PacchettoSrt byte" } else { "" }
        Scrivi "Senza GW: server IA $Server (TCP 8765, orologi 8766, SRT UDP 1234)$srt." "DarkGray"
        $minuti = 1.8
    } else {
        $stato = Gw-Obbligatorio "STATO" 15
        if (-not $stato.Ok) {
            Scrivi "Il GW non risponde: in GW gw_segue.py e' acceso? (passo A2 della guida automatica)" "Red"
            return 1
        }
        Scrivi "GW: $($stato.Testo)" "DarkGray"
        $minuti = 2.3
    }
    Scrivi ("Fine prevista verso le {0:HH:mm}, pause escluse." -f (Get-Date).AddMinutes($ElencoProve.Count * $minuti)) "Cyan"
    $bloccoAttuale = ""
    $i = 0
    while ($i -lt $ElencoProve.Count) {
        $prova = $ElencoProve[$i]
        if ($prova.blocco -ne $bloccoAttuale) {
            if (-not (Cambia-Rete $prova)) {
                Scrivi "Fermo. Per ripartire: -DaProva $($prova.numero)" "Yellow"
                return 1
            }
            $bloccoAttuale = $prova.blocco
        }
        Write-Host ""
        Scrivi ("--- Prova {0} di {1} - {2} - {3} (visore: PASSIVE, riga in basso 'Waiting for the patient PC') ---" -f $prova.numero, $script:TotaleProve, $prova.tipo, $prova.nome) "White"
        $risultato = Esegui-Prova $prova
        if ($risultato.Ok) {
            $v = $risultato.Esame.Valori
            $srt = if ($prova.tipo -eq "SRT") { ", RTT $($v.rtt) ms, buffer $($v.latenza) ms" } else { "" }
            $note = if ($risultato.Esame.Note.Count) { " (" + ($risultato.Esame.Note -join "; ") + ")" } else { "" }
            Scrivi ("Prova {0} OK: frame {1}, ricevute del visore {2}{3}{4}" -f $prova.numero, $v.frame, $v.ricevute, $srt, $note) "Green"
            Scrivi-Foglio $prova $risultato "OK" ""
            $i++
        } else {
            Scrivi "PROVA $($prova.numero) DA GUARDARE: $($risultato.Motivo)" "Red"
            $scelta = Decidi "Prova $($prova.numero) ($($prova.nome))."
            Scrivi-Foglio $prova $risultato "DA GUARDARE" "scelta $scelta"
            if ($scelta -eq "F") {
                Scrivi "Fermo. Per ripartire da questa prova: -DaProva $($prova.numero)" "Yellow"
                return 1
            }
            if ($scelta -eq "A") { $i++ }
            if ($scelta -eq "R") { Scrivi "Ripeto la prova $($prova.numero) con lo stesso nome." "Yellow" }
        }
        Guarda-Tasti
        if ($script:PausaChiesta -and $i -lt $ElencoProve.Count) {
            $script:PausaChiesta = $false
            Bip @(660) 300
            [void](Read-Host "PAUSA. Prima di ripartire: visore su PASSIVE (non sul menu), riga in basso 'Waiting for the patient PC'. Premi Invio per continuare")
        }
    }
    Write-Host ""
    Scrivi "Finito: prove dalla $DaProva alla $AProva. Foglio: $Foglio" "Green"
    Bip @(784, 988, 1175) 200
    return 0
}

if (-not (Test-Path $Elenco)) { throw "Manca $Elenco" }
$tutteLeProve = @(Import-Csv -Path $Elenco -Encoding UTF8)
$script:TotaleProve = ($tutteLeProve | ForEach-Object { [int]$_.numero } | Measure-Object -Maximum).Maximum
$script:TotaleBlocchi = @($tutteLeProve | ForEach-Object { $_.blocco } | Select-Object -Unique).Count
if ($AProva -le 0 -or $AProva -gt $script:TotaleProve) { $AProva = $script:TotaleProve }
if (@($tutteLeProve | Where-Object { $_.nome -like "*{rete}*" }).Count -gt 0) {
    if ($Rete -cnotmatch '^[a-z0-9][a-z0-9-]{0,30}$') {
        throw "Serve -Rete con il nome della rete di oggi: lettere minuscole, numeri e trattini, senza _ (es. -Rete remoto-wifi)"
    }
    foreach ($p in $tutteLeProve) { $p.nome = $p.nome.Replace("{rete}", $Rete) }
}
foreach ($p in $tutteLeProve) {
    if ($p.PSObject.Properties['opzioni_ponte'] -and $p.opzioni_ponte -notmatch '^[-a-z0-9 .]*$') {
        throw "Prova $($p.numero): opzioni_ponte '$($p.opzioni_ponte)' non valide"
    }
}
$elencoProve = @($tutteLeProve | Where-Object { [int]$_.numero -ge $DaProva -and [int]$_.numero -le $AProva })
Controlli-Iniziali
Start-Transcript -Path (Join-Path $CartellaRegistri "giornata_$(Get-Date -Format HHmmss).txt") -Append | Out-Null
$uscita = 1
try {
    if (-not $SenzaGw) { Apri-Udp }
    $uscita = Giornata $elencoProve
} finally {
    if ($null -ne $script:Udp) { $script:Udp.Close() }
    Stop-Transcript | Out-Null
}
exit $uscita
