"""Offline by default. Only program a verified K70 while its loader is identified."""
from pathlib import Path
import sys
import time
import argparse
import re
import subprocess
import os
sys.path.insert(0, str(Path(__file__).resolve().parent))
from flasher6 import Link, validate, packets, select

ROOT = Path(__file__).resolve().parents[1]
BACKUP = Path("D:/K70 Firmware Backup/FULL DUMP via ISP")
PAIR = (0x1b1c, 0x2b01)
OTHER = {(0x1d50, 0x615e): "ZMK", (0x1fc9, 0x0022): "ISP"}


def identify(devices, serial):
    kinds = {OTHER[p] for d in devices if (p := (d['vendor_id'], d['product_id'])) in OTHER}
    kb = [d for d in devices if (d['vendor_id'], d['product_id']) == PAIR]
    if len(kinds) > 1 or (kinds and kb):
        raise RuntimeError("Ambiguous USB identities")
    if kinds:
        return kinds.pop(), None
    d = select(kb, None)
    if d and d["serial_number"].casefold() != serial.casefold():
        raise RuntimeError("Backup serial mismatch")
    if not d:
        return "absent", None
    rev = d["release_number"]
    interfaces = {v['interface_number'] for v in kb}
    if rev == 3 and interfaces == {0, 1}:
        return "loader", d
    if rev == 0x104 and interfaces == {0, 1, 2, 3}:
        return "stock", d
    return "unknown", None


class Session(Link):
    def __init__(self, hid, serial, clock=time):
        self.hid, self.serial, self.clock = hid, serial, clock
        self.start = clock.monotonic()
        self.applied = False
        self.last = None

    def log(self, msg):
        print(f"{self.clock.monotonic()-self.start:8.3f} {msg}", flush=True)

    def observe(self):
        state, d = identify(self.hid.enumerate(), self.serial)
        if state != self.last:
            self.log("USB " + state)
            self.last = state
        return state, d

    def wait_for(self, states, seconds):
        limit = self.clock.monotonic() + seconds
        stable = None
        while self.clock.monotonic() < limit:
            state, d = self.observe()
            if state in states and stable == state:
                return state, d
            stable = state
            self.clock.sleep(.2)
        raise RuntimeError("Timed out waiting for " + str(states))

    def attach(self, d):
        self.close()
        self.dev = self.hid.device()
        self.dev.open_path(d["path"])
        if self.dev.get_serial_number_string().casefold() != self.serial.casefold():
            raise RuntimeError("Opened keyboard serial mismatch")

    def enter(self):
        state, d = self.wait_for(("stock", "loader"), 3)
        if state == "stock":
            self.attach(d)
            self.log("Requesting update mode")
            try:
                self.exchange(bytes.fromhex("0801030001"))
            except OSError as err:
                self.log(f"Mode response unavailable: {err}")
                self.close()
                return self.wait_for(("loader",), 12)[1]
            self.close()
            self.clock.sleep(5.112)
            state, d = self.observe()
            if state == "stock":
                self.attach(d)
                self.exchange(bytes.fromhex("080203"), value=b"\x01")
                self.log("Mode 1 confirmed. Replaying cap4 endpoint 04 transition")
                # 00 is in the payload. HIDAPI needs a separate zero report ID.
                wire = bytes.fromhex("0001030003").ljust(64, b"\0")
                if self.dev.write(b"\0" + wire) != 65:
                    raise IOError("Short transition report")
                self.close()
            return self.wait_for(("loader",), 12)[1]
        return d

    def program(self, data):
        validate(data)
        d = self.enter()
        self.attach(d)
        self.exchange(bytes.fromhex("080203"), value=b"\x03")
        self.exchange(bytes.fromhex("080214"), value=bytes.fromhex("000304"))
        if self.observe()[0] != "loader":
            raise RuntimeError("Loader changed before OPEN")
        self.log("Loader confirmed. Opening firmware file")
        self.exchange(bytes.fromhex("080d000300"))
        for i, packet in enumerate(packets(data), 1):
            try:
                self.exchange(packet)
            except OSError as err:
                raise IOError(f"Packet {i} failed. No APPLY. {err}") from err
            if i % 100 == 0:
                self.log(f"{i} reports acknowledged")
        self.log(f"All {i} reports acknowledged")
        self.exchange(bytes.fromhex("080501"))
        self.log("APPLY once")
        self.applied = True
        try:
            self.exchange(bytes.fromhex("081000"))
            self.log("APPLY acknowledged")
        except OSError as err:
            self.log(f"APPLY uncertain: {err}")
        finally:
            self.close()
        self.clock.sleep(1.787)
        # Never issue stock configuration commands to a newly booted application.
        state, _ = self.wait_for(("ZMK", "stock", "ISP"), 20)
        self.clock.sleep(3)
        if self.observe()[0] != state:
            raise RuntimeError("USB state changed during verification")
        return state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("--flash-sha256")
    parser.add_argument("--expect", choices=("ZMK","ISP","stock"))
    args = parser.parse_args()
    data = args.image.read_bytes()
    digest = validate(data)
    print(len(data), "bytes", digest, flush=True)
    if args.flash_sha256 is None:
        print("Offline validation only")
        return
    if args.flash_sha256 != digest:
        parser.error("Digest mismatch")
    if os.name == "nt":
        tasks = subprocess.check_output(["tasklist.exe", "/fo", "csv", "/nh"])
        if b'"signalrgb.exe"' in tasks.lower():
            raise RuntimeError("SignalRGB is running and can interfere with K70 replies. Exit it before programming.")
    import hid
    serial = re.search(r"Unique ID\s*:\s*([0-9a-fA-F]{32})", (BACKUP/"README.txt").read_text()).group(1)
    stock = next((ROOT/"firmware/stock").glob("*.bin")).read_bytes()
    dump = next(BACKUP.glob("*full*.bin")).read_bytes()
    if dump[32768:32768+len(stock)] != stock or dump[:32768] != next(BACKUP.glob("*bootloader*")).read_bytes():
        raise RuntimeError("Backup mismatch")
    expected = args.expect or ("stock" if data == stock else "ZMK")
    if (data == stock) != (expected == "stock"):
        raise ValueError("Unexpected stock image selection")
    session = Session(hid, serial)
    try:
        state = session.program(data)
        session.log("Observed " + state + ". No flash readback.")
        if state != expected:
            raise RuntimeError("Unexpected boot identity")
    finally:
        session.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"Stopped: {exc}")

