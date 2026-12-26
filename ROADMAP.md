# K70 CORE custom firmware — the road from locked keyboard to custom ZMK

This is the whole journey, top to bottom: what we started with, every milestone,
how each problem was cracked, and where it stands now. Plain-English first,
technical detail underneath each step.

**End result:** a Corsair K70 CORE RGB TKL (UK ISO) running our own ZMK firmware —
typing, RGB, SignalRGB live control, browser remapping and a multi-mode volume dial —
with Corsair's bootloader left intact and a one-click recovery path to stock.

---

## 0. Where we started

- A **Corsair K70 CORE RGB TKL** keyboard, UK ISO layout.
- Locked down, running Corsair's stock **"Moog" firmware v1.4.21**.
- MCU: **NXP LPC55S16** (Arm Cortex-M33). USB id `1B1C:2B01`.
- No existing open-source firmware, no public ZMK board, no pinout — nothing to copy.

**Goal:** replace the stock firmware with our own, keep full control of lighting,
and never permanently brick the board.

---

## 1. Recon — understand the hardware before touching it

- Identified the MCU, USB ids and that the device exposes an **ISP/loader** reachable
  by holding **B + L while plugging in the USB**.
- Mapped the flash layout: **Corsair bootloader lives at address `0x0`** (we treat it
  as read-only and never overwrite it); the **application slot starts at `0x8000`**.
- Pulled and kept the stock image (`firmware/stock/stock.bin`) for both
  reverse-engineering and recovery.
- Disassembled the stock firmware to learn how it drives the matrix and the LEDs.

*Why it matters:* because the bootloader at `0x0` stays untouched, every flash is
reversible — a bad app image can always be replaced by re-flashing.

---

## 2. ZMK bring-up — our own firmware actually boots

- Created a custom **Zephyr/ZMK board** for the LPC55S16.
- Packaged our build to load at `0x8000` with the APP marker the loader expects, and
  added a small fault→ISP stub so a crash drops back to the loader instead of hanging.
- Built the proven flashing tool (**flasher7**) that talks to the loader over HID,
  verifies the image by SHA-256, and confirms the board's identity after flashing.
- First successful flash: the keyboard re-enumerated as **`1D50:615E` "K70 CORE ZMK"** —
  our firmware was running.

*Problem solved along the way:* a USB freeze on boot, fixed by the boot/clock patching
in the board definition.

---

## 3. Typing works

- Worked out the **key matrix** (6 rows, 17 columns) and wrote the keymap.
- Verified real typing (the classic `zxcvbnm` test came out clean).
- Five fiddly keys were parked for later (they came back properly in step 7).

---

## 4. RGB lighting — the hard one

Getting the LEDs to light took reverse-engineering and fixing **two** separate bugs.

- From the stock disassembly, established the LED hardware exactly:
  - LED data bus = **Flexcomm5 SPI** (`0x40096000`) on pins **P0_7/P0_8/P0_9**.
  - Two **IS31FL3743x** LED driver chips, each with its own chip-select
    (**CS1 = P1_14, CS2 = P1_15**), an enable line (**P1_13**) and a reset (**P0_10**).
- **Bug #1 — no clock.** Zephyr only attaches a clock to Flexcomm5 when it's a UART,
  not an SPI, so our SPI bus had no clock and the LEDs got nothing. Fixed by attaching
  the clock ourselves at early boot (`CLOCK_AttachClk`, with a 12 MHz fallback).
- **Bug #2 — wrong chip command set.** The chips are actually the **Variant A** family,
  not the Variant B we first assumed — so even with the clock fixed, the lights stayed
  dark. Fixed by adding a **runtime probe** that replays the stock self-test
  (`51 01 A5 5A` → read back `D1`), detects the real variant, and sends the matching
  opcodes (`52 / 51 / 50`).
- Result: **every key lit white** — hardware proof our firmware drives the lighting.

---

## 5. SignalRGB — live per-key control

- Added a **vendor HID interface** (`0xFF70`) so a PC app can stream colours to the board.
- Reverse-engineered the stock **key→LED mapping** tables to build an accurate layout.
- Wrote the **SignalRGB plugin** (`K70Core.js` + `layout.json`): it sends 396 channels
  (both chips) in framed chunks; if frames stop for ~1.2 s the firmware falls back to white.
- Confirmed **live, per-key control** from SignalRGB — red/green/blue/white and effects.

---

## 6. ZMK Studio — remap keys from the browser

- Enabled **ZMK Studio** support so key assignments can be edited live at
  [zmk.studio](https://zmk.studio/) over USB — no reflash needed.
- Unlock combo: **Esc + F12**. Reports **87 positions**, four layers
  (UK / Fn / Profile / Test); edits persist to an on-board settings partition.

---

## 7. UK ISO layout + the extras

- Rebuilt the keymap as a correct **UK ISO** layout generated from the stock tables —
  backslash beside left Shift, hash beside Enter, proper right Shift, AltGr and Fn.
  This also fixed an earlier calibration glitch (a duplicated Z / Menu key).
- Added a custom controls driver (`controls.c`) for everything beyond plain keys:
  - **Volume dial** (rotary encoder on P1_28 + P0_13) with **five modes**, cycled by
    **Fn + F12**: Volume · Brightness · Vertical scroll · Horizontal scroll · Zoom.
  - **Media button** and **dial-press** actions.
  - **Lock-state LEDs** (Caps / Scroll / Windows-lock).
  - An **Fn layer** of shortcuts (media, brightness, scroll-lock, Windows-lock toggle)
    and an **Esc + F11** diagnostic/test layer.

---

## 8. Package it up — this release

- Collected the working build, the stock recovery image, all source, build scripts,
  the SignalRGB plugin, the flashing/calibration tools, docs and full history into this
  folder, with a **`SHA256SUMS.txt`** and a **`verify_release.py`** integrity check.
- Added a friendly two-way flasher — **`flash.py` / `FLASH.bat`** — that can **push**
  the custom firmware or **recover** to stock, with the B+L steps built in.

---

## Where it stands

**Done and confirmed working:** custom ZMK firmware boots and types; RGB white;
SignalRGB live control; ZMK Studio remapping; UK ISO layout; 5-mode volume dial, Fn
shortcuts and lock lights. Corsair bootloader untouched; verified recovery image on disk.

**Confirmed but not exhaustively tested:** each individual dial mode, every single switch,
and whether Studio remaps survive a power-cycle. A quick pass with
`tools/controls/tester.py` ticks these off. No independent flash-readback was done.

---

## If anything goes wrong (recovery)

The Corsair bootloader at `0x0` is never overwritten, so the board can always be
restored:

1. Hold **B + L** while plugging in the USB (loader mode).
2. Run **`flash.py`** (or `FLASH.bat`) and choose **RECOVER** — it re-flashes the
   original Corsair firmware (`stock.bin`).
3. Alternatively, Corsair **iCUE** can recover the board the same way.

Always close **iCUE** and **SignalRGB** before flashing.
