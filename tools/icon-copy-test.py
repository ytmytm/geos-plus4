"""Drive the DeskTop event loop through select, pick up and drop."""
from pathlib import Path
from vice_cart import launch_key
from subprocess import run, STDOUT
import sys
from setup_return import setup_return

vice, model = sys.argv[1:3]
reverse = "--reverse" in sys.argv
if reverse:
    assert model == "1571"
ext, track, block, border = {"1551": ("d64", 18, 357, 18),
                             "1571": ("d71", 18, 357, 18),
                             "1581": ("d81", 40, 1560, 39)}[model]
work = Path("build")/(f"icon-copy-{model}" + ("-reverse" if reverse else ""))
work.mkdir(exist_ok=True)
source, target = work/"source.d64", work/f"target.{ext}"
original = Path("build/fixtures/GEOS.D64").read_bytes()
source.write_bytes(original)
if reverse:
    target.write_bytes(Path("build/fixtures/GEOS.D71").read_bytes())
else:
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
commands = ["break $d90a", "g", "delete", launch_key()]
if reverse:
    labels = {n.lstrip("."): int(v, 16) for _, v, n in
              (line.split() for line in Path("build/cart.lbl").read_text().splitlines())}
    commands += [f'break ${labels["setupWait"]:04x}', "g", "delete",
                 f'> ${labels["inputChoice"]:04x} 02']
    drives = [(model, target), ("1551", source)]
    steps = [("open", 291, 70), ("select", 50, 98), ("drag", 50, 98), ("drop", 291, 36)]
else:
    drives = [("1541", source), (model, target)]
    steps = [("select", 220, 58), ("drag", 220, 58), ("drop", 291, 70)]
flags = []
for unit, (kind, image) in enumerate(drives, 8):
    flags += [f"+trapdevice{unit}", f"-drive{unit}type", kind,
              f"-drive{unit}truedrive", f"-{unit}", image.resolve()]
commands += [setup_return("S"), "break $c2f6", "g", "delete", "> $fb86 $60", "> $fb83 $60"]
for name, x, y in steps:
    (work/f"{name}.bin").unlink(missing_ok=True)
    for button in (0, 128):
        commands += [f"> $0039 $20 ${x%256:02x} ${x//256:02x} ${y:02x}",
                     f"> $8505 ${button:02x}", "break $c2f6", "g", "delete",
                     "break $c2f6", "ignore 1 130", "g", "delete"]
    commands += [f'screenshot "{work}/{name}.png" 2', f'bsave "{work}/{name}.bin" 0 $0070 $0072']
commands += [f'bsave "{work}/prefs.bin" 0 $ffed $fff5']
monitor = work/"copy.mon"
monitor.write_text("\n".join(commands+["quit", ""]))
with (work/"vice.log").open("w") as log:
    run([vice, "-default", "-directory", Path("build/emulation/vice/data").resolve(), "-console",
         "+sound", "-warp", "-c1", "build/geos.bin", "-ramsize", "256",
         "-memoryexphack", "2", *flags,
         "-initbreak", "reset", "-moncommands", monitor.resolve(),
         "-limitcycles", "480000000"], stdout=log, stderr=STDOUT, check=True, timeout=160)
assert source.read_bytes() == original
for name, flags in zip(("select", "drag", "drop"), (0x80, 0xc0, 0)):
    state = (work/f"{name}.bin").read_bytes()
    assert state[1] == flags, (name, state)
assert state[0] == (8 if reverse else 9)
prefs = (work/"prefs.bin").read_bytes()
assert prefs[:8] == b"P4\x02\x08"+bytes([2 if reverse else 0, 1, 3, 0]), prefs
filename = "GeoWrite" if reverse else "DESK TOP"


def extract(image, name):
    check = work/name
    check.unlink(missing_ok=True)
    run(["c1541", image, "-geosread", filename, check], check=True)
    return check.read_bytes()


copy = bytearray(extract(target, "copy.cvt"))
expected = extract(source, "source.cvt") if reverse else Path("build/desktop-sparse.cvt").read_bytes()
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
assert records == (9 if reverse else 6) and end == len(copy)
print(f"{'1551' if reverse else '1541'} -> {model} {filename} icon copy, directory, header and {records} VLIR records OK")
