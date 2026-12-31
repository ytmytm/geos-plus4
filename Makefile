.PHONY: check tcbm-drivers
check: tcbm-drivers

# Assemble and verify both TCBM overlays, the shared tail and port 9 operands.
tcbm-drivers:
	python3 tools/check.py

.PHONY: smoke configure
smoke: check
	python3 tools/smoke.py

configure:
	python3 tools/configure.py

AREA6510_URL = https://api.bitbucket.org/2.0/repositories/mkgit64/area6510/src/78b66474f9f1868792319468103cfbd3af46e859/releases
DTOPDESK_URL = $(AREA6510_URL)/geos-dtopdesk64

build/desktop22-ref/source.d81: image = src/v2.x/desktop64-src.d81
build/desktop22-ref/release.d64: image = d64/dt64en-2.2.d64
build/desktop22-ref/source.d81 build/desktop22-ref/release.d64:
	mkdir -p $(@D)
	curl -fsSL --retry 2 -o $@.tmp "$(AREA6510_URL)/geos-desktop64v2/$(image)"
	mv $@.tmp $@

.PHONY: desktop22-ref
desktop22-ref: build/desktop22-ref/source.d81 build/desktop22-ref/release.d64
	python3 tools/desktop22-source.py
	python3 tools/dtopdesk-build.py --desktop22

build/dtopdesk/source.d81: image = src/src-dtopdesk64/dtopdesk64-src.d81
build/dtopdesk/release.d64: image = d64/dtd64-1.08a.d64
build/dtopdesk/source.d81 build/dtopdesk/release.d64:
	mkdir -p $(@D)
	curl -fsSL --retry 2 -o $@.tmp "$(DTOPDESK_URL)/$(image)"
	mv $@.tmp $@

.PHONY: dtopdesk
dtopdesk: build/dtopdesk/source.d81 build/dtopdesk/release.d64
	python3 tools/dtopdesk.py $^
	python3 tools/dtopdesk-build.py

DT_CA65 = build/dtopdesk/ca65
.PHONY: dtopdesk-preview dtopdesk-test
dtopdesk-preview: pair dtopdesk
	ca65 -I $(DT_CA65) --bin-include-dir $(DT_CA65) src/desktop/dtopdesk.s -o $(DT_CA65)/preview.o
	ld65 -C $(DT_CA65)/link.cfg -S 0x400 $(DT_CA65)/preview.o -o $(DT_CA65)/preview.bin \
		-m $(DT_CA65)/preview.map -Ln $(DT_CA65)/preview.lbl
	python3 tools/dtopdesk-preview.py

# Separate build tree so a variant can never replace the regular release disks.
.PHONY: topdesk topdesk-roms topdesk-release
topdesk: variant_targets = pair
topdesk-roms: variant_targets = pair magiccart
topdesk-release: variant_targets = release
topdesk topdesk-roms topdesk-release: dtopdesk
	mkdir -p build/topdesk/build
	cp -R src build/topdesk/
	ln -sfn ../../reference build/topdesk/reference
	ln -sfn ../../tools build/topdesk/tools
	$(MAKE) -C build/topdesk -f ../../Makefile TOPDESK=1 $(variant_targets)

# Use separate build trees for the two English desktops.
.PHONY: desktop22 desktop22-roms desktop22-release
desktop22: variant_targets = pair
desktop22-roms: variant_targets = pair magiccart
desktop22-release: variant_targets = release
desktop22 desktop22-roms desktop22-release: desktop22-ref
	mkdir -p build/desktop22/build
	cp -R src build/desktop22/
	ln -sfn ../../reference build/desktop22/reference
	ln -sfn ../../tools build/desktop22/tools
	$(MAKE) -C build/desktop22 -f ../../Makefile DESKTOP22=1 $(variant_targets)

ENGLISH = $(or $(TOPDESK),$(DESKTOP22))
ifeq ($(ENGLISH),1)
DESKTOP_FLAGS = -D TOPDESK $(if $(DESKTOP22),-D DESKTOP22)
DT_CA65 = ../dtopdesk/ca65
.PHONY: topdesk-file
topdesk-file:
	python3 tools/topdesk.py $(if $(DESKTOP22),--desktop22)
endif

.PHONY: tdisk
tdisk:
	python3 tools/tdisk.py

# The GTK sources include the local Plus/4 and drive patches. Keep the
# source and object directories adjacent for the VICE relink scripts.
VICE_BUILD = build/emulation/gtk3
VICE_DATA = build/emulation/vice/data
XPLUS4 = $(VICE_BUILD)/src/xplus4
VICE_JOBS ?= 6

# file(1) treats MAGIC as a database path when VICE generates infocontrib.h.
# Keep the cart choice in this Makefile and out of VICE's recursive makes.
ifneq ($(filter 1 64 128,$(MAGIC)),)
unexport MAGIC
$(XPLUS4) input-vice ted-vice: MAKEOVERRIDES := $(filter-out MAGIC=%,$(MAKEOVERRIDES))
endif

build/emulation/.vice: tools/fetch.py vice/base/plus4.patch
	python3 tools/fetch.py vice
	mkdir -p build/emulation/vice
	tar -xf build/downloads/vice.tar.gz -C build/emulation/vice --strip-components=2 --wildcards '*/vice/*'
	# These two files are created by the patch and absent from the archive.
	rm -f build/emulation/vice/src/plus4/plus4burstcart.c build/emulation/vice/src/plus4/plus4burstcart.h
	patch -d build/emulation/vice --batch --fuzz=0 -p2 < vice/base/plus4.patch
	touch $@

$(VICE_BUILD)/Makefile: build/emulation/.vice tools/autom4te.sh
	cd build/emulation/vice && AUTOM4TE="$(abspath tools/autom4te.sh)" sh autogen.sh
	mkdir -p $(VICE_BUILD)
	cd $(VICE_BUILD) && ../vice/configure --enable-gtk3ui --disable-html-docs \
		--without-alsa --without-pulse --without-resid --without-residfp \
		--without-libcurl --without-libusb CFLAGS=-O2

# xplus4-program misses linenoise-ng and can build rtc twice in parallel.
$(XPLUS4): $(VICE_BUILD)/Makefile
	$(MAKE) -C $(VICE_BUILD)/src/lib/linenoise-ng -j$(VICE_JOBS)
	$(MAKE) -C $(VICE_BUILD)/src/core -j$(VICE_JOBS)
	$(MAKE) -C $(VICE_BUILD)/src -j$(VICE_JOBS) xplus4-program

.PHONY: xplus4 fetch
fetch:
	python3 tools/fetch.py

.PHONY: topdesk-test
TOPDESK_CASES ?= windows mouse retry apps devices accessory selector copy validate64 validate71 validate81 format64 format71 format81
topdesk-test: topdesk-roms $(XPLUS4)
	cd build/topdesk && for test in $(TOPDESK_CASES); do \
		GEOS_TEST_MAGIC="$(MAGIC)" python3 tools/topdesk-test.py "$(abspath $(XPLUS4))" "$(abspath $(VICE_DATA))" "$$test" || exit 1; \
	done

.PHONY: desktop22-test
DESKTOP22_CASES ?= colors64 colors71 colors81 geos about clock devices bootD ram selector mouse accessory apps file-name undelete erase copy duplicate validate64 validate71 validate81 format64 format71 format81 rename64 rename71 rename81
desktop22-test: desktop22-roms $(XPLUS4)
	cd build/desktop22 && for test in $(DESKTOP22_CASES); do \
		GEOS_TEST_MAGIC="$(MAGIC)" python3 tools/topdesk-test.py "$(abspath $(XPLUS4))" "$(abspath $(VICE_DATA))" "$$test" --desktop22 || exit 1; \
	done

dtopdesk-test: dtopdesk-preview $(XPLUS4)
	python3 tools/dtopdesk-test.py "$(XPLUS4)" "$(VICE_DATA)"

xplus4: $(XPLUS4)
renumber-test: build/emulation/.vice
input-vice ted-vice boot-unit-test both-test iec-test max-cache-test shadow-test \
swap-test slots-test input-disk-test printer-test warm-test ramdisk-test file-test boot-b-test \
phoenix-test native-sector-test native-file-test icon-copy-test sd2iec-test: $(XPLUS4)

PI1551 = build/emulation/pi1551
$(PI1551)/.ready: tools/fetch.py
	python3 tools/fetch.py pi1551
	mkdir -p $(PI1551)
	tar -xf build/downloads/pi1551.tar.gz -C $(PI1551) --strip-components=1
	touch $@

.PHONY: vice-build vice
vice-build: $(PI1551)/build/vice-browser/xplus4
$(PI1551)/build/vice-browser/xplus4: $(XPLUS4) $(PI1551)/.ready
	python3 $(PI1551)/tools/build_browser_vice_test.py --vice-build "$(VICE_BUILD)"

vice: check vice-build
	python3 -B tools/vice.py $(PI1551)/build/vice-browser/xplus4

cart-test tcbm-reset-test boot-b-test upload-test native-test reverse-test: vice-build
dual-test: dual-build
mixed-test: mixed-build

.PHONY: cart
GEOS_BIN = reference/plus4
# Kernel and booter for the disk DeskTop or Magic128's built-in DeskTop.
define build_kernel
	ca65 $(DESKTOP_FLAGS) $(2) --bin-include-dir "$(GEOS_BIN)" src/kernel/kernel.s -o $(1)/desktop.o
	ld65 -C src/kernel/kernel.cfg $(1)/desktop.o -o $(1)/high.prg -m $(1)/desktop.map -Ln $(1)/desktop.lbl
	ca65 $(DESKTOP_FLAGS) $(2) src/boot/cart-boot.s -o $(1)/cart-boot.o
	ld65 -C src/boot/cart-boot.cfg $(1)/cart-boot.o -o $(1)/cart-boot.bin -m $(1)/cart-boot.map
	$(if $(ENGLISH),python3 tools/topdesk-buttons.py $(1)/high.prg)
	python3 tools/kernel-image.py $(1)
	exomizer sfx 0x0700 -t4 -Di_load_addr=8193 -n -q -o $(1)/resident-sfx.prg $(1)/resident.prg
endef

# Link the startup payload at its execution addresses before compressing it.
define build_rom
	ca65 $(DESKTOP_FLAGS) $(2) --bin-include-dir $(1) $(if $(7),--bin-include-dir $(7)) --bin-include-dir build --bin-include-dir "$(GEOS_BIN)" -D PRELINK src/boot/cart.s -o $(1)/prelink.o
	ld65 -C src/boot/$(3).cfg $(1)/prelink.o -o $(1)/prelink.bin
	exomizer sfx 0x1360 -t4 -n -q -s "lda #0 sta 65286" -o $(1)/system.prg \
		$(4)/cart-boot.bin $(4)/cart-boot.bin.auto.prg "$(GEOS_BIN)/geoskernal.8c00-8fff.prg" \
		build/common.prg $(1)/prelink.bin.boot.prg
	ca65 $(DESKTOP_FLAGS) $(2) --bin-include-dir $(1) $(if $(7),--bin-include-dir $(7)) --bin-include-dir build --bin-include-dir "$(GEOS_BIN)" src/boot/cart.s -o $(5).o
	ld65 -C src/boot/$(3).cfg $(5).o -o $(6) -m $(5).map -Ln $(5).lbl
	cmp $(1)/prelink.bin.boot.prg $(6).boot.prg
endef

cart: iec-driver native-drivers ram-driver tdisk
	printf "%s  %s\n" bdd4991b749aa12f33ded6ad183df916b3487f3973abcf3b857230dd41934195 "$(GEOS_BIN)/geoskernal.bf40-fcff.prg" | sha256sum -c -
	$(call build_kernel,build)
	python3 tools/input-files.py compile
	$(call build_rom,build,,cart,build,build/cart,build/geos.bin)

.PHONY: magiccart magic64 magic128
magic64: cart
	mkdir -p build/compact
	$(call build_rom,build/compact,-D MAGIC,magic,build,build/magic,build/magic.raw)
	python3 tools/magic.py 64

magic128: cart $(if $(ENGLISH),topdesk-file,desktop-rebuild)
	mkdir -p build/embedded
ifneq ($(ENGLISH),1)
	ca65 -D SPARSE -D EMBEDDED --bin-include-dir build src/desktop/desktop-record0.s -o build/embedded/record0.o
	ld65 -C src/desktop/desktop-record0.cfg build/embedded/record0.o -o build/embedded/desktop.cvt -m build/embedded/record0.map
	python3 tools/magic.py records
endif
	$(call build_kernel,build/embedded,-D EMBEDDED)
	$(call build_rom,build/embedded,-D MAGIC -D EMBEDDED,magic,build/embedded,build/embedded/magic,build/embedded/magic.raw)
	python3 tools/magic.py 128

# Keep each board's RAM overlays and kernel ahead of the stock build in ca65's search path.
define magic_board
	mkdir -p $(1)/compact $(1)/embedded
	$(call build_rom,$(1)/compact,-D MAGIC $(2),magic,$(1),$(1)/magic,$(1)/magic.raw,$(1))
	python3 tools/magic.py 64 $(1) $(3)
	$(call build_kernel,$(1)/embedded,-D EMBEDDED $(2))
	$(call build_rom,$(1)/embedded,-D MAGIC -D EMBEDDED $(2),magic,$(1)/embedded,$(1)/embedded/magic,$(1)/embedded/magic.raw,$(1))
	python3 tools/magic.py 128 $(1) $(3)
endef

magiccart: magic64 magic128 cart-6502plus4 cart-6502plus4-512
	$(call magic_board,build/p6,-D HANNES_P6,256)
	$(call magic_board,build/p70,-D HANNES_70,512)
	sha256sum $(foreach size,64 128,build/magic$(size).bin build/magic$(size)-6502plus4-256.bin build/magic$(size)-6502plus4-512.bin) > build/magic.sha256

.PHONY: release
release: pair magiccart
	sha256sum -c build/pair.sha256
	sha256sum -c build/magic.sha256
	python3 tools/release.py $(if $(DESKTOP22),--desktop22,$(if $(TOPDESK),--topdesk))
	cd build/release/assets && sha256sum -c SHA256SUMS

.PHONY: cart-test vlir desktop-test desktop-rebuild
desktop-rebuild:
	mkdir -p build
	rm -f build/desktop.cvt
	c1541 "$(GEOS_BIN)/geos_3_53-clean.d64" -geosread "DESK TOP" build/desktop.cvt
	ca65 -g --bin-include-dir build src/desktop/desktop-record0.s -o build/desktop-record0.o
	ld65 -C src/desktop/desktop-record0.cfg build/desktop-record0.o -o build/desktop-rebuilt.cvt -m build/desktop-record0.map -Ln build/desktop-record0.lbl
	cmp build/desktop.cvt build/desktop-rebuilt.cvt

desktop-test: pair
	python3 tools/desktop-test.py

.PHONY: pair
pair: cart-6502plus4 cart-6502plus4-512 $(if $(ENGLISH),topdesk-file,build/desktop-sparse.cvt)
	mkdir -p build/fixtures
ifneq ($(ENGLISH),1)
	python3 tools/bootdisk.py "$(GEOS_BIN)/geos_3_53-clean.d64"
endif
	python3 tools/native-disks.py
	python3 tools/input-files.py build/GEOS.D64 build/GEOS.D71 build/GEOS.D81 $(if $(ENGLISH),,build/fixtures/GEOS.D64)
	sha256sum -c reference/plus4/4disks/SHA256SUMS
	python3 tools/disk-library.py
	sha256sum build/geos.bin build/geos-6502plus4-256.bin build/geos-6502plus4-512.bin build/GEOS.D64 build/GEOS.D71 build/GEOS.D81 > build/pair.sha256

cart-test: pair
	python3 tools/cart-test.py

build/desktop-sparse.cvt: desktop-rebuild
	ca65 -D SPARSE --bin-include-dir build src/desktop/desktop-record0.s -o build/desktop-sparse.o
	ld65 -C src/desktop/desktop-record0.cfg build/desktop-sparse.o -o build/desktop-sparse.cvt -m build/desktop-sparse.map

vlir: cart
	python3 tools/vlir.py

.PHONY: geo-test
geo-test: vlir
	python3 tools/geo-test.py

.PHONY: carousel-test
carousel-test: build/desktop-sparse.cvt
	mkdir -p build/carousel
	cd build/carousel && acme -I ../../reference/tests/carousel ../../reference/tests/carousel/desktoppatch.tas
	python3 tools/carousel-test.py

.PHONY: archaeology
archaeology: desktop-rebuild tdisk
	python3 tools/archaeology.py

.PHONY: tcbm-reset-test
tcbm-reset-test:
	python3 -B tools/tcbm-reset-test.py

.PHONY: pcjoy-test
pcjoy-test:
	python3 tools/pcjoy-test.py

.PHONY: boot-unit-test
boot-unit-test:
	python3 tools/boot-unit-test.py

.PHONY: renumber-test
renumber-test: check tdisk
	python3 tools/renumber-test.py

.PHONY: device-test
device-test: cart
	python3 tools/device-test.py

.PHONY: tcbm-image-test
tcbm-image-test: pair vice-build
	python3 tools/tcbm-image-test.py 8 D71 --ram1541
	python3 tools/tcbm-image-test.py 9 D81

.PHONY: browser-test
browser-test: pair vice-build
	python3 tools/browser-test.py $(PI1551)/build/vice-browser/xplus4

.PHONY: dual-build dual-test
dual-build: vice-build
	python3 tools/dual-build.py "$(VICE_BUILD)"

dual-test: pair
	python3 tools/dual-test.py

JIFFYDOS_DIR ?= build/jiffy
.PHONY: jiffy-test
jiffy-test: pair $(XPLUS4)
	python3 tools/jiffy-test.py "$(XPLUS4)" "$(JIFFYDOS_DIR)"

.PHONY: probe-test
probe-test: cart
	python3 tools/probe-test.py

.PHONY: mixed-build
mixed-build: vice-build
	python3 $(PI1551)/tools/build_browser_vice_test.py --vice-build "$(VICE_BUILD)" --emulation
	python3 tools/dual-build.py "$(VICE_BUILD)" --mixed

.PHONY: mixed-test upload-test
mixed-test: pair
	python3 tools/dual-test.py --mixed

upload-test: pair
	python3 tools/dual-test.py --upload

.PHONY: native-test
native-test: pair
	python3 tools/dual-test.py --native

.PHONY: reverse-test
reverse-test: pair
	python3 tools/dual-test.py --reverse

.PHONY: both-test
both-test: pair
	python3 tools/dual-test.py --both "$(XPLUS4)"

.PHONY: iec-driver
iec-driver: tcbm-drivers
	ca65 -g src/drivers/drive1541.s -o build/drive1541.o
	ld65 -C src/drivers/drive1541.cfg build/drive1541.o -o build/drive1541.bin -m build/drive1541.map -Ln build/drive1541.lbl
	ca65 -g src/drivers/iec1541.s -o build/iec1541.o
	ld65 -C src/drivers/iec1541.cfg build/iec1541.o -o build/iec1541.overlay -m build/iec1541.map -Ln build/iec1541.lbl

# Optional firmware co-simulation.
SD2IEC_SRC = build/emulation/sd2iec
$(SD2IEC_SRC)/.ready: tools/fetch.py
	python3 tools/fetch.py sd2iec
	mkdir -p $(SD2IEC_SRC)
	tar -xf build/downloads/sd2iec.tar.gz -C $(SD2IEC_SRC) --strip-components=1
	touch $@

SIMAVR_USR = $(abspath build/avr/usr)
SIMAVR_LIB = $(SIMAVR_USR)/lib/$(shell cc -print-multiarch)
.PHONY: sd2iec-test
# On Linux amd64 unpack the tested packages privately. Other hosts
# use their system libsimavr development package.
ifeq ($(shell uname -sm),Linux x86_64)
build/avr/.ready: tools/fetch.py
	python3 tools/fetch.py simavr simavr-dev
	dpkg-deb -x build/downloads/simavr.deb build/avr
	dpkg-deb -x build/downloads/simavr-dev.deb build/avr
	touch $@

sd2iec-test: build/avr/.ready
sd2iec-test: private export C_INCLUDE_PATH := $(SIMAVR_USR)/include
sd2iec-test: private export LIBRARY_PATH := $(SIMAVR_LIB)
sd2iec-test: private export LD_LIBRARY_PATH := $(SIMAVR_LIB)
endif
magic_size = $(if $(filter 64,$(MAGIC)),64,128)
ifneq ($(filter 1 64 128,$(MAGIC)),)
sd2iec-test: magiccart
sd2iec-test: private export GEOS_TEST_MAGIC = $(magic_size)
endif
sd2iec-test: pair $(SD2IEC_SRC)/.ready
	python3 tools/sd2iec/build.py "$(SD2IEC_SRC)"
	python3 tools/sd2iec/test.py
	python3 tools/sd2iec/vice.py "$(VICE_BUILD)"

.PHONY: iec-test
iec-test: pair
	python3 tools/iec-test.py "$(XPLUS4)" 8 c0
	python3 tools/iec-test.py "$(XPLUS4)" 10 c2 -ntsc
	python3 tools/iec-test.py "$(XPLUS4)" 11

.PHONY: max-cache-test
max-cache-test: pair
	python3 tools/max-cache-test.py "$(XPLUS4)"

.PHONY: shadow-test
shadow-test: pair max-cache-test
	python3 tools/desktop-return-test.py "$(XPLUS4)" 1541
	python3 tools/desktop-return-test.py "$(XPLUS4)" 1551
	for model in 1541 1551 1571 1581; do \
		python3 tools/shadow-test.py "$(XPLUS4)" $$model 256 --switch || exit 1; \
	done
	python3 tools/accessory-test.py "$(XPLUS4)"
	python3 tools/shadow-test.py "$(XPLUS4)" 1541 256
	python3 tools/shadow-test.py "$(XPLUS4)" 1551 256
	python3 tools/shadow-test.py "$(XPLUS4)" 1571 256
	python3 tools/shadow-test.py "$(XPLUS4)" 1581 256
	python3 tools/shadow-test.py "$(XPLUS4)" 1581 1024

.PHONY: swap-test
swap-test: pair
	python3 tools/swap-test.py "$(XPLUS4)"

.PHONY: slots-test
slots-test: pair
	python3 tools/slots-test.py "$(XPLUS4)" 1541 1541 1541 1541
	python3 tools/slots-test.py "$(XPLUS4)" 1551 1541 1541 1541
	python3 tools/slots-test.py "$(XPLUS4)" 1571 1581 1541 1541

.PHONY: hannes-test
hannes-test: cart-6502plus4
	python3 tools/hannes-test.py --6502plus4
	python3 tools/hannes-test.py
	python3 tools/cache-test.py

.PHONY: ram-driver
ram-driver: tcbm-drivers
	ca65 -g src/hannes/ram-native.s -o build/ram-native.o
	ld65 -C src/drivers/iec1541.cfg build/ram-native.o -o build/ram-native.bin -m build/ram-native.map
	ca65 -g src/hannes/ramdisk.s -o build/ramdisk.o
	ld65 -C src/drivers/iec1541.cfg build/ramdisk.o -o build/ramdisk.overlay -m build/ramdisk.map -Ln build/ramdisk.lbl

.PHONY: input-disk-test
input-disk-test: pair
	python3 tools/input-disk-test.py "$(XPLUS4)"

.PHONY: printer-test
printer-test: pair
	python3 tools/printer-test.py "$(XPLUS4)"

.PHONY: warm-test
warm-test: pair
	python3 tools/warm-test.py "$(XPLUS4)"

.PHONY: ramdisk-test
ramdisk-test: pair
	python3 tools/ramdisk-test.py "$(XPLUS4)" 1
	python3 tools/ramdisk-test.py "$(XPLUS4)" 2
	python3 tools/ramdisk-test.py "$(XPLUS4)" 3

.PHONY: setup-test
setup-test: cart
	python3 tools/setup-test.py
	python3 tools/input-test.py

.PHONY: file-test
file-test: pair
	python3 tools/file-test.py "$(XPLUS4)"
	python3 tools/file-test.py "$(XPLUS4)" ram1
	python3 tools/file-test.py "$(XPLUS4)" ram2
	python3 tools/file-test.py "$(XPLUS4)" ram3

.PHONY: autoexec-test
autoexec-test: pair magic64 magic128 $(XPLUS4)
	python3 tools/autoexec-test.py "$(XPLUS4)" D64
	python3 tools/autoexec-test.py "$(XPLUS4)" D71
	python3 tools/autoexec-test.py "$(XPLUS4)" D81
	GEOS_TEST_MAGIC=64 python3 tools/autoexec-test.py "$(XPLUS4)" D64
	GEOS_TEST_MAGIC=128 python3 tools/autoexec-test.py "$(XPLUS4)" D64

.PHONY: boot-b-test
boot-b-test: pair
	python3 tools/boot-b-test.py "$(XPLUS4)"
	python3 tools/boot-b-test.py

# Keep the standard and Magic Cart test environments separate.
.PHONY: release-test
release-test:
	$(MAKE) -j1 stage-check stage-vice
	$(MAKE) -j1 magic-test

# One build of the shared prerequisites per invocation.
.PHONY: stage-check stage-vice
stage-check: bam-test smoke desktop-test probe-test setup-test device-test hannes-test
stage-vice: native-sector-test native-file-test phoenix-test both-test iec-test slots-test swap-test shadow-test ramdisk-test file-test warm-test input-disk-test printer-test

.PHONY: phoenix-test
phoenix-test: cart
	python3 tools/phoenix-test.py "$(XPLUS4)"

.PHONY: native-drivers native-sector-test
native-drivers: tcbm-drivers
	ca65 -g src/drivers/tcbm-native.s -o build/tcbm-native.o
	ld65 -C src/drivers/iec1541.cfg build/tcbm-native.o -o build/tcbm-native.bin -m build/tcbm-native.map
	ca65 -g -D NATIVE src/drivers/iec1541.s -o build/iec1571.o
	ld65 -C src/drivers/iec1541.cfg build/iec1571.o -o build/iec1571.overlay -m build/iec1571.map -Ln build/iec1571.lbl
	ca65 -g -D NATIVE -D D81 src/drivers/iec1541.s -o build/iec1581.o
	ld65 -C src/drivers/iec1541.cfg build/iec1581.o -o build/iec1581.overlay -m build/iec1581.map -Ln build/iec1581.lbl
	cmp -i 76 -n 625 build/iec1571.overlay build/iec1581.overlay
	python3 tools/native-fixups.py
	ca65 -g src/drivers/drive-native.s -o build/drive1571.o
	ld65 -C src/drivers/drive1541.cfg build/drive1571.o -o build/drive1571.bin -m build/drive1571.map -Ln build/drive1571.lbl
	ca65 -g -D D81 src/drivers/drive-native.s -o build/drive1581.o
	ld65 -C src/drivers/drive1541.cfg build/drive1581.o -o build/drive1581.bin -m build/drive1581.map -Ln build/drive1581.lbl

native-sector-test: pair
	python3 tools/native-test.py "$(XPLUS4)" 1571
	python3 tools/native-test.py "$(XPLUS4)" 1581

.PHONY: bam-test
bam-test: pair
	python3 tools/bam-test.py

.PHONY: native-file-test
native-file-test: pair
	python3 tools/file-test.py "$(XPLUS4)" 8
	python3 tools/file-test.py "$(XPLUS4)" 9

.PHONY: icon-copy-test
.PHONY: hannes-diagnostic
hannes-diagnostic: cart
	mkdir -p build/limited
	$(call build_rom,build/limited,-D HANNES_DIAGNOSTIC,cart,build,build/limited/cart,build/geos256.bin)

.PHONY: cart-6502plus4
cart-6502plus4: cart
	mkdir -p build/p6
	ca65 -D HANNES_P6 src/hannes/ramdisk.s -o build/p6/ramdisk.o
	ld65 -C src/drivers/iec1541.cfg build/p6/ramdisk.o -o build/p6/ramdisk.overlay -m build/p6/ramdisk.map
	$(call build_kernel,build/p6,-D HANNES_P6)
	$(call build_rom,build/p6,-D HANNES_P6,cart,build/p6,build/p6/cart,build/geos-6502plus4-256.bin)

.PHONY: cart-6502plus4-512 test-6502plus4-512
cart-6502plus4-512: cart
	mkdir -p build/p70
	ca65 -D HANNES_70 src/hannes/ramdisk.s -o build/p70/ramdisk.o
	ld65 -C src/drivers/iec1541.cfg build/p70/ramdisk.o -o build/p70/ramdisk.overlay -m build/p70/ramdisk.map
	ca65 -D HANNES_70 src/hannes/ram-native.s -o build/p70/ram-native.o
	ld65 -C src/drivers/iec1541.cfg build/p70/ram-native.o -o build/p70/ram-native.bin -m build/p70/ram-native.map
	$(call build_kernel,build/p70,-D HANNES_70)
	$(call build_rom,build/p70,-D HANNES_70,cart,build/p70,build/p70/cart,build/geos-6502plus4-512.bin)

test-6502plus4-512: cart-6502plus4-512
	python3 tools/hannes-test.py --6502plus4-512
	python3 tools/cache-test.py --6502plus4-512

.PHONY: hannes-stress hannes-stress-test
hannes-stress:
	mkdir -p build
	ca65 -D HANNES_P6 src/tests/ram1541-stress.s -o build/stress.o
	ld65 -C src/tests/ram1541-stress.cfg build/stress.o -o build/STRESS.PRG -m build/stress.map -Ln build/stress.lbl
	c1541 -format "stress,st" d64 build/STRESS.D64 -write build/STRESS.PRG stress

hannes-stress-test: hannes-stress
	python3 tools/ram1541-stress-test.py

.PHONY: stress512
stress512:
	mkdir -p build
	ca65 src/tests/stress512.s -o build/stress512.o
	ld65 -C src/tests/ram1541-stress.cfg build/stress512.o -o build/STRESS512.PRG -m build/stress512.map -Ln build/stress512.lbl
	c1541 -format "stress512,st" d64 build/STRESS512.D64 -write build/STRESS512.PRG stress512

.PHONY: hack37 hack37-test
hack37:
	mkdir -p build
	ca65 src/tests/hack37.s -o build/hack37.o
	ld65 -C src/tests/ram1541-stress.cfg build/hack37.o -o build/HACK37.PRG -m build/hack37.map -Ln build/hack37.lbl
	c1541 -format "hack37,h3" d64 build/HACK37.D64 -write build/HACK37.PRG hack37

hack37-test: hack37
	python3 tools/hack37-test.py

.PHONY: hannes-delay hannes-delay-test
hannes-delay:
	mkdir -p build
	ca65 src/tests/hannes-delay.s -o build/hannes-delay.o
	ld65 -C src/tests/hannes-delay.cfg build/hannes-delay.o -o build/HANNES.PRG -m build/hannes-delay.map -Ln build/hannes-delay.lbl
	c1541 -format "hannes,hd" d64 build/HANNES.D64 -write build/HANNES.PRG hannes

hannes-delay-test: hannes-delay
	python3 tools/hannes-delay-test.py

.PHONY: ram-copy-diagnostic ram-copy-test
ram-copy-diagnostic: pair
	ca65 --bin-include-dir build src/tests/ram-copy-diagnostic.s -o build/ram-copy.o
	ld65 -C src/desktop/desktop-record0.cfg build/ram-copy.o -o build/ram-copy.bin -m build/ram-copy.map
	python3 tools/ram-copy-diagnostic.py

ram-copy-test: pair vice-build
	python3 tools/parobek-crt.py
	python3 tools/ram-copy-test.py $(PI1551)/build/vice-browser/xplus4 D71
	python3 tools/ram-copy-test.py $(PI1551)/build/vice-browser/xplus4 D81

icon-copy-test: pair
	python3 tools/icon-copy-test.py "$(XPLUS4)" 1571 --reverse
	python3 tools/icon-copy-test.py "$(XPLUS4)" 1551
	python3 tools/icon-copy-test.py "$(XPLUS4)" 1571
	python3 tools/icon-copy-test.py "$(XPLUS4)" 1581

.PHONY: ted-vice ted-test yape-probe
ted-vice:
	python3 tools/input-vice.py "$(VICE_BUILD)" --ted-ram

ted-test: input-vice ted-vice pair
	python3 tools/ted-test.py

yape-probe: ted-test
	mkdir -p build/yape
	for mode in home hannes rom; do \
		ca65 -D "$$(echo $$mode | tr a-z A-Z)" src/tests/ted-probe.s -o build/yape/$$mode.o && \
		ld65 -C src/tests/ted-probe.cfg build/yape/$$mode.o -o build/yape/$$mode.prg -m build/yape/$$mode.map || exit 1; \
	done

.PHONY: input-vice input-cart-test
input-vice:
	python3 tools/input-vice.py "$(VICE_BUILD)"

input-cart-test: input-vice
	python3 tools/input-cart-test.py

.PHONY: mouse-test
mouse-test: input-vice pair
	python3 tools/mouse-test.py

.PHONY: pc-input-test
pc-input-test: input-cart-test pair
	python3 tools/pc-input-test.py

.PHONY: help
help:
	@printf '%s\n' \
		'GEOS Plus/4   make <target>' \
		'  pair          Build all three 32 KiB ROMs and D64, D71 and D81 boot images' \
		'  release       Package nine ROMs and the boot disks in build/release/assets' \
		'  release-test  Run local CPU, VICE and Magic Cart suites' \
		'  cart          Build build/geos.bin only' \
		'  dtopdesk      Rebuild and compare all English DTopDesk64 records' \
		'  dtopdesk-preview / dtopdesk-test   Read-only Plus/4 preview D81 / VICE test' \
		'  desktop22-ref / desktop22   Rebuild original English DeskTop 2.2 / Plus/4 port' \
		'  desktop22-roms / desktop22-release   All DeskTop 2.2 ROMs / local ZIPs' \
		'  desktop22-test  Run DeskTop 2.2 VICE cases (optional MAGIC=64 or 128)' \
		'  topdesk       Separate experimental TopDesk ROMs (32 KiB) and three disks' \
		'  topdesk-roms / topdesk-release    All TopDesk ROMs / local ZIPs' \
		'  topdesk-test  Run TopDesk VICE cases (optional MAGIC=64 or 128)' \
		'  fetch         Cache verified optional emulator downloads for offline use' \
		'  xplus4        Build GTK3 VICE from pinned sources' \
		'  input-vice    Rebuild patched GTK3 xplus4' \
		'  check         Check the reference build (default)' \
		'  hannes-diagnostic  Build geos256.bin with bank limit and boot progress colors' \
		'  cart-6502plus4  Build standard and 256 KiB 6502plus4 ROMs' \
		'  cart-6502plus4-512  Build 512 KiB 6502plus4 ROM for selectors $$70-$$77' \
		'  test-6502plus4-512  Check the 512 KiB probe, RAM disks and cache' \
		'  stress512      Build destructive RAM1571 + cache test for 6502plus4' \
		'  hannes-stress  Run the RAM1541 transfer matrix outside GEOS (destructive)' \
		'  hack37        Test eight Hannes selectors and the bank 3/7 alias (destructive)' \
		'  hannes-delay  Build the standalone Hannes timing probe (PRG and D64)' \
		'  stage-check   Run host and CPU tests' \
		'  stage-vice    Run the VICE integration suite' \
		'  jiffy-test    Boot C0/C1/C2 with private drive ROMs in JIFFYDOS_DIR' \
		'  sd2iec-test   Test simavr and xplus4 (add MAGIC=1 for Magic Cart)' \
		'  max-cache-test Trace GeoWrite and DeskTop after two B/C swaps' \
		'  printer-test  Check SELECT PRINTER and reload after disk removal' \
		'  input-disk-test  Boot D71/D81 and switch input files in DeskTop' \
		'  mouse-test    Check AMIGA and SERIAL motion and clicks in DeskTop' \
		'  pc-input-test Test SID input and PC JOY calibration on disk' \
		'' \
		'Launch xplus4 with C1. The default drive is a 1541 in A.' \
		'  magiccart     Build 64 KiB and 128 KiB Magic Cart ROMs' \
		'  magic         Magic128 with DeskTop in ROM. Press F2 and Return.' \
		'  make magic MAGIC=64   Load DeskTop from disk. Both sizes include inputs.' \
		'  make mouse1351-hannes-256k DRIVES=max MAGIC=128' \
		'  magic-pc-test Test PC JOY calibration with and without a file' \
		'  magic-test    Test both sizes, including Magic128 with a blank D64' \
		'  magic-tcbm-test  Test Magic Cart with the Pi1551 browser' \
		'  parobek       GEOS C1 + Parobek VIA C2. Press 1, then F2 and Return.' \
		'  parobek-test  Check BASIC keys and boot GEOS with both ROMs' \
		'  make mouse1351-hannes-256k DRIVES=max PAROBEK=1' \
		'Press F2 and Return, then I to select the matching driver and Return to boot.' \
		'  joystick      Joystick on port 2 (numpad, 0 fires)' \
		'  mouse1351     1351 with mouse capture' \
		'  amiga         AMIGA with NST counters on the SIDCart port' \
		'  serial        SERIAL with a Microsoft mouse on the ACIA' \
		'  koalapad      KoalaPad with mouse capture' \
		'  pcjoy-mouse   PC JOY with mouse (no capture, K calibrates)' \
		'  pcjoy         PC JOY with first analog controller on SID port 11' \
		'' \
		'Default: 64 KiB. Append -hannes-256k (or -hannes) for 256 KiB. Use HANNES=1024 for 1 MiB.' \
		'  make mouse1351-hannes-256k' \
		'  make pcjoy-mouse HANNES=1024' \
		'' \
		'Drive profiles (boot A). Run make <profile> for joystick or add DRIVES=<profile>.' \
		'  1571-1551     A 1571/D71   B 1551/D64' \
		'  1571-1541     A 1571/D71   B 1541/D64' \
		'  max           A 1551/D64   B 1541/D64   C 1571/D71   D 1581/D81' \
		'  make mouse1351-hannes-256k DRIVES=max'

PC_TARGETS := pcjoy-mouse pcjoy
OTHER_TARGETS := joystick mouse1351 amiga serial koalapad
INPUT_TARGETS := $(OTHER_TARGETS) $(PC_TARGETS)
HANNES_TARGETS := $(addsuffix -hannes,$(INPUT_TARGETS))
HANNES_256K_TARGETS := $(addsuffix -256k,$(HANNES_TARGETS))
.PHONY: $(INPUT_TARGETS) $(HANNES_TARGETS) $(HANNES_256K_TARGETS)
$(HANNES_256K_TARGETS): %-256k: %
$(HANNES_TARGETS): HANNES = 256
HANNES ?= 0
memory_0 = -ramsize 64 -memoryexphack 0
memory_256 = -ramsize 256 -memoryexphack 2
memory_1024 = -ramsize 1024 -memoryexphack 3

sid_port = -sidcart -sidcartjoy -controlport11device
input_joystick = -joydev2 1
input_mouse1351 = -sid1351
input_amiga = $(sid_port) amiga -mouse
input_serial = -acia -serialmouse
input_koalapad = $(sid_port) koala -mouse
input_pcjoy-mouse = $(sid_port) pcjoy
input_pcjoy = $(sid_port) 2 -paddles1inputjoyaxis -extrajoydev3 4

DRIVE_PROFILES := 1571-1551 1571-1541 max
.PHONY: $(DRIVE_PROFILES)
$(DRIVE_PROFILES):
	$(MAKE) joystick DRIVES=$@

# Each profile owns one writable image per physical unit.
drive = -drive$(1)type $(2) -drive$(1)truedrive +trapdevice$(1) -$(1) build/$(DRIVES)/$(1).$(3)
drives_1571-1551 = $(call drive,8,1571,D71) $(call drive,9,1551,D64)
drives_1571-1541 = $(call drive,8,1571,D71) $(call drive,9,1541,D64)
drives_max = $(call drive,8,1551,D64) $(call drive,9,1541,D64) \
             $(call drive,10,1571,D71) $(call drive,11,1581,D81)

ifeq ($(DRIVES),)
$(PC_TARGETS) $(addsuffix -hannes,$(PC_TARGETS)): build/pcjoy.d64
$(OTHER_TARGETS) $(addsuffix -hannes,$(OTHER_TARGETS)): build/input.d64
drive_flags = -drive8type 1541 -drive8truedrive +trapdevice8 -8 $(filter %.d64,$^)
else
drive_flags := $(or $(drives_$(DRIVES)),$(error DRIVES must be one of $(DRIVE_PROFILES)))
profile_disks := $(filter build/%,$(drive_flags))
$(INPUT_TARGETS) $(HANNES_TARGETS): $(profile_disks)
$(profile_disks): | profile-images
	mkdir -p $(@D)
	cp build/GEOS$(suffix $@) $@

.PHONY: profile-images
profile-images:
	@test -f build/GEOS.D64 && test -f build/GEOS.D71 && test -f build/GEOS.D81 || $(MAKE) pair
endif

.PHONY: magic magic-test magic-tcbm-test
magic:
	$(MAKE) joystick MAGIC=$(magic_size)

magic-test: export GEOS_TEST_MAGIC = 64
magic-tcbm-test: export GEOS_TEST_MAGIC = 128
magic-test: magiccart pair $(XPLUS4)
	python3 tools/phoenix-test.py "$(XPLUS4)"
	python3 tools/device-test.py
	python3 tools/iec-test.py "$(XPLUS4)" 11
	python3 tools/slots-test.py "$(XPLUS4)" 1571 1581 1541 1541
	python3 tools/file-test.py "$(XPLUS4)" 9
	python3 tools/file-test.py "$(XPLUS4)" ram3
	python3 tools/ramdisk-test.py "$(XPLUS4)" 2
	python3 tools/shadow-test.py "$(XPLUS4)" 1581 256 --switch
	python3 tools/input-disk-test.py "$(XPLUS4)"
	python3 tools/warm-test.py "$(XPLUS4)"
	GEOS_TEST_MAGIC=128 python3 tools/embedded-test.py "$(XPLUS4)"
	GEOS_TEST_MAGIC=128 python3 tools/iec-test.py "$(XPLUS4)" 11
	GEOS_TEST_MAGIC=128 python3 tools/slots-test.py "$(XPLUS4)" 1571 1581 1541 1541
	GEOS_TEST_MAGIC=128 python3 tools/input-disk-test.py "$(XPLUS4)"
	GEOS_TEST_MAGIC=128 python3 tools/warm-test.py "$(XPLUS4)"

.PHONY: magic-pc-test
magic-pc-test: magiccart pair input-cart-test
	GEOS_TEST_MAGIC=64 python3 tools/pc-input-test.py
	GEOS_TEST_MAGIC=128 python3 tools/pc-input-test.py

magic-tcbm-test: magiccart pair vice-build
	python3 tools/dual-test.py --native
	python3 tools/dual-test.py --reverse

parobek_flags = -cartcrt build/parobek.crt -burstcart 1
.PHONY: parobek parobek-test
parobek:
	$(MAKE) joystick PAROBEK=1

parobek-test: pair $(XPLUS4)
	python3 tools/parobek-crt.py
	python3 tools/parobek-test.py "$(XPLUS4)" $(parobek_flags)
	python3 tools/parobek-crt.py --reverse
	python3 tools/parobek-test.py "$(XPLUS4)" -cartcrt build/parobek-reverse.crt -burstcart 1

ifneq ($(filter 1 64 128,$(MAGIC)),)
ifeq ($(PAROBEK),1)
$(error Magic Cart and the dual-ROM Parobek CRT both occupy C1)
endif
prepare_cart = $(MAKE) magic$(magic_size)
cart_flags = -cartmagic build/$(if $(filter 64,$(MAGIC)),magic64-vice,magic128).bin
else ifeq ($(PAROBEK),1)
prepare_cart = python3 tools/parobek-crt.py
cart_flags = $(parobek_flags)
else
cart_flags = -c1 build/geos.bin
endif

$(INPUT_TARGETS) $(HANNES_TARGETS): build/input-vice/xplus4
	@test -f build/geos.bin || $(MAKE) cart
	$(prepare_cart)
	build/input-vice/xplus4 -default -directory "$(abspath $(VICE_DATA))" -pal $(cart_flags) \
		$(drive_flags) \
		$(or $(memory_$(HANNES)),$(error HANNES must be 0, 256 or 1024)) $(input_$(patsubst %-hannes,%,$@))

build/input-vice/xplus4: $(XPLUS4) tools/input-vice.py tools/input-events.c $(wildcard vice/*.patch)
	$(MAKE) input-vice

build/pcjoy.d64 build/input.d64:
	@test -f build/GEOS.D64 || $(MAKE) pair
	cp build/GEOS.D64 $@
