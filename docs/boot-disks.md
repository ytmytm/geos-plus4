# GEOS Plus/4 boot disks

All three images contain the patched DeskTop, seven input drivers, GeoPaint, GeoWrite and SELECT PRINTER. Use a writable copy. Keep a second disk for large documents.

| Image | Files | Used data blocks | Free data blocks | Highlights |
|---|---:|---:|---:|---|
| GEOS.D64 | 21 | 616 | 48 | Tastatur II, Lyrik, preferences and three MPS drivers |
| GEOS.D71 | 55 | 1264 | 64 | Six fonts, Rechner, Foto-Manager, Notizblock and 17 printer drivers |
| GEOS.D81 | 72 | 2142 | 1018 | GEOS DEMO, eleven fonts, artwork, 17 printer drivers and source files |

## DeskTop pages

I put DESK TOP, GeoWrite and GEOPAINT first on all three disks. The remaining applications come next, followed by desk accessories, fonts, documents, data such as Preferences, other files, input drivers and finally printer drivers. I reorder the directory after selecting files so the order on screen does not affect what fits.

| Image | Rest of page 1 | More desk accessories on page 2 |
|---|---|---|
| D64 | Voreinstellung, PAD COLOR MGR, SELECT PRINTER, Tastatur II, Lyrik | None |
| D71 | PAINT DRIVERS, GeoBitMap, Printer Edit, Printer Creator, Voreinstellung | PAD COLOR MGR, Rechner, Foto-Manager, Notizblock, SELECT PRINTER |
| D81 | GEOS DEMO, PAINT DRIVERS, GeoBitMap, Printer Edit, Printer Creator | Voreinstellung, PAD COLOR MGR, Rechner, Foto-Manager, Notizblock, SELECT PRINTER |

## Selection and verification

I use the [eight original disk sides](../reference/plus4/4disks) in order from 1A, 1B through 4A, 4B. These are GEOS 3.52 disks. I reserve space for the patched 3.53 DeskTop and the seven current input files before selecting the rest. I exclude the original `DESK TOP`, `GEOS 3.52`, `GEOS BOOT`, `GEOS KERNAL` and `TDISK 1551`. The ROM supplies the boot and drive code.

I take `Preferences` and `Pad Color Pref` from the [clean 3.53 disk](../reference/plus4/geos_3_53-clean.d64) in place of the two suffixed files on 1A. DeskTop, Voreinstellung and PAD COLOR MGR use the short names. With `Preferences.+/4` and `Pad Color Pref+4` I saw the default monochrome pad. I check the Preferences load at $3510 and all 18 pad colors at $FB6E–$FB7F after startup on each format.

On D64 I include `SELECT PRINTER` from 3A and `CHECK SCRAP` from 4B, then use part of the 64-block reserve for the three printer drivers from 2A. Page 3 lists `MPS-803 SD`, `MPS-803 DD` and `MPS-801` in that order. They occupy 16 blocks together.

On D71 and D81 I keep printer drivers (GEOS type 9) from 1A–2B only. All 17 come from 2A. I skip 96 from 3A and 72 from 4B so that later fonts, documents and source files can fit. D81 fills nine pages in DeskTop. [DeskTop can display at most 18 pages](desktop.md#why-desktop-showed-only-144-files-on-d81).

The [builder](../tools/disk-library.py) keeps the first file with each name in directory order. For the general selection it skips any file that would leave fewer than 64 free data blocks, then tries the next file. I reserve the 503-block GEOS DEMO for D81. D64 never had room for it. On D71 I use the space for files from the later disk sides. A later copy never replaces the first one.

`make pair` and `make release` write `build/GEOS.D64.tsv`, `build/GEOS.D71.tsv` and `build/GEOS.D81.tsv`. Each row gives the source, block count and file name. `build/disk-duplicates.tsv` lists all 30 repeated entries. The ZIP contains only the three images. Tests that need fixed icon positions, a missing GeoWrite on the destination or the Rechner accessory on D64 use separate images under `build/fixtures/`.

I count actual sectors, including the info block and VLIR index. The 2A directory reports six blocks for DRUCKERWAHL, which uses seven. The first copy on 1A has the correct count. On 3B the Roma_GE entry says 32803 blocks ($8023). Its chains occupy 35 blocks ($0023), the count written to D81. The originals stay unchanged.

The builder reads every output file back, compares the directory metadata, info block and logical contents of every record, checks for cross-linked sectors and verifies BAM counts and the free-space reserve. I tested saving, finding, reading and deleting a 509-byte file in xplus4 on all three formats. On D81 the next file starts page 10. The VICE input disk test compares the names in DeskTop RAM with all three manifests. I also tested loading GeoWrite from each image under JiffyDOS. I have not run every application or tested the printer drivers on hardware.

## Printer selection

I kept `SELECT PRINTER` (3A, five blocks) and dropped `DRUCKERWAHL` (1A, seven blocks) from the boot images. They are different versions of the same accessory by Ciprina & Bonse, with the same GEOS class, `select printer`. Both ask FindFTypes for up to 12 printer drivers. In xplus4 both showed the same 12 choices on D81 and set the same driver name at $8465. The builder checks that each disk has exactly one copy of this class.

Use the **SELECT PRINTER from these disks**. DeskTop automatically selects the first printer when none is set. To change it, open SELECT PRINTER on the disk containing your driver and choose its name. With Hannes, you can then remove the disk. Without Hannes, keep the driver available on disk.

I changed [SELECT PRINTER](../src/desktop/select-printer.s) and [DeskTop](../src/desktop/desktop-record0.s) to use GetPtrCurDkNm ($C298). The system supplies the current drive’s name for all three formats. The original selector read $8290 directly, leaving a blank field on D81 where the name starts at $8204. I moved the selector’s twelve 17-byte rows to $6043 within its declared swap range. The new code fits in the original five blocks.

After a successful load I redirect GetFile ($C208) to $CE9F. As in GEOS 128, the fast path requires r6 to point to PrntFilename ($8465) and r0L to be zero. GeoWrite and GeoPaint use this convention. The [Hannes copy](hannes.md#printer-driver-cache) restores $7900–$7F3F and $8100–$81FF. Other requests still enter $D419. DeskTop rereads its directory after automatic selection because the printer workspace overlaps the last six pages and the border. SELECT PRINTER disarms the old hook before replacing a driver. A failed replacement leaves disk loading enabled. Older selectors that only change the filename cannot update the cached bytes.

In PAL xplus4 3.10 I ran `make printer-test` on disposable disks. After selecting MPS-803 DD on D64 or NL-10 OPT (GC) on D71 and D81, I returned through RstrAppl, detached the image and cleared the destination. GetFile restored the complete driver area and header and left $7F40–$7FFF untouched. I also checked D81 with 64 KiB and the disk still mounted. I tested loading only. I have yet to send a physical print job.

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
