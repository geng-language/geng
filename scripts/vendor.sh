#!/usr/bin/env bash
# Clone the gren-lang repos Geng forks from, at pinned upstream commits, and
# cut the `geng` branch in each. DESIGN.md §9 item 1 / SEED.md step 1.
#
# `vendor/` is git-ignored: the forks are separate git repositories with their
# own history, and this script plus PINS is the only thing this repository
# records about them. Re-running it is safe — an existing checkout is left
# alone, and an existing `geng` branch is never moved.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
dest="$root/vendor/gren-lang"

# repo <TAB> pinned upstream commit (the fork point, on the repo's `main`)
pins="$root/scripts/vendor-pins.tsv"

mkdir -p "$dest"

while IFS=$'\t' read -r repo commit; do
    case "$repo" in ''|'#'*) continue ;; esac
    dir="$dest/$repo"

    if [ ! -d "$dir/.git" ]; then
        echo "==> cloning $repo"
        git clone "https://github.com/gren-lang/$repo.git" "$dir"
    fi

    have="$(git -C "$dir" rev-parse HEAD)"
    if [ "$have" != "$commit" ] && ! git -C "$dir" merge-base --is-ancestor "$commit" HEAD 2>/dev/null; then
        echo "==> fetching $repo for $commit"
        git -C "$dir" fetch origin
    fi

    if git -C "$dir" show-ref --verify --quiet refs/heads/geng; then
        echo "==> $repo: geng branch already exists, leaving it alone"
    else
        echo "==> $repo: cutting geng at $commit"
        git -C "$dir" branch geng "$commit"
    fi
done < "$pins"

echo
echo "Fork points:"
while IFS=$'\t' read -r repo commit; do
    case "$repo" in ''|'#'*) continue ;; esac
    printf '  %-16s %s\n' "$repo" "$(git -C "$dest/$repo" rev-parse --short geng)"
done < "$pins"
