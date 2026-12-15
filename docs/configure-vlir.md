# Where Configure stores drivers

In `reference/tests/configure-2.1.1/configureR.cvt` the **GeoRAM access routine is in record 0**. RAM disk drivers occupy separate records 5 and 6. Numbering starts at zero as in PointRecord. The directory says 2.1.1, but the C64 R header says V2.1. Of the four files examined only the standard C64 configure.cvt header says V2.1.1.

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

Configure V2.0 uses two sets of addresses. One indexes **driver types in temporary C64 RAM**. The other indexes **device numbers in expansion RAM**. Both use a stride of $0D80 (3456 bytes). The label `DRIVER_BASE_REU = $3C80` in the disassembly is misleading. Follow the registers passed to `StashRAM` to see which side of the transfer each address belongs to.

| Index | Source in C64 RAM by type | Destination in REU bank 0 by unit |
|---|---|---|
| 0 | $3C80–$49FF · 1541 | $8300–$907F · A (#8) |
| 1 | $4A00–$577F · 1571 | $9080–$9DFF · B (#9) |
| 2 | $5780–$64FF · 1581 | $9E00–$AB7F · C (#10) |
| 3 | $6500–$727F · RAM disk | $AB80–$B8FF · D (#11) |

The two columns are indexed independently. If A and B are both 1571s, Configure can read record 3 once into $4A00 and stash the same source twice at $8300 and $9080. The destination table provides four addresses. The V2.0 loop explicitly visits A, B and C when configured, then the selected unit. The table alone says nothing about DeskTop support for D.

I traced the following in `Configure   V2.0/10-chain00-boot.s` and checked the bytes in the [V2.0 CVT](../reference/tests/Configure%20%20%20V2.0/configure.cvt). CVT offsets include the directory, info block and VLIR length table.

1. `LoadDrvr` maps the type through `L0A32`, tracks loaded variants in `L06AD` and adds two to skip the boot and GUI records. `PointRecord` and `ReadRecord` load into the type buffer selected through `r7`. A short record still gets a full slot.
2. With expansion memory, `L09AE` sets bit 6 of `sysRAMFlg`. At $09FB (file offset $08EF), the code uses the type index for `r0` and the raw device number for `r1`. Both reads use the same low/high table bases at $0A22/$0A26. Index 8 reaches the second table at $0A2A/$0A2E. Look at the 16 bytes starting at file offset $0916. The last eight are `00 80 00 80 83 90 9E AB` in low-byte then high-byte order. `r2` gets $0D80 and `r3L` gets bank 0.
3. Configure copies the selected driver to $9000 with `MoveData`. The no-expansion path clears bit 6 and goes straight to that copy. In the C64 REU path of [the kernel sources](sources.md), `kernal/files/files6c.s` uses `SetDevDrivesTab` and `FetchRAM` to refill $9000–$9D7F on a drive change. `REUDskDrvSPC` in `config.inc` is $8300.

The [2.1.1 CVTs](../reference/tests/configure-2.1.1/) retain the same destination bytes at $0964 (C64), $0962 (C64 R) and $08AE (both C128 files). The C64 R source table has a fifth address, $7280, for the additional RAM disk variant. That extra source does not add a fifth drive. See [the Plus/4 design](architecture.md) for how ROM replaces the $3600-byte expansion allocation.

C64 R record 0 sets $DFFF=$03 and $DFFE=$3F and copies $E1 bytes into the $DE00 window. The 225-byte code has operation vectors at $E1C2 pointing to $E18C, $E196, $E1A0 and $E1B0. Loaded at $9000, records 5 and 6 call $C2D4 at $968B and $9689 respectively. Record 6 also calls $C2C8. Both JSR $C2D4 instructions fit below $96D2, but both drivers extend beyond it.

## GeoRAM calling convention and the Plus/4 ABI

| Parameter | Meaning |
|---|---|
| r0 | Base memory address |
| r1 | Offset in a logical 64 KiB bank |
| r2 | Transfer length |
| r3L | Logical bank number |
| Y & 3 | 0 Stash, 1 Fetch, 2 Swap, 3 Verify |
| A and X | $40 on success, $20 on Verify mismatch in the tested code |
| r0–r7 | Preserved on return |

`make geo-test` runs the [original routine in py65](../tools/geo-test.py) on one byte at $DE7D. It checks both directions, swap, Verify match and mismatch, status, stack and GEOS registers. Physical page switching is outside the test.

**Plus/4 ABI conflict.** In 3.53, $C2C8/$C2CB/$C2CE/$C2D1 jump to $C25C (LDX #0, RTS). $C2D4 leads to $FAD1, which consumes a ROM address following the JSR. The booter, original 1551 and high KERNAL use this convention, including $CDC1 and $CE3A. Calling it from unmodified GeoRAM code would corrupt the return address.

The Plus/4 retains the original $C2D4 calling convention. Records 5 and 6 exceed the 1746-byte overlay by 46 and 149 bytes respectively. I used the Configure drivers as references for the [RAM disk and shared cache](hannes.md). The Plus/4 code switches Hannes banks through $FD16 and keeps the [transfer loop](../src/hannes/ram-gates.inc) in common RAM.
