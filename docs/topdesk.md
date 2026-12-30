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
4. Magic 128 uses banks 4–7. I reserve $8000–$84FF in each for the common transfer code, split the resident record across two banks and pack each other record whole. The generated `magic.inc` describes its bank, source, RAM destination and size. The four windows have 9,699 spare bytes in total after the 50,461 bytes of record data and the 256-byte header.

| CPU address | Use in this build |
|---|---|
| $0400–$61CD | Resident record, including the display module area |
| $2BE2–$31B1 | Icon or text view, records 5 and 6. The larger one leaves 28 bytes |
| $61CE–$66ED and $66EE–$6C0D | Two 1,312-byte directory buffers |
| $6C0E–$7FFF | Other modules loaded on demand. The largest leaves 1,004 bytes |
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

I have not verified whole-disk copying, deleted-file recovery, every preference or clock dialog, or this build on hardware. C64-specific MP3 bank services, 64Net and native CMD or SD2IEC image management are outside the Plus/4 drive interface. Mount images externally. I have kept packaging local pending a review of upstream redistribution terms.
