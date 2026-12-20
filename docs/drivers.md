# Runtime driver replacement

Start with [the driver architecture](architecture.md) for the comparison with Configure 64, ROM bank layout and an example drive change. This page covers the individual entry points, protocols and tests.

## Verified GEOS 3.53 memory map

Ranges are inclusive. [reference/geos](../reference/geos) contains two drv1551.s files. The drv1551-disasm subdirectory holds the original 1551 driver and its parent holds the TCBM2SD adaptation.

| RAM | Bytes | Contents |
|---|---:|---|
| $8C00–$8FFF | 1024 | Low GEOS fragment from a separate PRG |
| $9000–$902F | 48 | 24 16-bit pointers including EnterTurbo and block operations |
| $9030–$904A | 27 | 9 JMP instructions. The last at $9048 reaches Add2, called from $D793 and $D7A9 |
| $904B–$96D1 | 1671 | Private driver code and data |
| $96D2–$97DD | 268 | Add2, ReadFile, FlaggedPutBlock, WriteFile, DoWriteFile and final RTS |
| $97DE–$97F7 | 26 | M-E, TDISK startup and padding |
| $97F8–$97FF | 8 | Two TCBM offsets, WriteFile and ReadFile vectors, serial number |
| $BF40–$FCFF | 15808 | High GEOS PRG fragment including the jump table and SetDevice |

TCBM2SD CODE ends at $9579, leaving $158 = 344 bytes before $96D2. The original fills the space. One variant's spare bytes cannot hold permanent data for all devices. Exclude the extra byte at $9800 from the 1551 dump. The TCBM2SD PRG starts with a two-byte load address.

Shared C64 symbols can mislead. On Plus/4 $904B already holds data and $C25C and $C25F bypass InitForIO and DoneWithIO. Banking cannot depend exclusively on those entries. The [TED color memory test](bam.md) rules out $9C80–$9D7F for dir3Head.

## Common code experiment

Both sources reference private labels directly. Keeping the old tail after replacing an overlay would execute unrelated code. [check.py](../tools/check.py) compares the original destination with the driver vector, preserves the opcode and replaces the operand.

| Instruction address | New target | GEOS dispatch |
|---|---|---|
| $96DE and $976D | JSR $C214 EnterTurbo | JMP ($9008) |
| $9700 | JSR $C21A ReadBlock | JMP ($900E) |
| $9767 | JMP $C223 VerWriteBlock | JMP ($9012) |
| $976A | JMP $C220 WriteBlock | JMP ($9010) |

Each transition costs one indirect JMP and zero extra bytes. The 302-byte reference tails then match. In the cartridge build, the obsolete 11-byte filename at $97E4–$97EE (common.prg offsets $0114–$011E including the load address) holds the [lower-border wait](hannes.md#lower-border-start-for-rom-access). The 1551 empty command still uses the $FF marker at $97EF. The shared tail stays at $96D2–$97FF. [smoke.py](../tools/smoke.py) runs ReadFile via $C1FF and WriteFile via $C1F9. TCBM2SD aliases WriteBlock and VerWriteBlock. The test distinguishes vector paths but cannot establish physical verification.

## Driver storage

The current ROM selects fixed installers by profile. Each reconstructs the overlay in RAM. The [space budget](rom.md#memory-map-and-reservations) includes all three IEC models and the Hannes drivers.

### IEC host code size

ca65/ld65 measurements from c128-geos-rom, bsw128rom variant. Host size sums all segments except `*_drivecode`. These are pre-port baselines.

| Model | Total | Drive | Host | Excess over 1746 |
|---|---:|---:|---:|---:|
| 1541 | 3330 | 844 | 2486 | 740 |
| 1571 | 3407 | 1019 | 2388 | 642 |
| 1581 | 3169 | 491 | 2678 | 932 |

Even 2048 bytes fall short. The [1541 port](#iec-1541-turbo) shares D64 code with the existing overlay and stages the drive payload separately. The [native overlays](bam.md) use a shared buffer at $8900 for the second D71 bitmap or either D81 page.

## Selecting a transport after a swap

The [slot map](devices.md#mapping-geos-numbers-to-hardware) keeps curDrive ($8489) logical. The original 1551 GetTCBMPortOffs ($90AC) indexed $97F8 by curDrive minus eight. For C/D this would read the WriteFile vector at $97FA/$97FB. The paired DeskTop uses port-specific profiles for moved parallel devices. Each profile binds the driver to its physical TPI regardless of the displayed letter.

## Switching A → B

Original SetDevice ($C2B0 → $D51D–$D54B) compares A with $AE, calls ExitTurbo ($C232) for the old drive and recognizes only 8 and 9. CMP #$0A occurs at $D528 and $D536. It loads the type from $8486,Y into $88C6, updates $8489 and returns X=0. The generic include's $BA is misleading here. ChangeDiskDevice ($C2BC) renumbers a device and cannot serve as a drive selector.

The replacement checks both profile and current slot. Even two identical drives need distinct slot state. The original 1551 EnterTurbo can call SetDevice from the live overlay, so reselecting the same slot and profile must leave that code intact. The caller must finish pending filesystem updates before changing devices. See [BAM handling](bam.md#implemented-file-operations).

## First resident switch

The ROM build redirects the public SetDevice JMP at $C2B0 to [device.s](../src/kernel/device.s). Its entry at $CEE8 handles A–D. It returns X=13 for inactive drives, unsupported profiles, unpinned parallel types on C/D and unsafe calls. The former SetDevice body now holds the two service paths and the non-disk handler. A disk selection publishes FA, drive type and curDrive at $FB57. Selecting another device stops turbo for any previous unit in A–D. EnterDeskTop now guards OpenDisk after a failed selection.

The selector is saved during boot while the high RAM is writable under ROM. The [startup probes](devices.md#startup-probes-for-a-and-b) set the four profiles. In the integration test B uses the 1551 driver at its original physical #9. The original port table remains intact. A second test uses U0 on both ports. The same resolver now selects native D71 and D81 overlays for the corresponding IEC models.

| Resident bytes in build/desktop.map | Offset in build/high.prg including header | Purpose |
|---|---|---|
| $CEDB | $0F9D | Runtime cartridge selector $05, $0A or $0F |
| $CEDC–$CEDF | $0F9E–$0FA1 | A–D profiles, 0 absent, 1 IEC 1541, 2 original 1551, 3 TCBM2SD, 4 RAM1541, 5/6 fixed 1551 A/B, 7/8 fixed TCBM2SD A/B, 9 IEC 1571, 10 IEC 1581, 11 RAM1571, 12 RAM1581, 13/14/15 SD2IEC D64/D71/D81, 16/17 U0 D71 A/B, 18/19 U0 D81 A/B |
| $CEE0 | $0FA2 | Active driver kind |
| $CEE1–$CF79 | $0FA3–$103B | Selection, cache entry and two spare bytes |
| $D51D–$D54B | $15DF–$160D | 29-byte bridge template and non-disk selection |
| $FB55–$FB6D | $3C17–$3C2F | Mode and hit bytes, publish routine, guarded OpenDisk and two spare bytes |

The switch leaves $CF78–$CF79 free. The cache segment replaces 25 padding bytes. Boot overwrites $FB6E. The [cartridge](../src/boot/cart.s) dispatches through $800A (ROM file offset $000A). The base copy spans six pages and $D2 bytes under ROM. The IEC and RAM1541 installers then apply [their own ranges](rom.md#sharing-d64-code-in-rom). They leave $96D2–$97FF intact and use no GEOS zero-page registers.

A same-drive selection skips replacement, including a call from EnterTurbo. For a change, the routine checks stack space and rejects a direct return to the overlay pages. It calls ExitTurbo before overwriting code. It saves $0100–$011C on the stack, installs a 29-byte bridge there with IRQs masked and calls it with A=driver kind, X=selector and Y=unit. A negative command enters [Hannes](hannes.md#ted-attributes-and-mapping) directly. The ROM service returns X=0 for the restore loop. The bridge restores the system ROM selector and RAM visibility. SetDevice restores the original stack-page bytes and interrupt state. Calls require the normal GEOS RAM mapping with the system ROM selected underneath. The guard checks the immediate caller only. Do not initiate swaps inside nested driver operations.

Run `make device-test` for the [py65 checks](../tools/device-test.py) with modeled ROM selection, all three banks, both IRQ states, non-disk calls, rejected selection, ExitTurbo failure, stack preservation and exact write coverage. The [VICE test](../tools/cart-test.py) uses the C2 build after MainLoop, injects a temporary B profile, calls $C2B0 for #9 then #8 and compares both RAM dumps. It exercises no physical 1551 transfer. A drive-only reset can invalidate the uploaded [TDISK code](devices.md#1551-and-tdisk) while the host still marks it as resident.


## TCBM2SD on both ports

[The build](../tools/check.py) assembles the reference driver and a temporary #9 variant. The PRG load address is $9000 for both. The offset operand at $90A2 changes from $30 to $00. Another 27 operands in the read and write loops use $FEC0–$FEC3 instead of $FEF0–$FEF3. This preserves the instruction timings in both loops. The build verifies the #9 digest and common tail and emits build/port9.inc grouped by replacement byte.

On a switch to B with profile 3, the ROM first copies the #8 image, then executes five LDA and 28 STA instructions (94 bytes) to update RAM under ROM. Switching back to A restores the original operands by copying the full overlay. Boot selects the overlay for A through the same dispatch routine. On the first [DeskTop swap](desktop.md#restoring-the-lower-c-icon) the profile records the original TPI. Profiles 7/8 select the same U0 fixups by port. For profiles 5/6 the installer replaces the 1551 port lookup at $90AC–$90AE with LDX immediate and RTS. This avoids indexing the two-entry $97F8 table with a logical C or D number. The RAM1541 keeps the same backing banks.

For IEC, ChangeDiskDevice sends the new LISTEN address through the active 1541 turbo connection. The drive sets $77 and $78 to $20 OR unit and $40 OR unit, then exits turbo. DeskTop publishes the move after acknowledgement. Renumbering persists in drive RAM until another change or a drive reset. A 1551 on TPI B can therefore coexist with an IEC drive renumbered to #9 during the session.

### Two-drive experiment

Run `make dual-build` followed by `make dual-test`. The [link script](../tools/dual-build.py) uses GNU ld and objcopy to give #9 private copies of the Pi1551 browser state and redirect the first bridge's fallback to the second. Both instances share a temporary card directory. Each maintains its own mounted image. This works for browser mode because its reset, attach and detach hooks are empty. The CPU wrapper alone would be insufficient for full 1551 emulation.

Tested with xplus4 3.10, C1, 64 KiB, Pi1551 revision 23354f2 in native browser mode and DOS ROM 318008-01 configured for both VICE drive slots. The [test](../tools/dual-test.py) mounts a copy of GEOS.D64 as BOOT.D64 on #8 from BASIC before invoking the cartridge. At DeskTop MainLoop ($C2F6) the monitor loads a [fixture](../src/tests/dual-test.asm) at $2000. The test checks NUMDRV=2 and drive types 1,1,0,0 before the fixture runs. The fixture masks IRQs, calls SetDevice ($C2B0) and mounts A.D64 and B.D64 with CD commands through the overlay's private $904D entry. It calls ReadFile ($C1FF) on track 1 sector 0 in A → B → A order, without remounting A on return. Each output page contains 254 payload bytes and two status bytes. All three payloads matched and all six status bytes were zero in build/dual/result.bin.

This tests U0 reads and runtime selection on two emulated ports. It leaves boot device selection, writes, DeskTop icon handling, physical Arduino timing and unplugged drives untested.

### Parallel image geometry

After identifying a U0 browser on TCBM #8 or #9, I [probe the mounted image](../src/boot/tcbm-image.inc) before setup. A Commodore BAM at 18/0 with type A and bit 7 of byte 3 set selects D71. Otherwise an A header selects D64. If 18/0 lacks that signature, a type D header on 40/0 selects D81. This is a header heuristic. A D81 with a convincing copy of a BAM at 18/0 can fool it. No first ACK or no matching header leaves the D64 default. Restart GEOS to change formats. The Pi1551 browser advertises TCBM2SD compatibility. I use the PI1551 prefix for display only.

The [native U0 transport](../src/drivers/tcbm-native.s) replaces the IEC part of the 1571/1581 overlays. The fixed profile retains its original TPI across swaps. It shares the D64 command sender and the IEC filesystem, including the second BAM buffer. All U0 images bypass cache. The last read byte needs its own DAV low before the bus returns to idle. Leaving DAV high stranded the Pi1551 backend in FAST BR after a successful probe.

I tested both formats on both ports with the pinned Pi1551 browser backend in xplus4, 32 KiB C1 and disposable boot images mounted from BASIC. The [test](../tools/tcbm-image-test.py) lets DeskTop paint the first page, compares its directory in RAM with the disk manifest and checks all eight first-page icons against their info blocks in a PAL screenshot. It then writes and reads the last sector and compares the entire image. Run `make tcbm-image-test` with Pillow installed for D71 on #8 with RAM1541 on B and D81 on #9.

On D71 I saw eight file icons on page 1, 38 directory entries and no double-sided disk warning on #8 and #9. I repeated #8 with 256 KiB Hannes and RAM1541. The screenshot for that case is `build/ram-u0-8-D71/desktop.png`. Arduino timing and Pi1551 2.02 on hardware still need confirmation.

### Empty image slot on TCBM2SD

Startup detects a device and the block driver checks for usable media on access. The channel 15 banner identifies the protocol. It does not say whether an image is mounted. [The boot loader](../src/boot/cart.s) never sends `CD`. Mount a D64, D71 or D81 before booting from either browser. [External swaps](devices.md#changing-media-on-tcbm2sd-and-pi1551) must preserve the format selected at boot. When booting C, an empty browser on A or B stays configured and can accept an image later. A responding TPI still occupies its port.

Both Arduino (`tcbm2sd.ino`, revision 19b1cd4) and Pi1551 (23354f2, `ParseU0` and `HandleU0Command`) require an image for block U0. Without one, they set DOS error 30 and skip the fast transfer. I confirmed `30,SYNTAX ERROR,00,00` by reading channel 15 separately after an empty Pi1551 read. Reading the channel after every U0 would conflict with the immediate data handshake on a successful command. Error 30 can also mean a malformed command.

The [U0 driver](../src/drivers/sd.s) therefore bounds the first ACK wait. `NewDisk` alone succeeds. `OpenDisk` calls GetDirHead and propagates the read error. A missing first ACK on ReadBlock, WriteBlock or VerWriteBlock returns X = $21 (NO_SYNC) after 65,536 polls. This means no transfer started. It cannot distinguish an empty slot from a slow or unresponsive device. The timeout clears the data latch, restores port A as output and raises DAV. The command phase and later bytes still have unbounded waits.

The read hook replaces the DAV store at $927D. The write hook replaces $92E2–$92E8 after the six command bytes. Carry selects the continuation. On the first write ACK the overlay resumes at $92F9 with Y = 1 to sample STATUS for byte zero. Subsequent pairs use the original loop. Before this change I reproduced an indefinite wait at $92F4. The [smoke test](../tools/smoke.py) holds ACK high on both ports and checks the error code and port restoration.

The ld65 maps `build/tcbm2sd-read.map` and `build/tcbm2sd-9-read.map` put the shared first-ACK code and counter at $957A–$95C0. This leaves 273 bytes at $95C1–$96D1 before the common tail. The overlay still takes 1746 bytes. See the [ROM map](rom.md#memory-map-and-reservations) for current free space.

`make browser-test` runs the [transfer fixture](../src/tests/browser.s) directly against the two assembled overlays in xplus4 3.10 with the Pi1551 browser backend. On both #8 and #9 I got $21 for read, write and another read with no image. After `CD:A.D64` the same session wrote bytes $00–$FF to T1/S0 and read them back. The [test](../tools/browser-test.py) compares the entire disposable image with the expected result. The backend has no physical eject button or working VICE detach hook. This verifies recovery from an empty browser and leaves physical ejection and Arduino timing untested.

I also booted the 32 KiB ROM in C1 on a PAL 64 KiB Plus/4 in xplus4 3.10. I selected C in setup with a disposable GEOS.D64 on a true-drive 1541 at #10. I left the Pi1551 browser in its card directory. All three cases reached DeskTop MainLoop ($C2F6). The profile bytes below are from $CEDC–$CEDF at DeskTop entry. The current drive is $8489 at MainLoop.

| Empty browser ports | Profiles A–D | Current drive | Subsequent OpenDisk calls |
|---|---|---|---|
| A | `03 00 01 00` | C | A $21, C $00, A $21 |
| B | `00 03 01 00` | C | B $21, C $00, B $21 |
| A and B | `03 03 01 00` | A | A $21, B $21, C $00, A $21 |

A current drive number alone does not establish that the volume is readable. In a separate experiment I added a timed unmount to a local copy of the Pi1551 test adapter. After a successful read on #8 I closed the files, deactivated the image, cleared the mounted path and reset the browser bus between commands. Two subsequent reads and a write returned $21. This simulates the protocol state after eject. The stock adapter ignores VICE detach and does not run the OLED menu that handles a parent-directory request.

### Mixed TCBM pair

Both [tests](../tools/dual-test.py) use xplus4 3.10, 64 KiB, C1, Pi1551 revision 23354f26 in browser mode on A and DOS 318008-01 on B. They use disposable copies of the clean boot disk without a standalone TDISK file. B has a distinct one-sector file payload at T1/S0.

* `make vice-build` then `make upload-test` uses VICE's own 1551 CPU for B and mounts B.D64 with `-9`. The monitor stops at $100D before decompression and M-E. All 500 bytes of 9:$0400–$05F3 in build/upload/drive9.bin matched the decoded ROM payload. A separate attempt to read B with this VICE model returned X=$21 (NO_SYNC) on T1/S0 and T17/S0. After [DOS initialization](#why-vice-returned-no_sync), `make native-test` passed the full A → B → A sequence on T1/S0 using the unmodified VICE drive model.
* `make mixed-build` then `make mixed-test` uses Pi1551 1551 emulation on B, with B.D64 inserted by the backend and fast hooks disabled. The fixture checks both drive types and turboFlags B=$80 at DeskTop MainLoop. It mounts A.D64 on A and calls ReadFile on A → B → A. Each call returned X=0 and the expected 254 bytes. The periodic Pi1551 RAM dump in build/mixed/drive9.bin retains the original code through $058A. Bytes from $058B include mutable drive parameters.

### Boot from a 1551 on A

The [same fixture](../src/tests/dual-test.asm) uses CD only on a browser port. With a 1551 on A, the disposable A.D64 already contains DeskTop and the T1/S0 test payload, so the boot disk stays inserted. The image has no standalone TDISK file. These runs used the 32 KiB C1 ROM, 64 KiB of RAM and DOS 318008-01.

| Test | A (#8) | B (#9) | Verified |
|---|---|---|---|
| `make reverse-test` | VICE 1551 | Pi1551 browser | 500 bytes on A, boot, DeskTop, A → B → A |
| `make both-test` | VICE 1551 | VICE 1551 | 500 bytes on each drive, boot, DeskTop, A → B → A |

A separate control ran the same boot image on a single VICE 1551 with drive 9 disabled. At both $09A6 and $C2F6 the current unit was 8, NUMDRV was 1 and driveType was 1,0,0,0. A's turbo flag changed from $80 to $C0.

The second case uses the ordinary xplus4 binary in VICE_BUILD. In both tests the monitor compares the uploaded payload before M-E, then checks the slot table at the first OpenDisk ($09A6) and at MainLoop ($C2F6). Each ReadFile returned X=0 and the expected 254 bytes, including the second read of A. The 1551 startup needs more emulated cycles than the U0 boot. A 40 million cycle limit interrupted a working boot, so the tests with 1551 on A allow 90 million.

All four TCBM pairings now have emulated read coverage. See [booting from B](devices.md#starting-from-the-second-tcbm-port-alone) and [file tests](#sequential-file-round-trip) for separate coverage. Hardware and drive-only reset recovery remain open.

### Why VICE returned NO_SYNC

The 1551 returned job status 3. GEOS at $93D4 adds $1E, yielding X=$21. The same 500 bytes were in drive RAM on both runs. The difference was the position of the head before M-E.

A diagnostic xplus4 build wrapped rotation_sync_found in drive/rotation.c and logged the current half-track, read mode and attach clock. With B.D64 mounted at startup, reads sampled half-track 37 in read mode with attach_clk already zero. VICE builds each missing D64 half-track as zero-filled data in diskimage/fsimage-dxx.c. There are no sync marks between tracks 18 and 19. The startup path had skipped the original DOS file open and utility load, so a first access from TDISK could encounter this state.

Sending DOS Initialize on channel 15 before M-W returned 00 and moved the head through 39 to 36 (track 18). The loader issues this command only after matching the stock 1551 banner. The Arduino implementation of I can close the active image. Initialization prepares the medium, while the M-W responses independently decide whether to publish a resident driver.

### Reopening a 1551 after a switch

A separate NO_SYNC occurred after DeskTop had already loaded from A and opened B. In xplus4 3.10 with two 1551 drives and DOS 318008-01, a diagnostic at $31F2 captured X=$21 on return from $3296. A second OpenDisk on the same A returned zero. The head position at that point is unknown.

[The runtime 1551 source](../src/drivers/1551.s) is based on my [September 2024 disassembly](../reference/geos/drv1551-disasm/drv1551.s). Edit `__OpenDisk` directly there. The runtime assembly uses the driver's own labels for `__NewDisk`, `__GetDirHead` and `__ChkDkGEOS`. `make check` assembles both versions independently and compares every byte outside the OpenDisk range before redirecting the five shared file I/O calls.

OpenDisk retries the NewDisk and GetDirHead sequence once on X=$21. It saves driveType on the stack and reuses the $8200 pointer set by GetDirHead. The replacement occupies exactly $93F3–$943A (72 bytes, no spare bytes) in build/1551-open.map. The reference build and its checksum are unchanged. The py65 smoke test injects success, persistent errors and an error change. The VICE test checks the actual partner open at $5A75, an active A at $31F2 just after OpenDisk and GEOS volume recognition at MainLoop. A VICE trace after adding a space to the BASIC greeting showed a successful return at $31F2 (X=0), then another visit to B and ExitTurbo before MainLoop. Both servers can therefore be resident but idle ($80/$80) at $C2F6. The test checks A active again after reading A → B → A.

## JiffyDOS drive ROMs

Startup compares the complete channel 15 reply before uploading code. These replies select the same drive profiles and GEOS turbo protocol as the corresponding Commodore ROMs. The Plus/4 runs its standard KERNAL. This test does not exercise the JiffyDOS host protocol.

| Private file | Channel 15 reply | SHA-256 |
|---|---|---|
| `1541.bin` | `73,JIFFYDOS 5.0 1541,00,00` | `2de4d06b4aa2a1b1129cc641a01cbac7e631de362dbd6fe2129eec7336afad53` |
| `1571.bin` | `73,JIFFYDOS 6.0 1571,00,00` | `4c0277542ec3d4cc93ece8a5c5dcc2a3fedafd3521a3be06f5d2d9ffbde85355` |
| `1581.bin` | `73,(C) 1989 JIFFYDOS 6.0 1581,00,00` | `ed5fd5b75b204c7134b6294584b80cd2b68611393549f68d0b21c5b9d1818525` |

Run `make jiffy-test JIFFYDOS_DIR=/path/to/roms` with your own files. The [test](../tools/jiffy-test.py) prints hashes for comparison. GEOS only checks the replies.

I tested the 32 KiB cartridge in C0, C1 and C2 with PAL xplus4 3.10, 64 KiB RAM, IEC traps disabled and one true drive at #8. C0 uses two 16 KiB halves. C1 and C2 use the whole image. All nine boots passed with read-only copies of D64, D71 and D81 respectively. The monitor checked the active profile and compared drive RAM at $0300 with the assembled server before starting it. It then traced DeskTop, GetFile for GeoWrite, EnterDeskTop and the return to BASIC.

I used the 1541-II firmware in the 1541 model and repeated all three boots separately with the 1541-II model. Separate tests with disposable writable images passed write, verify and turbo restart on all three drive families, plus media changes on 1571 and 1581. Physical drives remain untested.

## IEC 1541 turbo

After probing both TCBM ports, the loader waits about 2.6 million CPU cycles for drive reset. In VICE, an immediate LISTEN after reset could stall before the first secondary address. The delay is empirical. Startup scans #8–11. It skips parallel ports with register readback. Every matching channel 15 banner triggers an upload (`73,CBM DOS V2.6 1541,00,00`, with U9 attempted after 00). Among all recognized drives the loader prefers the saved BASIC unit ($AE), falling back to the lowest ready number. It does not search for a bootable volume across multiple drives. Unsupported DOS variants and bus timeouts need separate handling.

### Installation and transport

The [drive program](../src/drivers/drive1541.s) adapts the 1 MHz GEOS byte routines, head positioning, speed zones, GCR and DOS jobs from `c128-geos-rom/geos/drv/drv1541.s` at a64e2c5. The Plus/4 side uses the CPU port in place of CIA 2. Profiles 1 and 13 share one [D64 overlay](../src/drivers/iec1541.s) and [command handler](../src/drivers/geos-iec.inc). The ROM has no U1 path.

The loader issues I, then sends 40 M-W packets of 25 bytes to the 1541. It checks channel 15 after each packet. Masking the page of the $5300 source pointer with 7 maps the payload at $5306 to $0300 in drive RAM. SD2IEC receives [a short signature](#sd2iec-compatibility) instead. Both paths mark the slot resident ($80).

EnterTurbo uses the existing $CF48 stack-page bridge with IRQs masked. Y holds the IEC address, including temporary #16. A holds $10 for uploaded drive code or $30 for SD2IEC plus the low ROM selector. After the raster gate at $97E4, [startSerial](../src/boot/cart.s) keeps the cartridge at $8000 and selects the system KERNAL at $C000. It sends M-E $0300 or M-E $03DC via Plus/4 KERNAL 318004-05 and restores $90–$AA and the TED interrupt mask. The bridge restores the system selector, RAM mapping and $0100–$011C. The host marks the drive active ($C0) after the initial DATA handshake.

The 1541 VIA at $1800 transfers two bits at a time. Each falling CLK edge starts a byte. A command consists of a length and a reversed payload. The drive dispatches the subset used by the Plus/4, including the combined read ($04AF) and write ($05FE) operations from GEOS 1571 with 1541 timing. These are command identifiers, not entry addresses in the uploaded server. A sector travels from byte 255 down to 0, followed by a length of one and a DOS job result. Verify bypasses cache and consumes the entire block even on mismatch. Job result 1 means success. Other job codes map to GEOS errors by adding $1E.

With cache enabled, the uploaded 1541, 1571 and 1581 servers receive the private $0487 query. It reports the original slot and pending sensor reset before a read. A cache hit skips the sector command. Writes drop only the addressed sector on the host. Failed reads can still mark the server for invalidation. On a 1541 the first physical read after insertion refreshes the drive ID. SD2IEC skips the sensor query and uses the [header comparison](hannes.md#shared-shadow).

ChangeDiskDevice sends $0439 followed by quit ($0420). ExitTurbo preserves X on success. PurgeTurbo also stops the server. A stalled block handshake or invalid status length releases the bus, clears the resident flag and returns NO_SYNC. Further attempts refuse M-E until a fresh upload. The system KERNAL serial routines and drive-side waits can still stall.

### Memory and verification

The [ROM map](rom.md#memory-map-and-reservations) places the 38-byte installer at $DF2A. The 856 transport bytes begin at ROM file offset $5F50 ($DF50). The assembled overlay executes at $9000–$96D1 and leaves the shared GEOS tail at $96D2 intact. Drive code at file offset $62A8 maps at $E2A8, stages at $5306–$56ED and executes at $0300–$06E7. The ld65 maps build/iec1541.map and build/drive1541.map cover 1746 and 1000 bytes respectively. There are 24 bytes before the sector buffer at $0700.

`make iec-test` runs the [1541 fixture](../tools/iec-test.py) on VICE 3.10 xplus4 with 64 KiB, DOS 325302-01+901229-05, true drive emulation, traps off and a fresh D64 per run. It covers C0 PAL #8, C2 NTSC #10 and C1 PAL #11. C1 PAL #9 was also tested separately. The monitor compared the uploaded drive bytes before decompression. It checked the BAM, name, slot, turbo flags and kernel integrity, then reloaded DeskTop. The [fixture](../src/tests/iec-test.s) wrote track 1 sector 0, verified it, deliberately changed one byte in RAM and received WR_VER_ERR. After stopping and restarting turbo it read back the original pattern. ToBASIC stopped the server and an ordinary DOS I command returned 00. After emulator exit the D64 matched the expected pattern and every other byte was unchanged. The silent-peer test in `make device-test` uses py65 and synthetic port inputs.

### DeskTop timing on all three IEC drives

The comparison uses ROM 8086145 (custom bit-by-bit transfer) and 03de857 (GEOS pair transfer). Each run used xplus4 3.10 PAL, C1, 64 KiB, no Hannes cache, one true drive at #8, IEC traps disabled and a fresh copy of the same matching release image for both ROMs. The drive ROMs were 325302-01 + 901229-05, 310654-05 and 318045-02 respectively. Times are emulated seconds at 1,773,447 cycles per second.

After cold boot, stop at MainLoop ($C2F6), resume with `g $c22c` (EnterDeskTop) and record the cycle counter at DeskTop entry ($51A8) and the next MainLoop. Repeat five times per ROM without resetting the drive. The table gives medians from the preceding MainLoop stop. Both columns include opening the disk. The final column includes DeskTop initialization and directory access.

| Drive and image | Entry, custom → GEOS | Entry time saved | MainLoop, custom → GEOS | MainLoop time saved |
|---|---:|---:|---:|---:|
| 1541 D64 | 20.904 → 19.709 s | 5.7% | 37.239 → 32.613 s | 12.4% |
| 1571 D71 | 19.502 → 18.489 s | 5.2% | 32.199 → 29.189 s | 9.3% |
| 1581 D81 | 15.138 → 7.098 s | 53.1% | 28.445 → 15.945 s | 43.9% |

One cold boot per configuration from F2 injection at $D90A through MainLoop, including the default setup timeout and drive upload, took 57.364 → 53.007 s on 1541, 49.914 → 47.598 s on 1571 and 46.122 → 34.170 s on 1581. Disk rotation, file layout and drive buffering can affect the result. These measurements cover the complete drivers and DeskTop workload. Physical hardware and raw IEC bandwidth remain unmeasured.

Historical VICE stopwatch readings before multi-drive detection and menu support for unit 11 start at $D90A just before injecting F2. Both runs used the same paired D64. The old ROM was rebuilt from ec4abbe. Counts include the initial detection delay and drive upload where applicable.

| Milestone | U1 cycles | Turbo cycles |
|---|---:|---:|
| First OpenDisk call $09A6 | 8,421,803 | 17,314,185 |
| DeskTop entry $51A8 | 122,670,350 | 55,156,844 |
| MainLoop $C2F6 | 190,738,612 | 84,105,444 |

The historical 2.27× speedup covers startup to MainLoop with the earlier bit-by-bit transport.

## Sequential file round trip

`make file-test` runs the [file client](../src/tests/file-test.s) in xplus4 with Hannes 256 KiB, C1 and disposable D64 copies on a true 1551 A and a true 1541 B. The startup request assigns RAM1541 to C. On each of C, B and A the client calls SaveFile with an APPL_DATA header and 509 bytes. This forces a one-byte final data block after two full blocks of 254 bytes each. A fourth block stores the header.

After OpenDisk, FindFile supplies the T/S for ReadFile. The host checks a different pattern per unit, three trailing guard bytes, the change in free block count, all 35 BAM entries after DeleteFile and FILE_NOT_FOUND from the second lookup. All three units passed in VICE. The test uses the GEOS file API throughout. It does not cover VLIR, power loss, physical media or a nearly full directory.

The 1581 free directory search covers 36 sectors, 40/3 through 40/38. The paired disks reserve 40/39 for the GEOS border. The former 18-sector limit returned FULL_DIRECTORY after just 144 files. `make bam-test` exercises both the last free slot and the full directory case in py65.

## Native IEC sector tests

`make native-sector-test` runs xplus4 3.10 with true 1571 (310654-05) or 1581 (318045-02) on #8. It creates a disposable D71 or D81 with distinct bytes on the first and last sectors. The Plus/4 test at $2000 uploads the [server](../src/drivers/drive-native.s) via M-W and starts it via M-E. The 1571 and 1581 run the same [GEOS pair encoding](../src/drivers/iec-wire.inc) as the 1541. DOUBLE_CLOCK adds delays on the 2 MHz drive CPUs to keep the 1 MHz wire timing. The native host allows extra time for seeks and track cache refreshes. The 1571 uses U0>M1 and job 4 at $0700. The 1581 uses DOS $FF54 and job 3 at $0600. A successful RAM readback after job $90 initially hid an unchanged disk image on the 1581. Flushing with $FF6C and job $86 made the change persistent.

Both tests read T1 S0 and the final sector (T70 S16 or T80 S39), write the latter, verify correct and incorrect buffers, renumber to #10 and read back after a fresh M-E. The test compares the complete image after emulator exit. This is separate from the DeskTop boot and allocation tests.

Both servers also read a replacement image with the same disk ID without an intervening OpenDisk. On the 1581 a read of 80/39 could still return the old track after DOS jobs $92 and $B0. The server checks CIA PA7, rejects a write after a detected change with job status $0B and reads another track to evict the stale one before retrying the requested read. The test checks both complete images after exit. These results depend on VICE modelling the change signal.

The [ROM map](rom.md#memory-map-and-reservations) includes a 55-byte 1571 installer and a 76-byte 1581 installer. Host images execute at $9000–$96D1. File offsets below start at byte zero of geos.bin. Staging addresses are on the Plus/4 before GEOS starts.

| Model | Host file offset | Filesystem padding | Server file offset | Staging | Drive execution |
|---|---|---:|---|---|---|
| 1571 | $66C7 | 18 | $6D99 | $4B06–$4CE0 | $0300–$04DA |
| 1581 | $6FC0 (vectors), $6713 (shared transport), $700C (filesystem) | 1 | $7421 | $7B06–$7D44 | $0300–$053E |

See [BAM handling](bam.md#implemented-file-operations) for the independent GEOS file tests.

## SD2IEC compatibility

Mount an image before starting GEOS, for example with `OPEN 15,8,15,"CD:GEOS.D71":CLOSE 15` from BASIC. The [ROM](../src/boot/cart.s) matches the channel 15 prefix `73,SD2IEC V`, then sends the three bytes `G-P` without a partition argument. In the reviewed firmware, `parse_getpartition` in src/doscmd.c returns 31 bytes for the current partition. The first byte is the mounted image type masked with $7F. Setup checks the second byte ($E2) and accepts these combinations.

| Reply prefix | Setup | Profile | Shared host overlay |
|---|---|---:|---|
| 02 E2 | SD2/D64 | 13 | IEC 1541, 35 tracks |
| 03 E2 | SD2/D71 | 14 | IEC 1571, 70 tracks |
| 04 E2 | SD2/D81 | 15 | IEC 1581, 80 tracks |

A FAT directory or DNP returns type 1. Unknown types and DOS text replies leave the slot unused. M-R can read a configured ROM file or return fixed 1541 identification bytes from c1541_magics independently of the mount. G-P selects the overlay once at startup. Rerun setup after changing geometry. Within a geometry the shared cache checks the header and drops the written sector before transfer. It cannot detect silent replacement by another image with identical checked blocks.

The firmware must include CONFIG_LOADER_GEOS. For all three geometries the ROM requests the same GEOS fastloader. It sends `4D 2D 57 00 03 02 45 C7` as a binary M-W command. Starting from $FFFF, the two payload bytes produce CRC $B272. In firmware `src/doscmd.c`, handle_memwrite selects FL_GEOS_S23_1541 and the 1 MHz transfer functions. M-E $03DC enters load_geos. On re-entry the firmware can reuse previous_loader. A stale partial upload, missing loader support or device reset can invalidate this sequence.

The firmware receives length-prefixed command blocks in reverse order. Its shared `src/fl-geos.c` handler accepts the combined 1571 read ($04AF) and write ($05FE) commands even with 1541 timing. These save a separate status request. A read delivers 256 bytes backwards followed by a one-byte status block. Verification consumes the complete transfer even after a mismatch. Renumbering uses $0439 and quit uses $0420. This combination depends on the tested handler’s dispatch table.

The Plus/4 forces slow clock with $FF13 bit 1 and restores it on return. Each byte starts with a falling CLK edge outside the two TED attribute fetch lines. The sender writes four pairs at CPU cycles 7, 18, 31 and 44 from the edge. The receiver accounts for a stable cassette input on bit 4 of $01. Between bytes the firmware can wait for the next edge. All three drive servers use this framing. Selecting the original 1571 or 1581 loader signatures in SD2IEC would select a different 2 MHz timing routine. The Plus/4 uses the 1 MHz variant throughout.

**Next and Previous.** In the tested firmware, `geos_receive_lenblock` polls `check_keys` while waiting for the host. Next, Previous and Home call `change_disk`. The GEOS status byte only distinguishes success, write protection and other errors. The separate Wheels protocol has a CHECK_CHANGE command. Sending it through the GEOS loader would select the wrong handler.

Switch only between images of the same geometry while idle and reopen the disk before accessing files. OpenDisk checks 18/0 for D64 and D71, or 40/0, 40/2 and 40/1 for D81. Matching disk IDs alone do not prevent detection. If every checked byte matches, cached sectors can still belong to the previous image. Disable caching for such sets. Changing geometry requires restarting setup.

### Reproducing the SD2IEC test

The [official source archive](https://www.sd2iec.de/nightlies/sd2iec-1.0.0atentdead0-57-ge2dd332.tar.gz) used here is `1.0.0atentdead0-57-ge2dd332`, SHA-256 `3ed91d11a7d157dab08a2634f7fb0beb878993c38a9a1e00d6652a6f567d8263`. Make verifies and extracts this snapshot under `build/emulation/sd2iec`.

Run `make sd2iec-test` with the [VICE prerequisites](sources.md#optional-emulators), avr-gcc, avr-libc and avr-objcopy. On x86-64 Linux, dpkg-deb extracts the pinned Ubuntu libsimavr 1.6 runtime and development packages into `build/avr` without installing them. Other hosts need their own libsimavr development package. No firmware image is flashed. All generated files and the private xplus4 stay in `build/sd2iec/`.

* [Build](../tools/sd2iec/build.py) compiles the original G-P handler, loader tables, M-W and M-E handlers, GEOS block routines and AVR fastloader assembly for an ATmega1284P at 8 MHz. The fixture replaces SD storage, peripherals and DOS command delivery. The host and simulated AVR share wired-AND CLK and DATA.
* [py65](../tools/sd2iec/test.py) checks error 98 for a wrong CRC, correct recognition, all 256 byte values with cassette input low and high, write protection, mismatches, readback and address changes through #16.
* [xplus4](../tools/sd2iec/vice.py) boots C1 on PAL with one virtual device at #8. VICE supplies the banner and forwards DOS packets. A test-only KERNAL callback routes Hannes reads through VICE’s trap ROM. The AVR gets a simulated mounted partition and runs the firmware G-P parser. Turbo traffic uses the CPU port with TED active. The D64 passes on 64 KiB with no cache. With Hannes 256 KiB and **S** enabled, the EnterDeskTop reload trace shows 70, 71 and 70 cache hits for D64, D71 and D81 respectively, counting lookups minus fills. The test primes the final sector of each image, overwrites it in memory, checks positive and negative verify, restarts turbo, reads back the new data and returns to BASIC.

* The [image change test](../src/tests/sd-change.s) primes T1 S0 and injects Next and Previous into the AVR key flags. The firmware runs its own `check_keys`. The simulated `change_disk` toggles T1 S0 and one metadata byte, preserving the ID. On D81 it changes only 40/2 among the three checked sectors. Each OpenDisk must expose the expected T1 S0 byte, including after returning to the first image.

The tests passed with simavr 1.6. They do not measure electrical timing, oscillator drift, card latency or durability. Test physical SD2IEC on disposable media before relying on writes. Physical buttons, swap lists on SD cards, other firmware revisions and mixed physical buses remain unverified.

### Upload comparison

After `make pair`, use the bytes of each `build/drive*.bin` server in upload order. Set byte offset 3 to $00 with cache off or $80–$83 for the original slot A–D with cache on, following uploadAll. Start CRC-16 at $FFFF, XOR in each payload byte and shift right eight times, XORing $A001 on each outgoing one bit. Exclude the six M-W header bytes. No intermediate or final CRC at a [25-byte packet boundary](../src/boot/upload.s) matched fl_crc_table in this revision.

| Server | Bytes | Cache off | A | B | C | D |
|---|---:|---|---|---|---|---|
| 1541 | 1000 | $C957 | $8C01 | $F18B | $7715 | $0A9F |
| 1571 | 475 | $25C5 | $B019 | $C332 | $564F | $2564 |
| 1581 | 575 | $9B45 | $4530 | $CB0D | $1949 | $9774 |
