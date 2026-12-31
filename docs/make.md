# Make targets

[First boot](../README.md#first-boot) · [Requirements](sources.md) · [Makefile](../Makefile)

Run `make` followed by a target from the repository root. Plain `make` runs `check`. The `help` target prints a short list of commands. For a first build use `make pair`. Keep Python assertions enabled for tests.

## Build images

| Target | Result |
|---|---|
| `desktop22-ref` | Rebuild and compare all six original English DeskTop 64 v2.2 records. |
| `desktop22` / `desktop22-roms` / `desktop22-release` | Build [classic English DeskTop](desktop22.md) with 32 KiB ROMs and disks, add Magic ROMs or package all four ZIPs. |
| `desktop22-test` | Run classic DeskTop in PAL xplus4. Set `DESKTOP22_CASES` to select cases and `MAGIC=64` or `128` to select a cartridge. |
| `topdesk` / `topdesk-roms` / `topdesk-release` / `topdesk-test` | Build or test the [English two-window desktop](topdesk.md). |
| `dtopdesk` | Download the pinned [DTopDesk64](area6510.md) images once and rebuild all 13 English records for comparison. Separate from the release. |
| `dtopdesk-preview` | Add the [read-only preview](area6510.md#read-only-plus4-preview) to a separate `build/dtopdesk/preview.D81`. |
| `dtopdesk-test` | Run the mixed A–D click and exit test in VICE and save screenshots. |
| `release` | [Four ZIPs and SHA256SUMS](publishing.md) in `build/release/assets/`. Runs locally without GitHub access. |
| `pair` | All three 32 KiB ROMs, [D64/D71/D81 boot disks and file reports](boot-disks.md), seven input CVTs and `build/pair.sha256` |
| `cart` | Standard 32 KiB ROM in `build/geos.bin` and [linker maps](rom.md#memory-map-and-reservations) |
| `cart-6502plus4` | Standard ROM plus [geos-6502plus4-256.bin](hannes.md#6502plus4-rom) with a 256 KiB limit |
| `magic64` | Four-bank Magic Cart image and a padded copy for VICE |
| `magic128` | Eight-bank Magic Cart image with DeskTop in ROM |
| `magiccart` | Both Magic Cart sizes for all three memory mappings and `build/magic.sha256`. Use `make magiccart pair` to include disks. |
| `desktop-rebuild` | Reassemble the original DeskTop CVT and compare it byte for byte |
| `tdisk` | Extract and verify 500 bytes of 1551 drive code |
| `tcbm-drivers` | Assemble and verify the TCBM overlays, shared code and port operands. Also available as `make check`. |
| `iec-driver` | Assemble the 1541 overlay and drive code |
| `native-drivers` | Assemble 1571 and 1581 overlays and drive code, checking their shared region |
| `ram-driver` | Assemble the RAM1541 overlay and native RAM disk transport |

## Launch xplus4

These targets start the [patched GTK3 emulator](input.md#launching-input-drivers) with writable disk copies. Press **F2**, then **Return** in BASIC, **I** to select the matching driver and **Return** to boot. The launcher configures the emulator. GEOS remembers its own input selection separately.

| Default 64 KiB | 256 KiB Hannes | Input |
|---|---|---|
| `joystick` | `joystick-hannes-256k` | Numeric keypad on port 2, **0** fires |
| `mouse1351` | `mouse1351-hannes-256k` | Captured mouse on the SID cartridge |
| `amiga` | `amiga-hannes-256k` | Amiga mouse with NST counters |
| `serial` | `serial-hannes-256k` | Microsoft mouse on the ACIA |
| `koalapad` | `koalapad-hannes-256k` | Mouse as a tablet |
| `pcjoy-mouse` | `pcjoy-mouse-hannes-256k` | [Mouse as an analog stick](input.md#pc-joy-without-a-physical-controller), capture off |
| `pcjoy` | `pcjoy-hannes-256k` | First analog controller on SID port 11 |

Each 256 KiB target also works with the shorter `-hannes` suffix. An explicit `HANNES=0`, `HANNES=256` or `HANNES=1024` overrides the suffix. For example, `make amiga-hannes HANNES=1024 DRIVES=max MAGIC=128` uses 1 MiB.

| Shortcut with joystick | Option for any input launcher | Configuration |
|---|---|---|
| `1571-1551` | `DRIVES=1571-1551` | D71 on A, TCBM D64 on B |
| `1571-1541` | `DRIVES=1571-1541` | D71 on A, IEC D64 on B |
| `max` | `DRIVES=max` | 1551, 1541, 1571 and 1581 on A–D |
| `magic` | `MAGIC=128` or `MAGIC=1` | Magic128. Use `make magic MAGIC=64` or add `MAGIC=64` for Magic64. |
| `parobek` | `PAROBEK=1` | [GEOS C1 and Parobek VIA C2](rom.md#geos-c1-with-parobek-via-c2). Press **1** before **F2**. |

Magic Cart and the Parobek dual-ROM image both use C1. Choose one. Without a drive profile the launcher supplies a 1541 at #8. See [working disk locations](../README.md#vice-drive-profiles).

## Emulator builds

The first run downloads [pinned sources](sources.md#optional-emulators) as needed. Set `VICE_JOBS` to change the default of six build jobs.

| Target | Result |
|---|---|
| `fetch` | Cache verified downloads under `build/downloads/` for offline builds |
| `xplus4` | Build GTK3 xplus4 with the project's Plus/4 base patch |
| `input-vice` | Relink xplus4 with the [input patches](../vice/) |
| `ted-vice` | Build a diagnostic variant for TED attribute reads |
| `vice-build` | Build the Pi1551 browser backend |
| `dual-build` | Link two independent browser instances |
| `mixed-build` | Link browser and emulated 1551 backends |

## Test suites

Run `make release-test` locally to run `stage-check` and `stage-vice` together, then `magic-test` in a separate Make invocation. The suites run serially because they share working files. The first run can download and build the [patched emulator](sources.md). GitHub Actions builds the files and prepares a [release draft](publishing.md) on date tags.

`make stage-check stage-vice` shares a single build of the ROM and disks. The two tables below list the dependencies of each suite. Run individual targets while debugging. Tests use disposable images.

### stage-check

| Target | Coverage |
|---|---|
| `check` | Reference driver and boot bytes, SHA-256 and GEOS vectors. Also runs before `smoke`. |
| `smoke` | ReadFile, write, verify, transfer errors and 1551 retry in py65 |
| `desktop-test` | DeskTop swaps, reset, EnterDeskTop and [BAM conflicts](bam.md) |
| `bam-test` | Every D71 and D81 bitmap position and injected paging failures |
| `probe-test` | TCBM identification, 1551 upload and browser startup without media commands |
| `setup-test` | Keyboard input, countdown, menu choices and input driver installation |
| `device-test` | SetDevice, cartridge banking, IRQ and stack preservation |
| `hannes-diagnostic` | Build [geos256.bin](hannes.md#cold-boot-diagnostic) with a 256 KiB limit and boot progress colors |
| `hannes-stress` | Build the [standalone RAM1541 transfer test](hannes.md#ram1541-transfer-stress-test). Overwrites home RAM and the RAM disk |
| `hannes-stress-test` | Exercise the transfer matrix with simulated aliases and latch delays in py65 |
| `cart-6502plus4-512` | Build [512 KiB 6502plus4 ROM](hannes.md#6502plus4-512-kib-rom) with selectors $70–$77 |
| `test-6502plus4-512` | Check detection, formatting, RAM disk sector addresses, cache allocation and accessory transfers in py65 |
| `stress512` | Build [STRESS512.D64 and STRESS512.PRG](hannes.md#stress512). Overwrites home and expansion RAM |
| `hack37` | Build [HACK37.D64 and HACK37.PRG](hannes.md#hack37-bank-test) to distinguish independent banks, aliases and read errors. Overwrites RAM |
| `hack37-test` | Run the linked diagnostic on six synthetic memory configurations in py65 |
| `hannes-delay` | [Standalone 6502plus4 bank timing diagnostic](hannes.md#6502plus4-switching-delay), PRG and D64. Overwrites expansion RAM |
| `hannes-delay-test` | Run the linked timing diagnostic against simulated bank delays in py65 |
| `hannes-test` | Bank aliases, RAM disk addresses and shared LRU cache |

### stage-vice

| Target | Coverage |
|---|---|
| `phoenix-test` | BASIC key announcements and reset in C0, C1 and C2 |
| `both-test` | Two 1551s, TDISK uploads and A → B → A reads |
| `iec-test` | Single 1541 on A, C or D, including NTSC on C |
| `native-sector-test` | 1571 and 1581 sector transfers and media replacement |
| `native-file-test` | Native boot volumes, file operations and allocation across BAM boundaries |
| `slots-test` | Boot D, swap drives and verify distinct sectors on four drives |
| `swap-test` | Keyboard and drag swaps, physical IEC numbers and fixed TCBM port |
| `shadow-test` | [Cache](hannes.md#shared-shadow), app returns, media changes, writes and accessory storage. Includes `max-cache-test`. |
| `max-cache-test` | GeoWrite and DeskTop after two B/C swaps |
| `ramdisk-test` | RAM1541, RAM1571 and RAM1581 readback and switching |
| `file-test` | File round trips on 1541, 1551 and RAM disks |
| `warm-test` | Soft reset, preferences, kernel reuse and exit to BASIC |
| `input-disk-test` | Boot, visible DeskTop directory names and manual driver changes on D71 and D81 |

## Additional tests and diagnostics

These targets run separately from the two suites.

For `make jiffy-test`, supply [JiffyDOS drive ROMs](drivers.md#jiffydos-drive-roms) named `1541.bin`, `1571.bin` and `1581.bin` in `build/jiffy/` or set `JIFFYDOS_DIR` to their directory.

| Target | Coverage |
|---|---|
| `jiffy-test` | Check drive detection, turbo upload and application round trips in C0, C1 and C2 |
| `magic-test` | [Both Magic Cart sizes](rom.md#magic-cart-tests), including Magic128 with a blank D64 |
| `magic-pc-test` | PC JOY calibration on both cartridges with and without a driver file |
| `magic-tcbm-test` | Magic128 with Pi1551 browser and 1551 in both orders |
| `parobek-test` | Dual-ROM announcements, keys and F2 boot |
| `sd2iec-test` | [AVR firmware simulation](drivers.md#reproducing-the-sd2iec-test) and xplus4. Accepts `MAGIC=64` or `MAGIC=128`. |
| `cart-test` | ROM startup, decompressed bytes, DeskTop and switching via Pi1551 browser |
| `boot-unit-test` | BASIC LOAD and SYS for devices #8–11 |
| `boot-b-test` | Boot and reload with only TCBM B, via both protocols |
| `vice` | One-block ReadFile through Pi1551 browser U0 |
| `tcbm-image-test` | Pi1551 U0 boot, visible icons, directory and last-sector I/O on D71 with RAM1541 and on D81. Requires Pillow |
| `browser-test` | Pi1551 browser on each port with no image, then a D64 mount, write and readback |
| `dual-test` | Two Pi1551 browser instances |
| `upload-test` | All 500 TDISK bytes in 1551 RAM before M-E |
| `native-test` | Browser A and VICE 1551 B |
| `reverse-test` | VICE 1551 A and browser B |
| `mixed-test` | Pi1551 browser A and Pi1551 emulating a 1551 on B |
| `renumber-test` | [1551 device number limits](devices.md#physical-renumbering) with TDISK and DOS ROM 318008-01 |
| `tcbm-reset-test` | [Standalone TCBM2SD disk reset](reset.md#standalone-geos-on-tcbm2sd) without the cartridge |
| `ram-copy-diagnostic` | Build a separate [RAMTEST.D81](desktop.md#d81-to-ram1541-on-6502plus4) with copy progress markers in the disk-full dialog |
| `ram-copy-test` | Cold boot D71 and D81 with KEYBOARD on Pi1551 A with Parobek in C2, drag DESK TOP and KOALAPAD to RAM1541 B and check both entries |
| `icon-copy-test` | Drag DeskTop onto 1551, 1571 and 1581 volumes and copy GeoWrite from a 1551 to a 1571 |
| `input-cart-test` | Inject host events and read SID cartridge registers |
| `mouse-test` | Amiga and serial mouse motion and clicks in DeskTop |
| `pc-input-test` | SID input, calibration, persistence and read-only fallback |
| `ted-test` | [TED attribute fetches](hannes.md#isolating-ted-fetches-in-vice) in two emulator builds |
| `yape-probe` | Run `ted-test` and build three PRGs for [manual tests in YAPE](hannes.md#yape-130-cross-check) |

## Historical comparisons

| Target | Result |
|---|---|
| `archaeology` | Trace DeskTop metadata, embedded TDISK, formatter and joystick |
| `carousel-test` | Compare the release DeskTop with my 1997 DeskTop128 patch using ACME and py65 |
| `pcjoy-test` | Exercise my C64 and C128 calibrators with synthetic POT readings |
| `configure` | Extract nine GEOSCONF64 documents and the directory from the included D81 |
| `vlir` | Inspect [Configure R records](configure-vlir.md) and measure compression |
| `geo-test` | Run the original GeoRAM routines in py65 |
