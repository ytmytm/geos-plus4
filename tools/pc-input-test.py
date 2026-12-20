"""Calibrate with real xplus4 SID conversions and reboot the same GEOS disk."""
from pathlib import Path
import re
from setup_return import setup_return
from vice_cart import launch_key, cartridge, symbols, magic
from subprocess import run, STDOUT

work = Path("build/input-vice")
disk = work/"analog.d64"
disk.write_bytes(Path("build/GEOS.D64").read_bytes())
labels = {name.lstrip("."): int(value, 16) for _, value, name in
          (line.split() for line in symbols.read_text().splitlines())}


def profile_offset(image):
    def offset(track, sector):
        return (sum(([21]*17+[19]*7+[18]*6+[17]*5)[:track-1])+sector)*256

    block = offset(18, 1)
    while True:
        for i in range(block+2, block+256, 32):
            if image[i] and image[i+3:i+19].rstrip(b"\xa0") == b"PC JOY":
                assert image[i+21:i+23] == bytes([0, 10])
                first = offset(*image[i+1:i+3])
                assert image[first] and image[first+2:first+12] == Path("build/input/3.bin").read_bytes()[:10]
                return first+2+labels["limits"]-0xfb80
        assert image[block], "PC JOY missing"
        block = offset(*image[block:block+2])


def boot(name, motions, unit=8, protected=False, missing=False):
    before = disk.read_bytes()
    offset = None if missing else profile_offset(before)

    def stop(label):
        return [f'break ${labels[label]:04x}', 'g', 'delete']

    cmds = ["break $d90a", "g", "delete", launch_key(),
            *stop("timerKey"), "r a=$fe"]
    for _ in range(4):  # Keyboard, 1351, KoalaPad, PC Joy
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
    cmds += [*stop("launch"), "trace store $ff06", "trace exec $ffd5", "trace exec $ffd8",
             "break $0900", "g", "delete", "trace store $ff06",
             f'trace exec ${labels["pcBoot"]:04x}', f'trace exec ${labels["pcError"]:04x}',
             "trace exec $c1e7", "break $09e8", "g", "delete", "bank ram",
             f'bsave "{result}" 0 ${lo:04x} ${lo+7:04x}', 'bank default',
             'break $c2f6', 'g', 'delete']
    if protected:
        # The disk still contains the previous calibration. A soft restart
        # must retain the new RAM values without reading or writing PC JOY.
        warm = work/"warm.bin"
        warm.unlink(missing_ok=True)
        cmds += ["break $d90a", "reset 0", "g", "delete", launch_key(),
                 setup_return(), "break $0900", "g", "delete",
                 f'trace exec ${labels["readInput"]:04x}', "trace exec $c1e7",
                 "break $09e8", "g", "delete", "bank ram",
                 f'bsave "{warm}" 0 ${lo:04x} ${lo+7:04x}', "bank default",
                 "break $c2f6", "g", "delete"]
    cmds.append("quit")
    monitor = work/f"{name}.mon"
    trace = work/f"{name}.trace"
    trace.write_text("")
    monitor.write_text("\n".join(cmds+[""]))
    with (work/f"{name}.log").open("w") as log:
        run([work/"xplus4-test", "-default", "-directory", Path("build/emulation/vice/data").resolve(),
             "-console", "+sound", "-warp", "-sidcart", "-sidcartjoy", "-controlport11device",
             "2", "-paddles1inputjoyaxis", *cartridge, "+trapdevice8", "+trapdevice9",
             "-drive8type", "1541" if unit == 8 else "0", "-drive9type", "1551" if unit == 9 else "0",
             f"-drive{unit}truedrive", *([f"-attach{unit}ro"] if protected else []), f"-{unit}", disk.resolve(),
             "-initbreak", "reset", "-moncommands", monitor.resolve(),
             "-monlogname", trace.resolve(), "-monlog",
             "-limitcycles", "180000000"], stdout=log, stderr=STDOUT, check=True, timeout=100)
    log = trace.read_text(errors="replace").lower()
    assert ".c:ffd5 " not in log and ".c:ffd8 " not in log
    assert ".c:0900 " in log and ".c:c2f6 " in log
    stores = re.findall(r"trace store ff06.*?\n\.c:.... .*? a:(..)", log)
    assert stores[-1] == "3b" and all(not int(a, 16) & 16 for a in stores[:-1]), stores
    assert log.index(".c:09c3 ") < log.index(f'.c:{labels["pcBoot"]:04x} ')
    assert (f'.c:{labels["pcError"]:04x} ' in log) == (protected or (missing and bool(motions))), name
    assert log.count(".c:c1e7 ") == int(bool(motions) and not missing), name
    values = result.read_bytes()
    if protected:
        assert warm.read_bytes() == values and log.count(".c:c2f6 ") == 2
        assert f'.c:{labels["readInput"]:04x} ' not in log
    expected = bytearray(before)
    if not protected and not missing:
        expected[offset:offset+8] = values
    assert disk.read_bytes() == expected, name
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
assert boot("protected", [(128,128), (32,128), (224,128), (128,48), (128,240)], protected=True) != changed
print("1541 PC JOY in-place calibration, reload, replacement, read-only fallback and soft restart OK")
disk.write_bytes(Path("build/GEOS.D64").read_bytes())
second = boot("create-b", [(128,128), (32,128), (224,128), (128,48), (128,240)], 9)
assert boot("load-b", [], 9) == second
print("1551 B PC JOY in-place calibration and reload OK")

if magic:
    # Remove the directory entry, leaving no file to update or recreate.
    image = bytearray(disk.read_bytes())
    entry = image.index(b"PC JOY"+b"\xa0"*10)-3
    assert image[entry+21:entry+23] == bytes([0,10])
    image[entry:entry+30] = bytes(30)
    disk.write_bytes(image)
    assert boot("missing", [], missing=True) == bytes([126,126,130,130,15,15,15,15])
    volatile = boot("volatile", [(96,96), (12,96), (194,96), (96,23), (96,180)], missing=True)
    assert volatile[:4] == bytes([94,94,99,99])
    print("ROM PC JOY defaults and session-only calibration with no disk file OK")
