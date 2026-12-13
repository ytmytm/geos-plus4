"""Run the two PC-Joy calibrators and the C64 driver against synthetic POT readings."""
from pathlib import Path
from py65.devices.mpu6502 import MPU

disk = (Path.home() / "Maciejdev/beamracer-geos/pcjoystick/PCjoy.d64").read_bytes()
high = Path("../kicad-tcbm2sd/Nowy folder/geos/bin/geoskernal.bf40-fcff.prg").read_bytes()


def sector(track, block):
    assert 1 <= track <= 18  # All files in this fixture start in the first speed zone.
    start = ((track - 1) * 21 + block) * 256
    return disk[start:start+256]


def entry(name):
    directory = sector(18, 1)
    for i in range(0, 256, 32):
        if directory[i+5:i+21].rstrip(b"\xa0") == name:
            return directory[i+3:i+5]
    raise AssertionError(name)


def load(cpu, name, address):
    block = sector(*entry(name))
    while block[0]:
        cpu.memory[address:address+254] = block[2:]
        address += 254
        block = sector(*block[:2])
    cpu.memory[address:address+block[1]-1] = block[2:block[1]+1]


def machine(pc):
    cpu = MPU(pc=pc)
    cpu.memory[0xbf40:0xfd00] = high[2:]  # Execute Plus/4 Ddiv via $C169.
    return cpu


def calibrate(app, driver, base, offset):
    cpu = machine(base)
    load(cpu, app, base)
    m = cpu.memory
    m[0x8501] = 97
    ts = entry(driver)
    samples = iter([(61, 72), (61, 16), (61, 103), (21, 72), (110, 72)])
    for _ in range(20000):
        if cpu.pc == 0xc20b:  # FindFile
            m[12:14] = [0, 0x40]
            m[0x4001:0x4003] = ts
            cpu.x = 0
        elif cpu.pc == 0xc256:  # DoDlgBox
            m[0xd419:0xd41b] = next(samples)
        elif cpu.pc == 0x903c:  # ReadBuff
            assert bytes(m[4:6]) == ts
            m[0x8000:0x8100] = sector(*ts)
        elif cpu.pc == 0x903f:  # Stop before WriteBuff. Never modify the disk.
            assert bytes(m[4:6]) == ts and next(samples, None) is None
            expected = bytearray(sector(*ts))
            expected[offset:offset+10] = bytes([55, 61, 67, 6, 8, 67, 72, 77, 9, 5])
            assert bytes(m[0x8000:0x8100]) == expected
            print(app.decode(), "sector offset", offset, expected[offset:offset+10].hex(" "))
            return
        elif cpu.pc != 0xc2a1:  # OpenDisk
            cpu.step()
            continue
        cpu.pc = cpu.stPopWord() + 1
    raise AssertionError(hex(cpu.pc))


calibrate(b"PCJ Calibrator", b"PC-Joy", 0x0900, 12)
calibrate(b"128 PC-Joy Calib", b"128 PC-Joy", 0x1000, 18)

cpu = machine(0xfe86)
load(cpu, b"PC-Joy", 0xfe80)
m = cpu.memory
m[0x30] = 0x80
for x, y, dx, dy in [(51, 62, 0, 0), (45, 57, 0, 0), (57, 67, 1, 1),
                     (9, 14, -6, -6), (81, 86, 6, 6), (81, 86, 6, 6)]:
    m[0xd419:0xd41b] = [x, y]
    m[0x3a:0x3d] = [100, 0, 100]
    cpu.pc = 0xfe86
    cpu.stPushWord(0x3fff)
    for _ in range(5000):
        if cpu.pc == 0x4000:
            break
        cpu.step()
    assert cpu.pc == 0x4000 and m[0x3a:0x3d] == [100+dx, 0, 100+dy]
print("PC-Joy idle, threshold edges and signed motion OK")
