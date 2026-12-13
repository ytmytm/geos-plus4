# Hannes memory, RAM disk and shadow caching

Keep the [Configure R GeoRAM interface](configure-vlir.md). The driver catalog stays in [C0/C1/C2 ROM](rom.md), so this design reserves no Hannes pages for it.

## Bank access first

GeoRAM exposes a small window. Hannes switches a region containing the driver itself, buffers, the high GEOS code and possibly the display. Local VICE uses $FD16 bit 7 to set the lower boundary to $1000 when clear or $4000 when set. In 256 KiB mode the low two bits select a bank, with bank 3 as home. In 1 MiB mode the emulator computes `(v & 3) + 4*(3-((v >> 2) & 3))`. Register reads force bit 6. The local 6502plus4 notes describe home bank 7, bits 0–2 and separate TED behavior. The 512 KiB profile still needs hardware verification. This VICE version also leaves 128 KiB unconfirmed.

**Probe before GEOS starts** in dedicated memory before creating user data. Leave banking disabled unless the expansion is confirmed. Select a hardware profile with a known home bank value. Reading $FD16 alone is insufficient.

1. Place common code and the transfer buffer below the boundary, clear of the stack, zero page and screen. For $1000 check the booter at $0900–$0A24 and color memory. A permanent runtime address is still open.
2. Save all candidate test bytes before writing any. Write distinct patterns, check aliases after all writes, then repeat in reverse order. Test both sides of each boundary, RAM under ROM and return to the home bank. Restore contents even on failure.
3. Observe TED, display, IRQs after return and reset behavior separately. For each revision record $FD16 value, physical bank, boundary, CPU/TED visibility and aliases. Admit only verified pages to the pool.
4. Start with one page. Copy from the base bank into the common buffer, switch banks, copy to the destination and return. Reverse for reads. Preserve interrupt state, ROM mapping, GEOS registers and the software copy of the bank register. Avoid calling $9000 code while switched. Measure time with IRQs masked. Use smaller chunks if a common page is unavailable.

## Capacity estimates

Assume total capacity includes the base 64 KiB and all extra pages through $FCFF are usable. Exclude $FD00–$FFFF. Each page holds one sector. These are upper bounds before reservations.

| Total | Extra banks | $1000–$FCFF, 237 pages/bank | $4000–$FCFF, 189 pages/bank |
|---|---:|---:|---:|
| 128 KiB | 1 | 237 | 189 |
| 256 KiB | 3 | 711 | 567 |
| 512 KiB | 7 | 1659 | 1323 |

* 128 KiB allows a small cache or reduced RAM disk. A full D64 will not fit. An initial disk could use D64 geometry with unavailable blocks marked allocated in the BAM. Skip unavailable track/sector pairs and reserve 18/0, 18/1 and the GEOS border block. Disable standard formatting that could free nonexistent blocks.
* 256 KiB at $1000 fits D64 (683 pages) with 28 pages left. Storing two seven-page overlays and two pages of 1551 code would leave 12. A full D64 exceeds capacity at $4000.
* 512 KiB at $1000 could fit D71 or two D64 images (1366 pages), leaving 293 if the banks check out. At $4000 the shortfall is 43 pages. D81 needs 3200 pages, so plan for partial caching.
* Reserve code, buffers and indexes first, then the RAM disk and finally shadow space. Reject overcommit. Never shrink a live RAM disk on image change or evict its pages as cache entries. The MagicDesk RAM1581 dump has a different header and BAM from D81.

## Shadow for each physical drive

GEOSCONF64 ShadowInit and ShadowCache clear two link bytes and OR them to detect a cached sector. Arbitrary data may legitimately start with $00,$00. For full shadow use a validity bitmap (86 bytes for D64) and a geometry-based linear index. Partial cache entries need slot, generation, track/sector and validity. Start with round-robin replacement and measure hits before adding LRU. Set limits per slot.

* Hook the shared physical read/write path. Check private calls from GetBlock, ReadBuff, OpenDisk and BAM routines that bypass public vectors.
* Populate a miss only after a successful read. Write through to the medium first. Update the copy on confirmation and invalidate on failure. Verify must read the medium. Avoid deferred writes.
* Switching slots alone does not imply a disk change. Image changes, device resets, uncertain state, formatting and communication failures invalidate the affected cache and directory context. On generation wrap clear all entries for that slot. Matching IDs and names do not establish image identity.
* For each transport verify media continuity before serving hits. Otherwise limit validity to a controlled operation or disable shadow. Applications may omit OpenDisk.
* Test two images with identical ID, name and directory but different data at the same track and sector. The first read after a swap must return the new contents. Repeat after a write failure, after visiting another slot and with a RAM disk in use.
