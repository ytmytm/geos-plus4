"""Swap two D64s with identical BAM, ID and directory under an active 1541."""
from pathlib import Path
from subprocess import run, STDOUT
import sys

work = Path("build/shadow")
work.mkdir(exist_ok=True)
image = bytearray(Path("build/GEOS.D64").read_bytes())
for n in (1, 2):
    image[2] = n
    (work/f"{n}.d64").write_bytes(image)


def labels(path):
    return {name.lstrip("."): int(value, 16) for _, value, name in
            (line.split() for line in path.read_text().splitlines())}


page = labels(Path("build/iec1541.lbl"))["page"]
run(["ca65", "-D", f"PAGE={page}", "src/shadow-test.s", "-o", work/"test.o"], check=True)
run(["ld65", "-C", "src/iec-test.cfg", work/"test.o", "-o", work/"test.bin",
     "-Ln", work/"test.lbl"], check=True)
symbols = labels(work/"test.lbl")
commands = ["break $d90a", "g", "delete", "> $0600 $48", "> $055d $08 $12",
            "break $c2f6", "g", "delete", f'bload "{work}/test.bin" 0 $2000']
for stage in ("first", "second", "done"):
    (work/f"{stage}.bin").unlink(missing_ok=True)
    commands += [f"break ${symbols[stage]:04x}", "g $2000" if stage == "first" else "g",
                 "delete", f'bsave "{work}/{stage}.bin" 0 $5000 $5205']
    if stage == "first":
        commands += [f'attach "{work}/2.d64" 8']
monitor = work/"media.mon"
monitor.write_text("\n".join(commands+["quit", ""]))
with (work/"vice.log").open("w") as log:
    run([sys.argv[1], "-default", "-directory", "/usr/local/share/vice", "-console",
         "+sound", "-warp", "-c1", "build/geos.bin", "-ramsize", "256",
         "-memoryexphack", "2", "+trapdevice8", "-drive8type", "1541",
         "-drive8truedrive", "-8", (work/"1.d64").resolve(), "-initbreak", "reset",
         "-moncommands", monitor.resolve(), "-limitcycles", "180000000"],
        stdout=log, stderr=STDOUT, check=True, timeout=100)
for n, stage in enumerate(("first", "second", "done"), 1):
    result = (work/f"{stage}.bin").read_bytes()
    image[2] = n
    assert result[512:514] == bytes(2), (stage, result[512:])
    # VICE may still report insertion until the first physical read.
    tags = (b"\x00\x74", b"\x74\xf4") if n == 2 else (b"\x74\xf4",)
    assert result[516:] in tags, (stage, result[512:])
    assert result[:512] == image[:256]*2, (stage, result[2], result[258])
assert result[514:516] == bytes(2)
assert (work/"2.d64").read_bytes() == image
print("Hannes shadow miss/hit, same-ID replacement without OpenDisk, write, verify and refill OK")
