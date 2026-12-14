"""Use the Plus/4 KERNAL M-W loader and GEOS IEC vectors on native formats."""
from pathlib import Path
from subprocess import run, STDOUT
import sys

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
flags = ["-D", "D81"] if model == "1581" else []
drive = Path(f"build/drive{model}.bin")
fixture = work/"transfer.bin"
last = (sectors-1)*256+tracks
run(["ca65", *flags, "-D", f"PAYLOAD={drive.stat().st_size}", "-D", f"LAST={last}",
     "src/native-test.s", "-o", work/"transfer.o"], check=True)
run(["ld65", "-C", "src/native-test.cfg", work/"transfer.o", "-o", fixture,
     "-Ln", work/"transfer.lbl"], check=True)
done = next(line.split()[1] for line in (work/"transfer.lbl").read_text().splitlines()
            if line.endswith(" .done"))
result = work/"result.bin"
result.unlink(missing_ok=True)
monitor = work/"boot.mon"
# Only the track limit differs in this isolated sector fixture.
monitor.write_text(f"""break $d90a
g
delete
bank ram
bload "{drive}" 0 $5306
bload "{fixture}" 0 $2000
bload "build/iec1541.overlay" 0 $9000
> $9573 ${tracks+1:02x}
bank default
break ${done}
g $2000
delete
bank ram
bsave "{result}" 0 $5000 $5208
quit
""")
with (work/"vice.log").open("w") as log:
    run([vice, "-default", "-directory", "/usr/local/share/vice", "-console", "+sound",
         "-warp", "+trapdevice8", "-drive8type", model, "-drive8truedrive",
         "-8", disk.resolve(), "-initbreak", "reset", "-moncommands", monitor.resolve(),
         "-limitcycles", "24000000"], stdout=log, stderr=STDOUT, check=True, timeout=60)
data = result.read_bytes()
assert data[512:] == bytes.fromhex("02 00 00 00 00 25 00 00 00"), data[512:]
image[-254] += 1
assert data[:512] == image[:256]+image[-256:]
assert disk.read_bytes() == image
print(model, "turbo, first and last sectors, physical write, verify, renumber and restart OK")
