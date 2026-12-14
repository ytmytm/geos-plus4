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
assert system[2:] in rom
drivers = rom.index(Path("build/tcbm2sd.overlay").read_bytes())
iec = Path("build/iec1541.overlay").read_bytes() + Path("build/drive1541.bin").read_bytes()
end = rom.index(iec, drivers + 2*1746 + 500) + len(iec)
ram = Path("build/ramdisk.overlay").read_bytes()
assert rom[end:end+2*0xd80] == b"\xff" * (2*0xd80)
ram_start = end+2*0xd80
assert rom[ram_start+55:ram_start+55+len(ram)] == ram
shadow = ram_start+55+len(ram)
assert rom[shadow:] == bytes([255]) * (32768-shadow)
last = next(line for line in Path("build/cart.map").read_text().splitlines()
            if line.startswith("SHADOW "))
assert int(last.split()[1], 16) == 0x8000+shadow
free = 0xfbff - int(last.split()[2], 16)
print("ROM: SFX", len(system)-2, "reserved", 2*0xd80+0x400, "free", free)
print("Disk SFX: before adding LOAD", free + len(system)-2)
# Compress each driver separately for independent retrieval.
for i in range(7):
    name = f"record{i}"
    src = out / (name + ".bin")
    packed = src.with_suffix(".exo")
    run(["exomizer", "raw", "-q", "-o", packed, src], check=True)
    run(["exomizer", "raw", "-q", "-d", "-o", out / "check.bin", packed], check=True)
    assert (out / "check.bin").read_bytes() == src.read_bytes()
    print(name, src.stat().st_size, packed.stat().st_size)
