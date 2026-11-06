# The Windows survey's probes

`docs/m4-windows.md`. Nothing here is built into Geng. Each program measures
one question the survey asks, cross-built from Linux with both mingw compilers
and run under Wine. `scripts/windows-toolchain.sh` supplies them (D1073,
§WN13). Its header names the section it
answers.

    devbox run -- bench/windows-survey/run.sh

builds and runs all of them, prints a line for each check, and exits nonzero
if any fails. The work and Wine's prefix are in `.harness-work/windows-survey`.
It took 23 s on 2026-11-05, most of it `strtod`'s 249,995 strings, with every
check passing. Step 2's checks (§WN14) need the fork built, since
`programs.py` runs `geng make`, and take it to about a minute.

| file | measures | § |
|---|---|---|
| `sections.c` | `__start_`/`__stop_` for the CAF section under GNU ld for PE | WN4 |
| `textmode.c` | stdio's text mode: `\n` written as `\r\n` and `\r\n` read as `\n`, and `_setmode(_O_BINARY)` on stdout | WN4.2 |
| `tls.c` | `__thread`: native TLS under clang, `__emutls` under gcc (compile only, `nm`) | WN4 |
| `overflow.c` | D490's UBSan: `-fsanitize=undefined` has no runtime to link, `-fsanitize-trap=all` traps, exit 29 under Wine | WN8 |
| `gc-single.c` | `packages/c-backend/boehm` built single-threaded, a library's collector: a list dropped and rebuilt 20 times | WN4.3 |
| `gc-threads.c` | the same built with `GC_THREADS`, an executable's: four threads and the main one each keep a list live across every collection while building others; it builds on Linux too | WN4.3, WN13 |
| `../native-survey/float/parse.c` | `String.toFloat`'s `strtod`, mingw's (`__USE_MINGW_STRTOX`, D1079) and the UCRT's, against `parse_check.py`'s correctly rounded answers | WN4.1 |
| `catch.c` | the stack exhausted on the program's thread, built against the runtime: caught three times in a row, each as deep, then the crash (D1084) | WN14 |
| `programs.py`, `posts/` | Geng programs through `geng make --platform=windows`: `posts/` (C threads answering through posts, and a timer race) built for Linux and for Windows, both printing `expected.txt`; `accept/array-edges`; `accept/os-stack-crash`'s status, message and kept line | WN14 |
| `keep-cc.sh`, `keep_run.py`, `compile_kept.py` | every accept case's emitted C, kept from a `geng-c` run and compiled for Windows by both compilers | WN3 |

The corpus check is not in `run.sh`, since it runs `geng-c` over the accept
corpus first. From the repository, inside devbox, with the toolchain on PATH
(`eval "$(scripts/windows-toolchain.sh)"`):

    mkdir -p .harness-work/windows-survey/keep
    KEEP_CC=$PWD/bench/windows-survey/keep-cc.sh KEEP_DIR=$PWD/.harness-work/windows-survey/keep \
        python3 bench/windows-survey/keep_run.py -t geng-c
    bench/windows-survey/compile_kept.py .harness-work/windows-survey/keep -O0
    bench/windows-survey/compile_kept.py .harness-work/windows-survey/keep -O2

Under Wine, a crash's exit status is the low byte of its Windows status: 29
for `overflow.c`'s illegal instruction (`0xC000001D`). `run.sh` sets
`WINEDLLOVERRIDES=winedbg.exe=d`, so a crash prints Wine's one line and exits
instead of starting the debugger.
