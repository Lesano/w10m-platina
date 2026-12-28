# Instala no microSD o driver do toque e dos botoes (pltouch.sys) para o Windows 10 Mobile.
# Correr numa PowerShell de administrador, com o cartao no leitor:
#   powershell -ExecutionPolicy Bypass -File C:\platform-tools\instalar-toque.ps1
# Se o driver ja correu no telemovel, mostra tambem o que ele registou.
# Partes do driver: projeto op3w10m, Copyright (c) 2026 chivchivooo, licenca MIT.
$ErrorActionPreference = 'Stop'
$DiscoId = '{ae420040-13dd-41f2-ae7f-0dc35854c8d7}'
$MainOS  = '{a76b8ce2-0187-4c13-8fca-8651c9b0620a}'
$Nome    = 'W10M_CARTAO_SYS'
$Sha     = '@@SHA@@'
$Driver  = @'
@@B64@@
'@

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

# a chave Enum so aceita escritas do proprio Windows: abre-se com o privilegio de copia de seguranca
Add-Type -TypeDefinition @'
using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
using System.Text;
public static class ChaveCartao {
    [StructLayout(LayoutKind.Sequential, Pack = 4)] struct Priv { public uint N; public long Luid; public uint At; }
    [DllImport("advapi32.dll", SetLastError = true)] static extern bool OpenProcessToken(IntPtr p, uint a, out IntPtr t);
    [DllImport("advapi32.dll", SetLastError = true, CharSet = CharSet.Unicode)] static extern bool LookupPrivilegeValueW(string s, string n, out long l);
    [DllImport("advapi32.dll", SetLastError = true)] static extern bool AdjustTokenPrivileges(IntPtr t, bool d, ref Priv n, int l, IntPtr a, IntPtr b);
    [DllImport("kernel32.dll")] static extern IntPtr GetCurrentProcess();
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
    [DllImport("advapi32.dll", CharSet = CharSet.Unicode)] static extern int RegCreateKeyExW(IntPtr k, string s, int r, string c, uint o, uint a, IntPtr sec, out IntPtr h, out uint d);
    [DllImport("advapi32.dll", CharSet = CharSet.Unicode)] static extern int RegSetValueExW(IntPtr k, string n, int r, uint t, byte[] d, int l);
    [DllImport("advapi32.dll")] static extern int RegCloseKey(IntPtr k);
    static readonly IntPtr HKLM = new IntPtr(unchecked((int)0x80000002));
    static void Ver(int e) { if (e != 0) throw new Win32Exception(e); }
    public static void Privilegios() {
        IntPtr t;
        if (!OpenProcessToken(GetCurrentProcess(), 0x28, out t)) throw new Win32Exception();
        foreach (string n in new string[] { "SeBackupPrivilege", "SeRestorePrivilege" }) {
            Priv p = new Priv(); p.N = 1; p.At = 2;
            if (!LookupPrivilegeValueW(null, n, out p.Luid)) throw new Win32Exception();
            bool ok = AdjustTokenPrivileges(t, false, ref p, 0, IntPtr.Zero, IntPtr.Zero);
            int e = Marshal.GetLastWin32Error();
            if (!ok || e != 0) throw new Win32Exception(e);
        }
        CloseHandle(t);
    }
    static IntPtr Abrir(string c) {
        IntPtr h; uint d;
        Ver(RegCreateKeyExW(HKLM, c, 0, null, 4, 0x2001F, IntPtr.Zero, out h, out d));
        return h;
    }
    public static void Criar(string c) { RegCloseKey(Abrir(c)); }
    public static void Valor(string c, string n, uint tipo, byte[] dados) {
        IntPtr h = Abrir(c);
        try { Ver(RegSetValueExW(h, n, 0, tipo, dados, dados.Length)); } finally { RegCloseKey(h); }
    }
    public static void Texto(string c, string n, uint tipo, string s) { Valor(c, n, tipo, Encoding.Unicode.GetBytes(s + "\0")); }
}
'@

$eu = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $eu.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Sair 'Abre a PowerShell como administrador e repete.'
}

# 1. o ficheiro do driver
$tmp = Join-Path $env:TEMP 'pltouch-cartao'
if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Recurse -Force }
New-Item -ItemType Directory -Path $tmp | Out-Null
$sys = Join-Path $tmp 'pltouch.sys'
[IO.File]::WriteAllBytes($sys, [Convert]::FromBase64String($Driver))
if ((Get-FileHash -LiteralPath $sys -Algorithm SHA256).Hash -ne $Sha) { Sair 'O driver dentro deste script esta estragado. Descarrega o script outra vez.' }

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
$pasta = $raiz + 'Windows\System32\drivers'
if (-not (Test-Path -LiteralPath "$pasta\hidclass.sys")) { Sair "A unidade $raiz nao e a MainOS" }
Write-Host "MainOS em $raiz"

try {
    $r = Correr 'robocopy.exe' @($tmp, $pasta, 'pltouch.sys', '/B', '/COPY:DT', '/IS', '/IT', '/R:1', '/W:1', '/NFL', '/NDL', '/NJH', '/NP')
    if ($r.Codigo -ge 8) { throw ('robocopy: ' + $r.Texto) }
    if ((Get-FileHash -LiteralPath "$pasta\pltouch.sys" -Algorithm SHA256).Hash -ne $Sha) { throw 'a copia do driver ficou errada' }
} catch { Sair ('Falhou: ' + $_.Exception.Message) }
Write-Host 'Driver copiado: pltouch.sys'

# 3. registo SYSTEM
if ((Correr 'reg.exe' @('query', "HKLM\$Nome")).Codigo -eq 0) { RegOk @('unload', "HKLM\$Nome") }
try { RegOk @('load', "HKLM\$Nome", ($raiz + 'Windows\System32\config\SYSTEM')) } catch { Sair $_.Exception.Message }
$erro = $null
try {
    $sel = Correr 'reg.exe' @('query', "HKLM\$Nome\Select", '/v', 'Default')
    if ($sel.Texto -notmatch 'REG_DWORD\s+0x1\b') { throw 'o registo do cartao nao usa o ControlSet001' }
    $cs = "$Nome\ControlSet001"
    $serv = "HKLM\$cs\Services\pltouch"

    $antes = Correr 'reg.exe' @('query', "$serv\Parameters")
    if ($antes.Codigo -eq 0) {
        Write-Host "`nO que o driver registou no telemovel:" -ForegroundColor Cyan
        Write-Host $antes.Texto.Trim()
        Write-Host ''
    }

    RegOk @('add', $serv, '/v', 'Type', '/t', 'REG_DWORD', '/d', '1', '/f')
    RegOk @('add', $serv, '/v', 'Start', '/t', 'REG_DWORD', '/d', '3', '/f')
    RegOk @('add', $serv, '/v', 'ErrorControl', '/t', 'REG_DWORD', '/d', '1', '/f')
    RegOk @('add', $serv, '/v', 'ImagePath', '/t', 'REG_EXPAND_SZ', '/d', '\SystemRoot\System32\drivers\pltouch.sys', '/f')
    RegOk @('add', $serv, '/v', 'DisplayName', '/t', 'REG_SZ', '/d', 'Mi 8 Lite toque e botoes', '/f')

    [ChaveCartao]::Privilegios()
    $k = "$cs\Enum"
    foreach ($x in 'ACPI', 'PLAT0001', '0') { $k = "$k\$x"; [ChaveCartao]::Criar($k) }
    [ChaveCartao]::Texto($k, 'HardwareID', 7, "ACPI\VEN_PLAT&DEV_0001`0ACPI\PLAT0001`0*PLAT0001`0")
    [ChaveCartao]::Texto($k, 'Service', 1, 'pltouch')
    [ChaveCartao]::Texto($k, 'ClassGUID', 1, '{745a17a0-74d3-11d0-b6fe-00a0c90f57da}')
    [ChaveCartao]::Valor($k, 'ConfigFlags', 4, [byte[]](0, 0, 0, 0))
    $ver = Correr 'reg.exe' @('query', "HKLM\$k", '/v', 'Service')
    if ($ver.Texto -notmatch 'pltouch') { throw 'o aparelho nao ficou no registo' }
} catch { $erro = $_.Exception.Message }
[gc]::Collect()
[gc]::WaitForPendingFinalizers()
$ok = $false
foreach ($i in 1..5) {
    try { RegOk @('unload', "HKLM\$Nome"); $ok = $true; break } catch { Start-Sleep -Seconds 1 }
}
if (-not $ok) { Sair 'Nao consegui fechar o registo do cartao. Reinicia o PC antes de tirar o cartao.' }
if ($erro) { Sair "Falhou: $erro" }
Write-Host 'Aparelho registado: ACPI\PLAT0001'
try { Write-VolumeCache -DriveLetter $raiz.Substring(0, 1) } catch { }
Write-Host "`nTOQUE E BOTOES INSTALADOS." -ForegroundColor Green
Write-Host 'Ejeta o cartao no Explorador antes de o tirares.'
