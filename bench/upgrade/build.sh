#!/usr/bin/env bash
# m2-beam-toptier.md §TT25's builds (§TT6's survey): the application `keep` at
# 0.1.0 (src/), and four 0.2.0s of it, each a whole build, for probe.erl to
# upgrade a running v1 to.
#
#   v1.otp      Store with step 0, a Row of { count }
#   logic.otp   the same types, step 1000: only logic changed
#   shape.otp   a Row of { count, total } and a state with a total: the
#               state's and the table's shapes changed; and Migrate, whose
#               root takes v1's state declared again (shape-src/)
#   worker.otp  the worker counts by two: only the worker's code changed
#   renumber.otp  the worker reads its table before it writes it, a Table.get
#               at a second type, which takes the number Store's had
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$here/../.."
export PATH="$root/.devbox/nix/profile/default/bin:$PATH"
export GENG_BIN="$root/vendor/gren-lang/compiler/geng" GENG_CORE="$root/vendor/gren-lang/core"
geng() { node "$root/vendor/gren-lang/compiler/app" "$@"; }
cd "$here"

variant() { # variant <dir>: a second project beside this one, at 0.2.0
  rm -rf "$1" && mkdir -p "$1/src"
  sed -e 's|path = "../../packages/beam"|path = "../../../packages/beam"|' \
      -e 's/^version = .*/version = "0.2.0"/' geng.toml > "$1/geng.toml"
  cp src/*.geng "$1/src/"
}

geng make Tree --output=v1 >/dev/null

variant logic
sed -i 's/^    0$/    1000/' logic/src/Store.geng

variant shape
patch -s -d shape/src -p0 < shape.patch
cp shape-src/*.geng shape/src/

variant worker
sed -i 's/loop (n + 1) table/loop (n + 2) table/' worker/src/Ticker.geng

variant renumber
patch -s -d renumber/src -p0 < renumber.patch

for d in logic shape worker renumber; do
  (cd "$d" && geng make Tree $([ "$d" = shape ] && echo Migrate) --output="$d" >/dev/null)
  rm -rf "$d.otp" && mv "$d/$d.otp" . && rm -rf "$d"
done
