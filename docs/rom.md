# One 32 KiB GEOS ROM for C0, C1 or C2

## Starting from BASIC

`make cart` builds one 32768-byte `build/geos.bin` image from the [ca65 loader](../src/boot/cart.s) using the [ld65 layout](../src/boot/cart.cfg). It requires Exomizer and the local files in the [source inventory](sources.md). The private ROM contains GEOS code. Insert the paired boot disk in an IEC 1541/1571/1581 #8–11 or 1551 #8–9 or place GEOS.D64 containing DeskTop in the startup directory on TCBM2SD #8–9. The test uses a copy of geos_3_53-clean.d64 without GEOS KERNAL, GEOS BOOT or TDISK.

| ROM location | Key | BASIC command | Selector |
|---|---|---|---|
| C0, replacing 3-PLUS-1 | F1 | SYS1525 | $05 |
| C1, lower 32 KiB | F2 | SYS1578 | $0A |
| C2, upper 32 KiB | F3 | SYS1546 | $0F |

After reset Phoenix ($FC59) calls the type $09 installer at $8000. The low two bits of $FB distinguish slots. The installer writes a short RAM entry at $05F5, $062A or $060A and calls BASIC KEY ($FF49) via $FCFA. The definition includes SYS and Return. The installer prints a leading space followed by GEOS 3.53 ON KEY F1, F2 or F3 through CHROUT. An earlier build registered the key silently, leaving only the built-in 3-PLUS-1 announcement visible. `make phoenix-test` checks the BASIC screen and key after cold startup, soft reset and hard reset. Windows GTK3VICE 3.10 accepts the full 32 KiB C1 image with `-cart geos.bin`. Keep IRQs masked during ROM scanning. Enabling IRQs before Phoenix finished led to the BREAK monitor instead of BASIC. Addresses and keys follow Parobek conventions. Two simultaneous cartridges still need testing.

SYS selects both ROM halves and jumps to $8003. The loader moves helper code to $0700 and the first Exomizer SFX package to $1001. There is no planned return to the BASIC program. After restoring system ROM it runs the temporary [TCBM probes](devices.md#startup-probes-for-a-and-b) at $0A00. It sends CD:GEOS.D64 only for the selected TCBM2SD. The 1551 and IEC paths upload their respective drive code before the jump to $100D (SYS4109). A failed TCBM2SD mount returns to keyboard selection with the DOS status when available.

The first SFX unpacks the booter to $0900, startup payload to $0B00, low KERNAL to $8C00 and common tail to $96D2. Even common.prg needs a PRG header. The [RAM check](reset.md#relaunch-from-basic) restores the input area and starts the second SFX only if the resident kernel fails verification. Both paths converge at $0700. The helper copies the selected overlay from ROM to $9000, restores system ROM and jumps to $0900. The linker limits startup code at $0700 to $0700–$07D8. The Plus/4 KERNAL copies 12 bytes from $CFB3 into $07D9–$07E4 at $F3AC. OPEN uses this code at $F030 to fetch filename bytes. Overwriting it hung the first two-port probe during command transmission in VICE. DeskTop clears $FB at $51B6. The bridge saves the selector to $CEDB under ROM. The runtime switch uses a temporary stack-page bridge.

## What must run before the first disk read?

The boot device must be usable before Configure can read its own settings. The full configurator can run later. Use the [BASIC boot device](devices.md#boot-from-basic) automatically. Keep keyboard selection in ROM for recovery. Do not depend on a saved slot map, an input driver or Hannes for this step. Treat a command to mount an image as specific to a known adapter. A real drive with a boot disk already inserted needs no such command.

### Capturing the boot number

On Plus/4 KERNAL 318004-05, SETLFS ($FFBA → $F413) stores X at FA ($AE). [`make boot-unit-test`](../tools/boot-unit-test.py) used xplus4 3.8 with a single virtual disk per run and true drive emulation disabled. BASIC executed `LOAD"UNIT",n,1` followed by `SYS4608`. At $1200 the seven loaded bytes matched the test file and $AE held $08, $09, $0A and $0B in the four runs. This checks BASIC handoff only. It does not test physical bus detection, GEOS drivers or a standalone function key launch.

Capture FA on entry to the ROM before the first SETLFS. Preserve it separately from the cartridge selector and the current I/O device across SFX and initialization. Changing just the LDX in the mount routine would still issue an adapter-specific command to the wrong class of device. The bridge and the booter must agree on transport, unit, driveType index and curDrive. Treat NUMDRV as a count. A single drive at #11 must not turn into #8 or require three dummy drives.

### Keyboard setup

[The menu](../src/boot/setup.s) opens after drive detection. The loader uses the [last accepted startup profile in RAM](reset.md#relaunch-from-basic). Without a valid profile it selects BASIC’s saved FA if ready, otherwise the lowest recognized device, and defaults to the built-in joystick. The loader reads or saves [PC-JOY CALIB](input.md#plus4-calibration) after mounting the selected disk and before uploading drive code.

With no keyboard input the selected configuration starts after ten seconds. Pressing any key clears the countdown permanently for this visit, including after a redraw. The first key also works as a command. **A–D** select a detected boot drive directly. **I** changes input. **R** cycles [RAM drive](hannes.md#requesting-a-ram-disk) types in the first free slot from B to D. **S** toggles [the shared cache](hannes.md#shared-shadow). The menu shows the verified Hannes capacity. Without Hannes it hides both RAM drive and Cache rows. **Return** accepts immediately. Completing [PC JOY calibration](input.md#plus4-calibration) returns to setup with a pending save. On a TCBM2SD mount error, setup waits for a retry or a different boot device without restarting the timer.

The title sits on TED row 1 (zero-based). Yellow marks keys, green marks values and the selected drive arrow. PC JOY adds **K** on row 17, separated from INPUT and RETURN by one empty row each. Cache, RAM drive and input values start in column 20. The countdown uses row 21 and the centered credit uses row 23 in the title color. Fixed labels rely on the initial screen clear. Changing fields overwrite their full width and calibration clears the sample row before restoring RETURN.

The timer polls all keyboard rows and counts TED raster wraps at $FF1C. Reaching line 288 identifies PAL. In xplus4 3.10, $FF07 read $08 for both standards. With C1 and a true-drive 1541 at #8, the monitor stopwatch from setupWait to mountSelected measured 17767169 cycles in PAL and 17916720 in NTSC. Both runs reached DeskTop without input.

The loader blanks TED during staging and detection. Setup uses attributes at $6000 and characters at $6400 because the BASIC screen overlaps live startup code. The loader enables the display after drawing setup and blanks it again when the menu accepts the selection. Errors that require input temporarily restore the display. The loader restores $FF14, $FF15 and $FF19 before loading GEOS. The ld65 TEMP area at $0A00–$0FFF has 64 bytes free. `make setup-test` simulates both raster rates, active-low key contacts and cancellation on py65. `make ramdisk-test` captures the menu in build/ramdisk/setup.png and injects S, R and Return samples in xplus4.

### Boot handoff and input selection

The [bridge](../src/boot/cart.s) installs the selected overlay after decompression. The [booter](../reference/geos/geosboot.s) clears $8000–$8BFF, initializes the selected pointer and sets one default drive. The bridge redirects JSR SetDevice at $0994 to initDrives, which publishes all configured slots and selects the boot unit before OpenDisk at $09A6. Press **I** to cycle through the joystick and [SID profiles](input.md#sid-cartridge-prototype). The ROM includes the [calibrator](input.md#plus4-calibration). Only its saved profile uses the boot disk. EnterDeskTop must bypass cold-start setup.

The [cartridge boot build](../src/boot/cart-boot.s) uses the obsolete disk reload entry at $0900–$0907 to set $C323 to $2B before jumping to $0924. Both screen initializations at $C332 now leave TED blank during the pattern fill and OpenDisk. The summary replaces the credit call and string at $09B8–$09E7. The byte-checked reference build stays unchanged. After OpenDisk succeeds the [summary](../src/boot/summary.s) reads curDrive, displays the selected input and memory settings and lists A–D. The Cache field shows the shared capacity in sectors, OFF or N/A. Below the loading message, “Enhanced by YTM/Elysium in 2026” spans 243 pixels in the GEOS system font with BOLDON and OUTLINEON. PLAINTEXT restores the normal style. After drawing the summary at $1000, the booter restores $3B at $C323, enables TED at $09C0 and resumes GetFile setup at $09E8. The screen fill at $C332 overwrites $6000, so that range cannot hold code needed during GetFile. The summary is disposable once loading starts.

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
| $8000–$8369 | 874 | Header, KEY, SYS, loader and runtime copy service at $800A |
| $836A–$840B | 162 | BRIDGE, runs at $0700–$07A1 |
| $840C–$89CB | 1472 | PROBE, runs at $0A00–$0FBF |
| $89CC–$9490 | 2757 | MENU, runs at $6800–$72C4 |
| $9491–$A19D | 3341 | Startup SFX excluding the PRG header |
| $A19E–$CE6D | 11472 | Resident kernel SFX excluding the PRG header |
| $CE6E–$DE05 | 3992 | Two 1746-byte TCBM overlays and 500 bytes of TDISK |
| $DE06–$E539 | 1844 | IEC 1541 installer, 856 host bytes and 950 bytes of drive code |
| $E53A–$EDA0 | 2151 | IEC 1571 installer, 1746 host bytes and 350 drive bytes |
| $EDA1–$F40F | 1647 | IEC 1581 installer, 1121 host bytes and 450 drive bytes |
| $F410–$F9C0 | 1457 | RAM disk installers, D64 and shared D71/D81 transport |
| $F9C1–$FABD | 253 | SHADOW, bank installer and index initialization |
| $FABE–$FBFF | **322** | Unallocated |
| $FC00–$FFFF | 1024 | Excluded |

With ROM enabled, page $FC exposes system KERNAL and $FD00–$FF3F is I/O. Exclude $FF40–$FFFF for simplicity and to avoid vectors. This leaves 31744 contiguous bytes.

[The cache](hannes.md) uses expansion RAM for its manager, sectors and metadata. The RAM disk baseline is [Configure R](configure-vlir.md) record 5. The Hannes probe and formatter run in PROBE.

ROM capacity leaves the active $9000 code limit at 1746 bytes. Startup and SetDevice share the same six overlay images.

### Sharing transport and packing startup code

The 1581 installer copies $904C–$92BC from the 1571 image. The build compares all 625 bytes of that range in the independently assembled overlays. The split copy costs 21 extra bytes, saving 604. SetDevice still restores the full overlay directly from ROM.

The first ld65 pass omits the startup SFX and emits build/prelink.bin.boot.prg with a two-byte $0B00 load address for Exomizer. The final link includes both SFX images and must produce an identical build/geos.bin.boot.prg. These PRGs are build intermediates. The cartridge contains the compressed data. The keyboard menu and hardware probes run before unpacking.

| PRG file offset | RAM after unpacking | Use |
|---|---|---|
| $0002–$02AB | $0B00–$0DA9 | CACHECODE below the Hannes window, copied to $F400–$F6A9 in each participating bank |
| $02AC–$041B | $0DAA–$0F19 | INPUT copied to $FB80–$FCEF when replacing the joystick |
| $041C–$0501 | $0F1A–$0FFF | Padding to CONFIG |
| $0502–$06FB | $1000–$11F9 | CONFIG executes in place for the summary |
| $06FC–$0861 | $11FA–$135F | Padding to RESUME |
| $0862–$0B1D | $1360–$161B | RESUME verifies the resident kernel and restores the input area |

The booter ends at $0A24. BOOTCFG has 484 bytes free through $17FF. The startup SFX stages at $1001–$1D0D. The resident SFX stages at $2001–$4CD0 only after drive uploads finish, when the 1571 upload buffer at $4B06 is disposable. The menu has 65 bytes left before the 1581 buffer at $7306.

Removing the drive toggle freed 130 bytes. Preferences and RAM disk retention cost 258 bytes. Splitting the SFX and checking RAM cost another 572 bytes. Live PC joystick calibration added 42 bytes. Moving calibration I/O to the menu and changing display handling recovered 35 bytes. Trimming fixed setup labels saved another 50 bytes after adding color. Left alignment and both startup credits cost 115 bytes, leaving 322 bytes free.

## If the code outgrows ROM

1. The system package occupies 14813 bytes including both decompressors. The reset installer and SYS entry must remain directly executable. `make vlir` compares SFX and reservations with individually compressed C64 records. Actual Plus/4 port sizes remain unknown.
2. If drivers, switching and configuration need more room, move the system package to the boot disk alongside DeskTop. Moving both streams would free 14813 bytes for **15135 bytes before adding LOAD**. Keep KEY/SYS, loader, essential configuration and drivers in ROM. Install the $0700 bridge before launching SFX. The current build/system.prg requires the bridge and the cartridge service that stages the second SFX. A disk version would need a separate loader for it. Disk loading is a fallback design.
3. After boot, switching drivers must work with the boot disk removed. EnterDeskTop searches any active drive for DESK TOP. Configure and its drivers may ship as a boot disk VLIR file. Every record needed later must already have a persistent copy in ROM or reserved RAM before handing over control. On 64 KiB the overlay catalog stays in ROM. IEC, RAM disk and cache take priority over D80/D82 and CIAIDE-style BAM paging.

## Verification

Run `make vice-build` then `make cart-test`. The [VICE test](../tools/cart-test.py) mounts the same ROM via -functionlo/-functionhi (16 KiB each), -c1 and -c2 with a fresh GEOS.D64 copy in the Pi1551 backend each time. It checks KEY length and text in BASIC and sets $055D/$055E as KERNAL routine $DC2C would. The system reads the command itself. The test skips the physical keypress.

At $0900 the test compares every segment and the active overlay byte for byte, accounting for the selector at $CEDB and the hook operand at $0995. The C2 test switches A → B → A after reaching MainLoop and compares both overlays and the common tail. It checks the DeskTop P/4 V2.0 header at $51A8 and curDrive=8 in MainLoop at $C2F6. In C0 the monitor also calls $C22C and checks reentry with the same header. In C1 it tests the [RAM RESET and ToBASIC paths](reset.md). Logs and dumps go to build/c0, build/c1 and build/c2. Writes, GUI interaction after startup, physical TED and Arduino remain untested.

## Calling drivers

**Default design.** Preserve the full $9000 interface and replace the RAM image as Configure does with expansion memory. Store one ROM copy per code variant and separate state for four devices. Before skipping copies between identical devices, separate all data modified inside the driver. Hannes need not hold duplicate ROM images.

**If $9000–$96D1 fills up**, first move drive code uploads, detection, geometry tables and routines using zero-page parameters to ROM. Keep ABI vectors, state, buffer access and critical transfer loops in RAM. Reclaimed space may hold part of the bridge. Mapping instructions must execute below $8000 or from another always-visible region.

Running entire drivers from ROM requires redesigning data access. After STA $FF3E the CPU cannot read $8000 diskBlkBuf, $8200 curDirHead, $8489 curDrive, its $9000 vectors or the GEOS jump table in RAM. Switching the next instruction in place after a simple JSR from $9000 will fail. Writes under ROM do not enable reads. Block operations need a bridge, buffer or explicit ROM/RAM transitions. Locate permanent bridge space, verify stack returns and IRQ handling, then measure per-sector costs.

The [first resident switch](drivers.md#first-resident-switch) executes the copy service in ROM. The GEOS ROM must remain connected after startup.

### Sharing D64 code in ROM

The IEC 1541 and RAM1541 installers first copy the pristine TCBM2SD template. They replace $9000–$90FF, $923E–$933D and $957A–$96D1 before returning to GEOS. The extra 856 writes per switch save 907 ROM bytes per driver including installer code. No drive traffic occurs during this step. The RAM layout stays unchanged. `make device-test` compares the installed overlays byte for byte with the full ld65 outputs for every cartridge selector and both IRQ states. A change outside these ranges must also update the installer if it differs from the template.
