# bench/refine — the refinement-types survey's probes

`docs/m4-refine.md` is the survey these belong to.

- `lowered/src/Case.geng` writes the shapes a refined read needs, today with
  `Maybe`: a bounds test guarding two reads, and a loop that tests before it
  reads (§RF2).
- `lowered/Case.core` is the Core the front end lowers it to, before any pass,
  as `GENG_DUMP_CORE` writes it.
- `lowered.sh` rebuilds that file from a cold compile in a scratch workspace;
  `lowered.sh --check` fails if it would change. It needs the fork built
  (`devbox run build` in `vendor/gren-lang/compiler`).
- `census/` is §RF7: `BRIEF.md` is what each slice was read against, one TSV
  a slice, and `tally.py` counts them (`python3 bench/refine/census/tally.py`).
- `decode-wrap/` is §RF7.4's crash, `Bytes.Decode.bytes 2147483647` after one
  byte, written as a corpus accept case (`src/Case.geng`, `expected.txt`).
  It is kept out of `corpus/` while it fails on every Geng target; copy it to
  `corpus/accept/bytes-decode-length-wrap/` with a `case.json` when it is
  fixed.
- `wrap/` is §RF8. `compares.py DIR…` counts the comparisons at `Int` in a
  `GENG_DUMP_CORE` directory by the shape of their operands. `models.py`
  writes the census's bounds facts as SMT-LIB under four models of `Int` and
  runs them through Z3 and cvc5 (`--z3`, `--cvc5` name the binaries; `nix
  build nixpkgs#z3 nixpkgs#cvc5` fetches both; `--cap` sets M3's largest
  length).
- `lia/` is §RF9's prototype: the Omega test in Geng over `gren-bignum`,
  reading the SMT-LIB `wrap/models.py` writes. Build it natively with `geng
  make Main --output=lia` in that directory; `lia FILE [REPEAT] [--model]`
  prints one answer for each `check-sat`, a satisfiable one with its model
  under `--model` (§RF12). `fuzz.py LIA Z3 -n N --seed S` compares it with Z3
  on random problems and has Z3 check every model.
- `loops/` is §RF10. `loops.py --z3 Z3 DIR…` finds every indexed read in a
  `GENG_DUMP_CORE` directory, infers each loop's invariant over a fixed set
  of candidate facts (Houdini's method), and says which reads the path, the
  invariant or neither proves; `--unchecked` lists `core`'s unchecked reads
  left open, `--only NAME` prints one function's facts.
- `semver/cases.py --z3 Z3` is §RF11: refinements before and after a
  release, and the magnitude entailment gives each.
- `wide-records/` is `m4-refine-wrap.md` §WR16: generated records of N
  refined fields and the checker built natively, measured at 10 to 1,000
  fields (its own `README.md`).
- `elements/` is `m4-refine-wrap.md` §WR28: refinements on an array's
  elements. `census.py TREE...` counts each name bound to an array's element
  and the ones used as another array's index or tested against a bound
  (`--show index` lists them); `probe/src/Main.geng` is 15 goals over a
  screen's colour indexes, a graph's edges, a histogram's bins and a table
  of live entries, each one's truth in its comment.
- `bit-ops/` is `m4-refine-wrap.md` §WR21: bit operations between two
  values. `probe/src/Main.geng` is 17 goals over flag sets, a bitset tested
  by a shift, packed bytes and `xor`; `asked/src/Main.geng` is the nine of
  them whose predicates the checker reads today, for its answers.
  `queries.py Z3` writes the 17 as QF_BV at 32 bits, has Z3 answer each and
  bit-blast it to CNF, and has Z3's SAT core answer the CNF; it prints the
  answers, the CNF's size and the SAT core's conflicts and time (`*.smt2`
  and `*.cnf` are written beside it and not kept).
- `sat/` is `m4-refine-wrap.md` §WR22 and §WR23: DIMACS front ends for
  `packages/sat`'s `Geng.Sat` (the §WR22 prototype was `src/Sat.geng` here,
  in the history at 8db0a0e7). `run.py Z3` builds them natively and on node
  and times them on `bit-ops`' CNFs against Z3's SAT core; `fuzz.py SAT Z3`
  holds the native build to Z3 on random CNF (their docstrings say how).
- `payloads/` is `m4-refine-wrap.md` §WR33: refinements on a `Maybe`'s
  payload. `census.py TREE...` counts each name bound to a payload and the
  ones used as another array's index or tested against a bound;
  `probe/src/Main.geng` is 16 goals, each one's truth in its comment.
- `wide/` is `m4-refine-wrap.md` §WR34: a fixed-width unsigned type
  wider than 64 bits. `run.py` times ten operations at 64 to 512 bits over
  `gren-bignum`'s `BigInt`, an `Array UInt8` and `UInt64`, natively, on
  node and on the BEAM; `platform.js` and `platform.erl` are the same
  over JavaScript's `BigInt` and Erlang's integers; `run.py memory` the
  bytes a value; `run.py solver` the Omega test on the goals a value read
  as one integer raises; `probe/src/Main.geng` is 10 goals over an
  address as bytes, each one's truth in its comment.
- `inplace/` is `m4-refine-wrap.md` §WR39: a step loop updating a large
  array. `run.py` times one machine's step over a plain `Array` and over
  an owned `Array.Builder` at 256 to 2^20 elements, natively, on node and
  on the BEAM, less each memory's run of no steps; `probe/src/Main.geng` is
  the checker's goals over both memories, each one's truth in its comment.
  `run.py vt` (§WR39.7) times `vt/src/Main.geng`, puritty's `vt` driven
  through `invert`, `paint` and `compose`, natively and on node, over `vt`
  as it is and over the copy `vt/patch.py` makes, whose folds that set an
  array an element at a time write a builder.
