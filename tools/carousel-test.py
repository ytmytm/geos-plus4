"""Compare icon permutations with the 1997 DeskTop128 patch in py65."""
from itertools import permutations
from pathlib import Path
from py65.devices.mpu6502 import MPU

out = Path("build/carousel")
old = (out/"desktoppatch128.bin").read_bytes()
assert old[:2] == bytes.fromhex("01 50")
# The original patch starts at the B entry. Retain the A entry from DeskTop128.
cvt = Path("reference/tests/carousel/128_desktop.cvt").read_bytes()
start = 762 + 0x4ffe - int.from_bytes(cvt[323:325], "little")
assert cvt[start:start+5] == bytes.fromhex("a9 08 2c a9 09")
legacy = cvt[start:start+3] + old[2:]
code = Path("build/desktop-sparse.cvt").read_bytes()[762:762+0x41ce]
assert len(code) == 0x41ce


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


def rotate(order, pos, profiles):
    # Run the DeskTop entry hook and the real C drop handler. Stub UI and bus I/O.
    cpu = MPU(pc=0x51a8)
    m = cpu.memory
    m[0x1956:0x1956+len(code)] = code
    m[0x8489] = 8
    m[0x848e:0x8492] = [int(bool(unit)) for unit in order]
    m[0x88c7:0x88cb] = order  # cache owners follow the hardware
    m[0xcedc:0xcee0] = profiles
    changes = []
    for step in range(500):
        if cpu.pc == 0x51ab:
            cpu.pc = 0x5374+3*pos
            cpu.stPushWord(0x3fff)
            continue
        if step and cpu.pc in (0x51a8, 0x4000):
            assert cpu.sp == (0xfd if cpu.pc == 0x51a8 else 0xff)
            assert (cpu.pc == 0x51a8) == all(order[:3])
            return m[0x88c7:0x88cb], m[0xcedc:0xcee0], changes
        elif cpu.pc == 0xc2b0:
            m[0x8489] = cpu.a
        elif cpu.pc == 0xc2bc:
            changes.append((m[0x8489], cpu.a))
        elif cpu.pc not in (0x4086, 0x3b4b, 0xc232):
            cpu.step()
            continue
        cpu.x = 0
        cpu.pc = cpu.stPopWord()+1
    raise AssertionError(hex(cpu.pc))


for pos in (0, 1):
    for count in (3, 4):
        for devices in permutations(range(8, 8+count)):
            order = devices + (0,)*(4-count)
            expected = historical(order, pos)
            # IEC-only swaps park the outgoing unit at #16 even with three drives.
            moves = [(8+pos, 16), (10, 8+pos)]
            if count == 4:
                moves.append((11, 10))
            # The parked drive now occupies the last slot in the profile table.
            last = 7+count
            moves.append((last, last))
            profiles = [int(bool(unit)) for unit in order]
            assert rotate(order, pos, profiles) == (expected, profiles, moves)
            if count == 4:
                # Two fixed TCBM ports, one IEC drive and one RAM disk.
                for ports in ((5, 8), (7, 6)):
                    profile = dict(zip(range(8, 12), (*ports, 1, 4)))
                    before = [profile[u] for u in order]
                    after = [profile[u] for u in expected]
                    iec = [(a, b) for a, b in moves[:-1] if order[a-8] == 10]
                    if order[pos] == 10:
                        iec.append(moves[-1])
                    assert rotate(order, pos, before) == (expected, after, iec)
    for missing in ([8, 9, 0, 0], [0, 0, 10, 11]):
        profiles = [int(bool(unit)) for unit in missing]
        assert rotate(missing, pos, profiles) == (missing, profiles, [])
print("DeskTop128 vs Plus/4: 60 IEC and 96 mixed rotations, missing-icon guards OK")
