#!/usr/bin/env bash
# m2-beam-toptier.md §TT30: the ported test suites and the process-aware probe
# on the BEAM, and the same questions put to ExUnit, into results.txt.
#
# Every build and every run is in a scope with a memory cap: gren-lang/test's
# own suite, run with its tests in the runner's process, grows without bound
# (§TT30.2), and uncapped it took a 64 GB machine down.
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$here/../.."
work="$repo/.harness-work/beam-test"
export PATH="$repo/.devbox/nix/profile/default/bin:$PATH"
export GENG_BIN="$repo/vendor/gren-lang/compiler/geng" GENG_DEP_ERRORS=1 NO_COLOR=1
elixir_bin="${ELIXIR_BIN:-$(dirname "$(ls /nix/store/*-elixir-1.*/bin/elixir 2>/dev/null | sort | tail -1)")}"

capped() { local mem=$1; shift; systemd-run --user --scope -q -p MemoryMax="$mem" -p MemorySwapMax=0 "$@"; }

build() { # directory module output
  (cd "$1" && capped 8G node "$repo/vendor/gren-lang/compiler/app" make "$2" --output="$3" > "build-$2.txt" 2>&1) \
    || { echo "build of $2 failed:"; grep -v '^Compiling' "$1/build-$2.txt" | head -20; return 1; }
}

run() { # label directory command...
  local label=$1 dir=$2; shift 2
  (cd "$dir" && /usr/bin/time -f '%e s, %M KB' -o time.txt timeout 120 \
    systemd-run --user --scope -q -p MemoryMax=3G -p MemorySwapMax=0 "$@" > out.txt 2>&1)
  local status=$?
  echo "$label: exit $status, $(tail -1 "$dir/time.txt") | $(grep -hE '^(Passed|Failed):' "$dir/out.txt" | tr '\n' ' ')"
}

suite() { # name module max-mb
  local dir="$work/suites/$1"
  [ -x "$dir/$2.app" ] || build "$dir" "$2" "$2.app" || return
  local where="in the runner's process"
  [ "$3" = 0 ] || where="in a process each, heap limit $3 MB"
  GENG_TEST_MAX_MB=$3 run "$1 $2, $where" "$dir" "./$2.app"
}

{
  echo "=== the suites (§TT30.1, §TT30.2)"
  python3 "$here/prepare.py" > /dev/null
  suite core Main 0
  suite core Main 64
  suite compiler-common Main 0
  suite compiler-common Main 64
  suite url Main 0
  suite diff Main 0
  suite test SeedTestsMain 0
  suite test TestsMain 0
  suite test TestsMain 64
  grep -h '^✗\|^    Just {' "$work/suites/test/out.txt"
  suite test TestsMain 8
  grep -h '^✗' "$work/suites/test/out.txt"

  echo "=== the process-aware probe (§TT30.4)"
  probe="$work/probe"
  build "$probe" Main app && build "$probe" Hang hang
  run "as the escript" "$probe" ./app
  sed -n '/^↓/,$p' "$probe/out.txt"
  run "as the application" "$probe" erl -noshell -pa app.otp/ebin -eval 'application:ensure_all_started(probe)'
  sed -n '/^↓/,$p' "$probe/out.txt"
  echo "--- what else it wrote: $(grep -c '^=[A-Z]* REPORT' "$probe/out.txt") OTP reports"
  run "one await that never ends" "$probe" timeout 10 ./hang
  echo "--- what it wrote: $(wc -c < "$probe/out.txt") bytes"

  echo "=== ExUnit (§TT30.5)"
  if [ -x "$elixir_bin/elixir" ]; then
    run "a hung test, timeout 1000" "$here/exunit" "$elixir_bin/elixir" hang_test.exs
    grep -h 'timed out' "$here/exunit/out.txt"
    run "a deep recursion" "$here/exunit" "$elixir_bin/elixir" runaway_test.exs
    run "the rest" "$here/exunit" "$elixir_bin/elixir" probe_test.exs
    grep -hE 'waited|test pid|^timeout' "$here/exunit/out.txt"
    rm -f "$here/exunit/out.txt" "$here/exunit/time.txt"
  else
    echo "no elixir found; set ELIXIR_BIN"
  fi
} 2>&1 | tee "$here/results.txt"
rm -f "$here/exunit/erl_crash.dump" "$repo/erl_crash.dump"
