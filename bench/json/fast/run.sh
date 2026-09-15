#!/usr/bin/env bash
# The prototype's agreement lines once, then its timings ROUNDS times, with
# medians. docs/m1b-json.md §O16.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
rounds="${ROUNDS:-5}"
out="$here/runs"
rm -rf "$out" && mkdir -p "$out"
for r in $(seq 1 "$rounds"); do
    node "$here/opt" > "$out/opt.$r"
done
grep -v ' ms$' "$out/opt.1" | grep -v ': checked equal, loose equal$' | grep -v ': checked refuses, loose refuses$' || true
echo "agree or refuse alike: $(grep -c ': checked equal, loose equal$\|: checked refuses, loose refuses$' "$out/opt.1")"
python3 "$here/../built/median.py" "$out"
