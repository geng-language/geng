#!/usr/bin/env bash
# Bring every repository this project builds from up to what its remote holds:
# `scripts/push.sh`'s mirror, for a second machine.
#
# Covers this repository, every vendored checkout in `vendor-pins.tsv`, and the
# sibling repositories below. For each it fetches the remote `push.sh` pushes
# to (a fork's backup remote, or `origin` for a repository the user owns), and
# fast-forwards the branch a build reads: `geng` in a vendored checkout, the
# current branch elsewhere.
#
# It never merges, rebases, resets or discards. A checkout with uncommitted
# changes is left alone, and so is one whose branch has commits its remote
# does not: both are reported, to be looked at by hand. A vendored checkout on
# a branch other than `geng` is switched to `geng` when it is clean, since the
# fork's build reads the working tree (`scripts/vendor.sh`'s header).
#
# A vendored repository with no work of its own on `geng` (nothing past its
# pin) has no `geng` on any remote; its `geng` is fast-forwarded to the pin, so
# a pin moved in `vendor-pins.tsv` is followed.
#
# It runs `scripts/vendor.sh` first, which clones what is missing and cuts or
# restores `geng` where there is none, and never moves an existing `geng`.
#
# Usage:
#   scripts/pull.sh              fast-forward everything that is behind
#   scripts/pull.sh --dry-run    fetch, and say what it would do
#   scripts/pull.sh --no-siblings   skip the repositories outside this one
set -uo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
pins="$root/scripts/vendor-pins.tsv"
backup_remote="gilramir"

# Repositories outside this checkout that a build uses: puritty, the Story
# Point Saloon and Oh No! Type!, whose apps are built against this
# repository's compiler, and
# the site, geng-language.github.io, whose pages document it, and
# packages.geng-lang.org, the standard library's documentation; and geng-nightly,
# which runs the gates on beelink1. Ordinary clones;
# their current branch is what is pulled.
siblings=("$HOME/prj/puritty" "$HOME/prj/story-point-saloon" "$HOME/prj/ohnotype" "$HOME/prj/geng-language.github.io" "$HOME/prj/packages.geng-lang.org" "$HOME/prj/geng-nightly")

dry_run=0
do_siblings=1
for arg in "$@"; do
    case "$arg" in
        --dry-run) dry_run=1 ;;
        --no-siblings) do_siblings=0 ;;
        -h|--help) sed -n '2,27p' "${BASH_SOURCE[0]}" | sed 's/^# \?//'; exit 0 ;;
        *) echo "unknown argument: $arg" >&2; exit 2 ;;
    esac
done

moved=0
current=0
held=0

say() { printf '%s\n' "$*"; }

# forward <dir> <branch> <target ref> <label>: fast-forward <branch> to
# <target>, checked out or not, when it can be.
forward() {
    local dir="$1" branch="$2" target="$3" label="$4"
    local here behind ahead
    here="$(git -C "$dir" rev-parse --abbrev-ref HEAD)"

    if ! git -C "$dir" rev-parse --verify --quiet "$target" >/dev/null; then
        printf '  %-30s !! %s not found\n' "$label" "$target"
        held=$((held + 1))
        return
    fi
    behind="$(git -C "$dir" rev-list --count "$branch..$target")"
    ahead="$(git -C "$dir" rev-list --count "$target..$branch")"

    if [ "$behind" = 0 ]; then
        if [ "$ahead" = 0 ]; then
            printf '  %-30s up to date\n' "$label"
        else
            printf '  %-30s up to date; %s commit(s) not on the remote — scripts/push.sh\n' "$label" "$ahead"
        fi
        current=$((current + 1))
        return
    fi
    if [ "$ahead" != 0 ]; then
        printf '  %-30s !! diverged: %s commit(s) here, %s there; not touched\n' "$label" "$ahead" "$behind"
        held=$((held + 1))
        return
    fi
    if [ "$here" = "$branch" ] && [ -n "$(git -C "$dir" status --porcelain --untracked-files=no)" ]; then
        printf '  %-30s !! %s commit(s) behind, but has uncommitted changes; not touched\n' "$label" "$behind"
        held=$((held + 1))
        return
    fi

    if [ "$dry_run" = 1 ]; then
        printf '  %-30s WOULD FAST-FORWARD %s by %s commit(s)\n' "$label" "$branch" "$behind"
        moved=$((moved + 1))
        return
    fi
    if [ "$here" = "$branch" ]; then
        git -C "$dir" merge --ff-only --quiet "$target"
    else
        git -C "$dir" update-ref "refs/heads/$branch" "$(git -C "$dir" rev-parse "$target")"
    fi
    printf '  %-30s fast-forwarded %s by %s commit(s)\n' "$label" "$branch" "$behind"
    moved=$((moved + 1))
}

# fetch <dir> <remote> <label>: fetch, or say why it could not.
fetch() {
    local out
    if ! out="$(git -C "$1" fetch --quiet "$2" 2>&1)"; then
        printf '  %-30s !! cannot fetch %s:\n' "$3" "$2"
        printf '%s\n' "$out" | sed 's/^/      /'
        held=$((held + 1))
        return 1
    fi
}

if [ "$dry_run" = 0 ]; then
    say "Setting up what is missing (scripts/vendor.sh)"
    "$root/scripts/vendor.sh" >/dev/null || say "  !! scripts/vendor.sh failed; checkouts it did not reach are reported below"
    say
fi

say "This repository"
branch="$(git -C "$root" rev-parse --abbrev-ref HEAD)"
fetch "$root" origin "geng-lang" && forward "$root" "$branch" "origin/$branch" "geng-lang"

say
say "Vendored checkouts"
while IFS=$'\t' read -r slug commit backup branch; do
    case "$slug" in ''|'#'*) continue ;; esac
    branch="${branch:-geng}"
    [ "$backup" = "-" ] && backup=""
    case "$slug" in
        */*) owner="${slug%%/*}"; repo="${slug##*/}" ;;
        *)   owner="gren-lang";   repo="$slug" ;;
    esac
    dir="$root/vendor/$owner/$repo"
    label="$owner/$repo"

    [ -d "$dir/.git" ] || { printf '  %-30s !! no checkout — run scripts/vendor.sh\n' "$label"; held=$((held + 1)); continue; }
    git -C "$dir" show-ref --verify --quiet refs/heads/$branch \
        || { printf '  %-30s !! no %s branch — run scripts/vendor.sh\n' "$label" "$branch"; held=$((held + 1)); continue; }

    # where push.sh puts geng: the backup for a fork, origin for the user's own
    if [ -n "$backup" ]; then
        remote="$backup_remote"
    elif [ "$owner" = "gren-lang" ]; then
        remote=""
    else
        remote="origin"
    fi

    target=""
    if [ -n "$remote" ]; then
        if ! git -C "$dir" remote get-url "$remote" >/dev/null 2>&1; then
            printf '  %-30s !! remote %s missing — run scripts/vendor.sh\n' "$label" "$remote"
            held=$((held + 1))
            continue
        fi
        # a checkout that cannot be fetched is reported, not compared
        fetch "$dir" "$remote" "$label" || continue
        if git -C "$dir" show-ref --verify --quiet "refs/remotes/$remote/$branch"; then
            target="$remote/$branch"
        fi
    fi
    if [ -z "$target" ]; then
        # no geng on any remote: geng is the pin, which may have moved
        git -C "$dir" cat-file -e "$commit^{commit}" 2>/dev/null || git -C "$dir" fetch --quiet origin 2>/dev/null
        target="$commit"
    fi

    here="$(git -C "$dir" rev-parse --abbrev-ref HEAD)"
    if [ "$here" != "$branch" ]; then
        if [ -n "$(git -C "$dir" status --porcelain --untracked-files=no)" ]; then
            printf '  %-30s !! on %s with uncommitted changes, not %s; not touched\n' "$label" "$here" "$branch"
            held=$((held + 1))
            continue
        fi
        if [ "$dry_run" = 1 ]; then
            printf '  %-30s WOULD CHECK OUT %s (on %s)\n' "$label" "$branch" "$here"
        else
            git -C "$dir" checkout --quiet "$branch"
            printf '  %-30s checked out %s (was on %s)\n' "$label" "$branch" "$here"
        fi
    fi
    forward "$dir" "$branch" "$target" "$label"
done < "$pins"

if [ "$do_siblings" = 1 ]; then
    say
    say "Related repositories outside this one"
    for dir in "${siblings[@]}"; do
        label="$(basename "$dir")"
        if [ ! -d "$dir/.git" ]; then
            printf '  %-30s not present, skipped\n' "$label"
            continue
        fi
        branch="$(git -C "$dir" rev-parse --abbrev-ref HEAD)"
        fetch "$dir" origin "$label" && forward "$dir" "$branch" "origin/$branch" "$label"
    done
fi

say
if [ "$dry_run" = 1 ]; then
    say "$moved would move, $current up to date, $held held back."
else
    say "$moved moved, $current up to date, $held held back."
fi

[ "$held" = 0 ]
