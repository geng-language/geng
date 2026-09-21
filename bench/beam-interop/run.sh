#!/usr/bin/env bash
# m2-interop.md's probes: builds the scratch application (Main reaches every
# function the probes call, since only what `main` reaches is emitted, §EI2),
# then runs the three escripts. Their output is §EI2–§EI5's tables.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$here/../.."
export PATH="$root/.devbox/nix/profile/default/bin:$PATH" GENG_BIN="$root/vendor/gren-lang/compiler/geng"
cd "$here"
node "$root/vendor/gren-lang/compiler/app" make Main --output=app
# The rules' gen_server glue, which a build no longer carries (§EI12).
erlc -pa app.ebin triv.erl sup_probe.erl "$root/packages/beam/runtime/geng_rt_server.erl"
status=0; ./app || status=$?; echo " (exit $status)"
escript probe.escript
escript probe2.escript
escript probe3.escript
