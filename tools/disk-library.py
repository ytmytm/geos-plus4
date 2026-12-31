"""Select in source order, then arrange the directory for DeskTop."""
from pathlib import Path
from subprocess import run

from geos_disk import Disk, reserve

out = Path("build")
sources = Path("reference/plus4/4disks")
skip = {"GEOS 3.52", "GEOS BOOT", "GEOS KERNAL", "DESK TOP", "TDISK 1551", "DRUCKERWAHL"}
d64_printers = ["MPS-803 SD", "MPS-803 DD", "MPS-801"]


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
    alternate = files[0].info[75:91] in (b"TopDesk P/4 V1.0", b"DeskTop P/4 V2.2")
    if alternate:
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
    if alternate:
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
