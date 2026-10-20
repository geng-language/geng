#!/usr/bin/env bash
# The narrow-inliner survey's micro-workloads (D660): bench/js-languages'
# programs built once for each column, each `name:VAR=value,...` (settings for
# the build; GENG_BIN may name a prototype compiler), with stock Gren and
# plain JavaScript beside them. A round is (best wall time - best time of
# Base) / rounds, as bench/js-languages/run.sh measures it.
#
#   ./languages.sh RUNS default 'match:GENG_CORE_PASSES=…' …
set -uo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
here="$root/bench/js-languages"
runs="$1"; shift
rounds=20
workloads=(Base Fib MapSum SplitCount WordCount)
export PATH="$root/.devbox/nix/profile/default/bin:$PATH"
app="$root/vendor/gren-lang/compiler/app"
work="$root/.harness-work/js-inline-languages"
cols=()
for spec in "$@"; do
  name="${spec%%:*}"; settings=""; [ "$spec" != "$name" ] && settings="${spec#*:}"
  cols+=("$name"); rm -rf "$work/$name"; mkdir -p "$work/$name"; cp -r "$here/geng/src" "$here/geng/geng.toml" "$work/$name/"
  for w in "${workloads[@]}"; do
    (cd "$work/$name" && env GENG_BIN="${GENG_BIN:-$root/vendor/gren-lang/compiler/geng}" GENG_CORE="$root/vendor/gren-lang/core" $(echo "$settings" | tr ',' ' ' | sed 's/;/,/g') \
      node "$app" make "$w" --output="app-$w" >/dev/null) || exit 1
  done
done
for w in "${workloads[@]}"; do (cd "$here/stock" && env -u GREN_BIN -u GENG_BIN gren make "$w" --output="app-$w" >/dev/null) || exit 1; done
cols+=(stock plain)
cmd() {
  case "$1" in
    stock) echo "node $here/stock/app-$2" ;;
    plain) echo "node $here/plain/ref.js $2" ;;
    *) echo "node $work/$1/app-$2" ;;
  esac
}
capped() { systemd-run --user --scope -q -p MemoryMax=4G -p MemorySwapMax=0 "$@"; }
best() {
  local b=
  for _ in $(seq "$runs"); do
    local s e; s=$(date +%s%N); capped "$@" >/dev/null; e=$(date +%s%N)
    local d=$(( (e - s) / 1000 ))
    if [ -z "$b" ] || [ "$d" -lt "$b" ]; then b=$d; fi
  done
  echo "$b"
}
declare -A base
for c in "${cols[@]}"; do
  for w in "${workloads[@]}"; do
    out=$($(cmd "$c" "$w")); ref=$($(cmd plain "$w"))
    [ "$out" = "$ref" ] || { echo "!! $c $w answered $out, plain answered $ref"; exit 1; }
  done
  base[$c]=$(best $(cmd "$c" Base))
done
printf "%-11s" workload; printf " %10s" "${cols[@]}"; echo "   (ms per round)"
for w in "${workloads[@]:1}"; do
  printf "%-11s" "$w"
  for c in "${cols[@]}"; do t=$(best $(cmd "$c" "$w")); printf " %10s" "$(echo "scale=1; ($t - ${base[$c]}) / 1000 / $rounds" | bc)"; done
  echo
done
