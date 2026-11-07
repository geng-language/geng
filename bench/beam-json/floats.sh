#!/usr/bin/env bash
# The float rows against core before them: ./floats.sh [RANDOM-COUNT]
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; repo="$here/../.."
compiler="$repo/vendor/gren-lang/compiler"; node="$repo/.devbox/nix/profile/default/bin/node"
export GENG_BIN="$compiler/geng" GENG_CORE="$repo/vendor/gren-lang/core"
cd "$here"
"$node" "$compiler/app" make Bench --output=app >/dev/null
# The reference: `core` before the rows (CORE_REF), its Geng code on the BEAM.
# Not GENG_EXTERN_BODIES=1, which the beam backend does not read.
ref="$here/ref-core"; rm -rf "$ref"; mkdir -p "$ref"
git -C "$GENG_CORE" archive "${CORE_REF:-6dee4df}" | tar -x -C "$ref"
GENG_CORE="$ref" "$node" "$compiler/app" make Bench --output=before >/dev/null
erlc floats.erl
erl -noshell -pa app.otp/ebin -pa . -eval "floats:dump([\"floats-fast.out\", \"${1:-1000000}\"])."
erl -noshell -pa before.otp/ebin -pa . -eval "floats:dump([\"floats-before.out\", \"${1:-1000000}\"])."
erl -noshell -pa . -eval 'floats:compare(["floats-fast.out", "floats-before.out"]).'
