# The disk inside DeskTop

*Digital archaeology of GEOS 3.53 for the Commodore Plus/4*

See also [The missing mouse driver](input.md) for the input selector and the joystick inside the kernel.

List the directory of `geos_3_53-clean.d64` and you will find DESK TOP, geoWrite, geoPaint and a handful of accessories. There is no TDISK 1551. Open DESK TOP itself and there it is, all 508 bytes, including the two checksums a 1551 expects.

That raises a practical question. If the desktop already carried the disk driver, why did GEOS ever ask for a boot disk?

The answer involves three programs running on two processors. It also explains why a disk formatter has become one of the most useful places to study the Plus/4 conversion.

## The names on the box

A GEOS application can be a set of independently accessible records. The format is called VLIR, for Variable Length Index Record. DeskTop has six. Record 0 stays in memory while records 1 through 5 take turns in the same workspace. We count from zero, as GEOS does.

The file information block identifies the application as `DeskTop P/4 V2.0` and names Brian Dougherty. In record 4, the German credits give a more detailed account. They name Gia Ferry and Cheng-Yew Tan for the V2.0 extension. Then comes a line specific to this edition, shown here with the German character decoded.

> Konvertierung für plus/4:  
> Oluf Heinrichsen

His name turns up again at the very end of record 1. This time it sits beside `TDISK 1551  V1.0` in the file header that DeskTop supplies when saving the utility. The two credits connect the visible application to a piece of software intended to run inside the disk drive. They tell us whom the release credits. They cannot tell us who wrote each instruction.

## What survives a format

Imagine formatting a new disk on a single 1551. The drive is already running code supplied by GEOS. Formatting gives control back to the drive's DOS. How does DeskTop finish the operation and leave software available for the next session?

Follow the jump at $5C3C in record 1. Its destination, $5E08, prepares a Commodore DOS `N0:` command with a disk name and ID. Then DeskTop takes two separate precautions.

| Stage | What the Plus/4 code does |
|---|---|
| Before formatting | At $5E53 it calls ExitTurbo. The routine at $62AB sends 13 M-R commands and copies 32 bytes per command from drive RAM into host RAM. |
| Format | $5E5D sends the prepared command. $5E60 reads the two status digits. |
| After formatting | $5E65 calls $62D8 to send the saved bytes back in 13 M-W commands. DeskTop keeps the status on the CPU stack across this operation. |
| After a successful status and NewDisk | It calls SetGEOSDisk and then SaveFile. The file description begins at $6553. |

The order matters. When we supplied the simulated status `74`, the code still sent the saved bytes back. It skipped the file save. With `00` and a successful NewDisk, it reached SaveFile. There is no separate check of the SetGEOSDisk result between the calls at $5E71 and $5E80.

The temporary copy covers drive addresses $0400–$059F and Plus/4 addresses $8000–$819F. That is **416 bytes**. Saving the utility to disk uses another copy altogether.

| Address in the loaded overlay | Contents |
|---|---|
| $5E84 | Filename `TDISK 1551` |
| $6350 | Command template for M-R and M-W |
| $6357–$6454 | First 254-byte utility record, destination $0400 |
| $6455–$6552 | Second 254-byte utility record, destination $04FA |
| $6553 | File header beginning with a pointer back to $5E84 |
| $659A–$659D | Little-endian start and end pointers, $6357 and $6553 |
| $65A0 and $65B4 | Class string and author |

Subtracting the pointers gives **508 bytes**. Each record contains a two-byte address, a length byte, 250 payload bytes and a checksum. The drive receives **500 bytes** at $0400–$05F3 when the utility is loaded. In the clean sample the last nonzero byte is at $058A. The 416-byte save covers all those nonzero bytes and ends on the next 32-byte boundary. That is a plausible explanation for the loop count. We have no design note confirming it, and initially zero bytes could change at runtime.

The distinction between the copies is the key. One preserves the current contents of drive RAM across a DOS operation. The other gives DeskTop the material to create a fresh utility file on the new disk. It can do that without reading the old disk again once this overlay is loaded.

### One different bit

We also extracted DESK TOP from the local P4GEOS1A, 1B, 2A, 2B and 4A images. Four embedded utilities match the clean sample. In P4GEOS2A the byte at offset $01DA within the embedded utility is $80 instead of $00. The second checksum still says $28. Recomputing it gives $A8.

This observation belongs to the utility **inside DeskTop**. The [survey of standalone TDISK files](devices.md#1551-and-tdisk) examines a different set of bytes. Two copies of the same software can have different histories even on one disk. The mismatch alone cannot date the change or identify its cause.

## Why RESET still wants a disk

The host driver is a third piece of the story. It runs on the Plus/4 at $9000. The [original 1551 source](../reference/geos/drv1551-disasm/drv1551.s) can ask the drive to load a matching TDISK utility using the DOS `&` command. If the code is already present, the driver can instead start it at $0400. By the time the format overlay is available, GEOS has already had to read DeskTop.

RESET introduces a separate dependency. The original GEOS RAM vector leads to $CEC1. After its drive prompts, it passes the nine characters at $CF71 to the system ROM. Those characters spell **GEOS BOOT**. On a successful load it jumps to $0903. On failure it loops back towards the prompt.

Returning from an application through EnterDeskTop uses a different string at $C006, **DESK TOP**. A disk that satisfies one request can fail the other. The [modern ROM build](reset.md) changes the warm path. The historical findings above come from the original code.

## A port visible in two color fills

There is a useful way to spot where the conversion required new code. Start with a routine whose purpose is easy to recognize on both machines.

In [the C64 disassembly](https://github.com/geos64128/desktop-disassembly/blob/96330235e5b03d4184070c5c6d21018f901b7656/record1.tas#L2540-L2574), DeskTop reads preferences, combines two color bytes and fills 1000 bytes starting at $8C00. It also writes VIC-II sprite and border registers. On the Plus/4, $8C00 already contains GEOS code. A literal copy of that fill would be disastrous.

The Plus/4 version at $3510 keeps the two values separate. One goes to $851E, the other to TED register $FF15. A third preference goes to $FF19. At $3533 DeskTop patches the inline arguments of two FillRam calls. Each writes 1000 bytes, one from $9800 and the other from $9C00. The application calls this helper when applying preferences at $352D and again at $4F3B. The KERNAL has its own corresponding pair of fills at $C3B6.

Now look at a different part of the same application. Three fragments that clear, save and restore disk allocation maps match their C64 counterparts **byte for byte at the same addresses**. One of the inherited buffers starts at $9C80.

That puts all 256 bytes of the second 1581 allocation map inside the second color fill. A disk operation can change the screen. Restoring colors can change the disk allocation map in memory. The [BAM tests](bam.md) reproduce both writes with the relevant routines isolated. We forced drive type 3 to exercise the DeskTop branch. This does not establish that owners using the stock 1551 configuration ever reached it.

The two routines tell us something about how the port was made. The display code was adapted to TED in considerable detail. Disk code for hardware outside the working configuration survived alongside it. Whether that was deliberate preparation for a later release or simply code that never needed removing remains open.

## Three icons and a fourth number

The Plus/4 help record still tells users how to swap a drive with C. At $377C there are three eight-byte icon descriptors. The first two share a click handler at $3794. The third points to $3806 and can initiate a drag. There is a second route through the keyboard dispatcher. Key codes $C1 and $C2 reach $5374 and $5377.

The original routine checks for C, checks a memory expansion flag and insists that D be empty. Why should an extra drive prevent a swap?

For ordinary drives, swapping A and C takes three changes of device number. DeskTop moves #8 to #11, #10 to #8, then #11 to #10. **D is the temporary parking place.** The original Plus/4 SetDevice only treats #8 and #9 as disks, and its StashRAM entry is a stub. The icons, help text and swap routine survived a port whose underlying services could not perform the whole operation.

There is a later chapter to this story. In a [DeskTop128 patch dated 10 December 1997](https://github.com/ytmytm/c64-geos-ramdrives/blob/454d7a8f8465e015a45db6db027973570a6e7baa/desktoppatch.tas), Maciej Witkowiak used #16 as the temporary number. With four drives, moving C onto A brought D into the third position and sent the former A off screen. Repeating the operation twice more restored the starting arrangement.

| Action | First icon | Second icon | Third icon | Off screen |
|---|---|---|---|---|
| Start | A | B | C | D |
| C onto A | C | B | D | A |
| Repeat | D | B | A | C |
| Repeat | A | B | C | D |

That patch belongs to DeskTop128. Our [Plus/4 experiment](desktop.md#three-icons-and-four-drives) reproduces the same permutations by rotating icon assignments while leaving the bus alone. The comparison gives us a way to preserve the user interaction even with devices that cannot safely change their physical numbers.

## A trace in the file header

One last detail is easy to miss if you begin by disassembling record 0. Open the file information sector itself, track 6 sector 2 on the clean image. Around the German description of DeskTop are two stretches of apparently unrelated machine code.

At CVT offset $018C the first 16 bytes match the beginning of record 3. The description starts at $019C. Immediately after its terminating zero at $01D5, another 38 bytes match record 3 starting at offset 74. The alignment is exact. The text and terminator occupy the intervening 58 bytes.

`16 bytes of record 3 | 58 bytes of description | 38 more bytes of record 3`

The same bytes are present on the D64 before conversion to CVT. The [C64 reconstruction's header](https://github.com/geos64128/desktop-disassembly/blob/96330235e5b03d4184070c5c6d21018f901b7656/createcvt.c#L70-L86) exhibits a similar pattern using its own record 3 and English description. A reused buffer with only selected fields overwritten could explain the layout. The surviving bytes do not identify the tool or the exact sequence of writes.

It is a small example of why preserving the entire file matters. A rebuild that regenerated a tidy header could run perfectly and erase this piece of evidence.

## Repeating the investigation

* [Source inventory](sources.md) and [record comparison](desktop.md) identify the local files and the pinned Scott Hutter C64 disassembly. The supplied clean D64 is our specimen. Its filename alone cannot establish retail provenance.
* Run `make archaeology` to check the raw information sector, record fragments, credit and embedded USR, then execute the Plus/4 code from $5E08 with simulated I/O. [The test](../tools/archaeology.py) captures command bytes, supplies synthetic drive RAM and status digits, and intercepts GEOS services including SaveFile. No disk is formatted. This demonstrates host control flow and arguments, without verifying the resulting on-disk file on hardware.
* To locate the embedded file independently, extract DESK TOP with `c1541 -geosread`. Record 1 begins at CVT offset $4574 (17780). Its load address is $5B46. Add $6357 − $5B46 = $0811 to obtain file offset $4D85. Extract 508 bytes and check them with `python3 tools/tdisk.py build/sample.usr`. Repeat per image after checking its record table.
* `make desktop-test` exercises the Plus/4 icon and BAM routines. `make carousel-test` compares the historical and experimental rotations. The [incremental rebuild](desktop.md) reproduces the original CVT exactly, including the otherwise easily lost header fragments.
