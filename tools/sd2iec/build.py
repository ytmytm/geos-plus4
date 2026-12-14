"""Build the SD2IEC peer locally from an unpacked upstream source archive."""
from pathlib import Path
from subprocess import run
import sys

here = Path(__file__).resolve().parent
src = Path(sys.argv[1]).resolve() / "src"
work = Path("build/sd2iec")
work.mkdir(exist_ok=True)
dos = (src/"doscmd.c").read_text()
geos = (src/"fl-geos.c").read_text()


def section(text, first, end):
    start = text.index(first)
    return text[start:text.index(end, start)]


(work/"handlers.inc").write_text("\n".join([
    section(dos, "static void parse_getpartition(", "\n}") + "\n}",
    section(dos, "/* ---- Fastloader tables", "/* ---- Minimal drive"),
    section(dos, "static void run_loader(", "\n}") + "\n}",
    section(dos, "static void handle_memexec(", "/* --- M-R"),
    section(dos, "static void handle_memwrite(", "/* --- M subparser"),
    section((src/"timer.h").read_text(), "#define KEY_NEXT", "/// Logical keys"),
    section((src/"fastloader.c").read_text(), "uint8_t check_keys(void) {", "\n}") + "\n}",
    section(geos, "static void geos_receive_datablock", "/* Stage 1 only"),
]))
run(["avr-gcc", "-Os", "-mmcu=atmega1284p", "-DF_CPU=8000000UL",
     "-I", here, "-I", src, "-I", work, here/"peer.c", src/"avr/fastloader-ll.S",
     "-Wl,--section-start=.mailbox=0x800800", "-o", work/"peer.elf"], check=True)
run(["avr-objcopy", "-O", "binary", "-j", ".text", "-j", ".data",
     work/"peer.elf", work/"peer.bin"], check=True)
run(["cc", "-O2", "-fPIC", "-shared", here/"bus.c", "-lsimavr",
     "-o", work/"bus.so"], check=True)
