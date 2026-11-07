#!/usr/bin/env bash
# Build the Geng side and run run.erl: ./run.sh [ITEMS] [profile]
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$here/../.."
compiler="$repo/vendor/gren-lang/compiler"
export GENG_BIN="$compiler/geng" GENG_CORE="$repo/vendor/gren-lang/core"
cd "$here"
"$repo/.devbox/nix/profile/default/bin/node" "$compiler/app" make Bench --output=app >/dev/null
erlc run.erl
erl -noshell -pa app.otp/ebin -pa . -eval "run:main([$(printf '"%s",' "$@" | sed 's/,$//')]), halt()."
