"""Install GEOS 64 v2.0 dialog bitmaps at the Plus/4 kernel addresses."""
from pathlib import Path
import sys

buttons = dict(line.split() for line in Path("reference/icons/geos64-buttons.hex").read_text().splitlines())
path = Path(sys.argv[1])
image = bytearray(path.read_bytes())
base = int.from_bytes(image[:2], "little") - 2
for n, word in enumerate(("OK", "CANCEL", "YES", "NO", "OPEN", "DISK")):
    pos = 0xf256 - base + 2*n
    offset = int.from_bytes(image[pos:pos+2], "little") - base
    # The final five black bytes can double as the next icon's top edge.
    tail = bytes.fromhex("06ff817f05ff")
    end = image.index(tail, offset) + len(tail)
    bitmap = bytes.fromhex(buttons[word])
    assert bitmap.endswith(tail) and len(bitmap) <= end-offset, word
    image[offset:offset+len(bitmap)] = bitmap
path.write_bytes(image)
