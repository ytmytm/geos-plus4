"""Start with a true 1541 and a requested RAM1541 on VICE Hannes 256 KiB."""
from setup_return import setup_return
from pathlib import Path
from subprocess import run, STDOUT
import sys

kind = int(sys.argv[2]) if len(sys.argv)>2 else 1
model = (1541,1571,1581)[kind-1]
last = (0x1023,0x1046,0x2750)[kind-1]
work = Path("build/ramdisk" if kind == 1 else f"build/ram{model}")
work.mkdir(exist_ok=True)
disk = work/"boot.d64"
disk.write_bytes(Path("build/GEOS.D64").read_bytes())
pattern = bytes((i*37+7) & 255 for i in range(256))
(work/"pattern.bin").write_bytes(pattern)
fixture = work/"transfer.bin"
run(["ca65", "-D", f"LAST_SECTOR={last}", "src/tests/ramdisk-test.s", "-o", work/"transfer.o"], check=True)
run(["ld65", "-C", "src/tests/iec-test.cfg", work/"transfer.o", "-o", fixture,
     "-Ln", work/"transfer.lbl"], check=True)
done = (work/"transfer.lbl").read_text().split()[1]
monitor = work/"boot.mon"
for name in ("pointer", "boot", "result", "loop", "reload", "return"):
    (work/f"{name}.bin").unlink(missing_ok=True)
labels = {name.lstrip("."): int(value, 16) for _, value, name in
          (line.split() for line in Path("build/cart.lbl").read_text().splitlines())}
# Wait for TED to display setup. Inject R and RETURN at the keyboard sample.
monitor.write_text(f"""break $d90a
g
delete
> $055d $08 $12
break ${labels["timerKey"]:04x}
ignore 1 500
g
delete
screenshot "{work}/setup.png" 2
> ${labels["inputChoice"]:04x} $01
{setup_return("S"+"R"*kind)}
break $09a9
g
delete
bank ram
bsave "{work}/pointer.bin" 0 $fb80 $fcf9
bsave "{work}/boot.bin" 0 $8489 $8495
bank default
break $c2f6
g
delete
bank ram
bsave "{work}/loop.bin" 0 $8489 $8495
bload "{fixture}" 0 $2000
bload "{work}/pattern.bin" 0 $5000
bank default
break ${done}
g $2000
delete
bsave "{work}/result.bin" 0 $5200 $54ff
break $51a8
g $c22c
delete
bsave "{work}/reload.bin" 0 $8140 $815c
break $c2f6
g
delete
bsave "{work}/return.bin" 0 $8489 $8495
quit
""")
with (work/"vice.log").open("w") as log:
    run([sys.argv[1], "-default", "-directory", "/usr/local/share/vice", "-console",
         "+sound", "-warp", "-ramsize", "256" if kind == 1 else "1024", "-memoryexphack", "2" if kind == 1 else "3",
         "-c1", "build/geos.bin", "+trapdevice8", "-drive8type", "1541",
         "-drive8truedrive", "-8", disk.resolve(), "-drive9type", "0", "+trapdevice9",
         "-initbreak", "reset", "-moncommands", monitor.resolve(), "-limitcycles", "260000000"],
        stdout=log, stderr=STDOUT, check=True, timeout=100)
pointer = (work/"pointer.bin").read_bytes()
start = labels["__INPUT_LOAD__"]-0xb00
size = labels["__INPUT_SIZE__"]
driver = Path("build/geos.bin.boot.prg").read_bytes()[2:][start:start+size]
assert pointer[:9] == driver[:9] and pointer[9] == 1 and pointer[14:size] == driver[14:]
for name in ("boot", "loop"):
    state = (work/f"{name}.bin").read_bytes()
    assert state[4:9] == bytes([2, 1, 128+kind, 0, 0]), state
result = (work/"result.bin").read_bytes()
assert result[256:266] == bytes.fromhex("00 00 00 00 25 00 00 00 00 00"), result[256:266]
assert result[:256] == pattern
bam = result[512:]
track, sector = (40, 4) if kind == 3 else (18, 2)
offset = 4 if kind == 3 else 0x90
assert bam[offset:offset+7] == f"RAM{model}".encode(), bam
assert bam[0xab:0xbd] == bytes([track, sector])+b"GEOS format V1.0"
if kind != 3:
    assert bam[:4] == bytes([18,1,65,128 if kind==2 else 0])
    for t, n in enumerate([21]*17+[19]*7+[18]*6+[17]*5, 1):
        bits = (1 << n) - 1
        if t == 18:
            bits &= ~7
        assert bam[t*4:t*4+4] == bytes([bits.bit_count()])+bits.to_bytes(3, "little"), t
assert (work/"reload.bin").read_bytes()[11:] == b"\xa8\x51DeskTop P/4 V2.0"
state = (work/"return.bin").read_bytes()
assert state[0] == 9 and state[4:9] == bytes([2, 1, 128+kind, 0, 0]), state
print(f"Hannes RAM{model} header, verify, B/A/B readback and EnterDeskTop OK")
