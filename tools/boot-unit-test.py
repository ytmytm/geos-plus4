"""Check the Plus/4 BASIC LOAD to SYS handoff with one virtual disk at a time."""
from pathlib import Path
from subprocess import run, STDOUT
from tempfile import TemporaryDirectory

work = Path("build/boot-unit")
work.mkdir(parents=True, exist_ok=True)
payload = bytes.fromhex("4c 00 12") + b"GEOS"  # JMP $1200 and a load marker.
with TemporaryDirectory(dir=work) as tmp:
    folder = Path(tmp)
    (folder/"marker.prg").write_bytes(b"\x00\x12" + payload)
    run(["c1541", "-format", "test,01", "d64", "probe.d64",
         "-write", "marker.prg", "unit"], cwd=folder, check=True)
    (folder/"unit.mon").write_text(
        'break $1200\ng\nbsave "fa" 0 $00ae $00ae\nbsave "payload" 0 $1200 $1206\nquit\n')
    for unit in range(8, 12):
        with (work/f"unit{unit}.log").open("w") as log:
            run([Path("build/emulation/gtk3/src/xplus4").resolve(), "-default", "-directory", Path("build/emulation/vice/data").resolve(),
                 "-console", "+sound", "-warp", "+drive8truedrive", "-drive8type", "0",
                 f"+drive{unit}truedrive", f"-virtualdev{unit}", f"-{unit}", "probe.d64",
                 "-keybuf", f'load"unit",{unit},1\\nsys4608\\n', "-initbreak", "reset",
                 "-moncommands", "unit.mon", "-limitcycles", "6000000"],
                cwd=folder, stdout=log, stderr=STDOUT, check=True, timeout=30)
        assert (folder/"payload").read_bytes() == payload
        assert (folder/"fa").read_bytes() == bytes([unit])
        print(f"LOAD from #{unit} -> SYS4608 with FA={unit} ({'ABCD'[unit-8]}) OK")
        (folder/"payload").unlink()
        (folder/"fa").unlink()
