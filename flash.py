#!/usr/bin/env python3
"""K70 CORE firmware flasher - friendly two-way tool.

  1) PUSH  : flash the custom UK ZMK firmware onto the keyboard.
  2) RECOVER: put the original Corsair firmware back (un-brick / go stock).

Both use the proven flasher7 engine and verify the image by SHA-256 before
sending. The Corsair bootloader at address 0 is never touched, so this is
reversible: if a flash goes wrong, just run RECOVER.

Usage:
    python flash.py              # interactive menu
    python flash.py --push       # flash custom firmware
    python flash.py --recover    # flash stock Corsair firmware
    python flash.py --push --yes # skip the confirmation prompt

Run it with a Python that has the 'hid' module (the system Python, not a
project venv). On Windows you can also just double-click FLASH.bat.
"""
import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FLASHER = HERE / "tools" / "flasher7.py"

CUSTOM = {
    "name": "Custom UK ZMK firmware (final-f6724a5bf79a)",
    "image": HERE / "firmware" / "builds" / "final-f6724a5bf79a.bin",
    "sha256": "f6724a5bf79ab6e71a11a6f89a496ceca0301a2c193210f13192d3718a227c30",
    "expect": "ZMK",
}
STOCK = {
    "name": "Original Corsair firmware (Moog_App_v1.4.21) - RECOVERY",
    "image": HERE / "firmware" / "stock" / "stock.bin",
    "sha256": "b9420c35a4d0a9a056bd688ee71c9bf7525a0eb76c060a8db7f52a1e94eff8ae",
    "expect": "stock",
}

LINE = "=" * 60


def have_hid():
    try:
        import hid  # noqa: F401
        return True
    except Exception:
        return False


def choose():
    print(LINE)
    print("  K70 CORE firmware flasher")
    print(LINE)
    print("  1) PUSH    - flash the custom UK ZMK firmware")
    print("  2) RECOVER - flash the original Corsair firmware")
    print("  q) quit")
    while True:
        pick = input("\n  Choose 1, 2 or q: ").strip().lower()
        if pick in ("1", "push", "p"):
            return CUSTOM
        if pick in ("2", "recover", "r", "stock"):
            return STOCK
        if pick in ("q", "quit", "exit", ""):
            return None


def main():
    ap = argparse.ArgumentParser(description="Flash the K70 custom or stock firmware.")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--push", action="store_true", help="flash the custom UK ZMK firmware")
    g.add_argument("--recover", "--stock", dest="recover", action="store_true",
                   help="flash the original Corsair firmware")
    ap.add_argument("--yes", action="store_true", help="skip the final confirmation")
    args = ap.parse_args()

    if not FLASHER.exists():
        sys.exit(f"[x] Cannot find the flasher engine at {FLASHER}")
    if not have_hid():
        sys.exit("[x] The 'hid' module is missing in this Python.\n"
                 "    Run with your system Python, e.g.:  py flash.py\n"
                 "    (or install it:  py -m pip install hidapi)")

    target = CUSTOM if args.push else STOCK if args.recover else choose()
    if target is None:
        print("Nothing flashed."); return
    if not target["image"].exists():
        sys.exit(f"[x] Firmware image not found: {target['image']}")

    print("\n" + LINE)
    print(f"  Flashing: {target['name']}")
    print(f"  Image   : {target['image'].name}")
    print(LINE)
    print("\n  BEFORE YOU START:")
    print("   - Close iCUE and SignalRGB completely (they grab the device).")
    print("\n  PUT THE KEYBOARD IN LOADER MODE:")
    print("   1. Unplug the keyboard's USB cable.")
    print("   2. Hold down the B key and the L key.")
    print("   3. While still holding them, plug the USB back in.")
    print("   4. Release B and L.")
    print("\n  (If anything ever goes wrong, run this tool again and pick")
    print("   RECOVER to return to the original Corsair firmware.)")

    if not args.yes:
        go = input("\n  Done the B+L replug and ready to flash? (y/N): ").strip().lower()
        if go not in ("y", "yes"):
            print("Cancelled - nothing flashed."); return

    cmd = [sys.executable, "-P", str(FLASHER), str(target["image"]),
           "--flash-sha256", target["sha256"], "--expect", target["expect"]]
    print(f"\n  Running: {' '.join(cmd)}\n")
    rc = subprocess.run(cmd).returncode
    print("\n" + LINE)
    if rc == 0:
        print("  [OK] Flash finished. The keyboard should reboot by itself.")
        if target is CUSTOM:
            print("       It comes back as 'K70 CORE ZMK' with white lights.")
        else:
            print("       It is back on the original Corsair firmware; open iCUE.")
    else:
        print(f"  [x] Flasher exited with code {rc}.")
        print("      Make sure iCUE/SignalRGB are closed and you did the B+L")
        print("      replug, then try again. RECOVER restores stock if needed.")
    print(LINE)
    sys.exit(rc)


if __name__ == "__main__":
    main()
