"""Select normal reset in Parobek and launch GEOS via the BASIC key table."""
from pathlib import Path
from vice_cart import launch_key
from subprocess import run, STDOUT
import sys
from setup_return import setup_return

reverse = "build/parobek-reverse.crt" in sys.argv
work = Path("build/parobek-reverse" if reverse else "build/parobek")
work.mkdir(exist_ok=True)
disk = work/"boot.d64"
disk.write_bytes(Path("build/GEOS.D64").read_bytes())
screen, desktop, loop = work/"basic.bin", work/"desktop.bin", work/"loop.bin"
for path in (screen, desktop, loop):
    path.unlink(missing_ok=True)
commands = ["break $ffe4", "g", "delete", 'keybuf "1"', "break $d90a", "g", "delete",
            f'bsave "{screen}" 0 $055f $0fe7', "> $ae 08", launch_key(34 if reverse else 18),
            setup_return(), "break $51a8", "g", "delete", f'bsave "{desktop}" 0 $814b $815c',
            "break $c2f6", "g", f'bsave "{loop}" 0 $8489 $8489', "quit"]
monitor = work/"boot.mon"
monitor.write_text("\n".join(commands+[""]))
with (work/"boot.log").open("w") as log:
    run([sys.argv[1], "-default", "-directory", Path("build/emulation/vice/data").resolve(),
         "-console", "+sound", "-warp", "-pal", *sys.argv[2:], "-drive8type", "1541",
         "-drive8truedrive", "+trapdevice8", "-8", disk.resolve(), "-initbreak", "reset",
         "-moncommands", monitor.resolve(), "-limitcycles", "120000000"],
        stdout=log, stderr=STDOUT, check=True, timeout=100)
data = screen.read_bytes()
titles = ["3-PLUS-1", "PAROBEK", "GEOS 3.53"] if reverse else ["3-PLUS-1", "GEOS 3.53", "PAROBEK"]
for slot, title in enumerate(titles):
    suffix = ("3-PLUS-1 " if not slot else title.split()[0])
    key = f"SYS{(1525,1578,1546)[slot]}: {suffix}".encode()
    # Parobek in C1 clears the earlier C2 greeting during normal reset.
    if not (reverse and slot == 2):
        assert bytes(ord(c) & 63 for c in f"{title} ON KEY F{slot+1}") in data[0xc00-0x55f:]
    offset = 8+sum(data[:slot])
    assert data[offset:offset+data[slot]] == key
assert desktop.read_bytes() == b"\xa8\x51DeskTop P/4 V2.0"
assert loop.read_bytes() == b"\x08"
print("F1/F2/F3", titles, "and DeskTop from 1541 A OK")
