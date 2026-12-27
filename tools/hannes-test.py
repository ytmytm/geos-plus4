"""Model Hannes bank aliases and check the linked ROM probe on py65."""
from pathlib import Path
import sys
from py65.devices.mpu6502 import MPU

p6 = "--6502plus4" in sys.argv
p70 = "--6502plus4-512" in sys.argv
out = Path("build/p70" if p70 else "build/p6" if p6 else "build")
rom = Path("build/geos-6502plus4-512.bin" if p70 else "build/geos-6502plus4-256.bin" if p6 else "build/geos.bin").read_bytes()
home_selector = 0x77 if p70 else 0x7f if p6 else 0xff
labels = {name.lstrip("."): int(value, 16) for _, value, name in
          (line.split() for line in (out/"cart.lbl").read_text().splitlines())}


class Hannes:
    def __init__(self, mask=3, boundary=0x1000, bam_mask=None, delayed=False):
        self.mask = mask
        self.bam_mask = mask if bam_mask is None else bam_mask
        self.delayed = delayed
        self.switched = 0
        self.boundary = boundary
        self.reg = 0xff
        self.visible = True
        self.pages = [bytearray([(i*37+3) & 255])*65536 for i in range(16)]
        self.home = self.pages[mask]

    def bank(self, addr):
        cutoff = 0x4000 if self.reg & 0x80 else self.boundary
        if cutoff <= addr < 0xfd00:
            mask = self.bam_mask if addr == 0x9100 else self.mask
            if self.delayed and self.cpu.processorCycles - self.switched >= 1000:
                mask = 3
            # Model the observed 01274567 signature on the eight-bank board.
            if p6 and mask == 7 and self.reg & 3 == 3:
                return self.home
            return self.pages[(self.reg & mask) | (self.mask & ~mask)]
        return self.home

    def __getitem__(self, addr):
        if addr == 0xfd16:
            raise AssertionError("read from write-only Hannes register")
        if self.visible and 0x8000 <= addr < 0xfd00:
            return rom[addr-0x8000]
        return self.bank(addr)[addr]

    def __setitem__(self, addr, value):
        if addr == 0xfd16:
            # Reject selectors outside the mapping used by this ROM.
            if p70:
                assert value == 0xff or 0x70 <= value <= 0x77, hex(value)
            elif p6:
                assert value == 0xff or 0x7c <= value <= 0x7f, hex(value)
            else:
                assert value == 0xff or value & 0xf0 == 0x30, hex(value)
            self.reg = value
            if self.delayed:
                self.switched = self.cpu.processorCycles
        elif addr in (0xff3e, 0xff3f):
            self.visible = addr == 0xff3e
        else:
            self.bank(addr)[addr] = value


def call(mem, pc, masked):
    cpu = MPU(memory=mem)
    mem.cpu = cpu
    cpu.stPushWord(0x3fff)
    cpu.pc = pc
    cpu.p = cpu.UNUSED | masked
    for _ in range(90000 if pc == labels["detectHannes"] else 10000):
        if cpu.pc == 0x4000:
            break
        if mem.reg not in (0xff, home_selector):
            assert cpu.pc < 0x1000 and cpu.p & cpu.INTERRUPT
        cpu.step()
    home = 0xff if p70 and pc == labels["detectHannes"] else home_selector
    assert cpu.pc == 0x4000 and cpu.sp == 0xff and mem.reg == home
    assert cpu.p & cpu.INTERRUPT == masked
    return cpu.x


# SYS has masked IRQs. The ROM must select home before staging banked RAM.
for initial in (0x78, 0xf0):
    mem = Hannes(7)
    mem.reg = initial
    cpu = MPU(memory=mem, pc=0x8003)
    cpu.p |= cpu.INTERRUPT
    for _ in range(8):
        if mem.reg == 0xff:
            break
        cpu.step()
    assert mem.reg == 0xff and mem.bank(0x9800) is mem.home


def check_probe(mem, expected):
    start, dest, length = (labels[f"__PROBE_{k}__"] for k in ("LOAD", "RUN", "SIZE"))
    mem.home[dest:dest+length] = rom[start-0x8000:start-0x8000+length]
    before = [page[0x1000:] for page in mem.pages]
    for irq in (0, MPU.INTERRUPT):
        mem.reg = 0x78 if irq else 0xff
        call(mem, labels["detectHannes"], irq)
        assert mem.visible and mem.home[labels["hannesBanks"]] == expected
        assert before == [page[0x1000:] for page in mem.pages]


for mask in (0, 1, 2, 3, 7, 15):
    usable = mask if mask >= 3 else 0
    if p70:
        usable = 7 if mask == 7 else 0
    check_probe(Hannes(mask), min(usable, 3) if p6 else usable)
check_probe(Hannes(3, boundary=0x4000), 0)
check_probe(Hannes(7, bam_mask=3), 0 if p70 else 3)
# Synthetic timing fault. Only settled reads and writes see four distinct banks.
check_probe(Hannes(7, delayed=True), 0 if p70 else 3)
print("Hannes alias, boundary, bank restoration, ROM and IRQ checks OK")

if p70:
    # The formatter and the sector transport calculate BAM locations separately.
    mem = Hannes(7)
    check_probe(mem, 7)
    mem.home[labels["ramChoice"]] = 2
    mem.home[labels["ramUnit"]] = 9
    assert call(mem, labels["initRAM"], MPU.INTERRUPT) == 1
    assert mem.visible and mem.pages[6][0xf8fe:0xf900] == bytes([2, 0xa5])
    assert mem.pages[1][0x9190:0x9197] == b"RAM1571"
    assert mem.pages[4][0x9000:0x9003] == bytes([255, 255, 31])
    assert mem.pages[4][0x9033:0x9036] == bytes(3)
    print("RAM1571 format, both BAM locations and warm marker OK")

mem = Hannes(7 if p6 or p70 else 3)
mem.visible = False
m = mem.home
m[0xbf40:0xfd00] = (out/"high.prg").read_bytes()[2:]
m[0x9000:0x96d2] = (out/"ramdisk.overlay").read_bytes()
m[0x96d2:0x9800] = Path("build/common.bin").read_bytes()
m[0x100:0x120] = bytes(range(32))
buf = 0x80e7  # cross a page in the switched region
m[10:12] = buf.to_bytes(2, "little")
# Page 684 lies just beyond T35 S16 in the last RAM1541 bank.
last_bank = mem.pages[6 if p6 or p70 else 2]
spare = last_bank[0xf300:0xf400]
sector = 0
for track, count in enumerate([21]*17+[19]*7+[18]*6+[17]*5, 1):
    for index in range(count):
        m[4:6] = bytes([track, index])
        pattern = bytes([track, index]) * 128
        m[buf:buf+256] = pattern
        assert call(mem, 0xc220, MPU.INTERRUPT) == 0
        bank, page = divmod(sector, 228)
        addr = 0x1000+page*256
        assert mem.pages[bank + (4 if p6 or p70 else 0)][addr:addr+256] == pattern
        if sector in (0, 227, 228, 455, 456, 682):
            assert call(mem, 0xc223, 0) == 0
            m[buf+255] ^= 0xff
            assert call(mem, 0xc223, 0) == 0x25
            m[buf:buf+256] = bytes(256)
            assert call(mem, 0xc21a, 0) == 0
            assert m[buf:buf+256] == pattern
        assert m[0x100:0x120] == bytes(range(32)) and not mem.visible
        sector += 1
    m[4:6] = bytes([track, count])
    assert call(mem, 0xc220, 0) == 2
for track in (0, 36, 255):
    m[4:6] = bytes([track, 0])
    assert call(mem, 0xc21a, 0) == 2
    assert call(mem, 0xc220, 0) == 2
assert sector == 683
assert last_bank[0xf300:0xf400] == spare
print("RAM1541 all 683 addresses, boundary readback, verify and invalid sectors OK")

if p6:
    sys.exit(0)  # Only RAM1541 fits the four-bank layout.

# Check the native transports against an independent linear sector count.
transport = (out/"ram-native.bin").read_bytes()
for model, mask in [(1571, 7), (1571, 15), (1581, 15)]:
    if p70 and mask != 7:
        continue
    tracks = [40]*80 if model == 1581 else ([21]*17+[19]*7+[18]*6+[17]*5)*2
    mem = Hannes(mask)
    mem.visible = False
    m = mem.home
    m[0xbf40:0xfd00] = (out/"high.prg").read_bytes()[2:]
    m[0x9000:0x96d2] = (Path("build")/f"iec{model}.overlay").read_bytes()
    m[0x904c:0x9000+len(transport)] = transport[76:]
    m[0xfff3] = mask
    m[0xcee0] = 11 if model == 1571 else 12
    m[10:12] = buf.to_bytes(2, "little")
    sector = 0
    for track, count in enumerate(tracks, 1):
        for index in range(count):
            m[4:6] = bytes([track, index])
            pattern = bytes([track, index])*128
            m[buf:buf+256] = pattern
            assert call(mem, 0xc220, 0) == 0
            bank, page = divmod(sector, 228)
            addr = 0x1000+page*256
            assert mem.pages[bank][addr:addr+256] == pattern, (track, index)
            sector += 1
        m[4:6] = bytes([track, count])
        assert call(mem, 0xc220, 0) == 2
    print(f"RAM{model} on {(mask+1)*64} KiB, all {sector} sectors and invalid sector bounds OK")
