"""Soft reset from DeskTop and start again from the C1 function key."""
from pathlib import Path
from subprocess import run, STDOUT
import sys
from vice_cart import launch_key, cartridge, symbols
from setup_return import setup_return

work = Path("build/warm-test")
work.mkdir(exist_ok=True)
labels = {name.lstrip("."): int(value, 16) for _, value, name in
          (line.split() for line in symbols.read_text().splitlines())}
flags = []
for unit, model in enumerate(("1541", "1551"), 8):
    disk = work/f"{unit}.d64"
    disk.write_bytes(Path("build/GEOS.D64").read_bytes())
    flags += [f"+trapdevice{unit}", f"-drive{unit}type", model, f"-drive{unit}truedrive",
              f"-{unit}", disk.resolve()]
for name in ("prefs", "state", "name", "basic", "resident", "staged"):
    (work/f"{name}.bin").unlink(missing_ok=True)
# Change the RAM disk label in the BAM. Formatting would restore RAM1541.
launch = ["delete", "> $ae 08", launch_key()]
watch = [f'trace exec ${labels[key]:04x}' for key in ("readInput", "installInput", "inputReady")]
commands = ["break $d90a", "g", *launch, f'break ${labels["setupWait"]:04x}', "g", "delete",
            f'> ${labels["inputChoice"]:04x} 01', setup_return("BSR"),
            "break $0900", "g", "delete", *watch, "break $c2f6", "g", "delete", "> $fd16 7d", "> $9190 57 41 52 4d", "> $fd16 ff",
            "bank ram", f'bsave "{work}/resident.bin" 0 $fb80 $fcef', "bank default",
            "break $d90a", "reset 0", "g", *launch, setup_return(),
            f'trace exec ${labels["reuseKernel"]:04x}', f'trace exec ${labels["unpackKernel"]:04x}',
            "break $0900", "g", "delete", "bank ram",
            f'bsave "{work}/prefs.bin" 0 $ffed $fff5', "bank default",
            f'break ${labels["loadInput"]:04x}', "g", "delete", "bank ram",
            f'bsave "{work}/staged.bin" 0 $1800 $196f', "bank default",
            *watch, "break $c2f6", "g", "delete", "bank ram",
            f'bsave "{work}/state.bin" 0 $8489 $8491', "bank default", "> $fd16 7d",
            f'bsave "{work}/name.bin" 0 $9190 $9196', "> $fd16 ff",
            # ToBASIC clears the kernel. Keep the profile but require the second SFX.
            "break $d90a", "g $5555", *launch, setup_return(),
            f'break ${labels["unpackKernel"]:04x}', "g", "delete",
            "break $0900", "g", "delete", "bank ram",
            f'bsave "{work}/basic.bin" 0 $ffed $fff5', "bank default",
            *watch, "break $c2f6", "g", "quit"]
monitor = work/"warm.mon"
monitor.write_text("\n".join(commands+[""]))
trace = work/"warm.trace"
trace.write_text("")
with (work/"vice.log").open("w") as log:
    run([sys.argv[1], "-default", "-directory", Path("build/emulation/vice/data").resolve(), "-console", "+sound",
         "-warp", "-sidcart", *cartridge, "-ramsize", "1024", "-memoryexphack", "3",
         *flags, "-initbreak", "reset", "-moncommands", monitor.resolve(),
         "-monlogname", trace.resolve(), "-monlog", "-limitcycles", "260000000"],
        stdout=log, stderr=STDOUT, check=True, timeout=120)
assert f'.c:{labels["reuseKernel"]:04x} ' in trace.read_text().lower()
for key, expected in (("readInput", 2), ("installInput", 3), ("inputReady", 3)):
    assert trace.read_text().lower().count(f'.c:{labels[key]:04x} ') == expected, key
assert (work/"resident.bin").read_bytes() == (work/"staged.bin").read_bytes()
prefs = (work/"prefs.bin").read_bytes()
assert (work/"basic.bin").read_bytes() == prefs
assert trace.read_text().lower().count(".c:c2f6 ") == 3
assert prefs[:8] == b"P4\x02\x09\x01\x01\x0f\x01", prefs
state = (work/"state.bin").read_bytes()
assert state[0] == 9 and state[5:] == bytes([1, 1, 129, 0]), state
assert (work/"name.bin").read_bytes() == b"WARM541"
print("C1 soft reset, resident kernel, boot B, 1351, shadow and RAM1541 C with retained BAM, BASIC and cold reload OK")
