"""Measure both Magic Cart sizes, then exercise the ROM without system files."""
from pathlib import Path
from vice_cart import launch_key
import re
from subprocess import run, STDOUT
import sys
from setup_return import setup_return

work = Path("build/embedded-test")
work.mkdir(exist_ok=True)
blank, desk, app = [work/f"{name}.d64" for name in ("blank", "desk", "app")]
write = work/"GeoWrite.cvt"
for path in (blank, desk, app, write):
    path.unlink(missing_ok=True)
run(["c1541", "-format", "empty,01", "d64", blank], check=True)
run(["c1541", "build/GEOS.D64", "-geosread", "GeoWrite", write], check=True)
for path, source in ((desk, "build/boot-desktop.cvt"), (app, write)):
    path.write_bytes(blank.read_bytes())
    run(["c1541", path, "-geoswrite", source], check=True)


def boot(size, disk, choice):
    symbols = Path("build/embedded" if size == 128 else "build")/"magic.lbl"
    labels = {name.lstrip("."): int(value, 16) for _, value, name in
          (line.split() for line in symbols.read_text().splitlines())}
    name = f"{size}-{disk.stem}-{choice}"
    image = "magic64-vice.bin" if size == 64 else "magic128.bin"
    commands = ["break $d90a", "g", "delete", "> $ae 08", launch_key(),
                f'break ${labels["setupWait"]:04x}', "g", "delete",
                f'> ${labels["inputChoice"]:04x} {choice:02x}', setup_return(label_file=symbols)]
    checks = []

    def stop(pc, go="g"):
        commands.extend([f"break ${pc:04x}", go, "delete"])

    def compare(addr, data):
        path = work/f"{name}-{len(checks)}.bin"
        path.unlink(missing_ok=True)
        checks.append((path, data))
        commands.extend(["bank ram", f'bsave "{path}" 0 ${addr:04x} ${addr+len(data)-1:04x}', "bank default"])

    stop(0x09e8)
    if size == 128:
        compare(0x6000, bytes([0xaa, 0x55])*4000)
    if choice:
        driver = Path(f"build/input/{choice}.bin").read_bytes()
        compare(0xfb80, driver[:10])
        compare(0xfb98, driver[24:])
        if choice == 3:
            compare(0xfb8e, bytes([126,126,130,130,15,15,15,15]))
    stop(0x51a8)
    if size == 128:
        compare(0x1956, Path("build/embedded/record0").read_bytes())
    stop(0xc2f6)
    if disk == app:
        for i in range(1, 6):
            # Use the actual record selector, including its loaded-record flag.
            commands.append(f"> $0700 20 {0x17+3*(i-1):02x} 54")
            stop(0x0703, "g $0700")
            compare(0x5b46, Path(f"build/embedded/record{i}").read_bytes())
        commands += ["> $7e 00", "> $0700 20 a3 55"]
        stop(0x5b4c, "g $0700")
        commands += ["> $0700 a9 40 85 0e a9 07 85 0f a9 00 85 02 20 08 c2",
                     "> $0740 47 65 6f 57 72 69 74 65 00"]
        stop(0x2b31, "g $0700")
        stop(0xc256)
        stop(0x51a8, "g $c22c")
        compare(0x1956, Path("build/embedded/record0").read_bytes())
        stop(0xc2f6)
    monitor = work/f"{name}.mon"
    trace = work/f"{name}.trace"
    monitor.write_text("\n".join(commands+["quit", ""]))
    trace.write_text("")
    with (work/f"{name}.log").open("w") as log:
        run([sys.argv[1], "-default", "-directory", Path("build/emulation/vice/data").resolve(),
             "-console", "+sound", "-warp", "-pal", "-cartmagic", Path("build")/image,
             "-ramsize", "64", "+trapdevice8", "-drive8type", "1541", "-drive8truedrive",
             "-attach8ro", "-8", disk.resolve(), "-drive9type", "0", "-initbreak", "reset",
             "-moncommands", monitor.resolve(), "-monlogname", trace.resolve(), "-monlog",
             "-limitcycles", "180000000"], stdout=log, stderr=STDOUT, check=True, timeout=100)
    for path, data in checks:
        assert path.read_bytes() == data, path
    log = trace.read_text().lower()
    assert log.count(".c:c2f6 ") == 1+(disk == app)
    ticks = [int(n) for n in re.findall(r"\.c:(?:09e8|51a8) .*? (\d+)$", log, re.M)]
    print(name, "DeskTop handoff cycles", ticks[1]-ticks[0], flush=True)
    return ticks[1]-ticks[0]


slow = boot(64, desk, 1)
fast = boot(128, desk, 1)
assert fast < slow
for selection in range(2, 6):
    boot(64, desk, selection)
for selection in range(1, 6):
    boot(128, blank, selection)
boot(128, app, 0)
print("Magic128 empty D64, all DeskTop records, Help, GeoWrite and EnterDeskTop OK")
