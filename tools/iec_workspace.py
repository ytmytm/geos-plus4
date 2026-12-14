"""Install the resident IEC tables in tests that skip the ROM startup."""
from pathlib import Path


def workspace():
    labels = {name.lstrip("."): int(value, 16) for _, value, name in
              (line.split() for line in Path("build/cart.lbl").read_text().splitlines())}
    rom = Path("build/geos.bin").read_bytes()
    for name, addr, size in (("iecWindow", 0xff94, 20), ("iecPairs", 0xffc0, 48)):
        start = labels[name]-0x8000
        yield addr, rom[start:start+size]
