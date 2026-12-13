"""Decode the two GEOS 1551 utility records as in ROM $E906/$E979."""
from pathlib import Path
from subprocess import run
import sys

source = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("../kicad-tcbm2sd/geos/tdisk 1551.usr")
data = source.read_bytes()
if source.suffix.lower() == ".d64":
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as tmp:
        cvt = Path(tmp) / "tdisk.cvt"
        run(["c1541", source, "-geosread", "TDISK 1551", cvt], check=True)
        data = cvt.read_bytes()[508:]

if len(data) != 508:
    raise SystemExit("Expected two 254-byte records")
code = bytearray()
errors = []
for pos in (0, 254):
    record = data[pos:pos+254]
    addr = int.from_bytes(record[:2], "little")
    if addr != 0x400 + len(code) or record[2] != 250:
        raise SystemExit("Unexpected TDISK record layout")
    checksum = 0
    for byte in record[:-1]:
        checksum += byte
        checksum = (checksum & 255) + (checksum >> 8)
    if checksum != record[-1]:
        errors.append(f"${addr:04X}: expected ${checksum:02X}, found ${record[-1]:02X}")
    code.extend(record[3:-1])
if errors:
    raise SystemExit(", ".join(errors))
out = Path("build/tdisk-0400.bin")
out.parent.mkdir(exist_ok=True)
out.write_bytes(code)
print(out, len(code), "bytes, $0400-$05F3")
