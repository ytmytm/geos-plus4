# GEOS ROMs for C0, C1, C2 and Magic Cart

## Starting from BASIC

`make cart` builds one 32768-byte `build/geos.bin` image from the [ca65 loader](../src/boot/cart.s) using the [ld65 layout](../src/boot/cart.cfg). It requires Exomizer and the local files in the [source inventory](sources.md). The private ROM contains GEOS code. Insert the paired boot disk in an IEC 1541/1571/1581 #8–11 or 1551 #8–9 or place GEOS.D64 containing DeskTop in the startup directory on TCBM2SD #8–9. The test uses a copy of geos_3_53-clean.d64 without GEOS KERNAL, GEOS BOOT or TDISK.

| ROM location | Key | BASIC command | Selector |
|---|---|---|---|
| C0, replacing 3-PLUS-1 | F1 | SYS1525 | $05 |
| C1, lower 32 KiB | F2 | SYS1578 | $0A |
| C2, upper 32 KiB | F3 | SYS1546 | $0F |

After reset Phoenix ($FC59) calls the type $09 installer at $8000. The low two bits of $FB distinguish slots. The installer writes a short RAM entry at $05F5, $062A or $060A and calls BASIC KEY ($FF49) via $FCFA. The definition includes SYS and Return. The installer prints a leading space followed by GEOS 3.53 ON KEY F1, F2 or F3 through CHROUT. An earlier build registered the key silently, leaving only the built-in 3-PLUS-1 announcement visible. `make phoenix-test` checks the BASIC screen and key after cold startup, soft reset and hard reset. Windows GTK3VICE 3.10 accepts the full 32 KiB C1 image with `-cart geos.bin`. Keep IRQs masked during ROM scanning. Enabling IRQs before Phoenix finished led to the BREAK monitor instead of BASIC. Addresses and keys follow Parobek conventions.

SYS selects both ROM halves and jumps to $8003. The loader moves helper code to $0700 and the first Exomizer SFX package to $1001. There is no planned return to the BASIC program. After restoring system ROM it runs the temporary [TCBM probes](devices.md#startup-probes-for-a-and-b) at $0A00. It sends CD:GEOS.D64 only for the selected TCBM2SD. The 1551 and IEC paths upload their respective drive code before the jump to $100D (SYS4109). A failed TCBM2SD mount returns to keyboard selection with the DOS status when available.

The first SFX unpacks the booter to $0900, startup payload to $0B00, low KERNAL to $8C00 and common tail to $96D2. Even common.prg needs a PRG header. The [RAM check](reset.md#relaunch-from-basic) restores the input area and starts the second SFX only if the resident kernel fails verification. Both paths converge at $0700. The helper copies the selected overlay from ROM to $9000, restores system ROM and jumps to $0900. The linker limits startup code at $0700 to $0700–$07D8. The Plus/4 KERNAL copies 12 bytes from $CFB3 into $07D9–$07E4 at $F3AC. OPEN uses this code at $F030 to fetch filename bytes. Overwriting it hung the first two-port probe during command transmission in VICE. DeskTop clears $FB at $51B6. The bridge saves the selector to $CEDB under ROM. The runtime switch uses a temporary stack-page bridge.

## GEOS C1 with Parobek VIA C2

The primary target remains a single 32 KiB ROM for one half of the TCBM2SD ROM or the internal 3-PLUS-1 sockets. This image expects both halves to be visible together.

Run `make parobek` or add `PAROBEK=1` to an input or drive profile, for example `make mouse1351-hannes-256k DRIVES=max PAROBEK=1`. Select **1. Normal reset** in Parobek, then press **F2** in BASIC for GEOS. F1 retains 3-PLUS-1 and F3 selects Parobek.

The pinned xplus4 detaches the first cartridge when given separate `-c1` and `-c2` images. [The CRT builder](../tools/parobek-crt.py) packages the unchanged 32 KiB images as two banks with two CHIP records each. Use `-cartcrt build/parobek.crt -burstcart 1` to enable both ROMs and the VIA. The CRT includes headers and is for VICE only.

`make parobek-test` checks the three BASIC banners and key definitions in PAL xplus4 3.10, launches F2 and checks DeskTop entry and MainLoop on a disposable 1541 D64. This exercises normal reset with the VIA present. Parobek fastload, parallel transfers and physical hardware remain untested.

## Magic Cart

The [C264 Magic Cart](https://github.com/msolajic/c264-magic-cart#hardware-description) exposes a single 16 KiB C1LO window at $8000–$BFFF. This build requires four consecutive banks starting at bank 0, reset to bank 0 and the default bank register at $FDFE. Other jumper settings require a different build. It uses the same boot disks and needs no Hannes memory.

* Run `make magiccart pair` for both ROMs and the shared disks. Verify with `sha256sum -c build/magic.sha256 build/pair.sha256`. Keep the cartridge installed during use.
* **Magic64** (`build/magic64.bin`) uses four banks. It needs the paired DESK TOP on disk. For xplus4 3.10, `make magic MAGIC=64` selects `magic64-vice.bin`, the same image padded to the emulator's 128 KiB minimum.
* **Magic128** (`build/magic128.bin`, eight banks for a 27C010) contains DeskTop. It needs a drive and a readable volume. An empty formatted D64 is sufficient. The [TCBM2SD mount step](#what-must-run-before-the-first-disk-read) still applies.
* Run `make magic` for Magic128 with joystick and 1541 A. Interactive profiles accept either size, for example `make mouse1351-hannes-256k DRIVES=max MAGIC=128`. The older `MAGIC=1` selects 128. Press **F2** or enter `SYS1578`.

### Bank layout

The [linker](../src/boot/magic.cfg) and [packer](../tools/magic.py) produce the following layout. File offsets refer to the final BIN without a load address. Each bank maps to $8000–$BFFF. See `build/magic.map` and `build/embedded/magic.map` and the corresponding .lbl files.

| Bank and size | BIN payload offsets | Window addresses | Contents | Free tail in bytes |
|---|---|---|---|---:|
| 0, 64 | $0000–$2367 | $8000–$A367 | Phoenix entry, bridge, probes, menu, startup SFX and services | 7320 |
| 0, 128 | $0000–$2284 | $8000–$A284 | Includes DeskTop service | 7547 |
| 1, 64 | $4500–$71E6 | $8500–$B1E6 | Resident kernel SFX | 3609 |
| 1, 128 | $4500–$71CB | $8500–$B1CB | Kernel with ROM EnterDeskTop | 3636 |
| 2, both | $8500–$A5A4 | $8500–$A5A4 | TCBM, IEC and RAM disk overlays and installers | 6747 |
| 3, both | $C500–$D625 | $8500–$9625 | Drive uploads and five 368-byte input drivers | 10714 |
| 4, 128 | $10500–$13FFF | $8500–$BFFF | First 15104 bytes of record 0 | 0 |
| 5, 128 | $14500–$17E06 | $8500–$BE06 | Remaining 1742 bytes, file header and records 1–5 | 505 |
| 6–7, 128 | $18000–$1FFFF | Two full banks | Unused, filled with $FF | 32768 |

Free tails total 28390 bytes on Magic64 and 61917 bytes on Magic128. The latter includes two empty banks. Each additional bank using the [switching code](../src/boot/magic.inc) needs a $500-byte prefix. Populated banks mirror START (1084 or 1099 bytes) at $8000 so the instruction after each $FDFE write is present. The linker enforces the prefix limit.

The first SFX runs from $100D and enters RESUME at $1360. Cold startup stages the bank 1 SFX at $2001. A verified warm restart skips that copy. The boot bridge and stack-page service call $800A. Bank 2 supplies the selected disk overlay at $9000–$96D1 in RAM beneath the window. The common tail at $96D2 stays intact. The service restores bank 0 and returns X=0 for stack restoration. The Hannes bank register at $FD16 is independent.

[Input commands](../src/boot/embedded.inc) $41–$45 stage a driver from bank 3 at $1800 before installation at $FB80. The joystick is part of the kernel. Only [PC JOY calibration](input.md#pc-joystick-calibration-on-the-boot-disk) uses a disk file during input setup. DeskTop's manual input selector still reads files.

Magic128 calls $C071 at boot and on EnterDeskTop. Service $50 restores the file header at $8100 and record 0 at $1956–$5B23. DeskTop enters at $51A8. Services $51–$55 load the [other records](desktop.md#desktop-in-magic128) at $5B46. A disk copy never overrides this version.

### Magic Cart tests

* `make magic-test` checks the four-bank model in py65, including both SFX streams, upload buffers, bank returns, IRQ and stack restoration. PAL xplus4 3.10 runs both images with disposable disks. Tests include boot on D, four IEC drives and swaps, input selection and warm reset. Magic64 also exercises RAM disks, cache and media changes.
* The [embedded test](../tools/embedded-test.py) starts each extra driver on a DeskTop-only D64 with Magic64 and an empty formatted D64 with Magic128. With only GeoWrite on disk it verifies the six ROM records byte for byte, enters Help, starts GeoWrite and invokes EnterDeskTop at $C22C.
* On a 64 KiB PAL Plus/4 with a true-drive 1541 at #8, the same read-only DeskTop-only D64 and 1351 selected, $09E8 to $51A8 took about 34060800 cycles on Magic64 and 533464 on Magic128. This measures only DeskTop loading and excludes drive detection, setup and kernel decompression.
* `make magic-pc-test` checks both sizes with the patched input emulator, writable and read-only media, missing profiles and soft restart.
* `make magic-tcbm-test` checks Magic128 with the pinned Pi1551 browser backend and a VICE 1551 in both A/B orders. `make sd2iec-test MAGIC=128` checks the AVR fastloader with mounted D64, D71 and D81 images, simulated Next/Prev, writes and verification.

These checks cover emulation. Physical latch timing, reset behavior and coexistence with other devices decoding $FDFE remain unverified.

## What must run before the first disk read?

The ROM includes drive detection and keyboard configuration. It needs no disk-based Configure program, input driver or expansion memory to select the [boot drive](devices.md#boot-from-basic). Only a recognized TCBM2SD receives the mount command.

### Capturing the boot number

On Plus/4 KERNAL 318004-05, SETLFS ($FFBA → $F413) stores X at FA ($AE). [`make boot-unit-test`](../tools/boot-unit-test.py) uses xplus4 3.10 with a single virtual disk per run and true drive emulation disabled. BASIC executed `LOAD"UNIT",n,1` followed by `SYS4608`. At $1200 the seven loaded bytes matched the test file and $AE held $08, $09, $0A and $0B in the four runs. This checks BASIC handoff only. It does not test physical bus detection, GEOS drivers or a standalone function key launch.

The loader saves FA before the first SETLFS. The bridge preserves the selected unit and transport across decompression. NUMDRV counts occupied slots at boot. A single drive at #11 remains D.

### Keyboard setup

[The menu](../src/boot/setup.s) opens after drive detection. The loader uses the [last accepted startup profile in RAM](reset.md#relaunch-from-basic). Without a valid profile it selects BASIC’s saved FA if ready, otherwise the lowest recognized device, and defaults to the built-in joystick. The PC JOY driver carries its [calibration](input.md#plus4-calibration) in its first data sector.

With no keyboard input the selected configuration starts after ten seconds. Pressing any key clears the countdown permanently for this visit, including after a redraw. The first key also works as a command. **A–D** select a detected boot drive directly. **I** changes input. **R** cycles [RAM drive](hannes.md#requesting-a-ram-disk) types in the first free slot from B to D. **S** toggles [the shared cache](hannes.md#shared-shadow). The menu shows the verified Hannes capacity. Without Hannes it hides both RAM drive and Cache rows. **Return** accepts immediately. Completing [PC JOY calibration](input.md#plus4-calibration) returns to setup with a pending save. On a TCBM2SD mount error, setup waits for a retry or a different boot device without restarting the timer.

The title sits on TED row 1 (zero-based). Yellow marks keys, green marks values and the selected drive arrow. All ROM choices appear in cyan like the title. Disk input drivers use green. PC JOY adds **K** on row 17, separated from INPUT and RETURN by one empty row each. Cache, RAM drive and input values start in column 20. The countdown uses row 21 and the centered credit uses row 23 in the title color. Fixed labels rely on the initial screen clear. Changing fields overwrite their full width and calibration clears the sample row before restoring RETURN.

The timer polls all keyboard rows and counts TED raster wraps at $FF1C. Reaching line 288 identifies PAL. In xplus4 3.10, $FF07 read $08 for both standards. With C1 and a true-drive 1541 at #8, the monitor stopwatch from setupWait to mountSelected measured 17767169 cycles in PAL and 17916720 in NTSC. Both runs reached DeskTop without input.

The loader blanks TED during staging and detection. Setup uses attributes at $6000 and characters at $6400 because the BASIC screen overlaps live startup code. The loader enables the display after drawing setup and blanks it again when the menu accepts the selection. Errors that require input temporarily restore the display. The loader restores $FF14, $FF15 and $FF19 before loading GEOS. The ld65 TEMP area at $0A00–$0FFF has 40 bytes free. `make setup-test` simulates both raster rates, active-low key contacts and cancellation on py65. `make ramdisk-test` captures the menu in build/ramdisk/setup.png and injects S, R and Return samples in xplus4.

### Boot handoff and input selection

The [bridge](../src/boot/cart.s) installs the disk overlay after decompression. The [booter](../reference/geos/geosboot.s) clears $8000–$8BFF, initializes the built-in joystick and sets one default drive. The bridge redirects JSR SetDevice at $0994 to initDrives, which publishes all configured slots and selects the boot unit before OpenDisk at $09A6. The [input loader](input.md#keyboard-only-startup) runs at $0E00 after OpenDisk and before TED is enabled. It uses $1800–$196F for a retained candidate, a ROM copy or a bounded file read. DeskTop can overwrite this buffer once installation finishes.

The [cartridge boot build](../src/boot/cart-boot.s) uses the obsolete disk reload entry at $0900–$0907 to set $C323 to $2B before jumping to $0924. Both screen initializations at $C332 now leave TED blank during the pattern fill and OpenDisk. The input and summary calls replace the credit call and string at $09B8–$09E7. The byte-checked reference build stays unchanged. After OpenDisk succeeds the loader installs the selected driver. On the standard ROM and Magic64 the [summary](../src/boot/summary.s) reads curDrive, displays the selected input and memory settings and lists A–D. The Cache field shows the shared capacity in sectors, OFF or N/A. Below the loading message, “Enhanced by YTM/Elysium in 2026” spans 243 pixels in the GEOS system font with BOLDON and OUTLINEON. PLAINTEXT restores the normal style. Magic128 skips the summary and calls $C3B6 directly to initialize the TED attributes while preserving the full 8000-byte $AA/$55 background. Its CONFIG segment at $1000–$106B holds only calibration code. On all builds the booter restores $3B at $C323, enables TED at $09C3, calls $0E03 to save any pending PC JOY calibration and reaches $09E8 for GetFile or the Magic128 ROM loader. The screen fill at $C332 overwrites $6000, so that range cannot hold code needed during GetFile. The summary is disposable once loading starts.

### Alternative with the system on disk

The Plus/4 system KERNAL can load a plain CBM PRG before GEOS exists. Use SETNAM ($FFBD), SETLFS ($FFBA) and LOAD ($FFD5) from low RAM with the system ROM visible. A GEOS VLIR record needs a separate reader. This first file could contain the whole compressed system or a small setup program. Validate the load result, size and entry point before transferring control. A setup program run before Exomizer must explicitly carry its decisions across decompression and the booter's RAM clear. Loading Configure after OpenDisk avoids that extra handoff.

**Local experiment, C0 only.** A temporary build omitted the embedded SYSTEM and copySystem. The RAM bridge selected the system ROM and called LOAD with A=0, logical file 1, device 8, secondary address 1 and filename GEOSSYS. The PRG starts with $01 $10. Its 12956 payload bytes load at $1001–$429C. Execution starts at $100D. The bridge then follows the existing SFX return path at $0700. This experiment used a fixed filename and stopped on load error. It did not implement the recovery menu or change the default ROM.

| Test | Result |
|---|---|
| VICE 3.10 xplus4, Pi1551 browser backend #8, C0, GEOSSYS copied from build/system.prg alongside a temporary GEOS.D64 | LOAD before CD:GEOS.D64 matched all 12956 bytes. At $0900 the decompressed segments and TCBM2SD overlay matched. DeskTop reached $51A8, MainLoop $C2F6 and EnterDeskTop $C22C returned to $51A8. |
| Same backend, PRG inside a mounted copy of the clean D64 | The GEOS.SYS trial returned from LOAD without reaching $100D. A GEOSSYS trial with IRQ enabled also failed to reach $100D. The cause is unresolved. |
| VICE true-drive trials with GEOSSYS on D64, 1541 and 1551 at #8, VICE 3.8 | Neither reached $100D before the cycle limit. Reading GEOSSYS back with c1541 matched the original PRG. These trials do not establish hardware behavior. |

The successful variant keeps the **system PRG outside the image**. It proves a useful adapter-specific fallback. Booting solely from a physical disk or mounted image via LOAD remains unverified. No Arduino firmware or physical drive was tested.

The experimental ld65 map in `build/load/root/cart.map` places START at $8000–$80D1 and BRIDGE at $80D2–$8138 (execution $0700–$0766). The last reservation ends at $C650. That leaves **13743 bytes** at $C651–$FBFF, including no budget yet for recovery or device selection. The default map below is unchanged.

## Memory map and reservations

Inclusive ranges from build/cart.map. ROM file offset equals CPU read address minus $8000. BRIDGE and PROBE have separate execution addresses. ROM and underlying RAM are distinct.

| CPU read address | Bytes | Contents |
|---|---:|---|
| $8000–$8414 | 1045 | Header, KEY, SYS, loader, missing DeskTop dialog and runtime service at $800A |
| $8415–$84C7 | 179 | BRIDGE, runs at $0700–$07B2 |
| $84C8–$8A9F | 1496 | PROBE, runs at $0A00–$0FD7 |
| $8AA0–$94D5 | 2614 | MENU, runs at $6800–$7235 |
| $94D6–$A24F | 3450 | Startup SFX excluding the PRG header |
| $A250–$CF36 | 11495 | Resident kernel SFX excluding the PRG header |
| $CF37–$DECE | 3992 | Two 1746-byte TCBM overlays and 500 bytes of TDISK |
| $DECF–$E634 | 1894 | D64 IEC installer, 856 host bytes and 1000 bytes of 1541 drive code |
| $E635–$EF18 | 2276 | IEC 1571 installer, 1746 host bytes and 475 drive bytes |
| $EF19–$F604 | 1772 | IEC 1581 installer, 1121 host bytes and 575 drive bytes |
| $F605–$F9D1 | 973 | RAM disk installers, D64 and shared D71/D81 transport |
| $F9D2–$FACB | 250 | SHADOW, bank installer and index initialization |
| $FACC–$FBFF | **308** | Unallocated |
| $FC00–$FFFF | 1024 | Excluded |

With ROM enabled, page $FC exposes system KERNAL and $FD00–$FF3F is I/O. Exclude $FF40–$FFFF for simplicity and to avoid vectors. This leaves 31744 contiguous bytes.

[The cache](hannes.md) uses expansion RAM for its manager, sectors and metadata. The RAM disk baseline is [Configure R](configure-vlir.md) record 5. The Hannes probe and formatter run in PROBE.

ROM capacity leaves the active $9000 code limit at 1746 bytes. Startup and SetDevice share the same runtime installers.

### Sharing transport and packing startup code

The 1581 installer copies $904C–$92BC from the 1571 image. The build compares all 625 bytes of that range in the independently assembled overlays. The split copy costs 21 extra bytes, saving 604. SetDevice still restores the full overlay directly from ROM.

The first ld65 pass omits the startup SFX and emits build/prelink.bin.boot.prg with a two-byte $0B00 load address for Exomizer. The final link includes both SFX images and must produce an identical build/geos.bin.boot.prg. These PRGs are build intermediates. The cartridge contains the compressed data. The keyboard menu and hardware probes run before unpacking.

| PRG file offset | RAM after unpacking | Use |
|---|---|---|
| $0002–$0301 | $0B00–$0DFF | CACHECODE below the Hannes window, copied to $F400–$F6FF in each participating bank |
| $0302–$0406 | $0E00–$0F04 | INPUTLOAD validates and installs an optional disk driver |
| $0407–$0501 | $0F05–$0FFF | Padding to CONFIG |
| $0502–$079D | $1000–$129B | CONFIG executes in place for the summary and calibration save |
| $079E–$0861 | $129C–$135F | Padding to RESUME |
| $0862–$0B2C | $1360–$162A | RESUME verifies the resident kernel and restores the input area |

The booter ends at $0A24. BOOTCFG has 469 bytes free through $17FF. The startup SFX stages at $1001–$1D7A. The resident SFX stages at $2001–$4CE7 only after drive uploads finish, when the 1571 upload buffer at $4B06 is disposable. The menu has 1482 bytes left in the $6800–$77FF linker region. The 1581 buffer starts at $7B06.

The sprite collision fix costs 48 ROM bytes compared with 637442b. Run `make vlir` to check the stored fragments and unused ROM tail. See build/cart.map and build/desktop.map for ROM and resident addresses.

The IEC pair tables and sampling routine occupy $C010–$C03F and $C040–$C053 in the compressed kernel (offsets $00D2 and $0102 of high.prg). The [dialog helper](desktop.md#why-dragging-an-icon-could-crash-iec) uses $C054–$C05C. IEC transaction state occupies $FFE8–$FFEC immediately after the second sprite background. The startup profile occupies $FFED–$FFF5. The D64 overlay has seven bytes of tail padding and the shared native transport has one byte before $92BD.

An experiment put M-E startup code in RAM under ROM at $FF40. In xplus4 a store at $8E1C overwrote $FF4F before DeskTop MainLoop. A second EnterTurbo then executed BRK. The [current gateway](drivers.md#installation-and-transport) runs from low cartridge ROM and leaves this pointer workspace alone.

## If the code outgrows ROM

1. The system package occupies 14945 bytes including both decompressors. The reset installer and SYS entry must remain directly executable. `make vlir` compares SFX and reservations with individually compressed C64 records. The linker map above gives actual Plus/4 installer sizes.
2. If drivers, switching and configuration need more room, move the system package to the boot disk alongside DeskTop. Moving both streams would free 14945 bytes for **15253 bytes before adding LOAD**. Keep KEY/SYS, loader, essential configuration and drivers in ROM. Install the $0700 bridge before launching SFX. The current build/system.prg requires the bridge and the cartridge service that stages the second SFX. A disk version would need a separate loader for it. Disk loading is a fallback design.
3. Keep all runtime installers accessible after boot disk removal. The standard kernel and Magic64 search active drives for DESK TOP. No other system file can be assumed present on a replacement volume.

## Verification

Run `make vice-build` then `make cart-test`. The [VICE test](../tools/cart-test.py) mounts the same ROM via -functionlo/-functionhi (16 KiB each), -c1 and -c2 with a fresh GEOS.D64 copy in the Pi1551 backend each time. It checks KEY length and text in BASIC and sets $055D/$055E as KERNAL routine $DC2C would. The system reads the command itself. The test skips the physical keypress.

At $0900 the test compares every segment and the active overlay byte for byte, accounting for the selector at $CEDB and the hook operand at $0995. The C2 test switches A → B → A after reaching MainLoop and compares both overlays and the common tail. It checks the DeskTop P/4 V2.0 header at $51A8 and curDrive=8 in MainLoop at $C2F6. In C0 the monitor also calls $C22C and checks reentry with the same header. In C1 it tests the [RAM RESET and ToBASIC paths](reset.md). Logs and dumps go to build/c0, build/c1 and build/c2. Writes, GUI interaction after startup, physical TED and Arduino remain untested.

## Calling drivers

**Default design.** Preserve the full $9000 interface and replace the RAM image as Configure does with expansion memory. Store one ROM copy per code variant and separate state for four devices. Before skipping copies between identical devices, separate all data modified inside the driver. Hannes need not hold duplicate ROM images.

**If $9000–$96D1 fills up**, first move drive code uploads, detection, geometry tables and routines using zero-page parameters to ROM. Keep ABI vectors, state, buffer access and critical transfer loops in RAM. Reclaimed space may hold part of the bridge. Mapping instructions must execute below $8000 or from another always-visible region.

Running entire drivers from ROM requires redesigning data access. After STA $FF3E the CPU cannot read $8000 diskBlkBuf, $8200 curDirHead, $8489 curDrive, its $9000 vectors or the GEOS jump table in RAM. Switching the next instruction in place after a simple JSR from $9000 will fail. Writes under ROM do not enable reads. Block operations need a bridge, buffer or explicit ROM/RAM transitions. Locate permanent bridge space, verify stack returns and IRQ handling, then measure per-sector costs.

The [first resident switch](drivers.md#first-resident-switch) executes the copy service in ROM. The GEOS ROM must remain connected after startup.

### Sharing D64 code in ROM

IEC 1541 and RAM1541 start from the TCBM2SD template. IEC replaces $9000–$90FF, $923E–$933D and $957A–$96D1. RAM1541 fills the gaps with NOPs and copies only four live spans. Profiles 1/13, 9/14 and 10/15 share the corresponding D64, D71 and D81 overlays byte for byte. The active profile selects the M-E address and whether the drive accepts the sensor query. The [SetDevice test](../tools/device-test.py) compares the installed overlays byte for byte with their standalone ld65 outputs for every cartridge selector and both IRQ states.
