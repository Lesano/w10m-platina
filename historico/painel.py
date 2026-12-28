#!/usr/bin/env python3
"""Uso (em ~/edk2-arm32): painel.py
Faz o kernel do W10M escrever no ecra por onde passa. Linhas azuis:
 numero, quantas vezes passou, quem chamou, primeiro argumento
 1 HalInitSystem  2 HalInitializeProcessor  3 HalAllProcessorsStarted
 4 HalReportResourceUsage  5 IoCreateDriver  6 IoCreateDevice
 7 KeWaitForSingleObject  8 relogio (endereco em execucao, LR)
Linhas vermelhas: bugcheck. B = codigo, P1, P2; C = P3, P4, quem chamou;
 D = PC, LR, SP da excecao; E = enderecos encontrados na pilha."""
import re, sys

C = r"""// PONTO-INICIO
#define RD16(a)       (*(volatile UINT16 *)(UINTN)(a))
#define RD32(a)       (*(volatile UINT32 *)(UINTN)(a))
#define MAX_HITS      8

// codigo Thumb independente da posicao: +0x20 bugcheck, +0x40 marca
STATIC CONST UINT32  mLive[] = {
  0x2C977B6F, 0x73CF73E7, 0x79CF5BC9, 0x724979EF, 0x7BCF7BEF, 0x6BAE7BED, 0x6B6E7927, 0x79E479E7,
  0xE92DB673, 0x4669500F, 0x002CF2AF, 0xF93AF000, 0xE7FDBF30, 0x00000000, 0x00000000, 0x00000000,
  0xF3EFB510, 0xB6738400, 0x4601460A, 0x0050F2AF, 0xF804F000, 0x8100F384, 0xBF00BD10, 0xB084B570,
  0x4605460C, 0x2C086951, 0xD10C6810, 0xF1066816, 0xF0000078, 0xB920F81D, 0x0080F106, 0xF818F000,
  0x2000B190, 0xF2432100, 0x23000260, 0x7230F6CF, 0x3100E9CD, 0x0202E9CD, 0x46214628, 0x46234622,
  0xF814F000, 0xBD70B004, 0x1080F8D6, 0xE7EA6FB0, 0x3FFFF1B0, 0x2001BFC4, 0xEE074770, 0xF3BF0F18,
  0xEE178F6F, 0xF0000F14, 0x47700001, 0x4FF0E92D, 0xB0A7AF03, 0xF6404683, 0xF2CC0000, 0x92030030,
  0x0F38EE07, 0x8F6FF3BF, 0x0F14EE17, 0xF04007C0, 0xF24480D6, 0xF44F7000, 0xF6C93207, 0xF2405062,
  0xFB010E00, 0xF8D70002, 0xF2CCC024, 0x69B90E20, 0x7500F44F, 0x4200F04F, 0x1880F44F, 0x6912F240,
  0x91024676, 0xF5B54679, 0xD0097F40, 0x6F80F5B5, 0x80B5F000, 0x5F91EBB5, 0xEBB5BF18, 0xD1055F97,
  0x0280F502, 0x5680F506, 0xE7EC3501, 0x0A85EB0E, 0x4008F85A, 0x0409EA04, 0xD1F12C12, 0xA020F8D7,
  0x46042193, 0x0910F10D, 0x040BF361, 0x21004686, 0x68284635, 0xF8492922, 0xF5040021, 0xBF045080,
  0x0493F242, 0x6400F6C9, 0xF8453101, 0x29234B04, 0xD1EE4604, 0x0107F06F, 0x31084634, 0x4F3AEE07,
  0x292B3420, 0xF04FD3F9, 0xF3BF0000, 0xEE088F4F, 0xF3BF0F17, 0xF3BF8F4F, 0xB1938F6F, 0x0083EB02,
  0x3108F44F, 0x58452B08, 0x0501F105, 0xF5005045, 0xEE073008, 0x95020F3E, 0xF005D103, 0x2801001F,
  0xF40ED141, 0x21006070, 0x462A1885, 0xF8422300, 0x3301C023, 0x7F1BF5B3, 0x3101D1F9, 0x5287F502,
  0xD1F3291E, 0x20019B03, 0x46289000, 0x22004659, 0x0800F04F, 0xF8BEF000, 0x24089B02, 0x46594628,
  0x94002202, 0xF8B6F000, 0x462869FB, 0x220B4659, 0xF0009400, 0x4628F8AF, 0x22144659, 0x94004653,
  0xF8A8F000, 0x0007F06F, 0x30084629, 0x1F3EEE07, 0xF5B03120, 0xD3F87F1E, 0x0801F108, 0x5587F505,
  0x0F1EF1B8, 0x2000D1EE, 0xF3BF4631, 0xF8598F4F, 0x30012020, 0xF8412823, 0xD1F82B04, 0x0007F06F,
  0xEE073008, 0x36206F3A, 0xD3F9282B, 0xF3BF2000, 0xEE088F4F, 0xF3BF0F17, 0xF3BF8F4F, 0xB0278F6F,
  0x8FF0E8BD, 0x47F0E92D, 0x460DB08E, 0x69CE4681, 0x0800F240, 0xF6CF6808, 0x684978A0, 0x68AA2300,
  0xE88D2700, 0x46480107, 0x220B2109, 0xFEFEF7FF, 0x230068E8, 0x696A69A9, 0x0107E88D, 0x210A4648,
  0xF7FF220C, 0x3520FEF3, 0xD11407B0, 0xF7FF4630, 0xB980FEDF, 0x0084F106, 0xFEDAF7FF, 0xF8D6B958,
  0x23000080, 0x6F726FB1, 0x0107E88D, 0x210B4648, 0xF7FF220D, 0xF10DFEDB, 0x20000A14, 0x7020F84A,
  0x28093001, 0x2401D1FA, 0xF2C82700, 0xF2401400, 0x260038FE, 0xBF180528, 0xD1032E00, 0xF7FF4628,
  0xB970FEB7, 0xF1046828, 0x400141FC, 0xBF0442A1, 0x0027F84A, 0x45463701, 0x3504BF9E, 0x2F093601,
  0xF242D3E8, 0xF10A0600, 0x250C0404, 0x7660F6CF, 0x0C04F854, 0xE8F42300, 0xE88D1203, 0x46480047,
  0x220E4629, 0xFEA2F7FF, 0x2D0F3501, 0xB00ED1F0, 0x87F0E8BD, 0x47F0E92D, 0xC020F8DD, 0x0F00F1BC,
  0xEB02D039, 0xF64C0282, 0xF6CC48CD, 0xF04F48CC, 0xEB0039FF, 0xF5001002, 0x20CD5E08, 0x0C01F1AC,
  0x0A00F04F, 0xEA4F4677, 0xFA23028C, 0xF002F202, 0xF831020F, 0xFBAA5012, 0x08A22408, 0xEBA22400,
  0x320E0282, 0x4346B2E6, 0x2696EBA2, 0xF606FA25, 0xBF1807F6, 0x9024F847, 0x2C0F3401, 0xF10AD1F2,
  0xF5070A01, 0xF1BA5787, 0xD1E40F19, 0x0E50F10E, 0x0F00F1BC, 0xE8BDD1D2, 0x000087F0,
};

STATIC CONST UINT32  mRam[3][2] = {
  { 0x80000000, 0x85600000 }, { 0x95400000, 0x9D400000 }, { 0xA2000000, 0xB0000000 }
};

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

STATIC UINT32
Translate (UINT32 Table, UINT32 Va)
{
  UINT32  W;

  W = RD32 (Table + ((Va >> 20) << 2));
  if (((W & 3) != 1) || !InRam (W & 0xFFFFFC00)) {
    return 0;
  }

  W = RD32 ((W & 0xFFFFFC00) + (((Va >> 12) & 0xFF) << 2));
  return ((W & 2) != 0) ? ((W & 0xFFFFF000) | (Va & 0xFFF)) : 0;
}

// B.W (Link = 0) ou BL (Link = 1)
STATIC VOID
Branch (UINT32 Site, UINT32 Dest, UINT32 Link)
{
  UINT32  O, Sg, J1, J2;

  O  = Dest - (Site + 4);
  Sg = (O >> 24) & 1;
  J1 = (((O >> 23) & 1) ^ Sg) ^ 1;
  J2 = (((O >> 22) & 1) ^ Sg) ^ 1;
  RD16 (Site)     = (UINT16)(0xF000 | (Sg << 10) | ((O >> 12) & 0x3FF));
  RD16 (Site + 2) = (UINT16)((Link ? 0xD000 : 0x9000) | (J1 << 13) | (J2 << 11) | ((O >> 1) & 0x7FF));
}

STATIC VOID
Flush (UINT32 A, UINT32 Size)
{
  WriteBackDataCacheRange ((VOID *)(UINTN)A, Size);
  InvalidateInstructionCacheRange ((VOID *)(UINTN)A, Size);
}

STATIC VOID
Ponto (VOID)
{
  STATIC CONST CHAR8  *Names[8] = {
    "HalInitSystem", "HalInitializeProcessor", "HalAllProcessorsStarted", "HalReportResourceUsage",
    "IoCreateDriver", "IoCreateDevice", "KeWaitForSingleObject", "KeClockInterruptNotify"
  };
  UINT32  Kernel, Hal, Table, Delta, Sec, Cave, Need, Site, T, Bug;
  UINT32  R, A, I, J, W, Hit, NHits, Va, Done;
  UINT32  Hits[MAX_HITS];

  Kernel = 0;
  Hal    = 0;
  for (R = 0; R < 3; R++) {
    for (A = mRam[R][0]; A < mRam[R][1]; A += 0x1000) {
      if ((Kernel == 0) && IsImage (A, mRam[R][1], "ntoskrnl.exe")) {
        Kernel = A;
      } else if ((Hal == 0) && IsImage (A, mRam[R][1], "hal.dll")) {
        Hal = A;
      }
    }
  }

  DEBUG ((DEBUG_ERROR, "\nPainel: kernel %08x hal %08x\n", Kernel, Hal));
  if ((Kernel == 0) || (Hal == 0)) {
    return;
  }

  // onde o kernel fica em memoria virtual
  NHits = 0;
  for (R = 0; R < 3; R++) {
    for (A = mRam[R][0]; A < mRam[R][1] - 4; A += 4) {
      if (((RD32 (A) & 0xFFFFF002) == (Kernel | 2)) && ((RD32 (A + 4) & 0xFFFFF002) == ((Kernel + 0x1000) | 2)) &&
          (NHits < MAX_HITS))
      {
        Hits[NHits++] = A;
      }
    }
  }

  Table = 0;
  Delta = 0;
  for (R = 0; (R < 3) && (Table == 0); R++) {
    for (A = mRam[R][0]; (A < mRam[R][1]) && (Table == 0); A += 4) {
      W = RD32 (A);
      if (((W & 3) != 1) || ((A & 0x3FFF) < 0x2000)) {
        continue;
      }

      for (I = 0; I < NHits; I++) {
        Hit = Hits[I];
        Va  = ((A & 0x3FFF) << 18) | ((Hit & 0x3FC) << 10);
        if (((W & 0xFFFFFC00) == (Hit & 0xFFFFFC00)) && RealTable (A & ~0x3FFFU, Va, Kernel)) {
          Table = A & ~0x3FFFU;
          Delta = Va - Kernel;
          break;
        }
      }
    }
  }

  DEBUG ((DEBUG_ERROR, "tabela %08x kernel em %08x hal em %08x\n", Table, Kernel + Delta, Hal + Delta));
  if ((Table == 0) || (Translate (Table, Hal + Delta) != Hal)) {
    DEBUG ((DEBUG_ERROR, "enderecos virtuais nao confirmados\n"));
    return;
  }

  // KeBugCheckEx + 0x10 e um BL para KeBugCheck2
  Site = FindSite (Kernel, "KeBugCheckEx");
  W    = RD16 (Site + 0x10);
  J    = RD16 (Site + 0x12);
  Bug  = Site + 0x14 + (((W & 0x3FF) << 12) | ((J & 0x7FF) << 1));
  if ((Site == 0) || ((W & 0xFC00) != 0xF000) || ((J & 0xF800) != 0xF800) || (RD32 (Bug) != 0x4FF0E92D)) {
    DEBUG ((DEBUG_ERROR, "KeBugCheck2 nao encontrado\n"));
    return;
  }

  // espaco a zeros no fim de uma seccao de codigo
  Need = sizeof (mLive) + 8 * 24;
  Cave = 0;
  Sec  = Kernel + RD32 (Kernel + 0x3C);
  I    = RD16 (Sec + 6);
  Sec += 24 + RD16 (Sec + 20);
  for ( ; (I > 0) && (Cave == 0); I--, Sec += 40) {
    if ((RD32 (Sec + 36) & 0x22000000) != 0x20000000) {
      continue;
    }

    A = Kernel + RD32 (Sec + 12) + ((RD32 (Sec + 8) + 7) & ~7U);
    if (A + Need > ((A + 0xFFF) & ~0xFFFU)) {
      continue;
    }

    for (J = 0; (J < Need) && (RD32 (A + J) == 0); J += 4) {
    }

    if (J >= Need) {
      Cave = A;
    }
  }

  DEBUG ((DEBUG_ERROR, "KeBugCheck2 %08x espaco %08x (%d bytes)\n", Bug, Cave, Need));
  if (Cave == 0) {
    return;
  }

  ZeroMem ((VOID *)(UINTN)0x9E002000, 0x1000);
  CopyMem ((VOID *)(UINTN)Cave, mLive, sizeof (mLive));
  T    = Cave + sizeof (mLive);
  Done = 0;
  for (I = 0; I < 8; I++) {
    Site = FindSite ((I < 4) ? Hal : Kernel, Names[I]);
    if ((Site == 0) || (RD16 (Site) != 0xE92D)) {
      DEBUG ((DEBUG_ERROR, "sem marca: %a\n", Names[I]));
      continue;
    }

    RD16 (T)      = 0xE92D;                    // push.w {r0-r3, r12, lr}
    RD16 (T + 2)  = 0x500F;
    RD16 (T + 4)  = (UINT16)(0x2001 + I);      // movs r0, #id
    RD16 (T + 6)  = 0x4669;                    // mov  r1, sp
    Branch (T + 8, Cave + 0x40, 1);
    RD16 (T + 12) = 0xE8BD;                    // pop.w {r0-r3, r12, lr}
    RD16 (T + 14) = 0x500F;
    RD16 (T + 16) = RD16 (Site);               // instrucao original
    RD16 (T + 18) = RD16 (Site + 2);
    Branch (T + 20, Site + 4, 0);
    Branch (Site, T, 0);
    Flush (Site, 4);
    T += 24;
    Done++;
  }

  Branch (Bug, Cave + 0x20, 0);
  Flush (Bug, 4);
  Flush (Cave, Need);
  DEBUG ((DEBUG_ERROR, "painel instalado, %d marcas\n", Done));
}
// PONTO-FIM

"""

def main():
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
    s = s.replace(head, C + head, 1)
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
    print('Painel instalado')

main()
