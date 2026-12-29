"""Build Plus/4 INPUT files and check each c1541 import against its CVT."""
from pathlib import Path
from subprocess import run
import sys

out = Path("build/input")
out.mkdir(exist_ok=True, parents=True)
drivers = [
    ("JOYSTICK 1+2", "Joystick connected to any port"),
    ("1351", "Commodore 1351 in proportional mode on the SID cartridge"),
    ("KOALAPAD", "KoalaPad on the SID cartridge"),
    ("PC JOY", "Analog PC joystick on the SID cartridge. Calibrate at startup."),
    ("AMIGA", "Amiga mouse on the native NST Audio Extension"),
    ("SERIAL", "Microsoft 1200 baud serial mouse via the Plus/4 ACIA"),
    ("KEYBOARD", "Hold CTRL and use the cursor keys to move. CTRL + SPACE clicks."),
]


def compile_driver(index):
    stem = out/str(index)
    run(["ca65", "-D", f"DEVICE={index}", "src/input/input.s", "-o", stem.with_suffix(".o")], check=True)
    run(["ld65", "-C", "src/input/driver.cfg", stem.with_suffix(".o"), "-m", stem.with_suffix(".map"),
         "-o", stem.with_suffix(".bin")], check=True)
    code = stem.with_suffix(".bin").read_bytes()
    assert len(code) == 368 and code[9] == index and code[:9:3] == b"LLL"


def icon(name):
    pixels = bytes.fromhex(Path(f"reference/icons/{name}.hex").read_text())
    assert len(pixels) == 3*21
    return bytes.fromhex("03 15 bf")+pixels


def convert(name, description, picture, code):
    cvt = bytearray(508)
    cvt[0] = 0x83
    cvt[3:19] = name.encode().ljust(16, b"\xa0")
    cvt[22:30] = bytes([10, 26, 12, 19, 13, 0, 3, 0])
    tag = b"SEQ formatted GEOS file V1.0"
    cvt[30:30+len(tag)] = tag
    # The info block in a CVT omits the two sector link bytes.
    info = memoryview(cvt)[254:]
    info[:66] = picture
    info[66:71] = bytes.fromhex("83 0a 00 80 fb")
    info[71:73] = (0xfb80+len(code)).to_bytes(2, "little")
    info[73:75] = b"\x80\xfb"
    info[75:91] = b"Input Drvr  V2.0"
    author = b"Maciej Witkowiak"
    info[95:95+len(author)] = author
    info[158:158+len(description)] = description.encode()
    (out/(name+".cvt")).write_bytes(cvt+code)


def keyboard():
    # Use the same relocated $FB80 code that startup copies from the boot payload.
    labels = {name.lstrip("."): int(value, 16) for _, value, name in
              (line.split() for line in Path("build/cart.lbl").read_text().splitlines())}
    prg = Path("build/geos.bin.boot.prg").read_bytes()
    base = int.from_bytes(prg[:2], "little") - 2
    code = prg[labels["keyboardImage"]-base:labels["keyboardEnd"]-base]
    assert 10 < len(code) <= 255 and code[:9:3] == b"LLL" and code[9] == 6
    return code.ljust(368, b"\0")


def install(path):
    for name, _ in drivers:
        if name == "KEYBOARD":
            # Keep the six-driver fixtures used by fixed-position drag tests.
            if path.parent.name == "fixtures":
                break
            if path.suffix != ".D64":
                (Path("build/fixtures")/path.name).write_bytes(path.read_bytes())
        src = out/(name+".cvt")
        check = out/"readback.cvt"
        expected = src.read_bytes()
        before = path.read_bytes()
        for attempt in range(2):
            check.unlink(missing_ok=True)
            run(["c1541", path, "-geoswrite", src, "-geosread", name, check], check=True)
            actual = bytearray(check.read_bytes())
            for i in (1, 19):
                actual[i:i+2] = bytes(2)
            if actual == expected:
                break
            path.write_bytes(before)
            # VICE 3.10 internal_write_geos_file tests an uninitialized
            # vlirBlock[0] after a full first SEQ data block. Retry once
            # only for an exact directory + info + first-block prefix.
            if attempt or actual != expected[:3*254]:
                raise AssertionError((path, name, len(actual)))
            print(f"Retrying truncated c1541 import of {name} on {path}", file=sys.stderr)
    check.unlink()


if sys.argv[1] == "compile":
    rows = []
    for index, (name, _) in enumerate(drivers[1:-1], 1):
        compile_driver(index)
        rows.append(f'    .byte "{name}",0')
    (out/"names.inc").write_text("\n".join(rows)+"\n")
else:
    joy, mouse, pc = icon("joystick"), icon("1351"), icon("pc-joy")
    # Original 24 by 21 tablet, two buttons above the active area.
    pad = bytes.fromhex("03 15 bf")+b"".join(bytes.fromhex(line) for line in
        ["ffffff", "800001", "800001", "9ffff9", "a00005", "a3c3c5", "a00005", "affff5"] +
        ["a80015"]*8 + ["affff5", "a00005", "9ffff9", "800001", "ffffff"])
    pictures = [joy, mouse, pad, pc, mouse, mouse, icon("keyboard")]
    for index, (name, description) in enumerate(drivers):
        if name == "KEYBOARD":
            code = keyboard()
        elif name == "JOYSTICK 1+2":
            code = Path("build/high.prg").read_bytes()[-384:-3]
        else:
            code = (out/f"{index}.bin").read_bytes()
        convert(name, description, pictures[index], code)
    for pathname in sys.argv[1:]:
        install(Path(pathname))
