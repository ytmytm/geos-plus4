"""Test the original DeskTop P/4 swap and modified EnterDeskTop with stubbed services."""
from pathlib import Path
from py65.devices.mpu6502 import MPU

geos = Path("reference/plus4")
high = Path("build/high.prg").read_bytes()
original = (geos/"geoskernal.bf40-fcff.prg").read_bytes()
assert high[:0xc010-0xbf3e] == original[:0xc010-0xbf3e]
assert high[0xc05d-0xbf3e:0xc06b-0xbf3e] == original[0xc05d-0xbf3e:0xc06b-0xbf3e]
dialog = bytearray(original[0xc010-0xbf3e:0xc05d-0xbf3e])
dialog[4:6] = bytes([10, 4])
assert dialog in Path("build/geos.bin").read_bytes()
# Only the DeskTop loader, SetDevice and ToBASIC entries change in this range.
for start, end in [(0xc09d, 0xc0a0), (0xc0be, 0xc2b0), (0xc2b3, 0xce96), (0xcec1, 0xced8)]:
    assert high[start-0xbf3e:end-0xbf3e] == original[start-0xbf3e:end-0xbf3e]
assert original[0xc0a0-0xbf3e:0xc0a3-0xbf3e] == bytes.fromhex("20 a1 c2")
assert original[0xc2b0-0xbf3e:0xc2b3-0xbf3e] == bytes.fromhex("4c 1d d5")

cache = 0xfb55-0xbf3e
assert original[cache:cache+25] == bytes([255])*25
for start, end in [(0xcf7a, 0xd51d), (0xd54c, 0xfb55)]:
    assert high[start-0xbf3e:end-0xbf3e] == original[start-0xbf3e:end-0xbf3e]
for start, end in [(0xfb6e, 0xfc69), (0xfc6a, 0xfc94), (0xfcac, 0xfd00)]:
    assert high[start-0xbf3e:end-0xbf3e] == original[start-0xbf3e:end-0xbf3e]


def search(start, active, target, preferred):
    active = sorted(active, key=lambda drive: drive != preferred)
    cpu = MPU(pc=0xc06b)
    ram = cpu.memory
    ram[0xbf40:0xfd00] = high[2:]
    ram[0x8489] = start
    for drive in active:
        ram[0x8486+drive] = 0x81 if drive == preferred else 1
    seen = []
    retry = False
    for _ in range(1000):
        if cpu.pc == 0xc0d5:
            assert ram[0x8489] == (start if start in active else target)
            assert seen == active[:active.index(target)+1]
            return
        error = 0
        if cpu.pc == 0xc2b0:
            if cpu.a in active:
                ram[0x8489] = cpu.a
            else:
                error = 13
        elif cpu.pc == 0xc2a1:
            seen.append(ram[0x8489])
        elif cpu.pc == 0xc208:
            assert ram[14:16] == [6, 0xc0]
            ram[0x8157] = 0x34 if seen[-1] == target or start & 1 else 0
            ram[0x815c] = 0x31 if seen[-1] == target or not start & 1 else 0x30
        elif cpu.pc == 0xcf48:
            assert cpu.a == 0x40 and cpu.p & cpu.INTERRUPT
            ram[2:4] = [0, 4]
            cpu.pc = cpu.stPopWord()+1
            continue
        elif cpu.pc == 0xc256:
            assert not retry and seen == active and ram[2:4] == [0, 4]
            retry = True
            seen.clear()
            target = active[-1]
        else:
            cpu.step()
            continue
        cpu.a = cpu.y = 255
        cpu.x = error
        cpu.pc = cpu.stPopWord()+1
    raise AssertionError((start, active, target, seen))


for start in range(8, 12):
    for mask in range(1, 16):
        active = [8+(start+i)%4 for i in range(4) if mask & (1 << ((start+i)%4))]
        for target in active + [None]:
            for preferred in [None] + active:
                search(start, active, target, preferred)
print("EnterDeskTop A–D, RAM preference, empty slots, missing file and retry OK")

data = Path("build/desktop-rebuilt.cvt").read_bytes()
assert data[323:329] == bytes.fromhex("56 19 55 19 a8 51")  # load, end, entry
blocks, last = data[508:510]
record = data[762:762+(blocks-1)*254+last-1]


# Three icon descriptors share the A/B handler and give C a drag handler.
icons = record[0x377c-0x1956:0x3794-0x1956]
assert [icons[i+6:i+8] for i in range(0, 24, 8)] == [b"\x94\x37"]*2 + [b"\x06\x38"]
for key, target in [(0xc1, 0x5374), (0xc2, 0x5377)]:
    cpu = MPU(pc=0x52f0)
    cpu.memory[0x1956:0x1956+len(record)] = record
    cpu.memory[0xbf40:0xfd00] = high[2:]
    cpu.a = key
    for _ in range(100):
        if cpu.pc == target:
            break
        cpu.step()
    assert cpu.pc == target
print("DeskTop three icon handlers and $C1/$C2 key dispatch OK")


def swap(slot, c, d, flags):
    cpu = MPU(pc=0x5374 if slot == 8 else 0x5377)
    cpu.stPushWord(0x3fff)
    ram = cpu.memory
    ram[0x1956:0x1956+len(record)] = record
    ram[0x848e:0x8492] = [1, 2, c, d]
    ram[0x88c4] = flags
    changes = []
    for _ in range(500):
        if cpu.pc in (0x4000, 0x3b4b):
            return changes
        if cpu.pc == 0xc2bc:
            changes.append((ram[0x8489], cpu.a))
            ram[0x8489] = cpu.a
        elif cpu.pc == 0x1af1:
            ram[0x8489] = cpu.a
        elif cpu.pc not in (0x4086, 0xc2c8):
            cpu.step()
            continue
        cpu.pc = cpu.stPopWord()+1
    raise AssertionError(hex(cpu.pc))


for slot in (8, 9):
    assert swap(slot, 3, 0, 64) == [(slot, 11), (10, slot), (11, 10)]
    assert not swap(slot, 0, 0, 64)
    assert not swap(slot, 3, 0, 0)
    assert not swap(slot, 3, 1, 64)
print("DeskTop P/4, A/B swap with C via #11 and guard checks OK")

# GEOS 3.53 fills both color memory regions. In py65 $FF15 is RAM.
cpu = MPU(pc=0xc3b6)
ram = cpu.memory
ram[0xbf40:0xfd00] = original[2:]
ram[0xff15], ram[0x851e] = 0x23, 0x45
ram[0x8900:0x8a00] = range(256)
cpu.stPushWord(0x3fff)
for _ in range(10000):
    if cpu.pc == 0x4000:
        break
    cpu.step()
assert cpu.pc == 0x4000
assert ram[0x9800:0xa000] == ([0x23]*1000 + [0]*24 + [0x45]*1000 + [0]*24)
assert ram[0x8900:0x8a00] == list(range(256))

# Run the DeskTop BAM initialization with a forced drive type and no disk access.
for model in (1, 2, 3):
    cpu = MPU(pc=0x1e05)
    ram = cpu.memory
    ram[0x1956:0x1956+len(record)] = record
    ram[0x0520] = model
    for page in (0x8900, 0x9c80):
        ram[page:page+256] = [255]*256
    for _ in range(2000):
        if cpu.pc == 0x1e2d:
            break
        cpu.step()
    assert cpu.pc == 0x1e2d
    for page, kept in [(0x8900, (256, 0, 16)), (0x9c80, (256, 256, 16))]:
        n = kept[model-1]
        assert ram[page:page+256] == [255]*n + [0]*(256-n)
print("KERNAL $C3B6 and DeskTop $1E05, dir3Head color memory conflict OK")

# Run the original save/restore loops, bypassing drive selection and disk I/O.
for model in (2, 3):
    cpu = MPU(pc=0x22f3)
    ram = cpu.memory
    ram[0x1956:0x1956+len(record)] = record
    ram[0x70] = 8
    ram[0x848e] = model
    ram[0x1af1] = ram[0x232c] = 0x60  # RTS
    pages = [(0x8200, 0x8a80), (0x8900, 0x7e00), (0x9c80, 0x7f00)]
    for src, dst in pages:
        ram[src:src+256] = list(range(256)) if src == 0x8200 else [src >> 8]*256
    for _ in range(4000):
        if cpu.pc == 0x231e:
            break
        cpu.step()
    assert cpu.pc == 0x231e
    for src, dst in pages:
        expected = ram[src:src+256] if src != 0x9c80 or model == 3 else [0]*256
        assert ram[dst:dst+256] == expected
        ram[src:src+256] = [0xff]*256
    cpu.pc = 0x2350
    for _ in range(4000):
        if cpu.pc == 0x237a:
            break
        cpu.step()
    assert cpu.pc == 0x237a
    for src, dst in pages:
        expected = ram[dst:dst+256] if src != 0x9c80 or model == 3 else [0xff]*256
        assert ram[src:src+256] == expected
print("DeskTop $22F3/$2350, type 2 and 3 BAM save/restore OK")


def reset_path(image, escape=False, load_error=False):
    # Model the RAM vector with a ready #8. Stub UI, initialization and ROM I/O.
    cpu = MPU()
    ram = cpu.memory
    ram[0xbf40:0xfd00] = image[2:]
    cpu.pc = cpu.WordAt(0xc0fc)
    assert cpu.pc == 0xcec1
    ram[0x848d] = 1
    calls = []
    for _ in range(3000):
        if cpu.pc in (0xce96, 0xc22c, 0x0903) or (calls and cpu.pc == 0xcf32):
            return cpu.pc, calls
        if cpu.pc == 0xcece:
            ram[0xff08] = 0xdf if escape else 0xff
        if cpu.pc == 0xc2d4:
            inline = cpu.stPopWord()+1
            entry = cpu.WordAt(inline)
            calls.append(entry)
            if entry == 0xffbd:
                name = cpu.x + 256*cpu.y
                assert bytes(ram[name:name+cpu.a]) == b"GEOS BOOT"
            elif entry == 0xffba:
                assert (cpu.a, cpu.x, cpu.y) == (8, 8, 8)
            elif entry == 0xffd5:
                assert cpu.a == 0
                cpu.p = (cpu.p & ~1) | int(load_error)
            cpu.pc = inline+2
        elif cpu.pc == 0xc1ae:
            cpu.pc = 0xcf32  # Skip the inline single-drive prompt.
        elif cpu.pc in (0xc271, 0xc332, 0xce76, 0xc39e, 0xc256):
            cpu.pc = cpu.stPopWord()+1
        else:
            cpu.step()
    raise AssertionError(hex(cpu.pc))


boot_calls = [0xffbd, 0xffba, 0xffd5]
assert reset_path(original) == (0x0903, boot_calls)
assert reset_path(original, load_error=True) == (0xcf32, boot_calls)
assert reset_path(high) == (0xc22c, [])
for image in (original, high):
    assert reset_path(image, escape=True) == (0xce96, [])
print("RAM RESET, original GEOS BOOT retry, EnterDeskTop and ToBASIC escape OK")


class KeyMatrix(list):
    def __getitem__(self, addr):
        if addr == 0xff08:
            return rows.get(self[0xfd30], 255)
        return super().__getitem__(addr)


for unit, (row, column) in enumerate([(1, 2), (3, 4), (2, 4), (2, 2)], 8):
    rows = {0xfd: 0x7f, 0x7f: 0xdf}  # SHIFT and Commodore
    rows[255 ^ (1 << row)] = rows.get(255 ^ (1 << row), 255) & ~(1 << column)
    m = KeyMatrix([0]*65536)
    m[0xbf40:0xfd00] = high[2:]
    m[0x87eb:0x87fb] = [255]*16
    m[0x87d9] = 255
    cpu = MPU(memory=m)
    for entry in (0xf859, 0xf859, 0xf9ef):
        cpu.pc = entry
        cpu.stPushWord(0x3fff)
        for _ in range(2500):
            if cpu.pc == 0x4000:
                break
            cpu.step()
        assert cpu.pc == 0x4000
    assert m[0x8504] == 0xc1+unit-8
    m[0x1956:0x5b24] = Path("build/desktop-sparse.cvt").read_bytes()[762:762+len(record)]
    # An empty slot must leave the current view intact.
    cpu.pc = 0x5274
    cpu.stPushWord(0x3fff)
    for _ in range(40):
        if cpu.pc == 0x4000:
            break
        assert cpu.pc not in (0x4086, 0xc2b0)
        cpu.step()
    assert cpu.pc == 0x4000
print("GEOS keyboard matrix SHIFT + Commodore + A-D and empty slot guard OK")

# The paired build must never treat TED color memory as a third BAM.
paired = Path("build/desktop-sparse.cvt").read_bytes()
patched = paired[762:762+len(record)]
# The info block and record 0 must name the same class for disk overlays.
assert paired[329:345] == b"DeskTop P/4 V2.1"
assert patched[0x272a-0x1956:0x273b-0x1956] == paired[329:345]+b"\0"
for entry, stop in ((0x1e05, 0x1e2d), (0x22f3, 0x231e), (0x2350, 0x4000)):
    cpu = MPU(pc=entry)
    m = cpu.memory
    m[0x1956:0x1956+len(record)] = patched
    m[0x0520] = m[0x848e] = 3
    m[0x70] = 8
    m[0x1af1] = m[0x232c] = 0x60
    m[0x9c80:0x9d80] = list(range(256))
    m[0x7f00:0x8000] = [0x55]*256
    cpu.stPushWord(0x3fff)
    for _ in range(3000):
        if cpu.pc == stop:
            break
        cpu.step()
    assert cpu.pc == stop
    assert m[0x9c80:0x9d80] == list(range(256))
    assert m[0x7f04:0x8000] == [0x55]*252
    if entry == 0x22f3:
        assert m[0x7f00:0x7f04] == [0]*4
    if entry == 0x2350:
        assert m[0x96ce:0x96d2] == [0x55]*4
print("Paired DeskTop 1581 map routines preserve TED color RAM and transfer native state OK")
