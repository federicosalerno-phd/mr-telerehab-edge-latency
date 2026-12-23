<#
CONFIGURA_NTP.PS1 - L'ora di Windows segue l'orologio del gateway (file del prof)
================================================================================
Fa, in ordine, i passi di README.md §3.0-3.4: copia di sicurezza, servizio, sorgente,
alta precisione, riavvio del servizio, controllo. Sono modifiche PERMANENTI: per tornare
indietro, README.md §3.7 (usa la copia di sicurezza sul Desktop).

Uso, in PowerShell COME AMMINISTRATORE, dalla cartella ORCHESTRATORE:
  server: powershell -ExecutionPolicy Bypass -File .\configura_ntp.ps1 -Gateway 192.0.2.96 -SaltoUnico
  ZBook:  powershell -ExecutionPolicy Bypass -File .\configura_ntp.ps1 -Gateway 192.0.2.95

-SaltoUnico (solo server): uno scarto oltre 1 s si corregge con un salto solo, adesso,
invece di rallentare l'orologio piano piano (MaxAllowedPhaseOffset 1).
Si può rilanciare: la copia di sicurezza della prima volta non viene sovrascritta.
#>
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('192.0.2.95', '192.0.2.96')]
    [string]$Gateway,
    [switch]$SaltoUnico
)

$ErrorActionPreference = 'Stop'

function Nativo([string]$Descrizione, [scriptblock]$Comando) {
    # Un programma di Windows (reg, sc, w32tm): si ferma tutto se non riesce
    Write-Host "- $Descrizione"
    $global:LASTEXITCODE = 0
    & $Comando | Out-Host
    if ($LASTEXITCODE -ne 0) { throw "Non riuscito: $Descrizione (codice $LASTEXITCODE)" }
}

$principale = [Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
if (-not $principale.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Host "Serve PowerShell COME AMMINISTRATORE: tasto destro su Start -> Terminale (amministratore)." -ForegroundColor Red
    exit 1
}

Write-Host "=== Ora di Windows -> gateway $Gateway ($env:COMPUTERNAME) ==="

# 0. Copia di sicurezza (solo la prima volta)
$desktop = [Environment]::GetFolderPath('Desktop')
$copia = Join-Path $desktop "w32time_prima_$env:COMPUTERNAME.reg"
$servizio = Join-Path $desktop "w32time_servizio_prima_$env:COMPUTERNAME.txt"
if (Test-Path $copia) {
    Write-Host "- copia di sicurezza già presente, la tengo: $copia"
} else {
    Nativo "copia di sicurezza: $copia" { reg export "HKLM\SYSTEM\CurrentControlSet\Services\W32Time" $copia /y }
    sc.exe qc w32time | Out-File -FilePath $servizio -Encoding utf8
    Write-Host "- modo di avvio di prima: $servizio"
}

# 1. Servizio e sorgente dell'ora (§1 del file del prof)
Nativo "servizio dell'ora: parte sempre con Windows" { sc.exe config w32time start= auto }
Start-Service w32time
Nativo "sorgente: solo il gateway $Gateway, come cliente (0x8)" {
    w32tm /config "/manualpeerlist:$Gateway,0x8" /syncfromflags:manual /reliable:no /update
}
Nativo "Secure Time Seeding spento" {
    reg add "HKLM\SYSTEM\CurrentControlSet\Services\W32Time\Config" /v UtilizeSslTimeData /t REG_DWORD /d 0 /f
}

# 2. Alta precisione (§2 del file del prof)
$cfg = "HKLM:\SYSTEM\CurrentControlSet\Services\W32Time\Config"
$ntp = "HKLM:\SYSTEM\CurrentControlSet\Services\W32Time\TimeProviders\NtpClient"
Write-Host "- alta precisione: chiede l'ora ogni 64 s e corregge ogni secondo"
Set-ItemProperty $cfg MinPollInterval 6
Set-ItemProperty $cfg MaxPollInterval 6
Set-ItemProperty $cfg UpdateInterval 100
Set-ItemProperty $cfg FrequencyCorrectRate 2
Set-ItemProperty $ntp SpecialPollInterval 64
if ($SaltoUnico) {
    Write-Host "- uno scarto oltre 1 s si corregge con un salto solo (MaxAllowedPhaseOffset 1)"
    Set-ItemProperty $cfg MaxAllowedPhaseOffset 1
}
Restart-Service w32time
Nativo "configurazione applicata" { w32tm /config /update }

# Chiede subito l'ora (la prima volta a volte non ci sono ancora dati: riprova)
$riuscito = $false
for ($tentativo = 1; $tentativo -le 3 -and -not $riuscito; $tentativo++) {
    $global:LASTEXITCODE = 0
    w32tm /resync /force | Out-Host
    if ($LASTEXITCODE -eq 0) { $riuscito = $true } elseif ($tentativo -lt 3) { Write-Host "  riprovo tra 10 s"; Start-Sleep -Seconds 10 }
}
if (-not $riuscito) {
    Write-Host "ATTENZIONE: la richiesta immediata non è riuscita. Windows riprova da solo ogni 64 s: ricontrolla tra qualche minuto." -ForegroundColor Yellow
}

# 3. Controllo (§3 del file del prof)
Write-Host ""
Write-Host "=== Controllo ==="
w32tm /query /source | Out-Host
w32tm /query /status | Out-Host
$tipo = (Get-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Services\W32Time\Parameters").Type
if ($tipo -eq 'NTP') { Write-Host "Type = NTP: giusto" } else { Write-Host "Type = $tipo invece di NTP: dimmelo" -ForegroundColor Yellow }
w32tm /stripchart /computer:$Gateway /samples:3 /dataonly | Out-Host
Write-Host ""
Write-Host "Fatto. Ora apri la finestra dell'assestamento (README.md §3.5) e aspetta che lo scarto scenda sotto 1 ms."
Write-Host "Per tornare indietro: README.md §3.7 (copia di sicurezza: $copia)."
