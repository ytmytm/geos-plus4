"""Package local images or verify downloaded Pi1551-style CI artifacts."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

packages = {
    "geos-plus4-rom32": {"geos.bin": 32768, "geos-6502plus4-256.bin": 32768, "geos-6502plus4-512.bin": 32768},
    "geos-plus4-magic64": {"magic64.bin": 65536},
    "geos-plus4-magic128": {"magic128.bin": 131072},
    "geos-plus4-bootdisks": {"GEOS.D64": 174848, "GEOS.D71": 349696, "GEOS.D81": 819200},
}

parser = ArgumentParser(description=__doc__)
parser.add_argument("--stage", type=Path, help="release directory containing ci-artifacts/")
stage = parser.parse_args().stage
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
