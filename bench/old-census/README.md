# old-census: what dies old, and frees that stand in for proofs (m4-memory-proofs.md)

Two patches to a build's kept C (`geng make --debug-info`, D1002), each
under its own flag, so a directory with both still builds the program as it
was without them.

| file | what |
|---|---|
| `census.inc`, `apply.py` | the census (`-DGENG_OLD_CENSUS -fno-omit-frame-pointer`, then `GENG_OLD_CENSUS=PREFIX`): every object that enters Boehm counted by the Geng code that allocated it, and followed to the full collection that finds it dead or the drop that gives it back (§MP2) |
| `report.py` | `report.py BINARY PREFIX [--base PREFIX0] [--top N]`: the census by Geng line, with `--base` a smaller run taken off site by site |
| `exp.inc`, `exp.py` | `GENG_EXP=1` frees a builder's outgrown buffer, `2` what the accumulators `exp.py` lists outgrow, `3` both; `GENG_EXP_STATS=1` says what was given back (§MP4.4) |
| `check.sh` | every mode's answers against mode 0's: resize dumps, `core-view`'s display lists, the self-compile's C |
| `matrix.py` | every mode timed, interleaved, median of N |

To rebuild (visiterm dff7b75, geng-lang 4674f116):

    cp -r ~/prj/visiterm/harness/bench/{geng.toml,geng.lock,src,build.sh} CB/
    # in CB/geng.toml, the visiterm-vt path made absolute; the same for harness/view as CV/
    (cd CB && ./build.sh --debug-info)
    cp -r CB/core-bench.native-build CB/census && ./apply.py CB/census
    sh CB/census/compile.sh CB/core-bench-census -DGENG_OLD_CENSUS -fno-omit-frame-pointer
    cp -r CB/core-bench.native-build CB/exp && ./exp.py CB/exp
    sh CB/exp/compile.sh CB/core-bench-exp

The self-compile is `bench/native-self`'s native driver, made with
`--debug-info`, run with `SELF_IN` its passed stage.

A directory with both patches (`apply.py`, then `exp.py`, compiled with the
census's flags) gives the census of what is left after the frees.

Things met on the way:

- The census's tables are `malloc`ed or mapped, never static: the nursery
  scans static data as roots (m4-free.md §FR3).
- A block freed by hand must be taken out of the census's disappearing
  links first, or Boehm's next collection reads a link to a block it has
  handed out again. `apply.py` hooks every `GC_free` the runtime has:
  D1026's and D1031's drops and D1051's outgrown buffers. Without the last,
  visiterm's workloads crash (m4-memory-proofs.md §MP12.1).
- The census build runs more full collections than the program (its links
  and tables are in the heap): count collections without it.
- `check.sh` is bash: zsh does not split a variable into words.
