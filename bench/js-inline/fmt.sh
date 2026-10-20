#!/usr/bin/env bash
# The narrow-inliner survey's formatter timing (D660, D487's 12%): `geng fmt
# --check` over core's src and the compiler's own, 76 files and 1.5 MB, with
# each front-end bundle named, RUNS times interleaved (default 5), best and
# worst in ms. Every bundle has to print the same report.
#
#   ./fmt.sh app-default app-match48 ...   (paths to bundles)
set -uo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
export PATH="$root/.devbox/nix/profile/default/bin:$PATH"
runs="${RUNS:-5}"
mapfile -t files < <(cd "$root/vendor/gren-lang" && find core/src compiler/src \( -name '*.gren' -o -name '*.geng' \) | sort | sed "s#^#$root/vendor/gren-lang/#")
declare -A best worst
ref=
for app in "$@"; do
  out=$(GENG_BIN="$root/vendor/gren-lang/compiler/geng" node "$app" fmt --check "${files[@]}" 2>&1)
  if [ -z "$ref" ]; then ref=$out; elif [ "$out" != "$ref" ]; then echo "!! $app reports differently"; exit 1; fi
done
for _ in $(seq "$runs"); do
  for app in "$@"; do
    s=$(date +%s%N)
    systemd-run --user --scope -q -p MemoryMax=4G -p MemorySwapMax=0 env GENG_BIN="$root/vendor/gren-lang/compiler/geng" node "$app" fmt --check "${files[@]}" >/dev/null 2>&1
    e=$(date +%s%N); d=$(( (e - s) / 1000000 ))
    if [ -z "${best[$app]:-}" ] || [ "$d" -lt "${best[$app]}" ]; then best[$app]=$d; fi
    if [ -z "${worst[$app]:-}" ] || [ "$d" -gt "${worst[$app]}" ]; then worst[$app]=$d; fi
  done
done
echo "${#files[@]} files"
for app in "$@"; do printf "%-40s %6s–%s ms\n" "$(basename "$app")" "${best[$app]}" "${worst[$app]}"; done
