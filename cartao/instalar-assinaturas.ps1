# Instala no microSD as assinaturas (.cat) da Microsoft dos ficheiros 1080x1920.
# Correr numa PowerShell de administrador, com o cartao no leitor:
#   powershell -ExecutionPolicy Bypass -File C:\platform-tools\instalar-assinaturas.ps1
# Precisa das pastas res1080\p0 e res1080\p1 criadas pelo instalar-ecra.ps1.
$ErrorActionPreference = 'Stop'
$Pasta   = 'C:\platform-tools\res1080'
$DiscoId = '{ae420040-13dd-41f2-ae7f-0dc35854c8d7}'
$MainOS  = '{a76b8ce2-0187-4c13-8fca-8651c9b0620a}'
$Sub     = 'Windows\System32\CatRoot\{F750E6C3-38EE-11D1-85E5-00C04FC295EE}'
$Fim     = '~628844477771337a~arm~~8.15.14393.'
$Cats    = @{ p0 = 'Microsoft.MainOS.Production_RES_'; p1 = 'Microsoft.PRERELEASE_PROTECTED.MainOS_RES_' }

function Sair($m) { Write-Host "`n$m" -ForegroundColor Red; exit 1 }
function Correr($exe, [string[]]$lista) {
    $ErrorActionPreference = 'Continue'
    $saida = & $exe $lista 2>&1
    return @{ Codigo = $LASTEXITCODE; Texto = ($saida -join "`n") }
}
function Iguais($a, $b) {
    return (Get-FileHash -LiteralPath $a).Hash -eq (Get-FileHash -LiteralPath $b).Hash
}

$eu = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $eu.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Sair 'Abre a PowerShell como administrador e repete.'
}
foreach ($k in 'p0', 'p1') {
    if (-not (Test-Path -LiteralPath "$Pasta\$k\update.cat")) { Sair "Falta $Pasta\$k\update.cat. Corre primeiro o instalar-ecra.ps1." }
}

# 1. cartao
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
$destino = $raiz + $Sub
if (-not (Test-Path -LiteralPath $destino)) { Sair "A unidade $raiz nao tem a pasta das assinaturas" }
Write-Host "MainOS em $raiz"

# 2. confirmar que os ficheiros do ecra estao mesmo no cartao
$bons = 0; $maus = @()
foreach ($k in 'p0', 'p1') {
    foreach ($comp in Get-ChildItem -LiteralPath "$Pasta\$k" -Directory) {
        foreach ($f in Get-ChildItem -LiteralPath $comp.FullName -Recurse -File) {
            $rel = $f.FullName.Substring($comp.FullName.Length + 1)
            $novo = $raiz + $rel
            if ((Test-Path -LiteralPath $novo) -and (Iguais $novo $f.FullName)) { $bons++ } else { $maus += $rel }
        }
    }
}
Write-Host "Ficheiros do ecra certos no cartao: $bons de 65"
if ($maus.Count -gt 0 -or $bons -ne 65) {
    $maus | Select-Object -First 10 | ForEach-Object { Write-Host "  falta ou esta estragado: $_" -ForegroundColor Yellow }
    Sair 'Os ficheiros do ecra nao estao completos no cartao. Corre outra vez o instalar-ecra.ps1 e depois este.'
}

# 3. assinaturas
$tmp = Join-Path $Pasta 'cat'
try {
    if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Recurse -Force }
    New-Item -ItemType Directory -Path $tmp | Out-Null
    $nomes = @{}
    foreach ($k in 'p0', 'p1') {
        $nomes[$k] = $Cats[$k] + '1080x1920' + $Fim + '1066.cat'
        Copy-Item -LiteralPath "$Pasta\$k\update.cat" -Destination (Join-Path $tmp $nomes[$k])
    }
    $r = Correr 'robocopy.exe' @($tmp, $destino, '/B', '/COPY:DT', '/R:1', '/W:1', '/NFL', '/NDL', '/NJH', '/NP')
    if ($r.Codigo -ge 8) { throw ('robocopy: ' + $r.Texto) }
    foreach ($k in 'p0', 'p1') {
        $novo = Join-Path $destino $nomes[$k]
        if (-not (Iguais $novo "$Pasta\$k\update.cat")) { throw "copia errada: $novo" }
        # mesmas regras de acesso da assinatura 1440x2560
        try {
            $irmao = Join-Path $destino ($Cats[$k] + '1440x2560' + $Fim + '953.cat')
            $sddl = (Get-Acl -LiteralPath $irmao).GetSecurityDescriptorSddlForm('Access')
            $regras = New-Object Security.AccessControl.FileSecurity
            $regras.SetSecurityDescriptorSddlForm($sddl, 'Access')
            [IO.File]::SetAccessControl($novo, $regras)
        } catch { Write-Host "Aviso: regras de acesso por omissao em $($nomes[$k])" -ForegroundColor Yellow }
    }
} catch { Sair ('Falhou: ' + $_.Exception.Message) }
Write-Host 'Assinaturas instaladas: 2'

# 4. lista de assinaturas guardada pelo Windows: nao vem na imagem original, e refeita no arranque
$cache = $raiz + 'Windows\System32\CodeIntegrity\bootcat.cache'
if (Test-Path -LiteralPath $cache) {
    try { Remove-Item -LiteralPath $cache -Force } catch {
        [void](Correr 'takeown.exe' @('/F', $cache, '/A'))
        [void](Correr 'icacls.exe' @($cache, '/grant', '*S-1-5-32-544:F'))
        try { Remove-Item -LiteralPath $cache -Force } catch { }
    }
    if (Test-Path -LiteralPath $cache) { Write-Host 'Aviso: a lista antiga ficou no cartao (bootcat.cache)' -ForegroundColor Yellow }
    else { Write-Host 'Lista antiga apagada (bootcat.cache)' }
} else { Write-Host 'Sem lista antiga (bootcat.cache)' }

try { Write-VolumeCache -DriveLetter $raiz.Substring(0, 1) } catch { }
Write-Host "`nASSINATURAS INSTALADAS." -ForegroundColor Green
Write-Host 'Ejeta o cartao no Explorador antes de o tirares.'
