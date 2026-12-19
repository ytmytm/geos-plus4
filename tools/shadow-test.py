"""Swap same-ID images while A is active or serving DOS during a visit to B."""
from pathlib import Path
from subprocess import run, STDOUT
import sys
from vice_cart import launch_key, cartridge
import re
from setup_return import setup_return

model, ram = sys.argv[2:4]
switch = "--switch" in sys.argv
partner = []
ext = {"1571": "d71", "1581": "d81"}.get(model, "d64")
work = Path(f"build/shadow-{model}-{ram}")
if switch:
    work = work.with_name(work.name+"-switch")
work.mkdir(exist_ok=True)
if switch:
    other = work/"other.d64"
    other.write_bytes(Path("build/GEOS.D64").read_bytes())
    partner = ["+trapdevice9", "-drive9type", "1541" if model == "1551" else "1551",
               "-drive9truedrive", "-9", other.resolve()]
image = bytearray(Path("build/GEOS."+ext.upper()).read_bytes())
for n in (1, 2):
    image[2] = n
    (work/f"{n}.{ext}").write_bytes(image)


def labels(path):
    return {name.lstrip("."): int(value, 16) for _, value, name in
            (line.split() for line in path.read_text().splitlines())}


defines = ["-D", "SWITCH=40" if model == "1581" else "SWITCH=18"] if switch else []
run(["ca65", *defines, "src/tests/shadow-test.s", "-o", work/"test.o"], check=True)
run(["ld65", "-C", "src/tests/iec-test.cfg", work/"test.o", "-o", work/"test.bin",
     "-Ln", work/"test.lbl"], check=True)
symbols = labels(work/"test.lbl")
commands = ["break $d90a", "g", "delete", launch_key(), setup_return("S"),
            "break $c2f6", "g", "delete"]
trace = work/"pages.trace"
trace.write_text("")
if ext == "d64" and not switch:
    # The boot D64 has two pages of icons. Trace lookup and fill requests
    # until the real DeskTop keyboard handler returns to the monitor stub.
    for key in "2121":
        commands += ["trace exec $cf6c", "trace store $ff3e", f"> $8504 ${ord(key):02x}",
                     "> $0700 $20 $74 $52", "break $0703", "g $0700", "delete"]
commands += [f'bload "{work}/test.bin" 0 $2000']
commands += [f'bsave "{work}/mode.bin" 0 $fb55 $fb55']
if switch:
    commands += ["trace exec $cf6c"]
for stage in ("first", "second", "done"):
    (work/f"{stage}.bin").unlink(missing_ok=True)
    if stage == "done":
        commands += ["trace exec $cf6c"]
    commands += [f"break ${symbols[stage]:04x}", "g $2000" if stage == "first" else "g",
                 "delete", f'bsave "{work}/{stage}.bin" 0 $5000 $53ff']
    if stage == "first":
        commands += [f'attach "{work}/2.{ext}" 8']
if ram == "1024":
    run(["ca65", "src/tests/cache-full-test.s", "-o", work/"full.o"], check=True)
    run(["ld65", "-C", "src/tests/iec-test.cfg", work/"full.o", "-o", work/"full.bin",
         "-Ln", work/"full.lbl"], check=True)
    done = labels(work/"full.lbl")["done"]
    (work/"passes.bin").unlink(missing_ok=True)
    commands += [f'bload "{work}/full.bin" 0 $2000', f"break ${done:04x}", "g $2000",
                 f'bsave "{work}/passes.bin" 0 $5200 $5200']
monitor = work/"media.mon"
monitor.write_text("\n".join(commands+["quit", ""]))
with (work/"vice.log").open("w") as log:
    run([sys.argv[1], "-default", "-directory", Path("build/emulation/vice/data").resolve(), "-console",
         "+sound", "-warp", *cartridge, "-ramsize", ram,
         "-memoryexphack", "3" if ram == "1024" else "2", "+trapdevice8", "-drive8type", model,
         "-drive8truedrive", *partner, "-8", (work/f"1.{ext}").resolve(), "-initbreak", "reset",
         "-monlogname", trace.resolve(), "-monlog", "-moncommands", monitor.resolve(), "-limitcycles", "440000000"],
        stdout=log, stderr=STDOUT, check=True, timeout=100)
if ext == "d64" and not switch:
    pages = trace.read_text().lower().split(".c:0703 ")[:-1]
    assert len(pages) == 4
    for i, page in enumerate(pages):
        calls = re.findall(r"\.c:cf6c .*? a:(..)", page)
        assert calls.count("90") >= 2, calls
        assert "store ff3e)" not in page, "ROM enabled during page navigation"
        assert calls[:2] == ["90", "a0"], calls  # OpenDisk verifies 18/0
        assert calls.count("a0") == (9 if i == 0 else 1), calls
        print(model, "page", "2121"[i], "lookups", calls.count("90"), "header check + fills", calls.count("a0")-1)
calls = re.findall(r"\.c:cf6c .*? a:(..)", trace.read_text().lower())
assert calls.count("98") == 1, calls
if switch:
    assert calls.count("80") == 1, calls   # only the synthetic reset
assert (work/"mode.bin").read_bytes() == bytes([1])
for n, stage in enumerate(("first", "second", "done"), 1):
    result = (work/f"{stage}.bin").read_bytes()
    image[2] = n
    assert result[512:514] == bytes(2), (stage, result[512:529])
    if switch:
        assert result[519:523] == bytes(4), (stage, result[512:529])
        assert result[523:527] == bytes([0, 0, 1, 0]), (stage, result[512:529])
    assert result[516:518] == bytes([int(switch and stage == "first"), 1]), (stage, result[512:529])
    assert result[:512] == image[:256]*2, (stage, result[2], result[258])
if ram == "1024":
    assert (work/"passes.bin").read_bytes() == bytes([2])
    print("Hannes 1 MiB, 3200 distinct 256-byte patterns through the GEOS ROM bridge OK")
assert result[527:529] == bytes([0, 1]), ("neighbor missed", result[512:529])
assert result[768:] == image[256:512]
assert result[514:516] == bytes(2) and result[518] == 0
assert (work/f"2.{ext}").read_bytes() == image
print(model, ram, "A/B/A retention and inactive" if switch else "active", "same-ID replacement, write, neighbor hit, verify and refill OK")
