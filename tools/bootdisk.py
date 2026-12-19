"""Install fixed-size patches in the private boot image and verify the CVT."""
from pathlib import Path
from subprocess import run
import sys

out = Path("build")
original = (out/"desktop.cvt").read_bytes()
patched = (out/"desktop-sparse.cvt").read_bytes()
disk = bytearray(Path(sys.argv[1]).read_bytes())
# Some instruction sequences occur in two places on the clean disk.
# Follow the directory entry exported by c1541 to VLIR record zero.
geometry = [21]*17+[19]*7+[18]*6+[17]*5


def offset(ts):
    track, sector = ts
    assert 1 <= track <= 35 and sector < geometry[track-1]
    return (sum(geometry[:track-1]) + sector)*256


index = offset(original[1:3])
block = offset(disk[index+2:index+4])
assert len(original) == len(patched)
for i in range(original[508]):
    start = 0x2fa + i*254
    for j in range(254):
        if patched[start+j] != original[start+j]:
            assert disk[block+2+j] == original[start+j]
            disk[block+2+j] = patched[start+j]
    if disk[block] == 0:
        assert i+1 == original[508]
        break
    block = offset(disk[block:block+2])
(out/"fixtures").mkdir(exist_ok=True)
image = out/"fixtures/GEOS.D64"
image.write_bytes(disk)
check = out/"boot-desktop.cvt"
check.unlink(missing_ok=True)
run(["c1541", image, "-geosread", "DESK TOP", check], check=True)
assert check.read_bytes() == patched
