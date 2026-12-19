"""Measure physical reads through the DeskTop and GeoWrite event loops."""
from collections import Counter
from pathlib import Path
from vice_cart import launch_key
import re
from subprocess import run, STDOUT
import sys
from setup_return import setup_return

work = Path("build/max-cache")
work.mkdir(exist_ok=True)
flags = []
for unit, (model, ext) in enumerate((("1551", "D64"), ("1541", "D64"),
                                     ("1571", "D71"), ("1581", "D81")), 8):
    disk = work/f"{unit}.{ext}"
    disk.write_bytes(Path(f"build/fixtures/GEOS.{ext}").read_bytes())
    flags += [f"+trapdevice{unit}", f"-drive{unit}type", model,
              f"-drive{unit}truedrive", f"-{unit}", disk.resolve()]

commands = ["break $d90a", "g", "delete", "> $ae 08", launch_key(),
            setup_return("S"), "break $c2f6", "g", "delete"]
# Two Shift + Commodore + B rotations bring the original D into B.
for _ in range(2):
    commands += ["> $8504 c2", "> $0700 20 74 52", "break $0703", "g $0700", "delete"]
commands += ["> $0700 4c f6 c2", "break $c2f6", "g $0700", "delete"]


def click(x, y):
    commands.extend(["> $fb86 60", "> $fb83 60"])
    for button in (0, 128):
        commands.extend([f"> $0039 20 ${x%256:02x} ${x//256:02x} ${y:02x}",
                         f"> $8505 ${button:02x}", "break $c2f6", "g", "delete",
                         "break $c2f6", "ignore 1 130", "g", "delete"])


# The first trace records every request. Additional traces identify fills
# of the two disk headers and both BAM pages by r1 at the cache gate.
metadata = [(18, 0), (40, 0), (40, 1), (40, 2)]
traces = ["trace exec $cf6c"] + [
    f"trace exec $cf6c if (A == $a0) && (@ram:$04 == ${t:02x}) && (@ram:$05 == ${s:02x})"
    for t, s in metadata]


def launch(x, y, entry):
    commands.extend(traces)
    for number, button in enumerate((0, 128, 0), len(traces)+1):
        stop = entry if number == len(traces)+3 else 0xc2f6
        commands.extend([f"> $0039 20 ${x:02x} 00 ${y:02x}", f"> $8505 ${button:02x}",
                         f"break ${stop:04x}", "g", f"delete {number}"])
    commands.extend(["break $c2f6", "g", "delete"])


owners = work/"owners.bin"
owners.unlink(missing_ok=True)
commands.append(f'bsave "{owners}" 0 $88c7 $88ca')
click(291, 36)  # A
click(50, 98)   # select GeoWrite
click(50, 98)   # pick up
click(291, 70)  # drop onto B
for _ in range(3):
    click(291, 70)
    launch(220, 98, 0x2b31)  # GeoWrite after DeskTop and six input files
    launch(170, 111, 0x51a8)  # Nach Desktop

monitor = work/"reload.mon"
monitor.write_text("\n".join(commands+["quit", ""]))
trace = work/"reload.trace"
trace.write_text("")
with (work/"vice.log").open("w") as log:
    run([sys.argv[1], "-default", "-directory", Path("build/emulation/vice/data").resolve(), "-console",
         "+sound", "-warp", "-c1", "build/geos.bin", "-ramsize", "256", "-memoryexphack", "2",
         *flags, "-initbreak", "reset", "-moncommands", monitor.resolve(),
         "-monlogname", trace.resolve(), "-monlog", "-limitcycles", "900000000"],
        stdout=log, stderr=STDOUT, check=True, timeout=230)


def measure(cycle, name, section):
    events = re.findall(r"#(\d+) \(trace .*?\n\.c:cf6c .*? a:(..)", section)
    calls = Counter(a for n, a in events if n == "1")
    checks = Counter(metadata[int(n)-2] for n, a in events if n != "1")
    data = calls["a0"] - sum(checks.values())
    print(cycle, name, calls["93"], "D81 requests,", data, "data fills,", dict(checks))
    # Original D owns the 1581 across renumbering. The desktop also probes
    # the visible 1551 and 1541. No owner should report a media change.
    assert set(calls) <= {"90", "91", "93", "a0"}, calls
    assert calls["93"] >= (10 if name == "Init" else 70), calls
    assert checks[40, 0], checks
    if cycle > 1:
        assert data == 0 and not checks[40, 1] and not checks[40, 2], (name, calls, checks)
    elif name != "Init":
        assert data > 0, (name, calls, checks)


assert owners.read_bytes() == bytes.fromhex("98 9b 99 9a")
phases = trace.read_text().lower().split("trace: 1 ")[1:]
assert len(phases) == 6
for i in range(3):
    app, desktop = phases[2*i:2*i+2]
    assert re.search(r"\.c:2b31 .*\.c:c2f6 ", app, re.S)
    load, init = desktop.split(".c:51a8 ")
    assert ".c:c2f6 " in init
    measure(i+1, "GeoWrite", app)
    measure(i+1, "DeskTop", load)
    measure(i+1, "Init", init)
