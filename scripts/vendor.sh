#!/usr/bin/env bash
# Clone the gren-lang repos Geng forks from, at pinned upstream commits, and
# cut the `geng` branch in each. DESIGN.md §9 item 1 / SEED.md step 1.
#
# `vendor/` is git-ignored: the forks are separate git repositories with their
# own history, and this script plus PINS is the only thing this repository
# records about them. Re-running it is safe — an existing checkout is left
# alone, and an existing `geng` branch is never moved.
#
# A repo whose `geng` branch has work on it names a backup remote in the third
# column of PINS. That work exists in no other place — not here, not upstream —
# so where a backup is named this script restores `geng` from it rather than
# cutting an empty branch at the fork point.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
dest="$root/vendor/gren-lang"

# repo <TAB> pinned upstream commit (the fork point, on the repo's `main`)
#            <TAB> backup remote URL, for repos with commits on `geng`
pins="$root/scripts/vendor-pins.tsv"

# The name given to the backup remote in each checkout.
backup_remote="gilramir"

mkdir -p "$dest"

declare -A geng_from

while IFS=$'\t' read -r repo commit backup; do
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

    if [ -n "$backup" ]; then
        if git -C "$dir" remote get-url "$backup_remote" >/dev/null 2>&1; then
            git -C "$dir" remote set-url "$backup_remote" "$backup"
        else
            echo "==> $repo: adding remote $backup_remote -> $backup"
            git -C "$dir" remote add "$backup_remote" "$backup"
        fi
    fi

    if git -C "$dir" show-ref --verify --quiet refs/heads/geng; then
        echo "==> $repo: geng branch already exists, leaving it alone"
        geng_from[$repo]="already here"
    elif [ -n "$backup" ] \
        && git -C "$dir" fetch --quiet "$backup_remote" 2>/dev/null \
        && git -C "$dir" show-ref --verify --quiet "refs/remotes/$backup_remote/geng"; then
        echo "==> $repo: restoring geng from $backup_remote"
        git -C "$dir" branch --track geng "$backup_remote/geng"
        geng_from[$repo]="$backup_remote"
        if ! git -C "$dir" merge-base --is-ancestor "$commit" geng; then
            echo "!!! $repo: the restored geng does not descend from the pinned"
            echo "!!! fork point $commit. PINS and the backup disagree; one of"
            echo "!!! them is stale."
        fi
    else
        if [ -n "$backup" ]; then
            echo "!!! $repo: cannot reach $backup_remote ($backup)."
            echo "!!! Cutting an EMPTY geng at the fork point instead. This repo"
            echo "!!! has commits on geng that live nowhere else — do not commit"
            echo "!!! onto this branch until the backup has been restored."
            geng_from[$repo]="pin — BACKUP UNREACHABLE"
        else
            geng_from[$repo]="pin"
        fi
        echo "==> $repo: cutting geng at $commit"
        git -C "$dir" branch geng "$commit"
    fi
done < "$pins"

echo
echo "Fork points:"
while IFS=$'\t' read -r repo commit backup; do
    case "$repo" in ''|'#'*) continue ;; esac
    printf '  %-16s %-10s %s\n' \
        "$repo" \
        "$(git -C "$dest/$repo" rev-parse --short geng)" \
        "${geng_from[$repo]}"
done < "$pins"
