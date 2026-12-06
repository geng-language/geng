#!/usr/bin/env bash
# List what upstream has committed that the vendored forks have not taken.
#
# Every forked checkout under `vendor/` (`gren-lang/*`, and any other row with a
# backup column) is a `geng` branch cut from
# upstream's `main`. The M1b close-out rewrites upstream's files as it goes
# (kernel JavaScript becomes `src/Ext` files, `m1b-extern.md` §H16, §H17), and
# a fix upstream makes to a file the fork has rewritten no longer merges: it has
# to be read and carried by hand. That is cheap while the drift is a few
# commits and expensive once it is a year of them, so this is run before each
# close-out step, over the files that step touches.
#
# For each checkout it fetches `origin`, takes the merge base of `geng` and
# `origin/main` (not the pin in `vendor-pins.tsv`, which a later merge from
# upstream would leave behind), and lists every upstream commit past it with the
# files it touches, each marked by what the fork has done to it: `rewritten`
# (it no longer exists on `geng`, so a change to it is a hand port), `changed on
# geng too` (it will merge, or conflict), or `new upstream`.
#
# A commit that has been looked at and decided on goes in
# `scripts/upstream-seen.tsv`, with what was decided, and is not listed again.
# That is what makes the output "what is new", not "everything since the fork".
#
# Usage:
#   scripts/upstream-drift.sh                 every checkout, unseen commits
#   scripts/upstream-drift.sh core node       only these checkouts
#   scripts/upstream-drift.sh --path src/Crypto.geng --path src/Gren/Kernel core
#                                             only commits touching these paths
#   scripts/upstream-drift.sh --all           seen commits too, with their note
#   scripts/upstream-drift.sh --no-fetch      use the last fetch
#
# Exit status is 0 when nothing unseen is listed and 1 when something is, so a
# step can start with it. Fetching needs the network; it is `https`, so unlike
# `push.sh` it works from the sandbox.
set -uo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
pins="$root/scripts/vendor-pins.tsv"
seen="$root/scripts/upstream-seen.tsv"

fetch=1
show_all=0
paths=()
repos=()
while [ $# -gt 0 ]; do
    case "$1" in
        --no-fetch) fetch=0 ;;
        --all) show_all=1 ;;
        --path) shift; paths+=("$1") ;;
        -h|--help) sed -n '2,34p' "${BASH_SOURCE[0]}" | sed 's/^# \?//'; exit 0 ;;
        -*) echo "unknown argument: $1" >&2; exit 2 ;;
        *) repos+=("$1") ;;
    esac
    shift
done

# The upstream checkouts are PINS' bare names, which are `gren-lang`'s, and any
# owner/repo row with a backup column, which is someone else's project forked
# (none since `blaix/gren-effectful-tests` left, releasing.md §RL17). An owner/repo row without one is the user's
# own repository and has no upstream to drift from.
mapfile -t all_repos < <(grep -v '^#' "$pins" | awk -F'\t' '$1 !~ /\// || $3 != "" { print $1 }')
if [ ${#repos[@]} -eq 0 ]; then
    repos=("${all_repos[@]}")
fi

# seen_note <repo> <sha>: the note recorded for a commit, or nothing.
seen_note() {
    [ -f "$seen" ] || return 0
    awk -F'\t' -v r="$1" -v s="$2" '$1 == r && index(s, $2) == 1 { print $3; exit }' "$seen"
}

unseen_total=0
for repo in "${repos[@]}"; do
    case "$repo" in
        */*) dir="$root/vendor/$repo" ;;
        *) dir="$root/vendor/gren-lang/$repo" ;;
    esac
    if [ ! -d "$dir/.git" ]; then
        printf '== %s: no checkout at %s\n' "$repo" "$dir"
        continue
    fi
    if [ "$fetch" = 1 ] && ! git -C "$dir" fetch -q origin 2>/dev/null; then
        printf '== %s: fetching origin failed; using the last fetch\n' "$repo"
    fi
    base="$(git -C "$dir" merge-base geng origin/main 2>/dev/null)"
    if [ -z "$base" ]; then
        printf '== %s: no merge base between geng and origin/main\n' "$repo"
        continue
    fi

    mapfile -t commits < <(git -C "$dir" rev-list --reverse --no-merges "$base..origin/main" -- "${paths[@]}")
    listed=0
    out=""
    for sha in "${commits[@]}"; do
        note="$(seen_note "$repo" "$sha")"
        if [ -n "$note" ] && [ "$show_all" = 0 ]; then
            continue
        fi
        listed=$((listed + 1))
        [ -z "$note" ] && unseen_total=$((unseen_total + 1))
        out+="$(git -C "$dir" log -1 --format='  %h %ad %s' --date=short "$sha")"$'\n'
        if [ -n "$note" ]; then
            out+="      seen: $note"$'\n'
        fi
        while IFS= read -r file; do
            [ -z "$file" ] && continue
            if ! git -C "$dir" cat-file -e "$base:$file" 2>/dev/null; then
                out+="      $file  (new upstream)"$'\n'
            elif ! git -C "$dir" cat-file -e "geng:$file" 2>/dev/null; then
                out+="      $file  (rewritten: not on geng, so a hand port)"$'\n'
            elif ! git -C "$dir" diff --quiet "$base" geng -- "$file"; then
                out+="      $file  (changed on geng too)"$'\n'
            else
                out+="      $file"$'\n'
            fi
        done < <(git -C "$dir" diff-tree --no-commit-id --name-only -r "$sha" -- "${paths[@]}")
    done

    total=${#commits[@]}
    printf '== %s: %d upstream commit(s) past %s, %d listed\n' "$repo" "$total" "$(git -C "$dir" rev-parse --short "$base")" "$listed"
    printf '%s' "$out"
done

if [ "$unseen_total" -gt 0 ]; then
    printf '\n%d unseen. Decide on each, then record it in scripts/upstream-seen.tsv.\n' "$unseen_total"
    exit 1
fi
exit 0
