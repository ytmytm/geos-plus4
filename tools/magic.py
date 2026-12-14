"""Pack the four C1LO banks and pad a second copy for 27C010 and xplus4."""
from pathlib import Path

build = Path("build")
raw = (build/"magic.raw").read_bytes()
window, prefix = 0x4000, 0x500
payload = window-prefix
assert len(raw) == window+3*payload
labels = {name.lstrip("."): int(value, 16) for _, value, name in
          (line.split() for line in (build/"magic.lbl").read_text().splitlines())}
common = raw[:labels["__START_SIZE__"]].ljust(prefix, b"\xff")
image = raw[:window]+b"".join(common+raw[i:i+payload] for i in range(window, len(raw), payload))
assert len(image) == 65536
(build/"magic64.bin").write_bytes(image)
(build/"magic128.bin").write_bytes(image.ljust(131072, b"\xff"))
