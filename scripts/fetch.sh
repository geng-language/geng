#!/usr/bin/env bash
# Fetch every repository `scripts/pull.sh` covers, and change nothing else:
# no branch moves, no checkout, no `scripts/vendor.sh`. It says, for each,
# whether its branch is up to date, behind (and would fast-forward), ahead
# (unpushed), or diverged, so the merge can be done afterwards by hand or by
# `scripts/pull.sh`.
#
# It is `scripts/pull.sh --dry-run`, kept as a script of its own so the two
# cannot drift apart.
#
# Usage:
#   scripts/fetch.sh                 fetch everything and report
#   scripts/fetch.sh --no-siblings   skip the repositories outside this one
set -uo pipefail

for arg in "$@"; do
    case "$arg" in
        --no-siblings) ;;
        -h|--help) sed -n '2,13p' "${BASH_SOURCE[0]}" | sed 's/^# \?//'; exit 0 ;;
        *) echo "unknown argument: $arg" >&2; exit 2 ;;
    esac
done

exec "$(dirname "${BASH_SOURCE[0]}")/pull.sh" --dry-run "$@"
