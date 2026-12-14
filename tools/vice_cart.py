"""Choose the C1 cartridge and matching monitor symbols for VICE tests."""
from os import environ
from pathlib import Path

magic = environ.get("GEOS_TEST_MAGIC") == "1"
cartridge = ["-cartmagic", "build/magic128.bin"] if magic else ["-c1", "build/geos.bin"]
symbols = Path("build/magic.lbl" if magic else "build/cart.lbl")
