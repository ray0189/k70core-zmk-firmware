"""K70 only. Default is offline validation. Hardware use requires --flash-sha256."""
import argparse
import hashlib
from pathlib import Path
import struct
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_k70 import inspect


def validate(data):
    inspect(data)
    if sum(struct.unpack_from("<8I", data)) & 0xffffffff:
        raise ValueError("Bad vector checksum")
    if data[0x1004:0x1008] != bytes.fromhex("1c1b012b"):
        raise ValueError("Wrong K70 model record")
    return hashlib.sha256(data).hexdigest()


def packets(data):
    yield b"\x08\x06\0" + struct.pack("<I", len(data)) + data[:57]
    for offset in range(57, len(data), 61):
        yield b"\x08\x07\0" + data[offset:offset+61]


def select(devices, serial):
    matches = [d for d in devices if
               (d["vendor_id"], d["product_id"], d["interface_number"],
                d["usage_page"], d["usage"]) == (0x1b1c, 0x2b01, 1, 0xff42, 1)]
    if not matches:
        return None
    if len(matches) != 1 or not matches[0].get("serial_number"):
        raise RuntimeError("Ambiguous keyboard or missing serial")
    if serial and serial != matches[0]["serial_number"]:
        raise RuntimeError("Keyboard identity changed")
    return matches[0]


class Link:
    dev = None
    serial = None

    def close(self):
        if self.dev is not None:
            dev, self.dev = self.dev, None
            dev.close()

    def connect(self):
        import hid
        self.close()
        if self.serial:
            time.sleep(1.6)
        for _ in range(60):
            d = select(hid.enumerate(0x1b1c, 0x2b01), self.serial)
            if d:
                self.serial = d["serial_number"]
                self.dev = hid.device()
                self.dev.open_path(d["path"])
                return
            time.sleep(.2)
        raise RuntimeError("K70 interface unavailable. No alternate device selected.")

    def exchange(self, msg, status=0, value=b""):
        report = b"\0" + msg.ljust(64, b"\0")
        if len(report) != 65 or self.dev.write(report) != 65:
            raise IOError("Short HID write")
        reply = bytes(self.dev.read(64, timeout_ms=4000))
        expected = bytes([0, msg[1], status]) + value
        if len(reply) != 64 or not reply.startswith(expected):
            raise IOError(f"Expected {expected.hex()}, got {reply[:8].hex() or 'timeout'}")
        return reply


def transfer(link, data):
    validate(data)
    def mode(n):
        link.exchange(bytes([8, 1, 3, 0, n]))
        link.connect()

    def poll(prop, current):
        expected = {3: bytes([current]), 0x11: b"\x1c\x1b", 0x12: b"\x01\x2b"}
        r = link.exchange(bytes([8, 2, prop]), 5 if prop in (0x5a, 0x55) else 0,
                          expected.get(prop, b""))
        if prop == 0x13:
            print("Reported version bytes", r[3:7].hex())

    link.connect()
    print("Entering update mode", flush=True)
    mode(1)
    poll(3, 1)
    link.exchange(bytes.fromhex("080d000300"))
    for count, packet in enumerate(packets(data), 1):
        try:
            link.exchange(packet)
        except Exception as exc:
            raise IOError(f"Packet {count} failed before APPLY. {exc}") from exc
    print(count, "packets acknowledged", flush=True)
    link.exchange(bytes.fromhex("080501"))
    print("Sending APPLY. Any disconnect from here leaves commit uncertain.", flush=True)
    link.exchange(bytes.fromhex("081000"))
    poll(3, 1)
    mode(2)
    for file_id in (0x24, 0x36):
        link.exchange(bytes([8, 13, 0, file_id, 0]), 6)
    mode(1)
    for prop in bytes.fromhex("5a551112031314"):
        poll(prop, 1)
    mode(2)
    for prop in bytes.fromhex("11129603010203131441"):
        poll(prop, 2)
    print("Captured exchange completed. Flash contents and boot remain unverified.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("--flash-sha256")
    args = parser.parse_args()
    data = args.image.read_bytes()
    digest = validate(data)
    print(len(data), "bytes", digest)
    if args.flash_sha256 is None:
        print("Offline only.", sum(1 for _ in packets(data)), "firmware reports")
        return
    if args.flash_sha256 != digest:
        parser.error("SHA-256 mismatch")
    link = Link()
    try:
        transfer(link, data)
    finally:
        link.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"Stopped. {exc}")
