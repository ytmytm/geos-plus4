"""Install two fixed-size patches in the private boot image and verify the CVT."""
from pathlib import Path
from subprocess import run
import sys

out = Path("build")
original = (out/"desktop.cvt").read_bytes()
patched = (out/"desktop-sparse.cvt").read_bytes()
disk = bytearray(Path(sys.argv[1]).read_bytes())
for start, end in [(0x38be, 0x38e4), (0x4819, 0x4829)]:
    region = slice(0x2fa+start-0x1956, 0x2fa+end-0x1956)
    signature = original[region]
    assert disk.count(signature) == 1
    offset = disk.index(signature)
    disk[offset:offset+len(signature)] = patched[region]
image = out/"GEOS.D64"
image.write_bytes(disk)
check = out/"boot-desktop.cvt"
check.unlink(missing_ok=True)
run(["c1541", image, "-geosread", "DESK TOP", check], check=True)
assert check.read_bytes() == patched
