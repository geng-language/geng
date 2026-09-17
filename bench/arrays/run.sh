#!/usr/bin/env bash
# `Array` as built against `Array` as the kernel was (docs/m1b-arr-prim.md
# §AR16): `src/Bench.gren`, `harness/wire-codec` and the front-end bundle
# itself, each built against `core` as it is and against a worktree of `core` at
# 0dc32f7, the last commit with `Gren/Kernel/Array.js`, at
# `.harness-work/core-arr-kernel`. That commit already carries §AR12's three
# fixes, so what the two columns differ by is the port and nothing else. Both
# builds use today's compiler. Each timing is ROUNDS runs, one build after the
# other, printed as medians; then the formatter's and the codec's output are
# compared line for line between the two builds.
#
#   bench/arrays/run.sh          build everything, time it, compare the output
#   ROUNDS=3 bench/arrays/run.sh fewer rounds
#   PARTS="micro fmt" bench/arrays/run.sh   only those parts (micro, wire, fmt)
#
# The survey's run, the kernel against `prototype.patch` in a worktree at
# `.harness-work/core-arr` (§AR7), is this file as of geng-lang 0890c37.
#
# Since 5b (m1b-manifest.md §MF7) a `core` is named `core` in its gren.json and
# reached through GENG_CORE, and the manifests here say so. The worktree at
# 0dc32f7 still names itself `gren-lang/core`, and a compiler from after the
# flag day refuses it: its column is a record of the measurement in §AR16, not
# something today's compiler rebuilds without editing that worktree's name.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../.." && pwd)"
work="$repo/.harness-work/arr-bench"
kernel="$repo/.harness-work/core-arr-kernel"
rounds="${ROUNDS:-5}"
parts="${PARTS:-micro wire fmt}"
export PATH="$repo/.devbox/nix/profile/default/bin:$PATH"
export GENG_BIN="$repo/vendor/gren-lang/compiler/geng"
export GENG_DEP_ERRORS=1
app="$repo/vendor/gren-lang/compiler/app"

if [ ! -d "$kernel" ]; then
    git -C "$repo/vendor/gren-lang/core" worktree add --detach "$kernel" 0dc32f7
fi

project() { # DIR CORE EXTRA-DEPS-JSON
    mkdir -p "$1/src"
    python3 - "$1" "$2" "$3" "$repo" <<'EOF'
import json, sys
d, core, extra, repo = sys.argv[1], sys.argv[2], json.loads(sys.argv[3]), sys.argv[4]
# `core` is not listed since 5b: it is the column's `GENG_CORE` (D297).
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

build() { # DIR MODULE CORE
    (cd "$1" && GENG_CORE="$3" node "$app" make "$2" --optimize --output=app > build.log 2>&1) || { cat "$1/build.log"; exit 1; }
}

out="$work/runs" && rm -rf "$out" && mkdir -p "$out"
# The differentials are written beside the timings, not into them: median.py
# reads every file in `$out` as a run.
diff="$work/diff" && rm -rf "$diff" && mkdir -p "$diff"
wire='{"github.com/geng-language/protobuf": "local:'"$repo"'/packages/protobuf", "github.com/geng-language/core-wire": "local:'"$repo"'/packages/core-wire"}'

for v in kernel built; do
    core="$repo/vendor/gren-lang/core"; [ $v = kernel ] && core="$kernel"

    if [[ " $parts " == *" micro "* ]]; then
        rm -rf "$work/micro-$v"
        project "$work/micro-$v" "$core" '{}'
        cp "$here/src/Bench.gren" "$work/micro-$v/src/"
        build "$work/micro-$v" Bench "$core"
    fi

    if [[ " $parts " == *" wire "* ]]; then
        rm -rf "$work/wire-$v"
        project "$work/wire-$v" "$core" "$wire"
        cp "$repo/harness/wire-codec/Main.gren" "$work/wire-$v/src/"
        build "$work/wire-$v" Main "$core"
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
outline["source-directories"] = [os.path.relpath(os.path.join(base, d), home) for d in outline["source-directories"]]
json.dump(outline, open(dst, "w"), indent=4)
EOF
        build "$work/fmt-$v" Main "$core"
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

# The two differentials, before the timings: the formatter over `core`'s own
# sources and the codec's `check` over every `.corepb` the wire gate left, each
# read line for line out of both builds. A timing that moves is a cost; a line
# that moves is a defect.
if [[ " $parts " == *" fmt "* ]]; then
    for v in kernel built; do
        (cd "$work/fmt-$v" && GENG_BIN="$GENG_BIN" node app fmt --check "${sources[@]}") \
            > "$diff/fmt.$v" 2>&1 || true
    done
    echo "fmt --check: kernel $(wc -l < "$diff/fmt.kernel") lines, built $(wc -l < "$diff/fmt.built") lines"
    if cmp -s "$diff/fmt.kernel" "$diff/fmt.built"
    then echo "fmt --check: identical"
    else echo "fmt --check: DIFFER"; diff "$diff/fmt.kernel" "$diff/fmt.built" | head -20; fi

    # `--check` only names the files that would change, so each build also
    # formats its own copy of those sources for real and the two trees are
    # compared. That is the formatter's whole output, not its verdict.
    # The whole `src` tree is copied, not the flat list: `Bytes/Decode.gren` and
    # `Json/Decode.gren` share a basename, and a directory is what `fmt`
    # recurses into.
    for v in kernel built; do
        rm -rf "$diff/fmt-out-$v"
        cp -r "$repo/vendor/gren-lang/core/src" "$diff/fmt-out-$v"
        (cd "$work/fmt-$v" && GENG_BIN="$GENG_BIN" node app fmt "$diff/fmt-out-$v") \
            > "$diff/fmt-write.$v" 2>&1 || true
    done
    echo "fmt output: $(find "$diff/fmt-out-built" -name '*.gren' | xargs cat | wc -l) lines over $(find "$diff/fmt-out-built" -name '*.gren' | wc -l) modules"
    if diff -r "$diff/fmt-out-kernel" "$diff/fmt-out-built" > "$diff/fmt-out.diff" 2>&1
    then echo "fmt output: identical"
    else echo "fmt output: DIFFER"; head -20 "$diff/fmt-out.diff"; fi
fi

if [[ " $parts " == *" wire "* ]]; then
    for v in kernel built; do
        (cd "$work/wire-$v" && node app check /tmp/geng-wire/dump/*/*.corepb /tmp/geng-wire/malformed/*.corepb) \
            > "$diff/check.$v" 2> "$diff/check.$v.err"
    done
    echo "check: kernel $(wc -l < "$diff/check.kernel") lines, built $(wc -l < "$diff/check.built") lines, stderr $(cat "$diff/check."*.err | wc -c) bytes"
    if cmp -s "$diff/check.kernel" "$diff/check.built"
    then echo "check: identical"
    else echo "check: DIFFER"; diff "$diff/check.kernel" "$diff/check.built" | head -20; fi
fi

for r in $(seq 1 "$rounds"); do
    for v in kernel built; do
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
