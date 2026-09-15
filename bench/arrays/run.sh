#!/usr/bin/env bash
# What `Array` costs as Geng source (docs/m1b-arr-prim.md): `src/Bench.gren`,
# `harness/wire-codec` and the front-end bundle itself, each built against
# `core` as it is (the kernel's `Array.js`) and against the prototype, which is
# `prototype.patch` applied to a worktree of `core` at `.harness-work/core-arr`.
# Each timing is ROUNDS runs, one build after the other, printed as medians.
#
#   bench/arrays/run.sh          build everything and time it
#   ROUNDS=3 bench/arrays/run.sh fewer rounds
#   PARTS="micro fmt" bench/arrays/run.sh   only those parts (micro, wire, fmt)
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../.." && pwd)"
work="$repo/.harness-work/arr-bench"
proto="$repo/.harness-work/core-arr"
rounds="${ROUNDS:-5}"
parts="${PARTS:-micro wire fmt}"
export PATH="$repo/.devbox/nix/profile/default/bin:$PATH"
export GENG_BIN="$repo/vendor/gren-lang/compiler/geng"
export GENG_DEP_ERRORS=1
app="$repo/vendor/gren-lang/compiler/app"

if [ ! -d "$proto" ]; then
    git -C "$repo/vendor/gren-lang/core" worktree add --detach "$proto" HEAD
    git -C "$proto" apply "$here/prototype.patch"
fi

project() { # DIR CORE EXTRA-DEPS-JSON
    mkdir -p "$1/src"
    python3 - "$1" "$2" "$3" "$repo" <<'EOF'
import json, sys
d, core, extra, repo = sys.argv[1], sys.argv[2], json.loads(sys.argv[3]), sys.argv[4]
direct = {"gren-lang/core": "local:" + core, "gren-lang/node": "local:" + repo + "/vendor/gren-lang/node"}
direct.update(extra)
json.dump({"type": "application", "platform": "node", "source-directories": ["src"],
           "gren-version": "0.6.6",
           "dependencies": {"direct": direct, "indirect": {"gren-lang/url": "6.0.0"}}},
          open(d + "/gren.json", "w"), indent=4)
EOF
}

build() { # DIR MODULE
    (cd "$1" && node "$app" make "$2" --optimize --output=app > build.log 2>&1) || { cat "$1/build.log"; exit 1; }
}

out="$work/runs" && rm -rf "$out" && mkdir -p "$out"
wire='{"geng/protobuf": "local:'"$repo"'/packages/protobuf", "geng/core-wire": "local:'"$repo"'/packages/core-wire"}'

for v in kernel proto; do
    core="$repo/vendor/gren-lang/core"; [ $v = proto ] && core="$proto"

    if [[ " $parts " == *" micro "* ]]; then
        rm -rf "$work/micro-$v"
        project "$work/micro-$v" "$core" '{}'
        cp "$here/src/Bench.gren" "$work/micro-$v/src/"
        build "$work/micro-$v" Bench
    fi

    if [[ " $parts " == *" wire "* ]]; then
        rm -rf "$work/wire-$v"
        project "$work/wire-$v" "$core" "$wire"
        cp "$repo/harness/wire-codec/Main.gren" "$work/wire-$v/src/"
        build "$work/wire-$v" Main
    fi

    # The front-end bundle: `geng fmt` is the array-heaviest program in the
    # tree (the census in §AR1), and it is built from the compiler's own
    # `gren.json` with `core` pointed at this column's.
    if [[ " $parts " == *" fmt "* ]]; then
        rm -rf "$work/fmt-$v"
        mkdir -p "$work/fmt-$v"
        python3 - "$repo/vendor/gren-lang/compiler/gren.json" "$work/fmt-$v/gren.json" "$core" <<'EOF'
import json, os, sys
src, dst, core = sys.argv[1], sys.argv[2], sys.argv[3]
base, home = os.path.dirname(src), os.path.dirname(dst)
outline = json.load(open(src))
# Every `local:` dependency is relative to the outline that names it, and a
# source directory has to stay relative, so both are rewritten for the new home.
direct = outline["dependencies"]["direct"]
for name, where in direct.items():
    if where.startswith("local:"):
        direct[name] = "local:" + os.path.relpath(os.path.join(base, where[len("local:"):]), home)
direct["gren-lang/core"] = "local:" + os.path.relpath(core, home)
outline["source-directories"] = [os.path.relpath(os.path.join(base, d), home) for d in outline["source-directories"]]
json.dump(outline, open(dst, "w"), indent=4)
EOF
        build "$work/fmt-$v" Main
    fi
done

# What `fmt --check` reads: every `.gren` under `core`'s own src, which is the
# same input for both columns.
sources=()
while IFS= read -r f; do sources+=("$f"); done < <(find "$repo/vendor/gren-lang/core/src" -name '*.gren' | sort)
echo "fmt inputs: ${#sources[@]} modules"

inputs="$work/inputs"
if [[ " $parts " == *" wire "* ]] && [ ! -d "$inputs" ]; then
    mkdir -p "$inputs"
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

for r in $(seq 1 "$rounds"); do
    for v in kernel proto; do
        if [[ " $parts " == *" micro "* ]]; then
            (cd "$work/micro-$v" && node app) >> "$out/$v.$r"
        fi
        if [[ " $parts " == *" wire "* ]]; then
            (cd "$work/wire-$v" && node app time 5 "$inputs"/*.corepb) \
                | sed 's/ files \([0-9]*\) rounds \([0-9]*\) accepted \([0-9]*\) ms \([0-9]*\)$/ \3 \4 ms/' >> "$out/$v.$r"
        fi
        if [[ " $parts " == *" fmt "* ]]; then
            start=$(date +%s%3N)
            (cd "$work/fmt-$v" && GENG_BIN="$GENG_BIN" node app fmt --check "${sources[@]}" > fmt.log 2>&1) || true
            end=$(date +%s%3N)
            echo "fmt --check core/src $(grep -c . "$work/fmt-$v/fmt.log" || true) $((end - start)) ms" >> "$out/$v.$r"
        fi
    done
done
python3 "$repo/bench/json/built/median.py" "$out"
