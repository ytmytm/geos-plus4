"""Private xplus4 with a simulated SD2IEC on the Plus/4 CPU port."""
from pathlib import Path
from subprocess import run, STDOUT
import sys
import os
import re
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from setup_return import setup_return
from vice_cart import launch_key, cartridge, embedded

here = Path(__file__).resolve().parent
work = Path("build/sd2iec").resolve()
build = Path(sys.argv[1]).resolve()/"src"
source = build.parent.parent/"vice/src/plus4/plus4mem.c"
text = source.read_text()
# Hannes reads KERNAL through callbacks instead of the direct trap ROM.
text = text.replace("= plus4cart_kernal_read;", "= plus4memrom_trap_read;")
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
make(build/"vdrive",f'$(CC) $(DEFS) $(DEFAULT_INCLUDES) $(INCLUDES) $(AM_CPPFLAGS) $(CPPFLAGS) -O2 -UNDEBUG -c "{here}/vice.c" -o "{work}/vice.o"')
make(build,f'$(CCLD) $(AM_CFLAGS) $(CFLAGS) $(xplus4_LDFLAGS) $(LDFLAGS) $(xplus4_OBJECTS) "{work}/plus4mem.o" "{work}/vice.o" -Wl,--wrap=vdrive_command_execute,--wrap=cbmdos_errortext $(xplus4_LDADD) $(LIBS) -lsimavr -o "{work}/xplus4"')

run(["ca65", "src/tests/sd-change.s", "-o", work/"change.o"], check=True)
run(["ld65", "-C", "src/tests/iec-test.cfg", work/"change.o", "-o", work/"change.bin"], check=True)

# Reuse the IEC fixture to force write, verify, deliberate mismatch,
# ExitTurbo, re-entry, readback and ToBASIC on a disposable disk.
def test(kind, ext, model, bam, last, cache=True):
    image = Path("build/GEOS."+ext).read_bytes()
    disk = work/("scratch."+ext.lower())
    disk.write_bytes(image)
    pattern = bytes((47*i+53)&255 for i in range(256))
    (work/"pattern.bin").write_bytes(pattern)
    run(["ca65","-D","UNIT=8","-D",f"LAST={last}","src/tests/iec-test.s","-o",work/"transfer.o"],check=True)
    run(["ld65","-C","src/tests/iec-test.cfg",work/"transfer.o","-o",work/"transfer.bin"],check=True)
    commands = ["break $d90a", "g", "delete", launch_key(), setup_return("S" if cache else "")]

    def stop(pc, name, first, last, go="g"):
        dest = work/(name+".bin")
        dest.unlink(missing_ok=True)
        commands.extend([f"break ${pc:04x}", go, "delete", "bank ram",
                         f'bsave "{dest}" 0 ${first:04x} ${last:04x}', "bank default"])

    stop(0x09a9,"open",0x8200,0x8495)
    stop(0x51a8,"desktop",0x8140,0x815c)
    stop(0xc2f6,"loop",0xcedc,0xcee0)
    trace = work/"cache.log"
    trace.write_text("")
    commands.append("trace exec $cf6c")
    stop(0x51a8,"reload",0x8140,0x815c,"g $c22c")
    if cache:
        commands.extend([f'bload "{work}/change.bin" 0 $2000', "> $0700 20 00 20"])
        stop(0x0703, "samples", 0x5300, 0x5305, "g $0700")
    commands.extend(["bank ram",f'bload "{work}/transfer.bin" 0 $2000',
                     f'bload "{work}/pattern.bin" 0 $5000',"bank default"])
    stop(0xfff6,"result",0x5100,0x5208,"g $2000")
    stop(0xd90a,"basic",0x8492,0x8495)
    monitor = work/"boot.mon"
    monitor.write_text("\n".join(commands+["quit",""]))
    with (work/"vice.log").open("w") as log:
        run([work/"xplus4", "-default","-directory",Path("build/emulation/vice/data").resolve(),
             "-console","+sound","-warp",*cartridge,"-trapdevice8",
             "+drive8truedrive","-drive8type",model,"-8",disk,
             "-monlogname",trace,"-monlog",
             *(["-ramsize","256","-memoryexphack","2"] if cache else []),
             "-initbreak","reset","-moncommands",monitor,"-limitcycles","95000000"],
            env=dict(os.environ, SD_IMAGE_TYPE=str(kind), SD_DISK=str(disk)), stdout=log,stderr=STDOUT,check=True,timeout=140)
    opened = (work/"open.bin").read_bytes()
    assert opened[:256] == image[bam*256:(bam+1)*256]
    assert opened[0x289] == 8 and opened[0x292] == 0xc0
    header = (work/"desktop.bin").read_bytes()
    assert header[11:] == b"\xa8\x51DeskTop P/4 V2.0", header
    assert (work/"loop.bin").read_bytes() == bytes([11+kind,0,0,0,11+kind])
    assert (work/"reload.bin").read_bytes() == header
    result = (work/"result.bin").read_bytes()
    assert result[256:] == bytes.fromhex("00 00 25 5a 80 00 c0 00 00"), result[256:]
    assert result[:256] == pattern
    assert (work/"basic.bin").read_bytes()[0] == 0x80
    assert disk.read_bytes() == image
    calls = re.findall(r"\.c:cf6c .*? a:(..)", trace.read_text().lower())
    if cache:
        changed = (work/"samples.bin").read_bytes()
        assert changed == bytes([image[2], image[2]^255, image[2], 1, 0, 1]), changed
        print(ext, "Next/Prev same-ID replacement, return and single-sector drop OK")
        if embedded:
            # The trace ends at DeskTop entry. No disk reads on ROM reload.
            assert not calls, calls
        else:
            assert calls.count("94")-calls.count("a0") >= 60 and calls.count("a0") == (3 if kind == 4 else 1), calls
    else:
        assert not calls, calls
    print(ext, "cache hits", calls.count("94")-calls.count("a0"), "SD2IEC AVR + xplus4 PAL C1, DeskTop, reload, write, verify, M-E restart, readback and BASIC OK")


test(2, "D64", "1541", 357, 16*256+35, False)
test(2, "D64", "1541", 357, 16*256+35)
test(3, "D71", "1571", 357, 16*256+70)
test(4, "D81", "1581", 39*40, 39*256+80)
