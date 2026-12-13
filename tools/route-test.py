"""Resolve logical GEOS units after DeskTop rotations. No drive I/O is simulated."""
from itertools import permutations
from pathlib import Path
from py65.devices.mpu6502 import MPU

out = Path("build/carousel")
labels = {name[1:]: int(addr, 16) for _, addr, name in
          (line.split() for line in (out/"route.lbl").read_text().splitlines())}
cpu = MPU()
m = cpu.memory
code = (out/"route.bin").read_bytes()
m[0xcedb:0xcedb+len(code)] = code
m[0x5374:0x5417] = (out/"carousel.bin").read_bytes()
assert len(code) <= 159 and labels["resolve"] == 0xcedb
slots = labels["slots"]


def call(pc, a=0):
    cpu.pc, cpu.a = pc, a
    cpu.stPushWord(0x3fff)
    for _ in range(50):
        cpu.step()
        if cpu.pc == 0x4000:
            assert cpu.sp == 0xff
            if cpu.p & cpu.CARRY:
                return None
            return cpu.x, (cpu.y << 8) | cpu.a
    raise AssertionError(hex(cpu.pc))


def resolve(unit):
    return call(labels["resolve"], unit)


def install(devices):
    for i, (kind, base) in enumerate(devices):
        m[labels["kind"]+i] = labels[kind]
        m[labels["baseLo"]+i] = base & 255
        m[labels["baseHi"]+i] = base >> 8


def check(order):
    for unit, identity in enumerate(order, 8):
        if not identity:
            assert resolve(unit) is None
            continue
        kind, base = devices[identity-1]
        assert resolve(unit) == (labels[kind], unit if kind == "IEC" else base)


# In a four-way rotation C goes to B, D to C and B to D.
# IEC now uses #9 while the real 1551 on TCBM #9 is logical #11.
for first, second in [("TCBM1551", "TCBM2SD"), ("TCBM2SD", "TCBM1551")]:
    devices = [(first, 0x30), (second, 0), ("IEC", 10), ("RAMDISK", 0x123)]
    install(devices)
    for order in permutations(range(1, 5)):
        for target in (0, 1):
            m[slots:slots+4] = order
            check(order)
            m[0x5413:0x5417] = order
            assert call(0x5374+3*target) is not None
            expected = list(order)
            expected[target], expected[2], expected[3] = order[2], order[3], order[target]
            assert m[0x5413:0x5417] == expected
            # Commit only the proposed permutation. Actual IEC renumbering is outside this test.
            m[slots:slots+4] = expected
            check(expected)

m[slots:slots+4] = [0, 0, 0, 3]
check([0, 0, 0, 3])
assert all(resolve(n) is None for n in range(256) if n != 11)
m[slots] = 5
assert resolve(8) is None
m[slots] = 1
m[labels["baseLo"]] = 0x31
assert resolve(8) is None
m[labels["kind"]] = 0
assert resolve(8) is None
devices = [("IEC", n) for n in range(8, 12)]
install(devices)
m[slots:slots+4] = [4, 3, 2, 1]
check([4, 3, 2, 1])
print("96 mixed rotations, IEC-only, D-only and invalid route checks OK")
