#!/usr/bin/env bash
# §FD3's JavaScript half: builds Bench, lifts the compiled functions out
# (export.sh), writes the words variant (words.py), holds all four `log`s to
# StrictMath and times them. Needs work/ from runtimes.sh.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$here/../.."
export PATH="$root/.devbox/nix/profile/default/bin:$PATH" GENG_BIN="$root/vendor/gren-lang/compiler/geng"
cd "$here"
node "$root/vendor/gren-lang/compiler/app" make Bench --optimize --output=Bench.js
./export.sh
python3 words.py
for lib in Bench.lib.js BenchWords.lib.js handjs.js handtyped.js; do
    printf '%-18s ' "$lib"; node agree.js "./$lib" work/unary.txt work/j.log
done
# core's own, since D391 (m2-fdlibm.md §FD10)
printf '%-18s ' "core log"; node agree.js ./Bench.lib.js work/unary.txt work/j.log coreLog
for f in Log10:log10 Atan:atan Asin:asin Acos:acos Sin:sin Cos:cos Tan:tan; do
    IFS=: read -r e o <<< "$f"
    printf '%-18s ' "core $o"; node agree.js ./Bench.lib.js work/unary.txt "work/j.$o" "core$e"
done
printf '%-18s ' "core atan2"; node agree.js ./Bench.lib.js work/binary.txt work/j.atan2 coreAtan2
printf '%-18s ' "core pow"; node agree.js ./Bench.lib.js work/binary.txt work/j.pow corePow
# §FD13: pow's own edges
python3 powedges.py work/powedges.txt
java -cp work StrictMathDriver pow < work/powedges.txt > work/jp.pow
printf '%-18s ' "core pow, edges"; node agree.js ./Bench.lib.js work/powedges.txt work/jp.pow corePow
# §FD12: the reduction's own inputs
python3 reduction.py work/reduction.txt
for f in Sin:sin Cos:cos Tan:tan; do
    IFS=: read -r e o <<< "$f"
    java -cp work StrictMathDriver "$o" < work/reduction.txt > "work/jr.$o"
    printf '%-18s ' "core $o, reduction"; node agree.js ./Bench.lib.js work/reduction.txt "work/jr.$o" "core$e"
done
node cost.js
