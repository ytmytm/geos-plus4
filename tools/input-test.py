"""Execute the optional Plus/4 input overlay with scripted SID cartridge reads."""
from pathlib import Path
from py65.devices.mpu6502 import MPU

labels = {name.lstrip("."): int(value, 16) for _, value, name in
          (line.split() for line in Path("build/cart.lbl").read_text().splitlines())}
base = 0xfb80
cpu = MPU()
m = cpu.memory


def install(index):
    code = Path(f"build/input/{index}.bin").read_bytes()
    assert len(code) == 368 and code[9] == index
    m[base:base+len(code)] = code


def sample(x, y, buttons=255, entry=0xfb86):
    m[0xfd59:0xfd5b] = [x, y]
    m[0xfd80] = buttons
    cpu.pc = entry
    cpu.stPushWord(0x3fff)
    for _ in range(360):
        if cpu.pc == 0x4000:
            break
        cpu.step()
    assert cpu.pc == 0x4000 and cpu.sp == 255
    return cpu.WordAt(0x3a), m[0x3c]


m[0x30] = 128
install(1)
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
install(2)
sample(255, 255, entry=base)
assert sample(45, 50, 251) == (0, 199) and m[0x8505] == 0
assert sample(225, 249) == (315, 0) and m[0x8505] == 128
assert sample(255, 255) == (315, 0)
assert sample(46, 250) == (315, 0)
print("SID cartridge 1351 wrap, bounds, KoalaPad axes, lift and button events OK")

# Independent dead bands and gains for negative and positive travel.
install(3)
sample(128, 128, entry=base)
offset = labels["limits"]
m[offset:offset+8] = [120, 122, 132, 134, 10, 8, 12, 14]
for x, y, dx, dy in [(120,122,0,0), (132,134,0,0), (119,121,-1,-1),
                     (100,98,-2,-3), (156,176,2,3), (255,0,8,-8), (0,255,-8,8)]:
    m[0x3a:0x3d] = [100, 0, 100]
    assert sample(x, y) == (100+dx, 100+dy), (x, y, m[0x3a:0x3d])
assert sample(128, 128, 251) == (92, 108) and m[0x8505] == 0
print("PC stick idle, per-direction gains, clipping and fire OK")

install(4)
m[0xfd82:0xfd84] = [254, 1]
sample(0, 0, entry=base)
m[0xfd81:0xfd84] = [0xef, 2, 255]
assert sample(0, 0) == (12, 6) and m[0x8505] == 0
m[0xfd81:0xfd84] = [255, 254, 1]
assert sample(0, 0) == (8, 8) and m[0x8505] == 128

install(5)
sample(0, 0, entry=base)
assert m[0xfd02:0xfd04] == [1, 0x38]


def send(value, status=0x88):
    m[0xfd00:0xfd02] = [value, status]
    cpu.stPushWord(0x3fff)
    cpu.stPush(cpu.p)
    cpu.pc = cpu.WordAt(0xfffe)
    for _ in range(120):
        if cpu.pc == 0x3fff:
            break
        cpu.step()
    assert cpu.pc == 0x3fff and cpu.sp == 255


send(0x40)
send(3, 0x8c)  # overrun in a partial packet
send(22)
for x, y, down in [(4, 5, True), (-2, -4, False), (120, 80, False), (-100, -60, True)]:
    old = sample(0, 0)
    send(0x40 | (down << 5) | ((x >> 6) & 3) | ((y >> 4) & 12))
    send(x & 63)
    send(y & 63)
    assert sample(0, 0) == (old[0]+x, old[1]+y)
    assert m[0x8505] == (0 if down else 128)
# The last event held the button down. A release must survive a lost Y
# byte and a subsequent packet must not inherit the partial X movement.
before = sample(0, 0)
send(0x40)
send(7)
assert sample(0, 0) == before and m[0x8505] == 128
send(0x40)
send(0)
send(0)
assert sample(0, 0) == before and m[0x8505] == 128
print("NST counter wrap, serial IRQ recovery and release on a partial packet OK")


def startup(selected, saved, corrupt=None):
    # Run the actual preference reader and loader. Simulate a missing file
    # at FindFile so a wrong reuse or partial installation is observable.
    machine = MPU()
    ram = machine.memory
    rom = Path("build/geos.bin").read_bytes()
    for part in ("BRIDGE", "MENU"):
        src, dest, length = (labels[f"__{part}_{k}__"] for k in ("LOAD", "RUN", "SIZE"))
        ram[dest:dest+length] = rom[src-0x8000:src-0x8000+length]
    stream = Path("build/geos.bin.boot.prg").read_bytes()[2:]
    ram[0xb00:0xb00+len(stream)] = stream
    ram[0xffed:0xfff5] = [80, 52, 2, 8, saved, 0, 0, 0]
    for v in ram[0xffed:0xfff5]:
        ram[0xfff5] ^= v
    driver = Path(f"build/input/{saved}.bin").read_bytes()
    ram[0x1800:0x1970] = driver
    ram[0x180a] ^= 0x55  # volatile state
    ram[0x196f] ^= 0x55  # compatible revision with different padding
    if corrupt is not None:
        ram[0x1800+corrupt] ^= 1
    original = Path("build/high.prg").read_bytes()[-384:]
    ram[base:0xfd00] = original
    reads = 0
    for entry in ("readPreferences", "loadInput"):
        if entry == "loadInput":
            assert ram[labels["inputChoice"]] == saved
            ram[labels["inputChoice"]] = selected
        machine.pc = labels[entry]
        machine.stPushWord(0x3fff)
        for _ in range(20000):
            if machine.pc == 0x4000:
                break
            if machine.pc == 0xc20b:
                reads += 1
                machine.x = 5
                machine.pc = machine.stPopWord()+1
            else:
                machine.step()
        assert machine.pc == 0x4000
    reuse = selected == saved and corrupt is None
    assert reads == int(bool(selected) and not reuse)
    assert ram[labels["inputChoice"]] == (selected if reuse else 0)
    if reuse:
        assert bytes(ram[base+24:base+367]) == driver[24:-1]
        assert ram[base+367] == driver[-1] ^ 0x55
    else:
        assert bytes(ram[base:0xfd00]) == original


for index in range(1, 6):
    startup(index, index)
    for offset in (0, 3, 6, 9):
        startup(index, index, corrupt=offset)
    startup(index % 5 + 1, index)
    startup(0, index)
print("Resident input reuse, invalid JMP or ID, changed device and missing-file fallback OK")
