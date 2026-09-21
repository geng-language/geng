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
printf '%-18s ' "core log10"; node agree.js ./Bench.lib.js work/unary.txt work/j.log10 coreLog10
node cost.js
