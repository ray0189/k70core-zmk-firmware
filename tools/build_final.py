"""Build + package the FINAL 85-key K70 ZMK firmware.

Uses the PROVEN C:/zmk/config board (APP header + 96 MHz clock + boot patches
that got ZMK running), but drops in the calibrated 85-key dts + keymap from
tools/cal_out/ (calibrate.py export). Packaging is identical to build_cal.py,
which produced a firmware that booted AND typed -- only the keymap differs
(real keys instead of calibration tokens). Offline only; does NOT flash.

Output: firmware/builds/final-<digest12>.bin
Run:    C:/zmk/.venv-k70/Scripts/python.exe -P tools/build_final.py
"""
from pathlib import Path
import os, subprocess, struct, sys, tempfile, shutil
sys.path.insert(0, str(Path(__file__).resolve().parent))
from flasher7 import ROOT, validate

ZMK = Path("C:/zmk")
PY = ZMK / ".venv-k70/Scripts/python.exe"
SDK = Path("C:/zephyr-sdk-0.17.0/arm-zephyr-eabi/bin")
SRC_CFG = ZMK / "config"
DST_CFG = ZMK / "config_final"
BOARD = "boards/corsair/k70core"
BUILD = ZMK / "build_k70_final"
CAL = Path(__file__).resolve().parent / "cal_out"
APP_RECORD = bytes.fromhex("415050001c1b012b0001000002000000")

env = dict(os.environ, ZEPHYR_BASE=str(ZMK / "zephyr"),
           ZEPHYR_SDK_INSTALL_DIR="C:/zephyr-sdk-0.17.0",
           ZEPHYR_TOOLCHAIN_VARIANT="zephyr")
env["PATH"] = str(PY.parent) + os.pathsep + os.environ["PATH"]


def run(*args):
    subprocess.run([str(a) for a in args], cwd=ZMK, env=env, check=True)


def prep():
    if DST_CFG.exists():
        shutil.rmtree(DST_CFG)
    shutil.copytree(SRC_CFG, DST_CFG)
    bdir = DST_CFG / BOARD
    (bdir / "k70core.dts").write_text((CAL / "k70core.dts").read_text(encoding="utf-8"), encoding="utf-8")
    (bdir / "k70core.keymap").write_text((CAL / "k70core.keymap").read_text(encoding="utf-8"), encoding="utf-8")
    print("prepared", DST_CFG, "with calibrated 85-key dts+keymap")


def build():
    if BUILD.exists():
        shutil.rmtree(BUILD)
    run("cmake", "-GNinja", "-S", "zmk/app", "-B", str(BUILD), "-DBOARD=k70core",
        "-DZephyr_DIR=C:/zmk/zephyr/share/zephyr-package/cmake",
        "-DZMK_CONFIG=" + DST_CFG.as_posix(), "-DWEST_PYTHON=" + PY.as_posix())
    run("cmake", "--build", str(BUILD))


def package():
    z = BUILD / "zephyr"
    image = bytearray((z / "zmk.bin").read_bytes())
    nm = subprocess.check_output([str(SDK / "arm-zephyr-eabi-nm.exe"), str(z / "zmk.elf")], text=True)
    addr = {s[2]: int(s[0], 16) for line in nm.splitlines() if len(s := line.split()) == 3}
    cfg = (z / ".config").read_text().splitlines()
    for opt in ("BOARD_K70CORE=y", "INIT_ARCH_HW_AT_BOOT=y", "FLASH_LOAD_OFFSET=0x8000",
                "USB_DEVICE_VID=0x1D50", "USB_DEVICE_PID=0x615E", "ZMK_USB=y",
                "ZMK_KSCAN_MATRIX_POLLING=y"):
        if "CONFIG_" + opt not in cfg:
            raise ValueError("missing config: " + opt)
    if not (addr["_vector_end"] <= 0x9000 and addr["__text_region_start"] == 0x9010
            and addr["__start"] | 1 == struct.unpack_from("<I", image, 4)[0]
            and len(image) <= 0x30000 and image[4096:4112] == APP_RECORD):
        raise ValueError("unexpected K70 layout (APP header / vectors)")
    # fault->ISP stub into the reserved diagnostic region at 0x8200 (same as build_cal)
    with tempfile.TemporaryDirectory() as tmp:
        obj = Path(tmp) / "checkpoint.o"; binr = obj.with_suffix(".bin")
        subprocess.run([str(SDK / "arm-zephyr-eabi-as.exe"), "-mcpu=cortex-m33", "-mthumb",
                        str(Path(__file__).with_name("checkpoint.S")), "-o", str(obj)], check=True)
        subprocess.run([str(SDK / "arm-zephyr-eabi-objcopy.exe"), "-O", "binary", "-j", ".text",
                        str(obj), str(binr)], check=True)
        stub = binr.read_bytes()
    if len(stub) >= 512 or any(image[512:1024]):
        raise ValueError("diagnostic region not free / stub too big")
    image[512:512 + len(stub)] = stub
    for i in (2, 3, 4, 5, 6):
        struct.pack_into("<I", image, 4 * i, 0x8201)
    struct.pack_into("<I", image, 28, -sum(struct.unpack_from("<7I", image)) & 0xffffffff)
    digest = validate(bytes(image))
    out = ROOT / "firmware/builds" / f"final-{digest[:12]}.bin"
    out.write_bytes(image)
    print("WROTE", out)
    print("sha256", digest)
    print("size", len(image))
    return out


if __name__ == "__main__":
    prep()
    build()
    package()
    print("BUILD_FINAL_DONE")
