# Where Configure stores drivers

In `~/Maciejdev/c64-magicdesk-georam/configure-2.1.1/configureR.cvt` the **GeoRAM access routine is in record 0**. RAM disk drivers occupy separate records 5 and 6. Numbering starts at zero as in PointRecord. The directory says 2.1.1, but the C64 R header says V2.1. Of the four files examined only the standard C64 configure.cvt header says V2.1.1.

## CVT layout

Sizes exclude padding. File offsets apply only to C64 R.

| VLIR | Contents | C64 R offset | 64 R | 64 | 128 R | 128 |
|---:|---|---:|---:|---:|---:|---:|
| 0 | Startup, detection, installation | $02FA | 4510 | 4013 | 4584 | 4095 |
| 1 | GUI | $14D6 | 3339 | 3438 | 3922 | 3945 |
| 2 | 1541 | $22BA | 3339 | 3339 | 3387 | 3387 |
| 3 | 1571 | $309E | 3419 | 3419 | 3444 | 3444 |
| 4 | 1581 | $3E82 | 3080 | 3179 | 3071 | 2997 |
| 5 | RAM1541 / RAM1571 | $4B68 | 1792 | 1792 | 1782 | 1782 |
| 6 | RAM1581 | $5358 | 1895 | 1895 | 1885 | 1885 |

[tools/vlir.py](../tools/vlir.py) reads pairs of block count and final pointer from offset 508 in these CVTs. Data starts at 762. Record length is (block count − 1) × 254 + final pointer − 1 bytes. Each subsequent record starts on a 254-byte boundary. The last record has no trailing padding. Raw D81 directories use a different layout.

`make vlir` writes seven C64 R records to build/vlir/record0.bin … record6.bin and checks these relationships.

* Both C64 record 5 variants match record 5 of Configure V2.0, `Configure   V2.0/15-chain05-drvram.bin` and the first 1792 bytes of the 3456-byte `project-rom/bin/ram1541-drv.img`. Version 2.0 lacks record 6.
* On each platform records 5 and 6 match between R and standard Configure. Record 6 contains “RAM 1581 driver”. The 1581 drive code in record 4 differs between variants.
* C64 R record 0 + $0CBD, CVT offset **$0FB7**, contains 225 bytes matching `project-rom/bin/08.E100.georam.img`. Extracted as `build/vlir/georam-e100.bin`, it runs at $E100. The reference binary comes from a dump. The source `project-rom/src/georamdrv.s` adds MagicDesk exit operations.
* In 128 R the equivalent fragment starts at record 0 + $0C09. All eight differences replace $E1 with $E2 in address high bytes, suggesting execution at $E200. Untested on C128.

## GEOS64 installation and calls

In `Configure   V2.0/10-chain00-boot.s` LoadDrvr obtains an index via L0A32, adds 2 and calls PointRecord and ReadRecord. L06AD tracks loaded variants. L09AE sets sysRAMFlg bit 6 and L09FB prepares StashRAM addresses. REU driver slots start at $3C80 in bank 0 with a stride of $0D80. Four occupy $3600 bytes. Records may be shorter than their slots. Check later versions separately.

C64 R record 0 sets $DFFF=$03 and $DFFE=$3F and copies $E1 bytes into the $DE00 window. The 225-byte code has operation vectors at $E1C2 pointing to $E18C, $E196, $E1A0 and $E1B0. Loaded at $9000, records 5 and 6 call $C2D4 at $968B and $9689 respectively. Record 6 also calls $C2C8. Both JSR $C2D4 instructions fit below $96D2, but both drivers extend beyond it.

## Hannes compatibility requirements

| Parameter | Meaning |
|---|---|
| r0 | Base memory address |
| r1 | Offset in a logical 64 KiB bank |
| r2 | Transfer length |
| r3L | Logical bank number |
| Y & 3 | 0 Stash, 1 Fetch, 2 Swap, 3 Verify |
| A and X | $40 on success, $20 on Verify mismatch in the tested code |
| r0–r7 | Preserved on return |

`make geo-test` runs the [original routine in py65](../tools/geo-test.py) on one byte at $DE7D. It checks both directions, swap, Verify match and mismatch, status, stack and GEOS registers. Physical page switching is outside the test. Before porting, add page and bank crossings, 256-byte transfers and different buffer positions.

**Plus/4 ABI conflict.** In 3.53, $C2C8/$C2CB/$C2CE/$C2D1 jump to $C25C (LDX #0, RTS). $C2D4 leads to $FAD1, which consumes a ROM address following the JSR. The booter, original 1551 and high KERNAL use this convention, including $CDC1 and $CE3A. Calling it from unmodified GeoRAM code would corrupt the return address.

Initially leave $C2D4 intact. Ported modules should call a private DoRAMOp equivalent. Connect the four named GEOS entries after auditing callers. Keep GEOS64 parameters. Isolate $FD16, boundaries and staging buffers in this layer. Number logical pages consecutively, skipping inaccessible physical pages. Check all clients' alignment requirements before allocating whole logical banks.

Keep Configure type flags ($40 shadow, $80 RAM, model in the low field) and store transport and physical port separately. RAM1541/1571 and shadow should share memory services. Records 5 and 6 exceed the Plus/4 space by 46 and 149 bytes respectively. Start with record 5 and factor out common D64 code. Even 512 KiB cannot hold a full RAM1581 image.
