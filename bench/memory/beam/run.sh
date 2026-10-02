#!/usr/bin/env bash
# docs/m3-memory.md §MM15: build Parked.geng for the BEAM with the fork, then
# run beam_parked.erl's probes, each in a memory-capped erl.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../../.." && pwd)
work="$repo/.harness-work/memory-beam"
export PATH="$repo/.devbox/nix/profile/default/bin:$PATH"
export GENG_BIN="$repo/vendor/gren-lang/compiler/geng" GENG_CORE="$repo/vendor/gren-lang/core"
cap() { systemd-run --user --scope -q -p MemoryMax=6G -p MemorySwapMax=0 -- timeout 300 "$@"; }

mkdir -p "$work/src"
cp "$here/Parked.geng" "$work/src/"
cat > "$work/geng.toml" <<TOML
[application]
geng = "0.6.0 <= v < 0.7.0"
runtime = "beam"
target = "beam"
TOML
cp "$here/Closed.geng" "$work/src/"
(cd "$work" && cap node "$repo/vendor/gren-lang/compiler/app" make Parked --output=app >/dev/null)
(cd "$work" && cap node "$repo/vendor/gren-lang/compiler/app" make Closed --output=closed >/dev/null)
erlc -o "$work" "$here/beam_parked.erl"

for probe in "${@:-split trace procs refc closed}"; do
  for p in $probe; do
    echo "== $p"
    case $p in
      procs) for k in plain hibernate; do cap erl -noshell -pa "$work" -eval "beam_parked:procs($k)."; done ;;
      refc) erl -noshell -pa "$work" -eval "beam_parked:refc()." ;;
      closed) (cd "$work" && cap erl -noshell -pa closed.otp/ebin -pa . -eval "beam_parked:closed()." 2>&1 | grep -v '^done$') ;;
      *) (cd "$work" && cap erl -noshell -pa app.otp/ebin -pa . -eval "beam_parked:$p()." 2>&1 | grep -v '^6400000$') ;;
    esac
  done
done
