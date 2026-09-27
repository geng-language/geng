#!/usr/bin/env bash
# The List Int cell at Low's layout (24 bytes: tag, padding, union) against a
# 16-byte one (-DGENG_LAYOUT_PACKED), under bump and Boehm, list and retain.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../.." && pwd)
GC=$REPO/.harness-work/boehm
WORK=$REPO/.harness-work/native-survey/alloc-heavy
MEM="systemd-run --user --scope -p MemoryMax=8G -q"
mkdir -p "$WORK"
export GENG_BUMP_BYTES=$((6 * 1024 * 1024 * 1024))
for layout in low packed; do
  flag=""; [ $layout = packed ] && flag=-DGENG_LAYOUT_PACKED
  for v in BUMP GC; do
    $MEM gcc -std=c11 -O2 $flag -I"$GC/include" -DGENG_ALLOC_$v -o "$WORK/layout.$layout.$v" \
      "$HERE/alloc_heavy.c" "$HERE/../spike-boehm/alloc_variants.c" "$GC/lib/libgc.a" -lpthread
    for w in list retain; do
      best=""; line=""
      for i in 1 2 3; do
        out=$($MEM /usr/bin/time -f "TIME rss_kB=%M" "$WORK/layout.$layout.$v" $w 2>&1 | tr '\n' ' ' | sed 's/sink=[-0-9]* //')
        s=$(echo "$out" | sed -n 's/.*seconds=\([0-9.]*\).*/\1/p')
        if [ -z "$best" ] || awk "BEGIN{exit !($s < $best)}"; then best=$s; line=$out; fi
      done
      echo "$layout $v: $line"
      if [ $v = GC ]; then
        out=$(GENG_GC_NO_INTERIOR=1 $MEM /usr/bin/time -f "TIME rss_kB=%M" "$WORK/layout.$layout.$v" $w 2>&1 | tr '\n' ' ' | sed 's/sink=[-0-9]* //')
        echo "$layout $v no-interior: $out"
      fi
    done
  done
done
