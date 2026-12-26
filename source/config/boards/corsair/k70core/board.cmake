# WHAT THIS DOES (plain English): how the built firmware reaches the keyboard.
# We flash over the chip's ROM ISP (entered by the recovery key-combo), writing the
# binary to the app slot at 0x8000 with NXP's blhost — no debugger cable needed:
#   blhost -p COMx write-memory 0x8000 build/zephyr/zmk.bin
# (A debugger runner would need SWD wired to P0_11/P0_12.)
