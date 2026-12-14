"""Run GEOS ReadFile in xplus4 against the Pi1551 TCBM2SD implementation."""
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
import sys
import time

sys.path.insert(0, str(Path("../Pi1551/Pi1541/tools").resolve()))
from vice_session import Session, read_symbols

exe = Path(sys.argv[1]).resolve()
geos = Path("../kicad-tcbm2sd/Nowy folder/geos/bin")
work = Path("build/vice").resolve()
work.mkdir(exist_ok=True)
run(["acme", "-f", "cbm", "-l", work/"labels", "-o", work/"test.prg",
     "src/tests/read-test.asm"], check=True)
labels = read_symbols(work/"labels")
data = Path("/usr/local/share/vice")
with TemporaryDirectory() as card:
    image = bytearray((geos/"geos_3_53-clean.d64").read_bytes())
    payload = bytes((i * 13 + 19) & 255 for i in range(254))
    image[:256] = bytes([0, 255]) + payload
    (Path(card)/"TEST.D64").write_bytes(image)
    session = Session(exe, data, data/"DRIVES/dos1551-318008-01.bin", work,
                      env={"PI1551_TEST_ROOT": card})
    try:
        time.sleep(1)
        session.command('r')
        session.command(f'load "{work}/test.prg" 0')
        session.command('bank ram')
        for path, address in [(geos/"geoskernal.bf40-fcff.prg", 0xbf40),
                              (Path("build/tcbm2sd.overlay"), 0x9000),
                              (Path("build/common.bin"), 0x96d2)]:
            raw = work / f"{address:04x}.bin"
            raw.write_bytes(path.read_bytes()[2 if path.suffix == ".prg" else 0:])
            session.command(f'bload "{raw}" 0 ${address:04x}')
        session.command('bank default')
        hit = session.run_until(0x2000, [labels["done"], labels["failed"]], 12)
        assert hit == labels["done"]
        assert session.memory(0x700, 1) == b"\x00"
        assert session.memory(0x5000, 254) == payload
        print("VICE ReadFile TCBM2SD: 254 bytes OK")
    finally:
        session.close()
