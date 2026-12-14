#!/usr/bin/env bash
# Stage a reviewed Actions build locally. All GitHub operations are read-only.
set -euo pipefail

if [[ $# != 2 || ! $1 =~ ^v[0-9]+(\.[0-9]+)+$ || ! $2 =~ ^[0-9]+$ ]]; then
    echo "Usage: $0 vMAJOR.MINOR RUN_ID" >&2
    exit 2
fi
tag=$1
run=$2
out=build/release-$tag
if [[ -n $(git status --porcelain) || -e $out ]]; then
    echo "Use a clean checkout and a fresh staging directory ($out)." >&2
    exit 1
fi
commit=$(git rev-parse HEAD)
metadata=$(gh api "repos/{owner}/{repo}/actions/runs/$run" \
    --jq '[.path, .event, .conclusion, .head_sha] | join(" ")')
case "$metadata" in
    ".github/workflows/build.yml push success $commit"|\
    ".github/workflows/build.yml workflow_dispatch success $commit") ;;
    *) echo "Expected a successful build.yml push or manual run for $commit, got $metadata" >&2
       exit 1 ;;
esac
repo=$(gh repo view --json url -q .url)
make release
mkdir "$out"
gh run download "$run" -D "$out/ci-artifacts"
python3 tools/release.py --stage "$out"
(cd "$out/assets" && sha256sum -c SHA256SUMS)
echo "$commit" > "$out/commit"
{
    sed -n '/^## What’s new/,/^### Starting GEOS/{ /^### Starting GEOS/d; p; }' docs/release.md |
        sed -E "s|\\]\\(([a-z-]+\\.md)|]($repo/blob/$tag/docs/\\1|g"
    echo "See [first boot]($repo/blob/$tag/README.md#first-boot) and [full release notes]($repo/blob/$tag/docs/release.md)."
} > "$out/notes.txt"
echo "Review $out/notes.txt and $out/assets before creating a draft."
