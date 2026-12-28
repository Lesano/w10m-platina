/*
 * pltouch.sys: toque Novatek NT36672 do Xiaomi Mi 8 Lite (platina) no
 * Windows 10 Mobile ARM32 (10.0.14393.953). Minidriver HID em WDM.
 *
 * As estruturas do Windows, a fila de relatorios e a descricao HID vem do
 * op3touch.c do projeto op3w10m, Copyright (c) 2026 chivchivooo, licenca MIT.
 * O I2C e feito a mao nos GPIO 14 (dados) e 15 (relogio).
 * Botoes: ligar e volume menos no PM660 (PON), volume mais no GPIO 7 do PM660L.
 */
#include <stdint.h>

typedef int32_t  NTSTATUS;
typedef uint8_t  BOOLEAN;
typedef uint8_t  UCHAR;
typedef uint16_t USHORT;
typedef uint16_t WCHAR;
typedef uint32_t ULONG;
typedef uint32_t KIRQL;
typedef uint32_t KSPIN_LOCK;
typedef uint64_t ULONGLONG;
typedef int64_t  LONGLONG;
typedef void    *PVOID;
typedef void    *HANDLE;

#define STATUS_SUCCESS                ((NTSTATUS)0x00000000L)
#define STATUS_PENDING                ((NTSTATUS)0x00000103L)
#define STATUS_MORE_PROCESSING_REQ    ((NTSTATUS)0xC0000016L)
#define STATUS_BUFFER_TOO_SMALL       ((NTSTATUS)0xC0000023L)
#define STATUS_INSUFFICIENT_RESOURCES ((NTSTATUS)0xC000009AL)
#define STATUS_NOT_SUPPORTED          ((NTSTATUS)0xC00000BBL)
#define STATUS_CANCELLED              ((NTSTATUS)0xC0000120L)
#define STATUS_DEVICE_NOT_CONNECTED   ((NTSTATUS)0xC000009DL)
#define NT_SUCCESS(s)                 ((NTSTATUS)(s) >= 0)

#define IRP_MJ_CREATE                   0x00
#define IRP_MJ_CLOSE                    0x02
#define IRP_MJ_WRITE                    0x04
#define IRP_MJ_INTERNAL_DEVICE_CONTROL  0x0F
#define IRP_MJ_POWER                    0x16
#define IRP_MJ_SYSTEM_CONTROL           0x17
#define IRP_MJ_PNP                      0x1B

#define IRP_MN_START_DEVICE             0x00
#define IRP_MN_QUERY_REMOVE_DEVICE      0x01
#define IRP_MN_REMOVE_DEVICE            0x02
#define IRP_MN_CANCEL_REMOVE_DEVICE     0x03
#define IRP_MN_STOP_DEVICE              0x04
#define IRP_MN_QUERY_STOP_DEVICE        0x05
#define IRP_MN_CANCEL_STOP_DEVICE       0x06
#define IRP_MN_SURPRISE_REMOVAL         0x17

#define IOCTL_HID_GET_DEVICE_DESCRIPTOR  0x000B0003U
#define IOCTL_HID_GET_REPORT_DESCRIPTOR  0x000B0007U
#define IOCTL_HID_READ_REPORT            0x000B000BU
#define IOCTL_HID_ACTIVATE_DEVICE        0x000B001FU
#define IOCTL_HID_DEACTIVATE_DEVICE      0x000B0023U
#define IOCTL_HID_GET_DEVICE_ATTRIBUTES  0x000B0027U
#define IOCTL_HID_GET_FEATURE            0x000B0192U
#define IOCTL_HID_SET_FEATURE            0x000B0191U

#define PAGE_READWRITE_NOCACHE           0x00000204U
#define DO_DEVICE_INITIALIZING           0x00000080U
#define SL_PENDING_RETURNED              0x01U

/* ---- Minimal binary-verified ARM32 WDM structures ---- */

typedef struct {
    USHORT Length;
    USHORT MaximumLength;
    WCHAR *Buffer;
} UNICODE_STRING;

typedef struct {
    ULONG  Length;
    HANDLE RootDirectory;
    UNICODE_STRING *ObjectName;
    ULONG  Attributes;
    PVOID  SecurityDescriptor;
    PVOID  SecurityQualityOfService;
} OBJECT_ATTRIBUTES;

typedef struct {
    NTSTATUS Status;
    ULONG    Information;
} IO_STATUS_BLOCK;

typedef struct {
    ULONG raw[4]; /* KEVENT is 16 bytes, 4-byte aligned on 32-bit NT (KeInitializeEvent executes STRD!) */
} KEVENT;
_Static_assert(sizeof(KEVENT) == 16U && _Alignof(KEVENT) == 4U, "KEVENT must be 16B and 4B-aligned for ARMv7 STRD/LDREX");

struct _DEVICE_OBJECT;
struct _DRIVER_OBJECT;
struct _IRP;

typedef NTSTATUS (*PDRIVER_DISPATCH)(struct _DEVICE_OBJECT *, struct _IRP *);
typedef NTSTATUS (*PDRIVER_ADD_DEVICE)(struct _DRIVER_OBJECT *, struct _DEVICE_OBJECT *);
typedef void     (*PDRIVER_UNLOAD)(struct _DRIVER_OBJECT *);
typedef NTSTATUS (*PIO_COMPLETION_ROUTINE)(struct _DEVICE_OBJECT *, struct _IRP *, PVOID);
typedef void     (*PDRIVER_CANCEL)(struct _DEVICE_OBJECT *, struct _IRP *);

typedef struct {
    struct _DRIVER_OBJECT *DriverObject;
    PDRIVER_ADD_DEVICE     AddDevice;
} DRIVER_EXTENSION;

typedef struct _DRIVER_OBJECT {
    uint8_t           pad0[0x18];
    DRIVER_EXTENSION *DriverExtension;      /* +0x18 */
    uint8_t           pad1[0x34 - 0x1C];
    PDRIVER_UNLOAD    DriverUnload;         /* +0x34 */
    PDRIVER_DISPATCH  MajorFunction[28];    /* +0x38..0xA7 */
} DRIVER_OBJECT;

typedef struct _DEVICE_OBJECT {
    uint8_t pad0[0x1C];
    ULONG   Flags;                          /* +0x1C */
    uint8_t pad1[0x28 - 0x20];
    PVOID   DeviceExtension;                /* +0x28 */
} DEVICE_OBJECT;

/* ARM32 IO_STACK_LOCATION: sizeof == 0x28 (verified in hidusb.sys 0x11c74) */
typedef struct _IO_STACK_LOCATION {
    UCHAR  MajorFunction;                   /* +0x00 */
    UCHAR  MinorFunction;                   /* +0x01 */
    UCHAR  Flags;                           /* +0x02 */
    UCHAR  Control;                         /* +0x03 */
    ULONG  pad_align;                       /* +0x04 */
    union {
        struct {
            ULONG OutputBufferLength;       /* +0x08 */
            ULONG InputBufferLength;        /* +0x0C */
            ULONG IoControlCode;            /* +0x10 */
            PVOID Type3InputBuffer;         /* +0x14 */
        } DeviceIoControl;
        struct {
            PVOID AllocatedResources;       /* +0x08 */
            PVOID AllocatedResourcesTrans;  /* +0x0C */
        } StartDevice;
        ULONG raw[4];                       /* +0x08..0x17 */
    } Parameters;
    DEVICE_OBJECT         *DeviceObject;    /* +0x18 */
    PVOID                  FileObject;      /* +0x1C */
    PIO_COMPLETION_ROUTINE CompletionRoutine;/* +0x20 */
    PVOID                  Context;         /* +0x24 */
} IO_STACK_LOCATION;

typedef struct _IRP {
    uint8_t            pad0[0x18];
    IO_STATUS_BLOCK    IoStatus;            /* +0x18 (Status +0x18, Info +0x1C) */
    UCHAR              RequestorMode;       /* +0x20 */
    BOOLEAN            PendingReturned;     /* +0x21 */
    int8_t             StackCount;          /* +0x22 */
    int8_t             CurrentLocation;     /* +0x23 */
    BOOLEAN            Cancel;              /* +0x24 */
    UCHAR              CancelIrql;          /* +0x25 */
    UCHAR              ApcEnvironment;      /* +0x26 */
    UCHAR              AllocationFlags;     /* +0x27 */
    uint8_t            pad1[0x38 - 0x28];
    PDRIVER_CANCEL     CancelRoutine;       /* +0x38 */
    PVOID              UserBuffer;          /* +0x3C */
    uint8_t            pad2[0x60 - 0x40];
    IO_STACK_LOCATION *CurrentStackLocation;/* +0x60 */
} IRP;

/* HIDCLASS structures (verified in hidclass.sys & hidusb.sys) */
typedef struct {
    ULONG          Revision;                /* +0x00 = 1 */
    DRIVER_OBJECT *DriverObject;            /* +0x04 */
    UNICODE_STRING *RegistryPath;           /* +0x08 */
    ULONG          DeviceExtensionSize;     /* +0x0C */
    BOOLEAN        DevicesArePolled;        /* +0x10 */
    UCHAR          Reserved[3];
} HID_MINIDRIVER_REGISTRATION;

typedef struct {
    DEVICE_OBJECT *PhysicalDeviceObject;    /* +0x00 */
    DEVICE_OBJECT *NextDeviceObject;        /* +0x04 */
    PVOID          MiniDeviceExtension;     /* +0x08 */
} HID_DEVICE_EXTENSION;

typedef struct __attribute__((packed)) {
    UCHAR  bLength;
    UCHAR  bDescriptorType;
    USHORT bcdHID;
    UCHAR  bCountry;
    UCHAR  bNumDescriptors;
    UCHAR  bReportType;
    USHORT wReportLength;
} HID_DESCRIPTOR;

typedef struct {
    ULONG  Size;                            /* 0x20 */
    USHORT VendorID;
    USHORT ProductID;
    USHORT VersionNumber;
    USHORT Reserved[11];
} HID_DEVICE_ATTRIBUTES;

typedef struct {
    UCHAR *reportBuffer;
    ULONG  reportBufferLen;
    UCHAR  reportId;
} HID_XFER_PACKET;

#pragma pack(push, 4)
typedef struct {
    UCHAR  Type;
    UCHAR  ShareDisposition;
    USHORT Flags;
    union {
        struct {
            ULONGLONG Start;
            ULONG     Length;
        } Generic;
        struct {
            UCHAR Class;      /* +0x04: 2 = CM_RESOURCE_CONNECTION_CLASS_SERIAL */
            UCHAR Type;       /* +0x05: 1 = CM_RESOURCE_CONNECTION_TYPE_SERIAL_I2C */
            UCHAR Reserved1;  /* +0x06 */
            UCHAR Reserved2;  /* +0x07 */
            ULONG IdLowPart;  /* +0x08 */
            ULONG IdHighPart; /* +0x0C */
        } Connection;
    } u;
} CM_PARTIAL_RESOURCE_DESCRIPTOR;

typedef struct {
    ULONG  InterfaceType;
    ULONG  BusNumber;
    USHORT Version;
    USHORT Revision;
    ULONG  Count;
    CM_PARTIAL_RESOURCE_DESCRIPTOR PartialDescriptors[1];
} CM_FULL_RESOURCE_DESCRIPTOR;

typedef struct {
    ULONG Count;
    CM_FULL_RESOURCE_DESCRIPTOR List[1];
} CM_RESOURCE_LIST;
#pragma pack(pop)

typedef struct {
    ULONG  Data1;
    USHORT Data2;
    USHORT Data3;
    UCHAR  Data4[8];
} GUID;

static const GUID g_guid_console_display_state = {
    0x6FE69556U, 0x704AU, 0x47A0U,
    { 0x8FU, 0x24U, 0xC2U, 0x8DU, 0x93U, 0x6FU, 0xDAU, 0x47U }
};

typedef NTSTATUS (*PPOWER_SETTING_CALLBACK)(const GUID *, PVOID, ULONG, PVOID);

/* ---- Kernel / HAL / HIDCLASS imports ---- */
__declspec(dllimport) NTSTATUS HidRegisterMinidriver(HID_MINIDRIVER_REGISTRATION *);
__declspec(dllimport) NTSTATUS IofCallDriver(DEVICE_OBJECT *, IRP *);
__declspec(dllimport) void     IofCompleteRequest(IRP *, int8_t);
__declspec(dllimport) void     PoStartNextPowerIrp(IRP *);
__declspec(dllimport) NTSTATUS PoCallDriver(DEVICE_OBJECT *, IRP *);
__declspec(dllimport) NTSTATUS PoRegisterPowerSettingCallback(DEVICE_OBJECT *, const GUID *, PPOWER_SETTING_CALLBACK, PVOID, PVOID *);
__declspec(dllimport) NTSTATUS PoUnregisterPowerSettingCallback(PVOID);
__declspec(dllimport) void     IoAcquireCancelSpinLock(KIRQL *);
__declspec(dllimport) void     IoReleaseCancelSpinLock(KIRQL);
__declspec(dllimport) ULONG    ExSetTimerResolution(ULONG, BOOLEAN);
__declspec(dllimport) void     KeInitializeSpinLock(KSPIN_LOCK *);
__declspec(dllimport) KIRQL    KeAcquireSpinLockRaiseToDpc(KSPIN_LOCK *);
__declspec(dllimport) void     KeReleaseSpinLock(KSPIN_LOCK *, KIRQL);
__declspec(dllimport) void     KeInitializeEvent(KEVENT *, ULONG, BOOLEAN);
__declspec(dllimport) void     KeClearEvent(KEVENT *);
__declspec(dllimport) ULONG    KeSetEvent(KEVENT *, ULONG, BOOLEAN);
__declspec(dllimport) NTSTATUS KeWaitForSingleObject(PVOID, ULONG, UCHAR, BOOLEAN, LONGLONG *);
__declspec(dllimport) NTSTATUS KeDelayExecutionThread(UCHAR, BOOLEAN, LONGLONG *);
__declspec(dllimport) PVOID    KeGetCurrentThread(void);
__declspec(dllimport) int32_t  KeSetPriorityThread(PVOID, int32_t);
__declspec(dllimport) NTSTATUS PsCreateSystemThread(HANDLE *, ULONG, PVOID, HANDLE, PVOID, void (*)(PVOID), PVOID);
__declspec(dllimport) NTSTATUS PsTerminateSystemThread(NTSTATUS);
__declspec(dllimport) NTSTATUS ZwClose(HANDLE);
__declspec(dllimport) NTSTATUS ZwWaitForSingleObject(HANDLE, BOOLEAN, LONGLONG *);
__declspec(dllimport) PVOID    MmMapIoSpaceEx(ULONGLONG, ULONG, ULONG);
__declspec(dllimport) void     MmUnmapIoSpace(PVOID, ULONG);
__declspec(dllimport) void     RtlInitUnicodeString(UNICODE_STRING *, const WCHAR *);
__declspec(dllimport) NTSTATUS ZwCreateKey(HANDLE *, ULONG, OBJECT_ATTRIBUTES *, ULONG, UNICODE_STRING *, ULONG, ULONG *);
__declspec(dllimport) NTSTATUS ZwSetValueKey(HANDLE, UNICODE_STRING *, ULONG, ULONG, PVOID, ULONG);
__declspec(dllimport) NTSTATUS ZwFlushKey(HANDLE);

_Static_assert(sizeof(IO_STACK_LOCATION) == 0x28, "IO_STACK_LOCATION");
_Static_assert(__builtin_offsetof(IRP, IoStatus) == 0x18, "IRP.IoStatus");
_Static_assert(__builtin_offsetof(IRP, CancelRoutine) == 0x38, "IRP.CancelRoutine");
_Static_assert(__builtin_offsetof(IRP, UserBuffer) == 0x3C, "IRP.UserBuffer");
_Static_assert(__builtin_offsetof(IRP, CurrentStackLocation) == 0x60, "IRP.CurrentStackLocation");
_Static_assert(sizeof(HID_DEVICE_ATTRIBUTES) == 0x20, "HID_DEVICE_ATTRIBUTES");
_Static_assert(sizeof(HID_DESCRIPTOR) == 9, "HID_DESCRIPTOR");

/* ---- Inline WDM helpers ---- */
static inline void io_skip_stack(IRP *irp) {
    irp->CurrentLocation++;
    irp->CurrentStackLocation++;
}

static inline void io_copy_stack_to_next(IRP *irp) {
    const ULONG *src = (const ULONG *)irp->CurrentStackLocation;
    IO_STACK_LOCATION *next = irp->CurrentStackLocation - 1;
    ULONG *dst = (ULONG *)next;
    for (int i = 0; i < 8; ++i) dst[i] = src[i];
    next->Control = 0;
}

static inline void io_set_completion(IRP *irp, PIO_COMPLETION_ROUTINE fn, PVOID ctx) {
    IO_STACK_LOCATION *next = irp->CurrentStackLocation - 1;
    next->CompletionRoutine = fn;
    next->Context = ctx;
    next->Control = 0xE0; /* SUCCESS | ERROR | CANCEL */
}

static inline void mem_copy(void *dst, const void *src, ULONG n) {
    UCHAR *d = (UCHAR *)dst;
    const UCHAR *s = (const UCHAR *)src;
    for (ULONG i = 0; i < n; ++i) d[i] = s[i];
}

static inline void mem_zero(void *dst, ULONG n) {
    UCHAR *d = (UCHAR *)dst;
    for (ULONG i = 0; i < n; ++i) d[i] = 0;
}


static __attribute__((noinline, minsize)) void reg_log_value(const WCHAR *name, ULONG type, PVOID value, ULONG bytes) {
    UNICODE_STRING kpath, vname;
    OBJECT_ATTRIBUTES oa;
    HANDLE hk = 0;
    RtlInitUnicodeString(&kpath, L"\\Registry\\Machine\\System\\CurrentControlSet\\Services\\pltouch\\Parameters");
    mem_zero(&oa, sizeof(oa));
    oa.Length = sizeof(oa);
    oa.ObjectName = &kpath;
    oa.Attributes = 0x00000240U; /* OBJ_CASE_INSENSITIVE | OBJ_KERNEL_HANDLE */
    if (NT_SUCCESS(ZwCreateKey(&hk, 0x00020006U /* KEY_WRITE */, &oa, 0, 0, 0, 0))) {
        RtlInitUnicodeString(&vname, name);
        ZwSetValueKey(hk, &vname, 0, type, value, bytes);
        ZwFlushKey(hk);
        ZwClose(hk);
    }
}

static void reg_log_dword(const WCHAR *name, ULONG val) {
    reg_log_value(name, 4 /* REG_DWORD */, &val, sizeof(val));
}

/* ---- Sub-pixel HID logical coordinate space (4x = 0.25 px on 1080x2280 panel) ----
 * O ecra do Windows e 1080x2280 (vem do GOP). O digitalizador tem de cobrir as 2280
 * linhas todas, senao o Windows estica o toque e o fundo do ecra fica fora de alcance. */
#define OP3_PANEL_WIDTH       1080U
#define OP3_PANEL_HEIGHT      2280U
#define OP3_SUBPIXEL_SCALE    4U
#define OP3_HID_WIDTH         (OP3_PANEL_WIDTH * OP3_SUBPIXEL_SCALE)   /* 4320 */
#define OP3_HID_HEIGHT        (OP3_PANEL_HEIGHT * OP3_SUBPIXEL_SCALE)  /* 9120 */
#define OP3_HID_MAX_X         (OP3_HID_WIDTH - 1U)                     /* 4319 = 0x10DF */
#define OP3_HID_MAX_Y         (OP3_HID_HEIGHT - 1U)                    /* 9119 = 0x239F */
#define OP3_SUBPIXEL2X_MAX_X  ((OP3_PANEL_WIDTH * 2U) - 1U)            /* 2159 = 0x086F */
#define OP3_SUBPIXEL2X_MAX_Y  ((OP3_PANEL_HEIGHT * 2U) - 1U)           /* 4559 = 0x11CF */

/* ---- Proven W10M HID Multi-Touch Report Descriptor (4x sub-pixel 4320x9120, 6.26" AMOLED) ----
 * Report ID 1 (10 bytes): [id=1, flags(tip|inrange), contact_id, x_lo, x_hi, y_lo, y_hi, scan_lo, scan_hi, count]
 * Report ID 2 (2 bytes, Feature): [id=2, max_contacts=10]
 */
static const UCHAR g_report_desc[] = {
    0x05, 0x0D,         /* Usage Page (Digitizer) */
    0x09, 0x04,         /* Usage (Touch Screen) */
    0xA1, 0x01,         /* Collection (Application) */
    0x85, 0x01,         /*   Report ID (1) */
    0x09, 0x22,         /*   Usage (Finger) */
    0xA1, 0x02,         /*   Collection (Logical) */
    0x09, 0x42,         /*     Usage (Tip Switch) */
    0x09, 0x32,         /*     Usage (In Range) */
    0x15, 0x00,         /*     Logical Minimum (0) */
    0x25, 0x01,         /*     Logical Maximum (1) */
    0x75, 0x01,         /*     Report Size (1) */
    0x95, 0x02,         /*     Report Count (2) */
    0x81, 0x02,         /*     Input (Data, Var, Abs) */
    0x95, 0x06,         /*     Report Count (6) */
    0x81, 0x03,         /*     Input (Const) */
    0x09, 0x51,         /*     Usage (Contact Identifier) */
    0x25, 0x7F,         /*     Logical Maximum (127) */
    0x75, 0x08,         /*     Report Size (8) */
    0x95, 0x01,         /*     Report Count (1) */
    0x81, 0x02,         /*     Input (Data, Var, Abs) */
    0x05, 0x01,         /*     Usage Page (Generic Desktop) */
    0x75, 0x10,         /*     Report Size (16) */
    0x55, 0x0E,         /*     Unit Exponent (-2 -> 0.01 cm) */
    0x65, 0x11,         /*     Unit (cm) */
    0x09, 0x30,         /*     Usage (X) */
    0x26, (UCHAR)(OP3_HID_MAX_X & 0xFFU), (UCHAR)(OP3_HID_MAX_X >> 8), /* Logical Maximum (4319) */
    0x35, 0x00,         /*     Physical Minimum (0) */
    0x46, 0xAD, 0x02,   /*     Physical Maximum (685 = 6.85 cm) */
    0x81, 0x02,         /*     Input (Data, Var, Abs) */
    0x09, 0x31,         /*     Usage (Y) */
    0x26, (UCHAR)(OP3_HID_MAX_Y & 0xFFU), (UCHAR)(OP3_HID_MAX_Y >> 8), /* Logical Maximum (9119) */
    0x46, 0xA7, 0x05,   /*     Physical Maximum (1447 = 14.47 cm) */
    0x81, 0x02,         /*     Input (Data, Var, Abs) */
    0xC0,               /*   End Collection */
    0x05, 0x0D,         /*   Usage Page (Digitizer) */
    0x55, 0x0C,         /*   Unit Exponent (-4 -> 100 us) */
    0x66, 0x01, 0x10,   /*   Unit (Seconds) */
    0x35, 0x00,         /*   Physical Minimum (0) */
    0x47, 0xFF, 0xFF, 0x00, 0x00, /* Physical Maximum (65535) */
    0x15, 0x00,         /*   Logical Minimum (0) */
    0x27, 0xFF, 0xFF, 0x00, 0x00, /* Logical Maximum (65535) */
    0x75, 0x10,         /*   Report Size (16) */
    0x95, 0x01,         /*   Report Count (1) */
    0x09, 0x56,         /*   Usage (Scan Time) */
    0x81, 0x02,         /*   Input (Data, Var, Abs) */
    0x55, 0x00,         /*   Unit Exponent (0) */
    0x65, 0x00,         /*   Unit (None) */
    0x35, 0x00,         /*   Physical Minimum (0) */
    0x45, 0x00,         /*   Physical Maximum (0) */
    0x09, 0x54,         /*   Usage (Contact Count) */
    0x25, 0x7F,         /*   Logical Maximum (127) */
    0x75, 0x08,         /*   Report Size (8) */
    0x95, 0x01,         /*   Report Count (1) */
    0x81, 0x02,         /*   Input (Data, Var, Abs) */
    0x85, 0x02,         /*   Report ID (2) */
    0x09, 0x55,         /*   Usage (Contact Count Maximum) */
    0x25, 0x0A,         /*   Logical Maximum (10) */
    0xB1, 0x02,         /*   Feature (Data, Var, Abs) */
    0xC0,               /* End Collection */
};


/* botoes: a colecao "Portable Device Control" que o buttonconverter.sys do Windows espera.
 * O relatorio 3 tem o mesmo tamanho do relatorio do toque. */
static const UCHAR g_key_desc[] = {
    0x55, 0x00, 0x65, 0x00, 0x35, 0x00, 0x45, 0x00,
    0x05, 0x01, 0x09, 0x0D, 0xA1, 0x01,
    0x85, 0x03,
    0x15, 0x00, 0x25, 0x01, 0x75, 0x01, 0x95, 0x01,
    0x05, 0x01, 0x09, 0x81, 0x81, 0x02,     /* bit 0: ligar */
    0x05, 0x0C, 0x09, 0xE9, 0x81, 0x02,     /* bit 1: volume mais */
    0x09, 0xEA, 0x81, 0x02,                 /* bit 2: volume menos */
    0x95, 0x45, 0x81, 0x03,
    0x85, 0x04, 0x95, 0x01,                 /* que botoes estao ativos */
    0x05, 0x01, 0x09, 0x81, 0xB1, 0x02,
    0x05, 0x0C, 0x09, 0xE9, 0xB1, 0x02,
    0x09, 0xEA, 0xB1, 0x02,
    0x95, 0x05, 0xB1, 0x03,
    0xC0
};
#define DESC_BYTES         (sizeof(g_report_desc) + sizeof(g_key_desc))
#define KEY_POWER          1U
#define KEY_UP             2U
#define KEY_DOWN           4U

#define MAX_FINGERS        10U
#define QUEUE_SLOTS        32U
#define PENDING_IRP_SLOTS  8U
#define REPORT_BYTES       10U
#define IO_MOUSE_INCREMENT 6

/* o ecra do Windows e 1080x2280 inteiro; o toque cobre as 2280 linhas.
 * (o uixmobile so pinta ate a linha 1919, deixando uma faixa preta em baixo, mas
 *  o Windows faz o hit-test pela posicao no ecra, por isso o toque tem de ir ate 2280) */
#define WIN_TOP            0U
#define WIN_HEIGHT         2280U

#define TLMM_PHYS(n)       (0x03900000ULL + 0x1000ULL * (n))
/* PMIC pelo SPMI: so leituras, no canal de observacao */
#define SPMI_CORE          0x0800F000ULL
#define SPMI_OBS(apid)     (0x09400000ULL + 0x8000ULL * (apid))
#define PPID_PON           0x008U      /* PM660, 0x800 */
#define PPID_GPIO7         0x2C6U      /* PM660L, 0xC600 */

#define PIN_SDA            0
#define PIN_SCL            1
#define PIN_RST            2
#define PIN_IRQ            3
#define PINS               4
#define CFG_FREE           3U          /* entrada, pull-up */
#define CFG_LOW            0x203U      /* saida, valor 0 */

typedef struct { BOOLEAN down; USHORT x, y; } FINGER;

typedef struct {
    DEVICE_OBJECT  *fdo;
    volatile ULONG *pin[PINS];
    KSPIN_LOCK      lock;
    KEVENT          stop_event, pending_drained;
    HANDLE          thread;
    volatile BOOLEAN stop_flag;
    ULONG           pending_outstanding, pending_head, pending_tail;
    IRP            *pending_irps[PENDING_IRP_SLOTS];
    ULONG           ring_head, ring_tail;
    UCHAR           ring[QUEUE_SLOTS][REPORT_BYTES];
    FINGER          prev[MAX_FINGERS];
    USHORT          last_scan;
    ULONG           scan_tick;
    ULONG           frames, errors, resets;
    volatile ULONG *pon, *gpio7;       /* canais do SPMI, ou 0 */
    UCHAR           keys, keys_raw, keys_seen, keys_on;
    volatile UCHAR  display_on;
    PVOID           display_cb;
} PL_EXT;

static __attribute__((noinline,minsize)) void pl_read_done(PL_EXT *d) {
    KIRQL irql=KeAcquireSpinLockRaiseToDpc(&d->lock);
    if(--d->pending_outstanding==0U)KeSetEvent(&d->pending_drained,0,0);
    KeReleaseSpinLock(&d->lock,irql);
}
static __attribute__((minsize)) void pl_cancel_read(DEVICE_OBJECT *fdo, IRP *irp) {
    HID_DEVICE_EXTENSION *hext = (HID_DEVICE_EXTENSION *)fdo->DeviceExtension;
    PL_EXT *d = (PL_EXT *)hext->MiniDeviceExtension;
    KIRQL old_irql;
    IoReleaseCancelSpinLock(irp->CancelIrql);
    old_irql = KeAcquireSpinLockRaiseToDpc(&d->lock);
    for (ULONG i = 0; i < PENDING_IRP_SLOTS; ++i) {
        if (d->pending_irps[i] == irp) {
            d->pending_irps[i] = 0;
        }
    }
    KeReleaseSpinLock(&d->lock, old_irql);
    irp->IoStatus.Status = STATUS_CANCELLED;
    irp->IoStatus.Information = 0;
    IofCompleteRequest(irp, 0);
    pl_read_done(d);
}

static __attribute__((minsize)) IRP *pl_pop_pending_irp_locked(PL_EXT *d) {
    while (d->pending_tail != d->pending_head) {
        IRP *irp = d->pending_irps[d->pending_tail];
        d->pending_irps[d->pending_tail] = 0;
        d->pending_tail = (d->pending_tail + 1U) & (PENDING_IRP_SLOTS - 1U);
        if (!irp) continue;
        KIRQL cancel_irql;
        IoAcquireCancelSpinLock(&cancel_irql);
        if (!irp->Cancel) {
            irp->CancelRoutine = 0;
            IoReleaseCancelSpinLock(cancel_irql);
            return irp;
        }
        IoReleaseCancelSpinLock(cancel_irql);
    }
    return 0;
}

static __attribute__((minsize)) BOOLEAN pl_push_reports(PL_EXT *d, const UCHAR reports[][REPORT_BYTES], ULONG count) {
    KIRQL old_irql = KeAcquireSpinLockRaiseToDpc(&d->lock);
    ULONG space = (d->ring_tail - d->ring_head - 1U) & (QUEUE_SLOTS - 1U);
    if (count > space) {
        /* Reject the entire hybrid multi-touch frame intact so contacts are never truncated. */
        KeReleaseSpinLock(&d->lock, old_irql);
        return 0;
    }
    for (ULONG i = 0; i < count; ++i) {
        mem_copy(d->ring[d->ring_head], reports[i], REPORT_BYTES);
        d->ring_head = (d->ring_head + 1U) & (QUEUE_SLOTS - 1U);
    }
    KeReleaseSpinLock(&d->lock, old_irql);

    /* Drain queued reports to waiting IRPs one at a time so synchronous re-entrant
     * IOCTL_HID_READ_REPORT resubmissions inside IofCompleteRequest stay strictly FIFO. */
    for (;;) {
        UCHAR rep[REPORT_BYTES];
        old_irql = KeAcquireSpinLockRaiseToDpc(&d->lock);
        if (d->ring_tail == d->ring_head) {
            KeReleaseSpinLock(&d->lock, old_irql);
            break;
        }
        IRP *irp = pl_pop_pending_irp_locked(d);
        if (!irp) {
            KeReleaseSpinLock(&d->lock, old_irql);
            break;
        }
        mem_copy(rep, d->ring[d->ring_tail], REPORT_BYTES);
        d->ring_tail = (d->ring_tail + 1U) & (QUEUE_SLOTS - 1U);
        KeReleaseSpinLock(&d->lock, old_irql);

        IO_STACK_LOCATION *sl = irp->CurrentStackLocation;
        ULONG out_len = sl->Parameters.DeviceIoControl.OutputBufferLength;
        ULONG copy_len = (out_len < REPORT_BYTES) ? out_len : REPORT_BYTES;
        if (irp->UserBuffer && copy_len > 0) {
            mem_copy(irp->UserBuffer, rep, copy_len);
        }
        irp->IoStatus.Status = STATUS_SUCCESS;
        irp->IoStatus.Information = copy_len;
        IofCompleteRequest(irp, IO_MOUSE_INCREMENT);
        pl_read_done(d);
    }
    return 1;
}


/* ---- I2C ---- */
static ULONG ticks(void) {
    ULONG lo, hi;
    __asm__ volatile("isb\n mrrc p15, 0, %0, %1, c14" : "=r"(lo), "=r"(hi));
    (void)hi;
    return lo;                         /* 19,2 MHz */
}

static void half_bit(void) {
    ULONG t = ticks();
    while (ticks() - t < 14U) { }
}

static void line(PL_EXT *d, ULONG pin, BOOLEAN high) {
    d->pin[pin][0] = high ? CFG_FREE : CFG_LOW;
    __asm__ volatile("dsb sy" ::: "memory");
}

static BOOLEAN level(PL_EXT *d, ULONG pin) {
    return (BOOLEAN)(d->pin[pin][1] & 1U);
}

static void clock_up(PL_EXT *d) {
    ULONG t;
    line(d, PIN_SCL, 1);
    t = ticks();
    while (!level(d, PIN_SCL) && ticks() - t < 19200U) { }   /* o chip pode pedir ate 1 ms */
    half_bit();
}

static void i2c_start(PL_EXT *d) {
    line(d, PIN_SDA, 1);
    half_bit();
    clock_up(d);
    line(d, PIN_SDA, 0);
    half_bit();
    line(d, PIN_SCL, 0);
    half_bit();
}

static void i2c_stop(PL_EXT *d) {
    line(d, PIN_SDA, 0);
    half_bit();
    clock_up(d);
    line(d, PIN_SDA, 1);
    half_bit();
    half_bit();
}

static BOOLEAN i2c_put(PL_EXT *d, UCHAR v) {
    BOOLEAN ack;
    for (ULONG i = 0; i < 8U; ++i) {
        line(d, PIN_SDA, (BOOLEAN)(v >> 7));
        v = (UCHAR)(v << 1);
        half_bit();
        clock_up(d);
        line(d, PIN_SCL, 0);
    }
    line(d, PIN_SDA, 1);
    half_bit();
    clock_up(d);
    ack = (BOOLEAN)!level(d, PIN_SDA);
    line(d, PIN_SCL, 0);
    half_bit();
    return ack;
}

static UCHAR i2c_get(PL_EXT *d, BOOLEAN last) {
    UCHAR v = 0;
    line(d, PIN_SDA, 1);
    for (ULONG i = 0; i < 8U; ++i) {
        half_bit();
        clock_up(d);
        v = (UCHAR)((v << 1) | level(d, PIN_SDA));
        line(d, PIN_SCL, 0);
    }
    line(d, PIN_SDA, last);
    half_bit();
    clock_up(d);
    line(d, PIN_SCL, 0);
    line(d, PIN_SDA, 1);
    return v;
}

static BOOLEAN i2c_write(PL_EXT *d, UCHAR addr, const UCHAR *b, ULONG n) {
    BOOLEAN ok;
    i2c_start(d);
    ok = i2c_put(d, (UCHAR)(addr << 1));
    for (ULONG i = 0; ok && i < n; ++i) ok = i2c_put(d, b[i]);
    i2c_stop(d);
    return ok;
}

static BOOLEAN i2c_read(PL_EXT *d, UCHAR addr, UCHAR reg, UCHAR *b, ULONG n) {
    BOOLEAN ok;
    i2c_start(d);
    ok = (BOOLEAN)(i2c_put(d, (UCHAR)(addr << 1)) && i2c_put(d, reg));
    if (ok) {
        i2c_start(d);
        ok = i2c_put(d, (UCHAR)((addr << 1) | 1U));
    }
    for (ULONG i = 0; ok && i < n; ++i) b[i] = i2c_get(d, (BOOLEAN)(i + 1U == n));
    i2c_stop(d);
    return ok;
}

/* ---- Novatek ---- */
static void pause_ms(ULONG ms) {
    LONGLONG t = -10000LL * (LONGLONG)ms;
    (void)KeDelayExecutionThread(0, 0, &t);
}

/* a mesma ordem do teste no UEFI; 0 = pronto */
static ULONG chip_start(PL_EXT *d) {
    UCHAR b[16], restart[2] = { 0x00, 0x69 }, idle[2] = { 0x00, 0x35 }, page[3] = { 0xFF, 0x01, 0xF6 };
    ULONG addr;

    d->pin[PIN_SDA][0] = CFG_FREE;
    d->pin[PIN_SCL][0] = CFG_FREE;
    d->pin[PIN_IRQ][0] = CFG_FREE;
    d->pin[PIN_SDA][1] = 0;
    d->pin[PIN_SCL][1] = 0;
    if ((d->pin[PIN_RST][0] & 0x200U) == 0U || (d->pin[PIN_RST][1] & 2U) == 0U) {
        d->pin[PIN_RST][1] = 2U;
        d->pin[PIN_RST][0] = 0x3C3U;
        pause_ms(100);
    }

    mem_zero(b, sizeof(b));
    if (!i2c_write(d, 0x62, restart, 2)) return 1;
    pause_ms(35);
    if (!i2c_write(d, 0x62, idle, 2)) return 2;
    pause_ms(10);
    if (!i2c_write(d, 0x01, page, 3) || !i2c_read(d, 0x01, 0x4E, b, 6)) return 3;
    reg_log_value(L"Chip", 3 /* REG_BINARY */, b, 6);
    addr = (b[0] == 0x0AU && b[3] == 0x72U && b[4] == 0x66U) ? 0x21C00U : 0x11E00U;
    if (!i2c_write(d, 0x62, restart, 2)) return 4;
    pause_ms(35);
    page[1] = (UCHAR)(addr >> 16);
    page[2] = (UCHAR)(addr >> 8);
    if (!i2c_write(d, 0x01, page, 3)) return 5;
    for (ULONG i = 0; i < 50U; ++i) {
        b[0] = 0;
        if (i2c_read(d, 0x01, 0x60, b, 1) && (b[0] & 0xF0U) == 0xA0U) break;
        pause_ms(10);
    }
    if ((b[0] & 0xF0U) != 0xA0U) return 6;
    if (!i2c_read(d, 0x01, 0x78, b, 15)) return 7;
    reg_log_value(L"Info", 3, b, 15);
    return ((ULONG)b[0] + b[1] == 0xFFU) ? 0U : 8U;
}

/* le ate n dedos; devolve quantos estao no ecra, ou 0xFF se a leitura falhou */
static ULONG read_fingers(PL_EXT *d, FINGER cur[MAX_FINGERS], ULONG n) {
    UCHAR b[MAX_FINGERS * 6U];
    ULONG count = 0;

    for (ULONG i = 0; i < MAX_FINGERS; ++i) {
        cur[i] = d->prev[i];
        cur[i].down = 0;
    }
    if (!i2c_read(d, 0x01, 0x00, b, n * 6U)) return 0xFFU;
    for (ULONG i = 0; i < n; ++i) {
        const UCHAR *p = &b[i * 6U];
        ULONG id = (ULONG)p[0] >> 3, st = p[0] & 7U;
        ULONG x = ((ULONG)p[1] << 4) | (p[3] >> 4), y = ((ULONG)p[2] << 4) | (p[3] & 15U);
        if (id < 1U || id > MAX_FINGERS || (st != 1U && st != 2U) || x > 1080U || y > 2280U) continue;
        id--;
        count++;
        /* um dedo so conta a partir do momento em que entra na zona do Windows */
        if (!d->prev[id].down && (y < WIN_TOP || y >= WIN_TOP + WIN_HEIGHT)) continue;
        if (x > 1079U) x = 1079U;
        y = (y < WIN_TOP) ? 0U : y - WIN_TOP;
        if (y > WIN_HEIGHT - 1U) y = WIN_HEIGHT - 1U;
        cur[id].down = 1;
        cur[id].x = (USHORT)(x * OP3_SUBPIXEL_SCALE);
        cur[id].y = (USHORT)(y * OP3_SUBPIXEL_SCALE);
    }
    return count;
}

static void send_frame(PL_EXT *d, const FINGER cur[MAX_FINGERS]) {
    UCHAR reports[MAX_FINGERS][REPORT_BYTES];
    ULONG total = 0, n = 0;
    /* tempo em unidades de 100 us, sem divisoes de 64 bits */
    ULONG step = (ticks() - d->scan_tick) / 1920U;
    USHORT scan = (USHORT)(d->last_scan + step);

    for (ULONG i = 0; i < MAX_FINGERS; ++i) total += (cur[i].down || d->prev[i].down) ? 1U : 0U;
    if (total == 0U) return;
    if (scan == d->last_scan) scan++;
    for (ULONG i = 0; i < MAX_FINGERS; ++i) {
        UCHAR *r = reports[n];
        if (!cur[i].down && !d->prev[i].down) continue;
        r[0] = 1;
        r[1] = cur[i].down ? 3 : 0;
        r[2] = (UCHAR)i;
        r[3] = (UCHAR)cur[i].x;
        r[4] = (UCHAR)(cur[i].x >> 8);
        r[5] = (UCHAR)cur[i].y;
        r[6] = (UCHAR)(cur[i].y >> 8);
        r[7] = (UCHAR)scan;
        r[8] = (UCHAR)(scan >> 8);
        r[9] = (UCHAR)(n == 0U ? total : 0U);
        n++;
    }
    /* se a fila estiver cheia, prev fica igual e a proxima leitura volta a tentar */
    if (!pl_push_reports(d, reports, n)) return;
    d->last_scan = scan;
    d->scan_tick += step * 1920U;
    d->frames++;
    mem_copy(d->prev, cur, sizeof(d->prev));
}

/* ---- botoes ---- */
static ULONG spmi_read(volatile ULONG *ch, UCHAR reg) {
    ULONG st = 0, t;
    if (!ch) return 0x100U;
    ch[0] = (1U << 27) | ((ULONG)reg << 4);
    __asm__ volatile("dsb sy" ::: "memory");
    t = ticks();
    while ((st = ch[2]) == 0U && ticks() - t < 19200U) { }   /* ate 1 ms */
    return (st == 1U) ? (ch[6] & 0xFFU) : 0x100U;
}

static volatile ULONG *spmi_open(volatile ULONG *core, ULONG ppid) {
    for (ULONG i = 0; i < 0x200U; ++i) {
        if (((core[0x200U + i] >> 8) & 0xFFFU) == ppid)
            return (volatile ULONG *)MmMapIoSpaceEx(SPMI_OBS(i), 0x1000U, PAGE_READWRITE_NOCACHE);
    }
    return 0;
}

/* indice do canal (APID) de um PPID, para fixar no AML da bateria; 0x200 = nao achou */
static ULONG spmi_apid(volatile ULONG *core, ULONG ppid) {
    for (ULONG i = 0; i < 0x200U; ++i)
        if (((core[0x200U + i] >> 8) & 0xFFFU) == ppid) return i;
    return 0x200U;
}

/* SONDAGEM (so leitura): procurar a carga no fuel gauge do PM660 (fg-gen3).
 * BATT_SOC base 0x4000 -> PPID 0x040: subtipo em +0x05, carga (MSOC) em +0x09 (0..255).
 * BATT_INFO base 0x4100 -> PPID 0x041: VBATT LSB/MSB em +0xA0/+0xA1, mV = bruto * 0.12207.
 * A base/SID vem do device tree; sondamos SID 0 e SID 1 para ver qual responde.
 * Escreve FgSoc0/FgInf0/FgSoc1/FgInf1 no diagnostico. Cada metade e 16 bits para
 * preservar o 0x100 que spmi_read devolve quando o canal nao existe. Nada e escrito no PMIC. */
static void fg_probe(volatile ULONG *core) {
    static const struct { const WCHAR *soc, *inf; ULONG psoc, pinf; } grp[2] = {
        { L"FgSoc0", L"FgInf0", 0x040U, 0x041U },
        { L"FgSoc1", L"FgInf1", 0x140U, 0x141U },
    };
    for (ULONG k = 0; k < 2U; ++k) {
        volatile ULONG *soc = spmi_open(core, grp[k].psoc);
        volatile ULONG *inf = spmi_open(core, grp[k].pinf);
        reg_log_dword(grp[k].soc, (spmi_read(soc, 0x05) << 16) | spmi_read(soc, 0x09));
        reg_log_dword(grp[k].inf, (spmi_read(inf, 0xA1) << 16) | spmi_read(inf, 0xA0));
        if (soc) MmUnmapIoSpace((PVOID)soc, 0x1000U);
        if (inf) MmUnmapIoSpace((PVOID)inf, 0x1000U);
    }
    /* indice do canal do fuel gauge, para fixar no AML: alto=0x040(carga), baixo=0x041(tensao) */
    reg_log_dword(L"FgApid", (spmi_apid(core, 0x040U) << 16) | spmi_apid(core, 0x041U));
}

/* SONDAGEM USB (so leitura): confirmar que o controlador DWC3 do USB-C esta vivo
 * e com relogio ligado antes de montar a stack de funcao. DWC3 em 0x0A800000.
 * GSNPSID (offset 0xC120) deve ler ~0x5533xxxx se o controlador esta vivo.
 * DSTS (0xC70C) mostra o estado/ligacao ao PC. So leituras; nada e escrito. */
static void dwc3_probe(void) {
    volatile ULONG *u = (volatile ULONG *)MmMapIoSpaceEx(0x0A800000ULL, 0x10000U, PAGE_READWRITE_NOCACHE);
    if (!u) { reg_log_dword(L"UsbId", 0xDEAD0000U); return; }
    reg_log_dword(L"UsbId",   u[0xC120U / 4U]);   /* GSNPSID: 0x5533.... = DWC3 vivo */
    reg_log_dword(L"UsbGctl", u[0xC110U / 4U]);   /* GCTL */
    reg_log_dword(L"UsbDcfg", u[0xC700U / 4U]);   /* DCFG: velocidade configurada */
    reg_log_dword(L"UsbDsts", u[0xC70CU / 4U]);   /* DSTS: estado e ligacao */
    MmUnmapIoSpace((PVOID)u, 0x10000U);
}

static void keys_start(PL_EXT *d) {
    volatile ULONG *core = (volatile ULONG *)MmMapIoSpaceEx(SPMI_CORE, 0x1000U, PAGE_READWRITE_NOCACHE);
    ULONG en;
    dwc3_probe();                                           /* sondagem so-leitura do USB */
    if (core) {
        d->pon = spmi_open(core, PPID_PON);
        d->gpio7 = spmi_open(core, PPID_GPIO7);
        fg_probe(core);                                     /* sondagem so-leitura da bateria */
        MmUnmapIoSpace((PVOID)core, 0x1000U);
    }
    en = spmi_read(d->gpio7, 0x46);
    /* tipo e estado dos dois, para se poder ver no registo */
    reg_log_dword(L"PonInfo", spmi_read(d->pon, 0x04) << 16 | spmi_read(d->pon, 0x10));
    reg_log_dword(L"Gpio7Info", en << 16 | spmi_read(d->gpio7, 0x40) << 8 | (spmi_read(d->gpio7, 0x08) & 0xFFU));
    if (d->gpio7 && (en > 0xFFU || (en & 0x80U) == 0U)) {
        MmUnmapIoSpace((PVOID)d->gpio7, 0x1000U);            /* desligado: nao serve de botao */
        d->gpio7 = 0;
    }
}

static void keys_poll(PL_EXT *d) {
    ULONG pon = spmi_read(d->pon, 0x10), up = spmi_read(d->gpio7, 0x08);
    UCHAR now = 0, report[1][REPORT_BYTES];
    if (pon < 0x100U) now = (UCHAR)(((pon & 1U) ? KEY_POWER : 0U) | ((pon & 2U) ? KEY_DOWN : 0U));
    if (up < 0x100U && (up & 1U) == 0U) now |= KEY_UP;
    /* so conta com duas leituras iguais seguidas */
    if (now != d->keys_raw) {
        d->keys_raw = now;
        return;
    }
    now &= d->keys_on;
    if (now == d->keys) return;
    mem_zero(report, sizeof(report));
    report[0][0] = 3;
    report[0][1] = now;
    if (!pl_push_reports(d, report, 1)) return;
    d->keys = now;
    if (now & ~d->keys_seen) {
        d->keys_seen |= now;
        reg_log_dword(L"KeysSeen", d->keys_seen);
    }
}

static NTSTATUS display_changed(const GUID *guid, PVOID val, ULONG len, PVOID ctx) {
    (void)guid;
    if (ctx && val && len >= sizeof(ULONG)) ((PL_EXT *)ctx)->display_on = (*(const ULONG *)val != 0U) ? 1 : 0;
    return STATUS_SUCCESS;
}

static void pl_thread(PVOID ctx) {
    PL_EXT *d = (PL_EXT *)ctx;
    FINGER cur[MAX_FINGERS];
    ULONG rc, fails = 0, fast = 0, tick = 0, seen = 0, offs = 0;
    BOOLEAN logged = 0, was_on = 1;

    (void)KeSetPriorityThread(KeGetCurrentThread(), 16);
    rc = chip_start(d);
    reg_log_dword(L"InitRc", rc);
    keys_start(d);
    reg_log_dword(L"Stage", 5);
    while (!d->stop_flag) {
        LONGLONG wait;
        ULONG want, count;

        ++tick;
        if (fast == 0U || (tick & 1U) == 0U) keys_poll(d);
        if (was_on != d->display_on) {
            was_on = d->display_on;
            /* quantas vezes o ecra mudou, e como esta agora */
            if (++offs <= 6U) reg_log_dword(L"Display", offs << 16 | was_on);
        }
        if (!d->display_on) {
            /* ecra apagado: largar os dedos e ler so os botoes */
            if (seen != 0U) {
                for (ULONG i = 0; i < MAX_FINGERS; ++i) { cur[i] = d->prev[i]; cur[i].down = 0; }
                send_frame(d, cur);
                seen = 0;
            }
            if (fast != 0U) {
                fast = 0;
                (void)ExSetTimerResolution(40000U, 0);
            }
            wait = -300000LL;
            (void)KeDelayExecutionThread(0, 0, &wait);
            continue;
        }
        if (rc != 0U || fails >= 50U) {
            /* recomecar o chip, sem insistir */
            if (rc != 0U) {
                /* os botoes continuam a funcionar enquanto se espera */
                for (ULONG i = 0; i < 66U && !d->stop_flag; ++i) { pause_ms(30); keys_poll(d); }
            }
            if (d->stop_flag) break;
            fails = 0;
            rc = chip_start(d);
            if (++d->resets <= 4U) reg_log_dword(L"RetryRc", rc);
            continue;
        }

        /* sem dedos le so a primeira posicao; de vez em quando le todas */
        want = (seen == 0U) ? 1U : seen + 1U;
        if ((tick & 7U) == 0U || want > MAX_FINGERS) want = MAX_FINGERS;
        count = read_fingers(d, cur, want);
        if (count != 0xFFU && count < seen && want < MAX_FINGERS) count = read_fingers(d, cur, MAX_FINGERS);
        if (count == 0xFFU) {
            fails++;
            d->errors++;
        } else {
            fails = 0;
            seen = count;
            send_frame(d, cur);
            if (count != 0U) {
                if (fast == 0U) (void)ExSetTimerResolution(40000U, 1);
                fast = 250U;                                 /* cerca de 2 s */
            } else if (fast != 0U && --fast == 0U) {
                (void)ExSetTimerResolution(40000U, 0);
                if (!logged) {
                    logged = 1;
                    reg_log_dword(L"Frames", d->frames);
                    reg_log_dword(L"Errors", d->errors);
                }
            }
        }
        wait = (fast != 0U) ? -75000LL : -150000LL;
        (void)KeDelayExecutionThread(0, 0, &wait);
    }
    if (fast != 0U) (void)ExSetTimerResolution(40000U, 0);
    PsTerminateSystemThread(STATUS_SUCCESS);
}

/* ---- Windows ---- */
static NTSTATUS pl_create_close(DEVICE_OBJECT *fdo, IRP *irp) {
    (void)fdo;
    irp->IoStatus.Status = STATUS_SUCCESS;
    irp->IoStatus.Information = 0;
    IofCompleteRequest(irp, 0);
    return STATUS_SUCCESS;
}

static NTSTATUS pl_internal_ioctl(DEVICE_OBJECT *fdo, IRP *irp) {
    HID_DEVICE_EXTENSION *hext = (HID_DEVICE_EXTENSION *)fdo->DeviceExtension;
    PL_EXT *d = (PL_EXT *)hext->MiniDeviceExtension;
    IO_STACK_LOCATION *sl = irp->CurrentStackLocation;
    ULONG out_len = sl->Parameters.DeviceIoControl.OutputBufferLength;
    NTSTATUS status = STATUS_SUCCESS;
    ULONG info = 0;

    switch (sl->Parameters.DeviceIoControl.IoControlCode) {
    case IOCTL_HID_GET_DEVICE_DESCRIPTOR:
        if (out_len < sizeof(HID_DESCRIPTOR) || !irp->UserBuffer) {
            status = STATUS_BUFFER_TOO_SMALL;
        } else {
            HID_DESCRIPTOR hd = { sizeof(HID_DESCRIPTOR), 0x21, 0x0111, 0, 1, 0x22, DESC_BYTES };
            mem_copy(irp->UserBuffer, &hd, sizeof(hd));
            info = sizeof(hd);
        }
        break;
    case IOCTL_HID_GET_REPORT_DESCRIPTOR:
        if (out_len < DESC_BYTES || !irp->UserBuffer) {
            status = STATUS_BUFFER_TOO_SMALL;
        } else {
            mem_copy(irp->UserBuffer, g_report_desc, sizeof(g_report_desc));
            mem_copy((UCHAR *)irp->UserBuffer + sizeof(g_report_desc), g_key_desc, sizeof(g_key_desc));
            info = DESC_BYTES;
        }
        break;
    case IOCTL_HID_GET_DEVICE_ATTRIBUTES:
        if (out_len < sizeof(HID_DEVICE_ATTRIBUTES) || !irp->UserBuffer) {
            status = STATUS_BUFFER_TOO_SMALL;
        } else {
            HID_DEVICE_ATTRIBUTES at;
            mem_zero(&at, sizeof(at));
            at.Size = sizeof(at);
            at.VendorID = 0x0603;      /* Novatek */
            at.ProductID = 0x3672;
            at.VersionNumber = 1;
            mem_copy(irp->UserBuffer, &at, sizeof(at));
            info = sizeof(at);
        }
        break;
    case IOCTL_HID_GET_FEATURE: {
        HID_XFER_PACKET *pkt = (HID_XFER_PACKET *)irp->UserBuffer;
        if (!pkt || !pkt->reportBuffer || pkt->reportBufferLen < 2U) {
            status = STATUS_BUFFER_TOO_SMALL;
        } else if (pkt->reportId == 2U) {
            pkt->reportBuffer[0] = 2;
            pkt->reportBuffer[1] = (UCHAR)MAX_FINGERS;
            info = 2;
        } else if (pkt->reportId == 4U) {
            pkt->reportBuffer[0] = 4;
            pkt->reportBuffer[1] = d->keys_on;
            info = 2;
        } else {
            status = STATUS_NOT_SUPPORTED;
        }
        break;
    }
    case IOCTL_HID_SET_FEATURE: {
        const HID_XFER_PACKET *pkt = (const HID_XFER_PACKET *)irp->UserBuffer;
        if (!pkt || pkt->reportId != 4U) {
            status = STATUS_NOT_SUPPORTED;
        } else if (!pkt->reportBuffer || pkt->reportBufferLen < 2U) {
            status = STATUS_BUFFER_TOO_SMALL;
        } else {
            /* o botao de ligar nunca se desliga: sem ele o ecra nao voltava */
            d->keys_on = (UCHAR)((pkt->reportBuffer[1] & 7U) | KEY_POWER);
            info = 2;
        }
        break;
    }
    case IOCTL_HID_READ_REPORT: {
        KIRQL old_irql = KeAcquireSpinLockRaiseToDpc(&d->lock);
        if(d->stop_flag) {
            KeReleaseSpinLock(&d->lock,old_irql);
            status=STATUS_DEVICE_NOT_CONNECTED;break;
        }
        if (d->ring_tail != d->ring_head) {
            ULONG copy_len = (out_len < REPORT_BYTES) ? out_len : REPORT_BYTES;
            if (irp->UserBuffer && copy_len > 0) {
                mem_copy(irp->UserBuffer, d->ring[d->ring_tail], copy_len);
            }
            d->ring_tail = (d->ring_tail + 1U) & (QUEUE_SLOTS - 1U);
            KeReleaseSpinLock(&d->lock, old_irql);
            irp->IoStatus.Status = STATUS_SUCCESS;
            irp->IoStatus.Information = copy_len;
            IofCompleteRequest(irp, 0);
            return STATUS_SUCCESS;
        }
        ULONG next_head = (d->pending_head + 1U) & (PENDING_IRP_SLOTS - 1U);
        if (next_head == d->pending_tail) {
            KeReleaseSpinLock(&d->lock, old_irql);
            irp->IoStatus.Status = STATUS_INSUFFICIENT_RESOURCES;
            irp->IoStatus.Information = 0;
            IofCompleteRequest(irp, 0);
            return STATUS_INSUFFICIENT_RESOURCES;
        }
        KIRQL cancel_irql;
        IoAcquireCancelSpinLock(&cancel_irql);
        if (irp->Cancel) {
            IoReleaseCancelSpinLock(cancel_irql);
            KeReleaseSpinLock(&d->lock, old_irql);
            irp->IoStatus.Status = STATUS_CANCELLED;
            irp->IoStatus.Information = 0;
            IofCompleteRequest(irp, 0);
            return STATUS_CANCELLED;
        }
        irp->CancelRoutine = pl_cancel_read;
        sl->Control |= SL_PENDING_RETURNED;
        if(d->pending_outstanding++==0U)KeClearEvent(&d->pending_drained);
        d->pending_irps[d->pending_head] = irp;
        d->pending_head = next_head;
        IoReleaseCancelSpinLock(cancel_irql);
        KeReleaseSpinLock(&d->lock, old_irql);
        return STATUS_PENDING;
    }
    case IOCTL_HID_ACTIVATE_DEVICE:
    case IOCTL_HID_DEACTIVATE_DEVICE:
        break;
    default:
        status = STATUS_NOT_SUPPORTED;
        break;
    }
    irp->IoStatus.Status = status;
    irp->IoStatus.Information = info;
    IofCompleteRequest(irp, 0);
    return status;
}

static NTSTATUS pl_sync_complete(DEVICE_OBJECT *fdo, IRP *irp, PVOID ctx) {
    (void)fdo;
    (void)irp;
    KeSetEvent((KEVENT *)ctx, 0, 0);
    return STATUS_MORE_PROCESSING_REQ;
}

static void pl_stop(PL_EXT *d) {
    IRP *list[PENDING_IRP_SLOTS];
    ULONG n = 0;
    KIRQL irql = KeAcquireSpinLockRaiseToDpc(&d->lock);

    d->stop_flag = 1;
    KeReleaseSpinLock(&d->lock, irql);
    if (d->display_cb) {
        (void)PoUnregisterPowerSettingCallback(d->display_cb);
        d->display_cb = 0;
    }
    if (d->thread) {
        (void)ZwWaitForSingleObject(d->thread, 0, 0);
        ZwClose(d->thread);
        d->thread = 0;
    }
    irql = KeAcquireSpinLockRaiseToDpc(&d->lock);
    while (n < PENDING_IRP_SLOTS) {
        IRP *irp = pl_pop_pending_irp_locked(d);
        if (!irp) break;
        list[n++] = irp;
    }
    d->ring_head = d->ring_tail = 0;
    mem_zero(d->prev, sizeof(d->prev));
    KeReleaseSpinLock(&d->lock, irql);
    for (ULONG i = 0; i < n; ++i) {
        list[i]->IoStatus.Status = STATUS_DEVICE_NOT_CONNECTED;
        list[i]->IoStatus.Information = 0;
        IofCompleteRequest(list[i], 0);
        pl_read_done(d);
    }
    (void)KeWaitForSingleObject(&d->pending_drained, 0, 0, 0, 0);
    irql = KeAcquireSpinLockRaiseToDpc(&d->lock);
    KeReleaseSpinLock(&d->lock, irql);
    for (ULONG i = 0; i < PINS; ++i) {
        if (d->pin[i]) MmUnmapIoSpace((PVOID)d->pin[i], 0x1000U);
        d->pin[i] = 0;
    }
    if (d->pon) MmUnmapIoSpace((PVOID)d->pon, 0x1000U);
    if (d->gpio7) MmUnmapIoSpace((PVOID)d->gpio7, 0x1000U);
    d->pon = d->gpio7 = 0;
}

static NTSTATUS pl_start(PL_EXT *d) {
    static const UCHAR gpio[PINS] = { 14, 15, 66, 67 };
    OBJECT_ATTRIBUTES oa = { sizeof(oa), 0, 0, 0x200U /* OBJ_KERNEL_HANDLE */, 0, 0 };
    HANDLE h = 0;
    NTSTATUS st;

    if (d->thread) return STATUS_SUCCESS;
    for (ULONG i = 0; i < PINS; ++i) {
        d->pin[i] = (volatile ULONG *)MmMapIoSpaceEx(TLMM_PHYS(gpio[i]), 0x1000U, PAGE_READWRITE_NOCACHE);
        if (!d->pin[i]) return STATUS_INSUFFICIENT_RESOURCES;
    }
    d->stop_flag = 0;
    d->display_on = 1;
    d->keys_on = 7;
    d->keys = d->keys_raw = 0;
    st = PoRegisterPowerSettingCallback(d->fdo, &g_guid_console_display_state, display_changed, d, &d->display_cb);
    if (!NT_SUCCESS(st)) d->display_cb = 0;
    reg_log_dword(L"DisplayRc", (ULONG)st);
    /* a espera pelo chip fica na tarefa, para nao atrasar o arranque do Windows */
    st = PsCreateSystemThread(&h, 0x00100000U /* SYNCHRONIZE */, &oa, 0, 0, pl_thread, d);
    if (NT_SUCCESS(st)) d->thread = h;
    return st;
}

static NTSTATUS pl_pnp(DEVICE_OBJECT *fdo, IRP *irp) {
    HID_DEVICE_EXTENSION *hext = (HID_DEVICE_EXTENSION *)fdo->DeviceExtension;
    PL_EXT *d = (PL_EXT *)hext->MiniDeviceExtension;
    UCHAR mn = irp->CurrentStackLocation->MinorFunction;

    if (mn == IRP_MN_START_DEVICE) {
        KEVENT ev;
        NTSTATUS st;
        KeInitializeEvent(&ev, 0, 0);
        io_copy_stack_to_next(irp);
        io_set_completion(irp, pl_sync_complete, &ev);
        st = IofCallDriver(hext->NextDeviceObject, irp);
        if (st == STATUS_PENDING) {
            (void)KeWaitForSingleObject(&ev, 0, 0, 0, 0);
            st = irp->IoStatus.Status;
        }
        reg_log_dword(L"Stage", 3);
        if (NT_SUCCESS(st)) {
            st = pl_start(d);
            reg_log_dword(L"StartRc", (ULONG)st);
            if (!NT_SUCCESS(st)) pl_stop(d);
        }
        irp->IoStatus.Status = st;
        irp->IoStatus.Information = 0;
        IofCompleteRequest(irp, 0);
        return st;
    }
    if (mn == IRP_MN_REMOVE_DEVICE || mn == IRP_MN_STOP_DEVICE || mn == IRP_MN_SURPRISE_REMOVAL) {
        pl_stop(d);
        irp->IoStatus.Status = STATUS_SUCCESS;
    } else if (mn == IRP_MN_QUERY_STOP_DEVICE || mn == IRP_MN_QUERY_REMOVE_DEVICE ||
               mn == IRP_MN_CANCEL_STOP_DEVICE || mn == IRP_MN_CANCEL_REMOVE_DEVICE) {
        irp->IoStatus.Status = STATUS_SUCCESS;
    }
    io_skip_stack(irp);
    return IofCallDriver(hext->NextDeviceObject, irp);
}

static NTSTATUS pl_power(DEVICE_OBJECT *fdo, IRP *irp) {
    HID_DEVICE_EXTENSION *hext = (HID_DEVICE_EXTENSION *)fdo->DeviceExtension;
    PoStartNextPowerIrp(irp);
    io_skip_stack(irp);
    return PoCallDriver(hext->NextDeviceObject, irp);
}

static NTSTATUS pl_sysctl(DEVICE_OBJECT *fdo, IRP *irp) {
    HID_DEVICE_EXTENSION *hext = (HID_DEVICE_EXTENSION *)fdo->DeviceExtension;
    io_skip_stack(irp);
    return IofCallDriver(hext->NextDeviceObject, irp);
}

static NTSTATUS pl_add_device(DRIVER_OBJECT *drv, DEVICE_OBJECT *fdo) {
    PL_EXT *d = (PL_EXT *)((HID_DEVICE_EXTENSION *)fdo->DeviceExtension)->MiniDeviceExtension;
    (void)drv;
    mem_zero(d, sizeof(*d));
    d->fdo = fdo;
    KeInitializeSpinLock(&d->lock);
    KeInitializeEvent(&d->stop_event, 0, 0);
    KeInitializeEvent(&d->pending_drained, 0, 1);
    d->stop_flag = 1;
    fdo->Flags &= ~DO_DEVICE_INITIALIZING;
    reg_log_dword(L"Stage", 2);
    return STATUS_SUCCESS;
}

static void pl_unload(DRIVER_OBJECT *drv) {
    (void)drv;
}

NTSTATUS DriverEntry(DRIVER_OBJECT *drv, UNICODE_STRING *reg) {
    HID_MINIDRIVER_REGISTRATION r;
    reg_log_dword(L"Stage", 1);
    drv->MajorFunction[IRP_MJ_CREATE] = pl_create_close;
    drv->MajorFunction[IRP_MJ_CLOSE] = pl_create_close;
    drv->MajorFunction[IRP_MJ_INTERNAL_DEVICE_CONTROL] = pl_internal_ioctl;
    drv->MajorFunction[IRP_MJ_PNP] = pl_pnp;
    drv->MajorFunction[IRP_MJ_POWER] = pl_power;
    drv->MajorFunction[IRP_MJ_SYSTEM_CONTROL] = pl_sysctl;
    drv->DriverExtension->AddDevice = pl_add_device;
    drv->DriverUnload = pl_unload;
    mem_zero(&r, sizeof(r));
    r.Revision = 1;
    r.DriverObject = drv;
    r.RegistryPath = reg;
    r.DeviceExtensionSize = sizeof(PL_EXT);
    return HidRegisterMinidriver(&r);
}
