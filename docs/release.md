# GEOS ROM and boot disk integration plan

The first milestone is a private, reproducible ROM and boot disk pair. The release target includes IEC, both TCBM protocols, Hannes RAM disk and shadow, startup configuration, DeskTop and input. D80/D82 can follow later. Each milestone below is a proposed test of the integrated system. Passing an isolated prototype test does not imply the corresponding milestone has passed.

## DeskTop on release disks

Include the same patched DESK TOP on every disk in a release. Extract the complete CVT from each finished image and compare it byte for byte with the DeskTop built for that ROM. The [D64 builder](../tools/bootdisk.py) compares the full CVT. The [D71 and D81 builder](../tools/native-disks.py) normalizes only the relocated sector links at CVT offsets 1–2 and 19–20 before comparison. The native images contain DeskTop and an empty border at 18/18 or 40/39. When testing media replacement, return through EnterDeskTop with the boot disk removed and another release disk mounted. User data disks may omit DESK TOP.

## First working pair

1. Build a 32 KiB ROM and a disposable D64 from the same source revision. Record checksums, linker maps, free bytes and required local inputs. Boot the generated pair in C0, C1 and C2 using the existing TCBM2SD #8 path as a control. Preserve the byte-identical reference builds.
2. Connect the [device map](devices.md#mapping-geos-numbers-to-hardware) to startup and SetDevice. Exercise it with two TCBM2SD D64 images on A and B. Move the overlay in 6502 code with no pending return into the replaced region. Remove the boot image and read A → B → A with different contents at the same track and sector. Check application RAM, IRQ state and the active mapping after success and failure.
3. Prove an independent boot on a 64 KiB machine with just one IEC 1541 at #11. No TCBM, no Hannes, no Configure profile. Start with D64 and the built-in joystick. Exercise real IEC sector reads, then GEOS OpenDisk and GetFile. D must be current and usable in DeskTop even though A–C are absent. Launch an application, replace the boot disk with a disk containing DESK TOP and return through EnterDeskTop. Repeat with a missing disk and retry. A BASIC unit-number test alone does not count.

The [two-port test](drivers.md#tcbm2sd-on-both-ports) passes the media replacement and read portion of step 2. The loader recognizes the second Pi1551 browser or [preloads TDISK into an emulated 1551](drivers.md#mixed-tcbm-pair) before decompression. General discovery, the A–D map and recovery from bus failures still need integration.

Step 3 now reaches MainLoop and reloads the [paired DeskTop](desktop.md#how-a-fourth-icon-overwrote-enterdesktop) through $C22C on each solitary 1541. The test enters $C22C from the monitor on the same disk. After reloading, the [turbo test](drivers.md#iec-1541-turbo) verifies a single sector write and an independent readback on a disposable D64. Separate tests cover file creation and deletion and same-ID media replacement under turbo. Application launch, interactive operation and EnterDeskTop recovery on missing media remain open.

Keep the compressed kernel in ROM for these tests. The current [map](rom.md) has 3396 unassigned bytes after a 1024-byte reserve for further shadow work. Before moving the kernel to disk, prove that the system PRG can be loaded from the boot volume on each transport. A second file outside the mounted D64 would change the deployment requirements.

## Decisions shared by the components

| Boundary | Contract to verify early |
|---|---|
| Boot → kernel | Preserve the boot number and known transport across decompression, RAM clearing and probing. Keep keyboard recovery available before any pointer is installed. |
| Kernel → drivers | Own the committed A–D map in resident RAM. Resolve the device identity on every selection. Separate geometry, transport, medium generation and shadow state. Preserve Add2 and the common file vectors. |
| DeskTop → kernel | Prepare a proposed permutation. Verify IEC moves and update GEOS state before redraw. Keep TCBM ports and RAM allocations fixed. Never dispatch an IEC request through automatic TCBM selection. |
| ROM and Hannes → RAM | Locate code, stack and transfer storage visible during each mapping change. Test return to the home bank with TED and IRQ active. The current resident switch uses the same high RAM as the separate resolver experiment. Combine them only after measuring the new layout. |
| Configure → running system | Read configuration after the first successful volume open. Save input calibration to the original boot volume. Install the selected driver before normal pointer interrupts. The system must work after boot disk removal. |

## Completing the release

* **Disk drivers and media.** Exercise physical 1551 and Pi1551 emulation, TCBM2SD and IEC 1541/1571/1581. Include all TCBM pairings and IEC-only configurations. Restore drive code from ROM after a drive reset. Verify [D64/D71/D81 allocation](bam.md), directory updates, VLIR, writes and independent readback on disposable copies. Audit DeskTop format and copy paths for private 1551 calls before enabling them.
* **DeskTop.** Test sparse slots, three icons and four devices, mixed swaps and failed moves. After a swap check which data an application actually reads. Test warm RESET and return with DESK TOP on each slot.
* **Hannes.** Start the [bank and TED probe](hannes.md) alongside the first ROM bridge work. Establish a safe transfer of one page before building the RAM disk. Add shadow after physical I/O and media-change detection work. Verify changed media with identical names and IDs, failed writes and uncached verification. Record each expansion size separately. Require real 6502plus4 alias and TED results for 512 KiB. Repeat cold boot without expansion.
* **Startup and input.** Test [keyboard-only selection](input.md), joystick recovery, 1351, KoalaPad and analog PC joystick on identified interfaces. Confirm calibration survives a cold boot. Exercise movement during disk transfers and bank switches.
* **Distribution.** Record firmware, emulator, mounting procedure and hardware results separately. Check [redistribution rights](sources.md) for all components before publishing the pair. Keep private binaries in build/.
