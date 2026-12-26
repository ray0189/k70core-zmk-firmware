# Corsair K70 CORE RGB TKL UK — How the keyboard works now

**Working build** `f6724a5bf79a` · **Installed** 26 December 2026 · **Layout** UK ISO, 87 Studio positions

The keyboard runs custom ZMK firmware over USB. ZMK handles typing, the dial, media keys and lock lights. SignalRGB supplies live lighting effects. ZMK Studio edits the key assignments. The keyboard can type and control volume with both apps closed.

## Everyday controls

On power-up the dial controls volume, lighting is at full brightness and Windows Lock is off. The separate media button plays or pauses. The Caps Lock and Scroll Lock lights follow the computer's lock state.

| Shortcut | What it does |
|---|---|
| Fn + F1 | Toggle Scroll Lock |
| Fn + F2 | Toggle the local Profile layer. It starts empty, so the keys behave normally until you assign overrides in Studio. |
| Fn + F3 / F4 | Decrease / increase lighting by 20 percentage points |
| Fn + F5 | Stop playback |
| Fn + F6 / F7 / F8 | Previous track / play or pause / next track |
| Fn + F9 | Disable or re-enable the left Windows key. The Windows Lock light shows the state. |
| Fn + F12 | Cycle through the five dial modes below |
| Esc + F12 | Unlock ZMK Studio |
| Esc + F11 | Enter or leave the diagnostic Test layer. The Windows Lock light blinks while active. |

For either Esc shortcut, tap both keys together within 80 milliseconds. If a control starts sending unusual function keys and the Windows Lock light is blinking, tap **Esc + F11** again.

### Dial modes

Each **Fn + F12** press advances one row, then wraps back to volume. There is no mode-colour indicator in this build. Reconnecting USB returns the dial to volume.

| Mode | Turning the dial | Pressing the dial |
|---|---|---|
| 1. Volume | Raise or lower system volume | Mute or unmute |
| 2. Brightness | Step between 0% and 100% | Switch between off and full brightness |
| 3. Vertical scroll | Scroll up or down | Send End |
| 4. Horizontal scroll | Scroll left or right | Send End |
| 5. Zoom | Send Ctrl + = or Ctrl + minus | Send Ctrl + 0 |

Applications decide how to handle scrolling, End and zoom shortcuts. Dial mode, brightness and Windows Lock are temporary runtime settings.

## Change keys with ZMK Studio

1. Open [ZMK Studio](https://zmk.studio/) in Chrome or Edge. Choose the USB connection.
2. Select the K70 serial port. It was **COM3** during testing and can change after reconnecting.
3. Tap **Esc + F12** together when prompted. The keyboard reported **K70 CORE TKL, 87 positions**.
4. Choose a layer and a key, assign its new action, then save. Test a small reversible change first.

The four layers are **UK** for regular typing, **Fn** for held shortcuts, **Profile** for optional overrides and **Test** for diagnostics. Preserve their order and the Fn binding while experimenting. Profile starts transparent, meaning it passes key presses to the layers below.

The new layout uses a separate settings file, `/settings/uk1`, on the keyboard. Earlier 85-position edits were not migrated. Save a change and reconnect USB to confirm persistence before investing time in a large remap. Future firmware updates or recovery may erase saved changes.

## Lighting with SignalRGB

The board starts white. SignalRGB automatically loads the custom plugin and sends per-key colours over a dedicated vendor HID interface. The keyboard keeps processing typing separately. If complete colour frames stop arriving for about 1.2 seconds, ZMK restores white at the current brightness. If the keys look dark, press **Fn + F4** several times.

- Installed plugin — `C:/Users/rayya/OneDrive/Documents/WhirlwindFX/Plugins/K70Core.js`
- Source — [K70Core.js](tools/signalrgb-plugin/K70Core.js)
- Lighting map — [layout.json](tools/signalrgb-plugin/layout.json)

Studio changes what a switch does. SignalRGB uses its own physical LED map. The plugin includes alternate regional positions, so its count can differ from Studio's. Changing a binding does not move a light.

## What changed under the hood

The project brought up ZMK at 96 MHz on the LPC55S16, preserved Corsair's loader at address zero and packaged the app at `0x8000` with the required APP marker at `0x9000`. The working lighting driver uses Flexcomm5 SPI and two 198-channel LED controllers. The USB device exposes keyboard, consumer media, mouse scrolling, RGB and Studio serial interfaces.

The first calibration covered 85 positions. A workaround shifted the Z row and duplicated Z and Menu. The current generator reads the stock logical table at `0x31E94` and the HID conversion table at `0x3A514`, then selects UK ISO entries and handles Fn, media and the dial press separately. The UK layout includes the backslash beside left Shift, hash beside Enter, right Shift, AltGr and Fn. Select a United Kingdom keyboard layout in Windows for the printed symbols to match.

| Hardware | Connection |
|---|---|
| Six matrix rows | P0 pins 0, 1, 2, 3, 4, 6 |
| Seventeen matrix columns | P0 pins 14–25 and 27–31 |
| Dial rotation | P1_28 and P0_13, read as a two-bit rotary encoder |
| Media button / dial press | Row 0, columns 14 / 15, counting from zero |
| Caps / Scroll / Windows Lock lights | P1_23 / P1_17 / P1_10, active low |

The [stock-derived UK map](tools/controls/stock-uk.json) lists each switch, matrix coordinate, Studio position and binding. [layout.py](tools/controls/layout.py) generates the layout. [controls.c](tools/controls/controls.c) implements the dial, lock lights and custom actions.

## Verification and troubleshooting

The loader acknowledged all 1,877 reports and the apply command. ZMK returned over USB, Studio unlocked and reported 87 positions, and SignalRGB loaded the K70 plugin. The owner confirmed the keyboard worked after flashing. There was no independent flash readback. Individual dial modes, every switch and saved remaps after power loss have not been separately recorded as verified.

For a focused control check, run `python -P tools/controls/tester.py` from `C:/K70-Project`. Focus the window, toggle Test with **Esc + F11**, then operate one control at a time. Only F13–F24 appear in the tester. Toggle Test off when finished.

| Test output | Control |
|---|---|
| F13 / F14 | Media button / dial press |
| F15 / F16 | UK hash / backslash |
| F17 / F18 / F19 | Right Shift / AltGr / Fn |
| F20 / F21 / F22 | Menu / right Ctrl / left Windows |
| F23 / F24 | Dial turns in opposite directions |

If Studio cannot connect, close any other tab or program using the serial port. For a read-only check, disconnect the browser, tap **Esc + F12**, then run the following from the project root.

~~~powershell
C:/zmk/.venv-k70/Scripts/python.exe -P tools/studio_check.py --controls
~~~

## Backups and recovery

- [Installed firmware](firmware/builds/final-f6724a5bf79a.bin)
- [UK firmware and source snapshot](K70-UK-f6724a5bf79a.zip)
- Previous Studio backup kept separately in C:/K70-Project/K70-Studio-1efd0504a8e5.zip
- [Flash log](uk-flash.log) and [technical handoff](diffed.md)

The installed image is 114,452 bytes. Its SHA-256 is `f6724a5bf79ab6e71a11a6f89a496ceca0301a2c193210f13192d3718a227c30`.

**Recovery only** — If normal USB startup fails, hold **B + L** while unplugging and reconnecting USB. Release after five seconds. This enters the Corsair loader. It does not reinstall firmware by itself. Close SignalRGB and iCUE, confirm loader `1b1c:2b01` revision 3, and obtain explicit owner approval before flashing a verified recovery image. Never overwrite the bootloader. Recovery is not guaranteed.
