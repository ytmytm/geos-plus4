# GEOS Plus/4

Write documentation and code comments in English. In project documentation, describe my own work in the first person singular. Preserve original credits, quotations and attribution to other authors. Use Polish for reports unless requested otherwise. Read README.md and the relevant file in docs/ first. Separate code findings, test results and hardware hypotheses. Before making changes, state assumptions, goals and verification steps. Ask about material ambiguities. Change only the files needed.

* Keep reference/geos/ from plus4-tcbm2sd reproducible byte for byte. Use ca65/ld65 for new 6502 GEOS code. Tests may use ACME and Python as in neighboring projects.
* Run `make check` before and after a development stage. During the stage, use focused tests and small coherent commits suitable for git bisect. Run `make stage-check` (includes `make smoke` for ABI changes) and relevant VICE cases at milestones. Avoid rebuilding every backend after each edit. Never change checksums to hide a regression. Include an ld65 map and count free bytes for memory changes. Distinguish file offsets, load addresses and execution addresses.
* Use `src/include/geos.inc` for GEOS symbols, constants, jump table entries and macros in ca65 code. Prefer `geosmac.inc` macros where the generated instructions preserve the required flags, registers and byte layout. Check machine-specific addresses against the Plus/4 binary.
* Preserve the Plus/4 ABI, including Add2 at $9048 and the vectors at $97FA/$97FC. Check the $96D2 boundary, slot context, JSR returns, mapping and IRQ state when swapping drivers. Verify instructions in the Plus/4 binary even when C64 includes use the same symbol name.
* Run write tests on disposable image copies. Leave other projects' source directories untouched. Keep results, CVTs and private binaries in build/. Check rights to sources and images before publication.
* Record hardware variant, firmware version, emulator, mounting procedure and result. A py65 transport stub, VICE with the Pi1551 backend, Arduino and a physical 1551 answer different questions. Verify aliasing and TED behavior on 6502plus4 before claiming 512 KiB Hannes support.

## Releases

Read [docs/publishing.md](docs/publishing.md) before preparing a release. Keep changes local unless the user requests a push or publication. A date tag triggers a build and draft only. If the user asks for a full release, verify the assets, publish the same draft and confirm the public URL and Latest status. Leave a requested draft unpublished.

* Use an annotated `vYYYYMMDD` tag on the final commit. Never move a published tag. Keep the GEOS version and default boot clock independent of the release date.
* Refresh affected VICE screenshots and the showcase GIF when visible behavior changes. Run relevant tests locally. GitHub Actions only builds and checks packages.
* For updates, write concise English changes since the previous tag, then the four-archive download guide. The generated draft contains the full project highlights. Review and replace that text before publication. Use [v20261229](https://github.com/ytmytm/geos-plus4/releases/tag/v20261229) as the example.
