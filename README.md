# GEOS 3.53 for the Commodore Plus/4

Plus/4 enhancements by **Maciej 'YTM/Elysium' Witkowiak**

![GEOS setup selects drive B, creates a RAM1581 on C and enables the disk cache. DeskTop loads from the 1551 and opens GEOS-Info.](docs/screenshots/showcase.gif)

[Get the files](#get-the-files) · [Setup in pictures](#setup-in-pictures) · [First boot](#first-boot) · [Using GEOS](#using-geos) · [Input drivers](#input-drivers) · [Troubleshooting](#troubleshooting) · [Build](#build-from-source) · [Release notes](docs/release.md)

## What I added to GEOS for Plus/4

The original release supported only one or two 1551 drives and a joystick.

These features work with **64 KiB of RAM** and the GEOS ROM.

* **Cartridge options.** Use the 32 KiB ROM in place of 3-PLUS-1 (C0) or on a cartridge such as TCBM2SD (C1 or C2). I also built 64 and 128 KiB images for the [C264 Magic Cart](docs/rom.md#magic-cart).
* **IEC turbo drivers for 1541, 1571 and 1581.**
* **1551, Pi1551 and TCBM2SD.** Use either parallel port (#8 or #9) and mix devices. Mount the image before starting GEOS.
* **Use up to four drives in any mix of IEC and TCBM.** Boot from A–D (#8–11), even with no drive at #8.
* **Support for drive D.** I patched DeskTop to handle four drives with three icons. Drag the C icon onto A or B to reveal D in the third position.
* **Experimental SD2IEC support.** Boot a mounted D64, D71 or D81 with the [GEOS fastloader](docs/drivers.md#sd2iec-compatibility) in stock firmware. (Tested only in simulation.)
* **Keyboard setup and warm restart.** Setup detects drives, remembers your choices in RAM and starts after ten seconds. Press any key to take control. After a soft reset, GEOS can reuse the kernel and input driver in RAM.
* **Seven input drivers.** Choose a joystick in either port, keyboard, 1351 mouse, KoalaPad, analog PC joystick, [Amiga mouse](#what-does-nst-mean) or serial mouse. Calibrate the PC joystick in setup and switch drivers in DeskTop.
* **[AUTO_EXEC](docs/rom.md#auto_exec) on the boot disk.** GEOS runs startup programs in directory order before DeskTop, including on Magic128.
* **Several DeskTop patches.** I restored features missing from the Plus/4 port and fixed [problems with drive icons and exiting to BASIC](docs/desktop.md).

### With a Hannes or 6502plus4 RAM expansion

* **Automatic memory size detection.** The standard ROM detects 256 KiB, 512 KiB or 1 MiB of Hannes RAM.
* **RAM disk.** Give the first free slot from B to D a RAM1541, RAM1571 or RAM1581, depending on available memory. A soft restart can preserve the disk.
* **Shared disk cache.** Keep recently used sectors across drives. Even 256 KiB can cache 676 sectors of a 3200-sector D81. When the cache fills, GEOS replaces the least recently used sector.
* **RAM disk and cache together.** On a 1 MiB machine, a RAM1581 leaves 220 cache sectors. With all four slots occupied by drives, the cache can use all 3412 sectors.
* **[Printer driver in RAM](#choosing-a-printer).** Choose a driver in the supplied SELECT PRINTER accessory, then change disks. GeoWrite and GeoPaint can still load the driver, even with CACHE off or RAM1541 on a 256 KiB machine.
* **Temporary storage for desk accessories.** GEOS can save application memory in the expansion while you use an accessory, avoiding a temporary swap file on disk.
* **6502plus4 hardware.** The 6502plus4 comes only with 512 KiB of RAM. I built two ROM variants for the same board. The [256 KiB variant](docs/hannes.md#6502plus4-rom) uses half the RAM for stability. The [512 KiB variant](docs/hannes.md#6502plus4-512-kib-rom) uses all of it but can be unreliable at cold start.

### With Magic64 or Magic128

Both cartridges include all seven input drivers in ROM, so you can select any of them at startup without loading a driver from disk. Neither requires a Hannes expansion.

* **Magic64** loads `DESK TOP` from the supplied boot disk.
* **Magic128** also includes **DeskTop in ROM**. It loads directly from the cartridge at startup and when you exit an application. You still need a drive, but even a blank formatted disk is enough to start GEOS.

## Setup in pictures

| Boot from B on a 64 KiB Plus/4 | Use the keyboard as a mouse |
|---|---|
| ![Setup with a 1541 on A and a 1581 selected on B](docs/screenshots/boot-drive.png) | ![Setup with the built-in keyboard driver selected](docs/screenshots/keyboard.png) |
| Press **B** to load DeskTop from the 1581 on #9. Press **Return** to boot. | Press **I** once from JOYSTICK 1+2 to select KEYBOARD. Hold **Ctrl** and press **← ↑ ↓ →** to move and press **Ctrl + Space** to click. |

| Share a cache on 256 KiB | Combine a RAM disk and cache on 1 MiB |
|---|---|
| ![A 1581 and a 1551 sharing the disk cache](docs/screenshots/cache.png) | ![RAM1581 in slot C with 220 cache sectors left](docs/screenshots/ram-drive.png) |
| Press **S** to enable **CACHE** (shadow). These 676 sectors can hold files from both drives. | Press **R** until C shows RAM1581. Press **S** to use the remaining 220 sectors for the cache. |

| Four drives and a 1351 mouse | Three drives in DeskTop |
|---|---|
| ![Startup with four drives, 1 MiB Hannes, a shared cache and a 1351 mouse](docs/screenshots/startup.png) | ![DeskTop with a 1571 on A, a 1551 open on B and RAM1581 on C](docs/screenshots/desktop.png) |
| With a SID card, press **I** twice from JOYSTICK 1+2 to select **1351 MOUSE**. All four slots are in use, so the full expansion pool is available for caching. | The black B icon marks the open disk. Select C to open the RAM disk. With four drives, [rotate the icons](#using-geos) to reach D. |

I captured these screens in PAL xplus4 3.10 before reserving eight pages for the printer. The current cache sizes are listed below. The animation shows a 32 KiB cartridge booting from B with the keyboard driver and 1 MiB Hannes. I shortened the loading time for the demo. The original DeskTop menus are in German.

## Get the files

Choose a desktop from the [latest release](https://github.com/ytmytm/geos-plus4/releases/latest). Download the boot disks and one ROM archive with **the same prefix**. Each edition uses the same filenames inside the ZIPs, so extract different editions into separate folders.

| Desktop | Archive prefix | Drive access |
|---|---|---|
| [German Plus/4 DeskTop V2.1](docs/desktop.md) | `geos-plus4-` | Classic three icons with a fourth drive in rotation |
| [English DeskTop 2.2](docs/desktop22.md) | `geos-plus4-desktop22-` | Classic pages and drive rotation |
| [English TopDesk](docs/topdesk.md) | `geos-plus4-topdesk-` | Four direct drive icons and up to two directory windows |

For example, for TopDesk on C1 download `geos-plus4-topdesk-bootdisks.zip` and `geos-plus4-topdesk-rom32.zip`. For Magic Cart choose the matching `magic64.zip` or `magic128.zip` instead of `rom32.zip`.

> [!IMPORTANT]
> **With a 32 KiB ROM or Magic64, use `DESK TOP` from the matching boot disks.** Each loader checks the desktop class. Replace older copies on any disk you use to boot or return from applications, including RAM disks. Data disks do not need `DESK TOP`. Magic128 uses the matching copy in ROM.
>
> I patched the German DeskTop to let you [switch input drivers](#using-geos), rotate C and D through the three drive icons and exit to BASIC with IEC drives connected. The original DeskTop can [overwrite kernel code when displaying drive D](docs/desktop.md#how-a-fourth-icon-overwrote-enterdesktop) or hang on exit.

For the source, use **Code → Download ZIP** on GitHub or clone the repository. The [build instructions](#build-from-source) produce the ROM and disk images locally. If you already have matching images, skip to [first boot](#first-boot).

For a first run, choose **`geos.bin` and `GEOS.D64`**. On a **6502plus4**, I recommend **`geos-6502plus4-256.bin`** for stability. Try **`geos-6502plus4-512.bin`** if you need RAM1571 or a larger disk cache. Within each edition the ROMs share the same boot disks. In the German edition all three [boot images](docs/boot-disks.md) open with DeskTop, GeoWrite and GeoPaint in the first three slots. Each includes SELECT PRINTER, seven input drivers and the original 3.53 color settings. D64 includes MPS-803 SD, MPS-803 DD and MPS-801 on page 3 and leaves 48 blocks free. D71 adds fonts, documents and desk accessories. D81 includes GEOS DEMO and files from all eight original sides, with 17 printer drivers and 1018 blocks free.

| ROM image | Where it goes | What the boot disk supplies |
|---|---|---|
| `geos.bin` · 32 KiB | C0 in place of 3-PLUS-1, C1 or C2, including one half of a TCBM2SD ROM | Patched `DESK TOP` and any input driver beyond joystick and keyboard |
| `geos-6502plus4-512.bin` · 32 KiB | C0, C1 or C2 on [6502plus4 with 512 KiB](docs/hannes.md#6502plus4-512-kib-rom). I verified RAM1571 on hardware. | Same files as `geos.bin` |
| `geos-6502plus4-256.bin` · 32 KiB | C0, C1 or C2 on [6502plus4 with a 256 KiB limit](docs/hannes.md#6502plus4-rom). I verified RAM1541 on hardware. | Same files as `geos.bin` |
| `magic64.bin` · 64 KiB | Four-bank Magic Cart | Patched `DESK TOP` |
| `magic128.bin` · 128 KiB | Eight-bank Magic Cart | A readable volume. Applications and documents can stay on disk. |

If the 6502plus4 512 KiB build shows HANNES NONE or transfers fail, reset and try again. If that fails, power off and switch to the 256 KiB variant. I saw brief bitmap noise during RAM transfers on this board.

On a stock Plus/4 or a machine with standard Hannes RAM, use the image without a memory suffix (`geos.bin`, `magic64.bin` or `magic128.bin`). For Magic Cart on a 6502plus4, choose the matching suffix, for example `magic128-6502plus4-512.bin`. I tested the Magic Cart variants in VICE only.

All versions need a drive and the ROM must stay installed. [Magic Cart](docs/rom.md#magic-cart) uses the default bank register at `$FDFE`.

## First boot

### In VICE

Install VICE and open a terminal in the folder containing `geos.bin` and `GEOS.D64`. On Linux, run these commands to create a writable copy and start xplus4 with 64 KiB, a 1541 and joystick controls.

```sh
cp GEOS.D64 work.d64
xplus4 -default -pal -cart geos.bin -drive8type 1541 -drive8truedrive -8 work.d64 -joydev2 1
```

At the BASIC prompt, press **F2**, then **Return**. In setup, press **Return** to start immediately or wait ten seconds. Use the numeric keypad to move the pointer and **0** for fire.

### On a Plus/4

1. Install the [ROM](docs/rom.md#starting-from-basic) and insert a working copy of the disk. For [SD2IEC](docs/drivers.md#sd2iec-compatibility), mount the image before starting GEOS.
2. Reset to BASIC. Save any BASIC program before starting GEOS. The startup message identifies the function key.
3. For **TCBM2SD or Pi1551**, mount a D64, D71 or D81 on the device before pressing the GEOS key. The image can have any name. Leaving it in the browser directory is insufficient because GEOS never sends a `CD` command.
4. Press the key for your ROM, then **Return** to execute the displayed command. The default input is a joystick in **either port**.

| ROM position | Key | BASIC command |
|---|---|---|
| C0 | **F1** | `SYS1525` |
| C1 or Magic Cart | **F2** | `SYS1578` |
| C2 | **F3** | `SYS1546` |

**Changing disks during use (TCBM2SD, Pi1551, SD2IEC).** Wait for disk activity to stop. Use the buttons or the interface to select another image **of the same type**, then reopen the disk in DeskTop.

## Using GEOS

Setup starts automatically after drive detection. **Any key stops the ten-second countdown** and performs its action. Setup remembers the last accepted choices in RAM. On a cold start it prefers BASIC's last detected drive, then the lowest available number.

| Key | Action |
|---|---|
| **A–D** | Select the boot drive, #8–11 |
| **I** | Cycle through [input drivers](#input-drivers). Setup skips SID devices and the serial mouse if it cannot detect the required chip. |
| **K** | [Calibrate PC JOY](#pc-joy-wiring-and-calibration), then return to setup |
| **R** | Cycle through RAM disk types in the first free slot from B to D |
| **S** | Toggle the shared disk cache |
| **Return** | Accept the settings and start GEOS |

**Returning to DeskTop.** Once DeskTop opens, you can remove the boot disk. With a 32 KiB ROM or Magic64, keep the patched `DESK TOP` on any active drive when leaving an application. GEOS checks RAM disks first. Magic128 always uses its built-in copy. Choose **Options → BASIC** to exit GEOS.

**Finding drive D.** DeskTop has three drive icons. With A, B and C present, drag C onto A or B, or press **Shift + Commodore + A** or **B**. With four drives, D takes C's place. Repeat the same swap to bring D into the working pair. Keep IEC #16 free for swaps. [TCBM drives retain their physical ports](docs/devices.md#mapping-geos-numbers-to-hardware). If A, B or C is missing, **Shift + Commodore + A–D** directly selects a populated slot.

### RAM disk and disk cache

Press **R** to choose a RAM disk and **S** to enable the shared disk cache. Setup hides both controls without compatible Hannes memory. The table shows how many 256-byte sectors you can cache with each RAM disk. A dash means the RAM disk does not fit.

| Hannes | No RAM disk | RAM1541 | RAM1571 | RAM1581 |
|---|---:|---:|---:|---:|
| 256 KiB | 676 | N/A | — | — |
| 512 KiB | 1588 | 905 | 230 | — |
| 1 MiB | 3412 | 2729 | 2054 | 220 |

On a 256 KiB machine, RAM1541 uses 683 of the 684 available data pages. You get a full disk with 664 free blocks. Setup shows **CACHE N/A** because only one page remains. **The printer driver still fits** in a separate area above the RAM disk data.

A soft restart can preserve the RAM disk if GEOS detects the same memory size and you keep the same RAM disk type. Toggling **CACHE** alone does not erase it. Save important files before changing the RAM disk type, disabling it or powering off. [Memory layout and cache behavior](docs/hannes.md#shared-shadow)

### Choosing a printer

DeskTop selects the first printer driver it finds when none is set. To choose another one, use **SELECT PRINTER from the supplied boot disks**. To change the default, put your preferred driver first among the printer drivers in the boot disk directory.

1. Open the disk containing your printer driver in DeskTop.
2. Open **SELECT PRINTER** from the **GEOS** menu and choose the driver. For example, on `GEOS.D64` you can choose `MPS-803 SD`, `MPS-803 DD` or `MPS-801`.
3. With Hannes, you can now replace that disk with your document disk. Without Hannes, keep the driver available on disk for printing.

I adapted the GEOS 128 approach for the Plus/4. GEOS keeps one driver and its file header in [2 KiB of Hannes memory](docs/hannes.md#printer-driver-cache). GeoWrite and GeoPaint can reload it after a disk change, even with **CACHE OFF**. Selecting another printer replaces the saved copy. If the new driver fails to load, GEOS falls back to disk.

I also fixed the blank disk name on D81. DeskTop and SELECT PRINTER now ask GEOS for the current volume name through `GetPtrCurDkNm` on all three disk formats. [How printer selection works](docs/boot-disks.md#printer-selection)

### Input drivers

Press **I** in setup to choose a pointer. On the 32 KiB cartridge, **JOYSTICK 1+2** and **KEYBOARD** are built in. The other five drivers load from the boot disk. Magic64 and Magic128 include all seven in ROM.

To switch while GEOS is running, open a disk containing the driver and choose **geos → Eingabe wählen** in DeskTop. This menu always reads the driver from disk, even on Magic Cart. All three release disks include all seven files.

| Setup choice | What to connect | How to use it |
|---|---|---|
| **JOYSTICK 1+2** | Digital joystick in Plus/4 port **1 or 2** | The default. Both ports control the same pointer. Hold fire while moving to drag. |
| **KEYBOARD** | Built-in keyboard | Hold **Ctrl** and press the cursor keys. Combine two directions for diagonals. Hold a direction to accelerate. **Ctrl + Space** clicks. To drag, keep both down while moving and release Space first. |
| **1351 MOUSE** | Commodore 1351 in proportional mode on the SID cartridge | Move the mouse to move the pointer. Click or drag with the left button. |
| **KOALAPAD** | KoalaPad on the SID cartridge | Touch a point on the pad to jump to the corresponding screen position. Lift the stylus to leave the pointer there. Use the first button to click. |
| **PC JOY** | Passive analog PC gameport joystick through the [adapter below](#pc-joy-wiring-and-calibration) | Push gently for fine positioning or farther for speed. Center the stick to stop. **FIRE 1** clicks. |
| **AMIGA MOUSE** | Amiga mouse or adapter in Amiga mode on a [compatible audio card](#what-does-nst-mean) | Plug it into the card’s nine-pin port. Use the left button to click or drag. No ACIA is needed. |
| **SERIAL MOUSE** | Microsoft-compatible serial mouse via a [user-port RS-232 level converter](https://plus4world.com/dl/forum/20161227_Plus4_RS232mouse_documentation_V2.pdf) and 6551 ACIA | Use Microsoft mode at 1200 baud, 7N1. The left button clicks and drags. No SID is needed. |

The **SID** drivers need a cartridge with a nine-pin port wired for both analog axes and buttons. Setup checks for a SID at `$FD40` and an ACIA at `$FD00`. It cannot tell which device is plugged in.

#### What does NST mean?

**AMIGA MOUSE (NST)** refers to the mouse interface on a Plus/4 sound card. NST stands for [New System Technology](https://plus4world.com/groups/NST/1), the group behind the name. BSZ designed both [NST’s Audio Extension V2.0 (NAE)](https://plus4world.com/hardware/NSTs_Audio_Extension_V2_0) and its successor, [C264’s Audio Extension (CAE)](https://plus4world.com/hardware/C264s_Audio_Extension). Both links show the hardware on Plus/4 World.

The two mice use the same socket on these cards. Choose **1351 MOUSE** for a proportional Commodore 1351. Choose **AMIGA MOUSE** for an Amiga mouse or a USB adapter set to Amiga mode. The card counts Amiga mouse movement in hardware. A SID card with only paddle inputs lacks those counters. The [default card settings](docs/input.md#amiga-and-serial-mouse-drivers) support movement and left clicks.

For examples of mice and adapters, see [Mouse Extension](https://plus4world.com/software/Mouse_Extension) and the [Plus/4 World discussion](https://plus4world.com/forum/49321). GEOS includes its own drivers. You can skip installing Mouse Extension.

### PC Joy wiring and calibration

Use a passive two-axis PC joystick and the **SID cartridge’s paddle port**. The Plus/4’s own joystick sockets lack POTX and POTY. I used the joystick A connections from my [C64/128 adapter](docs/input.md#pc-joystick-adapter). I verified the Plus/4 driver in emulation. The physical adapter still needs a Plus/4 test.

| Signal | PC gameport (DA-15) | SID port (DE-9) |
|---|---|---|
| X, left/right | 3 | 9 · POTX |
| Y, up/down | 6 | 5 · POTY |
| FIRE 1, click and calibrate | 2 | 3 · LEFT |
| FIRE 2, calibrate only | 7 | 4 · RIGHT |
| +5 V for both axes | 1 | 7 · +5 V |
| Button ground | 4 | 8 · GND |

Use the pin numbers moulded into the connectors. The solder side is a mirror image of the mating face. **Leave DE-9 pin 6 (FIRE) and all other unused pins open.**

1. Select **PC JOY** with **I** and press **K**. The live POTX and POTY readings let you check both axes.
2. Let the stick rest at **center**, then confirm **full left**, **full right**, **full up** and **full down** in order. Press either fire button at each position, including center. Release it between prompts. **Space** cancels calibration.
3. Back in setup, keep **PC JOY** selected and press **Return** to boot. GEOS saves the calibration inside the `PC JOY` driver on the selected writable boot disk.

On Magic Cart, a fresh start without a usable `PC JOY` file assumes center (128, 128) and full travel (0–255). You can still calibrate for the current session. To [save those settings](docs/input.md#pc-joystick-calibration-on-the-boot-disk), copy the driver to the boot disk and calibrate again.

## Troubleshooting

| Symptom | What to check |
|---|---|
| BASIC appears after reset | This is normal. Look for the GEOS function key announcement. If missing, check the ROM slot and that both halves of the 32 KiB image are mapped. |
| DeskTop appears after reset | GEOS can return to DeskTop after a soft reset. Choose **Options → BASIC** to exit. |
| TCBM2SD or Pi1551 is detected but the disk cannot be opened | Check that a D64, D71 or D81 is mounted on the selected device. GEOS treats an empty browser as a drive without a disk. |
| A drive is missing | Enable true drive emulation in VICE. For JiffyDOS, check the [tested drive ROMs](docs/drivers.md#jiffydos-drive-roms). Check the [drive and image combinations](docs/release.md#drives-and-desktop). A responding TCBM port takes priority over IEC at the same number. |
| VICE exits when enabling Hannes | I reproduced this in console mode with xplus4 3.8 SVN r44935. Use the [project launcher](#vice-drive-profiles) for Hannes or try the 64 KiB setup. |
| No drive slot for RAM drive | With all four drives occupied, use Hannes for caching. The RAM disk needs a free B, C or D. |
| The mouse does not move | Press **I** in setup to select the matching driver. In DeskTop, press **Commodore + I**, use the cursor keys to select the driver and press **Return** to confirm. |
| My printer driver is missing from the list | SELECT PRINTER lists up to 12 drivers. On D81, copy the supplied SELECT PRINTER and your preferred drivers to a work disk, then open that disk and select again. |
| An application asks for DeskTop | Insert the matching disk on any active drive. Use the patched DeskTop only. |
| YAPE closes when GEOS starts with the 1351 | In **Settings → Input setup** (**Alt+I**), leave **Enable SID-card mouse grab** off during boot. Select **1351 MOUSE** in GEOS. Once the DeskTop icons appear, enable the checkbox, click **OK** and middle-click to capture the mouse. [YAPE test details](docs/input.md#yape-and-the-1351) |
| YAPE shows old files after a D81 swap | Disable the cache before using cloned images. In YAPE 1.3.0 I read stale data after replacing a D81 with an identical header. The same test passed in VICE 3.10. |
| A disk still spins with caching on | GEOS checks disk headers. TCBM2SD and RAM disks bypass the cache. Disable caching when switching between images with identical headers that can change undetected. |

Use copies of valuable disks. Avoid whole-disk copy, erase and format on D71 and D81. SD2IEC support is experimental and needs firmware with the GEOS fastloader. After pressing **Next** or **Previous** on TCBM2SD or SD2IEC, reopen the disk in DeskTop. Restart setup if the image format changes.

## Build from source

Choose one matching ROM and boot disk set. The English editions also need curl for the first build. Extract each edition into its own folder because the filenames inside the archives are identical.

| Desktop | Drive access | Local release build |
|---|---|---|
| [German Plus/4 DeskTop](docs/desktop.md) | Classic three icons with a fourth drive in rotation | `make release` |
| [English TopDesk](docs/topdesk.md) | Four drive icons and up to two directory windows | `make topdesk-release` |
| [English DeskTop 2.2](docs/desktop22.md) | Classic three icons, drive rotation and TED colors | `make desktop22-release` |

Install GNU Make, Python 3, ca65 and ld65 from cc65, Exomizer, c1541 with GEOS support and sha256sum. Only the standalone disk tool `c1541` from VICE is needed to build release files. Run the following from the repository root.

```sh
make pair
sha256sum -c build/pair.sha256
```

This builds `build/geos.bin`, `build/geos-6502plus4-256.bin`, `build/geos-6502plus4-512.bin` and `build/GEOS.D64`, `build/GEOS.D71` and `build/GEOS.D81` offline. Run `make magiccart` for both Magic Cart ROMs and verify with `sha256sum -c build/magic.sha256`. For Magic64 in xplus4 use the padded `build/magic64-vice.bin`.

Run `make release` to [package nine ROMs and three boot disks locally](docs/publishing.md) with ZIP checksums.

Keep working disks separate. Rebuilding replaces the generated boot images. The [source inventory](docs/sources.md) lists the included GEOS files and third-party material.

### VICE drive profiles

Run `make joystick` to build and launch the project's GTK3 xplus4 with a 1541 at #8. The first launch downloads and compiles [pinned sources](docs/sources.md#optional-emulators). On Linux or WSL2, install the listed build dependencies and use a graphical session. Press **F2**, then **Return**, select the matching input with **I**, then press **Return**.

| Command | Setup |
|---|---|
| `make mouse1351-hannes-256k` | 1351 mouse, 1541 and 256 KiB Hannes |
| `make pcjoy-mouse HANNES=1024` | [PC joystick controlled by a mouse](docs/input.md#pc-joy-without-a-physical-controller), 1 MiB Hannes |
| `make 1571-1551` or `make 1571-1541` | 1571 A and a 1551 or 1541 B |
| `make max` | 1551 A, 1541 B, 1571 C and 1581 D |
| `make magic` or `make magic MAGIC=64` | Magic128 or Magic64 with joystick |
| `make amiga-hannes HANNES=1024 DRIVES=max MAGIC=128` | Amiga mouse, four drives and Magic128 with 1 MiB Hannes |
| `make parobek` | GEOS C1 and Parobek VIA C2. Choose **1** in Parobek, then **F2** and **Return**. |

Launchers reuse writable disks. The single-drive defaults are `build/input.d64` and `build/pcjoy.d64`. Multi-drive profiles use files such as `build/max/10.D71`. To try updated disks, close VICE and move the old working copies somewhere safe before relaunching.

## Development and testing

Run `make release-test` locally for the CPU, VICE and Magic Cart suites. Run `make help` for common commands. The [Make target reference](docs/make.md) groups the full list by task. Start with `make check` for the reference build, `make stage-check` for CPU tests and `make stage-vice` for emulator integration. See the [ROM maps](docs/rom.md#memory-map-and-reservations) and [reset paths](docs/reset.md) when debugging.

Run `make printer-test` to check automatic selection, the volume name and driver reloading in VICE. I verified that `GetFile` restores the driver and header after removing D64, D71 and D81 images. I also checked disk loading without Hannes. I have yet to test a physical printer.

## How four drives fit in 64 KiB

The cartridge stores the disk drivers as shared parts. GEOS keeps four drive profiles and rebuilds just one 1746-byte driver in RAM when you switch drives. For example, the 1581 shares 625 identical bytes with the 1571 and reuses two more pages with small corrections. The drive itself already has its turbo program from startup.

[Four drives, one active disk driver](docs/architecture.md) compares this design with GEOS 64 and its REU, maps the parts in each ROM and follows a switch from a 1541 on B to a 1581 on D.

## Source layout

| Directory | Contents |
|---|---|
| [boot](src/boot/) | Cartridge layout, BASIC entry, detection, setup, warm start, boot summary and printer transfers |
| [kernel](src/kernel/) | GEOS kernel patches including EnterDeskTop, SetDevice and the GetFile printer hook |
| [desktop](src/desktop/) | DESK TOP and SELECT PRINTER patches |
| [drivers](src/drivers/) | 1551, TCBM2SD and IEC overlays, drive-side servers and native filesystem code |
| [hannes](src/hannes/) | Expansion probe, bank transfers, RAM disks, cache and accessory storage |
| [input](src/input/) | Input driver loader, SID, NST, ACIA, PC joystick calibration and profile I/O |
| [include](src/include/) | Shared GEOS definitions and device constants |
| [tests](src/tests/) | Machine-code test fixtures. Host tests live in [tools](tools/). |

## Digital archaeology

[The disk inside DeskTop](docs/archaeology.md) follows the hidden copy of TDISK 1551, the three drive icons and the conflict between disk allocation maps and TED colors. [The missing mouse driver](docs/input.md) traces the original input selector. [Inside Configure R](docs/configure-vlir.md) shows where the C64 version stored its GeoRAM code and RAM disk drivers.
