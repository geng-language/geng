#!/bin/sh
# usage: matrix.sh INPUT N  -- per mode: median resize ms (core-bench's own clock), user/sys ms and faults net of N=0, full GCs
cd ~/prj/visiterm
W=.harness-work/perf/resize
E=${CORE_BENCH_EXP:?the experiment's core-bench}
f=$1; n=$2
for v in "GENG_EXP_FREE=0" "GENG_EXP_FREE=1" "GENG_EXP_FREE=2" "GENG_EXP_FREE=0 GC_DONT_GC=1" "GENG_EXP_FREE=2 GC_DONT_GC=1"; do
  ms=$(for i in 1 2 3 4 5 6 7; do env $v $E $W/$f resizes $n 80 50 2000000000 | awk '{print $4}'; done | sort -n | sed -n 4p)
  base=$(env $v perf stat -r 5 -x, -e user_time,system_time,page-faults $E $W/$f resizes 0 80 50 2000000000 2>&1 >/dev/null | awk -F, '{printf "%s ", $1}')
  run=$(env $v perf stat -r 5 -x, -e user_time,system_time,page-faults $E $W/$f resizes $n 80 50 2000000000 2>&1 >/dev/null | awk -F, '{printf "%s ", $1}')
  gcs=$(env $v GC_PRINT_STATS=1 $E $W/$f resizes $n 80 50 2000000000 2>&1 | grep -c "Complete collection")
  gcs0=$(env $v GC_PRINT_STATS=1 $E $W/$f resizes 0 80 50 2000000000 2>&1 | grep -c "Complete collection")
  echo "$base|$run" | awk -v v="$v" -v ms=$ms -v g=$((gcs-gcs0)) -F'|' '{split($1,a," "); split($2,b," "); printf "%-30s %5s ms  user %6.1f  sys %5.1f  faults %6d  fullGCs %d\n", v, ms, (b[1]-a[1])/1e6, (b[2]-a[2])/1e6, b[3]-a[3], g}'
done
