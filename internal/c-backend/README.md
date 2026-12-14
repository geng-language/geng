# `geng/c` — the C backend

D491: the C backend is a Geng package in this repository, reading the passed
stage as `internal/beam-backend` does, with `Low` ported from the M1a spike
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
in `internal/core-wire`), the lowering and the printing, and the refusal of a
program `Low` cannot lower in full, naming each node. It reads and writes
nothing, so there can be two drivers: `harness/c-backend`, and `geng make`
for a `native` target when `Terminal.Native` exists (step 5).

## `runtime/`

The C every emitted program is compiled against. `geng.h` is the closure
header, `geng_info`, the two allocators D488 names and the header word every
object they hand out has before it (D559), the crash and the entries;
`geng_prim.h` holds the primitives, `static inline` (D490): 145 of the table
since §NA22–§NA23, all but `TaskOp`'s and `debug_log`. `geng.h` has the data
layouts — the string and bytes struct, the array and its slices (D703), the transient — and
`geng.c` is the spike's bump allocator until step 6 puts Boehm and §E18's
scheduler behind the same names.

What the runtime asks of the operating system is `geng_sys.h`, defined once
for each platform in `linux/` and `windows/`, each with its
`geng_platform.h` (`docs/m4-windows.md` §WN14, D1082). A build compiles
`geng.c`, `geng_rt.c` and its platform's `geng_sys.c`, with that directory on
the include path, and nothing shared asks which platform it is on.

`geng_embed.c` and `geng_embed.h` are a library's boundary
(`docs/m3-embed.md` §EM16, D624): compiled only into a library, with
`-DGENG_LIBRARY=name`, under which `geng.c` leaves out its program thread and
reports each crash, its slow path and its collections' roots to them.

A library's exports are `Low`'s and `Print`'s (§EM17, D628): `Low.lower` gives
a library's `EntryLibrary` a `Low.Library`, how each export and each host
function crosses, and `Print` writes from it the C each export is entered by,
at the end of `program.c`, and the header, as `Print.Output.header`.
`Geng.C.Build.boehm` and `base64` read back the Boehm source
`Geng.C.Runtime.boehm` carries (D627).

## `boehm/`

Boehm 8.2.12, which a library compiles into itself, single-threaded and hidden
(D616, D626): the release's files, unmodified, less the nine a
single-threaded build for Linux compiles to nothing, and `geng_gc.c`, the
one unit that includes the rest. Its README says what is in it and how to
build it. The compiler carries it gzipped in `Geng.C.Runtime.boehm`, which
`./harness/native.py --embed` writes and its plain run holds to these files
(D627).

## How it is held

- `./harness/native.py`: the primitive differential (`harness/c-prim-diff`)
  and ten programs built natively, compiled by clang and
  gcc at `-O2` and by clang under UBSan, each run against the value a human
  wrote and against `geng-hs`.
- `./harness/run.py -t geng-c`: every case the native target builds, printed
  as C and type-checked by clang with D490's flags and `-Werror`.
