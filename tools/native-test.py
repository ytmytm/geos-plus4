"""Use the Plus/4 KERNAL M-W loader and GEOS IEC vectors on native formats."""
from pathlib import Path
from subprocess import run, STDOUT
import sys
from iec_workspace import workspace

vice, model = sys.argv[1:]
ext, tracks, sectors = {"1571": ("d71", 70, 17), "1581": ("d81", 80, 40)}[model]
work = Path("build")/model
work.mkdir(exist_ok=True)
disk = work/f"test.{ext}"
disk.unlink(missing_ok=True)
run(["c1541", "-format", "test,42", ext, disk], check=True)
image = bytearray(disk.read_bytes())
image[2] = 65
image[-254] = 66
disk.write_bytes(image)
replacement = bytearray(image)
replacement[-254] = 92
other = work/f"second.{ext}"
other.write_bytes(replacement)
flags = ["-D", "D81"] if model == "1581" else []
drive = Path(f"build/drive{model}.bin")
fixture = work/"transfer.bin"
last = (sectors-1)*256+tracks
run(["ca65", *flags, "-D", f"PAYLOAD={drive.stat().st_size}", "-D", f"LAST={last}",
     "src/tests/native-test.s", "-o", work/"transfer.o"], check=True)
run(["ld65", "-C", "src/tests/native-test.cfg", work/"transfer.o", "-o", fixture,
     "-Ln", work/"transfer.lbl"], check=True)
labels = {name.lstrip("."): value for _, value, name in
          (line.split() for line in (work/"transfer.lbl").read_text().splitlines())}
result = work/"result.bin"
result.unlink(missing_ok=True)
monitor = work/"boot.mon"
tables = "\n".join(f"> ${addr:04x} {data.hex(' ')}" for addr, data in workspace())
monitor.write_text(f"""break $d90a
g
delete
bank ram
load "build/high.prg" 0
> $cedb 0a
> $cee0 {9 if model=="1571" else 10:02x}
{tables}
bload "{drive}" 0 $5306
bload "{fixture}" 0 $2000
bload "build/iec{model}.overlay" 0 $9000
bload "build/common.bin" 0 $96d2
bank default
break ${labels["exchangeMedia"]}
g $2000
delete
attach "{other}" 8
break ${labels["done"]}
g
delete
bank ram
bsave "{result}" 0 $5000 $53ff
quit
""")
with (work/"vice.log").open("w") as log:
    run([vice, "-default", "-directory", "/usr/local/share/vice", "-console", "+sound",
         "-warp", "-c1", "build/geos.bin", "+trapdevice8", "-drive8type", model, "-drive8truedrive",
         "-8", disk.resolve(), "-initbreak", "reset", "-moncommands", monitor.resolve(),
         "-limitcycles", "24000000"], stdout=log, stderr=STDOUT, check=True, timeout=60)
data = result.read_bytes()
assert data[512:522] == bytes.fromhex("02 00 00 00 00 25 00 00 00 00"), data[512:522]
if model == "1581":
    assert data[522] == 0x29, data[522]
assert data[768:] == replacement[-256:], data[768:774]
assert other.read_bytes() == replacement
image[-254] += 1
assert data[:512] == image[:256]+image[-256:]
assert disk.read_bytes() == image
print(model, "turbo, first and last sectors, physical write, verify, renumber, restart and media change OK")
