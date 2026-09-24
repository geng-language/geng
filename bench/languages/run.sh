#!/usr/bin/env bash
# m2-beam-toptier.md §TT10: builds the four sides and runs driver.erl over them
# in one VM. Needs rebar3's OTP, Elixir and Gleam, which ~/prj/beam-experiment's
# devbox has (OTP 28); Geng's side is built with this repository's toolchain
# (OTP 27), whose .beam files the newer VM loads.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$here/../.."
TOOLS="${TOOLS:-$HOME/prj/beam-experiment/.devbox/nix/profile/default/bin}"
cd "$here"
(cd geng && PATH="$root/.devbox/nix/profile/default/bin:$PATH" \
  GENG_BIN="$root/vendor/gren-lang/compiler/geng" GENG_CORE="$root/vendor/gren-lang/core" \
  node "$root/vendor/gren-lang/compiler/app" make Bench --output=lib >/dev/null)
export PATH="$TOOLS:$PATH"
(cd gleam && gleam build >/dev/null)
mkdir -p erlang/ebin elixir/ebin driver-ebin
erlc -o erlang/ebin erlang/bench_erl.erl
(cd elixir && elixirc -o ebin bench_ex.ex >/dev/null)
erlc -o driver-ebin driver.erl profile.erl
# BUILD_ONLY=1 stops here, for profile.sh (m2-beam-toptier.md §TT13).
if [ -n "${BUILD_ONLY:-}" ]; then exit 0; fi
ELIXIR_EBIN="$(elixir -e 'IO.write(:code.lib_dir(:elixir))')/ebin"
erl -noshell -pa driver-ebin erlang/ebin elixir/ebin "$ELIXIR_EBIN" gleam/build/dev/erlang/*/ebin geng/lib.otp/ebin \
  -s driver main
