#!/usr/bin/env bash
# pre-m3-js.md §JS1: builds geng/ with the default passes, which run the narrow
# `inlinematch` where the other targets run `inline` (D792, m3-js-inline.md),
# and again with the full `inline` (D487, §JS12),
# stock/ with published gren 0.6.6 and core 7.4.2, and times each workload
# beside plain/ref.js. A round is (best wall time - best time of Base) / rounds,
# so node's startup and building the text are not in it.
#
#   ./run.sh [RUNS]      (default 7 runs of each program, best taken)
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$here/../.."
runs="${1:-7}"
rounds=20
workloads=(Base Fib MapSum SplitCount WordCount)
export PATH="$root/.devbox/nix/profile/default/bin:$PATH"
app="$root/vendor/gren-lang/compiler/app"
for w in "${workloads[@]}"; do
  (cd "$here/geng" && GENG_BIN="$root/vendor/gren-lang/compiler/geng" GENG_CORE="$root/vendor/gren-lang/core" \
    node "$app" make "$w" --output="app-$w" >/dev/null) || exit 1
  (cd "$here/geng" && GENG_BIN="$root/vendor/gren-lang/compiler/geng" GENG_CORE="$root/vendor/gren-lang/core" \
    GENG_CORE_PASSES=specialize,foldspec,transient,arraypop,inline,float,mutual,case,tailcall node "$app" make "$w" --output="inline-$w" >/dev/null) || exit 1
  (cd "$here/stock" && env -u GREN_BIN -u GENG_BIN gren make "$w" --output="app-$w" >/dev/null) || exit 1
done
capped() { systemd-run --user --scope -q -p MemoryMax=4G -p MemorySwapMax=0 "$@"; }
best() {
  local b=
  for _ in $(seq "$runs"); do
    local s e
    s=$(date +%s%N); capped "$@" >/dev/null; e=$(date +%s%N)
    local d=$(( (e - s) / 1000 ))
    if [ -z "$b" ] || [ "$d" -lt "$b" ]; then b=$d; fi
  done
  echo "$b"
}
declare -A base
cols=(geng inline stock plain)
cmd() {
  case "$1" in
    geng) echo "node $here/geng/app-$2" ;;
    inline) echo "node $here/geng/inline-$2" ;;
    stock) echo "node $here/stock/app-$2" ;;
    plain) echo "node $here/plain/ref.js $2" ;;
  esac
}
for c in "${cols[@]}"; do
  # The answers have to agree before the times mean anything.
  for w in "${workloads[@]}"; do
    out=$($(cmd "$c" "$w")); ref=$($(cmd plain "$w"))
    [ "$out" = "$ref" ] || { echo "!! $c $w answered $out, plain answered $ref"; exit 1; }
  done
  base[$c]=$(best $(cmd "$c" Base))
done
printf "%-11s %10s %10s %10s %10s   (ms per round)\n" workload "${cols[@]}"
for w in "${workloads[@]:1}"; do
  row=()
  for c in "${cols[@]}"; do
    t=$(best $(cmd "$c" "$w"))
    row+=("$(echo "scale=1; ($t - ${base[$c]}) / 1000 / $rounds" | bc)")
  done
  printf "%-11s %10s %10s %10s %10s\n" "$w" "${row[@]}"
done
