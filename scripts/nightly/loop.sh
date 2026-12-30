#!/usr/bin/env bash
# The nightly machine's loop (harness/README.md, "The nightly machine",
# Dgmk143): nightly.py again and again, from a copy outside the checkout it
# moves, waiting half an hour after a pass with nothing new or one that
# failed. The copy is the first source's `main`'s, fetched each pass, and not
# the checkout's, which may be another machine's commit from before
# nightly.py changed or existed. Started at boot by the scheduled task;
# one loop at a time.
set -uo pipefail
repo=$HOME/prj/geng-lang
state=$HOME/nightly
source=${GENG_NIGHTLY_SOURCE:-gmktec7}
mkdir -p "$state"
exec 9>"$state/loop.lock"
flock -n 9 || { echo "loop.sh: another loop is running"; exit 0; }
while true; do
    if git -C "$repo" fetch -q "$source" main &&
        git -C "$repo" show "$source/main:scripts/nightly/nightly.py" >"$state/nightly.py.new"; then
        mv "$state/nightly.py.new" "$state/nightly.py"
    fi
    python3 "$state/nightly.py" >>"$state/loop.log" 2>&1
    code=$?
    [ "$code" -eq 0 ] || sleep 1800
done
