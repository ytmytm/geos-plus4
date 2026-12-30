# TopDesk for GEOS Plus/4

I built an experimental English desktop from parts of [DTopDesk64-EN 1.08a](area6510.md). It starts as the GEOS system desktop and comes back when an application calls EnterDeskTop. The bundled applications retain their original languages.

**Use a separate directory for this set.** The ROMs and disks have the same filenames as the regular builds. A 32 KiB ROM or Magic64 needs the matching TopDesk disk. Magic128 carries its own copy of TopDesk.

| D71 directory in list view | D64 directory in icon view |
|---|---|
| ![TopDesk with all four drives and eight rows of file metadata](screenshots/topdesk-list.png) | ![TopDesk displays icons from applications and accessories](screenshots/topdesk-icons.png) |

## Try it

Run `make topdesk` from the project root. On the first run the build downloads two pinned Area6510 images. I verify their hashes and rebuild all 13 English records before taking the parts used by the Plus/4 port.

1. Install `build/topdesk/build/geos.bin` in C0, C1 or C2. Use the corresponding 6502plus4 build for that board.
2. Mount `build/topdesk/build/GEOS.D64`, `GEOS.D71` or `GEOS.D81` in a matching drive. Follow [First boot](../README.md#first-boot).
3. Click A, B, C or D to open that drive directly. Clicking the same drive rereads its first page. **Next** and **Prev** follow the directory in disk order, eight slots per page.
4. Choose **Icons** to read the icons from the files. **List** shows names, sizes in blocks, GEOS types, dates and times. The list opens first to avoid reading eight extra sectors per page.
5. Click once on an application, a desk accessory or an input driver to use it. A document needs a matching application on the same disk. For example, clicking **Lyrik** opens the document in GeoWrite.
6. Click the icon above **BASIC** to leave GEOS.

This version has one directory view. It lacks overlapping windows, drag and drop, file copying, deletion, renaming and the DeskTop settings dialogs. I still use the regular German DeskTop for disk management. The experimental set is separate from the automatic release.

## What runs on Plus/4

I started from the [English rebuild](../tools/dtopdesk-build.py). I used the original drive table, artwork, mini-font and text utilities from record 0, the file icon loader from module 5, the metadata renderer and English labels from module 6, and the drive bitmap generator from module 7. The [Plus/4 entry](../src/desktop/dtopdesk.s) uses GEOS DoIcons for the drive panel and the software pointer. The [file view](../src/desktop/topdesk-files.inc) uses SetDevice, OpenDisk and the current driver. I keep an independent copy of the directory sector because the [icon reader](../src/desktop/topdesk-icons.inc) reuses the GEOS disk buffer. Before opening a file I look up its name again. For documents I match the first 12 bytes of the parent class with FindFTypes.

* The disk file remains `DESK TOP` with GEOS type 4 and sequential structure. Its class is `TopDesk P/4 V2.2`. The two existing pairing checks use the platform digit and the last version digit. The regular kernel expects 1 and this kernel expects 2. That version identifies the Plus/4 pairing only.
* The compact build loads at $3400 and starts at $3AC5. Its last byte is at $4698, leaving 2,407 bytes before the directory snapshot at $5000. I stage input drivers at $5100. Desk accessory space starts at $5C00. See `build/topdesk/build/topdesk.map` and `topdesk.lbl`.
* The 32 KiB cartridge maps leave 7, 13 and 6 bytes before $FC00 for Hannes, 6502plus4-256 and 6502plus4-512. Magic128 copies the header and executable from bank 4, using $8500–$9898. This desktop has no disk overlays.
* The TopDesk file takes 20 blocks. The disk builder gives SELECT PRINTER priority, preserves the printer driver selection and checks each file after writing. I measured 27 files and 48 free blocks on D64, 55 and 64 on D71, and 72 and 1,118 on D81. Each disk has a companion `.tsv` inventory.

## Verification

Run `make topdesk-test` to build the local archives and run [the VICE scenarios](../tools/topdesk-test.py). I used PAL xplus4 3.10, true drive emulation and disposable disk copies mounted before startup.

| ROM | Boot and drives | Coverage |
|---|---|---|
| C1 32 KiB | A 1541, B 1551, C 1571, D 1541 | D64 boot and four physical slots |
| C1 32 KiB, Hannes 256 KiB | A 1541, B 1551, C 1571, D RAM1541 | Boot C, access RAM on D and open A |
| Magic64 | A 1571, B 1551, C 1571, D 1541 | D71 boot |
| Magic128 | A 1581, B 1551, C 1571, D 1541 | D81 with all disk copies of DESK TOP renamed, including on B–D |

I inject pointer events to select each drive, page forward and back and launch GeoWrite. I use the GEOS EnterDeskTop vector for the return. The D81 case also reaches the Rechner entry and calls RstrAppl, opens Lyrik and checks the KEYBOARD driver ID at initialization. Screenshots and monitor traces are in `build/topdesk/build/test-*/`. This checks emulator behavior. I have yet to test the port on a physical Plus/4 or 6502plus4.

## Credits and distribution

I preserved the GEOSDev author field. DTopDesk64 derives from TopDesk64 V5.0de R.01. See [Markus Kanet's Area6510 notice](https://bitbucket.org/mkgit64/area6510/src/78b66474f9f1868792319468103cfbd3af46e859/README.md) for the distinction between source code and free use of programs. I keep downloaded source disks, extracted files and translated sources under `build/`. Before publishing a modified binary I would confirm that the distribution terms cover this port.
