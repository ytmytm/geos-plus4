"""Run the linked startup probe with scripted Plus/4 KERNAL channel 15 replies."""
from pathlib import Path
from py65.devices.mpu6502 import MPU

rom = Path("build/geos.bin").read_bytes()
labels = {name.lstrip("."): int(value, 16) for _, value, name in
          (line.split() for line in Path("build/cart.lbl").read_text().splitlines())}


def staged_cpu():
    cpu = MPU()
    m = cpu.memory
    for part in ("BRIDGE", "PROBE", "MENU"):
        start, run, size = (labels[f"__{part}_{key}__"] for key in ("LOAD", "RUN", "SIZE"))
        m[run:run+size] = rom[start-0x8000:start-0x8000+size]
    return cpu


# Both browsers already have media. Accepting setup must leave them alone.
for unit in (8, 9):
    cpu = staged_cpu()
    cpu.pc = labels["select"]
    cpu.y = unit
    cpu.memory[labels["setup"]] = 0x60  # RTS accepts the selected unit.
    base = labels["profiles"]
    cpu.memory[base:base+4] = [3, 3, 0, 0]
    for _ in range(1000):
        if cpu.pc == labels["initRAM"]:
            break
        assert cpu.pc < 0xff00, (unit, hex(cpu.pc))
        cpu.step()
    assert cpu.pc == labels["initRAM"]
    assert cpu.memory[labels["bootUnit"]+1] == unit
print("A/B browser boot proceeds from setup to RAM initialization without KERNAL I/O")


def probe(replies, expected, busy=False, writes=0, unit=9, parallel=True):
    cpu = staged_cpu()
    m = cpu.memory
    code = Path("build/tdisk-0400.bin").read_bytes()
    m[0x5c06:0x5dfa] = code
    cpu.x = 0x30 if unit == 8 else 0
    cpu.y = unit
    m[0xfec1 + cpu.x] = 2 if busy else 0
    cpu.pc = labels["probe"]
    cpu.stPushWord(0x3fff)
    names = []
    uploading = False
    for _ in range(400000 if busy else 12000):
        if cpu.pc == 0x4000:
            if writes and not uploading:
                assert cpu.a == 2 and names == [b""]
                uploading = True
                m[labels["profiles"]+unit-8] = cpu.a
                cpu.pc = labels["uploadAll"]
                cpu.stPushWord(0x3fff)
                continue
            break
        if cpu.pc < 0xff00:
            if not parallel:
                # An absent TPI cannot echo the probe byte on either port.
                m[0xfec0] = m[0xfef0] = 0xff
            cpu.step()
            continue
        if cpu.pc == 0xffbd:
            ptr = cpu.x + 256 * cpu.y
            names.append(bytes(m[ptr:ptr+cpu.a]))
        elif cpu.pc == 0xffba:
            assert (cpu.a, cpu.x, cpu.y) == (15, unit, 15)
        elif cpu.pc == 0xffc0:
            data = iter(replies[len(names)-1])
            cpu.p &= ~cpu.CARRY
        elif cpu.pc == 0xffc6:
            assert cpu.x == 15
            cpu.p &= ~cpu.CARRY
        elif cpu.pc == 0xffcf:
            cpu.a = next(data)
        elif cpu.pc == 0xffb7:
            cpu.p |= cpu.ZERO
        else:
            assert cpu.pc in (0xffcc, 0xffc3)
        cpu.pc = cpu.stPopWord() + 1
    assert cpu.pc == 0x4000
    if writes:
        commands = [b"M-W" + (0x400+i).to_bytes(2, "little") + bytes([25]) + code[i:i+25]
                    for i in range(0, 25*writes, 25)]
        assert names == [b"", b"I"] + commands
    else:
        assert names == [b"", b"U9", b"M-R\x00\xc0"][:len(replies)]
    assert cpu.a == ((0 if expected else unit-7) if writes else expected)
    assert bytes(m[0x5c06:0x5dfa]) == code


ok = b"00, OK,00,00\r"
syntax = b"30, SYNTAX ERROR,00,00\r"
dos = b"73,CBM DOS V2.6 TDISK,00,00\r"
for unit in (8, 9):
    probe([], 0, unit=unit, parallel=False)
    probe([ok, syntax, syntax], 3, unit=unit)
    probe([ok, syntax, b"30, SYNTAX ERROR,00,01\r"], 0, unit=unit)
    probe([ok, syntax, b"\x80\r"], 0, unit=unit)
    probe([dos, ok] + [ok]*20, 2, writes=20, unit=unit)
    probe([ok, b"73,PI1551 V01.90 (TCBM2SD COMPAT),00,00\r"], 3, unit=unit)
probe([dos, ok, ok, b"30,SYNTAX ERROR,00,00\r"], 0, writes=2)
probe([dos, ok, ok, b"74,DRIVE NOT READY,00,00\r"], 0, writes=2)
probe([], 0, busy=True)
probe([b"73, TCBM2SD BY YTM 2024,00,02\r"], 3)
probe([b"73,CBM DOS V2.6 1551,00,00\r"], 0)
probe([ok, b"30,SYNTAX ERROR,00,00\r"], 0)
probe([b"74,TCBM2SD,00,00\r"], 0)
probe([b"73,TCBM2SD" + b" " * 54], 0)
print("A/B probes, 1551 upload, Arduino and Pi1551 signatures and rejected responses OK")


def identify(status, profile):
    cpu = staged_cpu()
    cpu.pc = labels["matchIEC"]
    cpu.memory[0x800:0x800+len(status)] = status
    cpu.stPushWord(0x3fff)
    for _ in range(1500):  # Scan the entire packed DOS banner table.
        if cpu.pc == 0x4000:
            assert cpu.a == profile, (status, cpu.a)
            return
        cpu.step()
    raise AssertionError(status)


for banners, profile in [
    (("CBM DOS V2.6 1541", "JIFFYDOS 5.0 1541"), 1),
    (("CBM DOS V3.0 1571", "JIFFYDOS 6.0 1571"), 9),
    (("COPYRIGHT CBM DOS V10 1581", "(C) 1989 JIFFYDOS 6.0 1581"), 10),
]:
    for banner in banners:
        status = f"73,{banner},00,00".encode()
        identify(status, profile)
        identify(status+b"X", 0)
        identify(status[:-1], 0)
        identify(b"74"+status[2:], 0)
identify(b"73,UNKNOWN 6.0 1571,00,00", 0)
print("IEC stock and JiffyDOS banners, truncated and unknown replies OK")
