"""Drive DeskTop with decoded mouse coordinates and button edges in VICE."""


def pointer_steps(work, steps):
    commands = ["break $c2f6", "g", "delete", "> $fb86 $60", "> $fb83 $60"]
    for name, x, y in steps:
        (work/f"{name}.bin").unlink(missing_ok=True)
        for button in (0, 128):
            commands += [f"> $0039 $20 ${x%256:02x} ${x//256:02x} ${y:02x}",
                         f"> $8505 ${button:02x}", "break $c2f6", "g", "delete",
                         "break $c2f6", "ignore 1 130", "g", "delete"]
        commands += [f'screenshot "{work}/{name}.png" 2', f'bsave "{work}/{name}.bin" 0 $0070 $0072']
    return commands
