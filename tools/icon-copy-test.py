"""Drive the DeskTop event loop through select, pick up and drop on B."""
from pathlib import Path
from subprocess import run, STDOUT
import sys
from setup_return import setup_return

vice, model = sys.argv[1:]
ext, track, block, border = {"1551": ("d64", 18, 357, 18),
                             "1571": ("d71", 18, 357, 18),
                             "1581": ("d81", 40, 1560, 39)}[model]
work = Path("build")/f"icon-copy-{model}"
work.mkdir(exist_ok=True)
source, target = work/"source.d64", work/f"target.{ext}"
original = Path("build/GEOS.D64").read_bytes()
source.write_bytes(original)
target.unlink(missing_ok=True)
run(["c1541", "-format", "target,42", ext, target], check=True)
disk = bytearray(target.read_bytes())
header = block*256
count = header+4*track if model != "1581" else header+256+16+6*(track-1)
assert disk[count+1+border//8] & (1 << (border%8))
disk[count] -= 1
disk[count+1+border//8] ^= 1 << (border%8)
disk[header+171:header+189] = bytes([track, border])+b"GEOS format V1.0"
disk[header+border*256+1] = 255
target.write_bytes(disk)

# Keep the real event dispatcher, icon hit tests, selection and copy handlers.
# Stop physical joystick sampling and supply decoded coordinates and edges.
commands = ["break $d90a", "g", "delete", "> $055d $08 $12", setup_return("S"),
            "break $c2f6", "g", "delete", "> $fb86 $60", "> $fb83 $60"]
steps = [("select", 220, 58), ("drag", 220, 58), ("drop", 291, 70)]
for name, x, y in steps:
    (work/f"{name}.bin").unlink(missing_ok=True)
    for button in (0, 128):
        commands += [f"> $0039 $20 ${x%256:02x} ${x//256:02x} ${y:02x}",
                     f"> $8505 ${button:02x}", "break $c2f6", "g", "delete",
                     "break $c2f6", "ignore 1 130", "g", "delete"]
    commands += [f'screenshot "{work}/{name}.png" 2', f'bsave "{work}/{name}.bin" 0 $0070 $0072']
monitor = work/"copy.mon"
monitor.write_text("\n".join(commands+["quit", ""]))
with (work/"vice.log").open("w") as log:
    run([vice, "-default", "-directory", "/usr/local/share/vice", "-console",
         "+sound", "-warp", "-c1", "build/geos.bin", "-ramsize", "256",
         "-memoryexphack", "2", "+trapdevice8", "-drive8type", "1541",
         "-drive8truedrive", "-8", source.resolve(), "+trapdevice9",
         "-drive9type", model, "-drive9truedrive", "-9", target.resolve(),
         "-initbreak", "reset", "-moncommands", monitor.resolve(),
         "-limitcycles", "480000000"], stdout=log, stderr=STDOUT, check=True, timeout=160)
assert source.read_bytes() == original
for name, flags in zip(("select", "drag", "drop"), (0x80, 0xc0, 0)):
    state = (work/f"{name}.bin").read_bytes()
    assert state[1] == flags, (name, state)
assert state[0] == 9
check = work/"copy.cvt"
check.unlink(missing_ok=True)
run(["c1541", target, "-geosread", "DESK TOP", check], check=True)
copy = bytearray(check.read_bytes())
expected = Path("build/desktop-sparse.cvt").read_bytes()
# Relocated links and unused bytes after each record's EOF can differ.
for i in (1, 19):
    copy[i:i+2] = expected[i:i+2]
assert len(copy) == len(expected) and copy[:762] == expected[:762]
pos = 762
records = 0
for blocks, used in zip(expected[508:762:2], expected[509:762:2]):
    if blocks:
        end = pos+254*(blocks-1)+used-1
        assert copy[pos:end] == expected[pos:end], records
        pos += 254*blocks
        records += 1
assert records == 6 and end == len(copy)
print(f"1541 -> {model} DeskTop icon copy, directory, header and six VLIR records OK")
