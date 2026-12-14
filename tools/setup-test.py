"""Run the linked startup menu with active-low Plus/4 keyboard contacts."""
from pathlib import Path
from py65.devices.mpu6502 import MPU

rom = Path("build/geos.bin").read_bytes()
labels = {name.lstrip("."): int(value, 16) for _, value, name in
          (line.split() for line in Path("build/cart.lbl").read_text().splitlines())}


class Matrix(list):
    key = None
    bounce = 0

    def __getitem__(self, addr):
        if addr == 0xff08:
            if self.bounce:
                self.bounce -= 1
                return 253 if self.bounce in (600, 500, 300) else 255
            if self.key and self[0xfd30] in (0, self.key[0]):
                mask = self.key[1]
                if self[0xfd30] == 239 or self[0xfd30] == 253 and mask == 32:
                    self.key = None
                    self.bounce = 601
                return 255 ^ mask
            return 255
        return super().__getitem__(addr)


def exercise(profiles, banks, start, keys, expected, ram, offer, fps=50):
    m = Matrix([0]*65536)
    for part in ("BRIDGE", "PROBE", "MENU"):
        src, dest, length = (labels[f"__{part}_{k}__"] for k in ("LOAD", "RUN", "SIZE"))
        m[dest:dest+length] = rom[src-0x8000:src-0x8000+length]
    base = labels["profiles"]
    unit = labels["bootUnit"]+1
    m[base:base+4] = profiles
    m[unit] = start
    m[labels["hannesBanks"]] = banks
    m[0xff14:0xff1a] = range(6)
    m[0x8000:0xfc00] = rom[:0x7c00]
    cpu = MPU(memory=m, pc=labels["showProgress"])
    key = None
    timer = 0x6400+40*20
    polls = 0
    manual = False
    contacts = {"A": (253, 4), "B": (247, 16), "C": (251, 16), "D": (251, 4),
                "R": (251, 2), "RETURN": (254, 2)}
    contacts["S"] = (253, 32)
    contacts["I"] = (239, 2)
    contacts[" "] = (127, 16)  # SPACE has no menu action
    queue = iter([*keys, "RETURN"] if keys is not None else [None])
    for _ in range(180000):
        if cpu.pc == labels["stageSystem"]:
            assert not m[0xff06] & 16
            cpu.pc = labels["enableVideo"]
        if cpu.pc == labels["probe"]:
            cpu.stPopWord()
            assert m[0xff06] & 16
            line = 0x6400+40*13
            assert m[line:line+40] == [32]*40
            # Skip staging and probing. Exercise the real video handoff.
            cpu.pc = labels["setup"]
            cpu.stPushWord(labels["restoreVideo"]-1)
        if cpu.pc == 0x100d:
            break
        if cpu.pc == labels["setupWait"]:
            assert m[0xff14] == 0x60
            line = 0x6400+40*17
            assert m[0x6400+40*3+10:0x6400+40*3+14] == [7,5,15,19]
            if manual:
                assert m[timer:timer+40] == [32]*40
            else:
                assert bytes(m[timer+15:timer+17]) == b"10"
            assert not m.bounce
            key = next(queue)
            if key == "RETURN":
                assert m[line+30] == (offer-7 if offer else 45)
                state = (["OFF", "RAM1541", "RAM1571", "RAM1581"][ram] if offer else "N/A").ljust(8)
                assert m[line+20:line+28] == [ord(c) & 63 for c in state]
                assert m[0x6400+40*7+1+10*(expected-8)] == 62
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
        if key == "I" and cpu.pc == labels["setupKey"]:
            raise AssertionError("I must wait for release")
        if cpu.pc == labels["setupKey"] and cpu.a != 255 and cpu.x == list(contacts).index(key):
            # Release after the sample, including the debounce wait for R.
            m.key = None
        cpu.step()
    assert cpu.pc == 0x100d and cpu.sp == 255 and m[unit] == expected
    assert m[0xff14:0xff1a] == list(range(6)) and m[0xfd30] == 255
    if keys is None:
        assert polls == 4*fps*10-1
    else:
        assert manual
    assert m[labels["inputChoice"]] == (keys or "").count("I") % 5
    assert m[labels["ramChoice"]] == int(ram)
    mode = 0
    if (keys or "").count("S") % 2 and banks:
        if any(v in (2,9,10) for v in profiles):
            mode = (15,7,7,1)[ram] if banks == 15 else (3,1)[ram]
        elif 1 in profiles:
            mode = 1
    assert m[labels["cacheMode"]] == mode
    line = 0x6400+40*5+21
    size = {0:"NONE",3:"256 KB",15:"1024 KB"}[banks]
    assert m[line:line+8] == [ord(c) & 63 for c in size.ljust(8)]
    assert m[base:base+4] == profiles


for choice in range(5):
    exercise([1, 10, 0, 0], 15, 8, "S"+"R"*choice, 8, choice%4, 10)
exercise([1, 0, 0, 1], 15, 8, "SR", 8, True, 9)
exercise([1, 0, 0, 1], 3, 8, "SS", 8, False, 9)
exercise([1, 0, 0, 1], 0, 8, "SR", 8, False, None)
exercise([1, 0, 0, 1], 3, 8, "IDBR", 11, True, 10)
exercise([3, 2, 1, 1], 3, 11, "IIBAR", 8, False, None)
exercise([0, 0, 1, 0], 0, 10, "IIIABDR", 10, False, None)
exercise([0, 2, 1, 0], 3, 9, "CRRB", 9, False, 11)
exercise([1, 0, 0, 1], 0, 8, "IIII", 8, False, None)
exercise([1, 0, 0, 1], 0, 8, " D", 11, False, None)
exercise([1, 0, 0, 1], 0, 8, "", 8, False, None)
for fps in (50, 60):
    exercise([1, 0, 0, 1], 0, 11, None, 11, False, None, fps)
print("Setup PAL/NTSC countdown, any-key cancellation, Return, A-D, input, RAM and TED restoration OK")
