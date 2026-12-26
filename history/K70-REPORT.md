# K70 USB breakthrough | 26 December 2026

**Final state: restored to Corsair 1.4.21 with SignalRGB restarted.**
The 96 MHz ZMK matrix build booted and sent keypresses, but the user
observed incorrect characters and many missing keys. Normal typing
requires further work. No automatic rollback was seen.

## What changed the outcome

1. The Corsair loader at 0x5666 reads an APP record from 0x9000.
   A missing marker or ff ff version pair suppresses the application
   jump. Both initial ZMK builds put executable code there. The board
   now reserves the record through 0x900f and starts text at 0x9010.
2. SignalRGB produced interfering HID traffic. With it closed, the stock
   application acknowledged mode 1 but stayed in application mode until
   the additional 64-byte OUT beginning 00 01 03 00 03 was replayed.
   Loader mode 3 was confirmed separately. Each packet is acknowledged
   before the next. APPLY triggers a new enumeration.
3. A standalone probe and two instrumented builds allowed exact flash
   comparisons and fault reporting without a hardware probe.
4. Both USB-only and physical-scanner builds enumerated at 96 MHz.

## USB-only result

Windows detected 1D50:615E, release 0x0401, with two HID interfaces named
K70 CORE ZMK. This is the first confirmed ZMK USB enumeration. The test
used an empty mock scanner. It cannot type or establish physical key mapping.

## Live evidence

* isp-entry-effd6edc3605.bin reached NXP ROM ISP. Readback at 0x8000
  matched all 4608 bytes. A custom image can be written and executed.
* zmk-usb-72b648cee31c.bin failed even with no GPIO scanner.
* checkpoint-usb_enable-00f98467c34b.bin matched readback for 44888 bytes.
  The diagnostic at SRAM 0x2000c000 reported IPSR 4, CFSR 0x82 and
  MMFAR 0x12bc0. That is the HID_0 string in this ELF. A fault reached
  the ROM trap before the normal usb_enable checkpoint.
* Replacing the HID string lookup with a board-only direct device reference
  still produced a precise bus fault. checkpoint-fault-usb-42bc061239e0.bin
  matched all 44896 bytes. IPSR 5, CFSR 0x8200, BFAR 0xbf084298,
  PC 0xe55e, LR 0x11765 in the Zephyr timeout list. The literal at
  0xe568 was 0x20000044. The wrong address matches instruction bytes
  at 0xe560. The earlier lookup fault alone did not establish its cause.
* checkpoint-fault-usb-db4c81038d49.bin reached ZMK after switching
  to the internal 96 MHz CPU clock, keeping 16 MHz for USB, and disabling
  flash prefetch. These changes were tested together. No single cause
  has been isolated. 731 ACKs, one APPLY and ZMK after about two seconds.
  See cp-fault-usb-20261226-164628.log. SHA-256
  db4c81038d492b0b5aa3ac52b395ff45a55945d3e30e792a5dd7dfe7f22dccb5.

## Reproduction and recovery

Use python -P tools/build_k70.py then python -P tools/build_fault.py usb
or matrix. Both 96 MHz fault-instrumented variants enumerated successfully. tools/build_checkpoint.py was for the earlier ELF.
The fault vectors save diagnostics to 0x2000c000 and enter ISP.
The matrix build uses polling, six row outputs and thirteen column inputs.
The logical key order still requires physical validation.

Recovery is manual. Hold B + L while reconnecting for five seconds,
then release. The loader is 1B1C:2B01 revision 0003, two interfaces.
Close SignalRGB before programming. Stock 1.4.21 is verified against
the backup and returns revision 0104 with four interfaces.

## Matrix test, 16:53 London time

Flashed checkpoint-fault-matrix-2cf7e26a6c73.bin (46504 bytes).
SHA-256 2cf7e26a6c730cba966ef5d5e2a3249b5169fc3a8c3e29411d46525b8a0d0f35.
The loader acknowledged 763 reports and APPLY. Windows detected ZMK
at 1D50:615E with keyboard and consumer control HID devices, both OK.
See cp-fault-matrix-20261226-165350.log. No readback of this image.
Physical key mapping remains unverified. This supersedes the USB-only
status above. B + L recovery remains available at power-up.
The active keymap omits the two unverified rows, including Space and
arrow keys. Test letters and numbers without spaces first. Even if they
work, this build does not yet provide the full keyboard layout.

## Physical mapping and next experiment

There are 6 x 13 = 78 scan positions. Nine are assigned &none, leaving
69 distinct output bindings. The stock logical keycode list was treated
as an electrical matrix, which is demonstrably wrong. The loader detects
B + L at the pair of pin intersections P0_4/P0_20 and P0_3/P0_23.
The test map assigns K and End there. This establishes the mismatch
without identifying which of those intersections is B.

The six outputs are P0_0,1,2,3,4,6. The assumed inputs are P0_13 through
P0_25. This cannot cover a conventional full TKL layout by itself. The
next step is to verify the full scan topology, not assume two extra rows.
tools/matrix_worksheet.py is a local click-only worksheet for the tested
matrix build. It converts selected outputs to tentative scan positions.
It cannot distinguish disabled bindings from unscanned switches.
Use a diagnostic with unique position outputs for every intersection
before finalizing the transform. Do not use the worksheet with stock.
No LED or ZMK Studio functionality has been verified.

## Restoration, 16:56 London time

B + L entered loader 0.3.4. All 3491 reports and APPLY acknowledged.
Windows returned to 1B1C:2B01, four interfaces, revision 0104. GET 13
reported 01 04 15 (1.4.21), GET 14 reported 00 03 04. Both Windows
keyboard interfaces were OK. The user confirmed stock. SignalRGB was
restarted. See attempt-20261226-165644.log. No post-restore dump taken.
