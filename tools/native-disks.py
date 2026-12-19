"""Install the paired DeskTop on empty native DOS volumes and allocate a border."""
from pathlib import Path
from subprocess import run

out = Path("build")
desktop = out/"desktop-sparse.cvt"
for model, ext, track, block, sector in [(1541, "d64", 18, 357, 18),
                                         (1571, "d71", 18, 357, 18),
                                         (1581, "d81", 40, 1560, 39)]:
    label = "geos 3.53,42" if model == 1541 else f"geos{model},42"
    path = out/f"GEOS.{ext.upper()}"
    path.unlink(missing_ok=True)
    run(["c1541", "-format", label, ext, path, "-geoswrite", desktop], check=True)
    image = bytearray(path.read_bytes())
    header = block*256
    count = header+4*track if track == 18 else header+256+16+6*(track-1)
    bitmap = count+1+sector//8
    mask = 1 << (sector%8)
    assert image[bitmap] & mask
    image[count] -= 1
    image[bitmap] ^= mask
    border = header+sector*256
    assert image[border:border+256] == bytes(256)
    image[border+1] = 255
    image[header+171:header+189] = bytes([track, sector])+b"GEOS format V1.0"
    path.write_bytes(image)
    check = out/f"desktop-{model}.cvt"
    check.unlink(missing_ok=True)
    run(["c1541", path, "-geosread", "DESK TOP", check], check=True)
    # DOS rewrites the directory entry and sector links on import.
    restored = bytearray(check.read_bytes())
    for i in (1, 19):
        restored[i:i+2] = desktop.read_bytes()[i:i+2]
    assert restored == desktop.read_bytes()
