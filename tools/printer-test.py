"""Check automatic and explicit printer selection in headless xplus4."""
from pathlib import Path
from subprocess import run, STDOUT
import sys

from vice_cart import launch_key, cartridge, variant
from setup_return import setup_return


def exercise(model, keys, ram=256):
    ext = "D64" if model == 1541 else f"D{model%100}"
    work = Path("build")/f"printer-{ext}-{ram}-{keys or 'off'}-{variant or 'cart'}"
    work.mkdir(exist_ok=True)
    disk = work/f"test.{ext}"
    disk.write_bytes(Path(f"build/GEOS.{ext}").read_bytes())
    commands = ["break $d90a", "g", "delete", "> $ae 08", launch_key(), setup_return(keys),
                "break $3510", "g", "delete", "break $c2f6", "g", "delete"]

    def dump(name):
        path = (work/name).resolve()
        path.unlink(missing_ok=True)
        commands.extend(["bank ram", f'bsave "{path}" 0 $7900 $84ff', "bank default"])
        return path

    # Exercise the same GetFile convention as GeoWrite and GeoPaint.
    # A hit must return before the original disk loader at $D419.
    fetch = ["> $0700 a9 65 85 0e a9 84 85 0f a9 00 85 02 20 08 c2 8e 00 80",
             "break $0712", "g $0700", "delete"]
    if ram > 64:
        commands += ["break $d419", *fetch]
    before = dump("auto")
    commands += ['> $0700 a9 40 85 0e a9 07 85 0f a9 00 85 02 20 08 c2',
                 '> $0740 53 45 4c 45 43 54 20 50 52 49 4e 54 45 52 00',
                 "break $5c4a", "g $0700", "delete",
                 # Select the second name returned by FindFTypes.
                 "> $0700 a9 01 48 4c bb 5c", "break $5d05", "g $0700", "delete"]
    selected = dump("selected")
    commands += ["break $070f", "g $c23e", "delete"]
    if ram > 64:
        commands += ["detach 8", "break $d419"]
    commands += ["fill $7900 $7fff aa", "fill $8100 $81ff bb", *fetch]
    loaded = dump("restored")
    mon = work/"test.mon"
    mon.write_text("\n".join(commands+["quit", ""]))
    trace = work/"trace"
    trace.write_text("")
    with (work/"vice.log").open("w") as log:
        run([sys.argv[1], "-default", "-directory", Path("build/emulation/vice/data").resolve(),
             "-console", "+sound", "-warp", *cartridge, "-ramsize", str(ram), "-memoryexphack", {64: "0", 256: "2", 1024: "3"}[ram],
             "+trapdevice8", "-drive8type", str(model), "-drive8truedrive", "-8", disk.resolve(),
             "-drive9type", "0", "-initbreak", "reset", "-moncommands", mon.resolve(),
             "-monlogname", trace.resolve(), "-monlog", "-limitcycles", "260000000"],
            stdout=log, stderr=STDOUT, check=True, timeout=100)
    a, b, c = (path.read_bytes() for path in (before, selected, loaded))
    first, second = ((b"MPS-803 SD", b"MPS-803 DD") if model == 1541 else
                     (b"Paint OVERLAY", b"NL-10 OPT (GC)"))
    volume = b"GEOS 3.53" if model == 1541 else f"GEOS{model}".encode()
    assert a[0xb65:].startswith(first+b"\0")
    assert b[0xb65:].startswith(second+b"\0") and c[0xb65:].startswith(second+b"\0")
    assert a[0xb76:].startswith(volume+b"\0") and b[0xb76:].startswith(volume+b"\0")
    assert c[0x700] == 0 and c[1600:1792] == bytes([0xaa])*192
    if ram > 64:
        assert trace.read_text().lower().count(".c:0712 ") == 2
        assert b[0x800:0x900] == c[0x800:0x900]
        assert a[:100] != b[:100] and b[:1600] == c[:1600]
    else:
        assert c[:3] == bytes.fromhex("60 ea ea")
    print(model, ram, keys or "cache off", second.decode(), volume.decode(), "OK")


exercise(1581, "S")
if not variant:
    exercise(1571, "")
    exercise(1541, "R")
    exercise(1581, "SRRR", 1024)
    exercise(1581, "", 64)
