"""Run the linked startup menu with active-low Plus/4 keyboard contacts."""
from pathlib import Path
from py65.devices.mpu6502 import MPU

rom = Path("build/geos.bin").read_bytes()
labels = {name.lstrip("."): int(value, 16) for _, value, name in
          (line.split() for line in Path("build/cart.lbl").read_text().splitlines())}


class Matrix(list):
    sid = True
    acia = True
    key = None
    bounce = 0

    def __getitem__(self, addr):
        # Absent ACIA in xplus4 can echo the last I/O write until a TED read.
        if addr == 0xff06 and not self.acia:
            self[0xfd03] = super().__getitem__(addr)
        if addr == 0xfd5b:
            previous = super().__getitem__(addr)
            self[addr] = (previous+0x52) & 255 if self.sid else previous ^ 255
            return super().__getitem__(addr)
        if addr == 0xff08:
            if self.bounce:
                self.bounce -= 1
                return 253 if self.bounce in (600, 500, 300) else 255
            if self.key and self[0xfd30] in (0, self.key[0]):
                mask = self.key[1]
                if self[0xfd30] in (127, 239) or self[0xfd30] == 253 and mask == 32:
                    self.key = None
                    self.bounce = 601
                return 255 ^ mask
            return 255
        return super().__getitem__(addr)


def menu_memory():
    m = Matrix([0]*65536)
    for part in ("BRIDGE", "PROBE", "MENU"):
        src, dest, length = (labels[f"__{part}_{k}__"] for k in ("LOAD", "RUN", "SIZE"))
        m[dest:dest+length] = rom[src-0x8000:src-0x8000+length]
    return m


def exercise(profiles, banks, start, keys, expected, ram=0, unit_ram=0, cache="OFF", fps=50, sid=True, acia=True, initial=0):
    m = menu_memory()
    m.sid = sid
    m.acia = acia
    m[0xfd03] = 0x55
    m[labels["inputChoice"]] = initial
    base = labels["profiles"]
    unit = labels["bootUnit"]+1
    m[base:base+4] = profiles
    m[unit] = start
    m[labels["hannesBanks"]] = banks
    m[0xff14:0xff1a] = range(6)
    m[0x8000:0xfc00] = rom[:0x7c00]
    cpu = MPU(memory=m, pc=labels["prepareVideo"])
    key = None
    timer = 0x6400+40*21
    polls = 0
    manual = False
    contacts = {"A": (253, 4), "B": (247, 16), "C": (251, 16), "D": (251, 4),
                "R": (251, 2), "RETURN": (254, 2)}
    contacts["S"] = (253, 32)
    contacts["I"] = (239, 2)
    contacts[" "] = (127, 16)  # SPACE has no menu action
    contacts["T"] = (251, 64)
    queue = iter([*keys, "RETURN"] if keys is not None else [None])
    for _ in range(380000):
        if cpu.pc == labels["stageSystem"]:
            assert not m[0xff06] & 16
            cpu.pc = labels["selectScreen"]
        if cpu.pc == labels["probeImage"]:
            cpu.stPopWord()
            assert not m[0xff06] & 16
            line = 0x6400+40*11
            assert m[line:line+40] == [32]*40
            # Skip staging and probing. Exercise the real video handoff.
            cpu.pc = labels["setup"]
            cpu.stPushWord(labels["restoreVideo"]-1)
        if cpu.pc == 0x100d:
            break
        if cpu.pc == labels["setupWait"]:
            assert m[0xff14] == 0x60 and m[0xff06] & 16
            assert m[0x6400+40*1+10:0x6400+40*1+14] == [7,5,15,19]
            credit = "ENHANCED BY YTM/ELYSIUM IN 2026!".center(40)
            offset = 40*23
            assert m[0x6400+offset:0x6400+offset+40] == [ord(c) & 63 for c in credit]
            assert m[0x6000+offset+4:0x6000+offset+36] == [m[0x6000+40+10]]*32
            for row, col, width in ((5, 3, 1), (5, 13, 1), (5, 23, 1), (5, 33, 1),
                                    (9, 3, 3), (11, 3, 1), (13, 3, 1), (15, 3, 1),
                                    (17, 3, 1), (19, 13, 6)):
                offset = 0x6000+40*row+col
                assert m[offset:offset+width] == [0x77]*width
            for row, col in ((3, 21), (11, 20), (13, 22)):
                assert m[0x6000+40*row+col] == 0x75
            choice = m[labels["inputChoice"]]
            names = ("Joystick 1+2 (ROM)", "1351 Mouse (SID)", "KoalaPad (SID)", "PC Joy (SID)",
                     "Amiga Mouse (NST)", "Serial Mouse (ACIA)", "Keyboard (ROM)")
            offset = 40*15+20
            name = names[choice].ljust(19)
            assert m[0x6400+offset:0x6400+offset+19] == [ord(c) & 63 for c in name.upper()]
            assert m[0x6000+offset:0x6000+offset+19] == [0x75 if 0 < choice < 6 else 0x63]*19
            text = labels["summaryInput"]
            assert bytes(m[text:text+19]) == name.encode()
            for row in (16, 18):
                assert m[0x6400+40*row:0x6400+40*(row+1)] == [32]*40
            label = "K    CALIBRATE" if m[labels["inputChoice"]] == 3 else ""
            offset = 0x6400+40*17
            assert m[offset:offset+40] == [ord(c) & 63 for c in ("   "+label).ljust(40)]
            if manual:
                assert m[timer:timer+40] == [32]*40
            else:
                assert bytes(m[timer+15:timer+17]) == b"10"
            assert not m.bounce
            key = next(queue)
            if key == "RETURN":
                assert m[0x6400+40*5+1+10*(expected-8)] == 62
                if unit_ram:
                    line = 0x6400+40*7+2+10*(unit_ram-8)
                    state = ("", "RAM1541", "RAM1571", "RAM1581")[ram]
                    assert m[line:line+7] == [ord(c) & 63 for c in state]
            m.key = contacts.get(key) if key != " " else None
        if cpu.pc == labels["timerKey"]:
            assert not manual
            if cpu.a != 255:
                assert key
                manual = True
            else:
                remaining = 10 - (polls+1) // (4*fps)
                assert bytes(m[timer+15:timer+17]) == f"{remaining:2}".encode()
                m[0xff1c] = int(polls % 4 < 2)
                m[0xff1d] = 40 if fps == 50 and polls % 4 == 1 else 0
                polls += 1
                if key == " " and polls == 4*fps*5:
                    m.key = contacts[key]  # interrupt halfway through
        if key == "T" and cpu.pc == labels["setupKey"] and cpu.x == 0:
            m.key = None
        if key == "I" and cpu.pc == labels["setupKey"]:
            raise AssertionError("I must wait for release")
        if cpu.pc == labels["setupKey"] and cpu.a != 255 and cpu.x == list(contacts).index(key):
            # Release after the sample, including the debounce wait for R.
            m.key = None
        cpu.step()
    assert cpu.pc == 0x100d and cpu.sp == 255 and m[unit] == expected
    assert not m[0xff06] & 16
    assert m[0xff14:0xff1a] == list(range(6)) and m[0xfd30] == 255
    if keys is None:
        assert polls == 4*fps*10-1
    else:
        assert manual
    assert not acia or m[0xfd03] == 0x55
    devices = [0, 6] + ([1, 2, 3] if sid else []) + [4] + ([5] if acia else [])
    assert m[labels["inputChoice"]] == devices[(keys or "").count("I") % len(devices)]
    assert m[labels["ramChoice"]] == int(ram)
    assert m[labels["ramUnit"]] == unit_ram
    assert m[labels["cacheMode"]] == int(str(cache).isdigit())
    if not banks:
        for row in (11, 13):
            line = 0x6400+40*row
            assert m[line:line+40] == [32]*40
    else:
        assert m[0x6400+40*11+8:0x6400+40*11+13] == [3, 1, 3, 8, 5]
        line = 0x6400+40*11+20
        capacity = f"{cache} SECTORS" if str(cache).isdigit() else cache
        assert m[line:line+12] == [ord(c) & 63 for c in capacity.ljust(12)], keys
        line = 0x6400+40*13+20
        name = ("OFF", "RAM1541", "RAM1571", "RAM1581")[ram]
        if ram:
            name = chr(65+unit_ram-8)+" "+name
        assert m[line:line+10] == [ord(c) & 63 for c in name.ljust(10)], keys
    line = 0x6400+40*3+21
    size = {0:"NONE",3:"256 KB",7:"512 KB",15:"1024 KB"}[banks]
    assert m[line:line+8] == [ord(c) & 63 for c in size.ljust(8)]
    assert m[base:base+4] == profiles


# Stub the channel 15 call. Unknown image types and text errors must not
# install a D64 driver on a FAT directory or an unsupported disk.
for reply, profile in [(b"00", 0), (b"73", 0), (b"\x02\0", 0),
                       *((bytes([i, 0xe2]), {2:13, 3:14, 4:15}.get(i, 0)) for i in range(7))]:
    memory = menu_memory()
    memory[0x800:0x802] = reply
    memory[labels["openStatus"]] = 0x60
    cpu = MPU(memory=memory, pc=labels["mountedImage"])
    cpu.stPushWord(0x3fff)
    for _ in range(30):
        if cpu.pc == 0x4000:
            break
        cpu.step()
    assert cpu.pc == 0x4000 and cpu.a == profile, reply

for profile in (13, 14, 15):
    exercise([profile, 0, 0, 0], 3, 8, "S", 8, cache=676)
exercise([13, 1, 0, 0], 3, 8, "S", 8, cache=676)
for choice, size in enumerate((1588, 905, 230, 1588)):
    exercise([1, 10, 0, 0], 7, 8, "S"+"R"*choice, 8, choice%3,
             10 if choice%3 else 0, size)
for choice, size in enumerate((3412, 2729, 2054, 220, 3412)):
    exercise([1, 10, 0, 0], 15, 8, "S"+"R"*choice, 8, choice%4,
             10 if choice%4 else 0, size)
exercise([1, 2, 0, 0], 15, 8, "SB", 9, cache=3412)
exercise([1, 2, 0, 0], 3, 8, "SBSA", 8)
exercise([1, 2, 0, 0], 3, 8, "SBR", 9, 1, 10, "N/A")
exercise([1, 2, 0, 0], 3, 8, "STB", 9, cache=676)
exercise([10, 1, 0, 0], 15, 8, "BSAR", 8, 1, 10, 2729)
exercise([1, 0, 0, 1], 0, 8, "SBR", 8, cache="N/A")
exercise([1, 0, 0, 1], 3, 8, "IDR", 11, 1, 9, "N/A")
exercise([3, 2, 1, 1], 3, 11, "IIBARS", 8, cache=676)
exercise([3, 0, 0, 0], 3, 8, "S", 8, cache="N/A")
exercise([0, 0, 1, 0], 0, 10, "IIIABDR", 10, cache="N/A")
exercise([0, 2, 1, 0], 3, 9, "SRRB", 9, cache=676)
for n in range(8):
    exercise([1, 0, 0, 1], 0, 8, "I"*n, 8, cache="N/A")
exercise([1, 0, 0, 1], 0, 8, " D", 11, cache="N/A")
exercise([1, 0, 0, 1], 0, 8, "", 8, cache="N/A")
for sid in (False, True):
    for n in range(4 if not sid else 7):
        exercise([1, 0, 0, 0], 0, 8, "I"*n, 8, cache="N/A", sid=sid, acia=False, initial=5)
for n in range(5):
    exercise([1, 0, 0, 0], 0, 8, "I"*n, 8, cache="N/A", sid=False)
for fps in (50, 60):
    exercise([1, 0, 0, 1], 0, 11, None, 11, cache="N/A", fps=fps)
print("Setup PAL/NTSC countdown, key release, direct boot, input, automatic RAM and shared shadow OK")


def restored(prefs, profiles, banks):
    m = menu_memory()
    cpu = MPU(memory=m)
    base = labels["profiles"]
    m[base:base+4] = profiles
    m[labels["hannesBanks"]] = banks
    m[0xffed:0xfff6] = prefs
    cpu.pc = labels["readPreferences"]
    cpu.stPushWord(0x3fff)
    for _ in range(300):
        if cpu.pc == 0x4000:
            break
        cpu.step()
    assert cpu.pc == 0x4000 and cpu.sp == 255
    return [m[labels["bootUnit"]+1]] + [m[labels[k]] for k in
            ("inputChoice", "cacheRequest", "ramChoice", "ramUnit")]


saved = list(b"P4\x01\x09\x02\x01\x0f\x03")
saved.append(0)
for value in saved[:-1]:
    saved[-1] ^= value
assert restored(saved, [1, 2, 0, 0], 15) == [9, 2, 1, 3, 10]
assert restored(saved, [1, 2, 1, 1], 15) == [9, 2, 1, 0, 0]
assert restored(saved, [1, 0, 0, 0], 3) == [8, 2, 1, 0, 0]
stale = saved.copy()
stale[4] = 4
stale[-1] ^= 2 ^ 4
assert restored(stale, [1, 2, 0, 0], 15) == [9, 0, 1, 3, 10]
for i in range(len(saved)):
    corrupt = saved.copy()
    corrupt[i] ^= 1
    assert restored(corrupt, [1, 2, 0, 0], 15) == [8, 0, 0, 0, 0]
print("RAM preferences, corruption, missing drive, full slots and smaller Hannes OK")


def resume(changes, expect):
    cpu = MPU(pc=labels["resume"])
    m = cpu.memory
    boot = Path("build/geos.bin.boot.prg").read_bytes()[2:]
    high = Path("build/high.prg").read_bytes()[2:]
    m[0xb00:0xb00+len(boot)] = boot
    m[0xbf40:0xfd00] = high
    for address in changes:
        m[address] ^= 0x80
    for _ in range(200000):
        if cpu.pc in (labels["reuseKernel"], labels["unpackKernel"]):
            break
        cpu.step()
    assert cpu.pc == labels[expect]
    if expect == "reuseKernel":
        assert bytes(m[0xbf40:0xfd00]) == high


resume([0xc209, 0xc20a, 0xceb0, 0xc3cf, 0xcedb, 0xd617, 0xfb80, 0xfcff], "reuseKernel")
for address in (0xbf40, 0xc241, 0xfb3f):
    resume([address], "unpackKernel")
print("Repaired kernel, input tail and fallback on unexpected RAM changes OK")


# Cancel a second calibration after resampling center. Return must be
# ignored during sampling, and a held FIRE must not advance twice.
def retry_calibration():
    m = menu_memory()
    cpu = MPU(memory=m, pc=labels["calibrateKey"])
    cpu.a = 0xdf
    m[labels["inputChoice"]] = 3
    base = labels["calibration"]
    m[base:base+8] = previous = list(range(90, 98))
    m[0xfd59:0xfd5b] = [125, 135]
    m[0xfd80] = 255
    polls = accepted = 0
    for _ in range(400000):
        if cpu.pc == labels["calPrompt"]:
            polls += 1
            if polls == 1:
                m.key = (254, 2)  # Return
            if polls == 20:
                assert not accepted
                m.key = None
                m[0xfd80] = 247  # FIRE 2
            if polls == 50:
                assert accepted == 1
                m.key = (127, 16)  # Space with FIRE still down
        if cpu.pc == labels["calAccepted"]:
            accepted += 1
        if cpu.pc == labels["setupWait"]:
            break
        cpu.step()
    assert cpu.pc == labels["setupWait"] and polls == 50 and cpu.sp == 255
    assert m[base:base+8] == previous
    row = 0x6400+40*19
    assert m[row:row+40] == [ord(c) & 63 for c in (" "*13+"RETURN  START").ljust(40)]


retry_calibration()
print("Calibration ignores Return, waits for FIRE release and preserves values on Space OK")
