#!/usr/bin/env bash
# The simulation prototype of docs/m4-simulation.md §SM3: builds the two
# programs, then runs each under sim.js over many seeds and prints what came
# out, with how often. Usage: harness/simulation/run.sh [seeds]  (200)
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
R=$(cd "$here/../.." && pwd)
C=$R/vendor/gren-lang/compiler
export PATH=$R/.devbox/nix/profile/default/bin:$PATH
seeds=${1:-200}
work=${TMPDIR:-/tmp}/geng-simulation
mkdir -p "$work"
for p in order race; do
    rm -rf "$work/$p" && cp -r "$here/$p" "$work/$p"
    (cd "$work/$p" && GENG_BIN=$C/geng GENG_STD=$R/std node "$C/app" make Main --output=app.js >/dev/null)
done
echo "order, a real run:"; node -e "require('$work/order/app.js').Gren.Main.init({})" | tr '\n' ' '; echo
echo "order, $seeds seeds:"
for s in $(seq 1 "$seeds"); do node "$here/sim.js" "$work/order/app.js" "$s"; done | sort | uniq -c
echo "race, 20 real runs:"
for _ in $(seq 1 20); do node -e "require('$work/race/app.js').Gren.Main.init({})"; done | sort | uniq -c
for j in 0 2 4; do
    echo "race, $seeds seeds, timers up to $j ms late:"
    for s in $(seq 1 "$seeds"); do node "$here/sim.js" "$work/race/app.js" "$s" "$j" | cut -d'|' -f1; done | sort | uniq -c
done
