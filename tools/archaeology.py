"""Check DeskTop P/4 artifacts and trace formatter and input routines in py65."""
from pathlib import Path
from py65.devices.mpu6502 import MPU

cvt = Path("build/desktop.cvt").read_bytes()
records = []
pos = 762
for i in range(6):
    blocks, last = cvt[508+2*i:510+2*i]
    records.append(cvt[pos:pos+(blocks-1)*254+last-1])
    pos += blocks*254

# The CVT info block contains two pieces of the page-management overlay.
assert cvt[0x18c:0x19c] == records[3][:16]
assert cvt[0x1d6:0x1fc] == records[3][74:112]
disk = Path("../kicad-tcbm2sd/Nowy folder/geos/bin/geos_3_53-clean.d64").read_bytes()
assert cvt[19:21] == bytes([6, 2])
sector = (5*21+2)*256
assert disk[sector+2:sector+256] == cvt[254:508]
print("Info sector 6/2 matches CVT, including 16 + 38 bytes from VLIR record 3")

utility = Path("../kicad-tcbm2sd/geos/tdisk 1551.usr").read_bytes()
assert len(utility) == 508 and records[1][0x811:0xa0d] == utility
payload = utility[3:253] + utility[257:507]
assert payload == Path("build/tdisk-0400.bin").read_bytes()
assert len(payload.rstrip(b"\0")) == 395
assert records[4][0x6316-0x5b46:].startswith(b"Konvertierung f}r plus/4:")
assert b"Oluf Heinrichsen" in records[4]
print("Record 1 contains the full TDISK 1551 USR, record 4 credits Oluf Heinrichsen")


def format_trace(status):
    cpu = MPU(pc=0x5e08)
    m = cpu.memory
    m[0x5b46:0x5b46+len(records[1])] = records[1]
    m[2:4] = [0, 0x20]
    m[0x2000:0x2005] = b"TEST\0"
    cpu.stPushWord(0x3fff)
    commands = []
    calls = []
    source = bytes(i % 256 for i in range(416))
    reply = iter(source + status)
    for _ in range(30000):
        pc = cpu.pc
        if pc == 0x4000:
            break
        if pc == 0x9074:  # LISTEN
            commands.append(bytearray())
        elif pc == 0x9083:
            commands[-1].append(cpu.a)
        elif pc == 0x6302:  # Drive byte input
            cpu.a = next(reply)
        elif pc in (0x1de3, 0xc232, 0xc1e1, 0xc1ea, 0xc1ed):
            calls.append(pc)
            cpu.x = 0
            if pc == 0xc1ed:
                assert m[0x14:0x17] == [0x53, 0x65, 0]
                assert bytes(m[0x5e84:0x5e8e]) == b"TDISK 1551"
                assert m[0x6553:0x6555] == [0x84, 0x5e]
                assert m[0x659a:0x659e] == [0x57, 0x63, 0x53, 0x65]
        elif pc not in (0x906e, 0x9071, 0x9077, 0x907e):
            cpu.step()
            continue
        cpu.pc = cpu.stPopWord()+1
    assert cpu.pc == 0x4000
    transfers = [c for c in commands if c.startswith(b"M-")]
    headers = [(0x400+i).to_bytes(2, "little") + b"\x20" for i in range(0, 416, 32)]
    assert transfers == ([b"M-R"+h for h in headers] +
                         [b"M-W"+h+source[i*32:i*32+32] for i, h in enumerate(headers)])
    assert commands[14].startswith(b"N0:TEST,")
    return calls


assert format_trace(b"00") == [0x1de3, 0xc232, 0xc1e1, 0xc1ea, 0xc1ed]
assert format_trace(b"74") == [0x1de3, 0xc232]
print("13 M-R, N0, 13 M-W, status 00 reaches SaveFile and 74 skips it")


def input_trace():
    cpu = MPU()
    m = cpu.memory
    high = Path("../kicad-tcbm2sd/Nowy folder/geos/bin/geoskernal.bf40-fcff.prg").read_bytes()
    assert high[:2] == b"\x40\xbf" and len(high) == 0xfd00 - 0xbf40 + 2
    m[0xbf40:0xfd00] = high[2:]
    m[0x1956:0x1956+len(records[0])] = records[0]
    m[0x5b46:0x5b46+len(records[3])] = records[3]
    assert m[0x4c69:0x4c6e] == [0x81, 0x2f, 0, 0x25, 0x55]
    assert bytes(m[0x2f81:0x2f88]) == b"Eingabe"
    assert m[0x5b49:0x5b4c] == [0x4c, 0x81, 0x5d]
    assert m[0x5deb:0x5dee] == [0x20, 0x6c, 0x3b]
    assert m[0x3ba8:0x3baf] == [0x80, 0xfb, 0xc0, 0xfa, 0x7a, 1, 0]

    def call(entry, sample=None):
        cpu.pc = entry
        cpu.stPushWord(0x3fff)
        trace = []
        for _ in range(2000):
            if cpu.pc == 0x4000:
                assert cpu.sp == 0xff
                return trace
            trace.append(cpu.pc)
            if cpu.pc == 0xc208:  # GetFile succeeds without replacing the joystick.
                assert m[0x0e:0x10] == [0xcb, 0x88]
                cpu.x = 0
                cpu.p |= cpu.ZERO
                cpu.pc = cpu.stPopWord() + 1
            else:
                if cpu.pc == 0xfc6d:
                    assert m[0xfd30] == 0xff and m[0xff08] == 0xfd
                    m[0xff08] = sample
                cpu.step()
        raise AssertionError(hex(cpu.pc))

    m[0x88c4] = 0x20  # Exercise the inherited StashRAM branch.
    m[0x3a] = 123
    trace = call(0x3b6c)
    assert trace[trace.index(0xc2c8):][:3] == [0xc2c8, 0xc25c, 0xc25e]
    assert trace.index(0xc208) < trace.index(0xfb80) and m[0x3a] == 0
    m[0x30] = 0x80
    m[0x8501:0x8504] = [64, 32, 1]
    call(0xfb86, 0x77)  # Right and fire, active low.
    assert m[0x8505:0x8507] == [255, 255]
    call(0xfb86, 0x77)
    assert m[0x8505:0x8507] == [0, 0] and m[0x39] & 0x60 == 0x60
    call(0xfb86, 0x77)  # Accumulate another fractional X step.
    assert m[0x3a] > 0 and m[0x3b:0x3d] == [0, 0]
    call(0xfb86, 0xff)
    assert m[0x8505] == 0
    call(0xfb86, 0xff)
    assert m[0x8505:0x8507] == [0x80, 255]
    print("DeskTop calls $FB80 after simulated GetFile. Joystick accepts right/fire and release on sample 2")


input_trace()
