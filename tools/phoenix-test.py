"""Read the actual BASIC screen and key table after both VICE reset modes."""
from pathlib import Path
from subprocess import run, STDOUT
import sys
from vice_cart import cartridge

work = Path("build/phoenix")
work.mkdir(exist_ok=True)
rom = Path("build/geos.bin").read_bytes()
lo, hi = work/"lo.bin", work/"hi.bin"
lo.write_bytes(rom[:16384])
hi.write_bytes(rom[16384:])
for slot, args in enumerate((["-functionlo", lo, "-functionhi", hi],
                             cartridge, ["-c2", "build/geos.bin"])):
    commands = ["break $d90a"]
    dumps = []
    for mode in ("cold", "0", "1"):
        if mode != "cold":
            commands.append(f"reset {mode}")
        dump = work/f"{slot}-{mode}.bin"
        dump.unlink(missing_ok=True)
        dumps.append(dump)
        commands.extend(["g", f'bsave "{dump}" 0 $055f $0fe7'])
    monitor = work/"reset.mon"
    monitor.write_text("\n".join(commands+["quit", ""]))
    with (work/f"{slot}.log").open("w") as log:
        run([sys.argv[1], "-default", "-directory", Path("build/emulation/vice/data").resolve(),
             "-console", "+sound", "-warp", *args, "-initbreak", "reset",
             "-moncommands", monitor.resolve(), "-limitcycles", "12000000"],
            stdout=log, stderr=STDOUT, check=True, timeout=30)
    for dump in dumps:
        data = dump.read_bytes()
        banner = bytes(ord(c) & 63 for c in f"GEOS 3.53 ON KEY F{slot+1}")
        screen = data[0xc00-0x55f:]
        assert screen.index(banner) % 40 == 1, dump
        if slot:
            builtin = bytes(ord(c) & 63 for c in "3-PLUS-1 ON KEY F1")
            assert screen.index(builtin) % 40 == 1, dump
        offset = 8+sum(data[:slot])
        assert data[offset:offset+13] == f"SYS{(1525,1578,1546)[slot]}: GEOS".encode(), dump
    print(f"C{slot} GEOS greeting and F{slot+1} after cold boot and both resets OK")
