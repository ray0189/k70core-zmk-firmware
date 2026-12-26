# K70 CORE TKL SignalRGB checkpoint, 26 December 2026

Installed final-5dcc010f1336.bin, SHA256
5dcc010f1336401e8c0ea6116931721b3c28584f25afb53e7492f92f3c21b1a9.
All 859 reports and APPLY acknowledged. ZMK appeared with keyboard, consumer
and vendor FF70/70 collections. No flash readback. Owner confirmed whole-board
red, green, blue, then white after traffic stopped. SignalRGB 2.5.86 loaded
Documents/WhirlwindFX/Plugins/K70Core.js and the owner confirmed live control.
No keyboard bindings changed. Individual positions remain to be checked visually.

## Wiring and mapping

The stock stock.bin uses flash base 0x8000. The grid at 0x31E94
holds stock key codes. The routine at 0x21D1C selects key records from
0x31FB0 + 8 * code with some regional exceptions. Records point into the
LED ID list at 0x3134C. Function 0x21194 uses 7 bytes per LED at 0x313AC,
three chip/channel pairs and a flag. It also copies ID 78 to 88.
tools/signalrgb-plugin/generate.py joins these to tools/cal_out/mapping.json.
The 85 calibrated labels plus three ISO/ANSI positions cover 93 of 96 stock
outputs. Grouping of Space, right Shift, top right and regional keys is
provisional. Three unassigned outputs are left off while streaming.
The plugin samples each position independently. layout.json stores the name,
canvas coordinates and zero-based offsets in the 396-byte PWM frame.

## Transport

Windows HID writes use a zero report prefix and 64 payload bytes.
K7, sequence byte, chunk 0 through 6, then 60 PWM bytes (36 used in chunk 6).
Only complete frames wake a low-priority worker. It writes register 1 of page
0x50 on both chips. Chunk 255 releases to white. Traffic loss restores white
after about 1.2 seconds. No USB debug logging or typing reports are needed.

## Reproduction in the existing workspace

Run C:/zmk/.venv-k70/Scripts/python.exe -P tools/build_signalrgb.py from
C:/K70-Project. It uses build_final.py and the modified Zephyr legacy HID
core.c plus C:/zmk/config/boards/corsair/k70core/drivers/led_strip.
The archive includes those files and the working build, not the full SDK.
Keep the white backup. Flash only with explicit approval and close iCUE
and SignalRGB first. B + L during reconnect enters the Corsair loader.

Use plain python -P tools/signalrgb-plugin/generate.py after mapping edits.
Copy K70Core.js to the Documents/WhirlwindFX/Plugins folder and restart
SignalRGB. Mapping changes need no flash. test_colors.py needs SignalRGB
closed. test_receiver.py uses Unicorn in .analysis_lib and the exact binary
above. The fixture was generated with mock device.color returning x,y,255.
It tests malformed length, skipped chunks, complete PWM and explicit release.
The emulator stubs the semaphore wakeup. Real hardware verified timed fallback.
