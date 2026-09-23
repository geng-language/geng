#!/usr/bin/env bash
# m2-otp-app.md's rebar3 and mix rows (§OA4, §OA5, §OA9). Needs rebar3, mix and
# an OTP of their own: ~/prj/beam-experiment's devbox has them (OTP 28), so
# TOOLS defaults to its profile. Run by run.sh after the Geng builds.
#
# A Geng build's <output>.otp/ is an OTP application with src/ and a
# rebar.config (D433), so it is handed to rebar3 as a checkout and to mix as a
# path dependency as it is.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
TOOLS="${TOOLS:-$HOME/prj/beam-experiment/.devbox/nix/profile/default/bin}"
export PATH="$TOOLS:$PATH"
cd "$here"

checkout() { # checkout <build>
  rm -rf host/_checkouts && mkdir -p host/_checkouts
  cp -r "$1" host/_checkouts/counter
}

# ---- rebar3: an Erlang application whose supervisor runs the Geng server ----
rm -rf host/_build deploy
checkout lib-counter.otp
sed -i 's/{release, {host, "[^"]*"}/{release, {host, "0.1.0"}/' host/rebar.config
(cd host && rebar3 tar >/dev/null)
mkdir deploy && tar xzf host/_build/default/rel/host/host-0.1.0.tar.gz -C deploy
deploy/bin/host daemon; sleep 3
CALL='{whereis(counter_srv), gen_server:call(counter_srv, count), gen_server:call(counter_srv, count), gen_server:call(counter_srv, seed), [A || {A, _, _} <- application:which_applications()]}.'
echo "rebar3 release, 0.1.0: $(deploy/bin/host eval "$CALL")"

# ---- relup: the whole Geng application replaced (D371), by restart_application ----
checkout lib-counter2.otp
if [ ! -f host/_checkouts/counter/ebin/counter.appup ]; then
  printf '{"0.2.0", [{"0.1.0", [{restart_application, counter}]}], [{"0.1.0", [{restart_application, counter}]}]}.\n' > host/_checkouts/counter/ebin/counter.appup
fi
sed -i 's/{release, {host, "0.1.0"}/{release, {host, "0.2.0"}/' host/rebar.config
(cd host && rebar3 release >/dev/null && rebar3 relup -n host -v 0.2.0 -u 0.1.0 >/dev/null && rebar3 tar -v 0.2.0 >/dev/null)
cp host/_build/default/rel/host/host-0.2.0.tar.gz deploy/releases/
deploy/bin/host upgrade 0.2.0 | tail -1
echo "after the upgrade:         $(deploy/bin/host eval "$CALL")"
deploy/bin/host stop >/dev/null
sed -i 's/{release, {host, "0.2.0"}/{release, {host, "0.1.0"}/' host/rebar.config

# ---- mix: the build as a rebar3 path dependency of an Elixir release ----
(cd ex && MIX_HOME="$here/ex/.mix" HEX_OFFLINE=1 mix release --overwrite >/dev/null 2>&1)
echo "mix release: $(ex/_build/dev/rel/ex/bin/ex eval 'IO.inspect(Ex.count())')"
