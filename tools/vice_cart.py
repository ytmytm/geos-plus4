"""Choose the C1 cartridge and matching monitor symbols for VICE tests."""
from os import environ
from pathlib import Path

variant = environ.get("GEOS_TEST_MAGIC")
magic = variant in ("64", "128")
embedded = variant == "128"
root = Path("build/embedded" if embedded else "build")
cartridge = ["-cartmagic", "build/magic128.bin" if embedded else "build/magic64-vice.bin"] if magic else ["-c1", "build/geos.bin"]
symbols = root/("magic.lbl" if magic else "cart.lbl")


def launch_key(offset=18):
    """Read the 13-byte GEOS function key from BASIC, then queue Return."""
    return f'> $055d 0d {offset:02x}\nkeybuf "\\n"'
