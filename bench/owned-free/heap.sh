#!/bin/bash
# usage: heap.sh [INPUT]: modes 0 and 2, each with and without a 32 MB heap at start (m4-free.md §FR10)
cd ~/prj/visiterm
W=.harness-work/perf/resize
E=${CORE_BENCH_EXP:?the experiment's core-bench}
F=${1:-long-10000}
declare -A V=([A]="GENG_EXP_FREE=0" [B]="GENG_EXP_FREE=0 GC_INITIAL_HEAP_SIZE=32M" [C]="GENG_EXP_FREE=2" [D]="GENG_EXP_FREE=2 GC_INITIAL_HEAP_SIZE=32M")
out=$(mktemp)
for i in $(seq 1 11); do for k in A B C D; do for N in 20 100; do
  t=$(env ${V[$k]} $E $W/$F resizes $N 80 50 2000000000 | awk '{print $4}'); echo "$k $N $t" >> $out
done; done; done
for k in A B C D; do for N in 20 100; do
  med=$(awk -v k=$k -v n=$N '$1==k && $2==n {print $3}' $out | sort -n | sed -n 6p)
  st0=$(env ${V[$k]} perf stat -r 5 -x, -e user_time,system_time,page-faults $E $W/$F resizes 0 80 50 2000000000 2>&1 >/dev/null | grep -v resizes | cut -d, -f1 | tr '\n' ' ')
  st=$(env ${V[$k]} perf stat -r 5 -x, -e user_time,system_time,page-faults $E $W/$F resizes $N 80 50 2000000000 2>&1 >/dev/null | grep -v resizes | cut -d, -f1 | tr '\n' ' ')
  g=$(( $(env ${V[$k]} GC_PRINT_STATS=1 $E $W/$F resizes $N 80 50 2000000000 2>&1 | grep -c "Complete collection") - $(env ${V[$k]} GC_PRINT_STATS=1 $E $W/$F resizes 0 80 50 2000000000 2>&1 | grep -c "Complete collection") ))
  echo "$st0|$st" | awk -F'|' -v v="${V[$k]}" -v n=$N -v m=$med -v g=$g '{split($1,a," "); split($2,b," "); printf "%-42s N=%-3d median %3s ms  user %5.1f  sys %4.1f  faults %6d  fullGCs %d\n", v, n, m, (b[1]-a[1])/1e6, (b[2]-a[2])/1e6, b[3]-a[3], g}'
done; done
rm $out
