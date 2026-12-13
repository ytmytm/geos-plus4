"""Boot GEOS from #8, change media and read the same T/S on #8, #9, #8."""
from pathlib import Path
from subprocess import run, STDOUT
from tempfile import TemporaryDirectory
import os
import argparse

parser = argparse.ArgumentParser(description=__doc__)
modes = parser.add_mutually_exclusive_group()
modes.add_argument("--mixed", action="store_true", help="Pi1551 in 1551 emulation mode on B")
modes.add_argument("--upload", action="store_true", help="compare stock VICE drive RAM before M-E")
modes.add_argument("--native", action="store_true", help="VICE true-drive 1551 on B")
args = parser.parse_args()
native = args.native or args.upload
mixed = args.mixed or native

work = Path("build/mixed" if mixed else "build/dual").resolve()
if native:
    work = Path("build/upload" if args.upload else "build/native").resolve()
work.mkdir(exist_ok=True)
vice = Path("build/pi/build/vice-browser/xplus4") if native else work/"xplus4"
flags = ["-DMIXED=1"] if mixed else []
data = Path("/usr/local/share/vice")
run(["acme", *flags, "-f", "cbm", "-l", work/"labels", "-o", work/"test.prg",
     "src/dual-test.asm"], check=True)
done = next(line.split()[2] for line in (work/"labels").read_text().splitlines()
            if line.split()[0] == "done")
result = work/"result.bin"
drive = work/"drive.bin"
for dump in (drive, result, work/"status.bin", work/"slots.bin"):
    dump.unlink(missing_ok=True)
monitor = work/"dual.mon"
snapshot = f'bsave "{drive}" 0 9:$0400 9:$05f3' if native else ""
if args.upload:
    snapshot += "\nquit"
monitor.write_text(f"""break $d90a
g
delete
> $055d $08 $12
break $100d
g
delete
bsave "{work}/status.bin" 0 $0800 $083f
{snapshot}
break $c2f6
g
delete
bank ram
bsave "{work}/slots.bin" 0 $8489 $8495
load "{work}/test.prg" 0
fill $5000 $52ff $ff
bank default
break {done}
g $2000
bank ram
bsave "{result}" 0 $5000 $52ff
quit
""")
with TemporaryDirectory() as card:
    image = bytearray(Path("build/GEOS.D64").read_bytes())
    (Path(card)/"GEOS.D64").write_bytes(image)
    expected = {}
    for name, seed in [("A", 19), ("B", 43)]:
        expected[name] = bytes((i * 13 + seed) & 255 for i in range(254))
        image[:256] = bytes([0, 255]) + expected[name]
        (Path(card)/f"{name}.D64").write_bytes(image)
    env = dict(os.environ, PI1551_TEST_ROOT=card, P1551_DEVICE_NUMBER="8")
    env.pop("PI1551_TEST_DYNAMIC_DEVICE", None)
    if args.mixed:
        env.update(PI1551_TEST_ROM=str(data/"DRIVES/dos1551-318008-01.bin"),
                   PI1551_TEST_DISK="B.D64", PI1551_TEST_DRIVE_RAM=str(drive),
                   PI1551_TEST_NO_HOOKS="1")
    with (work/"vice.log").open("w") as log:
        disk = ["-9", Path(card)/"B.D64"] if native else []
        run([vice, "-default", "-directory", data, "-console", "+sound", "-warp",
             "+trapdevice8", "-drive8type", "1551", "-drive8truedrive", "-drive8ram8000",
             "+trapdevice9", "-drive9type", "1551", "-drive9truedrive", *disk,
             "-dos1551", data/"DRIVES/dos1551-318008-01.bin", "-c1", Path("build/geos.bin").resolve(),
             "-initbreak", "reset", "-moncommands", monitor, "-limitcycles", "40000000"],
            env=env, stdout=log, stderr=STDOUT, check=True, timeout=180)
status = (work/"status.bin").read_bytes().split(b"\0")[0]
if native:
    assert drive.read_bytes() == Path("build/tdisk-0400.bin").read_bytes()
    assert status.startswith(b"00,"), status
    print("VICE 1551 #9 RAM $0400-$05F3 matches all 500 TDISK bytes before M-E")
    if args.upload:
        raise SystemExit
elif mixed:
    # The native backend dumps RAM periodically. $058B onwards is mutable.
    assert drive.read_bytes()[0x400:0x58b] == Path("build/tdisk-0400.bin").read_bytes()[:395]
    assert status.startswith(b"00,"), status
else:
    assert status.startswith(b"73,") and b"TCBM2SD" in status, status
slots = (work/"slots.bin").read_bytes()
assert slots[0] == 8 and slots[4:9] == bytes([2, 1, 1, 0, 0]), slots
if mixed:
    assert slots[10] == 0x80, slots
raw = result.read_bytes()
for i, name in enumerate("ABA"):
    page = raw[i*256:(i+1)*256]
    assert page[254:] == bytes(2), (name, page[254:])
    assert page[:254] == expected[name], (name, page[:10])
print("VICE C1", "1551 TDISK" if mixed else "TCBM2SD", "on B -> DeskTop -> ReadFile A/B/A T1 S0 OK")
