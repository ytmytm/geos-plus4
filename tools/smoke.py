"""Run real GEOS file routines. Stub only the device-facing driver entries."""
from pathlib import Path
from py65.devices.mpu6502 import MPU

cpu = MPU()
ram = cpu.memory
high = Path("reference/plus4/geoskernal.bf40-fcff.prg")
ram[0xbf40:0xfd00] = high.read_bytes()[2:]
ram[0x96d2:0x9800] = Path("build/common.bin").read_bytes()
payload = bytes(range(254))


def call(entry, expected, error=0):
    cpu.pc = entry
    cpu.sp = 0xff
    cpu.stPushWord(0x3fff)
    seen = []
    for _ in range(10000):
        if cpu.pc == 0x4000:
            assert cpu.sp == 0xff and cpu.x == error and seen == expected
            return
        if cpu.pc in devices.values():
            op = entries[previous]
            assert cpu.pc == devices[op]
            seen.append(op)
            if op != "enter":
                assert ram[4:6] == [18, 1] and ram[10:12] == [0, 128]
                if op == "read":
                    ram[0x8000:0x8100] = bytes([0, 255]) + payload
                else:
                    assert bytes(ram[0x8000:0x8100]) == bytes([0, 255]) + payload
            cpu.x = error if op == "read" else 0
            cpu.pc = cpu.stPopWord() + 1
        else:
            previous = cpu.pc
            cpu.step()
    raise RuntimeError(f"timeout at ${cpu.pc:04x}")


for name in ("1551", "tcbm2sd", "1551"):
    ram[0x9000:0x96d2] = Path(f"build/{name}.overlay").read_bytes()
    entries = {0xc214: "enter", 0xc21a: "read", 0xc220: "write", 0xc223: "verify"}
    devices = {op: cpu.WordAt(addr) for addr, op in
               [(0x9008, "enter"), (0x900e, "read"), (0x9010, "write"), (0x9012, "verify")]}
    for error in (5, 0):
        ram[4:8] = [18, 1, 254, 0]
        ram[16:18] = [0, 0x50]
        ram[0x5000:0x50fe] = bytes(254)
        call(0xc1ff, ["enter", "read"], error)
        assert bytes(ram[0x5000:0x50fe]) == (bytes(254) if error else payload)
    ram[14:18] = [0, 0x60, 0, 0x50]
    ram[0x6000:0x6004] = [18, 1, 0, 255]
    ram[0x8000:0x8100] = bytes(256)
    cpu.a = 0
    call(0xc1f9, ["enter", "write", "verify"])
    print(name, "ReadFile (error + success), WriteFile + verify OK")


class NoAck(list):
    def __getitem__(self, address):
        if address == port + 2:
            return 0x80
        return super().__getitem__(address)


for name, port in (("tcbm2sd", 0xfef0), ("tcbm2sd-9", 0xfec0)):
    for operation, entry in (("read", 0x9275), ("write", 0x92e2)):
        bus = NoAck([0] * 65536)
        bus[0x9000:0x96d2] = Path(f"build/{name}.overlay").read_bytes()
        bus[10:12] = [0, 0x40]
        bus[0x4000] = 0x55
        mpu = MPU(memory=bus, pc=entry)  # U0 delivered, no data phase
        mpu.stPushWord(0x3fff)
        for _ in range(270000):
            mpu.step()
            if mpu.pc == 0x4000:
                break
        assert mpu.pc == 0x4000 and mpu.x == 0x21, (name, operation, hex(mpu.pc))
        assert bus[port:port+4] == [0, 0, 0x40, 0xff]
        print(name, operation, "missing first ACK returns NO_SYNC and restores DAV and DDR")

# Stub the two physical operations in the runtime 1551 OpenDisk.
ram[0x9000:0x96d2] = Path("build/1551.overlay").read_bytes()
for errors in ([0], [13], [0x21, 0], [0x21, 0x21], [0x21, 13]):
    pending = list(errors)
    ram[0x8489] = 8
    ram[0x848e] = 0x41
    cpu.pc = cpu.WordAt(0x9014)
    cpu.sp = 0xff
    cpu.stPushWord(0x3fff)
    for _ in range(3000):
        if cpu.pc == 0x4000:
            break
        if cpu.pc in (0x92c6, 0x92e4):
            assert ram[0x848e] == 1
            cpu.x = pending.pop(0) if cpu.pc == 0x92c6 else 0
            ram[10:12] = [0, 0x82]
            cpu.pc = cpu.stPopWord()+1
        else:
            cpu.step()
    assert cpu.pc == 0x4000 and cpu.sp == 0xff and not pending
    assert cpu.x == errors[-1] and ram[0x848e] == 0x41
print("1551 OpenDisk retries NO_SYNC once and restores driveType OK")
