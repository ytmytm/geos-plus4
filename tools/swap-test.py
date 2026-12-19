"""Exercise the three-icon DeskTop with two true drives and a Hannes disk."""
from pathlib import Path
from vice_cart import launch_key
from subprocess import run, STDOUT
import sys
from setup_return import setup_return

work = Path("build/swap")
work.mkdir(exist_ok=True)
flags = ["-drive10type", "0", "-drive11type", "0", "+trapdevice10", "+trapdevice11"]
for number, kind in enumerate(("1541", "1551"), 8):
    image = bytearray(Path("build/GEOS.D64").read_bytes())
    image[357*256+0x90] = ord("A")+number-8
    disk = work/f"{number}.d64"
    disk.write_bytes(image)
    flags.extend([f"+trapdevice{number}", f"-drive{number}type", kind,
                  f"-drive{number}truedrive", f"-{number}", disk.resolve()])

commands = ["break $d90a", "g", "delete", launch_key(), setup_return("R")]
actions = ["boot", "keyC", "keyA", "dropA", "keyB", "dropB", "keyA", "keyB", "keyA"]
for i, action in enumerate(actions):
    for suffix in ("bin", "iec"):
        (work/f"{i}.{suffix}").unlink(missing_ok=True)
    if action == "boot":
        commands += ["break $c2f6", "g", f'screenshot "{work}/desktop.png" 2']
    elif action.startswith("key"):
        commands += [f"> $8504 ${ord(action[-1])+128:02x}", "> $0700 $20 $74 $52",
                     "break $0703", "g $0700"]
    else:
        # Start dragging C, supply the destination icon and dispatch the drop.
        icon = 0x14 if action == "dropA" else 0x15
        commands += [f"> $0700 $20 $06 $38 $a9 ${icon:02x} $85 $02 $20 $94 $37",
                     "break $070a", "g $0700"]
    commands += ["delete", "bank ram", f'bsave "{work}/{i}.bin" 0 $0200 $cf7a',
                 "bank default", f'bsave "{work}/{i}.iec" 0 8:$0077 8:$0078']
monitor = work/"swap.mon"
monitor.write_text("\n".join(commands+["quit", ""]))
with (work/"vice.log").open("w") as log:
    run([sys.argv[1], "-default", "-directory", Path("build/emulation/vice/data").resolve(), "-console",
         "+sound", "-warp", "-c1", "build/geos.bin", "-ramsize", "256",
         "-memoryexphack", "2", *flags, "-initbreak", "reset", "-moncommands",
         monitor.resolve(), "-limitcycles", "520000000"],
        stdout=log, stderr=STDOUT, check=True, timeout=160)

kernel = Path("build/high.prg").read_bytes()[2:2+0xc09d-0xbf40]
order = list("ABR")
profiles = {"A": 1, "B": 2, "R": 4}
for i, action in enumerate(actions):
    if action[-1] in "AB":
        target = "AB".index(action[-1])
        if "B" in (order[target], order[2]):
            profiles["B"] = 6  # fixed TPI B, even after returning to B
        order[target], order[2] = order[2], order[target]
    ram = bytes(512)+(work/f"{i}.bin").read_bytes()
    assert ram[0x212:0x248:18] == "".join(order).encode(), action
    assert ram[0x4d8:0x4e0] == bytes.fromhex("7d28236803150638"), action
    assert ram[0x24c] == 0, action
    assert ram[0x848e:0x8492] == bytes([0x81 if k == "R" else 1 for k in order]+[0]), action
    assert ram[0xcedc:0xcee0] == bytes([profiles[k] for k in order]+[0]), action
    assert ram[0xbf40:0xc09d] == kernel, action
    unit = 8+order.index("A")
    assert (work/f"{i}.iec").read_bytes() == bytes([0x20+unit, 0x40+unit]), action
print("DeskTop A/B/C, key C ignored, key and drop swaps, 1541 LISTEN/TALK and fixed TPI B OK")
