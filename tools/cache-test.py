"""Run the linked cache with a stub for the page copy, tested separately in VICE."""
from pathlib import Path
from py65.devices.mpu6502 import MPU

labels = {name.lstrip("."): int(value, 16) for _, value, name in
          (line.split() for line in Path("build/cart.lbl").read_text().splitlines())}
start, base, size = (labels[f"__CACHECODE_{k}__"] for k in ("LOAD", "RUN", "SIZE"))
cpu = MPU()
m = cpu.memory
m[base:base+size] = Path("build/geos.bin").read_bytes()[start-0x8000:start-0x8000+size]
m[labels["movePage"]] = 0x60


def access(mode, sector, command=0x9e):
    track, index = divmod(sector, 40)
    m[4:6] = [track+1, index]
    cpu.a, cpu.y, cpu.pc = command, mode, base
    cpu.stPushWord(0x3fff)
    page = None
    for _ in range(9000):
        if cpu.pc == 0x4000:
            assert cpu.sp == 255 and cpu.y == int(page is not None and command != 0xa0)
            return page
        if cpu.pc == labels["movePage"]:
            assert m[labels["operation"]] == (0x99 if command == 0xa0 else 0xb9)
            page = m[labels["dataBank"]], m[labels["dataPage"]]
        cpu.step()
    raise AssertionError((sector, hex(cpu.pc)))


for mode, slots in [(3, 224), (15, 3200)]:
    pages = []
    for i in range(slots):
        assert access(mode, i, 0x9e if i else 0x8e) is None
        page = access(mode, i, 0xa0)
        if mode == 15:
            assert page == (0x70+i//224, 0x10+i%224), (i, page)
        else:
            assert page[0] == 0x7e and 0x10 <= page[1] < 0xf0
        pages.append(page)
    assert len(set(pages)) == slots
    for i, page in enumerate(pages):
        assert access(mode, i) == page
    if mode != 15:
        assert access(mode, 0) == pages[0]
        assert access(mode, slots) is None
        assert access(mode, slots, 0xa0) == pages[1]
        assert access(mode, 1) is None
    assert access(mode, 0, 0x8e) is None
    print(slots, "cache slots, placement, readback and invalidation OK")

# A bypassed server cannot fill the previous drive's cache.
for command in (0x8f, 0xa0, 0x9f):
    assert access(3, 0, command) is None
