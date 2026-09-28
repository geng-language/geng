# `bench/js-languages` natively

`docs/m3-native.md` §NA14's micro half, read in §NA32.1. The same Geng source as
`bench/js-languages/geng/src/`, built four ways and timed beside hand-written
code:

| column | what |
|---|---|
| `c` | `geng make` for a `native` application, clang at `-O2` (the default) |
| `gcc` | the same with `GENG_CC=gcc` |
| `node` | the fork's JavaScript, default passes |
| `beam` | the fork's escript |
| `ref.c` | `plain/ref.c`, hand-written C with hash tables: the ceiling |
| `go` | `plain/ref.go`, idiomatic Go: the peer, a garbage-collected native language |

`./run.py [--runs N] [--only COLUMN,...]` builds everything into
`.harness-work/bench-native/` and prints milliseconds a round: (best wall time −
best time of `Base`) / 20, as `bench/js-languages` takes it. Every column's
answers are held to `ref.c`'s before anything is timed, and every run is in a
4 GB scope.

Go is not in devbox; `run.py` uses whatever `go` is on `PATH`.
