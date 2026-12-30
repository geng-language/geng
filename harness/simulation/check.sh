#!/usr/bin/env bash
# The simulation build's checks (geng-lang docs/m4-simulation.md §SM12, Dgmk63)
# that the corpus under geng-hs-sim does not make: a seed repeats, lateness
# reaches the race, a program's own extern takes its own simulation, a
# simulation without a function the program needs is refused, a beam program
# is refused; geng simulate's search, report and replay (§SM14); and node's
# file system simulated answers as the real one does (§SM15); and the compiler's
# front end, a real program, under simulation (§SM19); and faults (§SM21);
# stand-ins that talk, a host's files, and geng make itself (§SM23, §SM28).
# Prints what failed; exit status 1 if anything did.
set -uo pipefail
here=$(cd "$(dirname "$0")" && pwd)
R=$(cd "$here/../.." && pwd)
C=$R/compiler
export PATH=$R/.devbox/nix/profile/default/bin:$PATH
work=$(mktemp -d "${TMPDIR:-/tmp}/geng-simulation-check.XXXXXX")
trap 'rm -rf "${work:?}"' EXIT
failed=0
geng() { GENG_STD=$R/std "$C/app" "$@"; }
want() { # what, expected, actual
    if [ "$2" = "$3" ]; then echo "ok   $1"; else echo "FAIL $1"; echo "     want: $2"; echo "     got:  $3"; failed=1; fi
}
run() { # bundle, seed, late
    GENG_SIMULATION_SEED=$2 GENG_SIMULATION_LATE=$3 node -e "require('$1').Geng.Main.init({})" 2>&1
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
want "a simulation without the function is refused" "Main.ring: src/Ext/Sim/Bell.js does not declare ring" "$(cd "$work/own" && geng make Main --simulate --output=sim.js 2>&1 | grep -o 'Main.ring: .*')"
echo "var ring = function (name, succeed, fail) { succeed(name); };" > "$work/own/src/Ext/Sim/Bell.js"
want "one declared another way passes the build, and is found at load" "first, second" "$(cd "$work/own" && geng make Main --simulate --output=sim.js >/dev/null 2>&1; run "$work/own/sim.js" 1 0)"

rm "$work/own/src/Ext/Sim/Bell.js"
want "an extern with no simulation is refused" "Main.ring: src/Ext/Sim/Bell.js is not in its package" "$(cd "$work/own" && geng make Main --simulate --output=sim.js 2>&1 | grep -o 'Main.ring: .*')"

cp -r "$here/race" "$work/beam"
sed -i 's/runtime = "node"/runtime = "beam"\ntarget = "beam"/' "$work/beam/geng.toml"
want "a beam program is refused" "-- ONLY JAVASCRIPT IS SIMULATED" "$(cd "$work/beam" && geng make Main --simulate --output=app 2>&1 | grep -o -- '-- ONLY JAVASCRIPT IS SIMULATED')"
# geng simulate (§SM14): the runner as the compiler carries it, the search
# and its report, replay, and each way a run fails.
if python3 "$C/simulate/embed.py" --check; then echo "ok   the compiler carries the runner as simulate/geng_simulate.js is"; else failed=1; fi
for p in counter modes files programs streams listing install faults seeded backend serve; do
    cp -r "$here/$p" "$work/$p"
    # A source directory must be relative to the manifest, a package's
    # path need not be: both are made relative to the copy.
    sed -i "s|\.\./\.\./\.\./|$(realpath --relative-to="$work/$p" "$R")/|g" "$work/$p/geng.toml"
done
counter=$(cd "$work/counter" && geng simulate Main --budget=4 2>&1); status=$?
want "the search finds the lost update, at one departure" "Found by the search, 1 departure from the first choice (run 4), and the task failed: the counter is 1, not 2" "$(echo "$counter" | grep '^Found by')"
want "a simulation that holds on every path says so" "the counter ends at one or two: passed, every path: 102 runs" "$(echo "$counter" | grep '^the counter ends' | sed 's/ (.*//')"
want "the report gives the replay" '  geng simulate Main --name="both updates are kept" --replay=0.0.1.0.0' "$(echo "$counter" | grep 'replay=')"
want "a failure is status 1" "1" "$status"
want "a replay fails the same way" "Found by replaying the choices 0.0.1.0.0, and the task failed: the counter is 1, not 2" "$(cd "$work/counter" && geng simulate Main --name="both updates are kept" --replay=0.0.1.0.0 2>&1 | grep '^Found by')"
(cd "$work/counter" && geng simulate Main --late=0 --budget=2 >/dev/null 2>&1); want "with exact timers it passes, status 0" "0" "$?"
want "a crash fails the run" "Found by the search, 0 departures from the first choice (run 1), and it crashed: Error: TODO in module \`Main\` on line 28" "$(cd "$work/modes" && geng simulate Main --name=crashes --budget=2 2>&1 | grep '^Found by')"
want "a stall fails the run" "Found by the search, 0 departures from the first choice (run 1), and it stalled: the task never finished, and nothing was left to happen" "$(cd "$work/modes" && geng simulate Main --name=stalls --budget=2 2>&1 | grep '^Found by')"
want "a run that never ends fails" "Found by the search, 0 departures from the first choice (run 1), and it did not end: 100000 events, and more to come" "$(cd "$work/modes" && geng simulate Main --name="never ends" --budget=2 2>&1 | grep '^Found by')"
want "too many orders: the search, then seeds" "many orders: passed, runs within departures, then seeds" "$(cd "$work/modes" && geng simulate Main --name="many orders" --budget=2 2>&1 | sed 's/[0-9][0-9]* //g; s/ (.*//')"

# node's file system (§SM15): each operation, and each way it fails, prints
# the same simulated as it does for real in an empty directory.
(cd "$work/files" && geng make Main --output=real.js >/dev/null 2>&1 && geng make Main --simulate --output=sim.js >/dev/null 2>&1)
mkdir "$work/files/empty"
real=$(cd "$work/files/empty" && node -e "require('../real.js').Geng.Main.init({})" 2>&1)
want "the simulated file system answers as node's does" "$real" "$(run "$work/files/sim.js" 1 0)"
want "and the comparison has something in it" "46" "$(echo "$real" | wc -l)"

# A server (§SM27): listening, and a second on its address refused as node
# refuses it. File watching is held by corpus/accept/node-filesystem-watch on
# run.py's geng-hs-sim, against what node's own watch delivers.
(cd "$work/serve" && geng make Main --simulate --output=sim.js >/dev/null 2>&1)
want "a simulated server listens, and a second on its address is refused" "first: listening|second: EADDRINUSE | listen EADDRINUSE: address already in use 127.0.0.1:8000" "$(run "$work/serve/sim.js" 1 0 | paste -sd'|')"

# Child processes (§SM16): a stand-in for each program, each way a run ends,
# spawn, wait and kill, and the order in which two programs end as a choice.
# The search of every path stops by the clock: beside the other gates, 6 seconds
# for all five simulations left it 32 paths short of its 729 (§SH94).
programs=$(cd "$work/programs" && geng simulate Main --budget=60 2>&1); status=$?
want "each way a run ends, as its stand-in says" "each way a run ends: passed, every path: 729 runs" "$(echo "$programs" | grep '^each way' | sed 's/ (.*//')"
want "spawn, wait and kill" "spawn, wait and kill: passed, every path: 9 runs" "$(echo "$programs" | grep '^spawn' | sed 's/ (.*//')"
want "a child's streams carry its input and output" "a child's streams: passed, every path" "$(echo "$programs" | grep "^a child's streams" | sed 's/: [0-9]* runs.*//')"
want "a stand-in that talks answers as it is spoken to, with the child's environment" "a stand-in that talks: passed" "$(echo "$programs" | grep "^a stand-in that talks" | sed 's/, .*//')"
want "the order programs end in is explored" "Found by the search, 1 departure from the first choice (run 5), and the task failed: the first to end: wanted fast, got steady" "$(echo "$programs" | grep '^Found')"
want "and the race fails the command" "1" "$status"

# Streams (§SM17): their edge cases print the same simulated as for real, on
# five seeds with late timers.
(cd "$work/streams" && geng make Main --output=real.js >/dev/null 2>&1 && geng make Main --simulate --output=sim.js >/dev/null 2>&1)
real=$(cd "$work/streams" && node -e "require('./real.js').Geng.Main.init({})" 2>&1)
want "the stream comparison has something in it" "13" "$(echo "$real" | wc -l)"
for seed in 1 2 3 4 5; do
    want "simulated streams answer as node's do, seed $seed" "$real" "$(run "$work/streams/sim.js" "$seed" 2)"
done

# A real program (§SM19): the compiler's front end resolving a project's
# packages and writing its lock, in the simulated file system, where a
# directory's listing order is a choice; a hosted one through a git stand-in.
want "a listing's order is a choice the search takes" "Found by the search, 1 departure from the first choice (run 2), and the task failed: the first listed is b.txt" "$(cd "$work/listing" && geng simulate Main --budget=2 2>&1 | grep '^Found by')"
install=$(cd "$work/install" && geng simulate Simulations --budget=10 2>&1); status=$?
for name in "a project's packages resolve and are locked" "a build that changes nothing leaves the lock alone" "two resolutions at once write one lock" "a hosted package is cloned once" "two builds at once leave one checkout" "a build a fault broke does not stop the next" "two cache cleans at once both finish" "a cache clean during a build does not stop the next" "two packages documented into one directory at once are both listed" "one package documented twice at once"; do
    want "the front end: $name" "$name: passed" "$(echo "$install" | grep -F "$name:" | sed 's/, .*//')"
done
want "and the front end's simulations pass, status 0" "0" "$status"

# Two commands at once (m4-test-gaps.md §TG6.10): with a clean's removal of a
# directory another removed first counted a failure again, the search finds
# two cleans at once failing; with the docs tree written once from the
# packages first listed, a run the search found leaves the index without one.
cp -r "$C/src" "$work/front-once"
sed -i 's/^                                        if FileSystem.errorIsNoSuchFileOrDirectory err then$/                                        if False \&\& FileSystem.errorIsNoSuchFileOrDirectory err then/' "$work/front-once/Terminal/CacheClean.geng"
sed -i 's/^                if now == names then$/                if True || now == names then/' "$work/front-once/Terminal/DocsHtml.geng"
want "the copy counts a directory gone already a failure" "1" "$(grep -c 'if False && FileSystem.errorIsNoSuchFileOrDirectory err then' "$work/front-once/Terminal/CacheClean.geng")"
want "and writes the docs tree once" "1" "$(grep -c 'if True || now == names then' "$work/front-once/Terminal/DocsHtml.geng")"
cp -r "$work/install" "$work/install-once"
rm -rf "$work/install-once/.geng"
sed -i "s|$(realpath --relative-to="$work/install-once" "$C")/src\"|$(realpath --relative-to="$work/install-once" "$work/front-once")\"|" "$work/install-once/geng.toml"
cleans=$(cd "$work/install-once" && geng simulate Simulations --name="two cache cleans at once both finish" --budget=10 2>&1)
want "two cleans at once, one finding a directory gone" "Found by the search, 0 departures from the first choice (run 1), and the task failed: I cannot remove /home/simulation/.cache/geng/V: ENOENT: no such file or directory, lstat '/home/simulation/.cache/geng/V'" "$(echo "$cleans" | grep '^Found by' | sed 's|/geng/[0-9][0-9.]*|/geng/V|g')"
choices=0.1.1.0.0.1.0.0.1.1.0.0.0.1.1.0.1.1.0.1.0.0.1.0.1.0.0.0.0.1.1.1.0.0.0.0.0.1.1.0.1.0.0.0.1.1.1.1.1.0.1.0.0.1.0.1.1.1.1.1.1.1.0.1.1.0.0.1.0.0.1.0.0.0.1.0.0.1.1.0.0.0.0.1.0.1.1.1.0.1.1.0.0.0.0.0.1.0.0.0.1.0.1.1.1.0.1.1.1.0
want "a docs tree written once leaves the index without one" "Found by replaying the choices $choices, and the task failed: the index names both:" "$(cd "$work/install-once" && geng simulate Simulations --name="two packages documented into one directory at once are both listed" --replay=$choices 2>&1 | grep '^Found by')"
want "and written until it holds what is kept, the same run names both" "two packages documented into one directory at once are both listed: passed, replaying the choices $choices" "$(cd "$work/install" && geng simulate Simulations --name="two packages documented into one directory at once are both listed" --replay=$choices 2>&1 | grep '^two packages')"

# A stand-in that is a task (§SM20, Dgmk65): git clones into the simulated
# file system, and two builds at once race to put the clone in place. With
# Git.place's recovery removed, the search finds the refused rename.
cp -r "$C/src" "$work/front-src"
sed -i 's/                                            if nowPresent then/                                            if False \&\& nowPresent then/' "$work/front-src/Git.geng"
sed -i "s|$(realpath --relative-to="$work/install" "$C")/src\"|$(realpath --relative-to="$work/install" "$work/front-src")\"|" "$work/install/geng.toml"
want "the recovery is removed from the copy" "1" "$(grep -c 'if False && nowPresent then' "$work/front-src/Git.geng")"
race=$(cd "$work/install" && geng simulate Simulations --name="two builds at once leave one checkout" --budget=10 2>&1)
want "the race to place a clone is reached" "Found by the search, 0 departures from the first choice (run 1), and the task failed: it did not resolve:" "$(echo "$race" | grep '^Found by')"
want "and the rename is refused as node refuses it" "ENOTEMPTY: directory not empty, rename" "$(echo "$race" | grep -o 'ENOTEMPTY: directory not empty, rename' | head -1)"

# Faults (§SM21): a save in place loses the last save to one fault, since a
# writeFile that fails has emptied the file; a save by rename keeps it; a
# close that fails has closed the file; a child may not start. A failed
# write says what node 22's does, which /dev/full shows.
faults=$(cd "$work/faults" && geng simulate Main --budget=60 2>&1); status=$?
want "one fault empties a file saved in place" "Found by the search, 1 departure from the first choice (run 3), and the task failed: the file holds \"\"" "$(echo "$faults" | grep '^Found by')"
want "and the fault is in its events" '         0 ms  a fault: FileSystem.writeFile "/home/simulation/work/saved.txt"' "$(echo "$faults" | grep 'a fault:')"
for line in "a save by rename keeps the last one: passed, every path: 6 runs" "both saves in place land: passed, every path: 1 run" "both saves by rename land: passed, every path: 1 run" "a failed write says what node's says: passed, every path: 2 runs" "a close that fails has closed the file: passed, every path: 5 runs" "a child that does not start says why: passed, every path: 4 runs"; do
    want "faults: ${line%%:*}" "$line" "$(echo "$faults" | grep -F "${line%%:*}:" | sed 's/ (.*//')"
done
want "node's own failed write" "ENOSPC: no space left on device, write" "$(node -e "require('fs').promises.writeFile('/dev/full','x').catch(e=>console.log(e.message))")"
want "and the faults fail the command" "1" "$status"

# The front end's lock is replaced whole (Terminal.WriteWhole). With the lock
# written in place again, one fault leaves it empty, and the next build
# refuses it.
sed -i 's/    FileSystem.writeFile fs bytes copy$/    FileSystem.writeFile fs bytes target/; s/FileSystem.move fs target copy/Task.succeed target/' "$work/front-src/Terminal/WriteWhole.geng"
want "the copy writes the lock in place" "1" "$(grep -c 'FileSystem.writeFile fs bytes target' "$work/front-src/Terminal/WriteWhole.geng")"
broken=$(cd "$work/install" && geng simulate Simulations --name="a build a fault broke does not stop the next" --budget=10 2>&1)
want "a lock written in place is lost to one fault" "Found by the search, 1 departure from the first choice (run 3), and the task failed: after a build that failed, the next: it did not resolve:" "$(echo "$broken" | grep '^Found by')"
want "and the next build refuses the empty lock" "    at lock-version: no such key" "$(echo "$broken" | grep 'no such key')"
# A simulation that starts with a host directory's files (§SM23): each run
# has its own copy, and one that is not there fails the simulation.
seeded=$(cd "$work/seeded" && geng simulate Main --budget=2 2>&1)
want "a run starts with the host's files, a copy of its own" "a run starts with the host's files: passed, every path: 2 runs" "$(echo "$seeded" | grep "^a run starts" | sed 's/ (.*//')"
want "a host directory that is not there fails the simulation" "the task failed: the files of not-there could not be read: ENOENT: no such file or directory, lstat" "$(echo "$seeded" | grep -o 'the task failed: the files of not-there could not be read: ENOENT: no such file or directory, lstat')"
# geng help simulation (§SM25): the page's first example, run, prints the
# report the page shows, line for line.
mkdir -p "$work/guide/src"
cp "$here/programs/geng.toml" "$work/guide/geng.toml"
sed -i "s|\.\./\.\./\.\./|$(realpath --relative-to="$work/guide" "$R")/|g" "$work/guide/geng.toml"
python3 - "$C/help/simulation.md" "$work/guide" <<'PY'
import re, sys
page = open(sys.argv[1]).read()
open(sys.argv[2] + "/src/Main.geng", "w").write(re.findall(r"^```geng\n(.*?)^```", page, re.M | re.S)[0])
open(sys.argv[2] + "/shown.txt", "w").write(re.findall(r"^```text\n(.*?)^```", page, re.M | re.S)[0])
PY
want "the simulation guide's example reports what the page shows" "$(cat "$work/guide/shown.txt")" "$(cd "$work/guide" && geng simulate Main --budget=2 2>&1)"
want "and the replay it gives fails again" "Found by replaying the choices 0.0.0, and the task failed: the count is 1, not 2" "$(cd "$work/guide" && geng simulate Main --name="two bumps count two" --replay=0.0.0 2>&1 | grep '^Found by')"

# geng make from its command line (§SM23, §SM28): the compiler itself, its
# worker's requests served on its own thread, with nothing of it stood in for.
# erlc, escript and clang replay recordings, which must be what those programs
# do for the front end now.
ln -sfn "$R/std/core" "$work/backend/std-core"
for p in hello-beam hello-native; do
    "$here/backend/record.sh" "$here/backend/projects/$p" "$work/recorded-$p"
    # erlc does not always compile geng_rt.erl to the same bytes (OTP 27;
    # erlang/otp#11748, closed since), so a BEAM recording's .beam files and
    # the escript that holds them, and the .app and .app.src whose geng_build
    # is a hash of them, are compared by name, not content. A native
    # program is too: the linker writes the machine's own library directories
    # into it where it has them, and beelink1 has none (m4-self-host.md §SH99).
    want "the recording of $p is what the programs do now" "" "$(diff -rq "$here/backend/recordings/$p" "$work/recorded-$p" 2>&1 | grep -v -e '\.beam and .* differ$' -e '^Files .*-beam/[0-9]*/written/app and .* differ$' -e '^Files .*-native/[0-9]*/written/app and .* differ$' -e '^Files .*-beam/[0-9]*/written/app\.otp/\(ebin/app\.app\|src/app\.app\.src\) and .* differ$')"
done
# A program the front end runs with arguments nobody recorded is refused. In
# a copy, so that both can be built at once.
cp -r "$work/backend" "$work/stale"
echo "-unrecorded" >> "$work/stale/recordings/hello-native/0/arguments"
(cd "$work/stale" && geng simulate Simulations --name="geng make builds a native program" --budget=4 >"$work/stale.txt" 2>&1) &
made=$(cd "$work/backend" && geng simulate Simulations --budget=20 2>&1); status=$?
wait
for name in "geng make builds a program" "two builds at once in one project both build it" "a build a fault broke does not stop the next" "geng make refuses a call it cannot show" "geng make builds a BEAM program" "a refused BEAM build keeps the last good one" "geng make builds a native program"; do
    want "the front end: $name" "$name: passed" "$(echo "$made" | grep -F "$name:" | sed 's/, .*//')"
done
want "and geng make's simulations pass, status 0" "0" "$status"
want "a run nothing recorded is refused" "nothing recorded runs clang" "$(grep -o 'nothing recorded runs clang' "$work/stale.txt" | head -1)"
exit $failed
