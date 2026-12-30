"""Inject keyboard samples into the startup menu for drive integration tests."""
from vice_cart import symbols


def setup_return(keys="", *, label_file=symbols):
    labels = {name.lstrip("."): int(value, 16) for _, value, name in
              (line.split() for line in label_file.read_text().splitlines())}
    commands = []

    def press(label, value, skip=0):
        commands.append(f'break ${labels[label]:04x}')
        if skip:
            commands.append(f'ignore 1 {skip}')
        commands.extend(["g", "delete", f"r a=${value:02x}"])

    press("timerKey", 253)
    for key in keys:
        if key == "I":
            press("calInputKey", 253)
        elif key == "R":
            press("setupKey", 253, 1)
        elif key in "ABCD":
            slot = "ABCD".index(key)
            press("setupKey", 255 ^ (4, 16, 16, 4)[slot], 5-slot)
        elif key == "S":
            press("shadowKey", 223)
        else:
            raise ValueError(key)
    press("setupKey", 253)
    return "\n".join(commands)


def premount(unit, suffix="D64"):
    """Select the boot image in the Pi1551 browser from BASIC before invoking GEOS."""
    # SETNAM, SETLFS, OPEN and CLOSE on channel 15, then resume the BASIC key loop.
    name = f"CD:BOOT.{suffix}".encode()
    return f"""> $0740 {name.hex(' ')}
> $0700 a9 {len(name):02x} a2 40 a0 07 20 bd ff a9 0f a2 {unit:02x} a0 0f 20 ba ff 20 c0 ff a9 0f 20 c3 ff 4c 0a d9
break $d90a
g $0700
delete"""
