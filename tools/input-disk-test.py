"""Boot native images and run the paired DeskTop type-10 loader in xplus4."""
from pathlib import Path
from subprocess import run, STDOUT
import sys
from vice_cart import cartridge, symbols, magic
from setup_return import setup_return

labels = {name.lstrip("."): int(value, 16) for _, value, name in
          (line.split() for line in symbols.read_text().splitlines())}
names = ("JOYSTICK", "1351", "KOALAPAD", "PC JOY", "AMIGA", "SERIAL")
work = Path("build/input-disk")
work.mkdir(exist_ok=True)


def exercise(model, choice, switches):
    disk = work/f"boot.d{model%100}"
    data = bytearray(Path(f"build/GEOS.D{model%100}").read_bytes())
    if choice == 5:
        # A compatible SERIAL revision with different final padding.
        tail = Path("build/input/SERIAL.cvt").read_bytes()[508+254:]
        assert data.count(tail) == 1 and data.index(tail) % 256 == 2
        data[data.index(tail)+len(tail)-1] ^= 0x55
    disk.write_bytes(data)
    commands = ["break $d90a", "g", "delete", "> $ae 08", "> $055d 08 12",
                f'break ${labels["setupWait"]:04x}', "g", "delete",
                f'> ${labels["inputChoice"]:04x} {choice:02x}', setup_return(),
                "break $c2f6", "g", "delete"]
    checks = []
    for i, index in enumerate([choice]+switches):
        if i:
            # Inject the filename returned by the dialog. Stop at refreshDrive.
            filename = (names[index].encode()+b"\0").hex(" ")
            commands += [f"> $88cb {filename}", "break $3b4b", "g $3b6c", "delete"]
        path = work/f"{model}-{i}.bin"
        path.unlink(missing_ok=True)
        checks.append((path, index))
        commands += ["bank ram", f'bsave "{path}" 0 $fb80 $ffff', "bank default"]
    monitor = work/f"{model}.mon"
    monitor.write_text("\n".join(commands+["quit", ""]))
    with (work/f"{model}.log").open("w") as log:
        run([sys.argv[1], "-default", "-directory", Path("build/emulation/vice/data").resolve(), "-console",
             "+sound", "-warp", *cartridge, "+trapdevice8", "+trapdevice9",
             "-drive8type", str(model), "-drive8truedrive", "-8", disk.resolve(), "-drive9type", "0",
             "-initbreak", "reset", "-moncommands", monitor.resolve(), "-limitcycles", "200000000"],
            stdout=log, stderr=STDOUT, check=True, timeout=120)
    for path, index in checks:
        image = path.read_bytes()
        code = Path(f"build/input/{names[index]}.cvt").read_bytes()[508:]
        if choice == index == 5 and not magic:
            code = code[:-1]+bytes([code[-1] ^ 0x55])
        assert image[:9] == code[:9] and image[24:len(code)] == code[24:], (path, image[:10])
        assert (image[-2:] == b"\xe2\xf7") == (index != 5), (path, image[-2:])
        print(model, names[index], "DeskTop" if path != checks[0][0] else "startup", "OK")


exercise(1581, 4, [1, 2, 3, 5, 0])
exercise(1571, 5, [4])
