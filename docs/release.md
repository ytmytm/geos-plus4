# GEOS 3.53 for Plus/4 — release notes

## What’s new since the original Plus/4 release

* **Four mixed drives on 64 KiB.** The original supported up to two 1551 drives on TCBM. GEOS now handles up to four drives across IEC and TCBM without a RAM expansion.
* **IEC drives.** Use a 1541, 1571 or 1581 with the Plus/4 turbo drivers. I also tested [JiffyDOS drive ROMs](drivers.md#jiffydos-drive-roms) for all three models in xplus4 with the 32 KiB cartridge in C0, C1 and C2.
* **Experimental SD2IEC support.** Boot a mounted D64, D71 or D81 with stock GEOS fastloader support and optional Hannes caching.
* **TCBM drives.** Keep the original 1551, use a Pi1551 in 1551 or compatible browser mode, or connect a TCBM2SD. Mix either protocol on the two parallel ports.
* **Boot from A, B, C or D.** Choose any detected boot drive from #8 through #11, even with no drive at #8. DeskTop handles four drives with three icons.
* **[AUTO_EXEC](rom.md#auto_exec) on the boot disk.** GEOS runs startup programs in directory order before DeskTop, including on Magic128. Use only trusted boot disks.
* **Magic Cart, 64 or 128 KiB.** Both sizes include every startup input driver. **Magic128 also embeds DeskTop** for even faster startup and return from applications. In [one PAL xplus4 test](rom.md#magic-cart-tests), DeskTop loaded about 64 times faster from ROM than from a 1541. You can start with a blank formatted disk.
* **Switch input drivers in DeskTop.** The original Plus/4 release shipped with only the built-in joystick. GEOS now includes seven drivers for the keyboard, joystick, 1351 mouse, KoalaPad, analog PC joystick, NST Amiga mouse and serial mouse. Choose one at startup or switch without restarting GEOS by selecting a driver from the open disk in DeskTop’s input menu. A soft restart can reuse the selected driver in RAM.
* **Hannes RAM expansion.** Use verified expansion memory for a RAM disk, a disk cache or both. Desk accessories can also use spare expansion memory for temporary storage.
* **Three memory mappings in every ROM archive.** Use the unsuffixed image on a stock Plus/4 or a standard Hannes. For 6502plus4 choose the `-6502plus4-512.bin` or `-6502plus4-256.bin` variant. I verified RAM1571 and RAM1541 respectively on hardware with the 32 KiB ROMs. I verified boot on the four new Magic Cart variants in VICE only. Expansion access can cause temporary bitmap noise.
* **Printer driver cache.** I added GEOS 128-style printer loading to all Hannes layouts. Select a printer once with the supplied SELECT PRINTER, then swap disks. The selector now shows the correct volume name on D81 as well.
* **Shared LRU disk cache.** Even when a disk image is larger than the available RAM, GEOS caches the sectors you actually read. When the pool fills, it replaces the least recently used sector across eligible drives. For example, a 256 KiB Plus/4 can cache 676 of a D81’s 3200 sectors.

**With any 32 KiB ROM or Magic64, you must use the `DESK TOP` supplied on this release’s boot disks.** The disk loader skips the original V2.0 and requires the paired V2.1. I patched it for input driver selection, C/D drive rotation and a reliable exit to BASIC with IEC drives. The original can [overwrite kernel code when displaying D](desktop.md#how-a-fourth-icon-overwrote-enterdesktop) or hang on exit. Replace old copies on any disk GEOS might search when returning from an application. It checks RAM disks first. Magic128 always uses the patched copy in ROM.

Keep the ROM installed. All versions require a recognized drive and a readable volume. All three 32 KiB ROMs load extra input drivers from the boot disk.

### Starting GEOS

Insert the matching disk or, on Magic128, any readable volume. Reset to BASIC. The startup message identifies the key for your ROM slot.

| Slot | Key | BASIC command |
|---|---|---|
| C0 in place of 3-PLUS-1 | F1 | `SYS1525` |
| C1 or Magic Cart | F2 | `SYS1578` |
| C2 | F3 | `SYS1546` |

Press the function key and then Return to execute the displayed SYS command. Starting GEOS overwrites the BASIC program. Setup detects drives and memory, then counts down for ten seconds. Press any key to stop the timer. **A–D** select the boot drive, **I** cycles input devices and **Return** starts GEOS. The standard ROM and Magic64 show the configuration and boot drive while DeskTop loads. Magic128 goes straight from the patterned background to DeskTop.

Setup remembers the last accepted choices in RAM. Without a usable saved selection it prefers BASIC’s last recognized device, then the lowest detected unit. After a soft reset, starting again from BASIC can reuse the verified kernel in RAM. Options → BASIC exits GEOS and clears that copy. See [reset and recovery](reset.md).

### Drives and DeskTop

| Drive | Medium in this build | Physical address |
|---|---|---|
| SD2IEC prototype | Pre-mounted D64, D71 or D81 | IEC #8–11, tested at #8 |
| IEC 1541 | D64 | #8–11 |
| IEC 1571 in double-sided mode | D71 | #8–11 |
| IEC 1581 | D81 | #8–11 |
| 1551 or Pi1551 in 1551 mode | 35-track disk or D64 | TCBM #8 or #9 |
| TCBM2SD or Pi1551 browser | Pre-mounted D64, D71 or D81 | TCBM #8 or #9 |

**SD2IEC setup.** Mount a working copy of GEOS.D64, GEOS.D71 or GEOS.D81 before starting the ROM. Setup displays the detected format. Press **S** to enable the shared cache if Hannes memory is available. After Next or Previous, reopen the disk before accessing files. Keep the same image format and disable caching for images with identical checked metadata. Restart setup when switching formats. The [GEOS fastloader](drivers.md#sd2iec-compatibility) requires firmware built with CONFIG_LOADER_GEOS. No firmware patch is required. All three formats passed simulated AVR and Plus/4 tests. Physical timing, firmware variants and SD card writes still need testing. Use disposable images.

The ROM supplies the turbo code, including TDISK for the 1551. Both parallel ports are detected independently. Two drives may use the same protocol or different ones.

**TCBM2SD and Pi1551.** Mount a D64, D71 or D81 before starting GEOS. The ROM never sends `CD`. GEOS assigns the driver to the device number at boot, so use only another image of the same format when switching images with the TCBM2SD buttons or Pi1551 interface. Wait until the drive is idle and reopen the disk in DeskTop after the change.

When booting from another drive, a detected [empty browser](drivers.md#empty-image-slot-on-tcbm2sd) stays available. A missing first block acknowledgement now returns a disk error on writes as well as reads.

GEOS has four slots, A–D (#8–11). DeskTop has three icons. With A, B and C present, drag C onto A or B, or press **Shift + Commodore + A** or **B**. With three drives this exchanges the two. With four, the fourth drive moves into C and the displaced drive goes to D. For example, dragging C onto A changes ABCD to CBDA. Keep IEC #16 free for the temporary address. TCBM devices keep their physical ports. If A, B or C is missing, **Shift + Commodore + A–D** selects a populated slot directly. See [DeskTop drive selection](desktop.md#restoring-the-lower-c-icon).

### Optional Hannes memory

**R** cycles through the RAM disk types that fit in memory and assigns the first free slot from B through D. **S** toggles a shared LRU sector cache. Both controls disappear without suitable expansion memory.

* With 256 KiB, choose RAM1541 or up to 676 cache sectors.
* With eight independent 64 KiB banks on a standard 512 KiB expansion, the eight-bank layout provides 1588 sectors, 905 with RAM1541 or 230 with RAM1571.
* With 1 MiB, choose RAM1541, RAM1571 or RAM1581. Even RAM1581 leaves 220 cache sectors. With no RAM disk, 3412 sectors are available.
* A soft reset can retain a matching RAM disk. Changing its type or starting with it disabled can destroy its contents. Save important files elsewhere.
* Desk accessories can save application memory in the expansion even with caching off. Without a usable pool GEOS uses its disk swap file.

The cache serves the 1541, 1551, 1571, 1581 and SD2IEC. Switching drives or returning from an application can reuse cached data. A physical header check may still cause disk activity. Writes drop only the addressed sector, even on a failed transfer. A header mismatch or detected disk change still clears that drive’s entries. TCBM2SD and RAM disks bypass the cache. **Disable caching if images can change silently with identical headers or before a written header is reread.** See [cache behavior and measurements](hannes.md#shared-shadow).

### Input

Setup identifies built-in choices with (ROM) and labels peripheral drivers with (SID), (NST) or (ACIA). The boot summary uses the same labels.

Select **KEYBOARD** at startup on any cartridge for a built-in pointer. Hold **Ctrl** and move with the cursor keys. **Ctrl + Space** clicks. All seven drivers are also available as files in DeskTop.

The default **JOYSTICK 1+2** driver reads both native ports at once and takes over if loading fails. Use the paired DeskTop to switch drivers from its input menu. Replacing the driver requires its file on the open disk. Setup hides SERIAL MOUSE without a detected 6551 ACIA. AMIGA MOUSE needs the NST interface and works independently of the ACIA. Both drivers are experimental. Use `make amiga` or `make serial` for motion and left clicks in patched xplus4. Physical hardware remains untested. The SID cartridge profile adds a 1351 mouse, KoalaPad and analog PC joystick. See [input hardware and emulator options](input.md#sid-cartridge-prototype).

For [PC JOY](input.md#pc-joystick-adapter), press **K** and confirm center, left, right, up and down with either fire button. Calibration returns to setup. Start with PC JOY selected to save eight bytes in the existing `PC JOY` driver on the selected writable disk. Both Magic Carts read those settings on a fresh install. Without the file they assume center (128, 128) and full travel (0–255) on each axis. A new calibration then stays in RAM. GEOS creates no file.

## Alternative desktop builds

I also ported [TopDesk](topdesk.md) and [DeskTop 2.2](desktop22.md) in English. TopDesk opens two directory windows and shows four drive icons. DeskTop 2.2 keeps the classic eight-file pages, the A/B/C icons and the fourth-drive rotation. Both editions have their own ROMs and boot disks. The bundled applications and desk accessories retain their original languages.

## DeskTop on release disks

See the [release checklist](publishing.md) for all four ZIPs and their checksums.

Build the ROM and disks together with `make pair` using the [local source files](sources.md). Verify with `sha256sum -c build/pair.sha256`. Keep working copies separate from the generated files.

* `build/geos.bin`, `build/geos-6502plus4-256.bin` and `build/geos-6502plus4-512.bin` each contain both 16 KiB halves. See the [linker map and space budget](rom.md#memory-map-and-reservations).
* For [Magic Cart](rom.md#magic-cart), run `make magiccart`. Use `build/magic128.bin` for a 27C010 or `build/magic64.bin` for a compatible four-bank implementation. Select the default $FDFE register. Launch xplus4 with `make magic` or `make magic MAGIC=64`.
* The [boot disks](boot-disks.md) all include the patched DeskTop, GeoPaint, GeoWrite, SELECT PRINTER and seven input drivers. D64 has 21 files, including MPS-803 SD, MPS-803 DD and MPS-801, with 48 blocks free. D71 has 55 files and 64 blocks free. D81 has 72 files and 1018 blocks free. Only D81 includes GEOS DEMO. I put DeskTop, GeoWrite and GeoPaint first, followed by the other applications, desk accessories, fonts, documents, data, miscellaneous files, input drivers and printer drivers. I restored the original 3.53 colors with the matching Preferences and Pad Color Pref files. To keep every file [visible in DeskTop](desktop.md#why-desktop-showed-only-144-files-on-d81), I included only the 17 printer drivers from the first two disks on D71 and D81. See the [comparison of copies](boot-disks.md#differences-between-copies).
* `build/input/*.cvt` contains the seven Plus/4 input files. The [builder](../tools/input-files.py) reads back all seven on each format and checks the directory entry, info block and code.

Use this DeskTop on return volumes for the standard ROM and Magic64. The original can overwrite kernel code when displaying D and hang when leaving for BASIC with an IEC partner. Data disks need no system files.

## Verification and release limits

The following results describe emulator tests. See the [source inventory](sources.md) for the original material used in this build.

| Evidence | Coverage |
|---|---|
| `make stage-check` | Reference byte checks, simulated driver I/O, BAM allocation, startup, switching, DeskTop and Hannes logic |
| `make sd2iec-test` | SD2IEC loader recognition, timed AVR transfers, simulated Next/Previous, DeskTop boot and reload, verification and BASIC return |
| [Magic Cart tests](rom.md#magic-cart-tests) | 64 KiB bank model, 128 KiB xplus4 image, drive switching, Hannes, reset, Pi1551 browser and SD2IEC. Physical cartridge testing is pending. |
| `make stage-vice` | xplus4 3.10 with true drives, BASIC keys and resets, two 1551s, IEC boot on D, native file operations, swaps, cache, RAM disks and warm starts |
| [Pi1551 backend tests](drivers.md#mixed-tcbm-pair) | Separate browser and emulated 1551 paths, including mixed ports and A → B → A reads |
| [Input tests](input.md#plus4-calibration) and [DeskTop copy](desktop.md#why-an-empty-d81-was-full-on-the-second-batch) | Injected input and file operations on disposable images |

Before publication, verify physical 1551, Pi1551 and Arduino firmware separately. Record the firmware, media, mounting method and drive configuration. Test drive-only resets, bus errors and interrupted swaps. Check SID input and Hannes bank aliases on real hardware. The standard ROM recognizes 256 KiB, 512 KiB and 1 MiB layouts. I tested 256 KiB and 1 MiB in stock xplus4 and the standard eight-bank layout in py65 and a local xplus4 build with bank bit 3 fixed high. The physical RAM1571 result covers the separate 6502plus4 mapping.

Use disposable disks for testing. Avoid whole-disk copy, erase and format on native volumes. The 1571 tests use double-sided media only. Brief TED color flashes can still occur during ROM access despite [lower-border synchronization](hannes.md#lower-border-start-for-rom-access).
