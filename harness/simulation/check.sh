#!/usr/bin/env bash
# The simulation build's checks (geng-lang docs/m4-simulation.md §SM12, Dgmk63)
# that the corpus under geng-hs-sim does not make: a seed repeats, lateness
# reaches the race, a program's own extern takes its own simulation, a
# simulation without a function the program needs stops it when it loads, and
# a beam program is refused. Prints what failed; exit status 1 if anything did.
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd)
R=$(cd "$here/../.." && pwd)
C=$R/vendor/gren-lang/compiler
export PATH=$R/.devbox/nix/profile/default/bin:$PATH
work=$(mktemp -d "${TMPDIR:-/tmp}/geng-simulation-check.XXXXXX")
trap 'rm -rf "${work:?}"' EXIT
failed=0
geng() { GENG_BIN=$C/geng GENG_STD=$R/std node "$C/app" "$@"; }
want() { # what, expected, actual
    if [ "$2" = "$3" ]; then echo "ok   $1"; else echo "FAIL $1"; echo "     want: $2"; echo "     got:  $3"; failed=1; fi
}
run() { # bundle, seed, late
    GENG_SIMULATION_SEED=$2 GENG_SIMULATION_LATE=$3 node -e "require('$1').Gren.Main.init({})" 2>&1
}
for p in race order own; do
    cp -r "$here/$p" "$work/$p"
    (cd "$work/$p" && geng make Main --simulate --output=sim.js >/dev/null 2>&1) || { echo "FAIL $p did not build with --simulate"; failed=1; }
done

want "a seed repeats" "count 1|count 1|count 1" "$(for _ in 1 2 3; do run "$work/race/sim.js" 7 2; done | paste -sd'|')"
want "exact timers never lose the update" "100 count 2" "$(for s in $(seq 1 100); do run "$work/race/sim.js" "$s" 0; done | sort | uniq -c | sed 's/^ *//' | paste -sd'|')"
want "late timers lose it on some seeds" "54 count 1|46 count 2" "$(for s in $(seq 1 100); do run "$work/race/sim.js" "$s" 2; done | sort | uniq -c | sed 's/^ *//' | paste -sd'|')"
want "the seed orders what is due at once" "68 b|32 c" "$(for s in $(seq 1 100); do run "$work/order/sim.js" "$s" 0 | head -1 | cut -c1; done | sort | uniq -c | sed 's/^ *//' | paste -sd'|')"
want "a program's own extern is its simulation" "first rang at 1000 ms, second rang at 2000 ms" "$(run "$work/own/sim.js" 1 0)"

rm "$work/own/src/Ext/Sim/Bell.js"
echo "function other(succeed, fail) {}" > "$work/own/src/Ext/Sim/Bell.js"
(cd "$work/own" && geng make Main --simulate --output=sim.js >/dev/null 2>&1)
want "a simulation without the function stops the program" "Error: src/Ext/Sim/Bell.js does not declare ring, which a simulation build needs (geng-lang m4-simulation.md SM12)" "$(run "$work/own/sim.js" 1 0 | grep -o 'Error: src/Ext/Sim.*' | head -1)"

rm "$work/own/src/Ext/Sim/Bell.js"
want "an extern with no simulation is refused" "Main.ring: src/Ext/Sim/Bell.js is not in its package" "$(cd "$work/own" && geng make Main --simulate --output=sim.js 2>&1 | grep -o 'Main.ring: .*')"

cp -r "$here/race" "$work/beam"
sed -i 's/runtime = "node"/runtime = "beam"\ntarget = "beam"/' "$work/beam/geng.toml"
want "a beam program is refused" "-- ONLY JAVASCRIPT IS SIMULATED" "$(cd "$work/beam" && geng make Main --simulate --output=app 2>&1 | grep -o -- '-- ONLY JAVASCRIPT IS SIMULATED')"
exit $failed
