"""Trace GEOS 1551 ChangeDiskDevice through TDISK and DOS with a simulated link."""
from pathlib import Path
from py65.devices.mpu6502 import MPU

driver = Path("build/1551.bin").read_bytes()
tdisk = Path("build/tdisk-0400.bin").read_bytes()
rom = Path("build/emulation/vice/data/DRIVES/dos1551-318008-01.bin").read_bytes()


def change(request):
    host = MPU(pc=0x90b6)
    host.memory[0x9000:0x96d2] = driver[:0x6d2]
    host.a = request
    for _ in range(20):
        if host.pc == 0x926e:  # EnterTurbo succeeds.
            host.x = 0
            host.pc = host.stPopWord() + 1
        elif host.pc == 0x9329:  # _SendTSBytes
            break
        else:
            host.step()
    assert host.pc == 0x9329 and host.a == 0x80

    drive = MPU()
    m = drive.memory
    m[0x400:0x5f4] = tdisk
    m[0xc000:] = rom
    # TDISK doubles the command byte and uses an RTS table.
    drive.pc = drive.WordAt(0x057d + ((host.a << 1) & 255)) + 1
    assert drive.pc == 0x04c6
    m[0x058b] = host.memory[4]
    m[0x4002] = 0xa2 if request % 2 == 0 else 0xa6
    drive.stPushWord(0x2fff)
    for _ in range(20):
        if drive.pc == 0x3000:
            return m[0x66], m[0x4002]
        drive.step()
    raise AssertionError(hex(drive.pc))


for unit, actual in [(8, 8), (9, 9), (10, 8), (11, 9), (16, 0)]:
    number, port = change(unit)
    assert number == actual and port == (0xa2 if actual & 1 else 0xa6)
    print(f"Requested #{unit}, drive $66={number}, $4002=${port:02X}")
