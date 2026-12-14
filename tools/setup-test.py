"""Run the linked startup menu with active-low Plus/4 keyboard contacts."""
from pathlib import Path
from py65.devices.mpu6502 import MPU

rom = Path("build/geos.bin").read_bytes()
labels = {name.lstrip("."): int(value, 16) for _, value, name in
          (line.split() for line in Path("build/cart.lbl").read_text().splitlines())}


class Matrix(list):
    key = None

    def __getitem__(self, addr):
        if addr == 0xff08:
            if self.key and self[0xfd30] == self.key[0]:
                mask = self.key[1]
                if self.key[0] == 239:
                    self.key = None
                return 255 ^ mask
            return 255
        return super().__getitem__(addr)


def exercise(profiles, banks, start, keys, expected, ram, offer):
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
    m.key = (127, 16)  # SPACE after detection
    contacts = {"A": (253, 4), "B": (247, 16), "C": (251, 16), "D": (251, 4),
                "R": (251, 2), "RETURN": (254, 2)}
    contacts["I"] = (239, 2)
    queue = iter([*keys, "RETURN"])
    for _ in range(30000):
        if cpu.pc == labels["stageSystem"]:
            assert m[0xff14] == 0x60
            line = 0x6400+40*13
            assert m[line+10:line+14] == [8,15,12,4]  # HOLD
            # Skip staging and probing. Exercise the real video handoff.
            cpu.pc = labels["setup"]
            cpu.stPushWord(labels["restoreVideo"]-1)
        if cpu.pc == 0x100d:
            break
        if cpu.pc == labels["setupWait"]:
            assert m[0xff14] == 0x60
            line = 0x6400+40*17
            assert m[0x6400+40*3+10:0x6400+40*3+14] == [7,5,15,19]
            key = next(queue)
            if key == "RETURN":
                assert m[line+20] == (offer-7 if offer else 45)
                state = "ON " if ram else "OFF" if offer else "N/A"
                assert m[line+28:line+31] == [ord(c) & 63 for c in state]
                assert m[0x6400+40*7+1+10*(expected-8)] == 62
            m.key = contacts[key]
        if key == "I" and cpu.pc == labels["setupKey"]:
            raise AssertionError("I must wait for release")
        if cpu.pc == labels["setupKey"] and cpu.a != 255 and cpu.x == list(contacts).index(key):
            # Release after the sample, including the debounce wait for R.
            m.key = None
        cpu.step()
    assert cpu.pc == 0x100d and cpu.sp == 255 and m[unit] == expected
    assert m[0xff14:0xff1a] == list(range(6)) and m[0xfd30] == 255
    assert m[labels["inputChoice"]] == keys.count("I") % 5
    assert m[0x600] == (82 if ram else 0)
    assert m[base:base+4] == profiles


exercise([1, 0, 0, 1], 3, 8, "IDBR", 11, True, 10)
exercise([3, 2, 1, 1], 3, 11, "IIBAR", 8, False, None)
exercise([0, 0, 1, 0], 0, 10, "IIIABDR", 10, False, None)
exercise([0, 2, 1, 0], 3, 9, "CRRB", 9, False, 11)
print("Setup SPACE, A-D, empty slots, RAM allocation, toggling and TED restoration OK")
