# Four drives, one active disk driver

A 64 KiB Plus/4 can boot with a 1551 on A, a 1541 on B, a 1571 on C and a 1581 on D. All four drives can hold their own GEOS code in drive RAM. On the Plus/4 itself, **only the selected drive has a complete driver in RAM**. The cartridge holds the parts needed to rebuild it whenever GEOS changes drives.

GEOS keeps **four profile bytes**, replaces **1746 bytes** on a drive change and keeps **302 bytes** of shared file code, data and vectors in place. Adding a second 1541 costs no extra copy of the 1541 code in ROM. Hannes memory is available for disk contents, the sector cache, the [selected printer](hannes.md#printer-driver-cache) and accessory storage.

## From Configure 64 to the Plus/4

| Resource | GEOS 64 with an REU | GEOS Plus/4 with the cartridge |
|---|---|---|
| Source of disk drivers | Configure VLIR records | ROM images and shared code fragments |
| Storage for A–D | Four $0D80-byte slots in REU bank 0, $8300–$B8FF | Four indexes at $CEDC–$CEDF select code in ROM |
| Active driver in host RAM | $9000–$9D7F, 3456 bytes | $9000–$96D1, 1746 replaceable bytes |
| Changing a drive | SetDevice calls FetchRAM for the unit's slot | SetDevice calls a ROM installer for the unit's profile |
| Another drive of the same type | A second REU slot | The same ROM source, with the selected unit and port binding |

On the C64, [Configure](configure-vlir.md#geos64-installation-and-calls) first groups drivers by type, then stores them by unit. Four copies take $3600 bytes (13,824 bytes) in the REU. Only one of those copies occupies $9000 at a time. The $0D80 stride is a reservation, even when the file record is shorter.

The Plus/4 has a hard boundary at $9800. GEOS uses $9800 and $9C00 for the two [TED attribute planes](bam.md#geos64128-memory-use). The last 302 bytes below that boundary already contain routines used by the kernel. That leaves $0800 − $012E = $06D2 bytes for replacement. Even the C64 Configure R RAM disk records exceed this limit.

I kept the public GEOS calls and changed where the code comes from. The ROM stays installed for the entire session. After startup, swapping disks cannot remove a required driver. Loading DeskTop is a separate operation. The standard ROM and Magic64 still need the paired DeskTop on an accessible volume. Magic128 supplies all six records from ROM.

## What stays in RAM

| Plus/4 RAM | Lifetime and purpose |
|---|---|
| $CEDB, $CEDC–$CEDF, $CEE0 | Saved cartridge selector, profiles A–D and installed profile. See [profile numbers](drivers.md#first-resident-switch). |
| $8489, $AE, $88C6 | Current logical drive, current device and Plus/4 drive type mirror. The GEOS type identifies a drive family and flags. Several profiles can present that format. |
| $9000–$902F | 24 pointers for the active driver. GEOS dispatches through them. |
| $9030–$904A | Nine JMP entries, including Add2 at $9048. |
| $904B–$96D1 | Active implementation and private state. A replacement discards this state. |
| $96D2–$97FF | Shared Add2, file routines, raster wait, TCBM port table and vectors, including WriteFile at $97FA and ReadFile at $97FC. |
| $8200, $8900 | Current directory header and one additional [BAM page](bam.md). D71 keeps its second bitmap here. D81 alternates between 40/1 and 40/2. |

There are two kinds of sharing. **Resident sharing** keeps file code above $96D1 across every switch. For example, ReadFile calls $C21A, which jumps through the current pointer at $900E. The [five redirected call sites](drivers.md#common-code-experiment) let the caller survive replacement of the code below it. **ROM sharing** lets the installer combine pieces from several drivers before executing any of them.

## How the cartridge builds a driver

The [installers](../src/boot/cart.s) write through visible ROM to the underlying RAM. All destination ranges below are inclusive **Plus/4 RAM addresses**. The byte counts measure stored host data, excluding installer instructions and drive CPU programs.

| Selected profile | Starting image | What the installer supplies | Stored bytes |
|---|---|---|---:|
| TCBM2SD or Pi1551 U0, D64 | Template plus 256 generated zero bytes | Apply the [28 port operand changes](drivers.md#tcbm2sd-on-both-ports) for the second physical port | 1490 |
| 1551 or emulated 1551 | Three spans, two shared D64 ranges and 37 operand fixups | Bind a moved drive to its original TPI at $90AC–$90AE | 956 |
| TCBM2SD or Pi1551 U0, D71 and D81 | Matching 1571 or 1581 image | Reuse the D64 command sender and install the parallel transport at $90A4. The physical TPI stays fixed. | 265 once |
| IEC 1541 | TCBM2SD template | Replace $9000–$90FF, $923E–$933D and $957A–$96D1. The remaining 890 bytes already implement shared D64 operations. | 856 |
| IEC 1571 | Complete native image | Also supplies the common IEC transport for the 1581 | 1746 |
| IEC 1581 | Three spans written directly | Own $9000–$904B and $92BD–$96D1 plus 625 bytes from the 1571 at $904C–$92BC | 1121 |
| RAM1541 | TCBM2SD template | Copy four spans of 174, 50, 18 and 149 bytes. Generate the padding with NOPs. | 391 |
| RAM1571 and RAM1581 | Matching native image | Both use the same Hannes transfer code at $904C–$9220. The filesystem at $92BD remains in place. | 469 once |
| SD2IEC | Matching 1541, 1571 or 1581 image | Select by mounted format. The profile changes startup, M-E and media checks. | 0 extra overlay bytes |

This totals **7294 bytes** of host data. The installers in these segments add 581 bytes of instructions for a total of **7875 bytes** excluding the common dispatcher in START. Drive CPU programs add 2550 bytes. Together they occupy 10,425 consecutive bytes in the standard ROM, or the same amount split across Magic Cart banks 2 and 3. The [full ROM budget](rom.md#memory-map-and-reservations) accounts separately for the kernel, startup code, dispatch and cache.

## Finding the bytes in a ROM dump

The standard 32 KiB cartridge maps two 16 KiB windows at once. C0, C1 and C2 are alternative locations for the **same image**. CPU reads at $8000–$BFFF see the low half. $C000–$FBFF exposes the usable high half. Subtract $8000 from a ROM read address to get the BIN offset. The compressed kernel crosses the boundary between the halves. All the disk driver segments fit in the high half.

Magic Cart exposes one 16 KiB window at $8000–$BFFF. Write a bank number to $FDFE. For a BIN offset, multiply the bank by $4000 and add the window address minus $8000. Each populated bank reserves $8000–$84FF for a copy of START and padding. The CPU can execute the next instruction after a bank change because that instruction is at the same place in each copy.

| Magic bank | Contents | When accessed |
|---|---|---|
| 0 | BASIC entry, probes, setup, startup SFX and services | Reset, boot and return from a banked service |
| 1 | Compressed resident kernel | Cold boot or failed warm-start validation |
| 2 | Host disk drivers, installers, printer transfers and ToBASIC | SetDevice, printer selection, printing and exit |
| 3 | Drive CPU programs, then five input drivers at BIN offset $CEF6 | Drive setup and input selection. The joystick lives in the kernel. |
| 4–5 | Magic128 DeskTop, split within record 0 | Boot, EnterDeskTop and requests for additional records |
| 6–7 | Unused on Magic128 | Filled with $FF |

The following table uses **BIN offsets**, including the mirrored prefixes on Magic Cart. The last column gives the Plus/4 execution or staging location. The standard build interleaves each IEC installer with its drive program.

| Payload | geos.bin | Magic64 and Magic128 | Destination |
|---|---|---|---|
| ToBASIC and printer service | $52AC–$5374 | Bank 2 $8500–$85CB | ROM with temporary code in common RAM |
| U0 native code and TCBM installers | $5375–$55A7 | Bank 2 $85CC–$87FE | $90A4 for the 265-byte transport. Installers run in ROM. |
| TCBM2SD template | $55A8–$5B79 | Bank 2 $87FF–$8DD0 | $9000–$95D1 |
| 1551 fragments | $5B7A–$5F35 | Bank 2 $8DD1–$918C | $9000, $926E and $95D2 |
| IEC 1541 installer and spans | $612A–$64A7 | Bank 2 $918D–$950A | Three spans over the D64 template |
| IEC 1571 installer and image | $6890–$6F91 | Bank 2 $950B–$9C0C | $9000–$96D1 |
| IEC 1581 installer and spans | $716D–$74CD | Bank 2 $9C0D–$9F6D | Vectors and filesystem around the shared transport |
| RAM disk installers and spans | $770D–$7AE1 | Bank 2 $9F6E–$A342 | D64 or native patches |
| 1551 TDISK | $5F36–$6129 | Bank 3 $C500–$C6F3 | $5C06, then drive $0400 |
| 1541 server | $64A8–$688F | Bank 3 $C6F4–$CADB | $5306, then drive $0300 |
| 1571 server | $6F92–$716C | Bank 3 $CADC–$CCB6 | $4B06, then drive $0300 |
| 1581 server | $74CE–$770C | Bank 3 $CCB7–$CEF5 | $7B06, then drive $0300 |

For example, the 1581 server starts at Magic file offset $CCB7. In bank 3 the Plus/4 reads it at $8CB7, stages it at $7B06 and uploads it to $0300 in the drive. The staging space can be reused after upload. Selecting that 1581 later only needs bank 2 for its host driver.

I compared the two Magic images byte for byte. Their bank 3 payloads match. In bank 2, outside the mirrored prefix, only offsets $918E and $9F6F differ. Both are low bytes of JSR operands for `installSD`. Its address in START is $83B0 on Magic64 and $83BF on Magic128.

## Following a switch from B to D

Take the four-drive example above. The initial profiles at $CEDC–$CEDF are `02 01 09 0A`. With B selected, $8489 holds 9 and $CEE0 holds 1. Calling SetDevice with A = 11 selects D without renumbering any hardware.

1. The public entry at $C2B0 leads to [the resident selector](../src/kernel/device.s). It looks up profile 10 for D. Reselecting the same unit and profile would skip replacement. A different unit with the same profile still requires a switch.
2. The selector checks the stack and return address, masks IRQs and calls ExitTurbo through B’s live vectors. The caller must finish pending filesystem writes before switching. An ExitTurbo error stops the switch.
3. Enabling ROM hides the running GEOS kernel and the vectors at $9000. The selector saves $0100–$011C and places a 29-byte routine there. This code stays visible while it selects the cartridge, waits for raster $CC, enables ROM through $FF3E and calls $800A.
4. The standard ROM calls `switchDriver` directly. [Magic Cart](../src/boot/magic.inc) selects bank 2 first. The installer writes 76 bytes of 1581 vectors, 625 bytes of 1571 transport and 1045 bytes of 1581 filesystem into the same 1746-byte window. Magic Cart returns to bank 0.
5. The temporary routine restores system ROM selection and RAM visibility through $FDD0 and $FF3F. The selector restores the stack page, publishes D as the current device and restores the interrupt state. The next ReadBlock dispatches through the new $900E pointer.

[DeskTop swapping](devices.md#mapping-geos-numbers-to-hardware) is a different operation. It changes which device a letter represents. IEC devices can change bus numbers. A 1551 moved to D keeps its original physical port. The [cache](hannes.md#shared-shadow) tracks the owner separately so a drive selection can replace code without evicting cached sectors.

## Checking the layout

Run `make vlir magiccart device-test` and then `GEOS_TEST_MAGIC=64 python3 tools/device-test.py`. The [VLIR checks](../tools/vlir.py) compare the packed spans with assembled binaries. The [CPU test](../tools/device-test.py) executes SetDevice, checks the reconstructed RAM bytes and verifies the shared tail, stack and IRQ state. These tests model memory mapping in software. They do not measure physical TED timing.

For a new build, consult `build/cart.map`, `build/magic.map`, `build/embedded/magic.map` and the [Magic Cart packer](../tools/magic.py). The maps give CPU addresses. The packer supplies the bank prefixes that determine offsets in the final Magic BIN files.
