# How we got the K70 running on ZMK

This records the route to the working UK image. For daily use, see the [keyboard guide](K70-KEYBOARD-GUIDE.md).

## 1. Establish a repeatable update and recovery path

We used a real iCUE capture to identify the Corsair Bragi update sequence. We checked the difference between sending data and receiving an acknowledgement, confirmed loader mode separately, and waited for USB to return after APPLY. SignalRGB and iCUE could interfere with HID access. A patched stock image proved an application could be updated. The original chip dump stayed separate for recovery. See [early findings](history/FINDINGS.md) and [the final flash log](uk-flash.log).

## 2. Get the bootloader to launch ZMK

The loader checks for an APP record at 0x9000. Early images placed code there. We reserved the record, linked the application at 0x8000 and placed code after the record at 0x9010. The Cortex-M33 startup also needed to handle state inherited from the loader. The 96 MHz build finally enumerated as ZMK. [The boot report](history/K70-REPORT.md) records that breakthrough and the temporary return to stock.

## 3. Recover typing

The loader's B and L checks provided two known switches. We tested six rows and candidate columns and recovered 17 column lines. The first 85-position layout exposed a shifted Z row and missing UK keys. We kept those calibration inputs for comparison. [Matrix investigation](history/MATRIX-RE.md)

## 4. Turn on the LEDs

We traced the two LED controllers to Flexcomm5, attached the missing SPI clock and probed both chips. The successful variant uses function page 0x52, scaling page 0x51 and PWM page 0x50. Both chips lit white. [White-light milestone](history/RGB-WHITE.md)

## 5. Connect SignalRGB

A separate HID collection FF70/70 carries seven reports per frame for 396 PWM channels. The driver commits complete frames and restores white after roughly 1.2 seconds without one. Corsair's LED table at 0x313AC and key lookup at 0x31FB0 supplied the wiring map. Red, green, blue, timed white and live effects were confirmed. The lighting map is independent of Studio. [SignalRGB notes](history/SIGNALRGB.md)

## 6. Enable browser remapping

Studio needed USB serial, physical positions, more working memory and persistent storage. We enabled two extra SRAM banks and reserved 0x30000 through 0x37FFF for LittleFS. Esc + F12 unlocks Studio. COM3 returned the first 85 positions. [Studio notes](history/STUDIO.md)

## 7. Restore the UK switches and controls

The final generator combines the six-by-seventeen stock table at 0x31E94 with the HID translation at 0x3A514. It excludes alternate regional positions, restores both UK ISO keys and adds media and dial press. The resulting [87-position map](tools/controls/stock-uk.json) replaces the duplicate-binding workaround. The encoder reads P1_28 and P0_13. Lock lights use P1_23, P1_17 and P1_10. The new settings path /settings/uk1 keeps older remaps separate.

## 8. Verify the installed build

All 1,877 reports and APPLY were acknowledged. The keyboard returned as ZMK with keyboard, media, mouse, RGB and serial interfaces. Studio unlocked and returned 87 positions. SignalRGB loaded the plugin and the owner confirmed operation. The package hash matches the upload log. We did not read the installed flash back or record a separate pass for every key, dial mode and settings persistence.

## Rebuild in the existing Windows workspace

The source snapshot depends on the external ZMK workspace, Zephyr SDK 0.17.0, build venv, CMake and Ninja. It is not a standalone SDK. The original USB capture, device dump and live Studio settings are outside this package.

1. Work from a copy to preserve the checksums. Compare [source revisions](source/west-revisions.txt) with C:/zmk. The supplied source/config corresponds to C:/zmk/config. The generated compiled/board directory is for inspection.
2. In a clean matching workspace, restore the modified files from source/zmk and source/zephyr under the respective repositories, or apply the corresponding patch once. The working PC already contains these edits. Preserve any newer work before restoring files.
3. Run the following from the release copy. The script regenerates C:/zmk/config_controls and C:/zmk/build_k70_controls. It does not flash. The controls flag selects the UK layout.

~~~powershell
C:/zmk/.venv-k70/Scripts/python.exe -B -P tools/build_studio.py --controls
~~~

4. Look for the packaged final image under firmware/builds. Validate its actual filename with tools/flasher7.py without write flags. Check any hash difference before considering a flash. Never program the ELF or raw linker output directly.
5. For a live read-only check, disconnect Studio in the browser and tap Esc + F12. Run the command below, then reconnect the browser once the port is released.

~~~powershell
C:/zmk/.venv-k70/Scripts/python.exe -B -P tools/studio_check.py --controls
~~~
