#!/usr/bin/env bash
# §FD2: every runtime against fdlibm, over inputs.py's doubles. Needs gcc,
# javac/java (21), and the devbox profile's node and escript. Writes work/.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
bin="$here/../../.devbox/nix/profile/default/bin"
w="$here/work"; F="$here/fdlibm"
mkdir -p "$w"
"$here/fetch.sh"
python3 "$here/inputs.py" "$w"
gcc -O0 -D__LITTLE_ENDIAN -fno-builtin -fno-strict-aliasing -ffp-contract=off -w \
    -Dsin=fd_sin -Dcos=fd_cos -Dtan=fd_tan -Datan=fd_atan -Dfabs=fd_fabs -Dfloor=fd_floor \
    -Dscalbn=fd_scalbn -Dcopysign=fd_copysign -I"$F" -o "$w/fdlibm-driver" "$here/fdlibm-driver.c" \
    "$F"/e_pow.c "$F"/e_log.c "$F"/e_log10.c "$F"/e_atan2.c "$F"/s_atan.c "$F"/e_asin.c "$F"/e_acos.c \
    "$F"/s_sin.c "$F"/s_cos.c "$F"/s_tan.c "$F"/k_sin.c "$F"/k_cos.c "$F"/k_tan.c "$F"/e_rem_pio2.c \
    "$F"/k_rem_pio2.c "$F"/s_scalbn.c "$F"/s_copysign.c "$F"/s_floor.c "$F"/s_fabs.c -lm
javac -d "$w" "$here/StrictMathDriver.java"
echo "node $("$bin/node" --version), OTP $("$bin/erl" -noshell -eval 'io:put_chars(erlang:system_info(otp_release)), halt().')"
echo
echo "| function | inputs | C ≠ StrictMath | V8 ≠ fdlibm | max ulp | Erlang answers | Erlang ≠ fdlibm | max ulp | Erlang raises |"
echo "|---|---|---|---|---|---|---|---|---|"
for fn in sin cos tan atan asin acos log log10 pow atan2; do
    in="$w/unary.txt"; case $fn in pow|atan2) in="$w/binary.txt";; esac
    "$w/fdlibm-driver" $fn <"$in" >"$w/c.$fn"
    java -cp "$w" StrictMathDriver $fn <"$in" >"$w/j.$fn"
    "$bin/node" "$here/host.js" $fn <"$in" >"$w/n.$fn"
    "$bin/escript" "$here/host.escript" $fn <"$in" >"$w/e.$fn"
    python3 "$here/compare.py" $fn "$w"
done
