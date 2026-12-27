"""Reconstruct two pages of the 1581 overlay from relocated 1571 code."""
from pathlib import Path

out = Path("build")
source = (out/"iec1571.overlay").read_bytes()
target = (out/"iec1581.overlay").read_bytes()
with (out/"native-fixups.inc").open("w") as fixes:
    for offset in range(0x2bd, 0x4bd):
        if source[offset+0x1d] != target[offset]:
            print(f"    LoadB ${0x9000+offset:04x}, ${target[offset]:02x}", file=fixes)
