"""Execute SetDevice with a banked GEOS cartridge and RAM writes under ROM."""
from pathlib import Path
from vice_cart import magic, symbols
from py65.devices.mpu6502 import MPU

out = Path("build")
rom = (out/("magic64.bin" if magic else "geos.bin")).read_bytes()
high = (out/"high.prg").read_bytes()[2:]
tail = (out/"common.bin").read_bytes()
drivers = {unit: (out/f"{name}.overlay").read_bytes()
           for unit, name in [(8, "tcbm2sd"), (9, "1551"), (10, "iec1541"), (11, "iec1541")]}


class Banks:
    def __init__(self, selector):
        self.selector = selector
        self.bank = 0
        self.latch = 0
        self.selections = []
        self.visible = False
        self.ram = bytearray(65536)
        self.writes = []
        self.raster = 0

    def __getitem__(self, addr):
        if addr == 0xff1d:
            self.raster = (self.raster+1) & 255
            return self.raster
        if self.visible and 0x8000 <= addr < 0xfc00:
            assert self.bank == self.selector
            if magic:
                assert addr < 0xc000
                return rom[self.latch*0x4000+addr-0x8000]
            return rom[addr-0x8000]
        return self.ram[addr]

    def __setitem__(self, addr, value):
        if magic and addr == 0xfdfe:
            assert self.visible and 0 <= value < 4
            self.selections.append(value)
            self.latch = value
        elif 0xfdd0 <= addr <= 0xfddf:
            self.bank = addr & 15
        elif addr in (0xff3e, 0xff3f):
            self.visible = addr == 0xff3e
            if self.visible:
                assert self.raster == 0xcc
        else:
            if self.visible and addr >= 0x8000:
                assert 0x9000 <= addr < 0x96d2
                self.writes.append(addr)
            self.ram[addr] = value


def test(selector, masked):
    mem = Banks(selector)
    cpu = MPU(memory=mem)
    m = mem.ram
    m[0xbf40:0xfd00] = high
    m[0x9000:0x96d2] = drivers[8]
    m[0x96d2:0x9800] = tail
    m[0xcedb] = selector
    m[0x8489] = m[0xae] = 8
    m[0x848e:0x8490] = bytes([1, 1])
    m[0x100:0x11d] = bytes(range(29))
    m[2:0x20] = bytes(range(2, 0x20))

    def select(unit, error=0, entry=0xc2b0, ret=0x4000, sp=0xff):
        mem.writes.clear()
        mem.selections.clear()
        mem.raster = 0xca
        before = bytes(m)
        cpu.sp = sp
        if entry != 0xc08f:  # inline dialog service, no JSR frame
            cpu.stPushWord(ret-1)
        cpu.pc = entry
        cpu.a = unit
        cpu.p = cpu.UNUSED | masked
        for _ in range(10000):
            if cpu.pc == ret:
                break
            if mem.visible:
                assert cpu.p & cpu.INTERRUPT
            assert cpu.pc != 0xc2a1, "OpenDisk after rejected selection"
            cpu.step()
        assert cpu.pc == ret and cpu.sp == sp
        if entry == 0xc08f:
            assert m[2:4] == bytes([0, 4])
        else:
            assert cpu.x == error
        assert cpu.p & cpu.INTERRUPT == masked
        assert not mem.visible and mem.bank == mem.latch == 0
        if magic:
            assert mem.selections == ([2, 0] if mem.writes or entry == 0xc08f else [])
        assert m[0x100:0x11d] == before[0x100:0x11d]
        first = 4 if entry == 0xc08f else 2
        assert m[first:0x20] == before[first:0x20]
        assert m[0x96d2:0x9800] == tail
        if error:
            assert m[0x8000:0xfd00] == before[0x8000:0xfd00]
            assert m[0xae] == before[0xae] and not mem.writes
        elif unit in drivers:
            assert m[0xae] == m[0x8489] == unit and m[0x88c6] == 1
            if unit != before[0x8489]:
                assert sorted(set(mem.writes)) == list(range(0x9000, 0x96d2))
                expected = drivers[unit]
                if unit == 9 and m[0xcedd] == 3:
                    expected = (out/"tcbm2sd-9.overlay").read_bytes()
                kind = m[0xcedc+unit-8]
                if kind in (9, 10, 11, 12, 14, 15):
                    model = 1571 if kind in (9, 11, 14) else 1581
                    expected = (out/f"iec{model}.overlay").read_bytes()
                    if kind in (11, 12):
                        transport = (out/"ram-native.bin").read_bytes()
                        expected = expected[:76]+transport[76:]+expected[len(transport):]
                if 16 <= kind <= 19:
                    model = 1571 if kind < 18 else 1581
                    expected = bytearray((out/f"iec{model}.overlay").read_bytes())
                    expected[10] = 0xb4
                    expected[76:164] = drivers[8][76:164]
                    if kind & 1:
                        expected[0xa2] = 0
                    transport = (out/"tcbm-native.bin").read_bytes()
                    expected[164:len(transport)] = transport[164:]
                if kind == 4:
                    expected = (out/"ramdisk.overlay").read_bytes()
                if kind in (5, 6):
                    expected = bytearray(drivers[9])
                    expected[0xac:0xaf] = [0xa2, 0x30 if kind == 5 else 0, 0x60]
                if kind in (7, 8):
                    expected = (out/("tcbm2sd.overlay" if kind == 7 else "tcbm2sd-9.overlay")).read_bytes()
                assert m[0x9000:0x96d2] == expected
            else:
                assert not mem.writes

    # Exercise the real missing-DeskTop service and its stack-page bridge.
    select(0, entry=0xc08f, ret=0xc097)
    assert m[0x404:0x406] == bytes([10, 4])
    assert b"DESK TOP PLUS/4" in m[0x40a:0x44d]
    select(8)
    select(9, 13, entry=0xc09d)
    select(10, 13)
    select(11, 13)
    select(4)
    assert m[0xae] == 4 and m[0x8489] == 8
    select(8)
    m[0xcedd] = 3
    select(9)
    select(9)
    select(8)
    m[0xcedd] = 0xff
    select(9, 13)
    m[0xcedd] = 2
    select(9, 13, sp=0x20)
    select(9, 13, ret=0x926f)
    # Force an ExitTurbo error without touching the actual drive.
    m[0x9004:0x9006] = bytes([0, 0x40])
    m[0x4000:0x4003] = bytes.fromhex("a2 05 60")
    select(9, 5, ret=0x4100)
    m[0x9004:0x9006] = drivers[8][4:6]
    select(9)
    select(9, ret=0x9274)
    m[0x8490:0x8492] = bytes([1, 1])
    for kind in (0, 2, 3):
        m[0xcede:0xcee0] = bytes([kind, kind])
        select(10, 13)
        select(11, 13)
    for kind in (5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19):
        m[0xcede] = kind
        select(10)
        select(8)
    m[0xcede:0xcee0] = bytes([1, 1])
    select(11)
    select(10)
    m[0xcedf] = 4
    select(11)
    select(8)


if magic:
    # Exercise the actual C1LO data copies independently of the VICE image padding.
    labels = {name.lstrip("."): int(value, 16) for _, value, name in
              (line.split() for line in symbols.read_text().splitlines())}
    mem = Banks(10)
    mem.bank = 10
    mem.visible = True
    cpu = MPU(memory=mem)

    def stage(entry, banks):
        mem.selections.clear()
        cpu.pc = labels[entry]
        cpu.stPushWord(0x3fff)
        for _ in range(150000):
            if cpu.pc == 0x4000:
                break
            cpu.step()
        assert cpu.pc == 0x4000 and mem.selections == banks

    def check_payload(addr, name):
        payload = (out/name).read_bytes()[2 if name.endswith(".prg") else 0:]
        assert mem.ram[addr:addr+len(payload)] == payload, name

    stage("copySystem", [2, 0]+[3, 0]*4)
    check_payload(0x1001, "compact/system.prg")
    check_payload(0x4b06, "drive1571.bin")
    check_payload(0x7b06, "drive1581.bin")
    check_payload(0x5306, "drive1541.bin")
    check_payload(0x5c06, "tdisk-0400.bin")
    # Staging the kernel overwrites the now disposable 1571 upload buffer.
    stage("stageKernel", [1, 0])
    check_payload(0x2001, "resident-sfx.prg")
    print("Magic Cart 64 KiB, boot streams and four drive uploads OK")


for bank in ((10,) if magic else (5, 10, 15)):
    for irq in (0, MPU.INTERRUPT):
        test(bank, irq)
print("Magic Cart C1" if magic else "C0/C1/C2", "SetDevice A -> B -> A, IRQ, stack, vectors and failure paths OK")

# A dead peer leaves both IEC inputs high. Exercise the real polling loop.
class SilentIEC(list):
    def __getitem__(self, addr):
        if addr == 0xff1d:
            return (cpu.processorCycles // 57) % 312 & 255
        if addr == 1:
            return super().__getitem__(addr) | 0xc0
        return super().__getitem__(addr)


m = SilentIEC([0]*65536)
m[0xbf40:0xfd00] = high
m[0x9000:0x96d2] = drivers[11]
m[0x8489] = 11
m[0x8495] = 0xc0
m[4:6] = [18, 0]
cpu = MPU(memory=m)
for entry, expected in [(0xc21a, 0x21), (0xc214, 13)]:
    cpu.pc = entry
    cpu.sp = 0xff
    cpu.stPushWord(0x3fff)
    cpu.p = cpu.UNUSED
    for _ in range(600000):
        if cpu.pc == 0x4000:
            break
        cpu.step()
    assert cpu.pc == 0x4000 and cpu.sp == 0xff
    assert cpu.x == expected and not cpu.p & cpu.INTERRUPT
    assert m[0x8495] == 0 and m[1] == 0xc8
print("IEC timeout releases the port, unwinds calls and blocks stale M-E OK")
