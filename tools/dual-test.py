"""Boot GEOS from #8, change media and read the same T/S on #8, #9, #8."""
from pathlib import Path
from subprocess import run, STDOUT
from tempfile import TemporaryDirectory
import os

work = Path("build/dual").resolve()
data = Path("/usr/local/share/vice")
run(["acme", "-f", "cbm", "-l", work/"labels", "-o", work/"test.prg",
     "src/dual-test.asm"], check=True)
done = next(line.split()[2] for line in (work/"labels").read_text().splitlines()
            if line.split()[0] == "done")
result = work/"result.bin"
result.unlink(missing_ok=True)
monitor = work/"dual.mon"
monitor.write_text(f"""break $d90a
g
delete
> $055d $08 $12
break $c2f6
g
delete
bank ram
load "{work}/test.prg" 0
fill $5000 $52ff $ff
bank default
break {done}
g $2000
bank ram
bsave "{result}" 0 $5000 $52ff
quit
""")
with TemporaryDirectory() as card:
    image = bytearray(Path("build/GEOS.D64").read_bytes())
    (Path(card)/"GEOS.D64").write_bytes(image)
    expected = {}
    for name, seed in [("A", 19), ("B", 43)]:
        expected[name] = bytes((i * 13 + seed) & 255 for i in range(254))
        image[:256] = bytes([0, 255]) + expected[name]
        (Path(card)/f"{name}.D64").write_bytes(image)
    env = dict(os.environ, PI1551_TEST_ROOT=card, P1551_DEVICE_NUMBER="8")
    env.pop("PI1551_TEST_DYNAMIC_DEVICE", None)
    with (work/"vice.log").open("w") as log:
        run([work/"xplus4", "-default", "-directory", data, "-console", "+sound", "-warp",
             "+trapdevice8", "-drive8type", "1551", "-drive8truedrive", "-drive8ram8000",
             "+trapdevice9", "-drive9type", "1551", "-drive9truedrive", "-drive9ram8000",
             "-dos1551", data/"DRIVES/dos1551-318008-01.bin", "-c1", Path("build/geos.bin").resolve(),
             "-initbreak", "reset", "-moncommands", monitor, "-limitcycles", "25000000"],
            env=env, stdout=log, stderr=STDOUT, check=True, timeout=180)
raw = result.read_bytes()
for i, name in enumerate("ABA"):
    page = raw[i*256:(i+1)*256]
    assert page[254:] == bytes(2), (name, page[254:])
    assert page[:254] == expected[name], (name, page[:10])
print("VICE C1 DeskTop -> CD:A.D64 / CD:B.D64 -> ReadFile A/B/A T1 S0 OK")
