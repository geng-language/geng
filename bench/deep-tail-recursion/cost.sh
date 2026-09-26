#!/usr/bin/env bash
#   ./cost.sh [ROOT ...]
#
# The candidate rewrite's cost, as Cost.geng writes it by hand: each variant
# built for node and the BEAM and run RUNS times (default 6), the median and the
# range of the wall-clock seconds printed. Nothing else should be running.
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$here/../.."
export PATH="$root/.devbox/nix/profile/default/bin:$PATH"
export GENG_BIN="$root/vendor/gren-lang/compiler/geng"
export GENG_CORE="$root/vendor/gren-lang/core"
app="$root/vendor/gren-lang/compiler/app"
runs=${RUNS:-6}
roots=("$@")
[ ${#roots[@]} -gt 0 ] || roots=(CostPairOriginal CostPairIndexed CostAccOriginal CostAccIndexed CostAccSum)
for m in "${roots[@]}"; do
  (cd "$here/js" && node "$app" make "$m" --output="app-$m" >/dev/null) || exit 1
  (cd "$here/beam" && node "$app" make "$m" --output="app-$m" >/dev/null) || exit 1
done
for m in "${roots[@]}"; do
  for side in js beam; do
    case $side in js) cmd=(node "$here/js/app-$m") ;; beam) cmd=(escript "$here/beam/app-$m") ;; esac
    times=()
    for _ in $(seq "$runs"); do
      s=$(date +%s.%N)
      systemd-run --user --scope -q -p MemoryMax=4G "${cmd[@]}" >/dev/null || { echo "$m $side failed"; exit 1; }
      e=$(date +%s.%N)
      times+=("$(echo "$e - $s" | bc)")
    done
    printf '%s\n' "${times[@]}" | sort -n | awk -v m="$m" -v s="$side" '
      { t[NR] = $1 } END { med = (NR % 2) ? t[(NR + 1) / 2] : (t[NR / 2] + t[NR / 2 + 1]) / 2;
        printf "%-18s %-5s median %6.2f s  range %6.2f-%6.2f\n", m, s, med, t[1], t[NR] }'
  done
done
