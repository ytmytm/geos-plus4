"""Package local images or verify downloaded Pi1551-style CI artifacts."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

packages = {
    f"geos-plus4-{package}": {
        f"{stem}{suffix}.bin": size * 1024
        for suffix in ("", "-6502plus4-256", "-6502plus4-512")
    }
    for package, stem, size in (("rom32", "geos", 32), ("magic64", "magic64", 64),
                                ("magic128", "magic128", 128))
}
packages["geos-plus4-bootdisks"] = {"GEOS.D64": 174848, "GEOS.D71": 349696, "GEOS.D81": 819200}

parser = ArgumentParser(description=__doc__)
parser.add_argument("--stage", type=Path, help="release directory containing ci-artifacts/")
parser.add_argument("--topdesk", action="store_true")
parser.add_argument("--desktop22", action="store_true")
args = parser.parse_args()
stage = args.stage
if args.topdesk or args.desktop22:
    variant = "desktop22" if args.desktop22 else "topdesk"
    packages = {name.replace("geos-plus4-", f"geos-plus4-{variant}-"): files
                for name, files in packages.items()}
assets = (stage or Path("build/release")) / "assets"
assets.mkdir(parents=True, exist_ok=True)
manifest = assets / "SHA256SUMS"
manifest.unlink(missing_ok=True)
checksums = []
for name, files in packages.items():
    target = assets / (name + ".zip")
    images = {}
    for filename, size in files.items():
        data = (Path("build") / filename).read_bytes()
        if len(data) != size:
            raise SystemExit(f"{filename} has {len(data)} bytes, expected {size}")
        images[filename] = data
    if stage:
        source = stage / "ci-artifacts" / name / target.name
    else:
        source = target
        with ZipFile(target, "w") as archive:
            for filename, data in images.items():
                # ZipInfo gives every build the same timestamp.
                archive.writestr(ZipInfo(filename), data, ZIP_DEFLATED, compresslevel=9)
    with ZipFile(source) as archive:
        if archive.namelist() != list(images):
            raise SystemExit(f"Unexpected contents in {source}")
        for filename, data in images.items():
            if archive.read(filename) != data:
                raise SystemExit(f"{filename} in {source} differs from the local build")
    if stage:
        copyfile(source, target)
    checksums.append(f"{sha256(target.read_bytes()).hexdigest()}  {target.name}\n")
manifest.write_text("".join(checksums))
