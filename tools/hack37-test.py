"""Exercise the linked HACK37 diagnostic, including a faulty selector."""
from pathlib import Path
from py65.devices.mpu6502 import MPU

out = Path("build")
prg = (out/"HACK37.PRG").read_bytes()
labels = {name.lstrip("."): int(value, 16) for _, value, name in
          (line.split() for line in (out/"hack37.lbl").read_text().splitlines())}


class Banks(bytearray):
    def __init__(self, mode):
        super().__init__(65536)
        self[0x1001:0x1001+len(prg)-2] = prg[2:]
        self.mode = mode
        self.reg = 0xff
        self.pages = [bytearray(65536) for _ in range(8)]
        self.current = self.pages[7]
        self.started = False
        self.reads = 0

    def __setitem__(self, addr, value):
        if addr == 0xfd16:
            self.reg = value
            bank = value & (3 if self.mode == "256" else 7)
            if self.mode == "h37" and bank == 3:
                bank = 7
            self.current = self.pages[bank]
            # Limit CPU simulation to two pages per full sweep. VICE runs all.
            self[labels["windowEnd"]] = 0x42 if value & 128 else 0x12
            if not self.started:
                self[labels["repetitions"]+1] = 3
                self.started = True
        elif isinstance(addr, int) and 0x1000 <= addr < 0xfd00 and self.started:
            self.current[addr] = value
        else:
            super().__setitem__(addr, value)

    def __getitem__(self, addr):
        if isinstance(addr, int) and 0x1000 <= addr < 0xfd00 and self.started:
            if self.mode == "partial" and self.reg == 0x7b and addr == 0x107d:
                return 0x55
            if self.mode == "glitch" and self.reg == 0x7b and addr == 0x1000:
                self.reads += 1
                if self.reads == 6:  # two reads per sweep, then two pair samples
                    return 0x16
            if self.mode == "fault" and self.reg == 0x7b:
                if addr == 0x1000:
                    return 0x16
                if addr == 0x9100:
                    return 0x1a
            return self.current[addr]
        return super().__getitem__(addr)


def check(mode, up, down, pair):
    mem = Banks(mode)
    cpu = MPU(memory=mem, pc=0x100d)
    while cpu.pc != labels["finished"]:
        assert cpu.processorCycles < 6000000, hex(cpu.pc)
        cpu.step()
    assert cpu.sp == 255 and mem.reg == 0xff

    def cells(row, col, width):
        pos = 0xc00+row*40+col
        return "".join(chr(v+64 if 1 <= v <= 26 else v) for v in mem[pos:pos+width])

    assert cells(2, 19, 8) == up and cells(2, 29, 8) == down
    if mode != "256":
        assert cells(3, 19, 18) == "012-4567  012-4567"
    assert cells(8, 13, 7) == pair
    if mode == "fault":
        assert cells(8, 25, 2) == "16" and cells(9, 25, 2) == "1A"
        assert cells(24, 12, 19) == "7B   1000 81     16"
    if mode == "partial":
        assert cells(24, 12, 19) == "7B   107D EC     55"
    if mode == "glitch":
        assert cells(8, 25, 2) == "16"
    print(mode, up, down, pair, "OK")


check("512", "01234567", "01234567", "37   37")
check("h37", "01274567", "01234563", "77   33")
check("256", "45674567", "01230123", "77   33")
check("fault", "012?4567", "012?4567", "?7   ?7")
check("partial", "012?4567", "012?4567", "37   37")
check("glitch", "01234567", "01234567", "?7   37")
