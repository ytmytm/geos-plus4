"""Boot GEOS from #8, change media and read the same T/S on #8, #9, #8."""
from pathlib import Path
from setup_return import premount, setup_return
from subprocess import run, STDOUT
from tempfile import TemporaryDirectory
import os
import argparse
from vice_cart import launch_key, cartridge, symbols

parser = argparse.ArgumentParser(description=__doc__)
modes = parser.add_mutually_exclusive_group()
modes.add_argument("--mixed", action="store_true", help="Pi1551 in 1551 emulation mode on B")
modes.add_argument("--upload", action="store_true", help="compare stock VICE drive RAM before M-E")
modes.add_argument("--native", action="store_true", help="VICE true-drive 1551 on B")
modes.add_argument("--reverse", action="store_true", help="boot from VICE 1551 on A and use U0 on B")
modes.add_argument("--both", type=Path, metavar="XPLUS4", help="two VICE 1551 drives")
args = parser.parse_args()
mode = next((name for name, enabled in vars(args).items() if enabled), "dual")
work = (Path("build") / mode).resolve()
work.mkdir(exist_ok=True)
native = {"reverse": [8], "native": [9], "upload": [9], "both": [8, 9]}.get(mode, [])
real = [9] if args.mixed else native
vice = args.both or (Path("build/emulation/pi1551/build/vice-browser/xplus4") if native else work/"xplus4")
flags = []
if 8 in real:
    flags.append("-DREVERSE=1")
if 9 in real:
    flags.append("-DMIXED=1")
data = Path("build/emulation/vice/data").resolve()
run(["acme", *flags, "-f", "cbm", "-l", work/"labels", "-o", work/"test.prg",
     "src/tests/dual-test.asm"], check=True)
done = next(line.split()[2] for line in (work/"labels").read_text().splitlines()
            if line.split()[0] == "done")
result = work/"result.bin"
drives = {unit: work/f"drive{unit}.bin" for unit in real}
for dump in (*drives.values(), result, work/"profiles.bin", work/"slots.bin", work/"boot.bin"):
    dump.unlink(missing_ok=True)
monitor = work/"dual.mon"
snapshot = "\n".join(f'bsave "{drives[unit]}" 0 {unit}:$0400 {unit}:$05f3' for unit in native)
if args.upload:
    snapshot += "\nquit"
partner = ""
if args.both:
    partner = f"""break $5a75
g
delete
bsave "{work}/partner.bin" 0 $8489 $8495
break $31f2
g
delete
bsave "{work}/reopen.bin" 0 $8489 $8495"""
profiles = next(int(line.split()[1], 16) for line in symbols.read_text().splitlines()
                if line.endswith(" .profiles"))
after = f'bsave "{work}/after.bin" 0 $8489 $8495' if args.both else ""
monitor.write_text(f"""break $d90a
g
delete
{premount(8) if 8 not in real else ""}
{launch_key()}
{setup_return()}
break $100d
g
delete
bsave "{work}/profiles.bin" 0 ${profiles:04x} ${profiles+3:04x}
{snapshot}
break $09a6
g
delete
bsave "{work}/boot.bin" 0 $8489 $8495
{partner}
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
{after}
quit
""")
with TemporaryDirectory() as card:
    image = bytearray(Path("build/GEOS.D64").read_bytes())
    (Path(card)/"BOOT.D64").write_bytes(image)
    expected = {}
    for name, seed in [("A", 19), ("B", 43)]:
        expected[name] = bytes((i * 13 + seed) & 255 for i in range(254))
        image[:256] = bytes([0, 255]) + expected[name]
        (Path(card)/f"{name}.D64").write_bytes(image)
    env = dict(os.environ, PI1551_TEST_ROOT=card, P1551_DEVICE_NUMBER="9" if args.reverse else "8")
    env.pop("PI1551_TEST_DYNAMIC_DEVICE", None)
    if args.mixed:
        env.update(PI1551_TEST_ROM=str(data/"DRIVES/dos1551-318008-01.bin"),
                   PI1551_TEST_DISK="B.D64", PI1551_TEST_DRIVE_RAM=str(drives[9]),
                   PI1551_TEST_NO_HOOKS="1")
    with (work/"vice.log").open("w") as log:
        disk = []
        for unit in native:
            disk.extend([f"-{unit}", Path(card)/("A.D64" if unit == 8 else "B.D64")])
        run([vice, "-default", "-directory", data, "-console", "+sound", "-warp",
             "+trapdevice8", "-drive8type", "1551", "-drive8truedrive",
             "+trapdevice9", "-drive9type", "1551", "-drive9truedrive", *disk,
             "-dos1551", data/"DRIVES/dos1551-318008-01.bin", *cartridge,
             "-initbreak", "reset", "-moncommands", monitor, "-limitcycles", "90000000" if 8 in real else "40000000"],
            env=env, stdout=log, stderr=STDOUT, check=True, timeout=180)
found = (work/"profiles.bin").read_bytes()
for unit in native:
    assert drives[unit].read_bytes() == Path("build/tdisk-0400.bin").read_bytes()
    print(f"VICE 1551 #{unit} RAM $0400-$05F3 matches all 500 TDISK bytes before M-E")
assert found == bytes([2 if u in real else 3 for u in (8, 9)] + [0, 0]), found
if args.upload:
    raise SystemExit
if args.mixed:
    # The native backend dumps RAM periodically. $058B onwards is mutable.
    assert drives[9].read_bytes()[0x400:0x58b] == Path("build/tdisk-0400.bin").read_bytes()[:395]
boot = (work/"boot.bin").read_bytes()
assert boot[0] == 8 and boot[4:9] == bytes([2, 1, 1, 0, 0]), boot
assert boot[9:11] == bytes(0x80 if u in real else 0 for u in (8, 9)), boot
slots = (work/"slots.bin").read_bytes()
assert slots[4:9] == boot[4:9], slots
if args.both:
    partner_state = (work/"partner.bin").read_bytes()
    assert partner_state[0] == 9 and partner_state[9:11] == bytes([0x80, 0xc0]), partner_state
    # Check A immediately after OpenDisk. DeskTop may select A again
    # without reading it after stopping B before MainLoop.
    for name in ("reopen", "after"):
        state = (work/f"{name}.bin").read_bytes()
        assert state[0] == 8 and state[9:11] == bytes([0xc0, 0x80]), state
    assert slots[0] in (8, 9), slots
    assert slots[9:11] in (bytes([0x80, 0x80]), bytes([0xc0, 0x80]), bytes([0x80, 0xc0])), slots
    assert slots[2] == 0xff, slots  # OpenDisk recognized the GEOS volume
else:
    assert slots[0] == 8, slots
for unit in real:
    assert slots[unit+1] & 0x80, slots
raw = result.read_bytes()
for i, name in enumerate("ABA"):
    page = raw[i*256:(i+1)*256]
    assert page[254:] == bytes(2), (name, page[254:])
    assert page[:254] == expected[name], (name, page[:10])
print("VICE C1", mode, "-> DeskTop -> ReadFile A/B/A T1 S0 OK")
