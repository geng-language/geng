#!/usr/bin/env bash
# The `bytes_` survey's measurements (docs/m1b-bytes-prim.md §BY4): src/Bench.gren
# and harness/wire-codec built against `core` and against the prototype, which is
# prototype.patch applied to a worktree of `core` at .harness-work/core-bytes.
# Each timing is ROUNDS runs, one build after another, printed as medians.
#
#   bench/bytes/run.sh             build everything, time Bench and the codec
#   WIRE_INPUTS=DIR bench/bytes/run.sh   the .corepb files for the codec
#                                  (default: the distinct files under
#                                  /tmp/geng-wire/dump, which harness/wire.py leaves)
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../.." && pwd)"
work="$repo/.harness-work/bytes-bench"
proto="$repo/.harness-work/core-bytes"
rounds="${ROUNDS:-5}"
export PATH="$repo/.devbox/nix/profile/default/bin:$PATH"
export GENG_BIN="$repo/vendor/gren-lang/compiler/geng"
app="$repo/vendor/gren-lang/compiler/app"

if [ ! -d "$proto" ]; then
    git -C "$repo/vendor/gren-lang/core" worktree add --detach "$proto" HEAD
    git -C "$proto" apply "$here/prototype.patch"
fi

project() { # DIR CORE EXTRA-DEPS-JSON
    mkdir -p "$1/src"
    python3 - "$1" "$2" "$3" <<'EOF'
import json, sys
d, core, extra = sys.argv[1], sys.argv[2], json.loads(sys.argv[3])
direct = {"gren-lang/core": "local:" + core,
          "gren-lang/node": "local:" + sys.argv[1].split("/.harness-work/")[0] + "/vendor/gren-lang/node"}
direct.update(extra)
json.dump({"type": "application", "platform": "node", "source-directories": ["src"],
           "gren-version": "0.6.6",
           "dependencies": {"direct": direct, "indirect": {"gren-lang/url": "6.0.0"}}},
          open(d + "/gren.json", "w"), indent=4)
EOF
}

wire='{"geng/protobuf": "local:'"$repo"'/packages/protobuf", "geng/core-wire": "local:'"$repo"'/packages/core-wire"}'
for v in kernel proto; do
    core="$repo/vendor/gren-lang/core"; [ $v = proto ] && core="$proto"
    project "$work/micro-$v" "$core" '{}'
    cp "$here/src/Bench.gren" "$work/micro-$v/src/"
    project "$work/wire-$v" "$core" "$wire"
    cp "$repo/harness/wire-codec/Main.gren" "$work/wire-$v/src/"
    (cd "$work/micro-$v" && node "$app" make Bench --optimize --output=app > build.log 2>&1)
    (cd "$work/wire-$v" && node "$app" make Main --optimize --output=app > build.log 2>&1)
done
# The float bits primitives with a shared scratch buffer, which §BY3 proposes.
python3 "$here/scratchify.py" "$work/micro-proto/app" "$work/micro-proto/app-scratch"
python3 "$here/scratchify.py" "$work/wire-proto/app" "$work/wire-proto/app-scratch"

inputs="${WIRE_INPUTS:-}"
if [ -z "$inputs" ]; then
    inputs="$work/inputs"
    rm -rf "$inputs" && mkdir -p "$inputs"
    python3 - "$inputs" <<'EOF'
import glob, hashlib, os, shutil, sys
seen = {}
for p in sorted(glob.glob("/tmp/geng-wire/dump/*/*.corepb")):
    seen.setdefault(hashlib.sha256(open(p, "rb").read()).hexdigest(), p)
for i, p in enumerate(seen.values()):
    shutil.copy(p, os.path.join(sys.argv[1], f"{i:03d}-{os.path.basename(p)}"))
print(len(seen), "distinct .corepb files")
EOF
fi

out="$work/runs" && rm -rf "$out" && mkdir -p "$out/micro" "$out/wire"
for r in $(seq 1 "$rounds"); do
    (cd "$work/micro-kernel" && node app) > "$out/micro/kernel.$r"
    (cd "$work/micro-proto" && node app) > "$out/micro/proto.$r"
    (cd "$work/micro-proto" && node app-scratch) > "$out/micro/scratch.$r"
    (cd "$work/wire-kernel" && node app time 5 "$inputs"/*.corepb) | sed 's/ files \([0-9]*\) rounds \([0-9]*\) accepted \([0-9]*\) ms \([0-9]*\)$/ \3 \4 ms/' > "$out/wire/kernel.$r"
    (cd "$work/wire-proto" && node app-scratch time 5 "$inputs"/*.corepb) | sed 's/ files \([0-9]*\) rounds \([0-9]*\) accepted \([0-9]*\) ms \([0-9]*\)$/ \3 \4 ms/' > "$out/wire/scratch.$r"
done
python3 "$repo/bench/json/built/median.py" "$out/micro"
python3 "$repo/bench/json/built/median.py" "$out/wire"
