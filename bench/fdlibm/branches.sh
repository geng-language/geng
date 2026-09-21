#!/usr/bin/env bash
# §FD14: choose accept/float-fdlibm's inputs (D395). Builds fdlibm twice under
# work/branches -- once traced per input (branches-trace.c), once for gcov --
# runs every function over runtimes.sh's inputs and a few edges, chooses
# (choose.py) a small set taking every edge any input takes, and has gcov -b
# say which branches of the C that set takes and which no input does.
# Needs work/ from runtimes.sh, and reduction.txt and powedges.txt from build.sh.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
F="$here/fdlibm"; W="$here/work/branches"
rm -rf "$W"; mkdir -p "$W/trace" "$W/gcov"
SRC=(e_pow.c e_log.c e_log10.c e_atan2.c s_atan.c e_asin.c e_acos.c s_sin.c s_cos.c s_tan.c
     k_sin.c k_cos.c k_tan.c e_rem_pio2.c k_rem_pio2.c s_scalbn.c s_copysign.c s_floor.c s_fabs.c)
DEFS=(-O0 -D__LITTLE_ENDIAN -fno-builtin -fno-strict-aliasing -ffp-contract=off -w
      -Dsin=fd_sin -Dcos=fd_cos -Dtan=fd_tan -Datan=fd_atan -Dfabs=fd_fabs -Dfloor=fd_floor
      -Dscalbn=fd_scalbn -Dcopysign=fd_copysign -I"$F")
( cd "$W/trace" && for s in "${SRC[@]}"; do gcc "${DEFS[@]}" -fsanitize-coverage=trace-pc -c "$F/$s"; done
  gcc "${DEFS[@]}" -c "$here/branches-trace.c" -o driver.o && gcc -o trace ./*.o -lm )
( cd "$W/gcov" && for s in "${SRC[@]}"; do gcc "${DEFS[@]}" --coverage -c "$F/$s"; done
  gcc "${DEFS[@]}" -c "$here/fdlibm-driver.c" -o driver.o && gcc --coverage -o driver ./*.o -lm )
python3 "$here/choose.py" "$here/work" "$W"
