# Preparing a GEOS Plus/4 release

I use a date tag such as `v20261227` for the enhancements. GEOS itself stays at 3.53. A [tag push](../.github/workflows/build.yml) builds the files and creates a **draft** with release notes and five attachments. I publish that same draft after review when a public release is requested. Branch pushes, pull requests and tags outside the eight-digit pattern do not start a build. Invalid calendar dates fail before packaging.

## Separate desktop editions

The tag workflow packages the standard German edition. I build [English TopDesk](topdesk.md) with `make topdesk-release` and [English DeskTop 2.2](desktop22.md) with `make desktop22-release`. Each command creates four ZIPs and a separate checksum manifest in `build/<edition>/build/release/assets/`, where the edition is `topdesk` or `desktop22`. Check each manifest in its own directory. Keep the ROMs and disks paired. The three manifests share a filename, so give each alternative manifest an edition-specific name before attaching it to the same release.

## Prepare locally

1. Review the changes since the last published tag. Keep the overview in [release.md](release.md) current. The [notes generator](../tools/release-notes.py) reads from “What’s new” to “Starting GEOS” and adds tag-specific links. I prepare shorter [update notes](#update-notes) separately.
2. For visible changes, recapture affected [screenshots](screenshots/) in PAL xplus4 with the new ROM and disposable copies of the new disks. Check the setup labels, cache sizes, date, directory and both Info dialogs. For the showcase I use a 1571 on A, a 1551 on B and 1 MiB Hannes. I select B, cycle R three times to RAM1581 on C, enable cache with S, select the keyboard with I and boot. I finish on GEOS-Info. Keep the 384 × 288 PNGs and the looping 768 × 576 GIF crisp with nearest-neighbor scaling. Check the animation and README captions together.
3. Run [local tests](make.md#test-suites) with `make release-test` as needed. Actions runs only the build and its file integrity checks. It extracts `c1541` from the Ubuntu VICE package without installing or running the emulator.
4. Build from a clean checkout with the [build tools](../README.md#build-from-source). Keep working disks elsewhere. The build replaces the generated boot disks.

```sh
tag=v$(TZ=Europe/Warsaw date +%Y%m%d)
make release
(cd build/release/assets && sha256sum -c SHA256SUMS)
python3 tools/release-notes.py "$tag" https://github.com/ytmytm/geos-plus4
```

Use the requested date if supplied. Changing the tag does not require changing the initial GEOS clock or input file timestamps. The [packager](../tools/release.py) checks file names, byte counts and extracted data. ZIP members have fixed timestamps.

| Attachment | Contents |
|---|---|
| `geos-plus4-rom32.zip` | `geos.bin`, `geos-6502plus4-256.bin`, `geos-6502plus4-512.bin` |
| `geos-plus4-magic64.zip` | `magic64.bin`, `magic64-6502plus4-256.bin`, `magic64-6502plus4-512.bin` |
| `geos-plus4-magic128.zip` | `magic128.bin`, `magic128-6502plus4-256.bin`, `magic128-6502plus4-512.bin` |
| `geos-plus4-bootdisks.zip` | `GEOS.D64`, `GEOS.D71`, `GEOS.D81` for all nine ROMs |
| `SHA256SUMS` | SHA-256 digests of the four ZIPs |

Unsuffixed images support a stock Plus/4 and standard Hannes. The two suffixes select the 6502plus4 bank mapping. The padded Magic64 emulator image stays out of the release.

## Update notes

I use [v20261229](https://github.com/ytmytm/geos-plus4/releases/tag/v20261229) as a model for incremental releases. I put only the changes since the previous release at the top, one bullet per user-visible change. Then I copy the “Which files to download” section, check it against [Get the files](../README.md#get-the-files) and update links to the new tag. I save the final English text in `build/release/notes.md`, outside the assets directory.

* Download `geos-plus4-bootdisks.zip` and one matching ROM archive. For a first boot, use `geos.bin` with `GEOS.D64`.
* `geos-plus4-rom32.zip` fits C0, C1 or C2. The supplied disk provides the patched DeskTop and additional input drivers.
* `geos-plus4-magic64.zip` includes all startup input drivers. DeskTop loads from the supplied disk.
* `geos-plus4-magic128.zip` also embeds DeskTop. A drive with a blank formatted disk suffices for startup.
* Each ROM archive includes standard, 6502plus4-256 and 6502plus4-512 builds. I recommend the 256 KiB variant for stability on 6502plus4.

## Create the draft on GitHub

I check the final commit, the working tree and the destination before tagging. If an amend was requested, I do it before tagging. I use a fresh date tag and push the branch and tag together for an authorized release. If the tag already exists, I check the existing run and release before proceeding. I never move a published tag.

```sh
git status -sb
git log -1 --oneline
git remote get-url origin
git ls-remote --tags origin "refs/tags/$tag"
gh release list
```

From the clean `master` branch with the intended commit at HEAD and an unused tag, I run the following commands.

```sh
git tag -a "$tag" -m "GEOS Plus/4 ${tag#v}" &&
git push --atomic origin master "refs/tags/$tag"
```

Open **Actions → Build GEOS Plus/4 release draft**, then **Releases**. Inspect the draft title, links and five attachments. The workflow uses `gh release create`. It does not update an existing release. If a failed upload left a partial draft, review it before removing it and retrying the job. Keep the tag on the same commit.

## Optional independent check

I keep the four Actions artifacts for comparison. From a clean checkout of the tagged commit, use the successful run ID and an authenticated GitHub CLI.

```sh
gh run list --workflow build.yml --json databaseId,headBranch,headSha,conclusion
# Set run to the ID matching the tag and commit.
gh run watch "$run" --exit-status && tools/stage-release.sh "$tag" "$run"
```

The [staging script](../tools/stage-release.sh) makes only read requests to GitHub. It rebuilds locally and compares every ZIP member with the downloaded artifact. It needs a clean tree and a fresh `build/release-$tag` directory. Its `notes.txt` contains the generated overview.

## Verify and publish

I check that the successful Actions run matches the tag and commit. I inspect the **release attachments** separately from the Actions artifacts. I download the five files into a fresh directory, check the four hashes and compare the extracted contents with the local build. Draft downloads require authentication. On older GitHub CLI versions I find the draft by its exact `tag_name` in `gh api repos/ytmytm/geos-plus4/releases` and fetch each asset by ID with `Accept: application/octet-stream`.

From the repository root, with the downloaded files in `build/review-$tag`, I run these checks. Any discrepancy needs investigation before publication.

```sh
(cd "build/review-$tag" && sha256sum -c SHA256SUMS) &&
python3 - "build/review-$tag" <<'PY'
from pathlib import Path
import sys
from zipfile import ZipFile

local = Path("build/release/assets")
remote = Path(sys.argv[1])
names = {"geos-plus4-" + kind + ".zip" for kind in ("rom32", "magic64", "magic128", "bootdisks")}
assert {p.name for p in remote.iterdir()} == names | {"SHA256SUMS"}
for name in names:
    with ZipFile(local / name) as expected, ZipFile(remote / name) as actual:
        assert actual.namelist() == expected.namelist(), name
        for member in expected.namelist():
            assert actual.read(member) == expected.read(member), member
PY
```

For a draft-only request I save the reviewed notes on the draft and stop there. For a public release I replace the generated body with the reviewed notes and publish the existing draft as Latest. I leave the workflow default unchanged. The following command requires publication authorization and the ID of the verified draft. It works with older versions of `gh` that lack `gh release edit`.

```sh
repo=ytmytm/geos-plus4
id=$(gh api "repos/$repo/releases" --jq ".[] | select(.tag_name == \"$tag\" and .draft) | .id")
test -n "$id" && gh api "repos/$repo/releases/$id" --jq '[.tag_name, .draft, .html_url]'
```

After confirming the intended tag and draft status, I publish and check the result.

```sh
test -n "$id" && test -s build/release/notes.md &&
gh api "repos/$repo/releases/$id" -X PATCH \
  -f body="$(cat build/release/notes.md)" -F draft=false -F prerelease=false -f make_latest=true \
  --jq '[.tag_name, .published_at, .html_url]' &&
gh api "repos/$repo/releases/latest" --jq '[.tag_name, .draft, .prerelease, .html_url, (.assets | length)]'
```

I confirm the tag, both flags set to false, the public link, the final notes and five attachments. I report the commit, release URL and any unverified hardware or test limitations.
