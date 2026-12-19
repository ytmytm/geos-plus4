"""Replace only the changed record pages on a disposable D81 copy."""
from pathlib import Path

build = Path("build")
original = (build/"desktop-sparse.cvt").read_bytes()[762:762+0x41ce]
patched = (build/"ram-copy.bin").read_bytes()
assert len(patched) == len(original)
for addr, expected in ((0x1ea4, bytes.fromhex("20 db c1")), (0x200c, bytes.fromhex("20 4d c2")),
                       (0x279a, b"Disk zu voll"), (0x574e, b"\xea"*13),
                       (0x5a69, b"\xea"*6), (0x5b1e, b"\xea"*6)):
    assert original.startswith(expected, addr-0x1956), hex(addr)
image = bytearray((build/"GEOS.D81").read_bytes())
for offset in range(0, len(original), 254):
    before, after = original[offset:offset+254], patched[offset:offset+254]
    if before != after:
        assert image.count(before) == 1
        pos = image.index(before)
        assert pos % 256 == 2
        image[pos:pos+len(after)] = after
(build/"RAMTEST.D81").write_bytes(image)
