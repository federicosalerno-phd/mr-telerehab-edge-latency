<#
NETEM_ALIAS.PS1 - Mette, controlla e toglie l'indirizzo 10.66.x di questo PC per le misure con netem
=====================================================================================================
La strada delle misure passa dal gateway (GW) grazie a indirizzi "alias" 10.66.x:

    ZBOOK 10.66.1.1 --> GW eno1 10.66.1.2 --> GW ens1 10.66.2.1 --> SERVER IA 10.66.2.2

Gli indirizzi normali (.90 ZBOOK, .117 server) restano: servono per ssh, orologi e Internet.
L'alias sparisce da solo al riavvio del PC (ActiveStore).

Uso (prepara e chiudi: PowerShell come amministratore):
    powershell -ExecutionPolicy Bypass -File netem_alias.ps1 -Ruolo server -Azione prepara
    powershell -ExecutionPolicy Bypass -File netem_alias.ps1 -Ruolo zbook  -Azione controllo
    powershell -ExecutionPolicy Bypass -File netem_alias.ps1 -Ruolo zbook  -Azione chiudi

Uscita: 0 = tutto a posto, 2 = c'è qualcosa da guardare (righe ATTENZIONE), 1 = errore, niente fatto.
#>
param(
    [Parameter(Mandatory = $true)][ValidateSet('server', 'zbook')][string]$Ruolo,
    [ValidateSet('prepara', 'controllo', 'chiudi')][string]$Azione = 'controllo'
)

$RUOLI = @{
    # GwMac = la scheda del GW che deve rispondere: ens1 (.96) verso il server, eno1 (.95) verso lo ZBOOK
    server = @{ IpBase = '192.0.2.117'; Alias = '10.66.2.2'; Rete = '10.66.1.0/30'; Gw = '10.66.2.1'
                GwMac = '02-00-00-00-00-0F'; Saltare = $true; Orologio = '192.0.2.96' }
    zbook  = @{ IpBase = '192.0.2.90'; Alias = '10.66.1.1'; Rete = '10.66.2.0/30'; Gw = '10.66.1.2'
                GwMac = '02-00-00-00-00-10'; Saltare = $false; Orologio = '192.0.2.95' }
}
$SERVER_ALIAS = '10.66.2.2'
$PORTA_SERVER = 8765
$r = $RUOLI[$Ruolo]
$script:codice = 0

function Ok([string]$t) { Write-Host "OK          $t" }
function Attenzione([string]$t) { Write-Host "ATTENZIONE  $t" -ForegroundColor Yellow; $script:codice = 2 }
function Errore([string]$t) { Write-Host "ERRORE      $t" -ForegroundColor Red; exit 1 }

function Prova-Tcp([string]$ip, [int]$porta) {
    $presa = New-Object Net.Sockets.TcpClient
    try { return $presa.ConnectAsync($ip, $porta).Wait(2000) }
    catch { return $false }
    finally { $presa.Close() }
}

function Controlla {
    $indirizzo = Get-NetIPAddress -IPAddress $r.Alias -ErrorAction SilentlyContinue
    if (-not $indirizzo) { Attenzione "manca l'alias $($r.Alias): -Azione prepara"; return }
    if ($indirizzo.AddressState -ne 'Preferred') { Attenzione "alias $($r.Alias) in stato $($indirizzo.AddressState) invece di Preferred" }
    else { Ok "alias $($r.Alias) su '$($indirizzo.InterfaceAlias)'" }

    $scheda = $indirizzo.InterfaceAlias
    $rotte = @(Get-NetRoute -DestinationPrefix $r.Rete -ErrorAction SilentlyContinue)
    $giuste = @($rotte | Where-Object { $_.InterfaceAlias -eq $scheda -and $_.NextHop -eq $r.Gw })
    if ($giuste.Count -gt 0 -and $giuste.Count -eq $rotte.Count) { Ok "rotta $($r.Rete) via $($r.Gw)" }
    elseif ($giuste.Count -gt 0) { Attenzione "verso $($r.Rete) c'è anche un'altra rotta: -Azione chiudi, poi -Azione prepara" }
    else { Attenzione "manca la rotta $($r.Rete) via $($r.Gw): -Azione prepara" }

    if ($Ruolo -eq 'zbook') {
        # Lo ZBOOK apre la connessione: deve partire da 10.66.1.1, altrimenti il ritorno salta il GW
        $strada = Find-NetRoute -RemoteIPAddress $SERVER_ALIAS -ErrorAction SilentlyContinue
        $sorgente = ($strada | Where-Object { $_.IPAddress } | Select-Object -First 1).IPAddress
        $salto = ($strada | Where-Object { $_.NextHop } | Select-Object -First 1).NextHop
        if ($sorgente -eq $r.Alias -and $salto -eq $r.Gw) { Ok "verso $SERVER_ALIAS parte da $sorgente e passa da $salto" }
        else { Attenzione "verso $SERVER_ALIAS parte da '$sorgente' via '$salto' (servono $($r.Alias) e $($r.Gw)): avvisa" }
    }

    if (Test-Connection -ComputerName $r.Gw -Count 2 -Quiet) {
        $vicino = Get-NetNeighbor -IPAddress $r.Gw -InterfaceAlias $scheda -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($vicino.LinkLayerAddress -eq $r.GwMac) { Ok "il GW risponde su $($r.Gw) con la scheda giusta ($($r.GwMac))" }
        else {
            Attenzione "su $($r.Gw) risponde il MAC $($vicino.LinkLayerAddress) invece di $($r.GwMac): sul GW 'bash gw_netem.sh stato' (arp_ignore), poi qui Remove-NetNeighbor -IPAddress $($r.Gw)"
        }
    } else { Attenzione "il GW non risponde su $($r.Gw): sul GW hai lanciato 'bash gw_netem.sh prepara'?" }

    if ($Ruolo -eq 'zbook') {
        if (Prova-Tcp $SERVER_ALIAS $PORTA_SERVER) { Ok "il server IA risponde su ${SERVER_ALIAS}:$PORTA_SERVER" }
        else { Attenzione "il server IA non risponde su ${SERVER_ALIAS}:$PORTA_SERVER (acceso? alias sul server?)" }
    }

    $righe = w32tm /stripchart /computer:$($r.Orologio) /samples:2 /dataonly 2>&1
    $ultima = ($righe | Select-String -Pattern '([+-]?\d+[.,]\d+)s\s*$' | Select-Object -Last 1)
    if ($ultima) {
        $sec = [double]($ultima.Matches[0].Groups[1].Value -replace ',', '.')
        $ms = [math]::Round([math]::Abs($sec) * 1000, 2)
        if ($ms -le 1) { Ok "orologio a $ms ms dal GW ($($r.Orologio))" }
        else { Attenzione "orologio a $ms ms dal GW: aspetta qualche minuto e ricontrolla (mai w32tm /resync durante le prove)" }
    } else { Attenzione "orologio non letto da $($r.Orologio): $($righe | Select-Object -Last 1)" }
}

$amministratore = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
                  ).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if ($Azione -ne 'controllo' -and -not $amministratore) { Errore "serve PowerShell come amministratore (tasto destro -> Esegui come amministratore)" }

if ($Azione -eq 'prepara') {
    if ($Ruolo -eq 'zbook') {
        $vpn = Get-NetAdapter -ErrorAction SilentlyContinue |
            Where-Object { $_.Status -eq 'Up' -and ($_.Name + ' ' + $_.InterfaceDescription) -match 'eduvpn|wireguard|openvpn' }
        if ($vpn) { Errore "VPN accesa ('$($vpn[0].Name)'): scollega eduVPN e rilancia" }
    }
    $base = Get-NetIPAddress -IPAddress $r.IpBase -ErrorAction SilentlyContinue
    if (-not $base) { Errore "nessuna scheda ha $($r.IpBase): cavo collegato? indirizzo fisso impostato?" }
    $scheda = $base.InterfaceAlias

    $indirizzo = Get-NetIPAddress -IPAddress $r.Alias -ErrorAction SilentlyContinue
    if ($indirizzo -and $indirizzo.InterfaceAlias -ne $scheda) {
        Errore "$($r.Alias) è già su un'altra scheda ('$($indirizzo.InterfaceAlias)'): toglilo con -Azione chiudi"
    }
    $aggiunto = $false
    try {
        if (-not $indirizzo) {
            New-NetIPAddress -InterfaceAlias $scheda -IPAddress $r.Alias -PrefixLength 30 -SkipAsSource $r.Saltare `
                -PolicyStore ActiveStore -ErrorAction Stop | Out-Null
            $aggiunto = $true
        } elseif ($indirizzo.SkipAsSource -ne $r.Saltare) {
            Set-NetIPAddress -IPAddress $r.Alias -SkipAsSource $r.Saltare -PolicyStore ActiveStore -ErrorAction Stop
        }
    } catch { Errore "alias $($r.Alias) non messo: $($_.Exception.Message)" }
    # Windows controlla per qualche secondo che nessun altro PC usi già l'indirizzo
    for ($i = 0; $i -lt 10 -and (Get-NetIPAddress -IPAddress $r.Alias).AddressState -eq 'Tentative'; $i++) { Start-Sleep -Milliseconds 500 }
    if ((Get-NetIPAddress -IPAddress $r.Alias).AddressState -eq 'Duplicate') {
        Remove-NetIPAddress -IPAddress $r.Alias -Confirm:$false
        Errore "$($r.Alias) è già usato da un altro PC: l'ho tolto. Fermati e avvisa"
    }

    # Una sola rotta verso l'altro lato: quella sulla scheda giusta, via il GW; le altre verso lo stesso prefisso via
    try {
        $rotte = @(Get-NetRoute -DestinationPrefix $r.Rete -ErrorAction SilentlyContinue)
        $rotte | Where-Object { -not ($_.InterfaceAlias -eq $scheda -and $_.NextHop -eq $r.Gw) } |
            Remove-NetRoute -Confirm:$false -ErrorAction Stop
        if (-not ($rotte | Where-Object { $_.InterfaceAlias -eq $scheda -and $_.NextHop -eq $r.Gw })) {
            New-NetRoute -DestinationPrefix $r.Rete -InterfaceAlias $scheda -NextHop $r.Gw -PolicyStore ActiveStore -ErrorAction Stop | Out-Null
        }
    } catch {
        if ($aggiunto) { Remove-NetIPAddress -IPAddress $r.Alias -Confirm:$false -ErrorAction SilentlyContinue }
        Errore "rotta $($r.Rete) non messa (alias appena messo tolto): $($_.Exception.Message)"
    }
    Controlla
} elseif ($Azione -eq 'chiudi') {
    Get-NetRoute -DestinationPrefix $r.Rete -ErrorAction SilentlyContinue | Remove-NetRoute -Confirm:$false
    Get-NetIPAddress -IPAddress $r.Alias -ErrorAction SilentlyContinue | Remove-NetIPAddress -Confirm:$false
    if ((Get-NetIPAddress -IPAddress $r.Alias -ErrorAction SilentlyContinue) -or (Get-NetRoute -DestinationPrefix $r.Rete -ErrorAction SilentlyContinue)) {
        Attenzione "alias o rotta 10.66 ancora presenti: Get-NetIPAddress -IPAddress $($r.Alias)"
    } else { Ok "alias $($r.Alias) e rotta $($r.Rete) tolti: questo PC è come prima" }
} else {
    Controlla
}

if ($script:codice -eq 0) { Write-Host "=== TUTTO A POSTO ===" -ForegroundColor Green }
else { Write-Host "=== C'E' QUALCOSA DA GUARDARE (righe ATTENZIONE) ===" -ForegroundColor Yellow }
exit $script:codice
