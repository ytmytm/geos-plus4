"""Install the read-only preview as the first application on a disposable D81."""
from pathlib import Path
from subprocess import run
from struct import pack

root = Path("build/dtopdesk")
out = root / "ca65"
code = (out / "preview.bin").read_bytes()
labels = {name: int(value, 16) for _, value, name in
          (line.split() for line in (out / "preview.lbl").read_text().splitlines())}
entry = labels[".preview"]
assert code[0x6c26-0x400:entry-0x400] == (out / "record07.bin").read_bytes()
header = bytearray((root / "info.bin").read_bytes())
header[68] = 0
header[69:75] = pack("<HHH", 0x400, 0x400+len(code), entry)
header[75:91] = b"DT P4 preview   "
cvt = bytearray(254)
cvt[0] = 0x83
cvt[3:19] = b"DTOPDESK P4".ljust(16, b"\xa0")
cvt[22] = 6
cvt[28:30] = pack("<H", 1+(len(code)+253)//254)
tag = b"SEQ formatted GEOS file V1.0"
cvt[30:30+len(tag)] = tag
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
