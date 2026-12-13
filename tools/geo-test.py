"""Test Configure R DoRAMOp with one byte in the GeoRAM window and no bank emulation."""
from pathlib import Path
from py65.devices.mpu6502 import MPU

handler = Path("build/vlir/georam-e100.bin").read_bytes()
for op, local, remote, expected_local, expected_remote, status in (
    (0, 0x55, 0xaa, 0x55, 0x55, 0x40),
    (1, 0x55, 0xaa, 0xaa, 0xaa, 0x40),
    (2, 0x55, 0xaa, 0xaa, 0x55, 0x40),
    (3, 0x55, 0x55, 0x55, 0x55, 0x40),
    (3, 0x55, 0xaa, 0x55, 0xaa, 0x20),
):
    cpu = MPU()
    ram = cpu.memory
    ram[0xe100:0xe100+len(handler)] = handler
    ram[0x5000], ram[0xde7d] = local, remote
    ram[2:9] = [0, 0x50, 0x7d, 0xc3, 1, 0, 2]
    saved = ram[2:18]
    cpu.y = op
    cpu.pc = 0xe100
    cpu.stPushWord(0x3fff)
    for _ in range(500):
        if cpu.pc == 0x4000:
            break
        cpu.step()
    assert cpu.pc == 0x4000 and cpu.sp == 0xff
    assert (ram[0x5000], ram[0xde7d]) == (expected_local, expected_remote)
    assert ram[2:18] == saved and cpu.a == cpu.x == status
print("GeoRAM $E100: Stash, Fetch, Swap, Verify (equal + different) OK")
