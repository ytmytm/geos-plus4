"""Feed captured GTK events to two real GEOS drivers on disposable D64 images."""
import os
from pathlib import Path
from vice_cart import launch_key
from subprocess import run, STDOUT
from setup_return import setup_return

work = Path("build/input-vice")
labels = {name.lstrip("."): int(value, 16) for _, value, name in
          (line.split() for line in Path("build/cart.lbl").read_text().splitlines())}


def exercise(name, choice, options, scale):
    disk = work/f"{name}.d64"
    disk.write_bytes(Path("build/GEOS.D64").read_bytes())
    commands = ["break $d90a", "g", "delete", "> $ae 08", launch_key(),
                f'break ${labels["setupWait"]:04x}', "g", "delete",
                f'> ${labels["inputChoice"]:04x} {choice:02x}', setup_return(),
                "break $c2f6", "g", "delete"]
    events = [(40, 40, 0), (72, 72, 0), (72, 72, 1), (72, 72, 0), (52, 52, 0),
              (80, 44, 0), (40, 40, 0)]
    samples = []
    for i, (x, y, down) in enumerate(events):
        point = work/f"{name}-{i}.xy"
        button = work/f"{name}-{i}.btn"
        for path in (point, button):
            path.unlink(missing_ok=True)
        samples.append((point, button))
        commands += [f"> $5ff0 05 {x:02x} {y:02x} {down:02x}",
                     "break $fb86", "ignore 1 40", "g", "delete", "bank ram",
                     f'bsave "{point}" 0 $003a $003c', f'bsave "{button}" 0 $8505 $8505', "bank default"]
    monitor = work/f"{name}.mon"
    monitor.write_text("\n".join(commands+["quit", ""]))
    with (work/f"{name}.log").open("w") as log:
        run([work/"xplus4-test", "-default", "-directory", Path("build/emulation/vice/data").resolve(), "-console",
             "+sound", "-warp", "-c1", "build/geos.bin", "+trapdevice8", "+trapdevice9",
             "-drive8type", "1541", "-drive8truedrive", "-8", disk.resolve(), "-drive9type", "0",
             *options.split(), "-initbreak", "reset", "-moncommands", monitor.resolve(),
             "-limitcycles", "200000000"], env=dict(os.environ, WSL_DISTRO_NAME="test"),
            stdout=log, stderr=STDOUT, check=True, timeout=120)
    results = []
    for point, button in samples:
        x, hi, y = point.read_bytes()
        results.append((x+256*hi, y, button.read_bytes()[0]))
    print(name, results, flush=True)
    x0, y0, _ = results[0]
    assert results == [(x0+(x-40)//scale, y0+(y-40)//scale, 128*(1-down)) for x, y, down in events]


exercise("amiga", 4, "-sidcart -sidcartjoy -controlport11device amiga -mouse", 2)
exercise("serial", 5, "-acia -serialmouse", 1)
