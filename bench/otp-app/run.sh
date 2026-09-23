#!/usr/bin/env bash
# m2-otp-app.md's survey, rerun: three Geng library builds, then OTP's own
# tools over them (probe.escript) and rebar3 and mix (otp.sh).
#
#   lib-counter.ebin   Counter, step 0
#   lib-other.ebin     Other, a second library of the same project
#   lib-counter2.ebin  Counter again with step 1000, a second version (v2/)
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$here/../.."
export PATH="$root/.devbox/nix/profile/default/bin:$PATH"
export GENG_BIN="$root/vendor/gren-lang/compiler/geng" GENG_CORE="$root/vendor/gren-lang/core"
geng() { node "$root/vendor/gren-lang/compiler/app" "$@"; }
cd "$here"
geng make Counter --output=lib-counter >/dev/null
geng make Other --output=lib-other >/dev/null
rm -rf v2 && mkdir -p v2/src
sed 's|path = "../../packages/beam"|path = "../../../packages/beam"|' geng.toml > v2/geng.toml
sed 's/^    0$/    1000/' src/Counter.geng > v2/src/Counter.geng
(cd v2 && geng make Counter --output=lib-counter2 >/dev/null)
rm -rf lib-counter2.ebin && mv v2/lib-counter2.ebin lib-counter2.ebin
escript probe.escript
./otp.sh
