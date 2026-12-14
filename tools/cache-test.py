"""Run the linked installer and $CF6C service with banked memory on py65."""
from pathlib import Path
from py65.devices.mpu6502 import MPU

labels = {name.lstrip("."): int(value, 16) for _, value, name in
          (line.split() for line in Path("build/cart.lbl").read_text().splitlines())}
rom = Path("build/geos.bin").read_bytes()
high = Path("build/high.prg").read_bytes()[2:]


class Memory:
    def __init__(self, layout):
        self.home = bytearray(65536)
        self.home[0xbf40:0xfd00] = high
        self.home[labels["cacheLayout"]] = layout
        self.banks = {b: bytearray([0xcc])*65536 for b in range(0x7c if layout == 4 else 0x70, 0x7f)}
        self.current = self.home
        self.visible = True

    def __getitem__(self, addr):
        if self.visible and 0x8000 <= addr < 0xfc00:
            return rom[addr-0x8000]
        return (self.current if 0x1000 <= addr < 0xfd00 else self.home)[addr]

    def __setitem__(self, addr, value):
        # No ROM transitions during cache operations, even for misses.
        assert addr not in (0xff3e, 0xff3f)
        if addr == 0xfd16:
            self.current = self.home if value == 255 else self.banks[value]
        else:
            (self.current if 0x1000 <= addr < 0xfd00 else self.home)[addr] = value


def call(entry, command=0):
    cpu = MPU(memory=mem, pc=entry)
    cpu.p |= cpu.INTERRUPT
    cpu.a = command
    cpu.sp = 0x98
    cpu.stPushWord(0x3fff)
    before = mem.home[:0x141]
    for _ in range(180000):
        if cpu.pc == 0x4000:
            assert cpu.sp == 0x98 and mem.current is mem.home
            if not mem.visible:
                assert mem.home[:0x141] == before and cpu.x == 0
            return cpu.a
        cpu.step()
    raise AssertionError(hex(cpu.pc))


def access(owner, sector, command=0x90):
    track, index = divmod(sector, 40)
    mem.home[4:6] = bytes([track+1, index])
    mem.home[10:12] = bytes([0, 0x50])
    return call(0xcf6c, command | owner)


def put(owner, sector, value):
    assert not access(owner, sector)
    mem.home[0x5000:0x5100] = bytes([value])*256
    assert not access(0, sector, 0xa0)


def get(owner, sector, value):
    mem.home[0x5000:0x5100] = bytes(256)
    assert access(owner, sector) == 1
    assert mem.home[0x5000:0x5100] == bytes([value])*256


for layout, capacity in enumerate((3420, 2737, 2054, 220, 684)):
    mem = Memory(layout)
    call(labels["installCache"])
    mem.visible = False
    start = mem.banks[0x7e][labels["firstBank"]]
    pages = {(b, p) for b in range(start, 0x7f)
             for p in range(mem.banks[b][labels["firstPage"]], 0xf4)}
    pool = [(b, p) for b in mem.banks for p in range(0x10, 0xf4)]
    if layout == 1:
        pool = pool[:-684] + pool[-1:]
    elif layout in (2, 3):
        pool = pool[-capacity:]
    assert pages == set(pool) and len(pages) == capacity
    print(capacity, "shared pages, RAM disk excluded")

# Exercise the entire 256 KiB pool. Access to A promotes it past B.
# B and C have the same T/S as A. A reset on C must spare both A and D.
for owner in range(4):
    put(owner, 0, owner+1)
for sector in range(1, 681):
    put(0, sector, sector % 255 + 1)
get(0, 0, 1)
put(3, 1, 23)
assert not access(1, 0)
get(2, 0, 3)
get(3, 0, 4)
assert not access(2, 0, 0x80)
put(2, 0, 75)
get(2, 0, 75)
get(0, 0, 1)
get(3, 1, 23)
assert not access(0, 0, 0x80)
assert not access(0, 680)
get(2, 0, 75)
get(3, 0, 4)
print("Shared LRU promotion, cross-bank eviction, scoped invalidation and ROM-free transfers OK")
