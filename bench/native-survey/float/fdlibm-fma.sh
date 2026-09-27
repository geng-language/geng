#!/usr/bin/env bash
# fdlibm 5.3 (bench/fdlibm's copy) under build flags a Geng C backend might
# inherit, against the same C built as bench/fdlibm/runtimes.sh builds it
# (-O0 -ffp-contract=off, which §FD2 found equal to StrictMath). Counts, per
# function, the inputs whose result bits differ. Needs bench/fdlibm/fetch.sh
# and bench/fdlibm/inputs.py to have been run (bench/fdlibm/work/*.txt).
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../.." && pwd)
FD=$REPO/bench/fdlibm; F=$FD/fdlibm; IN=$FD/work
W=$REPO/.harness-work/native-survey/float/fdlibm
MEM="systemd-run --user --scope -p MemoryMax=8G -q"
mkdir -p "$W"
SRCS=("$FD/fdlibm-driver.c" "$F"/e_pow.c "$F"/e_log.c "$F"/e_log10.c "$F"/e_atan2.c "$F"/s_atan.c
      "$F"/e_asin.c "$F"/e_acos.c "$F"/s_sin.c "$F"/s_cos.c "$F"/s_tan.c "$F"/k_sin.c "$F"/k_cos.c
      "$F"/k_tan.c "$F"/e_rem_pio2.c "$F"/k_rem_pio2.c "$F"/s_scalbn.c "$F"/s_copysign.c "$F"/s_floor.c "$F"/s_fabs.c)
DEFS="-D__LITTLE_ENDIAN -fno-builtin -fno-strict-aliasing -w -Dsin=fd_sin -Dcos=fd_cos -Dtan=fd_tan -Datan=fd_atan -Dfabs=fd_fabs -Dfloor=fd_floor -Dscalbn=fd_scalbn -Dcopysign=fd_copysign -I$F"
build() { local name=$1; shift; $MEM "$@" $DEFS -o "$W/$name" "${SRCS[@]}" -lm; }
build ref       gcc -O0 -ffp-contract=off
build gcc-O2    gcc -std=gnu17 -O2
build gcc-nat   gcc -std=gnu17 -O2 -march=native
build gcc-natc11 gcc -std=c11 -O2 -march=native
build gcc-natoff gcc -std=gnu17 -O2 -march=native -ffp-contract=off
build clang-nat clang -std=gnu17 -O2 -march=native
build clang-natoff clang -std=gnu17 -O2 -march=native -ffp-contract=off
printf "%-8s %7s" fn inputs; for b in gcc-O2 gcc-nat gcc-natc11 gcc-natoff clang-nat clang-natoff; do printf " %12s" $b; done; echo
for fn in sin cos tan atan asin acos log log10 pow atan2; do
  in=$IN/unary.txt; case $fn in pow|atan2) in=$IN/binary.txt;; esac
  $MEM "$W/ref" $fn <"$in" >"$W/out.ref.$fn"
  printf "%-8s %7s" $fn "$(wc -l <"$W/out.ref.$fn")"
  for b in gcc-O2 gcc-nat gcc-natc11 gcc-natoff clang-nat clang-natoff; do
    $MEM "$W/$b" $fn <"$in" >"$W/out.$b.$fn"
    printf " %12s" "$(paste "$W/out.ref.$fn" "$W/out.$b.$fn" | awk '$1!=$2' | wc -l)"
  done; echo
done
