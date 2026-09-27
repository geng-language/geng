#!/usr/bin/env bash
# Compile time of Low-shaped C (gen.py) at LINES lines, one translation unit
# against UNITS units compiled 16 at a time, per compiler and -O level.
#   bench/native-survey/compile-time/run.sh 100000
#   bench/native-survey/compile-time/run.sh 1000000
# Columns: wall s, user+sys CPU s, peak RSS of the largest compiler process.
# Each run is capped at TIMEOUT seconds (default 1800) and 8 GiB.
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../.." && pwd)
LINES=${1:-100000}; UNITS=${UNITS:-16}; TIMEOUT=${TIMEOUT:-1800}
W=$REPO/.harness-work/native-survey/compile-time/$LINES
MEM="systemd-run --user --scope -p MemoryMax=8G -q"
python3 "$HERE/gen.py" "$W/one" "$LINES" 1
python3 "$HERE/gen.py" "$W/split" "$LINES" "$UNITS"
echo "one TU: $(cat "$W"/one/*.c | wc -l) lines + header $(wc -l <"$W/one/geng_gen.h"); split: $UNITS units of ~$(( $(cat "$W"/split/*.c | wc -l) / UNITS )) lines"
printf "%-6s %-4s %-7s %8s %8s %9s\n" cc opt layout wall_s cpu_s rss_MiB
for cc in gcc clang; do
  for opt in -O0 -O1 -O2; do
    for layout in one split; do
      files=("$W/$layout"/unit_*.c)
      out=$( { $MEM timeout "$TIMEOUT" /usr/bin/time -f "TIME %e %U %S %M" \
        bash -c 'printf "%s\n" "${@:3}" | xargs -P16 -I{} '"$cc"' -std=c11 '"$opt"' -c -o /dev/null {}' _ _ _ "${files[@]}" ; } 2>&1 )
      rc=$?
      t=$(echo "$out" | awk '/^TIME/{printf "%8s %8.2f %9.0f", $2, $3+$4, $5/1024}')
      [ $rc -ne 0 ] && t="$t  (exit $rc$( [ $rc -eq 124 ] && echo ', timed out'))"
      printf "%-6s %-4s %-7s %s\n" $cc $opt $layout "$t"
    done
  done
done
