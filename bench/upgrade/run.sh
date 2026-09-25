#!/usr/bin/env bash
# m2-beam-toptier.md §TT25: the builds (build.sh), then every probe (probe.erl)
# in a node of its own, into results.txt.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
export PATH="$here/../../.devbox/nix/profile/default/bin:$PATH"
cd "$here"
[ -n "${NOBUILD:-}" ] || ./build.sh
erlc probe.erl
for run in "load logic" "load shape" "load worker" "load renumber" "restart logic" \
           "memo logic" "declare shape" "migrate logic" "migrate shape"; do
  echo "=== $run"
  timeout 60 erl -noshell -pa v1.otp/ebin -pa . -s probe main $run 2>&1 || true
done > results.txt
rm -f erl_crash.dump
grep -c '^===' results.txt
