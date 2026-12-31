"""Extract the six VLIR records or mirror START across populated C1LO banks."""
from pathlib import Path
import sys
import os

build = Path("build")
embedded = build/"embedded"
if sys.argv[1] == "records":
    cvt = (embedded/"desktop.cvt").read_bytes()
    start = 3*254
    for i in range(6):
        blocks, end = cvt[508+2*i:510+2*i]
        length = (blocks-1)*254+end-1
        assert blocks and 1 <= end <= 255 and start+length <= len(cvt)
        (embedded/f"record{i}").write_bytes(cvt[start:start+length])
        start += blocks*254
    assert cvt[520:522] == bytes(2) and len(cvt) <= start
    sys.exit()

size = int(sys.argv[1])
board = Path(sys.argv[2]) if len(sys.argv) > 2 else build
suffix = f"-6502plus4-{sys.argv[3]}" if board != build else ""
directory = board/"embedded" if size == 128 else board
raw = (directory/"magic.raw").read_bytes()
window, prefix = 0x4000, 0x500
payload = window-prefix
assert len(raw) == window+3*payload
if size == 128 and any(os.environ.get(k) == "1" for k in ("TOPDESK", "DESKTOP22")):
    raw += (build/"vlir/magic.assets").read_bytes()
    assert len(raw) == window+7*payload
elif size == 128:
    raw += (directory/"magic.raw.assets").read_bytes()
    assert len(raw) == window+5*payload
labels = {name.lstrip("."): int(value, 16) for _, value, name in
          (line.split() for line in (directory/"magic.lbl").read_text().splitlines())}
common = raw[:labels["__START_SIZE__"]].ljust(prefix, b"\xff")
image = raw[:window]+b"".join(common+raw[i:i+payload] for i in range(window, len(raw), payload))
(build/f"magic{size}{suffix}.bin").write_bytes(image.ljust(size*1024, b"\xff"))
if size == 64 and not suffix:
    # VICE requires at least a 128 KiB raw image.
    (build/"magic64-vice.bin").write_bytes(image.ljust(131072, b"\xff"))
