# `geng/c` — the C backend

D491: the C backend is a Geng package in this repository, reading the passed
stage as `packages/beam-backend` does, with `Low` ported from the M1a spike
and widened to the whole of Core (`docs/m3-native.md` §NA21). §NA16 is the
plan; step 4 built this, and steps 5 and 6 bring the kernel and the runtime.

## `src/`

`Geng.C.Low` is D4's first stage: a linked program to `Low`, where every
representational question is answered. A value's C type is its shape (D501);
a record and a datatype are laid out by the shapes of their fields and
arguments, a constructor is a struct with its tag first, and a closure is a
code pointer and a `geng_info` with its captures after them (D502). It reads
`Core.Type` and nothing after it does.

`Geng.C.Print` is the second: `Low` to C text. It decides nothing about
representation and does not import `Geng.Core`, which is `DESIGN.md` §4.3a's
test of the split.

`Geng.C.Build` is a stage directory's bytes to C: the link (`Geng.Core.Link`,
in `packages/core-wire`), the lowering and the printing, and the refusal of a
program `Low` cannot lower in full, naming each node. It reads and writes
nothing, so there can be two drivers: `harness/c-backend`, and `geng make`
for a `native` target when `Terminal.Native` exists (step 5).

## `runtime/`

The C every emitted program is compiled against. `geng.h` is the closure
header, `geng_info`, the two allocators D488 names, the crash and the entries;
`geng_prim.h` holds the primitives, `static inline` (D490), and has only the
fifteen the spike's programs call until step 5 writes the table; `geng.c` is
the spike's bump allocator and string and array stand-ins until step 6 puts
Boehm and §E18's scheduler behind the same names.

## How it is held

- `./harness/native.py`: nine programs built natively, compiled by clang and
  gcc at `-O2` and by clang under UBSan, each run against the value a human
  wrote and against `geng-hs`.
- `./harness/run.py -t geng-c`: every case the native target builds, printed
  as C and type-checked by clang with D490's flags and `-Werror`.
