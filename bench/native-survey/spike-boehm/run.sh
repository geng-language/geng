#!/usr/bin/env bash
# The M1a C spike's seven programs with geng_alloc as the bump arena (the
# spike's own) and as Boehm GC_malloc. Reads the C that ./harness/spike.py left
# in .spike-work/out/<program>/spike.c, so run that gate first.
#   bench/native-survey/build-boehm.sh && ./harness/spike.py
#   bench/native-survey/spike-boehm/run.sh
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../.." && pwd)
GC=$REPO/.harness-work/boehm
KERNEL=$REPO/harness/spike/kernel
WORK=$REPO/.harness-work/native-survey/spike-boehm
MEM="systemd-run --user --scope -p MemoryMax=8G -q"
mkdir -p "$WORK"
# The kernel with its MEMORY section (geng_heap_init / geng_alloc) cut out, so
# alloc_variants.c supplies it. Everything else is byte-for-byte the gate's.
awk '/^#define GENG_HEAP_BYTES/{skip=1} /^\/\* STRINGS \*\//{skip=0} !skip' \
    "$KERNEL/geng_kernel.c" > "$WORK/geng_kernel_noalloc.c"
OPT=${OPT:--O2}
printf "%-20s %-7s %-4s %9s %9s %s\n" program alloc ok "wall_s" "maxrss_kB" "counters"
for dir in "$REPO"/.spike-work/out/*/; do
  p=$(basename "$dir")
  for v in BUMP GC; do
    bin=$WORK/$p.$v
    $MEM gcc -std=c11 $OPT -I"$dir" -I"$KERNEL" -I"$GC/include" -DGENG_ALLOC_$v \
      -o "$bin" "$dir/spike.c" "$WORK/geng_kernel_noalloc.c" "$HERE/alloc_variants.c" \
      "$GC/lib/libgc.a" -lpthread
    best=""; rss=""
    for i in 1 2 3 4 5; do
      out=$(GENG_ALLOC_REPORT=1 $MEM /usr/bin/time -f "TIME %e %M" "$bin" 2>&1 >/dev/null)
      t=$(echo "$out" | awk '/^TIME/{print $2}'); r=$(echo "$out" | awk '/^TIME/{print $3}')
      c=$(echo "$out" | grep '^allocs' || true)
      if [ -z "$best" ] || awk "BEGIN{exit !($t < $best)}"; then best=$t; rss=$r; fi
    done
    got=$($MEM "$bin"); ok=no; [ "$got" = "$(cat "$REPO/harness/spike/$p/expected")" ] && ok=yes
    printf "%-20s %-7s %-4s %9s %9s %s\n" "$p" "$v" "$ok" "$best" "$rss" "$c"
  done
done
