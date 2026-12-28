/** @file
  GOP minimo sobre o framebuffer que o ABL deixa ligado.
**/
#include <Uefi.h>
#include <Protocol/GraphicsOutput.h>
#include <Protocol/DevicePath.h>
#include <Library/BaseMemoryLib.h>
#include <Library/DebugLib.h>
#include <Library/FrameBufferBltLib.h>
#include <Library/MemoryAllocationLib.h>
#include <Library/UefiBootServicesTableLib.h>

#define FB_BASE    0x9D487000U
#define FB_WIDTH   1080U
#define FB_HEIGHT  1920U

typedef struct {
  VENDOR_DEVICE_PATH          Vendor;
  EFI_DEVICE_PATH_PROTOCOL    End;
} FB_DEVICE_PATH;

STATIC FB_DEVICE_PATH  mPath = {
  {
    { HARDWARE_DEVICE_PATH, HW_VENDOR_DP, { sizeof (VENDOR_DEVICE_PATH), 0 } },
    { 0x5c2b7a10, 0x9d44, 0x4c1e, { 0x8a, 0x21, 0x70, 0x6c, 0x61, 0x74, 0x66, 0x62 } }
  },
  { END_DEVICE_PATH_TYPE, END_ENTIRE_DEVICE_PATH_SUBTYPE, { sizeof (EFI_DEVICE_PATH_PROTOCOL), 0 } }
};

STATIC EFI_GRAPHICS_OUTPUT_MODE_INFORMATION  mInfo = {
  0, FB_WIDTH, FB_HEIGHT, PixelBlueGreenRedReserved8BitPerColor, { 0, 0, 0, 0 }, FB_WIDTH
};

STATIC EFI_GRAPHICS_OUTPUT_PROTOCOL_MODE  mMode = {
  1, 0, &mInfo, sizeof (mInfo), FB_BASE, FB_WIDTH * FB_HEIGHT * 4
};

STATIC FRAME_BUFFER_CONFIGURE  *mConfig;

STATIC
EFI_STATUS
EFIAPI
QueryMode (
  IN  EFI_GRAPHICS_OUTPUT_PROTOCOL          *This,
  IN  UINT32                                ModeNumber,
  OUT UINTN                                 *SizeOfInfo,
  OUT EFI_GRAPHICS_OUTPUT_MODE_INFORMATION  **Info
  )
{
  if ((ModeNumber != 0) || (SizeOfInfo == NULL) || (Info == NULL)) {
    return EFI_INVALID_PARAMETER;
  }

  *Info = AllocateCopyPool (sizeof (mInfo), &mInfo);
  if (*Info == NULL) {
    return EFI_OUT_OF_RESOURCES;
  }

  *SizeOfInfo = sizeof (mInfo);
  return EFI_SUCCESS;
}

STATIC
EFI_STATUS
EFIAPI
SetMode (
  IN EFI_GRAPHICS_OUTPUT_PROTOCOL  *This,
  IN UINT32                        ModeNumber
  )
{
  EFI_GRAPHICS_OUTPUT_BLT_PIXEL  Black = { 0, 0, 0, 0 };

  if (ModeNumber != 0) {
    return EFI_UNSUPPORTED;
  }

  FrameBufferBlt (mConfig, &Black, EfiBltVideoFill, 0, 0, 0, 0, FB_WIDTH, FB_HEIGHT, 0);
  return EFI_SUCCESS;
}

STATIC
EFI_STATUS
EFIAPI
Blt (
  IN EFI_GRAPHICS_OUTPUT_PROTOCOL       *This,
  IN EFI_GRAPHICS_OUTPUT_BLT_PIXEL      *BltBuffer OPTIONAL,
  IN EFI_GRAPHICS_OUTPUT_BLT_OPERATION  BltOperation,
  IN UINTN                              SourceX,
  IN UINTN                              SourceY,
  IN UINTN                              DestinationX,
  IN UINTN                              DestinationY,
  IN UINTN                              Width,
  IN UINTN                              Height,
  IN UINTN                              Delta OPTIONAL
  )
{
  return FrameBufferBlt (mConfig, BltBuffer, BltOperation, SourceX, SourceY, DestinationX, DestinationY, Width, Height, Delta);
}

STATIC EFI_GRAPHICS_OUTPUT_PROTOCOL  mGop = { QueryMode, SetMode, Blt, &mMode };

EFI_STATUS
EFIAPI
FbGopEntry (
  IN EFI_HANDLE        ImageHandle,
  IN EFI_SYSTEM_TABLE  *SystemTable
  )
{
  UINTN          Size;
  RETURN_STATUS  Status;
  EFI_HANDLE     Handle;

  Size    = 0;
  mConfig = NULL;
  Status  = FrameBufferBltConfigure ((VOID *)(UINTN)FB_BASE, &mInfo, mConfig, &Size);
  ASSERT (Status == RETURN_BUFFER_TOO_SMALL);
  mConfig = AllocatePool (Size);
  if (mConfig == NULL) {
    return EFI_OUT_OF_RESOURCES;
  }

  Status = FrameBufferBltConfigure ((VOID *)(UINTN)FB_BASE, &mInfo, mConfig, &Size);
  ASSERT (Status == RETURN_SUCCESS);

  Handle = NULL;
  return gBS->InstallMultipleProtocolInterfaces (
                &Handle,
                &gEfiGraphicsOutputProtocolGuid,
                &mGop,
                &gEfiDevicePathProtocolGuid,
                &mPath,
                NULL
                );
}
