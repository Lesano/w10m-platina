# Grava o w10m-cartao.bin no microSD. Correr numa PowerShell de administrador:
#   powershell -ExecutionPolicy Bypass -File C:\platform-tools\gravar-cartao.ps1
# So aceita um disco amovivel (USB/SD) entre 50 e 70 GB que nao seja do sistema.
param([string]$Ficheiro = 'C:\platform-tools\w10m-cartao.bin')
$ErrorActionPreference = 'Stop'

function Sair($m) { Write-Host "`n$m" -ForegroundColor Red; exit 1 }

$eu = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $eu.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Sair 'Abre a PowerShell como administrador e repete.'
}
if (-not (Test-Path -LiteralPath $Ficheiro)) { Sair "Nao encontro $Ficheiro" }

$discos = @(Get-Disk | Where-Object {
    (@('USB', 'SD', 'MMC') -contains [string]$_.BusType) -and
    (-not $_.IsBoot) -and (-not $_.IsSystem) -and
    ($_.Size -gt 50GB) -and ($_.Size -lt 70GB) })
if ($discos.Count -eq 0) {
    Get-Disk | Format-Table Number, FriendlyName, BusType, Size, IsSystem | Out-Host
    Sair 'Nao encontro o cartao de 64 GB. Nada foi alterado.'
}
if ($discos.Count -gt 1) {
    $discos | Format-Table Number, FriendlyName, BusType, Size | Out-Host
    Sair 'Ha mais do que um disco possivel. Tira os outros e repete. Nada foi alterado.'
}
$d = $discos[0]
$n = [int]$d.Number
$vols = @(Get-Partition -DiskNumber $n -ErrorAction SilentlyContinue | Where-Object { $_.DriveLetter } |
    ForEach-Object { '{0}: ({1})' -f $_.DriveLetter, (Get-Volume -DriveLetter $_.DriveLetter).FileSystemLabel })
Write-Host ''
Write-Host ("Disco {0}: {1}, ligacao {2}, {3:N1} GB" -f $n, $d.FriendlyName, $d.BusType, ($d.Size / 1GB)) -ForegroundColor Yellow
Write-Host ("Unidades: " + $(if ($vols.Count) { $vols -join ', ' } else { 'nenhuma com letra' }))
Write-Host 'TUDO o que esta neste disco vai ser apagado.' -ForegroundColor Yellow
if ((Read-Host 'Escreve APAGAR para continuar') -cne 'APAGAR') { Sair 'Cancelado. Nada foi alterado.' }

Add-Type -TypeDefinition @'
using System;
using System.ComponentModel;
using System.IO;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;

public static class Cartao
{
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern SafeFileHandle CreateFileW(string n, uint acc, uint share, IntPtr sec, uint disp, uint flags, IntPtr t);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool SetFilePointerEx(SafeFileHandle h, long off, IntPtr np, uint m);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool WriteFile(SafeFileHandle h, IntPtr b, uint n, out uint done, IntPtr o);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool ReadFile(SafeFileHandle h, IntPtr b, uint n, out uint done, IntPtr o);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern IntPtr VirtualAlloc(IntPtr a, UIntPtr n, uint t, uint p);

    static SafeFileHandle disk;
    static IntPtr mem;

    static void Fail(string what) { throw new Win32Exception(Marshal.GetLastWin32Error(), what + ": " + new Win32Exception(Marshal.GetLastWin32Error()).Message); }

    static void Io(bool write, long off, byte[] b, int n)
    {
        uint done;
        if (!SetFilePointerEx(disk, off, IntPtr.Zero, 0)) Fail("posicao");
        if (write) Marshal.Copy(b, 0, mem, n);
        if (!(write ? WriteFile(disk, mem, (uint)n, out done, IntPtr.Zero) : ReadFile(disk, mem, (uint)n, out done, IntPtr.Zero)))
            Fail((write ? "escrita" : "leitura") + " em " + off);
        if (done != (uint)n) throw new IOException("transferencia incompleta em " + off);
        if (!write) Marshal.Copy(mem, b, 0, n);
    }

    static void Fill(Stream s, byte[] b, int n)
    {
        int o = 0;
        while (o < n) { int k = s.Read(b, o, n - o); if (k <= 0) throw new IOException("ficheiro incompleto"); o += k; }
    }

    // passagem = true grava, false compara. O bloco 0 (tabela de particoes) fica para o fim.
    static void Pass(FileStream f, uint[] ix, int bs, bool write)
    {
        const int Max = 8;
        byte[] a = new byte[bs * Max], c = new byte[bs * Max];
        int i = 1, last = -1;
        f.Position = 2L * bs;
        while (i < ix.Length)
        {
            int k = 1;
            while (k < Max && i + k < ix.Length && ix[i + k] == ix[i] + k) k++;
            Fill(f, a, k * bs);
            One(ix[i], a, c, k * bs, bs, write);
            i += k;
            int p = (int)(100L * i / ix.Length);
            if (p != last) { Console.Write("\r  {0} {1,3}%", write ? "A gravar...   " : "A verificar...", p); last = p; }
        }
        Console.WriteLine();
    }

    static void One(uint block, byte[] a, byte[] c, int n, int bs, bool write)
    {
        long off = (long)block * bs;
        if (write) { Io(true, off, a, n); return; }
        Io(false, off, c, n);
        for (int j = 0; j < n; j++) if (a[j] != c[j]) throw new IOException("o cartao devolveu dados diferentes em " + (off + j));
    }

    public static void Run(int number, string file, long size)
    {
        using (FileStream f = new FileStream(file, FileMode.Open, FileAccess.Read, FileShare.Read, 1 << 20))
        {
            byte[] h = new byte[16];
            Fill(f, h, 16);
            if (System.Text.Encoding.ASCII.GetString(h, 0, 8) != "W10MSD01") throw new IOException("ficheiro errado");
            int bs = BitConverter.ToInt32(h, 8), n = BitConverter.ToInt32(h, 12);
            if (bs != 131072 || n < 2 || f.Length != ((long)n + 1) * bs) throw new IOException("ficheiro incompleto");
            byte[] t = new byte[4 * n];
            Fill(f, t, t.Length);
            uint[] ix = new uint[n];
            Buffer.BlockCopy(t, 0, ix, 0, t.Length);
            if (ix[0] != 0 || ((long)ix[n - 1] + 1) * bs > size) throw new IOException("o disco e pequeno demais");
            mem = VirtualAlloc(IntPtr.Zero, (UIntPtr)(uint)(bs * 8), 0x3000, 4);
            if (mem == IntPtr.Zero) Fail("memoria");
            disk = CreateFileW("\\\\.\\PhysicalDrive" + number, 0xC0000000, 3, IntPtr.Zero, 3, 0x80000000, IntPtr.Zero);
            if (disk.IsInvalid) Fail("abrir o disco");
            using (disk)
            {
                Pass(f, ix, bs, true);
                Pass(f, ix, bs, false);
                byte[] a = new byte[bs], c = new byte[bs];
                f.Position = bs;
                Fill(f, a, bs);
                One(0, a, c, bs, bs, true);
                One(0, a, c, bs, bs, false);
            }
        }
    }
}
'@

# confirmar outra vez, mesmo antes de apagar, que o disco e o mesmo
$agora = Get-Disk -Number $n
if ($agora.UniqueId -ne $d.UniqueId -or $agora.Size -ne $d.Size -or $agora.IsBoot -or $agora.IsSystem) {
    Sair 'O disco mudou entretanto. Nada foi alterado.'
}
Write-Host '  A limpar as particoes antigas...'
if ([string]$agora.PartitionStyle -ne 'RAW') {
    Clear-Disk -Number $n -RemoveData -RemoveOEM -Confirm:$false
}
try {
    [Cartao]::Run($n, $Ficheiro, [long]$agora.Size)
} catch {
    Sair ("Falhou: " + $_.Exception.GetBaseException().Message)
}
Write-Host "`nCARTAO PRONTO E VERIFICADO." -ForegroundColor Green
Write-Host 'Tira o cartao do PC. Se o Windows pedir para formatar, responde que nao.'
