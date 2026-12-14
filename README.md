# GEOS 3.53 on the Commodore Plus/4

[Draft release notes](docs/release.md) · [Local build requirements](docs/sources.md) · [Source layout](#source-layout)

This private build runs on a **64 KiB Plus/4** with a standard 32 KiB GEOS ROM or a 64 or 128 KiB Magic Cart. A single IEC drive at #11 is enough. The [startup menu](docs/rom.md#keyboard-setup) detects IEC 1541/1571/1581 and both TCBM positions independently. Each parallel port can use the 1551 or TCBM2SD protocol. The experimental [SD2IEC driver](docs/drivers.md#sd2iec-compatibility) uses stock GEOS fastloader support with a pre-mounted D64, D71 or D81. Optional Hannes memory adds a RAM disk, shared cache and desk accessory storage.

[GEOS slots A–D](docs/devices.md#boot-from-basic) correspond to #8–11. All ROMs include the kernel, disk drivers and joystick. The standard 32 KiB ROM fits one half of a TCBM2SD ROM or replaces 3-PLUS-1. It loads [additional input drivers](docs/input.md#keyboard-only-startup) from the selected disk.

Both [Magic Cart builds](docs/rom.md#magic-cart) include all six startup input drivers. **Magic64** and the standard ROM need the paired `DESK TOP` on the boot disk and on any active drive when returning from an application. **Magic128** includes DeskTop and all its overlays. Even a blank formatted D64 works. Run `make magiccart pair` to build both cartridges and the shared disks. Launch xplus4 with `make magic` (128 KiB) or `make magic MAGIC=64`, then press F2.

## Digital archaeology

[The disk inside DeskTop](docs/archaeology.md) follows the Plus/4 conversion through its credits, a hidden copy of TDISK 1551, three drive icons and a memory address shared by two incompatible uses. It includes a reproducible trace of the original formatter.

[The missing mouse driver](docs/input.md) traces the German input selector to the resident joystick and compares mouse interfaces. The [keyboard setup](docs/input.md#keyboard-only-startup) covers KoalaPad selection and saving analog PC joystick calibration on the boot disk. See the [PC joystick adapter pinout](docs/input.md#pc-joystick-adapter) for the SID cartridge connection.

## Building from a fresh clone

Run `make pair` from the repository root with GNU Make, Python 3, ca65, ld65, Exomizer, c1541 and sha256sum on PATH. The ROM and all three boot disks build offline. `make stage-check` runs the CPU tests with the included py65 subset. No other project checkout is required.

Emulator targets download [pinned sources](docs/sources.md#optional-emulators) as needed. Run `make fetch` once to cache all optional downloads before going offline. The first launch compiles GTK3 xplus4. See the [tool requirements](docs/sources.md#optional-emulators) before starting.

This private tree contains original GEOS files and test images. Check distribution rights before publishing the repository or a release.

## Running GEOS

The [32 KiB GEOS ROM](docs/rom.md) works in C0, C1 or C2 independently of Parobek. Reset leaves BASIC active. Press **F1 for C0** (`SYS1525`), **F2 for C1** (`SYS1578`) or **F3 for C2** (`SYS1546`). Starting GEOS overwrites the BASIC program in RAM.

`make pair` builds `build/geos.bin`, installs the [sparse DeskTop patch](docs/desktop.md#how-a-fourth-icon-overwrote-enterdesktop) in `build/GEOS.D64` and creates `build/GEOS.D71` and `build/GEOS.D81` volumes with c1541. All three include six type-10 files exported as CVTs under build/input. The [input icons](reference/icons/) are stored as 24×21 bitmaps. Checksums cover all four files in `build/pair.sha256`. Keep working disks elsewhere because rebuilding replaces the copy. The loader tries to mount `GEOS.D64` in the current directory on the selected TCBM2SD (#8 or #9). Tests use a copy of geos_3_53-clean.d64 with DeskTop. On a mount error the loader displays the channel 15 code. Press Return to retry or choose another detected drive with A–D.

**[Startup menu](docs/rom.md#keyboard-setup).** After detection the menu opens automatically. GEOS starts after ten seconds using the [last accepted setup in RAM](docs/reset.md#relaunch-from-basic), falling back to BASIC’s last recognized device or the lowest available unit. Any key cancels the countdown for this session. **A–D** select the boot drive directly, **I** cycles through the input drivers, **K** calibrates PC JOY, **R** cycles RAM disk types in the first free slot from B through D, **S** toggles the shared cache and **Return** starts immediately. The first key also performs its menu action. In [PC JOY calibration](docs/input.md#plus4-calibration), either FIRE confirms each position. The last measurement returns to setup. Start with PC JOY selected to save the measurements inside the driver on the selected writable boot disk. On Magic Cart, a missing `PC JOY` file leaves new measurements in RAM. A fresh install without the file uses center (128, 128) and full travel on both axes.

Run `make help` for build, test and [input launch commands](docs/input.md#launching-input-drivers). For example, `make mouse1351` starts with 64 KiB, `make mouse1351-hannes-256k` with 256 KiB and `make mouse1351 HANNES=1024` with 1 MiB. Press **F2**, select the matching driver with **I** and press **Return**.

### VICE drive profiles

Use the commands below for joystick input, or add `DRIVES=<profile>` to an [input launcher](docs/input.md#launching-input-drivers). For example, `make mouse1351-hannes-256k DRIVES=max` starts with all four drives, 256 KiB and a 1351. Press **F2** and choose 1351 with **I**. A cold start defaults to A.

| Command | A (#8) | B (#9) | C (#10) | D (#11) |
|---|---|---|---|---|
| `make 1571-1551` | 1571 / D71 | 1551 / D64 | — | — |
| `make 1571-1541` | 1571 / D71 | 1541 / D64 | — | — |
| `make max` | 1551 / D64 | 1541 / D64 | 1571 / D71 | 1581 / D81 |

Each profile uses true drive emulation and keeps writable copies under `build/<profile>/`, such as `build/max/10.D71`. Only missing images are copied from the paired GEOS volumes. All input launchers using the same profile share these copies, including any PC JOY calibration. Close VICE before reusing a profile. With all four slots occupied, Hannes can provide cache but has no free slot for a RAM drive.

In patched GTK3 xplus4 3.10 (PAL), all three profiles booted from #8 and reached the DeskTop main loop at $C2F6. Tests used disposable images with the joystick on 64 KiB and with the 1351 emulator option and 256 KiB Hannes.

### DeskTop

**Options → BASIC.** Use the paired DeskTop on boot volumes for the standard ROM and Magic64. The original menu can hang with an IEC partner. Exit to BASIC clears the high kernel. A soft reset followed by the GEOS function key can reuse 15 KiB of kernel RAM. Both paths still need a working boot volume.

**DeskTop drive selection.** With A, B and C configured, drag the bottom C icon onto A or B, or press **SHIFT + Commodore + A** or **B** to swap that drive with C. The other icon stays in place. When D is present, D moves to C and the outgoing drive moves to D. Keep IEC #16 free during swaps. IEC drives change their DOS unit number. A TCBM drive keeps its physical port. In other configurations **SHIFT + Commodore + A/B/C/D** selects a configured drive and displays its pair.

**[Hannes](docs/hannes.md#requesting-a-ram-disk).** Setup shows the verified capacity and hides both RAM drive and Cache options without Hannes. Press **R** for OFF or RAM1541 on 256 KiB. On 1 MiB the list also includes RAM1571 and RAM1581. A soft reset keeps the RAM disk when its saved type, memory size and marker match. Changing type or booting with it off can destroy its contents. Press **S** to enable or disable [the cache](docs/hannes.md#shared-shadow). The RAM drive row shows the assigned letter and model. The Cache row shows the remaining sector capacity. On 256 KiB a 1541 and a 1551 can share all 684 slots, or RAM1541 can use the expansion instead. Leave the cache off when the media sensor cannot detect image changes.

**[Boot summary](docs/rom.md#boot-handoff-and-input-selection).** The standard ROM and Magic64 show the source drive, all four slots, Hannes capacity, cache state and input device. Magic128 shows only the patterned background while loading DeskTop from ROM.

**Current status.** DeskTop boots from TCBM (#8 or #9) or an [IEC 1541](docs/drivers.md#iec-1541-turbo) at #8, #9, #10 or #11. On 64 KiB, [native IEC](docs/drivers.md#native-iec-sector-tests) boot and file tests also pass with 1571/D71 on A and 1581/D81 on B. Avoid whole-disk copy, erase and format on these experimental volumes. Use disposable images while testing. On the standard ROM and Magic64, use the paired DeskTop for returns on D. The loader [probes both TCBM ports](docs/devices.md#startup-probes-for-a-and-b) for TCBM2SD or the stock 1551 DOS banner. For the latter it uploads [TDISK from ROM](docs/devices.md#1551-and-tdisk). The [ROM map](docs/rom.md#memory-map-and-reservations) lists the remaining space.

The [GEOS RAM RESET handler](docs/reset.md) now returns through EnterDeskTop without loading GEOS BOOT. A reset that selects the system ROM still starts BASIC.

The design swaps code in RAM and stores configuration and slot state separately. The [Configure R VLIR analysis](docs/configure-vlir.md) shows how to separate RAM disk and cache logic from Hannes access.

The [6502 SetDevice implementation](docs/drivers.md#first-resident-switch) switches 1746-byte overlays while retaining the 302-byte common tail. In VICE a test profile switches TCBM2SD → 1551 → TCBM2SD after DeskTop starts. A [separate test](docs/drivers.md#tcbm2sd-on-both-ports) reads A → B → A through two Pi1551 browser instances after replacing the boot image.

## Source layout

| Directory | Contents |
|---|---|
| [boot](src/boot/) | Cartridge layout, BASIC entry, detection, setup, warm start and boot summary |
| [kernel](src/kernel/) | GEOS kernel patches including EnterDeskTop and the resident SetDevice switch |
| [desktop](src/desktop/) | DESK TOP application, record 0 and its address definitions |
| [drivers](src/drivers/) | 1551, TCBM2SD and IEC overlays, drive-side servers and native filesystem code |
| [hannes](src/hannes/) | Expansion probe, bank transfers, RAM disks, cache and accessory storage |
| [input](src/input/) | Input driver loader, SID, NST, ACIA, PC joystick calibration and profile I/O |
| [include](src/include/) | Shared GEOS definitions and device constants |
| [tests](src/tests/) and [experiments](src/experiments/) | Machine-code fixtures and isolated routing prototypes. Host tests live in [tools](tools/). |

## Building and testing

Use focused tests while editing. At a milestone, `make stage-check stage-vice` builds one pair for the shared tests. Make builds the browser and mixed Pi1551 backends for the tests that need them. Run the relevant backend tests after a transport or startup change.

| Command from the repository root | Result |
|---|---|
| `make stage-check` | Reference checks and smoke, DeskTop, drive discovery, setup, SetDevice and Hannes on py65. |
| `make native-sector-test` | Exercise both native IEC servers, including media replacement and persistent writes in xplus4. |
| `make native-file-test` | Boot each native volume and check GEOS file operations on both drives. |
| `make bam-test` | Check every D71 and D81 bitmap position and paging errors with py65. |
| `make sd2iec-test` | Run SD2IEC firmware routines in simavr against py65 and a private xplus4. See [test prerequisites](docs/drivers.md#reproducing-the-sd2iec-test). |
| `make stage-vice` | Stock xplus4 with two 1551s, IEC boot on D, four slots, RAM drives and multi-sector files. |
| `make pair` | Local ROM and patched D64, D71 and D81 with checksums. Requires the local GEOS inputs. |
| `make warm-test` | Relaunch from C1 after soft reset and after Options → BASIC. Check preferences, kernel reuse, full unpacking and the RAM disk label. |
| `make setup-test` | Exercise startup keyboard selection, empty slots, RAM availability and TED register restoration. |
| `make hannes-test` | Check alias rejection and all 683, 1366 and 3200 RAM disk sector addresses with py65. |
| `make ramdisk-test` | Boot a 1541 with VICE Hannes 256 KiB, write and verify on B, switch to A and back, then reload DeskTop. |
| `make file-test` | Create, reopen, read and delete a 509-byte GEOS file on all three RAM disks, IEC 1541 and 1551 in one session. |
| `make phoenix-test` | Check the GEOS function key announcement after startup and both VICE resets in C0/C1/C2. |
| `make shadow-test` | Check DeskTop page changes on both D64 transports, hits, same-ID replacement, write/verify and turbo restart on four drive types in VICE, plus 3200 Hannes pages. |
| `make icon-copy-test` | Drag DESK TOP from a 1541 to a 1551, 1571 and 1581. Compare the header and six VLIR records. |
| `make input-vice` | Build [private Linux xplus4](docs/input.md#private-xplus4-for-sid-input) with four independent SID input patches. |
| `make input-disk-test` | Check boot and manual driver replacement on D71 and D81 in xplus4. |
| `make mouse-test` | Check AMIGA and SERIAL movement and left clicks in DeskTop using patched xplus4. |
| `make input-cart-test` | Check movement and buttons through the SID cartridge registers with injected host events. |
| `make pc-input-test` | Check in-place calibration and reload on disposable 1541 and 1551 disks, plus recalibration, write protection and warm restart on 1541. |
| `make swap-test` | Check three icons, keyboard and drop handlers, drive identities and 1541 addresses. |
| `make slots-test` | Boot D with four true drives and check independent sector contents across both buses. |
| `make boot-b-test` | Cold boot and reload with just TCBM B. Uses the Pi1551 browser for U0. |
| `make iec-test` | Cold boot with just one 1541 at #11, check the BAM, name and icon mapping, reload DeskTop and test turbo writes and readback on a disposable disk. |
| `make probe-test` | Check both TCBM probes with scripted KERNAL status replies in py65. |
| `make device-test` | Run the linked RAM and ROM SetDevice code in py65 with modeled bank switching. |
| `make cart` | 32 KiB image and ld65 map. Requires original GEOS fragments and TDISK. |
| `make cart-test` | Reset to BASIC, expand KEY and boot GEOS in C0, C1 and C2. Compare RAM after decompression and reach MainLoop. |
| `make dual-test` | Build a private two-port VICE with GNU binutils and verify GEOS ReadFile on two disposable D64 images. |
| `make upload-test` | Compare all 500 TDISK bytes in VICE 1551 RAM before M-E. |
| `make native-test` | Read A → B → A with the standard VICE 1551 on B after DOS initialization. |
| `make reverse-test` | Boot a VICE 1551 on A and use Pi1551 browser mode on B. |
| `make both-test` | Boot two VICE 1551 drives and verify both TDISK copies and A → B → A reads. |
| `make mixed-test` | [Read A → B → A](docs/drivers.md#mixed-tcbm-pair) with Pi1551 browser on A and Pi1551 emulating 1551 on B. |
| `make pcjoy-test` | [PCJ Calibrator](docs/input.md#the-original-pcj-calibrator). Run the C64 and C128 binaries from PCjoy.d64 with synthetic POT readings in py65. |
| `make boot-unit-test` | Check BASIC LOAD → SYS for devices 8–11 in the pinned xplus4 with virtual disks. |
| `make route-test` | [Resolve GEOS numbers after swaps](docs/devices.md#mapping-geos-numbers-to-hardware). TCBM keeps its port, IEC follows the GEOS number and RAM keeps its base page. Includes carousel-test. |
| `make renumber-test` | Trace [1551 device number limits](docs/devices.md#physical-renumbering) in py65 using TDISK and DOS ROM 318008-01. |
| `make archaeology` | Check DeskTop metadata and embedded TDISK, then trace the formatter and joystick in py65 with simulated I/O. |
| `make desktop-rebuild` | [Partial ca65 rebuild of DeskTop P/4](docs/desktop.md) from a local clean D64. Compare the entire CVT byte for byte. |
| `make carousel-test` | [Three icons and four drives](docs/desktop.md#three-icons-and-four-drives). Compare the Plus/4 prototype with the 1997 DeskTop128 patch in py65. Requires local ACME sources and a C128 CVT. |
| `make desktop-test` | py65 and c1541. [DeskTop search on A–D and swap conditions for C](docs/devices.md#desktop-plus4), [BAM conflict with color memory](docs/bam.md). |
| `make vlir` and `make geo-test` | Inspect local MagicDesk CVTs, measure Exomizer output and run GeoRAM routines in py65. |
| `make check` | Python 3, ca65 and ld65. Rebuild both drivers and boot code, verify SHA-256 and generate `build/*.overlay` and `build/common.bin`. Verify KERNAL JMP instructions against the tracked high fragment. |
| `make smoke` | Uses the included py65 1.2.0 core and high GEOS fragment. Tests one block, a read error, writing and the verify call. |
| `make vice` | ACME and the automatically built Pi1551 browser. Confirmed 254-byte read through ReadFile → U0 in xplus4. |
| `make tdisk` | Validate local USR records and extract 500 bytes of drive code to `build/tdisk-0400.bin`. |
| `make configure` | c1541 and local Area6510 D81. Extract the directory and nine CVTs into `build/configure/`. |

Keep Python assertions enabled. See the [source inventory](docs/sources.md) for paths, provenance and versions.
