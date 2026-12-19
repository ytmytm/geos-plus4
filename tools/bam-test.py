"""Execute the native overlays with the IEC transport replaced by sector copies."""
from pathlib import Path
from py65.devices.mpu6502 import MPU


def exercise(model):
    cpu = MPU()
    m = cpu.memory
    out = Path("build")
    names = {name.lstrip("."): int(value, 16) for _, value, name in
             (line.split() for line in (out/f"iec{model}.lbl").read_text().splitlines())}
    m[0x9000:0x96d2] = (out/f"iec{model}.overlay").read_bytes()
    d81 = model == 1581
    image = (out/("GEOS.D81" if d81 else "GEOS.D71")).read_bytes()
    geometry = [40]*80 if d81 else ([21]*17+[19]*7+[18]*6+[17]*5)*2
    blocks = [(40, 0), (40, 1), (40, 2)] if d81 else [(18, 0), (53, 0)]
    disk = {}
    for track, sector in blocks:
        i = 256*(sum(geometry[:track-1])+sector)
        disk[track, sector] = image[i:i+256]
    original = disk.copy()
    failure = None

    def call(name):
        cpu.pc = names[name]
        cpu.stPushWord(0x3fff)
        for _ in range(12000):
            if cpu.pc == 0x4000:
                assert cpu.sp == 255
                return cpu.x
            if cpu.pc == names["transaction"]:
                key = tuple(m[4:6])
                start = cpu.WordAt(10)
                assert key in disk and start in (0x8200, 0x8900)
                if (cpu.a, key) == failure:
                    cpu.x = 0x21
                else:
                    if cpu.a == 2:
                        m[start:start+256] = disk[key]
                    else:
                        assert cpu.a == 3
                        disk[key] = bytes(m[start:start+256])
                    cpu.x = 0
                cpu.pc = cpu.stPopWord()+1
            else:
                cpu.step()
        raise AssertionError((name, hex(cpu.pc)))

    assert call("__GetDirHead") == 0
    free = 0
    first_free = {}
    for track, limit in enumerate(geometry, 1):
        for sector in range(limit):
            m[14:16] = [track, sector]
            if d81:
                bitmap = disk[40, 1+(track-1)//40]
                offset = 17+6*((track-1)%40)
            elif track <= 35:
                bitmap, offset = disk[18, 0], 4*track+1
            else:
                bitmap, offset = disk[53, 0], 3*(track-36)
            expected = bitmap[offset+sector//8] & (1 << (sector%8))
            call("__FindBAMBit")
            assert cpu.a == expected and not cpu.p & cpu.CARRY, (model, track, sector)
            if track != blocks[0][0]:
                free += bool(expected)
                if expected:
                    first_free.setdefault(track, sector)
    assert call("__CalcBlksFree") == 0 and cpu.WordAt(10) == free
    for ts in ([0, 0], [len(geometry)+1, 0], [1, geometry[0]]):
        m[14:16] = ts
        assert call("__FreeBlock") == 6
        m[4:6] = ts
        assert call("readSector") == 2
    # Check allocation against the populated disk maps, including the last track.
    allocated = []
    for track in ([41, 1, 80] if d81 else [36, 1, 70]):
        m[8:10] = [track, 0]
        assert call("__SetNextFree") == 0
        allocated.append(m[8:10])
        assert allocated[-1] == [track, first_free[track]], allocated
    assert call("__PutDirHead") == 0
    assert call("__GetDirHead") == 0
    assert call("__CalcBlksFree") == 0 and cpu.WordAt(10) == free-3
    for ts in allocated:
        m[14:16] = ts
        assert call("__FreeBlock") == 0
        assert call("__FreeBlock") == 6
    assert call("__PutDirHead") == 0 and disk == original
    if d81:
        assert call("__GetDirHead") == 0
        m[8] = 1
        assert call("__SetNextFree") == 0
        m[8] = 41
        failure = (3, (40, 1))
        assert call("__SetNextFree") == 0x21
        assert m[names["dirty"]] == 1 and m[names["pageNumber"]] == 1
        failure = (2, (40, 2))
        assert call("__SetNextFree") == 0x21
        assert m[names["pageNumber"]] == 0
    print(model, sum(geometry), "BAM bits, free counts, page switches and restoration OK")


def long_directory():
    cpu = MPU()
    m = cpu.memory
    names = {name.lstrip("."): int(value, 16) for _, value, name in
             (line.split() for line in Path("build/iec1581.lbl").read_text().splitlines())}
    m[0x9000:0x96d2] = Path("build/iec1581.overlay").read_bytes()
    # Full pages through 40/37. Only the last slot of 40/38 is empty.
    for full in (False, True):
        m[0x16] = 0
        cpu.pc = names["__GetFreeDirBlk"]
        cpu.stPushWord(0x3fff)
        for _ in range(5000):
            if cpu.pc == 0x4000:
                break
            if cpu.pc == names["_ReadBuff"]:
                t, s = m[4:6]
                assert t == 40 and 3 <= s <= 38
                m[0x8000:0x8100] = [40, s+1] + [0x83]*254
                if s == 38 and not full:
                    m[0x80e2] = 0
                cpu.x = 0
                cpu.p |= cpu.ZERO
                cpu.pc = cpu.stPopWord()+1
            else:
                cpu.step()
        assert cpu.pc == 0x4000 and cpu.sp == 255
        assert cpu.x == (4 if full else 0) and m[5] == 38
    print("1581 final directory slot and border limit OK")


long_directory()
exercise(1571)
exercise(1581)
