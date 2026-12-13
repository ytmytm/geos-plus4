"""Link two independent Pi1551 browser instances into a private VICE binary."""
from pathlib import Path
from subprocess import run
import sys

vice = Path(sys.argv[1]).resolve()/"src"
base = Path("build/pi/build/vice-browser").resolve()
out = Path("build/dual").resolve()
out.mkdir(exist_ok=True)
recipe = (base/"relink.mk").read_text()
objects = [Path(p) for p in recipe.split() if p.endswith(".o") and Path(p).parent == base]


def build(*args):
    run(args, cwd=out, check=True)


# Keep the firmware globals, coroutine and FatFs state private to drive 9.
# The browser has empty attach/detach/reset hooks. Chain only the CPU wrapper.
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
