"""Calibrate with real xplus4 SID conversions and reboot the same GEOS disk."""
from pathlib import Path
from functools import reduce
from operator import xor
import re
from subprocess import run, STDOUT

work = Path("build/input-vice")
disk = work/"analog.d64"
disk.write_bytes(Path("build/GEOS.D64").read_bytes())
labels = {name.lstrip("."): int(value, 16) for _, value, name in
          (line.split() for line in Path("build/cart.lbl").read_text().splitlines())}


def check_prg(image, values):
    # Follow the D64 directory and verify the actual linked sector, since
    # a DOS replacement can leave the old data in a free block.
    def sector(track, index):
        start = (sum(([21]*17+[19]*7+[18]*6+[17]*5)[:track-1])+index)*256
        return image[start:start+256]

    block = sector(18, 1)
    entries = []
    while True:
        for i in range(2, 256, 32):
            if block[i] and block[i+3:i+19].rstrip(b"\xa0") == b"PC-JOY CALIB":
                entries.append(block[i:i+30])
        if not block[0]:
            break
        block = sector(*block[:2])
    entry, = entries
    assert entry[0] == 0x82 and entry[19:] == bytes(9)+b"\x01\0", entry
    assert sector(*entry[1:3])[:17] == b"\0\x10\0\x78PCJ\x01"+values+bytes([reduce(xor, values)])


def boot(name, motions, unit=8):
    def stop(label):
        return [f'break ${labels[label]:04x}', 'g', 'delete']

    cmds = ["break $d90a", "g", "delete", "> $055d $08 $12",
            *stop("timerKey"), "r a=$fe"]
    for _ in range(3):
        cmds += stop("calInputKey")+["r a=$fd"]
    if motions:
        cmds += stop("calibrateKey")+["r a=$df"]
        for i, (x, y) in enumerate(motions):
            # Leave FIRE held into the next prompt, then release and settle the axes.
            cmds += stop("calPrompt")
            cmds += [f"> $5ff0 03 ${x:02x} ${y:02x} 00",
                     f'break ${labels["calSample"]:04x}', 'ignore 1 200', 'g', 'delete']
            if i == 2:
                cmds += [f'screenshot "{work}/calibrate.png" 2']
            cmds += [f"> $5ff0 03 ${x:02x} ${y:02x} 0{1+i%2}", *stop("calAccepted"),
                     f'bsave "{work}/{name}-{i}.row" 0 $66f8 $671f']
        cmds += ["> $5ff0 03 80 80 00", *stop("setupWait")]
    cmds += stop("setupKey")+["r a=$fd"]
    lo = labels["limits"]
    result = work/f"{name}.bin"
    result.unlink(missing_ok=True)
    cmds += [*stop("pcBoot"), "trace store $ff06", 'trace exec $ffd5', 'trace exec $ffd8',
             f'trace exec ${labels["pcSuccess"]:04x}', f'break ${labels["pcError"]:04x}',
             'break $0900', 'g', 'delete', 'break $09e8', 'g', 'delete', 'bank ram',
             f'bsave "{result}" 0 ${lo:04x} ${lo+7:04x}', 'bank default',
             'break $c2f6', 'g', 'delete', 'quit']
    monitor = work/f"{name}.mon"
    trace = work/f"{name}.trace"
    trace.write_text("")
    monitor.write_text("\n".join(cmds+[""]))
    with (work/f"{name}.log").open("w") as log:
        run([work/"xplus4-test", "-default", "-directory", "/usr/local/share/vice",
             "-console", "+sound", "-warp", "-sidcart", "-sidcartjoy", "-controlport11device",
             "2", "-paddles1inputjoyaxis", "-c1", "build/geos.bin", "+trapdevice8", "+trapdevice9",
             "-drive8type", "1541" if unit == 8 else "0", "-drive9type", "1551" if unit == 9 else "0",
             f"-drive{unit}truedrive", f"-{unit}", disk.resolve(),
             "-initbreak", "reset", "-moncommands", monitor.resolve(),
             "-monlogname", trace.resolve(), "-monlog",
             "-limitcycles", "180000000"], stdout=log, stderr=STDOUT, check=True, timeout=100)
    assert f'.C:{labels["pcSuccess"]:04x}' in trace.read_text(errors="replace")
    log = trace.read_text(errors="replace").lower()
    assert ".c:ffd5 " in log and (".c:ffd8 " in log) == bool(motions)
    assert ".c:0900 " in log and ".c:c2f6 " in log
    stores = re.findall(r"trace store ff06.*?\n\.c:.... .*? a:(..)", log)
    assert stores and all(not int(a, 16) & 16 for a in stores), stores
    values = result.read_bytes()
    check_prg(disk.read_bytes(), values)
    if motions:
        samples = []
        for i, prompt in enumerate(("CENTER", "MAX LEFT", "MAX RIGHT", "MAX UP", "MAX DOWN")):
            row = (work/f"{name}-{i}.row").read_bytes()
            text = "".join(chr(c+64 if c < 32 else c) for c in row)
            assert text[2:12].strip() == prompt and text[13:17] == "POTX" and text[24:28] == "POTY"
            x, y = int(text[18:21]), int(text[29:32])
            for value, ideal in zip((x, y), motions[i]):
                assert ideal <= value <= ideal+ideal*5//255
            samples.append((x, y))
        _, left, right, up, down = samples
        assert list(values[4:]) == [(values[0]-left[0])//8, (values[1]-up[1])//8,
                                    (right[0]-values[2])//8, (down[1]-values[3])//8]
    return values


values = boot("create", [(128,128), (32,128), (224,128), (128,48), (128,240)])

assert boot("load", []) == values
assert values[:4] == bytes([126, 126, 132, 132])
assert 11 <= values[4] <= 12 and 9 <= values[5] <= 10
assert 11 <= values[6] <= 12 and 13 <= values[7] <= 14
before = disk.read_bytes()
changed = boot("update", [(96, 96), (12, 96), (194, 96), (96, 23), (96, 180)])
assert changed[:4] == bytes([94, 94, 99, 99])
after = disk.read_bytes()
assert before != after
assert boot("reload", []) == changed and disk.read_bytes() == after
print("PC-JOY CALIB plain PRG, KERNAL SAVE, replacement and LOAD on 1541 A OK")
disk.write_bytes(Path("build/GEOS.D64").read_bytes())
second = boot("create-b", [(128,128), (32,128), (224,128), (128,48), (128,240)], 9)
assert boot("load-b", [], 9) == second
print("PC-JOY CALIB KERNAL SAVE and LOAD on 1551 B OK")
