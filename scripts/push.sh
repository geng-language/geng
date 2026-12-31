#!/usr/bin/env bash
# Push every repository this project has commits in, for backup.
#
# The work is spread over several git repositories that are not submodules and
# do not know about each other: this one (the branch checked out, and the
# others `branches` names below), the vendored forks under `vendor/`,
# puritty, the Story Point Saloon, Oh No! Type! and the project's web site.
# `~/prj/gren-bug-reports`, the standalone upstream reproductions, is pushed by
# hand and is not listed here. `scripts/vendor.sh` can rebuild a
# vendored checkout from its backup remote, but only if the backup has the
# commits — until they are pushed, a `geng` branch exists on exactly one
# machine. This script is how they get there.
#
# It does not commit, does not merge, does not force, and never touches `main`
# in a vendored checkout. Everything it does is `git push <remote> <branch>`.
#
# Usage:
#   scripts/push.sh              push everything that is behind
#   scripts/push.sh --dry-run    say what it would push, and push nothing
#   scripts/push.sh --no-siblings   skip the repositories outside this one
#
# Needs an ssh agent: every remote here is `git@github.com:`. If pushes fail
# with "Permission denied (publickey)", run `ssh-add` first — that is the usual
# reason this cannot be run from inside a sandbox.
set -uo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
pins="$root/scripts/vendor-pins.tsv"
backup_remote="gilramir"

# Repositories outside this checkout that are part of the same work. They are
# ordinary clones with an `origin` the user owns, so the branch they are on is
# what gets pushed, and for puritty the branches `puritty_branches` names below
# as well. puritty, the Story Point Saloon and Oh No! Type!, whose
# apps are built against this repository's compiler, and the site, geng-language.github.io,
# whose pages document it, and packages.geng-lang.org, the standard library's
# documentation, and ghidra-geng, the Ghidra analyzer that reads what
# `geng make --symbols` writes; `scripts/pull.sh` pulls the same list.
# This repository's branches beside the one checked out, pushed by name: the
# 0.1.x releases' `0.1_fixes` (`releasing.md` §RL23 on that branch, Dgmk113).
# `terminal` was one until it went into `main` (`m4-terminal.md` §TU44). A
# branch is listed here rather than every local branch pushed, so that a
# scratch branch never goes out by accident.
branches=("0.1_fixes")

# puritty's, likewise: pushed whichever of its branches is checked out.
puritty_branches=("main" "proofs" "android")

siblings=("$HOME/prj/puritty" "$HOME/prj/story-point-saloon" "$HOME/prj/ohnotype" "$HOME/prj/geng-language.github.io" "$HOME/prj/packages.geng-lang.org" "$HOME/prj/ghidra-geng")

dry_run=0
do_siblings=1
for arg in "$@"; do
    case "$arg" in
        --dry-run) dry_run=1 ;;
        --no-siblings) do_siblings=0 ;;
        -h|--help) sed -n '2,24p' "${BASH_SOURCE[0]}" | sed 's/^# \?//'; exit 0 ;;
        *) echo "unknown argument: $arg" >&2; exit 2 ;;
    esac
done

pushed=0
skipped=0
failed=0
dirty=()

say() { printf '%s\n' "$*"; }

# push <dir> <remote> <branch> <label> [not-checked-out]
push_branch() {
    local dir="$1" remote="$2" branch="$3" label="$4" elsewhere="${5:-}"

    # A branch that is not the one checked out has no working tree here to be
    # dirty: its own (a worktree, for `0.1_fixes`) is not what is pushed.
    if [ -z "$elsewhere" ] && [ -n "$(git -C "$dir" status --porcelain)" ]; then
        dirty+=("$label")
    fi

    local ahead
    ahead="$(git -C "$dir" rev-list --count "$remote/$branch..$branch" 2>/dev/null)"
    if [ -z "$ahead" ]; then
        # No remote-tracking ref for it yet — either never pushed, or the
        # remote has never been fetched. Either way, ask the remote itself
        # rather than guess, so that "nothing to do" is never a false negative.
        local remote_sha local_sha ls_out ls_rc
        ls_out="$(git -C "$dir" ls-remote "$remote" "refs/heads/$branch" 2>&1)"
        ls_rc=$?
        if [ "$ls_rc" != 0 ]; then
            # Could not ask. Do not call that "not pushed yet" — an ssh agent
            # that is not running would otherwise read as an empty remote.
            printf '  %-30s CANNOT REACH %s:\n' "$label" "$remote"
            printf '%s\n' "$ls_out" | sed 's/^/      /'
            failed=$((failed + 1))
            return
        fi
        remote_sha="$(printf '%s' "$ls_out" | cut -f1)"
        if [ -z "$remote_sha" ]; then
            ahead="new"
        else
            local_sha="$(git -C "$dir" rev-parse "$branch")"
            if [ "$remote_sha" = "$local_sha" ]; then
                ahead=0
            else
                ahead="?"
            fi
        fi
    fi

    if [ "$ahead" = "0" ]; then
        printf '  %-30s %s\n' "$label" "up to date"
        skipped=$((skipped + 1))
        return
    fi

    local what
    case "$ahead" in
        new) what="branch is not on the remote yet" ;;
        \?)  what="differs from the remote" ;;
        *)   what="$ahead commit(s) to push" ;;
    esac

    if [ "$dry_run" = 1 ]; then
        printf '  %-30s WOULD PUSH — %s\n' "$label" "$what"
        pushed=$((pushed + 1))
        return
    fi

    printf '  %-30s pushing — %s\n' "$label" "$what"
    # `-u` so the next run can answer from the remote-tracking ref instead of
    # reaching the network. Never `--force`: if the remote has diverged, this
    # is meant to fail and be looked at.
    if git -C "$dir" push -u "$remote" "$branch:$branch" >/dev/null 2>&1; then
        printf '  %-30s pushed\n' ""
        pushed=$((pushed + 1))
    else
        printf '  %-30s FAILED:\n' ""
        git -C "$dir" push -u "$remote" "$branch:$branch" 2>&1 | sed 's/^/      /'
        failed=$((failed + 1))
    fi
}

# push_named <dir> <label> <branch>...: the branch checked out, and then each
# named one that is not it.
push_named() {
    local dir="$1" label="$2" current branch
    shift 2
    current="$(git -C "$dir" rev-parse --abbrev-ref HEAD)"
    push_branch "$dir" origin "$current" "$label"
    for branch in "$@"; do
        [ "$branch" = "$current" ] && continue
        if ! git -C "$dir" show-ref --verify --quiet "refs/heads/$branch"; then
            printf '  %-30s no such branch here\n' "$label $branch"
            continue
        fi
        push_branch "$dir" origin "$branch" "$label $branch" not-checked-out
    done
}

say "This repository"
push_named "$root" geng-lang "${branches[@]}"

say
say "Vendored checkouts with work on their branch (geng, or main for a separate package)"
while IFS=$'\t' read -r slug commit backup branch; do
    case "$slug" in ''|'#'*) continue ;; esac
    branch="${branch:-geng}"
    [ "$backup" = "-" ] && backup=""
    case "$slug" in
        */*) owner="${slug%%/*}"; repo="${slug##*/}" ;;
        *)   owner="gren-lang";   repo="$slug" ;;
    esac
    dir="$root/vendor/$owner/$repo"

    [ -d "$dir/.git" ] || { printf '  %-30s no checkout — run scripts/vendor.sh\n' "$owner/$repo"; continue; }
    git -C "$dir" show-ref --verify --quiet refs/heads/$branch \
        || { printf '  %-30s no %s branch\n' "$owner/$repo" "$branch"; continue; }

    # A fork whose geng is still the pinned fork point has nothing of its own
    # to lose, so it needs no backup remote and is not a gap. A repository the
    # user owns is asked instead, since its pin can be a commit made here and
    # never pushed: terminal's first commit was (m4-terminal.md, Dgmk115).
    if { [ "$owner" = "gren-lang" ] || [ -n "$backup" ]; } \
        && [ "$(git -C "$dir" rev-list --count "$commit..$branch")" = "0" ]; then
        printf '  %-30s nothing on %s\n' "$owner/$repo" "$branch"
        skipped=$((skipped + 1))
        continue
    fi

    # An empty backup column means one of two things, and which one depends on
    # who owns the repository. A `gren-lang` fork has no home of its own — its
    # `geng` work exists only here until it is pushed to the backup — so a
    # missing remote is a real gap. A repository the *user* owns pushes `geng`
    # to its own `origin`, which is what `vendor-pins.tsv`'s header has always
    # said; the check just never ran on one, because no user-owned checkout had
    # work past its pin until `gren-format-lib` did (2026-09-07).
    if [ -z "$backup" ]; then
        if [ "$owner" = "gren-lang" ]; then
            printf '  %-30s !! %s commit(s) on %s and NO BACKUP REMOTE in\n' \
                "$owner/$repo" "$(git -C "$dir" rev-list --count "$commit..$branch")" "$branch"
            printf '  %-30s !! scripts/vendor-pins.tsv. Add one, or this work\n' ""
            printf '  %-30s !! exists only on this machine.\n' ""
            failed=$((failed + 1))
            continue
        fi

        push_branch "$dir" origin "$branch" "$owner/$repo"
        continue
    fi

    if ! git -C "$dir" remote get-url "$backup_remote" >/dev/null 2>&1; then
        printf '  %-30s remote %s missing — run scripts/vendor.sh\n' "$owner/$repo" "$backup_remote"
        failed=$((failed + 1))
        continue
    fi

    push_branch "$dir" "$backup_remote" "$branch" "$owner/$repo"
done < "$pins"

if [ "$do_siblings" = 1 ]; then
    say
    say "Related repositories outside this one"
    for dir in "${siblings[@]}"; do
        if [ ! -d "$dir/.git" ]; then
            printf '  %-30s not present, skipped\n' "$(basename "$dir")"
            continue
        fi
        named=()
        [ "$(basename "$dir")" = puritty ] && named=("${puritty_branches[@]}")
        push_named "$dir" "$(basename "$dir")" "${named[@]}"
    done
fi

say
if [ "${#dirty[@]}" -gt 0 ]; then
    say "Uncommitted changes, which a push does not back up:"
    for d in "${dirty[@]}"; do say "  $d"; done
    say
fi

if [ "$dry_run" = 1 ]; then
    say "$pushed would be pushed, $skipped already up to date, $failed cannot be."
else
    say "$pushed pushed, $skipped already up to date, $failed failed."
fi

[ "$failed" = 0 ]
