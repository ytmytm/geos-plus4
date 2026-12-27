"""Boot one ROM in C0, C1 and C2. Check KEY and execute SYS from BASIC."""
from pathlib import Path
from vice_cart import launch_key
from setup_return import premount, setup_return
from subprocess import run, STDOUT
from tempfile import TemporaryDirectory
from shutil import copyfile

vice = Path("build/emulation/pi1551/build/vice-browser/xplus4")
geos = Path("reference/plus4")
rom = Path("build/geos.bin").resolve()
data = Path("build/emulation/vice/data").resolve()
for key, address, offset in [(0, 1525, 0), (1, 1578, 18), (2, 1546, 24)]:
    slot = f"c{key}"
    work = Path("build") / slot
    work.mkdir(exist_ok=True)
    with TemporaryDirectory() as card:
        copyfile("build/GEOS.D64", Path(card)/"BOOT.D64")
        monitor = work / "boot.mon"
        if slot == "c0":
            image = rom.read_bytes()
            lo, hi = work/"lo.bin", work/"hi.bin"
            lo.write_bytes(image[:16384])
            hi.write_bytes(image[16384:])
            cartridge = ["-functionlo", lo.resolve(), "-functionhi", hi.resolve()]
        else:
            cartridge = ["-"+slot, rom]
        keys = work / "keys.bin"
        keys.unlink(missing_ok=True)
        # In C1/C2 the 3-PLUS-1 F1 definition precedes our key.
        commands = ["break $d90a", "g", "bank ram",
                    f'bsave "{keys}" 0 $055f $05e6', "bank default", "delete",
                    premount(8),
                    launch_key(offset), setup_return()]
        for pc, name, begin, end in [(0x0900, "boot", 0x0900, 0xfcff),
                                     (0x51a8, "desktop", 0x8140, 0x815c),
                                     (0xc2f6, "loop", 0x8489, 0x8491)]:
            dump = work / (name + ".bin")
            dump.unlink(missing_ok=True)
            commands.extend([f"break ${pc:04x}", "g", "bank ram",
                             f'bsave "{dump}" 0 ${begin:04x} ${end:04x}',
                             "bank default", "delete"])
            if slot == "c0" and name == "desktop":
                # After boot clears $8000–$8BFF, before DeskTop starts.
                commands.extend(["bank ram", "fill $8900 $89ff $ae $de $71 $5a", "bank default"])
        if slot == "c0":
            ted, bam = work/"ted.bin", work/"bam.bin"
            ted.unlink(missing_ok=True)
            bam.unlink(missing_ok=True)
            commands.append(f'bsave "{ted}" 0 $ff12 $ff15')
            # Force an application return through the public EnterDeskTop entry.
            reload_dump = work/"reload.bin"
            reload_dump.unlink(missing_ok=True)
            commands.extend(["break $51a8", "g $c22c", "bank ram",
                             f'bsave "{reload_dump}" 0 $8140 $815c',
                             f'bsave "{bam}" 0 $8900 $89ff'])
        if slot == "c1":
            # Enter the RAM vector explicitly. A VICE CPU reset may select ROM.
            vectors, warm, basic = work/"vectors.bin", work/"warm.bin", work/"basic.bin"
            returned = work/"returned.bin"
            for dump in (vectors, warm, basic, returned):
                dump.unlink(missing_ok=True)
            commands.extend(["bank ram", f'bsave "{vectors}" 0 $fffa $ffff', "bank default",
                             "break $c22c", "g $cec1", "delete",
                             "break $51a8", "g", "delete", "bank ram",
                             f'bsave "{warm}" 0 $8140 $815c', "bank default",
                             "break $fff6", "g $c241", "delete", "bank ram",
                             f'bsave "{basic}" 0 $c000 $fcff', "bank default",
                             "break $d90a", "g", "bank ram",
                             f'bsave "{returned}" 0 $055f $05e6'])
        if slot == "c2":
            # Use a disposable profile after MainLoop. No command goes to drive B.
            commands.extend(["bank ram", "> $cedd $02", "> $848f $01", "> $8493 $00",
                             "> $0700 $78 $a9 $09 $20 $b0 $c2 $a9 $08 $20 $b0 $c2 $ea",
                             "bank default"])
            for pc, name in [(0x706, "1551"), (0x70b, "tcbm2sd")]:
                dump = work / (name + ".bin")
                dump.unlink(missing_ok=True)
                commands.extend([f"break ${pc:04x}", "g $0700" if pc == 0x706 else "g",
                                 "bank ram", f'bsave "{dump}" 0 $8489 $97ff',
                                 "bank default", "delete"])
        monitor.write_text("\n".join(commands + ["quit", ""]))
        with (work / "vice.log").open("w") as log:
            run(["env", f"PI1551_TEST_ROOT={card}", vice, "-default", "-directory", data,
                 "-console", "+sound", "-warp", "+trapdevice8", "-drive8type", "1551",
                 "-drive8truedrive", "-drive8ram8000", "-dos1551",
                 data/"DRIVES/dos1551-318008-01.bin", *cartridge,
                 "-initbreak", "reset", "-moncommands", monitor.resolve(),
                 "-limitcycles", "30000000"], stdout=log, stderr=STDOUT, check=True, timeout=120)
    table = keys.read_bytes()
    assert sum(table[:key]) == offset
    offset += 8
    assert table[key] == 13 and table[offset:offset+13] == f"SYS{address}: GEOS".encode()
    ram = bytes(0x900) + (work/"boot.bin").read_bytes()
    boot = bytearray(Path("build/cart-boot.bin").read_bytes()[2:])
    original = Path("build/boot.bin").read_bytes()[2:]
    assert original[:3] == bytes.fromhex("4c 24 09")
    assert boot[8:0xb8] == original[8:0xb8] and boot[0x117:] == original[0x117:]
    assert original[0xb8:0xbb] == bytes.fromhex("20 ae c1")
    assert boot[0x94:0x97] == bytes.fromhex("20 b0 c2")
    hook = next(int(line.split()[1], 16) for line in Path("build/cart.lbl").read_text().splitlines()
                if line.endswith(" .initDrives"))
    boot[0x95:0x97] = hook.to_bytes(2, "little")
    assert ram[0x900:0xa25] == boot
    payload = Path("build/geos.bin.boot.prg").read_bytes()[2:]
    assert ram[0xb00:0xb00+len(payload)] == payload
    assert ram[0x8c00:0x9000] == (geos/"geoskernal.8c00-8fff.prg").read_bytes()[2:]
    assert ram[0x9000:0x96d2] == Path("build/tcbm2sd.overlay").read_bytes()
    assert ram[0x96d2:0x9800] == Path("build/common.bin").read_bytes()
    high = bytearray(Path("build/high.prg").read_bytes()[2:])
    assert high[0xc323-0xbf40] == 0x3b
    high[0xcedb-0xbf40] = (key+1)*5
    assert ram[0xbf40:] == high
    if slot == "c2":
        for unit, name in [(9, "1551"), (8, "tcbm2sd")]:
            state = bytes(0x8489) + (work/(name+".bin")).read_bytes()
            assert state[0x8489] == unit
            assert state[0x9000:0x96d2] == Path(f"build/{name}.overlay").read_bytes()
            assert state[0x96d2:] == Path("build/common.bin").read_bytes()
        print("C2 SetDevice ROM overlays A -> B -> A OK")
    assert (work/"desktop.bin").read_bytes()[11:].startswith(b"\xa8\x51DeskTop P/4 V2.1")
    assert (work/"loop.bin").read_bytes()[0] == 8
    if slot == "c0":
        assert ted.read_bytes()[2] & 0xf8 == 0x98
        assert bam.read_bytes() == bytes.fromhex("ae de 71 5a") * 64
        print("TED $9800, dir2Head $8900 pattern preserved OK")
        assert reload_dump.read_bytes() == (work/"desktop.bin").read_bytes()
        print("EnterDeskTop $C22C -> DeskTop $51A8 OK")
    if slot == "c1":
        assert vectors.read_bytes()[2:] == bytes.fromhex("c1 ce e2 f7")
        assert warm.read_bytes() == (work/"desktop.bin").read_bytes()
        assert basic.read_bytes() == bytes(0x3d00)
        assert returned.read_bytes()[:offset+13] == table[:offset+13]
        print("RAM RESET $CEC1 -> $C22C -> $51A8, ToBASIC $C241 -> $D90A OK")
    print(slot, f"F{key+1} SYS{address} -> $0900 -> DeskTop $51A8 -> MainLoop $C2F6 OK", flush=True)
