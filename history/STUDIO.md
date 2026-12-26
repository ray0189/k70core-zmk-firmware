# K70 CORE TKL USB Studio candidate

The working SignalRGB-only backup is K70-SignalRGB-5dcc010f1336.zip.
The Studio build needs explicit owner approval before any flash.
It may format internal flash 0x30000 through 0x37fff on first mount.
This is the last 32 KiB of the previous application slot. Corsair recovery
or future firmware updates may erase these settings. No bootloader changes.

Use C:/zmk/.venv-k70/Scripts/python.exe -P tools/build_studio.py in C:/K70-Project.
The venv needs grpcio-tools, nanopb and pyserial. The script uses the existing
build_final packaging and separate config_studio and build_k70_studio trees.
Changes outside the project include the board module's k70_settings.c and
CMakeLists.txt, Zephyr cortex_m/reset.S to clock SRAM1 and SRAM2 at entry,
and ZMK src/settings/reset_settings_file.c using CONFIG_SETTINGS_FILE_PATH.
The physical layout uses the calibrated 85 positions. Three disabled layers
are available for Studio. Esc + F12 together within 80 ms unlocks the editor.
Key bindings are inherited unchanged from tools/cal_out/k70core.keymap.
The parked positions still need calibration. SignalRGB keeps its own HID.

After flashing check the keyboard, media, vendor FF70/70 and serial interfaces.
Run C:/zmk/.venv-k70/Scripts/python.exe -P tools/studio_check.py before
connecting the browser. It only queries identity, lock state and, if unlocked,
the physical layout. Use Chrome or Edge at https://zmk.studio/ and choose the
K70 serial port. Unlock with Esc + F12. Test one reversible edit, save,
reconnect and verify persistence, then restore the original binding and save.
Confirm typing and SignalRGB still work together. Do not run the serial test
while the browser owns the port.

## Hardware result
Build 1efd0504a8e5 flashed with owner approval. 1759 reports and APPLY
acknowledged. Keyboard, consumer and FF70/70 present. Studio RPC on COM3
returned K70 CORE ZMK locked, then unlocked, then K70 CORE TKL 85 positions.
Browser edits and save persistence still require verification.
