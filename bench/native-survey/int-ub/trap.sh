#!/usr/bin/env bash
# Runs trap.c at every row: raw C, then the Geng-guarded form.
REPO=$(cd "$(dirname "$0")/../../.." && pwd)
W=$REPO/.harness-work/native-survey/int-ub
mkdir -p "$W"
systemd-run --user --scope -p MemoryMax=8G -q gcc -std=c11 -O2 -o "$W/trap" "$(dirname "$0")/trap.c"
row() { out=$(systemd-run --user --scope -p MemoryMax=8G -q "$W/trap" "$@" 2>&1); rc=$?; sig=""; [ $rc -gt 128 ] && sig="($(kill -l $((rc-128))))"; printf "  %-45s -> %-22s exit=%s %s\n" "$*" "$out" $rc "$sig"; }
for mode in "" geng; do
  echo "== ${mode:-raw C}"
  row i32 div -2147483648 -1 $mode
  row i32 rem -2147483648 -1 $mode
  row i32 div 7 0 $mode
  row i32 rem 7 0 $mode
  row i64 div -9223372036854775808 -1 $mode
  row i64 rem -9223372036854775808 -1 $mode
  row i64 div 7 0 $mode
  row i64 rem 7 0 $mode
  row i32 div -7 2 $mode
  row i32 rem -7 2 $mode
done
