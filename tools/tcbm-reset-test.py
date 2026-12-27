"""Boot the standalone TCBM2SD disk and follow RAM RESET without GEOS BOOT."""
from pathlib import Path
from shutil import copyfile
from subprocess import run
from tempfile import TemporaryDirectory
import sys
import time

sys.path.insert(0, str(Path("build/emulation/pi1551/tools").resolve()))
from vice_session import Session, read_symbols

geos = Path("reference/tests")
work = Path("build/tcbm-reset").resolve()
work.mkdir(parents=True, exist_ok=True)
data = Path("build/emulation/vice/data").resolve()
vice = Path("build/emulation/pi1551/build/vice-browser/xplus4").resolve()
original = Path("reference/plus4/geoskernal.bf40-fcff.prg").read_bytes()
high = (geos/"warmreset.prg").read_bytes()
assert original[0xf9a:0xf9d] == bytes.fromhex("20 32 c3")
assert high == original[:0xf9a] + bytes.fromhex("4c 2c c2") + bytes(159) + original[0x103c:]

# Stop the existing mount fixture immediately after CLOSE, before its ReadFile test.
run(["acme", "-f", "cbm", "-l", work/"labels", "-o", work/"mount.prg",
     "src/tests/read-test.asm"], check=True)
labels = read_symbols(work/"labels")


def reach(start, target):
    hit = session.run_until(start, [target, 0xcf49], 90)
    session.command("delete")
    assert hit == target, "Legacy GEOS BOOT prompt reached"
    print(f"Reached ${target:04X}", flush=True)


with TemporaryDirectory() as card:
    disk = Path(card)/"TEST.D64"
    copyfile(geos/"geostcbm.d64", disk)
    # This browser backend serves KERNAL LOAD from the card directory.
    # Its U0 sector reads use the mounted image. Keep the two paths explicit.
    run(["c1541", disk, "-read", "geos", Path(card)/"GEOS",
         "-delete", "geos boot"], check=True)
    listing = run(["c1541", disk, "-list"], capture_output=True, check=True).stdout
    assert b"geos boot" not in listing.lower() and b'"geos"' in listing.lower()
    session = Session(vice, data, data/"DRIVES/dos1551-318008-01.bin", work,
                      env={"PI1551_TEST_ROOT": card})
    try:
        time.sleep(1)
        session.command("r")
        session.command(f'load "{work}/mount.prg" 0')
        reach(0x2000, labels["mounted"])
        print(session.load_boot("GEOS", (geos/"geos.prg").read_bytes(), seconds=90))
        reach(0x100d, 0x0900)
        assert session.memory(0xbf40, 0x3dc0, "high.bin") == high[2:]
        reach(None, 0x51a8)
        header = session.memory(0x8140, 29, "desktop.bin")
        assert header[11:] == b"\xa8\x51DeskTop P/4 V2.1"
        reach(None, 0xc2f6)
        assert session.memory(0xfffc, 2, "reset.bin") == bytes.fromhex("c1 ce")
        session.command("fill $8140 $815c $00")
        assert session.memory(0x8140, 29, "cleared.bin") == bytes(29)
        # Execute JMP ($FFFC) in the current mapping. A CPU reset may enable ROM.
        session.command("> $0903 $6c $fc $ff")
        reach(0x0903, 0xcec1)
        reach(None, 0xc22c)
        reach(None, 0x51a8)
        assert session.memory(0x8140, 29, "warm.bin") == header
        reach(None, 0xc2f6)
        print("RAM RESET reloaded DeskTop without GEOS BOOT")
    finally:
        session.close()
