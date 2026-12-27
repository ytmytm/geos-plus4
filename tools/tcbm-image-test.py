"""Boot native images in the Pi1551 browser through both physical TPIs."""
from pathlib import Path
from subprocess import run, STDOUT
import os
import sys
from PIL import Image
from setup_return import premount, setup_return
from vice_cart import launch_key, cartridge, symbols

labels = {name.lstrip("."): int(value, 16) for _, value, name in
          (line.split() for line in symbols.read_text().splitlines())}
unit, suffix = int(sys.argv[1]), sys.argv[2]
ram = "--ram1541" in sys.argv[3:]
prefix = "ram-" if ram else ""
work = Path(f"build/{prefix}u0-{unit}-{suffix}").resolve()
work.mkdir(exist_ok=True)
disk = work/f"BOOT.{suffix}"
disk.write_bytes(Path(f"build/GEOS.{suffix}").read_bytes())
commands = ["break $d90a", "g", "delete", premount(unit, suffix), launch_key()]
for tag, pc, first, last in [
        ("setup", labels["timerKey"], 0x6400, 0x67ff),
        ("drive", 0x09a9, 0x8489, 0x8495),
        ("desktop", 0x51a8, 0x814b, 0x815c),
        ("loop", 0xc2f6, 0xcedb, 0xcee0)]:
    path = work/f"{tag}.bin"
    path.unlink(missing_ok=True)
    commands += [f"break ${pc:04x}", "g", "delete",
                 f'bsave "{path}" 0 ${first:04x} ${last:04x}']
    if tag == "setup":
        commands += [setup_return("R" if ram else "")]
# Let DeskTop finish painting before inspecting the open disk.
screen = work/"desktop.png"
directory = work/"directory.bin"
for path in (screen, directory):
    path.unlink(missing_ok=True)
commands += ["break $c2f6", "ignore 1 130", "g", "delete",
             f'screenshot "{screen}" 2', "bank ram",
             f'bsave "{directory}" 0 $6d00 $7eff', "bank default"]
# Use the GEOS WriteBlock and ReadBlock vectors on the last sector.
track, sector = {"D64": (35, 16), "D71": (70, 16), "D81": (80, 39)}[suffix]
pattern = bytes(range(256))
(work/"pattern").write_bytes(pattern)
result = work/"readback"
result.unlink(missing_ok=True)
commands += [f'bload "{work}/pattern" 0 $4000', f"> $04 {track:02x} {sector:02x}",
             "> $0a 00 40", "> $0700 78 20 20 c2 8e 00 42 e6 0b 20 1a c2 8e 01 42 ea",
             "break $070f", "g $0700", f'bsave "{result}" 0 $4100 $4201']
monitor = work/"boot.mon"
monitor.write_text("\n".join(commands+["quit", ""]))
env = dict(os.environ, PI1551_TEST_ROOT=str(work), P1551_DEVICE_NUMBER=str(unit))
env.pop("PI1551_TEST_DYNAMIC_DEVICE", None)
memory = ["-ramsize", "256", "-memoryexphack", "2"] if ram else []
with (work/"vice.log").open("w") as log:
    run(["build/emulation/pi1551/build/vice-browser/xplus4", "-default", "-directory",
         Path("build/emulation/vice/data").resolve(), "-console", "+sound", "-warp",
         *cartridge, *memory, f"+trapdevice{unit}", f"-drive{17-unit}type", "0",
         f"-drive{unit}type", "1551", f"-drive{unit}truedrive",
         "-initbreak", "reset", "-moncommands", monitor, "-limitcycles", "35000000"],
        env=env, stdout=log, stderr=STDOUT, check=True, timeout=220)
setup = (work/"setup.bin").read_bytes()
name = "PI1551" if suffix == "D64" else "PI/"+suffix
assert bytes(ord(c) & 63 for c in name) in setup[280:320]
state = (work/"drive.bin").read_bytes()
kind = {"D64": 1, "D71": 2, "D81": 3}[suffix]
assert state[0] == unit and state[5+unit-8] == kind, state
assert (work/"desktop.bin").read_bytes() == b"\xa8\x51DeskTop P/4 V2.1"
profile = 3 if kind == 1 else 16+(kind-2)*2+unit-8
assert (work/"loop.bin").read_bytes()[5] == profile
if ram:
    assert 0x81 in state[5:9], state
# Compare each first-page icon with its own info block. The 3.53
# palette draws set bits in white on a colored background.
frame = Image.open(screen).convert("L")
assert frame.size == (384, 288)
pages = directory.read_bytes()
side = [21]*17 + [19]*7 + [18]*6 + [17]*5
geometry = [40]*80 if suffix == "D81" else side*2
image = disk.read_bytes()
for i in range(8):
    x, y = 72 + 56*(i % 4), 88 + 40*(i // 4)
    patch = frame.crop((x, y, x+24, y+21))
    pixels = patch.point(lambda level: 255 if level > 220 else 0, "1").tobytes()
    track, sector = pages[21+32*i:23+32*i]
    start = (sum(geometry[:track-1])+sector)*256 + 5
    assert pixels == image[start:start+63], (screen, i)
visible = []
for offset in range(0, len(pages), 256):
    page = pages[offset:offset+256]
    visible.extend(page[i+3:i+19].rstrip(b"\xa0").decode("ascii")
                   for i in range(2, 256, 32) if page[i])
    if not page[0]:
        break
manifest = Path(f"build/GEOS.{suffix}.tsv").read_text().splitlines()[1:]
assert visible == [line.split("\t")[2] for line in manifest], visible
print(f"{len(visible)} DeskTop directory entries and eight icons OK, screenshot at {screen}")
assert result.read_bytes() == pattern + bytes(2)
assert disk.read_bytes() == Path(f"build/GEOS.{suffix}").read_bytes()[:-256] + pattern
print(f"Pi1551 #{unit} {suffix}, OpenDisk, DeskTop, MainLoop and last-sector write/read OK")
