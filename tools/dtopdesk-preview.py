"""Build the standalone preview or the paired TopDesk system file."""
from pathlib import Path
from subprocess import run
from struct import pack
import sys

desktop = sys.argv[1:] == ["--desktop"]
root = Path("../dtopdesk" if desktop else "build/dtopdesk")
out = root / "ca65"
base = Path("build/topdesk") if desktop else out / "preview"
code = base.with_suffix(".bin").read_bytes()
labels = {name: int(value, 16) for _, value, name in
          (line.split() for line in base.with_suffix(".lbl").read_text().splitlines())}
entry = labels[".preview"]
if not desktop:
    assert code[0x6c26-0x400:entry-0x400] == (out / "record07.bin").read_bytes()
header = bytearray((root / "info.bin").read_bytes())
header[68] = 0
header[91:95] = bytes(4)
header[158:] = b"Plus/4 port based on DTopDesk64-EN 1.08a.\rOriginal by GEOSDev.\rPlus/4 by YTM/Elysium.".ljust(96, b"\0")
header[69:75] = pack("<HHH", 0x400, 0x400+len(code), entry)
header[75:91] = b"DT P4 preview   "
cvt = bytearray(254)
cvt[0] = 0x83
cvt[3:19] = b"DTOPDESK P4".ljust(16, b"\xa0")
cvt[22] = 6
cvt[28:30] = pack("<H", 1+(len(code)+253)//254)
tag = b"SEQ formatted GEOS file V1.0"
cvt[30:30+len(tag)] = tag
if desktop:
    assert len(code) <= 0x5c00-0x3400
    header[66:69] = bytes([0xc3, 4, 0])
    header[69:75] = pack("<HHH", 0x3400, 0x3400+len(code), entry)
    header[75:91] = b"TopDesk P/4 V2.2"
    cvt[0] = 0xc3
    cvt[3:19] = b"DESK TOP".ljust(16, b"\xa0")
    cvt[22] = 4
    cvt[23:28] = bytes([26, 12, 27, 19, 1])  # default GEOS clock
    Path("build/desktop-sparse.cvt").write_bytes(cvt+header+code)
    print(f"TopDesk ${entry:04X}, {0x5c00-0x3400-len(code)} bytes before accessory space")
    raise SystemExit
(root / "preview.cvt").write_bytes(cvt+header+code)
disk = root / "preview.D81"
disk.write_bytes(Path("build/GEOS.D81").read_bytes())
run(["c1541", disk, "-geoswrite", root/"preview.cvt"], check=True)
data = bytearray(disk.read_bytes())
track, sector = 40, 3
first = ((track-1)*40+sector)*256+2
while track:
    page = ((track-1)*40+sector)*256
    for pos in range(page+2, page+256, 32):
        if data[pos+3:pos+19] == cvt[3:19]:
            data[first:first+30], data[pos:pos+30] = data[pos:pos+30], data[first:first+30]
            disk.write_bytes(data)
            print(f"{disk} entry ${entry:04X}, {0x8000-0x400-len(code)} bytes to $8000")
            raise SystemExit
    track, sector = data[page:page+2]
raise SystemExit("Preview missing from directory")
