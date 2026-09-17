#!/usr/bin/env bash
# `Bytes` as built against `Bytes` as the kernel was (docs/m1b-bytes-prim.md
# §BY14): src/Bench.gren and harness/wire-codec built against `core` as it is,
# and against a worktree of `core` at 73cb621, the last commit with Bytes.js, at
# .harness-work/core-kernel. Both builds use today's compiler, so both have the
# float bits primitives' shared buffer (§BY10). Each timing is ROUNDS runs, one
# build after the other, printed as medians; then the codec's `check` over every
# file is compared line for line between the two builds.
#
#   bench/bytes/run.sh             build everything, time Bench and the codec, compare `check`
#   WIRE_INPUTS=DIR bench/bytes/run.sh   the .corepb files for the codec's timing
#                                  (default: the distinct files under
#                                  /tmp/geng-wire/dump, which harness/wire.py leaves)
#
# The survey's run, the kernel against prototype.patch with scratchify.py's hand
# patch (§BY2.2, §BY4), is this file as of geng-lang 3817d17.
#
# Since 5b (m1b-manifest.md §MF7) a `core` is named `core` in its gren.json and
# reached through GENG_CORE, and the manifests here say so. The worktree at
# 73cb621 still names itself `gren-lang/core`, and a compiler from after the
# flag day refuses it: its column is a record of the measurement in §BY14, not
# something today's compiler rebuilds without editing that worktree's name.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../.." && pwd)"
work="$repo/.harness-work/bytes-bench"
kernel="$repo/.harness-work/core-kernel"
rounds="${ROUNDS:-5}"
export PATH="$repo/.devbox/nix/profile/default/bin:$PATH"
export GENG_BIN="$repo/vendor/gren-lang/compiler/geng"
app="$repo/vendor/gren-lang/compiler/app"

if [ ! -d "$kernel" ]; then
    git -C "$repo/vendor/gren-lang/core" worktree add --detach "$kernel" 73cb621
fi

project() { # DIR CORE EXTRA-DEPS-JSON
    mkdir -p "$1/src"
    python3 - "$1" "$2" "$3" <<'EOF'
import json, sys
d, core, extra = sys.argv[1], sys.argv[2], json.loads(sys.argv[3])
# `core` is not listed since 5b: it is the column's `GENG_CORE` (D297).
repo = sys.argv[1].split("/.harness-work/")[0]
direct = {"github.com/geng-language/stream": "local:" + repo + "/packages/stream",
          "github.com/geng-language/node": "local:" + repo + "/vendor/gren-lang/node",
          "github.com/geng-language/url": "local:" + repo + "/packages/url"}
direct.update(extra)
json.dump({"type": "application", "platform": "node", "source-directories": ["src"],
           "gren-version": "0.6.6",
           "dependencies": {"direct": direct, "indirect": {}}},
          open(d + "/gren.json", "w"), indent=4)
EOF
}

wire='{"github.com/geng-language/protobuf": "local:'"$repo"'/packages/protobuf", "github.com/geng-language/core-wire": "local:'"$repo"'/packages/core-wire"}'
for v in kernel built; do
    core="$repo/vendor/gren-lang/core"; [ $v = kernel ] && core="$kernel"
    rm -rf "$work/micro-$v" "$work/wire-$v"
    project "$work/micro-$v" "$core" '{}'
    cp "$here/src/Bench.gren" "$work/micro-$v/src/"
    project "$work/wire-$v" "$core" "$wire"
    cp "$repo/harness/wire-codec/Main.gren" "$work/wire-$v/src/"
    (cd "$work/micro-$v" && GENG_CORE="$core" node "$app" make Bench --optimize --output=app > build.log 2>&1) || { cat "$work/micro-$v/build.log"; exit 1; }
    (cd "$work/wire-$v" && GENG_CORE="$core" node "$app" make Main --optimize --output=app > build.log 2>&1) || { cat "$work/wire-$v/build.log"; exit 1; }
done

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
print(len(seen), "distinct .corepb files,", sum(os.path.getsize(os.path.join(sys.argv[1], f)) for f in os.listdir(sys.argv[1])), "bytes")
EOF
fi

# `check` over every file wire.py wrote and every malformed one, as §BY2.1 did.
out="$work/runs" && rm -rf "$out" && mkdir -p "$out/micro" "$out/wire" "$out/check"
for v in kernel built; do
    (cd "$work/wire-$v" && node app check /tmp/geng-wire/dump/*/*.corepb /tmp/geng-wire/malformed/*.corepb) > "$out/check/$v" 2> "$out/check/$v.err"
done
echo "check: kernel $(wc -l < "$out/check/kernel") lines, built $(wc -l < "$out/check/built") lines, stderr $(cat "$out/check/"*.err | wc -c) bytes"
if cmp -s "$out/check/kernel" "$out/check/built"; then echo "check: identical"; else echo "check: DIFFER"; diff "$out/check/kernel" "$out/check/built" | head -20; fi

for r in $(seq 1 "$rounds"); do
    (cd "$work/micro-kernel" && node app) > "$out/micro/kernel.$r"
    (cd "$work/micro-built" && node app) > "$out/micro/built.$r"
    (cd "$work/wire-kernel" && node app time 5 "$inputs"/*.corepb) | sed 's/ files \([0-9]*\) rounds \([0-9]*\) accepted \([0-9]*\) ms \([0-9]*\)$/ \3 \4 ms/' > "$out/wire/kernel.$r"
    (cd "$work/wire-built" && node app time 5 "$inputs"/*.corepb) | sed 's/ files \([0-9]*\) rounds \([0-9]*\) accepted \([0-9]*\) ms \([0-9]*\)$/ \3 \4 ms/' > "$out/wire/built.$r"
done
python3 "$repo/bench/json/built/median.py" "$out/micro"
python3 "$repo/bench/json/built/median.py" "$out/wire"
