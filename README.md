# K70 CORE RGB TKL UK | Working release f6724a5bf79a

**Installed and owner-confirmed on 26 December 2026.** No action is needed on the working keyboard.

[Install & flash (easy)](INSTALL.md) · [Keyboard guide](K70-KEYBOARD-GUIDE.md) · [How we built it](PROCESS.md) · [Roadmap](ROADMAP.md) · [Technical handoff](diffed.md)

Built on **[ZMK Firmware](https://zmk.dev)** ([zmkfirmware/zmk](https://github.com/zmkfirmware/zmk)) and the Zephyr RTOS. See [Credits and license](#credits-and-license).

## The final firmware

[final-f6724a5bf79a.bin](firmware/builds/final-f6724a5bf79a.bin) is the packaged 114,452-byte ZMK application for this wired UK K70 CORE TKL. It goes in the application slot starting at 0x8000. Preserve the Corsair loader. The image does not contain the bootloader, live Studio settings or Windows lighting effects.

SHA-256
~~~text
f6724a5bf79ab6e71a11a6f89a496ceca0301a2c193210f13192d3718a227c30
~~~

| Folder | Contents |
|---|---|
| firmware/builds | Only the working UK application |
| firmware/stock | Original Corsair 1.4.21 used to derive both maps |
| compiled | Generated 87-position board, device tree, build configuration, ELF and linker map |
| source | Board source and module, modified ZMK and Zephyr files, patches and revisions |
| tools/controls | UK layout generator, decoded map, controls driver and focused tester |
| tools/signalrgb-plugin | Working K70Core.js plugin, LED map and generator |
| tools/cal_out | Earlier calibration inputs used by the build. The 85-key file here is an intermediate stage. |
| history | Earlier investigation notes and logs. These record past states and may contain obsolete instructions. |

## Check the package offline

Run from this folder in PowerShell. Neither command flashes the keyboard.

~~~powershell
python -B -P verify_release.py
python -B -P tools/flasher7.py firmware/builds/final-f6724a5bf79a.bin
~~~

Use the stock application only as a reference or for approved recovery. The chip-specific ISP backup stays at D:/K70 Firmware Backup/FULL DUMP via ISP. The flasher checks it before hardware writes. Close iCUE and SignalRGB and disconnect Studio before any approved flash. B + L during reconnect requests the loader. Recovery is not guaranteed.

## Flash or recover

### Easiest: the app (no command line)

Double-click **`Flash-GUI.bat`** to open a simple window with two buttons — **Flash custom firmware** and **Recover to stock**. First time only, see the 3-minute setup in **[INSTALL.md](INSTALL.md)**.

Close iCUE and SignalRGB first, then hold **B + L while reconnecting USB** to enter loader mode, and click a button. It verifies each image by SHA-256 and shows progress and a green/red result.

### Command line

~~~powershell
py flash.py --push      # flash the custom UK ZMK firmware
py flash.py --recover   # restore the original Corsair firmware
~~~

Or double-click **FLASH.bat** for a text menu. Same SHA-256 checks.

## Credits and license

This project stands on the shoulders of:

- **[ZMK Firmware](https://zmk.dev)** — [github.com/zmkfirmware/zmk](https://github.com/zmkfirmware/zmk) (MIT). The keyboard firmware framework this board port is built on. All the heavy lifting of USB HID, keymaps, ZMK Studio and the behavior system is ZMK's.
- **[Zephyr RTOS](https://www.zephyrproject.org/)** (Apache-2.0) — the underlying real-time OS and NXP LPC55S16 hardware support.
- **NXP** MCUXpresso SDK HAL for the LPC55S16.

The original code in this repository (the board definition, the LED/controls drivers, the SignalRGB plugin, the layout generators and tools) is released under the **MIT License** — see [LICENSE](LICENSE). It inherits ZMK's and Zephyr's licenses for their respective files.

`firmware/stock/stock.bin` is **Corsair's proprietary K70 CORE firmware** (Moog v1.4.21), included only so owners of this exact keyboard can recover their own device. It is Corsair's property, is **not** covered by this repo's license, and is not authorized for any other use or redistribution. See [NOTICE](NOTICE).

> Not affiliated with or endorsed by Corsair. "K70" and "iCUE" are Corsair trademarks. Use at your own risk — flashing custom firmware can brick hardware.
