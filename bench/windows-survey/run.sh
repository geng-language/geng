#!/usr/bin/env bash
# The Windows survey's probes (docs/m4-windows.md), cross-built with both
# mingw compilers and run under Wine:
#   devbox run -- bench/windows-survey/run.sh
# scripts/windows-toolchain.sh supplies the compilers and Wine. The work and
# Wine's prefix are in .harness-work/windows-survey.
set -u
here=$(cd "$(dirname "$0")" && pwd); root=$(cd "$here/../.." && pwd)
eval "$("$root/scripts/windows-toolchain.sh")"
W=$root/.harness-work/windows-survey; mkdir -p "$W"
# A crash exits, with the low byte of its status (29 for 0xC000001D), instead
# of starting Wine's debugger and dumping its registers (§WN8).
export WINEPREFIX=$W/prefix WINEDEBUG=-all WINEDLLOVERRIDES=winedbg.exe=d
unset DISPLAY
[ -d "$WINEPREFIX" ] || { wineboot -i >/dev/null 2>&1; wineserver -w; }
B=$root/internal/c-backend/boehm
CC=(x86_64-w64-mingw32-clang x86_64-w64-mingw32-gcc)
fail=0
check() { # name, expected, actual
  if [ "$2" = "$3" ]; then echo "ok    $1: $3"; else echo "FAIL  $1: got [$3], want [$2]"; fail=1; fi
}
for cc in "${CC[@]}"; do
  n=${cc##*-}
  $cc -O2 -o "$W/sections-$n.exe" "$here/sections.c" $GENG_WINDOWS_LDFLAGS
  check "sections $n" "count 3" "$(wine "$W/sections-$n.exe" | tr -d '\r' | sed 's/.* count/count/')"
  $cc -O2 -o "$W/textmode-$n.exe" "$here/textmode.c" $GENG_WINDOWS_LDFLAGS
  check "text mode $n" "610d0a620d0a630d0a" "$(printf 'x\r\ny' | wine "$W/textmode-$n.exe" 2>/dev/null | od -An -tx1 | tr -d ' \n')"
  check "binary mode $n" "610a620a630a" "$(printf 'x\r\ny' | wine "$W/textmode-$n.exe" b 2>/dev/null | od -An -tx1 | tr -d ' \n')"
  check "stdin text mode $n" "read 3 bytes: 78 0a 79" "$(printf 'x\r\ny' | wine "$W/textmode-$n.exe" b 2>&1 >/dev/null | tr -d '\r')"
  $cc -O2 -c -o "$W/tls-$n.o" "$here/tls.c"
  check "emulated TLS $n" "$([ $n = gcc ] && echo yes || echo no)" "$(x86_64-w64-mingw32-nm "$W/tls-$n.o" | grep -q __emutls && echo yes || echo no)"
  $cc -O2 -fsanitize=signed-integer-overflow -fsanitize-trap=all -o "$W/overflow-$n.exe" "$here/overflow.c" $GENG_WINDOWS_LDFLAGS
  wine "$W/overflow-$n.exe" >/dev/null 2>&1
  check "overflow traps $n" "29" "$?"
  F=(-O2 -fPIC -fvisibility=hidden -I "$B/include/gc")
  $cc -c "${F[@]}" -o "$W/gc1-$n.o" "$B/geng_gc.c"
  $cc -O2 -I "$B/include/gc" -o "$W/gc-single-$n.exe" "$here/gc-single.c" "$W/gc1-$n.o" $GENG_WINDOWS_LDFLAGS
  check "single-threaded collector $n" "sum 39999980000000" "$(wine "$W/gc-single-$n.exe" | tr -d '\r' | cut -d' ' -f1-2)"
  $cc -c "${F[@]}" -DGC_THREADS -o "$W/gct-$n.o" "$B/geng_gc.c"
  $cc -O2 -I "$B/include/gc" -o "$W/gc-threads-$n.exe" "$here/gc-threads.c" "$W/gct-$n.o" $GENG_WINDOWS_LDFLAGS
  check "threaded collector $n" "lost 0 of 5 kept lists; markers 1" "$(wine "$W/gc-threads-$n.exe" | tr -d '\r' | cut -d';' -f1-2)"
done
# The stack exhausted on the program's thread (§WN14, D1084): caught three
# times in a row, as deep each time, then the crash.
R=$root/internal/c-backend/runtime
for cc in "${CC[@]}"; do
  n=${cc##*-}
  $cc -std=c11 -O2 -I "$B/include/gc" -I "$B/include" -I "$R" -I "$R/windows" -o "$W/catch-$n.exe" "$here/catch.c" \
    "$R/geng.c" "$R/geng_rt.c" "$R/windows/geng_sys.c" "$W/gct-$n.o" $GENG_WINDOWS_LDFLAGS 2>/dev/null
  out=$(wine "$W/catch-$n.exe" crash 2>&1 | tr -d '\r' | sed 's/: stack exhausted.*, \([0-9]*\) MiB deep/ \1/' | tr '\n' ';')
  check "stack exhausted, caught and not, $n" "catch 1 1023;catch 2 1023;catch 3 1023;stack exhausted: the program recursed deeper than its 1 GiB stack;" "$out"
done
x86_64-w64-mingw32-clang -O2 -fsanitize=undefined -fno-sanitize-recover=all -o "$W/ubsan.exe" "$here/overflow.c" $GENG_WINDOWS_LDFLAGS >/dev/null 2>&1
check "no UBSan runtime" "1" "$?"
# String.toFloat (§WN4.1): mingw's strtod (D1079) and the UCRT's, against
# Python's correctly rounded float() on bench/native-survey/float's cases.
P=$root/bench/native-survey/float
for v in mingw ucrt; do
  d=(); [ $v = mingw ] && d=(-D__USE_MINGW_STRTOX=1)
  x86_64-w64-mingw32-gcc -std=c11 -O2 "${d[@]}" -o "$W/parse-$v.exe" "$P/parse.c" $GENG_WINDOWS_LDFLAGS
  printf '#!/bin/sh\nexec wine %s\n' "$W/parse-$v.exe" > "$W/parse-$v.sh"; chmod +x "$W/parse-$v.sh"
  check "strtod $v" "0 differ" "$(python3 "$P/parse_check.py" "$W/parse-$v.sh" 200000 2>&1 | grep -oE '[0-9]+ differ' | head -1)"
done
# Geng programs through geng make --platform=windows (§WN14).
python3 "$here/programs.py" || fail=1
exit $fail
