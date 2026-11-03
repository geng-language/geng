#!/usr/bin/env bash
# usage: check.sh CORE_BENCH_EXP CORE_VIEW_EXP SELF_EXP SELF_STAGE
# Every mode of exp.py's builds against mode 0: the dump after 20 drags of
# visiterm's five resize inputs, core-view's display lists over gitlog with
# 399 scrollback views, and the self-compile's C. Prints what each mode gave
# back (GENG_EXP_STATS) and DIFFERS where an answer is not mode 0's. bash, not
# zsh: zsh does not split a variable into words (m4-free.md §FR10).
set -u
CB=$1 CV=$2 SELF=$3 STAGE=$4
R=~/prj/visiterm/.harness-work/perf/resize
I=~/prj/visiterm/.harness-work/perf/inputs
W=$(mktemp -d)
cap=(systemd-run --user --scope -q -p MemoryMax=8G)
backs=$(seq -s, 37 37 14763)
for m in 0 1 2 3; do
  for f in $R/long-10000 $R/short-10000 $R/long-100000 $R/short-100000 $I/gitlog.txt; do
    GENG_EXP=$m GENG_EXP_STATS=1 "${cap[@]}" "$CB" "$f" drag 20 80 50 2000000000 >"$W/cb-$m-$(basename $f)" 2>"$W/cb-$m-$(basename $f).stats"
    # the dump's hash; the line also has the run's times
    [ "$(grep -o 'dump -\?[0-9]*' "$W/cb-0-$(basename $f)")" = "$(grep -o 'dump -\?[0-9]*' "$W/cb-$m-$(basename $f)")" ] || echo "DIFFERS core-bench $(basename $f) mode $m"
    echo "core-bench $(basename $f) mode $m: $(cat "$W/cb-$m-$(basename $f).stats")"
  done
  GENG_EXP=$m GENG_EXP_STATS=1 "${cap[@]}" "$CV" 160 50 "$I/gitlog.txt" 16384 "" focused "" "$backs" >"$W/cv-$m" 2>"$W/cv-$m.stats"
  cmp -s "$W/cv-0" "$W/cv-$m" || echo "DIFFERS core-view mode $m"
  echo "core-view mode $m: $(cat "$W/cv-$m.stats")"
  GENG_EXP=$m GENG_EXP_STATS=1 SELF_IN=$STAGE SELF_OUT=$W/self-$m.c "${cap[@]}" "$SELF" >/dev/null 2>"$W/self-$m.stats"
  cmp -s "$W/self-0.c" "$W/self-$m.c" || echo "DIFFERS self mode $m"
  echo "self mode $m: $(cat "$W/self-$m.stats")"
done
echo "kept in $W"
