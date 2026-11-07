#!/usr/bin/env bash
# The fast path against the Geng parser, over JSONTestSuite's parsing and
# transform files and extra/, or over a directory of texts:
#   ./check.sh [DIR]
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; repo="$here/../.."
compiler="$repo/vendor/gren-lang/compiler"; node="$repo/.devbox/nix/profile/default/bin/node"
export GENG_BIN="$compiler/geng" GENG_CORE="$repo/vendor/gren-lang/core"
cd "$here"
dir="${1:-}"
if [ -z "$dir" ]; then
  dir="$here/texts"; rm -rf "$dir"; mkdir -p "$dir"
  cp "$repo"/vendor/JSONTestSuite/test_parsing/* "$repo"/vendor/JSONTestSuite/test_transform/* extra/* "$dir"/
fi
"$node" "$compiler/app" make Bench --output=app >/dev/null
# The reference: `core` before the rows (CORE_REF), its Geng code on the BEAM.
# Not GENG_EXTERN_BODIES=1, which the beam backend does not read.
ref="$here/ref-core"; rm -rf "$ref"; mkdir -p "$ref"
git -C "$GENG_CORE" archive "${CORE_REF:-6dee4df}" | tar -x -C "$ref"
GENG_CORE="$ref" "$node" "$compiler/app" make Bench --output=before >/dev/null
erlc check.erl
erl -noshell -pa app.otp/ebin -pa . -eval "check:dump([\"$dir\", \"fast.out\"])."
erl -noshell -pa before.otp/ebin -pa . -eval "check:dump([\"$dir\", \"before.out\"])."
erl -noshell -pa . -eval 'check:compare(["fast.out", "before.out"]).'
