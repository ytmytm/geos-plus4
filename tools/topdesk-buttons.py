"""Generate English GEOS bitmap labels in the original Plus/4 icon slots."""
from pathlib import Path
import sys

# Five columns per capital, high bit first.
glyphs = {
    "A": (14,17,17,31,17,17,17), "C": (15,16,16,16,16,16,15),
    "D": (30,17,17,17,17,17,30), "E": (31,16,16,30,16,16,31),
    "I": (14,4,4,4,4,4,14), "K": (17,18,20,24,20,18,17),
    "L": (16,16,16,16,16,16,31), "N": (17,25,25,21,19,19,17),
    "O": (14,17,17,17,17,17,14), "P": (30,17,17,30,16,16,16),
    "S": (15,16,16,14,1,1,30), "Y": (17,17,10,4,4,4,4),
}


def icon(word):
    # First four and last five rows retain the GEOS bevel.
    edge = bytes.fromhex("05ff82fe80")
    blank = bytes.fromhex("0400820380")
    data = bytearray(edge+2*blank+bytes.fromhex("04008103")+bytes([0x80+7*6]))
    for row in range(7):
        line = 0
        for char in word:
            line = (line << 7) | glyphs[char][row]
        line <<= (48-(7*len(word)-2))//2
        data.extend((0x800000000003 | line).to_bytes(6, "big"))
    return data+bytes.fromhex("e3048680000000000306ff817f")


path = Path(sys.argv[1])
image = bytearray(path.read_bytes())
for n, word in enumerate(("OK", "CANCEL", "YES", "NO", "OPEN", "DISK")):
    pos = 2+0xf256-0xbf40+2*n
    offset = 2+int.from_bytes(image[pos:pos+2], "little")-0xbf40
    end = image.index(bytes.fromhex("06ff817f"), offset)+4
    bitmap = icon(word)
    assert len(bitmap) <= end-offset
    image[offset:end] = bitmap.ljust(end-offset, b"\0")
path.write_bytes(image)
