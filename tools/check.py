"""Reassemble both references and prove a common $96D2-$97FF is possible."""
from hashlib import sha256
from pathlib import Path
from subprocess import run

ref = Path("reference/geos")
out = Path("build")
out.mkdir(exist_ok=True)


def assemble(name, source, digest, config=None):
    obj = out / (name + ".o")
    binary = out / (name + ".bin")
    run(["ca65", "-t", "none", "-I", ref / "inc", source.with_suffix(".s"),
         "-o", obj], check=True)
    run(["ld65", "-C", config or source.with_suffix(".cfg"), obj, "-o", binary,
         "-m", out / (name + ".map")], check=True)
    data = binary.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"{name}: unexpected binary, SHA256 {sha256(data).hexdigest()}")
    print(name, len(data), "bytes OK")
    return data


original = assemble("1551", ref / "drv1551-disasm/drv1551",
    "b156e3a109c433b1c2c03b92f17c1f8f0c2f9dbdeac26e68ab59d122fe8bb1a0")
patched = assemble("tcbm2sd", ref / "drv1551",
    "82edf44fe51025e20367b1c3b57f05464bbccfd9f50f031af906cecf06835313")
assemble("boot", ref / "geosboot",
    "7aaa950ab4edf93aad927cbadc4f500508086507274518da7323a357bd7abd77")

# call site, opcode, public entry, indirect vector
calls = [(0x96de, 0x20, 0xc214, 0x9008),
         (0x9700, 0x20, 0xc21a, 0x900e),
         (0x9767, 0x4c, 0xc223, 0x9012),
         (0x976a, 0x4c, 0xc220, 0x9010),
         (0x976d, 0x20, 0xc214, 0x9008)]

kernal = Path("reference/plus4/geoskernal.bf40-fcff.prg")
high = kernal.read_bytes()
assert high[:2] == b"\x40\xbf"
for _, _, entry, vector in calls:
    i = entry - 0xbf40 + 2
    assert high[i:i+3] == b"\x6c" + vector.to_bytes(2, "little")
print("GEOS 3.53 indirect jumps OK")


def split(name, image):
    assert len(image) == 0x800
    ram = bytearray(0x10000)
    ram[0x9000:0x9800] = image
    for site, opcode, entry, vector in calls:
        assert ram[site] == opcode
        assert ram[site+1:site+3] == ram[vector:vector+2]
        ram[site+1:site+3] = entry.to_bytes(2, "little")
    (out / (name + ".overlay")).write_bytes(ram[0x9000:0x96d2])
    return ram[0x96d2:0x9800]


# The disassembly includes $9800. The PRG starts with a two-byte load address.
run(["ca65", "src/drivers/1551.s", "-o", out/"1551-open.o"], check=True)
run(["ld65", "-C", ref/"drv1551-disasm/drv1551.cfg", out/"1551-open.o",
     "-o", out/"1551-open.bin", "-m", out/"1551-open.map"], check=True)
runtime = (out/"1551-open.bin").read_bytes()
# The ROM replaces the TDISK fallback, ReadBlock and OpenDisk.
# Only the internal CheckErrors destination moves in the jump table.
assert runtime[:0x46] == original[:0x46]
assert runtime[0x46:0x48] == bytes.fromhex("c9 93")
assert runtime[0x48:0xf9] == original[0x48:0xf9]
assert runtime[0xf9:0xfc] == bytes.fromhex("4c dc 90")
assert runtime[0xfc:0x27c] == original[0xfc:0x27c]
assert runtime[0x2b0:0x2d5] == original[0x2b0:0x2d5]
assert runtime[0x2d5:0x2d7] == bytes.fromhex("c9 93")
assert runtime[0x2d7:0x2fc] == original[0x2d7:0x2fc]
# Send T/S directly from r1. The transfer loops move down ten bytes.
assert runtime[0x327:0x329] == original[0x327:0x329]
assert runtime[0x329:0x331] == bytes.fromhex("a0 00 84 8c a0 04 84 8b")
wire = bytearray(original[0x33b:0x3c1])
for offset in (0x352, 0x384, 0x389):
    wire[offset-0x33b] -= 10
assert runtime[0x331:0x3b7] == wire
assert runtime[0x43b:0x67b] == original[0x43b:0x67b]
assert runtime[0x67b:0x681] == bytes.fromhex("20 de 93 20 29 93")
assert runtime[0x690:0x6ad] == original[0x690:0x6ad]
assert runtime[0x6ad:0x6af] == bytes.fromhex("c9 93")
assert runtime[0x6af:0x7e4] == original[0x6af:0x7e4]
assert original[0x7e4:0x7ef] == b"&0:TDISK*,U"
assert runtime[0x7e4:0x7ef] == bytes.fromhex("9d d0 fd a2 cc ec 1d ff d0 fb 60")
assert runtime[0x7ef:] == original[0x7ef:]
tail = split("1551", runtime[:-1])
assert patched[:2] == b"\x00\x90"
other = split("tcbm2sd", patched[2:])
# Only the cartridge uses the shared border wait in the old filename field.
assert other == tail[:0x112] + b"&0:TDISK*,U" + tail[0x11d:]
(out / "common.bin").write_bytes(tail)
(out / "common.prg").write_bytes((0x96d2).to_bytes(2, "little") + tail)
print("Two 1746-byte overlays, shared 302-byte tail with raster gate OK")

# Assemble the second port independently. Only the changed operands need ROM
# space. Absolute addressing keeps the U0 loops cycle-identical on both ports.
source = (ref/"drv1551.s").read_text()
port9 = out/"tcbm2sd-9"
port9.with_suffix(".s").write_text(source.replace("$FEF", "$FEC").replace("ldx #$30", "ldx #$00"))
second = assemble("tcbm2sd-9", port9,
    "ad86fcdd3781f9478fe1bdc479da1ccb4a8720e4900b0405d5dea719671b6ca3",
    ref/"drv1551.cfg")
second_tail = split("tcbm2sd-9", second[2:])
assert second[:2] == patched[:2] and second_tail == other


def bounded(name, data):
    assert data[2+0x27d:2+0x281] in (bytes.fromhex("8d f2 fe a8"), bytes.fromhex("8d c2 fe a8"))
    port = 0xc2 if name == "tcbm2sd-9" else 0xf2
    assert data[2+0x2e2:2+0x2eb] == bytes([0xa9, 0x40, 0x8d, port, 0xfe, 0xa0, 0, 0xb1, 0x0a])
    assert data[2+0x2f9:2+0x2fe] == bytes([0xad, port-1, 0xfe, 0x29, 3])
    assert not any(data[2+0x57a:2+0x6d2])
    flags = ["-D", "PORT9"] if name == "tcbm2sd-9" else []
    obj = out/(name+"-read.o")
    target = obj.with_suffix(".bin")
    run(["ca65", *flags, "src/drivers/sd.s", "-o", obj], check=True)
    run(["ld65", "-C", ref/"drv1551.cfg", obj, "-o", target, "-m", obj.with_suffix(".map")], check=True)
    image = target.read_bytes()
    common = split(name, image[2:])
    assert common == other
    return image


patched = bounded("tcbm2sd", patched)
second = bounded("tcbm2sd-9", second)
changes = {}
for address, (a, b) in enumerate(zip(patched[2:], second[2:]), 0x9000):
    if a != b:
        assert address < 0x96d2 and a - b == 0x30 and b in (0, 0xc0, 0xc1, 0xc2, 0xc3)
        changes.setdefault(b, []).append(address)
with (out/"port9.inc").open("w") as code:
    for value, addresses in changes.items():
        print(f"    lda #${value:02x}", file=code)
        for address in addresses:
            print(f"    sta ${address:04x}", file=code)
print("TCBM #9 operands:", sum(map(len, changes.values())))

# The two D64 drivers share allocation and directory code at different
# offsets. Emit only the operands that differ in the two borrowed ranges.
with (out/"real-fixups.inc").open("w") as code:
    for start, end, delta in [(0x104, 0x26e, 0x30), (0x426, 0x5e5, 0xda)]:
        for i in range(start, end):
            if runtime[i] != patched[2+i-delta]:
                print(f"    LoadB ${0x9000+i:04x}, ${runtime[i]:02x}", file=code)
assert not any(patched[2+0x5d2:2+0x6d2])
