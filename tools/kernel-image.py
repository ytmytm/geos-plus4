"""Split off the input area and fingerprint the 60 reusable kernel pages."""
from pathlib import Path

import sys

out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("build")
high = (out/"high.prg").read_bytes()
assert high[:2] == b"\x40\xbf" and len(high) == 2+0x3dc0
image = high[2:2+0x3c00]
(out/"resident.prg").write_bytes(high[:2]+image)
# Three running sums with end-around carry between bytes, as in warm.s.
a = b = c = carry = 0
for byte in image:
    carry, a = divmod(a+byte+carry, 256)
    carry, b = divmod(b+a+carry, 256)
    carry, c = divmod(c+b+carry, 256)
(out/"resident.sum").write_bytes(bytes((a, b, c)))
