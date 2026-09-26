#!/usr/bin/env bash
# m2-beam-toptier.md §TT41: builds both sides of the fan-out and runs the
# driver over them in one VM, with this repository's toolchain.
#
#   ./run.sh [WORKLOAD ...]     (sequential, fanout, fanout_raced, fibers)
#
# BUILD_ONLY=1 stops after the build, for perf.sh. VARIANTS="a b" runs against
# the build with variants/a.diff and b.diff applied, in order, to a copy of its
# sources, as bench/languages/micro/variant.sh does; the build is not touched.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$here/../.."
export PATH="$root/.devbox/nix/profile/default/bin:$PATH"
cd "$here"
(cd geng && GENG_BIN="$root/vendor/gren-lang/compiler/geng" GENG_CORE="$root/vendor/gren-lang/core" \
  node "$root/vendor/gren-lang/compiler/app" make Fanout --output=lib >/dev/null)
mkdir -p ebin
erlc -o ebin erlang/fanout_erl.erl fanout_driver.erl
variant=()
if [ -n "${VARIANTS:-}" ]; then
  work="$here/variant-work"
  rm -rf "$work"; mkdir -p "$work/src" "$work/ebin"
  cp -r geng/lib.otp/src/. "$work/src/"
  for p in $VARIANTS; do patch -s -d "$work/src" -p1 < "$here/variants/$p.diff"; done
  for f in $(cd "$work/src" && find . -name '*.erl'); do
    cmp -s "$work/src/$f" "geng/lib.otp/src/$f" || erlc -o "$work/ebin" "$work/src/$f"
  done
  # -pa reverses its list, so the variant goes in a flag of its own, last.
  variant=(-pa "$work/ebin")
  echo "variants: $VARIANTS"
fi
if [ -n "${BUILD_ONLY:-}" ]; then exit 0; fi
exec erl -noshell ${ERL_FLAGS_EXTRA:-} -pa ebin geng/lib.otp/ebin "${variant[@]}" -run fanout_driver main "$@"
