"""Create, read and delete a multi-sector GEOS file on disposable images."""
from pathlib import Path
from subprocess import run, STDOUT
import sys
from vice_cart import launch_key, cartridge
import re
from setup_return import setup_return

ram = int(sys.argv[2][-1]) if len(sys.argv) > 2 and sys.argv[2].startswith("ram") else 0
native = len(sys.argv) > 2 and not ram
boot = int(sys.argv[2]) if native else 8
work = Path("build") / (f"files-{boot}" if native else "files")
if ram:
    work = Path(f"build/files-ram{ram}")
work.mkdir(exist_ok=True)
fixture = work/"transfer.bin"
run(["ca65", "src/tests/file-test.s", "-o", work/"transfer.o"], check=True)
run(["ld65", "-C", "src/tests/iec-test.cfg", work/"transfer.o", "-o", fixture,
     "-Ln", work/"transfer.lbl"], check=True)
done = (work/"transfer.lbl").read_text().split()[1]
flags = []
kinds = ("1571", "1581") if native else ("1551", "1541")
units = (9, 8) if native else (10, 9, 8)
before = {}
disks = {}
for number, kind in enumerate((*kinds, "0", "0"), 8):
    flags.extend([f"+trapdevice{number}", f"-drive{number}type", kind])
    if kind == "0":
        continue
    ext = "D"+kind[2:] if native else "D64"
    disk = work/f"{number}.{ext}"
    image = bytearray(Path("build", "GEOS."+ext).read_bytes())
    if native and boot == 9:
        # Force file allocation past T35 on D71 and T40 on D81.
        if number == 8:
            for t in range(1, 36):
                if t != 18:
                    i = 357*256+4*t
                    image[i:i+4] = bytes(4)
        else:
            image[1561*256+16:1561*256+250] = bytes(234)
    before[number] = image
    disks[number] = disk
    disk.write_bytes(image)
    flags.extend([f"-drive{number}truedrive", f"-{number}", disk.resolve()])
commands = ["break $d90a", "g", "delete", f"> $ae ${boot:02x}"]
keys = ("R", "SR", "SRR", "SRRR")[ram]
commands += [launch_key(), setup_return("" if native else keys)]
(work/"boot.bin").unlink(missing_ok=True)
summary = work/"summary.bin"
summary.unlink(missing_ok=True)
commands += ["trace store $ff06", "break $09a9", "g", "delete",
             f'bsave "{work}/boot.bin" 0 $8489 $8491',
             "trace store $ff06", "break $09e8", "g", "delete", f'bsave "{summary}" 0 $1000 $13ff',
             "break $c2f6", "g", "delete", f'bload "{fixture}" 0 $2000']
for unit in units:
    (work/f"{unit}.bin").unlink(missing_ok=True)
    pattern = bytes((i*37+unit) & 255 for i in range(509))
    src = work/f"data{unit}.bin"
    src.write_bytes(pattern)
    if ram:
        commands.append("trace exec $cf6c")
    commands.extend([f"> $4fff ${unit:02x}", f'bload "{src}" 0 $5000',
                     "fill $5300 $58ff $ff", "fill $5900 $59ff $00",
                     f"break ${done}", "g $2000", "delete", "bank ram",
                     f'bsave "{work}/{unit}.bin" 0 $5300 $5808', "bank default"])
monitor = work/"files.mon"
monitor.write_text("\n".join(commands+["quit", ""]))
memory = ["-ramsize", "64"] if native else ["-ramsize", "256", "-memoryexphack", "2"]
if ram:
    memory = ["-ramsize", "1024", "-memoryexphack", "3"]
trace = work/"shadow.trace"
trace.write_text("")
with (work/"vice.log").open("w") as log:
    run([sys.argv[1], "-default", "-directory", Path("build/emulation/vice/data").resolve(), "-console",
         "+sound", "-warp", *memory,
         *cartridge, *flags, "-initbreak", "reset",
         "-monlogname", trace.resolve(), "-monlog", "-moncommands", monitor.resolve(), "-limitcycles", "300000000"],
        stdout=log, stderr=STDOUT, check=True, timeout=110)
# Only the final write, after Summary::draw returns, can enable TED.
video = re.findall(r"Trace store ff06.*?\n\.C:(....).*? A:(..)", trace.read_text(), re.I)
assert video and video[-1] == ("09c3", "3B"), video
assert all(not int(a, 16) & 16 for _, a in video[:-1]), video
state = (work/"boot.bin").read_bytes()
assert state[0] == boot
info = summary.read_bytes()
assert b"Loading DESK TOP from "+bytes([65+boot-8])+b"\x1b" in info
assert b"\x18\x1aEnhanced by YTM/Elysium in 2026\x1b\x00" in info
assert b"Input   Joystick 1+2 (ROM)" in info
assert b"Hannes   "+(b"1024 KB" if ram else b"None" if native else b"256 KB") in info
assert b"Cache    "+(b"N/A ", b"2729", b"2054", b"220 ")[ram] in info
if ram:
    # Each drive returns its assigned bank. RAM never calls the cache.
    groups = trace.read_text().lower().split("trace: 1  c:$cf6c")[1:]
    assert len(groups) == 3
    for group, selector in zip(groups, (None, 1, 0)):
        # Lookup ($90) and sector drop ($98) carry the owner in bits 0-1.
        # Fill ($A0) uses the pending key from the previous lookup.
        calls = {int(a, 16) for a in re.findall(r"\.c:cf6c .*? a:(..)", group)}
        expected = set() if selector is None else {0x90 | selector, 0x98 | selector, 0xa0}
        assert calls == expected, calls
if ram:
    assert state[5:9] == bytes([1, 1, 128+ram, 0]), state
if native:
    assert state[5:9] == bytes([2, 3, 0, 0])
for unit in units:
    data = (work/f"{unit}.bin").read_bytes()
    assert data[1280:] == bytes(8)+b"\x05", (unit, data[1280:])
    assert data[768:1277] == (work/f"data{unit}.bin").read_bytes(), unit
    assert data[1277:1280] == b"\xff"*3
    if native:
        original = before[unit]
        after = disks[unit].read_bytes()
        sectors = (357, 1040) if unit == 8 else (1560, 1561, 1562)
        for block in sectors:
            i = block*256
            assert original[i:i+256] == after[i:i+256], (unit, block)
        # D81 track 41 starts with the seven three-block input files.
        first = 0 if boot == 8 else (683 if unit == 8 else 1621)
        if boot == 9 and unit == 9:
            assert original[1600*256:first*256] == after[1600*256:first*256]
        assert original[first*256:first*256+256] != after[first*256:first*256+256]
        print(kinds[unit-8], "boot", boot, "SaveFile, ReadFile, DeleteFile and both BAM sectors OK")
        continue
    if ram and unit == 10:
        assert data[:256] == data[512:768]
        print(f"RAM{(1541,1571,1581)[ram-1]} with 1551, SaveFile, ReadFile and DeleteFile OK")
        continue
    assert data[4:144] == data[516:656], unit
    assert sum(data[4:144:4])-sum(data[260:400:4]) == 4, unit
    print(f"#{unit} GEOS 509-byte SaveFile, FindFile, ReadFile, DeleteFile and BAM restored OK")
