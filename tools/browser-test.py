"""Exercise a Pi1551 browser before and after mounting a disposable D64."""
from pathlib import Path
from subprocess import run, STDOUT
from tempfile import TemporaryDirectory
import os
import sys

work = Path("build/browser").resolve()
work.mkdir(exist_ok=True)
run(["ca65", "src/tests/browser.s", "-o", work/"test.o"], check=True)
run(["ld65", "-C", "src/tests/iec-test.cfg", work/"test.o", "-o", work/"test.bin"], check=True)
original = Path("build/GEOS.D64").read_bytes()
pattern = bytes(range(256))
for unit, other, driver in [(8, 9, "tcbm2sd"), (9, 8, "tcbm2sd-9")]:
    monitor = work/f"{unit}.mon"
    result = work/f"{unit}.bin"
    result.unlink(missing_ok=True)
    monitor.write_text(f"""break $d90a
g
delete
> $ff3f 00
bank ram
bload "build/{driver}.overlay" 0 $9000
bload "{work}/test.bin" 0 $2000
bank default
break $2100
g $2000
delete
bsave "{result}" 0 $4000 $5004
quit
""")
    with TemporaryDirectory(dir=work) as card, (work/f"{unit}.log").open("w") as log:
        disk = Path(card)/"A.D64"
        disk.write_bytes(original)
        env = dict(os.environ, PI1551_TEST_ROOT=card, P1551_DEVICE_NUMBER=str(unit))
        env.pop("PI1551_TEST_DYNAMIC_DEVICE", None)
        run([sys.argv[1], "-default", "-directory", Path("build/emulation/vice/data").resolve(),
             "-console", "+sound", "-warp", f"+trapdevice{unit}", f"-drive{other}type", "0",
             f"-drive{unit}type", "1551", f"-drive{unit}truedrive",
             "-initbreak", "reset", "-moncommands", monitor, "-limitcycles", "11000000"],
            env=env, stdout=log, stderr=STDOUT, check=True, timeout=100)
        data = result.read_bytes()
        assert data[-5:] == bytes([0x21, 0x21, 0x21, 0, 0]), data[-5:]
        assert data[:256] == pattern
        assert disk.read_bytes() == pattern + original[256:]
    print(f"Browser #{unit} empty read/write/read, mount, full sector write and readback OK")
