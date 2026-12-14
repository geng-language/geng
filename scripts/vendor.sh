#!/usr/bin/env bash
# Clone the repos Geng forks from, at pinned commits, and cut the `geng` branch
# in each. DESIGN.md §9 item 1 / SEED.md step 1.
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
#
# The first PINS column may be `owner/repo`; a bare `repo` means `gren-lang`.
# The two are not the same relationship and the pin does not mean the same
# thing in each (`docs/m1a-fmt.md` §F4):
#
#   * `gren-lang/*` — upstream is someone else's. The pin is a fork point on
#     their `main`, and `geng` diverges from it. Work on `geng` lives nowhere
#     but here, which is what the backup column is for.
#   * anything else — the owner is the user, so origin already holds the
#     history and `geng` is pushed there. The pin is a commit on that repo's own
#     `main`, and no backup column is needed.
#
# This script creates `geng` and never checks it out, which was harmless while
# every checkout was only read by a human. It is not any more: the fork's
# `geng.toml` names checkouts as `[sources]` paths — `gilramir/gren-format-lib`
# (`docs/m1a-fmt.md` §F9) and `gren-lang/compiler-common` (§F10) among them — and
# `core` is the checkout beside the compiler (D297), so the front-end is built
# from whatever those working trees hold. A
# checkout sitting on `main` would silently build `geng fmt` from unforked
# sources, so the summary prints the branch each checkout is actually on and
# says so when it is not `geng`.
#
# Since the fold (releasing.md §RL21, Dnene96), the seven gren-lang forks,
# gren-format-lib and gren-coverage-node are this tree's compiler/, std/ and
# tools/coverage, and PINS names only Gilbert's own libraries that are not
# folded: what follows about forks and backups no longer has a row to apply to.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
dest="$root/vendor"

# [owner/]repo <TAB> pinned commit (a fork point on upstream's `main`, or for a
#                    repo the user owns, a commit on its own `main`)
#                    <TAB> backup remote URL, for repos with commits on `geng`
pins="$root/scripts/vendor-pins.tsv"

# The name given to the backup remote in each checkout.
backup_remote="gilramir"

mkdir -p "$dest"

declare -A geng_from

while IFS=$'\t' read -r slug commit backup branch; do
    case "$slug" in ''|'#'*) continue ;; esac
    branch="${branch:-geng}"
    [ "$backup" = "-" ] && backup=""
    case "$slug" in
        */*) owner="${slug%%/*}"; repo="${slug##*/}" ;;
        *)   owner="gren-lang";   repo="$slug" ;;
    esac
    dir="$dest/$owner/$repo"

    # A repository the user owns is pushed to on its own `origin` (see the
    # header, and `scripts/push.sh`), so that origin has to be a URL a push can
    # use: ssh, not https. A `gren-lang/*` fork's origin is upstream and is
    # only ever fetched — https is right there, and the pushable remote is the
    # backup in the third column.
    # A fork is a `gren-lang` repository, or any other row with a backup
    # column: someone else's project, whose `geng` lives in Gilbert's fork of it
    # (there is none since `blaix/gren-effectful-tests` left, releasing.md
    # §RL17).
    if [ "$owner" = "gren-lang" ] || [ -n "$backup" ]; then
        origin_url="https://github.com/$owner/$repo.git"
    else
        origin_url="git@github.com:$owner/$repo.git"
    fi

    if [ ! -d "$dir/.git" ]; then
        echo "==> cloning $owner/$repo"
        mkdir -p "$(dirname "$dir")"
        git clone "$origin_url" "$dir"
    fi

    # An https origin on a repo the user owns cannot be pushed to; correct it
    # in place rather than only on a fresh clone, since these checkouts predate
    # the rule. A fork's origin is left exactly as it was found.
    if [ "$owner" != "gren-lang" ] && [ -z "$backup" ] \
        && [ "$(git -C "$dir" remote get-url origin)" != "$origin_url" ]; then
        echo "==> $slug: origin -> $origin_url"
        git -C "$dir" remote set-url origin "$origin_url"
    fi

    have="$(git -C "$dir" rev-parse HEAD)"
    if [ "$have" != "$commit" ] && ! git -C "$dir" merge-base --is-ancestor "$commit" HEAD 2>/dev/null; then
        echo "==> fetching $slug for $commit"
        git -C "$dir" fetch origin
    fi

    if [ -n "$backup" ]; then
        if git -C "$dir" remote get-url "$backup_remote" >/dev/null 2>&1; then
            git -C "$dir" remote set-url "$backup_remote" "$backup"
        else
            echo "==> $slug: adding remote $backup_remote -> $backup"
            git -C "$dir" remote add "$backup_remote" "$backup"
        fi
    fi

    # Where a lost `geng` is restored from, which is the same question the
    # backup column answers and has two answers. A `gren-lang/*` fork's `geng`
    # exists only in its backup remote. A repo the user owns keeps `geng` on
    # its own `origin` — there is no fork of one's own project — which is what
    # the header above says and what `scripts/push.sh` pushes to. Either way it
    # is a remote to fetch and track; only the name differs, and how loudly a
    # failure to reach it should read.
    # A separate package (releasing.md §RL21.8) is a Geng package of its own:
    # its work is its `main`, which a build reads, and it has no `geng`.
    if [ "$branch" != "geng" ]; then
        if ! git -C "$dir" show-ref --verify --quiet "refs/heads/$branch"; then
            git -C "$dir" fetch --quiet origin
            git -C "$dir" branch --track "$branch" "origin/$branch"
        fi
        geng_from[$slug]="its own $branch"
        continue
    fi
    if [ -n "$backup" ]; then
        restore_remote="$backup_remote"
    else
        restore_remote="origin"
    fi

    if git -C "$dir" show-ref --verify --quiet refs/heads/geng; then
        echo "==> $slug: geng branch already exists, leaving it alone"
        geng_from[$slug]="already here"
    elif git -C "$dir" fetch --quiet "$restore_remote" 2>/dev/null \
        && git -C "$dir" show-ref --verify --quiet "refs/remotes/$restore_remote/geng"; then
        echo "==> $slug: restoring geng from $restore_remote"
        git -C "$dir" branch --track geng "$restore_remote/geng"
        geng_from[$slug]="$restore_remote"
        if ! git -C "$dir" merge-base --is-ancestor "$commit" geng; then
            echo "!!! $slug: the restored geng does not descend from the pinned"
            echo "!!! commit $commit. PINS and $restore_remote disagree; one of"
            echo "!!! them is stale."
        fi
    else
        if [ -n "$backup" ]; then
            echo "!!! $slug: cannot reach $backup_remote ($backup)."
            echo "!!! Cutting an EMPTY geng at the fork point instead. This repo"
            echo "!!! has commits on geng that live nowhere else — do not commit"
            echo "!!! onto this branch until the backup has been restored."
            geng_from[$slug]="pin — BACKUP UNREACHABLE"
        else
            geng_from[$slug]="pin"
        fi
        echo "==> $slug: cutting geng at $commit"
        git -C "$dir" branch geng "$commit"
    fi
done < "$pins"

echo
echo "Fork points:"
off_branch=0
while IFS=$'\t' read -r slug commit backup branch; do
    case "$slug" in ''|'#'*) continue ;; esac
    branch="${branch:-geng}"
    [ "$backup" = "-" ] && backup=""
    case "$slug" in
        */*) owner="${slug%%/*}"; repo="${slug##*/}" ;;
        *)   owner="gren-lang";   repo="$slug" ;;
    esac
    head="$(git -C "$dest/$owner/$repo" rev-parse --abbrev-ref HEAD)"
    if [ "$head" != "$branch" ]; then
        head="$head  <-- not $branch"
        off_branch=1
    fi
    printf '  %-28s %-10s %-24s %s\n' \
        "$owner/$repo" \
        "$(git -C "$dest/$owner/$repo" rev-parse --short "$branch")" \
        "${geng_from[$slug]}" \
        "$head"
done < "$pins"

if [ "$off_branch" = 1 ]; then
    echo
    echo "!!! A checkout above is not on its branch. Builds read the working tree, so"
    echo "!!! that checkout's edits and its build output are not Geng's."
fi

# This tree's own submodules: toml-test's corpus, which `toml`'s suite reads
# while it runs and the generators of `toml` and `civil-time` read
# (releasing.md §RL16).
git -C "$root" submodule update --init
