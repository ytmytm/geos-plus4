"""Model aliases and late $FD16 writes at instruction boundaries, with no TED."""
from pathlib import Path
from py65.devices.mpu6502 import MPU

program = Path("build/HANNES.PRG").read_bytes()
assert program[:2] == b"\x01\x10"
done = next(int(line.split()[1], 16) for line in Path("build/hannes-delay.lbl").read_text().splitlines()
            if line.endswith(".finished"))


class Banks(list):
    def __init__(self, mask, outward, home):
        super().__init__([0]*65536)
        self[0x1001:0x1001+len(program)-2] = program[2:]
        self.mask = mask
        self.outward, self.home = outward, home
        self.current = self.target = mask
        self.ready = 0
        self.data = {addr: bytearray(8) for addr in (0x1000, 0x9100)}
        self.cpu = MPU(memory=self, pc=0x100d)

    def bank(self):
        if self.cpu.processorCycles >= self.ready:
            self.current = self.target
        return self.current

    def __getitem__(self, addr):
        if isinstance(addr, int) and addr in self.data:
            return self.data[addr][self.bank()]
        return super().__getitem__(addr)

    def __setitem__(self, addr, value):
        if addr == 0xfd16:
            self.bank()
            self.target = value & self.mask
            delay = self.home if value == 255 else self.outward
            self.ready = self.cpu.processorCycles + 4 + delay
        elif isinstance(addr, int) and addr in self.data:
            self.data[addr][self.bank()] = value
        else:
            super().__setitem__(addr, value)


def check(mask, outward, home, failure):
    mem = Banks(mask, outward, home)
    cpu = mem.cpu
    while cpu.pc != done:
        assert cpu.processorCycles < 30000000
        cpu.step()
    assert mem.bank() == mask and cpu.sp == 255
    for top in (5, 15):
        def cells(row):
            start = 0xc00+row*40+7
            return bytes(mem[start:start+32:4]).decode("ascii")
        assert cells(top) == ("45674567" if mask == 3 else "01234567")
        for i, wait in enumerate((0, 7, 31, 127, 511, 2047)):
            expected = failure if wait < max(outward, home) else "."
            assert cells(top+1+i) == "-"*(7-mask)+expected*mask+".", (top, wait, cells(top+1+i))
    print(f"{mask+1} banks, simulated delays {outward}/{home} cycles OK")


check(3, 0, 0, ".")
check(7, 16, 0, "3")
check(7, 0, 16, chr(8))  # H in screen codes
check(7, 16, 16, "7")
