#!/usr/bin/env bash
# m2-otp-app.md's rebar3 and mix rows (§OA4, §OA5). Needs rebar3, mix and an
# OTP of their own: ~/prj/beam-experiment's devbox has them (OTP 28), so
# TOOLS defaults to its profile. Run by run.sh after the two Geng builds.
#
# A Geng build is handed to rebar3 as a checkout whose src/ is the Erlang the
# build wrote (lib-counter.ebin/*.erl) and the rows' Erlang from each package's
# src/Ext, which a build keeps only as .beam, and an .app.src written by hand.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$here/../.."
TOOLS="${TOOLS:-$HOME/prj/beam-experiment/.devbox/nix/profile/default/bin}"
export PATH="$TOOLS:$PATH"
cd "$here"

checkout() { # checkout <dir> <ebin> <vsn>
  rm -rf "$1"; mkdir -p "$1/src" "$1/ebin"
  cp "$2"/*.erl "$root"/packages/beam/src/Ext/*.erl "$root"/vendor/gren-lang/core/src/Ext/*.erl "$1/src/"
  printf '{application, counter, [{description, "a Geng library build"}, {vsn, "%s"}, {registered, []}, {applications, [kernel, stdlib, crypto]}]}.\n' "$3" > "$1/src/counter.app.src"
  echo '{erl_opts, [debug_info]}.' > "$1/rebar.config"
}

# ---- rebar3: an Erlang application whose supervisor runs the Geng server ----
rm -rf host/_build deploy
mkdir -p host/_checkouts
checkout host/_checkouts/counter lib-counter.ebin 0.1.0
sed -i 's/{release, {host, "[^"]*"}/{release, {host, "0.1.0"}/' host/rebar.config
(cd host && rebar3 tar >/dev/null)
mkdir deploy && tar xzf host/_build/default/rel/host/host-0.1.0.tar.gz -C deploy
deploy/bin/host daemon; sleep 3
CALL='{whereis(counter_srv), gen_server:call(counter_srv, count), gen_server:call(counter_srv, count), gen_server:call(counter_srv, seed), [A || {A, _, _} <- application:which_applications()]}.'
echo "rebar3 release, 0.1.0: $(deploy/bin/host eval "$CALL")"

# ---- relup: the whole Geng application replaced (D371), by restart_application ----
checkout host/_checkouts/counter lib-counter2.ebin 0.2.0
printf '{"0.2.0", [{"0.1.0", [{restart_application, counter}]}], [{"0.1.0", [{restart_application, counter}]}]}.\n' > host/_checkouts/counter/ebin/counter.appup
sed -i 's/{release, {host, "0.1.0"}/{release, {host, "0.2.0"}/' host/rebar.config
(cd host && rebar3 release >/dev/null && rebar3 relup -n host -v 0.2.0 -u 0.1.0 >/dev/null && rebar3 tar -v 0.2.0 >/dev/null)
cp host/_build/default/rel/host/host-0.2.0.tar.gz deploy/releases/
deploy/bin/host upgrade 0.2.0 | tail -1
echo "after the upgrade:         $(deploy/bin/host eval "$CALL")"
deploy/bin/host stop >/dev/null
sed -i 's/{release, {host, "0.2.0"}/{release, {host, "0.1.0"}/' host/rebar.config

# ---- mix: the same checkout as a rebar3 path dependency of an Elixir release ----
checkout holder_dep lib-counter.ebin 0.1.0
(cd ex && MIX_HOME="$here/ex/.mix" HEX_OFFLINE=1 mix release --overwrite >/dev/null 2>&1)
echo "mix release: $(ex/_build/dev/rel/ex/bin/ex eval 'IO.inspect(Ex.count())')"
