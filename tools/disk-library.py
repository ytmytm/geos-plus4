"""Select in source order, then arrange the directory for DeskTop."""
from dataclasses import dataclass
from pathlib import Path
from subprocess import run

out = Path("build")
sources = Path("reference/plus4/4disks")
skip = {"GEOS 3.52", "GEOS BOOT", "GEOS KERNAL", "DESK TOP", "TDISK 1551", "DRUCKERWAHL"}
reserve = 64
d64_printers = ["MPS-803 SD", "MPS-803 DD", "MPS-801"]
side = [21]*17 + [19]*7 + [18]*6 + [17]*5


@dataclass
class File:
    entry: bytes                 # Directory metadata without physical links
    info: bytes
    records: tuple               # Data bytes or the second byte of an empty VLIR link

    @property
    def name(self):
        return self.entry[3:19].rstrip(b"\xa0").decode("ascii")

    @property
    def blocks(self):
        return bool(self.info) + self.entry[21] + sum(
            (len(r)+253)//254 for r in self.records if isinstance(r, bytes))


class Disk:
    def __init__(self, path):
        self.data = bytearray(path.read_bytes())
        self.geometry = {174848: side, 349696: side*2, 819200: [40]*80}[len(self.data)]
        self.track = 40 if len(self.geometry) == 80 else 18
        self.header = self.page(self.track, 0)
        assert self.header[173:189] == b"GEOS format V1.0"
        self.border = tuple(self.header[171:173])

    def page(self, t, s):
        assert 1 <= t <= len(self.geometry) and 0 <= s < self.geometry[t-1], (t, s)
        start = (sum(self.geometry[:t-1])+s)*256
        return memoryview(self.data)[start:start+256]

    def read(self):
        self.used = set()

        def take(ts):
            assert ts not in self.used, ("cross-link", ts)
            self.used.add(ts)
            return self.page(*ts)

        def chain(ts):
            if not ts[0]:
                return ts[1]
            data = bytearray()
            while ts[0]:
                block = take(ts)
                ts = tuple(block[:2])
                data.extend(block[2:256 if ts[0] else ts[1]+1])
            return bytes(data)

        files = []
        ts = tuple(self.header[:2])
        while ts[0]:
            self.directory = take(ts)
            for i in range(2, 256, 32):
                e = bytearray(self.directory[i:i+30])
                if not e[0]:
                    continue
                info = bytes(take(tuple(e[19:21]))[2:]) if e[19] else b""
                if e[21]:
                    index = take(tuple(e[1:3]))
                    records = tuple(chain(tuple(index[j:j+2])) for j in range(2, 256, 2))
                else:
                    records = (chain(tuple(e[1:3])),)
                e[1:3] = e[19:21] = bytes(2)
                files.append(File(bytes(e), info, records))
            ts = tuple(self.directory[:2])
        assert not any(take(self.border)[2::32])
        return files

    def reorder(self, order):
        # Move only the 30-byte entries. Keep directory links and file chains intact.
        slots = []
        ts = tuple(self.header[:2])
        while ts[0]:
            page = self.page(*ts)
            slots.extend(page[i:i+30] for i in range(2, 256, 32) if page[i])
            ts = tuple(page[:2])
        entries = list(map(bytes, slots))
        for slot, i in zip(slots, order, strict=True):
            slot[:] = entries[i]

    def bam(self, t, s):
        # The second 1571 side keeps counts in the first BAM and bits in 53/0.
        if self.track == 40:
            block = self.page(40, 1+(t-1)//40)
            count = 16+6*((t-1)%40)
            bits = count+1
            counts = block
        elif t > 35:
            block, bits = self.page(53, 0), 3*(t-36)
            counts, count = self.header, 221+t-36
        else:
            block = counts = self.header
            count, bits = 4*t, 4*t+1
        return counts, count, block, bits+s//8, 1 << (s%8)

    def free(self):
        for t, size in enumerate(self.geometry, 1):
            total = 0
            for s in range(size):
                counts, count, bitmap, pos, mask = self.bam(t, s)
                if bitmap[pos] & mask:
                    assert (t, s) not in self.used
                    total += 1
                    if t != self.track:
                        yield t, s
            assert total == counts[count], (t, total, counts[count])

    def allocate(self, ts):
        counts, count, bitmap, pos, mask = self.bam(*ts)
        assert bitmap[pos] & mask
        bitmap[pos] ^= mask
        counts[count] -= 1
        return self.page(*ts)

    def append(self, number, file, free):
        def store(data):
            if isinstance(data, int):
                return bytes([0, data])
            link = bytes([0, (len(data)-1)%254+2])
            for start in reversed(range(0, len(data), 254)):
                ts = free.pop()
                page = self.allocate(ts)
                page[:2] = link
                chunk = data[start:start+254]
                page[2:2+len(chunk)] = chunk
                link = bytes(ts)
            return link

        if number % 8 == 0:
            self.extend_directory()
        pos = 2+32*(number%8)
        entry = self.directory[pos:pos+30]
        assert not entry[0]
        entry[:] = file.entry
        if file.info:
            entry[19:21] = store(file.info)
        links = b"".join(store(r) for r in file.records)
        entry[1:3] = store(links) if entry[21] else links

    def extend_directory(self):
        for s in range(self.geometry[self.track-1]):
            _, _, bitmap, pos, mask = self.bam(self.track, s)
            if bitmap[pos] & mask:
                ts = (self.track, s)
                self.directory[:2] = bytes(ts)
                self.directory = self.allocate(ts)
                self.directory[:2] = b"\x00\xff"
                return
        raise ValueError("Directory full")

    def pool(self):
        # Keep working space at both ends of each BAM, including side two.
        free = list(self.free())
        split = 40 if self.track == 40 else 35
        groups = [free] if len(self.geometry) == 35 else [
            [ts for ts in free if ts[0] <= split], [ts for ts in free if ts[0] > split]]
        margin = reserve//(2*len(groups))
        return [ts for group in groups for ts in group[margin:-margin]]


def priority(file):
    if file.name == "DESK TOP":
        return 0
    if file.name == "GeoWrite":
        return 1
    # Applications, accessories, fonts, documents, data, other files, input, printers.
    return {6: 2, 5: 3, 8: 4, 7: 5, 4: 6, 10: 8, 9: 9}.get(file.entry[22], 7)


library = {}
report = []
for number in "1234":
    for letter in "AB":
        source = number+letter
        for file in Disk(sources/f"P4GEOS{source}.D64").read():
            if file.name in library:
                first, old = library[file.name]
                changes = []
                if old.entry[0] != file.entry[0]:
                    changes.append("DOS flags")
                if old.entry[23:28] != file.entry[23:28]:
                    changes.append("timestamp")
                if old.entry[28:] != file.entry[28:]:
                    changes.append("block count")
                if old.info != file.info:
                    changes.append("info")
                assert len(old.records) == len(file.records)
                for j, (a, b) in enumerate(zip(old.records, file.records)):
                    if a != b:
                        changes.append(f"record {j}" if file.entry[21] else "data")
                report.append(f"{file.name}\t{first}\t{source}\t{', '.join(changes) or 'identical'}")
                continue
            library[file.name] = source, file
(out/"disk-duplicates.tsv").write_text("Name\tFirst\tCopy\tDifferences\n"+"\n".join(report)+"\n")

# Keep the original file length, block count and accessory swap range.
source, selector = library["SELECT PRINTER"]
assert source == "3A" and selector.info[69:75] == bytes.fromhex("005c407f005c")
(out/"select-printer.bin").write_bytes(selector.records[0])
run(["ca65", "--bin-include-dir", out, "src/desktop/select-printer.s",
     "-o", out/"select-printer.o"], check=True)
run(["ld65", "-C", "src/desktop/select-printer.cfg", out/"select-printer.o", "-m", out/"select-printer.map",
     "-o", out/"select-printer-p4.bin"], check=True)
patched = (out/"select-printer-p4.bin").read_bytes()
assert len(patched) == len(selector.records[0])
selector.records = (patched,)

# DeskTop and the two managers look up these exact 3.53 names.
defaults = {f.name: f for f in Disk(sources.parent/"geos_3_53-clean.d64").read()}
preferences = {"Preferences.+/4": "Preferences", "Pad Color Pref+4": "Pad Color Pref"}

for ext in ("D64", "D71", "D81"):
    path = out/f"GEOS.{ext}"
    disk = Disk(path)
    files = disk.read()
    assert [f.name for f in files] == [
        "DESK TOP", "JOYSTICK 1+2", "1351", "KOALAPAD", "PC JOY", "AMIGA", "SERIAL", "KEYBOARD"]
    free = disk.pool()
    rows = ["Source\tBlocks\tName"] + [f"ROM set\t{f.blocks}\t{f.name}" for f in files]
    candidates = library.items()
    topdesk = files[0].info[75:91] == b"TopDesk P/4 V1.0"
    if topdesk:
        # The larger desktop changes which accessories fit on D64.
        candidates = sorted(candidates, key=lambda item: item[0] not in ("GeoWrite", "GEOPAINT", "SELECT PRINTER"))
    for name, (source, file) in candidates:
        if name in skip or len(free) < file.blocks:
            continue
        if ext != "D81" and name == "GEOS DEMO":
            continue
        if ext == "D64" and file.entry[22] == 9:
            continue  # Install the selected printers together on page three.
        # DeskTop can display only 18 directory sectors. Keep the printer
        # selection from the first two disks, plus all other file types.
        if source > "2B" and file.entry[22] == 9:
            continue
        if name in preferences:
            replacement = defaults[preferences[name]]
            assert replacement.blocks == file.blocks
            source, file = "3.53", replacement
        # Recount instead of trusting damaged block counts on the originals.
        file.entry = file.entry[:28] + file.blocks.to_bytes(2, "little")
        disk.append(len(files), file, free)
        files.append(file)
        rows.append(f"{source}\t{file.blocks}\t{file.name}")
    expected_free = reserve + len(free)
    if ext == "D64":
        # Only these drivers may use part of the working space.
        space = list(disk.free())
        for name in d64_printers:
            source, file = library[name]
            disk.append(len(files), file, space)
            files.append(file)
            rows.append(f"{source}\t{file.blocks}\t{name}")
            expected_free -= file.blocks
    if len(files) % 8 == 0:
        disk.extend_directory()  # First save can use a slot without growing the directory.
    order = sorted(range(len(files)), key=lambda i: priority(files[i]))
    disk.reorder(order)
    files = [files[i] for i in order]
    rows = [rows[0]] + [rows[i+1] for i in order]
    path.write_bytes(disk.data)
    check = Disk(path)
    restored = check.read()
    assert restored == files
    assert [f.name for f in restored[:3]] == ["DESK TOP", "GeoWrite", "GEOPAINT"]
    if ext == "D64":
        assert [f.name for f in restored if f.entry[22] == 9] == d64_printers
    remaining = list(check.free())
    assert len(remaining) == expected_free
    assert len(files) == len({f.name for f in files}) <= 18*8
    selectors = [f.name for f in restored if f.info[75:89] == b"select printer"]
    assert selectors == ["SELECT PRINTER"]
    if topdesk:
        assert len(remaining) >= (45 if ext == "D64" else reserve)
    else:
        assert (len(files), len(remaining)) == {"D64": (21, 48), "D71": (55, 64), "D81": (72, 1018)}[ext]
    inputs = [f for f in restored if f.entry[22] == 10]
    assert len(inputs) == 7
    for driver in inputs:
        assert driver.entry[23:28] == bytes([26, 12, 19, 13, 0])
        assert driver.info[95:115].rstrip(b"\0") == b"Maciej Witkowiak"
    assert ("GEOS DEMO" in {f.name for f in restored}) == (ext == "D81")
    assert sum(f.blocks for f in files) + len(remaining) == {"D64": 664, "D71": 1328, "D81": 3160}[ext]
    (out/f"{path.name}.tsv").write_text("\n".join(rows)+"\n")
    print(f"{path.name}: {len(files)} files, {len(remaining)} blocks free")
