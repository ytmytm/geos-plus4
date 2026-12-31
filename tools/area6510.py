"""Read GEOS VLIR files and geoWrite pages from pinned Area6510 images."""
from hashlib import sha256


def disk_files(path, digest, sectors, directory):
    # Both Area6510 images contain GEOS files without a GEOS volume signature.
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise SystemExit(f"Unexpected Area6510 image: {path}")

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
