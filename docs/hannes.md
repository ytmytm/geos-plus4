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

## Experimental 1541 shadow

Press **S** in setup to enable a shared eight-sector cache on verified Hannes banks. The loader sets the staged 1541 flag at $5309 (drive $0303). This applies to every detected IEC 1541 for the session. In the startup menu, R can still request a RAM disk. The cache uses bank $7C pages $F4–$FB above the RAM1541 extent. Only one turbo server owns them at a time. M-E, initialization, writes and failed reads discard tags. The write command always reaches the medium. Command 4 verifies from disk.

The drive indexes track and sector tags by sector modulo eight. On a miss it returns $74–$7B and the physical sector. On a hit it returns $F4–$FB alone. Both encode the Hannes page in the low seven bits. The host temporarily installs a transfer loop in the stack page and restores the home bank for every access to the caller's buffer. Drive-side tags fit inside the IEC1541 segment.

The server samples the write-protect sensor in its idle loop and before lookup. A blocked sensor clears all tags and bypasses the cache. This is a conservative optimization for VICE 3.10 true-drive 1541 emulation. A device that swaps images without a detectable sensor transition can return stale data. Physical drives, other firmware and swaps during an active transfer are unverified. Leave this option off on those systems.

`make shadow-test` uses C1 and Hannes 256 KiB. It attaches a second disposable D64 during turbo with identical directory, ID and name but a different T1 S0. Without OpenDisk the first read must return the new bytes. The first seek after insertion can report NO SYNC, so the server retries that read once. The test checks a hit, replacement, write-through, physical verify and refill. It also compares the entire second image after exit.

## Native 1571, 1581 and 1551 shadow

Press **S** to toggle shadow and **R** to cycle through RAM disk types. The allocation changes immediately on the screen. The default for both options is OFF. With no verified expansion or no supported physical transport, shadow shows N/A. A 1541 alone always reports eight sectors. In mixed systems the displayed count is the native cache capacity and the 1541 retains its separate eight slots. These three drive models share one active [cache](../src/shadow.s). Restarting the server invalidates the previous contents. The 1541 retains its separate eight pages. TCBM2SD has no sensor protocol here.

| Allocation | Cached sectors | Data | Index in bank $7E |
|---|---:|---|---|
| 256 KiB without RAM disk | 224 | $7D at $1000–$EFFF | Track, sector and LRU order at $F800, $F900 and $FA00 |
| 1 MiB with RAM1541 or RAM1571 | 224 | $78 at $1000–$EFFF | Same LRU tables |
| 256 KiB with RAM1541 or 1 MiB with RAM1581 | 8 | $7D at $F400–$FBFF | Same LRU tables |
| 1 MiB without RAM disk | 3200 | $70–$7E, up to 224 pages each from $1000 | 400 validity bytes at $F800–$F98F |

Partial caches evict the least recently used sector. A hit moves its slot to the front. This follows the recency idea in c128-geos-256k/geos/STEPS.md. The implementation there in kernal/128k/cache.s deals with the directory track. The full cache maps (track − 1) × 40 + sector directly, leaving holes for smaller geometries. Pages fill on demand. A bitmap permits sectors beginning with two zero bytes. The 309-byte manager runs at $7E:$F400–$F534 with 715 bytes free before the index. The ROM temporarily uses $0100–$0144 for the two bridges and restores the original bytes on return.

Before returning cached data the native IEC protocol exchanges $80/$81 and a miss/hit reply. The 1571 samples $1C00 bit 4 and the 1581 checks $4000 bit 7. The 1551 uses command $87 and a latch on $01 bit 4 in the idle loop. The loader patches the staged 500-byte TDISK copy only for shadow. Writes invalidate cached data and verification reads the medium. PurgeTurbo can re-enter without a TDISK file. Keep shadow disabled if a medium change can escape detection.

`make shadow-test` repeats the same-ID replacement, write, verification, refill and turbo re-entry on disposable D64, D71 and D81 images in VICE 3.10 C1 true-drive mode with 256 KiB, plus 1581 with 1 MiB. The 1551 runs DOS 318008-01 in the emulator. No physical 1551, Pi1551 or Arduino was used. A separate [capacity check](../src/cache-full-test.s) writes 3200 distinct pages through the ROM bridge before reading them all back on the emulated 1 MiB machine. It bypasses disk transfers. The py65 test checks LRU eviction and bank aliasing.

## RAM1541 sector transfer

`make ram-driver` links [the D64 overlay](../src/ramdisk.s) at $9000–$96D1 (file offsets $0000–$06D1, build/ramdisk.map). The last 195 bytes at $960F–$96D1 are padding. Each 228-page extent uses $1000–$F3FF of a different bank. D64 indexes 0, 228 and 456 start banks $7C, $7D and $7E. The last sector is $7E:$F200. Reject invalid sectors before they can wrap into the next track.

A 26-byte temporary loop at $0100–$0119 saves the previous stack-page contents inside the overlay. It switches banks twice per byte, so even an unaligned GEOS buffer above $1000 works. IRQs stay masked throughout the transfer. No GEOS code or buffer access occurs outside the home bank. The py65 test checks writes against every linear page and tests read and verification at both ends of each extent. It does not model TED fetches.

## Requesting a RAM disk

Select **R** in setup. The choices cycle from OFF through the types that fit. Starting with a disk selected replaces any previous contents. The formatter requires three verified banks and a free slot. It prefers the boot unit's partner, skipping A, then tries B, C and D. It never replaces a detected physical drive.

[Initialization](../src/ram-init.s) creates the D64 BAM at $7D:$9100, an empty directory on 18/1 and an empty border on 18/2. Only metadata is initialized. Unallocated sectors may contain old data. GEOS sees type $81, profile 4 and no uploaded turbo code. The switch leaves one spare byte through $CF79 (build/desktop.map). ROM layout and file offsets are in [the linker summary](rom.md#memory-map-and-reservations).

`make ramdisk-test` boots the C1 cartridge and a disposable copy of GEOS.D64 on a true 1541 #8 in xplus4 with Hannes 256 KiB. It checks both drive types before and after DeskTop initialization, all 35 BAM entries, a write to T35 S16, successful and deliberately failed verification, readback after visiting the physical disk and EnterDeskTop from B. It does not test physical hardware or preservation across a cold start.

## Native RAM drives on 1 MiB

[The native transport](../src/ram-native.s) replaces $904C–$9254 in the matching IEC overlay from file offset $7219 of geos.bin. Its binary starts at $9000 and the loader skips the first 76 bytes. Link assertions check every entry point against both IEC images. The native filesystem still starts at $92BD. Profiles 11 and 12 produce drive types $82 and $83. A drive number change succeeds locally without sending IEC commands.

The [common transfer](../src/ram-transfer.inc) maps 228 pages per selector from $70. RAM1571 uses $70–$75 with headers at $71:$9100 and $74:$9000. RAM1581 uses $70–$7E. Track 40 starts at $76:$D000 with BAM pages at $D100 and $D200, directory at $D300 and GEOS border at $D400. Its last sector is $7E:$1700. Shadow uses only disjoint addresses. A large RAM disk reduces the available cache without changing the capacity of an already selected disk.

`make hannes-test` verifies every sector address on py65. `make ramdisk-test` checks the header, last sector, deliberate verification mismatch, drive switches and return to DeskTop on all three RAM disks in xplus4. `make file-test` also exercises 509-byte SaveFile, FindFile, ReadFile and DeleteFile on 1 MiB with shadow, 1551 A, 1541 B and each RAM disk as C. These tests use VICE 3.10 true drives and disposable copies. They provide no physical 512 KiB evidence.
