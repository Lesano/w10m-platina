/** @file
  Gestor de arranque minimo: liga o ecra e conta segundos.
**/
#include <Uefi.h>
#include <Guid/EventGroup.h>
#include <Protocol/RamDisk.h>
#include <Protocol/BlockIo.h>
#include <Protocol/SimpleFileSystem.h>
#include <Protocol/GraphicsOutput.h>
#include <Protocol/DevicePath.h>
#include <Library/ArmSmcLib.h>
#include <Library/BaseLib.h>
#include <Library/CacheMaintenanceLib.h>
#include <Library/BaseMemoryLib.h>
#include <Library/DebugLib.h>
#include <Library/DxeServicesTableLib.h>
#include <Library/DevicePathLib.h>
#include <Library/IoLib.h>
#include <Library/MemoryAllocationLib.h>
#include <Library/UefiBootManagerLib.h>
#include <Library/UefiBootServicesTableLib.h>
#include <Library/UefiLib.h>

VOID
EFIAPI
PlatformBootManagerBeforeConsole (
  VOID
  )
{
  EFI_STATUS  Status;
  EFI_HANDLE  *Handles;
  UINTN       Count;

  EfiEventGroupSignal (&gEfiEndOfDxeEventGroupGuid);

  Status = gBS->LocateHandleBuffer (ByProtocol, &gEfiGraphicsOutputProtocolGuid, NULL, &Count, &Handles);
  if (EFI_ERROR (Status)) {
    DEBUG ((DEBUG_ERROR, "Sem GOP: %r\n", Status));
    return;
  }

  EfiBootManagerUpdateConsoleVariable (ConOut, DevicePathFromHandle (Handles[0]), NULL);
  EfiBootManagerUpdateConsoleVariable (ErrOut, DevicePathFromHandle (Handles[0]), NULL);
  gBS->ConnectController (Handles[0], NULL, NULL, TRUE);
  FreePool (Handles);
}

#define DISK_BASE  0xA0000000ULL   // o shim copia o ramdisk para aqui
#define DISK_SIZE  0x03000000ULL

#pragma pack(1)
typedef struct {
  VENDOR_DEVICE_PATH            Vendor;
  EFI_DEVICE_PATH_PROTOCOL      End;
} DISK_PATH;
#pragma pack()

STATIC DISK_PATH           mDiskPath;
STATIC EFI_BLOCK_IO_MEDIA  mMedia;

STATIC
EFI_STATUS
EFIAPI
DiskReset (IN EFI_BLOCK_IO_PROTOCOL *This, IN BOOLEAN Extended)
{
  return EFI_SUCCESS;
}

STATIC
EFI_STATUS
DiskRange (UINT32 MediaId, EFI_LBA Lba, UINTN Size, VOID *Buffer)
{
  if (MediaId != mMedia.MediaId) {
    return EFI_MEDIA_CHANGED;
  }

  if (Buffer == NULL) {
    return EFI_INVALID_PARAMETER;
  }

  if ((Size & 511) != 0) {
    return EFI_BAD_BUFFER_SIZE;
  }

  if ((Lba > mMedia.LastBlock) || ((Size >> 9) > mMedia.LastBlock + 1 - Lba)) {
    return EFI_INVALID_PARAMETER;
  }

  return EFI_SUCCESS;
}

STATIC
EFI_STATUS
EFIAPI
DiskRead (IN EFI_BLOCK_IO_PROTOCOL *This, IN UINT32 MediaId, IN EFI_LBA Lba, IN UINTN Size, OUT VOID *Buffer)
{
  EFI_STATUS  Status;

  Status = DiskRange (MediaId, Lba, Size, Buffer);
  if (!EFI_ERROR (Status)) {
    CopyMem (Buffer, (VOID *)(UINTN)(DISK_BASE + MultU64x32 (Lba, 512)), Size);
  }

  return Status;
}

STATIC
EFI_STATUS
EFIAPI
DiskWrite (IN EFI_BLOCK_IO_PROTOCOL *This, IN UINT32 MediaId, IN EFI_LBA Lba, IN UINTN Size, IN VOID *Buffer)
{
  EFI_STATUS  Status;

  Status = DiskRange (MediaId, Lba, Size, Buffer);
  if (!EFI_ERROR (Status)) {
    CopyMem ((VOID *)(UINTN)(DISK_BASE + MultU64x32 (Lba, 512)), Buffer, Size);
  }

  return Status;
}

STATIC
EFI_STATUS
EFIAPI
DiskFlush (IN EFI_BLOCK_IO_PROTOCOL *This)
{
  return EFI_SUCCESS;
}

STATIC EFI_BLOCK_IO_PROTOCOL  mBlockIo = {
  EFI_BLOCK_IO_PROTOCOL_REVISION, &mMedia, DiskReset, DiskRead, DiskWrite, DiskFlush
};

STATIC
EFI_STATUS
InstallDisk (
  EFI_HANDLE  *Handle
  )
{
  mMedia.MediaId                = 1;
  mMedia.MediaPresent           = TRUE;
  mMedia.BlockSize              = 512;
  mMedia.LastBlock              = (DISK_SIZE >> 9) - 1;

  mDiskPath.Vendor.Header.Type      = HARDWARE_DEVICE_PATH;
  mDiskPath.Vendor.Header.SubType   = HW_VENDOR_DP;
  mDiskPath.Vendor.Header.Length[0] = sizeof (VENDOR_DEVICE_PATH);
  CopyGuid (&mDiskPath.Vendor.Guid, &gEfiVirtualDiskGuid);
  SetDevicePathEndNode (&mDiskPath.End);

  *Handle = NULL;
  return gBS->InstallMultipleProtocolInterfaces (
                Handle,
                &gEfiBlockIoProtocolGuid,
                &mBlockIo,
                &gEfiDevicePathProtocolGuid,
                &mDiskPath,
                NULL
                );
}

STATIC EFI_STATUS SdDisk (EFI_HANDLE *Handle);

STATIC
EFI_STATUS
BootFromRamDisk (
  VOID
  )
{
  EFI_STATUS                Status;
  EFI_HANDLE                *Handles;
  UINTN                     Count;
  UINTN                     Index;
  EFI_DEVICE_PATH_PROTOCOL  *FilePath;
  EFI_HANDLE                Handle;
  EFI_HANDLE                Image;

  if (CompareMem ((VOID *)(UINTN)(DISK_BASE + 512), "EFI PART", 8) != 0) {
    Print (L"  Disco nao encontrado (initrd em %08x)\r\n", *(volatile UINT32 *)(UINTN)0x9E000010);
    return EFI_NOT_FOUND;
  }

  // mais RAM para o winload (0xA0000000..0xA2000000 fica para o disco)
  Status = gDS->AddMemorySpace (EfiGcdMemoryTypeSystemMemory, 0x95400000, 0x08000000, EFI_MEMORY_WB);
  Print (L"  Mais 128 MB: %r\r\n", Status);
  Status = gDS->AddMemorySpace (EfiGcdMemoryTypeSystemMemory, 0xA3000000, 0x0D000000, EFI_MEMORY_WB);
  Print (L"  Mais 208 MB: %r\r\n", Status);
  Status = gDS->AddMemorySpace (EfiGcdMemoryTypeSystemMemory, 0xB0400000, 0x2FC00000, EFI_MEMORY_WB);
  Print (L"  Mais 764 MB: %r\r\n", Status);

  Status = SdDisk (&Handle);
  if (EFI_ERROR (Status)) {
    Status = InstallDisk (&Handle);
  }
  Print (L"  Criar o disco: %r\r\n", Status);
  if (EFI_ERROR (Status)) {
    return Status;
  }

  gBS->ConnectController (Handle, NULL, NULL, TRUE);

  Status = gBS->LocateHandleBuffer (ByProtocol, &gEfiSimpleFileSystemProtocolGuid, NULL, &Count, &Handles);
  Print (L"  Particoes FAT: %r\r\n", Status);
  if (EFI_ERROR (Status)) {
    return Status;
  }

  Status = EFI_NOT_FOUND;
  for (Index = 0; Index < Count; Index++) {
    FilePath = FileDevicePath (Handles[Index], L"\\EFI\\boot\\bootarm.efi");
    Status   = gBS->LoadImage (TRUE, gImageHandle, FilePath, NULL, 0, &Image);
    if (!EFI_ERROR (Status)) {
      break;
    }
  }

  FreePool (Handles);
  Print (L"  Carregar bootarm.efi: %r\r\n", Status);
  if (EFI_ERROR (Status)) {
    return Status;
  }

  Print (L"  A arrancar em 3 segundos...\r\n");
  gBS->Stall (3000000);
  return gBS->StartImage (Image, NULL, NULL);
}


// PONTO-INICIO
#define RD16(a)       (*(volatile UINT16 *)(UINTN)(a))
#define RD32(a)       (*(volatile UINT32 *)(UINTN)(a))
#define MAX_HITS      8

// codigo Thumb independente da posicao: +0x20 bugcheck, +0x40 marca
STATIC CONST UINT32  mLive[] = {
  0x2C977B6F, 0x73CF73E7, 0x79CF5BC9, 0x724979EF, 0x7BCF7BEF, 0x6BAE7BED, 0x6B6E7927, 0x79E479E7,
  0xE92DB673, 0x4669500F, 0x002CF2AF, 0xF86EF000, 0xE7FDBF30, 0x00000000, 0x00000000, 0x00000000,
  0xF3EFB510, 0xB6738400, 0x4601460A, 0x0050F2AF, 0xF808F000, 0x8100F384, 0xBF00BD10, 0x00000000,
  0x4B424153, 0xBF00E000, 0x0F10EE11, 0xD54800C0, 0xAF03B5F0, 0xBD04F84D, 0x2000B082, 0x26002500,
  0x1F12EE1A, 0xF200FA21, 0xD5050792, 0xD033280A, 0x35103002, 0xE7F53604, 0xFBFEF000, 0x4604B360,
  0xF0054818, 0x22020140, 0xF0069001, 0x4408000C, 0x43084915, 0x90004669, 0xF0004620, 0x05A0FC17,
  0x1240F8D0, 0x020FF011, 0xF8C0D00F, 0xF0112248, 0xBF180203, 0xF0112201, 0xBF180F0C, 0xF3BF3204,
  0xF8C08F4F, 0xF3BF224C, 0x46698F4F, 0x22024620, 0x8F4FF3BF, 0xFBFAF000, 0xF85DB002, 0xE8BDBB04,
  0x477040F0, 0x9E002093, 0x0C084093, 0x466FB580, 0xF8D1B0A8, 0x4682801C, 0x460D680B, 0x220B6848,
  0x4CBE6889, 0x0013E88D, 0x21094650, 0xF980F000, 0x220C68EB, 0x696969A8, 0x0013E88D, 0x210A4650,
  0xF976F000, 0x0420F105, 0x7088EA5F, 0xD1179503, 0xF0004640, 0xB998F9E9, 0x0084F108, 0xF9E4F000,
  0xF8D8B970, 0x220D3080, 0x0078F8D8, 0x1074F8D8, 0x0100E9CD, 0x48A9210B, 0x46509002, 0xF958F000,
  0xF10D2000, 0x21000B7C, 0xD0032909, 0x0021F84B, 0xE7F93101, 0xF04F48A4, 0x26000800, 0x46812500,
  0x2F96EBB8, 0x2D09D116, 0x0520D214, 0x2E00BF18, 0x4620D103, 0xF9B8F000, 0x6820B960, 0x4601464A,
  0x0157F36F, 0xBF044549, 0x0025F84B, 0x34043501, 0xE7E53601, 0x4D922400, 0x2C242600, 0xEB0BD010,
  0xF85B0004, 0xE9D03004, 0x220E0101, 0x0023E88D, 0x010CF046, 0xF0004650, 0x340CF91B, 0xE7EC3601,
  0x6082F44F, 0xE9CD2200, 0xA804A004, 0x9B032163, 0x92062A57, 0x4402D804, 0x9A067311, 0xE7F73201,
  0x90062000, 0xF0206818, 0x28EF5080, 0x6859D103, 0xF000A804, 0xEE1DF987, 0xF0200F70, 0xF100003F,
  0x46200474, 0xF970F000, 0xD13F2800, 0xB000F8D4, 0x4620AC04, 0xF0004659, 0x4970F975, 0xF0004620,
  0xF50BF9A5, 0x462875A0, 0xF95EF000, 0x6828B998, 0x0410F100, 0xF0004620, 0xB960FA43, 0xF1046824,
  0xF0000044, 0xB930FA3D, 0x6C206C61, 0x024EF3C0, 0xF000A804, 0xEE1DFA3F, 0xF10AAF50, 0x95030808,
  0xF0004640, 0xB198FA2D, 0xF0004640, 0xB968FA29, 0x7420F50B, 0xF0004620, 0xB938F937, 0x68009803,
  0x050CF100, 0xF0004628, 0xB318FA1B, 0xE7FDBF30, 0x5004F8DA, 0x79FCF640, 0x0008F8DA, 0xF0204C51,
  0x42AE0603, 0x0530D2E0, 0x6830D00B, 0xD10F42A0, 0x0050F106, 0xFA04F000, 0x69F0B950, 0xD1072801,
  0x4630E032, 0xF9FCF000, 0xD0EE2800, 0x0609EA46, 0xE7E63604, 0xF6406828, 0x682578FC, 0x6004F8DA,
  0x090CF100, 0x0008F8DA, 0x0403F020, 0xD2CD42B4, 0xD0100520, 0xF1B56820, 0xD3134F40, 0xD11142A8,
  0x0018F104, 0xF9DCF000, 0x68A0B960, 0x6920B950, 0xD8072803, 0x4620E01D, 0xF9D2F000, 0xD0E92800,
  0x0408EA44, 0xE7E13404, 0x25002420, 0x0910F10D, 0xF63F2C50, 0x5930AF99, 0x1930B148, 0xEBB56841,
  0xD1043F11, 0x68425931, 0xF0004648, 0x3408F9C3, 0x68E1E7EE, 0x0810F10D, 0x46404D24, 0x447D2208,
  0x980647A8, 0x30014649, 0x68E09006, 0x0201F020, 0xF0004640, 0x6961F9FB, 0x22014640, 0x980647A8,
  0x30012208, 0x46409006, 0x47A869A1, 0x46404913, 0xF8ECF000, 0x74D8F5A4, 0x05B5F640, 0xD21742B4,
  0x42A89805, 0x0520D814, 0x4620D103, 0xF988F000, 0x6822B970, 0x46494640, 0xFA15F000, 0x28479806,
  0x4640D304, 0x417FF04F, 0xF8D0F000, 0xE7E53404, 0xF04FA804, 0xF000417F, 0xE757F8C9, 0xFFA00000,
  0xFF602000, 0xAABBCCDE, 0x81000001, 0x000003E3, 0xAF03B5F0, 0x0F00E92D, 0x461CB0A5, 0x460E4693,
  0xF0004681, 0x2800FA29, 0x4682D065, 0xF44F4834, 0x94013107, 0xAA02693C, 0x0601FB06, 0x46302193,
  0x000BF361, 0x29232100, 0xF842D005, 0xF5000021, 0x31015080, 0xA902E7F7, 0x22234650, 0xFA36F000,
  0x6070F406, 0x568AEA40, 0x46312000, 0xD00B281E, 0xF5B22200, 0xD0037F1B, 0x4022F841, 0xE7F83201,
  0x5187F501, 0xE7F13001, 0x46492001, 0x46309000, 0x22004C1C, 0xF04F465B, 0x447C0800, 0x9B0147A0,
  0x46302508, 0x22024649, 0x47A09500, 0x463068BB, 0x220B4649, 0x47A09500, 0x463068FB, 0x22144649,
  0x47A09500, 0x0F1EF1B8, 0x2000D00E, 0xF5B04631, 0xD2047F20, 0x1F3EEE07, 0x31203008, 0xF506E7F7,
  0xF1085687, 0xE7ED0801, 0x8F4FF3BF, 0x4650A902, 0xF0002223, 0xB025F9EB, 0x0F00E8BD, 0xBF00BDF0,
  0x9D624700, 0x00000465, 0x3FFFF1B0, 0x2001BFC4, 0xEE074770, 0xF3BF0F18, 0xEE178F6F, 0xF0000F14,
  0x47700001, 0xAF03B5F0, 0x8D04F84D, 0x76B6F501, 0x46304604, 0xF7FF4688, 0xBB20FFE7, 0x7020F508,
  0xFFE2F7FF, 0x2500B9F8, 0x4620E003, 0xFA1BF000, 0x2D0F3501, 0x5D71BF1C, 0xD1F62900, 0x220468A0,
  0x60A03001, 0xF8D84620, 0xF00010B0, 0x68A0F8FB, 0x30012208, 0x462060A0, 0x1280F8D8, 0xF8F2F000,
  0x300268A0, 0xF85D60A0, 0xBDF08B04, 0xAF03B5F0, 0x0F00E92D, 0x468AB097, 0xF0004683, 0x4680F96D,
  0x0101E9DB, 0xF1002200, 0xE9CB0312, 0x22633201, 0xD8042957, 0x0301EB0B, 0x731A3101, 0xF1B8E7F8,
  0xF0000F00, 0xF44F8084, 0xAA015187, 0xF501FB00, 0x70FFF640, 0xEA254940, 0x44080000, 0x29162100,
  0xF842D005, 0xF5000021, 0x31015080, 0xA901E7F7, 0x22164640, 0xF96AF000, 0x607EF405, 0xEA402200,
  0xF04F5C88, 0xF04F0E03, 0xF10C090C, 0x2A120130, 0xB2D0D03D, 0xF3FEFBB0, 0x0343EB03, 0x23001AC0,
  0xF5B3300E, 0xD02E6F84, 0xD80E2A0E, 0xFBB5B29D, 0xEB06F6F9, 0xEBA30546, 0xB2AC0585, 0xBF9E2C08,
  0x0406EB0B, 0x2E247B26, 0x4655D904, 0x5023F841, 0xE7E63301, 0xD8042E0F, 0x4000F8DB, 0x6016F834,
  0x4C1EE005, 0xEB04447C, 0xF8340446, 0xB2EC6C20, 0xF4FEFBB4, 0x1B044414, 0xF404FA26, 0xD0E407E4,
  0x35FFF04F, 0xF501E7E2, 0x32015187, 0x2000E7BF, 0xD00D2812, 0x46622100, 0x6F87F5B1, 0xEE07D204,
  0x31082F3E, 0xE7F73220, 0x5C87F50C, 0xE7EF3001, 0x8F4FF3BF, 0x4640A901, 0xF0002216, 0x200CF907,
  0x28642163, 0xF80BD003, 0x30011000, 0xB017E7F9, 0x0F00E8BD, 0xBF00BDF0, 0x9D400093, 0x00000354,
  0x0F18EE07, 0x8F6FF3BF, 0x0F14EE17, 0x0001F000, 0xBF004770, 0xAF03B5F0, 0x0B00E92D, 0x48184606,
  0xF04F460C, 0x46150863, 0x7F84F5B2, 0xBF284681, 0x7584F44F, 0x2000B30D, 0x60B02857, 0x4430D805,
  0x800CF880, 0x300168B0, 0x2000E7F6, 0x285760B0, 0xB16DD80E, 0xF7FF4620, 0xB108FFD3, 0xE0032501,
  0x46308821, 0xF91FF000, 0x340268B0, 0xE7EE3D01, 0x46494630, 0xFF1AF7FF, 0xE8BDE7DC, 0xBDF00B00,
  0xFF602000, 0xAF02B5B0, 0x0303F06F, 0x0382EB03, 0x6884B15A, 0x1C653A01, 0x60854404, 0xF503FA21,
  0xF0053B04, 0x7325050F, 0xBDB0E7F2, 0xAF03B5F0, 0x0700E92D, 0x468A4691, 0x24C94680, 0x3C01460E,
  0x4630D024, 0xFF9CF7FF, 0x6836BB00, 0xD01D4556, 0xF7FF4630, 0xB9C8FF95, 0x0030F106, 0xFF90F7FF,
  0x69B0B9A0, 0x0500EBA9, 0x42856A30, 0x6B34D2E7, 0xF7FF4620, 0xB160FF85, 0x46294640, 0xF7FF2206,
  0xF8D8FFC1, 0x30010008, 0x0008F8C8, 0x0700E8BD, 0x2600BDF0, 0xD0EF2E08, 0x1016F834, 0xF0004640,
  0x3601F8C2, 0xB5F0E7F6, 0xE92DAF03, 0x46050B00, 0xD01107D0, 0x46141E56, 0x3F80F5B6, 0x2E00D30C,
  0xF1A4D40A, 0x46880905, 0xF7FF4648, 0xB918FF59, 0xF7FF4630, 0xB110FF55, 0x0B00E8BD, 0xF834BDF0,
  0xF0200C03, 0xF5B10178, 0xD1074F8F, 0x46414628, 0xE8BD4632, 0xE8BD0B00, 0xE79740F0, 0x4050F400,
  0x4F50F5B0, 0xF8B9D1E8, 0xF4000000, 0xF5B04078, 0xD1E14F70, 0xBF00E7EA, 0xAF02B5D0, 0xEE074811,
  0xF3BF0F38, 0xEE178F6F, 0x07C00F14, 0x4A0ED118, 0x7000F44F, 0x6312F240, 0xF5B04679, 0xD00D7F40,
  0x6F80F5B0, 0xEBB0D00C, 0xD0075F91, 0x5F97EBB0, 0xF852D004, 0x401C4020, 0xD0022C12, 0xE7EC3001,
  0xBDD02000, 0xC0300800, 0xC0300000, 0xAF02B5B0, 0x4340F04F, 0x3000EB03, 0x6803B14A, 0x680C4605,
  0xC5103A01, 0xEE07C108, 0x46280F3A, 0x2000E7F4, 0x8F4FF3BF, 0x0F17EE08, 0x8F4FF3BF, 0x8F6FF3BF,
  0xB5F0BDB0, 0xE92DAF03, 0xEB020700, 0xF8D70282, 0xF04FE008, 0xEB000A05, 0xF04F1002, 0xF50039FF,
  0xF1BE5C08, 0xD02B0F00, 0x0E01F1AE, 0x0800F04F, 0x008EEA4F, 0xFA234662, 0xF000F000, 0xF831000F,
  0xF1B86010, 0xD0180F19, 0xF0FAFBB8, 0xEBA02500, 0x300E0080, 0xD00B2D0F, 0xFBB4B2EC, 0x1B04F4FA,
  0xF404FA26, 0xBF1807E4, 0x9025F842, 0xE7F13501, 0x5287F502, 0x0801F108, 0xF10CE7E3, 0xE7D00C50,
  0x0700E8BD, 0xF1A1BDF0, 0x2A1A0241, 0xF041BF38, 0xF1A10120, 0x2A0A0230, 0xF1A1D30A, 0x2A190261,
  0xF1A1D802, 0xE0030257, 0x292E2263, 0x2224BF08, 0x1C4B6881, 0x44086083, 0x47707302, 0x5BED796F,
  0x126F7497, 0x49275BAD, 0x6B6D5FED, 0x7BE42B6A, 0x6BAD7B79, 0x7492388E, 0x5B6A5B6F, 0x5AAD5BFD,
  0x72A75A92, 0x00000002,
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

  // CI-INICIO
  // SepInitializeCodeIntegrity: passar 0 ao CiInitialize (drivers sem assinatura)
  Site = Kernel + 0x405C14;
  if ((Translate (Table, Site + Delta) == Site) && (RD32 (Site) == 0x46284632) && (RD32 (Site + 4) == 0xFED8F4C8)) {
    RD16 (Site + 2) = 0x2000;
    Flush (Site, 4);
    DEBUG ((DEBUG_ERROR, "drivers sem assinatura: sim\n"));
  } else {
    DEBUG ((DEBUG_ERROR, "drivers sem assinatura: NAO, kernel diferente\n"));
  }

  // CI-FIM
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
  Need = sizeof (mLive) + 1 * 24;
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

STATIC VOID EFIAPI
OnExitBs (EFI_EVENT Event, VOID *Context)
{
  volatile UINT32  *Fb = (volatile UINT32 *)(UINTN)0x9D400000;
  UINTN            Pass, I;


  Ponto ();
  for (Pass = 0; Pass < 1; Pass++) {
    for (I = 1080 * 0; I < 1080 * 2280; I++) {
      Fb[I] = 0xFF000000;
    }
  }
}

// CARTAO-INICIO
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

VOID
EFIAPI
PlatformBootManagerAfterConsole (
  VOID
  )
{
  EFI_STATUS  Status;
  EFI_EVENT   Timer;
  UINTN       Index;
  UINTN       Seconds;

  gST->ConOut->ClearScreen (gST->ConOut);
  Print (L"\r\n\r\n\r\n\r\n  UEFI ARM32 no Xiaomi Mi 8 Lite\r\n\r\n");
  gBS->SetWatchdogTimer (0, 0, 0, NULL);
  {
    EFI_EVENT  Ev;

    gBS->CreateEvent (EVT_SIGNAL_EXIT_BOOT_SERVICES, TPL_NOTIFY, OnExitBs, NULL, &Ev);
  }

  SdPrepare ();
  Status = BootFromRamDisk ();
  Print (L"\r\n  Resultado: %r\r\n\r\n", Status);

  Status = gBS->CreateEvent (EVT_TIMER, TPL_CALLBACK, NULL, NULL, &Timer);
  if (!EFI_ERROR (Status)) {
    Status = gBS->SetTimer (Timer, TimerPeriodic, 10000000);
  }

  if (EFI_ERROR (Status)) {
    Print (L"  Erro no temporizador: %r\r\n", Status);
    CpuDeadLoop ();
  }

  for (Seconds = 0; ; Seconds++) {
    Print (L"\r  Segundos: %d   ", Seconds);
    gBS->WaitForEvent (1, &Timer, &Index);
  }
}

VOID
EFIAPI
PlatformBootManagerWaitCallback (
  UINT16  TimeoutRemain
  )
{
}

VOID
EFIAPI
PlatformBootManagerUnableToBoot (
  VOID
  )
{
}
