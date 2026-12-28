#!/usr/bin/env python3
"""Uso (em ~/edk2-arm32):
 toque.py       acrescenta o teste do toque antes de arrancar o Windows
 toque.py fim   tira o teste"""
import re, sys

C = r"""// TOQUE-INICIO
// Teste do toque: I2C feito a mao nos GPIO 14 (dados) e 15 (relogio).
// Nao grava nada no chip do toque, no cartao nem na memoria interna.
#define TT_CTL(n)   (0x03900000 + 0x1000 * (n))
#define TT_IO(n)    (0x03900004 + 0x1000 * (n))
#define TT_SDA      14
#define TT_SCL      15
#define TT_RST      66
#define TT_IRQ      67
#define TT_OE       BIT9
#define TT_SECONDS  40

STATIC UINT32
TtNow (VOID)
{
  UINT32  Lo, Hi;

  __asm__ __volatile__ ("isb\n\tmrrc p15, 0, %0, %1, c14" : "=r" (Lo), "=r" (Hi));
  return Lo;                                   // 19,2 MHz
}

STATIC VOID
TtWait (VOID)
{
  UINT32  T;

  T = TtNow ();
  while (TtNow () - T < 24) {
  }
}

// dreno aberto: ou puxa para 0, ou larga a linha
STATIC VOID
TtLine (UINT32 Pin, BOOLEAN High)
{
  MmioWrite32 (TT_CTL (Pin), High ? 3 : (3 | TT_OE));
}

STATIC BOOLEAN
TtHigh (UINT32 Pin)
{
  return (BOOLEAN)((MmioRead32 (TT_IO (Pin)) & 1) != 0);
}

STATIC VOID
TtClock (VOID)
{
  UINT32  T;

  TtLine (TT_SCL, TRUE);
  T = TtNow ();
  while (!TtHigh (TT_SCL) && (TtNow () - T < 19200 * 3)) {
  }

  TtWait ();
}

STATIC VOID
TtStart (VOID)
{
  TtLine (TT_SDA, TRUE);
  TtWait ();
  TtClock ();
  TtLine (TT_SDA, FALSE);
  TtWait ();
  TtLine (TT_SCL, FALSE);
  TtWait ();
}

STATIC VOID
TtStop (VOID)
{
  TtLine (TT_SDA, FALSE);
  TtWait ();
  TtClock ();
  TtLine (TT_SDA, TRUE);
  TtWait ();
  TtWait ();
}

STATIC BOOLEAN
TtPut (UINT8 Value)
{
  UINT32   I;
  BOOLEAN  Ack;

  for (I = 0; I < 8; I++) {
    TtLine (TT_SDA, (BOOLEAN)((Value & 0x80) != 0));
    Value = (UINT8)(Value << 1);
    TtWait ();
    TtClock ();
    TtLine (TT_SCL, FALSE);
  }

  TtLine (TT_SDA, TRUE);
  TtWait ();
  TtClock ();
  Ack = (BOOLEAN)!TtHigh (TT_SDA);
  TtLine (TT_SCL, FALSE);
  TtWait ();
  return Ack;
}

STATIC UINT8
TtGet (BOOLEAN Last)
{
  UINT32  I;
  UINT8   Value;

  Value = 0;
  TtLine (TT_SDA, TRUE);
  for (I = 0; I < 8; I++) {
    TtWait ();
    TtClock ();
    Value = (UINT8)((Value << 1) | (TtHigh (TT_SDA) ? 1 : 0));
    TtLine (TT_SCL, FALSE);
  }

  TtLine (TT_SDA, Last);
  TtWait ();
  TtClock ();
  TtLine (TT_SCL, FALSE);
  TtLine (TT_SDA, TRUE);
  return Value;
}

STATIC BOOLEAN
TtWrite (UINT8 Addr, CONST UINT8 *Data, UINT32 Count)
{
  BOOLEAN  Ok;
  UINT32   I;

  TtStart ();
  Ok = TtPut ((UINT8)(Addr << 1));
  for (I = 0; Ok && (I < Count); I++) {
    Ok = TtPut (Data[I]);
  }

  TtStop ();
  return Ok;
}

STATIC BOOLEAN
TtRead (UINT8 Addr, UINT8 Reg, UINT8 *Data, UINT32 Count)
{
  BOOLEAN  Ok;
  UINT32   I;

  SetMem (Data, Count, 0xFF);
  TtStart ();
  Ok = (BOOLEAN)(TtPut ((UINT8)(Addr << 1)) && TtPut (Reg));
  if (Ok) {
    TtStart ();
    Ok = TtPut ((UINT8)((Addr << 1) | 1));
  }

  for (I = 0; Ok && (I < Count); I++) {
    Data[I] = TtGet ((BOOLEAN)(I + 1 == Count));
  }

  TtStop ();
  return Ok;
}

STATIC UINT32
TtScan (VOID)
{
  STATIC CONST UINT8  Addr[] = { 0x01, 0x62, 0x20, 0x2C, 0x38 };
  UINT32              I, Found;

  Found = 0;
  for (I = 0; I < ARRAY_SIZE (Addr); I++) {
    if (TtWrite (Addr[I], NULL, 0)) {
      Found |= 1 << I;
    }
  }

  Print (L"  Respostas: 01 %a  62 %a  20 %a  2C %a  38 %a\r\n", (Found & 1) ? "SIM" : "nao", (Found & 2) ? "SIM" : "nao",
    (Found & 4) ? "SIM" : "nao", (Found & 8) ? "SIM" : "nao", (Found & 16) ? "SIM" : "nao");
  return Found;
}

STATIC VOID
TtHex (CHAR16 *Name, UINT8 *Data, UINT32 Count)
{
  UINT32  I;

  Print (L"  %s", Name);
  for (I = 0; I < Count; I++) {
    Print (L" %02x", Data[I]);
  }

  Print (L"\r\n");
}

STATIC VOID
TtDot (UINT32 X, UINT32 Y, UINT32 Color)
{
  UINT32  I, J, Px, Py;

  for (J = 0; J < 48; J++) {
    for (I = 0; I < 48; I++) {
      Px = X + I;
      Py = Y + J;
      if ((Px >= 24) && (Px < 1080 + 24) && (Py >= 24) && (Py < 2280 + 24)) {
        *(volatile UINT32 *)(UINTN)(0x9D400000 + (Py - 24) * 4320 + (Px - 24) * 4) = Color;
      }
    }
  }
}

// arranca o programa interno do Novatek e deixa-o a apontar para os dados dos dedos
STATIC BOOLEAN
TtNovatek (VOID)
{
  UINT8    B[16];
  UINT32   Page, I;
  BOOLEAN  Ok;

  B[0] = 0x00;
  B[1] = 0x69;                                 // recomecar
  Ok   = TtWrite (0x62, B, 2);
  gBS->Stall (35000);
  B[1] = 0x35;                                 // parar, para se poder ler o numero do chip
  Ok   = (BOOLEAN)(TtWrite (0x62, B, 2) && Ok);
  gBS->Stall (10000);
  B[0] = 0xFF;
  B[1] = 0x01;
  B[2] = 0xF6;
  Ok   = (BOOLEAN)(TtWrite (0x01, B, 3) && Ok);
  Ok   = (BOOLEAN)(TtRead (0x01, 0x4E, B, 6) && Ok);
  TtHex (L"Novatek, numero do chip:", B, 6);
  Page = ((B[0] == 0x0A) && (B[3] == 0x72) && (B[4] == 0x66)) ? 0x21C00 : 0x11E00;

  B[0] = 0x00;
  B[1] = 0x69;
  Ok   = (BOOLEAN)(TtWrite (0x62, B, 2) && Ok);
  gBS->Stall (35000);
  B[0] = 0xFF;
  B[1] = (UINT8)(Page >> 16);
  B[2] = (UINT8)(Page >> 8);
  Ok   = (BOOLEAN)(TtWrite (0x01, B, 3) && Ok);
  for (I = 0; I < 100; I++) {
    if (TtRead (0x01, 0x60, B, 1) && ((B[0] & 0xF0) == 0xA0)) {
      break;
    }

    gBS->Stall (10000);
  }

  Print (L"  Pagina %05x  estado %02x ao fim de %d ms  ordens %a\r\n", Page, B[0], I * 10, Ok ? "aceites" : "RECUSADAS");
  TtRead (0x01, 0x78, B, 15);
  TtHex (L"Info:", B, 15);
  Print (L"  Programa %d (%a)  ecra %d x %d  dedos %d\r\n", B[0], ((B[0] + B[1]) == 0xFF) ? "bom" : "ESTRANHO",
    (B[4] << 8) | B[5], (B[6] << 8) | B[7], B[9]);
  return (BOOLEAN)((B[0] + B[1]) == 0xFF);
}

STATIC VOID
TestTouch (VOID)
{
  STATIC CONST UINT32  Color[] = { 0xFFFFFFFF, 0xFFFF4040, 0xFF40FF40, 0xFF4080FF, 0xFFFFFF40 };
  UINT32               Old[4], Found, T, Took, Second, Left, I, X, Y, Down, Reads, Bad, Hits, Most;
  UINT32               MinX, MaxX, MinY, MaxY, LastX, LastY, Irq[2][2];
  UINT8                B[64];
  UINT8                *F;
  BOOLEAN              Good, Focal;

  Print (L"  TESTE DO TOQUE\r\n\r\n");
  Old[0] = MmioRead32 (TT_CTL (TT_SDA));
  Old[1] = MmioRead32 (TT_CTL (TT_SCL));
  Old[2] = MmioRead32 (TT_CTL (TT_RST));
  Old[3] = MmioRead32 (TT_CTL (TT_IRQ));
  Print (L"  GPIO: 14=%03x 15=%03x 66=%03x/%x 67=%03x/%x\r\n", Old[0], Old[1], Old[2], MmioRead32 (TT_IO (TT_RST)),
    Old[3], MmioRead32 (TT_IO (TT_IRQ)));
  TtLine (TT_SDA, TRUE);
  TtLine (TT_SCL, TRUE);
  MmioWrite32 (TT_IO (TT_SDA), 0);
  MmioWrite32 (TT_IO (TT_SCL), 0);
  MmioWrite32 (TT_CTL (TT_IRQ), 3);
  gBS->Stall (1000);
  Print (L"  Linhas livres: dados %d relogio %d (esperado 1 1)\r\n", TtHigh (TT_SDA), TtHigh (TT_SCL));

  // tirar o chip do reset
  MmioWrite32 (TT_IO (TT_RST), 2);
  MmioWrite32 (TT_CTL (TT_RST), 3 | (7 << 6) | TT_OE);
  gBS->Stall (100000);
  Found = TtScan ();
  if (Found == 0) {
    Print (L"  Sem resposta: carrego no reset do toque e tento outra vez\r\n");
    MmioWrite32 (TT_IO (TT_RST), 0);
    gBS->Stall (20000);
    MmioWrite32 (TT_IO (TT_RST), 2);
    gBS->Stall (300000);
    Found = TtScan ();
  }

  Good  = FALSE;
  Focal = FALSE;
  if ((Found & 3) != 0) {
    Good = TtNovatek ();
  } else if ((Found & 16) != 0) {
    Focal = TRUE;
    Good  = TtRead (0x38, 0xA3, B, 1);
    TtRead (0x38, 0xA6, B + 1, 1);
    TtHex (L"Focaltech, chip e versao:", B, 2);
  } else if ((Found & 4) != 0) {
    TtStart ();
    if (TtPut ((0x20 << 1) | 1)) {
      for (I = 0; I < 32; I++) {
        B[I] = TtGet ((BOOLEAN)(I == 31));
      }
    }

    TtStop ();
    TtHex (L"Synaptics:", B, 16);
    TtHex (L"          ", B + 16, 16);
  }

  if (!Good && ((Found & 3) == 0)) {
    Print (L"\r\n  RESULTADO: %a. O Windows arranca daqui a 20 segundos\r\n\r\n",
      (Found == 0) ? "O TOQUE NAO RESPONDE" : "E UM CHIP QUE AINDA NAO SEI LER");
    gBS->Stall (20000000);
    goto Done;
  }

  Print (L"\r\n  PASSA O DEDO NO ECRA, E TOCA NOS 4 CANTOS\r\n\r\n");
  MinX = MinY = 0xFFFF;
  MaxX = MaxY = LastX = LastY = Reads = Bad = Hits = Most = Took = 0;
  ZeroMem (Irq, sizeof (Irq));
  Second = TtNow ();
  Left   = TT_SECONDS;
  while (Left != 0) {
    // o nivel do aviso antes de ler
    I = TtHigh (TT_IRQ) ? 1 : 0;
    T = TtNow ();
    if (Focal) {
      Good = TtRead (0x38, 0x00, B, 63);
      Down = Good ? (B[2] & 0xF) : 0;
      F    = B + 3;
    } else {
      Good = TtRead (0x01, 0x00, B, 60);
      Down = Good ? 10 : 0;
      F    = B;
    }

    Took = TtNow () - T;
    Reads++;
    Bad += Good ? 0 : 1;
    if (Down > 10) {
      Down = 0;
    }

    T = 0;
    for ( ; Down != 0; Down--, F += 6) {
      if (Focal) {
        if ((F[0] >> 6) == 1) {
          continue;
        }

        X = ((F[0] & 0xF) << 8) | F[1];
        Y = ((F[2] & 0xF) << 8) | F[3];
      } else {
        if ((F[0] == 0xFF) || ((F[0] >> 3) < 1) || ((F[0] >> 3) > 10) || (((F[0] & 7) != 1) && ((F[0] & 7) != 2))) {
          continue;
        }

        X = (F[1] << 4) | (F[3] >> 4);
        Y = (F[2] << 4) | (F[3] & 0xF);
      }

      TtDot (X, Y, Color[T % ARRAY_SIZE (Color)]);
      T++;
      LastX = X;
      LastY = Y;
      MinX  = MIN (MinX, X);
      MaxX  = MAX (MaxX, X);
      MinY  = MIN (MinY, Y);
      MaxY  = MAX (MaxY, Y);
    }

    Irq[(T != 0) ? 1 : 0][I]++;
    Hits += (T != 0) ? 1 : 0;
    Most  = MAX (Most, T);
    if (TtNow () - Second >= 19200000) {
      Second += 19200000;
      Left--;
      Print (L"\r  Faltam %d s   x %d y %d   leituras com dedo %d      ", Left, LastX, LastY, Hits);
    }

    gBS->Stall (6000);
  }

  Print (L"\r\n\r\n  RESULTADO: %a\r\n", (Hits != 0) ? "O TOQUE FUNCIONA" : "O CHIP RESPONDE, MAS NAO VI DEDOS");
  Print (L"  leituras %d  falhadas %d  com dedo %d  dedos ao mesmo tempo %d\r\n", Reads, Bad, Hits, Most);
  Print (L"  x de %d a %d   y de %d a %d\r\n", (Hits != 0) ? MinX : 0, MaxX, (Hits != 0) ? MinY : 0, MaxY);
  Print (L"  aviso 67: sem dedo %d/%d  com dedo %d/%d   cada leitura %d us\r\n", Irq[0][0], Irq[0][1], Irq[1][0], Irq[1][1],
    (Took * 5) / 96);
  TtHex (L"ultimos dados:", B, 12);
  Print (L"\r\n  TIRA A FOTO. O Windows arranca daqui a 20 segundos\r\n\r\n");
  gBS->Stall (20000000);

Done:
  MmioWrite32 (TT_CTL (TT_SDA), Old[0]);
  MmioWrite32 (TT_CTL (TT_SCL), Old[1]);
  MmioWrite32 (TT_CTL (TT_IRQ), Old[3]);
}
// TOQUE-FIM

"""

def main():
    if len(sys.argv) > 2 or (len(sys.argv) == 2 and sys.argv[1] != 'fim'):
        sys.exit(__doc__)
    p = 'PlatinaPkg/Library/PlatinaBootLib/PlatinaBoot.c'
    s = open(p).read()
    s = re.sub(r'// TOQUE-INICIO\n.*?// TOQUE-FIM\n\n', '', s, flags=re.S)
    s = s.replace('  TestTouch ();\n', '')
    if len(sys.argv) == 1:
        head = 'VOID\nEFIAPI\nPlatformBootManagerAfterConsole'
        call = '  SdPrepare ();\n  Status = BootFromRamDisk ();'
        if s.count(head) != 1 or s.count(call) != 1:
            sys.exit('PlatinaBoot.c diferente do esperado')
        if '0x03900000' not in open('PlatinaPkg/Library/PlatinaLib/PlatinaMem.c').read():
            sys.exit('PlatinaMem.c diferente do esperado')
        s = s.replace(head, C + head).replace(call, '  TestTouch ();\n' + call)
    open(p, 'w').write(s)
    print('Teste do toque instalado' if len(sys.argv) == 1 else 'Teste do toque retirado')

main()
