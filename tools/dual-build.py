"""Link Pi1551 browser #8 and an independent browser or emulated 1551 #9 into a private VICE binary."""
from pathlib import Path
from subprocess import run
import sys

vice = Path(sys.argv[1]).resolve()/"src"
base = Path("build/emulation/pi1551/build/vice-browser").resolve()
mixed = sys.argv[2:] == ["--mixed"]
second = base.parent/"vice-emulation" if mixed else base
out = Path("build/mixed" if mixed else "build/dual").resolve()
out.mkdir(exist_ok=True)
recipe = (base/"relink.mk").read_text()
objects = [Path(p) for p in (second/"relink.mk").read_text().split()
           if p.endswith(".o") and Path(p).parent == second]


def build(*args):
    run(args, cwd=out, check=True)


# Keep the firmware globals, coroutine and FatFs state private to drive 9.
# Chain CPU execution only. The emulation backend mounts PI1551_TEST_DISK
# at startup. This fixture does not route later VICE reset or attach events.
build("ld", "-r", "--force-group-allocation", "-o", "second.o", *objects)
build("objcopy", "--redefine-sym", "getenv=drive9_getenv",
      "--redefine-sym", "__wrap_drivecpu_execute=drive9_execute",
      "-G", "drive9_execute", "second.o", "drive9.o")
build("objcopy", "--redefine-sym", "__real_drivecpu_execute=drive9_execute",
      base/"bridge.o", "chain.o")
build("gcc", "-O2", "-c", Path("tools/drive9.c").resolve(), "-o", "env.o")
recipe = recipe.replace(str(base/"bridge.o"), f"{out}/chain.o {out}/drive9.o {out}/env.o")
recipe = recipe.replace(str(base/"xplus4"), str(out/"xplus4"))
(out/"dual.mk").write_text(recipe)
run(["make", "-f", out/"dual.mk", "pi1551-browser"], cwd=vice, check=True)
