"""Boot DeskTop with A absent and only the second parallel port connected."""
from pathlib import Path
from vice_cart import launch_key
from setup_return import premount, setup_return
from subprocess import run, STDOUT
import os
import sys

native = len(sys.argv) > 1
vice = Path(sys.argv[1]) if native else Path("build/emulation/pi1551/build/vice-browser/xplus4")
work = (Path("build") / ("boot-b-1551" if native else "boot-b-u0")).resolve()
work.mkdir(exist_ok=True)
disk = work/"BOOT.D64"
disk.write_bytes(Path("build/GEOS.D64").read_bytes())
monitor = work/"boot.mon"
for name in ("open", "loop", "reload"):
    (work/f"{name}.bin").unlink(missing_ok=True)
monitor.write_text(f"""break $d90a
g
delete
{"" if native else premount(9)}
{launch_key()}
{setup_return()}
break $09a9
g
delete
bank ram
bsave "{work}/open.bin" 0 $8489 $8495
bank default
break $c2f6
g
delete
bank ram
bsave "{work}/loop.bin" 0 $8489 $8495
bank default
break $51a8
g $c22c
delete
bsave "{work}/reload.bin" 0 $8140 $815c
quit
""")
env = dict(os.environ, PI1551_TEST_ROOT=str(work), P1551_DEVICE_NUMBER="9")
env.pop("PI1551_TEST_DYNAMIC_DEVICE", None)
with (work/"vice.log").open("w") as log:
    run([vice, "-default", "-directory", Path("build/emulation/vice/data").resolve(), "-console",
         "+sound", "-warp", "-c1", "build/geos.bin", "+trapdevice8", "-drive8type", "0",
         "+trapdevice9", "-drive9type", "1551", "-drive9truedrive",
         *(["-9", disk] if native else []), "-initbreak", "reset",
         "-moncommands", monitor, "-limitcycles", "130000000" if native else "40000000"],
        env=env, stdout=log, stderr=STDOUT, check=True, timeout=180)
for name in ("open", "loop"):
    state = (work/f"{name}.bin").read_bytes()
    assert state[0] == 9 and state[4:9] == bytes([1,0,1,0,0]), state
    assert state[10] == (0xc0 if native else 0), state
assert (work/"reload.bin").read_bytes()[11:] == b"\xa8\x51DeskTop P/4 V2.1"
print("1551" if native else "Pi1551 U0", "B alone, OpenDisk, MainLoop and EnterDeskTop OK")
