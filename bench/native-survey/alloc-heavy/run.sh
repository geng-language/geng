#!/usr/bin/env bash
# Allocation-heavy Low-shaped C under three geng_alloc bodies.
#   bench/native-survey/build-boehm.sh
#   bench/native-survey/alloc-heavy/run.sh            # all workloads
#   WORKLOADS="list tree" bench/native-survey/alloc-heavy/run.sh
# Columns: best-of-3 in-program seconds for the workload, ns per allocation,
# collections (GC_get_gc_no), heap size at exit, GC time
# (GC_get_full_gc_total_time, ms, all collections), max RSS and user+sys CPU
# from /usr/bin/time for the same run.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../.." && pwd)
GC=$REPO/.harness-work/boehm
WORK=$REPO/.harness-work/native-survey/alloc-heavy
MEM="systemd-run --user --scope -p MemoryMax=8G -q"
mkdir -p "$WORK"
for v in BUMP GC ATOMIC; do
  $MEM gcc -std=c11 -O2 -I"$GC/include" -DGENG_ALLOC_$v -o "$WORK/alloc_heavy.$v" \
    "$HERE/alloc_heavy.c" "$HERE/../spike-boehm/alloc_variants.c" "$GC/lib/libgc.a" -lpthread
done
export GENG_BUMP_BYTES=$((6 * 1024 * 1024 * 1024))
# name  binary  extra-env
CONFIGS=(
  "bump      BUMP   -"
  "gc        GC     -"
  "gc-par    GC     GENG_GC_PAR=1"
  "atomic    ATOMIC GENG_ATOMIC=1"
  "atomic-par ATOMIC GENG_ATOMIC=1 GENG_GC_PAR=1"
)
for w in ${WORKLOADS:-list tree closures records retain}; do
  for c in "${CONFIGS[@]}"; do
    read -r name v extra <<<"$c"; extra=${extra:-}
    [ "$extra" = "-" ] && extra=""
    best=""; line=""
    for i in 1 2 3; do
      out=$(env $extra $MEM /usr/bin/time -f "TIME rss_kB=%M user=%U sys=%S" "$WORK/alloc_heavy.$v" "$w" 2>&1)
      s=$(echo "$out" | sed -n 's/.*seconds=\([0-9.]*\).*/\1/p')
      if [ -z "$best" ] || awk "BEGIN{exit !($s < $best)}"; then best=$s; line=$(echo "$out" | tr '\n' ' '); fi
    done
    echo "$name: $line"
  done
done
