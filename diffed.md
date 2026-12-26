# K70 CORE RGB TKL UK handoff | 26 December 2026

## Installed update

Build f6724a5bf79a was approved and flashed. All 1877 reports and APPLY acknowledged in uk-flash.log. No flash readback. ZMK returned keyboard, consumer, mouse and vendor RGB collections. COM3 unlocked via Esc + F12 and reported 87 positions. SignalRGB restarted and loaded K70Core.js. Next verify physical controls and persistence. Do not repeat the flash. The earlier state and flash directions below are historical.

## Previous checkpoint

Project root C:/K70-Project. Read this before older notes. The owner wants the original UK layout, dial, media, Fn and indicators working alongside SignalRGB and Studio. No hardware probe or opening the keyboard. Ask for explicit approval for each new image. Previous approval covered only the installed Studio build. Do not flash automatically. Leave the Corsair loader at 0 intact. Recovery is possible via holding B + L on replug but is never guaranteed.

**Installed** final-1efd0504a8e5.bin. Studio RPC on COM3 identified K70 CORE ZMK, unlocked with Esc + F12 and returned 85 positions. Keyboard, media and SignalRGB FF70/70 collections enumerated. SignalRGB loaded the plugin. Owner confirmed effects and RGB then white fallback on prior build 5dcc010f1336. Browser save persistence remains unconfirmed. See STUDIO.md and SIGNALRGB.md.

**New candidate built, NOT flashed** firmware/builds/final-f6724a5bf79a.bin, 114452 bytes, 52854 of 65536 RAM. SHA256 f6724a5bf79ab6e71a11a6f89a496ceca0301a2c193210f13192d3718a227c30. Ignore experimental 690f3218e5c2, superseded. The current keyboard still has the 85-position map.

## Stock firmware findings

stock.bin uses flash base 0x8000. tools/controls/layout.py verifies the source hash and directly decodes 102 entries at 0x31E94 via the stock HID conversion table at 0x3A514. See routines 0x29260 and 0x13714. It excludes empty, ANSI backslash and international 1 through 5 slots, and treats 0x7A as Fn, 0x7C as play/pause and 0x81 as dial press. The stock consumer dispatch at 0x13788 confirms mute, volume up/down and play/pause. This supersedes the earlier Print Screen guess. There are 87 unique positions including both top buttons. See tools/controls/stock-uk.json for coordinates, stock codes and bindings. Numbers are zero-based.

Row pins P0 [0,1,2,3,4,6]. Column pins P0 [14..25,27..31]. The logical table aligns with earlier calibration and B at R4C6 and L at R3C9. Physical assignments still need validation, especially AltGr vs Fn given old verify.json. ISO hash R3C12, ISO backslash R4C1, Right Shift R4C13, AltGr R5C7, Fn R5C8, Menu R5C9, media R0C14, dial press R0C15. No duplicate Z or Menu workaround. Leave old cal_out unchanged.

0x17644 and 0x19640 read P1_28 and P0_13 as a two-bit dial state. P1_12 and P1_26 at 0x15DD0 are layout identification inputs. At 0x21004 stock drives active-low Caps P1_23, Scroll P1_17, Win Lock P1_10. Quadrature direction and assumed four transitions per step need bench testing. No external SPI flash changes.

## Changes

C:/K70-Project/tools/build_studio.py --controls uses C:/zmk/config_controls and build_k70_controls. Uses separate /settings/uk1 in the existing LittleFS partition to avoid applying index-based 85-key settings. Existing Studio edits are not migrated. Source tools/controls/controls.c, layout.py, dts/bindings/k70-controls.yaml. C:/zmk/config/CMakeLists.txt includes the optional driver. Board drivers/led_strip/k70_signalrgb.c adds brightness scaling and redraw while retaining timeout. The SignalRGB JS plugin is unchanged and uses its own layout. tools/studio_check.py --controls expects 87 positions when unlocked.

Fn F1 Scroll Lock, F2 toggles an initially transparent Studio Profile layer, F3/F4 brightness, F5-F8 stop/previous/play/next, F9 Win Lock, F12 cycles volume, brightness, vertical scroll, horizontal scroll and zoom. Press dial for mute, lighting toggle, End or zoom reset. F2 is a local profile layer, not iCUE. No dial mode colour animation. Test layer occupies layer ID 3. Keep layer IDs intact. Features compiled, hardware unverified.

## Next steps

1. Ask owner to approve f6724a5bf79a and closing SignalRGB/iCUE. Disconnect Studio serial first. Owner holds B + L across USB reconnect for five seconds. Verify 1b1c:2b01 release 3. Use plain Python with hid, never the build venv for flashing. Only after approval run from C:/K70-Project

    python -u -P tools/flasher7.py firmware/builds/final-f6724a5bf79a.bin --flash-sha256 f6724a5bf79ab6e71a11a6f89a496ceca0301a2c193210f13192d3718a227c30 --expect ZMK

2. Check USB keyboard, consumer, mouse, RGB and CDC. Tap Esc + F12 and run C:/zmk/.venv-k70/Scripts/python.exe -P tools/studio_check.py --controls before the browser owns the port. Verify 87 positions. Then connect https://zmk.studio/ in Edge or Chrome.
3. Esc + F11 toggles Test. Win Lock light should blink. Use a focused tester only. F13 media, F14 dial press, F15 hash, F16 backslash, F17 right Shift, F18 AltGr, F19 Fn, F20 menu, F21 right Ctrl, F22 left Win, F23/F24 dial turns. Toggle off with Esc + F11. Verify normal typing, locks, volume direction and steps, mute, playback and SignalRGB. Test save and reconnect. If Fn or another control is wrong record only those positions and correct the generator. No global keyboard capture.
4. Rebuild with C:/zmk/.venv-k70/Scripts/python.exe -P tools/build_studio.py --controls and recheck the new hash. Fresh approval for any flash. Prior Studio recovery image SHA256 1efd0504a8e57735ca58dfa4c9d67ef89c3d5346b2bca377e39091f036491a0f. Backup K70-Studio-1efd0504a8e5.zip. Use the existing workspace with its Zephyr and ZMK patches.

Official reference https://www.corsair.com/uk/en/explorer/gamer/keyboards/k70-core-tkl/
Run python -P tools/controls/tester.py for the focused Windows test window. Only F13 through F24 are displayed. The source and binary snapshot K70-UK-f6724a5bf79a.zip depends on the existing ZMK workspace.
