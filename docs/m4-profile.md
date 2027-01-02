# M4 · Profiling tools: what the puritty surveys did by hand

Status: **surveyed 2026-10-27 (D1001), with questions for Gilbert (§PF6), who
took every leaning the same day, and text, JSON and a self-contained page as
the outputs; T1 built (§PF7, D1002, D1003), T2 (§PF8, D1004), and T3's accounts of the Inline and in-place passes (§PF9, D1005, D1006).**

`m4-puritty.md` §VA15 to §VA25 took puritty's core from 220 ms to 61–64 ms
on `vte-scrolling` by measuring before each change: building variants of the
probe, of `core`, of the fork and of the C runtime, holding each to the
base's output, counting instructions, charging them to what they are for and
to the Geng line they came from, and timing the result. Every one of those
steps was a script written for the survey at hand, most of them in a
scratchpad, and the findings that moved the work (the `Maybe` a `get`
builds, the closure D982 folds, the partial application D994 binds, the
ownership test D1000 fuses) came from reading the emitted C by hand once a
count pointed at a line. Gilbert asked (2026-10-27) whether that is worth a
tool, for developers and for this work, and what reports and pictures it
could give. This is the survey.

Governing decisions: **D512** (`--debug-info` keeps the build directory and
compiles with `-g`), **D514** (inlined code keeps the call's span), **D899**
(`GENG_GC_PAUSES`), **D726** (the scaling gate), **D992** (pricing a line of
the probe by kind), **D1001** (this survey).

## PF1 · What the surveys did, and what it cost

The loop each change went through, with the tool that did each step:

| step | done by | where it lives |
|---|---|---|
| build a variant: the probe patched, `core` copied and patched, the fork rebuilt, or the runtime rewritten in a build's C | `hot.sh`, `GENG_CORE=` a copy, `build_bin.sh`, `same_value.py`, `fused.py`, `append_run.py` | scratchpad; `bench/core-survey/` |
| recompile a hand-edited build | `cc.sh` | scratchpad |
| hold it to the base: every input's checksum, and a second build that folds the pages in | `sums.sh`, a saved diff of the probe | scratchpad |
| count instructions | `perf stat -e instructions:u` | by hand |
| charge them to a kind, a function, a line, a call site | callgrind with `--dump-instr=yes`, `costs.py` | `bench/core-survey/` |
| time it | puritty's `run.sh`, five runs, least and most; again with `-falign-loops=64` | puritty |
| write the table | by hand | the document |

This session alone (§VA22 to §VA26) ran, among 773 shell commands, 43
`perf stat` runs, 37 `costs.py` reports, 36 checksum comparisons, 29 probe
builds, 23 hand compiles and 17 callgrind runs, and went back to the
session's transcript 7 times to recover how a step had been done the
previous time: the scripts were in a scratchpad that a new session does not
see.

**Machine time is not the cost.** Measured on the probe as §VA26 left it:

| step | time |
|---|---:|
| build the probe, `--debug-info`, core cached | 6.2 s |
| run 2 M lines of `y\r\n` | 0.06 s |
| the same under callgrind | 2.7 s |
| `costs.py` over the run | 0.1 s |
| every input's checksum, 13 inputs | 0.8 s |

The cost is the hand work between them: which variant is which, whether it
was held to the base, and turning numbers into a table.

## PF2 · What was fragile

- **Instructions are not time, and not exactly repeatable.** Ten runs of one
  binary: `vte-scrolling` varies 0.03%, `ls` 0.05%, `gitlog` 0.43%, for a
  reason not traced. And §VA21.1 found the
  probe's hot loop moves by up to 30% in cycles with layout alone, fewer
  instructions running slower. A tool must report both, and say when a
  difference is inside the noise.
- **The line table drops inline frames.** 62.3% of a run's instructions have
  a Geng line in their inline chain; 34.6% are runtime C with none
  (`geng_transient_run`, the collector, Boehm), and 3.2% are outside the
  binary. `costs.py` charges the second to an "out of line" bucket. callgrind
  records who called each out-of-line function, so those instructions could
  be charged to their Geng call site through the call graph, which
  `costs.py` does not read.
- **The kinds are names.** `costs.py` says an instruction is an ownership
  check because the function it is inlined from is called
  `geng_transient_owns`. A renamed helper moves its cost to another kind with
  nothing failing. The kinds belong with the runtime, not with a script that
  lists its names.
- **A variant is three checkouts and an environment.** `core` copied with
  `rsync` and pointed at by `GENG_CORE`, a fork rebuilt with a patch applied
  and reverted, a build directory rewritten by a script and recompiled by
  hand with the flags `Terminal.Native` uses. Twice a result was nearly read
  against the wrong base: once the binary had not been rebuilt (§VA22), and
  once a prototype was compared against a build compiled differently (§VA25
  checked that a hand compile counts the same as the toolchain's).
- **Holding a variant to the base was two mechanisms**, the probe's checksum
  and a second build whose checksum folds the pages in, kept as a saved diff.
- **The reasons behind a cost were read off the C.** That `Builder.get` was
  a call (not inlined, so its `Just` was built), that `withDefault`'s
  argument was bound by a `let` no rule folded, that a partial application
  held a call: each took reading `program.c` around a line callgrind named.
  The compiler knew each of them when it made the decision.

## PF3 · Four tools

**T1 · `bench/compare`, for this work.** A file names the variants (a probe
source tree or a patch to one, a patch to `core`, to the fork or to the
runtime, a script over the build, an environment) and the inputs; the tool
builds each once, cached by the content of what went into it, holds each to
the base's output (the program's own, and any extra build it names, such as
the page checksum), and measures instructions (`perf stat`, the noise taken
from repeated runs), cycles, time (N runs, least and most) and time with
loops aligned. It writes the tables the documents carry, in their format.
About the scripts `bench/core-survey/` and the scratchpad already have.

**T2 · `geng profile`, for developers.** An opt-in subcommand of the CLI,
native first: build with `--debug-info`, run the program under callgrind
with the arguments given, and report

- by kind: the program's own code, bounds checks, ownership checks, the
  barrier, allocation, collection, `memcpy` and the like;
- by Geng function and by Geng line, each split by kind, with out-of-line
  runtime calls charged to their call site through the call graph (PF2);
- the allocations: by site and by what was built (a constructor's type is in
  the emitted function's name: `geng_new_geng_d_core__Maybe__Maybe__I4__c0`
  is a `Just` of an `Int`), per operation when told how many there were.

The kinds come from the runtime itself: a table in `geng_prim.h` and
`geng.h` naming each helper's kind, which `native.py` can hold to the
helpers that exist, so that a rename fails a gate instead of moving a cost.
It is a report the user asks for, not a warning (Gilbert's rule against
compiler performance warnings).

**T3 · The compiler's own account of its decisions.** Under an environment
variable, as `GENG_DUMP_PASSED` is: each call the Inline pass left a call,
with why (over the size limit, in a recursive group, a lambda in its body,
not `@inline`), each partial application it did not fold and why, and each
in-place update `Core.Pass.InPlace` refused and why. T2 joins it to the
costs by span, so a line's report says "this `get` is a call: 27 nodes, the
limit is 24". It is what E1, E4, D982 and D994 were found by, read by hand.

**T4 · The checks joined with the refinement checker.** Each bounds check
T2 prices, beside the refinement goal at that span, if any, and whether it
was proved. Ranked by cost, the unproved goals say where a refinement would
pay, which is how §VA25 priced refined record fields at 73 instructions a
line. After T2 and T3.

## PF4 · Pictures

Each is a page made from a report (an HTML file, or an artifact to share):

- **A waterfall of a survey.** Instructions a line, bar by bar from the base
  to each change, with the budget and the reference drawn across:
  `vte-scrolling`'s 1,106 → 956 → 835 → 739 against Alacritty's 431 and the
  budget's 480 says §VA21 to §VA26 in one picture, and what is left.
- **A flame graph by Geng function, coloured by kind**, with inlined frames
  put back from the line table and out-of-line runtime calls under their
  callers. "Half of a line is checks" (§VA21) is a colour you see.
- **The source with its cost in the margin**, each line shaded by its
  instructions and split by kind on hover: where to look, before reading C.
- **The scaling gate's flags as log-log plots** of each count against size,
  with the bound's slope drawn: a quadratic, like §VA26's `let` chain, is a
  line that bends away.

## PF5 · Elsewhere

JavaScript has V8's `--cpu-prof`, and the backend's source maps already name
Geng lines (D514), so a profile read through them gives T2's function and
line views on node, without kinds. The BEAM has `eprof`, and `perf` with the
JIT's `+JPperf true`; the `-file` attributes name Geng rows (§BM21). Both
are later than native, which is where the budget work is.

## PF6 · For Gilbert

1. **T1, `bench/compare`, first?** The variants file, the cached builds,
   the output check, instructions with their noise, time plain and aligned,
   and the tables in the documents' format. Most of it exists as scripts.
   *Leaning: yes, first, and the next puritty survey (§VA27) done with it,
   which is its test.*
2. **T2, `geng profile`, native only, as an opt-in subcommand?** Kinds from
   a table in the runtime held by `native.py`, out-of-line calls charged
   through callgrind's call graph, allocations by site and type. callgrind
   is then a dependency of the subcommand, not of the compiler, and the
   command says so when it is missing. *Leaning: yes, after T1, with a user
   guide in `docs/user/` begun with it.*
3. **T3, the compiler's account of what it did not inline, fold or write in
   place, and why?** *Leaning: yes, with T2, beginning with the Inline
   pass.*
4. **T4, the checks joined with the refinement checker?** *Leaning: after
   T2 and T3, when a survey needs it.*
5. **The pictures: the waterfall and the annotated source first?** Both are
   pages over T1's and T2's reports; the flame graph after. *Leaning: yes,
   the waterfall with T1, the annotated source with T2.*
6. **JavaScript and the BEAM later?** *Leaning: yes, after native.*

*Answered 2026-10-27 (Gilbert): all six leanings. Each tool reports as text
in the terminal by default, as JSON for what reads it, and as one
self-contained HTML page with inline SVG for people, opened from the file
with no server: PNG needs a raster library and is not searchable, and a
server is a port and a process for a report that is a file. The page's
hover is SVG's `<title>`, with no script; the flame graph's zoom, when it
comes, a small viewer written in Gren and embedded.*

## PF7 · T1 built: `bench/compare`, and `compile.sh`

- **D1002 · `--debug-info` keeps the C compiler's command.** The build
  directory it keeps (D512) has `compile.sh`: `sh compile.sh [OUTPUT
  [FLAG...]]` compiles the directory's C again, into OUTPUT or where the
  build put it, with any FLAGs after the build's own, from wherever the
  directory is: a path in it is written as one in the directory the script
  is in (`Terminal.Native.keepCommand`). A copy of the directory edited by a
  script compiles as the build did, which is what PF2's hand compiles
  approximated with a command written out again. Its code is the build's
  byte for byte; the debug sections differ, since they name the directory
  the compiler ran in. `docs/user/native.md` says so.
- **D1003 · `bench/compare`** (its README): a spec of variants, each built
  once by content, held to the base's output and to a second check build,
  measured by `perf stat` (instructions, cycles, the task's clock, least and
  most of five runs) and by the clock of its aligned build, and reported as
  a table, the documents' markdown, JSON and a page with the waterfall.
  `puritty.toml` is the probe's, with §VA25's E2 as its second variant: 8 s
  with both built, every input held to the probe's and its pages to the
  probe's, and its numbers the hand-measured ones (`vte-scrolling` 1,969 M,
  738 a line; E2 1,806 M, −8.3%). A variant whose output differs is
  reported and not measured, and the tool exits 1.

**A finding on the way: the input's path moves the count.** The tool first
gave the probe's `bottom_region` 2,548.8 M instructions, where every hand
measurement had 2,582.6 M, for the same binary. The difference was the input's
path, absolute against relative: the arguments' length moves the stack, and
what runs moves with it (where, not traced; `ls` moves 0.4%). 1.3% on one input, from nothing the program does differently, which
is the size of a change §VA25 reported. So each program now runs from its
input's directory, by the input's name, in a fixed environment, and every
build's path is as long as every other's; the noise PF2 measured between
runs of one binary is what is left.

## PF8 · T2 built: `geng profile`

- **D1004 · `geng profile MODULE [--ops N] [--top N] [--json FILE] [--html
  FILE] -- ARGUMENTS`**, a subcommand of the CLI (`Terminal.Profile`, its
  user guide `docs/user/profile.md`). It builds a native project as `geng
  make` does, at `-O2` with `--debug-info`, runs the program under callgrind
  (`--dump-instr=yes`, positions and names uncompressed, so that an address
  is text the report matches and never arithmetic in a 32-bit `Int`), asks
  `addr2line -f -i -a` for every address's inline chain, and charges each
  instruction to a kind, a function and a line. `valgrind` and `addr2line`
  are the subcommand's dependencies, not the compiler's; when one is missing
  it says so and names `GENG_VALGRIND` or `GENG_ADDR2LINE`. The arguments
  after `--` reach the program through a new `Cli.Parser.oneArgThenRest` in
  `compiler-node`.
- **The kinds are the runtime's.** `geng.h` carries the table (`geng-kind`
  lines: ownership, barrier, alloc, collect, a name ending in `*` a
  prefix), the profile reads it from the build's own copy, and
  `native.py` holds every name in it to a function or macro of the
  runtime: a rename fails a gate, where `costs.py`'s list of names moved a
  cost to another kind with nothing failing. A frame the line table names
  by its line alone, with the function dropped, is charged by the line's
  place in a table function's definition, read from the same headers, as
  `costs.py` did. An instruction with no frame of the table's and none on a
  Geng line is a primitive's own body (`prim`, in `geng_prim.h`), the glue
  of a Geng function (its function's kind), or the runtime's.
- **Out-of-line calls into the runtime** are charged, with all they call,
  to the line of the program that made them, from callgrind's call records,
  in a table of their own; the totals by kind stay each instruction's own.
- **Text, JSON and a page**, as §PF6 settled: the page is the kinds as a bar,
  the costliest lines linked to their place, and each file of the program
  with its lines' costs in the margin, shaded, and their kinds in a
  tooltip, with no script.

**Held to `costs.py`.** Over the same callgrind run of puritty's probe (2 M
lines of `y\r\n`) the two agree to within a few instructions a line in every
kind: ownership 79.6 against 79.1, collection 73.6 against 74.5, allocation
11.2 and `core` 56.3 the same, the program 413.5 against 405.4, the 8 more
being a Geng function's glue that `costs.py` called a primitive's. The run
takes 9 s, the build included.

**What it cannot place.** 50.3% of that run's instructions are on a line of
the program and 96.8% in a function: clang's line table names no line for
the rest, and no inline frame for many of the runtime's. The report says
how much its lines cover, so a table that leaves out half is read as one.

**How it is held.** `native.py` profiles `harness/native-profile/`, a loop
of `Builder.set`, with `--ops`: the report and the page are written, the JSON
charges the program's code and ownership checks, the write's line is the
costliest, and `compile.sh` (D1002) compiles the kept C again into a program
that prints what the profiled one did. A missing valgrind or addr2line fails
it. Until 2027-01-01 it was a skip, and neither gmktec7 nor beelink1 had
valgrind, so a green `native` said nothing of `geng profile`; `devbox.json`
has it now.

T3, the compiler's account of what it did not inline, fold or write in
place, is next, and joins this report by span.

## PF9 · T3 begun: the Inline pass's account

- **D1005 · The Inline pass accounts for the calls it left calls.**
  `Core.Pass.Inline.account`, over the pass's output, finds every call to a
  top-level function and says why it is still a call, by the pass's own
  rules asked again of the bodies as the pass left them, which are the
  optimized bodies it judged: an extern; recursive, in a group that can
  reach itself; a body with what `inlinable` refuses, named (a lambda, a
  recursive let, a join point, a task primitive, a reference to an extern);
  a body over the size limit, with its size; and, for a function the pass
  would open, the call's shape (JavaScript's narrow set, more or fewer
  arguments than it takes, the definition's fuel). `Core.Pass.runAccounted`
  returns it beside the Core, computed only when read, and
  `GENG_INLINE_REPORT=FILE` has `Generate` write it, a line a call: module,
  row, column, the function called, why. A `--debug-info` build keeps it
  beside the C as `inline.tsv`.
- **`geng profile` joins it** to its lines, by module and row: a costly line
  says what on it is a call and why, in the text, the JSON and the page.

On puritty's probe the second costliest line of a scroll is

```
35.0  Hot.geng:239  Maybe.withDefault 0 (Builder.get (phys s y) s.extent)
      program 35.0
      Hot.phys is a call: its body is 31 nodes, and the limit is 24
```

which the surveys found by reading `program.c` (§VA21's "`phys`, 39, out of
line and called four or five times a line"), and the costliest says
`Array.Builder.set` is a call for the same reason, at 33 nodes. The account
has 2,830 calls in all for the probe; 37 of the program's calls to `phys`
are among them.

`native.py` holds it: the profiled loop's `Builder.set` is reported on its
line, with the size limit as its reason.

- **D1006 · `--debug-info` keeps the in-place pass's account too.**
  `Core.Pass.InPlace` has written one since D987 under
  `GENG_INPLACE_REPORT`: each update of an affine record, in place or why it
  copies, and the reasons behind those (an argument handed on shared, a
  record a join's parameter holds). A `--debug-info` build keeps it as
  `inplace.tsv`, and `geng profile` puts each of a line's that is not "in
  place" under the line, as the pass words it. For the probe 84 of its
  updates are in place and 71 lines say why something copies; on the line
  above, `phys`'s argument is one of them ("hands phys argument 0 shared:
  not its own: parameter s").

What the account does not say yet: the partial applications D982 and D994
did not fold. They are the rest of T3, registered.

## PF10 · The tools' first survey (§VA27, D1008)

`m4-puritty.md` §VA27 is the first survey made with T1 and T2 from the
start: `geng profile` found where the probe's line goes, and `bench/compare`
measured seven changes to the probe and the runtime over all thirteen
inputs, each held to the probe's output and its pages. The profile pointed
at three of the four changes that paid by itself: a record built at every
line feed (the line's `alloc`), the scrollback's pages copied whole at every
page (an out-of-line call of 23 a line on `pushPage`'s line), and the
extents read and written beside each row. Using them showed two things to
change.

- **D1008 · The profile shows the in-place pass's reasons that bear on a
  copy.** The pass says "hands F argument N shared" of every affine record
  handed on shared, whether or not `F` updates it, and §PF9's example is
  one that does not: `phys` only reads its screen, and nothing on that line
  copies. The profile now shows such a reason only when `F` has an update
  that copies, or hands an argument on shared to a function that does,
  closed over the calls, and a reason on a join's argument only in a
  function that copies. Of the probe's `vte-scrolling` no line has an
  in-place note now, and its `cup` keeps the one copy it makes: `feed`'s
  update on line 752, "the record is read after the update".
- **A variant's own check patch.** `bench/compare`'s check build applies
  the spec's patch after the variant's. A variant that changes what the
  patch reads, the pages held in a `Builder` (§VA27's P4), takes its own
  `check_patch`.

## PF11 · How often a line ran, and an `else if` on its own row (D1009, D1010)

Gilbert read `vte-scrolling`'s page (§VA30) and asked whether
`if b >= 0x20 && b < 0x7F` took 25 instructions. It took 9: three a byte,
for the three bytes of `y\r\n`. The other 16 were the rest of `ground`'s
`if … else if` chain, the tests for `\r` and `\n`, which the page put on the
first `if`'s row. Nothing on the page said a line's cost is all its runs
together, nor which of it ran how often.

- **D1009 · An `else if` is a `case` of its own condition, at the
  condition's place** (fork, `Core.Lower.Expression.ifChain`). The chain
  `if c1 then a else if c2 then b else d` is Core's `case c1` with a
  `case c2` in its `False` branch, and that inner `case` carried the span of
  the whole chain, so every test after the first was printed under the
  first `if`'s `#line` (the C backend gives a node its own `#line` only
  where its row is not its parent's, and the test of a `case` made by the
  Case pass binds its scrutinee at the `case`'s span). It now carries the
  span of its condition. On the probe the dispatch of `\r` and `\n` is on
  `else if b == 0x1B` (12, six instructions run twice a line), and the
  first `if` is the 9 it costs. The spans are Core's, so the JavaScript and
  BEAM backends are given them too.
- **D1010 · A line's runs.** Callgrind's count of an instruction is how
  many times it ran, so the profile keeps, for each line, how many of its
  instructions ran how many times, and says it under the line, in the page's
  table and its tooltips, and as `runs` in the JSON (each line's run counts
  to how many instructions ran so often). Counts that print alike are one
  group, so a loop's last turn does not split it, and an instruction run
  less than once in 10,000 operations is "rarely". A line of one piece of
  code shows one group; a line charged with code that runs apart from it
  shows each piece:

  ```
  26.0  Hot.geng:747  when Bytes.get i bytes is
        runs, instructions × times an operation: 7 × 3.0, 5 × 1.0
  ```

  is the byte read's index check and load, seven instructions for each of
  the three bytes, and five run once, the scan's read of `\r` inlined from
  the same function.

**How they are held.** `native.py`'s profile program has an `else if`, and
the check fails unless the C's test of it carries the condition's row (and
fails, asked for another row); and the write's line has to report
instructions that ran once a write.

## PF12 · Profile-guided builds (2026-11-09)

puritty's kept C, compiled by hand with clang's `-fprofile-instr-generate`,
trained on its thirteen bench inputs and compiled with
`-fprofile-instr-use`, took 7% to 32% fewer cycles on every input (puritty
`docs/vt-core.md` §VC53). `geng make` now does it.

| where | what |
|---|---|
| fork, `Terminal/Parser.geng` | `make`'s `--profile-generate` and `--profile-use=PATH` |
| fork, `Main.geng` | `nativeProfile`: the two together refused; `geng run`, `geng profile` and the test runner build without |
| fork, `Terminal/Native.geng` | `Profile`; `profileFlags`, added to `GENG_CFLAGS`'s place, so Boehm and every C file get them; `llvm-profdata` (`GENG_LLVM_PROFDATA`) merges a directory or `.profraw`; a library refused |
| geng-lang `devbox.json` | `llvm.out`, for `llvm-profdata` 21.1.8, clang's version |
| `harness/native.py` | `check_pgo` |

**Generate.** `-fprofile-instr-generate=<dir>/<program>.profile/%m.profraw`,
the directory made absolute and emptied by the build. `%m` is clang's
merging of every run of one binary into one file, so two runs leave one
file and a profile never mixes builds; `LLVM_PROFILE_FILE` overrides it at
run time.

**Use.** A `.profdata` is used as it is; a directory's `.profraw` files, or
one, are merged into the build directory's `program.profdata`. The build
passes `-Wno-profile-instr-unprofiled -Wno-profile-instr-missing`, which
warn of each function with no counts, and keeps
`-Wprofile-instr-out-of-date`, one line counting the functions whose counts
no longer match.

**Measured** (puritty, cycles, the least of seven runs of each input ten
times over, interleaved, against a build of the same source without):
`--profile-use` from `harness/bench/pgo.sh`'s training, `cup` −24.4%,
`gitlog` −19.9%, `ls` −31.7%, `vte-dense_cells` −22.6%, `vte-light_cells`
−7.5%, `vte-scrolling_fullscreen` −30.2%, `vte-scrolling_top_region`
−24.7%, `vte-scrolling` −23.6%, `vte-unicode` −8.1%: what the hand-run
build gave, to within 4 points. The profile trained in puritty's bench,
used for puritty itself, a different program over the same `vt`: of 2,782
functions clang found 38 out of date and compiled the rest with their
counts.

**Not done.** gcc's profiles (`-fprofile-generate`, `.gcda`) are not
supported: gcc refuses clang's flag with its own error. A Windows cross
build would need the mingw profile runtime, and is not tried. gmktec7's
devbox has no `llvm-profdata` until its own `devbox install`, and `native.py`
skips the check there.

### Dnene31 · Profile-guided builds are a `geng make` option, trained by the project

`geng make --profile-generate` builds a program that counts where it goes;
`--profile-use=PATH` builds one with the counts. The training runs are the
project's (puritty's are a script over its bench inputs), not a list in
`geng.toml` as the register first sketched: the program that trains is not
always the one built, and a GUI program cannot be run on a list of inputs.
No `.profdata` is kept in a tree, since it belongs to one clang. Gilbert
asked, 2026-11-09, that the toolchain do what the hand-run measurement did.
