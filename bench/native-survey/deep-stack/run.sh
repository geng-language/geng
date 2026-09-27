#!/usr/bin/env bash
# D19 prototype runs. ./build.sh first. Prints each run's stdout/stderr tail,
# exit code, max RSS and wall time.
set -uo pipefail
REPO=$(cd "$(dirname "$0")/../../.." && pwd)
B=$REPO/.harness-work/native-survey/deep-stack/deep_stack
MEM="systemd-run --user --scope -p MemoryMax=8G -q"
run() { echo "== $*"; $MEM /usr/bin/time -f "exit=%x rss_kB=%M wall=%e" env "$@" 2>&1 | grep -v '^$' | tail -4; }
case "${1:-all}" in
  count|all)
    for n in 1000000 10000000 30000000 40000000; do run GENG_STACK_MiB=1024 $B thread count $n; done ;;&
  sum|all)
    for n in 1000000 10000000 60000000 70000000 100000000; do run GENG_STACK_MiB=1024 $B thread sum $n; done
    run GENG_STACK_MiB=2048 $B thread sum 100000000 ;;&
  rlimit|all)
    for n in 10000000 70000000; do run GENG_STACK_MiB=1024 $B rlimit sum $n; done ;;&
  plain|all)
    run $B plain sum 1000000 ;;&
  gcdeep|all)
    for n in 0 1000 1000000 3000000 8000000; do run GENG_STACK_MiB=1024 $B thread gcdeep $n; done
    run GENG_STACK_MiB=3072 $B thread gcdeep 20000000
    for n in 1000000 9000000 20000000; do run $B plain gcflat $n; done
    for n in 1000000 8000000; do run GENG_STACK_MiB=1024 GENG_NO_CELLS=1 $B thread gcdeep $n; done
    run GENG_STACK_MiB=3072 GENG_NO_CELLS=1 $B thread gcdeep 25000000
    run GENG_STACK_MiB=1024 GENG_HIDE_POINTERS=1 $B thread gcdeep 1000000 ;;
esac
