# Windows 10 Mobile on the Xiaomi Mi 8 Lite (`platina`) — Progress Guide

Porting **Windows 10 Mobile ARM32** (HP Elite x3 image, build `10.0.14393.953`) to the
**Xiaomi Mi 8 Lite** (codename *platina*, Snapdragon 660 / SDM660), booted from a **microSD**
card through a custom 32-bit EDK2 UEFI. The phone's internal storage is never written to —
the OS and UEFI live on the card and are launched with `fastboot boot`.

> This guide is the English summary. The working notes (addresses, offsets, dead ends) are in
> `docs/NOTAS.md` (Portuguese). Hardware-level claims below are marked **[device]** when
> confirmed on the phone and **[built]** when only compiled/simulated.

---

## 1. Safety rules (do not break these)

- **Never write to the phone's internal storage.** Only `fastboot boot <image>` — never
  `fastboot flash` or `fastboot erase`.
- **Never commit or publish** the device's unique data (`backup-platina`), Microsoft files,
  the FFU, the DTB, or `platina-uefi32.img`. `.gitignore` blocks `*.img`, `*.sys`, `*.dll`,
  `*.dtb`, `*.cat`, `*.exe`, etc.
- **PMIC (SPMI) is read-only.** Probes may read registers; nothing writes to the PMIC.
  Do not touch **GPIO 53** (the LCD reset line).
- **Save the working UEFI image** before every UEFI change (`~/platina-*-OK.img`).
- The microSD card scripts erase or rewrite the card — run `cartao/gravar-cartao.ps1` only
  when explicitly asked; the card currently installed is working.

---

## 2. Status

### Working **[device]**
| Area | State |
|------|-------|
| Boot from microSD via UEFI | Boots to the W10M shell |
| Touch + hardware buttons | `pltouch.sys`, full 1080×2280 surface |
| Full-screen scale 1080×2280 | Works (a black band remains at the very bottom) |
| Battery charge *reading* | Fuel gauge located & read over SPMI (SoC ≈ 95 %, VBATT ≈ 4.25 V) |
| Performance trim | `acelerar.ps1` disables 7 heavy services → faster boot |

### Experimental **[built]** — awaiting on-device confirmation
| Area | State |
|------|-------|
| **USB function (MTP)** | DWC3 controller confirmed alive in device mode; ACPI node + driver binding built (see §5). Not yet confirmed to enumerate on the PC. |

### Not viable (investigated, closed)
| Area | Why |
|------|-----|
| GPU acceleration | The image ships only `qcdxkm8996.sys` (Adreno 530 / SD820, ARM32), hard-wired to 8996 MMIO/clocks/display. No 32-bit SDM660 driver exists. Rendering stays software (DWM) → inherent slowness. |
| ACPI battery (`PNP0C0A`) | W10M Mobile bug-checks on **any** ACPI control-method battery, even a fully static one. The charge is readable over SPMI but cannot be surfaced to the OS this way. |
| Multi-core | PSCI core bring-up blocked (see `docs/NOTAS.md`). Runs on one core. |
| Reboot without SMC | `PS_HOLD` at `0x010AC000` — not solved. |

---

## 3. Build & boot

From the repo (WSL / Linux):

```bash
# UEFI: copies uefi/PlatinaPkg into ~/edk2-arm32, builds, copies the image to C:\platform-tools
uefi/compilar.sh

# Touch/buttons driver: regenerates cartao/instalar-toque.ps1 from driver/pltouch.c
driver/compilar.sh
driver/simulacao/simular.sh     # run the driver against a fake chip after touch/button changes
```

Boot the phone (Windows, in `C:\platform-tools`, phone in fastboot):

```powershell
cd C:\platform-tools
.\fastboot boot platina-uefi32.img
```

**One test per boot**, with the diagnostic shown on the phone's own screen.

---

## 4. microSD card scripts

Run in an **Administrator PowerShell** with the card in the reader. They mount the card's
`MainOS` partition and its `SYSTEM` hive offline, change it, then unmount.

| Script | What it does |
|--------|--------------|
| `cartao/instalar-toque.ps1` | Copies `pltouch.sys` and registers `ACPI\PLAT0001`. Also prints whatever the driver logged on the phone. |
| `cartao/acelerar.ps1` | Disables 7 heavy services (`DIAGTRACK`, `Sysmain`, `WSearch`, `MapsBroker`, `wuauserv`, `dmwappushservice`, `RETAILDEMO`). `-Repor` restores them. |
| `cartao/configurar-usb.ps1` | Registers the USB controller `ACPI\QCOM2484` to the `ufxsynopsys` function driver. `-Repor` removes it. |

Each writes a registry backup copy to `C:\platform-tools\copia-registo` where applicable, and
leaves everything else untouched. Always eject the card in Explorer before removing it.

---

## 5. USB function (MTP) — how it is wired

**Goal:** the phone shows up on the PC as a portable (MTP) device.

**Hardware** (from the device tree): the USB-C port is a SuperSpeed **Synopsys DWC3** controller
(`ssusb@a800000`): core at **`0x0A800000`**, `ahb2phy` at `0x0C016000`, DWC3 core interrupt
GSIV **163**. HS PHY (QUSB2) `0x0C012000`, SS PHY (QMP) `0x0C010000`.

**Controller is alive [device]:** a read-only probe showed `GSNPSID = 0x5533300A` (DWC3 v3.00a,
clocked), `GCTL` PRTCAPDIR = 2 (**device mode**), `DCFG` = HS with a device address assigned, and
`DSTS` showing bus activity. The bootloader leaves the clocks and PHY powered, so there is **no
clock-gating crash risk** and the Qualcomm wrapper is already initialised — an advantage over
cold-boot ports.

**Driver binding** (from the image's own driver database, authoritative):

- Qualcomm exposes the controller two ways. The dual-role path
  (`ACPI\QCOM24B6` → `UrsSynopsys` role switch → a runtime `URS\QCOM24B6&FUNCTION` child →
  `ufxsynopsys`) **cannot be used on W10M**, because W10M does not install drivers at runtime and
  the runtime child cannot be pre-staged.
- The **function-only path is used instead**: ACPI id **`QCOM2484`** binds **directly** to
  `ufxsynopsys.sys` (class `{BBBE8734-08FA-4966-B6A6-4E5AD010CDD7}`), which loads `ufx01000.sys`
  (the UFX class extension). The MTP composite configuration already exists in the image under
  `HKLM\SYSTEM\…\Control\USBFN` (`Default` = MTP + IpOverUsb + VidStream).

**The two pieces:**

1. **UEFI** — a `Device (USB0)` node in the DSDT (`PlatinaAcpiDxe.c`) with `_HID "QCOM2484"` and
   `_CRS` describing the DWC3 core + `ahb2phy` + interrupts (163, 212, 379).
2. **Card** — `configurar-usb.ps1` pre-stages `Enum\ACPI\QCOM2484\0`
   (`Service = ufxsynopsys`, the class GUID, `HardwareID = ACPI\QCOM2484`) and makes sure
   `ufxsynopsys` / `ufx01000` are demand-start — mirroring how the touch driver is staged.

**To try it:**

```powershell
powershell -ExecutionPolicy Bypass -File C:\platform-tools\configurar-usb.ps1
# eject the card, put it back in the phone, connect the USB cable to the PC, then:
cd C:\platform-tools; .\fastboot boot platina-uefi32.img
```

After the shell loads, watch the PC for a portable/MTP device or a new device in Device Manager.
To undo: `configurar-usb.ps1 -Repor`.

**Open uncertainties** (cheap to iterate — the live controller means a wrong guess fails to
enumerate rather than crashing): the exact `_CRS` resource list `ufxsynopsys` expects, and whether
the Qualcomm lower filter `QcUsbFnSSFilter` (disabled in this image) is required for data vs. only
charger detection.

---

## 6. Recovery

If a UEFI change misbehaves, re-boot a known-good image (these are **not** in the repo; they live
in `C:\platform-tools`):

- `platina-INTEIRO-OK.img` — full-screen 1080×2280 build (touch + buttons + scale). **Use this.**
- `platina-BOTOES-OK.img` — older 1080×1920 build; do **not** use for recovery (smaller resolution).

For the driver, `instalar-toque-SEGURO.ps1` installs the plain touch/buttons driver with no probes.
