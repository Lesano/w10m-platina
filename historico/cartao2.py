#!/usr/bin/env python3
"""Uso (em ~/edk2-arm32):
 cartao2.py       instala o teste 2 do microSD (o Windows nao arranca)
 cartao2.py fim   tira o teste e volta ao arranque normal"""
import re, sys

C = r"""// CARTAO-INICIO
// Teste 2 do microSD: imita o driver generico do Windows (SDHCI).
// Nao escreve no cartao, no PMIC nem na memoria interna.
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

STATIC UINT32
SdSector (UINT32 Arg, UINT32 *Buffer)
{
  UINT32  Err, I, St;

  MmioWrite32 (SD (0x04), (1 << 16) | 512);
  Err = SdCmd (17, Arg, 0x3A);
  if (Err != 0) {
    return Err;
  }

  for (I = 0; I < 50000; I++) {
    St = MmioRead32 (SD (0x30));
    if ((St & 0xFFFF8000) != 0) {
      return St >> 16;
    }

    if ((St & BIT5) != 0) {
      for (I = 0; I < 128; I++) {
        Buffer[I] = MmioRead32 (SD (0x20));
      }

      gBS->Stall (2000);
      return 0;
    }

    gBS->Stall (10);
  }

  return 0xDEAD;
}

STATIC UINT32
SdUs (VOID)
{
  UINT32  Lo, Hi;

  __asm__ __volatile__ ("isb\n\tmrrc p15, 0, %0, %1, c14" : "=r" (Lo), "=r" (Hi));
  return (UINT32)DivU64x32 (MultU64x32 (LShiftU64 (Hi, 32) | Lo, 5), 96);   // 19,2 MHz
}

STATIC UINT32
SdReset (VOID)
{
  UINT32  T;

  T = SdUs ();
  MmioWrite8 (SD (0x2F), 1);
  while ((MmioRead8 (SD (0x2F)) & 1) != 0) {
    if (SdUs () - T > 200000) {
      return 0xFFFFFFFF;
    }
  }

  return SdUs () - T;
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

STATIC UINT32
SdIdentify (UINT32 *Rca)
{
  UINT32  Err, I, Ocr;

  SdCmd (0, 0, 0);
  gBS->Stall (5000);
  Err = SdCmd (8, 0x1AA, 0x1A);
  if (Err != 0) {
    return 0x80000 | Err;
  }

  Ocr = 0;
  for (I = 0; (I < 100) && ((Ocr & BIT31) == 0); I++) {
    Err = SdCmd (55, 0, 0x1A);
    if (Err == 0) {
      Err = SdCmd (41, 0x40FF8000, 0x02);
      Ocr = MmioRead32 (SD (0x10));
    }

    if (Err != 0) {
      return 0x410000 | Err;
    }

    gBS->Stall (10000);
  }

  if ((Ocr & BIT31) == 0) {
    return 0x41FFFF;
  }

  Err  = SdCmd (2, 0, 0x09);
  Err |= SdCmd (3, 0, 0x1A);
  *Rca = MmioRead32 (SD (0x10)) & 0xFFFF0000;
  Err |= SdCmd (7, *Rca, 0x1B);
  gBS->Stall (5000);
  Err |= SdCmd (16, 512, 0x1A);
  return Err;
}

STATIC UINT32
SdAdma (UINT32 *Page)
{
  UINT32  Err, I, St;

  // uma entrada: 512 bytes, valida, ultima, transferencia
  SetMem (Page, SIZE_4KB, 0xEE);
  Page[0] = (512 << 16) | 0x23;
  Page[1] = (UINT32)(UINTN)Page + 0x800;
  WriteBackInvalidateDataCacheRange (Page, SIZE_4KB);
  MmioWrite32 (SD (0x30), 0xFFFFFFFF);
  MmioWrite8 (SD (0x28), (UINT8)((MmioRead8 (SD (0x28)) & ~0x18) | 0x10));
  MmioWrite32 (SD (0x58), (UINT32)(UINTN)Page);
  MmioWrite32 (SD (0x5C), 0);
  MmioWrite32 (SD (0x04), (1 << 16) | 512);
  MmioWrite32 (SD (0x08), 0);
  MmioWrite32 (SD (0x0C), (((17 << 8) | 0x3A) << 16) | 0x11);
  Err = 0xDEAD;
  for (I = 0; I < 50000; I++) {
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

  MmioWrite8 (SD (0x28), (UINT8)(MmioRead8 (SD (0x28)) & ~0x18));
  InvalidateDataCacheRange (Page, SIZE_4KB);
  return Err;
}

STATIC VOID
TestCard (VOID)
{
  UINT32                Ok, V, Err, ErrAck, Rca, T, Slow, Fast, ErrSlow, ErrFast, ErrDma, Irq0, Irq1, Irq2;
  UINT32                Buffer[128];
  EFI_PHYSICAL_ADDRESS  Mem;
  UINT32                *Page;
  BOOLEAN               Same;

  Print (L"  TESTE 2 DO MICROSD: imitar o Windows (so leitura)\r\n\r\n");
  Mem = 0xFFFFFFFF;
  if (EFI_ERROR (gBS->AllocatePages (AllocateMaxAddress, EfiBootServicesData, 1, &Mem))) {
    Print (L"  sem memoria\r\n");
    return;
  }

  Page = (UINT32 *)(UINTN)Mem;

  // 100 MHz: GPLL0 (600 MHz) / 6
  Ok = SdClockOn (GCC (0x14008)) ? 1 : 0;
  MmioWrite32 (GCC (0x14014), (1 << 8) | 11);
  MmioWrite32 (GCC (0x14010), MmioRead32 (GCC (0x14010)) | 1);
  gBS->Stall (1000);
  Ok |= SdClockOn (GCC (0x14004)) ? 2 : 0;
  Print (L"  Relogios %d  RCG %08x %08x\r\n", Ok, MmioRead32 (GCC (0x14010)), MmioRead32 (GCC (0x14014)));
  if (Ok != 3) {
    Print (L"\r\n  RESULTADO: os relogios nao ligaram\r\n");
    return;
  }

  MmioWrite32 (PAD_CTL, (MmioRead32 (PAD_CTL) & 0xFFFF0000) | (3 << 11) | (3 << 9) | (7 << 6) | (4 << 3) | 4);

  // o que o UEFI deixara pronto
  MmioWrite8 (SD (0x2F), 1);
  SdAck ();
  MmioWrite32 (SD (0x20C), 0xA9C);
  MmioWrite8 (SD (0x29), 0x0F);
  SdAck ();
  V = MmioRead32 (SD (0x40));
  Print (L"  Capacidades %08x  [21C] %08x", V, MmioRead32 (SD (0x21C)));
  MmioWrite32 (SD (0x21C), (V & 0xFFFF00FF) | 0x6400 | BIT24 | BIT25);
  Print (L"  -> %08x\r\n", MmioRead32 (SD (0x40)));

  // a partir daqui, como o driver do Windows: ninguem confirma a energia
  T = SdReset ();
  Print (L"  Reset: %d us  por confirmar %x  [20C] %08x  cap %08x\r\n", T, MmioRead32 (SD (0x240)) & 0xF,
    MmioRead32 (SD (0x20C)), MmioRead32 (SD (0x40)));
  MmioWrite8 (SD (0x29), 0x0F);
  gBS->Stall (10000);
  Print (L"  Energia %02x  por confirmar %x\r\n", MmioRead8 (SD (0x29)), MmioRead32 (SD (0x240)) & 0xF);
  MmioWrite8 (SD (0x2E), 0x0E);
  MmioWrite32 (SD (0x34), 0xFFFFFFFF);
  MmioWrite32 (SD (0x38), 0);
  Ok     = SdSpeed (125) ? 1 : 0;
  Rca    = 0;
  Err    = SdIdentify (&Rca);
  ErrAck = 0;
  Print (L"  Sem confirmar: relogio %d  erro %06x\r\n", Ok, Err);
  if (Err != 0) {
    SdAck ();
    ErrAck = SdIdentify (&Rca);
    Print (L"  Depois de confirmar: erro %06x\r\n", ErrAck);
    if (ErrAck != 0) {
      // sera o divisor? 400 kHz verdadeiros a partir do XO, sem divisor
      MmioWrite16 (SD (0x2C), 0);
      MmioWrite32 (GCC (0x14018), 1);
      MmioWrite32 (GCC (0x1401C), 0xFC);
      MmioWrite32 (GCC (0x14020), 0xFB);
      MmioWrite32 (GCC (0x14014), (2 << 12) | 23);
      MmioWrite32 (GCC (0x14010), MmioRead32 (GCC (0x14010)) | 1);
      gBS->Stall (1000);
      SdSpeed (0);
      ErrAck = SdIdentify (&Rca);
      Print (L"  400 kHz sem divisor: erro %06x (0 = o divisor e que falha)\r\n", ErrAck);
      Print (L"\r\n  RESULTADO: o cartao nao respondeu\r\n");
      return;
    }
  }

  // o divisor do controlador funciona? 400 kHz contra 25 MHz
  T       = SdUs ();
  ErrSlow = SdSector (0, Buffer);
  Slow    = SdUs () - T;
  SdSpeed (2);
  T       = SdUs ();
  ErrFast = SdSector (0, Buffer);
  Fast    = SdUs () - T;
  Print (L"  Leitura /250: %d us (erro %04x)   /4: %d us (erro %04x)\r\n", Slow, ErrSlow, Fast, ErrFast);

  V    = SdCmd (55, Rca, 0x1A);
  V   |= SdCmd (6, 2, 0x1A);
  MmioWrite8 (SD (0x28), (UINT8)(MmioRead8 (SD (0x28)) | 2));
  V   |= SdSector (0, Buffer);
  Print (L"  4 fios: erro %04x assinatura %04x\r\n", V, Buffer[127] >> 16);

  ErrDma = SdAdma (Page);
  Same   = (BOOLEAN)(CompareMem ((UINT8 *)Page + 0x800, Buffer, 512) == 0);
  Print (L"  ADMA: erro %04x  dados %a  [54] %02x\r\n", ErrDma, Same ? "iguais" : "DIFERENTES", MmioRead8 (SD (0x54)));

  // a interrupcao chega ao GIC? GSIV 157 = palavra 4, bit 29
  MmioWrite8 (SD (0x2F), 6);
  gBS->Stall (1000);
  MmioWrite32 (SD (0x30), 0xFFFFFFFF);
  Irq0 = (MmioRead32 (0x17A00210) >> 29) & 1;
  MmioWrite32 (SD (0x38), 1);
  SdCmd (13, Rca, 0x1A);
  gBS->Stall (100);
  Irq1 = (MmioRead32 (0x17A00210) >> 29) & 1;
  MmioWrite32 (SD (0x38), 0);
  MmioWrite32 (SD (0x30), 0xFFFFFFFF);
  gBS->Stall (100);
  Irq2 = (MmioRead32 (0x17A00210) >> 29) & 1;
  Print (L"  Interrupcao 157: %d %d %d (esperado 0 1 0)\r\n", Irq0, Irq1, Irq2);

  Print (L"\r\n  RESUMO  confirmar energia: %a   divisor: %a\r\n", (Err == 0) ? "nao precisa" : "PRECISA",
    (Slow > Fast + 5000) ? "funciona" : "NAO funciona");
  Print (L"          ADMA: %a   interrupcao: %a\r\n", ((ErrDma == 0) && Same) ? "funciona" : "FALHOU",
    ((Irq0 == 0) && (Irq1 == 1) && (Irq2 == 0)) ? "funciona" : "FALHOU");
}
// CARTAO-FIM

"""

def main():
    if len(sys.argv) > 2 or (len(sys.argv) == 2 and sys.argv[1] != 'fim'):
        sys.exit(__doc__)
    lib = 'PlatinaPkg/Library/PlatinaBootLib/'
    s = open(lib + 'PlatinaBoot.c').read()
    s = re.sub(r'// CARTAO-INICIO\n.*?// CARTAO-FIM\n\n', '', s, flags=re.S)
    s = s.replace('  TestCard ();\n  CpuDeadLoop ();\n', '')
    if len(sys.argv) == 1:
        head = 'VOID\nEFIAPI\nPlatformBootManagerAfterConsole'
        call = '  Status = BootFromRamDisk ();'
        if s.count(head) != 1 or s.count(call) != 1:
            sys.exit('PlatinaBoot.c diferente do esperado')
        s = s.replace(head, C + head).replace(call, '  TestCard ();\n  CpuDeadLoop ();\n' + call)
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
    open(lib + 'PlatinaBoot.c', 'w').write(s)
    print('Teste 2 do microSD instalado' if len(sys.argv) == 1 else 'Teste retirado')

main()
