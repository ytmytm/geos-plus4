"""Install patches without reallocating sectors in the private boot image and verify the CVT."""
from pathlib import Path
from subprocess import run
import sys

out = Path("build")
original = (out/"desktop.cvt").read_bytes()
patched = (out/"desktop-sparse.cvt").read_bytes()
disk = bytearray(Path(sys.argv[1]).read_bytes())
# Some instruction sequences occur in two places on the clean disk.
# Follow the directory entry exported by c1541 to the affected VLIR records.
geometry = [21]*17+[19]*7+[18]*6+[17]*5


def offset(ts):
    track, sector = ts
    assert 1 <= track <= 35 and sector < geometry[track-1]
    return (sum(geometry[:track-1]) + sector)*256


header = offset(original[19:21])+2
assert disk[header:header+254] == original[254:508]
disk[header:header+254] = patched[254:508]
index = offset(original[1:3])
assert len(original) == len(patched)
for record in (0, 4):
    link = index+2+record*2
    block = offset(disk[link:link+2])
    entry = 508+record*2
    blocks, last = original[entry:entry+2]
    assert patched[entry] == blocks
    start = 762 + 254*sum(original[508:entry:2])
    for i in range(blocks):
        size = 254 if i+1 < blocks else last-1
        assert disk[block+2:block+2+size] == original[start:start+size]
        if i+1 == blocks:
            assert disk[block:block+2] == bytes([0, last])
            disk[block+1] = patched[entry+1]
            size = disk[block+1]-1
        disk[block+2:block+2+size] = patched[start:start+size]
        start += 254
        if i+1 < blocks:
            block = offset(disk[block:block+2])
(out/"fixtures").mkdir(exist_ok=True)
image = out/"fixtures/GEOS.D64"
image.write_bytes(disk)
check = out/"boot-desktop.cvt"
check.unlink(missing_ok=True)
run(["c1541", image, "-geosread", "DESK TOP", check], check=True)
assert check.read_bytes() == patched
