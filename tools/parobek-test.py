"""Select normal reset in Parobek C2 and launch GEOS C1 via the BASIC key table."""
from pathlib import Path
from subprocess import run, STDOUT
import sys
from setup_return import setup_return

work = Path("build/parobek")
work.mkdir(exist_ok=True)
disk = work/"boot.d64"
disk.write_bytes(Path("build/GEOS.D64").read_bytes())
screen, desktop, loop = work/"basic.bin", work/"desktop.bin", work/"loop.bin"
for path in (screen, desktop, loop):
    path.unlink(missing_ok=True)
commands = ["break $ffe4", "g", "delete", 'keybuf "1"', "break $d90a", "g", "delete",
            f'bsave "{screen}" 0 $055f $0fe7', "> $ae 08", "> $055d 08 12",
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
for slot, (title, key) in enumerate((("3-PLUS-1", b"SYS1525: 3-PLUS-1 "),
                                     ("GEOS 3.53", b"SYS1578\r"),
                                     ("PAROBEK", b"SYS1546: PAROBEK"))):
    assert bytes(ord(c) & 63 for c in f"{title} ON KEY F{slot+1}") in data[0xc00-0x55f:]
    offset = 8+sum(data[:slot])
    assert data[offset:offset+data[slot]] == key
assert desktop.read_bytes() == b"\xa8\x51DeskTop P/4 V2.0"
assert loop.read_bytes() == b"\x08"
print("3-PLUS-1 F1, GEOS C1 F2, Parobek VIA C2 F3 and DeskTop from 1541 A OK")
