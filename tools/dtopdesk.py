"""Extract the pinned DTopDesk64 sources and English VLIR reference for porting."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import re
from subprocess import run


def disk_files(path, digest, sectors, directory):
    # Both Area6510 images contain GEOS files without a GEOS volume signature.
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise SystemExit(f"Expected the DTopDesk64 1.08a image documented in docs/area6510.md: {path}")

    def chain(link):
        while link[0]:
            track, sector = link
            start = (sum(sectors[:track-1]) + sector) * 256
            link = data[start:start+2]
            yield data[start+2:start+(256 if link[0] else link[1]+1)]

    for page in chain(directory):
        for i in range(0, 254, 32):
            entry = page[i:i+30]
            if not entry[0] or not entry[21]:
                continue
            name = entry[3:19].rstrip(b"\xa0").decode("ascii")
            header = next(chain(entry[19:21]))
            index = next(chain(entry[1:3]))
            records = {j//2: b"".join(chain(index[j:j+2]))
                       for j in range(0, 254, 2) if index[j]}
            yield name, header, records


def text(page, old):
    # TopSym uses geoWrite 1.1 with a fixed ruler. The other documents use 2.0.
    pos = 20 if old else 0
    plain = bytearray()
    while pos < len(page):
        byte = page[pos]
        if byte in (16, 17, 23):  # image reference, ruler, font change
            pos += {16: 5, 17: 27, 23: 4}[byte]
            continue
        if byte not in (0, 12):
            assert byte in (9, 13) or 32 <= byte < 127
            plain.append(byte)
        pos += 1
    return plain.decode("ascii").replace("\r", "\n")


parser = ArgumentParser(description=__doc__)
parser.add_argument("source_d81", type=Path)
parser.add_argument("release_d64", type=Path)
args = parser.parse_args()
out = Path("build/dtopdesk")
src = out / "source"
src.mkdir(parents=True, exist_ok=True)
documents = pages = 0
for name, header, records in disk_files(
        args.source_d81, "322dac87560882fe863093265687d8e9d472683ff443d81d4f65d890d6088dfb",
        [40]*80, (40, 3)):
    if name == "fnt.TopDesk.EN":
        font = records[6]
    if header[75:86] != b"Write Image":
        continue
    old = header[75:91] == b"Write Image V1.1"
    if name == "src.DTopDesk64":
        icon = records[64]
    # Join soft page breaks without adding newlines. Records 61+ are metadata or graphics.
    body = [text(page, old) for number, page in records.items() if number < 61]
    (src / name).write_text("".join(body), encoding="ascii")
    documents += 1
    pages += len(body)
assert (documents, pages) == (37, 310)

side = [21]*17 + [19]*7 + [18]*6 + [17]*5
for name, header, records in disk_files(
        args.release_d64, "eff442e3387344acd2292d86bd85e11ed59b5b69b53a71518112d905fea6f0d1",
        side, (18, 1)):
    if name != "DTOPDESK64-EN":
        continue
    assert list(records) == list(range(13))
    assert header[69:75] == bytes.fromhex("00 04 e6 61 8b 30")
    assert icon[3:67] == header[2:66]
    assert records[0][0x3216-0x400:0x3216-0x400+len(font)] == font
    (out / "icon.scrap").write_bytes(icon)
    (out / "font-en.bin").write_bytes(font)
    (out / "info.bin").write_bytes(header)
    for number, data in records.items():
        (out / f"record{number:02}.bin").write_bytes(data)
    print(f"{documents} documents, {pages} pages, {len(records)} English records, font and icon OK")
    break
else:
    raise SystemExit("Missing DTOPDESK64-EN")

# Reassemble only the English mini-font. Its MegaAssembler source uses
# literal byte and word declarations. Addresses in label names are stale.
section = (src / "inc.mod#00b").read_text().split("; Mini-Zeichensatz EN.")[1].split("endif")[0]
with (out / "font.s").open("w") as assembly:
    for line in section.splitlines():
        code = line.partition(";")[0].strip()
        if not code or code == "if LANG = LANG_EN":
            continue
        kind, data = re.fullmatch(r"(?::\S+\s+)?([bw])\s+(.+)", code).groups()
        print(".byte" if kind == "b" else ".word", data, file=assembly)
(out / "font.cfg").write_text("MEMORY { FONT: start=$3216, size=$01ea; }\n"
                              "SEGMENTS { CODE: load=FONT, type=ro; }\n")
run(["ca65", "font.s", "-o", "font.o"], cwd=out, check=True)
run(["ld65", "-C", "font.cfg", "font.o", "-o", "font.bin", "-m", "font.map"], cwd=out, check=True)
assert (out / "font.bin").read_bytes() == font
print("English mini-font rebuilt byte for byte at $3216-$33FF")
