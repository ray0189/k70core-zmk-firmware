# K70 RGB milestone 1 | 26 December 2026

Owner confirmed white LEDs with final-675997f9d529.bin (diagnostic).
USB logging on this build can expose key events. Prefer the clean build
for daily use after hardware verification. The saved logs contain RGB only.
The clean build final-75594ac7d74b.bin is packaged and offline-verified,
not flashed. The 85-key calibrated layout is unchanged.

The previous build already requested maximum brightness but forced B.
Stock at 0x184AE calls the 0x1B1D0 self-test. After enabling P1_13 and
pulsing P0_10, write 51 01 A5 5A then read D1 01 00 00 over Flexcomm5.
Both CS14 and CS15 returned A5 5A in bytes 2 and 3. Variant A confirmed.
Source clock 96 MHz, requested SPI 6 MHz, mode 0. 16 transfers, rc=0.
Send 52 2F AE then 52 00 09 and 52 01 FF. Scaling 51 01 + 198 FF.
PWM 50 01 + 198 FF. Both first scaling pairs read back FF FF.
Next milestone SignalRGB, then ZMK Studio, then five parked keys.
Preserve calibrated files in tools/cal_out and the original bootloader.
Explicit owner approval required per flash. B + L recovery is manual.
