# English TopDesk for GEOS Plus/4

I ported the English DTopDesk64 1.08a sources from [Area6510](area6510.md). This edition boots straight into TopDesk and returns there after an application exits. Click a drive icon on the left to open A, B, C or D directly. Two directory windows can stay open at once. Close one before opening a third. The Hannes disk cache does not increase this limit.

![TopDesk showing a 1581 and a 1551, with drives C and D available on the left](screenshots/topdesk.png)
![TopDesk credits and Plus/4 display information](screenshots/topdesk-info.png)

I kept the credits for Markus Kanet, TD64 – Friends, the original TopDesk authors and MegaCom Software in the Info dialog. The other programs on the disks retain their original languages.

## Trying the alternative build

Use the [normal build prerequisites](../README.md#build-from-source) and curl. I keep the upstream images and generated sources in the ignored build directory.

```sh
make topdesk          # three 32 KiB ROMs and three disk images
make topdesk-roms     # also build Magic 64 and 128
make topdesk-release  # build all files and verify four local archives
```

Look in `build/topdesk/build/release/assets/`. Extract the boot disks and **one** ROM archive into a separate directory. The filenames inside overlap with the standard edition. Use copies for testing.

| ZIP after the prefix `geos-plus4-topdesk-` | Contents |
|---|---|
| `bootdisks.zip` | D64, D71 and D81 with the TopDesk version of `DESK TOP` |
| `rom32.zip` | C0, C1 or C2. Keep the matching desktop available on disk for module reads |
| `magic64.zip` | Magic Cartridge with built-in input drivers. TopDesk still reads modules from disk |
| `magic128.zip` | Magic Cartridge with the whole desktop and input drivers embedded. Mount a boot disk for startup |

Each ROM archive includes standard Hannes and both 6502plus4 variants. Follow [First boot](../README.md#first-boot). For a first test I recommend a 1581 with the D81. The D64 has 22 files and 48 free blocks, the D71 has 54 and 64 free, and the D81 has 72 and 930 free. The standard German DeskTop uses a different class. Keep the ROM and disk editions together.

## How I built it

1. `make dtopdesk` downloads two pinned images, verifies them, extracts the MegaAssembler documents and reconstructs the English C64 executable byte for byte. [Source notes](area6510.md) describe this check and the separate early preview.
2. [The port builder](../tools/topdesk.py) edits the reconstructed source at named labels and includes [Plus/4 assembly](../src/topdesk/). I assemble record 0 first and export the relocated symbols for the twelve other records. The listings, binaries and ld65 maps are in `build/topdesk/build/vlir/`.
3. I install the resulting VLIR file as the GEOS desktop. The boot code hands control to EnterDeskTop before the resident record overwrites the loader. I use the GEOS software pointer, TED keyboard and attribute planes, English system dialog buttons and the Plus/4 disk drivers. Menu recovery and modal redraw work in base RAM.
4. Magic 128 uses banks 4–7. I reserve $8000–$84FF in each for the common transfer code, split the resident record across two banks and pack each other record whole. The generated `magic.inc` describes its bank, source, RAM destination and size. The four windows have 9,820 spare bytes in total after the 50,340 bytes of record data and the 256-byte header.

| CPU address | Use in this build |
|---|---|
| $0400–$610F | Resident record, including the display module area |
| $2BE2–$31B1 | Icon or text view, records 5 and 6. The larger one leaves 28 bytes |
| $6110–$662F and $6630–$6B4F | Two 1,312-byte directory buffers |
| $6B50–$7FFF | Other modules loaded on demand. The largest leaves 1,208 bytes |
| $9800 and $9C00 | TED luminance and color planes |

The 32 KiB maps in `build/topdesk/build/{,p6/,p70/}cart.map` leave 108, 120 and 113 bytes respectively between SHADOW and $FC00. These gaps are separate from the space for embedded records.

## Test coverage and limits

```sh
make topdesk-test
make topdesk-test MAGIC=64 TOPDESK_CASES=apps
make topdesk-test MAGIC=128 TOPDESK_CASES=windows
```

I use PAL xplus4 3.10 with 64 KiB and true drives. The harness mounts disposable copies on A (1581, 1571 or 1541), B (1551), C (1571) and D (1541). It injects pointer events for window operations, GeoWrite and copying. It calls handlers directly for drive exchange, keyboard installation, SELECT PRINTER, validation and format confirmation. For Magic 128 it hides the disk copy of the desktop on every drive.

The `mouse` case boots from B (1581) with A (1551), 1 MiB Hannes, RAM1581 on C and cache enabled. It keeps the 1351 driver active and checks for a released button and an open B directory. See [the YAPE capture procedure](input.md#yape-and-the-1351).

The `selector` case uses the same drives with joystick input and scripted pointer events. I open **geos → Desk accessories**, cancel, reopen it, select **Rechner**, verify the loaded code and close it. I check the TED border and TopDesk event handler on return. The test also opens **options → Change colors**, checks the button attributes and cancels. I use the Plus/4 `DBGETFILES` command ($10) with explicit button coordinates in record 9. The original MP3 command ($50) indexes past the Plus/4 dialog dispatch table.

I check a copied GeoWrite file against the original info block and every VLIR record. The retry case injects a ReadRecord error. Validation must reach the BAM commit routine and preserve files and free sectors. Quick format only handles existing DOS volumes, preserves the ID and clears the directory. It should leave 664, 1,328 or 3,160 free blocks. **Do not try destructive operations on valuable disks.**

For whole-disk copies I keep the source track and sector of each allocated block next to the ten-page buffer at $7600–$7FFF. I reload the source BAM after switching back from the target. For a transfer between two drives I return a failed disk selection to the caller instead of retrying it without a prompt. I use byte offset $04 for a 1581 volume name and $90 for a 1541 or 1571.

I run each copy case after its matching format case. The test zeros the empty target's free sectors, boots B, clicks **disk → Copy** and compares file metadata, all records and the free-sector map on A. I also check that the copy keeps the target volume name. These tests use pairs of matching IEC drives.

```sh
make topdesk-test TOPDESK_CASES="rename64 rename71 rename81"
make topdesk-test TOPDESK_CASES="format64 diskcopy64 format71 diskcopy71 format81 diskcopy81"
```

## Menu checks

I exercised all 47 commands in the six menus, counting the submenu choices individually. I used PAL xplus4 3.10, the 32 KiB ROM and disposable disks. I booted B (1581) with A (1551), 1 MiB Hannes, cache and C (RAM1581). I injected pointer positions and button events into GEOS with the joystick selected. This checks menu dispatch and the results below. I did not test every dialog permutation or a physical printer.

| Menu | What I checked |
| --- | --- |
| geos | Info, Desk accessories, Applications, all seven Documents filters and both Other files filters. For Other files I held the button while moving into the submenu. I launched and closed Rechner. |
| file | Open, Duplicate, Rename, Info, Print, Delete and Sort directory. Print handed a document to geoWrite. Sort directory moved the selected file to the head of the on-disk directory. With nothing selected the order stayed unchanged. |
| view | Icon and text modes, ordering by name, date, size and type, and sizes in blocks and KiB. |
| disk | Rename, Erase content, Format, Copy and Validate. |
| windows | Arrange windows, Close all windows, Select all files, Select page files, Save settings, Place automatically, Different colors and Window animation. I checked the selections, saved file and menu marks. |
| options | Reset windows, New folder, Set date/time, Change colors, Ask for copy, Save windows and Exit GEOS. I changed the date, cancelled the color dialog and traced confirmed shutdown to ToBasic. |

I also copied B to C and reopened the RAM1581. I saw matching file icons and space counters. I did not compare the RAM disk byte for byte. During development I saw an IEC restart timeout on B. I verified that an injected NewDisk failure now produces a Drive not ready dialog instead of an endless retry. This does not rule out a transport timeout on hardware.

I removed the MegaPatch commands for switching partitions or images, creating images and creating native subdirectories, including their shortcuts. **New folder** creates a TopDesk folder.

I have not verified deleted-file recovery or this build on hardware. C64-specific MP3 bank services, 64Net and native CMD or SD2IEC image management are outside the Plus/4 drive interface. Mount images externally. I have kept packaging local pending a review of upstream redistribution terms.
