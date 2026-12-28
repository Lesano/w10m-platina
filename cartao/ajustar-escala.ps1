# Acerta o tamanho das letras e dos botoes no Windows 10 Mobile (cartao no leitor).
# Correr numa PowerShell de administrador:
#   powershell -ExecutionPolicy Bypass -File C:\platform-tools\ajustar-escala.ps1
#   sem mais nada:  250%, a escala certa para este ecra
#   -Escala 300     letras e botoes maiores
#   -Escala 0       tira o ajuste (volta tudo a ficar minusculo)
param([ValidateSet(0, 250, 300)][int]$Escala = 250)
$ErrorActionPreference = 'Stop'
$DiscoId = '{ae420040-13dd-41f2-ae7f-0dc35854c8d7}'
$MainOS  = '{a76b8ce2-0187-4c13-8fca-8651c9b0620a}'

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
    [DllImport("advapi32.dll", CharSet = CharSet.Unicode)] static extern int RegDeleteValueW(IntPtr k, string n);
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
    public static void Apagar(string c, string n) {
        IntPtr h = Abrir(c);
        try { int e = RegDeleteValueW(h, n); if (e != 2) Ver(e); } finally { RegCloseKey(h); }
    }
    public static void Texto(string c, string n, uint tipo, string s) { Valor(c, n, tipo, Encoding.Unicode.GetBytes(s + "\0")); }
}
'@

# EDID (cartao de identidade) do ecra: 1080x1920, 60 Hz. Sem ele o Windows nem faz a conta da escala.
# A medida aqui e maior do que a real, porque ele ignora ecras com menos de 160 cm2; a real vai a seguir.
$Edid = '00FFFFFFFFFFFF0061A9030001000000011A0103800C15780AEE91A3544C99260F50540000000101010101010101010101010101010120373878408028702814A40078D50000001E000000FC004D692038204C6974650A202020000000FD00324B1EA00F000A2020202020200000001000000000000000000000000000000085'

# da o EDID (ou tira-o) a cada monitor que o Windows ja registou no cartao
function Monitores($nome, $por) {
    $base = "$nome\ControlSet001\Enum\DISPLAY"
    $r = Correr 'reg.exe' @('query', "HKLM\$base", '/s', '/f', 'HardwareID', '/v')
    $raizes = @($r.Texto -split "`n" | ForEach-Object { $_.Trim() } |
        Where-Object { $_ -match '^HKEY_LOCAL_MACHINE\\.*\\Enum\\DISPLAY\\[^\\]+\\[^\\]+$' } | Select-Object -Unique)
    if ($raizes.Count -eq 0 -and $por) { throw 'o Windows ainda nao registou nenhum monitor no cartao' }
    $bytes = [byte[]](0..127 | ForEach-Object { [Convert]::ToByte($Edid.Substring(2 * $_, 2), 16) })
    [ChaveCartao]::Privilegios()
    foreach ($m in $raizes) {
        $k = $m.Substring('HKEY_LOCAL_MACHINE\'.Length)
        foreach ($x in 'Device Parameters', 'EDID_OVERRIDE') { $k = "$k\$x"; [ChaveCartao]::Criar($k) }
        if ($por) { [ChaveCartao]::Valor($k, '0', 3, $bytes) } else { [ChaveCartao]::Apagar($k, '0') }
        Write-Host ('Monitor: ' + $m.Substring($m.IndexOf('DISPLAY\')))
    }
    return
}

# abre um registo do cartao, escreve os valores e fecha-o sempre
function Ajustar($ficheiro, $nome, $valores, $mon) {
    if ((Correr 'reg.exe' @('query', "HKLM\$nome")).Codigo -eq 0) { RegOk @('unload', "HKLM\$nome") }
    RegOk @('load', "HKLM\$nome", $ficheiro)
    $erro = $null
    try {
        foreach ($v in $valores) {
            $chave = "HKLM\$nome\" + $v[0]
            if ($v[2] -ne 0) {
                RegOk @('add', $chave, '/v', $v[1], '/t', 'REG_DWORD', '/d', [string]$v[2], '/f')
            } elseif ((Correr 'reg.exe' @('query', $chave, '/v', $v[1])).Codigo -eq 0) {
                RegOk @('delete', $chave, '/v', $v[1], '/f')
            }
        }
        if ($mon -ne $null) { Monitores $nome $mon }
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

try {
    # largura e altura, em mm, da zona de 1080x1920 que o Windows usa. O dxgkrnl.sys calcula
    # a escala a partir daqui: 68x121 (a medida real) da 250%, 64x114 da 300%
    $mm = @{ 0 = @(0, 0); 250 = @(68, 121); 300 = @(64, 114) }[$Escala]
    Ajustar ($config + 'SYSTEM') 'W10M_CARTAO_SYS' @(
        @('ControlSet001\Services\PhysicalDisplaySizeOverride', 'Width', $mm[0]),
        @('ControlSet001\Services\PhysicalDisplaySizeOverride', 'Height', $mm[1])) ($Escala -ne 0)
    # tirar a escala a parte da interface: tem de ser igual a do ecra, senao o dwm fecha-se
    Ajustar ($config + 'SOFTWARE') 'W10M_CARTAO_SW' @(
        , @('Microsoft\UIX', 'PixelsPerViewPixelOverride', 0)) $null
} catch { Sair ('Falhou: ' + $_.Exception.Message) }
try { Write-VolumeCache -DriveLetter $raiz.Substring(0, 1) } catch { }
Write-Host 'Escala a parte da interface: retirada'
if ($Escala -eq 0) { Write-Host "`nESCALA RETIRADA: volta a ser a do Windows" -ForegroundColor Green }
else { Write-Host "`nESCALA AJUSTADA: $Escala (ecra de $($mm[0]) x $($mm[1]) mm)" -ForegroundColor Green }
Write-Host 'Ejeta o cartao no Explorador antes de o tirares.'
