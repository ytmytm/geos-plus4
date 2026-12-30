"""Double-click the Plus/4 preview, open mixed drives and return to DeskTop."""
from pathlib import Path
import re
from subprocess import run, STDOUT
import sys

from setup_return import setup_return
from vice_cart import launch_key

_, vice, data = sys.argv
root = Path("build/dtopdesk")
work = root / "vice"
work.mkdir(exist_ok=True)
labels = {name: int(value, 16) for _, value, name in
          (line.split() for line in (root / "ca65/preview.lbl").read_text().splitlines())}
flags = []
for unit, model, ext in [(8, 1581, "D81"), (9, 1551, "D64"), (10, 1571, "D71"), (11, 1541, "D64")]:
    path = work / f"{unit}.{ext}"
    source = root / "preview.D81" if unit == 8 else Path(f"build/GEOS.{ext}")
    path.write_bytes(source.read_bytes())
    flags += [f"+trapdevice{unit}", f"-drive{unit}type", str(model), f"-drive{unit}truedrive",
              f"-{unit}", path.resolve()]

commands = ["break $d90a", "g", "delete", "> $ae 08", launch_key(), setup_return(),
            "break $c2f6", "g", "delete", "break $c2f6", "ignore 1 130", "g", "delete",
            # Stop the input driver from overwriting injected pointer events.
            "> $fb86 60", "> $fb83 60"]
for i, button in enumerate((0, 128, 0)):
    stop = labels[".preview"] if i == 2 else 0xc2f6
    commands += ["> $0039 20 32 00 36", f"> $8505 {button:02x}", f"break ${stop:04x}", "g", "delete"]
commands += ["> $8505 80", "break $c2f6", "ignore 1 50", "break $cd9e", "g", "delete"]
buf = labels[".buffer"]
for name, y in [("A", None), ("B", 55), ("C", 78), ("D", 104), ("A2", 30), ("exit", 158)]:
    if y is not None:
        for button in (0, 128):
            commands += [f"> $0039 20 17 00 {y:02x}", f"> $8505 {button:02x}"]
            if name == "exit" and not button:
                commands += ["break $51a8", "g", "delete"]
            commands += ["break $c2f6", "ignore 1 24", "break $cd9e", "g", "delete"]
    commands += [f'screenshot "{work}/{name}.png" 2', "m 8489 8489"]
    if name != "exit":
        commands += [f"m {buf:04x} {buf+15:04x}"]
monitor = work / "click.mon"
monitor.write_text("\n".join(commands+["quit", ""]))
trace = work / "trace"
trace.write_text("")
with (work / "vice.log").open("w") as log:
    run([vice, "-default", "-directory", data, "-console", "+sound", "-warp", "-c1",
         "build/geos.bin", *flags, "-initbreak", "reset", "-moncommands", monitor,
         "-monlogname", trace, "-monlog", "-limitcycles", "270000000"],
        stdout=log, stderr=STDOUT, check=True, timeout=120)
log = trace.read_text(encoding="latin1").lower()
assert ".c:cd9e " not in log and ".c:51a8 " in log
assert re.findall(r">c:8489\s+(..)", log) == ["08", "09", "0a", "0b", "08", "08"]
rows = re.findall(rf">c:{buf:04x}  ([0-9a-f ]{{48}})", log)
names = [bytes.fromhex(row).split(b"\0")[0] for row in rows]
assert names == [b"Printer Creator", b"Lyrik", b"Voreinstellung", b"Lyrik", b"Printer Creator"], names
print("DTopDesk preview A, B, C, D, A first sectors and DeskTop return OK")
