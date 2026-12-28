# Alivia a lentidao do Windows 10 Mobile desligando servicos pesados que martelam
# o unico nucleo e o microSD (indexacao, superfetch, telemetria, mapas, updates).
# Correr numa PowerShell de administrador, com o cartao no leitor:
#   powershell -ExecutionPolicy Bypass -File C:\platform-tools\acelerar.ps1
#   -Repor   volta a por os servicos como estavam
# So mexe no arranque (Start) destes servicos. Nada de hardware. Reversivel.
param([switch]$Repor)
$ErrorActionPreference = 'Stop'
$DiscoId = '{ae420040-13dd-41f2-ae7f-0dc35854c8d7}'
$MainOS  = '{a76b8ce2-0187-4c13-8fca-8651c9b0620a}'

# servico -> start original (2 = automatico, 3 = a pedido). Desligado = 4.
$Servicos = @(
    @('DIAGTRACK', 2),          # telemetria
    @('Sysmain', 2),            # superfetch (prefetch para cartao lento e contraproducente)
    @('WSearch', 2),            # indexacao da pesquisa (muito I/O)
    @('MapsBroker', 2),         # mapas offline
    @('wuauserv', 3),           # Windows Update
    @('dmwappushservice', 3),   # mensagens de gestao
    @('RETAILDEMO', 3)          # modo de demonstracao de loja
)

function Sair($m) { Write-Host "`n$m" -ForegroundColor Red; exit 1 }
function Correr($exe, [string[]]$lista) {
    $ErrorActionPreference = 'Continue'
    $saida = & $exe $lista 2>&1
    return @{ Codigo = $LASTEXITCODE; Texto = ($saida -join "`n") }
}
function RegOk([string[]]$lista) {
    $r = Correr 'reg.exe' $lista
    if ($r.Codigo -ne 0) { throw ('reg ' + ($lista -join ' ') + ': ' + $r.Texto) }
}

# carrega a hive do cartao, escreve os valores DWORD e fecha-a sempre
function Ajustar($ficheiro, $nome, $valores) {
    if ((Correr 'reg.exe' @('query', "HKLM\$nome")).Codigo -eq 0) { RegOk @('unload', "HKLM\$nome") }
    RegOk @('load', "HKLM\$nome", $ficheiro)
    $erro = $null
    try {
        foreach ($v in $valores) {
            $chave = "HKLM\$nome\" + $v[0]
            # so mexe se o servico existir (a chave Start ja la esta)
            if ((Correr 'reg.exe' @('query', $chave, '/v', 'Start')).Codigo -ne 0) { continue }
            RegOk @('add', $chave, '/v', 'Start', '/t', 'REG_DWORD', '/d', [string]$v[1], '/f')
        }
    } catch { $erro = $_.Exception.Message }
    [gc]::Collect()
    $ok = $false
    foreach ($i in 1..5) {
        try { RegOk @('unload', "HKLM\$nome"); $ok = $true; break } catch { Start-Sleep -Seconds 1 }
    }
    if (-not $ok) { throw 'nao consegui fechar o registo do cartao. Reinicia o PC antes de tirar o cartao.' }
    if ($erro) { throw $erro }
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
$raiz = [string]$p.DriveLetter + ':\'
$config = $raiz + 'Windows\System32\config\'
if (-not (Test-Path -LiteralPath ($raiz + 'Windows\System32\uixmobile.dll'))) { Sair "A unidade $raiz nao e a MainOS" }
Write-Host "MainOS em $raiz"

# copia do registo do cartao, tal como esta antes de mexer
$copia = 'C:\platform-tools\copia-registo\' + (Get-Date -Format 'yyyyMMdd-HHmmss')
try {
    if ((Correr 'reg.exe' @('query', 'HKLM\W10M_CARTAO_SYS')).Codigo -eq 0) { RegOk @('unload', 'HKLM\W10M_CARTAO_SYS') }
    New-Item -ItemType Directory -Force -Path $copia | Out-Null
    foreach ($f in 'SYSTEM', 'SYSTEM.LOG1', 'SYSTEM.LOG2') {
        if ($f -eq 'SYSTEM' -or (Test-Path -LiteralPath ($config + $f))) { Copy-Item -LiteralPath ($config + $f) -Destination $copia -Force }
    }
} catch { Sair ('Nao consegui copiar o registo. Nada foi alterado. ' + $_.Exception.Message) }
Write-Host "Copia do registo em $copia"

$novo = if ($Repor) { 'original' } else { 4 }
$valores = foreach ($s in $Servicos) {
    $start = if ($Repor) { $s[1] } else { 4 }
    , @("ControlSet001\Services\$($s[0])", $start)
}
try {
    Ajustar ($config + 'SYSTEM') 'W10M_CARTAO_SYS' $valores
} catch { Sair ('Falhou: ' + $_.Exception.Message) }

if ($Repor) {
    Write-Host "`nServicos repostos ao original." -ForegroundColor Green
} else {
    Write-Host "`nServicos pesados desligados:" -ForegroundColor Green
    $Servicos | ForEach-Object { Write-Host ('  ' + $_[0]) }
}
Write-Host 'Ejeta o cartao no Explorador antes de o tirares.'
