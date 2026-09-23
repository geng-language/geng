#!/usr/bin/env bash
# m2-interop.md §EI14's figures: what D401's checks cost a call from Erlang.
# Builds corpus/interop's library-roots and normalize together as one library
# and times each checked root against the unchecked entry Geng calls, 'f$geng'.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$here/../../.."
export PATH="$root/.devbox/nix/profile/default/bin:$PATH" GENG_BIN="$root/vendor/gren-lang/compiler/geng"
work="$root/.harness-work/bench-f3"
rm -rf "$work"; mkdir -p "$work/src"
cp -r "$root/corpus/interop/library-roots/src/." "$root/corpus/interop/normalize/src/." "$work/src/"
printf '[application]\ngeng = "0.6.0 <= v < 0.7.0"\nruntime = "beam"\ntarget = "beam"\n\n[dependencies]\n' > "$work/geng.toml"
cd "$work"
node "$root/vendor/gren-lang/compiler/app" make Library Boundary --output=lib > /dev/null
erlc -o "$work" "$here/f3.erl"
erl -noshell -pa lib.otp/ebin -pa "$work" -s f3 main
