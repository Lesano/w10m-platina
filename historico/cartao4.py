#!/usr/bin/env python3
"""Arranca o Windows a partir do microSD. Uso (em ~/edk2-arm32):
 cartao4.py        instala (substitui o cartao3.py)
 cartao4.py fim    volta a esconder o leitor do Windows
Se o cartao nao tiver o disco do Windows Mobile, usa o disco em RAM.
Linhas verdes no ecra:
 9  confirmacoes de energia, ultimo comando, ultima resposta
 A  estado do controlador, energia/modo, relogio
 F  capacidades, interrupcoes pendentes, erros"""
import re, sys

P = r"""// PONTO-INICIO
#define RD16(a)       (*(volatile UINT16 *)(UINTN)(a))
#define RD32(a)       (*(volatile UINT32 *)(UINTN)(a))
#define MAX_HITS      8

// codigo Thumb independente da posicao: +0x20 bugcheck, +0x40 marca
STATIC CONST UINT32  mLive[] = {
  0x2C977B6F, 0x73CF73E7, 0x79CF5BC9, 0x724979EF, 0x7BCF7BEF, 0x6BAE7BED, 0x6B6E7927, 0x79E479E7,
  0xE92DB673, 0x4669500F, 0x002CF2AF, 0xFA36F000, 0xE7FDBF30, 0x00000000, 0x00000000, 0x00000000,
  0xF3EFB510, 0xB6738400, 0x4601460A, 0x0050F2AF, 0xF804F000, 0x8100F384, 0xBF00BD10, 0xAF03B5F0,
  0x8D04F84D, 0x4604B084, 0x68136950, 0x4D1C2908, 0x6816D114, 0x0078F106, 0xF834F000, 0xF04F2800,
  0xF04F0800, 0xF04F0000, 0xD1180100, 0x0080F106, 0xF828F000, 0x2000B180, 0xE0102100, 0xE9CD2200,
  0x460B3502, 0x2000E9CD, 0x460A4620, 0xF828F000, 0xF85DB004, 0xBDF08B04, 0x1080F8D6, 0xE9CD6FB0,
  0x21088100, 0x23082208, 0x0502E9CD, 0xF0004620, 0x4620F817, 0xF85DB004, 0xE8BD8B04, 0xE10140F0,
  0xFF303060, 0x3FFFF1B0, 0x2001BFC4, 0xEE074770, 0xF3BF0F18, 0xEE178F6F, 0xF0000F14, 0x47700001,
  0xAF03B5F0, 0x0F00E92D, 0x4683B0A5, 0x48729201, 0x0F38EE07, 0x8F6FF3BF, 0x0F14EE17, 0xF04007C0,
  0x486C80D4, 0x3207F44F, 0x4B6C469E, 0x7400F44F, 0x1880F44F, 0x0C02FB01, 0xF04F6978, 0x46794200,
  0x6912F240, 0xF5B4461E, 0xD0117F40, 0x6F80F5B4, 0x80BBF000, 0x5F91EBB4, 0xEBB4D00A, 0xD0075F97,
  0x0A84EB03, 0x5008F85A, 0x0509EA05, 0xD0052D12, 0x0280F502, 0x5680F506, 0xE7E43401, 0x46642193,
  0x040BF361, 0xF10D2100, 0x46350908, 0xD00E2923, 0x2922682B, 0x3021F849, 0x5380F504, 0xF242BF04,
  0xF6C90493, 0xC5106400, 0x461C3101, 0x2100E7EE, 0x29334634, 0xEE07D204, 0x31084F3A, 0xE7F83420,
  0xA008F8D7, 0xF1BE2100, 0xF3BF0F00, 0xEE088F4F, 0xF3BF1F17, 0xF3BF8F4F, 0xD0138F6F, 0x018EEB02,
  0x3308F44F, 0x0F08F1BE, 0xF10458CC, 0xF8410A01, 0xF501A003, 0xEE073108, 0xD1031F3E, 0x011FF00A,
  0xD1462901, 0x6170F40C, 0x2100188D, 0x291E462A, 0x2300D00B, 0x7F1BF5B3, 0xF842D003, 0x33010023,
  0xF502E7F8, 0x31015287, 0x2001E7F1, 0x90004659, 0x4C2B4628, 0x9B012200, 0x0800F04F, 0x47A0447C,
  0xF04F4653, 0x46280A08, 0x22024659, 0xA000F8CD, 0x68FB47A0, 0x46594628, 0xF8CD220B, 0x47A0A000,
  0x4628693B, 0x22144659, 0xA000F8CD, 0xF1B847A0, 0xD00E0F1E, 0x46292000, 0x7F20F5B0, 0xEE07D204,
  0x30081F3E, 0xE7F73120, 0x5587F505, 0x0801F108, 0x2000E7ED, 0xF3BF4631, 0x28238F4F, 0xF859D004,
  0x30012020, 0xE7F8C104, 0x28332000, 0xEE07D204, 0x30086F3A, 0xE7F83620, 0xF3BF2000, 0xEE088F4F,
  0xF3BF0F17, 0xF3BF8F4F, 0xB0258F6F, 0x0F00E8BD, 0xBF00BDF0, 0x9D624700, 0xC0300800, 0xC0200000,
  0x00000365, 0xAF03B5F0, 0x0F00E92D, 0x4680B091, 0x0F10EE11, 0xF14000C0, 0x200080A8, 0x23002200,
  0x1F12EE1A, 0xF400FA21, 0xD50607A4, 0xF000280A, 0x3002809C, 0x33043210, 0x485BE7F4, 0x0F38EE07,
  0x8F6FF3BF, 0x0F14EE17, 0xF04007C0, 0x4857808E, 0x7500F44F, 0x4100F04F, 0x1C80F44F, 0x6E12F240,
  0x4681467C, 0x7F40F5B5, 0xF5B5D012, 0xF0006F80, 0xEBB5807C, 0xD00B5F94, 0x5F97EBB5, 0x464ED008,
  0x0685EB09, 0x600CF856, 0x060EEA06, 0xD0052E12, 0x0180F501, 0x5080F500, 0xE7E33501, 0x030CF003,
  0x0240F002, 0x4B42441A, 0x5E88F501, 0x0403EA42, 0x92076802, 0x92066842, 0x4C3E6004, 0x24006044,
  0x0F3AEE07, 0x8F4FF3BF, 0x4F17EE08, 0x8F4FF3BF, 0x8F6FF3BF, 0x5240F8D1, 0x060FF015, 0xF8C1D014,
  0xF0156248, 0xBF180603, 0xF0152601, 0xBF180F0C, 0xF3BF3604, 0xF8C18F4F, 0xF3BF624C, 0xF44F8F4F,
  0x594E5588, 0x514E3601, 0x5588F44F, 0x68CE594D, 0x9205690A, 0x6A8C6A4B, 0xA02CF8D1, 0xB040F8D1,
  0xC030F8D1, 0xF8DE6BC9, 0xF1022004, 0xF8CE0901, 0xE9CD9004, 0x9D055608, 0x530AE9CD, 0xE883AB0C,
  0x91101C10, 0x8F4FF3BF, 0x60019907, 0x60419906, 0x0F3AEE07, 0xF3BF2000, 0xEE088F4F, 0xF3BF0F17,
  0xF3BF8F4F, 0x06D08F6F, 0xB011D003, 0x0F00E8BD, 0x4811BDF0, 0xAD082400, 0x46812600, 0xD0F42C24,
  0x19295928, 0x1201E9D1, 0xE88D2E02, 0xF1060207, 0xBF080209, 0xF106220F, 0x4640010F, 0xF7FF2300,
  0x340CFE3F, 0xE7E93601, 0xC0300800, 0xC0200000, 0x0C084093, 0x9E002093, 0xFF105020, 0xAF03B5F0,
  0x0F00E92D, 0x4681B08D, 0x680869CE, 0x6849460D, 0x68AA2300, 0x0800F04F, 0xE88D4C37, 0x46480017,
  0x220B2109, 0xFE1CF7FF, 0x230068E8, 0x696A69A9, 0x0017E88D, 0x210A4648, 0xF7FF220C, 0x3520FE11,
  0xD11407B0, 0xF7FF4630, 0xB980FDFD, 0x0084F106, 0xFDF8F7FF, 0xF8D6B958, 0x23000080, 0x6F726FB1,
  0x0017E88D, 0x210B4648, 0xF7FF220D, 0xF10DFDF9, 0x20000A10, 0xD0032809, 0x8020F84A, 0xE7F93001,
  0xF04F481E, 0x24000800, 0x46832600, 0x2F94EBB8, 0x2E09D116, 0x0528D214, 0x2C00BF18, 0x4628D103,
  0xFDD0F7FF, 0x6828B960, 0x41FCF10B, 0x4001465A, 0xBF044559, 0x0026F84A, 0x35043601, 0xE7E53401,
  0x24004D0F, 0x2C242600, 0xF85AD011, 0xEB0A0004, 0xE9D10104, 0x23001201, 0x0027E88D, 0x010CF046,
  0x220E4648, 0xFDBCF7FF, 0x3601340C, 0xB00DE7EB, 0x0F00E8BD, 0xBF00BDF0, 0xFFA00000, 0x81000001,
  0xFF602000, 0xAF03B5F0, 0x0700E92D, 0x0282EB02, 0xE008F8D7, 0x0A05F04F, 0x1002EB00, 0x39FFF04F,
  0x5C08F500, 0x0F00F1BE, 0xF1AED02B, 0xF04F0E01, 0xEA4F0800, 0x4662008E, 0xF000FA23, 0x000FF000,
  0x6010F831, 0x0F19F1B8, 0xFBB8D018, 0x2500F0FA, 0x0080EBA0, 0x2D0F300E, 0xB2ECD00B, 0xF4FAFBB4,
  0xFA261B04, 0x07E4F404, 0xF842BF18, 0x35019025, 0xF502E7F1, 0xF1085287, 0xE7E30801, 0x0C50F10C,
  0xE8BDE7D0, 0xBDF00700,
};

STATIC CONST UINT32  mRam[4][2] = {
  { 0x80000000, 0x85600000 }, { 0x95400000, 0x9D400000 }, { 0xA3000000, 0xB0000000 }, { 0xB0400000, 0xE0000000 }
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

  for (R = 0; R < 4; R++) {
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
  for (R = 0; R < 4; R++) {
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
  for (R = 0; R < 4; R++) {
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
  for (R = 0; (R < 4) && (Table == 0); R++) {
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

  // espaco a zeros no fim do codigo residente do HAL
  Need = sizeof (mLive) + 8 * 24;
  Cave = 0;
  Sec  = Hal + RD32 (Hal + 0x3C);
  I    = RD16 (Sec + 6);
  Sec += 24 + RD16 (Sec + 20);
  for ( ; (I > 0) && (Cave == 0); I--, Sec += 40) {
    if ((RD32 (Sec + 36) & 0x2A000000) != 0x28000000) {
      continue;
    }

    A = Hal + RD32 (Sec + 12) + ((RD32 (Sec + 8) + 7) & ~7U);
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

S = r"""// CARTAO-INICIO
// Deixa o leitor de microSD pronto para o driver SDHCI generico do Windows.
#define SD(o)     (0x0C084000 + (o))
#define GCC(o)    (0x00100000 + (o))
#define PAD_CTL   0x0399B000

STATIC BOOLEAN
SdClockOn (UINT32 Reg)
{
  UINT32  I;

  MmioWrite32 (Reg, MmioRead32 (Reg) | 1);
  for (I = 0; I < 1000; I++) {
    if ((MmioRead32 (Reg) & BIT31) == 0) {
      return TRUE;
    }

    gBS->Stall (10);
  }

  return FALSE;
}

// o controlador da Qualcomm espera que o software confirme cada mudanca de tensao
STATIC VOID
SdAck (VOID)
{
  UINT32  St, I;

  for (I = 0; I < 100; I++) {
    St = MmioRead32 (SD (0x240)) & 0xF;
    if (St != 0) {
      MmioWrite32 (SD (0x248), St);
      MmioWrite32 (SD (0x24C), (((St & 3) != 0) ? 1 : 0) | (((St & 0xC) != 0) ? 4 : 0));
    }

    gBS->Stall (100);
  }
}

STATIC UINT32
SdCmd (UINT32 Cmd, UINT32 Arg, UINT32 Flags)
{
  UINT32  I, St;

  for (I = 0; (I < 10000) && ((MmioRead32 (SD (0x24)) & 3) != 0); I++) {
    gBS->Stall (10);
  }

  MmioWrite32 (SD (0x30), 0xFFFFFFFF);
  MmioWrite32 (SD (0x08), Arg);
  MmioWrite32 (SD (0x0C), (((Cmd << 8) | Flags) << 16) | (((Flags & 0x20) != 0) ? 0x10 : 0));
  for (I = 0; I < 20000; I++) {
    St = MmioRead32 (SD (0x30));
    if ((St & 0xFFFF8000) != 0) {
      MmioWrite8 (SD (0x2F), 6);             // repor as linhas CMD e DATA
      gBS->Stall (1000);
      return St >> 16;
    }

    if ((St & 1) != 0) {
      return 0;
    }

    gBS->Stall (10);
  }

  return 0xDEAD;
}

STATIC BOOLEAN
SdSpeed (UINT32 N)
{
  UINT32  I;

  MmioWrite16 (SD (0x2C), 0);
  MmioWrite16 (SD (0x2C), (UINT16)(((N & 0xFF) << 8) | (((N >> 8) & 3) << 6) | 1));
  for (I = 0; (I < 1000) && ((MmioRead16 (SD (0x2C)) & 2) == 0); I++) {
    gBS->Stall (100);
  }

  MmioWrite16 (SD (0x2C), MmioRead16 (SD (0x2C)) | 4);
  gBS->Stall (5000);
  return I < 1000;
}

// reset completo e confirmado: fica desligado, como o Windows espera
STATIC VOID
SdQuiet (VOID)
{
  UINT32  I;

  MmioWrite8 (SD (0x2F), 1);
  SdAck ();
  for (I = 0; (I < 1000) && ((MmioRead8 (SD (0x2F)) & 1) != 0); I++) {
    gBS->Stall (100);
  }

  MmioWrite32 (SD (0x38), 0);
  MmioWrite32 (SD (0x30), 0xFFFFFFFF);
}

STATIC VOID
SdPrepare (VOID)
{
  UINT32  Ok, Caps;

  // 100 MHz: GPLL0 (600 MHz) / 6
  Ok = SdClockOn (GCC (0x14008)) ? 1 : 0;
  MmioWrite32 (GCC (0x14014), (1 << 8) | 11);
  MmioWrite32 (GCC (0x14010), MmioRead32 (GCC (0x14010)) | 1);
  gBS->Stall (1000);
  Ok |= SdClockOn (GCC (0x14004)) ? 2 : 0;
  if (Ok != 3) {
    DEBUG ((DEBUG_ERROR, "microSD: relogios nao ligaram (%d)\n", Ok));
    return;
  }

  MmioWrite32 (PAD_CTL, (MmioRead32 (PAD_CTL) & 0xFFFF0000) | (3 << 11) | (3 << 9) | (7 << 6) | (4 << 3) | 4);
  MmioWrite32 (SD (0x20C), 0xA9C);

  // capacidades: relogio base 100 MHz, 3,3 V e 3,0 V, sem modos de 1,8 V
  Caps = MmioRead32 (SD (0x40));
  MmioWrite32 (SD (0x21C), (Caps & 0xFAFF00FF) | 0x6400 | BIT24 | BIT25);
  MmioWrite32 (SD (0x220), MmioRead32 (SD (0x44)) & ~7U);

  SdQuiet ();
  DEBUG ((DEBUG_ERROR, "microSD: reset %02x cap %08x %08x [20C] %08x estado %08x\n", MmioRead8 (SD (0x2F)),
    MmioRead32 (SD (0x40)), MmioRead32 (SD (0x44)), MmioRead32 (SD (0x20C)), MmioRead32 (SD (0x24))));
}

#define SD_CHUNK  1024                         // 512 KB de cada vez

STATIC BOOLEAN             mSdReady;
STATIC UINT32              mSdErrors;
STATIC UINT32              *mSdDesc;           // uma pagina de descritores ADMA2 e a seguir a memoria de passagem
STATIC UINT8               *mSdBounce;
STATIC EFI_BLOCK_IO_MEDIA  mSdMedia;
STATIC DISK_PATH           mSdPath;
STATIC CONST EFI_GUID      mSdPathGuid   = { 0x6d3c0f52, 0x91b4, 0x4e0e, { 0x8c, 0x2f, 0x53, 0x44, 0x43, 0x32, 0x66, 0x30 } };
STATIC CONST EFI_GUID      mWindowsDisk  = { 0xAE420040, 0x13DD, 0x41F2, { 0xAE, 0x7F, 0x0D, 0xC3, 0x58, 0x54, 0xC8, 0xD7 } };

// devolve o numero de setores do cartao, ou 0
STATIC UINT32
SdStart (VOID)
{
  UINT32  Err, I, Ocr, Rca, Csd;

  MmioWrite8 (SD (0x29), 0x0F);
  SdAck ();
  MmioWrite8 (SD (0x2E), 0x0E);
  MmioWrite32 (SD (0x34), 0xFFFFFFFF);
  MmioWrite32 (SD (0x38), 0);
  SdSpeed (125);                               // 400 kHz
  SdCmd (0, 0, 0);
  gBS->Stall (5000);
  Err = SdCmd (8, 0x1AA, 0x1A);
  if (Err != 0) {
    Print (L"  Cartao: CMD8 erro %04x\r\n", Err);
    return 0;
  }

  Ocr = 0;
  for (I = 0; (I < 200) && ((Ocr & BIT31) == 0); I++) {
    Err = SdCmd (55, 0, 0x1A);
    if (Err == 0) {
      Err = SdCmd (41, 0x40FF8000, 0x02);
      Ocr = MmioRead32 (SD (0x10));
    }

    if (Err != 0) {
      break;
    }

    gBS->Stall (10000);
  }

  // so cartoes SDHC/SDXC, que contam em setores
  if ((Err != 0) || ((Ocr & (BIT31 | BIT30)) != (BIT31 | BIT30))) {
    Print (L"  Cartao: erro %04x OCR %08x\r\n", Err, Ocr);
    return 0;
  }

  Err  = SdCmd (2, 0, 0x09);
  Err |= SdCmd (3, 0, 0x1A);
  Rca  = MmioRead32 (SD (0x10)) & 0xFFFF0000;
  Err |= SdCmd (9, Rca, 0x09);
  Csd  = (MmioRead32 (SD (0x14)) >> 8) & 0x3FFFFF;
  Err |= SdCmd (7, Rca, 0x1B);
  gBS->Stall (5000);
  Err |= SdCmd (16, 512, 0x1A);
  Err |= SdCmd (55, Rca, 0x1A);
  Err |= SdCmd (6, 2, 0x1A);                   // 4 fios
  if (Err != 0) {
    Print (L"  Cartao: erro %04x\r\n", Err);
    return 0;
  }

  MmioWrite8 (SD (0x28), (UINT8)(MmioRead8 (SD (0x28)) | 2));
  SdSpeed (2);                                 // 25 MHz
  return (Csd + 1) * 1024;
}

// Count <= SD_CHUNK, de ou para mSdBounce
STATIC UINT32
SdMove (BOOLEAN Write, UINT32 Lba, UINT32 Count)
{
  UINT32  I, N, Left, St, Err;

  Left = Count * 512;
  for (N = 0; Left != 0; N++) {
    I              = (Left > 0x8000) ? 0x8000 : Left;
    Left          -= I;
    mSdDesc[2 * N]     = (I << 16) | ((Left == 0) ? 0x23 : 0x21);
    mSdDesc[2 * N + 1] = (UINT32)(UINTN)mSdBounce + N * 0x8000;
  }

  WriteBackDataCacheRange (mSdDesc, SIZE_4KB);
  WriteBackInvalidateDataCacheRange (mSdBounce, Count * 512);

  for (I = 0; (I < 300000) && ((MmioRead32 (SD (0x24)) & 3) != 0); I++) {
    gBS->Stall (10);
  }

  MmioWrite32 (SD (0x30), 0xFFFFFFFF);
  MmioWrite8 (SD (0x28), (UINT8)((MmioRead8 (SD (0x28)) & ~0x18) | 0x10));
  MmioWrite32 (SD (0x58), (UINT32)(UINTN)mSdDesc);
  MmioWrite32 (SD (0x5C), 0);
  MmioWrite32 (SD (0x04), (Count << 16) | 512);
  MmioWrite32 (SD (0x08), Lba);
  MmioWrite32 (SD (0x0C), ((((Write ? 25U : 18U) << 8) | 0x3A) << 16) | (Write ? 0x27 : 0x37));
  Err = 0xDEAD;
  for (I = 0; I < 500000; I++) {
    St = MmioRead32 (SD (0x30));
    if ((St & 0xFFFF8000) != 0) {
      Err = St >> 16;
      break;
    }

    if ((St & BIT1) != 0) {
      Err = 0;
      break;
    }

    gBS->Stall (10);
  }

  if (Err != 0) {
    MmioWrite8 (SD (0x2F), 6);
    gBS->Stall (1000);
    SdCmd (12, 0, 0xDB);                       // parar a transferencia
    gBS->Stall (10000);
    MmioWrite8 (SD (0x2F), 6);
    gBS->Stall (1000);
  }

  InvalidateDataCacheRange (mSdBounce, Count * 512);
  return Err;
}

STATIC EFI_STATUS
SdTransfer (BOOLEAN Write, UINT32 MediaId, EFI_LBA Lba, UINTN Size, UINT8 *Buffer)
{
  UINT32  Count, Try, Err;

  if (MediaId != mSdMedia.MediaId) {
    return EFI_MEDIA_CHANGED;
  }

  if (Buffer == NULL) {
    return EFI_INVALID_PARAMETER;
  }

  if ((Size & 511) != 0) {
    return EFI_BAD_BUFFER_SIZE;
  }

  if ((Lba > mSdMedia.LastBlock) || ((Size >> 9) > mSdMedia.LastBlock + 1 - Lba)) {
    return EFI_INVALID_PARAMETER;
  }

  while (Size != 0) {
    Count = (Size > SD_CHUNK * 512) ? SD_CHUNK : (UINT32)(Size >> 9);
    Err   = 1;
    for (Try = 0; (Try < 4) && (Err != 0); Try++) {
      if (Write) {
        CopyMem (mSdBounce, Buffer, Count * 512);
      }

      Err = SdMove (Write, (UINT32)Lba, Count);
      if (Err != 0) {
        mSdErrors++;
      }
    }

    if (Err != 0) {
      DEBUG ((DEBUG_ERROR, "microSD: %a setor %08x erro %04x\n", Write ? "escrita" : "leitura", (UINT32)Lba, Err));
      return EFI_DEVICE_ERROR;
    }

    if (!Write) {
      CopyMem (Buffer, mSdBounce, Count * 512);
    }

    Lba    += Count;
    Buffer += Count * 512;
    Size   -= Count * 512;
  }

  return EFI_SUCCESS;
}

STATIC EFI_STATUS EFIAPI
SdRead (IN EFI_BLOCK_IO_PROTOCOL *This, IN UINT32 MediaId, IN EFI_LBA Lba, IN UINTN Size, OUT VOID *Buffer)
{
  return SdTransfer (FALSE, MediaId, Lba, Size, Buffer);
}

STATIC EFI_STATUS EFIAPI
SdWrite (IN EFI_BLOCK_IO_PROTOCOL *This, IN UINT32 MediaId, IN EFI_LBA Lba, IN UINTN Size, IN VOID *Buffer)
{
  return SdTransfer (TRUE, MediaId, Lba, Size, Buffer);
}

STATIC EFI_BLOCK_IO_PROTOCOL  mSdBlockIo = {
  EFI_BLOCK_IO_PROTOCOL_REVISION, &mSdMedia, DiskReset, SdRead, SdWrite, DiskFlush
};

STATIC VOID EFIAPI
SdExitBs (EFI_EVENT Event, VOID *Context)
{
  if (mSdReady) {
    mSdReady = FALSE;
    SdQuiet ();
  }
}

// so aceita um cartao com o disco do Windows Mobile (reconhece-o pelo GUID da GPT)
STATIC EFI_STATUS
SdDisk (EFI_HANDLE *Handle)
{
  EFI_STATUS            Status;
  EFI_PHYSICAL_ADDRESS  Mem;
  EFI_EVENT             Event;
  UINT32                Sectors;
  UINT8                 Gpt[512];

  Mem    = 0xFFFFFFFF;
  Status = gBS->AllocatePages (AllocateMaxAddress, EfiBootServicesData, 1 + EFI_SIZE_TO_PAGES (SD_CHUNK * 512), &Mem);
  if (EFI_ERROR (Status)) {
    return Status;
  }

  mSdDesc   = (UINT32 *)(UINTN)Mem;
  mSdBounce = (UINT8 *)(UINTN)Mem + SIZE_4KB;
  mSdReady  = TRUE;
  gBS->CreateEvent (EVT_SIGNAL_EXIT_BOOT_SERVICES, TPL_CALLBACK, SdExitBs, NULL, &Event);
  Sectors = SdStart ();
  Print (L"  Cartao: %d MB\r\n", Sectors / 2048);
  if (Sectors == 0) {
    return EFI_NO_MEDIA;
  }

  mSdMedia.MediaId      = 2;
  mSdMedia.MediaPresent = TRUE;
  mSdMedia.BlockSize    = 512;
  mSdMedia.LastBlock    = Sectors - 1;
  Status = SdTransfer (FALSE, 2, 1, 512, Gpt);
  if (EFI_ERROR (Status)) {
    return Status;
  }

  if ((CompareMem (Gpt, "EFI PART", 8) != 0) || (CompareMem (&Gpt[56], &mWindowsDisk, 16) != 0)) {
    Print (L"  O cartao nao tem o Windows Mobile: uso o disco em RAM\r\n");
    return EFI_NOT_FOUND;
  }

  mSdPath.Vendor.Header.Type      = HARDWARE_DEVICE_PATH;
  mSdPath.Vendor.Header.SubType   = HW_VENDOR_DP;
  mSdPath.Vendor.Header.Length[0] = sizeof (VENDOR_DEVICE_PATH);
  CopyGuid (&mSdPath.Vendor.Guid, &mSdPathGuid);
  SetDevicePathEndNode (&mSdPath.End);
  *Handle = NULL;
  return gBS->InstallMultipleProtocolInterfaces (Handle, &gEfiBlockIoProtocolGuid, &mSdBlockIo,
                &gEfiDevicePathProtocolGuid, &mSdPath, NULL);
}
// CARTAO-FIM

"""

AML = """
    0x10, 0x4A, 0x05, 0x5C, 0x5F, 0x53, 0x42, 0x5F, 0x5B, 0x82, 0x41, 0x05,
    0x53, 0x44, 0x43, 0x32, 0x08, 0x5F, 0x48, 0x49, 0x44, 0x0C, 0x41, 0xD0,
    0x0D, 0x40, 0x08, 0x5F, 0x55, 0x49, 0x44, 0x0A, 0x02, 0x08, 0x5F, 0x43,
    0x43, 0x41, 0x00, 0x08, 0x5F, 0x43, 0x52, 0x53, 0x11, 0x1A, 0x0A, 0x17,
    0x86, 0x09, 0x00, 0x01, 0x00, 0x40, 0x08, 0x0C, 0x00, 0x10, 0x00, 0x00,
    0x89, 0x06, 0x00, 0x01, 0x01, 0x9D, 0x00, 0x00, 0x00, 0x79, 0x00, 0x5B,
    0x82, 0x12, 0x43, 0x41, 0x52, 0x44, 0x08, 0x5F, 0x41, 0x44, 0x52, 0x0A,
    0x08, 0x08, 0x5F, 0x52, 0x4D, 0x56, 0x00,
"""

OLD = 'STATIC EFI_ACPI_DESCRIPTION_HEADER  mDsdt;\n'
CALL = '  Status = BootFromRamDisk ();'
DISK = '  Status = InstallDisk (&Handle);\n'
SDDISK = '  Status = SdDisk (&Handle);\n  if (EFI_ERROR (Status)) {\n    Status = InstallDisk (&Handle);\n  }\n'
PROTO = 'STATIC EFI_STATUS SdDisk (EFI_HANDLE *Handle);\n\n'
FUNC = 'STATIC\nEFI_STATUS\nBootFromRamDisk ('
MORE = '  Print (L"  Mais 208 MB: %r\\r\\n", Status);\n'
RAM = MORE + ('  Status = gDS->AddMemorySpace (EfiGcdMemoryTypeSystemMemory, 0xB0400000, 0x2FC00000, EFI_MEMORY_WB);\n'
              '  Print (L"  Mais 764 MB: %r\\r\\n", Status);\n')

def main():
    if len(sys.argv) > 2 or (len(sys.argv) == 2 and sys.argv[1] != 'fim'):
        sys.exit(__doc__)
    on = len(sys.argv) == 1
    lib = 'PlatinaPkg/Library/PlatinaBootLib/'
    acpi = 'PlatinaPkg/Drivers/PlatinaAcpiDxe/PlatinaAcpiDxe.c'
    s = open(lib + 'PlatinaBoot.c').read()
    a = open(acpi).read()

    # tirar versoes anteriores
    s = re.sub(r'// CARTAO-INICIO\n.*?// CARTAO-FIM\n\n', '', s, flags=re.S)
    s = s.replace('  TestCard ();\n  CpuDeadLoop ();\n', '').replace('  SdPrepare ();\n', '')
    s = s.replace(SDDISK, DISK).replace(PROTO, '').replace(RAM, MORE)
    a = re.sub(r'// DSDT-INICIO\n.*?// DSDT-FIM\n', lambda m: OLD, a, flags=re.S)
    a = a.replace('Header (&mDsdt.Header,', 'Header (&mDsdt,')

    if on:
        head = 'VOID\nEFIAPI\nPlatformBootManagerAfterConsole'
        pats = re.findall(r'// PONTO-INICIO\n.*?// PONTO-FIM\n\n', s, flags=re.S)
        if len(pats) != 1 or 'KeClockInterruptNotify' not in pats[0] or '0xA3000000, 0x0D000000' not in s:
            sys.exit('Falta o painel ou o updateos.py (disco de 48 MB)')
        if s.count(head) != 1 or s.count(CALL) != 1 or a.count(OLD) != 1:
            sys.exit('Ficheiros diferentes do esperado')
        if s.count(DISK) != 1 or s.count(FUNC) != 1 or s.count(MORE) != 1:
            sys.exit('BootFromRamDisk diferente do esperado')
        s = s.replace(DISK, SDDISK).replace(FUNC, PROTO + FUNC).replace(MORE, RAM)
        s = s.replace(pats[0], P)
        s = s.replace(head, S + head).replace(CALL, '  SdPrepare ();\n' + CALL)
        a = a.replace(OLD, '// DSDT-INICIO\n#pragma pack(1)\nSTATIC struct {\n  EFI_ACPI_DESCRIPTION_HEADER  Header;\n'
                      '  UINT8                        Aml[91];\n} mDsdt = {\n  { 0 }, {' + AML + '  }\n};\n#pragma pack()\n// DSDT-FIM\n')
        a = a.replace('Header (&mDsdt,', 'Header (&mDsdt.Header,')
        if 'Library/IoLib.h' not in s:
            s = s.replace('#include <Library/DevicePathLib.h>\n', '#include <Library/DevicePathLib.h>\n#include <Library/IoLib.h>\n', 1)
        t = open(lib + 'PlatinaBootLib.inf').read()
        if '  IoLib\n' not in t:
            open(lib + 'PlatinaBootLib.inf', 'w').write(t.replace('  DevicePathLib\n', '  DevicePathLib\n  IoLib\n', 1))
        m = 'PlatinaPkg/Library/PlatinaLib/PlatinaMem.c'
        t = open(m).read()
        if '0x0C084000' not in t:
            mark = '  { 0x17A00000'
            if mark not in t:
                sys.exit('PlatinaMem.c diferente do esperado')
            new = ''.join('  { %s, %s, %s, ARM_MEMORY_REGION_ATTRIBUTE_DEVICE              },  // %s\n' % (a, a, n, c) for a, n, c in (
                ('0x00100000', '0x00100000', 'GCC'), ('0x03900000', '0x00100000', 'TLMM norte'),
                ('0x0800F000', '0x00001000', 'SPMI'), ('0x09400000', '0x01000000', 'SPMI leitura'),
                ('0x0C084000', '0x00001000', 'microSD')))
            open(m, 'w').write(t.replace(mark, new + mark, 1))
        m = 'PlatinaPkg/Library/PlatinaLib/PlatinaMem.c'
        t = open(m).read()
        if '0xB0400000' not in t:
            mark = '  { 0x9D400000'
            if t.count(mark) != 1:
                sys.exit('PlatinaMem.c diferente do esperado')
            open(m, 'w').write(t.replace(mark, '  { 0xB0400000, 0xB0400000, 0x2FC00000, ARM_MEMORY_REGION_ATTRIBUTE_WRITE_BACK          },\n' + mark))
    open(lib + 'PlatinaBoot.c', 'w').write(s)
    open(acpi, 'w').write(a)
    print('Arranque pelo microSD instalado' if on else 'Leitor de microSD retirado')

main()
