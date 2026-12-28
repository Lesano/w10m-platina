#!/usr/bin/env python3
"""Uso (em ~/edk2-arm32):
 cartao.py       instala o teste do microSD (o Windows nao arranca)
 cartao.py fim   tira o teste e volta ao arranque normal"""
import re, sys

C = r"""// CARTAO-INICIO
// Teste do microSD: relogios, pinos, alimentacao e leitura do setor 0.
// Nao escreve no cartao, no PMIC nem na memoria interna.
#define SD(o)     (0x0C084000 + (o))
#define GCC(o)    (0x00100000 + (o))
#define PAD_CTL   0x0399B000

STATIC UINT32
SdPmic (UINT32 Sid, UINT32 Addr)
{
  UINT32  Apid, Ch, I, St;

  for (Apid = 0; Apid < 0x200; Apid++) {
    if (((MmioRead32 (0x0800F800 + 4 * Apid) >> 8) & 0xFFF) == ((Sid << 8) | (Addr >> 8))) {
      Ch = 0x09400000 + 0x8000 * Apid;
      MmioWrite32 (Ch, (1U << 27) | ((Addr & 0xFF) << 4));
      for (I = 0; I < 1000; I++) {
        St = MmioRead32 (Ch + 8);
        if (St != 0) {
          return (St == 1) ? (MmioRead32 (Ch + 0x18) & 0xFF) : 0xE00;
        }

        gBS->Stall (10);
      }

      return 0xE01;
    }
  }

  return 0xE02;
}

STATIC VOID
SdRail (CONST CHAR16 *Name, UINT32 Base)
{
  UINT32  Ena, Mv;

  Ena = SdPmic (3, Base + 0x46);
  Mv  = SdPmic (3, Base + 0x40) | (SdPmic (3, Base + 0x41) << 8);
  Print (L"  %s: ligar %03x  estado %03x  tensao %04x (%d mV?)\r\n", Name, Ena, SdPmic (3, Base + 8), Mv, Mv);
}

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

STATIC VOID
SdCard (VOID)
{
  UINT32  Err, I, Ocr, Rca, Csd, V;
  UINT32  Buffer[128];

  MmioWrite8 (SD (0x2F), 1);
  SdAck ();
  for (I = 0; (I < 1000) && ((MmioRead8 (SD (0x2F)) & 1) != 0); I++) {
    gBS->Stall (100);
  }

  Print (L"  Reset do controlador: %a\r\n", ((MmioRead8 (SD (0x2F)) & 1) == 0) ? "feito" : "BLOQUEADO");
  MmioWrite32 (SD (0x20C), 0xA9C);
  MmioWrite8 (SD (0x29), 0x0F);
  SdAck ();
  MmioWrite16 (SD (0x3E), 0);
  MmioWrite8 (SD (0x2E), 0x0E);
  MmioWrite16 (SD (0x2C), 1);
  for (I = 0; (I < 1000) && ((MmioRead16 (SD (0x2C)) & 2) == 0); I++) {
    gBS->Stall (100);
  }

  MmioWrite16 (SD (0x2C), MmioRead16 (SD (0x2C)) | 4);
  MmioWrite32 (SD (0x34), 0xFFFFFFFF);
  MmioWrite32 (SD (0x38), 0);
  gBS->Stall (20000);
  Print (L"  Relogio %04x  energia %02x  estado %08x\r\n", MmioRead16 (SD (0x2C)), MmioRead8 (SD (0x29)), MmioRead32 (SD (0x24)));

  SdCmd (0, 0, 0);
  gBS->Stall (5000);
  Err = SdCmd (8, 0x1AA, 0x1A);
  Print (L"  CMD8: erro %04x resposta %08x\r\n", Err, MmioRead32 (SD (0x10)));
  Ocr = 0;
  for (I = 0; I < 100; I++) {
    Err = SdCmd (55, 0, 0x1A);
    if (Err == 0) {
      Err = SdCmd (41, 0x40FF8000, 0x02);
      Ocr = MmioRead32 (SD (0x10));
    }

    if (((Err == 0) && ((Ocr & BIT31) != 0)) || ((Err != 0) && (I > 5))) {
      break;
    }

    gBS->Stall (10000);
  }

  Print (L"  ACMD41: erro %04x OCR %08x (%d tentativas)\r\n", Err, Ocr, I + 1);
  if ((Err != 0) || ((Ocr & BIT31) == 0)) {
    Print (L"\r\n  RESULTADO: o cartao NAO respondeu\r\n");
    return;
  }

  Err  = SdCmd (2, 0, 0x09);
  Err |= SdCmd (3, 0, 0x1A);
  Rca  = MmioRead32 (SD (0x10)) & 0xFFFF0000;
  Err |= SdCmd (9, Rca, 0x09);
  Csd  = (MmioRead32 (SD (0x14)) >> 8) & 0x3FFFFF;
  Err |= SdCmd (7, Rca, 0x1B);
  gBS->Stall (5000);
  Print (L"  Cartao: erro %04x RCA %08x", Err, Rca);
  if ((Ocr & BIT30) != 0) {
    Print (L"  tamanho %d MB", (Csd + 1) / 2);
  }

  Print (L"\r\n");
  Err = SdCmd (16, 512, 0x1A);
  Err = SdSector (0, Buffer);
  V   = Buffer[127] >> 16;
  Print (L"  Setor 0: erro %04x assinatura %04x\r\n", Err, V);
  if (Err == 0) {
    Print (L"\r\n  RESULTADO: CARTAO LIDO COM SUCESSO\r\n");
  } else {
    Print (L"\r\n  RESULTADO: o cartao respondeu, mas a leitura falhou\r\n");
  }
}

STATIC VOID
TestCard (VOID)
{
  UINT32  Ok;

  Print (L"  TESTE DO MICROSD (so leitura)\r\n\r\n");
  Print (L"  eMMC relogios: %08x %08x\r\n", MmioRead32 (GCC (0x16004)), MmioRead32 (GCC (0x16008)));
  Print (L"  SD   relogios: %08x %08x  RCG %08x %08x\r\n", MmioRead32 (GCC (0x14004)), MmioRead32 (GCC (0x14008)),
    MmioRead32 (GCC (0x14010)), MmioRead32 (GCC (0x14014)));
  Print (L"  Pinos %08x  detecao (GPIO 54) %d\r\n", MmioRead32 (PAD_CTL), MmioRead32 (0x03936004) & 1);
  Print (L"  PMIC versao %08x\r\n", MmioRead32 (0x0800F000));
  SdRail (L"L5B (cartao)", 0x4400);
  SdRail (L"L2B (sinais)", 0x4100);

  // 400 kHz a partir do XO: 19,2 MHz / 12 / 4
  Ok = SdClockOn (GCC (0x14008)) ? 1 : 0;
  MmioWrite32 (GCC (0x14018), 1);
  MmioWrite32 (GCC (0x1401C), 0xFC);
  MmioWrite32 (GCC (0x14020), 0xFB);
  MmioWrite32 (GCC (0x14014), (2 << 12) | 23);
  MmioWrite32 (GCC (0x14010), MmioRead32 (GCC (0x14010)) | 1);
  gBS->Stall (1000);
  Ok |= SdClockOn (GCC (0x14004)) ? 2 : 0;
  Print (L"  Relogios ligados: %d (3 = ambos)  RCG %08x\r\n", Ok, MmioRead32 (GCC (0x14010)));
  if (Ok != 3) {
    Print (L"\r\n  RESULTADO: os relogios nao ligaram\r\n");
    return;
  }

  MmioWrite32 (PAD_CTL, (MmioRead32 (PAD_CTL) & 0xFFFF0000) | (3 << 11) | (3 << 9) | (7 << 6) | (4 << 3) | 4);
  Print (L"  Controlador: versao %04x capacidades %08x\r\n", MmioRead16 (SD (0xFE)), MmioRead32 (SD (0x40)));
  SdCard ();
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
    print('Teste do microSD instalado' if len(sys.argv) == 1 else 'Teste retirado')

main()
