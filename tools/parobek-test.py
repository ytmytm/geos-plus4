"""Select normal reset in Parobek and launch GEOS via the BASIC key table."""
from pathlib import Path
from subprocess import run, STDOUT
import sys
from setup_return import setup_return

reverse = "build/parobek-reverse.crt" in sys.argv
work = Path("build/parobek-reverse" if reverse else "build/parobek")
work.mkdir(exist_ok=True)
disk = work/"boot.d64"
disk.write_bytes(Path("build/GEOS.D64").read_bytes())
screen, desktop, loop = work/"basic.bin", work/"desktop.bin", work/"loop.bin"
typed = work/"typed.bin"
for path in (screen, desktop, loop, typed):
    path.unlink(missing_ok=True)
commands = ["break $ffe4", "g", "delete", 'keybuf "1"', "break $d90a", "g", "delete",
            f'bsave "{screen}" 0 $055f $0fe7', "> $ae 08",
            # Dispatch F2 or F3 through the KERNAL and wait for BASIC to
            # consume the whole definition before sending Return separately.
            f"> $0700 a2 {2 if reverse else 1:02x} 20 2c dc 4c 0a d9",
            "break $d90a", "ignore 1 8000", "g $0700", "delete",
            f'bsave "{typed}" 0 $0c00 $0fe7', r'keybuf "\n"',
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
# KEY stores eight lengths at $055F and concatenated PETSCII at $0567.
offset = 8+sum(data[:3])
for slot, key in enumerate((b'SCNCLR\r', b'DSAVE"', b'RUN\r', b'LIST\r', b'HELP\r'), 3):
    actual = data[offset:offset+data[slot]]
    assert actual == key, (slot+1, actual, key)
    offset += data[slot]
command = "SYS1546: GEOS" if reverse else "SYS1578: GEOS"
assert bytes(ord(c) & 63 for c in command) in typed.read_bytes()
assert desktop.read_bytes() == b"\xa8\x51DeskTop P/4 V2.0"
assert loop.read_bytes() == b"\x08"
print("KEY 1-8", titles, "and DeskTop from 1541 A OK")
