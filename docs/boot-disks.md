# GEOS Plus/4 boot disks

All three images contain the patched DeskTop, six input drivers, GeoPaint and GeoWrite. Use a writable copy. Keep a second disk for large documents.

| Image | Files | Used data blocks | Free data blocks | Highlights |
|---|---:|---:|---:|---|
| GEOS.D64 | 19 | 613 | 51 | Tastatur II, Lyrik, preferences and three MPS drivers |
| GEOS.D71 | 38 | 1264 | 64 | Also GEOS DEMO, Rechner, Foto-Manager, Notizblock and printer drivers |
| GEOS.D81 | 72 | 2146 | 1014 | Fonts, artwork, 17 printer drivers and source files |

## DeskTop pages

I put DESK TOP, GeoWrite and GEOPAINT first on all three disks. The remaining applications come next, followed by desk accessories, input drivers and the other files. I reorder the directory after selecting files so the order on screen does not affect what fits.

| Image | Rest of page 1 | More desk accessories on page 2 |
|---|---|---|
| D64 | Voreinstellung, PAD COLOR MGR, DRUCKERWAHL, JOYSTICK, 1351 | None |
| D71 | GEOS DEMO, PAINT DRIVERS, Voreinstellung, PAD COLOR MGR, DRUCKERWAHL | Rechner, Foto-Manager, Notizblock |
| D81 | GEOS DEMO, PAINT DRIVERS, GeoBitMap, Printer Edit, Printer Creator | Voreinstellung, PAD COLOR MGR, DRUCKERWAHL, Rechner, Foto-Manager, Notizblock, SELECT PRINTER |

## Selection and verification

I use the [eight original disk sides](../reference/plus4/4disks) in order from 1A, 1B through 4A, 4B. These are GEOS 3.52 disks. I reserve space for the patched 3.53 DeskTop and the six current input files before selecting the rest. I exclude the original `DESK TOP`, `GEOS 3.52`, `GEOS BOOT`, `GEOS KERNAL` and `TDISK 1551`. The ROM supplies the boot and drive code.

I take `Preferences` and `Pad Color Pref` from the [clean 3.53 disk](../reference/plus4/geos_3_53-clean.d64) in place of the two suffixed files on 1A. DeskTop, Voreinstellung and PAD COLOR MGR use the short names. With `Preferences.+/4` and `Pad Color Pref+4` I saw the default monochrome pad. I check the Preferences load at $3510 and all 18 pad colors at $FB6E–$FB7F after startup on each format.

On D64 I select applications and data through side 2A, then use part of the 64-block reserve for the three printer drivers from 2A. Page 3 lists `MPS-803 SD`, `MPS-803 DD` and `MPS-801` in that order. They occupy 16 blocks together.

On D81 I keep printer drivers (GEOS type 9) from 1A–2B only. All 17 come from 2A. I omit 96 from 3A and 72 from 4B while retaining the other file types, including Printer Creator, Printer Edit and printer source files. The 72 entries occupy nine pages in DeskTop. A tenth page is empty and ready for the first save. [DeskTop can display at most 18 pages](desktop.md#why-desktop-showed-only-144-files-on-d81).

The [builder](../tools/disk-library.py) keeps the first file with each name in directory order. For the general selection it skips any file that would leave fewer than 64 free data blocks, then tries the next file. For example, GEOS DEMO uses 503 blocks. It fits on D71 and D81. On D64 skipping it leaves room for GeoWrite from 2A. A later copy never replaces the first one.

`make pair` and `make release` write `build/GEOS.D64.tsv`, `build/GEOS.D71.tsv` and `build/GEOS.D81.tsv`. Each row gives the source, block count and file name. `build/disk-duplicates.tsv` lists all 30 repeated entries. The ZIP contains only the three images. Tests that need fixed icon positions, a missing GeoWrite on the destination or the Rechner accessory on D64 use separate images under `build/fixtures/`.

I count actual sectors, including the info block and VLIR index. The 2A directory reports six blocks for DRUCKERWAHL, which uses seven. The first copy on 1A has the correct count. On 3B the Roma_GE entry says 32803 blocks ($8023). Its chains occupy 35 blocks ($0023), the count written to D81. The originals stay unchanged.

The builder reads every output file back, compares the directory metadata, info block and logical contents of every record, checks for cross-linked sectors and verifies BAM counts and the free-space reserve. I tested saving, finding, reading and deleting a 509-byte file in xplus4 on all three formats. On D81 the new entry follows the 72 supplied files. The VICE input disk test compares the names in DeskTop RAM with all three manifests. I also tested loading GeoWrite from each image under JiffyDOS. I have not run every application or tested the printer drivers on hardware.

## Differences between copies

I compared each later copy with the first one, ignoring relocated sector addresses and padding past the end of data. Info means the GEOS info block. Record numbers and byte offsets start at zero. A byte difference alone does not establish which copy is correct.

| File | First | Later | Differences |
|---|---|---|---|
| GeoWrite | 2A | 4A | Two bytes. Record 0 at $FD changes from $2F to $AF. Record 4 at $6F1 changes from $11 to $91. |
| GEOPAINT | 1A | 2B | Same records. Six info bytes differ and the later copy is locked. |
| Voreinstellung | 1A | 2A | Same data, 55 info bytes differ. |
| DRUCKERWAHL | 1A | 2A | Same data, 23 info bytes differ and the directory count is wrong on 2A. |
| PAD COLOR MGR | 1A | 2A | One byte at $7EF changes from $65 to $A5. |
| Preferences.+/4 | 1A | 2A, 2B | Seven and six data bytes respectively, plus timestamps. |
| University_GE | 2A | 3B | One byte each in records 10 and 24, two info bytes and the timestamp. |
| Printer Creator | 3A | 4B | One byte at $7EF changes from $98 to $18. |
| Anleitung | 3A | 4B | One info byte, one byte in record 0 and 26 bytes in record 1. |
| `*FX-800/1000` | 3A | 4B | Eight data bytes at $1E9–$1EF and $225. |
| CITIZEN 120 D | 3A | 4B | The first two bytes change from $4C $F2 to $02 $04. |

Four copies match exactly after relocation. MPS-803 SD on 4A matches 2A. LC-10 OPTI, Printer Edit and SELECT PRINTER on 4B match 3A.

### Excluded system files

| File | First | Later | Differences |
|---|---|---|---|
| GEOS 3.52 | 1A | 2A | Same data, 60 info bytes differ. |
| GEOS BOOT | 1A | 2A | Two data bytes at $22–$23. |
| GEOS KERNAL | 1A | 2A | 6421 bytes in record 0. |
| DESK TOP | 1A | 1B, 2A, 2B, 4A | All four differ in the timestamp, info and records 2, 4 and 5. Record 0 also differs on 1B and 2B. Record 1 also differs on 2A. |
| TDISK 1551 | 1A | All other sides | The info and timestamp differ. Only 3B and 4B also differ in the data, by one and 57 bytes respectively. See [TDISK checksums](devices.md#1551-and-tdisk). |
