"""Private xplus4 with a simulated SD2IEC on the Plus/4 CPU port."""
from pathlib import Path
from subprocess import run, STDOUT
import sys

here = Path(__file__).resolve().parent
work = Path("build/sd2iec").resolve()
build = Path(sys.argv[1]).resolve()/"src"
source = build.parent.parent/"vice/src/plus4/plus4mem.c"
text = source.read_text()
write = "    if (plus4_hackjunk_6510) {"
read = "    input = ((*iecbus_callback_read)(maincpu_clk) & 0xc0);"
assert read in text and write in text
(work/"plus4mem.c").write_text(text.replace(write, """    extern void sd_write(uint64_t, int);
    sd_write(maincpu_clk, pport.data_out);
"""+write,1).replace(read,read+"""
    extern int sd_read(uint64_t, int);
    input = sd_read(maincpu_clk, input);""",1))


def make(directory, command):
    recipe = f"include {directory}/Makefile\n.PHONY: sd-test\nsd-test:\n\t{command}\n"
    run(["make","-f","-","sd-test"],cwd=directory,input=recipe,text=True,check=True)


make(build/"plus4",f'$(COMPILE) -c "{work}/plus4mem.c" -o "{work}/plus4mem.o"')
run(["cc","-O2","-c",here/"vice.c","-o",work/"vice.o"],check=True)
make(build,f'$(CCLD) $(AM_CFLAGS) $(CFLAGS) $(xplus4_LDFLAGS) $(LDFLAGS) $(xplus4_OBJECTS) "{work}/plus4mem.o" "{work}/vice.o" -Wl,--wrap=vdrive_command_execute,--wrap=cbmdos_errortext $(xplus4_LDADD) $(LIBS) -lsimavr -o "{work}/xplus4"')

# Reuse the IEC fixture to force write, verify, deliberate mismatch,
# ExitTurbo, re-entry, readback and ToBASIC on a disposable disk.
image = Path("build/GEOS.D64").read_bytes()
disk = work/"scratch.d64"
disk.write_bytes(image)
pattern = bytes((47*i+53)&255 for i in range(256))
(work/"pattern.bin").write_bytes(pattern)
run(["ca65","-D","UNIT=8","src/tests/iec-test.s","-o",work/"transfer.o"],check=True)
run(["ld65","-C","src/tests/iec-test.cfg",work/"transfer.o","-o",work/"transfer.bin"],check=True)
commands = ["break $d90a", "g", "delete", "> $055d $08 $12"]


def stop(pc, name, first, last, go="g"):
    dest = work/(name+".bin")
    dest.unlink(missing_ok=True)
    commands.extend([f"break ${pc:04x}", go, "delete", "bank ram",
                     f'bsave "{dest}" 0 ${first:04x} ${last:04x}', "bank default"])


stop(0x09a9,"open",0x8200,0x8495)
stop(0x51a8,"desktop",0x8140,0x815c)
stop(0xc2f6,"loop",0xcedc,0xcee0)
stop(0x51a8,"reload",0x8140,0x815c,"g $c22c")
commands.extend(["bank ram",f'bload "{work}/transfer.bin" 0 $2000',
                 f'bload "{work}/pattern.bin" 0 $5000',"bank default"])
stop(0xfff6,"result",0x5100,0x5207,"g $2000")
stop(0xd90a,"basic",0x8492,0x8495)
monitor = work/"boot.mon"
monitor.write_text("\n".join(commands+["quit",""]))
with (work/"vice.log").open("w") as log:
    run([work/"xplus4", "-default","-directory","/usr/local/share/vice",
         "-console","+sound","-warp","-c1","build/geos.bin","-trapdevice8",
         "+drive8truedrive","-drive8type","1541","-8",disk,
         "-initbreak","reset","-moncommands",monitor,"-limitcycles","95000000"],
        stdout=log,stderr=STDOUT,check=True,timeout=140)
opened = (work/"open.bin").read_bytes()
assert opened[:256] == image[357*256:358*256]
assert opened[0x289] == 8 and opened[0x292] == 0xc0
header = (work/"desktop.bin").read_bytes()
assert header[11:] == b"\xa8\x51DeskTop P/4 V2.0", header
assert (work/"loop.bin").read_bytes() == bytes([13,0,0,0,13])
assert (work/"reload.bin").read_bytes() == header
result = (work/"result.bin").read_bytes()
assert result[256:] == bytes.fromhex("00 00 25 5a 80 00 c0 00"), result[256:]
assert result[:256] == pattern
assert (work/"basic.bin").read_bytes()[0] == 0x80
assert disk.read_bytes() == image
print("SD2IEC AVR + xplus4 PAL C1, DeskTop, reload, write, verify, M-E restart, readback and BASIC OK")
