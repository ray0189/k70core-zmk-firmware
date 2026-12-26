# Corsair K70 CORE RGB TKL → ZMK custom firmware

This folder is a **ZMK board definition** for the Corsair K70 CORE RGB TKL, built
from the reverse-engineering of the stock firmware. It is a **v0 scaffold** — the
structure and the known hardware facts are in place; the parts marked `TODO` get
finalized by building and testing (see "Stages" below).

## Plain-English overview
A keyboard's firmware does three jobs: (1) **scan the keys**, (2) **drive the RGB
LEDs**, (3) **talk to the PC over USB**. ZMK (an open-source keyboard firmware built
on the Zephyr OS) already does all three — we just have to describe *this* keyboard's
wiring to it. That description is what the files here are.

## The chip and wiring we proved (from the firmware dump)
- **MCU:** NXP LPC55S16 (ARM Cortex-M33). Supported by Zephyr as `lpcxpresso55s16`.
- **Key matrix:** scanned by the MCU over GPIO.
  - Rows (drive): `PIO0_0, PIO0_1, PIO0_2, PIO0_3, PIO0_4, PIO0_6` — **6 confirmed**.
    (The matrix table is 8 rows; rows 7–8 are not cleanly identifiable from the
    binary — see Stage 2. `PIO0_10` and `P1_13`, which looked like rows, are actually
    **LED-driver reset/enable lines**.)
  - Columns (sense): `PIO0_13 … PIO0_25` — **13**, with internal pull-ups.
- **RGB LEDs:** Flexcomm5 as **SPI master** (~10 MHz) → two **Lumissil IS31FL3743A**
  drivers. SCK=`P0_7`, MOSI=`P0_8`, MISO=`P0_9`; chip-selects `P1_14`, `P1_15`
  (active-low, bit-banged). Reset = write `0xAE` to register `0x2F`.
- **Storage:** external SPI-NOR flash on Flexcomm8/HS-SPI (`P1_2` SCK / `P1_3` MISO /
  `P0_26` MOSI / `P1_1` CS) — usable as ZMK's settings partition.
- **USB:** full-speed device.  **SWD debug:** `P0_11`/`P0_12`.

## Two known risks (be honest)
1. **ZMK on LPC55 is uncharted.** Zephyr supports the SoC, but ZMK usually targets
   nRF52/RP2040/STM32. Expect SoC/HAL plumbing work in the build bring-up.
2. **The IS31FL3743A needs a Zephyr driver.** Zephyr ships an `is31fl3733` LED driver;
   the 3743A is close but SPI — likely a small custom/adapted driver.

## Stages (what happens, in order)
- **Stage 0 — build toolchain.** ZMK builds either (a) in the cloud via GitHub Actions
  (no local install — recommended) or (b) locally with the Zephyr toolchain (big
  install). *Decision needed.*
- **Stage 1 — compile a minimal build** (USB + 6 known rows + 13 cols, LEDs off).
  Goal: it enumerates as a USB keyboard and most keys work. This is also the first
  thing we flash — only *after* the recovery hatch (below) is proven.
- **Stage 2 — safe pin discovery** (`k70core_diag.conf`). Find rows 7–8 **without
  blind output probing** (see that file). Flash, press keys, read the (row,col) log.
- **Stage 3 — LEDs.** Bring up the SPI + IS31FL3743A driver.
- **Stage 4 — recovery hatch + final.** Bake a "reboot-to-ROM-ISP" key combo in, so
  the board is always recoverable, then enable ZMK Studio.

## Recovery (the safety gate — before ANY flash)
Once we overwrite the Corsair app, today's I+S+P recovery combo is gone. So the custom
firmware must carry its own escape hatch: a held-combo that writes the ROM "enter ISP"
bits and resets (the mechanism the stock app used at `0xacd4`). We verify recovery by
reflashing the **known-good backup** via ROM ISP *before* trusting any custom build.
Backups: `D:\K70 Firmware Backup\FULL DUMP via ISP\` and the project folder.
