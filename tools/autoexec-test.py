"""Install two tiny AUTO_EXEC files on a disposable disk and trace both launches."""
from pathlib import Path
from subprocess import run, STDOUT
import re
import sys
from setup_return import setup_return
from vice_cart import cartridge, launch_key, variant

suffix = sys.argv[2]
drive = {"D64": 1551, "D71": 1571, "D81": 1581}[suffix]
work = Path("build", f"autoexec-{variant or 'c1'}-{suffix}").resolve()
work.mkdir(exist_ok=True)
disk = work/f"test.{suffix}"
disk.write_bytes(Path(f"build/GEOS.{suffix}").read_bytes())

# Deliberately reverse alphabetical order. Each program destroys the original
# boot handoff (LDA #0 / STA $09E8) and returns through JMP EnterDeskTop.
for name, page in (("Z-FIRST", 0x40), ("A-SECOND", 0x41)):
    code = bytes.fromhex("a9 00 8d e8 09 4c 2c c2")
    cvt = bytearray(508)
    cvt[0] = 0x83
    cvt[3:19] = name.encode().ljust(16, b"\xa0")
    cvt[22:30] = bytes([14, 26, 12, 19, 13, 0, 2, 0])
    cvt[30:58] = b"SEQ formatted GEOS file V1.0"
    cvt[320:329] = bytes([0x83, 14, 0, 0, page, len(code), page, 0, page])
    path = work/f"{name}.cvt"
    path.write_bytes(cvt+code)
    run(["c1541", disk, "-geoswrite", path], check=True)

monitor, trace = work/"boot.mon", work/"trace"
trace.write_text("")
monitor.write_text(f"""break $d90a
g
delete
{launch_key()}
{setup_return()}
break $5c00
g
delete
trace exec $4000
trace exec $4100
trace exec $51a8
break $c2f6
g
g $c22c
g $cec1
quit
""")
with (work/"vice.log").open("w") as log:
    run([sys.argv[1], "-default", "-directory", Path("build/emulation/vice/data").resolve(),
         "-console", "+sound", "-warp", "-pal", *cartridge, "-drive8type", "0",
         "+trapdevice9", "-drive9type", str(drive), "-drive9truedrive",
         "-attach9ro", "-9", disk, "-initbreak", "reset", "-moncommands", monitor,
         "-monlogname", trace, "-monlog", "-limitcycles", "300000000"],
        stdout=log, stderr=STDOUT, check=True, timeout=100)
events = re.findall(r"\.c:(4000|4100|51a8|c2f6) ", trace.read_text().lower())
assert events == ["4000", "4100"] + ["51a8", "c2f6"]*3, events
print(suffix, "B AUTO_EXEC Z-FIRST, A-SECOND, DeskTop, EnterDeskTop and warm handler OK")
