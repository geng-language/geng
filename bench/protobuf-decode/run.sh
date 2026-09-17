#!/usr/bin/env bash
# Build three variants of Main -- nothing, `decode` only, `canonical` only --
# each with --optimize, and time each three times. `./run.sh <label>` labels the
# lines. The builds go to a temporary directory, not beside the source, because
# `harness/fmt.py` formats every `.geng` file under `bench/`.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../.." && pwd)"
label="${1:-now}"
export PATH="$repo/.devbox/nix/profile/default/bin:$PATH"
export GENG_BIN="$repo/vendor/gren-lang/compiler/geng"
rounds="${ROUNDS:-10}"
build="$(mktemp -d)"
trap 'rm -rf "$build"' EXIT
cd "$here"
for variant in "none 0 0" "decode $rounds 0" "canonical 0 $rounds"; do
    set -- $variant
    mkdir -p "$build/$1/src"
    sed -e "s/DECODE/$2/" -e "s/CANONICAL/$3/" src/Main.geng >"$build/$1/src/Main.geng"
    cp "$repo/corpus/accept/protobuf-messages/src/Demo.geng" "$build/$1/src/"
    sed -e '/^source-directories = /d' -e "s#path = \"../../#path = \"$repo/#g" geng.toml >"$build/$1/geng.toml"
    (cd "$build/$1" && node "$repo/vendor/gren-lang/compiler/app" make Main --optimize --output="../app-$1" >/dev/null)
done
for v in none decode canonical; do
    for i in 1 2 3; do
        printf '%s %s: ' "$label" "$v"
        /usr/bin/time -f "%e s" node "$build/app-$v" 2>&1 | tr '\n' ' '
        echo
    done
done
