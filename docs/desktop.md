# DeskTop P/4 V2.0 incremental rebuild

Use the Plus/4 DESK TOP from geos_3_53-clean.d64 as the binary reference. Scott Hutter's [GEOS 64 DeskTop 2.0 disassembly](https://github.com/geos64128/desktop-disassembly/tree/96330235e5b03d4184070c5c6d21018f901b7656) helps identify routines. Its absolute addresses, CVT metadata and record lengths are specific to C64.

I changed the class of the paired disk file to `DeskTop P/4 V2.1`. Both startup and EnterDeskTop look up `DESK TOP` and check the platform digit at $8157 and the minor version at $815C before starting it. These two bytes distinguish the original V2.0 and the paired copy. They do not authenticate the file. Magic128 uses the embedded copy.

DeskTop also needs its own class when loading VLIR records from disk. Record 0 stores it at $272A (CVT offset $10CE). I use one string for this lookup and the info block at CVT offset $0149. Updating only the header made the clock ask for a V2.0 disk. I reproduced this in xplus4 by clicking at (300, 6). With both copies updated, the loader at $542F entered record 5 at $5B46. I entered 02.12.90 and 12:34 through its keyboard handler and checked the GEOS clock at $8516–$851B on D64, D71 and D81.

For the history behind these changes, see [The disk inside DeskTop](archaeology.md). The [formatter trace](../tools/archaeology.py) also identifies direct calls into the 1551 driver from record 1.

## DeskTop in Magic128

In my GEOS 2000 +60K build I kept DeskTop records in expanded RAM. See also the [GEOS RAM expansion routines](https://github.com/mist64/geos/blob/617efdc7191eda14eaf699d317e66d5bda68c039/kernal/ramexp/ramexp1.s#L131). [Magic128](rom.md#magic-cart) keeps the six records in ROM. Only the embedded copy changes the record loader at $542F. It uses the active record number at $7E and rejoins the existing bookkeeping at $5477. Applications still use the standard VLIR routines. The disk CVT retains the disk loader.

## GEOS-Info and DeskTop-Info

![GEOS-Info](screenshots/geos-info.png)
![DeskTop-Info](screenshots/desktop-info.png)

I added the same centered line below the copyright in both dialogs. I kept all original credits and tightened the vertical spacing in DeskTop-Info. The [dialog descriptors](../src/desktop/geos-info.inc) share one copy of the new text on disk and in Magic128.

Record 4 starts at CVT offset $6534 and loads at $5B46. I redirected the jumps at $5B5B and $5B5E to two entries at the end of the record. Sharing the draw call let me fit both descriptors before the original strings at $6259. The record grew from 2697 to 2745 bytes and ends at $65FE, leaving one byte below $6600. The [fixture builder](../tools/bootdisk.py) updates the last sector length. Record 5 stays at its original file offset.

In PAL xplus4 3.8 I entered the two menu handlers at $5567 and $5570 just after DoPreviousMenu. I compared the dialog pixels on D64, D71 and D81 with Magic64 and in the embedded Magic128 copy. Each dialog matched across all four runs. The new line spans x=98–269 and y=152–160 in both 384 × 288 screenshots, leaving 15 pixels on each side inside the frame.

## Local workflow

Run `make desktop-rebuild` with c1541, ca65, ld65 and cmp. The target extracts `build/desktop.cvt` from the clean image, assembles [record 0 regions](../src/desktop/desktop-record0.s), links with [desktop-record0.cfg](../src/desktop/desktop-record0.cfg) and compares `build/desktop-rebuilt.cvt` with the entire extracted file. No network access or C64 files are required. The local 30727-byte CVT has SHA-256 `f77eb8ed8e27489ebe792a38c86c40e151c6157c19da1db356ffcab3daca3a4e`. Keep private binaries under build/.

The [layout include](../src/desktop/desktop-layout.inc) separates version-specific code boundaries and workspace addresses from instructions. It includes all remaining bytes from the original, including metadata, record padding and overlays. The original behavior is intentional in this reference target. The paired disk and Magic128 build their patched copies separately. The test image still contains the original [TED conflict](bam.md) and [physical drive swap](devices.md#desktop-plus4).

The ld65 map and monitor labels are in build/desktop-record0.map and build/desktop-record0.lbl. CVT and OTHER are file-only segments. CODE starts at file offset $02FA and loads at $1956. Its $41CE bytes occupy $1956–$5B23. The application entry is $51A8. The 34 bytes before the overlay at $5B46 have no verified free-space status. This rebuild adds zero resident bytes and changes no ROM allocation.

| Purpose | C64 address | Plus/4 address | Plus/4 CVT offset | Bytes |
|---|---|---|---|---:|
| Clear maps during erase | $1E05 | $1E05 | $07A9 | 40 |
| Save maps | $22F3 | $22F3 | $0C97 | 43 |
| Restore maps | $2350 | $2350 | $0CF4 | 43 |
| Swap A/B with C, including tables | $5331 | $5374 | $3D18 | 163 |

The three BAM regions match byte for byte. The swap region differs in 12 operand bytes. In particular C64 s5374 corresponds to Plus/4 $53B7. Using the C64 address directly on Plus/4 would restart the swap. Each original span in the assembly checks its starting offset to detect accidental shifts.

`make desktop-test` uses the rebuilt file in py65. It tests the swap sequence and guards, forces three types through the erase fragment and runs save and restore for types 2 and 3 with drive calls stubbed. In a separate c1541 test, importing the rebuilt CVT via -geoswrite into a freshly formatted scratch D64 and exporting via -geosread changed only zero-based offsets 1, 19 and 20 in the directory entry. These bytes belong to disk location fields. This checks file transport. The [paired build](release.md#desktop-on-release-disks) adds the SPARSE changes and has separate VICE coverage.

## Comparing the six records

Upstream record1.tas through record6.tas map to zero-based VLIR records 0 through 5. The C64 target files include a two-byte PRG address and may include padding. Use the record table at CVT offset 508 to determine actual lengths. The payload begins at 762. Advance by 254 times the block count per record. Size is (blocks − 1) × 254 + final pointer − 1.

| VLIR | C64 target/desktop.cvt bytes | Plus/4 bytes | Plus/4 file offset (decimal) |
|---:|---:|---:|---:|
| 0 | 16829 | 16846 | 762 |
| 1 | 2297 | 2687 | 17780 |
| 2 | 2784 | 2744 | 20574 |
| 3 | 2426 | 2448 | 23368 |
| 4 | 2701 | 2697 | 25908 |
| 5 | 2144 | 2025 | 28702 |

C64 [record1.tas](https://github.com/geos64128/desktop-disassembly/blob/96330235e5b03d4184070c5c6d21018f901b7656/record1.tas#L6553-L6574) loads overlays at $5B1E with a $0AE2-byte limit. Plus/4 instructions at $5456–$5466 set $5B46 and $0ABA before ReadRecord. Both buffers end at $65FF inclusive. The largest observed Plus/4 overlay leaves two bytes in that buffer. A scan of records 1–5 found no literal little-endian $9C80 or $8900, or direct JSR $C2BC / $C2C8. Indirect accesses still require review.

## Reproducing the C64 baseline

With the pinned checkout in build/upstream-desktop and a native 64tass on PATH, run from the project root.

```sh
set -e
mkdir -p build/desktop64
cd build/upstream-desktop
git rev-parse HEAD
for n in 1 2 3 4 5 6; do
    64tass -q "record$n.tas" -o "../desktop64/record$n"
    cmp "../desktop64/record$n" "target/record$n"
    tail -c +3 "../desktop64/record$n" | cmp - "original_data/record$n.bin"
done
```

All six comparisons passed with native 64tass 1.56.2625. The local build did not run bundled executables or use createcvt.c to generate Plus/4 metadata. Check redistribution rights before publishing any upstream code or GEOS images.

## Three icons and four drives

The Plus/4 record 0 icon table at $377C–$3793 contains three eight-byte descriptors. The first two point to $3794. The third points to $3806, which can start dragging icon $16 and set $024C. The drop path through $4F56 selects $5374 or $5377. The keyboard table at $5306 with target bytes at $5313 and $5320 provides another route. The German help in VLIR record 5 describes swapping with C. `make desktop-test` verifies the three handler pointers and runs the dispatcher from $52F0 through CallRoutine ($C1D8) for key codes $C1 and $C2. This tests dispatch after key decoding, without mouse or keyboard hardware.

### Historical implementation

I wrote [desktoppatch.tas](https://github.com/ytmytm/c64-geos-ramdrives/blob/454d7a8f8465e015a45db6db027973570a6e7baa/desktoppatch.tas) for DeskTop128 2.0 on 10 December 1997. I also included RAM drive auto-exec installers in that repository. The patch itself assembles as a code fragment. The examined 128 desk B3 V2.0 CVT loads record 0 at $0D02. The A entry at $4FFE retains LDA #8 and BIT. The patch starts at $5001 (B entry), offset $42FF within the record, $45F9 in this CVT. ACME produces 138 bytes plus the two-byte PRG header. See the upstream GPL v2 notice before redistribution.

For three drives the original uses #11 as temporary storage. With four it saves the bytes aliased by driveType and turboFlags at index 16−8, then performs four ChangeDiskDevice operations. For target A these are #8 → #16, #10 → #8, #11 → #10 and #16 → #11. It restores the aliased bytes afterwards. The source requires extended SetDevice checks and tests sysRAMFlg bit 6. This is different from [Area6510 InstallDriveD](https://bitbucket.org/mkgit64/area6510/src/master/releases/geos-instdrvd/), whose README warns that stock DeskTop V2 cannot swap with D occupied.

### Plus/4 rotation

Letters in the table identify the original devices. The first three columns after the action are screen positions. Only one device is hidden.

| Action | A icon | B icon | C icon | Hidden |
|---|---|---|---|---|
| Start | A | B | C | D |
| C onto A | C | B | D | A |
| C onto A again | D | B | A | C |
| C onto A again | A | B | C | D |
| C onto B | A | C | D | B |

With three devices, exchange the target and C directly. With four, C replaces the target, the hidden device takes C and the displaced device becomes hidden. The other working position stays fixed. The [runtime implementation](devices.md#mapping-geos-numbers-to-hardware) also renumbers the IEC drives that move.

Run `make carousel-test` with ACME, c1541, ca65 and ld65. The [original patch and CVT](../reference/tests/carousel/) and py65 are included. The [test](../tools/carousel-test.py) compares my assembled DeskTop128 patch with record 0 from `build/desktop-sparse.cvt`, the file used to build the release disks. It executes the Plus/4 view initialization and C drop handler with simulated UI and drive calls. It checks all six three-drive and 24 four-drive permutations for both targets, then repeats the four-drive cases with both TCBM port orders, IEC and RAM. It also checks that missing icons prevent a swap.

## Boot drive and current drive

In the two-1551 experiment (`make both-test`, xplus4 3.10, C1, DOS 318008-01), both disposable D64 images contain DeskTop. At the booter's OpenDisk call ($09A6), curDrive is 8 and turboFlags A/B are $80/$80. By MainLoop ($C2F6), curDrive is 9 and the flags are $80/$C0. The dumps are build/both/boot.bin and build/both/slots.bin, both starting at $8489. In the reverse mixed test with B initially empty, curDrive is still 8 at MainLoop.

This distinction matters for reconstructing startup. A snapshot of curDrive taken after DeskTop initialization cannot reliably identify the boot device. Preserve the boot number before the first probe. The observations do not establish which icon the user sees selected.

A later trace captured DeskTop calling $1AEC from $5A6F to select B and again from $5AB9 to return to A. The current build reaches $5A75 with B active and turbo flags $80/$C0. After the [1551 retry](drivers.md#reopening-a-1551-after-a-switch) it reached MainLoop on A with $C0/$80 and isGEOS=$FF. The test checks the partner at the point of use. Either drive can be current at MainLoop. [Both servers can also be idle](drivers.md#reopening-a-1551-after-a-switch) until the next read.

### Why keyboard Help stopped two drives

The shortcuts menu action at $55A0 loads VLIR record 5 via $5423. A fresh record normally triggers $38ED from $5494. This routine checks the partner volume and returns to the original drive. A record already in memory calls $55A9 to set $0248 and skip the check. The paired build reuses that flag for the read-only Help action. The general record loader and its error handling remain in place.

On xplus4 3.10 with C1, 1541 A, 1551 B and two copies of GEOS.D64, the original trace from $55A3 to $5B4C showed two ExitTurbo calls, three stores to $FF3E and cache resets $81 and $80. The [regression test](../tools/accessory-test.py) now reaches the same Help entry without those calls or stores. It covers loading the dialog. Other record loads and actual drive changes can still terminate a session.

## How a fourth icon overwrote EnterDeskTop

In an unmodified DeskTop P/4 V2.0, $4819 reads curDrive. The entry at $481C computes $14 + (unit AND 3). For #11 this returns $17. At $36FC the code subtracts $14 and indexes two three-byte tables at $36C1 and $36C4. The intended pointers are $377C, $3784 and $378C. Index 3 instead takes high byte $7C and low byte $A2 from the following instruction, producing $7CA2.

In xplus4 3.10 with an isolated 1541 at #11, a store watchpoint on $C060 stopped in the drawing path with the return from $3736 on the stack. A MainLoop dump contained $18 in the stack setup at $C060 and damaged instructions across $BF40 and the $C05D entry. A subsequent jump through $C22C failed before the search at $C06B. Reaching MainLoop alone had hidden the damage.

The SPARSE variant of [record 0](../src/desktop/desktop-record0.s) chooses the view at $51A8. The record starts at CVT offset $02FA and runs at $1956–$5B23. Both variants occupy the original $41CE bytes (build/desktop-sparse.map). The normal rebuild remains byte-identical.

### Restoring the lower C icon

The original code retained a third descriptor at $378C, a name buffer at $0236 and a drag handler at $3806. The test at $5A92 depended on $88C3. A working C driver alone did not enable the icon. Mapping each drive by parity then made C appear alone when D was absent.

When A, B and C are configured, the new test enables descriptor $16. DeskTop opens on A if entered on C or D. **SHIFT + Commodore + A** exchanges A and C, **SHIFT + Commodore + B** exchanges B and C, and C/D leave the view unchanged. Dropping C on icon $14 or $15 dispatches through $3794 to the same $5374 or $5377 entry. After closing the view, DeskTop parks an outgoing IEC drive at #16 (which must be free). Bit 4 in its turbo flag directs the next M-E to #16. GEOS always indexes A–D. C moves to the target. If D exists, D moves to C and the parked drive takes D. Otherwise it takes C. The ROM overlay switch replaces the original RAM driver exchange, freeing $1B1C–$1B7B for view preparation and slot exchange with one byte left. Each move transfers the profile, type, turbo flag and drive data. A later error triggers an attempt to reverse completed moves. An interrupted bus transaction can still leave the physical state uncertain.

[`make swap-test`](../tools/swap-test.py) boots xplus4 with C1, true 1541 A, true 1551 B and Hannes 256 KiB RAM1541 C. Distinct name prefixes identify the volumes after every redraw. The test checks the C descriptor, drag flag, kernel bytes at $BF40–$C09C, profiles and the physical 1541 DOS addresses. It injects decoded keys at $5274 and calls the drag and drop handlers with a destination icon. Pointer tracking and physical keyboard input need separate checks.

### Other slot combinations

With a missing A/B/C, the low bit picks one of two icons and the inverse combines it with the current pair at $8489. **SHIFT + Commodore + A/B/C/D** selects a configured drive without moving it. Empty targets leave the view intact.

On the standard ROM and Magic64, loading an unmodified DeskTop from a replacement disk can reproduce the corruption on D. Every [release disk](release.md#desktop-on-release-disks) carries the patched DeskTop. Use that version on any additional return volume.

### Four configured devices and three visible names

With four true drives in xplus4, booting D gives NUMDRV=4 at $09A9 and 2 at DeskTop MainLoop. All four driveType bytes remain 1. The count tracks the active pair. C uses the third descriptor and D waits behind it.

`make slots-test` boots D, then injects decoded keys A/C/B/D at $5274. Initial disk identities ABCD become CBDA and then CDAB. The test checks all visible names, $BF40–$C09C after redraw and distinct T1 S0 bytes across A/B/C/D/B/A/D/C. Both four 1541s and one 1551 plus three 1541s passed. The test exercises a TCBM drive moving through D into C while still using the same physical TPI.

### Why a working RAM disk disappeared

In VICE with IEC A and RAM B the kernel reported two slots, but DeskTop reduced NUMDRV to one. The sector test could still switch to B, open it and read back data. At $5A5D the original compares the entire partner type against 3. BCS at $5A63 sends $81 to the same decrement at $5A7C as an unavailable drive. The patched code at $5A43 checks for a configured partner and skips the disk driver file lookup because all active profiles have ROM drivers. NUMDRV then stays at two through MainLoop. The longer instruction sequence occurs twice on the source D64. The image builder follows the directory entry and VLIR chain to patch only the live first record, then extracts and compares the complete CVT.

## Why a mounted D81 had a blank name

The four-drive carousel exposed a second assumption in DeskTop P/4. OpenDisk read the correct D81 header, but the icon used the D64 name at offset $90. The native D81 name starts at $04. The paired build routes the name copy ($3376), rename pointer ($33A0) and icon ($5A09) through volumeName. Site addresses live in [desktop-layout.inc](../src/desktop/desktop-layout.inc).

The xplus4 3.10 test with 1571, 1581 and two 1541 drives booted D and checked drive types, names and sector contents after both rotations. It does not exercise interactive renaming. The patch also skips legacy second-page operations at $9C80 to protect Plus/4 memory. Whole-disk copy, erase and format on native volumes remain unsupported.

## Why DeskTop showed only 144 files on D81

The [1581 driver](drivers.md#sequential-file-round-trip) can search 36 directory sectors. DeskTop P/4 V2.0 keeps a separate copy of the directory in RAM. At $3A6A it sets the destination to $6D00. At $3A77 it loads a limit of 18 sectors into r2L. Each read at $3ADE fills one page, then $3AE4 decrements the counter. After $7EFF the next page, $7F00, holds the GEOS border. Increasing the counter would overwrite live memory. The last visible page index at $FD is zero-based.

I booted the original 240-file build in PAL xplus4 with a C1 ROM and a true-drive 1581 at #8. DeskTop reported 144 files. Turning back from page 1 reached page 18, ending with SELECT PRINTER. Calling the page selector at $4B16 with index 29 left the page unchanged. GEOS FindFile and ReadFile still retrieved all 12800 bytes of the last file, ELITE-DRIVER.SRC, matching an independent c1541 extraction.

The [current D81](boot-disks.md) has 72 files after adding KEYBOARD and dropping the duplicate printer selector. The [VICE test](../tools/input-disk-test.py) compares every visible directory name with the release manifest. Adding files beyond page 18 to a working copy can still hide them from DeskTop.

## Why an empty D81 was full on the second batch

On an empty D81 the free-space comparison at $1EA7 correctly saw 3160 blocks. The first allocation batch reduced the count to 3136. The next NxtBlkAlloc returned X=3 at $200F. The ROM had reinstalled the destination overlay after reading another batch from the source. Its private counter was zero, even though DeskTop had restored the bitmap at $8900. The same failure occurred on D71.

The native overlays now agree on four bytes at $96CE–$96D1 immediately before Add2. The paired DeskTop copies these bytes to and from $7F00 with the destination maps. They hold the free block count and, on D81, the loaded BAM page and its dirty flag. The remaining 252 bytes of the old third-page scratch area stay untouched.

`make icon-copy-test` uses xplus4 3.10, C1, Hannes 256 KiB and shadow enabled. It replaces joystick polling with decoded pointer edges in the GEOS event loop. Click DESK TOP, wait past the double-click interval, click it again to pick it up, then click B. The test checks $71 transitions from $80 to $C0 to zero, saves screenshots and extracts the result with c1541 after exit. The original D64 on 1541 A remains byte-identical. On 1551, 1571 and 1581 B the header and all six VLIR records match. Directory links relocate and padding after a record's EOF can contain old buffer bytes. Only the logical payload counts toward the comparison.

### D81 to RAM1541 on 6502plus4

On a physical 6502plus4 detected as 256 KiB, the empty RAM1541 showed 166 KiB free but DeskTop reported a full disk when copying DESK TOP or KOALAPAD from D81. I could not reproduce this in PAL xplus4 3.10. In `make ram-copy-test` I boot the paired D71 and D81 separately on Pi1551 browser A with 256 KiB Hannes, GEOS C1 and Parobek VIA C2. I check the saved preferences for KEYBOARD, cache off and RAM1541. After boot I inject decoded pointer events. I drag DESK TOP onto B, turn to the page containing KOALAPAD (page 5 on D71 or 7 on D81), drag it onto B and open B. The directory shows both entries (120 and 3 blocks) and 135 KiB free. The test checks the directory and leaves a screenshot at `build/ram-copy/open.png` for D81 and `build/ram-copy-D71/open.png` for D71. It does not verify each copied byte or model the physical bank latch.

With the revised probe I saw 256 KiB and a panic at $0426 during a DESK TOP copy on the physical machine. After reset I saw a disk-full dialog, a damaged pointer and a crash. The BRK path jumps through $84AF. Panic at $C2C2 jumps to $CD9E, which subtracts two from the stacked address. The reported PC alone cannot identify the original corruption. A soft restart can reuse a damaged volume because [initRAM](../src/hannes/ram-init.s) checks the selected type and a marker, without validating the BAM. Start each comparison from power off. The [standalone transfer test](hannes.md#ram1541-transfer-stress-test) exercises the banking loops independently.

For a hardware check, use `make ram-copy-diagnostic` and boot **build/RAMTEST.D81** with the standard ROM or Magic64. Magic128 uses its own DeskTop. Start cold with RAM1541, then drag DESK TOP from the open D81 onto the RAM drive. Use a disposable copy. The [diagnostic](../src/tests/ram-copy-diagnostic.s) only changes DeskTop record 0 in this separate image. It uses existing padding and keeps the record at $1956–$5B23 (see build/ram-copy.map). The standard release stays unchanged.

The error text reports the last stage reached. **F: DISK FULL** means CalcBlksFree returned at $1EA7 and the allocation hook has not run yet. **A: DISK FULL** means DeskTop has called the allocation hook at $200C at least once. **?: DISK FULL** is the initial text. These markers persist until overwritten. For an independent result, boot fresh before testing another file. I verified the two labels with a true 1581 in xplus4 by forcing zero free blocks at $1EA7 or X=3 at $200F. A normal copy produced the same first directory sector as the standard build.

### Why dragging an icon could crash IEC

The Plus/4 sprite engine stores the background under the pointer and the dragged icon. The address table at $8F7B gives $FF40 and $FF94 for sprites 0 and 1. Each can save 21 rows of four bytes. A VICE store trace caught the self-modifying STA at $8E1C writing the second background through $FFE7. The restore path uses ORA at $8EA9. A boot trace with only the pointer visible missed this conflict.

In 637442b a GeoWrite drag from B (1551) to A (1571) replaced the IEC routine at $FF94, the pair tables and the saved startup profile. The monitor reached the panic handler at $CD9E. The opposite direction also failed when dropping DESK TOP from a 1541 onto a 1571.

The [kernel](../src/kernel/kernel.s) now keeps the timed IEC code and tables in the old missing-DeskTop dialog area. Once EnterDeskTop exhausts both search passes, the [ROM](../src/boot/cart.s) copies the original 77-byte dialog from file offset $03C8 to $0400–$044C, relocating its text pointer to $040A. The old application is no longer running. In xplus4 a forced lookup failure reached DoDlgBox with r0 = $0400 and the original text present.

The reverse case in `make icon-copy-test` boots the paired D71 at #8, opens the paired D64 at #9 and drops GeoWrite onto A. It selects KOALAPAD and Hannes 256 KiB with cache enabled, then injects decoded pointer events. It checks the saved profile, source image, directory, header and all nine logical VLIR records. This exercises the sprite engine independently of host pointer sampling.

### Options → BASIC on mixed drives

The menu entry at $5552 calls DoPreviousMenu. At $5555 the original program prepares a load of VLIR record 4 and jumps through $5B55 to $5FE5. With at least two drives the handler selects the partner and issues I:0 using private 1551 calls at $9074, $907E, $9083 and $906E. With one drive it skips this sequence.

On xplus4 3.10, C1, Hannes 256 KiB and disposable GEOS.D64 copies in 1551 A and 1541 B, the trace reached $9074 on B with bytes 03 09 (SLO) and never reached $CE96. The opposite drive order did reach BASIC. The paired DeskTop replaces the call at $5555 (CVT offset $3EF9) with JMP ToBASIC. SetDevice already stops the previous drive and ToBASIC stops the active drive through ExitTurbo.

The desktop-return test starts the menu handler immediately after DoPreviousMenu following a GeoWrite round trip. Both drive orders reached $CE96 and BASIC at $D90A. This change only applies to the paired DeskTop's BASIC menu item.
