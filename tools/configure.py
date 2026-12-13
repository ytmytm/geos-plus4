"""Extract selected GEOSCONF64 documents intact, including their VLIR records."""
from hashlib import sha256
from pathlib import Path
from subprocess import check_output, run
import sys

image = Path(sys.argv[1]) if len(sys.argv) > 1 else (
    Path.home() / "Maciejdev/area6502-geos-megapach-etc/area6510/releases"
    / "geos-geosconf64/src/geosconf64-src.d81")
if sha256(image.read_bytes()).hexdigest() != "5922a4e3b25a761ee6c35c1e5fdb4a49f392d889c86e0999bfd64073e23b0788":
    raise SystemExit("Expected the GEOSCONF64 2.41 source disk (see docs/sources.md)")
out = Path("build/configure")
out.mkdir(parents=True, exist_ok=True)
(out / "directory.txt").write_bytes(check_output(["c1541", image, "-list"]))
# c1541 displays the PETSCII names with inverted case.
for name in ("README.BUILD", "src.GEOSCONF64", "src.GCONFMNU", "ext.GEO.RAMOP",
             "-D3_ShadowInit", "-D3_ShadowCache", "-D3_StashDrvDat",
             "-D3_SwapDkNmDat", "-TD_EnterTurbo"):
    target = out / (name + ".cvt")
    run(["c1541", image, "-geosread", name, target], check=True)
    data = target.read_bytes()
    if b"formatted GEOS file" not in data[:254] or b"Write Image" not in data[254:508]:
        raise ValueError(f"{name}: expected geoWrite CVT")
