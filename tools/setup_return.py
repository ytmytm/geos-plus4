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
        if key == "R":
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
