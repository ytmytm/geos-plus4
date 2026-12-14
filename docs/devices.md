# Devices, Configure and media

The [paired build](release.md) uses a 32 KiB ROM and four logical drive slots on a 64 KiB Plus/4. The ROM contains the startup menu, kernel and drivers. The disk supplies the patched DESK TOP. Optional Hannes memory provides a RAM disk and shared sector cache. The implementation uses the name shadow for this cache.

## Boot from BASIC

**A = #8, B = #9, C = #10, D = #11.** These pairs also apply to SetDevice, applications, copy dialogs and EnterDeskTop. A single IEC drive at #11 remains D even with A–C empty. The [paired DeskTop](desktop.md#other-slot-combinations) displays the appropriate pair of slots.

The loader saves BASIC’s last unit before issuing bus commands. A valid [RAM preference](reset.md#relaunch-from-basic) takes priority, followed by BASIC’s unit if detected, then the lowest detected unit. The menu always opens. A number identifies a device without guaranteeing that its current disk contains DeskTop.

The following matrix lists acceptance cases. See the [test results](release.md#verification-and-release-limits) for coverage.

| BASIC boot | Equipment | Required behavior |
|---|---|---|
| #8, #9, #10 or #11 | One IEC drive at that number, no TCBM or Hannes | Boot in the matching slot. Repeat for each of 1541, 1571 and 1581. |
| Each of #8–11 in turn | Four IEC drives | Start from the chosen volume even when another device also has DESK TOP. |
| #8 or #9 | One TCBM drive, other position absent or IEC | Identify 1551 or TCBM2SD independently. Never assume a second TCBM port. |
| #10 or #11 | IEC boot with TCBM on #8 and/or #9 | Preserve the selected IEC boot source through discovery. |
| Any occupied physical number | Hannes present | Assign RAM only to a free slot, normally B–D. Do not evict a physical drive or assume a populated RAM disk at cold start. |

A runtime swap can give the RAM disk A/#8. For example, with IEC #8, IEC #9 and RAM #10, move IEC #8 to the vacant physical address #10, then assign RAM to #8. RAM needs no bus command. With TCBM #8 instead of IEC #8, exchange only the two GEOS assignments. The TCBM drive becomes C and continues using its original port.

## Four logical slots

A GEOS letter selects a slot. The slot profile determines how the driver reaches the device. Geometry depends on the selected driver. This example mixes the two parallel protocols with IEC and a RAM disk.

| Slot | GEOS number | Connection | Medium | Shared cache |
|---|---:|---|---|---|
| A | 8 | TCBM #8, 1551 | D64 | Eligible |
| B | 9 | TCBM #9, TCBM2SD | D64 | Bypassed |
| C | 10 | IEC #10, 1571 | D71 | Eligible |
| D | 11 | Hannes banks | RAM disk | Bypassed |

### Mapping GEOS numbers to hardware

Resolve each GEOS number through the current four-entry slot table. Its values are stable device identities, with zero for an empty slot. The device record selects the transport before looking up an address. Preserve identity across swaps so the mounted medium, drive code state, BAM and shadow follow the drive.

| Transport | Address after a swap | Operation on the drive |
|---|---|---|
| 1551 protocol, physical 1551 or Pi1551 emulating it | Fixed TCBM port #8 ($FEF0) or #9 ($FEC0) for any GEOS slot | None |
| TCBM2SD protocol, including a compatible Pi1551 backend | Same fixed port rule, separate U0 driver | None |
| IEC 1541/1571/1581 | Physical IEC address equals the new GEOS number | ChangeDiskDevice for each IEC drive that moves |
| Hannes RAM disk | Start page in the allocated Hannes pool | None. Keep the allocation across swaps. |

Setup allocates one RAM disk. Its page range stays fixed through a swap.

**Example, C onto B with four drives.** The carousel moves C to B, D to C and B to D.

| GEOS | Before | After | Access after commit |
|---|---|---|---|
| A #8 | TCBM2SD #8 | TCBM2SD #8 | TCBM $FEF0 |
| B #9 | 1551 #9 | IEC 1571 | IEC #9 |
| C #10 | IEC 1571 #10 | RAM disk | Same allocation |
| D #11 | RAM disk | 1551 #9 | TCBM $FEC0 |

Here only the IEC drive changes address, from #10 to #9. The 1551 still occupies TCBM #9. Reversing the two TCBM types works the same way. Equal physical numbers on different buses are valid. Two IEC drives at the same address would conflict.

**KERNAL caveat.** In Plus/4 ROM 318004-05 the paths at $EDFA and $EE2C call $EDA9 before selecting serial or parallel I/O. A generic TALK or LISTEN for #9 can therefore select TCBM when GEOS B needs IEC. Force IEC for every IEC operation, including DOS commands, probe, upload and renumbering. Conversely, use the actual port for TCBM probes and transfers even when curDrive is #10 or #11. At cold start the BASIC number alone cannot disambiguate a cross-bus duplicate. Preserve the boot transport when known and verify the volume before falling back to keyboard selection.

The [ca65 resolver](../src/experiments/route.s) is an isolated prototype. [`make route-test`](../tools/route-test.py) runs it in py65 with the DeskTop permutation, covering 96 mixed rotations with both TCBM port orders, IEC-only and D-only setups and invalid entries. In [the test layout](../src/experiments/route.cfg), `build/carousel/route.map` places 62 code bytes at $CEDB–$CF18 and 16 table bytes at $CF19–$CF28. The raw binary starts at offset zero for $CEDB. This leaves 81 of the 159 reclaimed bytes through $CF79. The ROM build uses this same RAM for the resident [A–D switch](drivers.md#first-resident-switch). The prototype assumes successful IEC address changes and performs no bus I/O.

Startup rebuilds the slot map and cache index. The [RAM profile](reset.md#relaunch-from-basic) retains boot, input, cache and RAM disk choices. Only PC joystick calibration uses a disk file.

### Required TCBM pairs

| A #8 | B #9 | Checks during A → B → A |
|---|---|---|
| 1551 | 1551 | Independent turbo flags on B and after reopening A |
| 1551 | TCBM2SD | Return to 1551 code after U0 transfer |
| TCBM2SD | 1551 | Reverse port and driver order |
| TCBM2SD | TCBM2SD | Independent ports and disk contents after image replacement |

Both letters can have the same driveType. The profile distinguishes the transports. All four combinations have [emulated A → B → A coverage](drivers.md#boot-from-a-1551-on-a) using different data at the same track and sector. Drive-only reset recovery remains open.

### DeskTop Plus/4

**DeskTop P/4 V2.0 code** from geos_3_53-clean.d64, VLIR record 0 loaded at $1956. With $024C nonzero the path from $4F53 selects A ($5374) or B ($5377). From $5379 it requires C present ($8490) and bit 6 set in $88C4. After selecting A or B the test at $538D requires D free ($8491). For ordinary drives $53B7 uses $C2BC three times, for example #8 → #11, #10 → #8, #11 → #10. A type with bit 7 set skips renumbering. The routine also calls $C2C8 for $0D80 bytes from $9000. Original Plus/4 StashRAM is a stub. Initialization at $5A92 also checks $88C3 before trying #10.

**py65 results.** [make desktop-test](../tools/desktop-test.py) confirms the three calls and guards for absent C, clear bit 6 or occupied D. It starts at $5374/$5377 with stubbed drive services. Menu availability remains unverified. Simply setting the RAM flag risks trouble. TCBM2SD stubs ChangeDiskDevice and Arduino U0> writes EEPROM.

**Three visible icons.** A and B are working positions. C is a visible swap source. A fourth configured drive waits off screen. Follow the [1997 DeskTop128 carousel](desktop.md#three-icons-and-four-drives) for the rotation order. A swap must change the drive reached by applications at the corresponding GEOS number. Moving icons alone is insufficient. A hidden drive is still available to EnterDeskTop.

### Physical renumbering

The 1997 patch calls SetDevice for the old number and ChangeDiskDevice ($C2BC) for the new one. The local C64 sources under `~/Maciejdev/beamracer-geos/geos/drv/` show actual device changes. In drv1541.s and drv1571.s the drive-side Drv_ChngDskDev writes $77 and $78. The 1581 driver sends U0> with the new number. Use physical changes for supported IEC swaps and keep GEOS state synchronized with the result. Test the model and firmware before relying on a temporary address.

The [original 1551 driver](../reference/geos/drv1551-disasm/drv1551.s) masks the request with AND #$09 at $90B6. It sends command $80. TDISK's first dispatch entry at $057D contains $04C5, so RTS enters $04C6. It copies $058B to $66 and jumps to $C20D in 318008-01. The ROM changes only bit 2 of $4002, based on the inverted low bit of the number. There are exactly two physical choices.

[`make renumber-test`](../tools/renumber-test.py) executes the host mask, the TDISK handler and the drive ROM in py65. Turbo entry and the link are simulated. The following invalid inputs are diagnostic tests only.

| Requested | Drive $66 | $4002 bit 2 | Interpretation |
|---|---:|---:|---|
| 8 | 8 | 1 | Physical #8 |
| 9 | 9 | 0 | Physical #9 |
| 10 | 8 | 1 | Illegal, aliases #8 |
| 11 | 9 | 0 | Illegal, aliases #9 |
| 16 | 0 | 1 | Illegal temporary number, no third port |

**Current DeskTop.** The [carousel](desktop.md#restoring-the-lower-c-icon) uses IEC #16 as a temporary address. Keep it free. A failed move triggers an attempt to reverse earlier moves. Check physical addresses after an interrupted swap.

Never issue a physical number change to either TCBM type during a GEOS swap. The 1551 mask above only explains the historical code. The TCBM2SD driver returns success without changing anything and Arduino U0> persists #8/#9 to EEPROM. Neither is needed for logical placement in C/D.

### EnterDeskTop

In 3.53 entry $C22C leads to $C05D. The original selects the other drive with EOR #1 and can prefer RAM. The [ROM change](../src/kernel/kernel.s) occupies exactly $C06B–$C09C (50 bytes, offset $012D–$015E in build/high.prg including the header, map build/desktop.map). It needs no extra resident RAM. It saves the index on the stack during each attempt. The first pass uses X=$FC–$FF and accepts driveType bit 7 set. The second uses X=0–3 for physical drives. Both wrap from the current slot. Starting at C with RAM in B gives B, C, D, A. SetDevice rejects empty slots before disk access. This gives the RAM preference from `c128-geos-rom/geos/kernal/load/load1a.s` to any slot. That source checks the paired slot (current XOR 1) or loads a saved copy directly with useRamExp. If all attempts fail, show the original dialog and retry. $C09D calls SetDevice, then a guard at $C0A0 skips OpenDisk if X is nonzero. The remaining code calls GetFile and checks $8157=$34. Success restores the number from $8868 and proceeds to $C0D5.

The py65 test covers all 15 nonempty masks, four starting positions, every possible RAM position, no RAM and retry. SetDevice, OpenDisk, GetFile and the dialog are simulated. VICE confirmed a real return on A. C/D are available for isolated IEC boot. The SetDevice failure test checks that OpenDisk cannot run on the previous drive.

### ABI pitfalls

* geossym.inc has four driveType bytes ($848E–$8491) and turboFlags ($8492–$8495), but names only the A and B fields ($841E, $8430). The binary at $C30F uses split pointers at $BFFB and $BFFF. The C/D destinations are $88DC and $88EE. VICE confirmed all four 18-byte names immediately after OpenDisk. The next position $8442 is dataFileName. Extending the array would corrupt other names. Audit application access to legacy fields.
* The [warm RESET patch](reset.md) removes the original NUMDRV test at $CEDC. Besides SetDevice, inspect $C30F and DeskTop, including copy dialogs and application return. Changing two limits from $0A to $0C alone cannot enable C/D. Test with direct SetDevice calls before UI changes.
* $8000 diskBlkBuf, $8100 fileHeader, $8200 curDirHead and $8300 fileTrScTab are live buffers. Keep overlay staging elsewhere. Restore the name, directory state and BAM on switching or force a reread. Cross-drive copies must preserve application buffers.

## Detection

### Startup probes for A and B

The [loader](../src/boot/cart.s) captures the BASIC unit and probes both TCBM positions independently. It copies [probe.s](../src/boot/probe.s) from ROM offset $0417 to $0A00 before launching Exomizer. It checks port A readback and bit 1 of port B on each TPI ($FEF0 for #8, $FEC0 for #9) as in the Plus/4 KERNAL at $EDA9. The loader allows up to 65536 status polls for DOS initialization after a cold reset. Only a responding parallel port gets an empty OPEN on channel 15. The routine reads up to 64 bytes at $0800 and checks a CR-terminated status 73 for the stock 1551 banner or a TCBM2SD signature. On status 00 it tries U9 once. Pi1551 browser mode treats this as a version query. In the 2024 Arduino sketch UI and UJ call reload_sd_card and close the image. U9 does not enter that branch. An Arduino with a consumed power-on message may remain unrecognized. Unknown devices stay disabled. KERNAL calls can still block on a defective bus.

After the parallel probes, startup scans [IEC](drivers.md#iec-1541-turbo) at every remaining number without a responding TPI. It stores four profiles at $079A in the bridge and prefers a detected unit from the saved GEOS setup, then the BASIC unit if available. [Keyboard setup](rom.md#keyboard-setup) can override that choice and allocate a RAM drive to an empty slot. An absent A does not block B. The [SD2IEC prototype](drivers.md#sd2iec-compatibility) checks the version banner and queries the mounted image with G-P. Setup shows SD2/D64, SD2/D71 or SD2/D81. The native IEC paths recognize the tested 1571 and 1581 DOS banners. The 1571 path requests double-sided mode with U0>M1. A D64 in this drive is outside the tested profile.

After decompression, the bridge writes the profiles at $CEDC–$CEDF, selects the boot overlay and records its kind at $CEE0. It redirects the booter's JSR at $0994 (operand at PRG offset $0097) to initDrives. After GEOS clears RAM the hook replaces the default A type, counts the configured slots and marks each successful 1551 or IEC upload with $80. U0 and RAM slots need no turbo upload. It sets curDrive and calls SetDevice for the selected boot number. The reference booter stays byte-identical on disk.

In the [VICE experiment](drivers.md#two-drive-experiment), #9 returned 00 followed by 73,PI1551 V01.90 (TCBM2SD COMPAT),00,00. DeskTop reached MainLoop with no image mounted on B. The [py65 test](../tools/probe-test.py) also uses the Arduino power-on string and rejects ambiguous replies. Physical Arduino and 1551 behavior still need verification.

### Detection limits

A responding TPI takes priority over IEC at the same number during startup. Unknown signatures stay disabled. Alternate DOS versions, a consumed Arduino power-on banner and a hung bus still need hardware tests. A syntax error from M-R alone cannot identify TCBM2SD. Avoid UI/UJ and I on Arduino because they can reload the card. U0> modifies EEPROM. The 1571 profile requests double-sided operation. Do not assume the inserted disk matches that profile.

## 1551 and TDISK

In the [original](../reference/geos/drv1551-disasm/drv1551.s) __EnterTurbo checks flags, opens 0:TDISK*,U on cold start and sends &0:TDISK*,U. If code remains in the drive it can use M-E $0400. A disk change after successful startup may therefore work without TDISK until reset or code loss. All eight local 4disks images P4GEOS1A–4B contain TDISK 1551 as USR.

[tdisk.py](../tools/tdisk.py) reconstructs the format from $E906 and checksum routine $E979 in ROM 318008-01. Each of two records has a little-endian address, length $FA, 250 data bytes and an end-around carry checksum. The first record $0400–$04F9 has checksum $8D, the second $04FA–$05F3 has $28. Removing headers and checksums leaves **500 bytes** at $0400. SHA-256 is `2a12d77860bd658966b7adc033d24e2b52ea5284331179794919a150144c174f`.

Six images match the local tdisk 1551.usr. P4GEOS3B.D64 ends with checksum $A8 instead of $28. P4GEOS4B.D64 computes $06 and $CA against stored $8D and $28. The set includes GEOS 3.52. Code from geos_3_53.d64 and geos_3_53_demo.d64 matches the valid copies. Originals remain intact.

DeskTop P/4 also embeds the complete 508-byte USR in VLIR record 1. Its [formatter](archaeology.md#what-survives-a-format) saves and restores 416 bytes of drive RAM around N0 and calls SaveFile with the embedded utility on the success path. It calls private 1551 addresses $906E, $9071, $9074, $9077, $907E and $9083. Block this path on incompatible overlays until it uses transport-aware formatting. The embedded file can supply a reference for the ROM build. It does not remove the original cold-start dependency by itself.

The [probe](../src/boot/probe.s) recognizes the exact reply `73,CBM DOS V2.6 TDISK,00,00` from 318008-01 on either port. Similar strings or a syntax error alone do not trigger drive RAM writes. The banner is a compatibility heuristic, not a ROM checksum.

The cartridge copies the decoded 500 bytes from the last 500 bytes of the DRIVERS segment in [ROM](rom.md#memory-map-and-reservations) to temporary host RAM $5C06–$5DF9. Each M-W command is assembled separately at $0840–$085E so the same source bytes can serve both drives. Twenty 31-byte OPEN commands each carry 25 data bytes. The [upload](../src/boot/upload.s) starts after setup and mounting so the staged server includes the selected cache mode. A nonzero DOS status stops the upload and returns to setup with the failed drive letter. [The py65 test](../tools/probe-test.py) checks every packet and early termination.

After all twenty acknowledgments, initDrives sets the corresponding turboFlags byte ($8492 or $8493) to $80. The original EnterTurbo path sends M-E $0400 and sets bit 6. ExitTurbo clears bit 6 while retaining bit 7 for later reentry. This bypasses the file lookup on cold boot. The [ROM driver](../src/drivers/1551.s) routes PurgeTurbo through ExitTurbo and retains bit 7. A drive-only reset can still destroy the uploaded code without clearing the host flag.

## TCBM2SD

In the [2024 version](../reference/geos/drv1551.s) GetTCBMPortOffs returns $30, data loops hardcode $FEF0–$FEF3 and ChangeDiskDevice and NewDisk return success immediately. Boot sets NUMDRV=1. The ROM build selects the port-specific access code for #8 or #9. See [two-port tests](drivers.md#tcbm2sd-on-both-ports).

Channel 15 takes six hexadecimal bytes `55 30 op track sector 01`. Operation $00 reads and $02 writes 256 bytes. Arduino accepts these forms only inside an image. Fast loading has different semantics. Block handling in tcbm2sd.ino uses di_get_ts_image_offs and seekSet. Write acknowledgment precedes file->write and its result is used for debugging. ACK alone cannot establish durability. VerWriteBlock aliases WriteBlock. Reliable writes need firmware error handling, synchronization confirmation and independent readback bypassing shadow.

A proposed read-only firmware query would return version, image type and size, write availability and a mount counter that also changes on card removal. Current U0 cannot be assumed to provide these. The current ROM uses D64 for U0 and bypasses the shared cache. Reading a distant track is an unsafe size probe.

## Geometry and BAM

The image format is independent of slot and transport. D80/D82 are future targets for both Pi1551 image emulation and TCBM2SD. Check the actual mode for track and sector access before enabling a format. Stock 1551 hardware gains no new geometry from address mapping. Arduino diskimage.cpp recognizes five formats and translates track/sector addresses. GEOS compatibility still needs separate checks.

| Format | 256-byte sectors | Checkpoints |
|---|---:|---|
| D64 35 tracks | 683 | 18/0 header and BAM, 18/1 directory |
| D71 | 1366 | 18/0 and 53/0, boundary 35/36, second side starts at block 683 |
| D81 | 3200 | 40/0 header, 40/1 and 40/2 BAM, 40/3 directory |
| D80 | 2083 | 39/0 header, 39/1 directory, BAM 38/0 and 38/3 |
| D82 | 4166 | also 38/6 and 38/9, boundary 77/78 |

Each format has its own FindBAMBit rules, free block counts, reservations and directory chain. Separate the D81 on-disk header from the GEOS application view. GEOSCONF64 SwapDskNamData swaps name fields at offsets $04 and $90. Check the GEOS border block and VLIR too. D80/D82 need an explicit GEOS format decision. Start with reading ordinary DOS directories.

The [BAM map and TED conflict test](bam.md) cover $8200 and $8900, required DeskTop changes and CIAIDE-style paging of one additional sector.

### Starting from the second TCBM port alone

`make boot-b-test` uses the C1 cartridge with A absent. The first run mounts a private copy of GEOS.D64 on xplus4 true-drive 1551 #9. The second uses the local Pi1551 browser backend on #9 with the same image in the card root, exercising the U0 overlay and CD command. Both reached OpenDisk, DeskTop MainLoop and a second DeskTop load via $C22C. Both had curDrive=9, NUMDRV=1 and driveType=0,1,0,0. Only the true drive set turboFlags B to $C0. This does not measure Arduino timing.

## Boot image mount recovery

After setup, a TCBM2SD boot explicitly opens channel 15 on the selected unit with `CD:GEOS.D64`. Only a status starting with 00 admits the SFX. On failure the menu displays the two status digits, or dashes when OPEN failed, and waits for a new selection. Return retries. Selecting IEC or a real 1551 bypasses the mount command. No RAM disk formatting happens until this step succeeds. The test in `make probe-test` simulates error 62 followed by retry or selection of another transport. This does not time out a hung KERNAL call.
