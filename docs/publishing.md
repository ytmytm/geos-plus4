# Preparing a GEOS Plus/4 release

I use the Pi1551 release process. GitHub Actions builds ZIP files for each push, pull request and manual run. I check the artifacts against a local build and create a draft separately. No workflow pushes tags or publishes releases. The workflow extracts only `c1541` from Ubuntu’s VICE package to build the disks. It never installs or starts the emulator. The build checks driver layout, file contents and checksums. Test suites run locally on request.

## Build and inspect offline

Use the [build tools](../README.md#build-from-source) in a clean checkout. Keep working disks elsewhere. The build replaces the generated boot disks.

```sh
make release
(cd build/release/assets && sha256sum -c SHA256SUMS)
```

The [packager](../tools/release.py) checks file names, byte counts and extracted data. ZIP members have fixed timestamps. Each file sits at the root of its ZIP.

| Asset | Contents | Use |
|---|---|---|
| `geos-plus4-rom32.zip` | `geos.bin`, `geos-6502plus4-256.bin`, `geos-6502plus4-512.bin` | Install one 32 KiB image for C0, C1 or C2. The 6502plus4 variants use the 256 and 512 KiB mappings respectively. |
| `geos-plus4-magic64.zip` | `magic64.bin` | Four 16 KiB banks |
| `geos-plus4-magic128.zip` | `magic128.bin` | Eight banks including DeskTop |
| `geos-plus4-bootdisks.zip` | `GEOS.D64`, `GEOS.D71`, `GEOS.D81` | Boot disks for all five ROMs |
| `SHA256SUMS` | SHA-256 digests of the four ZIPs | Verify from the download directory |

Keep the padded Magic64 emulator image, private firmware and test disks out of the release. GitHub adds source archives automatically. Review redistribution rights for the [original files](sources.md) in both the source tree and the generated images before making either public.

## Select the candidate

1. Review [release notes and hardware limits](release.md). Update the first section for the current release. Run [`make release-test`](make.md#test-suites) locally for CPU, VICE and [Magic Cart tests](rom.md#magic-cart-tests). Use disposable media and record which configurations passed.
2. Once the repository is on GitHub, use an authenticated GitHub CLI in the checkout. Choose a successful push or manual [build](../.github/workflows/build.yml) of the exact commit to release. Use the numeric run ID. The examples below use placeholder values. The tag identifies the enhancement release independently of GEOS 3.53.

```sh
gh run list --workflow build.yml
tag=v1.00
run=123456789
out=build/release-$tag
tools/stage-release.sh "$tag" "$run"
```

The [staging script](../tools/stage-release.sh) reads GitHub data and writes only local files. It checks the workflow, event, result and commit, rebuilds locally and downloads the four Actions artifacts into `$out/ci-artifacts/`. It verifies each ZIP member against the local images before copying the original CI ZIPs into `$out/assets/` and generating their checksums. The ZIP wrappers from Actions stay out of the release. If a run fails, inspect the logs and move the staging directory aside before retrying.

Review `$out/notes.txt`. It starts with the highlights from [release.md](release.md) and links to the tagged documentation. For later versions, summarize the changes since the last tag, link to the GitHub comparison and append the previous release notes under a separate heading as in Pi1551. Check that the release title, tag and links agree.

## Create a draft and publish manually

The following commands **write to GitHub**. Run them only when ready to create the remote tag and draft. Use the same shell and staging directory as above. Stop on any error.

```sh
(
  set -e
  commit=$(cat "$out/commit")
  test "$(git rev-parse HEAD)" = "$commit"
  (cd "$out/assets" && sha256sum -c SHA256SUMS)
  git tag -a "$tag" "$commit" -m "GEOS Plus/4 ${tag#v}"
  git push origin "refs/tags/$tag"
  gh release create "$tag" --draft --target "$commit" \
    --title "GEOS Plus/4 ${tag#v}" --notes-file "$out/notes.txt" \
    "$out/assets"/geos-plus4-{rom32,magic64,magic128,bootdisks}.zip "$out/assets/SHA256SUMS"
)
```

Review the five assets and rendered text in the GitHub draft. Publish it manually. Download the published files and compare them against the local manifest.

```sh
gh release download "$tag" -D "$out/published" &&
cmp "$out/assets/SHA256SUMS" "$out/published/SHA256SUMS" &&
(cd "$out/published" && sha256sum -c SHA256SUMS)
```
