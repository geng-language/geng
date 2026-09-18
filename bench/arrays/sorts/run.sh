#!/usr/bin/env bash
# Build `Sorts` against `core` as it is (or against GENG_CORE, if set) and
# compare its output with `expected.txt`, which is the fixed-width sort before
# D330 (docs/m1b-arr-prim.md §AR17). Silent and 0 when they agree.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
export PATH="$repo/.devbox/nix/profile/default/bin:$PATH"
export GENG_BIN="$repo/vendor/gren-lang/compiler/geng"
export GENG_DEP_ERRORS=1
export GENG_CORE="${GENG_CORE:-$repo/vendor/gren-lang/core}"
cd "$here"
node "$repo/vendor/gren-lang/compiler/app" make Sorts --optimize --output=app > build.log 2>&1 || { cat build.log; exit 1; }
node app | diff -u expected.txt -
