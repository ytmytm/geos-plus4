"""Extract the English DeskTop 64 v2.2 reference and MegaAssembler sources."""
from pathlib import Path
from area6510 import disk_files, text

root = Path("build/desktop22-ref")
src = root / "source"
src.mkdir(exist_ok=True)
for name, header, records in disk_files(
        root/"source.d81", "30349cf5c6af53a190ecbc5108ab60d998a82f7e32f0ddb956028379a4f03829",
        [40]*80, (40, 3)):
    if header[75:86] == b"Write Image":
        old = header[75:91] == b"Write Image V1.1"
        (src/name).write_text("".join(text(d, old) for n, d in records.items() if n < 61))
for name, header, records in disk_files(
        root/"release.d64", "3b7d79d3770e2fa630354fa15e88e1dcf0edf7d3cb0a2ae1d8df54fb171f0c4f",
        [21]*17+[19]*7+[18]*6+[17]*5, (18, 1)):
    if name == "DESK TOP":
        assert header[75:91] == b"deskTopEN   V2.2" and len(records) == 6
        (root/"info.bin").write_bytes(header)
        for n, data in records.items():
            (root/f"record{n:02}.bin").write_bytes(data)
        break
else:
    raise SystemExit("Missing DESK TOP")
