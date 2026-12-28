#!/usr/bin/env python3
"""Uso (em ~/edk2-arm32):
 nucleos.py       acrescenta o teste dos nucleos antes de arrancar o Windows
 nucleos.py fim   tira o teste"""
import re, sys

C = r"""// NUCLEOS-INICIO
// Teste dos nucleos: PSCI por SMC. Cada nucleo acorda, deixa uma marca e volta a dormir.
#define NU_BASE     0x9F400000                 // memoria sem cache, fora da do Windows
#define NU_SLOT(n)  (NU_BASE + 0x1000 + 0x40 * (n))
#define NU_MARK     0x4E55434C

STATIC CONST UINT32  mNuCode[] = {
  0xF10C01C0, 0xE1A09000, 0xEE101FB0, 0xEE102F10, 0xE10F3000, 0xEE114F10,
  0xEE1E5F10, 0xF57FF06F, 0xEC576F1E, 0xE5891004, 0xE5892008, 0xE589300C,
  0xE5894010, 0xE5895014, 0xE5896018, 0xF57FF04F, 0xE59F8038, 0xE5898000,
  0xF57FF04F, 0xE3A01000, 0xE3A02000, 0xE3A03000, 0xE3A04000, 0xE3A05000,
  0xE3A06000, 0xE3A07000, 0xE3A003A1, 0xE1600070, 0xE589001C, 0xF57FF04F,
  0xE320F003, 0xEAFFFFFD, 0x4E55434C,
};

STATIC UINT32
NuNow (VOID)
{
  UINT32  Lo, Hi;

  __asm__ __volatile__ ("isb\n\tmrrc p15, 0, %0, %1, c14" : "=r" (Lo), "=r" (Hi));
  return Lo;                                   // 19,2 MHz
}

// r4-r7 a zero: o firmware pode olhar para eles
STATIC __attribute__ ((noinline)) UINT32
NuSmc (UINT32 Fn, UINT32 A1, UINT32 A2, UINT32 A3)
{
  volatile UINT32   Args[4];
  register UINT32   R0 __asm__ ("r0");

  Args[0] = Fn;
  Args[1] = A1;
  Args[2] = A2;
  Args[3] = A3;
  R0      = (UINT32)(UINTN)&Args[0];
  __asm__ __volatile__ (
    ".arch_extension sec\n\t"
    "push  {r4-r11}\n\t"
    "ldr   r1, [r0, #4]\n\t"
    "ldr   r2, [r0, #8]\n\t"
    "ldr   r3, [r0, #12]\n\t"
    "ldr   r0, [r0]\n\t"
    "mov   r4, #0\n\t"
    "mov   r5, #0\n\t"
    "mov   r6, #0\n\t"
    "mov   r7, #0\n\t"
    "dsb   sy\n\t"
    "smc   #0\n\t"
    "pop   {r4-r11}\n\t"
    : "+r" (R0) : : "r1", "r2", "r3", "r12", "lr", "memory", "cc");
  return R0;
}

STATIC VOID
TestCores (VOID)
{
  STATIC CONST UINT32  Id[8] = { 0, 1, 2, 3, 0x100, 0x101, 0x102, 0x103 };
  UINT32               Me, Midr, V, I, K, T, On, Off, Ok;
  volatile UINT32      *S;

  __asm__ __volatile__ ("mrc p15, 0, %0, c0, c0, 5" : "=r" (Me));
  __asm__ __volatile__ ("mrc p15, 0, %0, c0, c0, 0" : "=r" (Midr));
  gST->ConOut->ClearScreen (gST->ConOut);
  Print (L"\r\n  TESTE DOS NUCLEOS\r\n\r\n");
  Print (L"  Se parar, tira a foto: conta a ultima linha\r\n\r\n");
  Print (L"  este nucleo: %08x  tipo %08x\r\n", Me, Midr);
  Print (L"  versao do PSCI ... ");
  V = NuSmc (0x84000000, 0, 0, 0);
  Print (L"%08x\r\n", V);
  Print (L"  acordar %08x", NuSmc (0x8400000A, 0x84000003, 0, 0));
  Print (L"  adormecer %08x", NuSmc (0x8400000A, 0x84000002, 0, 0));
  Print (L"  reiniciar %08x\r\n\r\n", NuSmc (0x8400000A, 0x84000009, 0, 0));
  if ((INT32)V < 0) {
    Print (L"  O firmware nao tem PSCI. TIRA A FOTO (20 s)\r\n");
    gBS->Stall (20000000);
    return;
  }

  for (I = 0; I < ARRAY_SIZE (mNuCode); I++) {
    ((volatile UINT32 *)(UINTN)NU_BASE)[I] = mNuCode[I];
  }

  Ok = 1;
  for (K = 0; K < 8; K++) {
    if (Id[K] == (Me & 0xFFFF)) {
      Print (L"  %03x: e este\r\n", Id[K]);
      continue;
    }

    S = (volatile UINT32 *)(UINTN)NU_SLOT (K);
    for (I = 0; I < 16; I++) {
      S[I] = 0;
    }

    __asm__ __volatile__ ("dsb sy\n\tisb" ::: "memory");
    Print (L"  %03x: estado %x", Id[K], NuSmc (0x84000004, Id[K], 0, 0));
    Print (L"  acordar ... ");
    T  = NuNow ();
    On = NuSmc (0x84000003, Id[K], NU_BASE, NU_SLOT (K));
    while ((On == 0) && (S[0] != NU_MARK) && (NuNow () - T < 19200000)) {
    }

    Print (L"%x ", On);
    if (S[0] != NU_MARK) {
      Print (L" NAO RESPONDEU\r\n");
      continue;
    }

    Print (L" OK em %d us  %08x %08x %08x %08x", (S[6] - T) / 19, S[1], S[2], S[3], S[4]);
    for (I = 0; I < 100; I++) {
      Off = NuSmc (0x84000004, Id[K], 0, 0);
      if (Off == 1) {
        break;
      }

      gBS->Stall (10000);
    }

    Print (L"  %a %x\r\n", (Off == 1) ? "dormiu" : "NAO DORMIU", (Off == 1) ? 1 : S[7]);
    if (((S[1] & 0xFFFF) == Id[K]) && (Off == 1)) {
      Ok++;
    }
  }

  Print (L"\r\n  RESULTADO: %d nucleos prontos\r\n", Ok);
  Print (L"\r\n  TIRA A FOTO. O Windows arranca daqui a 25 segundos\r\n\r\n");
  gBS->Stall (25000000);
}
// NUCLEOS-FIM

"""

def main():
    if len(sys.argv) > 2 or (len(sys.argv) == 2 and sys.argv[1] != 'fim'):
        sys.exit(__doc__)
    p = 'PlatinaPkg/Library/PlatinaBootLib/PlatinaBoot.c'
    s = open(p).read()
    s = re.sub(r'// NUCLEOS-INICIO\n.*?// NUCLEOS-FIM\n\n', '', s, flags=re.S)
    s = s.replace('  TestCores ();\n', '')
    if len(sys.argv) == 1:
        head = 'VOID\nEFIAPI\nPlatformBootManagerAfterConsole'
        call = '  SdPrepare ();\n  Status = BootFromRamDisk ();'
        if s.count(head) != 1 or s.count(call) != 1:
            sys.exit('PlatinaBoot.c diferente do esperado')
        if '0x9D400000, 0x9D400000, 0x02400000' not in open('PlatinaPkg/Library/PlatinaLib/PlatinaMem.c').read():
            sys.exit('PlatinaMem.c diferente do esperado')
        s = s.replace(head, C + head).replace(call, '  TestCores ();\n' + call)
    open(p, 'w').write(s)
    print('Teste dos nucleos instalado' if len(sys.argv) == 1 else 'Teste dos nucleos retirado')

main()
