/** @file
  Tabelas ACPI minimas para o SDM660: FADT, MADT (GICv3), GTDT e uma DSDT vazia.
**/
#include <Uefi.h>
#include <IndustryStandard/Acpi.h>
#include <Protocol/AcpiTable.h>
#include <Library/BaseLib.h>
#include <Library/BaseMemoryLib.h>
#include <Library/DebugLib.h>
#include <Library/IoLib.h>
#include <Library/UefiBootServicesTableLib.h>

#pragma pack(1)
typedef struct {
  UINT8     Type, Length;
  UINT16    Reserved;
  UINT32    CpuInterface, Uid, Flags, ParkingVersion, PerfGsiv;
  UINT64    Parked, Base, Gicv, Gich;
  UINT32    VgicGsiv;
  UINT64    GicrBase, Mpidr;
  UINT8     Efficiency, Reserved2[3];
} GICC;

typedef struct {
  UINT8     Type, Length;
  UINT16    Reserved;
  UINT32    Id;
  UINT64    Base;
  UINT32    VectorBase;
  UINT8     Version, Reserved2[3];
} GICD;

typedef struct {
  UINT8     Type, Length;
  UINT16    Reserved;
  UINT64    Base;
  UINT32    Size;
} GICR;

typedef struct {
  EFI_ACPI_DESCRIPTION_HEADER    Header;
  UINT32                         LocalApic, Flags;
  GICC                           Cpu[1];
  GICD                           Dist;
  GICR                           Redist;
} MADT;

typedef struct {
  EFI_ACPI_DESCRIPTION_HEADER    Header;
  UINT64                         CntControlBase;
  UINT32                         Reserved;
  UINT32                         Timer[8];       // (gsiv, flags) x 4
  UINT64                         CntReadBase;
  UINT32                         PlatformCount, PlatformOffset;
} GTDT;
#pragma pack()

STATIC UINT32 mFadtWords[69];                  // 276 bytes, alinhados
#define mFadt  ((UINT8 *)mFadtWords)
STATIC MADT   mMadt;
STATIC GTDT   mGtdt;
// DSDT-INICIO
#pragma pack(1)
STATIC struct {
  EFI_ACPI_DESCRIPTION_HEADER  Header;
  UINT8                        Aml[215];
} mDsdt = {
  { 0 }, {
    0x10, 0x46, 0x0D, 0x5F, 0x53, 0x42, 0x5F, 0x5B, 0x82, 0x41, 0x05, 0x53,
    0x44, 0x43, 0x32, 0x08, 0x5F, 0x48, 0x49, 0x44, 0x0C, 0x41, 0xD0, 0x0D,
    0x40, 0x08, 0x5F, 0x55, 0x49, 0x44, 0x0A, 0x02, 0x08, 0x5F, 0x43, 0x43,
    0x41, 0x00, 0x08, 0x5F, 0x43, 0x52, 0x53, 0x11, 0x1A, 0x0A, 0x17, 0x86,
    0x09, 0x00, 0x01, 0x00, 0x40, 0x08, 0x0C, 0x00, 0x10, 0x00, 0x00, 0x89,
    0x06, 0x00, 0x01, 0x01, 0x9D, 0x00, 0x00, 0x00, 0x79, 0x00, 0x5B, 0x82,
    0x12, 0x43, 0x41, 0x52, 0x44, 0x08, 0x5F, 0x41, 0x44, 0x52, 0x0A, 0x08,
    0x08, 0x5F, 0x52, 0x4D, 0x56, 0x00, 0x5B, 0x82, 0x1A, 0x54, 0x43, 0x48,
    0x50, 0x08, 0x5F, 0x48, 0x49, 0x44, 0x0D, 0x50, 0x4C, 0x41, 0x54, 0x30,
    0x30, 0x30, 0x31, 0x00, 0x08, 0x5F, 0x55, 0x49, 0x44, 0x00, 0x5B, 0x82,
    0x4F, 0x05, 0x55, 0x53, 0x42, 0x30, 0x08, 0x5F, 0x48, 0x49, 0x44, 0x0D,
    0x51, 0x43, 0x4F, 0x4D, 0x32, 0x34, 0x38, 0x34, 0x00, 0x08, 0x5F, 0x55,
    0x49, 0x44, 0x00, 0x08, 0x5F, 0x43, 0x43, 0x41, 0x00, 0x08, 0x5F, 0x43,
    0x52, 0x53, 0x11, 0x38, 0x0A, 0x35, 0x86, 0x09, 0x00, 0x01, 0x00, 0x00,
    0x80, 0x0A, 0x00, 0xC1, 0x0F, 0x00, 0x86, 0x09, 0x00, 0x01, 0x00, 0x60,
    0x01, 0x0C, 0x00, 0x04, 0x00, 0x00, 0x89, 0x06, 0x00, 0x01, 0x01, 0xA3,
    0x00, 0x00, 0x00, 0x89, 0x06, 0x00, 0x01, 0x01, 0xD4, 0x00, 0x00, 0x00,
    0x89, 0x06, 0x00, 0x03, 0x01, 0x7B, 0x01, 0x00, 0x00, 0x79, 0x00,
  }
};
#pragma pack()
// DSDT-FIM

STATIC
VOID
Header (EFI_ACPI_DESCRIPTION_HEADER *H, UINT32 Signature, UINT32 Length, UINT8 Revision)
{
  H->Signature  = Signature;
  H->Length     = Length;
  H->Revision   = Revision;
  CopyMem (H->OemId, "LESANO", 6);
  H->OemTableId      = SIGNATURE_64 ('P', 'L', 'A', 'T', 'I', 'N', 'A', ' ');
  H->OemRevision     = 1;
  H->CreatorId       = SIGNATURE_32 ('P', 'L', 'A', 'T');
  H->CreatorRevision = 1;
}

STATIC
UINT32
ReadMpidr (VOID)
{
  UINT32  Value;

  __asm__ volatile ("mrc p15, 0, %0, c0, c0, 5" : "=r" (Value));
  return Value;
}

EFI_STATUS
EFIAPI
PlatinaAcpiEntry (
  IN EFI_HANDLE        ImageHandle,
  IN EFI_SYSTEM_TABLE  *SystemTable
  )
{
  EFI_ACPI_TABLE_PROTOCOL  *Acpi;
  EFI_STATUS               Status;
  UINTN                    Key;
  UINTN                    Index;
  UINT32                   Mpidr;
  UINT32                   Gicr;
  EFI_PHYSICAL_ADDRESS     Parked;
  VOID                     *Tables[4];

  Status = gBS->LocateProtocol (&gEfiAcpiTableProtocolGuid, NULL, (VOID **)&Acpi);
  if (EFI_ERROR (Status)) {
    return Status;
  }

  // FADT: hardware reduzido, sem PSCI (as chamadas SMC bloqueiam)
  Header ((EFI_ACPI_DESCRIPTION_HEADER *)mFadt, SIGNATURE_32 ('F', 'A', 'C', 'P'), sizeof (mFadtWords), 6);
  WriteUnaligned32 ((UINT32 *)&mFadt[112], BIT20);
  WriteUnaligned16 ((UINT16 *)&mFadt[129], 0);
  mFadt[131] = 1;

  Header (&mMadt.Header, SIGNATURE_32 ('A', 'P', 'I', 'C'), sizeof (mMadt), 4);
  // um so nucleo: o que esta a correr. O HAL procura-o pelo MPIDR verdadeiro.
  Mpidr = ReadMpidr () & 0x00FFFFFF;
  Gicr  = 0;
  for (Index = 0; Index < 8U; Index++) {
    if (MmioRead32 (0x17B00000 + Index * 0x20000 + 0xC) == Mpidr) {
      Gicr = 0x17B00000 + (UINT32)Index * 0x20000;
      break;
    }
  }

  DEBUG ((DEBUG_ERROR, "ACPI: MPIDR %08x GICR %08x\n", Mpidr, Gicr));

  // sem PSCI o HAL exige uma caixa de correio do "parking protocol"
  Status = gBS->AllocatePages (AllocateAnyPages, EfiReservedMemoryType, 1, &Parked);
  if (EFI_ERROR (Status)) {
    return Status;
  }

  ZeroMem ((VOID *)(UINTN)Parked, EFI_PAGE_SIZE);
  mMadt.Cpu[0].Type           = 0x0B;
  mMadt.Cpu[0].Length         = sizeof (GICC);
  mMadt.Cpu[0].Flags          = 1;
  mMadt.Cpu[0].ParkingVersion = 1;
  mMadt.Cpu[0].Parked         = Parked;
  mMadt.Cpu[0].PerfGsiv       = 22;
  mMadt.Cpu[0].VgicGsiv       = 25;
  mMadt.Cpu[0].GicrBase       = Gicr;
  mMadt.Cpu[0].Mpidr          = Mpidr;

  mMadt.Dist.Type      = 0x0C;
  mMadt.Dist.Length    = sizeof (GICD);
  mMadt.Dist.Base      = 0x17A00000;
  mMadt.Dist.Version   = 3;
  mMadt.Redist.Type    = 0x0E;
  mMadt.Redist.Length  = sizeof (GICR);
  mMadt.Redist.Base    = 0x17B00000;
  mMadt.Redist.Size    = 0x100000;

  Header (&mGtdt.Header, SIGNATURE_32 ('G', 'T', 'D', 'T'), sizeof (mGtdt), 2);
  mGtdt.CntControlBase = MAX_UINT64;
  mGtdt.CntReadBase    = MAX_UINT64;
  mGtdt.Timer[0]       = 17;
  mGtdt.Timer[2]       = 18;
  mGtdt.Timer[4]       = 19;
  mGtdt.Timer[6]       = 16;
  for (Index = 1; Index < 8; Index += 2) {
    mGtdt.Timer[Index] = 2;
  }

  Header (&mDsdt.Header, SIGNATURE_32 ('D', 'S', 'D', 'T'), sizeof (mDsdt), 2);

  Tables[0] = mFadt;
  Tables[1] = &mMadt;
  Tables[2] = &mGtdt;
  Tables[3] = &mDsdt;
  for (Index = 0; Index < 4; Index++) {
    Status = Acpi->InstallAcpiTable (Acpi, Tables[Index], ((EFI_ACPI_DESCRIPTION_HEADER *)Tables[Index])->Length, &Key);
    if (EFI_ERROR (Status)) {
      DEBUG ((DEBUG_ERROR, "ACPI tabela %d: %r\n", Index, Status));
    }
  }

  return EFI_SUCCESS;
}
