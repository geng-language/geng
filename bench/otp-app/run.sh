#!/usr/bin/env bash
# m2-otp-app.md's survey and its build, rerun: three Geng library builds, each
# an OTP application (D433), then OTP's own tools over them (probe.escript) and
# rebar3 and mix (otp.sh).
#
#   lib-counter.otp    Counter, application counter 0.1.0, step 0, whose tree
#                      (Tree) runs it as counter_srv (D436)
#   lib-other.otp      Other, application other 0.1.0 (other/)
#   lib-counter2.otp   Counter again, counter 0.2.0 with step 1000 (v2/)
#   hello, hello.otp   Hello, a main: application hello 0.1.0 (hello/)
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$here/../.."
export PATH="$root/.devbox/nix/profile/default/bin:$PATH"
export GENG_BIN="$root/vendor/gren-lang/compiler/geng" GENG_CORE="$root/vendor/gren-lang/core"
geng() { node "$root/vendor/gren-lang/compiler/app" "$@"; }
cd "$here"

# another project beside this one: its manifest with a name, a version, and
# the beam package one directory further away
project() { # project <dir> <name> <version> [keep the tree]
  rm -rf "$1" && mkdir -p "$1/src"
  sed -e 's|path = "../../packages/beam"|path = "../../../packages/beam"|' \
      -e "s/^name = .*/name = \"$2\"/" -e "s/^version = .*/version = \"$3\"/" geng.toml > "$1/geng.toml"
  [ "${4:-}" = tree ] || sed -i '/^supervisor = /d' "$1/geng.toml"
}

geng make Counter --output=lib-counter >/dev/null
project other other 0.1.0
cp src/Other.geng other/src/
(cd other && geng make Other --output=lib-other >/dev/null)
project v2 counter 0.2.0 tree
sed 's/^    0$/    1000/' src/Counter.geng > v2/src/Counter.geng
cp src/Tree.geng v2/src/
(cd v2 && geng make Counter --output=lib-counter2 >/dev/null)
project hello hello 0.1.0
cp src/Hello.geng hello/src/
(cd hello && geng make Hello --output=hello >/dev/null)
mv -f hello/hello hello.escript
for d in lib-other:other lib-counter2:v2 hello:hello; do
  rm -rf "${d%%:*}.otp" && mv "${d#*:}/${d%%:*}.otp" .
done
escript probe.escript
./otp.sh
