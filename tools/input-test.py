"""Execute the optional Plus/4 input overlay with scripted SID cartridge reads."""
from pathlib import Path
from py65.devices.mpu6502 import MPU

labels = {name.lstrip("."): int(value, 16) for _, value, name in
          (line.split() for line in Path("build/cart.lbl").read_text().splitlines())}
rom = Path("build/geos.bin").read_bytes()
src, base, size = (labels[f"__INPUT_{k}__"] for k in ("LOAD", "RUN", "SIZE"))
assert base == 0xfb80 and size <= 378
cpu = MPU()
m = cpu.memory
m[base:base+size] = rom[src-0x8000:src-0x8000+size]


def sample(x, y, buttons=255, entry=0xfb86):
    m[0xfd59:0xfd5b] = [x, y]
    m[0xfd80] = buttons
    cpu.pc = entry
    cpu.stPushWord(0x3fff)
    for _ in range(160):
        if cpu.pc == 0x4000:
            break
        cpu.step()
    assert cpu.pc == 0x4000 and cpu.sp == 255
    return cpu.WordAt(0x3a), m[0x3c]


m[0x30] = 128
m[base+9] = 1
assert sample(126, 0, entry=base) == (8, 8)
assert sample(2, 124, 239) == (10, 10)
assert m[0x8505] == 0 and m[0x39] & 32
m[0x39] = 0
assert sample(3, 125, 239) == (10, 10) and m[0x39] == 0
assert sample(126, 0) == (8, 8)
assert m[0x8505] == 128 and m[0x39] & 32
assert sample(94, 32) == (0, 0)
m[0x3a:0x3d] = [63, 1, 198]
assert sample(98, 28) == (319, 199)
m[0x30] = 0
assert sample(90, 8) == (319, 199)
m[0x30] = 128
assert sample(90, 8) == (319, 199)
m[base+9] = 2
sample(255, 255, entry=base)
assert sample(45, 50, 251) == (0, 199) and m[0x8505] == 0
assert sample(225, 249) == (315, 0) and m[0x8505] == 128
assert sample(255, 255) == (315, 0)
assert sample(46, 250) == (315, 0)
print("SID cartridge 1351 wrap, bounds, KoalaPad axes, lift and button events OK")
