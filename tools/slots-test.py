"""Exercise four active GEOS slots with anonymous disposable VICE images."""
from pathlib import Path
from subprocess import run, STDOUT
import sys

vice = sys.argv[1]
types = sys.argv[2:]
assert len(types) == 4 and types[2:] == ["1541"]*2
work = Path("build") / ("slots-" + "-".join(types))
work.mkdir(exist_ok=True)
image = bytearray(Path("build/GEOS.D64").read_bytes())
flags = []
for number, kind in enumerate(types, 8):
    disk = work / f"{number}.d64"
    image[2] = number
    disk.write_bytes(image)
    flags.extend([f"+trapdevice{number}", f"-drive{number}type", kind,
                  f"-drive{number}truedrive", f"-{number}", disk.resolve()])
fixture = work/"transfer.bin"
run(["ca65", "src/slots-test.s", "-o", work/"transfer.o"], check=True)
run(["ld65", "-C", "src/iec-test.cfg", work/"transfer.o", "-o", fixture, "-Ln", work/"transfer.lbl"], check=True)
done = (work/"transfer.lbl").read_text().split()[1]
monitor = work/"boot.mon"
for name in ("boot", "result", "loop"):
    (work/f"{name}.bin").unlink(missing_ok=True)
monitor.write_text(f"""break $d90a
g
delete
> $ae $0b
> $055d $08 $12
break $09a9
g
delete
bank ram
bsave "{work}/boot.bin" 0 $8489 $8495
bank default
break $c2f6
g
delete
bank ram
bsave "{work}/loop.bin" 0 $8489 $8495
bload "{fixture}" 0 $2000
bank default
break ${done}
g $2000
delete
bsave "{work}/result.bin" 0 $5100 $5110
quit
""")
with (work/"vice.log").open("w") as log:
    run([vice, "-default", "-directory", "/usr/local/share/vice", "-console", "+sound",
         "-warp", "-c1", "build/geos.bin", *flags, "-initbreak", "reset",
         "-moncommands", monitor.resolve(), "-limitcycles", "180000000"],
        stdout=log, stderr=STDOUT, check=True, timeout=100)
boot = (work/"boot.bin").read_bytes()
assert boot[0] == 11 and boot[4:9] == bytes([4,1,1,1,1]), boot
loop = (work/"loop.bin").read_bytes()
# DeskTop counts the visible pair. All four driveType entries must survive.
assert loop[4] == 2 and loop[5:9] == boot[5:9], loop
result = (work/"result.bin").read_bytes()
assert result[:8] == bytes([8,9,10,11,9,8,11,10]), result
print(*types, "boot D, DeskTop, SetDevice, OpenDisk and T1 S0 on A/B/C/D/B/A/D/C OK")
