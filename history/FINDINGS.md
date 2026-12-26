> ## ✅ WORKING FLASHER = `flasher7.py` (2026-12-26)
> **`tools/flasher7.py` is the proven flasher — the one that makes writes STICK.** Use it, not
> flasher.py..flasher6.py or flash-tool/flasher.py (those send data but don't reliably commit).
>
> ```
> python -P tools/flasher7.py <image.bin> --flash-sha256 <sha256-of-image> --expect ZMK
> ```
> Requirements that make it work:
> - Device must be in **stock-app or loader** state (NOT freshly jumped to BL via B+L — that breaks
>   the app→download setup). From loader (B+L) it also reflashes stock fine.
> - **Close SignalRGB AND iCUE first** (+ stop Corsair services). iCUE/SignalRGB grab the HID handle
>   the instant the device enumerates and cause `WriteFile (0x48F) device is not connected`. Run from
>   an **Administrator** shell so services can be stopped (flash-tool/flash_zmk.ps1 does this).
> - It does the full stock→loader transition, ACK-paced write (765+ reports), UNBIND + APPLY, then
>   observes the boot identity. `--expect ZMK` checks for 1D50:615E after apply.
>
> Proven results: 85-key ZMK flashed, stuck, booted (1D50:615E), typing verified. Stock reflashes to
> 1B1C:2B01 (sha b9420c35a4d0a9a056bd688ee71c9bf7525a0eb76c060a8db7f52a1e94eff8ae).
> **Recovery if a flash kills USB:** hold **B+L** while replugging → Corsair loader → reflash stock
> via flasher7, or let iCUE recover.

> Latest results in K70-REPORT.md. ZMK now flashed with the calibrated 85-key layout and typing
> correctly (was: partial input). Stock 1.4.21 restorable anytime. Earlier notes below are historical.

> **Read LIVE-STATUS.md first.** Historical notes below predate the failed ZMK boot. Automatic rollback is unproven. Do not use the old flash instructions.

# K70 CORE RGB TKL — ZMK custom firmware: findings

**Hardware:** Corsair K70 CORE RGB TKL. USB 1B1C:2B01. MCU: NXP LPC55S16 (Cortex-M33).
Flash: Corsair bootloader (BL) at 0x0–0x7FFF; app at 0x8000+. Vector checksum gate (first 8
vector words sum to 0; word at 0x1C is the checksum).

USB identities: **1B1C** = Corsair normal/stock. **1FC9:0022** = NXP ROM ISP (recovery).
**1D50** = ZMK (target, not yet reached).

## The flash path (combo-free, no SPI, no probe) — WORKS for committing
Corsair "Bragi" firmware-update protocol over the FF42 vendor-HID interface (1B1C MI_01,
usage_page 0xFF42 usage 0x1), 64-byte reports, report-id 0, magic 0x08. Opcodes:
SET=1, GET=2, UNBIND=5, WRITE_BEGIN=6, WRITE_CONT=7, OPEN_FILE=0x0d, APPLY=0x10.
Property op_mode = 0x03. **op_mode: 3=normal/running, 1=enter-update, 2=applied.**

### iCUE's EXACT sequence (from cap4.pcap, ground truth — firmware write-begin at OUT idx 5624)
```
op_mode=1 (0801030001) -> GET op_mode (080203) -> OPEN_FILE 3 (080d000300)
-> write-begin: 08 06 00 + <u32 LE total_len> + first 57 bytes   (channel byte = 0x00)
-> 3490x write-cont: 08 07 00 + 61 bytes each                     (all channel 0x00)
-> UNBIND (080501) -> APPLY (081000)
-> GET op_mode (080203) -> op_mode=2 (0801030002)
-> OPEN_FILE 0x24 (080d002400) -> OPEN_FILE 0x36 (080d003600)
-> op_mode=1 (0801030001) -> status polls (0802 5a/55/11/12/03/13/14)
-> op_mode=2 (0801030002) -> more polls
```
**Our chunking already matched iCUE exactly (57 begin / 61 cont, channel 0). Not the bug.**

### Our flashers
- **flasher4.py** — iCUE-faithful: full sequence + activation dance. `python -P flasher4.py <img>`.
  `SKIP_OPMODE2=1` env skips the op_mode changes that re-enumerate (cleanest commit for a
  later power-cycle test).
- flasher3.py — opcode-matched finalize (reads until matching opcode, drains stale 07 acks).
- flasher2/flasher.py — older (op_mode stopped-services / op_mode=3). Superseded.
- icue_fw.py / icue_extract.py / seq_full.py — pcap extractors for cap4.pcap.

## What is PROVEN
1. flasher commits custom code reliably: APPLY returns [0,16]; OPEN 0x24/0x36 return [0,13,6].
2. Custom code CAN boot: minimal runBootloader app booted once -> NXP ISP (1FC9),
   then blhost readback worked. So no signature validation blocks custom code on boot.
3. blhost works in ISP: `python -m spsdk.apps.blhost -u 0x1fc9,0x0022 -- <cmd>`
   (spsdk 3.15.0, Python312). get-property / flash / read / reset all Success.
4. ZMK is built clean (zmk-final.bin, 43448 B, SP=0x20003d28, reset=0x9e55, checksum valid).

## THE BLOCKER (current)
- **Any op_mode CHANGE re-enumerates the device when idle** -> immediate reboot -> falls back
  to STOCK before the activation dance (OPEN 0x24/0x36 + op_mode=1->poll->op_mode=2) can finish.
- iCUE avoids this because it is **continuously streaming RGB** (keeps the device busy/alive),
  so op_mode=2 does NOT re-enumerate mid-finalize.
- Result: our soft-reboot (op_mode=2) commits but boots stock; the new app only booted the one
  time by luck.
- Secondary suspicion: the BL may use a dual-slot / rollback scheme (writes inactive slot,
  picks which to boot). Needs BL disassembly (flash 0x0-0x7FFF, read via ISP) to confirm.
- ZMK canary (runBootloader at the very start of __start) did NOT fire -> BL is not even
  launching ZMK's entry. High reset vector (0x9e55) was also rejected in tests, BUT those
  "rejections" are confounded by the same flaky commit/boot, so re-test once boot is reliable.

## NEXT STEPS (in priority order)
1. **True power-cycle test** (needs user): run `SKIP_OPMODE2=1 python -P flasher4.py mini-fixed.bin`,
   then physically unplug/replug. If -> 1FC9 (ISP): clean-commit + power-cycle is the reliable
   path; apply to ZMK. (USB disable/enable does NOT reset the MCU — must be physical.)
2. **RGB keepalive**: stream RGB frames continuously (second handle / interleaved) so op_mode
   changes don't re-enumerate; then replay iCUE's full dance intact.
3. If ZMK still won't boot after a reliable commit: give ZMK a LOW reset vector via a trampoline
   near 0x8000 (BL appears to want low entry), rebuild, re-test.
4. Dump the Corsair BL (0x0-0x7FFF) via ISP + blhost; disassemble to learn the exact
   boot-selection / activation logic (answers the dual-slot question definitively).

## Modified ZMK source (in C:\zmk, persists)
- `zephyr/arch/arm/core/cortex_m/reset.S` — __start has: (a) temp-MSP stack fix to 0x20010000
  for LPC55S16, (b) a **runBootloader CANARY** injected right after (REMOVE for a real build;
  it forces ISP). Guarded by CONFIG_SOC_LPC55S16.
- `zephyr/soc/nxp/lpc/lpc55xxx/soc.c` — clean (reverted debug markers).
- `config/boards/corsair/k70core/k70core_defconfig` — CONFIG_USE_DT_CODE_PARTITION=y.

## Constants
- runBootloader: ROM API tree ptr at 0x1301FE00; call [[0x1301FE00]] with r0=&arg,
  arg=0xEB110000 (ISP USB-HID). SP must be 0x20010000 (BL leaves lower SRAM banks off).
- Stock image: stock.bin (212888 B, SP=0x20010000, reset=0x8215,
  CRC32-MPEG2 whole=0xaa145768). In C:\Users\rayya\Music\New folder\ORIGINAL firmware - do not edit\.
- Device-side: NO signature/hash sent to device in the capture (host-side only in iCUE).
