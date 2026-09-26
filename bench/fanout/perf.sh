#!/usr/bin/env bash
# m2-beam-toptier.md §TT41: profile one Geng row with perf, as
# bench/languages/profile.sh does, flat self time by symbol.
#
#   ./perf.sh NAME WORKLOAD SERVERS ARG... SECONDS
#
# Needs kernel.perf_event_paranoid <= 1. Set NOBUILD=1 to skip the build.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$here/../.."
export PATH="$root/.devbox/nix/profile/default/bin:$PATH"
cd "$here"
[ -n "${NOBUILD:-}" ] || BUILD_ONLY=1 ./run.sh  # applies VARIANTS too
name="$1"; shift
out="$here/profiles"; mkdir -p "$out"
data="$out/$name.perf.data"
perf record -F 999 -g -o "$data" -- \
  erl +JPperf true -noshell ${ERL_FLAGS_EXTRA:-} -pa ebin geng/lib.otp/ebin ${VARIANTS:+-pa variant-work/ebin} -run fanout_driver loop "$@" 2>&1 | tail -1
perf report -i "$data" --no-children --sort symbol -g none --stdio --percent-limit 0.7 2>/dev/null \
  | grep -v '^#' | grep -v '^$' | head -45 | tee "$out/$name.perf.txt"
