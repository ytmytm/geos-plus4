# GEOS Plus/4

Write documentation and code comments in English. Use Polish for reports unless requested otherwise. Read README.md and the relevant file in docs/ first. Separate code findings, test results and hardware hypotheses. Before making changes, state assumptions, goals and verification steps. Ask about material ambiguities. Change only the files needed.

* Keep reference/geos/ from plus4-tcbm2sd reproducible byte for byte. Use ca65/ld65 for new 6502 GEOS code. Tests may use ACME and Python as in neighboring projects.
* Run `make check` before and after changes. Also run `make smoke` for ABI changes. Never change checksums to hide a regression. Include an ld65 map and count free bytes for memory changes. Distinguish file offsets, load addresses and execution addresses.
* Use `src/geos.inc` for GEOS symbols, constants, jump table entries and macros in ca65 code. Prefer `geosmac.inc` macros where the generated instructions preserve the required flags, registers and byte layout. Check machine-specific addresses against the Plus/4 binary.
* Preserve the Plus/4 ABI, including Add2 at $9048 and the vectors at $97FA/$97FC. Check the $96D2 boundary, slot context, JSR returns, mapping and IRQ state when swapping drivers. Verify instructions in the Plus/4 binary even when C64 includes use the same symbol name.
* Run write tests on disposable image copies. Leave other projects' source directories untouched. Keep results, CVTs and private binaries in build/. Check rights to sources and images before publication.
* Record hardware variant, firmware version, emulator, mounting procedure and result. A py65 transport stub, VICE with the Pi1551 backend, Arduino and a physical 1551 answer different questions. Verify aliasing and TED behavior on 6502plus4 before claiming 512 KiB Hannes support.
