"""Boot the standard cartridge with privately supplied IEC drive ROMs."""
from hashlib import sha256
from pathlib import Path
import re
from subprocess import run, STDOUT
import sys

from setup_return import setup_return

vice, directory = sys.argv[1:]
work = Path("build/jiffy-test")
work.mkdir(exist_ok=True)
rom = Path("build/geos.bin")
lo, hi = work/"lo.bin", work/"hi.bin"
lo.write_bytes(rom.read_bytes()[:16384])
hi.write_bytes(rom.read_bytes()[16384:])
app = work/"GeoWrite.cvt"
app.unlink(missing_ok=True)
run(["c1541", "build/GEOS.D64", "-geosread", "GeoWrite", app], check=True)

for model, ext, profile in [(1541, "D64", 1), (1571, "D71", 9), (1581, "D81", 10)]:
    firmware = Path(directory)/f"{model}.bin"
    if not firmware.is_file():
        raise SystemExit(f"Supply your own JiffyDOS drive ROM at {firmware}")
    firmware = firmware.resolve()
    print(model, sha256(firmware.read_bytes()).hexdigest(), flush=True)
    disk = work/f"boot.{ext}"
    disk.write_bytes(Path(f"build/GEOS.{ext}").read_bytes())
    if model != 1541:
        run(["c1541", disk, "-geoswrite", app], check=True)
    payload = Path(f"build/drive{model}.bin").read_bytes()
    for slot, offset, cart in [("C0", 0, ["-functionlo", lo, "-functionhi", hi]),
                               ("C1", 18, ["-c1", rom]), ("C2", 24, ["-c2", rom])]:
        path = work/f"{model}-{slot}"
        path.mkdir(exist_ok=True)
        for name in ("banner", "drive", "profile", "trace"):
            (path/name).unlink(missing_ok=True)
        # Capture the first channel 15 reply, before 1571 mode selection.
        commands = ["break $d90a", "g", "delete", f"> $055d 08 {offset:02x}",
                    "break $ffc3", "g", "delete", f'bsave "{path}/banner" 0 $0800 $083f',
                    setup_return(), "break $100d", "g", "delete",
                    f'bsave "{path}/drive" 0 8:$0300 8:${0x2ff+len(payload):04x}',
                    "break $c2f6", "g", "delete", "bank ram",
                    f'bsave "{path}/profile" 0 $cedb $cee0', "bank default",
                    # Run GetFile for GeoWrite, then EnterDeskTop at the first dialog.
                    "> $0700 a9 40 85 0e a9 07 85 0f a9 00 85 02 20 08 c2",
                    "> $0740 47 65 6f 57 72 69 74 65 00",
                    "break $2b31", "g $0700", "delete", "break $c256", "g", "delete",
                    "break $51a8", "g $c22c", "delete", "break $c2f6", "g", "delete",
                    "break $d90a", "g $5555", "quit"]
        monitor = path/"boot.mon"
        monitor.write_text("\n".join(commands+[""]))
        with (path/"vice.log").open("w") as log:
            run([vice, "-default", "-directory", Path("build/emulation/vice/data").resolve(),
                 "-console", "+sound", "-warp", "-pal", "-ramsize", "64", *cart,
                 f"-dos{model}", firmware, "+trapdevice8", "-drive8type", str(model),
                 "-drive8truedrive", "-attach8ro", "-8", disk.resolve(), "-drive9type", "0",
                 "-initbreak", "reset", "-moncommands", monitor.resolve(),
                 "-monlogname", (path/"trace").resolve(), "-monlog", "-limitcycles", "320000000"],
                stdout=log, stderr=STDOUT, check=True, timeout=100)
        banner = (path/"banner").read_bytes().split(b"\0")[0]
        assert b"JIFFYDOS" in banner and str(model).encode() in banner, banner
        assert (path/"drive").read_bytes() == payload, path
        selector = {"C0": 5, "C1": 10, "C2": 15}[slot]
        assert (path/"profile").read_bytes() == bytes([selector, profile, 0, 0, 0, profile]), path
        trace = (path/"trace").read_text().lower()
        assert re.search(r"\.c:c2f6 .*\.c:2b31 .*\.c:c256 .*\.c:51a8 .*\.c:c2f6 .*\.c:d90a ", trace, re.S), path
        print(slot, banner.decode(), "upload, DeskTop, GeoWrite, EnterDeskTop and BASIC OK", flush=True)
