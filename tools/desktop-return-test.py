"""Load GeoWrite on a protected D64, then observe EnterDeskTop at the first dialog."""
from pathlib import Path
from vice_cart import launch_key
import re
from subprocess import run, STDOUT
import sys
from setup_return import setup_return

vice, model = sys.argv[1:]
work = Path("build")/f"desktop-return-{model}"
work.mkdir(exist_ok=True)
flags = []
for unit, drive in enumerate((model, "1551" if model == "1541" else "1541"), 8):
    disk = work/f"{unit}.d64"
    disk.write_bytes(Path("build/GEOS.D64").read_bytes())
    flags += [f"+trapdevice{unit}", f"-drive{unit}type", drive, f"-drive{unit}truedrive",
              f"-attach{unit}ro", f"-{unit}", disk.resolve()]
commands = ["break $d90a", "g", "delete", "> $ae 08", launch_key(), setup_return("S"),
            "break $c2f6", "g", "delete",
            # GetFile with r6 = GeoWrite, r0L = 0. Stop at its actual entry.
            "> $0700 a9 40 85 0e a9 07 85 0f a9 00 85 02 20 08 c2",
            "> $0740 47 65 6f 57 72 69 74 65 00", "break $2b31", "g $0700", "delete",
            "break $c256", "g", "delete", "trace exec $cf6c",
            "break $51a8", "g $c22c", "delete", "break $c2f6", "g", "delete",
            # Options > BASIC immediately after DoPreviousMenu.
            "break $ce96", "g $5555", "delete", "break $d90a", "g", "quit"]
monitor = work/"reload.mon"
monitor.write_text("\n".join(commands+[""]))
trace = work/"reload.trace"
trace.write_text("")
with (work/"vice.log").open("w") as log:
    run([vice, "-default", "-directory", Path("build/emulation/vice/data").resolve(), "-console", "+sound",
         "-warp", "-c1", "build/geos.bin", "-ramsize", "256", "-memoryexphack", "2",
         *flags, "-initbreak", "reset", "-moncommands", monitor.resolve(),
         "-monlogname", trace.resolve(), "-monlog", "-limitcycles", "320000000"],
        stdout=log, stderr=STDOUT, check=True, timeout=100)
log = trace.read_text().lower()
assert re.search(r"\.c:2b31 .*\.c:c256 .*\.c:51a8 .*\.c:c2f6 ", log, re.S)
assert re.search(r"\.c:ce96 .*\.c:d90a ", log, re.S)
calls = re.findall(r"\.c:cf6c .*? a:(..)", log)
assert calls == ["90", "a0"] + ["90"]*70, calls
print(model, "read-only GeoWrite to DeskTop,", "one physical header check and 70 cache hits, DeskTop BASIC menu OK")
