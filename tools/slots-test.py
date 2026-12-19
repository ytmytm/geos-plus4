"""Exercise four active GEOS slots with anonymous disposable VICE images."""
from pathlib import Path
from subprocess import run, STDOUT
import sys
from vice_cart import launch_key, cartridge, root

vice = sys.argv[1]
types = sys.argv[2:]
assert len(types) == 4 and types[2:] == ["1541"]*2
work = Path("build") / ("slots-" + "-".join(types))
work.mkdir(exist_ok=True)
models = bytes({"1541": 1, "1551": 1, "1571": 2, "1581": 3}[t] for t in types)
flags = []
for number, kind in enumerate(types, 8):
    ext = {"1571": "D71", "1581": "D81"}.get(kind, "D64")
    image = bytearray(Path("build", "GEOS."+ext).read_bytes())
    disk = work / f"{number}.{ext}"
    image[2] = number
    image[1560*256+4 if kind == "1581" else 357*256+0x90] = ord("A")+number-8
    disk.write_bytes(image)
    flags.extend([f"+trapdevice{number}", f"-drive{number}type", kind,
                  f"-drive{number}truedrive", f"-{number}", disk.resolve()])
fixture = work/"transfer.bin"
run(["ca65", "src/tests/slots-test.s", "-o", work/"transfer.o"], check=True)
run(["ld65", "-C", "src/tests/iec-test.cfg", work/"transfer.o", "-o", fixture, "-Ln", work/"transfer.lbl"], check=True)
done = (work/"transfer.lbl").read_text().split()[1]
monitor = work/"boot.mon"
for name in ("boot", "result", "loop"):
    (work/f"{name}.bin").unlink(missing_ok=True)
keys = []
for number in (8, 10, 9, 11):
    dump = work/f"key{number}.bin"
    dump.unlink(missing_ok=True)
    names = work/f"names{number}.bin"
    names.unlink(missing_ok=True)
    keys.extend([f"> $8504 ${0xc1+number-8:02x}", "> $0700 $20 $74 $52",
                 "break $0703", "g $0700", "delete", "bank ram",
                 f'bsave "{names}" 0 $0212 $0247', f'bsave "{dump}" 0 $8489 $c09c', "bank default"])
key_commands = "\n".join(keys)
monitor.write_text(f"""break $d90a
g
delete
> $ae $0b
{launch_key()}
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
bank default
{key_commands}
bank ram
bload "{fixture}" 0 $2000
bank default
break ${done}
g $2000
delete
bsave "{work}/result.bin" 0 $5100 $5110
quit
""")
with (work/"vice.log").open("w") as log:
    run([vice, "-default", "-directory", Path("build/emulation/vice/data").resolve(), "-console", "+sound",
         "-warp", *cartridge, *flags, "-initbreak", "reset",
         "-moncommands", monitor.resolve(), "-limitcycles", "380000000"],
        stdout=log, stderr=STDOUT, check=True, timeout=100)
boot = (work/"boot.bin").read_bytes()
assert boot[0] == 11 and boot[4] == 4 and boot[5:9] == models, boot
loop = (work/"loop.bin").read_bytes()
# Boot D returns to the A/B view with C available for drag and drop.
assert loop[0] == 8 and loop[4] == 2 and loop[5:9] == boot[5:9], loop
# ABCD -> CBDA -> CDAB. Keys C and D do not hide the visible pair.
for number, selected, visible in [(8, 8, b"CBD"), (10, 8, b"CBD"),
                                  (9, 9, b"CDA"), (11, 9, b"CDA")]:
    state = (work/f"key{number}.bin").read_bytes()
    names = (work/f"names{number}.bin").read_bytes()
    assert names[::18] == visible, names
    order = b"CBDA" if selected == 8 else b"CDAB"
    assert state[0] == selected and state[4] == 2, state[:13]
    assert state[5:9] == bytes(models[c-65] for c in order), state[:13]
    assert state[0xbf40-0x8489:] == (root/"high.prg").read_bytes()[2:2+0xc09d-0xbf40]
result = (work/"result.bin").read_bytes()
assert result[:8] == bytes([10,11,8,9,11,10,9,8]), result
print(*types, "boot D, DeskTop carousel A/C/B/D, SetDevice, OpenDisk and T1 S0 on A/B/C/D/B/A/D/C OK")
