# Liga o USB em modo dispositivo (MTP) no microSD do Windows 10 Mobile.
# Regista o controlador DWC3 (ACPI\QCOM2484, ja exposto pelo UEFI) ao driver ufxsynopsys.
# Correr numa PowerShell de administrador, com o cartao no leitor:
#   powershell -ExecutionPolicy Bypass -File C:\platform-tools\configurar-usb.ps1
# Para desfazer (tirar o registo do USB, deixa tudo como estava):
#   powershell -ExecutionPolicy Bypass -File C:\platform-tools\configurar-usb.ps1 -Repor
param([switch]$Repor)
$ErrorActionPreference = 'Stop'
$DiscoId = '{ae420040-13dd-41f2-ae7f-0dc35854c8d7}'
$MainOS  = '{a76b8ce2-0187-4c13-8fca-8651c9b0620a}'
$Nome    = 'W10M_CARTAO_SYS'
$Hid     = 'QCOM2484'
$Servico = 'ufxsynopsys'
$ClasUsb = '{BBBE8734-08FA-4966-B6A6-4E5AD010CDD7}'   # classe "USB Function Controller"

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
    [DllImport("advapi32.dll", CharSet = CharSet.Unicode)] static extern int RegDeleteTreeW(IntPtr k, string s);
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
    public static void Apagar(string c) { IntPtr h = Abrir(c); try { RegDeleteTreeW(h, null); } finally { RegCloseKey(h); } }
}
'@

$eu = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $eu.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Sair 'Abre a PowerShell como administrador e repete.'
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
if (-not (Test-Path -LiteralPath ($raiz + 'Windows\System32\drivers\ufxsynopsys.sys'))) {
    Sair "A unidade $raiz nao e a MainOS (nao vejo ufxsynopsys.sys)"
}
Write-Host "MainOS em $raiz"

# 2. registo SYSTEM
if ((Correr 'reg.exe' @('query', "HKLM\$Nome")).Codigo -eq 0) { RegOk @('unload', "HKLM\$Nome") }
try { RegOk @('load', "HKLM\$Nome", ($raiz + 'Windows\System32\config\SYSTEM')) } catch { Sair $_.Exception.Message }
$erro = $null
try {
    $sel = Correr 'reg.exe' @('query', "HKLM\$Nome\Select", '/v', 'Default')
    if ($sel.Texto -notmatch 'REG_DWORD\s+0x1\b') { throw 'o registo do cartao nao usa o ControlSet001' }
    $cs = "$Nome\ControlSet001"
    [ChaveCartao]::Privilegios()
    $k = "$cs\Enum\ACPI\$Hid\0"

    if ($Repor) {
        if ((Correr 'reg.exe' @('query', "HKLM\$k")).Codigo -eq 0) { [ChaveCartao]::Apagar($k) }
        Write-Host "Removido: ACPI\$Hid" -ForegroundColor Yellow
    } else {
        # garantir que os drivers de funcao arrancam a pedido (nao desligados)
        foreach ($s in 'ufxsynopsys', 'ufx01000') {
            $sv = "HKLM\$cs\Services\$s"
            if ((Correr 'reg.exe' @('query', $sv)).Codigo -ne 0) { throw "falta o servico $s na imagem" }
            RegOk @('add', $sv, '/v', 'Start', '/t', 'REG_DWORD', '/d', '3', '/f')
        }
        # registar o controlador (criar a arvore nivel a nivel)
        $n = "$cs\Enum"
        foreach ($x in 'ACPI', $Hid, '0') { $n = "$n\$x"; [ChaveCartao]::Criar($n) }
        [ChaveCartao]::Texto($k, 'HardwareID', 7, "ACPI\$Hid`0*$Hid`0")
        [ChaveCartao]::Texto($k, 'Service', 1, $Servico)
        [ChaveCartao]::Texto($k, 'ClassGUID', 1, $ClasUsb)
        [ChaveCartao]::Valor($k, 'ConfigFlags', 4, [byte[]](0, 0, 0, 0))
        $ver = Correr 'reg.exe' @('query', "HKLM\$k", '/v', 'Service')
        if ($ver.Texto -notmatch $Servico) { throw 'o aparelho nao ficou no registo' }
    }
} catch { $erro = $_.Exception.Message }
[gc]::Collect()
[gc]::WaitForPendingFinalizers()
$ok = $false
foreach ($i in 1..5) {
    try { RegOk @('unload', "HKLM\$Nome"); $ok = $true; break } catch { Start-Sleep -Seconds 1 }
}
if (-not $ok) { Sair 'Nao consegui fechar o registo do cartao. Reinicia o PC antes de tirar o cartao.' }
if ($erro) { Sair "Falhou: $erro" }
try { Write-VolumeCache -DriveLetter $raiz.Substring(0, 1) } catch { }
if ($Repor) {
    Write-Host "`nUSB REPOSTO (sem registo do controlador)." -ForegroundColor Green
} else {
    Write-Host "`nUSB CONFIGURADO: ACPI\$Hid -> $Servico" -ForegroundColor Green
}
Write-Host 'Ejeta o cartao no Explorador antes de o tirares.'
