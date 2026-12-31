# The differential harness

`./harness/run.py` runs the conformance corpus against a target and reports one
line per case. `DESIGN.md` §8: one corpus program, every backend, compare
observable output, so that every backend audits every other and "supported
platform" has a definition rather than a vibe.

```bash
./harness/run.py                        # every target this machine can run
./harness/run.py -t stock-gren -j 8
./harness/run.py -t geng-hs -f arith    # cases whose id contains "arith"
./harness/run.py --list-targets
./harness/run.py --list
```

Exit status is non-zero if any case-run is `FAIL` or `STALE`.

Every gate builds with `compiler/app`, as a user's build does.

`--optimize` compiles every accept case with `--optimize`. It is a different
backend in the ways that matter — an unboxed constructor becomes
`Basics.identity`, a record field is shortened, an enum becomes an integer — so a
run without it has only half tested a backend change. A divergence file can
record a second crash message for it (`# stderr-first-line-optimize:`), because
`Mode.Prod` throws a link to a hints page where dev mode throws a sentence.
Its work directories are `.harness-work/optimize/<target>`, so that the
`optimize` gate, which runs it on `geng-hs`, `geng-beam` and `geng-c`, can run
beside `run` (D659).

`./harness/deps-gap.py` is gone with the pipeline it compared. It measured how
far `Generate.FromCore.keepDeps`'s union moved a definition's dependency set,
which was a question about two pipelines disagreeing; §J10 and §J14 record what
it found, and §J18 records that there is nothing left to ask it.

`./harness/core-golden.py` is the other gate: it pins the **Core** the fork emits
for every accept case, rather than what a program prints, so that a traversal
order cannot move without a diff (`docs/core.md` C6, `docs/m1a-determinism.md`).
It shares this file's project shell, which is why it lives here, and its own
docstring documents the layout under `harness/core-golden/`. Its `passed/`
directory is the same cases after `Core.Pass`, which is what a backend reads and
what C11's Geng port of the passes will be held to (D343), and its `mono/` is
them again after native's passes, `Core.Pass.Mono` among them, which a third
compile per case makes with `GENG_MONO_STRICT=1` (`docs/m3-native.md` §NA19). A case whose
`case.json` lists `prims-unreachable` is also held to the backend's primitive
table: compiled with `GENG_DUMP_PRIMS`, it must reach every live primitive but
those (`accept/prim-coverage`, `docs/m1b-int.md` §I21, D337).

Every compile it makes sets `GENG_CORE_LINT=1`, so the Core lowering makes and
the Core each pass makes is held to `Core.Lint` (review-2026-11-21 §8.5), and
a violation stops the build naming the pass: every variable and jump in
scope, every global and constructor bound somewhere in the program, no
shadowing, a module's top-level names unique, constructors and primitives
given their arity, no call given more arguments than its function's type
takes, and no local read after it was handed to a write in place, which
`Transient`'s twins make look pure (§8.3, `docs/m3-floatin.md` §FI16), and
no call's argument of a type its parameter's can never be: two type
constructors that differ, with a variable, a record and one of `Mono`'s
shapes (`$I4`) taken to match. Two conventions are let be, each where it is made: lowering names an
argument pattern's binder by its position (`$0`), so a lambda taking a
pattern inside another reuses the name, and a loop `TailCall` makes takes its
parameters by the function's own names. The switch works on any build.

`geng-c-gcc` is `geng-c` compiled by the machine's gcc (review N7): gcc is
Windows' compiler and was given only `native`'s twelve programs, and it
evaluates a call's arguments right to left, so a program whose C depends on
the order answers differently there. It passes over gcc's "no return
statement" for a function that loops forever (`Basics.never`), which clang
does not say and `geng-c` holds the backend to. `geng-c-parts` is `geng-c`
with the C compiled in three parts and linked, each function in one alone
(`GENG_C_PARTS=3:0`, `docs/m4-self-host.md` §SH88): it fails where the C or
the runtime's headers hold something that is one for the program only while
the program is one file (`accept/dict-owners-apart`). The eight
`geng-hs-without-<pass>` targets each run the corpus with one of the
JavaScript passes taken out (review §8.7): `foldspec`, `transient`,
`arraypop`, `inlinematch`, `float`, `floatin`, `case` and `inplace`, so a pass
right only because another ran with it is caught. `mutual` and `tailcall` are
not among them: a tail call's constant stack is a guarantee (D331), and
without them eleven deep cases overflow the stack, as they should.

`harness/repl.py` was a gate for `geng repl` until D410 deleted the REPL on
2026-09-21 (D69: there is no REPL; `docs/m2-interop.md` §EI18.5). Its sessions
went with it.

`./harness/fmt.py` is the formatter's gate (`docs/m1a-fmt.md` §F6, D86). Four
checks over the corpus, the `core-golden` probes and the benches, and the first
three over the `src/` of `core` and of every other package the fork builds
(§F13): every source
**parses**, `geng fmt --check` **agrees** with what a real run does to it,
formatting is **idempotent**, and the formatted source compiles to
**byte-identical Core** — the recorded bytes, not merely the same observable
output, because a behavioural check would pass a formatter that reordered two
independent bindings. What it drives is `geng fmt` in the fork's front-end
bundle (§F9), not the standalone `gren-format` the same library also backs, so
it needs the front-end built:

```bash
./scripts/vendor.sh && (cd compiler && devbox run build)
./harness/fmt.py                        # all seven checks
./harness/fmt.py --no-core              # all but the Core comparison
./harness/fmt.py -f string -v
```

A fifth check runs before the Core comparison: `gren-format-lib`'s 371 fixture
pairs, each `.dirty.geng` formatted and compared byte for byte with its
`.formatted.geng`, and each `.formatted.geng` passing `--check`. This is where
they are held to `geng fmt` (`docs/m1b-manifest.md` §MF10.7). The library's own
runner was a stock application then; it is a `geng.toml` one now, and its 400
tests are the `format` suite in `suites.py`. `-f` narrows it too, by
`fixtures/<Suite>/<Name>`.

A sixth runs first: every tracked `.geng` file outside `corpus/` — the
packages, the benches, the harness's own programs — passes `geng fmt --check`
as it stands in the tree. The other checks format a copy and are content when
formatting changes one, so until 2026-09-22 nothing said that 40 of the 101
had never been formatted (`docs/m2-interop.md` §EI21.2). `-f` narrows it by
path.

A seventh runs first too, and needs nothing built: `tools/check-keywords.py`,
which fails when a keyword the parser knows (`Parse/Variable.hs`'s
`reservedWords`, `Parse/Keyword.hs`) is missing from an editor grammar: Vim's,
`tools/vim/syntax/geng.vim`, or the TextMate one,
`tools/textmate/geng.tmLanguage.json`, which the website copies. A keyword
added to the language is then not left uncolored in an editor.

`harness/fmt-known.txt` is its `divergence.txt`: a source the formatter cannot
parse yet, with the upstream issue that says why. A listed file is reported as
`known` rather than failing, is passed through to the Core comparison
unformatted so it cannot become a false pass, and turns the run **STALE** the
day it starts parsing. **It lists nothing today** — its one entry started
parsing on 2026-09-07 and the run said STALE, which is the mechanism working
(`docs/m1a-fmt.md` §F10).

Reject cases get the first three checks only. A reject case's `expected.txt` is
the compiler's error report, which quotes source lines *by number*, so its
expectation is coupled to its layout.

One reject case is refused by the **parser** — `higher-kinded-class`, where the
type grammar has no `f a` for a kind checker to reject — so there is nothing for
the formatter to lay out. Its `case.json` says `"parses": false`, and the day it
starts parsing the run **fails**: the case has stopped testing its own
rejection. That is the opposite polarity to `fmt-known.txt`, whose entries are
sources the formatter cannot read *yet* and which go **stale** when it can.

`./harness/native.py` is the C backend's gate (`docs/m3-native.md` §NA21).
It is the M1a spike's gate (`docs/m1a-c-spike.md` §X9) with the spike taken
out: the same seven programs, each written to force one layout question, and
three more that force what the spike never reached — `apply-arity`, a closure
called with more and fewer arguments than it takes (§NA19's eval/apply),
`patterns`, a boxed constructor, an array's length, a string's literals and a
nested pattern the case pass leaves whole, and `strings`, `core`'s own string,
array and float-printing code on the kernel (§NA23). Two more hold the native
nursery to deep stacks: `full-reservation`, pinned objects filling a small
reservation (D643), and `deep-old-roots`, a full collection behind a stack of
old objects with the nursery's chunks scattered (D787, `docs/m3-closeout.md`
§CL28).
Two hold large literals' C to its shape: `nested-literal-tables`, an array of
arrays written as one table (Dgmk114), by `max-c-lines`, and
`nested-literal-fills`, records holding arrays, `Maybe` arrays and an array
three deep filled by functions of their own (Dgmk140, `docs/m4-test-gaps.md`
§TG6.16), by `max-c-function`, the most statements its largest function may
have.
Two C programs test the runtime alone, each scenario in a process of its own
and under clang, gcc and UBSan: `c-runtime/loop.c`, the scheduler's loop with
descriptors in it (D527), and `c-runtime/builder-limit.c`, a push onto a
builder that already holds 2147483647 elements, made by hand at that length
over a buffer of four, which has to stop with the runtime's message and status 1
(`docs/review-2026-11-21.md` N4).
Last it holds `geng run` to `geng make` and `./app` over `accept/prim-coverage`
and `accept/os-exit-status`: the same bytes and the same status (§NA28).
Then which C compiler a build runs when `GENG_CC` names none
(`docs/releasing.md` Dgmk84): `accept/os-exit-status` is built with `PATH` a
directory holding `node` and shims for clang, gcc and cc (each logs its name
and runs a real compiler), then gcc and cc, then cc alone, and each build has
to run the first and only it; with no compiler the build has to be refused as
`I CANNOT FIND A C COMPILER`.
And `geng make --symbols` (`docs/native-symbols.md` §NS8): the program is the
same with it and without, and its symbol file, read here from the schema alone,
has each layout as DWARF does, each address as the program's symbol table does,
and the hash of its code, stripped or not. The same is asked of the program
built for Windows, which is read here and not run: its symbols have no sizes,
its addresses are from the image's base, and when it was linked is left out of
what has to be the same. It is skipped, and says so, with no toolchain for
Windows (`scripts/windows-toolchain.sh`).

It also runs `compiler/host-tests/run.py`: the modules the native command line
has in place of node's, each asked the same on both (`docs/m4-self-host.md`
§SH82, §SH89).

```bash
./harness/native.py                     # every program
./harness/native.py -f closures         # one
```

Each is built as a `native` application on `os` whose `main` prints its
`answer`, to the passed stage; `harness/c-backend` links it from `answer`
rather than from `main`, since there is no runtime to run a `main` with until
§NA16's sixth step; and the C is compiled three times — clang `-O2`, gcc
`-O2` and clang under UBSan with `-fno-sanitize-recover=all` (D490, D496) —
every one with D490's flags, `NIX_HARDENING_ENABLE=""` (§NA20) and `-Werror`,
since a warning in emitted C is a finding about `Geng.C.Print`. Every binary
must print the value a human wrote (D68), and the same application built by
`geng-hs` is the cross-check. `native/<name>/divergence` is its
`divergence.txt`: `mutual-recursion` has one, where V8 has no tail calls, so
ten million of them is a `RangeError` and there is no answer to compare.

Before the programs it runs `harness/c-prim-diff` (§NA22): every primitive the
kernel defines against the JavaScript, over `beam-prim-diff/gen.js`'s edge
values, under the same three compiles. The numeric JavaScript is the
compiler's own, dumped from a build of `accept/prim-coverage` as the beam
gate's is (`m2-beam.md` §BM34).

The corpus holds the rest of the backend from `run.py`: `geng-c` prints every
case it builds as C and type-checks it (§NA21), which is where a node or a
representation `Low` cannot lower is found.
`GENG_RUN_CFLAGS`, when set, is added to `geng-c`'s C flags: a run's own
defines, such as `os`'s two RHEL8 fallbacks forced on
(`-DGENG_OS_NO_PIDFD_OPEN -DGENG_OS_NO_ADDFCHDIR`, `m3-os.md` §OS36).

`./harness/wire.py` is the Core wire format's gate (`docs/core.md` C10,
`docs/m1a-wire.md` §B12, D89). C10 wants one thing above everything — that two
independently written frontends produce **byte-identical** Core for the same
program — and there is one frontend, so that test cannot run. What can run is
the half of it that does not need a second *frontend*: a second **codec**. So
this file is one. It parses `schema/geng/core/v7.proto` and drives an encoder
and a decoder from the schema alone, in a different language and to a different
strategy — the compiler's reader is the protobuf decoder generated from the
schema with the profile's checks over it, while this one reads records in stream
order and checks the ordering afterwards. Two implementations that agreed by construction would prove nothing.

```bash
./harness/wire.py                       # every check
./harness/wire.py -f pattern            # cases whose name contains "pattern"
./harness/wire.py --reports             # print the generated reports, run nothing
```

It builds `core-golden`'s probes too, with `GENG_UNCHECKED_REFINEMENTS`
(`docs/m4-refine.md` D825): `probe/refined-signatures` holds every shape of
`Module.signatures`, proved or not, and the checker refuses a program whose
goals are not all proved (D833). A probe's module goes through every check that reads a file,
and stays out of the reports, and one whose build writes no Core fails.

Six checks, and two of them are reports rather than pass/fail:

- **Schema agreement.** Every `.corepb` the fork writes decodes here, from the
  schema and nothing else. A tag that drifted between `v7.proto` and
  `Core.Wire.Encode` fails here and nowhere else: there is no `protoc` in the
  toolchain and D88 says there will not be one, so this parser is what keeps the
  schema from becoming a document nothing reads.
- **Canonical form.** What decodes is re-encoded and byte-compared, which is the
  check structural equality cannot make — a field written at the wrong position
  round-trips through equality perfectly.
- **The reader refuses.** A table of malformed files, one per rule of the
  profile plus the three tables' own invariants, fed to *both* readers. They are
  **authored, not captured** (D68): the bytes are written out in `wire.py` as the
  executable form of §B7, not recorded from a run. Both readers must refuse each
  one, bar this file's on the cases marked
  `CORE_ONLY` (four at first, thirteen since §Q19 added the Core layer's
  rules), which are a real limit of a reader driven by the schema alone rather
  than an oversight. **The schema
  cannot say which `uint32` is an index**, so a codec driven by the schema alone
  can check framing, ordering, presence and the tables' invariants, and cannot
  check that an index points at anything; D95 put a fourth thing past it, since
  the schema can say a field is signed but not that it is a **delta** or what it
  is a delta from.
- `harness/wire/SIZES.txt` — where the bytes go, attributed to the message that
  owns them. This is the measurement D92, D93, D94 and D95 were each taken on,
  and each one reranked the candidate list the version before it had written
  down. After D95 the ranking is flat: the largest item left is the message
  tree's own framing, at 43.4%.
- `harness/wire/COVERAGE.txt` — which of Core's expression, pattern and literal
  constructors the corpus actually encodes, so that "the round-trip passes" is
  not read as "the codec is exercised".
- **The generated codec and Core's Geng reader** (`docs/m1b-protobuf.md` §Q18,
  §Q19). A third codec, the module `geng generate protobuf` writes from `v7.proto`, and
  `Geng.Core.Wire.read` over it, both in `internal/core-wire`, compiled with
  `harness/wire-codec/Main.geng`. Every distinct module must decode, encode
  back to the same bytes, pass `canonical` and be read. Each malformed file must
  get the three answers `GENG_SAYS` authors for it: `canonical` refuses what
  breaks a protobuf rule (§Q2's split), and `read` refuses every one, the
  `CORE_ONLY` files included.

The whole-program half of the same gate is not here: it is `run.py`'s
`geng-hs-wire` target (D90), which runs the corpus through the bytes and fails
on a program that computes a different answer.

`./harness/cache.py` is the artifact cache's gate (`docs/m1a-cache.md` §A8,
D96–D102). A cache is a claim that skipping work changes nothing, and the only
way to hold it to that is to do the work both ways and compare — **byte for
byte**, not answer for answer, for C10's reason: a cache that returned a program
with two bindings swapped would compute the same answers and would still be a
bug.

There are two caches. `.geng/` holds what **this project** compiled;
`$GENG_HOME/<artifact key>/artifacts/` holds the **dependencies'**, one file per
package version, shared by every project on the machine (D101). This gate runs
against a `GENG_HOME` of its own — `run.geng_home`, with the downloaded package
sources symlinked in from the real cache — because "cold" is otherwise not
something a gate can arrange without deleting a directory of the user's.

```bash
./harness/cache.py                      # every check
./harness/cache.py -f pattern           # cases whose name contains "pattern"
./harness/cache.py -v                   # say what each build recompiled
```

Six checks per accept case — that a warm build is byte-identical and recompiles
nothing; that the Core the backend was handed is the same Core; that the program
still prints what it printed, which means what `run.py` observes, its standard
output, exit status and the first line of standard error, since V8 does not
print a crash's stack trace the same way twice (`m1b-manifest.md` §MF7.5); that `touch` is not a reason to recompile and a
changed byte is; and that a damaged project cache is a slow build and not a
wrong one, once with a single `.grenc` deleted and once with every file under
`.geng/` overwritten.

Then three authored scenarios, each a *sequence of builds*, or a shape of
project, rather than a program. **The module nobody rebuilt**: two entrypoints,
one library, and a build the first entrypoint sat out, which is the only thing
that needs `Details.Local`'s build numbers. **The dependencies nobody
recompiled**: three projects in three directories, where the second must compile
none of the 46 dependency modules the first compiled, and the third must survive
every file in the shared cache being overwritten with something that is not an
artifact. **The local dependency nobody special-cased**: a `[sources]` path package
edited in place, which must recompile that package and the module importing it
and nothing from the registry — the case stock refuses to cache at all.

It takes **~55 s**, which is the slowest of the gates and is deliberate:
it builds every case twice over. There is no `--quick` subset, because each of
the six builds is there to stop one specific wrong answer (`docs/m1a-cache.md`
§A8).

What makes any of it testable is that a build says what it recompiled:
`GENG_DUMP_IR` is written by `Compile` as each module is *lowered*, so a module
served from either cache leaves no file and the dump is exactly the set that was
not reused. `Gren.Details` compiles a dependency with the same function, so this
works for dependencies too, which is what lets the eighth check exist at all.
Without it a cache gate can only say the answers match, which is what a cache
that never hits also does. It is also why `core-golden.py` throws **both** caches
away before any compile that dumps Core — it compares what was lowered against
what the backend was handed, and a build that reuses anything lowers a subset.

## `geng generate protobuf`

`./harness/proto.py` is `geng generate protobuf`'s gate (`docs/m1b-protobuf.md` §Q17, §Q18).
`corpus/proto/accept/` holds `.proto` files beside the authored output of
`geng generate protobuf --describe`, and `corpus/proto/reject/` holds files beside the
authored refusals, one line each, `file:line:column: reason`. Every file's
first line says whether `protoc` accepts it, since some files are refused only
because `geng generate protobuf` does not read them yet. `--protoc` checks those lines,
and each accepted file's description, against `protoc` itself, given a Python
with `grpcio-tools`; the gate does not need one. `schema/geng/core/v7.proto`
must be accepted as well, and so must the `interface` and `build` schemas beside
it; each generates exactly the module checked in for it.

Every accepted file must also generate a module. A file whose opening comment
says `// generates: PATH` must generate exactly that file, which is how
`demo.proto` and `edges.proto` hold the `Demo` and `Edges` modules the protobuf
corpus cases run. A refused file is run with `--output`, the way a user
generates, so D182's mangling refusals sit beside the reader's. Then
`geng fmt --check` must pass on everything generated (D189), and the generated
modules, `v7.proto`'s among them, must compile together on `geng-hs`.
`harness/wire.py`'s sixth check runs the `v7.proto` module over Core itself.

```bash
./harness/proto.py
./harness/proto.py -f enums -v
./harness/proto.py --protoc --python /tmp/geng-protoc-venv/bin/python
```

## The refinement checker: `refine.py`

`./harness/refine.py` holds the refinement checker's conditions, and the
errors it refuses a program with, to `corpus/refine/` (`docs/m4-refine.md`
§RF19, §RF21, §RF24, §RF26). Each case is an application's `src/`, copied
into the work directory and built on node by `geng make`, which checks
refinements on every build (D833). `GENG_REFINE_REPORT` has the CLI write one
line a goal, proved or not; `GENG_REFINE_ERRORS` has it write the errors of
the goals that are not, as a refusal prints them without colour (D811); and
`GENG_UNCHECKED_REFINEMENTS` lets a case written to be refused still build
and write both (D825). The report must equal the case's authored
`expected.txt`, and the errors its `errors.txt`. `-f` picks cases, `-v`
prints diffs, and `--show CASE` and `--show-errors CASE` print a case's report
and errors as they are now, which is how each file is checked by hand before
it is written.

A case with a `std/` of its own is built with a standard library in its work
directory: the case's packages beside links to the repository's `std/`. That
is how `trusted` is a standard package, the only kind that may write
`@trusted` (`docs/m4-lemmas.md` §LM13).

Each case is also built as a package (`harness/as_package.py`,
`docs/m4-test-gaps.md` §TG6.11): `Main` is its one exposed module, with
`main` renamed `program` and documented as a package's rules ask, and
`geng package validate` must refuse it exactly when `geng make` in the
package does, with the same errors. Those must have the headers of the
case's `errors.txt`. A case that uses `Debug` is skipped, since a package may
not, and its line says so. A case with a `std/` of its own is built as a
package with that standard library too, and a comment `Main` is given goes
above the attributes of what it documents (`@measure`, `@proofBudget(4096)`).

`GENG_REFINE_JSON` has the CLI write the same goals as JSON, for tools
(`m4-refine-wrap.md` §WR10, Dgmk10). For every case the gate holds it to the
report: it parses, is version 1, and has one goal for each line, in order,
whose fields render to that line. A case with a `report.json`
(`ring-buffer`) is held to it byte for byte as well; `--show-json CASE`
prints it.

A case with an `output.txt` has its program, built as the gate builds it
(refusals let through), run and its output held to that file.
`fold-widths` is one: `harness/fold_widths.py` writes it, a function for
each of `+`, `-`, `*`, `//`, `divFloor`, `remainderBy`, `modBy` and
`negate` on constants at each of the eight fixed-width types, each
promising the value it gives there, and `output.txt` the values Python
computes, so the compiled functions and the script agree. Its
`--check` holds the report to the rule review-2026-11-21 R9 broke: a value
within its type is proved, and one past it is refused, but a division,
which `Basics` defines to wrap (`m4-refine-wrap.md` §WR76).

The cases in `corpus/refine/semver/` are two versions of a package's module
(§RF29, D855). Each old one is committed and tagged `v1.0.0`, and git is told
to fetch the package's URL from a bare clone of it; `geng package diff 1.0.0`
must print `expected.txt`, and `bump`, then `validate` with the working copy
committed as 1.0.1, `versions.txt`. `--show semver/minor` and
`--show-errors semver/minor` print the two. A case may also have a `src/` of modules
both versions keep and expose beside `Refined`, and a `platform.txt` whose lines replace
`runtime = "any"`: `semver/target-lost` and `target-gained` declare `target =
["js", "wasm"]` and keep a `js`-only `Clock`, which `Refined` starts or stops
naming, so the module's targets change while the package's do not (Dgmk49).
`old-platform.txt` and `new-platform.txt` do the same for one version
(`semver/runtime-lost`, `m6-availability.md` §AV9.1).
`old/` and `new/` hold modules only that version has, and `name.txt` the
package's name when it must be a first-party one, to declare a class
(`semver/every-change`, `semver/classes`; `m4-self-host.md` §SH69).
`published.txt` lists more tags, published after 1.0.0, which `bump` may not
move to (`semver/already-published`; §SH71, Dnene225). `unexposed.txt`
names modules the package has and does not expose, whose types an exposed
signature may name (`semver/hidden-type-loses-eq`, Dgmk138).

The cases in `corpus/refine/package/` are a package and an application that
lists it by path (§RF31, D858–D861). The package is committed, tagged and
published the same way, and `geng make` in it, `geng package validate` as a
first release, and `geng make Main` in the application must print
`expected.txt`, with progress lines dropped and the work directory written
`<work>`. `--show package/unproved` prints it.

The `element-table` step runs `harness/element_table.py`, which holds each
row of the checker's table of what `core`'s functions do with elements
(`Check/Table.geng`) to the function's signature in `core`: the number of
arguments, and each argument's and the result's role, a container, a
function or another value. A reordered argument or a renamed function
fails it, where it would have been a false fact (`m4-refine-wrap.md`
§WR78, review-2026-11-21 R21). The refine suite's `Test.Table` holds each
row's effect to the row's roles.

The `bits-table` step runs `harness/bits_table.py`, which holds the bit
operations' list in three places to `core`: the checker's
`Width.bitsArity` (a fixed-width type's methods and `BigInt`'s) and
`Width.all`, and the oracle's `oracle_bits.BIT_METHODS` and `TYPES`, to
`Bitwise`'s `class Bits`, its instances and `BigInt`'s signatures
(`m4-refine-wrap.md` §WR82, review-2026-11-21 §8.8).

The `predicate-grammar` step runs `harness/predicate_grammar.py`. The
compiler's parser and canonicalizer read a predicate's operators and the
functions it may call, with their operand counts, from one module,
`AST/Predicate.hs`; the step holds the formatter's Geng parser
(`compiler`'s `Compiler/Parse/Type.geng`) to it, it to `core`'s
signatures, and the canonicalizer's types for `BigInt`'s functions to
`core`'s (`m4-refine-wrap.md` §WR85, review-2026-11-21 §8.8).

The cases in `corpus/refine/overflow/` are applications that `geng report
overflow Main` runs in (`m4-refine-wrap.md` §WR104, Dgmk144). `expected.txt`
is what it prints, with the exit status, and its `--json` must list the same
sums as the text.

Each case is built a second time with `GENG_REFINE_EVERY_MODULE=1`, which
stages and walks every module, and its refusals outside `core` must be the
default build's (review-2026-11-21 §8.2): the compiler decides which modules
owe a check, and a module it wrongly passes over is a goal never asked.
R3, an alias refined only on its elements that the compiler never staged,
would have failed it. The second builds run four at a time beside the
cases'.

The `core` case, which checks every goal `core` raises, runs first, and when
it passes it writes the fork's `core-proved`: the fingerprint of the `core`
it proved, which the compiler beside it reads (`m4-refine-wrap.md`
§WR94, Dnene73, review-2026-11-21 R16). A build whose `core` is not named
there checks `core`'s goals itself. After an edit to `core` the gate says
it recorded a new fingerprint, and the record is committed with the fork.

```
./harness/refine.py
./harness/refine.py -f callbacks -v
./harness/refine.py --show results
./harness/refine.py --show-errors results
```

## The ownership checker: `own.py`

`./harness/own.py` holds the ownership checker's errors, and the facts they are
drawn from, to `corpus/own/` (`docs/m4-own.md` §OW27). Each case is an
application's `src/`, `Main` its root, copied into the work directory and
built on node by `geng make`, which checks ownership on every build (D963).
`GENG_OWN_ERRORS` has the CLI write the errors as a refusal prints them without
colour, and `GENG_OWN_REPORT` the checker's lines; the errors must equal the
case's authored `errors.txt`, empty for a case the checker accepts, and the
lines of the case's own modules its `lines.txt`. A case with errors must be
refused, with the errors on its output, and one without must build.

Each case is also built as a package (`harness/as_package.py`,
`docs/m4-test-gaps.md` §TG6.11): `Main` is its one exposed module, with
`main` renamed `program` and documented as a package's rules ask, and
`geng package validate` must refuse it exactly when `geng make` in the
package does, with the same errors. Those must have the headers of the
case's `errors.txt`. A case that uses `Debug` is skipped, since a package may
not, and its line says so.

Every case is built twice with a `GENG_HOME` the gate makes afresh, and the
second build, which reads each module's check from its record (§OW26), must
write the same report, every module's lines, and the same errors as the first,
byte for byte: a warm report held to a cold one. `-f` picks cases, `-v` prints
diffs, and `--show CASE` and `--show-lines CASE` print a case's errors and lines
as they are now, which is how each file is checked by hand before it is written.

`corpus/own/semver/` holds the semver cases (§OW33, D970–D974): two versions of
a package's one module, published and compared as `refine.py`'s are, by its own
`semver`. `geng package diff 1.0.0` must print `expected.txt`, `bump` and then
`validate` `versions.txt`, and `geng generate docs` in the new version must give its
values the `ownership` facts `docs.txt` holds. `--show-semver CASE` prints all
three as they are now.

```
./harness/own.py
./harness/own.py -f once -v
./harness/own.py --show once
```

## The quadratic shapes report: `quad.py`

`GENG_QUAD_REPORT=<file>` has the compiler write the shapes a quadratic is
written in (`docs/m4-quadratic.md` §QD12, D1070; `docs/user/quadratic.md`).
`./harness/quad.py` builds each `corpus/quad/<case>/` on node with it and
holds the report's lines for the case's own modules to its `expected.txt`:
the four checks' cases name what they must and leave their controls alone,
and the seven refinements' cases name nothing. It also builds the first case
once without the variable, which must write no report. `-f` picks cases, `-v`
prints diffs, and `--show CASE` prints a case's lines as they are now. About
a minute.

## The browser: `browser.py`

`./harness/browser.py` builds each `corpus/browser/<case>/` as a
`runtime = "browser"` application, twice: the page `geng make` writes
(`index.html`) and the script `--output=main.js` writes, loaded by a page of
the gate's own. Each is loaded in Playwright's Chromium, Firefox and WebKit by
`browser-runner/run.mjs`, which prints the body's text once it has stopped
changing, then every uncaught error and `console.error`; that must be the
case's `expected.txt` in every engine and both shapes (`docs/browser.md`
§BR8, D1098). A third shape, the page built with `--optimize`, is loaded in
Chromium alone, against the same expected file (§BR21): `--optimize` renames
record fields and numbers constructors, which breaks an extern that reads a
Geng value by name, and the JavaScript it makes is the same in every engine. The runner is an npm package pinned to Playwright 1.64.1, set up
once with `npm install && npx playwright install` in `harness/browser-runner`,
with the devbox's node, since Playwright needs node 20. An engine that cannot
start here is `UNAVAILABLE` and fails the gate unless `-e` leaves it out. A
case's `actions` in `case.json` (`click`, `fill`, `press`, `check`) are done
in order first, each once the page has settled (§BR10). An engine whose
page shows something the others' do not has an `expected.<engine>.txt` of its
own (§BR13). A case with `"websocket-server": true` gets a WebSocket server
inside the runner, at `ws://geng.test/` (§BR13). One with `"http-server":
true` is loaded over HTTP instead of from its file: the runner serves the
case's pages at `http://127.0.0.1:8781/`, plays another origin at port 8782,
and answers fixed paths on both (`run.mjs` lists them), since Playwright's
request routing skips CORS (§BR18). That origin also serves the case's page at
every path under `/app/`, as a server for a program that routes does, and a
plain page at `/elsewhere`; the actions `back`, `forward`, `reload` and
`scroll` are the browser's own, for `Browser.Navigation` (§BR23.4), and
`media` changes the reader's settings (`Page.emulateMedia`), for
`Browser.Media` (§BR24). A case's `before` is a script run in the
page ahead of the page's own, and a shape whose page shows something the
other's does not has an `expected.page.txt` or `expected.script.txt`, used
where there is no `expected.<engine>.txt` (§BR19). `-f` picks cases, `-v`
prints diffs.
Seconds per case.

## The checker's solver against Z3: `oracle.py`

`./harness/oracle.py` holds the checker's decision procedure, written in Geng
(D802), to Z3 over every question the checker asks it (`docs/m4-refine.md`
§RF25, D803). It builds every `corpus/refine/` case, the accept and reject
cases with a refinement, and `core`, which is the accept case built with
`GENG_REFINE_EVERY_MODULE` so that every module of the program is walked, and
the semver cases, whose `diff` puts the questions comparing two versions (§RF29),
and the package cases, whose `geng make` in the package puts its own goals' (§RF31). Each
is built with `GENG_REFINE_QUERIES`, and the CLI writes each question as
SMT-LIB with the verdict it got. All of a program's questions go to one Z3
process, each in its own `push`/`pop`. A *proved* question must be `unsat`. A
*refuted* one must be `sat`, and still `sat` with every atom fixed to the
checker's model. An *undecided* one owes nothing, and what Z3 says of it is
counted. A question that holds a `Bitwise` call between values, which the
checker answers with its bit-blaster when the Omega test cannot prove it, is
put as bit vectors (`oracle_bits.py`, `docs/m4-refine-wrap.md` §WR26): every
atom a word wide enough that nothing in the question overflows, held to its
type's range, and each call and product as the checker's `; define` lines
name it, written from `core`'s `Bitwise` with Z3's own operators and answered
by Z3's bit-blasting tactic, so that a refutation's values must be ones the
program can have. The questions the checker asks to find a product's bound
before it puts an obligation again (`productBounds`, §WR65) are written too,
of kind `bound` (`m4-refine-wrap.md` §WR80, review-2026-11-21 §8.7), and
those that ask whether the hypotheses fix a product's factor to one value
(`fixedFactors`) of kind `fixed` (`m4-lemmas.md` §LM25). A case with a `std`
of its own, `refine/trusted`, is built with it beside the repository's, as
the refine gate builds it. Z3 is `devbox.json`'s, from nixpkgs, a development
dependency only. `-f` picks programs, `-v` prints every disagreement and each kind's count, and
`--keep` leaves `.harness-work/oracle/<program>/queries.smt2` and the Z3
script.

```
./harness/oracle.py
./harness/oracle.py -f core -v --keep
```

## Where packages come from

`./harness/resolve.py` is the resolver's gate (`docs/packaging.md` K6, K9;
`docs/m1b-manifest.md` §MF8). A resolution case is not a program: what it checks
is what `geng` fetched, what it wrote to `geng.lock`, and what it refused, over a
sequence of builds. So it has a corpus of its own, `corpus/resolve/<name>/`:
`case.json` with the steps, `repos/<path>/<snapshot>/` with each repository's
tree at each commit, `app/` with the project, an optional `config/` with the
user's `geng/config.toml`, and the `.txt` files steps compare against.

Every run makes the repositories fresh, a commit per snapshot with a fixed
author and fixed dates, so a commit hash, and with it a lock file, is the same
on every machine. A `git daemon` on a free local port serves them under the host
`git.test`, which nothing resolves, so a case reaches them only through a
`[sources]` rewrite to `{GIT}`, the daemon's URL. `git` runs through a shim that
records each `ls-remote` and `clone` with the repository git parsed from its
arguments, `(none)` when a URL was taken for an option. That is how a case says
a package was found by probing, found without it, or needed no network at all.
A `cache-write` step writes a file into every checkout in the package cache. A
`geng` step's `"in"` runs it in a directory below `app/`, a workspace's member
(`docs/workspaces.md` §WK10), and `{GIT}` is replaced in every `geng.toml` under
`app/`. Each case has
its own `GENG_HOME`, `{WORK}/cache/geng`, so its own package cache, and its own
configuration (`XDG_CONFIG_HOME`), so the machine's are never read. The compiled
dependencies are shared all the same: the first case to make the build's
directory moves it to `.harness-work/resolve-home/`, and every case links it in
(`releasing.md` §RL22.15). `--record` writes an expectation file that is
missing, to be read before it is committed. A report's header, `-- TITLE -
path`, is compared as one line when its path is the work directory's: the
front end breaks a long header where the path's length puts the break, so
where the checkout is, and `{WORK}` hides the path but not the break
(`unwrap_headers`; an expectation file keeps the broken form it was recorded
in). Until then the gate failed three cases in any checkout whose path was
not as long as `/home/gram/prj/geng-lang`, a worktree such as
`geng-lang-terminal` among them (`m4-terminal.md` §TU16.7). It takes about
12 s.

```bash
./harness/resolve.py
./harness/resolve.py -f moved-tag -v
```

### The real thing: `https.py`

`./harness/https.py` is the `https://` resolver gate (`docs/releasing.md`
§RL22.16): the separate packages fetched from GitHub as a user's build fetches
them, with no credentials, no git configuration, an empty `GENG_HOME` and no
`[sources]`. It checks that each repository answers without credentials and has
its `v0.1.0` tag at the commit the checkout in `vendor/` tagged; builds a
program using geng-diff, geng-i18next and explore, and runs it (argparse was
fetched here too until it became standard, §RL22.21); checks `geng.lock`
names each tag's commit, and that a build from the lock with the package cache
emptied clones and asks for no tags; and runs `geng package outdated` and
`geng package install`. It needs the network, so it is not one of `gates.py`'s;
it is run before a release, and by CI.

```bash
./harness/https.py
./harness/https.py -v      # what each command printed
```

## The standard library's documentation: `docs.py`

`geng generate docs` on each of `releasing.md` §RL3.1's sixteen standard packages,
copied out of the tree with their dependencies as `[sources]` paths: each must
generate, so a name left out of a module's `@docs` lines, a written instance
with no doc comment, or an abstract type deriving `Ord` with no `Ordering:`
line is found by the change that makes it (`geng-doc.md` §DC11, Dgmk45,
Dgmk46). Then what only `core` can show, read from its `docs.json`: `(+)` is
`Basics.Num`'s `add` under `Num a` (§DC3), `Basics` lists its classes,
`Dict`'s `Eq` is written and has words, `Time.Posix`'s `Ord` is derived with
its `Ordering:` line, `Array.sort` has its `Ord a`, and every module serves
every target (Dgmk47); and that `web-streams`' `WebStream.Log` serves `js` and `wasm`
because of `Stream`.

`corpus/docs/` holds fixtures, each a first-party package whose manifest the
gate writes (`runtime = "any"`, or a case's `platform.txt`): an `accept/`
case's module targets, classes, instances (each with its origin,
`implicit`, `derive` or `written`), contexts and operators must read exactly
its `expected.txt`, and a `reject/` case must be refused with exactly its
`expected.txt`, and with a report that parses under `--report=json` too. `--show CASE` prints either as it is now, and `--no-standard`
runs the fixtures alone.

It holds `geng doc`, the reader, too (§DC16). `corpus/doc/packages/` holds
small packages: classes and instances of every origin and a refined value, a
module whose values name another's, a package written without its documentation, two
that expose the same module, and one reached only through another. Each
`corpus/doc/cases/<case>/case.toml` names what an application depends on, or a
package to stand in for the project, or no project at all, and the arguments.
`geng doc` runs there as markdown and as JSON, and with `tty` on a
pseudo-terminal too. `expected.md`, `expected.json` and `expected.tty` hold
the exit status and the answer. `--show-doc CASE` prints them as they are now,
and `--record-doc` writes them all. For every standard package, an application
of its runtime depends on it, and `geng doc --json` on each module must give
what `geng generate docs` wrote, ownership facts aside.

It holds `geng help` too (§DC18, §DC19). `help/pages` runs
`scripts/help-pages.js --check`, which fails when an error message names a
hint with no page in `help/hint/` or the fork's `src/Help/Standard.geng` is
not what the standard packages' manifests make. `help/found` checks that
`geng help` finds its pages on disk: beside the front end through a link to
it, in the directory `GENG_HELP` names (a page added there is listed), and
refused with exit 1 when `GENG_HELP` names nothing.
`help/commands` holds every `geng X` a help page, a message or a comment
names, in the front end's and the backend's sources and the help pages, to a
command `geng --help` lists. It holds `geng X Y` to a subcommand that
`geng X --help` lists, `geng help X` to a topic `geng help` lists, and `geng
help hint X` to a page `geng help hint` lists. 0.1.0 named `geng diff` and
`geng bump`, which do not exist (`m4-test-gaps.md` §TG6.2).
`help/examples` compiles every `geng` block of the language guide, the
testing and simulation pages (the latter's with the simulation package,
`m4-simulation.md` §SM25), `--llm`'s page and the hints, each wrapped in a module exposing its names and built
under a `Main` to a file. `help/llm` holds `geng help --llm` to 48,000
characters, outside a project and in one of every node package, and holds
every module's and package's one-line summary in those and in a project on
`os` and on `beam` to read as a sentence about it: not a heading or `@docs`
line, not ending in a colon, with no Markdown link and no decision or
document section (`geng-doc.md` §DC23). A
`corpus/doc/cases/` case with `command = "help"` runs `geng help`.
`browse/words` draws every standard module as `geng doc --browse` shows it,
with room for all of it, from the `docs.json` the standard checks wrote, and
holds each word of its comments, signatures and notes to be on the screen in
order, so that no Markdown is lost on the way to the terminal
(`m4-terminal.md` §TU40).

It holds the documentation site too (§DC24, Dnene155). `site` runs `geng
generate docs --html` on the sixteen packages and `toml` and `civil-time`,
into one tree, as `scripts/docs-site.py` does. Every module must have its page
and its markdown, and the tree its index, style, script, search index and
`llms.txt`. Every link from a page to a page or an anchor of the tree must
reach it, but those in `docs-site-known.txt`: links in doc comments that go
nowhere, each a fix to a comment, and a listed one that works fails the gate
until it comes off the list. Then what only the renderer decides: `Array.map`
has its entry, `Array.Array` links to its own, `Json.Decode.map8`'s
signature breaks at its arrows, `node`'s `HttpServer` links `core`'s `Task`,
and `Array.md` is `geng doc`'s markdown of the module.

It holds `geng package preview` too (`geng-doc.md` §DC26, Dnene177).
`preview` runs it on a copy of `corpus/doc/packages/rough`, on a free port,
and reads the pages it serves. The terminal must list the refusals and say
the URL. A module page must carry the banner with what `geng package
validate` refuses, the reload script, and `Int` as a link into `core`,
whose pages are served too. A package's directory without its slash must
redirect to it with one. The source is then replaced twice by renaming
another over it and saved, as editors save, and the next build's banner
must say nothing is missing. A save that does not compile must keep the last
pages, with the problem on them. A second preview on the same port must stop
before it builds. With node's own recursive watch on Linux the check fails
with "no build after a save".

It holds `geng generate ast` too (`generate-ast.md` §GA4, Dnene164). Each
`corpus/ast/<case>/` runs `geng generate ast --report=json src`, and its
exit status, trees and reports must be its `expected.json`;
`./harness/docs.py --record-ast` writes them. Every tree carries the
format's version, so a change to what is written fails here until it is
re-recorded and the version decided. `ast/standard` runs it over every
standard package's `src/`: each module gives a tree, at a version the
goldens hold.

## The packages' own suites

`./harness/suites.py` builds each ported package's own test suite with the fork
and runs it (`docs/m1b-test.md` §TS5, §TS7, §TS8): `core`'s, `gren-lang/test`'s,
`compiler`'s and `compiler-node`'s, `compiler-node`'s CLI integration
tests, `node`'s unit suite and its six integration suites, `core`'s integration
tests, `argparse`'s (§TS10), `core`'s `BigInt` suite
(`docs/m4-refine-wrap.md` §WR35, on node and natively as `bigint-native`),
`civil-time`'s with its slow probe, `toml`'s, `geng-diff`'s, the `gren-format` CLI's (`docs/m1a-fmt.md`
§F18, with the CLI built into its checkout first, since the suite spawns it),
and the official toml-test runner against `toml`.
Five of them, `core`'s, `gren-lang/test`'s, `compiler`'s, `url`'s and
`geng-diff`'s, are built for the BEAM too and run there as `NAME-beam`, held to
the same count (`docs/m2-beam-toptier.md` D459): each is a project derived into
`.harness-work/suites/NAME-beam/` with its manifest's runtime `beam`, run on
`test-runner-beam` through `harness/beam-runner/`'s `Test.Runner.Node`, in a
`systemd-run` scope capped at 4 GB. A `beam` run is not held to a specializer
report, which the Geng linker does not write; the node run of the same suite
holds the passes.
The same five are built as native executables and run as `NAME-native`
(`docs/m3-closeout.md` D759, §CL13): the derived manifest's runtime is `os`,
the runner `test-runner-os` through `harness/os-runner/`, and the program is
compiled as `run.py`'s `geng-c` compiles the corpus, clang under UBSan with
`-Werror` and `GENG_MONO_STRICT=1`, and run capped at 4 GB.
Since Dgmk142 (`docs/m4-test-gaps.md` §TG6.18) the BEAM and native set has
twelve more: `own`'s, `beam-backend`'s, `unicode`'s and `civil-time`'s on both,
`bigint`'s on the BEAM (natively it is `bigint-native`), and `cli`'s and
`browse`'s on both. `cli` and `browse` hold node-only modules beside what they
run, and a BEAM build reads every module of its project, so they are
`beam_reachable`: their BEAM project is a copy of only the modules their runs
reach by imports, as a native build reads them. And puritty's `vt`, the
terminal core's 271 tests, is a suite on all three targets, from
`$GENG_PURITTY` (default `~/prj/puritty`, which `scripts/pull.sh` keeps), and
skipped, saying so, where it is not checked out. Its project is a member of
puritty's workspace, so `derive` gives its BEAM and native projects the
workspace's Geng range and `vt` by path at a range of its version.
`suites.py --optimize` is the release set's `suites-optimize`: every suite a
`make` builds, with `--optimize`, into `.harness-work/suites-optimize/`, held
to the same counts. `test`'s suite is left out (`optimize=False`): it calls
`Debug`, which `--optimize` refuses.
`geng test` is held here too (D461, `docs/m2-beam-toptier.md` §TT34): the
`geng-test` kind runs the command in `harness/geng-test/beam` and
`harness/geng-test/node`, each held to its count, and the `beam` fixture's tree
to announcing itself before the first result; their task tests (D462, D463,
§TT36) start servers, receive from them and wait; and `harness/geng-test/failing`
is held to three failures, exit status 1, and the reason each one gives.
`geng-test-node` also runs `geng test --list` with a pattern, held to the one
name it selects (`docs/releasing.md` §RL17.7), and its `Twice` has an extern,
`src/Ext/Twice.js`, which `geng test` must not read as a module (§RL17.9,
Dgmk71).
Every suite is on the one framework, `test` (`docs/releasing.md` §RL17,
Dnene104): each `Main` runs its suites with its platform's runner, and each
report ends with `OK — N passed` or `FAILED — P passed, F failed, E errored`,
which is what the count is read from. `core`'s integration tests are 23 tests
of 1,022 checks (Dnene114).
Natively (D759), `harness/geng-test/native` runs `node`'s fixture's modules,
and `harness/geng-test/failing-native` the three failures and two crashes, a
`Debug.todo` and the stack exhausted, each a failure saying why while the run
goes on (D764).
An integration suite is a `node --test` script over a program built into the
project where the script expects it. Where its `package.json` lists
dependencies it needs `npm ci` run there once, and the gate fails, saying so,
when `node_modules` is missing: `compiler-node`'s and `node`'s `websocket`. None of
them is a corpus case, since a library's suite is its own check. What the gate
holds is that each one builds and reports exactly the count recorded in the
script, with nothing failing, so a suite that silently loses tests fails as
surely as one whose tests fail. Each program is also held to the bindings
the specializer leaves a witness node in, which the fork writes to
`GENG_SPECIALIZE_REPORT` and the script records beside the count (D356,
`docs/m1b-classes.md` §G54.6): the corpus is held to that by `geng-hs-spec`,
and D353 cost `compiler`'s suite four specializations with every gate
passing, because no corpus case had a record deep enough to show it.
`core`'s suite stopped building at D131 and
nothing noticed until `m1b-str.md` §T21.4 happened to try it, which is why this
is a gate and not a script. Builds go to
`.harness-work/suites/`. The toml-test binary is the one
`std/toml/toml-test/conformance.sh` installs with `go install`,
and the gate fails, saying so, when it is missing. It takes about 16 s on its
own with warm caches, and took 55 s beside the other nine gates.
The `pty` kind runs a script over programs built first, given the directory
they went to, and counts the lines `NAME | ok` and `NAME | FAIL` it writes:
`terminal-inbox-pty` builds TermUi's inbox for node, natively and for the
BEAM and runs `examples/inbox/pty.py`, which drives each in a tmux on a socket
of its own, never the one the gate may be running in, held to 36 passing
(`docs/m4-terminal.md` §TU31, §TU34). tmux is the system's, as `terminal-ansi`'s
probe tests' is, and the gate fails, saying so, when it is not on the PATH.
`browse-pty` builds nothing first: `compiler/browse-tests/pty.py` runs the
front end's `geng doc --browse` in such a tmux, outside a project, held to 11
passing (§TU40 to §TU43); `browse` is the same program's unit tests.
The `simulate` kind runs `geng simulate` on a module and counts its report's
`NAME: passed, ...` and `-- SIMULATION FAILED: NAME` lines, after
`record.py --check` holds the module of recorded sessions to their logs:
`terminal-inbox-simulate` replays TermUi's inbox on a scripted terminal,
nine simulations with 10 s each, held to 9 passing (§TU35, §TU36).
The `zlib` kind runs a project's own `run.py` and reads its count:
`compression-zlib` asks `Compression` 25,625 questions on node and natively,
packing, unpacking and damaged data, and holds each answer to Python's zlib
(`docs/m4-self-host.md` §SH84).

```bash
./harness/suites.py
./harness/suites.py -s core -v
```

## The BEAM runtime: `beam.py`

`./harness/beam.py` compiles `internal/beam-backend/runtime/` with `erlc
+warnings_as_errors` and runs its rules (`docs/m2-beam.md` §BM17.4, §BM19).
The runtime is the Erlang every program the BEAM backend emits calls:
`m1b-bracket.md` §E18's scheduler as D375 runs it, with D377's give-back, the
`Source` process and `main`'s endings, and `geng_prim`, which is `Core.Prim`'s
179 primitives under their own names. Both are ordinary modules rather than
emitted code, so `erlc`'s warnings are about hand-written code and are worth
failing on.

`geng_rt_rules` is `bench/beam-survey/gt_demo.erl` turned from a
demonstration into a test: 26 rows, each stating the answer it must have and
naming the corpus case that pins the same rule on JavaScript. Three more rows
measure instead of asserting, because they are cost.

`geng_prim_rules` does the same for the primitives, and what its rows state
is the *edge*: where a 32-bit add wraps, which way a truncating divide rounds
a negative, what a zero-fill right shift does to one, that `arr_get` is
0-based. A corpus program reaches those by accident if at all.

`geng_prim_model_rules` is the third rules module (review-2026-11-21 E6):
thousands of random sequences of array, string and transient operations from
a fixed seed, each value checked after each step against a model (a list, a
flat binary) and its predecessor checked unchanged. It meets the shapes the
rows are too small to reach: an array as a tree and a slice of one, a string
in two parts, a transient grown, filled, rotated and sliced. It is about 30 s.

**`harness/beam-prim-diff` is the other half of that claim**, and it is the
half no one can read (`m2-beam.md` §BM19.5). `gen.js` runs the JavaScript
`Generate/CoreJS/Prim.hs` emits for each numeric primitive, as the compiler
writes it under `GENG_DUMP_PRIM_JS` (review-2026-11-21 §8.4), over lists of
boundary values; `check.erl` puts the same rows through `geng_prim`. Nothing
is committed between them, so a change to `CoreJS/Prim.hs` is a
disagreement rather than a golden nobody re-blessed. What it cannot catch is a primitive both
backends get wrong, which is `accept/prim-coverage`'s job through `run.py`.
`harness/wire-codec` is the same shape of claim.
Its arrays of 70 and 130 elements and strings of 90 and 120 bytes are past
the gate's thresholds, and `check.erl` runs each row that takes one again
with it grown, an array as a tree and a string as two parts, holding both
answers to the JavaScript's (E6).

The rules alone are 36 s and have no compiler in them. `run.py`'s `geng-beam`
target runs the corpus; these keep the half of the runtime no corpus program
reaches — a `gen_server` whose callback is Geng, a foreign process crashing
inside a scope — and the arithmetic edges no corpus program happens to land on.
`Task.parallel`'s remote scheduler was the first of that half to get a corpus
program, `accept/task-parallel` (`m2-beam.md` §BM29), and keeps its rows. A
`gen_server` whose callback is Geng was the second: its rows went to
`corpus/interop/otp-server`, which runs the `beam` package's real wrapper
(`m2-interop.md` §EI16), and `geng_rt_server`, the rules' own `gen_server`,
went to `bench/beam-interop`.

**The link agrees with the compiler's.** `Geng.Core.Link` is
`Core/Program.hs`'s `link` ported onto `Geng.Core`, because a Geng backend
could not call the compiler's while that was in Haskell (`m2-beam.md` §BM17.2).
So every accept case is compiled with `GENG_STAGE_WRITE=passed:`,
`harness/beam-backend`'s driver is run over the stage directory — which is
this gate's way in, `geng make` having no way to be asked for the `js` link —
and what it reports is diffed against `harness/core-golden/link/<case>.txt`'s
`== as emitted` half. 129 of the 131 agree field for field; the two that do
not name a kernel module in their emitted link, which a BEAM link has no
kernel to walk, and they are skipped with that reason. The driver is asked for
the `js` link, not the `erlang` one, so that what is compared is the linker
and not the extern choice — the two are different programs where an
`@externPure` has a `js` row and a Geng body (§BM19.3). That half is 202 s at
`-j 4`; `--no-link` leaves it out.

**And `Geng.Core.Prim` agrees with `Core.Prim.allPrims`.** An `EPrim`'s `op`
is an index into the fork's append-only list, and nothing outside the compiler
needed the name behind the number until a backend did. So
`accept/prim-coverage` — which reaches every live primitive but the seven
`core` declares nowhere reachable (D337) — is compiled twice, once to a stage
directory and once with `GENG_DUMP_PRIMS`, and the names the backend answers
through the Geng table are compared with the names the compiler wrote from its
own. 164 names, each pinned to its exact code; a name one row out of place is
two disagreements rather than none.

**And every emitted form names a Geng row.** The same staged program is asked
for Erlang instead of a report, and each of the 1,583 forms in its 38 modules
must carry a `-file` attribute whose file is one this checkout has and whose
head row is a line of that file (`m2-beam.md` §BM21). It also holds the
compiler's two build outputs to each other: `geng make` over
`accept/prim-coverage`, then the escript run from a directory holding nothing
but itself and `erl -pa` over the `<output>.ebin` the same build left, which
must print the same bytes and exit the same way (§BM24.5). And it holds
`Geng.Beam.Runtime` — the runtime the compiler carries — to the `.erl` beside
it in `internal/beam-backend`; `./harness/beam.py --embed` rewrites it (D389).
`prim-coverage` is the
largest program the corpus has, so one emit covers every path that writes a
form. What this does *not* pin is the drift inside a form longer than its
definition — an emitted line is not a Geng line, and §BM21.3 measures how far
that goes instead of holding it to a number.

**And D384's two build outputs are one program.** A BEAM build writes a
directory of `.beam` files and a self-contained escript beside it, and
`run.py` runs the escript on every case — which leaves `geng_main:main/0` and
the directory, the half an `erl -pa`, a release and a `gen_server` host use,
entered by nothing. So `geng make` builds `prim-coverage` and it is run
**three ways**: from a directory holding nothing but the escript, with
`erl -pa` over the `.ebin` beside it, and with `geng run`, which builds its
own copy under `.geng/` and runs that. Same bytes, same status, or it fails
(`m2-beam.md` §BM22.5, §BM24.5, §BM25.3). The third way also pins what
`geng run` prints: its compile is headless, so standard output is the
program's and nothing else. Then the same project is built again with a type
error in it, and the refusal must leave every file of the last good build and
the escript byte for byte, with no `geng-build/` scratch (`m2-interop.md`
§EI18.2).

**And the emitted Erlang does what its Core types say.** Every emitted form
carries a `-spec` derived from its Core type and every reached data type a
`-type` (D386, `m2-beam.md` §BM26), and `dialyzer` reads the same
`prim-coverage` build twice: once with its default warnings and once with
`-Wmissing_return`, which is the one that reports a body able to return a value
its spec forbids. What the second run finds that the first does not must be
nothing. The first run's dead clauses — C4's decision tree emits some the
program cannot reach — are held to a count. The PLT `dialyzer` wants is built
once per OTP version into `.harness-work/dialyzer/`, about fifteen seconds,
and each run is 1.5 s (§BM27 is why the version is in its name).

**And the unspecialized program is emitted too.** `run.py`'s `geng-beam` runs
the passes, so the shapes only an unspecialized program has never reach the
backend there. `UNSPECIALIZED` names the accept cases that hold one —
`let-rec-groups`, whose constrained recursive locals are witness functions
until the specializer erases them — and each is built and run once more with
`GENG_CORE_PASSES=none` and held to its `expected.txt` (`m2-beam.md` §BM28).

**And a library is called from Erlang.** A `beam` build of modules with no
`main` is a library whose roots are their exposed values (D399, D400,
`m2-interop.md` §EI13), and no `run.py` case can be one, since a case is a
program. So each `corpus/interop/<name>/` is built with `geng make <modules>
--output=lib`, held to its shape (`geng_main` and the escript exist exactly
when the case has a `main.txt`), and called by the case's `driver.erl`, whose
`main/0` prints what it got and must print `expected.txt`. A case with a `main`
also runs its escript against `main.txt`. And `dialyzer` reads each library,
since the checked entries and F3's normalizers (D401, §EI14) are emitted only
for a library's roots and `prim-coverage` has none: the warnings, positions
stripped, must be the case's `dialyzer` list, which names each `erlang`
extern whose failure type is `Never`: its `Fail` can only crash, which is true
and is reported. `corpus/interop/normalize` is F3 on the BEAM row by row, 58
terms handed to roots and handed back by `erlang` externs, and `otp-server` and
`otp-worker` run the `beam` package's OTP wrappers under a real supervisor and
print what OTP logged (D406, §EI16), and `process` holds `Beam.Process`'s
`self`, `send` and monitors, from Erlang and from inside a Geng server
(§EI17), and `process-remote` the same across two nodes on this host, its
driver starting a `peer` (§EI20).

Erlang comes from this repository's own devbox (`devbox.json` pins
OTP 28.5.0.6, `m2-beam.md` §BM27 and `m4-terminal.md` Dgmk117, and `erl`, `erlc`, `escript` and `dialyzer` are in
`.devbox/nix/profile/default/bin`), so nothing outside the checkout is needed.

```bash
./harness/beam.py
./harness/beam.py --no-link
./harness/beam.py -f bracket -v
```

## The JVM backend: `jvm.py`

`./harness/jvm.py` holds `internal/jvm-backend` (`docs/m6-jvm.md` §JV11 to
§JV30), eight ways at once:

- **The accept corpus**, on `run.py`'s target `geng-jvm`: each case built
  by `geng make`, and Java 21, which verifies every class (§JV21). A case that
  reaches a row with no Java is skipped, naming it (§JV15).
- **`harness/native/`'s programs**, whose answers are authored.
- **Both of those again with every method cut at 150 bytes**
  (`GENG_JVM_METHOD_LIMIT`, §JV30), since few programs are long enough for the
  cutting to be used at all.
- **`jvm-runtime/`**, the runtime by itself: `Model.java` holds strings and
  arrays, whose values share storage, to plain copies, from one thread and from
  eight (§JV13); `Prims.java` the primitives at every shape to Java's own ways
  (§JV14); `Tasks.java` the scheduler's rules no case here reaches (§JV15).
- **The primitives' types** against `geng_prim.h`'s.
- **`geng make` and `geng run` by hand** (`commands`): with no JDK, with one, and
  every refusal, by words of it.
- **`core`'s `java` rows** against `geng/Core`'s methods, one for one, since no
  `javac` sees both (§JV20).
- **A library** (§JV28): `jvm-library/`, with every kind of value, a package with
  Java of its own and a shell of its own, called by the `Host.java` beside it.
- **The corpus's pure cases as libraries**, wrapped as `embed.py` wraps them, each
  in a Java package of its own, all in one class loader of one Java program
  (`jvm-runtime/Libraries.java`), which calls each from four threads.

Every JAR then goes through Android's D8 at API 26, from Google's Maven
repository, fetched once and held to its SHA-256. `-f` runs what matches, `-j` is
how many cases at once, and `--embed` writes the runtime's classes into the
compiler, which a plain run holds to the runtime.

The JDK is devbox's headless 21, or the one JAVA21 names (§JV22). `gates.py`'s
`run` leaves `geng-jvm` to this gate.

## Native libraries: `embed.py`

`./harness/embed.py` holds `runtime = "host"` (`docs/m3-embed.md` §EM19,
D634). Each pure accept case is wrapped in a generated module, `Library
exposing (output)`, `output : {} -> String`, built by `geng make Library
--output=libcorpus.so` under UBSan and `-Werror`, and called from a C host
(`embed/host.c`: once, from 4 threads, and in a forked child) and a Go host
(`embed/gohost/`: 8 goroutines under `GOGC=1`), then built again with
`GENG_GC_STRESS=1000` and called from 4 threads; every answer is held to
`expected.txt`. Before each case's call the C host makes a String and Bytes
from `(NULL, 0)`, which UBSan holds to copying nothing (§EM23). Every case's
header is the same, so the hosts are built once,
against a probe library's, and each case's is held to it. Then two cases are
loaded as two libraries in one process (`embed/host2.c`), and `bench/embed
generated` is built and its C and Go hosts run. Last, `embed/cxx`'s
package, whose rows are C++, is built as the library `scan`, under UBSan and
again with `GENG_GC_STRESS`, held to exporting `scan_*` alone, and called
from 4 `std::thread`s by `embed/cxxhost.cpp`, which includes its header as
C++ (`ffi.md` F9, Dgmk70). Its work directory is
`.harness-work/embed-gate`, and `-j` is cases at once.

```bash
./harness/embed.py
./harness/embed.py -f literals -j 2
```

## The formatter's fuzzers: `fmt-fuzz.py`

`./harness/fmt-fuzz.py` builds the `gren-format` CLI in `tools/format`,
which the fork builds from `std/format` and `compiler`, and runs the library's own
fuzzers over the syntax Geng added (`docs/m1a-fmt.md` §F18):
`fuzz-idempotency.py` over the seven Geng fixture suites (`Classes/`,
`Attributes/`, `ExpressionAnnotation/`, `Refinements/`, `Meant/`,
`VariantDoc/`, `NegativePatterns/`), one comment per gap and then runs of two and every pair of
kinds (`--run 2`, `--mix-pairs`); `fuzz-whitespace.py`'s stretch and indent
over the same suites; `matrix-syntax.py --geng` and the same cells crossed
with the comment axis; and `gen-random.py` over 300 fixed seeds whose
modules hold classes, instances, attributes, contexts, annotations,
refinements, `meant` and variants' doc comments. The run, pair and
whitespace steps are `m1a-fmt.md` §F24's: each found a bug in Geng's syntax
that the one-comment sweep could not write.
`fmt.py` holds each fixture pair to `geng fmt` once; this perturbs them, which
is how §F14's comment bugs were found. The whole library corpus, stock syntax
included, is the library's own `fuzz-idempotency.py` with no arguments, and is
not a gate: it takes the better part of an hour. On its own at `-j 10` it takes
about eight minutes; beside the other ten gates at `-j 3` it took 35 minutes on
2026-09-19, 23 of them the comment axis, and was the last to finish.

```bash
./harness/fmt-fuzz.py -j 10
```

## The compiler itself: `self.py`

`./harness/self.py` (`docs/m4-self-host.md` §SH96, Dgmk145) treats the compiler
as the program under test. The gate `self` is its parts `proofs` and `limits`,
and `self-faults` is `ubsan` and `gc`. After a change that means to move a
list or a limit, `./harness/self.py -p proofs -p limits --record`, and say why
in the commit. A new line in `open.txt` is first a sum to write so that it
cannot wrap.

## Random programs: `fuzz.py`

`./harness/fuzz.py` (§SH97, Dgmk146) runs its five parts for five minutes
each. `-p sound --seed N` makes a night's programs again, and `--unchecked`
builds `sound` and `data` with the checker off, which must fail.
`data` (`docs/m4-lemmas.md` §LM56) is `fuzz_data.py`, and `layout`
(`docs/m4-self-host.md` §SH102) is `fuzz_layout.py`. Failures are in
`.harness-work/fuzz/failures/`.

## How work grows: `scaling.py`

`./harness/scaling.py` holds every sweep probe to how its work grows, counted
rather than timed (`docs/m3-scaling.md` §SG10, D726). Each series is run once
at three sizes, n, 4n and 16n, recorded in `harness/scaling/sizes.tsv`; a
step's ratio of work above the baseline is held to 6 for a probe that expects
linear growth, 7 for n log n and 24 for quadratic, and a series is flagged
when both steps break it. What is counted is user-space instructions under
`perf stat` on every target, the bytes the native runtime allocated
(`GENG_NURSERY_STATS`, D727), and for the `source` family both of those
in a native driver of the front end and the Core passes (`scaling/driver`,
`docs/m4-self-host.md` §SH76, Dnene227) with the formatter's two drivers, and
a native `geng make` through a C compiler that compiles nothing, by its
instructions (`native-make`, D780): the backend's lowering, which no other
count reaches. `harness/scaling/expected.tsv` lists every flag the
gate must raise, the quadratic canaries and the register's known-open steps;
any other flag fails it, and so does a listed one that is not raised.

The driver is built once and again only when the compiler, `std/` or its
packages change; it takes about six minutes. It keeps no checkers' records. A
probe whose work is the refinement or ownership checker's names the counts its
stage is judged on (`judged = { front = ["instructions"] }` in its
`probe.toml`, its floor in `choose` then 1%), and the driver then runs both
checkers after the front end. `source/local-functions` (§OW42) and
`source/let-helpers` are the two.

None of those counts sees the C: the native build's stub compiles nothing, so a
literal written a statement per item in one C function, which clang takes
minutes and gigabytes over, is linear in every count here (`docs/m4-test-gaps.md`
§TG6.15). A compile probe's `c_sizes = [n1, n2, n3]` holds the written C's
largest function, by its statements, to growing at most 1.25 a step and 64
statements besides (Dgmk141, §TG6.16): the stub, given `GENG_STUB_KEEP`, keeps
`program.c`, and `run.c_largest` counts it. A table's rows end in `,` and are
not counted. `source/nested-literals` has it, and turning off Dgmk140's fills
makes three of its shapes fail ("the C grows").

```bash
./harness/scaling.py -j 4                  # the gate
./harness/scaling.py -v --probe set-union  # one probe, every judged count printed
./harness/scaling.py -j 4 --family source measure --out F.tsv
./harness/scaling.py choose F.tsv --merge  # sizes.tsv again from a measured run
```

It needs `kernel.perf_event_paranoid` at 2 or less, and says so when it is
not. Counts do not count waiting, so `-j` runs points side by side, and the gate
runs beside the others rather than alone. Program builds are the sweep's own,
under `.harness-work/sweep/`, so it collides with a `bench/sweep` run started
at the same time, as two runs of one gate do; its own work is under
`.harness-work/scaling/`.

## The simulation build's own checks: `simulation.py`

`./harness/simulation.py` runs `harness/simulation/check.sh`, the checks of
the simulation build and `geng simulate` that no corpus case can make
(`docs/m4-simulation.md` §SM12 to §SM24). They cover a seed that repeats,
lateness that reaches a race, a program's own extern with its own simulation,
one without a function, and a BEAM program refused. They cover `geng
simulate`'s search, report and replay; node's file system simulated
answering as the real one; and faults, stand-ins that talk, and a host's
files. They also cover the compiler as the program simulated, building
projects and `core` whole (§SM28). Only `erlc`, `escript` and `clang` are
stood in for, by recordings of their runs (`backend/recordings/`, made by
`backend/record.sh`). Commands that write are run twice at once: two
builds, two `cache clean`s, a clean during a build, and two `generate docs
--html` into one directory (`docs/m4-test-gaps.md` §TG6.10). It prints a
line per check and passes when every check does.

It joined the gates on 2026-12-15 (`docs/releasing.md` §RL22.12, Dgmk93),
after two regressions got past all twenty: a stale recording and a native build
the C compiler search refused in the simulated world. The script puts the
devbox's tools on `PATH` itself and is run outside the devbox. The recorded
native build holds an RPATH from the environment it was made in, so a
recording made inside the devbox differs from one made outside.

```bash
./harness/simulation.py                       # the gate
bash harness/simulation/check.sh              # the same, without the summary
harness/simulation/backend/record.sh harness/simulation/backend/projects/hello-beam \
    harness/simulation/backend/recordings/hello-beam   # a recording made again
```

## The bootstrap from a released compiler: `stage0.py`

On the `compiler` branch the compiler is built by a released one, stage 0,
which `compiler/stage0.env` pins by version, by the release tarball's
SHA-256 and by a hash of the tree it unpacks to (`docs/m4-self-host.md`
§SH7, §SH11, Dnene185). `scripts/stage0.sh` installs and checks it; it is
looked for at `$GENG_STAGE0`, or `/opt/geng-<version>`.

`stage0.py` copies the compiler's sources, `std/` and `internal/` into
`.harness-work/stage0/tree/` and builds there, each build cold, with an
empty `.geng/` and a `GENG_HOME` of its own (§SH89):

| stage | built by | what | backend and standard library |
|---|---|---|---|
| 1 | stage 0 | for node | stage 0's own (`GENG_BIN`, `GENG_STD`, `GENG_HELP` cleared) |
| 2 | stage 1 | natively, and for node | this tree's |
| 3 | the native stage 2 | natively, and for node | this tree's |

It passes when each stage 3 is stage 2 byte for byte: the native program
reproduces itself, and it writes what the same sources write on node. The two
builds of a stage run at once. `compiler/build_front_end.sh` starts from
`compiler/app` and not from the release, so this gate is what holds that the
release can still be started from. It is kept apart from `compiler/.geng` and
`compiler/app`, so it can run beside the others. A machine without stage 0
fails the gate with how to install it.

## What is printed: `reports.py`

The corpus's reject cases hold the plain text of what one module can be
refused for. `reports.py` holds the rest (`docs/m4-self-host.md` §SH91,
Dnene234), each to a recording under `harness/reports/`:

- **`refusals/`**: the projects of `refusals.py`, which the builder refuses for
  a reason of its own (packages, several roots, other outputs, dependencies
  that do not build), and a reject case of each title. Each has its text
  plain, in color, as JSON and from a second build, with the progress and the
  exit status; the reject cases have the color and the JSON alone.
- **`packages/`**: `geng package diff`, `bump` and `validate` over
  `package_cases.py`'s packages, each in a repository on this machine:
  a version that does not build, one that may not follow, `bump`'s question
  answered at a terminal, a manifest written in other ways.
- **`errors/`**: 6,240 errors made at random by benches that went with
  the Haskell compiler, at least ten of every
  constructor the parser's and canonicalize's errors have, and each one's
  report. Most are errors no case reaches. The values are committed, since
  what made them read the Haskell's types. **A constructor added since has no
  value here**: write one in its family's `Values.geng`.
- **`passes/`**: what the passes' own reports and censuses say of six accept
  cases.

```bash
./harness/reports.py -j 8              # about a minute
./harness/reports.py -f refusals/html  # the ones whose KIND/NAME has this in it
./harness/reports.py -f packages/ --record   # write them from this build
```

A recording says that something changed, not that it is right: read what
`--record` changed before committing it. Nothing in one depends on where the
checkout is; a dependency beside its project is named by its path because each
case is a repository (Dnene126).

## A few programs' JavaScript: `js.py`

`harness/js/<case>/` is the JavaScript of fifteen programs
that have every shape of it between them, `prim-coverage` among them, which
calls every primitive: plain, optimized, the source map, a simulation, a page
and a script. What programs do is the other gates' to hold; this shows a
change in how they are written as text to read. `--record` writes
them again. The maps are recorded as
they are, which is often not where they should point (`docs/open-items.md`).

```bash
./harness/js.py -j 8
```

## The warning policy: `warning_policy.py`

A warning is a finding, never noise (`docs/m4-test-gaps.md` §TG6.4). Geng's
compiler gives none. So a warning in a build is a defect in what Geng emitted
or in the backend, and one in a run is a defect in what the program does to
its runtime. `harness/warning_policy.py` holds the two patterns:

- **A build** warns with a line that has `Warning: ` (`erlc`, and Node.js
  running the front end) or `warning: ` (clang, gcc).
- **A run** warns with a standard-error line that starts `(node:PID) `, which
  is how Node.js writes every process warning.

`run.py` fails a case whose build or run warns. `geng-beam`'s `erlc` warnings
are its `miscompiled`, which a case may record (`erlc-warnings`), and a run's
lines may be the case's `stderr` or `stderr-js`. `suites.py` fails a suite
whose builds or runs warn, with nothing recorded. `release/session.sh` fails
a step whose output warns. It runs inside the release images with nothing
else of this tree, so it carries its own copy of the patterns, and `run.py`
refuses to start unless that copy is this one (`./harness/warning_policy.py`
says which).

Emitted C is built with `-Wall -Wextra -Werror` besides, in `run`'s `geng-c`,
`native` and `suites.py`.

## What the compiler writes for other programs: `outputs.py`

`./harness/outputs.py` reads what the compiler writes for a debugger, an editor
or a build tool, the way they read it (`docs/m4-test-gaps.md` §TG6.3). 0.1.0
wrote a source map whose `sourcesContent` had each character past ASCII
encoded twice, and a JSON report that a control character made invalid, and
nothing read either back.

- **Every accept case's source map.** Each case is built on `geng-hs` with
  `--sourcemaps`. The map at the end of the JavaScript must be base64 of UTF-8
  and parse as strict JSON. It must be version 3, with one `sourcesContent` for
  each of `sources`, and each source must be its file's text exactly. The map
  names a source by module, which is read as the case's own module or the one
  standard package's that has it. Every mapping must be well-formed VLQ and
  inside its source.
- **Every reject case's `--report=json`.** Standard error must parse as strict
  JSON with `"type"` `compile-errors` or `error`.

`accept/source-text-past-ascii` is the odd input: names, strings and comments
past ASCII, and a tab and control characters in a comment. `run` holds it on
every target.

    ./harness/outputs.py -j 14

## A release rehearsal: `rehearse.py`

`./harness/rehearse.py` does what cutting a release does, at versions no
release has had (`docs/m4-test-gaps.md` §TG6.7). Every other gate runs at the
tree's own version. So two bugs met only while cutting 0.1.1 went unseen: a
range `bootstrap.js` wrote, which agreed with the front end's only at x.y.0,
and a `0.1.0` written into the simulated install's cache path.

- **The version is written only where it should be.** In this tree, a line of
  source code that holds the version, as `Meta.geng` has it, is either one
  `release/set-version.py` writes or one `harness/rehearse/allowed.txt` lists.
  An allowed line is another program's version that happens to be the same.
  Records, fixtures and documents are not source code.
- **At two other versions,** by default a patch past this one (X.Y.7) and a
  later major (1.2.3), each in a scratch worktree of this tree's commit and
  its tracked changes under `.harness-work/rehearse/`:
  1. `set-version.py`, then a build;
  2. what is a digest of the standard library, made again: `core-proved`
     and the simulation's two backend recordings;
  3. `corpus/resolve/`'s and `corpus/doc/`'s expectations given the new
     version, its range and its series' floor, in the forms the compiler
     writes them;
  4. `resolve`, `docs`, `simulation` and `cache`.

A failure is a place where the version means more than its text. On `main`,
where there was a `bootstrap.js`, `resolve` failed at 0.2.7 with its old range
put back.

    ./harness/rehearse.py                # both versions, about an hour
    ./harness/rehearse.py -V 0.2.9 --keep

## Generated programs: `gen_programs.py` and `gen_run.py`

`./harness/gen_programs.py` writes random well-typed Geng programs, each an
accept case whose `expected.txt` the generator worked out as it wrote the
program (`docs/m4-test-gaps.md` §TG6.12, P1's survey). It is a tool, not a
gate. `./harness/gen_run.py` runs such cases, from outside the corpus, on any
of `run.py`'s targets, with `--lint` setting `GENG_CORE_LINT`:

```bash
./harness/gen_programs.py /tmp/gen 3 200          # seed 3, 200 programs, 8 rows, depth 4
./harness/gen_programs.py /tmp/deep 5 300 8 6     # deeper
./harness/gen_run.py --lint -j 12 -t geng-hs -t geng-beam -t geng-c /tmp/gen/*
./harness/gen_programs.py --split /tmp/gen/g3-49 /tmp/rows   # one case a row
```

A program is the same for the same seed. `--split` is the first step in
shrinking a failure: each row becomes a case of its own, with its helpers.

## A semver oracle: `semver_oracle.py`

`./harness/semver_oracle.py [FILTER...]` holds `geng package diff` to a
consumer (`docs/m4-test-gaps.md` §TG6.13, P9's survey). It is a tool, not a
gate. One package is published at 1.0.0, and an application that lists it
by path uses everything it exposes every way the tool knows. Each of a list
of changes is applied, the consumer built again and `diff` asked. A line is
`ok` when `diff` gives the consumer's verdict (MAJOR when it stops building,
MINOR when the change only adds), `HOLE` when the consumer broke and `diff`
said less, and `OVER` when `diff` said MAJOR and this consumer still built.
It exits 1 on a `HOLE`, and takes about 85 s.

## What the tests run: `coverage.py`

`./harness/coverage.py` is a survey, not a gate (`docs/m1b-test.md` §TS9). It
builds every accept case, on `geng-hs` and on `geng-hs-bodies`, and every
suite in `suites.py` but toml-test's with `--sourcemaps`, runs each under
`NODE_V8_COVERAGE`, and joins the counts with `gren-coverage-node`
(`vendor/gilramir`, on its `geng` branch) against every function and branch in
nine packages. `core-wire` is measured through `wire.py`'s codec program, over
the files the last `wire.py` run left, so run `wire.py` first. It writes
`harness/coverage/REPORT.txt`, which is committed and records states rather than
counts, and `.harness-work/coverage/merged.json`, which the tool renders:

```bash
./harness/coverage.py -j 4              # about 5 minutes
./harness/coverage.py -f json --no-suites
node .harness-work/coverage/tool/app render text .harness-work/coverage/merged.json --module Set
```

Run it by itself: `suites.py`'s timing tests are among what it runs.

## Running the gates together

### The release set (Dgmk139, 2026-12-28)

Three gates are for a release, not for every change: `gen`, the generated
programs (`gen.py`: 200 of seed 3 on `geng-hs`, `geng-beam` and `geng-c` with
`Core.Lint`, about 40 minutes at `-j 3`, §TG6.12), and `semver-oracle`
(`semver_oracle.py`, about 90 s, §TG6.13), and since Dgmk142 `suites-optimize`
(`suites.py --optimize`: every suite a `make` builds, `vt`'s too, with
`--optimize` and held to its count, `test`'s left out since its suite calls
`Debug`, which the flag refuses; it runs alone, as `suites` does,
`docs/m4-test-gaps.md` §TG6.18). `gates.py` leaves them out unless
`--release` asks for the set or `-g` names one. `./harness/gen.py --seed N
--count M` is the long run on new seeds.

`./harness/gates.py` runs `suites` alone first, since some of the packages'
suites measure wall-clock time (`docs/m1b-test.md` §TS10.6), and then all the
others at once (twenty-one since `stage0.py` joined on 2026-12-19 (`docs/m4-self-host.md` §SH11), twenty since `simulation.py` joined on 2026-12-15 (`docs/releasing.md` §RL22.12), nineteen since `docs.py` joined on 2026-12-04 (`docs/geng-doc.md` §DC11), eighteen since `browser.py` joined on 2026-11-05 (`docs/browser.md` §BR8), seventeen since `quad.py` joined on 2026-11-04 (`docs/m4-quadratic.md` §QD12), sixteen since `own.py` joined on 2026-10-26 (`docs/m4-own.md` §OW27), fifteen since `oracle.py` joined on 2026-10-21 (`docs/m4-refine.md` §RF25), fourteen since `refine.py` joined the same day (§RF21), thirteen since `optimize`, `run.py --optimize`, joined on 2026-10-17 (D659), twelve since `scaling.py` did on 2026-10-15, eleven since `embed.py` joined on 2026-10-08, ten since D410 deleted `repl.py` on 2026-09-21, eleven since
`beam.py` joined on 2026-09-20, ten since
`suites.py` joined on
2026-09-17, nine since `resolve.py` did the same day; the table below was measured with seven) and writes each one's output to
`.harness-work/gates/<gate>.log`. `--build` runs `devbox run build` in the fork
first, `-g` picks gates, and `-j` sets the workers inside each gate that takes
them. `run.py` always had `-j`; `core-golden.py`, `fmt.py`, `wire.py` and
`cache.py` took one on 2026-09-13, and `repl.py`, while it existed, ran one
session's targets at once.

Measured that day, on 16 CPUs (`repl.py`'s row is history, D410):

| gate | serial | on its own, with workers | all seven together, `-j 3` |
|---|---|---|---|
| `core-golden.py` | 8.6 min | 109 s (`-j 8`) | 425 s |
| `fmt.py` | 9.5 min | 124 s (`-j 8`) | 452 s |
| `cache.py` | 6.8 min | 144 s (`-j 4`, beside two other gates) | 349 s |
| `repl.py` | 3.1 min | 167 s (beside two other gates) | 259 s |
| `wire.py` | 3.1 min | 94 s (`-j 4`, beside two other gates) | 224 s |
| `run.py` | 2.4 min (`-j 4`) | — | 368 s |
| `spike.py` (now `native.py`) | seconds | — | 24 s |
| **all seven** | **about 34 min** | | **452 s** |

The shape has changed since: on 2026-09-19 the ten together are 1,901 s, and
`run.py` is the longest of them at 1,843 s rather than the cheapest, because
`geng-hs-staged` compiles every accept case three times and runs a Geng
process between two of them (`docs/m2-seam.md` §DS6.7, §DS6.9). `fmt.py` is
1,502 s and `core-golden.py` 1,339 s. `beam.py` joined on 2026-09-20: its rules are
8 s, and the link check it grew the same day compiles every accept case to a
stage directory and is 202 s at `-j 4`. On 2026-09-27, with `geng-c` compiling every case
with the C runtime under UBSan and running it (`m3-native.md` §NA25), the ten
together took **3,819 s**: `run.py` 3,709 s, `fmt.py` 2,540 s, `core-golden.py`
2,321 s, `beam.py` 1,802 s, `cache.py` 1,159 s, `wire.py` 874 s, `native.py`
238 s. `geng-c` alone is 458 s at `-j 3`.

Every gate's output is the same as a serial run's, line for line, apart from
`run.py`, which prints in the order its workers finish (as it always has). With
all seven running, the load average sits near 19 whether `-j` is 3 or 8, and the
totals were 452 s and 456 s. So the machine is CPU-bound, and the default is
3. Of that CPU, 96% of a cold compile was the Haskell backend, which
`build_dev_bin.sh` built with `-f dev`, meaning `-O0`. Since D691
(`m3-sweep.md` §SW41.1) `devbox run build` builds it `-O2`, as a release is
built, and `devbox run build-dev` builds the `-O0` one.

**What keeps them from stepping on each other:**

- **A work directory per gate.** `run.py` uses `.harness-work/<target>/w<n>`,
  `core-golden.py` `.harness-work/core-golden`, `fmt.py` `.harness-work/fmt`,
  `cache.py` `.harness-work/cache`, `refine.py` `.harness-work/refine` with a `GENG_HOME` of its own, `oracle.py` `.harness-work/oracle` with another, `beam.py` `.harness-work/beam`, `native.py` `.harness-work/native`, `embed.py` `.harness-work/embed-gate` and `wire.py`
  `$TMPDIR/geng-wire`. `fmt.py` runs
  `core-golden.py` over its formatted sources, and that run used to share
  `core-golden.py`'s own directory. It passes `--work .harness-work/fmt/core-golden`
  now, which is what lets the two gates run at once. `beam.py` drives the
  corpus through `run.py`'s own `Workspace`, and on the day it was written it
  borrowed `run.py`'s directories with it: the two gates copied one case's
  sources over another's mid-compile, and `run` reported 22 failures that were
  the other gate's. `Workspace` takes the root as an argument now, so a gate
  that reuses it says where its shells live.
- **A workspace per worker** inside a gate: `w<k>` in each gate's directory,
  used by one item at a time and handed back when the item is done.
- **A `GENG_HOME` per worker where a gate deletes caches.** `core-golden.py`
  empties its home's artifacts before every compile that dumps Core
  (`Runner.cold`), so each worker's pair of workspaces has `home<k>`.
  `cache.py`'s per-case checks touch only their own project's `.geng/`, so its
  workers share one home; its three whole-cache checks, which delete that home's
  artifacts, run after every case has finished.
- **Rename for what is shared.** `run.py` and `wire.py` use the real
  `~/.cache/geng`, and the dependencies' artifacts in it are written by
  `File.writeBinaryAtomic` (D101), so two compiles producing the same package's
  artifacts leave one whole file.
- **Ordered output.** A gate's workers compile; the gate reads their results
  back in item order, and everything that depends on order (`core-golden.py`
  comparing each item's dependency Core with the first item's, the goldens, the
  reports `wire.py` writes) happens in that ordered pass.

Two runs of the *same* gate at once still collide, since they share that gate's
directory. Nothing here needs that.

### Scheduled by what each job costs (Dnene24, 2026-11-08)

Until 2026-11-08 every gate started at once with three workers each, and the
eighteen took 5,216 s. Seventeen of them were done by 2,229 s; `run`, its
thirteen targets one after another, went on alone for another 48 minutes with
the load average near 4 on 32 cores. Now `gates.py` hands a graph of jobs to
`jobsched.py`:

- **A job per gate, and a job per target for `run` and `optimize`.** Each
  target already built in a directory of its own (`WORK / target.name`; the
  one shell two targets could share, `core-pass`, only `geng-hs-staged`
  builds), so the split needed no change to `run.py`. `run.log` and
  `optimize.log` are their parts' logs put together, and their last line is
  the parts' counts added up.
- **Cores and memory, and the load.** A job starts when the cores and memory
  it needs fit in what the running ones leave free: all the machine's cores,
  and three quarters of its memory (`--cpus`, `--mem`). It also has to fit
  in the threads ready to run, read from `/proc/loadavg` and smoothed,
  because a job's declaration can be far under what it uses: three workers
  each run a compiler with threads of its own, and the first run under this
  scheduler, by declarations alone, had a load average of 141 on 32 cores.
  One job starts at a time, three seconds apart while others run, so each
  shows in the load before the next is judged. Among the jobs that fit, the
  one with the longest chain of work behind it goes first.
- **Dependencies.** A job names the jobs it waits for, and does not run if
  one of them failed (nor do the jobs waiting on it; they are reported as
  skipped). `--build` is a job every gate waits for. `suites` still runs
  alone, first; `scaling` waits for it, since both build the CLI's `app`.
- **A warm cache.** The dependencies' artifacts in `~/.cache/geng` are filed
  under a key of the compiler build, so after every rebuild of the fork the
  cache is cold, and a target's workers, and the gates that build in the
  real cache, would each compile `core` and the shell's packages at the same
  moment. So each `geng-*` target has a `warm:` job first, one small case
  (`WARM_CASE`) on one worker, and that target's `run` and `optimize` jobs,
  and `wire`, `beam`, `native`, `embed` and `scaling` (`WARMED_BY`), wait
  for it. A warm job always succeeds: the gate after it shows what is wrong.
- **Learned costs.** `jobwrap.py` runs inside each job's systemd scope and,
  when the job ends, reads the scope's `memory.peak`, `cpu.stat` and
  `memory.events`: the whole job, every process it started.
  `.harness-work/gates/history.json` keeps each job's last five runs, and
  the next run schedules a job by the median wall time and CPU of its last
  three good ones (cores = CPU over wall) and their highest peak, plus a
  quarter. A job with no history yet is scheduled by its declaration and
  `FIRST_WALL`, and `--plan` prints which is which.
- **A cap per job.** Each scope's `MemoryMax` is 2.5 times what the job is
  scheduled for, never under 6 GiB, and 16 GiB for a job not yet measured.
  A job the cap kills is named as such. The gates that start systemd scopes
  of their own (`native`, `oracle`, `own`, `suites`) have that part of their
  memory outside their job's count.
- **Workers by size.** A job that takes `-j` is given more workers when its
  history says it would take more than about half the floor below, as many
  as bring it under that, up to 8 (`MAX_WORKERS`); its history is kept per
  worker, so a run with more workers is scheduled for them.
- **The floor.** At the end `gates.py` prints each job's start, wall time,
  average cores and peak, and the shortest the run could have been: all the
  CPU time spread over every core, or the longest job, whichever is more.

Measured on 2026-11-08, 32 CPUs, the eighteen with nothing changed between
runs:

| run | wall | CPU | floor | load average |
|---|---:|---:|---:|---:|
| every gate at once, `-j 3` (before) | 5,216 s | | | near 4 for the last 48 min |
| scheduled, by declarations only | 3,463 s | 21.0 core-h | 2,602 s (`fmt`, the longest job) | up to 141 |
| scheduled, by history, workers by size | 3,231 s | 20.0 core-h | 2,253 s (the CPU) | near 72 |

The second run's longest jobs were halved (`fmt` 2,602 s to 1,212 s, `embed`
2,537 s to 1,187 s), and the run is now bound by the CPU, 20 core-hours,
rather than by one job. It still finished 978 s over its floor, with the load
near 72 where the load check was meant to hold it near 32: the jobs with
many workers start and then grow, and `scaling`'s work is outside every
count. What is left is on the register (`docs/open-items.md`, Dnene24).

### Gates on another machine (Dnene28, 2026-11-09)

`./harness/gates.py --remote HOST` (or `GENG_GATES_REMOTE=HOST`, comma
separated for more than one; `--local` for none) runs jobs on another
machine too, by ssh, with no shared filesystem:

- **A mirror.** A `sync:HOST` job `rsync`s this checkout to
  `~/geng-gates/<this machine>` there, as it is, uncommitted edits and built
  compilers included: leaving out the vendored checkouts' git history, the
  compilers' caches (`.gren`, `dist-newstyle`), the gates' work and this
  machine's devbox. The mirror has a devbox of its own, installed there
  from this checkout's `devbox.json` when `devbox.lock` differs from the one
  it was installed from (`.devbox/synced.lock`), so that a package added
  here (`llvm`, for `llvm-profdata`, Dnene31) is there before a job needs
  it, and the binaries built here find their libraries there (Dnene33). It
  was a link to the remote checkout's own `.devbox` until that checkout,
  another person's, did not have the package. The first sync sent
  1.3 GB in 28 s; later ones, the changes, in seconds.
- **A path as long as this one.** The mirror is named so that its path is
  exactly as long as this checkout's (`/home/gram/geng-gates/ne` beside
  `/home/gram/prj/geng-lang`): `resolve`'s expectation holds a path the
  compiler wrapped at 80 columns before the harness wrote `{WORK}` over it,
  and it wrapped elsewhere in a longer mirror. `resolve` now compares such
  a header as one line ("Where packages come from"), so the length no
  longer matters to it; the name is kept.
- **Its own dependency cache.** Remote jobs run with `GENG_HOME` in the
  mirror's own directory, never the remote machine's `~/.cache/geng`, which
  another checkout there uses.
- **Which jobs.** Every gate, and each part of `run` and `optimize`, may run
  there but `suites` and `scaling`, which measure time and instructions,
  the machine's own; `wire`, which writes its reports into the repository;
  and `browser`, whose browsers are installed here (`LOCAL_ONLY`). A job
  goes there when it does not fit here and fits there, by its cores, its
  memory and the remote machine's own load, read by ssh every 5 s, so that
  another user of the machine is counted; and only when, at the host's
  `slow` factor, it would not become the longest chain left. While `suites`
  runs alone here, jobs start there.
- **The same job.** The command runs under `jobwrap.py` in a systemd scope
  there, its paths moved to the mirror's; its output streams back into its
  log here, and its costs file is read back when it ends. `history.json`
  notes where each run was.

Measured with gmktec7 (16 cores, a Ryzen 7 8845HS, 59 GB) beside this
machine (32 cores, a Ryzen 9 9950X), the nineteen with nothing changed
between runs:

| run | wall | CPU here |
|---|---:|---:|
| here alone | 3,585 s | 19.9 core-h |
| with gmktec7, first (no `slow` factor, `fmt` failing in 1 s on the mirror's missing `.git`) | 2,208 s | 13.2 core-h |
| with gmktec7, `slow` 1.3 | 2,866 s | 17.2 core-h |

The first run sent `fmt-fuzz` there in its first seconds, where it took
1,524 s (1,089 s here) and was the longest job; at 1.3 the second kept every
long job here, gmktec7 ran three jobs from second 170 to 1,230, and `fmt`
took 1,933 s here, crowded, where alone it takes about 670. Measured that
second run, the jobs that ran on both machines took 0.85 to 1.1 times as
long there, so `slow` is now 1.1.

At 1.1, the nineteen with the three primitives of `m3-bytes-access.md`
§BA21 (a change to `core`, so every gate rebuilt its cases): 2,306 s,
12.5 core-hours here, `cache`, `fmt-fuzz`, `native`, `beam` and parts of
`run` and `optimize` there; the longest job, `fmt-fuzz` there, 1,335 s.

### Dnene33 · The mirror has its own devbox

A remote machine's checkout belongs to whoever works there, and its
`devbox.json` need not be this one's: gmktec7's had no `llvm` when
`native.py` came to need `llvm-profdata` (Dnene31), and installing it there
would have changed another checkout. The mirror installs its own from this
checkout's lock, once a lock.

**Dnene28 · The gates may run jobs on another machine, by ssh, in a mirror
of this checkout.** Gilbert's, 2026-11-09: gmktec7, 16 slower cores on the
same network, with ssh and devbox but no shared filesystem.


A target is a (compiler, backend, runtime) triple, not just a backend.

| Target | What it is |
|---|---|
| `stock-gren` | The published `gren` 0.6.6 from devbox → JS → node. The pre-fork baseline. |
| `geng-hs` | `compiler/app` → JS → node, as it ships. The name is from when the compiler was in Haskell (`docs/m4-self-host.md` §SH94), and the cases and recordings keep it. One backend: `internal/js-backend` reads `Geng.Core.Link`'s output and writes JavaScript. Since D169 (`docs/m1b-classes.md` §G47.7) that includes all three Core→Core passes — specialization, decision trees, self tail calls — which are the compiler's default. It is the target where a join point compiles to a labelled block and a `break` rather than to a closure and a call. |
| `geng-hs-nopasses` | The same with `GENG_CORE_PASSES=none`: witnesses passed at run time, pattern matches as nested tests, tail calls as calls. `docs/core.md` C4 says the passes are optional and their output is still Core, so this and `geng-hs` answering identically is what makes that true rather than stated. It was `geng-hs-passes`, the passes turned *on*, until the default flipped on 2026-09-13. |
| `geng-hs-spec` | The same with `GENG_CORE_PASSES=specialize` and nothing else: a constrained definition is compiled once per witness it is handed and the witness is gone from the emitted program (`docs/m1b-classes.md` §G27). It has a target of its own rather than riding on `geng-hs` because it is the one pass that is not a function of a single module — it reads every module's Core and writes new bindings into the module that declared the generic one — so a failure here is the specializer's and a failure only in `geng-hs` is the three of them interacting. It also sets `GENG_SPECIALIZE_STRICT=1`, which refuses to emit a linked program still carrying a witness node (D127): the corpus running green is the standing form of "the pass is complete on every program we have". |
| `geng-hs-mono` | `geng-hs` with native's pass list (`NATIVE_PASSES`: `specialize`, `mono`, then the rest) and `GENG_MONO_STRICT=1`. `Core.Pass.Mono` copies every polymorphic definition a program reaches once per shape of its variables and leaves no type variable behind (D491–D493, D498, `docs/m3-native.md` §NA19). It is native's pass and there is no native backend yet, but JavaScript runs what it makes, so the copies, their names and every rewritten reference are held to what the program answered before the pass, and the strict flag refuses a linked program in which a reachable binding still has a type variable. What it cannot see is a wrong shape, since JavaScript erases types; `core-golden.py`'s `mono/` and `accept/mono-shapes` hold that. |
| `geng-hs-wire` | The same again with `GENG_WIRE=1`: every module is encoded to the C10 wire format, decoded back, and the backend is handed what came out. D90 is why it exists — a codec that nothing calls is a codec whose bugs are found at M2 — and it fails the way the corpus fails, on a program computing a different answer rather than on an assertion. `wire.py` is the other half. |
| `geng-hs-sim` | `geng-hs` with `--simulate` (`docs/m4-simulation.md` §SM12, §SM13, Dgmk63): each extern that returns a `Task` is its package's simulation from `src/Ext/Sim/`, on the engine's virtual clock, at seed 1. A case that reaches only simulated effects must print what it prints on `geng-hs`, so every such case checks `core`'s simulations against the real externs. A case that reaches an extern with no simulation is refused at build time, EXTERN HAS NO SIMULATION, and is a skip naming the files it lacks, not a failure. `harness/simulation/check.sh` makes the checks a corpus case cannot: seeds, lateness, a program's own simulation, a simulation missing a function, the beam target refused, faults (§SM21), stand-ins that talk, a host's files, and `geng make` with a recorded backend (§SM23). |
| `geng-hs-node20` | `geng-hs`'s programs run under Node.js 20.12.2, the oldest the release notes promise that devbox offers (`docs/m4-test-gaps.md` §TG6.9, Dgmk137). Its node is `harness/node20`'s own devbox project, so it is on no other target's PATH, and `GENG_HARNESS_NODE20` names another to run in its place. Every other JavaScript target runs the devbox's one Node.js, so a program needing something newer than the floor passes there. A reject case is skipped, since it compiles as it does on `geng-hs`. |
| `geng-hs-bodies` | `geng-hs` with `GENG_EXTERN_BODIES=1`: every extern that has a Geng body (D222) is compiled as its body, even where JavaScript has an implementation. On every other target the implementation wins, so this is the only place a body runs until a backend without a `js` row exists, and D225 makes it a target over the whole corpus so that an implementation and its body are held to the same answers. `accept/ffi-extern-body`'s `path` row is the one recorded difference, and it is there to show the setting is on. |
| `geng-hs-staged` | `geng-hs` built as four processes over Core files, one of them Geng, which is `docs/m2-seam.md` §DS3's seam cut (§DS5 items 5 and 6). `Core.Stage`'s two switches make one `geng make` three — the front end writes its Core to a directory, the passes read a directory and write theirs, and the backend reads that one — and `harness/core-pass` is the fourth, between the first two: a Geng program that reads the front end's Core into `Geng.Core`, writes it back with D92–D94's tables and D95's deltas rebuilt from the content (D381), and fails if the bytes are not the ones it read. A directory is a `.corepb` per module beside a `program.corepb` holding D378's roots, target, mode and runtime. `geng-hs-wire` puts Core through the bytes inside one process; this puts it through files between four, one of which is not the compiler. **Reject cases are compiled in one process here**: most refusals come before a program exists, so there would be no directory for a second process to read, and a build that failed for that reason is indistinguishable from one that refused the case. A failure names the stage that ended the build, `geng pass` among them. |
| `geng-beam` | The fork's front end and passes, and then a **Geng** backend that writes Erlang: **one process, `geng make Main`**, which is the command a person runs. Inside it the binary is run with `GENG_STAGE_WRITE=passed:`, the stage directory is linked and emitted in that same process — the backend being a Geng package the front end imports (D382, `m2-beam.md` §BM23) — the runtime the compiler carries is written out beside the emitted modules, `erlc` compiles those and each package's `src/Ext/*.erl`, and `geng_escript.erl` writes the escript (§BM24). `erlc` and `escript` come off `PATH`, which `Target.env` puts the devbox profile on; `--erlc=` and `--escript=` point a build at another toolchain (D390). What runs the program is **the escript**, by its shebang and with nothing on the code path: D384's build writes both a directory of `.beam` files and a self-contained escript beside it, and the escript carries the runtime (`m2-beam.md` §BM22). `geng_main:main/1` is what an escript enters and `main/0` is what `erl -s` enters; either way it halts with what `geng_rt:run_main` answered. It is the first target whose runtime is not JavaScript, and the first whose backend is not in the Haskell binary at all (D382): the compiler builds for `target = "beam"`, has no backend for it, and says so only where a backend is needed, so a build that stops at a stage is one the compiler's own front end finishes. **A case the backend has no Erlang for yet is a skip, and the skip says what is missing** — `harness/run.py`'s `Target.unbuilt` — so the corpus measures how far the backend has got rather than being kept to a list. |
| `geng-c` | The fork built for **`target = "native"`**, as a `native` application running on `os`, as far as a native pipeline exists: the front end, D320's gate, native's passes with `GENG_MONO_STRICT=1`, the passed stage written (`GENG_STAGE_WRITE=passed:`), and then **that stage read back in Geng** by `harness/core-pass`, byte for byte, since `Geng.Core.Wire` is what `internal/c-backend` will read it with (`docs/m3-native.md` §NA20). There is no C backend yet, so a case that builds is **skipped, and the skip says it built** (`Target.unrun`). `GENG_STAGE_WRITE` is in every build's environment, a reject case's too, so a build nothing refuses exits 0 rather than on `NO BACKEND FOR THE TARGET`. A case refused at the gate is a skip naming the externs with no `c` row (`Target.unbuilt`): three today, the ones §NA4 said need rows of their own or a package's. Its features are `geng-beam`'s. |
| `geng-c-gc` | `geng-c` with the runtime built with `-DGENG_GC_STRESS=1000`: Boehm collects before every thousandth allocation, so an object held only by a pointer Boehm does not recognise is freed and its memory reused, and the output shows it. It holds D521's premise, that with interior pointers off nothing in the heap keeps an object only through a pointer more than 4 KB into it (`docs/m3-native.md` §NA36). It also allocates each object by its header word (D559, `docs/m3-memory.md` §MM11), Boehm's typed allocation with the header's map as the descriptor, so the collector scans only the words the header says are pointers: a header that leaves one out has what it points at freed (`accept/gc-wide-layouts` for the widest structs). `accept/json-deep` is skipped by name (`Target.skipped`): its live heap makes the collections quadratic, and it does not finish. |
| `geng-c-windows` | `geng-c` built for **Windows** and run under **Wine** (`docs/m4-windows.md` §WN15, D1080): `geng make --output=app.exe --platform=windows` with `pkgsCross.ucrt64`'s clang from `scripts/windows-toolchain.sh` (D1073), then `wine ./app.exe` in a prefix of the target's own (`.harness-work/geng-c-windows/prefix`, made by `wineboot` before the workers start), with Wine's debugger off. UBSan's runtime is not in that toolchain (§WN8), so the C is compiled with UBSan in **trap mode**: undefined behaviour is an illegal instruction, status 29 and no message. Its features are `geng-c`'s with `windows` for `posix`, and a case reaching an `os` row with no Windows C yet is skipped, naming the rows (`Target.unbuilt`, §WN16). Its `pkg-config` is nixpkgs' wrapper for the Windows target, answering from the toolchain's Windows zlib alone. `TZ` is taken out of its environment, since Windows names a zone only from it (`accept/core-time`'s record). `accept/process-work` is skipped by name (`Target.skipped`): Wine's process times move in 10 ms steps, and the case's loop is shorter than one. Every `os` row has its Windows C since step 4d (§WN18), so `unbuilt` skips nothing now; it stays for a row added later. Unavailable, and skipped by the `run` gate, until the toolchain is built. |

The `geng-hs*` targets need `devbox run build` in that checkout first;
`--list-targets` says so when it is missing. `scripts/vendor.sh` sets the
checkouts up.

The native and WASM targets join the table as they are written. Each one
needs its own runner — the wrapper that turns a case's `results`, or drives its
`run`, into bytes on stdout — which is why the corpus source contains no
runtime code at all.

**A `geng-*` target compiles against the fork's `core`**, the checkout in
`std/core`, and `stock-gren` against the published 7.4.2
(`docs/m1b-bracket.md` §E4, D104). That is what `Target.core()` and
`Target.shell()` are for, and every gate here builds its project shell from the
target's rather than from `PROJECT_SHELL` directly.

### Dgmk143 · Three tiers: a commit, the nightly machine, a release (2026-12-29)

**Why.** The gates' history on gmktec7 (`history.json`, each job's last good
run) adds up to about 37 core-hours without `fmt-fuzz`: on its 16 cores no
schedule finishes under 2 h 20 min, and runs took two to three hours. Most of
it is the same corpus again and again: four C targets at about 2 core-hours
each (`geng-c`, `-gc`, `-gcc`, `-windows`), `optimize:geng-c` 1.8, `embed`
2.6, `fmt` 2.4, `cache` 2.1, `core-golden` 1.7, and the thirteen `geng-hs`
variants 5 to 6 together. `rehearse` was 72 minutes of wall time: it runs
`resolve`, `docs`, `simulation` and `cache` again at two versions. The
scheduler was already at its floor, so the only lever left was what runs.

**The tiers.**

| tier | what | where, when |
|---|---|---|
| commit | `./harness/gates.py --changed`: the gates, targets and cases the change's paths can move | the machine the work is on, before each commit |
| nightly | `./harness/gates.py`: every gate but the release set | `scripts/nightly/` on beelink1, on each new `main` |
| release | `./harness/gates.py --release`: and `gen`, `semver-oracle`, `suites-optimize` | before a release (Dgmk139) |

**The commit tier** is `harness/tiers.py`'s table, read path by path, the
first rule a path matches:

- A **family** is a backend and what holds only it: `js` (`geng-hs`,
  `browser`, `geng-hs-node20`), `beam` (`geng-beam`, `beam`), `c`
  (`geng-c`, `native`, `embed`, `geng-c-windows`), each with its main target
  under `run` and `optimize`, and `jvm`, whose gate runs `geng-jvm`'s accept
  cases itself (`m6-jvm.md` §JV22). A change inside one backend (its code, its
  runtime, a package's `.js`, `.erl`, `.c` or `.java` externs, a package for one
  platform) runs that family and no other.
- A change to **code every backend reads** (the front end, Core and its
  passes, a package's Geng source, `run.py`, anything no rule names) runs
  `common`: every family's main target, with and without `--optimize`, with
  `core-golden` and `outputs`. Every platform, not every variant: the C GC
  stress, gcc, the thirteen `geng-hs` variants are named by the paths they
  exist for (a Core pass runs the pass targets, the C runtime `geng-c-gc` and
  `-gcc`, the wire format `geng-hs-wire` and `-staged`), and the nightly run
  has all of them.
- **A corpus case** runs only itself: `run.py`, `core-golden.py`,
  `outputs.py` and `fmt.py` take `-f` more than once, so a change to two
  cases is one job per gate, narrowed to them. A narrowed job writes no
  history (`Job.narrowed`), so the whole job is still scheduled by whole runs.
- A gate's own script or data is that gate; the runner itself
  (`gates.py`, `jobsched.py`, `tiers.py`) runs `harness/test_tiers.py`.
  Documents run nothing, `devbox.json` and its lock run the nightly set, and
  the parser runs `fmt` and `fmt-fuzz`.
- **The compiler is one of the programs** since the one in Haskell went
  (`m4-self-host.md` §SH94): its sources (`compiler/`, `internal/front`,
  `solve`, `passes`, `core-wire`) and `std/core` are common code that runs
  `suites`, `reports` and `stage0` too, and so does the C backend, with its
  runtime, for `stage0`: it is what the compiler is built by. The JavaScript
  backend is `internal/js-backend`, whose family has the `js` gate.
  `test_tiers.py` fails when a rule names a path no file has, which the
  merge that brought this in would otherwise have left to the common rule.

`--changed` prints each job it chose and why, and the paths no gate reads,
before it schedules: a wrong guess shows in the log. It compares the working
tree, untracked files too, with `HEAD`; `--changed HEAD~1` asks what the last
commit needed. A fifth backend is a row in `FAMILIES` and its paths in
`RULES`: `test_tiers.py` fails if the table names a gate or target that does
not exist, and checks each kind of change above, so a family added
without its target fails there rather than running nothing.

**Measured**, on gmktec7 with nothing else running, for this decision's own
change: it touches `run.py` and the scripts of `core-golden`, `fmt` and
`outputs`, so it is the common set and those three whole, nearly the heaviest
a commit can be. 12 jobs, 12.1 core-hours, 3,306 s, every gate passing; the
whole set is about 37 core-hours. `fmt` was the longest job (3,306 s), and
`run`'s three targets were done at 2,913 s. A change to one backend, one case
or a document is a fraction of that. One case through `fmt` and `outputs`
narrowed (`-f accept/annotated-literals/`, `-f annotated-literals`) formats
one source and reads one source map.

**Jobs that fail under load run alone.** `suites` and `suites-optimize`
already did. `scaling` (3 of its last 5 runs failed), `simulation` (2 of 5)
and `accept/os-terminal-windows` under Wine (4 of 5, §TU38's timeout) join
them: `QUIET` for the gates, and `QUIET_CASES` for a case, which its
target's job leaves out (`run.py -x`) and a `run:<target>:quiet` job of one
worker runs alone, its log in the gate's.

**What a checkpoint is now.** A commit needs its commit tier to pass. A
nightly failure is the next session's first work: the commit range since the
last green run is small, and `status.sh` names it. The cost is a `main` that
can be red for up to a day without anyone knowing, which one person and no
users can carry; `last-green` (below) marks the commit a release or a branch
should start from.

### Dgmk143 · The nightly machine

beelink1 runs the nightly tier, since gmktec7 and nene are busy day and night
with the work itself. It is a Ryzen 7 5700U (16 threads), 28.9 GB, Windows 11,
and the gates run in its WSL (Ubuntu 22.04), given 24 GB by `.wslconfig`
where WSL's default was half the memory: `core-golden` and `fmt` peak near
8 GB each. A whole run there on 2026-12-26 took 31,724 s and 64.4 core-hours
(gmktec7's 37 is about 1.7 times faster); five of its six failures were the
setup (no `explore` checkout, no Go, no Playwright, and `scaling` skipped for
`suites`), which `setup.sh` now does.

- **`scripts/nightly/setup.sh`**, run there once: clones this repository from
  gmktec7 by ssh, with gmktec7 and nene as remotes, not from GitHub, so what is
  tested is what was committed, pushed or not. It copies `vendor/` and Go
  from gmktec7, downloads the pinned stage 0 from its GitHub release
  (`scripts/stage0.sh fetch`, into `~/opt`, which `GENG_STAGE0` names), installs the devbox, builds the compiler, the Windows cross
  toolchain and Playwright's browsers.
- **`scripts/nightly/inputs.sh`**, which `setup.sh` and every pass run: the
  submodules, two suites' npm packages, toml-test's runner, and puritty moved
  forward when nothing in it is changed, from its origin and then from gmktec7
  and nene. It says when there is no gcc.
- **`scripts/nightly/loop.sh`**, started at logon by a scheduled task,
  runs `nightly.py` again and again, from a copy outside the checkout.
- **`scripts/nightly/nightly.py`**, one pass: fetch both `main`s; pick a
  head not tested yet (a head another one contains is not tested on its
  own); check it out, copy `vendor/` from that head's machine, download
  stage 0 if its pin is not installed yet, build, run `gates.py --local` with the devbox's Python (the machine's own
  is 3.10, which has no `tomllib`: on 2026-12-29 fifteen gates failed so); keep the logs in `~/nightly/runs/<when>-<commit>/`
  with `summary.json`; tag a green commit `last-green`; and mail the result
  and each failed gate's last lines. A pass with nothing new waits half an
  hour.
- **`scripts/nightly/status.sh`**, from gmktec7 or nene: the last runs, and
  whether one is going.

The mail goes by Postmark's API (an HTTPS post with a server token, from a
Postmark server kept for this alone), with its sender, reader and token file
in `~/.config/geng-nightly/mail.ini` on that machine, never in the
repository. `nightly.py --mail-test` sends one.

## Case layout

```
corpus/accept/<name>/
    case.json          metadata (see below)
    src/Case.geng      module Case exposing (results), or (run) — see `shape`
    expected.txt       the specified output, authored by hand
    divergence.txt     optional: what named targets do instead, and why

corpus/reject/<name>/
    case.json
    src/Main.geng      must fail to compile
    expected.txt       the compiler's error, for the compilers named in case.json

corpus/interop/<name>/ `beam.py`'s, not `run.py`'s (m2-interop.md §EI13)
    case.json          `modules`: what `geng make` is given
    src/*.geng         a library, with or without a `main` beside it
    driver.erl         module `driver`, whose `main/0` calls the build
    expected.txt       what the driver prints
    main.txt           optional: the build has a `main`, and its escript prints this
    src/Ext/*.erl      optional: the `erlang` externs its modules declare
```

`case.json`'s `dialyzer` lists the warnings `dialyzer` may give about the build,
without their positions (§EI14); absent means none. A case with a `main.txt` is
a program: `args`, `env` and `status` are what it is started with and must exit
with, and it is run as the escript and as `erl -s geng_main main -extra …`,
which must agree (§EI15). `driver.erl` is optional for one.

There is no manifest in a case. The harness generates the project shell, so
the corpus's package pins live in one place and a version bump is one edit
rather than one edit per case. `Target.manifest()` writes it: `gren.json` from
`PROJECT_SHELL` for `stock-gren`, and a `geng.toml` for a fork target, whose
dependencies are the tree's own packages as `[sources]` path entries, each from
its checkout's version, and which lists no `core` (`m1b-manifest.md` §MF8).

### `accept` cases

The case exposes a pure value and nothing else:

```gren
module Case exposing (results)

results : Array { name : String, value : String }
```

The harness supplies the runner, which prints `<name> = <value>` per row. Two
consequences worth stating: the corpus never depends on a platform package or
an effect system, and one case can carry a whole table of rows with a per-row
diff when it fails.

A case whose subject is an **effect** declares `"shape": "task"` instead, and
exposes a task rather than a value:

```gren
module Case exposing (run)

run : (String -> Task Never {}) -> Task Never {}
```

Its observable output is the lines it writes, in the order it writes them, and
the writer is handed in by the runner because `Console.write` does not exist in
`core` yet (`docs/m1b-bracket.md` §E5, D105). The rule the pure shape follows
holds here too: the case source imports no platform package, and the runner —
already per-runtime — is where the runtime's stdout goes. Such a case must
write from **one** process; two writing to one stream in the same tick lose
output, which is `docs/upstream/core-concurrent-stream-writes-are-lost.md`.

`expected.txt` is that output, **authored from the specification** — from
`docs/arithmetic.md` and its siblings — and never captured from a run (D68).
Stock Gren is a valid oracle only until M1b, where D2, D8 and the class
signatures deliberately diverge; after that, cross-backend agreement is all the
harness proves, and four backends agreeing on a wrong answer is a passing test.

### `reject` cases

The case must fail to compile. That much is the specification and every target
is held to it.

The error *wording* is not: Geng's `Reporting/` will not phrase these the way
stock Gren does. So `expected.txt` is compared only against the targets named in
`case.json`'s `error-recorded-for`, and every other target is asked only to
reject. This is the one expectation in the corpus that is a recording rather
than an authored answer — inventing exact error text by hand would test nothing.

### `case.json`

| Key | Meaning |
|---|---|
| `title` | One line, for a human reading the listing. |
| `backs` | The decision or table row this case is evidence for (`A3`, `D9`, …). |
| `spec` | Where that decision is written down. |
| `requires` | Language features the case needs; see below. |
| `shape` | accept only: `pure` (default) — a `results` value — or `task`, an effect that writes lines, or `main`, a case whose subject is `main` and which declares its own in `root-module` (D72, `m1b-source.md` §SO12), or `init`, a `task` that needs a `node` permission first (`Case.run : (String -> Task Never {}) -> Permission -> Task Never {}`), which the runner mints, since the runner is the application and minting is the application's (D258). |
| `permission` | `init` only: the module whose `initialize` mints the case's permission, as `FileSystem`. A fork runner calls it in its task `main`; stock's calls it in an `Init.Task`. |
| `packages` | packages the case holds beside its source, by identifier, each a directory relative to the case: `{"example.com/geng-corpus/sneaky": "packages/sneaky"}`. Such a case gets a project of its own with them as path sources, since what it is about is a dependency. `reject/capability-in-a-dependency` is the first. |
| `dependencies` | entries added verbatim to the case's own project's direct dependencies, for a case whose subject is the manifest itself: `{"core": "7.4.2"}`. The case gets a project of its own, as `packages` does. `reject/core-in-dependencies` is the first. |
| `application` | keys set in the case project's `[application]` table on a fork target, verbatim: `{"target": "beam"}`. The case gets a project of its own, as `packages` does. `reject/application-target-mismatch` is the first (`docs/m1b-manifest.md` §MF9). |
| `root-module` | Default `Case` for accept, `Main` for reject. |
| `core-types` | accept only: `true` when the case's subject is the types Core records, so `core-golden.py` pins its own modules' Core with every node's and binder's type (`GENG_DUMP_TYPES`), which the default dump leaves out and JavaScript and the BEAM erase. `accept/record-nothing-fields` is the first (D494, `docs/m3-native.md` §NA18). |
| `stderr-first-line` | accept only: the program's specified outcome is a crash with this first line of stderr, after the output `expected.txt` holds, and with the exit code `exit` gives (default `0`; a `geng-*` target exits `1` from any crash since D257, and stock exits `0` from one it catches, compiler#385). `accept/ffi-arity-mismatch` is the first, since F1 checks a `js` extern's arity when the program loads. A crash pinned here is on a path the program reads: one in a binding nothing reads, an unused argument's among them, happens or not by the target's passes (`core.md` C2, D884; review-2026-11-21 P6), so no case pins it, and a case that met one would record its outcome per pass set. |
| `exit` | accept only: with `stderr-first-line`, the crash's status (above); without it, the status a program that completes ends with, default `0`. `accept/os-exit-status` is the first to give one without a crash (`m3-native.md` §NA27). |
| `args`, `env` | accept only: the arguments the built program is run with, and variables added to its environment. A byte that is not UTF-8 is written as a lone surrogate, `"\udcff"` for `FF`, which Python's file-system encoding turns back into the byte. `accept/os-env` is the first (`m3-os.md` §OS18). |
| `build-env` | variables added to the environment of the build, accept or reject: what a package's `[native]` `${NAME}` reads (`ffi.md` §F9.6, Dgmk74). `accept/c-native-variables` is the first. |
| `open-files` | accept only: the most descriptors the built program may hold at once, as `ulimit -n` sets it, so a leak fails in a few thousand opens. `accept/os-no-file-leak` is the first (`m3-os.md` §OS19). |
| `error-recorded-for` | reject only: targets whose error text `expected.txt` records. A case's sources are `.geng` and a workspace renames them for a target that reads `.gren`, so a source path in a report is compared as `.geng` (`docs/m1b-manifest.md` §MF10, D324). |
| `debug` | accept only: `true` when the case calls `Debug.todo` on purpose, as the one crash every backend has. `--optimize` refuses any `Debug` use, on every target since D346, so `run.py --optimize` skips such a case with that reason. |
| `parses` | reject only: `false` when the case is refused by the **parser**, so `fmt.py` expects its source not to parse. |
| `runs-where-recorded` | reject only: `true` when the case's subject is its wording alone, so it runs only on the targets in `error-recorded-for` and is not listed on the others. A syntax error is the front's, and the front is the same on every `geng-*` target, so the `syntax-*` cases run on `geng-hs` alone (`docs/m4-self-host.md` §SH38, Dnene204). |
| `syntax-error` | reject only: the parse error the front end raises for the case, as Haskell's `show` writes it with its rows and columns, which a build under `GENG_DUMP_SYNTAX=<file>` appends to the file. On a target in `error-recorded-for`, `run.py` compares it after the text, so a case says which `Error/Syntax` constructor its message is, and the front's port is held to the constructor before its message (§SH38, Dnene201). |
| `canonicalize-errors` | reject only: each module canonicalize refuses, by name, to its errors' `OneOrMore` tree as Haskell's `show` writes it, which a build under `GENG_DUMP_CANONICAL=<dir>` writes as `<Module>.can-errors.txt`. On a target in `error-recorded-for`, `run.py` compares them after the text, as it does `syntax-error`, so the canonicalizer in Geng is held to the errors and the order they were found in before their messages (`m4-self-host.md` §SH40). |
| `generated-by` | the script that writes this case's `src/` and `expected.txt`, for a case generated from a specification file rather than written. `accept/graphemes` is the only one: `scripts/unicode-tables.py` reads the pinned `GraphemeBreakTest.txt` and writes both halves, so the case is the conformance suite rather than a reading of it (`docs/m1b-str.md` §T19.2). It is not a D68 exception — nothing is captured from a run — and `--check` on that script is what says the case still matches the file. |
| `erlc-warnings` | The warnings `erlc` is known to give on the case's BEAM build, each without its place. `geng-beam` fails a build that gives one not listed, and one listed that it no longer gives, so the list comes down with a fix (`m4-terminal.md` §TU20.3, `m3-sweep.md` §SW51). `accept/let-signature-beside-inferred` and `accept/case-of-known-constructor-field` have them. |

### `requires` and the feature vocabulary

Most of the specification does not exist yet. A case naming a feature the
target does not provide is reported `skip`, never `pass` — the corpus is
written against the specification, so it necessarily runs ahead of every
compiler in the table.

Each target declares the features it implements (`Target.features` in
`run.py`). Feature names are introduced as the cases that need them are
written, so that the vocabulary stays a record of real work rather than a plan.
*Three rows were missing from the table below until 2026-09-12 — `classes`,
`inspect` and `sized-numeric-types`, declared in `run.py` and described only
there. They are in it now; the drift is what the table exists to prevent.*
Since D104 the fork's `core` is the `geng-*` targets' `core`, so what that
`core` has is a feature of those targets — which is why `task-bracket` is
declared and `stock-gren` skips the two cases naming it.

The vocabulary so far:

| feature | what it means | cases | targets |
|---|---|---|---|
| `char-fromcode-maybe` | `Char.fromCode : Int -> Maybe Char` — C8's signature, so a surrogate or an out-of-range number can be refused | `accept/char-fromcode-invalid` | `geng-*` since 2026-09-12 (`m1b-str.md` §T12); the first feature here to go from "none yet" to a target |
| `task-bracket` | `Task.bracket` and `Task.finally` in `core`, releasing on success, failure and cancellation (D57), and a `Task.concurrent` that waits for what it cancelled (D107) | `accept/bracket-release-on-failure`, `accept/bracket-nested`, `accept/concurrent-cancel-waits` | `geng-*` |
| `terminal-restore` | the fork's `node` writes a program's restore bytes and puts stdin back at every ending, with `Terminal.setRestoreBytes` and `suspend` (Dgmk116, `m4-terminal.md` §TU15) | `accept/node-terminal` | `geng-*` on node |
| `task-race` | `Task.race` in `core` — the first task to settle, and a signature that has no empty case (D109, D110) | `accept/task-race` | `geng-*` |
| `task-parallel` | `Task.parallel` in `core` — `concurrent`'s contract with each child in a scheduler of its own on the BEAM (D373, D398) | `accept/task-parallel` | `geng-*` |
| `classes` | D124's `class Eq` and the `@derive` that fills it in — stock has neither the class nor a parser for the attribute | thirty, the class suite and everything built on it | `geng-*` |
| `inspect` | the `Inspect` module and its default import (§G43), which is a second thing again: a case may need classes without needing a class stock has no module for | eight: `accept/inspect-*` and `reject/debug-tostring-removed` | `geng-*` |
| `sized-numeric-types` | D2's `Int64`, `UInt32`, `UInt64` and `Float32` and the four modules beside them (`m1b-int.md` §I13), and since D348 D342's `Int8`, `UInt8`, `Int16` and `UInt16` too, which are the same fact about stock and are held by every target that holds D2's (`m1b-narrow-int.md` §NI6 question 4) — stock has no such types, so a case naming one does not compile there at all and a divergence record would have nothing to record | twenty-five, counted 2026-09-15: `accept/sized-integer-widths`, `accept/float-bits`, `accept/bytes-widths` and the rest of D2's, Ryu's and the `Bytes` cases | `geng-*` |
| `unicode-version` | the `Unicode` module, the version D161 pins, and the generated tables behind it — so a program can say which Unicode its `toUpper`, `trim` and `inspect` answer from (U2, U3) | `accept/unicode-version`, `accept/inspect-nonprintable`, `accept/identifier-letters-unicode-17` | `geng-*` since 2026-09-12 (`m1b-str.md` §T17.4, §T18; §T23 for the letters) |
| `graphemes` | D8's grapheme API — `String.graphemes`, `graphemeLength` and `foldlGraphemes`, over UAX #29's extended grapheme cluster boundaries at the pinned version (U2, `m1b-str.md` §T19). Stock's `String` has no such function, so the case does not compile there | `accept/graphemes` | `geng-*` since 2026-09-12 |
| `scalar-value-escapes` | a `\u{...}` escape in source names a Unicode scalar value, so a surrogate `D800`–`DFFF` is refused as a number past `10FFFF` is (C8; `m1b-str.md` §T24). Stock accepts it and emits half a surrogate pair | `reject/escape-surrogate` | `geng-*` since 2026-09-13 |
| `ascii-module-names` | D171: a module name, and an `import … as` alias, is ASCII letters and digits after a capital, refused at parse time by both parsers (`m1b-str.md` §T25). Stock's parser takes `_` in an alias | `reject/module-name-not-ascii` | `geng-*` since 2026-09-13 |
| `constrained-binding-monomorphic` | D157 (`classes.md` §0.3) — an unannotated value binding does not generalize a constrained variable, so a bare literal takes the width of its use site rather than being lowered as an `Int` | `accept/constrained-binding-monomorphic`, `reject/binding-used-at-two-widths` | every `geng-*` target (`m1b-classes.md` §G50) |
| `core-7-5-additions` | what `core` 7.5.0 added and the fork carries, `Result.sequence`, `String.firstIndexOfFrom` and `Char.replacementChar` (D637, `m3-sweep.md` §SW22); stock is held at 7.4.2, which has none of them | `accept/core-7-5-additions` | `geng-*` since 2026-10-08 |
| `keyword-unicode-boundary` | D641: `String.Parser.keyword` takes a letter or a number in any script, general category `L*` or `N*`, or `_`, as carrying a word on, from `core`'s pinned Unicode table (`m3-sweep.md` §SW25). Stock 7.4.2 asks `Char.isAlphaNum`, which is ASCII, and upstream's 7.5.0 asks `\p{L}` or `_`, which drops the digits | `accept/parser-keyword-boundary` | `geng-*` since 2026-10-09 |
| `polymorphic-recursion` | D649: a nested type, `Nest a = Leaf a \| Deeper (Nest (Array a))`, whose derived `Eq` calls itself at a larger type, which the type checker allows in an instance (`m3-sweep.md` §SW31). No specializer can copy every instance it asks for, so the site keeps its dictionary: it runs on JavaScript and the BEAM, natively as a copy per shape taking the witness as an argument since D763 (`m3-closeout.md` §CL12), and not on `geng-hs-spec`, which refuses a give-up | `accept/nested-type-eq`, `accept/nested-type-shapes`, `accept/nested-type-long` | `geng-*` but `geng-hs-spec`, since 2026-10-17 |
| `extern` | `@extern` and `@externPure`: the attribute, its rows and the checks every backend shares (D196, D320). *Until D347 this row said "compiled for JavaScript" and the cases needing a JavaScript implementation said nothing more; they say `extern-js` now* | the `ffi-*` cases, and the rejects about the attribute and about targets | `geng-*` since 2026-09-14 |
| `extern-js` | an extern implemented in **JavaScript**: the case ships `src/Ext/*.js` (F3, D198), or is about the `js` row's own rules, such as its module naming a file or what may cross it (D347, `warts.md` X22). A backend with another extern language declares its own and skips these | the six `ffi-*` cases; `main-exit-status`, `source-fan-in`, `task-cancel-stops`, `node-http-server` and `node-signals`, whose JavaScript is scaffolding for a portable subject; five `reject/extern-*` | `geng-hs*` since 2026-09-18; **not `geng-beam` or `geng-c`**, whose extern languages are `erlang` and `c` |
| `node` | the program runs under **node**: the `node` package, and node's and V8's own behaviour, such as a stack limit ending in `RangeError` (D347). D331 leaves resource limits to the platform, so a case pinning one is a platform case | the thirteen `node-*` cases, `main-crash-exit-status`, `reject/capability-in-a-dependency` | every JavaScript target, stock's included; **not `geng-beam` or `geng-c`** |
| `os` | the program is a **native executable**: the `os` package, whose rows are in C (`m3-native.md` §NA27, `m3-os.md`) | the `os-*` cases | `geng-c`, `geng-c-gc` and `geng-c-windows`, which skips a case reaching an `os` row with no Windows C yet, naming it (`m4-windows.md` §WN16) |
| `beam` | the program runs on the **BEAM** and imports the `beam` package's own modules, which only a `beam` project has: `Beam.Terminal` (Dgmk117, `m4-terminal.md` §TU17) | `beam-terminal` | `geng-beam` |
| `posix` | the case's spec is a POSIX platform's: `Os.Path`'s syntax, `/` alone, or an argument, a variable or a name that is any bytes (D1087) | `os-path`, `os-env`, `os-non-utf8-name`, `os-no-file-leak` (whose `open-files` limit Wine cannot run under), and the process cases, which start POSIX's programs: `os-process-run`, `os-process-spawn`, `os-process-reaped`, `os-stalled-beside-child`, `os-fifo`, `os-euc-kr`, `os-signal`, `os-directory-watch-gone` (Wine's watch never says `Gone`, §VA64), and the terminal cases, which run `sh`, `cat` and `stty`: `os-process-terminal`, `os-race-give-back`, `os-write-some`, `os-terminal` | `geng-c` and `geng-c-gc` |
| `windows` | the case's spec is Windows': `Os.Path` reads drives, UNC and verbatim prefixes and both separators, and an argument or a variable is UTF-16, so it holds no bytes that are not UTF-8 (D1087, D1076) | the twins of the `posix` cases, with Windows' programs (`cmd /c`, `sort`) where those have POSIX's: `os-path-windows`, `os-env-windows`, `os-names-windows`, `os-process-run-windows`, `os-process-spawn-windows`, `os-process-reaped-windows`, `os-stalled-beside-child-windows`, and those whose child is the case's own program started again with an argument (§WN18): `os-signal-windows`, `os-process-terminal-windows`, `os-race-give-back-windows`, `os-write-some-windows` | `geng-c-windows` |
| `stream` | the `Stream` module: the `stream` package on a fork target (P2), `core`'s on stock. Its externs are JavaScript only (D347) | `core-stream`, `inspect-core-types` and three `node-*` cases | every JavaScript target; **not `geng-beam` or `geng-c`** |
| `crypto` | the `Crypto` module: the `crypto` package on a fork target, `core`'s on stock; JavaScript only, as `stream` (D347) | `core-crypto`, `core-crypto-unreleased`, `inspect-core-types` | every JavaScript target; **not `geng-beam` or `geng-c`** |
| `filehandle-metadata` | `FileHandle.metadata : ReadableFileHandle a -> Task Error Metadata`, the fork's `node` annotation since the port to `@extern` (`m1b-extern.md` §H16.4). Stock's annotation says the task answers a file handle, so a program reading the metadata does not compile there | `accept/node-filehandle-metadata` | `geng-hs*` since 2026-09-14; **not `geng-beam` or `geng-c`**, which the `node` package does not serve |
| `crypto-unreleased` | `Crypto`'s Ed25519 and PBKDF2, which are on `gren-lang/core`'s `main` and in the fork's `core` but in no release, so stock's `core` 7.4.2 has neither module function (`m1b-extern.md` §H17). The expected output is RFC 8032's signature and node's `crypto.pbkdf2Sync` | `accept/core-crypto-unreleased` | `geng-hs*` since 2026-09-15; **not `geng-beam` or `geng-c`** |
| `source` | D71's pull-based mailbox, `core`'s `Source` over the `source_` primitives (`m1b-source.md` §SO11); stock has no such module | `accept/source-fan-in`, `accept/time-every`, `accept/node-filesystem-watch`, `accept/node-http-server`, `accept/node-signals`, `accept/main-stalled-exit-status` (`m1b-source.md` §SO15) | `geng-*` since 2026-09-16 |
| `task-main` | D72's `main : Task Never {}` (`m1b-source.md` §SO12). It also picks the runner templates: a target with it gets `RUNNERS`, a task `main` over `Console`, and one without gets `STOCK_RUNNERS`, `Node.defineSimpleProgram` over `Stream` | `accept/main-exit-status`, `accept/main-crash-exit-status`, `reject/main-error-type` | `geng-*` since 2026-09-16 |
| `console` | `core`'s `Console`, `write` and `writeErr` (D259, §SO13) | `accept/console-write` | `geng-*` since 2026-09-16 |
| `capabilities` | D258's `@capability`: only the application and the declaring package may refer to one (§SO14) | `reject/capability-in-a-dependency` | `geng-*` since 2026-09-16 |
| `commands-as-tasks` | the command managers' functions as tasks: `Random.generate` and `seedFromEntropy`, and `ChildProcess.spawn` answering a `Child` (`m1b-source.md` §SO16); stock's are `Cmd`s | `accept/random-generate`, `accept/node-childprocess-spawn` | `geng-*` since 2026-09-16 |
| `no-platform` | `Platform`, `Platform.Cmd` and `Platform.Sub` are gone, and with them effect managers, ports and every `main` but a task (`m1b-source.md` §SO19); stock has all of them | `reject/platform-worker` | `geng-*` since 2026-09-16 |
| `refinement-syntax` | D814: `(name : Type where predicate)`, a named and refined argument or result, read by both parsers and printed by the formatter, and checked by `geng make` on every target (D833, `m4-refine.md` §RF24). Stock's parser refuses the colon | `accept/refinements-checked`, `reject/refinement-not-proved`, `reject/refinement-float-literal`, `reject/refinement-operator-outside-grammar` | `geng-*` since 2026-10-20 |
| `port-not-reserved` | D279: `port` is an ordinary name — a value, an argument, a record field (`m1b-source.md` §SO20). Stock reserves it | `accept/port-is-a-name` | `geng-*` since 2026-09-16 |
| `toolchain-core` | K7, D297: `core` comes with the compiler, is found beside the front end or at `GENG_CORE`, and a manifest that lists it is refused for that (`m1b-manifest.md` §MF7). Stock's `core` is a published package every manifest lists | `reject/core-in-dependencies` | `geng-*` since 2026-09-17 |
| `protobuf-runtime` | `geng/protobuf`, the protobuf runtime in `std/protobuf`, is a dependency of the project shell. `run.py`'s `LOCAL_PACKAGES` puts every package in `packages/` into each `geng-*` target's shell, not per case, because a workspace is warmed once and reused. Stock's shell leaves it out, since the package is written against D2's types (`m1b-protobuf.md` §Q13) | `accept/protobuf-wire`, `accept/protobuf-messages`, `accept/protobuf-edges` | `geng-*` since 2026-09-13 |

`harness/core-golden.py` skips a case naming a feature **the fork** does not
have, for the same reason the run reports it as a skip: the case does not
compile, so there is no Core to pin. A feature the fork does have is no reason
to skip, and the `bracket` cases have goldens.

### `divergence.txt`

A target that answers a case differently, on purpose or not, is held to a
written record instead of being excused:

```
# targets: stock-gren, geng-hs
# why: <what the target does and why it is not the specified answer>
# resolved-by: M1b (A3)
# exit: 0
# stderr-first-line: Error: Cannot perform mod 0. Division by zero error.
<the output those targets produce>
```

- `targets` names who is excused. A target not listed is not excused — a new
  backend has to be added by hand, which is the point.
- `exit` and `stderr-first-line` are optional and let a case record a *crash*
  as the observable outcome. Only the first line of stderr is compared; a stack
  trace carries absolute paths. `exit` is one status, or `target=status` pairs
  for targets that crash the same way and end differently
  (`# exit: stock-gren=0, geng-hs-spec=1`).
- `hangs: yes` is the record for a target on which the program **does not
  finish**, which is a divergence nothing else here can see: there is no output
  to compare and no status to check. The program is given 15 s to prove it —
  not the case's timeout, because a hang would cost that on every run — and the
  body of the record is what it wrote before it stopped.
  `accept/main-stalled-exit-status` on `geng-beam` is the first and is D372:
  §E18.7's third ending needs a backend to know that nothing still running can
  answer, and a BEAM node with no runnable process is an ordinary idle node
  (`warts.md` X23).
- `stderr` is the record for a target whose output is the spec's but whose
  standard error is not the case's `stderr` (D640), its lines joined by ` | `.
  `accept/let-generalized-log` is the first: natively a generalized let-bound
  value is evaluated once per shape, so its `Debug.log` writes twice
  (`m3-closeout.md` §CL10).
- Matching neither the spec nor the record is a failure: something moved that
  nobody has looked at.
- Matching the spec while a record still names you is `STALE`, also a failure,
  and so is finishing where a `hangs` record says you do not. A divergence file
  that outlives its divergence quietly excuses the next one.

A divergence record is the M1b work list, written in a form that changes colour
the day the work lands.

## Where the work happens

`.harness-work/<target>/w<n>/` is a reused project shell per worker, so package
extraction happens once rather than once per case. It is git-ignored and safe to
delete. Each workspace is warmed with a trivial compile at startup so that no
case run ever sees the download chatter in the middle of the output it is
comparing. Before a reject case, the workspace's `.geng/` is removed. It
records the last case's local modules, and a report that suggests module
names, such as MODULE NOT FOUND, would offer them
(`docs/m4-self-host.md` §SH56).
