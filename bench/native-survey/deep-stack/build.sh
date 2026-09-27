#!/usr/bin/env bash
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../.." && pwd)
GC=$REPO/.harness-work/boehm
WORK=$REPO/.harness-work/native-survey/deep-stack
mkdir -p "$WORK"
systemd-run --user --scope -p MemoryMax=8G -q gcc -std=c11 -O2 -Wall -Wno-dangling-pointer -I"$GC/include" \
  -o "$WORK/deep_stack" "$HERE/deep_stack.c" "$GC/lib/libgc.a" -lpthread
objdump -d --no-show-raw-insn "$WORK/deep_stack" | awk '/<count>:/,/^$/' > "$WORK/count.s"
objdump -d --no-show-raw-insn "$WORK/deep_stack" | awk '/<sum>:/,/^$/' > "$WORK/sum.s"
echo "$WORK/deep_stack"
