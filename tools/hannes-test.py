"""Model Hannes bank aliases and check the linked ROM probe on py65."""
from pathlib import Path
from py65.devices.mpu6502 import MPU

out = Path("build")
rom = (out/"geos.bin").read_bytes()
labels = {name.lstrip("."): int(value, 16) for _, value, name in
          (line.split() for line in (out/"cart.lbl").read_text().splitlines())}


class Hannes:
    def __init__(self, mask=3, boundary=0x1000):
        self.mask = mask
        self.boundary = boundary
        self.reg = 0xff
        self.visible = True
        self.pages = [bytearray([i*37+3])*65536 for i in range(4)]
        self.home = self.pages[3]

    def bank(self, addr):
        if self.boundary <= addr < 0xfd00 and not self.reg & 0x80:
            return self.pages[(self.reg & self.mask) | (3 ^ self.mask)]
        return self.home

    def __getitem__(self, addr):
        if addr == 0xfd16:
            return self.reg
        if self.visible and 0x8000 <= addr < 0xfd00:
            return 0xff
        return self.bank(addr)[addr]

    def __setitem__(self, addr, value):
        if addr == 0xfd16:
            self.reg = value
        elif addr in (0xff3e, 0xff3f):
            self.visible = addr == 0xff3e
        else:
            self.bank(addr)[addr] = value


def call(mem, pc, masked):
    cpu = MPU(memory=mem)
    cpu.stPushWord(0x3fff)
    cpu.pc = pc
    cpu.p = cpu.UNUSED | masked
    for _ in range(10000):
        if cpu.pc == 0x4000:
            break
        if mem.reg != 0xff:
            assert cpu.pc < 0x1000 and cpu.p & cpu.INTERRUPT
        cpu.step()
    assert cpu.pc == 0x4000 and cpu.sp == 0xff and mem.reg == 0xff
    assert cpu.p & cpu.INTERRUPT == masked
    return cpu.x


for mask, boundary, expected in [(0, 0x1000, 0), (1, 0x1000, 0), (2, 0x1000, 0),
                                 (3, 0x4000, 0), (3, 0x1000, 3)]:
    mem = Hannes(mask, boundary)
    start, dest, length = (labels[f"__PROBE_{k}__"] for k in ("LOAD", "RUN", "SIZE"))
    mem.home[dest:dest+length] = rom[start-0x8000:start-0x8000+length]
    before = [page[0x1000:] for page in mem.pages]
    for irq in (0, MPU.INTERRUPT):
        call(mem, labels["detectHannes"], irq)
        assert mem.visible and mem.home[labels["hannesBanks"]] == expected
        assert before == [page[0x1000:] for page in mem.pages]
print("Hannes alias, boundary, bank restoration, ROM and IRQ checks OK")
