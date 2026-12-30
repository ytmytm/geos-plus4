"""Boot the alternate desktop, navigate, launch GeoWrite and return via GEOS."""
from pathlib import Path
import re
from subprocess import run, STDOUT
import sys

from setup_return import setup_return
from vice_cart import cartridge, launch_key, variant

_, vice, data, ext = sys.argv
ram = ext == "RAM"
if ram:
    ext = "D64"
root = Path("build")
work = root / f"test-{variant or '32'}-{'RAM' if ram else ext}"
work.mkdir(exist_ok=True)
labels = {name: int(value, 16) for _, value, name in
          (line.split() for line in (root / "topdesk.lbl").read_text().splitlines())}
flags = []
models = {"D64": 1541, "D71": 1571, "D81": 1581}
for unit, model, image in [(8, models[ext], ext), (9, 1551, "D64"), (10, 1571, "D71"), (11, 1541, "D64")]:
    if ram and unit == 11:
        flags += ["-drive11type", "0", "-ramsize", "256", "-memoryexphack", "2"]
        continue
    path = work / f"{unit}.{image}"
    contents = bytearray((root / f"GEOS.{image}").read_bytes())
    if variant == "128":
        # Hide every disk copy so neither boot nor EnterDeskTop can fall back.
        start = (1563 if image == "D81" else 358)*256+5
        assert contents[start:start+8] == b"DESK TOP"
        contents[start:start+8] = b"HIDE TOP"
    path.write_bytes(contents)
    flags += [f"+trapdevice{unit}", f"-drive{unit}type", str(model), f"-drive{unit}truedrive",
              f"-{unit}", path.resolve()]

entry = labels[".preview"]
commands = ["break $d90a", "g", "delete", "> $ae 08", launch_key(), setup_return("CR" if ram else ""),
            f"break ${entry:04x}", "g", "delete", "break $c2f6", "g", "delete",
            "> $fb86 60", "> $fb83 60", "m 8489 8489", "m 848e 8491"]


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
click(269, 30)
commands += [f'screenshot "{work}/icons.png" 2']
click(150, 70, 0x2b31)
commands += ["break $c256", "g", "delete", f"break ${entry:04x}", "g $c22c", "delete",
             "break $c2f6", "ignore 1 24", "g", "delete"]
capture("returned")
if ext == "D81":
    # The input driver is restored by GetFile. Disable pointer polling again.
    commands += ["> $fb86 60", "> $fb83 60"]
    names = [line.split("\t")[2] for line in (root/"GEOS.D81.tsv").read_text().splitlines()[1:]]

    def open_named(name, stop):
        number, row = divmod(names.index(name), 8)
        for _ in range(number):
            click(275, 186)
        click(104, 51+16*row, stop)

    open_named("Rechner", 0xd5ef)
    commands += ["break $c2f6", "g $c23e", "delete", "break $c2f6", "ignore 1 24", "g", "delete",
                 "> $fb86 60", "> $fb83 60", f'screenshot "{work}/restored.png" 2']
    open_named("Lyrik", 0x2b31)
    commands += ["m 8442 8451", "break $c2f6", "ignore 1 32", "g", "delete",
                 f'screenshot "{work}/document.png" 2',
                 f"break ${entry:04x}", "g $c22c", "delete", "break $c2f6", "g", "delete",
                 "> $fb86 60", "> $fb83 60"]
    open_named("KEYBOARD", 0xfb80)
    commands += ["m fb89 fb89"]
monitor = work / "click.mon"
monitor.write_text("\n".join(commands+["quit", ""]))
trace = work / "trace"
trace.write_text("")
with (work / "vice.log").open("w") as log:
    run([vice, "-default", "-directory", data, "-console", "+sound", "-warp",
         *cartridge, *flags, "-initbreak", "reset", "-moncommands", monitor,
         "-monlogname", trace, "-monlog", "-limitcycles", "450000000"],
        stdout=log, stderr=STDOUT, check=True, timeout=120)
log = trace.read_text(encoding="latin1").lower()
assert ".c:cd9e " not in log and log.count(f".c:{entry:04x} ") == (3 if ext == "D81" else 2)
if ext == "D81":
    assert ".c:d5ef " in log and log.count(".c:2b31 ") == 2
    assert ">c:8442  4c 79 72 69  6b" in log and ">c:fb89  06" in log
assert ".c:2b31 " in log and ".c:c256 " in log
if ram:
    assert ">c:848e  01 01 02 81" in log
assert re.findall(r">c:8489\s+(..)", log) == ["0a" if ram else "08", "09", "0a", "0b", "08", "08", "08", "08"]
assert re.findall(rf">c:{labels['.page']:04x}\s+(..)", log) == ["00"]*4 + ["01", "00", "00"]
print(work, "mixed drives, next/previous, GeoWrite and TopDesk return OK")
