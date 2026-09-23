#!/usr/bin/env bash
# m2-interop.md §EI22: builds `app` (a library rooted at Bench) against the
# prototype Inbound package in `proto`, then times each root from driver.erl.
# The build goes to a temporary directory, since harness/fmt.py formats every
# .geng file under bench/.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../.." && pwd)"
export PATH="$repo/.devbox/nix/profile/default/bin:$PATH"
export GENG_BIN="$repo/vendor/gren-lang/compiler/geng"
build="$(mktemp -d)"
trap 'rm -rf "$build"' EXIT
cp -r "$here/app" "$here/proto" "$build/"
(cd "$build/app" && node "$repo/vendor/gren-lang/compiler/app" make Bench --output=lib >/dev/null)
erlc -o "$build/app/lib.otp/ebin" "$here/driver.erl"
erl -noshell -pa "$build/app/lib.otp/ebin" -s driver main -s init stop
