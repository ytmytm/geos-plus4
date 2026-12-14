"""Press Return in the startup menu for slow drive integration tests."""
from pathlib import Path


def setup_return():
    labels = {name.lstrip("."): int(value, 16) for _, value, name in
              (line.split() for line in Path("build/cart.lbl").read_text().splitlines())}
    # All rows first, then the Return row in the normal menu scan.
    return "\n".join(f'break ${labels[key]:04x}\ng\ndelete\nr a=$fd'
                     for key in ("timerKey", "setupKey"))
