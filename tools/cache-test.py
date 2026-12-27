"""Run the linked installer and $CF6C service with banked memory on py65."""
from pathlib import Path
import sys
from py65.devices.mpu6502 import MPU

p70 = "--6502plus4-512" in sys.argv
out = Path("build/p70" if p70 else "build")
image = "build/geos-6502plus4-512.bin" if p70 else "build/geos.bin"
control = 0x76 if p70 else 0x3e
labels = {name.lstrip("."): int(value, 16) for _, value, name in
          (line.split() for line in (out/"cart.lbl").read_text().splitlines())}
rom = Path(image).read_bytes()
payload = Path(image+".boot.prg").read_bytes()[2:]
high = (out/"high.prg").read_bytes()[2:]


class Memory:
    def __init__(self, layout):
        self.home = bytearray(65536)
        self.home[0xb00:0xb00+len(payload)] = payload
        self.home[0xbf40:0xfd00] = high
        self.home[labels["cacheLayout"]] = layout
        first = 0x70 if p70 else 0x3c if layout in (4, 8) else 0x38 if layout >= 5 else 0x30
        self.banks = {b: bytearray([0xcc])*65536 for b in range(first, control+1)}
        self.current = self.home
        self.visible = True
        self.printer = False

    def __getitem__(self, addr):
        if self.visible and 0x8000 <= addr < 0xfc00:
            return rom[addr-0x8000]
        return (self.current if 0x1000 <= addr < 0xfd00 else self.home)[addr]

    def __setitem__(self, addr, value):
        # No ROM transitions during cache operations, even for misses.
        if addr in (0xff3e, 0xff3f):
            assert self.printer
            self.visible = addr == 0xff3e
            return
        if addr == 0xfd16:
            self.current = self.home if value == 255 or (p70 and value == 0x77) else self.banks[value]
        else:
            (self.current if 0x1000 <= addr < 0xfd00 else self.home)[addr] = value


def call(entry, command=0, swap_result=None, sp=0x98):
    cpu = MPU(memory=mem, pc=entry)
    cpu.p |= cpu.INTERRUPT
    cpu.a = command
    cpu.p &= ~cpu.ZERO
    cpu.sp = sp
    cpu.stPushWord(0x3fff)
    before = mem.home[:0x141]
    for _ in range(180000):
        if cpu.pc == 0x4000:
            assert cpu.sp == sp and mem.current is mem.home
            if not mem.visible:
                assert mem.home[0x100:0x141] == before[0x100:]
                if swap_result is not None:
                    assert cpu.x == swap_result
                else:
                    assert mem.home[:0x100] == before[:0x100] and cpu.x == 0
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


def printer(layout):
    # Execute STORE_PRINTER through the stack bridge and fetch through
    # GetFile. Verify every byte of the expansion outside the reservation.
    mem.printer = True
    m = mem.home
    m[0x96d2:0x9800] = Path("build/common.prg").read_bytes()[2:]
    m[0xff1d] = 0xcc
    m[0x8100:0x8200] = header = bytes(range(256))
    m[0x7900:0x7f40] = driver = bytes(i % 251 for i in range(1600))
    banks = {key: data.copy() for key, data in mem.banks.items()}
    start = 0xf400 if layout in (2, 3, 7, 8) else 0x1000
    banks[min(banks)][start:start+1856] = header + driver
    for pc in (0xcf48, 0xc208):
        cpu = MPU(memory=mem, pc=pc)
        cpu.sp = 0x98
        cpu.stPushWord(0x3fff)
        cpu.a, cpu.y = 0x3d, m[0xceb0]
        m[2] = 0
        m[14:16] = bytes.fromhex("65 84")
        stack = m[0x100:0x141]
        for _ in range(40000):
            if cpu.pc == 0x4000:
                break
            cpu.step()
        assert cpu.pc == 0x4000 and cpu.sp == 0x98
        assert not mem.visible and mem.current is m and stack == m[0x100:0x141]
        assert mem.banks == banks
        if pc == 0xcf48:
            m[0x7900:0x8200] = bytes(0x900)
    assert cpu.x == 0 and m[0x8100:0x8200] == header and m[0x7900:0x7f40] == driver
    mem.printer = False


def accessory(layout):
    bank = mem.banks[control-3 if layout in (1, 6) else control]
    data = bytes(range(256))*3
    mem.home[0x5200:0x5500] = data
    mem.home[0x8147:0x814b] = bytes.fromhex("40 52 c8 54")
    save = int.from_bytes(mem.home[0xd5b5:0xd5b7], "little")
    call(save, swap_result=1)  # stack too low after JSR and PHP
    call(save, swap_result=0, sp=0x9b)
    assert bank[0xf7f1:0xf7f4] == bytes([255])*3
    mem.home[0x5200:0x5500] = bytes(768)
    access(1, 0, 0x80)
    put(1, 33, 99)
    # Force ReadFile failure after the destination has been overwritten.
    call(0xd5cd, 7, swap_result=7)
    assert bank[0xf7f1:0xf7f4] == bytes(3)
    assert mem.home[0x5200:0x5500] == data
    get(1, 33, 99)
    access(1, 0, 0x80)


if not p70:
    mem = Memory(8)
    call(labels["installCache"])
    mem.visible = False
    printer(8)

for layout, capacity in [(5, 1588), (6, 905), (7, 230), *enumerate((3412, 2729, 2054, 220, 676))]:
    if p70 and layout < 5:
        break
    mem = Memory(layout)
    call(labels["installCache"])
    mem.visible = False
    start = mem.banks[control][labels["firstBank"]]
    pages = {(b, p) for b in range(start, control+1)
             for p in range(mem.banks[b][labels["firstPage"]], 0xf4)}
    pool = [(b, p) for b in mem.banks for p in range(0x10, 0xf4)]
    if layout in (1, 6):
        pool = pool[:-684] + pool[-1:]
    elif layout in (2, 3, 7):
        pool = pool[-capacity:]
    if layout not in (2, 3, 7):
        pool = pool[8:]  # The first eight pages hold the printer and its header.
    assert pages == set(pool) and len(pages) == capacity
    printer(layout)
    accessory(layout)
    print(capacity, "shared pages, RAM disk excluded")

if p70:
    sys.exit(0)

# Exercise the entire 256 KiB pool. Access to A promotes it past B.
# B and C have the same T/S as A. A reset on C must spare both A and D.
for owner in range(4):
    put(owner, 0, owner+1)
for sector in range(1, 673):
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
# Drop a middle-bank entry twice, as on a failed write and retry.
# The drop never transfers data or frees the same page twice.
for _ in range(2):
    assert not access(0, 350, 0x98)
    assert mem.home[0x5000:0x5100] == bytes([23])*256
    assert sum(b[0xf8f4] for b in mem.banks.values()) == 1
    assert sum(sum(b[0xf700:0xf710]) for b in mem.banks.values()) == 675
get(0, 351, 351 % 255 + 1)
put(0, 350, 42)
get(0, 350, 42)
assert not access(0, 0, 0x98)
get(2, 0, 75)
get(3, 0, 4)
put(0, 0, 1)
accessory(4)
get(0, 0, 1)
assert not access(0, 0, 0x80)
assert not access(0, 672)
get(2, 0, 75)
get(3, 0, 4)
print("Shared LRU promotion, cross-bank eviction, scoped invalidation and ROM-free transfers OK")

# Simulate physical metadata reads with no sensor notification. Only the
# last byte differs, so checking the ID or link alone would miss the swap.
for track, sector, dest in ((18, 0, 0x8200), (40, 0, 0x8200),
                            (40, 1, 0x8900), (40, 2, 0x8900)):
    mem = Memory(4)
    call(labels["installCache"])
    mem.visible = False
    put(2, 0, 17)
    previous = None
    for version in (1, 1, 2, 2):
        mem.home[4:6] = bytes([track, sector])
        mem.home[10:12] = dest.to_bytes(2, "little")
        if version == previous and dest == 0x8900:
            assert call(0xcf6c, 0x91) == 1
            assert mem.home[dest:dest+256] == data
        assert call(0xcf6c, 0x95 if dest == 0x8900 else 0x91) == 0
        data = bytes(range(255)) + bytes([version])
        mem.home[dest:dest+256] = data
        assert call(0xcf6c, 0xa0) == 0
        assert mem.home[dest:dest+256] == data
        get(2, 0, 17)
        assert access(1, 0) == (version == previous)
        if version != previous:
            put(1, 0, 23)
        previous = version
print("Physical D64/D71 header and D81 header/BAM comparisons, scoped reset and reseed OK")

# Only an intentional header drop may skip the missing-reference reset.
for track in (18, 40):
    for written in (True, False):
        mem = Memory(3)
        call(labels["installCache"])
        mem.visible = False
        header = (track - 1) * 40
        put(3, header, 5)
        for sector in range(1, 220):
            put(3, sector, 7)
        if written:
            assert not access(3, header, 0x98)
            assert not access(3, (58 - track - 1) * 40, 0x98)
        put(2, 1, 9)  # evicts the header unless it was already dropped
        get(3, 1, 7)
        mem.home[4:6] = bytes([track, 0])
        mem.home[10:12] = bytes([0, 0x82])
        assert not call(0xcf6c, 0x97)
        mem.home[0x8200:0x8300] = bytes([6])*256
        assert not call(0xcf6c, 0xa0)
        get(3, header, 6)
        assert access(3, 1) == written
        get(2, 1, 9)
print("Sector drop, retry, owner isolation, header write and ordinary LRU eviction OK")
