# GEOS ROMs for C0, C1, C2 and Magic Cart

## Starting from BASIC

`make cart` builds one 32768-byte `build/geos.bin` image from the [ca65 loader](../src/boot/cart.s) using the [ld65 layout](../src/boot/cart.cfg). `make pair` also builds [geos-6502plus4-256.bin](hannes.md#6502plus4-rom) and [geos-6502plus4-512.bin](hannes.md#6502plus4-512-kib-rom) for the same slots. The build requires Exomizer and the local files in the [source inventory](sources.md). The private ROM contains GEOS code. Insert the paired boot disk in an IEC 1541/1571/1581 #8–11 or 1551 #8–9 or mount a D64, D71 or D81 containing DeskTop on TCBM2SD or Pi1551 #8–9. The test uses a copy of geos_3_53-clean.d64 without GEOS KERNAL, GEOS BOOT or TDISK.

| ROM location | Key | BASIC command | Selector |
|---|---|---|---|
| C0, replacing 3-PLUS-1 | F1 | SYS1525 | $05 |
| C1, lower 32 KiB | F2 | SYS1578 | $0A |
| C2, upper 32 KiB | F3 | SYS1546 | $0F |

After reset Phoenix ($FC59) calls the type $09 installer at $8000. The low two bits of $FB distinguish slots. The installer writes a short RAM entry at $05F5, $062A or $060A and calls BASIC KEY ($FF49) via $FCFA. The key types a labeled command such as `SYS1578: GEOS`. Press Return to execute it. The installer prints a leading space followed by GEOS 3.53 ON KEY F1, F2 or F3 through CHROUT. An earlier build registered the key silently, leaving only the built-in 3-PLUS-1 announcement visible. `make phoenix-test` checks the BASIC screen and key after cold startup, soft reset and hard reset. Windows GTK3VICE 3.10 accepts the full 32 KiB C1 image with `-cart geos.bin`. Keep IRQs masked during ROM scanning. Enabling IRQs before Phoenix finished led to the BREAK monitor instead of BASIC. Addresses and keys follow Parobek conventions.

SYS selects both ROM halves and jumps to $8003. The loader moves helper code to $0700 and the first Exomizer SFX package to $1001. Starting GEOS overwrites the BASIC program. After restoring system ROM it runs the temporary [TCBM probes](devices.md#startup-probes-for-a-and-b) at $0A00. The 1551 and IEC paths upload their respective drive code before the jump to $100D (SYS4109).

The first SFX unpacks the booter to $0900, startup payload to $0B00, AUTO_EXEC scanner to $5C00, low KERNAL to $8C00 and common tail to $96D2. Even common.prg needs a PRG header. The [RAM check](reset.md#relaunch-from-basic) restores the input area and starts the second SFX only if the resident kernel fails verification. Both paths converge at $0700. The helper copies the selected overlay from ROM to $9000, restores system ROM and jumps to $0900. The linker limits startup code at $0700 to $0700–$07D8. I cache the selected 19-byte ASCII input label at $07C2–$07D4 across decompression. Setup converts the same label to TED screen codes. The summary keeps a padded Joystick (ROM) label when a disk driver fails to load. The Plus/4 KERNAL copies 12 bytes from $CFB3 into $07D9–$07E4 at $F3AC. OPEN uses this code at $F0E4 to fetch filename bytes. Overwriting it hung the first two-port probe during command transmission in VICE. DeskTop clears $FB at $51B6. The bridge saves the selector to $CEDB under ROM. The runtime switch uses a temporary stack-page bridge.

## GEOS C1 with Parobek VIA C2

The primary target remains a single 32 KiB ROM for one half of the TCBM2SD ROM or the internal 3-PLUS-1 sockets. This image expects both halves to be visible together.

Run `make parobek` or add `PAROBEK=1` to an input or drive profile, for example `make mouse1351-hannes-256k DRIVES=max PAROBEK=1`. Select **1. Normal reset** in Parobek, then press **F2** and **Return** in BASIC for GEOS. F1 retains 3-PLUS-1 and F3 selects Parobek.

With Parobek in C1 and GEOS in C2, normal reset clears the earlier GEOS greeting. In xplus4 I verified both key definitions and booted DeskTop with F3 followed by Return. Use `KEY` to list the definitions or type `SYS1546` directly.

The pinned xplus4 detaches the first cartridge when given separate `-c1` and `-c2` images. [The CRT builder](../tools/parobek-crt.py) packages the unchanged 32 KiB images as two banks with two CHIP records each. Use `-cartcrt build/parobek.crt -burstcart 1` to enable both ROMs and the VIA. The CRT includes headers and is for VICE only.

`make parobek-test` checks the visible BASIC banners and all eight KEY definitions in both ROM orders in PAL xplus4 3.10, calls the KERNAL function key handler at $DC2C for F2 or F3 and verifies the typed SYS command while BASIC waits for input. It then queues Return and checks DeskTop entry and MainLoop on a disposable 1541 D64. With 3-PLUS-1, GEOS and Parobek installed, the eight lengths at $055F–$0566 total 74 bytes. The strings occupy $0567–$05B0. I check the original SCNCLR, DSAVE", RUN, LIST and HELP definitions byte for byte, including Return where present. This exercises normal reset with the VIA present. Parobek fastload, parallel transfers and physical hardware remain untested.

### Tracking a damaged KEY table

With 3-PLUS-1 in C0, Parobek in C1 and GEOS in C2 I saw only the initial D of DSAVE" intact on hardware. Keys 6 and 7 also looked damaged. HELP survived. This happened after both normal reset and fastload installation. I could not reproduce it in PAL xplus4. With the stock BASIC and KERNAL, I captured these locations for the 14 bytes between D and HELP during a normal reset.

| Snapshot | KEY 1–3 lengths in hex | S of DSAVE through Return after LIST |
|---|---|---|
| Before GEOS, first entry to BASIC $B7C2 | 07 06 0A | $0586–$0593 |
| Before Parobek, second entry to $B7C2 | 07 06 0D | $0589–$0596 |
| Before 3-PLUS-1, C0 entry at $8000 | 07 10 0D | $0593–$05A0 |
| BASIC ready at $D90A | 12 10 0D | $059E–$05AB |

GEOS and Parobek both call $FF49 through $FCFA. In the VICE 317053-01 ROM I traced 3-PLUS-1 shifting the table one byte at a time with STA $0568,Y at $8082. It makes eleven passes to grow F1 from 7 to 18 bytes. In the final table I expect `12 10 0D 07 06 04 05 05` at $055F and `53 41 56 45 22 52 55 4E 0D 4C 49 53 54 0D` at $059E. Check the lengths before interpreting these addresses. A damaged string can move with the table.

## Magic Cart

The [C264 Magic Cart](https://github.com/msolajic/c264-magic-cart#hardware-description) exposes a single 16 KiB C1LO window at $8000–$BFFF. This build requires four consecutive banks starting at bank 0, reset to bank 0 and the default bank register at $FDFE. Other jumper settings require a different build. It uses the same boot disks and needs no Hannes memory.

* Run `make magiccart pair` for both Magic Cart sizes, all three memory mappings and the shared disks. Each size has an unsuffixed Hannes image and two variants ending in `-6502plus4-256.bin` or `-6502plus4-512.bin`. Verify with `sha256sum -c build/magic.sha256 build/pair.sha256`. Keep the cartridge installed during use.
* **Magic64** (`build/magic64.bin`) uses four banks. It needs the paired DESK TOP on disk. For xplus4 3.10, `make magic MAGIC=64` selects `magic64-vice.bin`, the same image padded to the emulator's 128 KiB minimum.
* **Magic128** (`build/magic128.bin`, eight banks for a 27C010) contains DeskTop. It needs a drive and a readable volume. An empty formatted D64 is sufficient. On TCBM2SD and Pi1551, mount the image before starting the ROM.
* Run `make magic` for Magic128 with joystick and 1541 A. Interactive profiles accept either size, for example `make mouse1351-hannes-256k DRIVES=max MAGIC=128`. The older `MAGIC=1` selects 128. Press **F2**, then **Return** or enter `SYS1578`.

### Bank layout

The [linker](../src/boot/magic.cfg) and [packer](../tools/magic.py) produce the following layout. File offsets refer to the final BIN without a load address. Each bank maps to $8000–$BFFF. See `build/magic.map` and `build/embedded/magic.map` and the corresponding .lbl files.

| Bank and size | BIN payload offsets | Window addresses | Contents | Free tail in bytes |
|---|---|---|---|---:|
| 0, 64 | $0000–$26F1 | $8000–$A6F1 | Phoenix entry, bridge, probes, menu, startup SFX and services | 6414 |
| 0, 128 | $0000–$2603 | $8000–$A603 | Includes DeskTop service | 6652 |
| 1, 64 | $4500–$71E3 | $8500–$B1E3 | Resident kernel SFX | 3612 |
| 1, 128 | $4500–$71CA | $8500–$B1CA | Kernel with ROM EnterDeskTop | 3637 |
| 2, both | $8500–$A342 | $8500–$A342 | ToBASIC, printer service and disk overlays | 7357 |
| 3, both | $C500–$D625 | $8500–$9625 | Drive uploads and five 368-byte input drivers | 10714 |
| 4, 128 | $10500–$13FFF | $8500–$BFFF | First 15104 bytes of record 0 | 0 |
| 5, 128 | $14500–$17E36 | $8500–$BE36 | Remaining 1742 bytes, file header and records 1–5 | 457 |
| 6–7, 128 | $18000–$1FFFF | Two full banks | Unused, filled with $FF | 32768 |

Free tails total 28097 bytes on Magic64 and 61585 bytes on Magic128. The latter includes two empty banks. Each additional bank using the [switching code](../src/boot/magic.inc) needs a $500-byte prefix. Populated banks mirror START (1068 or 1083 bytes) at $8000 so the instruction after each $FDFE write is present. The linker enforces the prefix limit.

The first SFX runs from $100D and enters RESUME at $1360. Cold startup stages the bank 1 SFX at $2001. A verified warm restart skips that copy. The boot bridge and stack-page service call $800A. Bank 2 supplies the selected disk overlay at $9000–$96D1 in RAM beneath the window. The common tail at $96D2 stays intact. The service restores bank 0 and returns X=0 for stack restoration. The Hannes bank register at $FD16 is independent.

[Input commands](../src/boot/embedded.inc) $41–$45 stage a driver from bank 3 at $1800 before installation at $FB80. The joystick is part of the kernel. The keyboard pointer is part of the startup SFX. Only [PC JOY calibration](input.md#pc-joystick-calibration-on-the-boot-disk) uses a disk file during input setup. DeskTop's manual input selector still reads files.

Magic128 calls $C071 at boot and on EnterDeskTop. Service $50 restores the file header at $8100 and record 0 at $1956–$5B23. DeskTop enters at $51A8. Services $51–$55 load the [other records](desktop.md#desktop-in-magic128) at $5B46. A disk copy never overrides this version.

### Magic Cart tests

* `make magic-test` checks the four-bank model in py65, including both SFX streams, upload buffers, bank returns, IRQ and stack restoration. PAL xplus4 3.10 runs both images with disposable disks. Tests include boot on D, four IEC drives and swaps, input selection and warm reset. Magic64 also exercises RAM disks, cache and media changes.
* The [embedded test](../tools/embedded-test.py) starts each extra driver on a DeskTop-only D64 with Magic64 and an empty formatted D64 with Magic128. With only GeoWrite on disk it verifies the six ROM records byte for byte, enters Help, starts GeoWrite and invokes EnterDeskTop at $C22C.
* On a 64 KiB PAL Plus/4 with a true-drive 1541 at #8, the same read-only DeskTop-only D64 and 1351 selected, $09E8 to $51A8 took about 34143896 cycles on Magic64 and 520044 on Magic128. This measures only DeskTop loading and excludes drive detection, setup, kernel decompression and the AUTO_EXEC scan.
* `make magic-pc-test` checks both sizes with the patched input emulator, writable and read-only media, missing profiles and soft restart.
* `make magic-tcbm-test` checks Magic128 with the pinned Pi1551 browser backend and a VICE 1551 in both A/B orders. `make sd2iec-test MAGIC=128` checks the AVR fastloader with mounted D64, D71 and D81 images, simulated Next/Prev, writes and verification.

These checks cover emulation. Physical latch timing, reset behavior and coexistence with other devices decoding $FDFE remain unverified.

## What must run before the first disk read?

The ROM includes drive detection and keyboard configuration. It needs no disk-based Configure program, input driver or expansion memory to select the [boot drive](devices.md#boot-from-basic). The ROM never sends `CD`. [Select the image on the device](devices.md#changing-media-on-tcbm2sd-and-pi1551) before booting.

### Capturing the boot number

On Plus/4 KERNAL 318004-05, SETLFS ($FFBA → $F413) stores X at FA ($AE). [`make boot-unit-test`](../tools/boot-unit-test.py) uses xplus4 3.10 with a single virtual disk per run and true drive emulation disabled. BASIC executed `LOAD"UNIT",n,1` followed by `SYS4608`. At $1200 the seven loaded bytes matched the test file and $AE held $08, $09, $0A and $0B in the four runs. This checks BASIC handoff only. It does not test physical bus detection, GEOS drivers or a standalone function key launch.

The loader saves FA before the first SETLFS. The bridge preserves the selected unit and transport across decompression. NUMDRV counts occupied slots at boot. A single drive at #11 remains D.

### Keyboard setup

[The menu](../src/boot/setup.s) opens after drive detection. The loader uses the [last accepted startup profile in RAM](reset.md#relaunch-from-basic). Without a valid profile it selects BASIC’s saved FA if ready, otherwise the lowest recognized device, and defaults to the built-in joystick. The PC JOY driver carries its [calibration](input.md#plus4-calibration) in its first data sector.

With no keyboard input the selected configuration starts after ten seconds. Pressing any key clears the countdown permanently for this visit, including after a redraw. The first key also works as a command. **A–D** select a detected boot drive directly. **I** changes input. **R** cycles [RAM drive](hannes.md#requesting-a-ram-disk) types in the first free slot from B to D. **S** toggles [the shared cache](hannes.md#shared-shadow). The menu shows the verified Hannes capacity. Without Hannes it hides both RAM drive and Cache rows. **Return** accepts immediately. Completing [PC JOY calibration](input.md#plus4-calibration) returns to setup with a pending save.

The title sits on TED row 1 (zero-based). Yellow marks keys, green marks values and the selected drive arrow. All ROM choices appear in cyan like the title. Disk input drivers use green. PC JOY adds **K** on row 17, separated from INPUT and RETURN by one empty row each. Cache, RAM drive and input values start in column 20. The countdown uses row 21 and the centered credit uses row 23 in the title color. Fixed labels rely on the initial screen clear. Changing fields overwrite their full width and calibration clears the sample row before restoring RETURN.

The timer polls all keyboard rows and counts TED raster wraps at $FF1C. Reaching line 288 identifies PAL. In xplus4 3.10, $FF07 read $08 for both standards. With C1 and a true-drive 1541 at #8, the monitor stopwatch from setupWait to menu acceptance measured 17767169 cycles in PAL and 17916720 in NTSC. Both runs reached DeskTop without input.

The loader blanks TED during staging and detection. Setup uses attributes at $6000 and characters at $6400 because the BASIC screen overlaps live startup code. The loader enables the display after drawing setup and blanks it again when the menu accepts the selection. Errors that require input temporarily restore the display. The loader restores $FF14, $FF15 and $FF19 before loading GEOS. The ld65 TEMP area at $0A00–$0FFF has 59 bytes free. `make setup-test` simulates both raster rates, active-low key contacts and cancellation on py65. `make ramdisk-test` captures the menu in build/ramdisk/setup.png and injects S, R and Return samples in xplus4.

### Boot handoff and input selection

The [bridge](../src/boot/cart.s) installs the disk overlay after decompression. The [booter](../reference/geos/geosboot.s) clears $8000–$8BFF, initializes the built-in joystick and sets one default drive. The bridge redirects JSR SetDevice at $0994 to initDrives, which publishes all configured slots and selects the boot unit before OpenDisk at $09A6. The [input loader](input.md#keyboard-only-startup) runs at $0E00 after OpenDisk and before TED is enabled. It uses $1800–$196F for a retained candidate, a ROM copy or a bounded file read. DeskTop can overwrite this buffer once installation finishes.

The [cartridge boot build](../src/boot/cart-boot.s) uses the obsolete disk reload entry at $0900–$0907 to set $C323 to $2B before jumping to $0924. Both screen initializations at $C332 now leave TED blank during the pattern fill and OpenDisk. The input and summary calls replace the credit call and string at $09B8–$09E7. I set the default clock to 2026-12-27 19:01 in the five bytes at $091F–$0923 (PRG offsets $0021–$0025). The booter copies them to $8516–$851A. The byte-checked reference build stays unchanged. After OpenDisk succeeds the loader installs the selected driver. On the standard ROM and Magic64 the [summary](../src/boot/summary.s) reads curDrive, displays the selected input and memory settings and lists A–D. The Cache field shows the shared capacity in sectors, OFF or N/A. Below the loading message, “Enhanced by YTM/Elysium in 2026” spans 243 pixels in the GEOS system font with BOLDON and OUTLINEON. PLAINTEXT restores the normal style. Magic128 skips the summary and calls $C3B6 directly to initialize the TED attributes while preserving the full 8000-byte $AA/$55 background. Its CONFIG segment at $1000–$106B holds only calibration code. On all builds the booter restores $3B at $C323, enables TED at $09C3, calls $0E03 to save any pending PC JOY calibration and starts the directory scan. With no startup programs, execution continues at $09E8 for GetFile or the Magic128 ROM loader. The screen fill at $C332 overwrites $6000, so that range cannot hold code needed during GetFile. The summary is disposable once loading starts.

### AUTO_EXEC

I followed the [GEOS 64 startup convention](https://github.com/mist64/geos/blob/617efdc7191eda14eaf699d317e66d5bda68c039/kernal/start/start64.s#L174-L217). The [scanner](../src/boot/autoexec.s) runs once per ROM launch on the selected boot drive, including Magic128. Get1stDirEntry supplies the first directory block for the active format. The scanner follows the sector links in order, ignoring the DeskTop border. It considers closed USR files with GEOS directory type 14, including locked files. A read error ends the scan.

Keep the load address, end address and entry point in $0400–$4FFF. The scanner skips headers outside this range. Reserve $5000–$5FFF for startup and leave the back buffer at $6000 intact. In `build/cart-boot.bin.auto.prg`, offsets $0000–$0001 encode the load address and offsets $0002–$00D5 run at $5C00–$5CD3. The first SFX installs this code after the 1551 upload buffer at $5C06 has served its purpose.

The scanner saves the boot unit, directory sector and entry offset above application RAM. It redirects EnterDeskTop at $C22C and calls LdApplic. Finish each program with `JMP EnterDeskTop`. The continuation reopens the boot drive, rereads the sector and advances past the saved entry. After the last program it restores the jump to $C05D and enters DeskTop. Neither application exit nor the GEOS warm handler repeats the scan.

I used `make autoexec-test` in PAL xplus4 3.10 with A absent and a read-only test disk on B. The 32 KiB ROM ran with a 1551, 1571 and 1581 on D64, D71 and D81 respectively. Both Magic sizes ran with a 1551. The [test](../tools/autoexec-test.py) installs Z-FIRST before A-SECOND on disposable copies only. Both programs overwrite $09E8. The monitor checks their entry points in order and verifies three DeskTop launches, including explicit calls to $C22C and $CEC1.

## Memory map and reservations

Inclusive ranges from build/cart.map. ROM file offset equals CPU read address minus $8000. BRIDGE, PROBE and MENU have separate execution addresses. ROM and underlying RAM are distinct.

| CPU read address | Bytes | Contents |
|---|---:|---|
| $8000–$8404 | 1029 | Header, KEY, SYS, loader, missing DeskTop dialog and runtime service at $800A |
| $8405–$84C6 | 194 | BRIDGE, runs at $0700–$07C1 |
| $84C7–$8A3C | 1398 | PROBE, runs at $0A00–$0F75 |
| $8A3D–$96C6 | 3210 | MENU, runs at $6800–$7489 |
| $96C7–$A5C7 | 3841 | Startup SFX excluding the PRG header |
| $A5C8–$D2AB | 11492 | Resident kernel SFX excluding the PRG header |
| $D2AC–$D374 | 201 | ToBASIC and printer transfers |
| $D375–$E129 | 3509 | Shared TCBM fragments, native U0 transport, installers and 500 bytes of TDISK |
| $E12A–$E88F | 1894 | D64 IEC installer, 856 host bytes and 1000 bytes of 1541 drive code |
| $E890–$F16C | 2269 | IEC 1571 installer, 1746 host bytes and 475 drive bytes |
| $F16D–$F70C | 1440 | IEC 1581 installer, 609 host bytes and 575 drive bytes |
| $F70D–$FAE1 | 981 | RAM disk installers, D64 and shared D71/D81 transport |
| $FAE2–$FBF5 | 276 | SHADOW, bank installer and index initialization |
| $FBF6–$FBFF | **10** | Unallocated |
| $FC00–$FFFF | 1024 | Excluded |

With ROM enabled, page $FC exposes system KERNAL and $FD00–$FF3F is I/O. Exclude $FF40–$FFFF for simplicity and to avoid vectors. This leaves 31744 contiguous bytes.

[The cache](hannes.md) uses expansion RAM for its manager, sectors and metadata. The RAM disk baseline is [Configure R](configure-vlir.md) record 5. The Hannes probe and formatter run in PROBE.

ROM capacity leaves the active $9000 code limit at 1746 bytes. Startup and SetDevice share the same runtime installers.

### Sharing transport and packing startup code

The 1581 installer copies $904C–$92BC from the 1571 image. The build compares all 625 bytes of that range in the independently assembled overlays. I also copy $92DA–$94D9 from the 1571 to $92BD–$94BC and generate corrections for 36 differing bytes. That saves another 332 bytes. SetDevice still restores the full overlay directly from ROM.

The first ld65 pass omits the startup SFX and emits build/prelink.bin.boot.prg with a two-byte $0B00 load address for Exomizer. The final link includes both SFX images and must produce an identical build/geos.bin.boot.prg. These PRGs are build intermediates. The cartridge contains the compressed data. The keyboard menu and hardware probes run before unpacking.

| PRG file offset | RAM after unpacking | Use |
|---|---|---|
| $0002–$0301 | $0B00–$0DFF | CACHECODE below the Hannes window, copied to $F400–$F6FF in each participating bank |
| $0302–$04EE | $0E00–$0FEC | INPUTLOAD validates and installs the selected input driver |
| $04EF–$0501 | $0FED–$0FFF | Padding to CONFIG |
| $0502–$0796 | $1000–$1294 | CONFIG executes in place for the summary and calibration save |
| $0797–$0861 | $1295–$135F | Padding to RESUME |
| $0862–$0B35 | $1360–$1633 | RESUME verifies the resident kernel and restores the input area |

The booter ends at $0A24. BOOTCFG has 460 bytes free through $17FF. The startup SFX stages at $1001–$1F01. The resident SFX stages at $2001–$4CE4 only after drive uploads finish, when the 1571 upload buffer at $4B06 is disposable. The menu has 886 bytes left in the $6800–$77FF linker region. The 1581 buffer starts at $7B06.

The sprite collision fix costs 48 ROM bytes compared with 637442b. Run `make vlir` to check the stored fragments and unused ROM tail. See build/cart.map and build/desktop.map for ROM and resident addresses.

The IEC pair tables and sampling routine occupy $C010–$C03F and $C040–$C053 in the compressed kernel (offsets $00D2 and $0102 of high.prg). The DeskTop platform check uses $C054–$C05C. The [dialog helper](desktop.md#why-dragging-an-icon-could-crash-iec) now runs inline at $C08F. IEC transaction state occupies $FFE8–$FFEC immediately after the second sprite background. The startup profile occupies $FFED–$FFF5. The D64 overlay has seven bytes of tail padding and the shared native transport has one byte before $92BD.

An experiment put M-E startup code in RAM under ROM at $FF40. In xplus4 a store at $8E1C overwrote $FF4F before DeskTop MainLoop. A second EnterTurbo then executed BRK. The [current gateway](drivers.md#installation-and-transport) runs from low cartridge ROM and leaves this pointer workspace alone.

## Verification

Run `make vice-build` then `make cart-test`. The [VICE test](../tools/cart-test.py) mounts the same ROM via -functionlo/-functionhi (16 KiB each), -c1 and -c2 with a fresh copy of GEOS.D64 mounted as BOOT.D64 in the Pi1551 backend from BASIC before each launch. It checks KEY length and text in BASIC and sets $055D/$055E as KERNAL routine $DC2C would. The system reads the command itself. The test skips the physical keypress.

At $0900 the test compares every segment and the active overlay byte for byte, accounting for the selector at $CEDB and the hook operand at $0995. The C2 test switches A → B → A after reaching MainLoop and compares both overlays and the common tail. It checks the DeskTop P/4 V2.0 header at $51A8 and curDrive=8 in MainLoop at $C2F6. In C0 the monitor also calls $C22C and checks reentry with the same header. In C1 it tests the [RAM RESET and ToBASIC paths](reset.md). Logs and dumps go to build/c0, build/c1 and build/c2. Writes, GUI interaction after startup, physical TED and Arduino remain untested.

## Calling drivers

See [the driver storage table](architecture.md#finding-the-bytes-in-a-rom-dump) for the corresponding BIN offsets across all three cartridge images.

The [resident switch](drivers.md#first-resident-switch) copies the selected driver to $9000–$96D1 and preserves the common tail. All four slots share that space. The cartridge must remain installed so that SetDevice can replace the active overlay after a disk change.

After STA $FF3E the CPU cannot read diskBlkBuf at $8000, curDirHead at $8200, curDrive at $8489, the vectors at $9000 or the GEOS jump table in RAM. Writes still reach RAM. A stack-page bridge handles the mapping changes and restores RAM before returning to GEOS.

### Sharing D64 code in ROM

IEC 1541 and RAM1541 start from the TCBM2SD template. IEC replaces $9000–$90FF, $923E–$933D and $957A–$96D1. RAM1541 fills the gaps with NOPs and copies only four live spans. Profiles 1/13, 9/14 and 10/15 share the corresponding D64, D71 and D81 overlays byte for byte. The active profile selects the M-E address and whether the drive accepts the sensor query. The [SetDevice test](../tools/device-test.py) compares the installed overlays byte for byte with their standalone ld65 outputs for every cartridge selector and both IRQ states.
