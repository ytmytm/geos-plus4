"""Render the highlights and tag-specific links for a GitHub release draft."""
from datetime import datetime
from pathlib import Path
import re
import sys

tag, repo = sys.argv[1:]
if not re.fullmatch(r"v[0-9]{8}", tag):
    raise SystemExit("Expected vYYYYMMDD")
try:
    date = datetime.strptime(tag, "v%Y%m%d").date()
except ValueError:
    raise SystemExit(f"Invalid release date in {tag}")

base = f"{repo}/blob/{tag}"
notes = Path("docs/release.md").read_text()
_, start, rest = notes.partition("## What’s new")
body, end, _ = rest.partition("### Starting GEOS")
if not start or not end:
    raise SystemExit("Missing release highlights in docs/release.md")

print(f"**GEOS 3.53 for Commodore Plus/4 · {date}**")
print()
print("Download `geos-plus4-bootdisks.zip` and one ROM package "
      "(`geos-plus4-rom32.zip`, `geos-plus4-magic64.zip` or `geos-plus4-magic128.zip`). "
      "For a first boot with a standard cartridge and a 1541, use `geos.bin` and `GEOS.D64`.")
print()
print(re.sub(r"\]\(([\w-]+\.md)", rf"]({base}/docs/\1", start + body.rstrip()))
print()
print(f"[First boot]({base}/README.md#first-boot) · "
      f"[Full release notes and hardware limits]({base}/docs/release.md)")
