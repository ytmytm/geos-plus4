"""Swap same-ID images under an active turbo server."""
from pathlib import Path
from subprocess import run, STDOUT
import sys
from setup_return import setup_return

model, ram = sys.argv[2:]
ext = {"1571": "d71", "1581": "d81"}.get(model, "d64")
work = Path(f"build/shadow-{model}-{ram}")
work.mkdir(exist_ok=True)
image = bytearray(Path("build/GEOS."+ext.upper()).read_bytes())
for n in (1, 2):
    image[2] = n
    (work/f"{n}.{ext}").write_bytes(image)


def labels(path):
    return {name.lstrip("."): int(value, 16) for _, value, name in
            (line.split() for line in path.read_text().splitlines())}


page = labels(Path("build/iec1541.lbl"))["page"] if model == "1541" else 0xfb56
run(["ca65", "-D", f"PAGE={page}", "src/shadow-test.s", "-o", work/"test.o"], check=True)
run(["ld65", "-C", "src/iec-test.cfg", work/"test.o", "-o", work/"test.bin",
     "-Ln", work/"test.lbl"], check=True)
symbols = labels(work/"test.lbl")
commands = ["break $d90a", "g", "delete", "> $055d $08 $12", setup_return("S"),
            "break $c2f6", "g", "delete", f'bload "{work}/test.bin" 0 $2000']
commands += [f'bsave "{work}/mode.bin" 0 $fb55 $fb55']
for stage in ("first", "second", "done"):
    (work/f"{stage}.bin").unlink(missing_ok=True)
    commands += [f"break ${symbols[stage]:04x}", "g $2000" if stage == "first" else "g",
                 "delete", f'bsave "{work}/{stage}.bin" 0 $5000 $5206']
    if stage == "first":
        commands += [f'attach "{work}/2.{ext}" 8']
if ram == "1024":
    run(["ca65", "src/cache-full-test.s", "-o", work/"full.o"], check=True)
    run(["ld65", "-C", "src/iec-test.cfg", work/"full.o", "-o", work/"full.bin",
         "-Ln", work/"full.lbl"], check=True)
    done = labels(work/"full.lbl")["done"]
    (work/"passes.bin").unlink(missing_ok=True)
    commands += [f'bload "{work}/full.bin" 0 $2000', f"break ${done:04x}", "g $2000",
                 f'bsave "{work}/passes.bin" 0 $5200 $5200']
monitor = work/"media.mon"
monitor.write_text("\n".join(commands+["quit", ""]))
with (work/"vice.log").open("w") as log:
    run([sys.argv[1], "-default", "-directory", "/usr/local/share/vice", "-console",
         "+sound", "-warp", "-c1", "build/geos.bin", "-ramsize", ram,
         "-memoryexphack", "3" if ram == "1024" else "2", "+trapdevice8", "-drive8type", model,
         "-drive8truedrive", "-8", (work/f"1.{ext}").resolve(), "-initbreak", "reset",
         "-moncommands", monitor.resolve(), "-limitcycles", "440000000"],
        stdout=log, stderr=STDOUT, check=True, timeout=100)
assert (work/"mode.bin").read_bytes() == bytes([15 if ram == "1024" else 1 if model == "1541" else 3])
for n, stage in enumerate(("first", "second", "done"), 1):
    result = (work/f"{stage}.bin").read_bytes()
    image[2] = n
    assert result[512:514] == bytes(2), (stage, result[512:])
    # VICE may still report insertion until the first physical read.
    tags = (b"\x00\x74", b"\x74\xf4") if n == 2 else (b"\x74\xf4",)
    if model != "1541":
        tags = (b"\0\1",)
    assert result[516:518] in tags, (stage, result[512:])
    assert result[:512] == image[:256]*2, (stage, result[2], result[258])
if ram == "1024":
    assert (work/"passes.bin").read_bytes() == bytes([2])
    print("Hannes 1 MiB, 3200 distinct 256-byte patterns through the GEOS ROM bridge OK")
assert result[514:516] == bytes(2) and result[518] == 0
assert (work/f"2.{ext}").read_bytes() == image
print(model, ram, "Hannes shadow miss/hit, same-ID replacement without OpenDisk, write, verify and refill OK")
