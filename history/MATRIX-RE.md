# K70 key-matrix reverse engineering (offline) — 26 Dec 2026

Goal: find the TRUE electrical matrix so ZMK's keymap is correct.
All findings below come from static disassembly of the stock app
(firmware/stock/stock.bin, load 0x8000) and the bootloader
dump (D:\...\K70_bootloader_0x0-0x8000.bin). No hardware was flashed.

## Confirmed electrical fundamentals
- **Rows (6):** P0_0, P0_1, P0_2, P0_3, P0_4, P0_6. Stock GPIO init at
  0x2B2B4 configures exactly these as outputs. A row is scanned by driving
  it LOW via GPIO **CLR0 = 0x4008E280**, then restored HIGH via **SET0 =
  0x4008E200** (port-0 set/clear registers).
- **Columns:** read as inputs, **active-low with pull-ups** — a pressed key
  pulls its column line LOW while its row is driven LOW. Diode direction =
  **row2col**. Column reads use the port-0 byte registers (base 0x4008C000)
  via helper 0x2398 (bootloader) / word PIN0 reads in the app.

## Ground-truth key positions (from bootloader B+L check @ 0x0DCC)
The loader reads two exact intersections to detect the recovery combo:
| Physical key | Row pin | Column pin |
|---|---|---|
| **B** | P0_4 | P0_20 |
| **L** | P0_3 | P0_23 |
These are hard anchors for calibration. They also prove the current ZMK map
is wrong (it had K and End at these intersections).

## Open question: the full column set / matrix size
- The ZMK config currently assumes columns P0_13..P0_25 (13 cols). 6×13 = 78
  positions, but a TKL has ~87 keys — so either there are MORE columns
  (e.g. P0_13..P0_27, or some on port 1) or more structure. **Unconfirmed.**
- The stock scanner doesn't use a simple per-pin read loop we could read off
  quickly (it appears to read PIN0 as a word + mask, possibly with PINT
  interrupts), so the exact column list is best settled EMPIRICALLY (below).

## Other map (for later phases, not the matrix)
- Logical-index → HID-usage table at **0x31E94**; translator loads it at
  0x292A2. This is the LOGICAL ordering, NOT the physical wiring (that was
  the earlier wrong assumption).
- Special combo checks (factory/BIOS etc.) at ~0x9030, 0xA61C, 0xB77C.
- LED/SPI bit-bang at ~0x1B054: control bits on P0_10/13/14/15, SPI on
  P0_7/8/9 — relevant to the future RGB phase, not keys.

## Recommended next step — empirical calibration (handoff §10)
Static RE confirmed rows + method + 2 anchors; the exact column set is faster
and more reliable to get from the hardware. Plan:
1. **Calibration firmware** (from the working 96 MHz matrix baseline): drive
   the 6 known rows, read a SUPERSET of candidate columns (all P0_13..P0_31,
   plus P1 candidates), and report the fired (row,col) coordinate over a
   channel that does NOT type characters (raw/HID report), so pressing keys
   can't scramble the screen. This discovers the true column set directly.
2. **Calibration app** (local GUI): shows a TKL layout, highlights one key at
   a time, user presses it, app records its (row,col), detects duplicates,
   allows skip/revisit, saves progress, and generates the ZMK .dts + .keymap.
3. Review, then (with explicit permission) flash the calibration firmware and
   do the hands-on press-every-key pass, B+L recovery ready.

Everything through step 2 is offline. No flashing without the user's OK.
