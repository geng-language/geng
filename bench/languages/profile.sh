#!/usr/bin/env bash
# m2-beam-toptier.md §TT13: profile one workload of one language.
#
#   ./profile.sh LANG WORKLOAD [SECONDS] [perf|sample]
#
# LANG is erlang, elixir, gleam or geng; WORKLOAD is fib, map_sum, word_count
# or server_calls. `sample` (the default) is the in-VM stack sampler in
# profile.erl and needs nothing; `perf` samples from outside with the JIT's
# symbol map and needs kernel.perf_event_paranoid <= 1
# (`sudo sysctl kernel.perf_event_paranoid=1`, which lasts until a reboot).
# Set NOBUILD=1 to skip rebuilding the four sides.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
lang="$1"; workload="$2"; seconds="${3:-10}"; mode="${4:-sample}"
TOOLS="${TOOLS:-$HOME/prj/beam-experiment/.devbox/nix/profile/default/bin}"
cd "$here"
[ -n "${NOBUILD:-}" ] || BUILD_ONLY=1 ./run.sh
export PATH="$TOOLS:$PATH"
ELIXIR_EBIN="$(elixir -e 'IO.write(:code.lib_dir(:elixir))')/ebin"
paths=(-pa driver-ebin erlang/ebin elixir/ebin "$ELIXIR_EBIN" gleam/build/dev/erlang/*/ebin geng/lib.otp/ebin)
out="$here/profiles"; mkdir -p "$out"
case "$mode" in
  sample)
    erl -noshell "${paths[@]}" -run profile main "$lang" "$workload" "$seconds" sample \
      | tee "$out/$lang-$workload.sample.txt" ;;
  perf)
    data="$out/$lang-$workload.perf.data"
    perf record -F 999 -g -o "$data" -- \
      erl +JPperf true -noshell "${paths[@]}" -run profile main "$lang" "$workload" "$seconds" loop
    # Flat self time by symbol, with the scheduler's idle wait (the dirty
    # schedulers and the main scheduler parked) left out of the total.
    perf report -i "$data" --no-children --sort symbol -g none --stdio \
      --percent-limit 0.7 2>/dev/null \
      | grep -v '^#' | grep -v '^$' | head -45 | tee "$out/$lang-$workload.perf.txt" ;;
  *) echo "mode is perf or sample" >&2; exit 2 ;;
esac
