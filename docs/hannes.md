# Hannes memory, RAM disk and shadow caching

Keep the [Configure R GeoRAM interface](configure-vlir.md). The driver catalog stays in [C0/C1/C2 ROM](rom.md), so this design reserves no Hannes pages for it.

## Bank access first

GeoRAM exposes a small window. Hannes switches a region containing the driver itself, buffers, the high GEOS code and possibly the display. Local VICE uses $FD16 bit 7 to set the lower boundary to $1000 when clear or $4000 when set. In 256 KiB mode the low two bits select a bank, with bank 3 as home. In 1 MiB mode the emulator computes `(v & 3) + 4*(3-((v >> 2) & 3))`. Register reads force bit 6. The local 6502plus4 notes describe home bank 7, bits 0–2 and separate TED behavior. The 512 KiB profile still needs hardware verification. This VICE version also leaves 128 KiB unconfirmed.

### Startup probe

[The ROM probe](../src/hannes-probe.s) runs below $1000 with IRQs masked before unpacking GEOS. It requires the reset value $FF at $FD16, saves four bytes per selector ($70–$7F) before changing any, writes two complementary sets of bank markers, then restores the bytes, bank, ROM and interrupt state. The probe first tests all sixteen selectors. On failure it retries with $7C–$7F, which must give independent storage at $1000, $4000, $F3FF and $FBFF. Failure of both checks disables allocation. Temporary drive code now starts at $5C06, leaving $0A00–$0FFF for startup.

`make hannes-test` checks aliases, a $4000-only window and byte restoration with py65. The usable bank count at $100D excludes the home bank. Expect zero with 64 KiB, three with `-ramsize 256 -memoryexphack 2` and fifteen with `-ramsize 1024 -memoryexphack 3` in xplus4 3.10. Physical TED behavior and 512 KiB aliases remain unverified.

## Capacity estimates

Assume total capacity includes the base 64 KiB and all extra pages through $FCFF are usable. Exclude $FD00–$FFFF. Each page holds one sector. These are upper bounds before reservations.

| Total | Extra banks | $1000–$FCFF, 237 pages/bank | $4000–$FCFF, 189 pages/bank |
|---|---:|---:|---:|
| 128 KiB | 1 | 237 | 189 |
| 256 KiB | 3 | 711 | 567 |
| 512 KiB | 7 | 1659 | 1323 |
| 1024 KiB | 15 | 3555 | 2835 |

* 128 KiB allows a small cache or reduced RAM disk. A full D64 will not fit. An initial disk could use D64 geometry with unavailable blocks marked allocated in the BAM. Skip unavailable track/sector pairs and reserve 18/0, 18/1 and the GEOS border block. Disable standard formatting that could free nonexistent blocks.
* 256 KiB at $1000 fits D64 (683 pages) with 28 pages left. Storing two seven-page overlays and two pages of 1551 code would leave 12. A full D64 exceeds capacity at $4000.
* 512 KiB at $1000 could fit D71 or two D64 images (1366 pages), leaving 293 if the banks check out. At $4000 the shortfall is 43 pages. D81 needs 3200 pages, so plan for partial caching.
* Reserve code, buffers and indexes first, then the RAM disk and finally shadow space. Reject overcommit. Never shrink a live RAM disk on image change or evict its pages as cache entries. The MagicDesk RAM1581 dump has a different header and BAM from D81.

## Per-drive shadow

Select a column with **A–D**, then toggle **S**. Each column shows OFF, its capacity in 256-byte sectors, or a dash when unavailable. The default is OFF. An empty slot, a RAM drive and TCBM2SD have no shadow option. The current TCBM2SD protocol has no reliable image-change signal. Leave caching disabled on any device that can change media without a sensor transition.

| Verified memory | RAM disk | Shadow allocation |
|---|---|---|
| 256 KiB | None | Up to three independent 224-sector caches in $7C–$7E |
| 256 KiB | RAM1541 | None |
| 1 MiB | None | Up to four 224-sector caches from $70, or one full 3200-sector 1581 |
| 1 MiB | RAM1541 | 224 sectors per physical drive from $70, disk at $7C–$7E |
| 1 MiB | RAM1571 | 224 sectors per physical drive from $76, disk at $70–$75 |
| 1 MiB | RAM1581 | None |

A 1581 selected first on a free 1 MiB expansion reserves all 15 banks. To share with another drive, enable that drive first. Adding a RAM disk recalculates the plan before boot. An allocation that no longer fits is cleared. Turning the disk off again leaves those caches off until selected. No eight-sector fallback remains.

### What happens on a read

The [manager](../src/shadow.s) fills sectors on demand. A partial cache stores 224 sectors at $1000–$EFFF in one bank. Pages $F800, $F900 and $FA00 hold track tags, sector tags and an LRU list. A hit moves the slot to the front. A miss replaces the least recently used entry after a successful read. This recency rule follows the idea in c128-geos-256k/geos/STEPS.md, whose implementation in kernal/128k/cache.s handles the directory track. The full D81 layout uses (track − 1) × 40 + sector with 224 pages per bank and a 400-byte validity bitmap at $7E:$F800.

The loader copies the same 316 bytes to $F400–$F53B in each selected bank and in $7E, leaving 708 bytes before the index. The ROM temporarily uses $0100–$0144 for the two bridges. The first lookup runs in $7E. The low nibble of the server reply selects a bank, so the assignment follows the uploaded code through renumbering. $8n resets that bank before lookup, $9n looks up a sector and nibble F bypasses both lookup and fill. With IRQs masked, $A0 fills the bank selected by the last query at $7E:$FB00. The host restores the stack page and home mapping on return.

A hit still requires a short exchange with the running server. The 1541 and 1571 watch $1C00 bit 4. The 1581 watches $4000 bit 7. The patched 1551 TDISK uses $01 bit 4 and command $87. Writes invalidate the cache and verification reaches the medium. Starting the server again also invalidates it because media changes can escape detection while the server is stopped. Switching away through SetDevice can therefore result in a cold cache on return. A stable NewDisk request within an active session preserves the entries.

### DeskTop page changes

The old 1541 cache indexed eight tags by sector modulo eight. Other models shared one active cache. DeskTop calls NewDisk even for a page key, so the old initialization path discarded cached sectors on every change. The old 1541 activity LED also came on before checking for a hit. It now lights for physical operations.

In VICE 3.10, C1, Hannes 256 KiB, true-drive 1541 and 1551 with separate disposable GEOS.D64 copies, the [monitor test](../tools/shadow-test.py) calls the DeskTop keyboard handler at $5274. Both drives gave the same counts at $CF6C.

| Page key | Sector queries | New fills |
|---|---:|---:|
| 2 | 8 | 7 |
| 1 | 6 | 0 |
| 2 | 8 | 0 |
| 1 | 6 | 0 |

`make shadow-test` also attaches a second image with the same ID while turbo is active, then checks writes, verification, refill and turbo re-entry on 1541, 1551 (DOS 318008-01), 1571 and 1581. The [capacity check](../src/cache-full-test.s) writes 3200 distinct pages through the ROM bridge on the emulated 1 MiB machine and reads them all back without disk transfers. The py65 test checks eviction. These results do not establish sensor reliability on physical drives, Pi1551 or Arduino.

## RAM1541 sector transfer

`make ram-driver` links [the D64 overlay](../src/ramdisk.s) at $9000–$96D1 (file offsets $0000–$06D1, build/ramdisk.map). The last 195 bytes at $960F–$96D1 are padding. Each 228-page extent uses $1000–$F3FF of a different bank. D64 indexes 0, 228 and 456 start banks $7C, $7D and $7E. The last sector is $7E:$F200. Reject invalid sectors before they can wrap into the next track.

A 26-byte temporary loop at $0100–$0119 saves the previous stack-page contents inside the overlay. It switches banks twice per byte, so even an unaligned GEOS buffer above $1000 works. IRQs stay masked throughout the transfer. No GEOS code or buffer access occurs outside the home bank. The py65 test checks writes against every linear page and tests read and verification at both ends of each extent. It does not model TED fetches.

## Requesting a RAM disk

Select an empty A–D slot and press **R** in setup. The choices cycle from OFF through the types that fit. Starting with a disk selected replaces any previous contents. The formatter requires three verified banks and a free slot. Only one RAM disk can be active. A disabled physical drive still reserves its bus address.

[Initialization](../src/ram-init.s) creates the D64 BAM at $7D:$9100, an empty directory on 18/1 and an empty border on 18/2. Only metadata is initialized. Unallocated sectors may contain old data. GEOS sees type $81, profile 4 and no uploaded turbo code. The switch leaves one spare byte through $CF79 (build/desktop.map). ROM layout and file offsets are in [the linker summary](rom.md#memory-map-and-reservations).

`make ramdisk-test` boots the C1 cartridge and a disposable copy of GEOS.D64 on a true 1541 #8 in xplus4 with Hannes 256 KiB. It checks both drive types before and after DeskTop initialization, all 35 BAM entries, a write to T35 S16, successful and deliberately failed verification, readback after visiting the physical disk and EnterDeskTop from B. It does not test physical hardware or preservation across a cold start.

## Native RAM drives on 1 MiB

[The native transport](../src/ram-native.s) replaces $904C–$9254 in the matching IEC overlay from file offset $72CD of geos.bin. Its binary starts at $9000 and the loader skips the first 76 bytes. Link assertions check every entry point against both IEC images. The native filesystem still starts at $92BD. Profiles 11 and 12 produce drive types $82 and $83. A drive number change succeeds locally without sending IEC commands.

The [common transfer](../src/ram-transfer.inc) maps 228 pages per selector from $70. RAM1571 uses $70–$75 with headers at $71:$9100 and $74:$9000. RAM1581 uses $70–$7E. Track 40 starts at $76:$D000 with BAM pages at $D100 and $D200, directory at $D300 and GEOS border at $D400. Its last sector is $7E:$1700. Shadow uses only disjoint addresses. A large RAM disk reduces the available cache without changing the capacity of an already selected disk.

`make hannes-test` verifies every sector address on py65. `make ramdisk-test` checks the header, last sector, deliberate verification mismatch, drive switches and return to DeskTop on all three RAM disks in xplus4. `make file-test` also exercises 509-byte SaveFile, FindFile, ReadFile and DeleteFile on 1 MiB with 1551 A, 1541 B and each RAM disk as C. RAM1541 tests both shadows, RAM1571 tests A alone and RAM1581 disables both. These tests use VICE 3.10 true drives and disposable copies. They provide no physical 512 KiB evidence.
