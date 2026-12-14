"""Create, read and delete a multi-sector sequential GEOS file on three transports."""
from pathlib import Path
from subprocess import run, STDOUT
import sys

work = Path("build/files")
work.mkdir(exist_ok=True)
fixture = work/"transfer.bin"
run(["ca65", "src/file-test.s", "-o", work/"transfer.o"], check=True)
run(["ld65", "-C", "src/iec-test.cfg", work/"transfer.o", "-o", fixture,
     "-Ln", work/"transfer.lbl"], check=True)
done = (work/"transfer.lbl").read_text().split()[1]
image = Path("build/GEOS.D64").read_bytes()
flags = []
for number, kind in enumerate(("1551", "1541", "0", "0"), 8):
    flags.extend([f"+trapdevice{number}", f"-drive{number}type", kind])
    if kind != "0":
        disk = work/f"{number}.d64"
        disk.write_bytes(image)
        flags.extend([f"-drive{number}truedrive", f"-{number}", disk.resolve()])
commands = ["break $d90a", "g", "delete", "> $0600 $52", "> $055d $08 $12",
            "break $c2f6", "g", "delete", f'bload "{fixture}" 0 $2000']
for unit in (10, 9, 8):
    (work/f"{unit}.bin").unlink(missing_ok=True)
    pattern = bytes((i*37+unit) & 255 for i in range(509))
    src = work/f"data{unit}.bin"
    src.write_bytes(pattern)
    commands.extend([f"> $4fff ${unit:02x}", f'bload "{src}" 0 $5000',
                     "fill $5300 $58ff $ff", "fill $5900 $59ff $00",
                     f"break ${done}", "g $2000", "delete", "bank ram",
                     f'bsave "{work}/{unit}.bin" 0 $5300 $5808', "bank default"])
monitor = work/"files.mon"
monitor.write_text("\n".join(commands+["quit", ""]))
with (work/"vice.log").open("w") as log:
    run([sys.argv[1], "-default", "-directory", "/usr/local/share/vice", "-console",
         "+sound", "-warp", "-ramsize", "256", "-memoryexphack", "2",
         "-c1", "build/geos.bin", *flags, "-initbreak", "reset",
         "-moncommands", monitor.resolve(), "-limitcycles", "300000000"],
        stdout=log, stderr=STDOUT, check=True, timeout=110)
for unit in (10, 9, 8):
    data = (work/f"{unit}.bin").read_bytes()
    assert data[1280:] == bytes(8)+b"\x05", (unit, data[1280:])
    assert data[768:1277] == (work/f"data{unit}.bin").read_bytes(), unit
    assert data[1277:1280] == b"\xff"*3
    assert data[4:144] == data[516:656], unit
    assert sum(data[4:144:4])-sum(data[260:400:4]) == 4, unit
    print(f"#{unit} GEOS 509-byte SaveFile, FindFile, ReadFile, DeleteFile and BAM restored OK")
