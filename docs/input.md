# The missing mouse driver

*Digital archaeology of GEOS 3.53 for the Commodore Plus/4*

The fourth entry of the German DeskTop geos menu says “Eingabe wählen” (select input). The file type list even calls the device a “C64 Eingabetr.”. What would happen if someone supplied the missing file?

For setup and everyday use, see the [seven input drivers](../README.md#input-drivers) and the [PC Joy wiring and calibration guide](../README.md#pc-joy-wiring-and-calibration).

## What survived the conversion

I checked the linked directory sectors of `geos_3_53-clean.d64` and `P4GEOS1A.D64` through `P4GEOS4B.D64` in the local [source collection](sources.md). None of the live entries had GEOS type 10 (input) or 15 (128 input). The type byte is at offset 24 in each 32-byte directory slot, counting from the start of the slot including the two leading bytes. TDISK 1551 is type 11. This inventory cannot rule out other releases or drivers installed by an application.

DeskTop still knows how to ask for a driver. The following are execution addresses in the clean DESK TOP CVT, with zero-based VLIR records. Record 0 loads at $1956 and record 3 at $5B46. The [C64 disassembly](https://github.com/geos64128/desktop-disassembly) names the corresponding routines in `record1.tas` and `record4.tas`.

| Where | Evidence in the Plus/4 binary |
|---|---|
| Record 0, $4C69 | The fourth menu descriptor points to text at $2F81 and action $5525. The default count at $329C is four. |
| Record 0, $5525 | The action calls $541D to select record 3 and jumps to $5B49. |
| Record 3, $5B49 → $5D81 | The handler returns if $848A is zero. With a disk open it requests type $0A, supplies $88CB as the name buffer and calls $3B6C at $5DEB. |
| Record 0, $39BD and $326F | A second path remembers the first type-10 filename pointer at $0255–56. If $88CB is empty and the pointer high byte is set, it copies the name and calls the same loader. |
| Record 0, $3B6C | GetFile ($C208) receives the filename at $88CB. Success leads to JSR $FB80 at $3B9A. Error 5 is converted to success without calling the initializer. |

There is a particularly useful fossil at $3BA8. The bytes `80 FB C0 FA 7A 01 00` describe a StashRAM transfer from $FB80 to bank 0 at $FAC0, length $017A (378 bytes). DeskTop still prepares it when $C00F is at least $13 and bit 5 of $88C4 is set. But $C2C8 jumps to $C25C, which just executes `LDX #0 / RTS`. The caller still describes the old transfer even though the Plus/4 kernel does no copying.

That length would cover $FB80–$FCF9. The original joystick actually reads through $FCFC ($FCF5,X with X up to 7), followed by the three ASCII bytes `OUH` at $FCFD–$FCFF. I used 378 bytes as the limit for the initial size tests. The five new drivers each use 368 bytes including padding. The descriptor neither limits GetFile nor proves that the loader validates a destination. A stock C64 file targeting $FE80 would land in Plus/4 I/O. Check file type, load address and length **before** allowing a new driver to load. Use disposable images for experiments.

## The resident joystick

The high PRG in [the source inventory](sources.md) loads at $BF40. Its $FB80 entry is at file offset $3C42 including the two-byte PRG header. The driver runs in RAM with system ROM hidden. It mixes code, tables and writable state.

| Entry | Contract observed in 3.53 |
|---|---|
| $FB80 → $FB91 | Boot and DeskTop initialize the device. Clear coordinates and speed, set $8505 and $8506 to $FF and zero the motion increments. |
| $FB83 → $FBA8 | Reset speed at $8507. Called from $E93C. |
| $FB86 → $FBAE | InterruptMain ($C100 → $C0ED) calls $E96F, which calls this entry. Sample first, then test bit 7 of mouseOn ($30) before integrating motion. |

In the original 3.53 driver, $FC63 writes $FF to $FD30 and $FD to TED $FF08, then reads $FF08. That selects joystick **port 2**. Two matching samples are required. The low nibble indexes the direction table at $FCAD. Fire is bit 7. A direction change sets bit 6 of $39 and updates inputData ($8506). A button change sets bit 5 and writes mouseData ($8505), zero for down and $80 for up. $FB89–$FB8A accumulate fractions for X ($3A–$3B) and Y ($3C).

In [my driver](../src/kernel/kernel.s) I write $F9 to $FF08 to select **both ports in one scan**. TED combines their direction lines. After inversion, bit 6 represents fire on port 1 and bit 7 represents fire on port 2. At $FC94 I compare the filtered sample with $40 to detect either button. GEOS sees one pointer and one button that stays down until both are released. The ROM and disk drivers share the same 381 bytes.

The name `inputVector` is easy to misread. At $F792 the event dispatcher checks and clears bit 6 of $39, then calls the vector at $84A5 via $C1D8. Redirecting it would leave joystick sampling intact. A proportional mouse should implement the three entries above, accumulate signed deltas and preserve button transitions. Applying the joystick's two-sample filter to changing coordinates would discard motion.

## Which hardware can supply motion?

[Mouse Extension 1.1](https://plus4world.com/software/Mouse_Extension) and its [development thread](https://plus4world.com/forum/49321) document working Plus/4 hardware and discuss GEOS. I found no ready-to-load GEOS Plus/4 driver there. The utility's RAM version occupies $F270–$FADE inside the GEOS kernel. Its serial code also uses $03F7–$0436 and $07CD–$07D8. Use the protocol information without installing its interrupt handler or cursor renderer.

| Setup choice | Hardware path | What the GEOS driver reads |
|---|---|---|
| 1351 MOUSE (SID) | A proportional 1351 on a SID cartridge with a wired C64-style control port | Changes in POTX and POTY at $FD59 and $FD5A, plus the button at $FD80 |
| AMIGA MOUSE (NST) | An Amiga mouse on the audio card’s control port, or a converter that outputs Amiga mouse signals | Two hardware position counters at $FD82 and $FD83, plus the button at $FD81 |
| SERIAL MOUSE (ACIA) | A Microsoft-compatible serial mouse on the Plus/4 user port through an [RS-232 level converter](https://plus4world.com/dl/forum/20161227_Plus4_RS232mouse_documentation_V2.pdf) | Serial packets received by the 6551 ACIA at $FD00–$FD03 |

### Amiga and serial mouse drivers

The [input driver builds](#keyboard-only-startup) share the same 368-byte slot. I checked the device interfaces with synthetic input in py65 and then tested the installed drivers in [patched xplus4](#private-xplus4-for-sid-input).

**Identifying the card.** NST stands for [New System Technology](https://plus4world.com/groups/NST/1). The setup label refers to the interface BSZ designed for [NST’s Audio Extension V2.0 (NAE)](https://plus4world.com/hardware/NSTs_Audio_Extension_V2_0). The newer [C264’s Audio Extension (CAE)](https://plus4world.com/hardware/C264s_Audio_Extension) implements the same mouse registers. The links include board photos. Look for the nine-pin C64-style joystick connector on the card. The mouse plugs in there, leaving the Plus/4 joystick sockets free.

**Amiga.** The [NAE/CAE register manual](https://bsz.amigaspirit.hu/nae/CAE_NAE_SIDcard-20210926-En.pdf#page=12) distinguishes the card’s mouse type from its port mode. Leave the card at its default setting ($A0, Amiga type and analog mode). The X and Y counters still run in analog mode, and bit 4 of $FD81 still reports the left button. Digital mode makes the other buttons available and changes what the SID paddle registers return. GEOS only uses the left button. If you have a switchable USB adapter, select Amiga output on the adapter.

I tested counter wraparound and left-button transitions in py65 and the installed driver in patched xplus4. The physical adapter examples on [Plus/4 World](https://plus4world.com/software/Mouse_Extension) come from the separate Mouse Extension project. I have yet to test the GEOS driver on a physical NAE or CAE.

**Serial.** The driver uses $FD00–$FD03 with control $38 and command $01, as observed in the [Mouse Extension](https://plus4world.com/software/Mouse_Extension) 1.0p PRG at file offsets $0423–$0431. At 1200 baud with 7N1 a byte takes 7.5 ms. An IRQ handler accumulates signed deltas from three-byte Microsoft packets between GEOS samples. It chains other interrupts to $F7E2. DeskTop disables ACIA reception before replacing the driver. Synthetic py65 tests delivered individual bytes, injected an overrun and checked resynchronization, signed motion and button state.

### YAPE and the 1351

I reproduced a Windows access violation in YAPE 1.3.0 with `EnableSidCardMouse=1` and **1351 MOUSE** selected in GEOS. The emulator also exited with both RAM disk and cache disabled. Starting with the checkbox enabled and capturing the mouse early still triggered the crash.

1. Before booting, open **Settings → Input setup** (**Alt+I**) and clear **Enable SID-card mouse grab**. For a launcher that generates `yape.ini`, use `EnableSidCardMouse=0`.
2. Select **1351 MOUSE** in GEOS and boot. Wait for the disk icons.
3. Reopen **Input setup**, enable the checkbox and click **OK**. Middle-click to capture the mouse. Clear the checkbox before restarting GEOS.

I tested this sequence with a 1581 on A (D81), a 1551 on B (D64), 512 KiB Hannes, RAM1541 on C and 913 cache sectors. YAPE reached DeskTop and remained open after reporting mouse capture. I did not verify pointer movement. The [Plus/4 World notes for Ponk Reload 2026](https://plus4world.com/software/Ponk_Reload_2026) describe a similar workaround for YAPE 1.4.0.

With capture disabled, I saw YAPE 1.3.0 return $E0 at $FD80. This asserts all five joystick lines, including both opposing directions. The original 1351 driver treated that as a click. I found TopDesk waiting for release at S52AD before it could open the boot directory. I now treat this impossible combination as a released button in the 1351 driver only. The driver occupies $FB80–$FC48, leaving 167 bytes in its 368-byte slot.

I verified that the pointer, clock and B directory appeared with a 1551 on A, boot from a 1581 on B, 1 MiB Hannes, RAM1581 on C and 220 cache sectors. The capture workaround above still applies. Reboot with the updated input file (or updated Magic cartridge) after a cold reset to avoid reusing a resident copy.

## Three uses of POTX and POTY

The Commodore [KoalaPad manual](https://www.atarimania.com/documents/Koala_Pad_Touch_Tablet_Owners_Manual.pdf#page=7) describes reading coordinates through the two SID potentiometer registers. The [GEnie archive](https://cbmfiles.com/genie/GEOSDriversListing.php) lists several GEOS versions. Its [KOALA PAD 1](https://cbmfiles.com/genie/geniefiles/GEOSDrivers/KOALAPAD-1.CVT) is a useful compatibility test. This 896-byte CVT is type 10 but targets $FE80. Its initial jumps differ from the local source build. Reject it on Plus/4 even though DeskTop recognizes the file type.

The local reference tree is `~/Maciejdev/beamracer-geos/geos/input/`. These are measured C64 payloads, excluding CVT headers. The last column compares them with the conservative 378-byte target before porting.

| Source | Interpretation | Bytes | Margin |
|---|---|---:|---:|
| `mse1351.s` | Relative movement from changes in wrapping counters | 334 | 44 |
| `koalapad.s` | Absolute tablet coordinates. Reject invalid readings and retain the last position on lift. | 361 | 17 |
| `pcanalog.s` | Stick displacement determines cursor velocity. A held deflection keeps moving the cursor. | 348 | 30 |

To reproduce from the Plus/4 project root, choose each source name in turn.

```sh
p="$HOME/Maciejdev/beamracer-geos/geos"
mkdir -p build/input
for n in mse1351 koalapad pcanalog
do
    ca65 -D bsw=1 -D drv1541=1 -D "$n=1" -I "$p/inc" -I "$p" \
        "$p/input/$n.s" -o "build/input/$n.o"
    ld65 -C "$p/input/inputdrv.cfg" "build/input/$n.o" \
        -m "build/input/$n.map" -o "build/input/$n.bin"
done
wc -c build/input/*.bin
```

The Plus/4 drivers use the SID cartridge mapping described [below](#sid-cartridge-prototype). The C64 KoalaPad driver calls hard-coded $FFxx addresses and writes to $FE8E, so relocating the C64 binary alone cannot adapt it to the Plus/4.

## Keyboard-only startup

I probe SID voice 3 at $FD40 before displaying the menu. The probe resets its oscillator, runs an ungated sawtooth and looks for two distinct OSC3 values excluding $00 and $FF. Without a SID, xplus4 can alternate between those two values. The probe leaves voice 3 stopped. If it fails, **I** skips 1351, KoalaPad and PC JOY and setup replaces a saved analog selection with the joystick. This is a hardware heuristic.

I check for a 6551 ACIA by writing two values to its control register at $FD03 and restoring the original setting. Reading $FF06 between each write and read prevents an unmapped port from echoing the previous bus value in xplus4. I checked the 64 KiB C16 model with both `+acia` and `-acia`. Without ACIA, setup skips SERIAL MOUSE and falls back to joystick for a saved serial selection. AMIGA MOUSE uses NST counters at $FD82–$FD83 and buttons at $FD81. It needs no ACIA. The probe cannot establish that a mouse is connected. DeskTop still lists all installed disk drivers.

I built the [keyboard pointer](../src/input/keyboard.inc) into the startup image. Select KEYBOARD with **I**. Hold **Ctrl** and use the cursor keys for motion, including diagonals. After 12 moving samples the step increases from one pixel to four. **Ctrl + Space** acts as fire. Release Space before Ctrl to end a drag. The driver reads the matrix through $F8AD and resets the first debounce samples for rows 5–7 while Ctrl is down. This also suppresses other keys on those rows. The py65 test runs the original $F859 scanner before each pointer sample. I checked the installed vectors in xplus4 with and without a SID. I still need to check simultaneous key combinations on a physical keyboard.

KEYBOARD is also a disk driver. I export its 207 bytes directly from the linked startup payload and pad the disk copy to 368 bytes. All seven input files carry my name, Maciej Witkowiak, and the GEOS timestamp 2026-12-19 13:00. The ROM also contains the joystick and [calibrator](#plus4-calibration). Press **I** to select a device. The [builder](../tools/input-files.py) exports GEOS sequential USR files with a type-10 directory entry and info block under `build/input/`. It imports them into each paired D64, D71 and D81 and compares the exported files after accounting for relocated sector pointers.

| File | Code and state before padding | Icon | Use |
|---|---:|---|---|
| JOYSTICK 1+2 | 381 | 128 JOYSTICK | Select both native joystick ports from DeskTop |
| 1351 | 201 | 128 COMM 1351 | Proportional SID mouse |
| KOALAPAD | 154 | New tablet bitmap | Absolute SID coordinates |
| PC JOY | 247 | PC-Joy | Analog joystick with boot calibration |
| AMIGA | 195 | 128 COMM 1351 | Native NST counters in Amiga mode |
| SERIAL | 351 | 128 COMM 1351 | Microsoft serial mouse on the ACIA |
| KEYBOARD | 207 | New keyboard bitmap | Ctrl with arrows and Space |

Setup displays ROM choices in cyan and disk choices in green. On both Magic Carts all seven choices use ROM. The three mouse labels include MOUSE in setup and, on the standard ROM and Magic64, in the graphical summary. Their short filenames are unchanged. The shared 128 COMM 1351 bitmap retains the original mouse and border with the lower-right P removed. The other five [builds](../src/input/input.s) occupy $FB80–$FCEF including padding. The boot code first initializes the joystick, opens the selected volume and calls [the loader](../src/input/load.s) before enabling TED. For a disk load it checks the directory entry, info block, address range and successful read of all 368 bytes. The device ID at $FB89 must match the selection and the three entry points at $FB80, $FB83 and $FB86 must start with JMP absolute. Installation runs with interrupts masked. If the disk load fails, the built-in joystick stays active.

After reset, valid [preferences](reset.md#relaunch-from-basic) and an unchanged selection allow reuse of the saved 368 bytes if the same ID and JMP checks pass. Otherwise the standard ROM reads the file again and Magic Cart copies the requested driver from bank 3. The loader cannot detect damage to the code behind the entry points. When reusing PC JOY, the loader keeps its current calibration even if you select a different boot disk.

**Manual changes.** The [paired DeskTop](../src/desktop/desktop-record0.s) skips the original first-file lookup at $326F. Otherwise adding type-10 files could replace the starter selection on entry. The input menu still calls $3B6C. It stages the selected driver in the inactive BAM snapshot buffers at $7E00 and $7F00, checks its destination and size, disables ACIA reception, restores the GEOS IRQ vector and installs the driver. Use trusted Plus/4 files. This menu leaves the startup preference unchanged. Loading PC JOY here also loads the calibration stored in that copy.

**Serial packet handling.** The [ACIA handler](../src/input/serial.inc) records the left button as soon as a valid header arrives. It applies motion only after both axis bytes arrive. An interrupted release packet previously left the pointer pressed until another complete packet arrived in DeskTop. The py65 test drops the Y byte and checks both the release and the next zero-motion packet. If the header itself is lost, the driver still needs the next valid header.

**Emulation.** `make input-disk-test` boots AMIGA on a 1581 and SERIAL on a 1571 with xplus4 3.10, C1 and disposable D81/D71 copies. The D71 copy has a changed SERIAL padding byte to exercise loading a different revision. The monitor supplies filenames at the return from the selector and checks the installed code and IRQ vector after each change, including a return to JOYSTICK 1+2. I use the VICE I/O simulators on both ports to check direction, overlapping fire presses and release. In addition to synthetic py65 register tests, `make mouse-test` exercises both installed drivers in [patched xplus4](#private-xplus4-for-sid-input). Real input delivery from NST or an RS-232 adapter, packet loss during disk transfers and physical hardware remain unverified.

### PC joystick calibration on the boot disk

On **Magic64 and Magic128**, a fresh PC JOY install takes the executable from ROM and only the eight calibration bytes from the first data sector of a valid `PC JOY` file. With no usable file, the ROM assumes center (128, 128) and travel from 0 to 255. The two-count idle margin gives limits 126 and 130 on each axis and four divisors of 15. A newly measured calibration takes priority. If the file is absent the save reports a warning and leaves the calibration in RAM. To persist it, put the driver file on the selected writable disk and calibrate again.

I wrote the original PC joystick driver in 1997, rewrote it in 1999 and adapted it to ca65 in 2021 as `pcanalog.s`. The C64 binary already contains a ten-byte calibration table at payload offsets $0A–$13, immediately after the three jumps and the previous fire state.

| Axis | Low threshold | Center | High threshold | Negative divisor | Positive divisor |
|---|---:|---:|---:|---:|---:|
| X example | $2D | $33 | $39 | $07 | $05 |
| Y example | $39 | $3E | $43 | $08 | $04 |

### The original PCJ Calibrator

My archive at `~/Maciejdev/beamracer-geos/pcjoystick/` contains `PCjoy.d64`, the TASM applications `pcjc64ap.tas` and `pcjc128.tas`, drivers `pcj64drv.tas` and `pjdrv128.tas`, and the adapter notes in `pcjoystick.txt`. The latter describe the C64 paddle connection with two buttons on LEFT and RIGHT. Check the card's button wiring separately on Plus/4.

The original program asks the user to connect the stick and press Return. It takes one center reading per axis, then prompts for full up, down, left and right in that order. Each extreme needs Return. It measures four independent spans. It does **not** sample idle noise. It sets fixed thresholds at center ±6 on X and ±5 on Y.

For valid positive spans and divisors the original computation is

```text
scale = floor(maxMouseSpeed / 16)
span  = center - minimum   (left, up)
     or maximum - center   (right, down)
divisor[direction] = floor(span / scale)
pixels per update = sign * floor(abs(sample - center) / divisor[direction])
```

The driver measures displacement from the center, including the distance across the dead zone. It updates position directly. Holding the stick steady produces constant velocity. The threshold check suppresses motion from the low threshold inclusive to the high threshold exclusive for nearby readings. For the original C64 defaults, X=45 stays put but X=57 moves one pixel right. The driver branches on the sign of an eight-bit subtraction, which can misclassify distant samples. A scale of zero or a span smaller than the scale also makes the original divisions unsafe.

The calibrator finds the driver by name and patches its first data sector in place. The first two bytes link to the next sector. C64 sector offsets 12–21 therefore correspond to payload offsets 10–19. The C128 driver has two more jump entries, so its sector offsets are 18–27. After WriteBuff the application selects the driver, loads and initializes it, then returns to DeskTop.

**Source discrepancy.** In `pcjc128.tas` the saved track and sector are never restored for ReadBuff, the read itself is absent and only the X stores have the extra six-byte displacement. The Y stores overlap X. The executable on PCjoy.d64 reads the sector and shifts both axes correctly. Use the disk program as the reference for that path.

Run [`make pcjoy-test`](../tools/pcjoy-test.py) with py65. The test runs both applications from the local D64 with synthetic SID readings, simulated dialogs and disk calls, and the Plus/4 kernel's Ddiv. It stops before WriteBuff and checks the entire sector in memory. With maxMouseSpeed 97, center (61,72), up 16, down 103, left 21 and right 110, both produce divisors 6, 8, 9 and 5 in left/right/up/down order. A separate run of the original C64 driver checks neutral, both threshold edges and motion. No hardware or disk write is involved.

## PC joystick adapter

Use a passive analog PC gameport stick with a **SID cartridge that exposes a nine-pin paddle port**. Plug the adapter into that port. The native Plus/4 joystick sockets lack the SID potentiometer inputs. The PC connector has two rows of pins (DA-15, often called DB15). Use the pin numbers moulded into the connectors. The solder side mirrors the mating face.

I wired my C64/128 adapter for joystick A. I documented the connections in `beamracer-geos/pcjoystick/pcjoystick.txt` on 11 June 1999 and revised the notes on 24 September 2001.

| PC stick end, DA-15 female | SID port end, DE-9 female | Plus/4 register | Driver action |
|---|---|---|---|
| 3 · X | 9 · POTX | $FD59 | Horizontal speed and direction |
| 6 · Y | 5 · POTY | $FD5A | Vertical speed and direction |
| 2 · FIRE 1 | 3 · LEFT | $FD80 bit 2, active low | Click, drag or confirm a sample |
| 7 · FIRE 2 | 4 · RIGHT | $FD80 bit 3, active low | Confirm a sample during calibration only |
| 1 · +5 V | 7 · +5 V | — | Potentiometer supply |
| 4 · GND | 8 · GND | — | Button return |

My original note lists 1, 8, 9 or 15 for supply and 4, 5 or 12 for ground. The table uses one of each. Verify the stick’s wiring before using alternatives. Some gameport variants assign other functions to these pins. Leave unused pins open. The old note also suggests DE-9 pin 6 for conventional FIRE. Leave it open here to keep the buttons independent.

The button wiring follows my C64 and C128 drivers, `pcj64drv.tas` and `pjdrv128.tas`. On the Plus/4, the [pointer driver](../src/input/input.s) masks $FD80 with $04 for FIRE 1. The [calibrator](../src/input/calibrate.s) uses $0C to accept either button. I verified the signals in VICE with the SID at $FD40. This adapter still needs a physical Plus/4 test.

### Plus/4 calibration

Select PC JOY with **I** and press **K**. The [calibrator](../src/input/calibrate.s) displays live decimal POTX and POTY readings. Confirm center, full left, full right, full up and full down with either FIRE button. Release both between prompts. Return has no effect during sampling. The center measurement starts with the displayed pair and collects another 255 pairs, extending each idle range by two counts at each end. Each direction uses the displayed sample at confirmation.

The final press returns to setup with the countdown stopped. **Space** cancels the current attempt without replacing an earlier complete calibration. A bad range also leaves that calibration intact. You can still change drives and other settings. With PC JOY selected, **Return** in setup starts GEOS and saves the completed calibration on the final boot volume.

Each direction requires at least eight counts of travel beyond its idle boundary. The divisor is floor(travel / 8). Motion is ceil(distance beyond the boundary / divisor), capped at eight pixels per update. Y increases downwards. The runtime pointer uses FIRE 1 on bit 2.

The eight bytes in `PC JOY` hold minimum X/Y, maximum X/Y and the left, up, right and down divisors, in that order. They follow three JMPs, the driver ID and four state bytes. Payload offsets $0E–$15 correspond to $FB8E–$FB95 at runtime, $10–$17 in the first data sector including the link and $020A–$0211 in the CVT. The old PC-JOY CALIB and PC-JOY CONFIG files are ignored.

The [input loader](../src/input/load.s) applies a completed calibration to the resident driver before initialization. Once TED is enabled, the [save routine](../src/input/pc-config.s) looks up PC JOY on the final boot disk, even after a warm restart. It checks the file type and header, reads the first data sector with GetBlock and checks for a continuation. It requires device ID 3 in that sector. PutBlock writes back the sector with only the eight calibration bytes replaced. On failure, “PC JOY calibration not saved” appears and startup continues with the measured values in RAM. Starting without a new calibration skips the write.

`make pc-input-test` uses disposable D64 images in patched xplus4 3.10 with C1 and the SID cartridge joystick port. Injected host events alternate both buttons and check the displayed samples against the saved gains. True-drive 1541 A and 1551 B tests verify cold reload and compare the entire image outside the eight-byte field. The 1541 test also covers asymmetric recalibration, a read-only disk and retention of unsaved values across soft reset.

## Original DeskTop test boundary

Run `make archaeology`. The py65 test checks the menu and overlay pointers, starts at $3B6C with a simulated successful GetFile, forces the StashRAM branch and follows the original initialization. It supplies $77 (right and fire) and $FF (idle) at the TED read. The second sample changes state, a further sample advances X, and two idle samples release fire. This checks CPU code only. It does not exercise the file chooser, a real file replacement, TED timing or mouse hardware.

## SID cartridge prototype

The SID builds share button handling and movement limits. Holding a button generates a single transition. No device is detected automatically.

The address assumption follows the local VICE 3.10 plus4/cart/plus4-sidcart.c configuration with SID at $FD40 and the extra joystick port at $FD80. POTX and POTY are $FD59 and $FD5A. The 1351 button uses active-low bit 4 and the tablet uses bit 2. Cards with different wiring need a different profile. Neither button mapping nor axis ranges have been verified on hardware.

The [ROM map](rom.md#memory-map-and-reservations) places the disposable input loader at $0E00. The bridge keeps the choice at $079E. `make setup-test` checks keyboard cycling, signed wrap, motion bounds, buttons, lift and fallback after a missing file or damaged resident code. `make ramdisk-test` checks 1351 installation in xplus4.

### Launching input drivers

I show the interface after each input name in setup and in the graphical boot summary. ROM identifies the two built-in choices, joystick and keyboard. SID means POTX/POTY, NST identifies the Amiga mouse counters and ACIA identifies the serial port. These hardware requirements also apply to drivers embedded in Magic Cart. Disk filenames stay unchanged.

Run `make help` for a summary. Each launcher starts the patched GTK3 xplus4 in PAL mode with the C1 ROM. The default is a writable D64 on a true-drive 1541 at #8. Select a [multi-drive profile](../README.md#vice-drive-profiles) with `DRIVES=1571-1551`, `DRIVES=1571-1541` or `DRIVES=max`. Press **F2**, then **Return** and use **I** to match the GEOS input driver to the emulated device. Press **Return** to start.

| 64 KiB | Hannes 256 KiB | GEOS driver | Host input |
|---|---|---|---|
| `make joystick` | `make joystick-hannes-256k` | JOYSTICK 1+2 (ROM) | Numeric keypad on port 2, 0 fires |
| `make mouse1351` | `make mouse1351-hannes-256k` | 1351 MOUSE (SID) | Captured mouse |
| `make amiga` | `make amiga-hannes-256k` | AMIGA MOUSE (NST) | Captured mouse on the SIDCart port with NST counters |
| `make serial` | `make serial-hannes-256k` | SERIAL MOUSE (ACIA) | Captured Microsoft mouse on the ACIA, no SID required |
| `make koalapad` | `make koalapad-hannes-256k` | KOALAPAD (SID) | Captured mouse |
| `make pcjoy-mouse` | `make pcjoy-mouse-hannes-256k` | PC JOY (SID) | [Mouse as stick](#pc-joy-without-a-physical-controller), capture off |
| `make pcjoy` | `make pcjoy-hannes-256k` | PC JOY (SID) | First analog controller on SID port 11 |

The shorter `-hannes` suffix also selects 256 KiB. All launchers accept `HANNES=0`, `HANNES=256` or `HANNES=1024`. For example, run `make koalapad HANNES=1024` for 1 MiB. In the default single-drive setup, the two PC JOY launchers share build/pcjoy.d64 and its calibration. Use **K** when switching controllers. The other launchers share build/input.d64. Each working disk is copied from build/GEOS.D64 only when missing. Close VICE before reusing the same disk.

## PC JOY without a physical controller

Run `make pcjoy-mouse` in the project directory. This uses the patched GTK3 xplus4 with PAL normal borders and a writable build/pcjoy.d64. The first run copies GEOS.D64 if the working disk is missing. Later runs keep the calibration on that copy.

Press F2 and Return, select PC JOY with I and press K. Leave mouse grab off. Place the host pointer near the middle of the emulated screen (both POT readings around 128) and click. Move toward the left, right, top and bottom edges in order, clicking at each extreme. Either button confirms a reading. Move back to the middle before pressing Return in setup.

Mouse position represents stick deflection. Moving farther from center increases the GEOS pointer speed. Return to center to stop, then left-click for FIRE 1. The emulator maps the right button to FIRE 2. This mode uses absolute GTK coordinates with a neutral region of ±16 emulated pixels per axis.

In the Linux GTK3 build of xplus4 3.10 under Xvfb, simulated X11 mouse moves and clicks on the unmodified emulator window completed all five prompts, returned to setup and produced the previous GEOS profile on a disposable 1541 D64. Moving diagonally and returning to center moved and stopped the DeskTop pointer. Actual WSLg delivery remains unverified.

## Private xplus4 for SID input

`make input-vice` builds `build/input-vice/xplus4` from the [pinned VICE 3.10 Linux GTK build](sources.md#optional-emulators), compiling patched copies in build/. Each [patch](../vice/) applies independently. Use a disposable image, for example

```sh
cp build/GEOS.D64 build/input-demo.d64
build/input-vice/xplus4 -default -directory build/emulation/vice/data -c1 build/geos.bin \
  -drive8type 1541 -drive8truedrive +trapdevice8 -8 build/input-demo.d64 -sid1351
```

Replace the final option as needed. Use F2 and Return for C1 and select the corresponding driver in setup.

| Patch | Options | GEOS selection and behavior |
|---|---|---|
| 1351.patch | `-sid1351` | 1351. SIDCart port 11 with capture. Even counter values reserve bit zero for SID conversion noise |
| amiga.patch | `-sidcart -sidcartjoy -controlport11device amiga -mouse` | AMIGA. Select Mouse (Amiga) on SIDCart port 11 and enable capture |
| serial.patch | `-acia -serialmouse` | SERIAL. Launch with this option to enable capture and the Microsoft packet source |
| koalapad.patch | `-sidcart -sidcartjoy -controlport11device koala -mouse` | KOALAPAD. Adjusts range and vertical direction |
| analog.patch | `-sidcart -sidcartjoy -controlport11device 2 -paddles1inputjoyaxis` | PC JOY and K for calibration. Assign the host joystick axes to port 11 |
| pcjoy-mouse.patch | `-sidcart -sidcartjoy -controlport11device pcjoy` | PC JOY with the mouse as a virtual analog stick |

**AMIGA.** Stock VICE 3.10 mirrors the SIDCart digital port at $FD80–$FD8F. The patch exposes wrapping X and Y counts at $FD82 and $FD83 only when the port holds an Amiga mouse. It uses one count per two VICE motion units, with Y increasing downwards. The driver reads the left button from bit 4 at $FD81. This models only the registers needed by GEOS.

**SERIAL.** Start a new session with `make serial`. Selecting a SIDCart device cannot enable serial packets. The patch treats the mouse as independently powered and allows reception with DTR asserted and RTS inactive (GEOS command $01). It samples displacement before quadrature interpolation, encodes three-byte Microsoft packets and feeds one byte per ACIA receive alarm at control $38 (1200 baud, 7N1). VICE handles the receive register, overrun and IRQ. This mode takes over the ACIA and bypasses the host RS-232 connection.

`make mouse-test` boots C1 on disposable true-drive 1541 D64 copies in patched GTK3 xplus4 3.10. The test injects motion and left button events into VICE with the WSLg capture path enabled. It checks DeskTop coordinates and mouseData after each event. Moving by (+32,+32) produced (+16,+16) on AMIGA and (+32,+32) on SERIAL. Both pointers returned to their starting positions after the full sequence. The test bypasses actual Windows event delivery.

Setup checks all rows for 1024 consecutive released samples after I, K, R or S. The py65 test interleaves short gaps with repeated key contacts. PC calibration uses a separate save flag.

Under WSLg, [wslg-motion.patch](../vice/wslg-motion.patch) changes GTK capture to use consecutive window coordinates and skips recentering. The first event after grabbing establishes the origin. This avoids feeding synthetic XWarpPointer events back into the emulated mouse. Movement stops at the window edge. Release capture and reposition if necessary. This patch is independent of the device patches. Without WSL_DISTRO_NAME the normal GTK behavior remains.

With the patched VICE 3.10 and a disposable GEOS D64 on 1541, injected host deltas of (+20,+8) advanced DeskTop by (+10,+4) after settling. Three such moves produced (+30,+12). The test binary also feeds absolute coordinates through the patched GTK capture and motion functions, including an unchanged position. Only SID bit zero varied at rest. The test bypasses delivery of real Windows pointer events through WSLg.

`make input-cart-test` links a separate xplus4-test with injected VICE host events and reads $FD59, $FD5A and $FD80 from Plus/4 code. This bypasses the GTK event source. Manual host device assignment and physical SID cards remain unverified.
