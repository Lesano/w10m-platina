# Ajusta o registo do Windows 10 Mobile que esta no microSD.
# Correr numa PowerShell de administrador, com o cartao no leitor:
#   powershell -ExecutionPolicy Bypass -File C:\platform-tools\ajustar-cartao.ps1
# So mexe no disco com o identificador do Elite x3; nao apaga nem formata nada.
$ErrorActionPreference = 'Stop'
$DiscoId = '{ae420040-13dd-41f2-ae7f-0dc35854c8d7}'
$MainOS  = '{a76b8ce2-0187-4c13-8fca-8651c9b0620a}'
$Nome    = 'W10M_CARTAO'

function Sair($m) { Write-Host "`n$m" -ForegroundColor Red; exit 1 }
function Reg {
    $ErrorActionPreference = 'Continue'
    $saida = & reg.exe @args 2>&1
    if ($LASTEXITCODE -ne 0) { throw ("reg " + ($args -join ' ') + ": " + ($saida -join ' ')) }
}
function Existe($chave) {
    $ErrorActionPreference = 'Continue'
    & reg.exe query $chave *> $null
    return ($LASTEXITCODE -eq 0)
}

$eu = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $eu.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Sair 'Abre a PowerShell como administrador e repete.'
}
$d = @(Get-Disk | Where-Object { ([string]$_.Guid -eq $DiscoId) -and -not $_.IsBoot -and -not $_.IsSystem })
if ($d.Count -ne 1) { Sair 'Nao encontro o cartao do Windows Mobile. Nada foi alterado.' }
$p = @(Get-Partition -DiskNumber $d[0].Number | Where-Object { [string]$_.Guid -eq $MainOS })
if ($p.Count -ne 1) { Sair 'Nao encontro a particao MainOS. Nada foi alterado.' }
$p = $p[0]
if (-not $p.DriveLetter -or [int][char]$p.DriveLetter -eq 0) {
    $p | Add-PartitionAccessPath -AssignDriveLetter | Out-Null
    Start-Sleep -Seconds 2
    $p = Get-Partition -DiskNumber $d[0].Number -PartitionNumber $p.PartitionNumber
}
$letra = [string]$p.DriveLetter
$hive = $letra + ':\Windows\System32\config\SYSTEM'
if (-not (Test-Path -LiteralPath $hive)) { Sair "Nao encontro $hive" }
Write-Host ("Cartao no disco {0}, MainOS em {1}:" -f $d[0].Number, $letra)

if (Existe "HKLM\$Nome") { Reg unload "HKLM\$Nome" }
Reg load "HKLM\$Nome" $hive
$erro = $null
try {
    $c = "HKLM\$Nome\ControlSet001"
    if (-not (Existe "$c\Services\BasicDisplay")) { throw 'registo inesperado' }
    $bak = 'C:\platform-tools\SYSTEM-cartao.bak'
    if (-not (Test-Path -LiteralPath $bak)) { Reg save "HKLM\$Nome" $bak; Write-Host "Copia de seguranca: $bak" }

    # aceitar o ecra generico (sem isto o Windows espera para sempre pelo Adreno 530)
    $g = "$c\Control\GraphicsDrivers\BasicDisplay"
    Reg add $g /v DisableBasicDisplayFallback /t REG_DWORD /d 0 /f
    Reg add $g /v EnableBasicDisplayFallback /t REG_DWORD /d 1 /f
    Write-Host 'Ecra generico: permitido'

    # servicos ligados a hardware do Elite x3 ou a telemetria da HP e da Microsoft
    foreach ($s in 'cnghwassist', 'hpiris', 'HPOEMNativeService', 'SystemHPToolSvc', 'TelRepSvc', 'TelWatSvc', 'DiagTrack') {
        if (Existe "$c\Services\$s") {
            Reg add "$c\Services\$s" /v Start /t REG_DWORD /d 4 /f
            Write-Host "Desligado: $s"
        }
    }
    & reg.exe query $g
} catch { $erro = $_.Exception.Message }
[gc]::Collect()
$ok = $false
foreach ($i in 1..5) {
    try { Reg unload "HKLM\$Nome"; $ok = $true; break } catch { Start-Sleep -Seconds 1 }
}
if ($erro) { Sair "Falhou: $erro" }
if (-not $ok) { Sair 'Nao consegui fechar o registo do cartao. Reinicia o PC antes de tirar o cartao.' }
try { Write-VolumeCache -DriveLetter $letra } catch { }
Write-Host "`nAJUSTES FEITOS." -ForegroundColor Green
Write-Host 'Ejeta o cartao no Explorador antes de o tirares.'
