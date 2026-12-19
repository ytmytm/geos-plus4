"""Hold each mapping for several frames with IRQs masked and DeskTop frozen."""
from pathlib import Path
from vice_cart import launch_key
from subprocess import run, STDOUT
from PIL import Image
from setup_return import setup_return

for variant in ("input-vice", "ted-vice"):
    work = Path("build")/variant
    disk = work/"ted.d64"
    disk.write_bytes(Path("build/GEOS.D64").read_bytes())
    commands = ["break $d90a", "g", "delete", launch_key(), setup_return("S"),
                "break $c2f6", "g", "delete",
                f'bsave "{work}/desktop.bin" 0 $9800 $bfff', "break $0713"]
    for name, bank, mapping in (("home", "ff", "3f"), ("hannes", "7e", "3f"),
                                ("ramfixed", "3e", "3f"), ("rom", "ff", "3e"),
                                ("romfixed", "bf", "3e"), ("both", "3e", "3e")):
        (work/f"{name}.png").unlink(missing_ok=True)
        commands += [f"> $0700 78 a9 {bank} 8d 16 fd 8d {mapping} ff a0 00 a2 00 ca d0 fd 88 d0 f8 ea",
                     "> $fdda 00", "g $0700", f'screenshot "{work}/{name}.png" 2']
    monitor = work/"ted.mon"
    monitor.write_text("\n".join(commands+["quit", ""]))
    with (work/"ted.log").open("w") as log:
        run([work/"xplus4", "-default", "-directory", Path("build/emulation/vice/data").resolve(), "-console",
             "+sound", "-warp", "-c1", "build/geos.bin", "-ramsize", "256", "-memoryexphack", "2",
             "+trapdevice8", "-drive8type", "1541", "-drive8truedrive", "-8", disk.resolve(),
             "-initbreak", "reset", "-moncommands", monitor.resolve(), "-limitcycles", "180000000"],
            stdout=log, stderr=STDOUT, check=True, timeout=100)
    home, hannes, rom = [list(Image.open(work/f"{name}.png").convert("RGB").getdata())
                         for name in ("home", "hannes", "rom")]
    for name, data in (("Hannes", hannes), ("ROM", rom)):
        print(variant, name, sum(x != y for x, y in zip(home, data)), "changed pixels")
    assert home == hannes
    assert (home == rom) == (variant == "ted-vice")
    for name in ("ramfixed", "romfixed", "both"):
        data = list(Image.open(work/f"{name}.png").convert("RGB").getdata())
        assert data == (home if name == "ramfixed" else rom), name
