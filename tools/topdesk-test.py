"""Boot the alternate desktop, navigate, launch GeoWrite and return via GEOS."""
from pathlib import Path
import re
from subprocess import run, STDOUT
import sys

from setup_return import setup_return
from vice_cart import cartridge, launch_key, variant

_, vice, data, ext = sys.argv
root = Path("build")
work = root / f"test-{variant or '32'}-{ext}"
work.mkdir(exist_ok=True)
labels = {name: int(value, 16) for _, value, name in
          (line.split() for line in (root / "topdesk.lbl").read_text().splitlines())}
flags = []
models = {"D64": 1541, "D71": 1571, "D81": 1581}
for unit, model, image in [(8, models[ext], ext), (9, 1551, "D64"), (10, 1571, "D71"), (11, 1541, "D64")]:
    path = work / f"{unit}.{image}"
    path.write_bytes((root / f"GEOS.{image}").read_bytes())
    flags += [f"+trapdevice{unit}", f"-drive{unit}type", str(model), f"-drive{unit}truedrive",
              f"-{unit}", path.resolve()]

entry = labels[".preview"]
commands = ["break $d90a", "g", "delete", "> $ae 08", launch_key(), setup_return(),
            f"break ${entry:04x}", "g", "delete", "break $c2f6", "g", "delete",
            "> $fb86 60", "> $fb83 60"]


def click(x, y, stop=None):
    for button in (0, 128):
        commands.extend([f"> $0039 20 {x&255:02x} {x>>8:02x} {y:02x}", f"> $8505 {button:02x}"])
        if stop and not button:
            commands.extend([f"break ${stop:04x}", "break $cd9e", "g", "delete", "> $8505 80"])
            return
        commands.extend(["break $c2f6", "ignore 1 24", "break $cd9e", "g", "delete"])


def capture(name):
    page = labels[".page"]
    commands.extend([f'screenshot "{work}/{name}.png" 2', "m 8489 8489", f"m {page:04x} {page:04x}"])


for name, y in [("B", 55), ("C", 78), ("D", 104), ("A", 30)]:
    click(23, y)
    capture(name)
click(275, 186)
capture("next")
click(81, 186)
capture("previous")
click(104, 68, 0x2b31)
commands += ["break $c256", "g", "delete", f"break ${entry:04x}", "g $c22c", "delete",
             "break $c2f6", "ignore 1 24", "g", "delete"]
capture("returned")
monitor = work / "click.mon"
monitor.write_text("\n".join(commands+["quit", ""]))
trace = work / "trace"
trace.write_text("")
with (work / "vice.log").open("w") as log:
    run([vice, "-default", "-directory", data, "-console", "+sound", "-warp",
         *cartridge, *flags, "-initbreak", "reset", "-moncommands", monitor,
         "-monlogname", trace, "-monlog", "-limitcycles", "320000000"],
        stdout=log, stderr=STDOUT, check=True, timeout=120)
log = trace.read_text(encoding="latin1").lower()
assert ".c:cd9e " not in log and log.count(f".c:{entry:04x} ") == 2
assert ".c:2b31 " in log and ".c:c256 " in log
assert re.findall(r">c:8489\s+(..)", log) == ["09", "0a", "0b", "08", "08", "08", "08"]
assert re.findall(rf">c:{labels['.page']:04x}\s+(..)", log) == ["00"]*4 + ["01", "00", "00"]
print(work, "mixed drives, next/previous, GeoWrite and TopDesk return OK")
