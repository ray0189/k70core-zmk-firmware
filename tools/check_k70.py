"""Offline K70 application checks. Never opens a USB device or modifies input."""
import argparse
from pathlib import Path
import struct
import hashlib

def inspect(data):
    if not 0x1010 <= len(data) <= 0x34000:
        raise ValueError("Expected a K70 app ending before the stock data at 0x3C000")
    sp, reset, *rest = struct.unpack_from("<8I", data)
    if not (0x20000000 < sp <= 0x20010000 and sp % 8 == 0):
        raise ValueError("Invalid initial stack")
    if not (reset & 1 and 0x8000 <= reset - 1 < 0x8000 + len(data) - 1):
        raise ValueError("Invalid Thumb reset address")
    record = data[0x1000:0x1010]
    if record[:3] != b"APP" or record[8:10] == b"\xff\xff":
        raise ValueError(f"Missing/invalid APP record at flash 0x9000: {record.hex()}")
    return sp, reset, record

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("--checksum-copy", type=Path, help="Write new file with corrected vector sum")
    args = parser.parse_args()
    data = bytearray(args.image.read_bytes())
    sp, reset, record = inspect(data)
    if args.checksum_copy:
        struct.pack_into("<I", data, 28, -sum(struct.unpack_from("<7I", data)) & 0xffffffff)
    if sum(struct.unpack_from("<8I", data)) & 0xffffffff:
        raise ValueError("Nonzero vector sum")
    if args.checksum_copy:
        with args.checksum_copy.open("xb") as output:
            output.write(data)
    print(f"{len(data)} bytes SP={sp:#x} reset={reset:#x} record={record.hex()} vector sum=0")
    print(hashlib.sha256(data).hexdigest())

if __name__ == "__main__":
    main()
