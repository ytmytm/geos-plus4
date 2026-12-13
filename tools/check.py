"""Reassemble both references and prove a common $96D2-$97FF is possible."""
from hashlib import sha256
from pathlib import Path
from subprocess import run

ref = Path("reference/geos")
out = Path("build")
out.mkdir(exist_ok=True)


def assemble(name, source, digest):
    obj = out / (name + ".o")
    binary = out / (name + ".bin")
    run(["ca65", "-t", "none", "-I", ref / "inc", source.with_suffix(".s"),
         "-o", obj], check=True)
    run(["ld65", "-C", source.with_suffix(".cfg"), obj, "-o", binary,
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

kernal = Path("../kicad-tcbm2sd/Nowy folder/geos/bin/geoskernal.bf40-fcff.prg")
if kernal.exists():
    high = kernal.read_bytes()
    assert high[:2] == b"\x40\xbf"
    for _, _, entry, vector in calls:
        i = entry - 0xbf40 + 2
        assert high[i:i+3] == b"\x6c" + vector.to_bytes(2, "little")
    print("GEOS 3.53 indirect jumps OK")
else:
    print("External GEOS binary absent, skipping jump table check")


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
tail = split("1551", original[:-1])
assert patched[:2] == b"\x00\x90"
other = split("tcbm2sd", patched[2:])
assert tail == other
(out / "common.bin").write_bytes(tail)
(out / "common.prg").write_bytes((0x96d2).to_bytes(2, "little") + tail)
print("Two 1746-byte overlays, identical 302-byte tail OK")
