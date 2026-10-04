#!/usr/bin/env bash
# docs/m3-memory.md §MM23: the two doors for a Process.Id, end to end, against
# the runtime before D574 (§MM24), which built B; its patches no longer apply. Builds
# four programs for the BEAM with the fork, then runs each on the runtime as
# built and on a copy patched by id_doors_patch.py, three times each, and
# prints the wall time and the peak resident set of every run.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../../.." && pwd)
work="$repo/.harness-work/id-doors"
export PATH="$repo/.devbox/nix/profile/default/bin:$PATH"
export GENG_BIN="$repo/vendor/gren-lang/compiler/geng" GENG_CORE="$repo/vendor/gren-lang/core"
cap() { systemd-run --user --scope -q -p MemoryMax=6G -p MemorySwapMax=0 -- timeout 300 "$@"; }

mkdir -p "$work/src"
cp "$here"/{Spawns,Sets,Bracketed,KilledLater,Kept}.geng "$work/src/"
cat > "$work/geng.toml" <<TOML
[application]
geng = "0.6.0 <= v < 0.7.0"
runtime = "beam"
target = "beam"

[dependencies]
"github.com/geng-language/beam" = "0.1.0 <= v < 0.2.0"

[sources]
"github.com/geng-language/beam" = { path = "$repo/packages/beam" }
TOML
cd "$work"
for p in Spawns Sets Bracketed KilledLater Kept; do
  l=$(echo $p | tr A-Z a-z)
  cap node "$repo/vendor/gren-lang/compiler/app" make $p --output=$l >/dev/null
  rm -rf $l.counted $l.walk
  cp -r $l.otp/ebin $l.counted
  cp $l.otp/src/geng_rt.erl $l.counted/
  python3 "$here/id_doors_patch.py" counted $l.counted/geng_rt.erl
  erlc -o $l.counted $l.counted/geng_rt.erl
  if [ -f $l.otp/src/ext/geng_table.erl ]; then
    cp -r $l.otp/ebin $l.walk
    cp $l.otp/src/ext/geng_table.erl $l.walk/
    python3 "$here/id_doors_patch.py" walk $l.walk/geng_table.erl
    erlc -o $l.walk $l.walk/geng_table.erl
  fi
done
run() {
  local dir=$1
  for i in 1 2 3; do
    s=$(date +%s.%N)
    out=$(cap python3 "$repo/harness/peak-resident.py" peak.kb erl -noshell -pa "$dir" -s geng_main main 2>&1 | sort | uniq -c | tr '\n' ' ')
    e=$(date +%s.%N)
    printf '  %-22s %5.2f s %4d MB  %s\n' "$dir" "$(echo "$e - $s" | bc)" $(( $(cat peak.kb) / 1024 )) "$out"
  done
}
for l in spawns bracketed killedlater kept; do run $l.otp/ebin; run $l.counted; done
for l in sets; do run $l.otp/ebin; run $l.walk; run $l.counted; done
