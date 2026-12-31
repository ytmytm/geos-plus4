# Classic English DeskTop 2.2 for GEOS Plus/4

I ported the English branch of [Markus Kanet’s DeskTop64 V2.2](https://bitbucket.org/mkgit64/area6510/src/master/releases/geos-desktop64v2/) to GEOS 3.53. It keeps the classic eight-file pages, menus and three drive icons. For four drive icons and two directory windows, see [TopDesk](topdesk.md). The applications and desk accessories retain their original languages.

![English DeskTop, 1581 boot disk in B and RAM1581 on C](screenshots/desktop22.png)
![Input device list scrolled to show the keyboard](screenshots/desktop22-input.png)

## Trying this edition

Use the [normal prerequisites](../README.md#build-from-source) and curl. I keep this build separate from both other editions.

```sh
make desktop22          # Three 32 KiB ROMs and three boot disks
make desktop22-roms     # Also build all six Magic Cart ROMs
make desktop22-release  # Package and verify the four archives
```

Look in `build/desktop22/build/` for the ROMs and disks, or in its `release/assets/` directory for ZIP files. Extract `geos-plus4-desktop22-bootdisks.zip` and **one** of the matching `rom32`, `magic64` or `magic128` archives. Use a fresh directory. The filenames inside are shared across editions.

The ROM checks for the Plus/4 platform and minor version 2. The overlay loader uses the same class, `DeskTop P/4 V2.2`, as the info block of `DESK TOP`. Keep that file accessible for the 32 KiB and Magic 64 builds. Magic 128 contains all six records and can return from an application with no desktop on disk.

* Open A or B with **Commodore + A/B**. With A, B and C present, drag C onto A or B or press **Shift + Commodore + A/B**. C moves to the target, D moves to C and the former target moves to D. With three drives the target simply trades places with C.
* When A, B or C is missing, **Shift + Commodore + A/B/C/D** selects a configured slot. The two icons show the active pair. The system can boot from C or D even when the classic view starts on A.
* Choose **geos → select input** or press **Commodore + I**. Scroll down for KEYBOARD. I use the same staged input installation, printer cache and device exchange code as TopDesk.
* Click the clock or use **options → set clock**. Edit the US date and 12-hour time, then press Return. I use the GEOS software clock.

![GEOS kernel credits including the original Plus/4 conversion](screenshots/desktop22-geos.png)
![DeskTop credits and the enhancement line](screenshots/desktop22-info.png)

## How I built it

`make desktop22-ref` downloads two [pinned Area6510 images](area6510.md). I verify the SHA-256 digests, extract the MegaAssembler documents from `src/v2.x/desktop64-src.d81`, and compare the rebuilt records with `d64/dt64en-2.2.d64`. All 28,932 bytes match before applying [the source adaptations](../tools/desktop22.py). The original documents and ca65 translation stay in `build/desktop22-ref/`.

I link record 0 at $1956–$59CD. The five overlays share $59CE–$65FF. Record 2 ends at $64A1, leaving 350 bytes before the temporary buffer at $6600. See `build/desktop22/build/vlir/record*.map`. The 32 KiB ROM maps leave 45 bytes for Hannes, 51 for 6502plus4-256 and 44 for 6502plus4-512 between SHADOW and $FC00.

* I replaced the C64 REU driver exchange with the ROM’s SetDevice. The [drive view](../src/desktop22/drives.inc) uses temporary IEC address 16 and keeps the physical TCBM port. If both visible drives lack an overlay, I also search the other pair.
* I use the same 18 bytes of `Pad Color Pref` as the German desktop at $FB6E–$FB7F. The first two bytes set the pad hues and luminances. The next 16 supply ink colors by file type. The [color code](../src/desktop22/color.inc) writes both TED planes at $9800 and $9C00. For the Plus/4 dialog and its shadow I save 27 columns starting at column 6. The C64 rectangle started two columns too far to the right. The Plus/4 kernel draws the pointer and drag sprites.
* For 1581 names I use header offset $04, including the rename and whole-disk copy paths. For 1541 and 1571 I use $90. Allocation starts at track 1 because the native search only moves toward higher tracks. Starting at 39 could report a full D81 with hundreds of free blocks.
* The C64 AllocateBlock address $9048 is Add2 on Plus/4. During validation I keep the second D81 bitmap inside [record 1](../src/desktop22/volume.inc), away from TED. File copies save the destination bitmap, free count, page number and dirty flag across source reads.
* **Format** is a quick format of an existing DOS volume. It keeps geometry and disk ID. **BASIC** exits via ToBasic. I disabled automatic launching of C64 BASIC programs.

## Verification

I used PAL xplus4 3.10, C1 and true drives with disposable images. The [test harness](../tools/desktop22_test.py) injects GEOS pointer events and decoded keys. Screenshots, monitor logs and copies are under `build/desktop22/build/vlir/vice-*`. Run format before the corresponding whole-disk test to create its empty destination.

```sh
make desktop22-test
make desktop22-test MAGIC=64 DESKTOP22_CASES="geos mouse selector clock"
make desktop22-test MAGIC=128 DESKTOP22_CASES="about clock devices selector accessory duplicate apps"
make desktop22-test DESKTOP22_CASES="format64 diskcopy64 format71 diskcopy71 format81 diskcopy81"
```

On D64, D71 and D81 I compared both 1,000-byte TED planes with the German desktop after boot. All cells matched. I also opened and dismissed each of the seven menus on D81 and checked that the bitmap and attributes returned to their original values.

The `colors64`, `colors71` and `colors81` cases open and dismiss GEOS Info followed by DeskTop Info. I pause the desktop clock display and park the pointer before each dump so I can compare all 8,000 bitmap bytes and both 1,000-byte TED planes after each dismissal. I also check every color cell of the first eight icons against the file types and disk preferences.

I tested a 1581, 1551, 1571 and 1541 together with 64 KiB, including two successive rotations into B. I also booted D with the other three desktop files hidden. With 1 MiB Hannes I booted B on a 1581 with a 1551 on A, RAM1581 on C and cache enabled. For Magic 128 I hid the desktop on every disk.

| Menu | What I checked in VICE |
|---|---|
| geos | Both Info dialogs, printer selection, switching to KEYBOARD, SELECT PRINTER, Voreinstellung, PAD COLOR MGR, Rechner, Foto-Manager and Notizblock. |
| file | Open GeoWrite and return, duplicate its VLIR file, rename GEOPAINT, inspect file info, reject an unprintable application, delete and undelete. |
| view | Icon mode and lists sorted by size, type, date and name. |
| disk | Open, close, rename, copy, validate, erase and quick format. I also dragged GeoWrite from a floppy to RAM1581. |
| select | All pages, current page and border selection. |
| page | Append a page and check the warning on deleting the first page. |
| options | Clock editor, reset, BASIC handoff at $C241, shortcuts and exit. |

For D64, D71 and D81 I injected an allocated orphan sector and checked that validation restored the original files and free-sector map. Quick format left 664, 1,328 and 3,160 free blocks respectively. I compared whole-disk copies between matching IEC models, including all file records, free sectors and destination names. I used separate tests for the 1351 driver and the pointer-driven menus. I did not test a physical printer, real hardware or every combination of drive models and media.
