#!/usr/bin/env bash
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../.." && pwd)
W=$REPO/.harness-work/native-survey/int-ub
MEM="systemd-run --user --scope -p MemoryMax=8G -q"
mkdir -p "$W"
for cc in gcc clang; do
  for w in "-DT=int32_t -DU=uint32_t -DW=32" "-DT=int64_t -DU=uint64_t -DW=64"; do
    $MEM $cc -std=c11 -O2 $w -o "$W/opbench.$cc" "$HERE/opbench.c" "$HERE/opbench_ext.c"
    echo "== $cc -O2 $w"; $MEM "$W/opbench.$cc"
  done
done
