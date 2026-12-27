# Preparing a GEOS Plus/4 release

I use a date tag such as `v20261227` for the enhancements. GEOS itself stays at 3.53. A [tag push](../.github/workflows/build.yml) builds the files and creates a **draft** with release notes and five attachments. I publish it manually after review. Branch pushes, pull requests and tags outside the eight-digit pattern do not start a build. Invalid calendar dates fail before packaging.

## Prepare locally

1. Update the highlights between “What’s new” and “Starting GEOS” in [release.md](release.md). The [notes generator](../tools/release-notes.py) adds download instructions and points the links at the tagged documentation.
2. Run [local tests](make.md#test-suites) with `make release-test` as needed. Actions runs only the build and its file integrity checks. It extracts `c1541` from the Ubuntu VICE package without installing or running the emulator.
3. Build from a clean checkout with the [build tools](../README.md#build-from-source). Keep working disks elsewhere. The build replaces the generated boot disks.

```sh
tag=v20261227
make release
(cd build/release/assets && sha256sum -c SHA256SUMS)
python3 tools/release-notes.py "$tag" https://github.com/OWNER/REPO
```

Replace the example URL for a local preview. Actions uses the actual repository URL. The [packager](../tools/release.py) checks file names, byte counts and extracted data. ZIP members have fixed timestamps.

| Attachment | Contents |
|---|---|
| `geos-plus4-rom32.zip` | `geos.bin`, `geos-6502plus4-256.bin`, `geos-6502plus4-512.bin` |
| `geos-plus4-magic64.zip` | `magic64.bin`, `magic64-6502plus4-256.bin`, `magic64-6502plus4-512.bin` |
| `geos-plus4-magic128.zip` | `magic128.bin`, `magic128-6502plus4-256.bin`, `magic128-6502plus4-512.bin` |
| `geos-plus4-bootdisks.zip` | `GEOS.D64`, `GEOS.D71`, `GEOS.D81` for all nine ROMs |
| `SHA256SUMS` | SHA-256 digests of the four ZIPs |

Unsuffixed images support a stock Plus/4 and standard Hannes. The two suffixes select the 6502plus4 bank mapping. The padded Magic64 emulator image stays out of the release.

## Create the draft on GitHub

First create the GitHub repository, configure `origin` and push the branch containing the workflow. Review distribution rights for the [original files](sources.md) before uploading them. GitHub also supplies source archives with each release. The workflow uses the built-in token with `contents: write` to create the draft.

Once the release commit is ready, set the date and push only that tag.

```sh
tag=v20261227
git tag -a "$tag" -m "GEOS Plus/4 ${tag#v}" &&
git push origin "refs/tags/$tag"
```

Open **Actions → Build GEOS Plus/4 release draft**, then **Releases**. Inspect the draft title, links and five attachments. The workflow uses `gh release create`. It does not update an existing release. If a failed upload left a partial draft, review it before removing it and retrying the job. Keep the tag on the same commit.

## Optional independent check

I keep the four Actions artifacts for comparison. From a clean checkout of the tagged commit, use the successful run ID and an authenticated GitHub CLI.

```sh
gh run list --workflow build.yml
tools/stage-release.sh "$tag" 123456789
```

The [staging script](../tools/stage-release.sh) makes only read requests to GitHub. It rebuilds locally and compares every ZIP member with the downloaded artifact. Compare the resulting `build/release-$tag/assets/SHA256SUMS` and `notes.txt` with the draft. When ready, choose **Publish release** in GitHub.
