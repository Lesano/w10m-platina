#!/usr/bin/env python3
"""Uso (em ~/edk2-arm32): ponto.py N
 0 = controlo: desenha o quadro vermelho e para (o Windows nao arranca)
 1 = entrada do ntoskrnl   2 = HalInitializeProcessor   3 = HalInitSystem
 4 = HalAllProcessorsStarted   5 = HalReportResourceUsage
 9 = so o bugcheck
Quando o kernel chega ao ponto N aparece um quadro roxo (A). Se houver
bugcheck, aparece um quadro vermelho (B = codigo, 1 a 3 = parametros)."""
import re, sys

POINTS = {0: ('', ''), 1: ('ntoskrnl.exe', ''), 2: ('hal.dll', 'HalInitializeProcessor'),
          3: ('hal.dll', 'HalInitSystem'), 4: ('hal.dll', 'HalAllProcessorsStarted'),
          5: ('hal.dll', 'HalReportResourceUsage'), 9: ('', '')}
C = r"""// PONTO-INICIO
#define PONTO         @N@
#define PONTO_MODULE  "@M@"
#define PONTO_EXPORT  "@E@"
#define RD16(a)       (*(volatile UINT16 *)(UINTN)(a))
#define RD32(a)       (*(volatile UINT32 *)(UINTN)(a))
#define FB_PA         0x9D400000U
#define DATA_PA       0x9E000000U
#define MAX_HITS      8

// codigo ARM independente da posicao: +0 ponto, +4 bugcheck, +8 parametros
STATIC CONST UINT32  mShow[] = {
  0xEA00000B, 0xEA000010, 0x00000000, 0x00000000, 0x00000000, 0x2C977B6F, 0x73CF73E7, 0x79CF5BC9,
  0x724979EF, 0x7BCF7BEF, 0x6BAE7BED, 0x6B6E7927, 0x79E479E7, 0xF10C00C0, 0xE51FC034, 0xE88C000F,
  0xE58CE010, 0xE3A02000, 0xEA000004, 0xF10C00C0, 0xE51FC04C, 0xE88C000F, 0xE58CE010, 0xE3A02001,
  0xE28CD702, 0xE24F0064, 0xE1A0100C, 0xEB000002, 0xF57FF04F, 0xE320F002, 0xEAFFFFFD, 0xE92D47F0,
  0xE24DD008, 0xE3085640, 0xE3069700, 0xE1A08000, 0xE1A0A001, 0xE3001000, 0xE3520000, 0xE340500C,
  0xE34F1FA0, 0xE3409011, 0x03035D60, 0xE498400C, 0x03001070, 0x030391E0, 0x03405008, 0x034F1F70,
  0x0340900C, 0xE1A03005, 0xE7841103, 0xE2833001, 0xE1590003, 0x1AFFFFFB, 0xE3520000, 0x0A000014,
  0xE59A0000, 0xE1A01008, 0xE58D0000, 0xE1A00004, 0xE3A02FC1, 0xE3A0300B, 0xEB000032, 0xE3A07001,
  0xE3A06000, 0xE79A0107, 0xE2862FCF, 0xE1A01008, 0xE58D0000, 0xE1A00004, 0xE1A03007, 0xEB000029,
  0xE2877001, 0xE2866038, 0xE3570005, 0x1AFFFFF4, 0xEA00001C, 0xE5900008, 0xE1A01008, 0xE58D0000,
  0xE1A00004, 0xE3A02C02, 0xE3A0300A, 0xEB00001D, 0xE3A06F8E, 0xE3A07001, 0xE2470001, 0xE3500001,
  0x0A000003, 0xE3500000, 0x1A000003, 0xEE110F10, 0xEA000002, 0xEE120F50, 0xEA000000, 0xEE120F10,
  0xE58D0000, 0xE1A00004, 0xE1A01008, 0xE1A02006, 0xE1A03007, 0xEB00000B, 0xE2866038, 0xE2877001,
  0xE3560E2E, 0x1AFFFFEB, 0xE0840105, 0xE2855008, 0xEE070F3A, 0xE2800020, 0xE1550009, 0x3AFFFFFA,
  0xE28DD008, 0xE8BD87F0, 0xE92D4FF0, 0xE301E0E0, 0xE0813083, 0xE0270E92, 0xE3A08000, 0xE1D330B0,
  0xE3A0A001, 0xE3E09000, 0xE2875C01, 0xE1A041A8, 0xE3A06000, 0xE0444104, 0xE284400E, 0xE04471A6,
  0xE11A0733, 0x17859106, 0xE2866001, 0xE3560018, 0x1AFFFFF9, 0xE2888001, 0xE085500E, 0xE3580028,
  0x1AFFFFF1, 0xE301B0E0, 0xE3A0A000, 0xE0200B92, 0xE3A0E01C, 0xE3A0800F, 0xE3A05001, 0xE3E06000,
  0xE2809C02, 0xE59D2024, 0xE04E010A, 0xE3A04000, 0xE0080032, 0xE0810080, 0xE1D070B0, 0xE1A00009,
  0xE1A021A4, 0xE3A03000, 0xE0422102, 0xE282200E, 0xE042C1A3, 0xE1150C37, 0x17806103, 0xE2833001,
  0xE3530018, 0x1AFFFFF9, 0xE2844001, 0xE080000B, 0xE3540028, 0x1AFFFFF1, 0xE28AA001, 0xE2899080,
  0xE35A0008, 0x1AFFFFE6, 0xE8BD8FF0,
};

STATIC CONST UINT32  mRam[3][2] = {
  { 0x80000000, 0x85600000 }, { 0x95400000, 0x9D400000 }, { 0xA2000000, 0xB0000000 }
};

STATIC UINT32  mCode;

STATIC BOOLEAN
SameText (UINT32 A, CONST CHAR8 *B)
{
  CHAR8  X, Y;

  do {
    X = *(volatile CHAR8 *)(UINTN)A++;
    Y = *B++;
    if ((X >= 'A') && (X <= 'Z')) {
      X += 32;
    }

    if ((Y >= 'A') && (Y <= 'Z')) {
      Y += 32;
    }

    if (X != Y) {
      return FALSE;
    }
  } while (X != 0);

  return TRUE;
}

STATIC BOOLEAN
IsImage (UINT32 Base, UINT32 Limit, CONST CHAR8 *Module)
{
  UINT32  Pe, Size, Rva, Name;

  if (RD16 (Base) != 0x5A4D) {
    return FALSE;
  }

  Pe = RD32 (Base + 0x3C);
  if ((Pe > 0x800) || ((Pe & 3) != 0) || (RD32 (Base + Pe) != 0x00004550) || (RD16 (Base + Pe + 4) != 0x01C4)) {
    return FALSE;
  }

  Size = RD32 (Base + Pe + 24 + 56);
  Rva  = RD32 (Base + Pe + 24 + 96);
  if ((Size < 0x10000) || (Size > Limit - Base) || (Rva == 0) || (Rva >= Size - 40)) {
    return FALSE;
  }

  Name = RD32 (Base + Rva + 12);
  return (BOOLEAN)((Name < Size) && SameText (Base + Name, Module));
}

// endereco fisico de uma funcao exportada, ou da entrada se Export for ""
STATIC UINT32
FindSite (UINT32 Base, CONST CHAR8 *Export)
{
  UINT32  Opt, Exp, Count, Names, I, J;

  Opt = Base + RD32 (Base + 0x3C) + 24;
  if (*Export == 0) {
    return Base + (RD32 (Opt + 16) & ~1U);
  }

  Exp   = Base + RD32 (Opt + 96);
  Count = RD32 (Exp + 24);
  Names = Base + RD32 (Exp + 32);
  for (I = 0; I < Count; I++) {
    if (SameText (Base + RD32 (Names + 4 * I), Export)) {
      J = RD16 (Base + RD32 (Exp + 36) + 2 * I);
      return Base + (RD32 (Base + RD32 (Exp + 28) + 4 * J) & ~1U);
    }
  }

  return 0;
}

// escreve "ldr pc, [pc]" + destino (Thumb -> ARM)
STATIC VOID
Hook (UINT32 Site, UINT32 Target)
{
  UINT32  A;

  A = Site;
  if ((A & 2) != 0) {
    RD16 (A) = 0xBF00;
    A       += 2;
  }

  RD16 (A)     = 0xF8DF;
  RD16 (A + 2) = 0xF000;
  RD32 (A + 4) = Target;
  WriteBackDataCacheRange ((VOID *)(UINTN)Site, 12);
  InvalidateInstructionCacheRange ((VOID *)(UINTN)Site, 12);
}

STATIC VOID
SetShow (UINT32 Fb, UINT32 Data)
{
  RD32 (mCode + 8)  = Fb;
  RD32 (mCode + 12) = Data;
  RD32 (mCode + 16) = PONTO;
  WriteBackDataCacheRange ((VOID *)(UINTN)mCode, sizeof (mShow));
  InvalidateInstructionCacheRange ((VOID *)(UINTN)mCode, sizeof (mShow));
}

STATIC VOID
PontoPrepare (VOID)
{
  EFI_PHYSICAL_ADDRESS  Mem;
  EFI_STATUS            Status;

  Status = gBS->AllocatePages (AllocateAnyPages, EfiReservedMemoryType, 512, &Mem);
  if (EFI_ERROR (Status)) {
    Print (L"  Ponto: sem memoria (%r)\r\n", Status);
    return;
  }

  mCode = ((UINT32)Mem + 0xFFFFF) & ~0xFFFFFU;
  CopyMem ((VOID *)(UINTN)mCode, mShow, sizeof (mShow));
  if (PONTO == 0) {
    SetShow (FB_PA, DATA_PA + 0x100);
    ((VOID (*)(UINT32, UINT32, UINT32, UINT32))(UINTN)(mCode + 4))(0x12345678, 0x9ABCDEF0, 0xCAFE, 0x660);
  }
}

STATIC BOOLEAN
InRam (UINT32 A)
{
  UINT32  R;

  for (R = 0; R < 3; R++) {
    if ((A >= mRam[R][0]) && (A < mRam[R][1])) {
      return TRUE;
    }
  }

  return FALSE;
}

// a tabela so conta se traduzir mesmo o primeiro MB do kernel
STATIC BOOLEAN
RealTable (UINT32 Table, UINT32 Va, UINT32 Kernel)
{
  UINT32  Off, W;

  for (Off = 0; Off < 0x100000; Off += 0x8000) {
    W = RD32 (Table + (((Va + Off) >> 20) << 2));
    if (((W & 3) != 1) || !InRam (W & 0xFFFFFC00)) {
      return FALSE;
    }

    W = RD32 ((W & 0xFFFFFC00) + ((((Va + Off) >> 12) & 0xFF) << 2));
    if (((W & 2) == 0) || ((W & 0xFFFFF000) != Kernel + Off)) {
      return FALSE;
    }
  }

  return TRUE;
}

STATIC VOID
Ponto (VOID)
{
  UINT32   Kernel, Module, Sites[3], Pages[MAX_HITS], Tables[MAX_HITS], Dom;
  UINT32   R, A, I, J, W, T, NPages, NTables, Long, Free, Va;
  BOOLEAN  Ok;

  if (mCode == 0) {
    return;
  }

  Kernel = 0;
  Module = 0;
  for (R = 0; R < 3; R++) {
    for (A = mRam[R][0]; A < mRam[R][1]; A += 0x1000) {
      if ((Kernel == 0) && IsImage (A, mRam[R][1], "ntoskrnl.exe")) {
        Kernel = A;
      }

      if ((PONTO != 9) && (Module == 0) && IsImage (A, mRam[R][1], PONTO_MODULE)) {
        Module = A;
      }
    }
  }

  DEBUG ((DEBUG_ERROR, "\nPonto %d: kernel %08x modulo %08x\n", PONTO, Kernel, Module));
  if (Kernel == 0) {
    return;
  }

  Sites[0] = FindSite (Kernel, "KeBugCheck");
  Sites[1] = FindSite (Kernel, "KeBugCheckEx");
  Sites[2] = (Module != 0) ? FindSite (Module, PONTO_EXPORT) : 0;
  DEBUG ((DEBUG_ERROR, "bugcheck %08x %08x ponto %08x\n", Sites[0], Sites[1], Sites[2]));

  // 1: tabelas de paginas que mapeiam o inicio do kernel
  NPages = 0;
  Long   = 0;
  for (R = 0; R < 3; R++) {
    for (A = mRam[R][0]; A < mRam[R][1] - 16; A += 4) {
      W = RD32 (A);
      if ((W & 0xFFFFF000) != Kernel) {
        continue;
      }

      if (((W & 2) != 0) && ((RD32 (A + 4) & 0xFFFFF002) == ((Kernel + 0x1000) | 2)) && (NPages < MAX_HITS)) {
        Pages[NPages++] = A;
      } else if (((W & 3) == 3) && ((A & 7) == 0) && ((RD32 (A + 8) & 0xFFFFF003) == ((Kernel + 0x1000) | 3))) {
        Long++;
      }
    }
  }

  // 2: tabelas de primeiro nivel que apontam para elas
  NTables = 0;
  Dom     = 0;
  Va      = 0;
  for (R = 0; R < 3; R++) {
    for (A = mRam[R][0]; A < mRam[R][1]; A += 4) {
      W = RD32 (A);
      if (((W & 3) != 1) || ((A & 0x3FFF) < 0x2000)) {
        continue;
      }

      for (I = 0; I < NPages; I++) {
        if (((W & 0xFFFFFC00) == (Pages[I] & 0xFFFFFC00)) && (NTables < MAX_HITS)) {
          Va = ((A & 0x3FFF) << 18) | ((Pages[I] & 0x3FC) << 10);
          if (!RealTable (A & ~0x3FFFU, Va, Kernel)) {
            continue;
          }

          Tables[NTables++] = A & ~0x3FFFU;
          Dom               = W & 0x1E0;
          DEBUG ((DEBUG_ERROR, "tabela %08x kernel em %08x\n", A & ~0x3FFFU, Va));
          break;
        }
      }
    }
  }

  DEBUG ((DEBUG_ERROR, "paginas %d longas %d tabelas %d\n", NPages, Long, NTables));

  // 3: sete entradas livres seguidas, iguais em todas as tabelas
  Free = 0;
  for (I = 0x900; (I < 0xFF0) && (NTables != 0) && (Free == 0); I++) {
    Ok = TRUE;
    for (T = 0; T < NTables; T++) {
      for (J = 0; J < 7; J++) {
        if (RD32 (Tables[T] + 4 * (I + J)) != 0) {
          Ok = FALSE;
        }
      }
    }

    if (Ok) {
      Free = I;
    }
  }

  DEBUG ((DEBUG_ERROR, "janela %08x\n", Free << 20));
  if (Free == 0) {
    return;
  }

  // seccoes de 1 MB: 5 do ecra, 1 de dados, 1 de codigo (so de leitura, executavel)
  for (T = 0; T < NTables; T++) {
    for (J = 0; J < 5; J++) {
      RD32 (Tables[T] + 4 * (Free + J)) = (FB_PA + (J << 20)) | Dom | 0x1412;
    }

    RD32 (Tables[T] + 4 * (Free + 5)) = DATA_PA | Dom | 0x1412;
    RD32 (Tables[T] + 4 * (Free + 6)) = mCode | Dom | 0x940E;
    WriteBackDataCacheRange ((VOID *)(UINTN)(Tables[T] + 4 * Free), 28);
  }

  SetShow (Free << 20, ((Free + 5) << 20) + 0x100);
  for (I = 0; I < 3; I++) {
    if (Sites[I] != 0) {
      Hook (Sites[I], ((Free + 6) << 20) + ((I < 2) ? 4 : 0));
    }
  }

  DEBUG ((DEBUG_ERROR, "ganchos instalados\n"));
}
// PONTO-FIM

"""

def main():
    if len(sys.argv) != 2 or not sys.argv[1].isdigit() or int(sys.argv[1]) not in POINTS:
        sys.exit(__doc__)
    n = int(sys.argv[1])
    module, export = POINTS[n]
    lib = 'PlatinaPkg/Library/PlatinaBootLib/'
    p = lib + 'PlatinaBoot.c'
    s = open(p).read()
    head = 'STATIC VOID EFIAPI\nOnExitBs'
    call = '  Status = BootFromRamDisk ();'
    if s.count(head) != 1 or s.count(call) != 1:
        sys.exit('Falta a faixa verde: corre primeiro o faixa.py')
    # tirar tudo o que as versoes anteriores acrescentaram
    s = re.sub(r'// CONTROLO-INICIO\n.*?// CONTROLO-FIM\n\n', '', s, flags=re.S)
    s = re.sub(r'// PONTO-INICIO\n.*?// PONTO-FIM\n\n', '', s, flags=re.S)
    s = re.sub(r'STATIC CONST UINT16  mBcStub\[\].*?(?=STATIC VOID EFIAPI\nOnExitBs)', '', s, flags=re.S)
    for old in ('PatchKernel', 'Ponto', 'TestResets', 'PontoPrepare'):
        s = s.replace('  %s ();\n' % old, '')
    code = C.replace('@N@', str(n)).replace('@M@', module).replace('@E@', export)
    s = s.replace(head, code + head, 1)
    s = s.replace(call, '  PontoPrepare ();\n' + call, 1)
    loop = '  for (Pass = 0; Pass < 600; Pass++) {'
    assert s.count(loop) == 1
    s = s.replace(loop, '  Ponto ();\n' + loop, 1)
    inc = '#include <Library/CacheMaintenanceLib.h>\n'
    if inc not in s:
        s = s.replace('#include <Library/BaseLib.h>\n', '#include <Library/BaseLib.h>\n' + inc, 1)
    open(p, 'w').write(s)
    t = open(lib + 'PlatinaBootLib.inf').read()
    if 'CacheMaintenanceLib' not in t:
        open(lib + 'PlatinaBootLib.inf', 'w').write(t.replace('  BaseLib\n', '  BaseLib\n  CacheMaintenanceLib\n', 1))

    # ACPI: um so nucleo e sem PSCI, porque as chamadas SMC bloqueiam
    a = 'PlatinaPkg/Drivers/PlatinaAcpiDxe/PlatinaAcpiDxe.c'
    t = open(a).read()
    u = t.replace('Cpu[8];', 'Cpu[1];').replace('Index < 8; Index++', 'Index < 1; Index++')
    u = u.replace('&mFadt[129], BIT0)', '&mFadt[129], 0)')
    if 'Cpu[1];' not in u or '&mFadt[129], 0)' not in u:
        sys.exit('ACPI diferente do esperado')
    open(a, 'w').write(u)
    print('Ponto %d instalado %s %s' % (n, module, export))

main()
