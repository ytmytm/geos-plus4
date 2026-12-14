# Hannes memory, RAM disk and shadow caching

Keep the [Configure R GeoRAM interface](configure-vlir.md). The driver catalog stays in [C0/C1/C2 ROM](rom.md), so this design reserves no Hannes pages for it.

## Bank access first

GeoRAM exposes a small window. Hannes switches a region containing the driver itself, buffers, the high GEOS code and possibly the display. Local VICE uses $FD16 bit 7 to set the lower boundary to $1000 when clear or $4000 when set. In 256 KiB mode the low two bits select a bank, with bank 3 as home. In 1 MiB mode the emulator computes `(v & 3) + 4*(3-((v >> 2) & 3))`. Register reads force bit 6. The local 6502plus4 notes describe home bank 7, bits 0–2 and separate TED behavior. The 512 KiB profile still needs hardware verification. This VICE version also leaves 128 KiB unconfirmed.

### Startup probe

[The ROM probe](../src/hannes-probe.s) runs below $1000 with IRQs masked before unpacking GEOS. It requires the reset value $FF at $FD16, saves all sixteen sample bytes before changing any, writes two complementary sets of bank markers, then restores the bytes, bank, ROM and interrupt state. Selectors $7C–$7F must give independent storage at $1000, $4000, $F3FF and $FBFF. A failed check disables allocation. Temporary drive code now starts at $5C06, leaving $0A00–$0FFF for startup.

`make hannes-test` checks aliases, a $4000-only window and byte restoration with py65. In xplus4 with a true 1541 on A and the paired D64, the count at $100D was zero with 64 KiB and three with both `-ramsize 256 -memoryexphack 2` and `-ramsize 1024 -memoryexphack 3`. All three reached $09A9. This measures a usable subset, not total installed capacity. Physical TED behavior and 512 KiB aliases remain unverified.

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

## Experimental 1541 shadow

Enter `POKE 1536,72` before the function key to enable a shared eight-sector cache on verified Hannes banks. The loader sets the staged 1541 flag at $5309 (drive $0303). This applies to every detected IEC 1541 for the session. With Space held, R can still request a RAM disk. The cache uses bank $7C pages $F4–$FB above the RAM1541 extent. Only one turbo server owns them at a time. M-E, initialization, writes and failed reads discard tags. The write command always reaches the medium. Command 4 verifies from disk.

The drive indexes track and sector tags by sector modulo eight. On a miss it returns $74–$7B and the physical sector. On a hit it returns $F4–$FB alone. Both encode the Hannes page in the low seven bits. The host temporarily installs a transfer loop in the stack page and restores the home bank for every access to the caller's buffer. Drive-side tags fit inside the IEC1541 segment. Keep the separate ROM shadow reservation for other transports.

The server samples the write-protect sensor in its idle loop and before lookup. A blocked sensor clears all tags and bypasses the cache. This is a conservative optimization for VICE 3.10 true-drive 1541 emulation. A device that swaps images without a detectable sensor transition can return stale data. Physical drives, other firmware and swaps during an active transfer are unverified. Leave this option off on those systems.

`make shadow-test` uses C1 and Hannes 256 KiB. It attaches a second disposable D64 during turbo with identical directory, ID and name but a different T1 S0. Without OpenDisk the first read must return the new bytes. The first seek after insertion can report NO SYNC, so the server retries that read once. The test checks a hit, replacement, write-through, physical verify and refill. It also compares the entire second image after exit.

## Shadow for each physical drive

GEOSCONF64 ShadowInit and ShadowCache clear two link bytes and OR them to detect a cached sector. Arbitrary data may legitimately start with $00,$00. For full shadow use a validity bitmap (86 bytes for D64) and a geometry-based linear index. Partial cache entries need slot, generation, track/sector and validity. Start with round-robin replacement and measure hits before adding LRU. Set limits per slot.

* Hook the shared physical read/write path. Check private calls from GetBlock, ReadBuff, OpenDisk and BAM routines that bypass public vectors.
* Populate a miss only after a successful read. Write through to the medium first. Update the copy on confirmation and invalidate on failure. Verify must read the medium. Avoid deferred writes.
* Switching slots alone does not imply a disk change. Image changes, device resets, uncertain state, formatting and communication failures invalidate the affected cache and directory context. On generation wrap clear all entries for that slot. Matching IDs and names do not establish image identity.
* For each transport verify media continuity before serving hits. Otherwise limit validity to a controlled operation or disable shadow. Applications may omit OpenDisk.
* Test two images with identical ID, name and directory but different data at the same track and sector. The first read after a swap must return the new contents. Repeat after a write failure, after visiting another slot and with a RAM disk in use.

## RAM1541 sector transfer

`make ram-driver` links [the D64 overlay](../src/ramdisk.s) at $9000–$96D1 (file offsets $0000–$06D1, build/ramdisk.map). The last 195 bytes at $960F–$96D1 are padding. Each 228-page extent uses $1000–$F3FF of a different bank. D64 indexes 0, 228 and 456 start banks $7C, $7D and $7E. The last sector is $7E:$F200. Reject invalid sectors before they can wrap into the next track.

A 26-byte temporary loop at $0100–$0119 saves the previous stack-page contents inside the overlay. It switches banks twice per byte, so even an unaligned GEOS buffer above $1000 works. IRQs stay masked throughout the transfer. No GEOS code or buffer access occurs outside the home bank. The py65 test checks writes against every linear page and tests read and verification at both ends of each extent. It does not model TED fetches.

## Requesting a RAM disk

Enter `POKE 1536,82` in BASIC before pressing the GEOS function key. The installer clears the byte at $0600 on reset. Startup consumes the request once. This explicit opt-in replaces any previous RAM disk. Without it the probe restores all sampled bytes and leaves the banks unallocated. The formatter requires three verified banks and a free slot. It prefers the boot unit's partner, skipping A, then tries B, C and D. It never replaces a detected physical drive.

[Initialization](../src/ram-init.s) creates the D64 BAM at $7D:$9100, an empty directory on 18/1 and an empty border on 18/2. Only metadata is initialized. Unallocated sectors may contain old data. GEOS sees type $81, profile 4 and no uploaded turbo code. The switch uses all 159 bytes through $CF79 (build/desktop.map). ROM layout and file offsets are in [the linker summary](rom.md#memory-map-and-reservations).

`make ramdisk-test` boots the C1 cartridge and a disposable copy of GEOS.D64 on a true 1541 #8 in xplus4 with Hannes 256 KiB. It checks both drive types before and after DeskTop initialization, all 35 BAM entries, a write to T35 S16, successful and deliberately failed verification, readback after visiting the physical disk and EnterDeskTop from B. It does not test physical hardware or preservation across a cold start.
