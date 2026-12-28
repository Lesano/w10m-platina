# Prepara as particoes Data e DPP do microSD para o primeiro arranque do Windows 10 Mobile.
# Correr numa PowerShell de administrador, com o cartao no leitor:
#   powershell -ExecutionPolicy Bypass -File C:\platform-tools\preparar-contas.ps1
# Cria pastas em Data e formata so a DPP (8 MB), e so se ela estiver por formatar.
$ErrorActionPreference = 'Stop'
$DiscoId = '{ae420040-13dd-41f2-ae7f-0dc35854c8d7}'
$DataId  = '{0a0f6733-1e38-415f-bb6b-438b79bbf613}'
$DppId   = '{052c2aa5-0375-4a98-b0a2-1289c0f06209}'

function Sair($m) { Write-Host "`n$m" -ForegroundColor Red; exit 1 }

$eu = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $eu.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Sair 'Abre a PowerShell como administrador e repete.'
}
$d = @(Get-Disk | Where-Object { ([string]$_.Guid -eq $DiscoId) -and -not $_.IsBoot -and -not $_.IsSystem })
if ($d.Count -ne 1) { Sair 'Nao encontro o cartao do Windows Mobile. Nada foi alterado.' }
$n = $d[0].Number

function Particao($id, $nome) {
    $p = @(Get-Partition -DiskNumber $n | Where-Object { [string]$_.Guid -eq $id })
    if ($p.Count -ne 1) { throw "nao encontro a particao $nome" }
    return $p[0]
}
function ComLetra($id, $nome, [scriptblock]$fazer) {
    $p = Particao $id $nome
    $nova = $false
    if (-not $p.DriveLetter -or [int][char]$p.DriveLetter -eq 0) {
        $p | Add-PartitionAccessPath -AssignDriveLetter | Out-Null
        Start-Sleep -Seconds 2
        $p = Particao $id $nome
        $nova = $true
    }
    $l = [string]$p.DriveLetter
    try { & $fazer $l }
    finally {
        try { Write-VolumeCache -DriveLetter $l } catch { }
        if ($nova) { try { Remove-PartitionAccessPath -DiskNumber $n -PartitionNumber $p.PartitionNumber -AccessPath ($l + ':\') } catch { } }
    }
}

try {
    # 1. particao DPP: C:\DPP aponta para ela e a FFU traz-na por formatar
    $dpp = Particao $DppId 'DPP'
    if ($dpp.Size -ne 8MB) { throw 'a particao DPP nao tem 8 MB' }
    $v = $dpp | Get-Volume -ErrorAction SilentlyContinue
    if ($v -and [string]$v.FileSystem) {
        Write-Host ('DPP ja formatada: ' + $v.FileSystem)
    } else {
        $dpp | Format-Volume -FileSystem FAT -NewFileSystemLabel 'DPP' -Confirm:$false -Force | Out-Null
        $v = Particao $DppId 'DPP' | Get-Volume
        if (-not [string]$v.FileSystem) { throw 'a DPP continua por formatar' }
        Write-Host ('DPP formatada: ' + $v.FileSystem)
    }

    # 2. pastas que os drivers da Qualcomm criariam
    ComLetra $DataId 'Data' {
        param($l)
        $raiz = $l + ':\ProgramData'
        if (-not (Test-Path -LiteralPath $raiz)) { throw 'nao encontro ProgramData na particao Data' }
        foreach ($p in 'SFS', 'rfs\shared', 'rfs\msm\mpss\shared', 'rfs\msm\adsp\shared', 'rfs\mdm\mpss\shared',
                       'rfs\mdm\adsp\shared', 'rfs\mdm\sparrow\shared', 'rfs\apq\gnss\shared') {
            New-Item -ItemType Directory -Force -Path "$raiz\Qualcomm\$p" | Out-Null
        }
        Write-Host ('Pastas criadas: ' + @(Get-ChildItem -LiteralPath "$raiz\Qualcomm" -Recurse -Directory).Count)
    }
} catch { Sair ('Falhou: ' + $_.Exception.Message) }
Write-Host "`nCARTAO PREPARADO." -ForegroundColor Green
Write-Host 'Ejeta o cartao no Explorador antes de o tirares.'
