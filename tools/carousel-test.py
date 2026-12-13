"""Compare icon permutations with the 1997 DeskTop128 patch in py65."""
from itertools import permutations
from pathlib import Path
from py65.devices.mpu6502 import MPU

out = Path("build/carousel")
old = (out/"desktoppatch128.bin").read_bytes()
assert old[:2] == bytes.fromhex("01 50")
# The original patch starts at the B entry. Retain the A entry from DeskTop128.
cvt = Path("../../c128-geos-256k/geos/128_desktop.cvt").read_bytes()
start = 762 + 0x4ffe - int.from_bytes(cvt[323:325], "little")
assert cvt[start:start+5] == bytes.fromhex("a9 08 2c a9 09")
legacy = cvt[start:start+3] + old[2:]
code = (out/"carousel.bin").read_bytes()
assert len(code) == 0x5417-0x5374


def historical(order, pos):
    cpu = MPU(pc=0x4ffe+3*pos)
    m = cpu.memory
    m[0x4ffe:0x4ffe+len(legacy)] = legacy
    m[0x88c4] = 0x40
    # Distinct type bytes act as identity tags during renumbering.
    m[0x848e:0x8492] = order
    m[0x8496], m[0x849a] = 71, 72
    changes = []
    for _ in range(500):
        if cpu.pc == 0x4ddd:
            assert (m[0x8496], m[0x849a]) == (71, 72)
            assert m[0x8489] == 8+pos
            temp = 16 if order[3] else 11
            expected = [(8+pos, temp), (10, 8+pos)]
            expected += [(11, 10), (16, 11)] if order[3] else [(11, 10)]
            assert changes == expected
            return m[0x848e:0x8492]
        if cpu.pc == 0xc2bc:
            changes.append((m[0x8489], cpu.a))
            m[0x8489] = cpu.a
        elif cpu.pc == 0x0ea0:
            m[0x8489] = cpu.a
        elif cpu.pc not in (0x37ce, 0x3256):
            cpu.step()
            continue
        cpu.pc = cpu.stPopWord()+1
    raise AssertionError(hex(cpu.pc))


def rotate(order, pos):
    cpu = MPU(pc=0x5374+3*pos)
    m = cpu.memory
    m[0x5374:0x5417] = code
    m[0x5413:0x5417] = order
    cpu.stPushWord(0x3fff)
    before = m.copy()
    for _ in range(40):
        if cpu.pc == 0x4000:
            result = m[0x5413:0x5417]
            assert m[:0x5413] == before[:0x5413] and m[0x5417:] == before[0x5417:]
            if not order[pos] or not order[2]:
                assert cpu.p & 1 and result == list(order)
            else:
                assert not cpu.p & 1 and cpu.a == order[2]
            return result
        assert 0x5374 <= cpu.pc < 0x5413
        cpu.step()
    raise AssertionError(hex(cpu.pc))


for pos in (0, 1):
    for count in (3, 4):
        for devices in permutations(range(8, 8+count)):
            order = devices + (0,)*(4-count)
            assert rotate(order, pos) == historical(order, pos)
    rotate((8, 9, 0, 0), pos)
    rotate((0, 0, 10, 11), pos)
print("DeskTop128 vs Plus/4: 60 rotations and missing-icon guards OK")
