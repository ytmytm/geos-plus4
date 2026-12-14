"""Calibrate with real xplus4 SID conversions and reboot the same GEOS disk."""
from pathlib import Path
from subprocess import run, STDOUT

work = Path("build/input-vice")
disk = work/"analog.d64"
disk.write_bytes(Path("build/GEOS.D64").read_bytes())
labels = {name.lstrip("."): int(value, 16) for _, value, name in
          (line.split() for line in Path("build/cart.lbl").read_text().splitlines())}


def boot(name, motions):
    def stop(label):
        return [f'break ${labels[label]:04x}', 'g', 'delete']

    cmds = ["break $d90a", "g", "delete", "> $055d $08 $12",
            *stop("timerKey"), "r a=$fe"]
    for _ in range(3):
        cmds += stop("calInputKey")+["r a=$fd"]
    if not motions:
        cmds += stop("setupKey")+["r a=$fd"]
    else:
        cmds += stop("calibrateKey")+["r a=$df"]
        for i, (x, y) in enumerate(motions):
            cmds += stop("calPrompt")
            # Send one host event before the next SID sample.
            cmds += [f"> $5ff0 03 ${x:02x} ${y:02x} 00", *stop("calKey"), "r fl=$02"]
        cmds += stop("calConfirm")+[f'break ${labels["calKey"]:04x}', 'ignore 1 200',
                                     'g', 'delete', f'screenshot "{work}/calibrate.png" 2', "r fl=$02"]
    lo = labels["limits"]
    result = work/f"{name}.bin"
    result.unlink(missing_ok=True)
    cmds += [*stop("pcBoot"), f'break ${labels["pcSuccess"]:04x}',
             f'break ${labels["pcError"]:04x}', 'g', 'delete', 'r', 'm 8400 841f',
             'm 8000 801f', 'm 0780 078f', 'm 5ff0 5ff4',
             f'bsave "{result}" 0 ${lo:04x} ${lo+7:04x}',
             'break $c2f6', 'g', 'delete', 'quit']
    monitor = work/f"{name}.mon"
    trace = work/f"{name}.trace"
    trace.write_text("")
    monitor.write_text("\n".join(cmds+[""]))
    with (work/f"{name}.log").open("w") as log:
        run([work/"xplus4-test", "-default", "-directory", "/usr/local/share/vice",
             "-console", "+sound", "-warp", "-sidcart", "-sidcartjoy", "-controlport11device",
             "2", "-paddles1inputjoyaxis", "-c1", "build/geos.bin", "+trapdevice8",
             "-drive8type", "1541", "-drive8truedrive", "-8", disk.resolve(),
             "-initbreak", "reset", "-moncommands", monitor.resolve(),
             "-monlogname", trace.resolve(), "-monlog",
             "-limitcycles", "180000000"], stdout=log, stderr=STDOUT, check=True, timeout=100)
    assert f'.C:{labels["pcSuccess"]:04x}' in trace.read_text(errors="replace")
    return result.read_bytes()


values = boot("create", [(128,128), (32,128), (128,48), (224,128), (128,240)])
print(list(values))
assert boot("load", []) == values
assert values[:4] == bytes([126, 126, 132, 132])
assert 11 <= values[4] <= 12 and 9 <= values[5] <= 10
assert 11 <= values[6] <= 12 and 13 <= values[7] <= 14
before = disk.read_bytes()
changed = boot("update", [(96, 96), (12, 96), (96, 23), (194, 96), (96, 180)])
assert changed[:4] == bytes([94, 94, 99, 99])
after = disk.read_bytes()
assert sum(before[i:i+256] != after[i:i+256] for i in range(0, len(before), 256)) == 1
assert boot("reload", []) == changed and disk.read_bytes() == after
print("Analog calibration, creation, one-sector update and cold reload on 1541 OK")
