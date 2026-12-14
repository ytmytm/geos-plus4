"""Run the linked GEOS overlay against the SD2IEC AVR code at IEC pin level."""
from ctypes import CDLL
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from py65.devices.mpu6502 import MPU
from vice_cart import magic, embedded, root

work = Path("build/sd2iec")
avr = CDLL(str(work/"bus.so"))
flash = (work/"peer.bin").read_bytes()
avr.init(flash, len(flash))
avr.bus(20000, 0)
assert avr.mailbox(9, -1) == 8


class Bus(list):
    tape = 0
    visible = False
    bank = 0
    latch = 0
    rom = Path("build/magic128.bin" if embedded else "build/magic64.bin" if magic else "build/geos.bin").read_bytes()

    def clock(self):
        return 20000 + int((cpu.processorCycles+3)*8/0.886724)

    def __getitem__(self, addr):
        if self.visible and 0x8000 <= addr < 0xc000:
            return self.rom[self.latch*0x4000+addr-0x8000]
        if addr == 1:
            v = avr.bus(self.clock(), -1)
            return ((v&1)<<7) | ((v&2)<<5) | 8 | self.tape
        if addr == 0xff1d:
            return (cpu.processorCycles//57) % 312 & 255
        return super().__getitem__(addr)

    def __setitem__(self, addr, value):
        if magic and addr == 0xfdfe:
            self.latch = value
        if isinstance(addr, int) and 0xfdd0 <= addr < 0xfde0:
            self.bank = addr & 15
        if addr in (0xff3e,0xff3f):
            self.visible = addr == 0xff3e
        if addr == 1:
            avr.bus(self.clock(), value & 3)
        super().__setitem__(addr, value)


def command(data):
    avr.bus(m.clock(), -1)
    assert avr.mailbox(0,-1)==0
    for i,b in enumerate(data):
        avr.mailbox(i+1, b)
    avr.mailbox(0,len(data))
    cpu.processorCycles += 450


m = Bus([0]*65536)
cpu = MPU(memory=m)
m[0x9000:0x96d2] = Path("build/iec1541.overlay").read_bytes()
m[0xbf40:0xfd00] = (root/"high.prg").read_bytes()[2:]
m[0xcedb] = 10
m[0xcee0] = 13
m[0x96d2:0x9800] = Path("build/common.bin").read_bytes()
m[0x8489] = 8
m[0x8492] = 128
m[0xff06] = 0x3b
m[4:6] = [1,0]
m[10:12] = [0,0x40]
# A one-bit CRC error must reach firmware error 98, then leave CLK released.
command(b'M-W\0\x03\x02\x45\xc6')


def call(vector, a=0, expected=0):
    cpu.pc=m[vector]+256*m[vector+1]
    cpu.a=a
    cpu.x=0
    cpu.stPushWord(0x4fff)
    packet=bytearray()
    for _ in range(500000):
        if cpu.pc == 0x5000:
            break
        if cpu.pc in (0xe156,0xe1f7,0xe21d,0xe23d):
            assert m.visible and m.bank == 2
            if cpu.pc==0xe21d:
                packet.append(cpu.a)
            if cpu.pc==0xe23d:
                assert packet == b'M-E\xdc\x03'
                command(packet)
            cpu.pc=cpu.stPopWord()+1
        else:
            cpu.step()
    assert (cpu.pc, cpu.x, cpu.sp, m[0xff13]) == (0x5000, expected, 255, 0), hex(vector)
    assert not m.visible and m.bank == m.latch == 0
    cpu.processorCycles += 500
    avr.bus(m.clock(), -1)


call(0x9008, expected=0x21)
assert avr.mailbox(10, -1) == 98 and m[1] & 0xc0 == 0xc0
m[0x8492] = 128  # fresh upload after the rejected signature
command(b'M-W\0\x03\x02\x45\xc7')
call(0x9008)
for m.tape in (0, 16):
    call(0x900e)
    assert bytes(m[0x4000:0x4100]) == bytes(range(256))
    call(0x9012)
m[0x4028] ^= 12
call(0x9012, expected=0x25)
avr.mailbox(10, 26)
call(0x9010, expected=0x26)
call(0x9012, expected=0x25)
m[0x4000:0x4100] = reversed(range(256))
call(0x9010)
call(0x9012)
for invalid in (7, 12, 17):
    call(0x900a, a=invalid, expected=13)
call(0x900a, a=16)
assert avr.mailbox(9, -1) == 16 and m[0x8492] == 0x90
call(0x900a, a=10)
assert avr.mailbox(9, -1) == 10 and m[0x8492] == 0x80
call(0x900e)
assert bytes(m[0x4000:0x4100]) == bytes(reversed(range(256)))
call(0x9004)
print("SD2IEC AVR CRC rejection, recognition, all byte values, tape levels, write protection, verify and renumber OK")
