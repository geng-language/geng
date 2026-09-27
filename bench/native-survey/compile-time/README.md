# Compile time of generated C

```bash
bench/native-survey/compile-time/run.sh 100000
bench/native-survey/compile-time/run.sh 1000000      # ~an hour; TIMEOUT=seconds caps each compile (default 1800)
UNITS=64 bench/native-survey/compile-time/run.sh 100000
```

`gen.py OUTDIR LINES UNITS` writes synthetic C in `Generate.LowC`'s shapes
(its docstring lists them): ~60-line functions switching over one of 40 custom
types, join points as labels and gotos, constructor calls through
`geng_alloc`, the primitives as `static inline` functions in a shared header,
closures called through a cast code pointer. Every function is reachable (each
unit exports a table of its functions), because a linked Geng program contains
only what its root reaches, so nothing is dead code the compiler can drop.
`UNITS=1` makes every function `static` as the spike does; more units make
them extern with every prototype in the header.

`run.sh` compiles with `-std=c11 -c -o /dev/null` (no link), 16 at a time with
`xargs -P16`, and reports wall time, user+sys CPU across all processes, and the
largest compiler process's peak RSS. It is warning-free under
`-Wall -Wextra` in gcc and clang.
