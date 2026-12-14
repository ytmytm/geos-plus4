"""Cache pinned optional emulator sources locally after verifying each archive."""
from hashlib import sha256
from pathlib import Path
from subprocess import run
from tempfile import NamedTemporaryFile
import sys

ubuntu = "https://archive.ubuntu.com/ubuntu/pool/universe/s/simavr/"
sources = {
    "simavr-dev": (
        ubuntu+"libsimavr-dev_1.6+dfsg-3_amd64.deb",
        "37da40a1117f312b973ce6760bdbfd7e1ee7e3f09624066c50b907aa8072df71"),
    "simavr": (
        ubuntu+"libsimavr2_1.6+dfsg-3_amd64.deb",
        "d1af51e87c2a11b4412f2032efabbcad84b199a2a9a17ae4ae55712338605456"),
    "vice": (
        "https://codeload.github.com/VICE-Team/svn-mirror/tar.gz/66d51280859db9ffe4b81047f3b332c0250b1250",
        "8d32f5bd672dc108335e745a7cb1f569c8b3f03df868b038b5998153a55cadaf"),
    "pi1551": (
        "https://codeload.github.com/ytmytm/Pi1551/tar.gz/23354f268b97bce59da3f6a1da71418ef029332e",
        "04bca23cb98f1fef5242bf6eb00cdae024787c755f185769750f75245c70ed5c"),
    "sd2iec": (
        "https://www.sd2iec.de/nightlies/sd2iec-1.0.0atentdead0-57-ge2dd332.tar.gz",
        "3ed91d11a7d157dab08a2634f7fb0beb878993c38a9a1e00d6652a6f567d8263"),
}

for name in sys.argv[1:] or sources:
    url, digest = sources[name]
    suffix = ".deb" if url.endswith(".deb") else ".tar.gz"
    cache = Path("build/downloads") / (name+suffix)
    cache.parent.mkdir(parents=True, exist_ok=True)
    if cache.exists() and sha256(cache.read_bytes()).hexdigest() == digest:
        continue
    print("Fetching", url, flush=True)
    with NamedTemporaryFile(dir=cache.parent, delete=False) as tmp:
        path = Path(tmp.name)
    try:
        run(["curl", "-fsSL", "--connect-timeout", "20", "--retry", "2", "-o", path, url], check=True)
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise SystemExit(f"{name} archive SHA-256 mismatch, expected {digest}")
        path.replace(cache)
    finally:
        path.unlink(missing_ok=True)
