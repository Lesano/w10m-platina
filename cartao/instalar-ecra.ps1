# Instala no microSD os ficheiros de interface 1080x1920 da Microsoft.
# Correr numa PowerShell de administrador, com o cartao no leitor:
#   powershell -ExecutionPolicy Bypass -File C:\platform-tools\instalar-ecra.ps1
# So acrescenta ficheiros novos na MainOS do cartao e ajusta o registo SOFTWARE.
$ErrorActionPreference = 'Stop'
$Pasta   = 'C:\platform-tools\res1080'
$DiscoId = '{ae420040-13dd-41f2-ae7f-0dc35854c8d7}'
$MainOS  = '{a76b8ce2-0187-4c13-8fca-8651c9b0620a}'
$Nome    = 'W10M_CARTAO_SW'
$Cabs    = 'microsoft.mainos.production_res_1080x1920.cbs_9e3dc3a97dea3802d7b85a9357d46e894314a9cb.cab',
           'microsoft.prerelease_protected.mainos_res_1080x1920.cbs_6d6667aae61e60be3512da4a4378155eabb792e9.cab'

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

$eu = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $eu.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Sair 'Abre a PowerShell como administrador e repete.'
}

# 1. pacotes: o fim do nome e o SHA-1 do ficheiro
foreach ($c in $Cabs) {
    $f = Join-Path $Pasta $c
    if (-not (Test-Path -LiteralPath $f)) { Sair "Falta o ficheiro $f" }
    $certo = $c.Substring($c.LastIndexOf('_') + 1, 40)
    if ((Get-FileHash -LiteralPath $f -Algorithm SHA1).Hash -ne $certo) { Sair "Ficheiro incompleto, descarrega outra vez: $c" }
}

# 2. cartao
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
if (-not (Test-Path -LiteralPath ($raiz + 'Windows\System32\UIXMobileAssets1440x2560.dll'))) { Sair "A unidade $raiz nao e a MainOS" }
Write-Host "MainOS em $raiz"

$total = 0; $semRegras = 0
try {
    for ($i = 0; $i -lt $Cabs.Count; $i++) {
        $dir = Join-Path $Pasta "p$i"
        if (Test-Path -LiteralPath $dir) { Remove-Item -LiteralPath $dir -Recurse -Force }
        New-Item -ItemType Directory -Path $dir | Out-Null
        $r = Correr 'expand.exe' @('-F:*', (Join-Path $Pasta $Cabs[$i]), $dir)
        if ($r.Codigo -ne 0) { throw ('expand: ' + $r.Texto) }
        foreach ($comp in Get-ChildItem -LiteralPath $dir -Directory) {
            $fich = @(Get-ChildItem -LiteralPath $comp.FullName -Recurse -File | Where-Object { $_.DirectoryName -ne $comp.FullName })
            if ($fich.Count -eq 0) { continue }
            foreach ($sub in Get-ChildItem -LiteralPath $comp.FullName -Directory) {
                $r = Correr 'robocopy.exe' @($sub.FullName, ($raiz + $sub.Name), '/E', '/B', '/COPY:DT', '/DCOPY:T', '/R:1', '/W:1', '/NFL', '/NDL', '/NJH', '/NP')
                if ($r.Codigo -ge 8) { throw ('robocopy: ' + $r.Texto) }
            }
            foreach ($f in $fich) {
                $rel = $f.FullName.Substring($comp.FullName.Length + 1)
                $novo = $raiz + $rel
                if ((Get-FileHash -LiteralPath $novo).Hash -ne (Get-FileHash -LiteralPath $f.FullName).Hash) { throw "copia errada: $rel" }
                # mesmas regras de acesso do ficheiro 1440x2560 correspondente
                $irmao = $raiz + $rel.Replace('1080x1920', '1440x2560')
                try {
                    $sddl = (Get-Acl -LiteralPath $irmao).GetSecurityDescriptorSddlForm('Access')
                    $regras = New-Object Security.AccessControl.FileSecurity
                    $regras.SetSecurityDescriptorSddlForm($sddl, 'Access')
                    [IO.File]::SetAccessControl($novo, $regras)
                } catch { $semRegras++ }
                $total++
            }
        }
    }
} catch { Sair ('Falhou: ' + $_.Exception.Message) }
if (-not (Test-Path -LiteralPath ($raiz + 'Windows\System32\UIXMobileAssets1080x1920.dll'))) { Sair 'Falta o UIXMobileAssets1080x1920.dll' }
Write-Host "Ficheiros instalados: $total (com regras de acesso por omissao: $semRegras)"

# 3. registo SOFTWARE
$avisos = @()
if ((Correr 'reg.exe' @('query', "HKLM\$Nome")).Codigo -eq 0) { RegOk @('unload', "HKLM\$Nome") }
try { RegOk @('load', "HKLM\$Nome", ($raiz + 'Windows\System32\config\SOFTWARE')) } catch { Sair $_.Exception.Message }
$m = "HKLM\$Nome\Microsoft"
$ajustes = @(
    # desenhar por software e lento: dar tempo ao UIX em vez de o matar
    @('add', "$m\UIX", '/v', 'WatchDogTimeout', '/t', 'REG_DWORD', '/d', '600000', '/f'),
    @('add', "$m\UIX", '/v', 'WatchDogFailFast', '/t', 'REG_DWORD', '/d', '0', '/f'),
    # sem a pagina de registo da HP
    @('add', "$m\Shell\OOBE", '/v', 'CustomOOBEGuid', '/t', 'REG_SZ', '/f'),
    @('add', "$m\Shell\OOBE", '/v', 'CustomOOBEPartnerName', '/t', 'REG_SZ', '/f'),
    @('add', "$m\Shell\OOBE", '/v', 'CustomOOBETaskName', '/t', 'REG_SZ', '/f'),
    @('add', "$m\Shell\OOBE", '/v', 'CustomOOBETocTaskName', '/t', 'REG_SZ', '/f'))
foreach ($a in $ajustes) { try { RegOk $a } catch { $avisos += $_.Exception.Message } }
[gc]::Collect()
$ok = $false
foreach ($i in 1..5) {
    try { RegOk @('unload', "HKLM\$Nome"); $ok = $true; break } catch { Start-Sleep -Seconds 1 }
}
if (-not $ok) { Sair 'Nao consegui fechar o registo do cartao. Reinicia o PC antes de tirar o cartao.' }
foreach ($a in $avisos) { Write-Host "Aviso: $a" -ForegroundColor Yellow }
try { Write-VolumeCache -DriveLetter $raiz.Substring(0, 1) } catch { }
Write-Host "`nECRA INSTALADO." -ForegroundColor Green
Write-Host 'Ejeta o cartao no Explorador antes de o tirares.'
