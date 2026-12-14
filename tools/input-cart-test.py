"""Inject events at the host side of xplus4 and measure SID cartridge outputs."""
from pathlib import Path
from subprocess import run, STDOUT

work = Path("build/input-vice")
run(["ca65", "src/input-cart-test.s", "-o", work/"test.o"], check=True)
run(["ld65", "-C", "src/iec-test.cfg", work/"test.o", "-o", work/"test.bin",
     "-Ln", work/"test.lbl"], check=True)
done = (work/"test.lbl").read_text().split()[1]
for mode, options in enumerate(["-sid1351",
                               "-sidcart -sidcartjoy -controlport11device koala -mouse",
                               "-sidcart -sidcartjoy -controlport11device 2 -paddles1inputjoyaxis",
                               "-sidcart -sidcartjoy -controlport11device lightpenup"], 1):
    cmds = ["break $d90a", "g", "delete",
            f'bload "{work}/test.bin" 0 $2000', f"break ${done}"]
    for i, (x, y) in enumerate([(0, 0), (41, 61), (60, 80)] if mode == 1 else [(0, 0), (40, 60), (60, 80)]):
        if mode == 2:
            y = (-y) & 255
        output = work/f"{mode}-{i}.bin"
        output.unlink(missing_ok=True)
        cmds += [f"> $5ff0 ${mode:02x} ${x:02x} ${y:02x} ${int(i==1):02x}",
                 "g $2000", f'bsave "{output}" 0 $5000 $5002']
    monitor = work/f"{mode}.mon"
    monitor.write_text("\n".join(cmds+["quit", ""]))
    with (work/f"{mode}.log").open("w") as log:
        run([work/"xplus4-test", "-default", "-directory", "/usr/local/share/vice",
             "-console", "+sound", "-warp", *options.split(), "-initbreak", "reset",
             "-moncommands", monitor.resolve(), "-limitcycles", "20000000"],
            stdout=log, stderr=STDOUT, check=True, timeout=30)
    samples = [(work/f"{mode}-{i}.bin").read_bytes() for i in range(3)]
    print(mode, [list(b) for b in samples])
    bit = 16 if mode == 1 else 4
    assert [b[2] & bit for b in samples] == [bit, 0, bit]
    x, y = zip(*(b[:2] for b in samples))
    if mode == 1:
        assert (x[1] & 126, y[1] & 126) == (104, 2)
        assert x[0] < x[1] < x[2] and y[1] > y[0] and y[2] < y[1]
    elif mode == 2:
        assert 45 <= x[0] < x[1] < x[2] <= 226 and 50 <= y[0] < y[1] < y[2] <= 249
    else:
        expected = [(0, 0), (41, 61), (60, 80)] if mode == 1 else [(0, 0), (40, 60), (60, 80)] if mode == 3 else [(255, 255), (49, 229), (60, 209)]
        for actual, xy in zip(samples, expected):
            for value, ideal in zip(actual, xy):
                assert ideal <= value <= ideal+ideal*5//255
print("SIDCart 1351, KoalaPad, analog axes and virtual pen movement and buttons OK")
