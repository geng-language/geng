#!/usr/bin/env bash
# Builds each root module on node (with the passes, and without them as
# geng-hs-nopasses does) and on the BEAM, and runs each under a memory cap,
# since the BEAM has no stack limit (the non-tail shape grows its heap).
#
#   ./run.sh [ROOT ...]     (default: every root; see README.md)
#
# A run that dies prints its last line of stderr after the lines it printed.
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$here/../.."
export PATH="$root/.devbox/nix/profile/default/bin:$PATH"
export GENG_BIN="$root/vendor/gren-lang/compiler/geng"
export GENG_CORE="$root/vendor/gren-lang/core"
app="$root/vendor/gren-lang/compiler/app"
roots=("$@")
[ ${#roots[@]} -gt 0 ] || roots=(Main Joins LocalSelf LocalPair LocalAcc LocalThree TopPair NonTail)
capped() { systemd-run --user --scope -q -p MemoryMax=4G -p MemorySwapMax=0 "$@"; }
for m in "${roots[@]}"; do
  (cd "$here/js" && node "$app" make "$m" --output="app-$m" >/dev/null) || exit 1
  (cd "$here/js" && GENG_CORE_PASSES=none node "$app" make "$m" --output="app-nopasses-$m" >/dev/null) || exit 1
  (cd "$here/beam" && node "$app" make "$m" --output="app-$m" >/dev/null) || exit 1
  for build in "js/app-$m" "js/app-nopasses-$m" "beam/app-$m"; do
    echo "## $build"
    case "$build" in
      js/*) cmd=(node "$here/$build") ;;
      beam/*) cmd=(escript "$here/$build") ;;
    esac
    capped timeout 300 "${cmd[@]}" 2>"$here/.stderr" || echo "!! exit $?: $(grep -m1 -E 'Error|error|killed|exception' "$here/.stderr" || tail -1 "$here/.stderr")"
  done
done
rm -f "$here/.stderr"
