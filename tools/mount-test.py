"""Recover from a missing TCBM2SD image without entering the SFX."""
from pathlib import Path
from py65.devices.mpu6502 import MPU

rom = Path("build/geos.bin").read_bytes()
labels = {name.lstrip("."): int(value, 16) for _, value, name in
          (line.split() for line in Path("build/cart.lbl").read_text().splitlines())}


def exercise(change):
    cpu = MPU(pc=labels["mountSelected"])
    m = cpu.memory
    for part in ("BRIDGE", "PROBE", "MENU"):
        start, run, size = (labels[f"__{part}_{key}__"] for key in ("LOAD", "RUN", "SIZE"))
        m[run:run+size] = rom[start-0x8000:start-0x8000+size]
    m[labels["bootUnit"]+1] = 9
    base = labels["profiles"]
    m[base:base+4] = [1, 3, 0, 0]
    keys = iter([0, 6, 5] if change else [5])
    attempts = 0
    for _ in range(65000):
        if cpu.pc == labels["launch"]:
            break
        if cpu.pc == labels["setupWait"]:
            assert bytes(m[0x6400+805:0x6400+807]) == b"62"
            key = next(keys)
        if cpu.pc == labels["bootKey"] and key == 6:
            cpu.a = 223
        if cpu.pc == labels["setupKey"]:
            cpu.a = 0 if cpu.x == key else 255
        if cpu.pc < 0xff00:
            cpu.step()
            continue
        if cpu.pc == 0xffbd:
            ptr = cpu.x+256*cpu.y
            assert bytes(m[ptr:ptr+cpu.a]) == b"CD:GEOS.D64"
        elif cpu.pc == 0xffba:
            assert (cpu.a, cpu.x, cpu.y) == (15, 9, 15)
        elif cpu.pc == 0xffc0:
            data = iter(b"62,FILE NOT FOUND,00,00\r" if not attempts else b"00,OK,00,00\r")
            attempts += 1
            cpu.p &= ~cpu.CARRY
        elif cpu.pc == 0xffc6:
            cpu.p &= ~cpu.CARRY
        elif cpu.pc == 0xffcf:
            cpu.a = next(data)
        elif cpu.pc == 0xffb7:
            cpu.p |= cpu.ZERO
        else:
            assert cpu.pc in (0xffcc, 0xffc3)
        cpu.pc = cpu.stPopWord()+1
    assert cpu.pc == labels["launch"] and cpu.sp == 255
    assert attempts == (1 if change else 2)
    assert m[labels["bootUnit"]+1] == (8 if change else 9)


exercise(False)
exercise(True)
print("TCBM2SD CD failure, channel 15 error, retry and change to IEC OK")
