#!/usr/bin/env python3
"""Arranca o Windows a partir do microSD. Uso (em ~/edk2-arm32):
 cartao6.py        instala (substitui o cartao5.py; para voltar ao painel, corre o cartao5.py)
 cartao6.py fim    volta a esconder o leitor do Windows
Se o cartao nao tiver o disco do Windows Mobile, usa o disco em RAM.
O ecra fica livre para o Windows. So aparece texto nosso num ecra azul:
B, C, E  codigo e pilha; depois o processo que morreu e o que o terminou,
com o codigo de saida, a linha de comando e a lista de processos."""
import re, sys

P = r"""// PONTO-INICIO
#define RD16(a)       (*(volatile UINT16 *)(UINTN)(a))
#define RD32(a)       (*(volatile UINT32 *)(UINTN)(a))
#define MAX_HITS      8

// codigo Thumb independente da posicao: +0x20 bugcheck, +0x40 marca
STATIC CONST UINT32  mLive[] = {
  0x2C977B6F, 0x73CF73E7, 0x79CF5BC9, 0x724979EF, 0x7BCF7BEF, 0x6BAE7BED, 0x6B6E7927, 0x79E479E7,
  0xE92DB673, 0x4669500F, 0x002CF2AF, 0xF86EF000, 0xE7FDBF30, 0x00000000, 0x00000000, 0x00000000,
  0xF3EFB510, 0xB6738400, 0x4601460A, 0x0050F2AF, 0xF808F000, 0x8100F384, 0xBF00BD10, 0x00000000,
  0x4B424153, 0xBF00E000, 0x0F10EE11, 0xD54800C0, 0xAF03B5F0, 0xBD04F84D, 0x2000B082, 0x26002500,
  0x1F12EE1A, 0xF200FA21, 0xD5050792, 0xD033280A, 0x35103002, 0xE7F53604, 0xFBEAF000, 0x4604B360,
  0xF0054818, 0x22020140, 0xF0069001, 0x4408000C, 0x43084915, 0x90004669, 0xF0004620, 0x05A0FC03,
  0x1240F8D0, 0x020FF011, 0xF8C0D00F, 0xF0112248, 0xBF180203, 0xF0112201, 0xBF180F0C, 0xF3BF3204,
  0xF8C08F4F, 0xF3BF224C, 0x46698F4F, 0x22024620, 0x8F4FF3BF, 0xFBE6F000, 0xF85DB002, 0xE8BDBB04,
  0x477040F0, 0x9E002093, 0x0C084093, 0x466FB580, 0xF8D1B0A8, 0x4604801C, 0x460E680B, 0x220B6848,
  0x4D7C6889, 0x0023E88D, 0x21094620, 0xF8FAF000, 0x220C68F3, 0x697169B0, 0x0023E88D, 0x210A4620,
  0xF8F0F000, 0x36209603, 0x7088EA5F, 0x4640D115, 0xF964F000, 0xF108B988, 0xF0000084, 0xB960F95F,
  0x3080F8D8, 0xF8D8220D, 0xF8D80078, 0xE88D1074, 0x46200023, 0xF000210B, 0x2000F8D5, 0x0A7CF10D,
  0x29092100, 0xF84AD003, 0x31010021, 0x4862E7F9, 0x0800F04F, 0xF04F2500, 0x46810B00, 0x2F95EBB8,
  0xF1BBD118, 0xD2150F09, 0xBF180530, 0xD1032D00, 0xF0004630, 0xB968F933, 0xF1096830, 0x464A41FC,
  0x45494001, 0xF84ABF04, 0xF10B002B, 0x36040B01, 0xE7E33501, 0x25004851, 0x46802600, 0xD0102D24,
  0x0005EB0A, 0x3005F85A, 0x0101E9D0, 0xE88D220E, 0xF0460103, 0x4620010C, 0xF894F000, 0x3601350C,
  0xF44FE7EC, 0x22006082, 0x4004E9CD, 0x2163A804, 0x2A579B03, 0xD8049206, 0x73114402, 0x32019A06,
  0x2000E7F7, 0x68189006, 0x5080F020, 0xD10328EF, 0xA8046859, 0xF900F000, 0x0F70EE1D, 0x003FF020,
  0x0574F100, 0xF0004628, 0xB9E8F8E9, 0xF10D682E, 0x46480910, 0xF0004631, 0x492EF8EF, 0xF0004648,
  0xF506F91F, 0x463076A0, 0xF8D8F000, 0x6830B960, 0x0610F100, 0xF0004630, 0xB928F9B3, 0xF1056835,
  0xF0000044, 0xB190F9AD, 0x25004E25, 0x46294620, 0xF9CAF000, 0x8F6FF3BF, 0x0F0EEC51, 0x8F6FF3BF,
  0x1F0EEC52, 0x42B11A09, 0x3580D3F8, 0x6C28E7EE, 0x0A63F04F, 0xF3C06C6E, 0x2000054E, 0xD0E32802,
  0x20009003, 0x90062857, 0x4448D805, 0xA00CF880, 0x30019806, 0xF04FE7F6, 0xF8CD0B00, 0xF1BBB018,
  0xD80F0F55, 0x4630B175, 0xF97AF000, 0x2501B108, 0x8831E005, 0xF0004648, 0xF8DDF97C, 0x3602B018,
  0xE7EC3D01, 0x46414648, 0xF8CAF000, 0x30019803, 0xBF00E7D4, 0xFFA00000, 0x81000001, 0xFF602000,
  0x06DDD000, 0xAF03B5F0, 0x0F00E92D, 0x461CB0A5, 0x460E4693, 0xF0004681, 0x2800FA9B, 0x4682D065,
  0xF44F4834, 0x94013107, 0xAA02693C, 0x0601FB06, 0x46302193, 0x000BF361, 0x29232100, 0xF842D005,
  0xF5000021, 0x31015080, 0xA902E7F7, 0x22234650, 0xFAA8F000, 0x6070F406, 0x568AEA40, 0x46312000,
  0xD00B281E, 0xF5B22200, 0xD0037F1B, 0x4022F841, 0xE7F83201, 0x5187F501, 0xE7F13001, 0x46492001,
  0x46309000, 0x22004C1C, 0xF04F465B, 0x447C0800, 0x9B0147A0, 0x46302508, 0x22024649, 0x47A09500,
  0x463068BB, 0x220B4649, 0x47A09500, 0x463068FB, 0x22144649, 0x47A09500, 0x0F1EF1B8, 0x2000D00E,
  0xF5B04631, 0xD2047F20, 0x1F3EEE07, 0x31203008, 0xF506E7F7, 0xF1085687, 0xE7ED0801, 0x8F4FF3BF,
  0x4650A902, 0xF0002223, 0xB025FA5D, 0x0F00E8BD, 0xBF00BDF0, 0x9D624700, 0x00000549, 0x3FFFF1B0,
  0x2001BFC4, 0xEE074770, 0xF3BF0F18, 0xEE178F6F, 0xF0000F14, 0x47700001, 0xAF03B5F0, 0x8D04F84D,
  0x76B6F501, 0x46304604, 0xF7FF4688, 0xBB20FFE7, 0x7020F508, 0xFFE2F7FF, 0x2500B9F8, 0x4620E003,
  0xF8C7F000, 0x2D0F3501, 0x5D71BF1C, 0xD1F62900, 0x220468A0, 0x60A03001, 0xF8D84620, 0xF00010B0,
  0x68A0FA7E, 0x30012208, 0x462060A0, 0x1280F8D8, 0xFA75F000, 0x300268A0, 0xF85D60A0, 0xBDF08B04,
  0xAF03B5F0, 0x0F00E92D, 0x468AB097, 0xF0004683, 0x4680F9DF, 0x0101E9DB, 0xF1002200, 0xE9CB0312,
  0x22633201, 0xD8042957, 0x0301EB0B, 0x731A3101, 0xF1B8E7F8, 0xD07A0F00, 0x5187F44F, 0xFB00AA01,
  0xF640F401, 0x493C70FF, 0x0000EA24, 0x21004408, 0xD0052916, 0x0021F842, 0x5080F500, 0xE7F73101,
  0x4640A901, 0xF0002216, 0xF404F9DD, 0x2200607E, 0x5C88EA40, 0x0E03F04F, 0x090CF04F, 0x0130F10C,
  0xD03C2A12, 0xFBB0B2D0, 0xEB03F3FE, 0x1AC00343, 0x300E2300, 0x6F84F5B3, 0x2A0ED02D, 0xB29CD80D,
  0xF5F9FBB4, 0x0445EB05, 0x0484EBA3, 0x2E08B2A6, 0x445DBF9E, 0x2D247B2D, 0x4654D904, 0x4023F841,
  0xE7E73301, 0xD8042D0F, 0x6000F8DB, 0x5015F836, 0x4E1AE005, 0xEB06447E, 0xF8350545, 0xB2E45C20,
  0xF4FEFBB4, 0x1B044414, 0xF404FA25, 0xD0E407E4, 0x34FFF04F, 0xF501E7E2, 0x32015187, 0x2000E7C0,
  0xD00D2812, 0x46622100, 0x6F87F5B1, 0xEE07D204, 0x31082F3E, 0xE7F73220, 0x5C87F50C, 0xE7EF3001,
  0x8F4FF3BF, 0x4640A901, 0xF0002216, 0xB017F97B, 0x0F00E8BD, 0xBF00BDF0, 0x9D400093, 0x0000051C,
  0x0F18EE07, 0x8F6FF3BF, 0x0F14EE17, 0x0001F000, 0xF1A14770, 0x2A1A0241, 0xF041BF38, 0xF1A10120,
  0x2A0A0230, 0xF1A1D30A, 0x2A190261, 0xF1A1D802, 0xE0030257, 0x292E2263, 0x2224BF08, 0x1C4B6881,
  0x44086083, 0x47707302, 0xAF03B5F0, 0x0F00E92D, 0xF8D0B0A3, 0x46059060, 0xEE07488A, 0xF3BF0F38,
  0xEE178F6F, 0x07C00F14, 0x4887D107, 0xEB09460C, 0x46300600, 0xFEE2F7FF, 0xB023B118, 0x0F00E8BD,
  0x09E0BDF0, 0x90009508, 0x68352000, 0xF04F2400, 0x90060800, 0x9502E9CD, 0x0F02F1B8, 0x80E2F000,
  0x501EF240, 0x0F00F1B8, 0xD00D9009, 0x0031F104, 0xD3E22832, 0x9A002332, 0xF0F3FBB0, 0xF1F0FBB2,
  0x2010FB01, 0x90064358, 0xF04F9401, 0x462C0B00, 0xF8CD2600, 0x2EC8801C, 0x80BCF000, 0x00B0F104,
  0xFEACF7FF, 0xF0402800, 0xF50480B5, 0xF7FF7020, 0x2800FEA5, 0x80AEF040, 0x0009EBA4, 0x0FB0F5B0,
  0x809CF0C0, 0x7AC8F504, 0x6404E9CD, 0x46552600, 0x68244654, 0xD0084554, 0x28180930, 0x4620D805,
  0xFE8CF7FF, 0x3601B908, 0xF1B8E7F3, 0xD01B0F00, 0xEBAB9806, 0x28310000, 0x200CD816, 0x2864AC08,
  0x2163D003, 0x30015421, 0x9905E7F9, 0x900A2000, 0xF7FF4620, 0x4620FE81, 0x22034631, 0xF91FF000,
  0x4620494A, 0xFEACF7FF, 0x0800F04F, 0xF10B682D, 0x45550B01, 0xEA4FD05D, 0x28181018, 0x4628D859,
  0xFE5CF7FF, 0xD1542800, 0x28009807, 0x9806D04E, 0x0000EBAB, 0xD8492831, 0x7659F5A5, 0xF7FF4630,
  0x2800FE4D, 0xF1A5D142, 0x46200434, 0xFE46F7FF, 0x200CBBE0, 0x2864AA08, 0x2163D003, 0x30015411,
  0x2002E7F9, 0x4610900A, 0x22046821, 0xF8E7F000, 0x2400980A, 0x0901F100, 0x9028F8CD, 0xF0206830,
  0x20000603, 0x2FD4EBB0, 0xF1B9D119, 0xD8160F4B, 0xF640B11C, 0x420670FC, 0x4630D103, 0xFE1EF7FF,
  0xF1B9B968, 0xF04F0F08, 0xBF880200, 0xCE022201, 0xF000A808, 0x3401F8D9, 0x9028F8DD, 0xA808E7E1,
  0x417FF04F, 0xFE4CF7FF, 0x9008F8DD, 0x0801F108, 0xF8DDE79C, 0xE9DD801C, 0x9C055603, 0x462034B4,
  0xFDFCF7FF, 0x6820B930, 0xF1A03601, 0x42AC04B4, 0xAF41F47F, 0x0F00F1B8, 0xBF089C01, 0xF108465C,
  0xE7190801, 0x05A1F640, 0xAC082600, 0x42A89809, 0xAF03F63F, 0xF04F4620, 0x960A417F, 0xFE20F7FF,
  0xBF00E7F4, 0xC0300800, 0x0024D598, 0xFF303060, 0xAF02B5D0, 0xEE074811, 0xF3BF0F38, 0xEE178F6F,
  0x07C00F14, 0x4A0ED118, 0x7000F44F, 0x6312F240, 0xF5B04679, 0xD00D7F40, 0x6F80F5B0, 0xEBB0D00C,
  0xD0075F91, 0x5F97EBB0, 0xF852D004, 0x401C4020, 0xD0022C12, 0xE7EC3001, 0xBDD02000, 0xC0300800,
  0xC0300000, 0xAF02B5B0, 0x4340F04F, 0x3000EB03, 0x6803B14A, 0x680C4605, 0xC5103A01, 0xEE07C108,
  0x46280F3A, 0x2000E7F4, 0x8F4FF3BF, 0x0F17EE08, 0x8F4FF3BF, 0x8F6FF3BF, 0xB5F0BDB0, 0xE92DAF03,
  0xEB020700, 0xF8D70282, 0xF04FE008, 0xEB000A05, 0xF04F1002, 0xF50039FF, 0xF1BE5C08, 0xD02B0F00,
  0x0E01F1AE, 0x0800F04F, 0x008EEA4F, 0xFA234662, 0xF000F000, 0xF831000F, 0xF1B86010, 0xD0180F19,
  0xF0FAFBB8, 0xEBA02500, 0x300E0080, 0xD00B2D0F, 0xFBB4B2EC, 0x1B04F4FA, 0xF404FA26, 0xBF1807E4,
  0x9025F842, 0xE7F13501, 0x5287F502, 0x0801F108, 0xF10CE7E3, 0xE7D00C50, 0x0700E8BD, 0xB5B0BDF0,
  0xF06FAF02, 0xEB030303, 0xB15A0382, 0x3A016884, 0x44041C65, 0xFA216085, 0x3B04F503, 0x050FF005,
  0xE7F27325, 0xBF00BDB0, 0xAF03B5F0, 0x0F80E92D, 0x68004604, 0xA060F8D0, 0xD00C07C8, 0x46911F4D,
  0x460E4628, 0xFD2AF7FF, 0xF1A6B928, 0x46400801, 0xFD24F7FF, 0xE8BDB110, 0xBDF00F08, 0x0C03F836,
  0x0178F020, 0x4F8FF5B1, 0x4829D137, 0x1B2DF240, 0x0600EB0A, 0x96004630, 0x0B01F1BB, 0x4630D0EB,
  0xFD0CF7FF, 0xD1E62800, 0x98006836, 0xD0E24286, 0xF7FF4630, 0x2800FD03, 0xF106D1DD, 0xF7FF0030,
  0x2800FCFD, 0x69B0D1D7, 0xEBA86A31, 0x428D0500, 0xF1B9D2E2, 0xBF080F00, 0xD01A4550, 0x8030F8D6,
  0xF7FF4640, 0xB1C0FCEB, 0x46294620, 0xF7FF2206, 0x68A0FF96, 0x60A03001, 0xF400E7BD, 0xF5B04050,
  0xD1B84F50, 0xF4008828, 0xF5B04078, 0xD1B24F70, 0xF5B5E7BB, 0xD3AE2FC0, 0x2600E7E0, 0xD0E32E04,
  0x1016F838, 0xF7FF4620, 0x3601FDB4, 0xBF00E7F6, 0x001EBC78, 0x5BED796F, 0x126F7497, 0x49275BAD,
  0x6B6D5FED, 0x7BE42B6A, 0x6BAD7B79, 0x7492388E, 0x5B6A5B6F, 0x5AAD5BFD, 0x72A75A92, 0x00000002,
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
  RD32 (Cave + 0x60) = Kernel + Delta;
  T    = Cave + sizeof (mLive);
  Done = 0;
  for (I = 7; I < 8; I++) {                  // so o relogio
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
        s = s.replace('Fb[I] = 0xFF00FF00;', 'Fb[I] = 0xFF000000;').replace('Pass < 600', 'Pass < 1')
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
    print('Arranque pelo microSD instalado, com o ecra livre' if on else 'Leitor de microSD retirado')

main()
