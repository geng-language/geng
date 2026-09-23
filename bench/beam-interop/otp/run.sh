#!/usr/bin/env bash
# m2-interop.md §EI16's figures: what a call to a `geng_server` costs against
# the size of the state it holds, beside a plain gen_server that hands the same
# state through a checked root on every call (the shape D407 rules out).
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$here/../../.."
export PATH="$root/.devbox/nix/profile/default/bin:$PATH" GENG_BIN="$root/vendor/gren-lang/compiler/geng"
work="$root/.harness-work/bench-otp"
rm -rf "$work"; mkdir -p "$work"
cp -r "$here/src" "$work/src"
printf '[application]\ngeng = "0.6.0 <= v < 0.7.0"\nruntime = "beam"\ntarget = "beam"\n\n[dependencies]\n"github.com/geng-language/beam" = "0.1.0 <= v < 0.2.0"\n\n[sources]\n"github.com/geng-language/beam" = { path = "%s" }\n' "$root/packages/beam" > "$work/geng.toml"
cd "$work"
node "$root/vendor/gren-lang/compiler/app" make Bench --output=lib > /dev/null
erlc -o "$work" "$here/otp.erl"
erl -noshell -pa lib.otp/ebin -pa "$work" -s otp main
