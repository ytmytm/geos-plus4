"""Run one cell of the linked RAM1541 diagnostic with synthetic latch faults."""
from pathlib import Path
from py65.devices.mpu6502 import MPU

out = Path("build")
prg = (out/"STRESS.PRG").read_bytes()
labels = {name.lstrip("."): int(value, 16) for _, value, name in
          (line.split() for line in (out/"stress.lbl").read_text().splitlines())}


class Memory(list):
    def __init__(self, outward, home, mask):
        super().__init__([0]*65536)
        self.pages = [bytearray(65536) for _ in range(4)]
        self.current = self.target = self.mask = mask
        self.outward, self.home = outward, home
        self.ready = 0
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
            self.target = value & self.mask
            delay = self.home if self.target == self.mask else self.outward
            self.ready = self.cpu.processorCycles + 4 + delay
        elif isinstance(addr, int) and 0x1000 <= addr < 0xfd00:
            self.bank()[addr] = value
        else:
            super().__setitem__(addr, value)


def check(name, expected, outward=0, home=0, mask=3):
    mem = Memory(outward, home, mask)
    cpu = mem.cpu
    while cpu.pc != labels["cellResult"]:
        assert cpu.processorCycles < 2500000
        if cpu.pc == labels["nextMode"]:
            addr = labels["modes"]
            codes = [ord(c) & 63 for c in name.ljust(9)]
            while mem[addr] and mem[addr:addr+9] != codes:
                addr += 12
            assert mem[addr], name
            ptr = labels["labelPtr"]
            mem[ptr:ptr+2] = addr.to_bytes(2, "little")
        cpu.step()
    assert cpu.sp == 254 and mem.bank() is mem.pages[mask]  # column index saved
    assert mem[labels["flags"]] == expected, (name, mem[labels["flags"]])


check("FF NOW", 0)
check("FF NOW", 1, mask=0)
check("FF NOW", 7, outward=16)
check("FF NOW", 6, home=16)
check("FF OUT", 0, outward=16)
check("FF HOME", 0, home=16)
check("3F WAIT", 0, 16, 16)
check("FF LOW", 0, home=16)
check("FF +2", 7, outward=6)
check("FF +8", 0, outward=6)
check("FF LONG", 0, 500, 500)
check("FF PAGE", 0, 128, 128)
print("RAM1541 matrix detects aliases and directional delays, settled transfers pass")
