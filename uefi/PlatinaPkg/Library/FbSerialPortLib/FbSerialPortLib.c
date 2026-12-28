/** @file
  "Porta serie" que escreve no framebuffer do platina.
  O cursor fica em RAM fora da zona visivel, partilhado entre SEC e DXE.
**/
#include <Base.h>
#include <Library/SerialPortLib.h>
#include "Font.h"

#define FB_BASE    0x9D400000U
#define FB_WIDTH   1080U
#define FB_HEIGHT  2280U
#define SCALE      2U
#define CELL_W     (8U * SCALE)
#define CELL_H     (16U * SCALE)
#define TOP        96U
#define COLS       (FB_WIDTH / CELL_W)
#define ROWS       ((FB_HEIGHT - TOP) / CELL_H)
#define STATE      ((volatile UINT32 *)0x9E000000U)   // magia, coluna, linha
#define MAGIC      0x4E4F4346U

STATIC VOID
FillRows (UINT32 Y, UINT32 Count)
{
  volatile UINT32  *P;
  UINT32           N;

  P = (volatile UINT32 *)(UINTN)FB_BASE + (Y * FB_WIDTH);
  for (N = Count * FB_WIDTH; N != 0; N--) {
    *P++ = 0xFF000000U;
  }
}

STATIC VOID
NewLine (VOID)
{
  STATE[1] = 0;
  STATE[2] = (STATE[2] + 1) % ROWS;   // sem scroll: volta ao topo
  FillRows (TOP + STATE[2] * CELL_H, CELL_H);
}

STATIC VOID
PutChar (UINT8 C)
{
  UINT32           X, Y, Px, Py;
  volatile UINT32  *Fb;

  if (C == '\r') {
    STATE[1] = 0;
    return;
  }

  if (C == '\n') {
    NewLine ();
    return;
  }

  if ((C < 0x20) || (C > 0x7E)) {
    C = '?';
  }

  if (STATE[1] >= COLS) {
    NewLine ();
  }

  X  = STATE[1] * CELL_W;
  Y  = TOP + STATE[2] * CELL_H;
  Fb = (volatile UINT32 *)(UINTN)FB_BASE;
  for (Py = 0; Py < CELL_H; Py++) {
    for (Px = 0; Px < CELL_W; Px++) {
      Fb[(Y + Py) * FB_WIDTH + X + Px] =
        (mFont[C - 0x20][Py / SCALE] & (0x80U >> (Px / SCALE))) ? 0xFFFFFFFFU : 0xFF000000U;
    }
  }

  STATE[1]++;
}

RETURN_STATUS
EFIAPI
SerialPortInitialize (VOID)
{
  if (STATE[0] != MAGIC) {
    FillRows (0, FB_HEIGHT);
    STATE[1] = 0;
    STATE[2] = 0;
    STATE[0] = MAGIC;
  }

  return RETURN_SUCCESS;
}

UINTN
EFIAPI
SerialPortWrite (IN UINT8 *Buffer, IN UINTN NumberOfBytes)
{
  UINTN  Index;

  for (Index = 0; Index < NumberOfBytes; Index++) {
    PutChar (Buffer[Index]);
  }

  return NumberOfBytes;
}

UINTN
EFIAPI
SerialPortRead (OUT UINT8 *Buffer, IN UINTN NumberOfBytes)
{
  return 0;
}

BOOLEAN
EFIAPI
SerialPortPoll (VOID)
{
  return FALSE;
}

RETURN_STATUS
EFIAPI
SerialPortSetControl (IN UINT32 Control)
{
  return RETURN_UNSUPPORTED;
}

RETURN_STATUS
EFIAPI
SerialPortGetControl (OUT UINT32 *Control)
{
  return RETURN_UNSUPPORTED;
}

RETURN_STATUS
EFIAPI
SerialPortSetAttributes (
  IN OUT UINT64              *BaudRate,
  IN OUT UINT32              *ReceiveFifoDepth,
  IN OUT UINT32              *Timeout,
  IN OUT EFI_PARITY_TYPE     *Parity,
  IN OUT UINT8               *DataBits,
  IN OUT EFI_STOP_BITS_TYPE  *StopBits
  )
{
  return RETURN_UNSUPPORTED;
}
