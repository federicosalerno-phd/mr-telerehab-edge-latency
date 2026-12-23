<#
RETE_GW.PS1 - La strada attraverso un GW qualsiasi (per esempio in un altro laboratorio): indirizzo 10.66.x su una scheda e rotta
=====================================================================================================================
Come netem_alias.ps1 di Torino, ma senza indirizzi e MAC di Torino: si dice quale scheda e' collegata al GW.

    PC paziente 10.66.1.1 ==cavo== GW 10.66.1.2 ... GW 10.66.2.1 ==cavo== server IA 10.66.2.2   (GW in modo alias)
    PC paziente 10.66.1.1 ==cavo== GW 10.66.1.2 ... Internet ... server IA pubblico           (GW in modo nat)

Uso (prepara e chiudi: PowerShell come amministratore):
    powershell -ExecutionPolicy Bypass -File rete_gw.ps1 -Ruolo paziente -Scheda "Ethernet" -Azione prepara
    powershell -ExecutionPolicy Bypass -File rete_gw.ps1 -Ruolo paziente -Scheda "Ethernet" -Server 192.0.2.117 -Azione prepara
    powershell -ExecutionPolicy Bypass -File rete_gw.ps1 -Ruolo server   -Scheda "Ethernet" -Azione prepara
    powershell -ExecutionPolicy Bypass -File rete_gw.ps1 -Ruolo paziente -Azione controllo
    powershell -ExecutionPolicy Bypass -File rete_gw.ps1 -Ruolo paziente -Azione chiudi

-Server: solo per il paziente, l'indirizzo del server IA (10.66.2.2 = server su un cavo del GW; un IP pubblico =
GW in modo nat). Indirizzo e rotta spariscono da soli al riavvio del PC (ActiveStore).
Uscita: 0 = tutto a posto, 2 = c'e' qualcosa da guardare (righe ATTENZIONE), 1 = errore, niente fatto.
#>
param(
    [Parameter(Mandatory = $true)][ValidateSet('paziente', 'server')][string]$Ruolo,
    [ValidateSet('prepara', 'controllo', 'chiudi')][string]$Azione = 'controllo',
    [string]$Scheda = '',
    [string]$Server = '10.66.2.2'
)

$RUOLI = @{
    paziente = @{ Alias = '10.66.1.1'; Gw = '10.66.1.2'; Saltare = $false }
    server   = @{ Alias = '10.66.2.2'; Gw = '10.66.2.1'; Saltare = $true }   # come a Torino: le altre connessioni non partono da qui
}
$PORTA_SERVER = 8765
$PORTA_OROLOGIO = 8766
$r = $RUOLI[$Ruolo]
if ($Ruolo -eq 'server') { $Rete = '10.66.1.0/30' }
elseif ($Server -eq '10.66.2.2') { $Rete = '10.66.2.0/30' }
else { $Rete = "$Server/32" }
$script:codice = 0

function Ok([string]$t) { Write-Host "OK          $t" }
function Attenzione([string]$t) { Write-Host "ATTENZIONE  $t" -ForegroundColor Yellow; $script:codice = 2 }
function Info([string]$t) { Write-Host "            $t" }
function Errore([string]$t) { Write-Host "ERRORE      $t" -ForegroundColor Red; exit 1 }

function Prova-Tcp([string]$ip, [int]$porta) {
    $presa = New-Object Net.Sockets.TcpClient
    try { return $presa.ConnectAsync($ip, $porta).Wait(3000) }
    catch { return $false }
    finally { $presa.Close() }
}

$ip = $null
if ($Ruolo -eq 'paziente' -and -not [System.Net.IPAddress]::TryParse($Server, [ref]$ip)) { Errore "-Server '$Server' non e' un indirizzo IPv4" }
if ($Ruolo -eq 'paziente' -and $Server -like '10.66.*' -and $Server -ne '10.66.2.2') { Errore "-Server: con il server su un cavo del GW e' 10.66.2.2" }

function Controlla {
    $indirizzo = Get-NetIPAddress -IPAddress $r.Alias -ErrorAction SilentlyContinue
    if (-not $indirizzo) { Attenzione "manca l'indirizzo $($r.Alias): -Azione prepara -Scheda ""<nome>"""; return }
    if ($indirizzo.AddressState -ne 'Preferred') { Attenzione "indirizzo $($r.Alias) in stato $($indirizzo.AddressState) invece di Preferred" }
    else { Ok "indirizzo $($r.Alias) sulla scheda '$($indirizzo.InterfaceAlias)'" }
    $nomeScheda = $indirizzo.InterfaceAlias
    $adattatore = Get-NetAdapter -Name $nomeScheda -ErrorAction SilentlyContinue
    if ($adattatore -and $adattatore.Status -ne 'Up') { Attenzione "la scheda '$nomeScheda' e' $($adattatore.Status): cavo verso il GW collegato?" }

    $rotte = @(Get-NetRoute -DestinationPrefix $Rete -ErrorAction SilentlyContinue)
    $giuste = @($rotte | Where-Object { $_.InterfaceAlias -eq $nomeScheda -and $_.NextHop -eq $r.Gw })
    if ($giuste.Count -gt 0 -and $giuste.Count -eq $rotte.Count) { Ok "rotta $Rete via $($r.Gw)" }
    elseif ($giuste.Count -gt 0) { Attenzione "verso $Rete c'e' anche un'altra rotta: -Azione chiudi, poi -Azione prepara" }
    else { Attenzione "manca la rotta $Rete via $($r.Gw): -Azione prepara" }

    if (Test-Connection -ComputerName $r.Gw -Count 2 -Quiet) {
        $vicino = Get-NetNeighbor -IPAddress $r.Gw -ErrorAction SilentlyContinue | Select-Object -First 1
        Ok "il GW risponde su $($r.Gw) (MAC $($vicino.LinkLayerAddress))"
    } else { Attenzione "il GW non risponde su $($r.Gw): sul GW hai lanciato 'bash gw_netem.sh prepara'? Cavo giusto?" }

    if ($Ruolo -eq 'paziente') {
        # il PC paziente apre le connessioni: devono partire da 10.66.1.1 e passare dal GW, altrimenti il ritorno salta il GW
        $strada = Find-NetRoute -RemoteIPAddress $Server -ErrorAction SilentlyContinue
        $sorgente = ($strada | Where-Object { $_.IPAddress } | Select-Object -First 1).IPAddress
        $salto = ($strada | Where-Object { $_.NextHop } | Select-Object -First 1).NextHop
        if ($sorgente -eq $r.Alias -and $salto -eq $r.Gw) { Ok "verso $Server parte da $sorgente e passa da $salto" }
        else { Attenzione "verso $Server parte da '$sorgente' via '$salto' (servono $($r.Alias) e $($r.Gw)): VPN o Tailscale con exit node accesi?" }
        foreach ($porta in @($PORTA_SERVER, $PORTA_OROLOGIO)) {
            if (Prova-Tcp $Server $porta) { Ok "il server IA risponde su ${Server}:$porta" }
            else { Attenzione "il server IA non risponde su ${Server}:$porta (acceso? sul server rete_gw.ps1 -Ruolo server? NAT sul GW?)" }
        }
    }
}

$amministratore = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
                  ).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if ($Azione -ne 'controllo' -and -not $amministratore) { Errore "serve PowerShell come amministratore (tasto destro -> Esegui come amministratore)" }

if ($Azione -eq 'prepara') {
    if (-not $Scheda) {
        Get-NetAdapter | Where-Object Status -eq 'Up' | Format-Table Name, InterfaceDescription, LinkSpeed, MacAddress -AutoSize | Out-String | Write-Host
        Errore "manca -Scheda: scrivi il nome (colonna Name qui sopra) della scheda col cavo verso il GW"
    }
    $adattatore = Get-NetAdapter -Name $Scheda -ErrorAction SilentlyContinue
    if (-not $adattatore) { Errore "nessuna scheda si chiama '$Scheda': Get-NetAdapter per vedere i nomi" }
    if ($adattatore.Status -ne 'Up') { Errore "la scheda '$Scheda' e' $($adattatore.Status): collega il cavo verso il GW e rilancia" }
    if ($Ruolo -eq 'paziente') {
        $vpn = Get-NetAdapter -ErrorAction SilentlyContinue |
            Where-Object { $_.Status -eq 'Up' -and ($_.Name + ' ' + $_.InterfaceDescription) -match 'eduvpn|wireguard|openvpn' }
        if ($vpn) { Errore "VPN accesa ('$($vpn[0].Name)'): scollegala e rilancia" }
    }
    $indirizzo = Get-NetIPAddress -IPAddress $r.Alias -ErrorAction SilentlyContinue
    if ($indirizzo -and $indirizzo.InterfaceAlias -ne $Scheda) {
        Errore "$($r.Alias) e' gia' sulla scheda '$($indirizzo.InterfaceAlias)': toglilo con -Azione chiudi"
    }
    $aggiunto = $false
    try {
        if (-not $indirizzo) {
            New-NetIPAddress -InterfaceAlias $Scheda -IPAddress $r.Alias -PrefixLength 30 -SkipAsSource $r.Saltare `
                -PolicyStore ActiveStore -ErrorAction Stop | Out-Null
            $aggiunto = $true
        } elseif ($indirizzo.SkipAsSource -ne $r.Saltare) {
            Set-NetIPAddress -IPAddress $r.Alias -SkipAsSource $r.Saltare -PolicyStore ActiveStore -ErrorAction Stop
        }
    } catch { Errore "indirizzo $($r.Alias) non messo: $($_.Exception.Message)" }
    # Windows controlla per qualche secondo che nessun altro PC usi gia' l'indirizzo
    for ($i = 0; $i -lt 10 -and (Get-NetIPAddress -IPAddress $r.Alias).AddressState -eq 'Tentative'; $i++) { Start-Sleep -Milliseconds 500 }
    if ((Get-NetIPAddress -IPAddress $r.Alias).AddressState -eq 'Duplicate') {
        Remove-NetIPAddress -IPAddress $r.Alias -Confirm:$false
        Errore "$($r.Alias) e' gia' usato da un altro PC su quel cavo: l'ho tolto. Fermati e avvisa"
    }
    try {
        $rotte = @(Get-NetRoute -DestinationPrefix $Rete -ErrorAction SilentlyContinue)
        $rotte | Where-Object { -not ($_.InterfaceAlias -eq $Scheda -and $_.NextHop -eq $r.Gw) } |
            Remove-NetRoute -Confirm:$false -ErrorAction Stop
        if (-not ($rotte | Where-Object { $_.InterfaceAlias -eq $Scheda -and $_.NextHop -eq $r.Gw })) {
            New-NetRoute -DestinationPrefix $Rete -InterfaceAlias $Scheda -NextHop $r.Gw -RouteMetric 1 -PolicyStore ActiveStore -ErrorAction Stop | Out-Null
        }
    } catch {
        if ($aggiunto) { Remove-NetIPAddress -IPAddress $r.Alias -Confirm:$false -ErrorAction SilentlyContinue }
        Errore "rotta $Rete non messa (indirizzo appena messo tolto): $($_.Exception.Message)"
    }
    Controlla
} elseif ($Azione -eq 'chiudi') {
    $prefissi = @($Rete)
    if ($Ruolo -eq 'paziente') {
        # anche le rotte /32 verso un server pubblico messe in un giorno con -Server diverso: tutte quelle via 10.66.1.2
        $prefissi += @(Get-NetRoute -AddressFamily IPv4 -ErrorAction SilentlyContinue | Where-Object NextHop -eq $r.Gw |
            ForEach-Object DestinationPrefix)
    }
    foreach ($p in ($prefissi | Select-Object -Unique)) {
        Get-NetRoute -DestinationPrefix $p -ErrorAction SilentlyContinue | Where-Object { $_.NextHop -eq $r.Gw -or $p -eq $Rete } |
            Remove-NetRoute -Confirm:$false -ErrorAction SilentlyContinue
    }
    Get-NetIPAddress -IPAddress $r.Alias -ErrorAction SilentlyContinue | Remove-NetIPAddress -Confirm:$false
    $resti = @(Get-NetRoute -AddressFamily IPv4 -ErrorAction SilentlyContinue | Where-Object NextHop -eq $r.Gw)
    if ((Get-NetIPAddress -IPAddress $r.Alias -ErrorAction SilentlyContinue) -or $resti.Count -gt 0) {
        Attenzione "indirizzo $($r.Alias) o rotte via $($r.Gw) ancora presenti: Get-NetRoute -AddressFamily IPv4 | ? NextHop -eq $($r.Gw)"
    } else { Ok "indirizzo $($r.Alias) e rotte via $($r.Gw) tolti: questo PC e' come prima" }
} else {
    Controlla
}

if ($script:codice -eq 0) { Write-Host "=== TUTTO A POSTO ===" -ForegroundColor Green }
else { Write-Host "=== C'E' QUALCOSA DA GUARDARE (righe ATTENZIONE) ===" -ForegroundColor Yellow }
exit $script:codice
