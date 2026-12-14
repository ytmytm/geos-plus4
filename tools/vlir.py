"""Compare local Configure versions and measure Plus/4 ROM payloads."""
from pathlib import Path
from subprocess import run

root = Path.home() / "Maciejdev/c64-magicdesk-georam"
out = Path("build/vlir")
out.mkdir(parents=True, exist_ok=True)


def records(path):
    cvt = path.read_bytes()
    pos = 3 * 254
    result = []
    for i in range(7):
        blocks, last = cvt[508+2*i:510+2*i]
        if not blocks:
            break
        size = (blocks-1)*254 + last-1
        data = cvt[pos:pos+size]
        assert len(data) == size
        result.append(data)
        end = pos + size
        pos += blocks*254
    assert result and end == len(cvt)
    print(path.parent.name, path.name, [len(record) for record in result])
    return result


v2 = root / "Configure   V2.0"
magic = root / "project-rom/bin"
ram = (v2 / "15-chain05-drvram.bin").read_bytes()
assert records(v2 / "configure.cvt")[5] == ram
assert (magic / "ram1541-drv.img").read_bytes().startswith(ram)
geo = (magic / "08.E100.georam.img").read_bytes()
assert len(geo) == 225
for prefix in ("", "128 "):
    path = root / "configure-2.1.1"
    plain = records(path / (prefix + "configure.cvt"))
    r = records(path / (prefix + "configureR.cvt"))
    assert plain[5:] == r[5:] and b"RAM 1581 driver" in r[6]
    if prefix:
        alt = r[0][0xc09:0xc09+225]
        assert [(a, b) for a, b in zip(geo, alt) if a != b] == [(0xe1, 0xe2)] * 8
    else:
        assert r[5] == ram and r[0][0xcbd:0xcbd+225] == geo
        for i, record in enumerate(r):
            (out / f"record{i}.bin").write_bytes(record)
        (out / "georam-e100.bin").write_bytes(geo)

rom = Path("build/geos.bin").read_bytes()
assert len(rom) == 32768
system = Path("build/system.prg").read_bytes()
assert system[:2] == b"\x01\x10" and system[6:12] == b"\x9e4109\x00"
kernel = Path("build/resident-sfx.prg").read_bytes()
assert kernel[:2] == b"\x01\x20"
assert system[2:]+kernel[2:] in rom
sfx_size = len(system)+len(kernel)-4
layout = Path("build/cart.map").read_text().split("Segment list:")[1].split("Exports list")[0]
def segment(name):
    row = next(line.split() for line in layout.splitlines() if line.startswith(name+" "))
    return int(row[1], 16)-0x8000, int(row[3], 16)


for name, image in (("IEC1541", "iec1541"), ("RAMDISK", "ramdisk")):
    start, size = segment(name)
    data = Path(f"build/{image}.overlay").read_bytes()
    section = rom[start:start+size]
    if name == "RAMDISK":
        # installRAM rebuilds the NOP gaps when selecting the drive.
        packed = data[:0xae]+data[0x23e:0x270]+data[0x2cb:0x2dd]+data[0x57a:0x60f]
        assert packed in section
        assert section.endswith(Path("build/ram-native.bin").read_bytes()[0x4c:])
    else:
        packed = data[:256]+data[0x23e:0x33e]+data[0x57a:]
        assert section.endswith(packed+Path("build/drive1541.bin").read_bytes())
for model in ("1571", "1581"):
    start, size = segment("IEC"+model)
    packed = Path(f"build/iec{model}.overlay").read_bytes()
    if model == "1581":
        packed = packed[:0x4c]+packed[0x2bd:]
    packed += Path(f"build/drive{model}.bin").read_bytes()
    assert rom[start:start+size].endswith(packed)
start, shadow = segment("SHADOW")
end = start+shadow
labels = {name.lstrip("."): int(value, 16) for _, value, name in
          (line.split() for line in Path("build/cart.lbl").read_text().splitlines())}
payload = Path("build/geos.bin.boot.prg").read_bytes()
assert payload[:2] == b"\0\x0b"
payload = payload[2:]
for name in ("CACHECODE", "INPUTLOAD", "CONFIG", "RESUME"):
    # The segment list reports run addresses for relocated code.
    offset = labels[f"__{name}_LOAD__"] - 0xb00
    size = segment(name)[1]
    assert 0 <= offset < offset+size <= len(payload)
assert end <= 0x7c00
assert rom[end:] == b"\xff"*(32768-end)
free = 0x7c00-end
print("ROM: SFX", sfx_size, "shadow installer", shadow, "free", free)
print("Disk SFX: before adding LOAD", free + sfx_size)
# Compress each driver separately for independent retrieval.
for i in range(7):
    name = f"record{i}"
    src = out / (name + ".bin")
    packed = src.with_suffix(".exo")
    run(["exomizer", "raw", "-q", "-o", packed, src], check=True)
    run(["exomizer", "raw", "-q", "-d", "-o", out / "check.bin", packed], check=True)
    assert (out / "check.bin").read_bytes() == src.read_bytes()
    print(name, src.stat().st_size, packed.stat().st_size)
