#!/usr/bin/env bash
# Stage a reviewed Actions build locally. All GitHub operations are read-only.
set -euo pipefail

if [[ $# != 2 || ! $1 =~ ^v[0-9]{8}$ || ! $2 =~ ^[0-9]+$ ]]; then
    echo "Usage: $0 vYYYYMMDD RUN_ID" >&2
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
if [[ "$metadata" != ".github/workflows/build.yml push success $commit" ]]; then
    echo "Expected a successful build.yml tag push for $commit, got $metadata" >&2
    exit 1
fi
repo=$(gh repo view --json url -q .url)
mkdir "$out"
python3 tools/release-notes.py "$tag" "$repo" > "$out/notes.txt"
make release
gh run download "$run" -D "$out/ci-artifacts"
python3 tools/release.py --stage "$out"
(cd "$out/assets" && sha256sum -c SHA256SUMS)
echo "$commit" > "$out/commit"
echo "Compare $out/notes.txt and $out/assets with the GitHub draft before publishing."
