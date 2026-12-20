"""Cold boot a Pi1551 D71/D81 with KEYBOARD and Parobek in C2 and copy two files to RAM1541."""
import os
from pathlib import Path
from subprocess import run, STDOUT
import sys
from desktop_drag import pointer_steps
from setup_return import premount, setup_return
from vice_cart import launch_key

suffix = sys.argv[2] if len(sys.argv) > 2 else "D81"
assert suffix in ("D71", "D81")
labels = {name.lstrip("."): int(value, 16) for _, value, name in
          (line.split() for line in Path("build/cart.lbl").read_text().splitlines())}
work = Path("build/ram-copy" if suffix == "D81" else "build/ram-copy-D71").resolve()
work.mkdir(exist_ok=True)
original = Path(f"build/GEOS.{suffix}").read_bytes()
source = work/f"BOOT.{suffix}"
source.write_bytes(original)
directory = work/"directory.bin"
directory.unlink(missing_ok=True)
prefs = work/"prefs.bin"
prefs.unlink(missing_ok=True)
manifest = Path(f"build/GEOS.{suffix}.tsv").read_text().splitlines()[1:]
index = [row.split("\t")[2] for row in manifest].index("KOALAPAD")
x, y = 50+56*(index%4), 58+40*((index//4)%2)
steps = pointer_steps(work, [("select", 50, 58), ("drag", 50, 58), ("drop", 291, 70)])
# Invoke the page key handler from MainLoop, then resume at the same PC.
steps += [f"> $8504 ${ord('1')+index//8:02x}", "> $0700 20 74 52",
          "break $0703", "g $0700", "delete", "r pc=$c2f6"]
steps += pointer_steps(work, [("select2", x, y), ("drag2", x, y), ("drop2", 291, 70),
                             ("open", 291, 70)])
commands = ["break $ffe4", "g", "delete", 'keybuf "1"', "break $d90a", "g", "delete",
            premount(8, suffix), launch_key(), f'break ${labels["setupWait"]:04x}', "g", "delete",
            f'> ${labels["inputChoice"]:04x} 06', setup_return("R"), *steps,
            "bank ram", f'bsave "{prefs}" 0 $ffed $fff4',
            f'bsave "{directory}" 0 $6d00 $6dff', "quit"]
monitor = work/"copy.mon"
monitor.write_text("\n".join(commands+[""]))
env = dict(os.environ, PI1551_TEST_ROOT=str(work), P1551_DEVICE_NUMBER="8")
env.pop("PI1551_TEST_DYNAMIC_DEVICE", None)
with (work/"vice.log").open("w") as log:
    run([sys.argv[1], "-default", "-directory", Path("build/emulation/vice/data").resolve(),
         "-console", "+sound", "-warp", "-cartcrt", "build/parobek.crt", "-burstcart", "1",
         "-ramsize", "256", "-memoryexphack", "2", "-drive9type", "0", "+trapdevice8",
         "-drive8type", "1551", "-drive8truedrive", "-initbreak", "reset",
         "-moncommands", monitor, "-limitcycles", "97000000"],
        env=env, stdout=log, stderr=STDOUT, check=True, timeout=330)
assert source.read_bytes() == original
assert prefs.read_bytes() == bytes([80, 52, 2, 8, 6, 0, 3, 1]), prefs.read_bytes()
page = directory.read_bytes()
assert page[0] == 0 and not any(page[66::32])
for i, (name, blocks) in enumerate(((b"DESK TOP", 120), (b"KOALAPAD", 3))):
    entry = page[2+i*32:32+i*32]
    assert entry[3:19].rstrip(b"\xa0") == name, entry
    assert int.from_bytes(entry[28:30], "little") == blocks, entry
print(f"Pi1551 {suffix} A -> RAM1541 B, DESK TOP and KOALAPAD directory entries OK")
