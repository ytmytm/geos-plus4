"""Check Help loading and the Rechner save/restore frame on disposable D64s."""
from pathlib import Path
from vice_cart import launch_key
import subprocess
import sys
from setup_return import setup_return

for keys, ram, expansion in (("S", "256", "2"), ("R", "1024", "3")):
    work = Path("build/accessory-" + ram)
    work.mkdir(exist_ok=True)
    image = Path("build/fixtures/GEOS.D64").read_bytes()
    drives = []
    for unit, model in ((8, "1541"), (9, "1551")):
        disk = work/f"{unit}.d64"
        disk.write_bytes(image)
        drives += [f"+trapdevice{unit}", f"-drive{unit}type", model,
                   f"-drive{unit}truedrive", f"-{unit}", disk.resolve()]
    trace = work/"trace"
    trace.write_text("")
    for name in ("before", "loaded", "after"):
        (work/name).unlink(missing_ok=True)
    commands = ["break $d90a", "g", "delete", "> $ae 08", launch_key(),
                setup_return(keys), "break $c2f6", "g", "delete"]
    if keys == "S":
        # Run through the keyboard shortcuts menu action to the Help entry.
        commands += ["trace store $ff3e", "trace exec $c232", "trace exec $cf6c",
                     "break $5b4c", "> $0700 20 a3 55", "g $0700", "delete"]
    # FindFile("Rechner"), r9 = dirEntryBuf, r10L = 0, LdDeskAcc.
    commands += ["> $0700 a9 40 85 0e a9 07 85 0f 20 0b c2 a9 00 85 14 85 16 a9 84 85 15 20 17 c2",
                 "> $0740 52 65 63 68 6e 65 72 00", "break $d5b4", "g $0700", "delete",
                 f'bsave "{work}/before" 0 $5200 $5dff', "trace exec $cf6c",
                 "break $d5ef", "g", f'bsave "{work}/loaded" 0 $5200 $5dff',
                 # Skip Rechner's own UI and invoke the GEOS RstrAppl vector.
                 "break $0718", "g $c23e", f'bsave "{work}/after" 0 $5200 $5dff', "quit"]
    monitor = work/"test.mon"
    monitor.write_text("\n".join(commands+[""]))
    with (work/"vice.log").open("w") as log:
        subprocess.run([sys.argv[1], "-default", "-directory", Path("build/emulation/vice/data").resolve(),
                        "-console", "+sound", "-warp", "-c1", "build/geos.bin",
                        "-ramsize", ram, "-memoryexphack", expansion, *drives,
                        "-initbreak", "reset", "-moncommands", monitor.resolve(),
                        "-monlogname", trace.resolve(), "-monlog", "-limitcycles", "190000000"],
                       stdout=log, stderr=subprocess.STDOUT, check=True, timeout=100)
    log = trace.read_text(errors="replace").lower()
    if keys == "S":
        help_trace, log = log.split(".c:c2f6 ")[1].split(".c:5b4c ")
        assert "store ff3e)" not in help_trace and ".c:c232 " not in help_trace
        assert " a:90 " in help_trace and " a:80 " not in help_trace
    calls = [line.split(" a:")[1][:2] for line in log.splitlines() if line.startswith(".c:cf6c ")]
    assert calls.count("b0") == calls.count("c0") == 1, calls
    assert (work/"before").read_bytes() == (work/"after").read_bytes() != (work/"loaded").read_bytes()
    assert (work/"8.d64").read_bytes() == image
    print(ram, "KiB, setup", keys, "Rechner restored 12 pages, boot image unchanged")
