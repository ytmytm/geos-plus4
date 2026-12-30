"""Translate the extracted English DTopDesk64 MegaAssembler sources to ca65."""
from pathlib import Path
import re
from subprocess import run

root = Path("build/dtopdesk")
src = root / "source"
out = root / "ca65"
out.mkdir(exist_ok=True)


def operand(arg):
    # MegaAssembler uses #/o for bitmap bits and : for local labels.
    parts = arg.split('"')
    for i, part in enumerate(parts):
        if i % 2:
            if len(part) == 1:
                parts[i] = str(ord(part))
            else:
                parts[i] = '"' + part + '"'
        else:
            part = re.sub(r"%[#o]+", lambda m: m[0].replace("#", "1").replace("o", "0"), part)
            parts[i] = re.sub(r"(%[01]+) +([01]+)", r"\1\2", part).replace("!", " | ").replace(":", "@l")
    return re.sub(r"([<>])([^,]+)", r"\1(\2)", "".join(parts)) if len(parts) == 1 else "".join(parts)


def translate(name, main):
    yield "; " + name
    for line in (src / name).read_text().splitlines():
        # A semicolon inside quoted text belongs to the data.
        code = re.match(r'(?:[^";]|"[^"]*")*', line)[0]
        if len(code) < len(line):
            yield line[len(code):]
        code = code.strip()
        if not code:
            continue
        label = ""
        if code.startswith((".", ":")):
            fields = code.split(maxsplit=1)
            label = fields[0]
            code = fields[1] if len(fields) > 1 else ""
            if label.startswith(".") and main and name != "DTopDeskI18N.EN":
                yield ".export " + label[1:]
            label = operand(label[1:])
            if code.startswith("="):
                yield label + " " + operand(code)
                continue
            yield label + ":"
            if not code:
                continue
        op, *rest = code.split(maxsplit=1)
        arg = rest[0] if rest else ""
        if op == "t":
            inc = arg.strip('"')
            if inc == "src.DTopDesk.ext":
                yield '.include "main.inc"'
            else:
                yield from translate(inc.replace("I18N.ext", "I18N.EN"), main)
        elif op in ("if", "else", "endif"):
            yield "." + op + " " + operand(arg.replace(".p", "1"))
        elif op in ("n", "a", "f", "p", "z", "i", "c"):
            continue
        elif op == "g":
            yield f'.assert * <= {arg}, error, "overflow"'
        elif op == "e":
            yield ".res " + operand(arg) + " - *, 0"
        else:
            cmd = {"b": ".byte", "w": ".word", "s": ".res", "o": ".org"}.get(op, op)
            if arg == "BASE_ENTERDT + RAMDTOPOFF,x":
                arg = "a:" + operand(arg)  # forward constant in an absolute address
            else:
                arg = operand(arg)
            yield ("    " + cmd + " " + arg).rstrip()


(out / "link.cfg").write_text("MEMORY { RAM: start=%S, size=$8000-%S; }\n"
                              "SEGMENTS { CODE: load=RAM, type=ro; }\n")
symbols = {"APP_RAM": 0x0400}
total = 0
for i in range(13):
    base = f"record{i:02}"
    name = f"src.mod#{i:02}" if i else "src.DTopDesk64"
    lines = list(translate(name, i == 0))
    origin, = (line.split()[1] for line in lines if line.startswith("    .org "))
    start = symbols[origin]
    (out / f"{base}.s").write_text("\n".join(lines) + "\n")
    run(["ca65", base+".s", "-l", base+".lst", "-o", base+".o"], cwd=out, check=True)
    run(["ld65", "-C", "link.cfg", "-S", hex(start), base+".o", "-o", base+".bin",
         "-Ln", base+".lbl", "-m", base+".map"], cwd=out, check=True)
    if i == 0:
        # Replace MegaAssembler's generated src.DTopDesk.ext for the overlays.
        for line in (out / "record00.lbl").read_text().splitlines():
            _, value, label = line.split()
            symbols[label[1:]] = int(value, 16)
        (out / "main.inc").write_text("".join(
            f"{k} = ${v:04X}\n" for k, v in symbols.items() if k != "APP_RAM"))
    ref = (root / f"{base}.bin").read_bytes()
    obj = (out / f"{base}.bin").read_bytes()
    if obj != ref:
        offset = next((j for j, (a, b) in enumerate(zip(ref, obj)) if a != b),
                      min(len(ref), len(obj)))
        raise SystemExit(f"{base} differs at offset ${offset:04X}, "
                         f"expected {len(ref)} bytes, got {len(obj)}")
    total += len(obj)
    print(f"{base}  ${start:04X}-${start+len(obj)-1:04X}  {len(obj):5} bytes OK")
print(f"DTopDesk64-EN 1.08a matches all {total} bytes in 13 records")

# Relocate the original icon builder with its patch tables. Leave MP3
# detection and physical I/O out of the Plus/4 executable.
module = (out / "record07.s").read_text()
(out / "icons.inc").write_text(
    module[:module.index("    .org BASE_MOD_A")] +
    module[module.index("z7170:"):module.index("z7440:")] +
    module[module.index("v7172:"):])

# Link the English text view to its own string and decimal routines.
# The complete core addresses in main.inc belong to the C64 window manager.
core = (out / "record00.s").read_text()
view = (out / "record06.s").read_text()
local = {"S14C8", "S244C", "S590A", "MT3E11"}
exports = "".join(line for line in (out / "main.inc").read_text().splitlines(True)
                  if line.split()[0] not in local)
(out / "text.inc").write_text(
    view[:view.index("    .org BASE_MOD_B")].replace('.include "main.inc"', exports) +
    core[core.index("S14C8:"):core.index(".export S14EB")] +
    core[core.index("S244C:"):core.index("Z2478:")] +
    core[core.index("S590A:"):core.index(".export S5979")] +
    view[view.index("z2C6D:"):view.index("M2EA4:")].replace("Input driver (64)", "Input driver"))

# Module 5 loads a file icon or supplies the plain DOS and directory images.
icons = (out / "record05.s").read_text()
(out / "file-icons.inc").write_text(
    icons[icons.index("z2E5F:"):icons.index("v2EB8:")] +
    icons[icons.index("GR2FBA:"):icons.index("GR4DDD:")])
