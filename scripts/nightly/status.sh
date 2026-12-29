#!/usr/bin/env bash
# What the nightly machine found (harness/README.md, "The nightly machine",
# Dgmk143): its last runs, newest first, each commit with its result and the
# gates that failed, and whether a run is going now.
#
#   scripts/nightly/status.sh [N]      # the last N runs (default 5)
#
# GENG_NIGHTLY_HOST names the machine (default beelink1), and
# GENG_NIGHTLY_PYTHON how its ssh starts Python reading standard input
# (default `wsl -e python3 -`, since beelink1's ssh lands in Windows).
set -euo pipefail
host=${GENG_NIGHTLY_HOST:-beelink1}
n=${1:-5}
read -r -d '' script <<PY || true
import json, pathlib, time
runs = sorted(pathlib.Path.home().joinpath("nightly", "runs").glob("*/"), reverse=True)
going = [r for r in runs if not (r / "summary.json").exists()]
if not runs:
    print("no runs yet")
for r in going[:1]:
    print(f"running now: {r.name}")
for r in [r for r in runs if (r / "summary.json").exists()][:$n]:
    s = json.loads((r / "summary.json").read_text())
    when = time.strftime("%m-%d %H:%M", time.localtime(s["started"]))
    failed = ", ".join(s.get("failed", [])) or s.get("step", "")
    print(f"{when}  {s['commit'][:10]}  {s['result']:6} {s['wall'] / 3600:4.1f}h  {s['subject'][:60]}" + (f"\n{'':20}failed: {failed}" if s["result"] != "green" else ""))
PY
printf '%s\n' "$script" | ssh -o BatchMode=yes -o ConnectTimeout=10 "$host" "${GENG_NIGHTLY_PYTHON:-wsl -e python3 -}" | tr -d '\000'
