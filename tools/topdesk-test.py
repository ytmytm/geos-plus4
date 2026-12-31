"""Exercise the English desktop VLIR files on disposable PAL xplus4 images."""
from pathlib import Path
import re
from subprocess import run, STDOUT
import sys

from geos_disk import Disk
from setup_return import setup_return
from vice_cart import cartridge, embedded, launch_key, variant

classic = "--desktop22" in sys.argv
_, vice, data, case = sys.argv[:4]
base = Path("build")
root = base/"vlir"
work = root/f"vice-{variant or '32'}-{case}"
work.mkdir(exist_ok=True)
symbols = {name: int(value, 16) for name, value in
           re.findall(r"^(\w+) = \$([0-9A-F]+)", (root/"main.inc").read_text(), re.M)}
for p in work.glob("*.bin"):
    p.unlink()
for p in work.glob("*.png"):
    p.unlink()


def address(name, record=0):
    listing = (root/f"record{record:02}.lst").read_text()
    return re.search(rf"^00(....) +[12] +{name}:", listing, re.M)[1]


def snapshot(name):
    return [f'screenshot "{work}/{name}.png" 2', f'bsave "{work}/{name}.bin" 0 $0400 $050f']


def idle(count=32):
    return ["break $c2f6", f"ignore 1 {count}", "break $cd9e", "g", "delete"]


def press(x, y, hold=2):
    # The window manager spins waiting for release. Count IRQs here.
    return [f"> $0039 20 {x & 255:02x} {x >> 8:02x} {y:02x}", "> $8505 00",
            "break $f7e2", f"ignore 1 {hold}", "g", "delete",
            f"> $0039 20 {x & 255:02x} {x >> 8:02x} {y:02x}", "> $8505 80", *idle()]


def action(label):
    # RTS to the GEOS loop. This also permits handlers that reset SP.
    return ["> $01fe f5 c2", "r sp=$fd", "break $c2f6", "break $cd9e",
            "g $"+address(label), "delete", *idle()]


def windows(name):
    buf = (work/f"{name}.bin").read_bytes()
    offset = symbols["C0448"]-0x400
    drives = symbols["C04F8"]-0x400
    return {buf[drives+i] for i in range(4) if buf[offset+i]}


def contents(path):
    disk = Disk(path)
    files = {f.name: f for f in disk.read()}
    return files, set(disk.free())


whole = case.startswith("diskcopy")
rename = case.startswith("rename")
ext = "D"+case[-2:] if case.startswith(("validate", "format", "diskcopy", "rename", "colors")) else "D81"
models = {"D64": 1541, "D71": 1571, "D81": 1581}
flags = []
drives = [(8, models[ext], ext), (9, 1551, "D64"), (10, 1571, "D71"), (11, 1541, "D64")]
boot = 8
keys = ""
if classic and case == "bootD":
    boot, ext = 11, "D64"
if case in ("mouse", "selector") or classic and case in (
        "clock", "ram", "about", "geos", "accessory", "duplicate", "apps", "file-name", "undelete", "erase"):
    boot = 9
    drives = [(8, 1551, "D64"), (9, 1581, "D81")]
    flags = ["-ramsize", "1024", "-memoryexphack", "3", "-drive10type", "0", "-drive11type", "0"]
    keys = "RRRS"
    if case == "mouse":
        flags += ["-sidcart", "-sidcartaddress", "0xfd40", "-sidcartjoy", "-controlport11device", "1351", "-mouse"]
        keys = "II"+keys
if whole:
    boot = 9
    drives = [(8, models[ext], ext), (9, models[ext], ext)]
    flags = ["-drive10type", "0", "-drive11type", "0"]
for unit, model, image in drives:
    path = work/f"{unit}.{image}"
    source = base/f"GEOS.{image}"
    if whole and unit == 8:
        # Use the empty disk produced by the corresponding format case.
        source = root/f"vice-{variant or '32'}-format{ext[1:]}"/f"8.{ext}"
        blank = Disk(source)
        assert not blank.read()
        offset = 4 if ext == "D81" else 144
        blank_name = bytes(blank.header[offset:offset+16]).rstrip(b"\xa0")
        # A quick format leaves old file data in unallocated sectors.
        for ts in blank.free():
            blank.page(*ts)[:] = bytes(256)
        path.write_bytes(blank.data)
    else:
        path.write_bytes(source.read_bytes())
    disk = Disk(path)
    directory = disk.page(*disk.header[:2])
    if (embedded or case == "bootD" and unit != boot) and not (whole and unit == 8):
        assert directory[5:13] == b"DESK TOP"
        directory[5:13] = b"HIDE TOP"
    if case == "copy" and unit == 9:
        assert directory[37:45] == b"GeoWrite"
        directory[37:45] = b"TESTCOPY"
    path.write_bytes(disk.data)
    flags += [f"+trapdevice{unit}", f"-drive{unit}type", str(model),
              f"-drive{unit}truedrive", f"-{unit}", path.resolve()]

target = work/f"{boot}.{ext}"
before, free = contents(target)
if classic and case.startswith("validate"):
    # Leave an orphan at the high end of the disk. A no-op cannot pass.
    disk = Disk(target)
    disk.allocate(max(free))
    target.write_bytes(disk.data)
commands = ["break $d90a", "g", "delete", f"> $ae {boot:02x}", launch_key(), setup_return(keys),
            "break $"+address("MainInit" if classic else "MAININIT"), "g", "delete"]
if case != "mouse":
    commands += ["> $fb86 60", "> $fb83 60", "> $8505 80"]
commands += [*idle(100), *snapshot("boot")]
settle = ["break $f7e2", "ignore 1 40", "break $cd9e", "g", "delete", *idle()]
if classic and case != "mouse":
    from desktop22_test import exercise
    commands += exercise(case, press, idle, settle, snapshot, address, work, symbols)
elif case == "mouse":
    # Observe the actual driver, slot types and button after boot from B.
    commands += ["m fb89 fb89", "m 848e 8491", "m 8505 8505"]
elif case == "selector":
    # Open the menu and move onto the item before pressing the button.
    menu = [*press(13, 6), "> $003a 28 00 24", *idle(), *press(40, 36, 12)]
    commands += ["m ff19 ff19", *menu, *snapshot("selector"), *press(209, 111), *snapshot("cancel"),
                 *menu, *press(101, 87), *press(209, 48), *snapshot("calculator"),
                 f'bsave "{work}/rechner.bin" 0 $5240 $524f', *press(198, 101),
                 *settle, "m 849b 849c", "m ff19 ff19", *snapshot("returned"),
                 *press(182, 6), "> $003a d3 00 40", *idle(), *press(211, 64, 12), *settle,
                 *snapshot("colors"), "m 9e75 9e7a", "m 9eed 9ef2", *press(245, 152), *settle, "m 849b 849c"]
elif whole or rename:
    # Move over the row before pressing, as in the selector test.
    y = 64 if whole else 22
    commands += [*press(100, 6), f"> $003a 73 00 {y:02x}", *idle(), *press(115, y, 12),
                 *settle, *snapshot("dialog")]
    if whole:
        commands += press(207, 46)
    else:
        for key in b"Q\r":
            commands += [f"> 87d7 00 01 00 {key:02x}", "> 0039 80", *idle(4)]
    commands += settle
elif case == "windows":
    commands += [*press(23, 55), *snapshot("ab"), *press(23, 78), *snapshot("limit"),
                 *press(206, 111), *snapshot("restored"), *press(55, 20),
                 *press(23, 78), *snapshot("bc"), *press(55, 20), *press(23, 103),
                 *snapshot("bd"), *action("MR399E"), *snapshot("info")]
elif case == "retry":
    # Fail one ReadRecord after a successful PointRecord.
    commands += [f'bsave "{work}/vector.bin" 0 $c28c $c28e',
                 "> $c28c a2 05 60", "r a=$01", *action("Z072C"), *snapshot("error"),
                 f'bload "{work}/vector.bin" 0 $c28c', "r a=$01", *action("Z072C"),
                 f'bsave "{work}/loaded.bin" 0 ${symbols["BASE_MOD_A"]:04x} ${symbols["BASE_MOD_A"]+63:04x}']
elif case == "copy":
    # Select, let the double-click interval expire, pick up and drop.
    commands += [*press(23, 55), *press(148, 138, 36), *press(148, 138),
                 *press(130, 68), *snapshot("copy"), *press(208, 46),
                 *snapshot("replace"), *press(208, 46)]
elif case == "apps":
    commands += [*press(148, 43), *press(148, 43), *snapshot("geowrite"),
                 *press(177, 112), *snapshot("return")]
elif case == "devices":
    commands += ["r x=$0a", "r a=$09", *action("Z3A0D"), "m cedb cee0",
                 "m 848e 8491", "> $04 01", "> $0e "+symbols["V0470"].to_bytes(2, "little").hex(" "),
                 f'> ${symbols["V0470"]:04x} '+b"KEYBOARD\0".hex(" "), *action("S2931"),
                 "m fb89 fb89", "m 88cb 88d2"]
elif case == "accessory":
    commands += ["> $04 01", "> $0e "+symbols["V0470"].to_bytes(2, "little").hex(" "),
                 f'> ${symbols["V0470"]:04x} '+b"SELECT PRINTER\0".hex(" "), *action("S2931"),
                 f'bsave "{work}/printer.bin" 0 $5c00 $5c0f']
elif case in ("format64", "format71", "format81"):
    # Open the dialog, then invoke its confirm handler with a test name.
    commands += [*action("MR39E9"), *snapshot("format"),
                 f'> ${symbols["V0472"]:04x} '+b"P4 FORMAT\0".hex(" "),
                 "> $01fc f5 c2", "r sp=$fb", "break $c2f6", "break $cd9e",
                 "g $"+address("z7AC5", 1), "delete"]
elif case in ("validate64", "validate71", "validate81"):
    commands += ["trace exec $"+address("p4Commit", 1), *action("MR3962")]
else:
    raise SystemExit(f"Unknown TopDesk test {case}")
commands += [*snapshot("end"), "quit"]
monitor = work/"click.mon"
monitor.write_text("\n".join(commands)+"\n")
trace = work/"trace"
trace.write_text("")
cycle_limit = "1250000000"
if whole:
    cycle_limit = "6000000000" if classic else "4200000000"
with (work/"vice.log").open("w") as log:
    run([vice, "-default", "-directory", data, "-console", "+sound", "-pal", "-warp",
         *cartridge, *flags, "-initbreak", "reset", "-moncommands", monitor,
         "-monlogname", trace, "-monlog", "-limitcycles", cycle_limit],
        stdout=log, stderr=STDOUT, check=True, timeout=600 if whole else 220)
log = trace.read_text(encoding="latin1").lower()
assert ".c:cd9e " not in log and (work/"end.bin").exists(), work
if not classic:
    assert windows("boot") == {boot}
    assert (work/"boot.bin").read_bytes()[:8] == b"DESK TOP"
if case == "mouse":
    assert re.search(r">c:fb89\s+01", log)
    assert re.search(r">c:848e\s+01 03 83 00", log)
    assert re.search(r">c:8505\s+80", log)
elif classic and case.startswith("colors"):
    pad = (work/"pad.ted").read_bytes()
    prefs = before["Pad Color Pref"].records[0]
    for name in ("first", "second"):
        restored = (work/f"{name}.ted").read_bytes()
        for start, size in ((0, 1000), (1024, 1000), (2048, 8000)):
            for offset in range(start, start+size):
                assert restored[offset] == pad[offset], (name, hex(0x9800+offset))
    # Each file type supplies the low hue and high luminance nibbles.
    for i, file in enumerate(list(before.values())[:8]):
        ink = prefs[2+file.entry[22]]
        hues = (prefs[0] & 0xf0) | (ink & 15)
        luma = (prefs[1] & 15) | (ink & 0xf0)
        pos = (6+5*(i//4))*40 + 5+7*(i%4)
        for row in range(pos, pos+120, 40):
            assert pad[row:row+3] == bytes([luma])*3, file.name
            assert pad[row+1024:row+1027] == bytes([hues])*3, file.name
elif classic and case in ("about", "geos", "bootD"):
    assert (work/"credit.bin").read_bytes() == b"Enhanced in 2026 by Maciej Witkowiak"
elif classic and case == "devices":
    assert re.findall(r">c:848e\s+([0-9a-f ]{11})", log) == ["03 02 01 01", "03 01 01 02"]
elif classic and case == "ram":
    assert re.search(r">c:848e\s+01 83 03 00", log) and "52 41 4d 31  35 38 31" in log
elif classic and case == "clock":
    assert len(set(re.findall(r">c:84a3\s+(.. ..)", log))) == 2
    assert re.search(r">c:8516\s+1a 0c 1b 13\s+01", log)
elif classic and case == "selector":
    assert re.search(r">c:fb89\s+06", log) and "4b 45 59 42  4f 41 52 44" in log
elif classic and case == "accessory":
    assert (work/"rechner.bin").read_bytes() == before["Rechner"].records[0][:16]
elif classic and case == "apps":
    main = bytes.fromhex(address("u_appMain"))[::-1].hex(" ")
    vectors = re.findall(r">c:849b\s+(.. ..)", log)
    assert len(vectors) == 2 and vectors[0] != main and vectors[1] == main, vectors
elif classic and case == "erase":
    files, remaining = contents(target)
    assert not files and len(remaining) == 3160
elif classic and case == "undelete":
    assert contents(target) == (before, free)
    assert (work/"deleted.png").read_bytes() != (work/"end.png").read_bytes()
elif classic and case == "file-name":
    files, remaining = contents(target)
    assert remaining == free and "GEOPAINT" not in files
    assert files["GEOPAINTX"].records == before["GEOPAINT"].records
elif classic and case == "duplicate":
    files, remaining = contents(target)
    assert files["GeoWriteX"].records == before["GeoWrite"].records
    assert len(free)-len(remaining) in (before["GeoWrite"].blocks, before["GeoWrite"].blocks+1)
elif case == "selector":
    assert windows("cancel") == windows("returned") == windows("end") == {9}
    border = re.findall(r">c:ff19\s+(..)", log)
    assert len(border) == 2 and border[0] == border[1], border
    # OK and Cancel each occupy six TED attribute cells at x=232.
    for row in (15, 18):
        attr = 0x9c00 + row*40 + 29
        assert re.search(rf">c:{attr:04x}(?:\s+01){{6}}", log)
    assert (work/"rechner.bin").read_bytes() == before["Rechner"].records[0][:16]
    main = symbols["S1160"].to_bytes(2, "little").hex(" ")
    assert len(re.findall(r">c:849b\s+"+main, log)) == 2
elif case == "windows":
    for name in ("ab", "limit", "restored"):
        assert windows(name) == {8, 9}, name
    assert windows("bc") == {9, 10} and windows("bd") == {9, 11}
elif case == "retry":
    offset = symbols["V0422"]-0x400
    assert (work/"error.bin").read_bytes()[offset] == (1 if embedded else 0)
    assert (work/"end.bin").read_bytes()[offset] == 1
    assert (work/"loaded.bin").read_bytes() == (root/"record01.bin").read_bytes()[:64]
elif case == "copy":
    source = contents(work/"9.D64")[0]["TESTCOPY"]
    files, remaining = contents(target)
    assert files["TESTCOPY"].info == source.info and files["TESTCOPY"].records == source.records
    assert len(free)-len(remaining) in (source.blocks, source.blocks+1)
elif case == "apps":
    assert (work/"geowrite.bin").read_bytes()[:8] != b"DESK TOP"
    assert windows("return") == {8} and (work/"return.bin").read_bytes()[:8] == b"DESK TOP"
elif case == "devices":
    assert re.search(r">c:848e\s+03 02 01 01", log)
    assert re.search(r">c:cedb\s+.. 0a 09 06", log)
    assert re.search(r">c:fb89\s+06", log) and "4b 45 59 42  4f 41 52 44" in log
elif case == "accessory":
    assert (work/"printer.bin").read_bytes() == before["SELECT PRINTER"].records[0][:16]
elif whole or rename:
    dest = work/f"8.{ext}"
    assert contents(dest) == (before, free)
    pos = 4 if ext == "D81" else 144
    def title(path):
        return bytes(Disk(path).header[pos:pos+16]).rstrip(b"\xa0")
    assert title(dest) == (blank_name if whole else title(base/f"GEOS.{ext}") + b"Q")
elif case.startswith("format"):
    disk = Disk(target)
    offset = 4 if ext == "D81" else 144
    assert disk.header[offset:offset+9] == b"P4 FORMAT"
    assert not list(disk.read())
    assert len(list(disk.free())) == {"D64": 664, "D71": 1328, "D81": 3160}[ext]
else:
    if not classic:
        assert ".c:"+address("p4Commit", 1).lower()+" " in log
    assert contents(target) == (before, free)
print(f"{case} passed in {work}")
