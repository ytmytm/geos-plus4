# BAM handling on a 64 KiB GEOS Plus/4

The [native overlays](../src/drivers/native-fs.inc) keep the header at $8200 and one additional page at $8900 for the active medium. D71 fits entirely. D81 alternates two pages in this buffer. Hannes is optional. The GEOS file routines use this layout on 64 KiB. The design notes below also cover integration work that remains open.

## Implemented file operations

D71 stores the second bitmap at $8900 and its counts from $82DD. D81 flushes the dirty page before changing between 40/1 and 40/2 and on PutDirHead. A failed flush retains the page number and dirty state. A failed read leaves the page invalid. Switching overlays discards local state. There is no rollback across writes or guarantee of recovery if a disk is removed during an update.

`make bam-test` checks all 1366 D71 and 3200 D81 bitmap positions in py65, invalid sectors, duplicate frees and injected page I/O failures. `make native-file-test` boots xplus4 3.10 with a true-drive 1571 A and 1581 B in turn on 64 KiB. Both drives save, read and delete a 509-byte file and restore both BAM sectors. The second run fills the first allocation range to force use of tracks above 35 or 40.

## GEOS64/128 memory use

Sources in `~/Maciejdev/c128-geos-rom/geos`, version in the [source inventory](sources.md). Addresses refer to host RAM at runtime. Ranges are inclusive.

| Address | Bytes | Purpose |
|---|---:|---|
| $8200–$82FF | 256 | curDirHead in inc/geossym.inc |
| $8900–$89FF | 256 | dir2Head in inc/kernal.inc, outside the overlay |
| $9000–$9D7F | 3456 | DISK_BASE in drv/drv1581.cfg, includes the drive CPU code image |
| $9C80–$9D7F | 256 | dir3Head in drv/drv1581.s, the final $100 **within** the previous range |
| $9D80–$9FFF | 640 | LOKERNAL in kernal/kernal_bsw.cfg and kernal_bsw128.cfg |

The 1581 has $0C80 = 3200 bytes before dir3Head. The 1571 driver can use that last page. [Configure R C64](configure-vlir.md) record 4 occupies 3080 bytes from $9000 through $9C07, leaving 120 bytes before the buffer. Record 3 occupies 3419 bytes through $9D5A. The RAM drivers in records 5 and 6 of both 64/128 Configure 2.1.1 and R also read $8900,X and the pair $8910,X and $9C90,X respectively. Audit RAM1581 as well as IEC.

Shared LOKERNAL includes file code and the reu segment, plus ramexp2 on C64 and low_jmptab and banking on C128. Exclude these 640 bytes from the overlay budget. On Plus/4 [RAMOps entries have different meanings](configure-vlir.md). The common tail at $96D2 limits the [active overlay](drivers.md) to 1746 bytes.

## Plus/4 conflict

* The [booter](../reference/geos/geosboot.s) at L09CD clears $0C00 bytes from $8000, including $8900. Initialize the buffer afterwards.
* KERNAL 3.53 at $C3B6 calls the fill routine through $C3C3 and $C1B4. Inline data after JSR specifies length $03E8 and the address. The first 1000 bytes ($9800–$9BE7) receive the value from $FF15 and the second ($9C00–$9FE7) from $851E. All of dir3Head overlaps the second part of TED color memory. Writing BAM data corrupts colors and refilling colors destroys the BAM. The trailing bytes of each region may also be in use.
* DeskTop P/4 V2.0 record 0 at $1956 retains direct access to both buffers. Starting at $1E05, $0520=2 clears $8900–$89FF and 3 clears $8910–$89FF and $9C90–$9D7F. The copy at $22F3 moves $8200 to $8A80, $8900 to $7E00 and, for type 3, $9C80 to $7F00 ($2315). Restoration at $2350 reverses the copies, including STA $9C80,Y at $2374. Porting FindBAMBit alone leaves these accesses unsafe.

**Verification.** [make desktop-test](../tools/desktop-test.py) executes original $C3B6 and $1E05–$1E2C in py65 with three forced drive types. [make cart-test](../tools/cart-test.py) in C0 on xplus4 with the Pi1551 backend, TCBM2SD #8 and a copy of geos_3_53-clean.d64 read $FF14=$98 in MainLoop. A pattern written at $8900–$89FF on DeskTop entry survived until reentry via EnterDeskTop. This supports using the page on that D64 path. The paired DeskTop now also has [cross-drive file copy coverage](desktop.md#why-an-empty-d81-was-full-on-the-second-batch). Printing and physical TED behavior still need tests.

## Bitmap placement

The first three rows describe the current ROM. The last two are possible extensions.

| Format | $8200 | $8900 | Page changes |
|---|---|---|---|
| D64 | 18/0 | unused | none |
| Double-sided D71 | 18/0 | 53/0 | none |
| D81 | 40/0 | 40/1 or 40/2 | track boundary 40/41 |
| D80, optional | 39/0 | 38/0 or 38/3 | by track range |
| D82, optional | 39/0 | also 38/6 and 38/9 | as for D80 |

**1571.** GetDirHead in drv/drv1571.s checks bit 7 at $8203. For tracks 36–70 the count is at $8200 + $DD + (t − 36) and the bitmap at $8900 + 3 × (t − 36) + (s div 8). Changing one block modifies two sectors. PutDirHead must handle both. CalcBlksFree only needs the counts at $8200. Skip 53/0 in single-sided mode.

**1581.** Select the page by track range 1–40 or 41–80. The count is at $8900 + $10 + 6 × ((t − 1) mod 40). The bitmap byte is 1 + (s div 8) bytes later. Shift 1 left by (s mod 8) for the mask. Skip track 40 in CalcBlksFree as in drv/drv1581.s. Check SetNextFree, AllocateBlock, FreeBlock and the direct read of dir2Head+$FA. Remove the ExitTurbo assumption that StashRAM can save dir3Head inside the driver image.

**DeskTop.** The [patched file copy path](desktop.md#why-an-empty-d81-was-full-on-the-second-batch) saves the current page at $7E00 and four bytes of allocation state at $7F00. Restoring those bytes keeps the free block count and the D81 page identity across overlay changes. The original $9C80 buffer would corrupt TED colors. Whole-disk operations still need a separate audit.

**Page switching.** In `~/Maciejdev/c128-geos-ciaide/acme/geos/drv/ide-hdd.tas` CheckBAMSector preserves r1 and r4, writes every previous valid page and sets memSectorBAM before reading. The Plus/4 port needs additional checks.

1. Compare slot, media generation and track/sector. Stop writes if media identity becomes uncertain. Retain the dirty state.
2. On page change flush a dirty page to the confirmed original medium. On failure retain the buffer and its key and abort switching. Leave the current driver in place.
3. Invalidate the buffer before reading. Assign the new key only on success. A partial read destroys the previous contents. An I/O error cannot serve as the FindBAMBit result in Z. Callers must handle errors before modifying the map.
4. PutDirHead also flushes the last dirty page. Report inconsistency after a partial multi-sector write. Paging cannot guarantee rollback after failure.

Test on image copies. Cover D71 tracks 35/36 and 70, D81 tracks 40/41 and 80, returning to the previous page, read and write failures and media swaps with identical IDs. Reopen without shadow and compare bitmaps and counts.
