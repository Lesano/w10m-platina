#!/usr/bin/env python3
"""Acrescenta ao UEFI: no ExitBootServices, achar o ntoskrnl em RAM e desviar o bugcheck."""
C = r'''
STATIC CONST UINT16  mBcStub[] = {
  0xB673, 0xF000, 0x04FF, 0xF64F, 0x0500, 0xF2C0, 0x1524, 0xFB04, 0xF405,
  0xEC53, 0x2F0E, 0xEC57, 0x6F0E, 0x1AB0, 0x42A0, 0xD3FA,
  0xF240, 0x0009, 0xF2C8, 0x4000, 0xF7F0, 0x8000, 0xE7FE, 0xBF00
};

#define RD16(a)  (*(volatile UINT16 *)(UINTN)(a))
#define RD32(a)  (*(volatile UINT32 *)(UINTN)(a))

STATIC VOID
Branch (UINT32 Site, UINT32 Dest)
{
  INT32   O;
  UINT32  S, J1, J2;

  O  = (INT32)(Dest - (Site + 4));
  S  = ((UINT32)O >> 24) & 1;
  J1 = ((((UINT32)O >> 23) & 1) ^ S) ^ 1;
  J2 = ((((UINT32)O >> 22) & 1) ^ S) ^ 1;
  RD16 (Site)     = (UINT16)(0xF000 | (S << 10) | (((UINT32)O >> 12) & 0x3FF));
  RD16 (Site + 2) = (UINT16)(0x9000 | (J1 << 13) | (J2 << 11) | (((UINT32)O >> 1) & 0x7FF));
  WriteBackDataCacheRange ((VOID *)(UINTN)Site, 4);
  InvalidateInstructionCacheRange ((VOID *)(UINTN)Site, 4);
}

STATIC BOOLEAN
PatchImage (UINT32 Base, UINT32 Limit)
{
  UINT32  Pe, Opt, Sec, Exp, Count, Funcs, Names, Ords, Name, Rva, Size, Cave, I;
  UINT32  Ex, Plain, VSize, Va, Start;

  Pe = RD32 (Base + 0x3C);
  if ((Pe > 0x800) || (RD32 (Base + Pe) != 0x00004550) || (RD16 (Base + Pe + 4) != 0x01C4)) {
    return FALSE;
  }

  Opt  = Base + Pe + 24;
  Size = RD32 (Opt + 56);
  Rva  = RD32 (Opt + 96);
  if ((Size < 0x100000) || (Size > Limit - Base) || (Rva == 0) || (Rva >= Size)) {
    return FALSE;
  }

  Exp  = Base + Rva;
  Name = RD32 (Exp + 12);
  if ((Name >= Size) || (CompareMem ((VOID *)(UINTN)(Base + Name), "ntoskrnl.exe", 13) != 0)) {
    return FALSE;
  }

  Count = RD32 (Exp + 24);
  Funcs = Base + RD32 (Exp + 28);
  Names = Base + RD32 (Exp + 32);
  Ords  = Base + RD32 (Exp + 36);
  Ex    = 0;
  Plain = 0;
  for (I = 0; I < Count; I++) {
    Name = Base + RD32 (Names + 4 * I);
    if (CompareMem ((VOID *)(UINTN)Name, "KeBugCheckEx", 13) == 0) {
      Ex = Base + (RD32 (Funcs + 4 * RD16 (Ords + 2 * I)) & ~1U);
    } else if (CompareMem ((VOID *)(UINTN)Name, "KeBugCheck", 11) == 0) {
      Plain = Base + (RD32 (Funcs + 4 * RD16 (Ords + 2 * I)) & ~1U);
    }
  }

  if ((Ex == 0) || (Plain == 0)) {
    return FALSE;
  }

  // espaco a zeros no fim de uma seccao de codigo que nao seja descartada
  Cave = 0;
  Sec  = Opt + RD16 (Base + Pe + 20);
  for (I = 0; I < RD16 (Base + Pe + 6); I++, Sec += 40) {
    VSize = RD32 (Sec + 8);
    Va    = RD32 (Sec + 12);
    Start = (VSize + 3) & ~3U;
    if (((RD32 (Sec + 36) & 0x22000000) == 0x20000000) &&
        (Start + sizeof (mBcStub) <= ((VSize + 0xFFF) & ~0xFFFU)))
    {
      Cave = Base + Va + Start;
      break;
    }
  }

  if (Cave == 0) {
    return FALSE;
  }

  CopyMem ((VOID *)(UINTN)Cave, mBcStub, sizeof (mBcStub));
  WriteBackDataCacheRange ((VOID *)(UINTN)Cave, sizeof (mBcStub));
  InvalidateInstructionCacheRange ((VOID *)(UINTN)Cave, sizeof (mBcStub));
  Branch (Ex, Cave);
  Branch (Plain, Cave);
  return TRUE;
}

STATIC VOID
PatchKernel (VOID)
{
  STATIC CONST UINT32  Range[3][2] = {
    { 0x80000000, 0x85600000 }, { 0x95400000, 0x9D400000 }, { 0xA2000000, 0xB0000000 }
  };
  volatile UINT32      *Fb = (volatile UINT32 *)(UINTN)0x9D400000;
  UINT32               R, A;
  UINTN                I;
  BOOLEAN              Found;

  Found = FALSE;
  for (R = 0; R < 3; R++) {
    for (A = Range[R][0]; A < Range[R][1]; A += 0x1000) {
      if ((RD16 (A) == 0x5A4D) && PatchImage (A, Range[R][1])) {
        Found = TRUE;
      }
    }
  }

  // azul = kernel alterado, vermelho = nao encontrado
  for (I = 1080 * 1400; I < 1080 * 1700; I++) {
    Fb[I] = Found ? 0xFF0000FF : 0xFFFF0000;
  }
}

'''
p = 'PlatinaPkg/Library/PlatinaBootLib/'
s = open(p + 'PlatinaBoot.c').read()
if 'PatchKernel' not in s:
    assert 'OnExitBs' in s, 'corre primeiro o faixa.py'
    s = s.replace('STATIC VOID EFIAPI\nOnExitBs', C + 'STATIC VOID EFIAPI\nOnExitBs', 1)
    s = s.replace('  for (Pass = 0; Pass < 600; Pass++) {', '  PatchKernel ();\n\n  for (Pass = 0; Pass < 600; Pass++) {', 1)
    s = s.replace('#include <Library/BaseLib.h>\n', '#include <Library/BaseLib.h>\n#include <Library/CacheMaintenanceLib.h>\n', 1)
    open(p + 'PlatinaBoot.c', 'w').write(s)
    i = open(p + 'PlatinaBootLib.inf').read()
    open(p + 'PlatinaBootLib.inf', 'w').write(i.replace('  BaseLib\n', '  BaseLib\n  CacheMaintenanceLib\n', 1))
print('Gancho instalado')
