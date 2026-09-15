#!/usr/bin/env bash
# §O8 step 5: time `Json.js` (../opt, built against core at 997af27), the built
# `Json` (opt, and dev), the built `Json` with GENG_EXTERN_BODIES=1 (bodies, the
# Geng parser alone) and `JSON.parse` + tree (../intrinsic.js), one after
# another, ROUNDS times, and print each row's median. docs/m1b-json.md §O15, §O21.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
rounds="${ROUNDS:-5}"
out="$here/runs"
rm -rf "$out" && mkdir -p "$out"
for r in $(seq 1 "$rounds"); do
    node "$here/../opt" > "$out/kernel.$r"
    node "$here/opt" > "$out/built.$r"
    node "$here/dev" > "$out/dev.$r"
    node "$here/bodies" > "$out/bodies.$r"
    node "$here/../intrinsic.js" > "$out/intrinsic.$r"
done
python3 "$here/median.py" "$out"
