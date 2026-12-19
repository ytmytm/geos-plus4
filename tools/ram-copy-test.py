"""Cold boot a Pi1551 D81 with Parobek in C2 and copy two files to RAM1541."""
import os
from pathlib import Path
from subprocess import run, STDOUT
import sys
from desktop_drag import pointer_steps
from setup_return import premount, setup_return
from vice_cart import launch_key

work = Path("build/ram-copy").resolve()
work.mkdir(exist_ok=True)
original = Path("build/GEOS.D81").read_bytes()
source = work/"BOOT.D81"
source.write_bytes(original)
directory = work/"directory.bin"
directory.unlink(missing_ok=True)
steps = [("select", 50, 58), ("drag", 50, 58), ("drop", 291, 70),
         ("select2", 220, 58), ("drag2", 220, 58), ("drop2", 291, 70),
         ("open", 291, 70)]
commands = ["break $ffe4", "g", "delete", 'keybuf "1"', "break $d90a", "g", "delete",
            premount(8, "D81"), launch_key(), setup_return("R"), *pointer_steps(work, steps),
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
page = directory.read_bytes()
assert page[0] == 0 and not any(page[66::32])
for i, (name, blocks) in enumerate(((b"DESK TOP", 120), (b"KOALAPAD", 3))):
    entry = page[2+i*32:32+i*32]
    assert entry[3:19].rstrip(b"\xa0") == name, entry
    assert int.from_bytes(entry[28:30], "little") == blocks, entry
print("Pi1551 D81 A -> RAM1541 B, DESK TOP and KOALAPAD directory entries OK")
