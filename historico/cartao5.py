#!/usr/bin/env python3
"""Arranca o Windows a partir do microSD. Uso (em ~/edk2-arm32):
 cartao5.py        instala (substitui o cartao4.py)
 cartao5.py fim    volta a esconder o leitor do Windows
Se o cartao nao tiver o disco do Windows Mobile, usa o disco em RAM.
Linhas verdes no ecra:
 9  confirmacoes de energia, ultimo comando, ultima resposta
 A  estado do controlador, energia/modo, relogio
 F  capacidades, interrupcoes pendentes, erros
Em baixo: processos do Windows e onde esta parada cada linha de execucao"""
import re, sys

P = r"""// PONTO-INICIO
#define RD16(a)       (*(volatile UINT16 *)(UINTN)(a))
#define RD32(a)       (*(volatile UINT32 *)(UINTN)(a))
#define MAX_HITS      8

// codigo Thumb independente da posicao: +0x20 bugcheck, +0x40 marca
STATIC CONST UINT32  mLive[] = {
  0x2C977B6F, 0x73CF73E7, 0x79CF5BC9, 0x724979EF, 0x7BCF7BEF, 0x6BAE7BED, 0x6B6E7927, 0x79E479E7,
  0xE92DB673, 0x4669500F, 0x002CF2AF, 0xFAF8F000, 0xE7FDBF30, 0x00000000, 0x00000000, 0x00000000,
  0xF3EFB510, 0xB6738400, 0x4601460A, 0x0050F2AF, 0xF808F000, 0x8100F384, 0xBF00BD10, 0x00000000,
  0x4B424153, 0xAF03B5F0, 0x8D04F84D, 0x4604B084, 0x68136950, 0x4D202908, 0x6816D114, 0x0078F106,
  0xF83CF000, 0xF04F2800, 0xF04F0800, 0xF04F0000, 0xD1150100, 0x0080F106, 0xF830F000, 0x2000B168,
  0xE00D2100, 0xE9CD2200, 0x460B3502, 0x2000E9CD, 0x460A4620, 0xF830F000, 0xF8D6E012, 0x6FB01080,
  0x8100E9CD, 0x22082108, 0xE9CD2308, 0x46200502, 0xF822F000, 0xF0004620, 0x4601F8BB, 0xD00306C0,
  0xF85DB004, 0xBDF08B04, 0xB0044620, 0x8B04F85D, 0x40F0E8BD, 0xBF00E140, 0xFF303060, 0x3FFFF1B0,
  0x2001BFC4, 0xEE074770, 0xF3BF0F18, 0xEE178F6F, 0xF0000F14, 0x47700001, 0xAF03B5F0, 0x0F00E92D,
  0x461EB0A5, 0x460D4614, 0xF0004680, 0x2800FAFD, 0x8086F000, 0x48444682, 0x3107F44F, 0xB008F8D7,
  0xAA029401, 0x0901FB05, 0x2093697D, 0xF3604649, 0x2000010B, 0xD00C2823, 0x5380F501, 0xBF042822,
  0x0193F242, 0x6100F6C9, 0x1020F842, 0x46193001, 0xA902E7F0, 0x22234650, 0xFB00F000, 0xEA4FB1A6,
  0xF44F508A, 0xEB003108, 0x2E080086, 0xF1025842, 0xF8400B01, 0xF500B001, 0xEE073008, 0xD1030F3E,
  0x001FF00B, 0xD1442801, 0x6070F409, 0x568AEA40, 0x46312000, 0xD00B281E, 0xF5B22200, 0xD0037F1B,
  0x5022F841, 0xE7F83201, 0x5187F501, 0xE7F13001, 0x46412001, 0x46309000, 0x22004C1C, 0x25009B01,
  0x47A0447C, 0x0908F04F, 0x46414630, 0x465B2202, 0x9000F8CD, 0x68FB47A0, 0x46414630, 0xF8CD220B,
  0x47A09000, 0x4630693B, 0x22144641, 0x9000F8CD, 0x2D1E47A0, 0x2000D00D, 0xF5B04631, 0xD2047F20,
  0x1F3EEE07, 0x31203008, 0xF506E7F7, 0x35015687, 0xF3BFE7EF, 0xA9028F4F, 0x22234650, 0xFA9EF000,
  0xE8BDB025, 0xBDF00F00, 0x9D624700, 0x000005CF, 0xAF03B5F0, 0x0F00E92D, 0x4680B091, 0x0F10EE11,
  0xD40600C0, 0x0901F04F, 0xB0114648, 0x0F00E8BD, 0x2000BDF0, 0x25002400, 0x1F12EE1A, 0xF200FA21,
  0xD5050792, 0xD0ED280A, 0x34103002, 0xE7F53504, 0xFA4AF000, 0xD0E52800, 0x48344606, 0x0140F004,
  0x90102202, 0x000CF005, 0x49314408, 0x900F4308, 0x4630A90F, 0xFA62F000, 0xF8D105B1, 0xF5012240,
  0xF0125088, 0xD012030F, 0x3248F8C1, 0x0303F012, 0x2301BF18, 0x0F0CF012, 0x3304BF18, 0x8F4FF3BF,
  0x324CF8C1, 0x8F4FF3BF, 0x32016802, 0x68026002, 0x690C68CB, 0xF8D16A4D, 0xF8D1C028, 0xF8D1E02C,
  0xF8D1A040, 0x6BC9B030, 0xF8D09105, 0xF1099004, 0x60410101, 0xE880A806, 0x2202503C, 0xAB0CE9CD,
  0x900E9805, 0xF3BF4630, 0xA90F8F4F, 0xFA26F000, 0x60C9EA5F, 0x480FD198, 0xAC062600, 0x46822500,
  0xD0912E24, 0x19A159A0, 0x1201E9D1, 0xE88D2D02, 0xF1050407, 0xBF080209, 0xF105220F, 0x4640010F,
  0xF7FF2300, 0x360CFED9, 0xE7E93501, 0x9E002093, 0x0C084093, 0xFF105020, 0xAF03B5F0, 0x0F00E92D,
  0xF8D0B0A5, 0x4605A060, 0xEE0748A1, 0xF3BF0F38, 0xEE178F6F, 0x07C00F14, 0x489ED107, 0xEB0A4688,
  0x46200400, 0xFEAAF7FF, 0xB025B118, 0x0F00E8BD, 0x2000BDF0, 0x900C950A, 0x10D8EA4F, 0x20009000,
  0x8000F8D4, 0xF04F2400, 0x90080900, 0x8A02E9CD, 0x0F02F1B9, 0x810CF000, 0x501EF240, 0x0F00F1B9,
  0xD00D900B, 0x0031F104, 0xD3DE2832, 0x9A002332, 0xF0F3FBB0, 0xF1F0FBB2, 0x2010FB01, 0x90084358,
  0xF04F9401, 0x26000B00, 0xF8CD4644, 0x2EC89024, 0x80E6F000, 0x05B0F104, 0xF7FF4628, 0x2800FE6F,
  0x80DEF040, 0xF5049507, 0x46287520, 0xFE66F7FF, 0xF0402800, 0xEBA480D5, 0xF5B0000A, 0xF0C00FB0,
  0xF50480C3, 0xE9CD7AC8, 0x46D05604, 0x94064655, 0xAE0A2400, 0x4555682D, 0x0920D008, 0xD8052818,
  0xF7FF4628, 0xB908FE4B, 0xE7F33401, 0x0F00F1B9, 0x9808D046, 0x0000EBAB, 0xD8412831, 0x26009806,
  0x75B6F500, 0xF10DE009, 0x46480928, 0xF9D3F000, 0x2163980C, 0x44483601, 0x2E0F7301, 0x5DA9BF1C,
  0xD1F02900, 0xA80A990C, 0x29109B07, 0x4401D806, 0x730A2263, 0x3101990C, 0xE7F6910C, 0x22046819,
  0x447D4D56, 0x980C47A8, 0x0963F04F, 0x1C412203, 0xA90A910C, 0x060CF101, 0xF8064621, 0xA80A9000,
  0x980C47A8, 0x1C412208, 0xF806910C, 0xAE0A9000, 0x68019804, 0x47A84630, 0x46304947, 0xF9CAF000,
  0x0900F04F, 0x8000F8D8, 0x0B01F10B, 0xD05545D0, 0x1019EA4F, 0xD8512818, 0xF7FF4640, 0x2800FDEF,
  0x9809D14C, 0xD0462800, 0xEBAB9808, 0x28310000, 0xF5A8D841, 0x46207459, 0xFDE0F7FF, 0xF1A8BBD8,
  0x46280534, 0xFDDAF7FF, 0x200CBBA8, 0xD0032864, 0x54312163, 0xE7F93001, 0x22042002, 0x4630900C,
  0xF0006829, 0x980CF983, 0x1C462500, 0x6820960C, 0x0403F020, 0xEBB02000, 0xD1162FD5, 0xD8142E4B,
  0xF640B11D, 0x420470FC, 0x4620D103, 0xFDB6F7FF, 0x2E08B958, 0x0200F04F, 0x2201BF88, 0xA80ACC02,
  0xFA18F000, 0x9E0C3501, 0xAE0AE7E4, 0x417FF04F, 0xF0004630, 0xF109F96F, 0xE7A30901, 0x8A02E9DD,
  0x9024F8DD, 0x6405E9DD, 0x462034B4, 0xFD96F7FF, 0x6820B930, 0xF1A03601, 0x454404B4, 0xAF17F47F,
  0x0F00F1B9, 0xBF089C01, 0xF109465C, 0xE6EF0901, 0x05A1F640, 0xAC0A2600, 0x42A8980B, 0xAED5F63F,
  0xF04F4620, 0x960C417F, 0xF944F000, 0xBF00E7F4, 0xC0300800, 0x0024D598, 0xFF303060, 0x000003A7,
  0xAF03B5F0, 0x0F00E92D, 0x4681B08D, 0x680869CE, 0x6849460D, 0x68AA2300, 0x0800F04F, 0xE88D4C37,
  0x46480017, 0x220B2109, 0xFD66F7FF, 0x230068E8, 0x696A69A9, 0x0017E88D, 0x210A4648, 0xF7FF220C,
  0x3520FD5B, 0xD11407B0, 0xF7FF4630, 0xB980FD47, 0x0084F106, 0xFD42F7FF, 0xF8D6B958, 0x23000080,
  0x6F726FB1, 0x0017E88D, 0x210B4648, 0xF7FF220D, 0xF10DFD43, 0x20000A10, 0xD0032809, 0x8020F84A,
  0xE7F93001, 0xF04F481E, 0x24000800, 0x46832600, 0x2F94EBB8, 0x2E09D116, 0x0528D214, 0x2C00BF18,
  0x4628D103, 0xFD1AF7FF, 0x6828B960, 0x41FCF10B, 0x4001465A, 0xBF044559, 0x0026F84A, 0x35043601,
  0xE7E53401, 0x24004D0F, 0x2C242600, 0xF85AD011, 0xEB0A0004, 0xE9D10104, 0x23001201, 0x0027E88D,
  0x010CF046, 0x220E4648, 0xFD06F7FF, 0x3601340C, 0xB00DE7EB, 0x0F00E8BD, 0xBF00BDF0, 0xFFA00000,
  0x81000001, 0xFF602000, 0xAF02B5D0, 0xEE074811, 0xF3BF0F38, 0xEE178F6F, 0x07C00F14, 0x4A0ED118,
  0x7000F44F, 0x6312F240, 0xF5B04679, 0xD00D7F40, 0x6F80F5B0, 0xEBB0D00C, 0xD0075F91, 0x5F97EBB0,
  0xF852D004, 0x401C4020, 0xD0022C12, 0xE7EC3001, 0xBDD02000, 0xC0300800, 0xC0300000, 0xAF02B5B0,
  0x4340F04F, 0x3000EB03, 0x6803B14A, 0x680C4605, 0xC5103A01, 0xEE07C108, 0x46280F3A, 0x2000E7F4,
  0x8F4FF3BF, 0x0F17EE08, 0x8F4FF3BF, 0x8F6FF3BF, 0xB5F0BDB0, 0xE92DAF03, 0xEB020700, 0xF8D70282,
  0xF04FE008, 0xEB000A05, 0xF04F1002, 0xF50039FF, 0xF1BE5C08, 0xD02B0F00, 0x0E01F1AE, 0x0800F04F,
  0x008EEA4F, 0xFA234662, 0xF000F000, 0xF831000F, 0xF1B86010, 0xD0180F19, 0xF0FAFBB8, 0xEBA02500,
  0x300E0080, 0xD00B2D0F, 0xFBB4B2EC, 0x1B04F4FA, 0xF404FA26, 0xBF1807E4, 0x9025F842, 0xE7F13501,
  0x5287F502, 0x0801F108, 0xF10CE7E3, 0xE7D00C50, 0x0700E8BD, 0xF1A1BDF0, 0x2A1A0241, 0xF041BF38,
  0xF1A10120, 0x2A0A0230, 0xF1A1D30A, 0x2A190261, 0xF1A1D802, 0xE0030257, 0x292E2263, 0x2224BF08,
  0x1C4B6881, 0x44086083, 0x47707302, 0xAF02B5B0, 0x0303F06F, 0x0382EB03, 0x6884B15A, 0x1C653A01,
  0x60854404, 0xF503FA21, 0xF0053B04, 0x7325050F, 0xBDB0E7F2, 0xAF03B5F0, 0x0F00E92D, 0x468AB097,
  0xF7FF4683, 0x4680FF41, 0x0101E9DB, 0xF1002200, 0xE9CB0312, 0x22633201, 0xD8042957, 0x0301EB0B,
  0x731A3101, 0xF1B8E7F8, 0xD07A0F00, 0x5187F44F, 0xFB00AA01, 0xF640F401, 0x493C70FF, 0x0000EA24,
  0x21004408, 0xD0052916, 0x0021F842, 0x5080F500, 0xE7F73101, 0x4640A901, 0xF7FF2216, 0xF404FF3F,
  0x2200607E, 0x5C88EA40, 0x0E03F04F, 0x090CF04F, 0x0130F10C, 0xD03C2A12, 0xFBB0B2D0, 0xEB03F3FE,
  0x1AC00343, 0x300E2300, 0x6F84F5B3, 0x2A0ED02D, 0xB29CD80D, 0xF5F9FBB4, 0x0445EB05, 0x0484EBA3,
  0x2E08B2A6, 0x445DBF9E, 0x2D247B2D, 0x4654D904, 0x4023F841, 0xE7E73301, 0xD8042D0F, 0x6000F8DB,
  0x5015F836, 0x4E1AE005, 0xEB06447E, 0xF8350545, 0xB2E45C20, 0xF4FEFBB4, 0x1B044414, 0xF404FA25,
  0xD0E407E4, 0x34FFF04F, 0xF501E7E2, 0x32015187, 0x2000E7C0, 0xD00D2812, 0x46622100, 0x6F87F5B1,
  0xEE07D204, 0x31082F3E, 0xE7F73220, 0x5C87F50C, 0xE7EF3001, 0x8F4FF3BF, 0x4640A901, 0xF7FF2216,
  0xB017FEDD, 0x0F00E8BD, 0xBF00BDF0, 0x9D400093, 0x00000154, 0xAF03B5F0, 0x0F80E92D, 0x68004604,
  0xA060F8D0, 0xD00C07C8, 0x46911F4D, 0x460E4628, 0xFB84F7FF, 0xF1A6B928, 0x46400801, 0xFB7EF7FF,
  0xE8BDB110, 0xBDF00F08, 0x0C03F836, 0x0178F020, 0x4F8FF5B1, 0x4829D137, 0x1B2DF240, 0x0600EB0A,
  0x96004630, 0x0B01F1BB, 0x4630D0EB, 0xFB66F7FF, 0xD1E62800, 0x98006836, 0xD0E24286, 0xF7FF4630,
  0x2800FB5D, 0xF106D1DD, 0xF7FF0030, 0x2800FB57, 0x69B0D1D7, 0xEBA86A31, 0x428D0500, 0xF1B9D2E2,
  0xBF080F00, 0xD01A4550, 0x8030F8D6, 0xF7FF4640, 0xB1C0FB45, 0x46294620, 0xF7FF2206, 0x68A0FEF7,
  0x60A03001, 0xF400E7BD, 0xF5B04050, 0xD1B84F50, 0xF4008828, 0xF5B04078, 0xD1B24F70, 0xF5B5E7BB,
  0xD3AE2FC0, 0x2600E7E0, 0xD0E32E04, 0x1016F838, 0xF7FF4620, 0x3601FEC0, 0xBF00E7F6, 0x001EBC78,
  0x5BED796F, 0x126F7497, 0x49275BAD, 0x6B6D5FED, 0x7BE42B6A, 0x6BAD7B79, 0x7492388E, 0x5B6A5B6F,
  0x5AAD5BFD, 0x72A75A92, 0x00000002,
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
    print('Arranque pelo microSD e lista de processos instalados' if on else 'Leitor de microSD retirado')

main()
