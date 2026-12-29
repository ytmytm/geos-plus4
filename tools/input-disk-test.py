"""Boot native images and run the paired DeskTop type-10 loader in xplus4."""
from pathlib import Path
from subprocess import run, STDOUT
import sys
from vice_cart import launch_key, cartridge, symbols, magic
from setup_return import setup_return

labels = {name.lstrip("."): int(value, 16) for _, value, name in
          (line.split() for line in symbols.read_text().splitlines())}
names = ("JOYSTICK 1+2", "1351", "KOALAPAD", "PC JOY", "AMIGA", "SERIAL", "KEYBOARD")
work = Path("build/input-disk")
work.mkdir(exist_ok=True)


def exercise(model, choice, switches):
    suffix = "D64" if model == 1541 else f"D{model%100}"
    disk = work/f"boot.{suffix}"
    data = bytearray(Path(f"build/GEOS.{suffix}").read_bytes())
    if choice == 5:
        # A compatible SERIAL revision with different final padding.
        tail = Path("build/input/SERIAL.cvt").read_bytes()[508+254:]
        assert data.count(tail) == 1 and data.index(tail) % 256 == 2
        data[data.index(tail)+len(tail)-1] ^= 0x55
    disk.write_bytes(data)
    commands = ["break $d90a", "g", "delete", "> $ae 08", launch_key(),
                f'break ${labels["setupWait"]:04x}', "g", "delete",
                f'> ${labels["inputChoice"]:04x} {choice:02x}', setup_return(),
                # DeskTop reaches $3510 only after locating Preferences.
                "break $3510", "g", "delete", "break $c2f6", "g", "delete"]
    # DeskTop reads at most 18 directory pages, even on a 1581.
    directory = work/f"{model}-directory.bin"
    directory.unlink(missing_ok=True)
    palette = work/f"{model}-pad.bin"
    palette.unlink(missing_ok=True)
    commands += ["break $c2f6", "ignore 1 120", "g", "delete",
                 f'screenshot "{work}/{model}.png" 2', "bank ram",
                 f'bsave "{directory}" 0 $6d00 $7eff',
                 f'bsave "{palette}" 0 $fb6e $fb7f', "bank default"]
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
    # Exercise the installed joystick via VICE's two digital I/O simulators.
    # Run the TED sampler twice per state, stopping just before its RTS.
    samples = []
    if checks[-1][1] == 0:
        commands += ["> $2000 78 4c 63 fc", "break $fcac"]  # SEI / JMP $FC63
        for port1, port2, button, direction in [
                (0x07, 0x1f, 0, 0),     # right and fire on port 1
                (0x0f, 0x0f, 0, 255),   # both held
                (0x1f, 0x0b, 0, 4),     # left and fire on port 2
                (0x1f, 0x1f, 128, 255),
                (0x1f, 0x07, 0, 0),
                (0x1f, 0x1f, 128, 255)]:
            path = work/f"joy-{len(samples)}.bin"
            path.unlink(missing_ok=True)
            samples.append((path, bytes([button, direction])))
            commands += [f"jpdb 0 ${port1:02x}", f"jpdb 1 ${port2:02x}",
                         "g $2000", "g $2000", f'bsave "{path}" 0 $8505 $8506']
    monitor = work/f"{model}.mon"
    monitor.write_text("\n".join(commands+["quit", ""]))
    with (work/f"{model}.log").open("w") as log:
        run([sys.argv[1], "-default", "-directory", Path("build/emulation/vice/data").resolve(), "-console",
             "+sound", "-warp", "-controlport1device", "iosim", "-controlport2device", "iosim",
             *cartridge, "+trapdevice8", "+trapdevice9",
             "-drive8type", str(model), "-drive8truedrive", "-8", disk.resolve(), "-drive9type", "0",
             "-initbreak", "reset", "-moncommands", monitor.resolve(), "-limitcycles", "200000000"],
            stdout=log, stderr=STDOUT, check=True, timeout=120)
    for path, state in samples:
        assert path.read_bytes() == state, (path, path.read_bytes(), state)
    if samples:
        print("Both TED joystick ports, movement, overlapping fire and release OK")
    # DeskTop copies the 18 pad colors from Pad Color Pref into RAM.
    assert palette.read_bytes() == bytes.fromhex("7d2721314138323536383844342432323224")
    pages = directory.read_bytes()
    visible = []
    for offset in range(0, len(pages), 256):
        page = pages[offset:offset+256]
        visible.extend(page[i+3:i+19].rstrip(b"\xa0").decode("ascii")
                       for i in range(2, 256, 32) if page[i])
        if not page[0]:
            break
    manifest = Path(f"build/GEOS.{suffix}.tsv").read_text().splitlines()[1:]
    assert visible == [line.split("\t")[2] for line in manifest], (model, visible)
    print(model, len(visible), "files in DeskTop directory OK")
    for path, index in checks:
        image = path.read_bytes()
        code = Path(f"build/input/{names[index]}.cvt").read_bytes()[508:]
        if choice == index == 5 and not magic:
            code = code[:-1]+bytes([code[-1] ^ 0x55])
        assert image[:9] == code[:9] and image[24:len(code)] == code[24:], (path, image[:10])
        assert (image[-2:] == b"\xe2\xf7") == (index != 5), (path, image[-2:])
        print(model, names[index], "DeskTop" if path != checks[0][0] else "startup", "OK")


exercise(1541, 0, [])
exercise(1541, 1, [])
exercise(1581, 4, [1, 2, 3, 5, 6, 0])
exercise(1571, 5, [4])
