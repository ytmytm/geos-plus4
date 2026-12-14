"""Recompile only patched VICE objects against the existing out-of-tree build."""
from pathlib import Path
from subprocess import run
from shutil import copyfile
import sys

build = Path(sys.argv[1]).resolve()/"src"
source = build.parent.parent/"vice"
patches = sorted(Path("vice").glob("*.patch"))
out = Path("build/input-vice")
if "--ted-ram" in sys.argv:
    patches.append(Path("vice/diagnostic/ted-attributes.patch"))
    out = Path("build/ted-vice")
out = out.resolve()
out.mkdir(parents=True, exist_ok=True)
objects = []
sources = []


def make(directory, command):
    recipe = f"include {directory}/Makefile\n.PHONY: local-input\nlocal-input:\n\t{command}\n"
    run(["make", "-f", "-", "local-input"], cwd=directory, input=recipe, text=True, check=True)


for patch in patches:
    files = [Path(line[6:]) for line in patch.read_text().splitlines() if line.startswith("--- a/")]
    for path in files:
        if path in sources:
            continue
        sources.append(path)
        (out/path.parent).mkdir(parents=True, exist_ok=True)
        copyfile(source/path, out/path)
    run(["patch", "--fuzz=0", "-p1", "-i", patch.resolve()], cwd=out, check=True)

# Multiple patches extend SIDCart. Compile the combined source once.
for path in sources:
    if path == Path("src/aciacore.c"):  # included by plus4acia.c
        continue
    obj = (out/path).with_suffix(".o")
    make(build.parent/path.parent, f'$(COMPILE) -c "{out/path}" -o "{obj}"')
    objects.append(str(obj))

link = f'$(CCLD) $(AM_CFLAGS) $(CFLAGS) $(xplus4_LDFLAGS) $(LDFLAGS) $(xplus4_OBJECTS) {" ".join(objects)}'
make(build, f'{link} $(xplus4_LDADD) $(LIBS) -o "{out}/xplus4"')
events = Path("tools/input-events.c").resolve()
gtk = Path("src/arch/gtk3")
link = link.replace(str(out/gtk/"uimachinewindow.o"), "")
make(build.parent/gtk, f'$(COMPILE) -c "{events}" -o "{out}/events.o"')
make(build, f'{link} "{out}/events.o" -Wl,--wrap=read_joyport_potx,--wrap=mouse_poll $(xplus4_LDADD) $(LIBS) -o "{out}/xplus4-test"')
