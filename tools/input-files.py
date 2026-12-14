"""Build Plus/4 INPUT files and check each c1541 import against its CVT."""
from pathlib import Path
from subprocess import run
from hashlib import sha256
import sys

out = Path("build/input")
out.mkdir(exist_ok=True, parents=True)
drivers = [
    ("JOYSTICK", "Plus/4 joystick in port 2"),
    ("1351", "Commodore 1351 in proportional mode on the SID cartridge"),
    ("KOALAPAD", "KoalaPad on the SID cartridge"),
    ("PC JOY", "Analog PC joystick on the SID cartridge. Calibrate at startup."),
    ("AMIGA", "Amiga mouse on the native NST Audio Extension"),
    ("SERIAL", "Microsoft 1200 baud serial mouse via the Plus/4 ACIA"),
]


def compile_driver(index):
    stem = out/str(index)
    run(["ca65", "-D", f"DEVICE={index}", "src/input/input.s", "-o", stem.with_suffix(".o")], check=True)
    run(["ld65", "-C", "src/input/driver.cfg", stem.with_suffix(".o"), "-m", stem.with_suffix(".map"),
         "-o", stem.with_suffix(".bin")], check=True)
    code = stem.with_suffix(".bin").read_bytes()
    assert len(code) == 368 and code[9] == index and code[:9:3] == b"LLL"
    return code


def fingerprint(code):
    a = b = 0
    for v in code[:10]+code[24:]:
        a = (a+v) & 255
        b = (b+a) & 255
    return bytes([a, b])


def icon(disk, name):
    path = out/("source-"+name+".cvt")
    path.unlink(missing_ok=True)
    run(["c1541", disk, "-geosread", name, path], check=True)
    picture = path.read_bytes()[254:320]
    path.unlink()
    assert picture[:3] == bytes([3, 21, 191])
    return picture


def convert(name, description, picture, code):
    cvt = bytearray(508)
    cvt[0] = 0x83
    cvt[3:19] = name.encode().ljust(16, b"\xa0")
    cvt[22:30] = bytes([10, 26, 1, 1, 0, 0, 3, 0])
    tag = b"SEQ formatted GEOS file V1.0"
    cvt[30:30+len(tag)] = tag
    # The info block in a CVT omits the two sector link bytes.
    info = memoryview(cvt)[254:]
    info[:66] = picture
    info[66:71] = bytes.fromhex("83 0a 00 80 fb")
    info[71:73] = (0xfb80+len(code)).to_bytes(2, "little")
    info[73:75] = b"\x80\xfb"
    info[75:91] = b"Input Drvr  V2.0"
    author = b"GEOS Plus/4"
    info[95:95+len(author)] = author
    info[158:158+len(description)] = description.encode()
    (out/(name+".cvt")).write_bytes(cvt+code)


def install(path):
    for name, _ in drivers:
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
    for index, (name, _) in enumerate(drivers[1:], 1):
        a, b = fingerprint(compile_driver(index))
        rows.append(f'    .byte {a},{b},"{name}",0')
    (out/"names.inc").write_text("\n".join(rows)+"\n")
else:
    disk = Path(sys.argv[1])
    assert sha256(disk.read_bytes()).hexdigest() == "acbe7166d7cc404f3f508a4b0baf6e6ea96965644b4047d05e5b31af4fa253b4"
    joy, mouse = icon(disk, "128 JOYSTICK"), icon(disk, "128 COMM 1351")
    # Clear the P in rows 12–18 of the 128 icon, keeping the right border.
    mouse = bytearray(mouse)
    assert mouse[3+12*3+2:3+19*3:3] == bytes.fromhex("f9 85 85 f9 81 81 81")
    mouse[3+12*3+2:3+19*3:3] = bytes([1])*7
    pc = icon(Path(sys.argv[2]), "PC-Joy")
    # Original 24 by 21 tablet, two buttons above the active area.
    pad = bytes.fromhex("03 15 bf")+b"".join(bytes.fromhex(line) for line in
        ["ffffff", "800001", "800001", "9ffff9", "a00005", "a3c3c5", "a00005", "affff5"] +
        ["a80015"]*8 + ["affff5", "a00005", "9ffff9", "800001", "ffffff"])
    pictures = [joy, mouse, pad, pc, mouse, mouse]
    for index, (name, description) in enumerate(drivers):
        code = (out/f"{index}.bin").read_bytes() if index else Path("build/high.prg").read_bytes()[-384:-3]
        convert(name, description, pictures[index], code)
    for pathname in sys.argv[3:]:
        install(Path(pathname))
