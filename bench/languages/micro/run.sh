#!/usr/bin/env bash
# m2-beam-toptier.md §TT14: run one of the micro-benchmarks, against the build
# run.sh made (BUILD_ONLY=1 ../run.sh first if there is none).
#
#   ./run.sh dict_micro | split_micro | server_micro | server_parts | call_parts
#          | alloc | gctrace | slowstate [self|spawn]
#
# call_loops and the patched builds of §TT16 run through ./variant.sh.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
TOOLS="${TOOLS:-$HOME/prj/beam-experiment/.devbox/nix/profile/default/bin}"
export PATH="$TOOLS:$PATH"
cd "$here/.."
mkdir -p micro/ebin
erlc -o micro/ebin micro/*.erl
mod="$1"; shift
paths=(-pa driver-ebin micro/ebin erlang/ebin gleam/build/dev/erlang/*/ebin geng/lib.otp/ebin)
case "$mod" in
  slowstate|gctrace) exec erl -noshell "${paths[@]}" -run "$mod" main "${1:-self}" ;;
  *) exec erl -noshell "${paths[@]}" -s "$mod" main ;;
esac
