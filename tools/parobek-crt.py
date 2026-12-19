"""Mount both 32 KiB ROMs together. Separate xplus4 attachments evict each other."""
from pathlib import Path
from struct import pack
import sys

reverse = "--reverse" in sys.argv
roms = ("build/geos.bin", "reference/tests/parobek-via.bin")
image = bytearray(pack(">16sIHH8x32s", b"PLUS4 CARTRIDGE ", 64, 0x100, 0, b"GEOS + PAROBEK VIA"))
for bank, path in enumerate(roms[::-1] if reverse else roms):
    rom = Path(path).read_bytes()
    assert len(rom) == 32768, path
    for offset in (0, 0x4000):
        image += pack(">4sIHHHH", b"CHIP", 0x4010, 0, bank, 0x8000+offset, 0x4000)
        image += rom[offset:offset+0x4000]
Path("build/parobek-reverse.crt" if reverse else "build/parobek.crt").write_bytes(image)
