#!/usr/bin/env bash
# m2-beam-toptier.md §TT23: builds `app` (a library rooted at Bench) against
# packages/beam, then times each root from driver.erl. The build goes to a
# temporary directory, as bench/inbound's does.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../.." && pwd)"
export PATH="$repo/.devbox/nix/profile/default/bin:$PATH"
export GENG_BIN="$repo/vendor/gren-lang/compiler/geng"
export GENG_CORE="$repo/vendor/gren-lang/core"
build="$(mktemp -d)"
trap 'rm -rf "$build"' EXIT
mkdir -p "$build/bench/table"
cp -r "$here/app" "$build/bench/table/"
ln -s "$repo/packages" "$build/packages"
(cd "$build/bench/table/app" && node "$repo/vendor/gren-lang/compiler/app" make Bench --output=lib >/dev/null)
erlc -o "$build/bench/table/app/lib.otp/ebin" "$here/driver.erl" "$here/checkcost.erl"
erl -noshell +S 1 -pa "$build/bench/table/app/lib.otp/ebin" -s driver main -s init stop
erl -noshell +S 1 -pa "$build/bench/table/app/lib.otp/ebin" -s checkcost main
