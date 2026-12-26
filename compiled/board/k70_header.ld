/* Reserve the Corsair application record after the vector table.
 * Little-endian VID/PID and custom version 0.1.0. */
. = __rom_start_address + 0x1000;
LONG(0x00505041)
LONG(0x2b011b1c)
LONG(0x00000100)
LONG(0x00000002)
