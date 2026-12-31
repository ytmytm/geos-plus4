# Sources and reproducibility

Run commands from the repository root. Paths to other projects below record provenance and research leads. The build and tests never read those working trees.

## Offline build

* `make check` needs GNU Make, Python 3 and the cc65 assemblers ca65 and ld65. It always checks the GEOS high fragment.
* `make pair` adds Exomizer, c1541 with GEOS file support and standard Unix utilities including sha256sum. The [Plus/4 inputs](../reference/plus4/) and [icon rows](../reference/icons/) are part of Git.
* `make stage-check` uses the 6502 core and utilities from [py65 1.2.0](../tools/py65/LICENSE.txt). Keep Python assertions enabled. [Test fixtures](../reference/tests/) cover the standalone TCBM2SD reset build, PC-Joy, Configure 2.0, 2.1.1 and 2.41, GeoRAM and the original DeskTop128 carousel. The carousel comparison also uses ACME.

The [dual ROM test](rom.md#geos-c1-with-parobek-via-c2) uses [Parobek VIA 2.1](../reference/tests/parobek-via.bin), a 32768-byte snapshot of `plus4-burstcart/src/bin/parobek-via.bin` from the local working tree on 2026-12-14. It includes local changes beyond c9f8c38. SHA-256 is `d0e53a7759b532143af61d1ecef8c219daaa72c5470d71baee6eb446a598d64b`.

## Optional emulators

[The fetch script](../tools/fetch.py) pins each archive URL and SHA-256. Make requests only the dependencies of the selected target. `make fetch` preloads all archives into `build/downloads/`. Preserve that directory to rebuild offline. Downloads use curl and a temporary file. Only a verified archive replaces the cache entry. Generated sources and objects stay in the ignored build tree.

| Target | Download | Local use |
|---|---|---|
| `make xplus4` | [VICE 66d5128](https://github.com/VICE-Team/svn-mirror/tree/66d51280859db9ffe4b81047f3b332c0250b1250/vice) | [Plus/4 runtime patch](../vice/base/plus4.patch) from pico-1551, GTK3 objects in `build/emulation/gtk3`, system and drive ROMs in `build/emulation/vice/data` |
| `make input-vice` | Same VICE snapshot | Relinks [input patches](../vice/) into `build/input-vice/xplus4` |
| `make vice-build` | [Pi1551 23354f2](https://github.com/ytmytm/Pi1551/tree/23354f268b97bce59da3f6a1da71418ef029332e) and VICE | Browser source and relinked executables under `build/emulation/pi1551` |
| `make sd2iec-test` | [SD2IEC e2dd332](https://www.sd2iec.de/nightlies/sd2iec-1.0.0atentdead0-57-ge2dd332.tar.gz) and VICE | Firmware sources in `build/emulation/sd2iec`, simulated device under `build/sd2iec` |

The tested Linux/WSL2 build uses a C/C++ toolchain, GNU binutils, GNU tar, patch, Autoconf, Automake, flex, bison, pkg-config, GTK3 and libpng development headers. `VICE_JOBS` defaults to 6. The [autom4te wrapper](../tools/autom4te.sh) uses temporary files for locks on network mounts. TED screenshot tests also need Pillow. Pi1551 tests use ACME. For the AVR toolchain and local libsimavr packages see [SD2IEC prerequisites](drivers.md#reproducing-the-sd2iec-test).

## Plus/4

* [plus4-tcbm2sd, geos](https://github.com/ytmytm/plus4-tcbm2sd/tree/eec8c666dac2575d2ccf0ea0d7c921c6647dd5c1/geos) — the [local extract](../reference/geos) from git archive contains assembly, ld65 configurations, includes and disassembler notes. Use make check to rebuild the local extract. Preserve author credits. See the [upstream license](https://github.com/ytmytm/plus4-tcbm2sd/blob/main/LICENSE_CC_BY_SA_4.0.txt). Separate rights to distribute GEOS remain unresolved.
* The two GEOS 3.53 PRG fragments and geos_3_53-clean.d64 in `reference/plus4/` came from `../kicad-tcbm2sd/Nowy folder/geos/bin/`. High PRG SHA-256 is `bdd4991b749aa12f33ded6ad183df916b3487f3973abcf3b857230dd41934195`. For disassembly skip two load address bytes and set origin $BF40. Watch for inline data in linear da65 output.
* I copied the eight original D64 sides from `../kicad-tcbm2sd/geos/4disks/` into [reference/plus4/4disks](../reference/plus4/4disks). The set contains GEOS 3.52. Verify the untouched images with `sha256sum -c reference/plus4/4disks/SHA256SUMS`. Review the rights to the bundled applications, fonts, documents and drivers before publication.
* The existing local geos/drv1551.prg differs from a fresh ca65 V2.19 (dcdf7ade0) build at one byte, $931E. The BPL at $931D has displacement $EC in the old PRG and $FB in current source (back to $931A). Tests check current source output. The old D64 may differ from the local build.
* For the TopDesk ROMs I took the [six dialog bitmaps](../reference/icons/geos64-buttons.hex) from my GEOS 64 v2.0 reconstruction, [ICONS.TAS](https://github.com/ytmytm/geossource/blob/6f730abec12904ff190020cba8b48ce57996037c/ICONS.TAS#L21) and [KERNAL3.TAS](https://github.com/ytmytm/geossource/blob/6f730abec12904ff190020cba8b48ce57996037c/KERNAL3.TAS#L1842). I repacked Cancel to fit its Plus/4 slot. All six decode to the original 48 × 16 pixels. The kernel uses these buttons in applications as well as TopDesk.
* The [CVT builder](../tools/input-files.py) reads three hexadecimal bytes per bitmap row. The 128 JOYSTICK and 128 COMM 1351 artwork came from GEOS128Boot-Am.d64. The mouse icon omits the P. PC-Joy artwork came from PCjoy.d64. Only the calibrator comparison needs the PC-Joy disk image.
* `../kicad-tcbm2sd/geos/` — 3.53 images, disasm-efforts.txt, 4disks, tdisk 1551.usr. `python3 tools/tdisk.py ../kicad-tcbm2sd/geos/geos_3_53.d64` uses c1541 -geosread. Both 3.53 and 3.53 demo produced the same 500 bytes as the USR. ROM notes in `../Pi1551/1551-rom-disassembly.asm`, binary `../kicad-tcbm2sd/1551.318008-01.bin`. Verified bytes at $E979 are 18 65 80 69 00 85 80 60.
* [Arduino](https://github.com/ytmytm/plus4-tcbm2sd/tree/main/tcbm2sd_arduino/tcbm2sd) — tcbm2sd.ino around lines 665 (O_RDWR), 819–865 (reset, U0), 1537–1607 (transfer). See diskimage.cpp, di_load_image, get_block_num, di_get_ts_image_offs and [hardware and protocol notes](https://github.com/ytmytm/plus4-tcbm2sd/blob/main/HardwareFirmware.md).
* [Parobek](https://github.com/ytmytm/plus4-parobek) — `../burstcart/parobek/plus4-burstcart/src`, HEAD 46000b46 with local changes. See burstcart.asm, t2s-detect.asm, iec-memcmd.asm and kernal-bridges.asm. A temporary copy was built with `make -B via cpld bin/parobek-via-kernal.bin bin/parobek-cpld-kernal.bin`. KERNAL code ends at $AE60 for VIA and $ADEA for CPLD, data at $ECE5. In this variant $800A already provides kernal_abi_load, $800D handles the wedge and $8013 the ABI version. Avoid reusing C128 entry numbers directly.
* `../264memory.txt`, `../programmers_reference_guide_for_the_commodore_plus_4.pdf`, `../kicad-tcbm2sd/plus4-kernal-disassembly.txt`, `../lotharek-cpu512/info.txt` and [module description](https://lotharek.pl/productdetail.php?id=257). Emulator sources in `~/vice/vice-emu-code/vice/src/plus4/` include plus4memhannes256k.c (h256k_reg_store, h256k_read, h256k_store), plus4mem.c and plus4memhacks.c.

## DeskTop

Scott Hutter’s [GEOS 64 DeskTop 2.0 disassembly](https://github.com/geos64128/desktop-disassembly/tree/96330235e5b03d4184070c5c6d21018f901b7656) provides six 64tass sources, labels, listings and reference binaries. See the [Plus/4 comparison and rebuild](desktop.md) for verified address differences and the local ca65 workflow.

## C64 and C128 port references

* [mist64/geos](https://github.com/mist64/geos), [reconstruction notes](https://www.pagetable.com/150) and [my GEOS fork](https://github.com/ytmytm/geos) — drv/, kernal/files/, inc/ and ld65 configurations. Compare protocols and error conventions. Host code has machine-specific dependencies.
* `~/Maciejdev/c128-geos-rom/geos`, branch c128-rom-romdrv-startup, a64e2c54. I implemented _SetDevice and Trampoline in kernal/files/files6c.s and CopyDriver in kernal/start/extromstartup.s (JMP $800A). See Makefile and EXTROM.md. Actual link order places 1541, 1571, 1581 and EXTROM at $8A00, $9780, $A500 and $B280 respectively. An old header comment suggests another order. Slot size is $0D80. Check the stack before copying a trampoline to $0101.
* `~/Maciejdev/c128-geos-256k/geos` — STEPS.md describes NewDisk costs. In feature-c128-1571burst (96346aee) inspect drv/drv1571burst.s, ReadBlockCache, CacheFind, ClearCache and indexes in banks 2/3. In feature-c128-256k-disk-cache (ec771f21) kernal/128k/cache.s handles directory access. c128-geos-rom also has branch beamracer-ramexp-diskcache-georam (3bc1d859).
* `~/Maciejdev/c64-magicdesk-georam` — project-rom/src/main.asm, georamdrv.s and rboot-system.asm cover ROM boot and RAM operations. project-rom/HWTEST.md describes RAM1581 differences. Use project-prep-ram1581/extract-ramdisk to inspect images. configure-2.1.1/ contains four CVTs for 64/128 and R, alongside cfg-2.1.1-release-3.d81 and GEOS64-2.0R-CFG2.1.1.D81.
* My [CIAIDE driver](https://github.com/ytmytm/c64-ciaide) and `~/Maciejdev/c128-geos-ciaide/acme/geos/` — drv/ide-hdd.tas, CheckBAMSector, memSectorBAM, swapdrv64hdd.tas and setdevice64.tas. Read the GPL notes in README before adapting.
* [BSW GEOS Programmer’s Reference Guide and Convert documentation](https://www.zimmers.net/anonftp/pub/cbm/geos/programming/documents/index.html), [cc65 include/geos](https://github.com/cc65/cc65/tree/master/include/geos), [geos-common](https://github.com/cc65/cc65/tree/master/libsrc/geos-common). Local headers in /usr/local/share/cc65/include/geos/{gdisk,gfile,gsym,gstruct}.h. Compare parameter and structure semantics and obtain addresses from Plus/4.

Measure sizes from c128-geos-rom/geos without modifying its files.

```sh
out=$(mktemp -d)
for n in 1541 1571 1581; do
  ca65 -I inc -I . -D bsw128=1 -D bsw128rom=1 -D drv1571=1 "drv/drv$n.s" -o "$out/$n.o"
  ld65 -C "drv/drv$n.cfg" -m "$out/$n.map" "$out/$n.o" -o "$out/$n.bin"
done
wc -c "$out"/*.bin
```

## Alternative desktops and utilities

See [Area6510 on Plus/4](area6510.md) for DTopDesk64 source extraction, the full English ca65 rebuild and VICE tests of DisBAM2 and geoConvert64E.

## Configure

[Area6510, GEOSCONF64](https://bitbucket.org/mkgit64/area6510/src/master/releases/geos-geosconf64/) reconstructs CONFIGURE_R with CMD-HD support and fixes for MegaAssembler V5. Treat it separately from versions 2.0 and 2.1.1. Local checkout eb3e9564 in `~/Maciejdev/area6502-geos-megapach-etc/area6510`. Image releases/geos-geosconf64/src/geosconf64-src.d81 is V2.41. Pass another copy to `python3 tools/configure.py "path/to/geosconf64-src.d81"`.

The [extractor](../tools/configure.py) preserves CVTs and the directory index. c1541 displays SRC.geosconf64 but -geosread accepts src.GEOSCONF64. Confirmed Write Image V2.0 and V2.1 formats. Start with README.BUILD, src.GEOSCONF64, src.GCONFMNU, ext.GEO.RAMOP, -D3_ShadowInit, -D3_ShadowCache, -D3_StashDrvDat, -D3_SwapDkNmDat and -TD_EnterTurbo.

My `feature-configure64` branch (b4497261) in c128-geos-rom/geos contains the ca65 sources and binary references for V2.0 under `apps/Configure   V2.0`. See the [VLIR record comparison](configure-vlir.md) for the differences between versions.

## VICE and U0 transfer testing

The Pi1551 backend relinks xplus4 with a filesystem adapter. This test runs the Pi1551 browser code. It does not execute the Arduino sketch.

1. `make vice-build` generates `build/emulation/pi1551/build/vice-browser/xplus4`. Its build script compares the original xplus4 SHA-256 before and after linking.
2. `make vice` builds its prerequisites automatically. The [test](../tools/vice.py) creates a disposable D64 copy with a one-block chain in sector 1/0. The [Plus/4 code](../src/tests/read-test.asm) mounts TEST.D64 using KERNAL CD and calls ReadFile through $C1FF. The monitor loads high GEOS, the overlay and common tail. Checks cover X=0 and all 254 bytes at $5000. See build/vice/monitor.json for the monitor trace.
3. This test confirms reading through 6502 code and emulated ports. It skips DeskTop, second drive selection and SD writes. Use separate image copies for subsequent #9 and A/B switching tests. Standard 1551 emulation and --emulation follow different paths from the TCBM2SD browser backend.

`make mixed-build` also builds the Pi1551 native 1551 emulation backend. [dual-build.py](../tools/dual-build.py) keeps the browser on #8 and links an isolated copy of that second backend on #9 in build/mixed/xplus4. Both backends run in one xplus4 process. The second backend opens PI1551_TEST_DISK on startup. Only CPU execution is chained, so later monitor attach and drive-only reset events are outside the coverage of this executable.
