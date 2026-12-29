#!/usr/bin/env bash
# The nightly machine's loop (harness/README.md, "The nightly machine",
# Dgmk143): nightly.py again and again, from a copy outside the checkout it
# moves, so that each pass runs the nightly.py most recently tested, waiting
# half an hour after a pass with nothing new or one that failed. Started at
# logon by the scheduled task setup.sh describes; one loop at a time.
set -uo pipefail
repo=$HOME/prj/geng-lang
state=$HOME/nightly
mkdir -p "$state"
exec 9>"$state/loop.lock"
flock -n 9 || { echo "loop.sh: another loop is running"; exit 0; }
while true; do
    cp "$repo/scripts/nightly/nightly.py" "$state/nightly.py"
    python3 "$state/nightly.py" >>"$state/loop.log" 2>&1
    code=$?
    [ "$code" -eq 0 ] || sleep 1800
done
