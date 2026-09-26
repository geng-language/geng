# What D2's 32-bit wrap costs, and how much of it can go

`docs/m2-beam-toptier.md` §TT44.

- `survey.py` reads the post-pass Core of every corpus case (run
  `./harness/wire.py` first, which leaves it under `/tmp/geng-wire/dump`) and
  counts the `i32_add`, `i32_sub` and `i32_mul` sites a range analysis proves,
  at two strengths. `--sites DIR` lists one program's, with their operands'
  intervals; a program built with `GENG_DUMP_PASSED=DIR` can be read the same
  way.
- `wrap_micro.erl` times `fib` and a counting loop with the wrap written five
  ways: `erlc -o ebin wrap_micro.erl && erl -noshell -pa ebin -s wrap_micro main`.
- `rewrap.py check|proved|local SRC OUT` rewrites a build's emitted wraps as
  a backend change would, for running `bench/languages`' driver against.
