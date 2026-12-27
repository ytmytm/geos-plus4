# Hannes memory, RAM disk and shadow caching

The [Configure R GeoRAM interface](configure-vlir.md) provided the starting point. The [ROM](rom.md) holds the driver catalog. See [actual capacities](#shared-shadow) for the cache sector counts after reservations.

## Bank access first

GeoRAM exposes a small window. Hannes switches a region containing the driver itself, buffers, the high GEOS code and possibly the display. Local VICE uses $FD16 bit 7 to set the lower boundary to $1000 when clear or $4000 when set. In 256 KiB mode the low two bits select a bank, with bank 3 as home. In 1 MiB mode the emulator computes `(v & 3) + 4*(3-((v >> 2) & 3))`. VICE forces bit 6 on reads. I never use this emulator-specific readback. The local 6502plus4 notes describe home bank 7, bits 0–2 and separate TED behavior. I follow the [SukkoPera Hannes512 GAL equations](https://github.com/SukkoPera/Hannes512/blob/5afc0b3/gal/hannes_main.inc) for the eight-bank layout. Bits 0–2 select the bank and bit 3 stays high in the 512 KiB allocation. Bits 4 and 5 stay high. In the standard ROM I clear bit 6 during the probe and all RAM disk and cache transfers to keep TED in home RAM while the CPU changes banks. The equations for A16–A18 force bank 7 on TED reads with bit 6 low, despite an earlier comment mentioning bank 3. Bit 7 is clear for the $1000 window. The [256 KiB and H37 variants](https://github.com/SukkoPera/Hannes512/tree/5afc0b3/gal) can alias banks.

### Startup probe

[The ROM probe](../src/hannes/hannes-probe.s) runs below $1000 with IRQs masked before unpacking GEOS. I treat $FD16 as write-only. In the standard 32 KiB ROM the jump at $8003 leads to [start](../src/boot/cart.s) at $80DD (BIN offset $00DD). Immediately after CLD, I write $FF to $FD16 before staging anything above $0FFF. The STA instruction is at $80E0. The SYS stub, zero page and stack are common. With bit 7 set, the bottom 16 KiB stay in home RAM. The all-ones selector also maps home above $4000 (bank 3 on 256 KiB, bank 7 on 512 KiB, selector 15 on 1 MiB). With bit 7 clear, only the bottom 4 KiB stay fixed. The probe saves five bytes per selector ($30–$3F) before changing any, writes two complementary sets of bank markers, then restores the bytes, bank, ROM and interrupt state. The probe first tests all sixteen selectors. On failure it retries with eight selectors ($38–$3F), then four ($3C–$3F), which must give independent storage at $1000, $4000, $9100, $F3FF and $FBFF. Failure of all checks disables allocation. Temporary drive code now starts at $5C06, leaving $0A00–$0FFF for startup.

`make hannes-test` checks aliases, a $4000-only window and byte restoration with py65. At entry to the unpacker ($100D), `hannesBanks` counts usable banks excluding the home bank. Expect zero with 64 KiB, three with `-ramsize 256 -memoryexphack 2` and fifteen with `-ramsize 1024 -memoryexphack 3` in xplus4 3.10. I tested seven expansion banks in py65. I check both a partial alias at $9100 and a synthetic alias that appears after 1000 cycles. These are models of possible faults.

### 6502plus4 switching delay

In the [Plus/4 World thread](https://plus4world.com/forum/57935), SukkoPera reports that adding a delay helped siz on 6502plus4, with one bank still failing. I checked the [14 January 2026 Memory Test](https://plus4world.com/software/Memory_test) binary. At $1013 a store to $FD16 is followed by DEC $07 and BNE back to DEC. Once the counter starts at zero, that loop adds 2047 CPU cycles. This is a test interval. The minimum reliable interval on a particular board remains unknown.

The [GEOS page mover](../src/hannes/ram-gates.inc) starts the indexed load or store immediately after STX $FD16. Its actual data access occurs several cycles into the instruction. The setup probe includes an RTS before using the selected bank. A valid volume name and free count only exercise a small part of the transfer path. A late switch might affect the BAM, a data page or a home buffer. The reported disk-full dialog does not establish which one.

Run `make hannes-delay` for **build/HANNES.PRG** and **build/HANNES.D64**. **Save everything first.** I use this standalone program only after a cold reset. It overwrites low RAM, $1000 and $9100 in the tested banks, including RAM1541 metadata. Mount the diagnostic D64 on #8, type `DLOAD"HANNES"`, then `RUN`. Photograph both tables after DONE and reset. The program does not return to BASIC.

* The first table uses $9100, the RAM1541 BAM address in selector $3D. The second uses $1000. The columns use selectors $38–$3F. Between tests I select home with $FF.
* The first line below each header shows the last marker stored after long waits. Expect 01234567 for eight independent selectors, 45674567 for four and 77777777 with no switching. A question mark means an invalid marker. A dash skips a selector whose marker did not survive. Column $3F is the home control.
* Each row adds 0, 7, 31, 127, 511 or 2047 CPU cycles between the bank write and the following memory instruction. I repeat each combination eight times. A dot means all eight passed. R means a bad read after selection, W a write that failed readback after settling, H a bad read after returning home. Combined flags use R=1, W=2 and H=4. TED steals can change elapsed time. The test samples two bytes per bank and cannot certify the entire expansion.

The [loader](../src/tests/hannes-delay.s) runs at $100D and copies four pages to $0400–$07FF. The linked test and patch table use $0400–$0726, leaving 217 bytes in this region (build/hannes-delay.map). The [CPU model](../tools/hannes-delay-test.py) checks immediate switching and synthetic 16-cycle delays in each direction and both together. In PAL xplus4 3.10 I checked the 64 KiB, 256 KiB and 1 MiB configurations, including a BASIC load from 1551 on the 256 KiB machine. VICE switches immediately. The standalone diagnostic runs independently of GEOS.

On one 6502plus4 I saw `45674567` in both tables, with dashes for $38–$3B and dots for $3C–$3F even at zero added delay. With ascending writes, the upper four markers replaced the lower four at both addresses. This supports a 256 KiB allocation. It does not show a need for a delay on each sector transfer. The earlier GEOS probe sometimes reported 512 KiB on this machine. A cold boot then stalled with TCBM D71 or D81 in A, RAM1541 in B, KEYBOARD and cache off. I later reproduced home RAM corruption with these selectors outside GEOS. See the [6502plus4 ROM](#6502plus4-rom).

I now write markers in ascending selector order in the ROM too. I wait 2047 cycles after each selection during the save, first marker pass and restore. The complementary pass also has to work without the delay loop. I include $9100 because RAM1541 uses it for the BAM in bank $3D. A failed pass rejects the entire candidate size. The ROM runs with the screen off. The standalone test displays its progress, so elapsed times can differ.

#### RAM1541 transfer stress test

`make hannes-stress` builds **build/STRESS.D64** and **build/STRESS.PRG**. **Save your work first. This overwrites home RAM and all 683 RAM1541 sectors.** Start cold outside GEOS, mount STRESS.D64 on #8, type `DLOAD"STRESS"` and then `RUN`. Wait for **DONE** on the third line and photograph the whole screen. A red border or an error on the second line does not stop the remaining tests. The BLANK row briefly turns the display off. Power off before the next GEOS test.

I use the driver's [read and write loops](../src/hannes/ram-gates.inc) at $0100 with a home buffer at $F400. The full test now selects $7C–$7E and returns through $7F, matching [geos-6502plus4-256.bin](#6502plus4-rom). I write all 683 pages before reading any back, then repeat with inverted data. Even and odd bytes encode the page and selector respectively. The second line retains the first failure or OK. D means a data mismatch and H means the home guard changed. EX and RD give the expected and observed bytes.

In the previous version using $3C–$3E on a physical 6502plus4 I saw `3C1000 H A5 10` before either pass completed. This reproduces a failure outside GEOS and TCBM. All three selectors use $10 at offset zero of their $1000 page in pass one. The result identifies the first check that failed. It cannot identify which write changed home RAM or prove a latch delay.

I next write markers through $78–$7F in ascending order at $1000 and $9100. The two strings at the upper right show the markers read back after settling. Expect 45674567 for four independent banks, 01234567 for eight and 77777777 with no switching. These are samples at two addresses.

I then run [18 transfer variants](../src/tests/ram1541-matrix.inc) on the same screen. XC, XD and XE denote the three target selectors. Each group covers the four pages starting at $1000, $4000, $9100 and $F300 in the indicated bank. I check the home guard immediately after each page write, verify the target after settling, then seed a separate pattern for the read. Each cell retains errors from four trials, except LONG which runs once.

| Row | What changes |
|---|---|
| First six rows | Cross $3C–$3E and $7C–$7E with all three home selectors ($FF, $3F, $7F). The leftmost value is the home selector. No added delay. |
| Remaining rows | Use $7C–$7E with $7F as home unless marked otherwise |
| SLOW | Set TED $FF13 bit 1 for single clock speed |
| LOW | Move the transfer buffer from $F400 to common RAM at $0200 |
| BLANK | Clear the screen enable bit in $FF06 during the test |
| +2, +8 | Insert one or four NOPs after both bank writes |
| OUT, HOME | Add 133 CPU cycles only after selecting the expansion bank or only after returning home |
| WAIT, LONG | Add 133 or 1288 CPU cycles in both directions, excluding TED stalls |
| PAGE | Select once per page and transfer through common RAM at $0200 after settling |
| 3PAGE, 7PAGE | Use PAGE with $3C–$3E returning to $7F, or $7C–$7E returning to $FF |

A dot means success. H (1) means the home guard changed, W (2) means a write failed verification and R (4) means the read buffer differs. Digits combine these flags by addition. A green border at DONE requires both the full test and all cells to pass. Red can reflect a failure confined to the old selectors even if the full $7C–$7E test passed. Check OK and 2 OF 2 at the top first. A clean matrix covers only the sampled pages. It does not duplicate GEOS display timing, IRQs between transfers or every possible buffer alignment.

I loaded STRESS.D64 on a PAL xplus4 3.10 emulated 1551. With 256 KiB and 1 MiB both passes completed and all 216 cells were clean. The markers were 45674567 and 01234567 respectively. Changing the first returned byte in the monitor gave `7C1000 D 10 55` and the matrix still completed. Without expansion the result was `7C1000 H A5 10` followed by H in every cell. I checked screenshots in these cases. `make hannes-stress-test` runs the [linked code in py65](../tools/ram1541-stress-test.py) with synthetic aliases, directional delays at instruction boundaries and a model that mirrors writes to home when P6 is clear.

The [standalone program](../src/tests/ram1541-stress.s) loads at $1001 and relocates its test and tables to $0200–$077C, leaving 131 bytes below $0800 (build/stress.map). The matrix reuses the first page of the completed test as a buffer. The GEOS ROM is unchanged.

#### 6502plus4 ROM

On 6502plus4 I verified RAM1541 with **build/geos-6502plus4-256.bin** and RAM1571 with [the 512 KiB version](#6502plus4-512-kib-rom). I build both alongside geos.bin with `make pair`. All three images share boot disks and function keys. The alternate title reads **GEOS 6502PLUS4 SETUP**. Power off between ROMs to discard retained RAM disk state. For all cartridge sizes I use the original Hannes mapping in unsuffixed images. On a 6502plus4, use the matching `-6502plus4-256` or `-6502plus4-512` image.

**Hardware results.** On one 6502plus4 my RAM1541 stress test passed both full transfers with $7C–$7E and $7F as home. In the 18-row matrix I saw H only for the first three rows and 3PAGE. All four used $3C–$3E. Changing the return selector alone made no difference. Slow switching and a single selection per page also failed with P6 low. The test establishes a change in home RAM. The exact electrical cause is unknown.

**DeskTop group copy.** On my 6502plus4, `geos.bin` detected 256 KiB. Selecting the first page of GEOS.D81 with Commodore + X and dragging it to RAM1541 produced an almost immediate `Systemfehler`. Both 6502plus4 ROMs worked on this board. I suspect a banking issue with P6 clear. I have not isolated the failing access.

In PAL xplus4 3.10 with `geos.bin` in C1 and Hannes 256 KiB, I mounted disposable D81 copies on A using the Pi1551 browser and the 1581 in separate runs. I injected the decoded shortcut and pointer events into DeskTop. Both runs reported `Disk zu voll`. The eight files need 989 blocks. In the 1581 run I verified the first three files in RAM1541 on B. They left 248 of 664 blocks free, too few for the 503-block GEOS DEMO.

For a control I swapped the directory entries for GEOS DEMO and Voreinstellung on the test copies. All eight files (508 blocks) copied successfully with both drives. I compared their names, block counts, info blocks and contents, including VLIR records, against the D81.

I booted GEOS with the preliminary $7F build and confirmed that RAM1541 worked with 256 KiB detected. While switching banks I saw incorrect text characters with intact colors in STRESS and temporary bitmap noise in GEOS. This is consistent with TED following the CPU bank when P6 is high. The common text color area at $0800 stays below the $1000 boundary. The GEOS bitmap and attribute planes are above it. This effect can occur in addition to the attribute flashes caused by ROM visibility.

**Bank layout.** I read `01274567` after writing markers through $78–$7F in order. P2 selects the other group of four. The first read of $7B returned the marker written at $7F. Another run showed `012V4567` at $1000 and `012Z4567` at $9100. Neither letter was a valid marker. A fixed alias alone cannot account for both runs. The first run matches the HACK37 variant of [SukkoPera’s GAL equations](https://github.com/SukkoPera/Hannes512/blob/5afc0b3/gal/hannes_main.inc) in which P1 and P0 both high force A18 high regardless of P2. The [H37 description](https://github.com/SukkoPera/Hannes512#readme) explicitly mentions the alias. This match alone does not identify the logic on the physical board.

| Selectors | Markers | Use in this build |
|---|---|---|
| $78–$7A | 012 | Additional candidates, only sampled at two addresses |
| $7B | 7 | Possible alias of home, excluded |
| $7C–$7E | 456 | Three tested expansion banks |
| $7F | 7 | Home |

I keep this mapping limited to four verified banks and report 256 KiB. The 512 KiB build clears bit 3 and avoids $7B entirely. I choose the mapping at build time because the bank count alone cannot identify how writes behave with P6 low.

**Implementation and tests.** I use $7C–$7F for detection, formatting and RAM1541 transfers. Without a RAM disk the cache uses $7C–$7E. SYS selects $FF at entry and the cache service returns $FF so the caller's INX gives zero. I removed the diagnostic border colors from this build. In build/p6/cart.map PROBE runs at $0A00–$0FB7 and SHADOW ends at $FBE8, leaving 23 bytes.

In PAL xplus4 with 256 KiB and the Pi1551 browser backend I checked the two destination directory entries after dragging from both D71 and D81. With py65 I checked all 683 RAM1541 addresses, the 676-page cache and accessory storage on the alternate mapping. Neither emulator reproduces the physical failure by default.

#### HACK37 bank test

`make hack37` produces **build/HACK37.D64** and **build/HACK37.PRG**. **Save everything first. This overwrites home and expansion RAM, including RAM disks.** Power on cold, mount the D64 on #8 and type `DLOAD"HACK37"` then `RUN`. Wait for DONE and photograph the whole screen. Power off before booting GEOS again. The diagnostic runs without the GEOS ROM.

I write all banks before reading any back. UP writes in ascending selector order. DOWN reverses the order and inverts the patterns. Each digit identifies the writer whose pattern matched the entire selected window. A question mark means no consistent pattern matched. BAD DATA records the first such selector, address, intended byte and observed byte in hex. A whole bank matching a different writer shows that writer's digit instead.

| Mapping | UP on 78-7F | DOWN on 78-7F | Pair 7B/7F UP and DOWN |
|---|---|---|---|
| Eight independent selectors | `01234567` | `01234567` | `37` and `37` |
| Fixed alias of 3 and 7 | `01274567` | `01234563` | `77` and `33` |
| Four banks mirrored twice | `45674567` | `01230123` | `77` and `33` |

NO 7B skips that selector in both directions. Two copies of `012-4567` support seven usable windows even if $7B is unreliable. I repeat with $70–$77 to test bit 3 and $F8–$FF to test the $4000 cutoff. The first three rows cover $1000–$FCFF. The fourth covers $4000–$FCFF. The test measures independently addressable windows. It cannot determine the physical chip capacity or distinguish 512 KiB from a larger expansion using only eight selectors.

For each pair I write $33 to the left selector and $37 to the right, then reverse the order. I read left then right 32 times per order. A changed or unexpected value leaves a sticky question mark. FIRST BAD HEX shows the first conflicting sample for that row. S forces single clock speed. Q omits the settling loop but still includes the subroutine return. In the earlier STRESS display the screen codes for V and Z could represent $16 and $1A. Here I show the actual byte without converting it to a glyph.

The [program](../src/tests/hack37.s) loads at $1001 and relocates its test and tables to $0200–$04B5, leaving 842 bytes below $0800 (build/hack37.map). In PAL xplus4 with a true-drive 1551 I loaded the complete D64 on 64 KiB, 256 KiB and 1 MiB configurations. The first showed one window, the second four, the third eight. `make hack37-test` runs the [linked code in py65](../tools/hack37-test.py) with shorter sweeps and three pair trials. I model independent banks, HACK37, four banks, bad reads at $1000 and $9100, a single corrupted byte and an intermittent read.

#### STRESS512

On the physical 6502plus4 I saw `45674567 / ?1230123` on $78–$7F and `01?-4567 / 012-4567` with $7B skipped. The first bad read was $02 instead of $ED at $78:$1000. Both $70–$77 and $F8–$FF returned `01234567` in both directions. All pairs gave 37/37. A fixed HACK37 alias does not explain these results. The order of the tests could matter.

**Save everything first. This destroys home RAM and RAM disks.** Run `make stress512`, mount build/STRESS512.D64 on #8 at cold power-on, then enter `DLOAD"STRESS512"` and `RUN`. Photograph the entire screen after DONE and power off. I test $70, $78, $30, $78, $70 and $30 in that order. The second half inverts the patterns. Each round uses the GEOS page movers to write all 1366 RAM1571 pages and the 230 remaining cache pages before reading back. I check the memory used by the cache here, not the LRU algorithm.

W and R show progress. Read the dots only after DONE. H means the home guard changed, D means the retrieved data differed. Each row keeps the first failing selector, address, error, expected and actual bytes. The last three pairs compare home selectors with $FF at $9100. A shared location gives 73 and distinct locations give 37. For the 512 KiB mapping I need seven dots on both 70–77 rows and 73 under 77/FF.

The code and tables occupy $0200–$0440 (959 bytes free below $0800, build/stress512.map). In PAL xplus4 with a true-drive 1551 I loaded the D64 on 256 KiB and saw H in all rows. On 1 MiB I saw all dots and 37, 73, 37. That model decodes bit 3, so $77 is a separate bank there.

#### 6502plus4 512 KiB ROM

I verified RAM1571 on a physical 6502plus4 using **build/geos-6502plus4-512.bin**. This 32 KiB C0/C1/C2 image ships in the same archive as the 256 KiB version. Use `make cart-6502plus4-512` to build it separately. The title GEOS 6502PLUS4 512K identifies the build. Check the HANNES row for the actual probe result. If any bank fails or $77 and $FF disagree at $9100, I disable expansion memory. Power off and use geos-6502plus4-256.bin to return to the 256 KiB mapping.

**Cold start with Parobek.** On my 6502plus4 I saw HANNES NONE after power-on, Parobek option 3 and F3. After a manual RESET I repeated 3 and F3. The computer reset itself back to Parobek. On the next attempt the same ROM detected 512 KiB. Sometimes I needed another cycle. I had run STRESS before an earlier successful start. I have not established why detection varies or what triggers the reset. The 256 KiB ROM worked on this board.

I use $70–$76 for data and $77 for home during transfers. The cache service returns through $FF. P6 stays high, so brief bitmap noise remains possible. With no RAM disk I have 1588 cache sectors. RAM1541 starts at $74 and leaves 905 sectors. RAM1571 starts at $70 and leaves 230 sectors starting at $75:$F200. For a first hardware check, select RAM1571 with cache off, copy a file to it and read it back. Then repeat with cache enabled.

I also booted geos.bin with RAM1571 in the eight-bank xplus4 model described below. I checked the probe, both BAM locations, all 683 and 1366 sector addresses, all three cache layouts and accessory transfers with `make test-6502plus4-512`. For a separate PAL xplus4 test I forced bit 3 high on writes to the 1 MiB Hannes model before decoding the bank. This simulates eight banks with $77 and $FF sharing home. STRESS512 showed six clean rows and three 73 pairs. With C1, a true-drive 1541 on A and a temporary GEOS.D64 I checked RAM1541 and RAM1571 on B with cache enabled, including write verification, B/A/B readback and EnterDeskTop. This model cannot establish physical timing or TED behavior.

In build/p70/cart.map PROBE runs at $0A00–$0FC6 with 57 bytes left below $1000. SHADOW ends at $FBEF with 16 usable ROM bytes left before $FC00.

#### Cold boot diagnostic

`make hannes-diagnostic` produces **build/geos256.bin**, a separate 32 KiB ROM. I test only $3C–$3F and disable expansion allocation if those four fail. Use GEOS in C1 and Parobek in C2, a mounted D71 or D81 on A, RAM1541 on B, KEYBOARD and cache off. Start cold. If startup stalls, record the last steady border color. Fast transitions can be invisible.

| Border | Last stage reached |
|---|---|
| Blue | Setup or drive upload |
| Red | RAM disk initialization and preference save |
| Green | About to launch the first SFX at $100D |
| Yellow | Reached the bridge at $0700 after kernel preparation, before cache installation and driver selection |

The diagnostic keeps the published bridge offsets. In build/limited/cart.map PROBE runs at $0A00–$0FBE and SHADOW ends at $FBEF, leaving 16 ROM bytes. I exclude this image from release packages. In PAL xplus4 3.10 with 1 MiB and the Pi1551 browser backend I mounted the paired D81 before launch. The diagnostic reached DeskTop with three expansion banks in the saved preferences. I checked the green border at $100D and yellow at $0900.

## Printer driver cache

I reserve eight pages in the first expansion bank at startup. The [printer service](../src/boot/printer.inc) copies a 256-byte GEOS file header and 1600 driver bytes. This leaves 192 unused bytes in the last page. The reservation stays separate from the LRU and the accessory swap area even when CACHE is off.

* With no RAM disk, or RAM1541 on 512 KiB or 1 MiB, the first cache extent starts at $1800. The printer occupies $1000–$173F.
* With RAM1541 on 256 KiB, RAM1571 or RAM1581, the first expansion bank belongs entirely to the disk. Its data ends at $F3FF and the cache manager never runs there. I use $F400–$FB3F for the printer. All disk sectors remain available.

The installer writes the selector into the LDY operand at $CEB0. Bit 7 in this byte selects the upper reservation. The transfer routine masks it off before writing $FD16. The normal ROM service bridge saves $0100–$011C. A second loop at $011D moves one page at a time with ROM hidden and IRQs masked. The final pass copies just 64 bytes, stopping before $7F40. See [printer selection and the GetFile hook](boot-disks.md#printer-selection).

## Shared shadow

Press **S** once to enable a single LRU pool for all detected 1541, 1551, 1571 and 1581 drives and mounted SD2IEC images. The Cache row displays the number of available 256-byte slots, OFF or N/A. A single busy drive can use the whole pool. RAM drives bypass it. TCBM2SD lacks a reliable image-change signal in this protocol. Leave caching disabled if an attached turbo server can change media without a sensor transition.

| Verified memory | RAM disk | Cache slots | Data pages in the pool |
|---|---|---:|---|
| 256 KiB | None | 676 | $3C–$3E |
| 256 KiB | RAM1541 | 0 | One spare page is too small to enable shadow |
| 512 KiB | None | 1588 | $38–$3E |
| 512 KiB | RAM1541 | 905 | $38–$3B and $3E:$F3 |
| 512 KiB | RAM1571 | 230 | $3D:$F2–$F3 and $3E |
| 1 MiB | None | 3412 | $30–$3E |
| 1 MiB | RAM1541 | 2729 | $30–$3B and $3E:$F3 |
| 1 MiB | RAM1571 | 2054 | $35:$F2–$F3 and $36–$3E |
| 1 MiB | RAM1581 | 220 | $3E:$18–$F3 |

A full bank contributes 228 data pages at $1000–$F3FF. The RAM disk consumes exactly 683, 1366 or 3200 pages. RAM1581 uses eight pages in its last bank, **leaving 220**. Changing the disk size recomputes capacity and preserves the shadow request if the new allocation temporarily makes it unavailable. A RAM disk is formatted only after confirmation or timeout.

### What happens on a read

The [manager](../src/hannes/shadow.s) fills sectors on demand. A single circular doubly linked list orders entries by recency. A hit moves its page to the front. A successful miss uses the first free page or evicts the tail. This allows partial caching even when a whole image will not fit. A sequential scan can still evict frequently reused data. A dedicated full-image shadow avoids that competition when there is enough memory.

Each participating bank runs the same 768 bytes at $F400–$F6FF. Sixteen counters at $F700–$F70F group tracks by their low nibble. A zero count skips the bank. Every candidate still has to match the full track, sector and server. Page indices $10–$F3 select tracks at $F700 (zero means free) and tags at $F800 (six sector bits and two server bits). $F900–$FCFF hold previous and next page/bank pairs, with a sentinel at index $FF in bank $3E. The manager uses $F7F4–$F7F7 and $F8F4–$F8F9 for pending operations, layout, free counts and accessory state. The [RAM disk marker](reset.md) occupies $3E:$F8FE–$F8FF.

The server ID follows the original upload slot through DeskTop swaps. $80–$83 invalidate one server, $90–$93 query it after a sensor reply, $94–$97 request SD2IEC image checks, $98–$9B drop one sector and $A0 fills the immediately preceding miss with IRQs masked.

### What happens on a write

Before sending data, the host drops the page matching the original server and r1 track/sector. This unlinks one LRU entry, returns its page to the free pool and leaves other pages in order. A retry or a write to an uncached sector frees nothing. Even if the write fails, the old bytes cannot be served as a hit. Verification reads the medium directly. The next ordinary read refills the page on success.

Writing a header also removes the reference used by OpenDisk. In bank $3E, $F7F8–$F7FB mark deliberate drops of 18/0 and $F7FC–$F7FF mark 40/0 separately for each server. The next miss for that sector consumes the flag and allows a physical read to establish a new reference without clearing unrelated sectors. An ordinary LRU eviction has no such flag. A sensor reset clears both flags for its server. On a device without a sensor, a silent image change between dropping the header and reading it again can escape detection even if the new header differs.

### What survives ExitTurbo

In the local GEOS 64/128 sources (`c128-geos-rom/geos/drv/drv1541.s`), `__OpenDisk` saves driveType and masks off bit 6 before NewDisk and GetDirHead. It physically reads the header. DoCacheVerify compares that block against the expansion copy using REU operation $93 and status bit 5. A mismatch clears the cache and seeds the new header. The 1581 source checks 40/0 and 40/1 and reseeds 40/0–2 on mismatch. The 1571 source in this tree calls NewDisk and GetDirHead without DoCacheVerify. This explains how the 1541 can reuse DeskTop without a dedicated turbo command to identify the medium. Comparing headers alone cannot distinguish two clones whose data sectors differ.

On Plus/4 the [shadow manager](../src/hannes/shadow.s) requests physical data for reads into curDirHead ($8200), including GetDirHead calls outside OpenDisk. The 1541, 1551 and 1571 check all 256 bytes of 18/0. For the 1571 this is a project choice. The 1581 checks 40/0 physically. Its $0487 reply covers media changes before each cache lookup. If the sensor has remained stable and the header matches, the driver can reuse cached 40/2 and 40/1 through the shared $8900 buffer. A change that escapes the sensor and preserves 40/0 can go undetected even if the BAM differs.

For an existing reference, the lookup records its bank and page and returns a miss to the transport. After a successful read $A0 compares against that page using CMP abs,Y in the common mover. A match promotes the page without replacing it. A mismatch clears only that owner's entries and seeds the just-read block. If the primary reference was evicted, the next header lookup conservatively clears that owner's remaining entries. A failed transfer never submits $A0 and the next request cancels the comparison.

The Plus/4 servers preserve the pending lookup or reset across ExitTurbo and M-E. Each sensor-backed hit still needs a short exchange with the drive. The Plus/4 1551 extension uses $87 for this query. An unchanged NewDisk, OpenDisk or SetDevice no longer discards that server's pages.

| True drive and DOS ROM | How a change survives time outside turbo |
|---|---|
| 1541 325302-01 + 901229-05 | IRQ at $F9A2 compares $1C00 bit 4 with $1E, setting $1C on a transition. The server consumes the flag on entry and after sector jobs and samples the same bit while idle. |
| 1571 310654-05 | $F9A2 branches through $A634 to $AB96, setting $1C. Check the flag during polling as DOS interrupts also run during sector jobs. |
| 1551 318008-01 | $FA41 compares CPU port bit 4 with $24 and sets $22 at $FA5D. TDISK checks both the flag and the current sample. |
| 1581 318045-02 | CIA $4000 bit 7 stays low after a change until a seek. The server checks it before reusing data. |

SD2IEC always checks 18/0 for D64 and D71. For D81 it physically compares 40/0 and both BAM sectors on every GetDirHead. The stock loader has no sensor query. DeskTop swaps the cache owner at $88C7–$88CA with the drive data. A hit can bypass IEC completely. Writes use the same single-sector drop as the sensor-backed drives. Restart setup after changing geometry. Disable cache when silently replacing images that share the checked sectors.

A stable write-protect signal is valid on either level. The change flags depend on DOS and the emulated or physical sensor observing a transition. A silent replacement with identical checked blocks can still return stale data. These tests do not establish that Pi1551 or real hardware signals every change. TCBM2SD has no such shadow protocol.

**Regression checks.** `make shadow-test` uses xplus4 3.10, C1, 256 KiB Hannes and separate disposable images. The [switch test](../tools/shadow-test.py) first seeds a deliberately incorrect header in Hannes while leaving the image mounted. OpenDisk must evict a previously cached T1 S0 without another reset from the drive. The [py65 test](../tools/cache-test.py) changes only the last byte of each checked sector while another owner has a live entry. The switch test then reads T1 S0 on A, opens B and returns to A. All four models gave a miss then a hit before the fix and two hits afterwards. During a second visit to B, the monitor mounts a clone on A with the same header and ID but different T1 S0 data. The test expects a miss, the replacement data and then a hit. B is a 1551 unless A is a 1551, in which case B is a 1541.

The [application test](../tools/desktop-return-test.py) boots two protected D64 copies and runs GeoWrite through GetFile to its first dialog. The monitor invokes EnterDeskTop there. On both 1541 and 1551, the trace from $C22C to DeskTop entry $51A8 contains one physical 18/0 comparison and 70 cache hits, with no reset. The test confirms the return to MainLoop. It does not exercise saving a document or selecting Quit through the UI.

**Four-drive application loop.** Run `make max-cache-test` with xplus4 3.10, C1 and 256 KiB Hannes. The [test](../tools/max-cache-test.py) starts on a 1551 with a 1541, 1571 and 1581 in B–D. It rotates B twice, drags GeoWrite from A onto B and runs three cycles through the GeoWrite icon and the *Nach Desktop* button. It injects decoded mouse events and uses writable copies of the paired images under build/max-cache. No document is edited or saved.

The monitor records cache commands at $CF6C. A $93 lookup identifies the original D even after its 1581 becomes B. Each $A0 indicates a successful physical read. Conditional traces on r1 distinguish 18/0 and 40/0–2 from other sectors. These counts exclude opening B before each launch.

| Phase | Other sectors read from disk on first pass | Other sectors on passes 2 and 3 | Metadata reads before → after |
|---|---:|---:|---:|
| GeoWrite icon to first dialog | 68 | 0 | 16 → 6 |
| Nach Desktop to entry at $51A8 | 67 | 0 | 3 → 1 |
| DeskTop entry to MainLoop | 0 | 0 | 22 → 10 |

The warm launch checks 18/0 once and 40/0 five times. Returning to the usable desktop checks 40/0 seven times and 18/0 four times across the visible D64 drives. Reusing the BAM after a clean sensor reply removes 24 of the original 41 physical metadata reads. The test rejects a reset, a warm data refill or a warm BAM read.

### Desk accessory swap space

With a usable pool, [the installer](../src/boot/cart.s) replaces the disk save and restore paths in home RAM at $D650 and $D5F9. This also works with shadow off. Without verified banks, or with RAM1541 on 256 KiB (one spare sector), the original disk SWAP FILE path stays intact. The patch changes the JSR operand at $D5B5 and the ReadFile failure branch at $D5CE.

The [bank manager](../src/hannes/shadow.s) saves every page touched by the inclusive accessory range ($8147–$814A) before ReadFile. Command $B0 reserves pages downwards from $3E:$F300. RAM1541 on 1 MiB uses the last contiguous bank ending at $3B:$F300, skipping the isolated page beyond the disk. Only occupied pages in that range leave the LRU. Track $FF protects them from fills and media resets. Command $C0 restores the application on RstrAppl or read failure, then returns the pages to the free pool. The original GEOS return frame supports one outstanding accessory. The page range must lie within $0400–$7FFF.

`make hannes-test` exercises all eight layouts, a full pool, owner invalidation, stack guard and a simulated failed read. In `make shadow-test`, xplus4 3.10 uses C1 and disposable D64s on true-drive 1541 #8 and 1551 #9. Rechner ($5240–$5DC8) changed the loaded bytes and RstrAppl restored all twelve pages with an unchanged boot disk on 256 KiB with shadow and on 1 MiB with RAM1541 and shadow off. The monitor invokes RstrAppl at accessory entry, skipping the calculator UI.

### TED attributes and mapping

GEOS uses **two** 1000-byte planes at $9800 and $9C00. See [the BAM conflict](bam.md). In the local VICE 3.10 source, plus4/ted-mem.c sets bit 0 of TED register $13 on a store to $FF3E and clears it on $FF3F. In plus4/ted.c both screen and color pointers follow this CPU ROM selection. plus4/plus4memhannes256k.c changes CPU banks via $FD16. The TED RAM pointers in plus4/plus4mem.c still use base RAM. Reserving extra attribute pages in each expansion bank would not prevent TED fetching ROM.

Bit 6 controls the SRAM address lines. It cannot change the ROM selection at $FF3E. A drive switch can therefore still flash the attributes while copying a ROM overlay, even with TED pinned to home RAM. The VICE and YAPE measurements below used the earlier $7E selector with bit 6 set. They do not measure the effect of clearing it on a physical GAL.

The [resident gate](../src/kernel/device.s) branches directly to Hannes from the stack page at $0100–$011C. The page mover uses $011D–$0140. The shadow path never enables ROM. Actual overlay replacement and starting IEC turbo still use ROM, so these results do not guarantee a flicker-free display during those operations. The [6502plus4 results](#6502plus4-rom) cover P6 high on a physical board. If hardware also banks TED fetches, reserving both planes would cost eight pages per bank before considering bitmap fetches. Logical sector numbers could stay linear by skipping the gap in the page translation. Three banks of 220 pages would no longer hold a 683-sector RAM1541 with this metadata layout.

#### Isolating TED fetches in VICE

Run `make ted-vice` to build `build/ted-vice/xplus4` with the usual input patches and the separate [diagnostic patch](../vice/diagnostic/ted-attributes.patch). Use the same command line as for `build/input-vice/xplus4`. The normal build remains unchanged. This experiment forces both attribute pointers to base RAM only in bitmap mode with the screen at $9C00. It changes emulator behavior and can hide mapping bugs.

`make ted-test` requires Pillow. In xplus4 3.10 with C1, a true 1541 #8, a temporary D64 and 256 KiB Hannes, the [monitor test](../tools/ted-test.py) freezes DeskTop at MainLoop and runs a delay below $1000 with IRQs masked. It holds each mapping for several frames so a screenshot captures the entire effect. Selecting $7E at $FD16 changed zero pixels in both builds. With the home bank selected, enabling C1 via $FF3E changed 62190 pixels in the ordinary input build and zero in the diagnostic build. See home.png, hannes.png and rom.png in each build directory. This measures a sustained mapping, not the duration or frequency of normal flashes.

I repeated the comparison with the write-only probe, the standard C1 image and the GTK3 xplus4 build. With RAM visible, $7E and $3E both matched the home frame. With C1 visible, $FF, $BF and $3E all produced the same frame, with 60877 pixels different from home. The precise count depends on the ROM bytes under the attribute planes. The test compares frames directly.

#### YAPE 1.3.0 cross-check

`make yape-probe` builds three standalone [programs](../src/tests/ted-probe.s) in `build/yape/`. They replay the $9800–$BFFF bytes captured at MainLoop by the VICE test. No GEOS code runs during the comparison. The first two file bytes encode $1001, BASIC executes SYS 4109 ($100D) and the mapping loop runs at $0700. The largest ld65 map (hannes.map) ends at $3967, leaving 1687 bytes in the probe's $3000-byte output region. Production ROM usage is unchanged.

1. Select PAL Plus/4 with 256 KiB Hannes. Split the matching geos.bin into two 16384-byte halves. For $FDDA (VICE C1), use **ROM C2 LOW** and **ROM C2 HIGH** in YAPE's INI. The C1 entries there did not select my image at $FDDA.
2. Autostart home.prg, hannes.prg and rom.prg separately and capture Raw PNG with F6. Each program stops in a loop until reset. A red border means the CPU check failed. Discard that run. Hannes writes a marker to $7E:$9800 and checks that the home byte survived. ROM checks $9800 against geos.bin offset $1800.
3. Compare each frame with its own emulator's home frame in RGB. In the 384×288 captures the active 320×200 area starts at (32,41) in YAPE and (32,40) in VICE.

On Windows YAPE 1.3.0 the Hannes capture matched home byte for byte. Selecting the cartridge through $FF3E changed **62190 pixels**. Every changed coordinate matched the ordinary VICE 3.10 result after aligning the active areas. Both emulators agree for the sustained mappings tested. The result leaves physical TED timing during short ROM calls open.

#### Lower-border start for ROM access

The runtime SetDevice bridge and IEC M-E gateway call the same [RAM routine](../src/drivers/1551.s) at $97E4 before enabling ROM. It selects the bank, polls $FF1D for $CC (204) and returns to the stack page for STA $FF3E. The low byte alone identifies line 204 on both PAL and NTSC. A call may wait up to one frame. Each copy or KERNAL transaction then runs uninterrupted and can still cover active display lines. The Hannes gate bypasses the wait.

With the four drives below, the production ROM reached MainLoop and completed SetDevice and OpenDisk for B, C, D and A. In VICE 3.10, tracing stores to $FF3E showed all four cartridge entries ($0105) and three IEC restarts ($0103) on line 204 in each standard. This checks the start phase only.

#### Earlier raster timing experiment

A temporary C1 build based on adfc671 used xplus4 3.10, 64 KiB, true-drive 1551/1541/1571/1581 at #8–11 and disposable D64/D64/D71/D81 copies. After MainLoop ($C2F6), a RAM fixture with IRQs masked called SetDevice and OpenDisk for B, C, D and A in order. All four opens returned X=0 in PAL and NTSC.

The prototype reused the obsolete TDISK filename area at $97E4 and part of the stack bridge to restore RAM around TED fetches. With $FF06=$3B, VICE fetches color on raster phase 3 and matrix data on phase 4 modulo eight (plus4/ted-fetch.c). The transfer resumed on phase 5. No traced cartridge interval from $FF3E to $FF3F intersected those fetch lines in this run. PAL overlay changes took 802–1316 raster lines including waits, compared with about 241–389 without gating. This does not establish safety for other scroll settings or hardware.

IEC startup still calls the system KERNAL. The monitor intercepted the STA $FF3E at $0103 separately for A=$09, $0A and $0B, saved P and A, waited for $FF1D=$CC, restored A and P and resumed at $0103. All six stores occurred on line 204, the start of the lower border. Elapsed lines below are the monitor clock difference through STA $FF3F at $011F divided by 114 and rounded. At this scroll setting the next color fetch starts on line 3 after wrap.

| Standard | Lines until next color fetch | 1541 M-E | 1571 M-E | 1581 M-E |
|---|---:|---:|---:|---:|
| PAL | 111 | 274 | 254 | 250 |
| NTSC | 61 | 295 | 280 | 279 |

Even the shortest call crosses active fetches. A separate RAM-only IEC sender passed standalone 1571 and 1581 tests but failed to open drives reliably on the four-drive bus. The split copy and RAM-only sender were discarded. The measurements cover ROM visibility in VICE, not physical TED output.

### DeskTop page changes

The old 1541 cache indexed eight tags by sector modulo eight. Other models shared one active cache. DeskTop calls NewDisk even for a page key, so the old initialization path discarded cached sectors on every change. The old 1541 activity LED also came on before checking for a hit. It now lights for physical operations.

In VICE 3.10, C1, Hannes 256 KiB, true-drive 1541 and 1551 with separate disposable GEOS.D64 copies, the [monitor test](../tools/shadow-test.py) calls the DeskTop keyboard handler at $5274. Both drives gave the same counts at $CF6C. On the 1541 the previous ROM (7b35c44) issued 30, 12, 16 and 12 stores to $FF3E during the four key handlers. The current build issued zero on either model.

| Page key | Sector queries | Physical header checks | Other fills |
|---|---:|---:|---:|
| 2 | 9 | 1 | 8 |
| 1 | 9 | 1 | 0 |
| 2 | 9 | 1 | 0 |
| 1 | 9 | 1 | 0 |

`make shadow-test` also attaches a second image with the same ID while turbo is active, then checks that T1 S1 stays cached after writing T1 S0, followed by verification, refill and turbo re-entry on 1541, 1551 (DOS 318008-01), 1571 and 1581. The [capacity check](../src/tests/cache-full-test.s) writes 3200 distinct pages through the ROM bridge on the emulated 1 MiB machine and reads them all back without disk transfers. The py65 test verifies all eight layouts, fills the 676-page pool, tests cross-bank eviction and invalidates one server while retaining other entries at the same track and sector. These results do not establish sensor reliability on physical drives, Pi1551 or Arduino.

## RAM1541 sector transfer

`make ram-driver` links [the D64 overlay](../src/hannes/ramdisk.s) at $9000–$96D1 (file offsets $0000–$06D1, build/ramdisk.map). The last 195 bytes at $960F–$96D1 are padding. Each 228-page extent uses $1000–$F3FF of a different bank. D64 indexes 0, 228 and 456 start banks $3C, $3D and $3E. The last sector is $3E:$F200. Reject invalid sectors before they can wrap into the next track.

A 26-byte temporary loop at $0100–$0119 saves the previous stack-page contents inside the overlay. It switches banks twice per byte, so even an unaligned GEOS buffer above $1000 works. IRQs stay masked throughout the transfer. No GEOS code or buffer access occurs outside the home bank. The py65 test checks writes against every linear page and tests read and verification at both ends of each extent. It does not model TED fetches.

## Requesting a RAM disk

Press **R** in setup. The first free slot from B through D appears in the RAM drive row and in the matching column. The choices cycle from OFF through the types that fit. After a soft reset the [saved setup](reset.md#relaunch-from-basic) can reattach the disk without formatting it. The formatter requires three verified banks and a free slot. Only one RAM disk can be active.

[Initialization](../src/hannes/ram-init.s) creates the D64 BAM at $3D:$9100, an empty directory on 18/1 and an empty border on 18/2. Only metadata is initialized. Unallocated sectors may contain old data. GEOS sees type $81, profile 4 and no uploaded turbo code. The switch leaves two spare bytes through $CF79 (build/desktop.map). ROM layout and file offsets are in [the linker summary](rom.md#memory-map-and-reservations).

`make ramdisk-test` boots the C1 cartridge and a disposable copy of GEOS.D64 on a true 1541 #8 in xplus4 with Hannes 256 KiB. It checks both drive types before and after DeskTop initialization, all 35 BAM entries, a write to T35 S16, successful and deliberately failed verification, readback after visiting the physical disk and EnterDeskTop from B. It does not test physical hardware or preservation across a cold start.

## Native RAM drives on 1 MiB

[The native transport](../src/hannes/ram-native.s) replaces $904C–$9220 in the matching IEC overlay from file offset $7924 of geos.bin. Its binary starts at $9000 and the loader skips the first 76 bytes. Link assertions check every entry point against both IEC images. The native filesystem still starts at $92BD. Profiles 11 and 12 produce drive types $82 and $83. A drive number change succeeds locally without sending IEC commands.

The [common transfer](../src/hannes/ram-transfer.inc) maps 228 pages per selector from $30. RAM1571 uses $30–$35 on 1 MiB with headers at $31:$9100 and $34:$9000. On 512 KiB it uses $38–$3D with headers at $39:$9100 and $3C:$9000. The driver reads the bank count from the startup profile at $FFF3. RAM1581 uses $30–$3E. Track 40 starts at $36:$D000 with BAM pages at $D100 and $D200, directory at $D300 and GEOS border at $D400. Its last sector is $3E:$1700. Shadow uses only disjoint addresses. A large RAM disk reduces the available cache without changing the capacity of an already selected disk.

`make hannes-test` verifies every sector address on py65. `make ramdisk-test` checks the header, last sector, deliberate verification mismatch, drive switches and return to DeskTop on all three RAM disks in xplus4. `make file-test` also exercises 509-byte SaveFile, FindFile, ReadFile and DeleteFile on 1 MiB with 1551 A, 1541 B and each RAM disk as C. All three configurations exercise the shared cache on A and B. These tests use VICE 3.10 true drives and disposable copies. They provide no physical 512 KiB evidence.
