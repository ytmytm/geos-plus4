"""Run one cell of the linked RAM1541 diagnostic with synthetic latch faults."""
from pathlib import Path
from py65.devices.mpu6502 import MPU

out = Path("build")
prg = (out/"STRESS.PRG").read_bytes()
labels = {name.lstrip("."): int(value, 16) for _, value, name in
          (line.split() for line in (out/"stress.lbl").read_text().splitlines())}


class Memory(list):
    def __init__(self, outward, home, mask, mirror):
        super().__init__([0]*65536)
        self.pages = [bytearray(65536) for _ in range(4)]
        self.current = self.target = self.mask = mask
        self.outward, self.home = outward, home
        self.ready = 0
        self.mirror = mirror
        self.selector = 0xff
        self.cpu = MPU(memory=self, pc=labels["matrix"])
        start = labels["__TEST_LOAD__"] - int.from_bytes(prg[:2], "little") + 2
        dest = labels["__TEST_RUN__"]
        self[dest:dest+len(prg)-start] = prg[start:]
        self[0x0b] = 0xf4  # r4 points at the normal home buffer

    def bank(self):
        if self.cpu.processorCycles >= self.ready:
            self.current = self.target
        return self.pages[self.current]

    def __getitem__(self, addr):
        if isinstance(addr, int) and 0x1000 <= addr < 0xfd00:
            return self.bank()[addr]
        return super().__getitem__(addr)

    def __setitem__(self, addr, value):
        if addr == 0xfd16:
            self.bank()
            self.selector = value
            self.target = value & self.mask
            delay = self.home if self.target == self.mask else self.outward
            self.ready = self.cpu.processorCycles + 4 + delay
        elif isinstance(addr, int) and 0x1000 <= addr < 0xfd00:
            self.bank()[addr] = value
            # One possible explanation for H without W on $3C..$3E.
            if self.mirror and not self.selector & 0x40:
                self.pages[self.mask][addr] = value
        else:
            super().__setitem__(addr, value)


def check(name, expected, outward=0, home=0, mask=3, mirror=False):
    mem = Memory(outward, home, mask, mirror)
    cpu = mem.cpu
    while cpu.pc != labels["cellResult"]:
        assert cpu.processorCycles < 2500000
        if cpu.pc == labels["nextMode"]:
            addr = labels["modes"]
            codes = [ord(c) & 63 for c in name.ljust(9)]
            while mem[addr] and mem[addr:addr+9] != codes:
                addr += 13
            assert mem[addr], name
            ptr = labels["labelPtr"]
            mem[ptr:ptr+2] = addr.to_bytes(2, "little")
        cpu.step()
    assert cpu.sp == 254 and mem.bank() is mem.pages[mask]  # column index saved
    assert mem[labels["flags"]] == expected, (name, mem[labels["flags"]])


check("7F 7C-7E", 0)
check("7F 7C-7E", 1, mask=0)
check("7F 7C-7E", 7, outward=16)
check("7F 7C-7E", 6, home=16)
check("7F OUT", 0, outward=16)
check("7F HOME", 0, home=16)
check("7F WAIT", 0, 16, 16)
check("7F LOW", 0, home=16)
check("7F +2", 7, outward=6)
check("7F +8", 0, outward=6)
check("7F LONG", 0, 500, 500)
check("7F PAGE", 0, 128, 128)
for home in ("FF", "3F", "7F"):
    check(home+" 3C-3E", 1, mirror=True)
    check(home+" 7C-7E", 0, mirror=True)
print("RAM1541 matrix detects aliases and directional delays, settled transfers pass")
