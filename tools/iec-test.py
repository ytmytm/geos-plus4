"""Cold boot from a single true-drive 1541, then re-enter DeskTop through GEOS."""
from pathlib import Path
from subprocess import run, STDOUT
import sys
from vice_cart import launch_key, cartridge, root
from py65.devices.mpu6502 import MPU

unit = int(sys.argv[2])
assert 8 <= unit <= 11
work = Path("build") / f"iec{unit}"
work.mkdir(exist_ok=True)
image = Path("build/GEOS.D64").read_bytes()
disk = work / "boot.d64"
disk.write_bytes(image)
slot = sys.argv[3] if len(sys.argv) > 3 else "c1"
offset = {"c0": 0, "c1": 18, "c2": 24}[slot]
if slot != "c1":
    cartridge = ["-"+slot, "build/geos.bin"]
if slot == "c0":
    rom = Path("build/geos.bin").read_bytes()
    lo, hi = work/"lo.bin", work/"hi.bin"
    lo.write_bytes(rom[:16384])
    hi.write_bytes(rom[16384:])
    cartridge = ["-functionlo", lo, "-functionhi", hi]
commands = ["break $d90a", "g", "delete", launch_key(offset)]


def stop(pc, name, first, last, go="g"):
    dest = work / (name + ".bin")
    dest.unlink(missing_ok=True)
    commands.extend([f"break ${pc:04x}", go, "delete", "bank ram",
                     f'bsave "{dest}" 0 ${first:04x} ${last:04x}', "bank default"])


payload = Path("build/drive1541.bin").read_bytes()
resident = work/"drive.bin"
resident.unlink(missing_ok=True)
commands.extend(["break $100d", "g", "delete",
                 f'bsave "{resident}" 0 {unit}:$0300 {unit}:${0x2ff+len(payload):04x}'])
stop(0x09a9, "open", 0x8200, 0x88ff)
stop(0x51a8, "desktop", 0x8140, 0x815c)
stop(0xc2f6, "loop", 0x3800, 0xc09c)
stop(0x51a8, "reload", 0x8140, 0x815c, "g $c22c")
# Destructive sector test on the local copy, after both DeskTop loads.
pattern = bytes((i*47+53) & 255 for i in range(256))
(work/"pattern.bin").write_bytes(pattern)
fixture = work/"transfer.bin"
run(["ca65", "-D", f"UNIT={unit}", "src/tests/iec-test.s", "-o", work/"transfer.o"], check=True)
run(["ld65", "-C", "src/tests/iec-test.cfg", work/"transfer.o", "-o", fixture], check=True)
commands.extend(["bank ram", f'bload "{fixture}" 0 $2000',
                 f'bload "{work}/pattern.bin" 0 $5000', "bank default"])
stop(0xfff6, "transfer-result", 0x5100, 0x5207, "g $2000")
stop(0xd90a, "basic", 0x8492, 0x8495)
commands.extend([f'bload "{fixture}" 0 $2000', "> $5208 $ff $ff"])
stop(0x2000 + fixture.stat().st_size, "dos", 0x5208, 0x5209, "g $2003")
monitor = work / "boot.mon"
monitor.write_text("\n".join(commands + ["quit", ""]))
drives = []
for number in range(8, 12):
    drives.extend([f"+trapdevice{number}", f"-drive{number}type",
                   "1541" if number == unit else "0"])
with (work / "vice.log").open("w") as log:
    run([sys.argv[1], "-default", "-directory", Path("build/emulation/vice/data").resolve(),
         "-console", "+sound", "-warp", *cartridge, *sys.argv[4:], *drives,
         f"-drive{unit}truedrive", f"-{unit}", disk.resolve(), "-initbreak", "reset",
         "-moncommands", monitor.resolve(), "-limitcycles", "180000000"],
        stdout=log, stderr=STDOUT, check=True, timeout=100)

assert resident.read_bytes() == payload
opened = bytes(0x8200) + (work/"open.bin").read_bytes()
bam = image[357*256:358*256]
assert opened[0x8200:0x8300] == bam
name = (0x841e, 0x8430, 0x88dc, 0x88ee)[unit-8]
assert opened[name:name+18] == bam[0x90:0xa2]
loop = bytes(0x3800) + (work/"loop.bin").read_bytes()
high = (root/"high.prg").read_bytes()[2:]
assert loop[0xbf40:0xc09d] == high[:0xc09d-0xbf40]
for state in (opened[0x8489:0x8492], loop[0x8489:0x8492]):
    assert state[0] == unit and state[4] == 1
    assert state[5:] == bytes(i == unit for i in range(8, 12))
# Exercise both directions of the icon conversion in the loaded record.
cpu = MPU()
cpu.memory[:len(loop)] = loop
icon = 0x14 + (unit & 1)
for entry, expected in [(0x4819, icon), (0x4822, unit)]:
    cpu.pc = entry
    cpu.stPushWord(0x2fff)
    for _ in range(12):
        cpu.step()
        if cpu.pc == 0x3000:
            break
    assert cpu.pc == 0x3000 and cpu.a == expected
header = (work/"desktop.bin").read_bytes()
assert header[11:] == b"\xa8\x51DeskTop P/4 V2.0"
assert (work/"reload.bin").read_bytes() == header
assert opened[0x8492+unit-8] == 0xc0
transfer = (work/"transfer-result.bin").read_bytes()
assert transfer[256:] == bytes.fromhex("00 00 25 5a 80 00 c0 00"), transfer[256:]
assert (work/"dos.bin").read_bytes() == b"00"
assert transfer[:256] == pattern
assert (work/"basic.bin").read_bytes()[unit-8] == 0x80
assert disk.read_bytes() == pattern + image[256:]
print(f"{slot} IEC 1541 #{unit} only, OpenDisk, disk name, DeskTop, MainLoop, EnterDeskTop, turbo write, verify, restart, readback and DOS after ToBASIC OK")
