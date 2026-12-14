# Warm RESET, EnterDeskTop and ToBASIC

## Magic128 return path

Magic128 routes EnterDeskTop and the GEOS RAM reset handler to the [built-in DeskTop](rom.md#magic-cart). The disk search and missing-file prompt described below apply to the standard ROM and Magic64. A hardware reset into BASIC still requires F2 or SYS1578 on Magic Cart.

## Which vector runs?

The [booter](../reference/geos/geosboot.s) first writes temporary RESET and IRQ vectors under ROM. It later copies five bytes from $C0FB–$C0FF to $FFFB–$FFFF. At MainLoop the C1 test read `A4 CC C1 CE E2 F7` at $FFFA–$FFFF in RAM. The middle pair selects **RESET at $CEC1**. The first pair occupies the nominal NMI vector position. The boot disk prompt comes from the RESET path. The last pair points to IRQ at $F7E2.

With the system ROM visible, $FFFC instead points to $FFF6. The system ROM there enables ROM and jumps to $F2A4 at $FFF9. A GEOS RAM hook cannot intercept that vector fetch. Keep cold startup in BASIC with the [function key launcher](rom.md).

## Original 3.53 behavior

* $CEC1 resets the stack, masks IRQs and clears decimal mode. $CEC6–$CED3 writes $7F to $FD30 and $FF08 and checks bit 5 of $FF08. A low bit branches to ToBASIC at $CE96. Otherwise $CED5 calls FirstInit ($C271).
* $CED8 calls $C332. $CEDC checks NUMDRV. Unless it equals one, the code asks to turn off the second drive and waits for 256 consecutive reads of $FEC1 below 3. Then it asks to turn on A. At $CF32 it requires 256 consecutive zero reads of $FEF1. These loops have no timeout.
* $CF49 displays the boot disk dialog at $CDD6 with text at $CE12. $CF4C–$CF6D calls system ROM via $C2D4 and inline addresses. SETNAM ($FFBD) takes nine bytes at $CF71, **GEOS BOOT**. SETLFS ($FFBA) uses A=X=Y=8. After another $FEF1 wait, LOAD ($FFD5) runs with A=0. Carry set returns to $CF32. Success jumps to $0903 inside the loaded booter.
* The original EnterDeskTop dialog at $C010 is separate. Its filename at $C006 is **DESK TOP**. A disk with only DeskTop cannot satisfy the legacy RESET loader. This explains the missing-file case independently of possible drive reset, mount or port timing problems.

## ROM build change

The [ca65 patch](../src/kernel/kernel.s) retains the keyboard escape and FirstInit. At $CED8 it replaces JSR $C332 with JMP $C22C. EnterDeskTop resets its stack and calls $C332 and $C39E itself before [searching active slots](devices.md#enterdesktop). The RAM handler no longer polls either TCBM port directly, loads GEOS BOOT or needs a resident $0903. Keep the mapping and active driver intact when entering it.

| Segment in build/desktop.map | Offset in build/high.prg | RAM address | Bytes |
|---|---|---|---:|
| WARM | $0F9A–$0F9C | $CED8–$CEDA | 3 |
| SPARE | $0F9D–$103B | $CEDB–$CF79 | 159 |

Offsets include the two-byte PRG header. The high fragment loads at $BF40 from the compressed system package. These offsets are internal to that PRG, not raw cartridge offsets. The ROM build now uses 155 bytes of SPARE with the [resident switch](drivers.md#first-resident-switch). The standalone disk build still zero-fills it. Leave $CF7A intact because $C23B jumps there. Before SetDevice integration the reset patch reduced the package from 13060 to 12956 bytes. See the [current ROM map](rom.md#memory-map-and-reservations) for updated sizes. The active disk overlay still ends at $96D1.

## Standalone GEOS on TCBM2SD

The separate project at `../kicad-tcbm2sd/Nowy folder/geos` builds `warmreset.prg` from the original high fragment with ca65 and ld65. Its `warmreset.map` has the same WARM and SPARE ranges above. Only $CED8–$CF79 changes. The stock EnterDeskTop at $C05D and its drive selection remain intact. Exomizer includes the patched high fragment in GEOS. The distribution keeps GEOS BOOT for compatibility with the earlier loader.

Build the standalone project with `make` in that directory. From this repository run `make vice-build` if needed and then `make tcbm-reset-test`. The [test](../tools/tcbm-reset-test.py) uses xplus4 3.10, the Pi1551 browser backend at #8 and no GEOS cartridge.

* The test extracts GEOS from a disposable copy of geostcbm.d64 to the card directory and scratches GEOS BOOT on the copy. The browser serves KERNAL LOAD from the directory in this setup. With only the mounted D64 and no extracted PRG, the load returned error $04. GEOS block reads use the mounted image.
* After CD:TEST.D64 and LOAD the test compares the PRG payload and checks the decompressed high fragment at $0900 entry. DeskTop must launch and reach MainLoop. The test clears the DeskTop header at $8140–$815C so a stale header cannot pass.
* A temporary JMP ($FFFC) at $0903 follows the live RAM vector through $CEC1 and $C22C. DeskTop must restore the header at $51A8 entry and reach $C2F6 again. This tests recovery with a working mounted disk. The CPU reset and hardware limits below still apply.

The run passed with the local browser build identified by `build/emulation/pi1551/build/vice-browser/build.json`. Both visits to MainLoop succeeded. A separate xplus4 3.8 comparison at $0900 found no differences outside $CED8–$CF79 in $0900–$FCFF between fresh builds before and after the patch. The previously distributed D64 also differs at $931E ($EC in the image, $FB in both fresh builds). This changes the BPL destination from $930B to $931A and predates the reset change.

## Moving infrequent code to ROM

The reset change already frees a contiguous region without requiring a bank switch. Keep these two other routines in RAM for now.

* ToBASIC ($C241 → $CE96–$CEC0) occupies 43 bytes. The original first 15 bytes copied a 28-byte routine to $FFDD–$FFF8. The ROM build calls ExitTurbo at $CE97, then copies a 25-byte routine from $CEA8 to $0400–$0418 and jumps there. The application has exited. This leaves the profile at $FFED–$FFF5 intact. The routine blanks the screen, clears $C000–$FCFF and jumps to $FFF6. STA $FF3E returns control to the system ROM at $FFF9. A cartridge replacement would have to select system ROM before the final handoff. Count the selector, bridge and RAM stub against a maximum saving of 43 bytes.
* EnterDeskTop ($C22C → $C05D–$C0D4) spans 120 bytes before StartAppl at $C0D5. It reads RAM under ROM and calls GEOS repeatedly. A future option is to copy the routine from ROM to scratch RAM once the application has terminated. Verify that GetFile, interrupts and the loaded DeskTop cannot overwrite the running copy. Keep the public entry and StartAppl fixed. The upper bound excludes filename and dialog data. The missing DeskTop dialog is already staged from ROM on demand.

## Tests and limits

* `make desktop-test` uses py65 and stubbed initialization, dialogs and ROM calls. It checks the original LOAD success and retry destinations, both keyboard escape branches and the new jump to EnterDeskTop.
* `make cart-test` runs xplus4 3.10 with Pi1551 browser backend, C1 and TCBM2SD #8. The loader mounts a disposable copy of geos_3_53-clean.d64 as GEOS.D64. From MainLoop the monitor checks the RAM vector and explicitly starts execution at $CEC1. The original handler reached $CF32 and the dialog call at $CF49 in a baseline probe. The patched path reaches $C22C and reloads the DeskTop header at $51A8. A separate call to $C241 checks RAM clearing before ROM activation and BASIC entry at $D90A. BASIC later writes to the end of page $FC.
* **Monitor CPU reset is a separate experiment.** In this build `reset 0` from MainLoop stopped at $FFF6 and then BASIC, even though the underlying RAM vector remained $CEC1. A minimal test without GEOS wrote $1234 to the RAM vector, executed STA $FF3F in low RAM, verified the visible vector and issued `reset 0` with breakpoints at $1234 and $FFF6. It reached $FFF6. Direct entry at $CEC1 tests software recovery only.
* Physical RESET, Pi1551 drive emulation mode, Arduino and a physical 1551 remain unverified. A reset during a transfer, loss of a mounted image, invalid overlay, stale turbo state or a partially written BAM requires additional recovery. Avoid flushing uncertain data to a newly mounted disk. The current path assumes a working GEOS RAM image, driver and accessible DeskTop.

### Finding GEOS at the BASIC prompt

Earlier builds installed the SYS key silently. The installer now prints a leading space followed by GEOS 3.53 ON KEY F1, F2 or F3 through system CHROUT ($FFD2 via $FCFA) while Phoenix still has IRQs masked. On C1 the built-in 3-PLUS-1 greeting follows on its own line. `make phoenix-test` reads screen codes and the BASIC function key table in xplus4 after startup and both monitor reset modes. This tests the system ROM path independently of GEOS warm recovery.

For stock Windows GTK3VICE 3.10 use `-cart geos.bin` for the whole 32 KiB C1 image. The local development xplus4 accepts `-c1`, which was ambiguous on Windows. The separate `-c1lo` and `-c1hi` attachment commands left only the latter active in that build.

## Relaunch from BASIC

After a soft reset press the cartridge function key again. Detection and the ten-second menu still run. All recognized physical drives remain enabled. The loader uploads drive programs again because Plus/4 RAM cannot establish whether a drive has also reset. The selected boot disk must still supply DeskTop. The paired [BASIC menu](desktop.md#options--basic-on-mixed-drives) takes a different path from reset and deliberately clears the kernel before returning to BASIC.

[Setup preferences](../src/boot/preferences.s) occupy home RAM $FFED–$FFF5 under ROM. The first eight bytes contain P4, version 2, boot unit, input, shadow request, verified Hannes bank count and RAM disk type. The ninth byte is the XOR of all eight. The loader saves them after successful upload and RAM disk initialization. A checksum mismatch or an unknown signature select defaults. A missing boot device leaves the BASIC preference or first detected drive selected. The RAM disk requires the same bank count, a supported type and a free B–D slot. Version 1 still restores choices 0–3. Its retired choice 4 becomes joystick. Reusing the resident PC JOY driver preserves its current calibration, even after a failed save. A fresh driver load uses the [values embedded on disk](input.md#plus4-calibration).

Bank $7E at $F8FE–$F8FF holds the RAM disk type and completion byte $A5. Save files before switching from a ROM using $F6AA–$F6AB. The new ROM cannot resume that RAM disk. A matching retained type skips formatting. An interrupted format clears the completion byte before touching the BAM. A changed type or missing marker starts a fresh disk when requested. Booting with the disk disabled releases its space to the shared pool. The marker cannot detect damage to individual sectors. The boot process rebuilds the shadow index since media may have changed.

### Kernel reuse

The first Exomizer stream always restores the low kernel and boot data. [RESUME](../src/boot/warm.s) runs at $1360 with IRQs masked, saves a possible [resident input driver](input.md#keyboard-only-startup) from $FB80–$FCEF at $1800–$196F, restores $FB40–$FCFF including the original joystick and resets known self-modifying operands, device state and desk accessory patches. These bytes come from the same linked high.prg as the second stream. Three running sums with carry over all 15360 bytes at $BF40–$FB3F must match [the build result](../tools/kernel-image.py). This check detects accidental changes and can have collisions. A mismatch stages and unpacks the second stream at $2001. Both paths enter $0700 for normal installation. See the [linker map](rom.md#memory-map-and-reservations).

In xplus4 3.10, C1 with Hannes 1 MiB and disposable D64 images on 1541 A and 1551 B, `make warm-test` selects B, 1351, shadow and RAM1541 C. It changes the RAM disk label in the BAM, issues monitor reset 0 from MainLoop, launches F2 through the BASIC key table and accepts the restored menu. The trace reached reuseKernel and DeskTop with the changed label intact. The saved 1351 bytes matched the staged copy. Only the first and third boots reached the driver file read. A third launch after the BASIC menu reached unpackKernel and DeskTop with the same preference bytes. With the same injected keys the second $0900 breakpoint moved from cycle 22740686 in the single-stream build to 20977522. This measures the boot handoff, before loading DeskTop. The py65 test checks recovery from modified operands, rejection of unexpected changes at the first, interior and final kernel bytes and corruption of each saved preference byte. Hardware reset and power loss have different retention properties.
