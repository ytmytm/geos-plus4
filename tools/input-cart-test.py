"""Inject events at the host side of xplus4 and measure SID cartridge outputs."""
from pathlib import Path
import os
from subprocess import run, STDOUT

work = Path("build/input-vice")
run(["ca65", "src/tests/input-cart-test.s", "-o", work/"test.o"], check=True)
run(["ld65", "-C", "src/tests/iec-test.cfg", work/"test.o", "-o", work/"test.bin",
     "-Ln", work/"test.lbl"], check=True)
done = (work/"test.lbl").read_text().split()[1]
for mode, options in enumerate(["-sid1351",
                               "-sidcart -sidcartjoy -controlport11device koala -mouse",
                               "-sidcart -sidcartjoy -controlport11device 2 -paddles1inputjoyaxis",
                               "-sidcart -sidcartjoy -controlport11device lightpenup",
                               "-sidcart -sidcartjoy -controlport11device pcjoy"], 1):
    cmds = ["break $d90a", "g", "delete",
            f'bload "{work}/test.bin" 0 $2000', f"break ${done}"]
    positions = [(0, 0), (40, 60), (60, 80)]
    if mode == 1:
        # Absolute GTK coordinates, including a stationary event after motion.
        positions = [(30, 80), (71, 141), (71, 141), (91, 161)]
    if mode == 5:
        positions = [(192,136), (40,136), (192,40), (240,224), (208,120)]
    for i, (x, y) in enumerate(positions):
        if mode == 2:
            y = (-y) & 255
        output = work/f"{mode}-{i}.bin"
        output.unlink(missing_ok=True)
        event = 4 if mode == 5 else mode  # absolute GTK coordinates for both pen devices
        button = 4 if mode == 5 and i == 2 else int(i == 1)
        cmds += [f"> $5ff0 ${event:02x} ${x:02x} ${y:02x} ${button:02x}",
                 "g $2000", f'bsave "{output}" 0 $5000 $5002']
    monitor = work/f"{mode}.mon"
    monitor.write_text("\n".join(cmds+["quit", ""]))
    with (work/f"{mode}.log").open("w") as log:
        run([work/"xplus4-test", "-default", "-directory", "/usr/local/share/vice",
             "-console", "+sound", "-warp", *options.split(), "-initbreak", "reset",
             "-moncommands", monitor.resolve(), "-limitcycles", "20000000"],
            env=dict(os.environ, WSL_DISTRO_NAME="test"), stdout=log, stderr=STDOUT, check=True, timeout=30)
    samples = [(work/f"{mode}-{i}.bin").read_bytes() for i in range(len(positions))]
    print(mode, [list(b) for b in samples])
    bit = 16 if mode == 1 else 4
    assert [b[2] & bit for b in samples] == [bit, 0]+[bit]*(len(samples)-2)
    x, y = zip(*(b[:2] for b in samples))
    if mode == 1:
        assert [(a & 254, b & 254) for a,b in zip(x,y)] == [
            (64,64), (104,130), (104,130), (124,110)]
    elif mode == 2:
        assert 45 <= x[0] < x[1] < x[2] <= 226 and 50 <= y[0] < y[1] < y[2] <= 249
    else:
        expected = {
            3: [(0, 0), (40, 60), (60, 80)],
            4: [(255, 255), (49, 229), (60, 209)],
            5: [(128,128), (8,128), (128,8), (162,248), (128,128)],
        }[mode]
        if mode == 5:
            assert [b[2] & 12 for b in samples] == [12, 8, 4, 12, 12]
        for actual, xy in zip(samples, expected):
            for value, ideal in zip(actual, xy):
                assert ideal <= value <= ideal+ideal*5//255
print("SIDCart 1351, KoalaPad, analog axes, mouse stick and virtual pen movement and buttons OK")
