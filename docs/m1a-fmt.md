# `geng fmt` — the brief

Status: **all three taken, 2026-09-06; the subcommand exists, 2026-09-06.** This
was the brief that went before them, in the shape `m1a-js-on-core.md` §J6, §J7,
§J9, §J11, §J12 and §J14 took, and §F7 is what was asked. The answers:

| | |
|---|---|
| §F3 | `geng fmt` is a subcommand and is not compiler-enforced — `syntax.md` S4, clarified there rather than given a number, since D62 already implied both halves |
| §F5 | **D86**: the two parsers are an accepted duplication, and it is not time-boxed |
| §F6 | `harness/fmt.py` is a gate, with Core identity as its criterion |

§F8 is what the gate found on its first run, which is also a correction to §F2.
§F9 is the subcommand itself, and **D87**, the one decision building it forced.

Governing decisions: **D62** (`geng fmt` is canonical, zero-option and ships at
M1a, seeded from `gren-format`), **D61** (a migration tool must exist and be
trusted before the first keyword-adding major version), **D55** (the test D62
is the cleanest instance of). `syntax.md` S4 is the specification;
`DESIGN.md` §8 item 3 is the testing obligation.

---

## F1 · Three things that already exist, and were not in the plan

The plan says "seeded from the existing `gren-format`", which reads as *a
Haskell tool to be ported*. That is not what is on disk.

**`gren-format-lib` is a Gren package, not a tool.** `platform: common`,
depending on exactly `gren-lang/core` and `gren-lang/compiler-common`. 29
modules, 15,361 lines, 424 test files. It exposes `Formatter`,
`Formatter.Logical`, `Formatter.Render`, and — worth noting for §F6 —
`Compiler.Ast.Compare`, a position-independent AST equality used to check that a
format did not change the program.

**`gren-format` is a thin CLI on top of it.** 5 modules, 2,158 lines: argument
parsing, file walking, project outline, and `RemoveUnusedImports`. It is a Gren
*application* on the `node` platform.

**The compiler front-end already has the socket for a `format` subcommand, and
it is commented out.** In `vendor/gren-lang/compiler`:

| | |
|---|---|
| `src/Terminal/Format.gren` | 142 lines. Exists. Parses every source file with `Compiler.Parse.Module` and returns the list of paths — it formats nothing. |
| `src/Terminal/Parser.gren:207-220` | the `withCommand { word = "format", … }` block, **commented out** |
| `src/Main.gren:864` | `CliParser.Format ->` … `Terminal.Format.run`, wired and live |

So `gren format` is a stub upstream left switched off, and the front-end is
itself a Gren application already depending on `gren-lang/compiler-common`
3.0.0 — the same package `gren-format-lib` depends on.

This changes the size of the integration question. It is not a port. It is one
dependency line, one uncommented block, and replacing a parse-only `run`.

---

## F2 · What was measured, 2026-09-06

The built `gren-format` from `~/prj/gren-format-preview` was run over a scratch
copy of this repository's entire corpus and bench tree — 34 `.gren` files — and
the corpus was then compiled from the formatted sources.

**It parses everything.** 34 of 34 formatted with no error.

> **Corrected by §F8.** The sentence that stood here — "the Gren parser accepts
> every source file the Haskell parser accepts" — was drawn from a run over the
> corpus and the benches, and those are not all the Gren this repository has.
> The `harness/core-golden/probe/` tree is also Gren, it is where the awkward
> characters deliberately live, and the gate found a divergence there on its
> first run. The measurement was right and the generalisation was not.

**It is doing real work.** 18 of 34 files changed, from 1 line to 61.

**It changes no Core, byte for byte.** `./harness/core-golden.py` was run
against the formatted corpus: **19 of 19 items unchanged**, including all 15
accept cases and `deps.sha256`. Formatting moved 18 files and moved nothing the
frontend emits.

**It is idempotent on this corpus.** Formatting the formatted tree a second time
changed 0 of 34 files. (The tool guards this itself — `--show-first` exists to
*skip* the idempotency guard for debugging — so this is a second opinion rather
than the first.)

**Every accept case still behaves identically**, and one reject case does not:

```
20 case-runs: 1 FAIL, 9 diverges, 9 pass, 1 skip
```

The failure is `reject/polymorphic-recursion`, and it is not a formatter bug.
A reject case's `expected.txt` is the compiler's error text, which quotes source
lines by number:

```
-13|         Cons r -> 1 + depth r.rest
+18|             1 + depth r.rest
```

**A reject case's expectation is coupled to its source layout.** That is a fact
about the corpus, not about the formatter, and §F6 has to account for it.

### The number that matters most

| | lines |
|---|---|
| `compiler/src/Parse/*.hs` — what `geng make` compiles with | 3,546 |
| `compiler-common/src/Compiler/Parse/*.gren` — what the front-end and `geng fmt` parse with | 3,429 |

Two parsers for one language, within 3% of each other. Not a helper and a real
one: two.

---

## F3 · Integrated or standalone — **DECIDED: integrated** (`syntax.md` S4)

The question conflates two things, and D62's own last clause is what makes it
look self-contradictory. Separating them settles it:

- **Shipped in the binary.** Yes. S4 invokes gofmt's lesson, and that lesson is
  about *distribution*: a formatter that has to be installed separately is
  exactly how styles proliferate, which is the thing D55 says cannot be fixed
  afterwards. `geng fmt`, in the box, no install step.
- **Compiler-enforced.** No. That is what "a formatter bug must not be a
  compiler bug" means: `geng make` does not care whether the source is
  formatted. `go build` does not care whether you ran gofmt, and they ship in
  the same distribution. **Subcommand is not enforcement**, and D62 asks for the
  first and forbids the second.

`gren-format` should stay alive as its own tool for stock Gren regardless. The
two diverge the moment Geng's syntax does (§F5), and a standalone tool that
formats *Gren* is still useful to its users on that day.

### What integration costs, concretely

1. `gilramir/gren-format-lib` into `vendor/gren-lang/compiler/gren.json`.
2. Uncomment `Terminal/Parser.gren:207-220`.
3. `Terminal.Format.run` currently parses and discards. Replace with
   `Formatter` + write-back, lifting what it needs from `gren-format`'s
   `Format.gren`.
4. **`--check`, which does not exist yet.** S4 requires it ("a `--check` mode
   for CI") and the CLI has no such flag today.

### One conflict with D62 to resolve while doing it

The current CLI has `--remove-unused-imports`, a flag that changes *what the
formatter does to a program*. D62 says zero options. The debug flags (`--show`,
`--lpt`, `--pre-ast`, …) are inspection and are the same class as `gofmt -d`;
this one is not. It has to become always-on or never-on, and "always" is a
change to the program's imports that §F6's gate would be the right place to
watch.

---

## F4 · Vendoring — **DONE: an owner column in the pins file**

`scripts/vendor.sh` clones `https://github.com/gren-lang/$repo.git`, and
`vendor-pins.tsv` is `repo <TAB> fork point <TAB> backup remote`. Neither fits.

There is also a semantic difference worth not papering over. For `compiler` and
`compiler-common`, the pinned commit is **a fork point on gren-lang's `main`**
and `gilramir` is a *backup* of work that exists nowhere else. For
`gren-format` and `gren-format-lib`, `gilramir` **is** origin and there is no
upstream to fork from — so the same third column would mean the opposite thing
in the same file.

Smallest honest change, and the one made: the first PINS column may be
`owner/repo`, and a bare name still means `gren-lang`. Existing rows are
untouched and existing checkouts stay at `vendor/gren-lang/<repo>`; a row with an
owner clones to `vendor/<owner>/<repo>`. `scripts/vendor.sh` says which
relationship each is, because the pin does not mean the same thing in the two
cases: upstream's fork point, or a commit on a repo the user already owns and
can push `geng` to.

Both are vendored at the head of their own `main`:

```
gilramir/gren-format-lib   09eeb3b
gilramir/gren-format       2229bcc
```

One thing that will need deciding when `geng fmt` is built, and is recorded here
rather than discovered: the pinned `gren-format` depends on `gilramir/gren-format-lib`
**1.1.1 from the package registry**, not on the vendored checkout. A fork of the
lib — which Geng's syntax changes will require — has to reach the build as a
`local:` dependency or through a forked registry entry, and the vendored copy is
inert until it does.

***It was decided by `geng fmt` being built and it is worth spelling out, because
it is now a trap rather than a question*** (2026-09-11, found while formatting
`m1b-ryu.md` §Y12's generated table). The fork's front end takes the lib as a
`local:` path and is the formatter `harness/fmt.py` runs; the **standalone
`gren-format` binary in `vendor/gilramir/gren-format` is still built against the
registry's 1.1.1**, so it has none of the `geng` branch's fixes. Reaching for it
out of habit means reaching for a formatter that is missing, among other things,
D153: `gren-format` turns `7598665485932034000` into `7598665485932033000` and
the fork's `gren fmt` does not. **`node vendor/gren-lang/compiler/app fmt` is
the one to run.**

---

## F5 · Two parsers is a second accepted duplication — **DECIDED (D86)**

`core.md` C11 records one accepted duplication in the whole plan: specialization,
written in Haskell at M1b and in Geng at M2. It is deliberate and it is
*time-boxed* — the Haskell one dies.

This is a second one, and it is **not** time-boxed:

- `compiler/src/Parse/` (Haskell, 3,546 lines) is what `geng make` compiles with.
- `compiler-common/src/Compiler/Parse/` (Gren, 3,429 lines) is what the
  front-end and `geng fmt` parse with.

Geng changes its own syntax. `syntax.md` S6 forbids `import X exposing (..)`.
S5 adds `42i64`, `42u32`, `42u64`, `1.5f32` as literal syntax, and changes the
negative-literal range rule to fold a directly enclosing `Negate`. Every one of
those lands in **both** parsers, or `geng fmt` and `geng make` disagree about
what Geng is — and the way that failure presents is a formatter that silently
declines to parse valid Geng, or worse, one that parses it and prints something
else.

Three ways out, and only the third is free:

| | |
|---|---|
| **Delete the Gren parser** and have `geng fmt` call the Haskell one | The formatter needs comments and layout, which `Src` discards. It is also backwards: the front-end is Gren and calling into the backend to format is a process boundary for a pure function. |
| **Delete the Haskell parser** and have the compiler use the Gren one | This is M2's self-hosting, arriving early and for one reason. Not affordable at M1a. |
| **Keep both, and make their agreement a gate** | §F6. The duplication is real, permanent until M2, and cheap to *watch*. |

The third is proposed. What it buys is that the duplication stops being a thing
someone has to remember: a syntax change that lands in one parser and not the
other fails the harness on the next run.

Worth recording that the existing arrangement has already been paying for
itself in the other direction — `compiler-common`'s `geng` branch carries two
parser fixes (`15ea594`, `649bf46`) found through `gren-format`, which is the
`docs/open-items.md` line about known `compiler-common` bugs.

---

## F6 · `harness/fmt.py` — **DONE: the formatter's gate is Core identity**

`DESIGN.md` §8 item 3 already asks for this and calls it parser round-trip:
"`parse → print → parse` is stable. This is where your `gren-format` findings
become regression tests." S4 points at it again as D61's correctness argument.
D62 is the first thing that can build it.

The gate, over every corpus accept case and every bench:

1. **It parses.** `geng fmt` accepts every source the compiler accepts. This is
   the two-parser agreement of §F5, and it is the whole of the check for a
   `reject` case, whose expectation §F2 showed is coupled to layout.
2. **It is idempotent.** `fmt(fmt(x)) == fmt(x)`.
3. **It does not change the program.** Compile the formatted source and require
   `core-golden.py`'s bytes to be **unchanged**. Not "the program still prints
   the same thing" — the same Core, which is stronger and is already pinned.

Item 3 is the one worth arguing for. A behavioural check would pass a formatter
that reordered two independent bindings; the Core golden would not, and C6
already went to the trouble of specifying every order that could move. It also
costs almost nothing to build: `core-golden.py` already stages a case, compiles
it and compares, so `fmt.py` is that with a formatting step inserted and the
comparison pointed at the existing goldens.

§F2 was that gate, run once by hand before it existed. `harness/fmt.py` is it
written down — and it covers one tree §F2 did not, which is where §F8 comes
from.

What it does not cover, and should be said rather than discovered: the corpus is
34 files of deliberately odd source. `gren-format-lib`'s own tests are 424 files
and `gren-format-preview` has a `test-packages` tool that formats every published
Gren package. Those stay where they are — this gate is about *Geng's* two
parsers agreeing, not about the formatter being correct, which is the
formatter's own repository's job.

---

## F7 · What was asked, and answered

Three decisions, all taken 2026-09-06.

1. **`geng fmt` is a subcommand of the one binary, and is not compiler-enforced**
   (§F3). Recorded in `syntax.md` S4 rather than given a number: D62 already
   implied both halves, and what was missing was that they are *different* and
   neither implies the other. `gren-format` stays a separate tool for stock Gren.
2. **The two parsers are an accepted duplication until M2** (§F5) — **D86**,
   recorded beside C11 in `core.md` as the second one in the plan and the first
   that is not time-boxed.
3. **`harness/fmt.py` joins `run.py`, `core-golden.py` and `repl.py` as a
   gate** (§F6), with Core identity as its criterion.

Two pieces of work follow from D62 as already written and need no decision:
`--check` (S4 requires it, it does not exist), and resolving
`--remove-unused-imports` against "zero options" (§F3).

What is *not* done, and is the next step: `geng fmt` itself. The gate is
deliberately in place first — the same order the pipeline retirement used, where
the checks moved before the code did — so that the subcommand arrives against a
harness that already knows what "did not change the program" means.

---

## F8 · What the gate found on its first run

A two-parser divergence, immediately, in the one tree §F2 had not covered.

`harness/core-golden/probe/record-field-order/src/RecordFieldOrder.gren` does
not parse. Its record has two fields named U+FF41 FULLWIDTH LATIN SMALL LETTER A
and U+1D41A MATHEMATICAL BOLD SMALL A — a probe that exists because
`docs/m1a-determinism.md` §T4 needed a case where codepoint order and UTF-16
code-unit order disagree, which needs an astral character to disagree about.

Reduced, the rule is exactly the plane boundary:

| identifier | UTF-16 units | Haskell parser | Gren parser |
|---|---|---|---|
| `a` | 1 | accepts | accepts |
| `ａ` U+FF41 | 1 | accepts | accepts |
| `𝐚` U+1D41A | 2 | accepts | **rejects** |

It is not the formatter's bug and not `compiler-common`'s. It is
`gren-lang/core`, in `String.Parser.Advanced.isSubChar`, which every parser built
on `String.Parser` inherits:

```gren
if Bitwise.and (Char.toCode unit) 0xF800 == 0xD800 then
    when String.popFirst (String.sliceUnits offset (offset + 2) str) is
        Just { first = uniChar } ->
            if pred unit then          -- `unit`, not `uniChar`
```

It detects the surrogate, decodes the pair into `uniChar` — and then hands the
predicate the undecoded lead surrogate anyway. `uniChar` is bound and never used.
A lone lead surrogate is not `\p{Ll}` and not `Char.isAlphaNum`, so every
predicate fails on every astral character.

Verified rather than read, by asking `chompIf` which codepoint its predicate
sees:

```
predicate sees decoded codepoint 0x1D41A : no
predicate sees lead surrogate    0xD835  : YES
control, ASCII 'a' (0x61)                : YES
```

**Already filed as [`gren-lang/core#138`](https://github.com/gren-lang/core/issues/138)**
(2026-09-03, from the `gren-format` work), with the same function and the same
diagnosis — so no report was written, per the working rules. It is recorded in
`harness/fmt-known.txt`, which is the gate's equivalent of a `divergence.txt`: a
listed file is reported as `known` instead of failing, is passed through to the
Core comparison unformatted so it cannot become a false pass, and makes the run
fail as **STALE** the day it starts parsing.

The useful part is not the bug. It is that D86's duplication had already
diverged, in this repository, before anyone went looking — and that the first
run of the gate that D86 is affordable *because of* is what found it.

**Fixed at §F10**, 2026-09-07, on `core`'s `geng` branch. `fmt-known.txt` lists
nothing now, and the entry's removal was demanded by the gate rather than
remembered by anyone.

---

## F9 · The subcommand — **DONE, 2026-09-06**

`geng fmt` exists. §F3's estimate — "one dependency line, one uncommented block,
and replacing a parse-only `run`" — was right about the shape and wrong about
one thing: the uncommented block had to grow a `--check` and a way to name
files, and the `run` it replaced was 142 lines against 586.

### What landed, in the fork

| | |
|---|---|
| `gren.json` | `gilramir/gren-format-lib` as `local:../../gilramir/gren-format-lib` — the vendored checkout, not the registry's 1.1.1, which is §F4's open question answered below |
| `Terminal/Parser.gren` | the commented block, uncommented: the word is **`fmt`**, it takes zero or more paths, and `--check` is its only flag |
| `Terminal/Format.gren` | 142 lines that parsed and threw the result away become 586 that format, verify and write back |
| `Main.gren` | the project outline is read **only** when there are no path arguments |

The word is `fmt` and not upstream's `format`, because D62 writes `geng fmt`
and because `gren format` is the standalone tool that keeps existing for stock
Gren (§F3). One word, one meaning.

The correctness check runs on every file on every run rather than in a test
suite: the output is reparsed, its AST compared against the input's with
`Compiler.Ast.Compare`, and formatting it again required to be a fixed point.
Any of the three failing is an error and the file is left alone. That is
`DESIGN.md` §8 item 3 as a property of the tool rather than of the test suite —
`harness/fmt.py` then asks the same questions from outside, over programs the
formatter was not developed against.

### D87 · `geng fmt` does not remove unused imports

§F3 left `--remove-unused-imports` to be resolved against D62's zero options:
always-on or never-on. **Never-on**, and it is not close.

Always-on would make the formatter decide which imports a program *uses*. That
is a name-resolution question, and it would be answered by the front-end's Gren
resolver rather than by the Haskell one `geng make` compiles with. D86 accepts
two parsers because a disagreement between them fails a run loudly — the astral
identifier of §F8 is exactly that, a file that would not format. A second
resolver disagrees **silently**: the formatter deletes an import the compiler
needed, or keeps one it did not, and nothing here would say so.

Nothing here *could* say so. §F6's criterion is Core identity, and an unused
import is not visible in Core. Measured: `import Dict` added to
`accept/int-wrapping`, which does not use it, leaves that case's Core golden
byte-identical and `deps.sha256` unchanged. So the gate that makes D86's
duplication affordable has nothing to offer this one.

Go drew the same line and drew it as two commands: `gofmt` does not touch
imports, `goimports` does. `geng fmt` is `gofmt`. `RemoveUnusedImports` stays in
the standalone `gren-format`, which has the tool's own 424-file test suite
behind it and a flag to ask for it by name.

### Positional paths are not options

`geng fmt` with no arguments formats the project, out of `gren.json`'s source
directories — the same list `geng make` compiles. With paths it formats those:
a named file whatever it is called, and a directory's Gren sources however deep
they are.

D62's "zero options" is about there being nothing to configure *about the
format*, and `gofmt` takes paths for the same reason this does. Two consequences
worth stating because they were choices:

- **A directory recurses, and there is no flag for it.** A `--recurse` would be
  an option about which files the tool touched. The walk skips dotted
  directories, `node_modules` and `gren_packages`, so `geng fmt .` in a project
  root does not rewrite every dependency the project has installed.
- **Only the no-argument form needs a project.** `geng fmt Some/File.gren` works
  wherever that file is. Requiring a `gren.json` would put the formatter out of
  reach of every format-on-save hook, which runs on one file in whatever
  directory it happens to be in — and it is also what `harness/fmt.py` needs,
  since a mirrored corpus case is a `src/` directory with no project around it.

`--check` is the third: it changes whether files are written, not what formatted
source looks like. It writes nothing and exits 1 with the list of files that are
not formatted.

### `local:`, not the registry

§F4 recorded that the vendored `gren-format-lib` was inert, because the pinned
`gren-format` depends on the registry's 1.1.1 and a fork would have to reach a
build some other way. The fork's `gren.json` now names the checkout:

```json
"gilramir/gren-format-lib": "local:../../gilramir/gren-format-lib"
```

The registry version would build today — 1.1.1 *is* the vendored commit — and
would stop building the day D86's syntax divergence arrives, which is the day
the fork stops being able to wait. Taking the path now means the fork is what is
compiled from the beginning, and it removes a package fetch from the build.

It also gives `scripts/vendor.sh` a job it did not have. The script creates
`geng` and never checks it out, which was harmless while every checkout was only
read by a human; a build reads the *working tree*, so a checkout sitting on
`main` would silently build `geng fmt` from unforked sources.
`vendor/gilramir/gren-format-lib` was on `main`, and is now on `geng`. The
script's summary prints the branch each checkout is on and says so when it is
not `geng`.

### What it costs

Shipping the formatter in the binary is D62's whole point and it is not free.
The production front-end bundle, `--optimize` through `terser`, is what `gren`
actually ships:

| | bytes |
|---|---|
| before | 163,866 |
| after | 284,432 |

**+120,566, or +74%.** Worth writing down rather than discovering: this is the
price of "no install step", and `gren-format-lib` is 15,361 lines of Gren, so it
is roughly what it should be.

It is not quite all of the price. The formatter's code is reachable only from
the `fmt` branch of the command parser, so no other command does any more work —
but node parses the whole bundle before it reaches the parser, and that is 120 KB
more on every invocation. Measured over 25 runs of `--help` on each build:

| | median | min |
|---|---|---|
| before | 49.5 ms | 46.2 ms |
| after | 57.6 ms | 54.7 ms |

**+8 ms of startup on every `gren` command**, formatter or not. Against a
`geng make` that spends its time in the Haskell backend this is noise, and it is
still a real number that goes the wrong way for `gren repl` and for anything
that shells out per file.

### What was measured

**`geng fmt` and the standalone `gren-format` produce identical output.** Over
the corpus and the probe tree — 25 files, formatted by each into its own copy —
`diff -r` reports no difference. They share the library and neither run asked
for unused-import removal, so this is a check that the subcommand wires it up
the way the tool does rather than a claim about the formatter.

**The gate passes, and it now drives `geng fmt`.** `harness/fmt.py` ran against
the standalone until the subcommand existed; testing the tool that ships is the
point of a gate. It grew a check while being repointed, because `--check` was
about to be a CI mode with nothing testing it:

> **`--check` agrees with what it would have done.** Every source is asked twice
> — `geng fmt --check` before, and whether the bytes moved after — and the two
> answers have to match. A `--check` that passes a file `geng fmt` then
> reformats is the failure that matters, because it is invisible until someone's
> build is already green.

Both answers are exercised by the corpus as it stands: 20 sources are
unformatted and 12 are already formatted, so neither direction of the agreement
is vacuous.

```
33 sources: 32 parse and format (20 changed, 1 known-unparseable)
            --check agreed on all 32
            32 idempotent
            19/19 Core items unchanged
```

The one known-unparseable is still §F8's astral identifier
(`gren-lang/core#138`), and `harness/fmt-known.txt` still excuses it by name.
Not for long: §F10 fixes it, and these numbers become 34 and zero.

### What is left

Nothing in D62, and two things that were never in it. `--check`'s report
prints one path per line under a heading, which is fine for a human and is not
a machine format; whether `geng fmt` ever grows a `--diff` — `gofmt -d` exists,
and the standalone has one — is a question for when somebody wants it. Neither
is on M1a's path.

---

## F10 · The two parsers agree — **DONE, 2026-09-07**

***They agree on every source the corpus had, and that is a smaller claim than
the heading makes it*** — **§F12**, 2026-09-10: they mean different numbers by
a decimal literal above `2^53`, and the corpus had none until D2's conversions
needed one. ***Fixed 2026-09-11*** (D153, `m1b-int.md` §I16), and the corpus has
some now.

The last unchecked box in `docs/open-items.md`'s *"Before any fork diverges"*
section was *"Known `compiler-common` / `core` bugs from `gren-format` fixed with
tests"*. It is checked now, and closing it took three things rather than one:
the known bug fixed, a wiring change without which no fix reached the binary,
and a second bug that the wiring change made visible.

### The known bug: `gren-lang/core#138`

§F8's astral identifier. `String.Parser.Advanced.isSubChar` detects a surrogate
pair, decodes it into `uniChar`, and hands the predicate the undecoded lead
surrogate anyway:

```gren
          Just { first = uniChar } ->
            if pred unit then      -- `uniChar` is bound and never used
```

One word. The fix is `pred uniChar`, on `core`'s `geng` branch, with **seven
tests** in `tests/src/Test/String/Parser.gren` — 741 before, 748 after. Six of
the seven fail without it; the seventh is the rejection path, which has to keep
working and passes either way.

Writing those tests found something worth keeping. The first version used a
predicate `\c -> Char.isAlphaNum c || Char.toCode c > 0x7F`, and **five of the
seven passed without the fix**: a lead surrogate is above 0x7F too, so a
predicate that accepts everything non-ASCII accepts the broken input. A test for
this bug has to use a predicate that rejects an unpaired surrogate — which every
real Unicode predicate does, and which is why the bug is reachable at all.

`Char.isAlphaNum` cannot be that predicate, and this is the part §F8 did not
say: it is **ASCII by contract** (`isAlphaNum 'π' == False` is in its own docs).
`compiler-common` gets astral identifiers from `\p{Ll}`/`\p{Lu}` regexes of its
own, so what `core` owes it is not a Unicode table — it is that the predicate is
asked about the character that is there.

### The wiring: `local:`, for the other two checkouts as well

The fixes were inert. The fork's front-end `gren.json` named `gren-format-lib`
as a `local:` path (§F9) and took `gren-lang/core` and `gren-lang/compiler-common`
from the **registry**, resolved out of the pinned tarballs in
`vendor/gren-lang/compiler/gren_packages/*.pkg.gz`. So the seven parser bugs
already fixed on `compiler-common`'s `geng` branch — two commits, 281 → 309
tests, landed 2026-09-05 — were not in `geng fmt` and never had been, and a
`core` fix would not have been either.

Both are `local:` now, on the same argument §F9 made for the lib: the fork is
what is compiled, from the beginning. `vendor/gren-lang/core` and
`vendor/gren-lang/compiler-common` join `gren-format-lib` in the set of
checkouts whose *working tree* is the build, which is what `scripts/vendor.sh`'s
branch summary exists to police.

`compiler-common`'s own test suite took the same change (`tests/gren.json`,
`gren-lang/core` → `local:../../core`), and it was not cosmetic: without it the
suite tests `compiler-common` against a `core` the fork does not use, and the
astral test below cannot fail.

One consequence with nothing to do with parsing: **`core` now has work on its
`geng` branch that exists in no other place**, which is the condition
`scripts/vendor.sh`'s third PINS column is for. It had no backup remote, because
until now its `geng` branch was `main`. `gilramir/gren-lang-core` is the fork
and is the entry; a re-clone before that row existed would have taken the fix
with it.

**What did not change is `harness/core-golden/deps.sha256`.** The fork's
*front-end* is what these two packages are compiled into; a user's program still
resolves `gren-lang/core` from the registry, and the 46 dependency modules the
goldens pin are byte-identical. The fix reaches `geng fmt`, not `geng make`.

### The gate said so itself

`harness/fmt.py`, first run after the wiring:

```
[ STALE] probe/record-field-order/src/RecordFieldOrder.gren  parses now — drop it from fmt-known.txt
```

That is the whole reason `fmt-known.txt` fails as STALE rather than passing
quietly. The entry is gone and **the file now lists nothing**:

```
34 sources: 34 parse and format (22 changed, 0 known-unparseable)
            --check agreed on all 34
            34 idempotent
            20/20 Core items unchanged
```

The counts moved by one because the corpus gained the case below in the same
checkpoint; the number that matters is the zero.

### The second bug, and it is not #138

With astral identifiers parsing, the neighbouring question was whether anything
else in the Gren parser decided what a name is by asking ASCII. One thing did.

`String.Parser`'s `keyword` promises a word boundary — the docs say
`keyword "let"` will not chomp `letters` — and it tests that boundary with
`Char.isAlphaNum c || c == '_'`. ASCII again. So a keyword matched the front of
every name that continued past ASCII, and the reference compiler accepted all of
them:

| source | Haskell frontend | Gren frontend, before | after |
|---|---|---|---|
| `typez` | accepts | accepts | accepts |
| `typeé` U+00E9, 2 bytes | accepts | **rejects** | accepts |
| `typeｚ` U+FF5A, 3 bytes | accepts | **rejects** | accepts |
| `type𝐚` U+1D41A, 4 bytes | accepts | **rejects** | accepts |

**It is a separate bug from #138, and this was checked rather than assumed.**
Two of the three rows are single-unit BMP characters with no surrogate in them
at all, and the astral row behaves identically against a `core` with #138 fixed:
`Char.isAlphaNum` says `False` about U+1D41A just as it did about 0xD835, so
`keyword` still matches. The reproduction was run against both `core`s to say
that.

It is also the sharper of the two failures. #138 rejects a program and says so.
This one **succeeds**: `type` matches, the branch commits, and the error that
surfaces is about whatever came after — `Expected keyword 'alias'`, several
characters away from the name that caused it. `compiler-common`'s previous
round of fixes (`649bf46`) was against exactly this shape, where `token` had
been used in place of `keyword`; this is the same failure one level down, where
`keyword` itself is the thing with an ASCII notion of a word.

The fix is not in `core`. A keyword's boundary is a fact about the grammar, and
`String.Parser` takes `variable`'s `inner` predicate as a parameter but not
`keyword`'s — so a parser using both is telling the library two different things
about what a name is. `Compiler.Parse.Variable` now exports a `keyword` of its
own, built from `token` the way `core`'s own documentation illustrates it, over
the `isInner` predicate that module already chomps names with. All **23** call
sites across `Declaration`, `Expression`, `Module` and `Pattern` use it. Four
tests, 309 → 313.

`docs/upstream/core-keyword-treats-non-ascii-as-a-word-boundary.md` is the
report, and it is **filed as
[`gren-lang/core#144`](https://github.com/gren-lang/core/issues/144)**
(2026-09-07) — the tracker had no issue for it, checked before writing. It
suggests both shapes: widen the default to `[\p{L}\p{N}_]`, which fixes every
caller who has not thought about it, and add a `keywordWith` that takes the
predicate, which is what a caller who has thought about it needs.

### What it is evidence for

D86 bought the second parser on the argument that two implementations of the
same grammar catch each other. §F8 was the first payment and it arrived on the
gate's first run. This is the second, and it is a better one: #138 was found by
a program failing to parse, which any single parser would eventually notice.
The `keyword` boundary was found by asking what *else* the first bug's shape
implied, and it is the kind of defect a single parser never reports, because a
silent wrong parse looks like a program's fault.

`corpus/accept/identifier-keyword-prefix` is the permanent form: one program,
top-level names `typeé`, `letｚ`, `import𝐚`, `portö`, two more bound in a `let`,
and every target has to agree on what it prints. All four do, stock Gren
included — which is the point, because stock is the oracle and stock's frontend
is the Haskell one.

## F11 · The wiring stopped working, and the gate could not say so — 2026-09-08

§F10's `local:` paths are the reason the front-end reads the fork's own
`core`, `compiler-common` and `gren-format-lib`. They are also the reason it
stopped being buildable: `npm run build` compiles the front-end with **stock**
Gren 0.6.3, and `core` on the `geng` branch declares classes now, which stock
cannot parse. Every `devbox run build` since 2026-09-08 failed with D132's
detail-free `PROBLEM BUILDING DEPENDENCIES`, and the `app` this gate drives was
two days old.

The fix is `docs/m1b-classes.md` §G30 (D134): the front-end is built by the
fork's own backend, `build_front_end.sh`, and `devbox run build` builds the
backend first because the front-end now needs it.

What this says about the gate is worth keeping. **`harness/fmt.py` checks that
the formatter agrees with the compiler; it does not check that the formatter it
runs was built from the source on disk.** A stale `app` passes every one of its
four checks — it parses the corpus, `--check` agrees with itself, it is
idempotent, and it changes no Core — because all four are questions about the
binary, not about the tree. The binary being current is the build's job, and the
build was failing for a reason nobody read.

---

## F12 · The gate found a third thing: the two parsers disagree above 2^53 — 2026-09-10, **FIXED 2026-09-11**

§F10 says the two parsers agree. They agree on every source the corpus had until
`corpus/accept/sized-to-sized-conversions` was written, and that case's first
run through `fmt.py` failed the Core check: `9223372036854775807` — a decimal
literal that is exactly `maxBound :: Int`, which the Haskell parser reads
exactly — came back from `geng fmt` as **`9223372036854778000`**.

`Compiler.Parse.Number.zeroOrHigher` chomps digits and calls **`String.toInt`**,
which returns the *host* `Int`. On JavaScript that is a double, so the kernel
accumulates and the low bits are gone once the running total passes `2^53`. The
formatter then prints the number it was handed, into the user's file, and
nothing anywhere reports a thing.

**This is the shape of failure §F6 built the gate for**, and it is worth
separating from the two in §F10. Those were a parser that *could not read*
something — a loud failure that showed up as a file that did not parse. This one
reads it, means a different number by it, and writes the different number back.
The four checks in §F6 catch it only through the fourth: `--check` agreed,
the format was idempotent, and the Core comparison is the one that noticed.

Not `gren-lang/core#134`, which was checked first: that was the 24 values just
below `2^53`, it was a missing pair of parentheses, it is fixed, and it said
that above `2^53 - 1` there is no correct `Int` answer at all. Which is the
point — the fix is not in `String.toInt`. The literal parser has to stop
carrying a host number, the way `Can.Int` does on the Haskell side.
`m1b-int.md` §I14.5 is the long version.

***Fixed 2026-09-11, and not by the range check*** (**D153**, `m1b-int.md`
§I16). The line above said "both sides are D63's range check at §I8 step 6",
and that was wrong about which decision this belongs to: a range check decides
whether a literal *fits*, and what was broken here was what the literal *is*.
The fix is that neither parser narrows one any more — the Haskell side carries
an `Integer` and this one carries the **text**, for the reason there is nothing
else it could carry: no Gren type spans `Int64.minValue` to `UInt64.maxValue`,
so the second parser has no number to hold even now that D2 has given it four
new ones. The formatter prints an integer literal as written and normalises a
hex one by upper-casing and unpadding its digits, so no arithmetic runs between
reading a literal and writing it back.

`accept/sized-integer-widths` grew six rows to hold it: two decimal literals at
the magnitudes that were unwritable, and four hex ones, including
`0xFFFFFFFFFFFFFFFF`. The hex rows are this gate's rather than the corpus's —
`fmt.py` is the only thing that would notice a 64-bit mask coming back as a
different mask.

***And there is a fourth shape, found by survey rather than by the gate***
(`m1b-int.md` §I17.1, 2026-09-11). §F10 said the two parsers agree; §F12 found
they could mean different numbers by one source; this one is that they disagree
about whether a source **is a program**. `Parse.Number.chompExponentHelp` is
the one exit in the Haskell parser with no `isDirtyEnd` check, so
`1.5e10f32` is read there as `1.5e10` applied to `f32` — `TOO MANY ARGS` if
anything — while this parser's uniform "no letter after a number" guard makes
`geng fmt --check` answer `FAILED TO PARSE — Not a valid number`. D86 says both
must accept every source and one of them does not.

It is latent, and the gate could not have found it: nothing in `core`, the
corpus or the vendored packages writes that spelling, and `fmt.py` sees corpus
sources alone. It closes when the suffix lands, which makes `1.5e10f32` one
token in both — so the fix is the next piece of D2's step 5 rather than
anything of this document's, and the corpus case that lands with it is where
the row goes.

***Closed 2026-09-11*** (**D154**, `m1b-int.md` §I18.6). Every exit from
`Parse.Number` goes through one `endOfNumber`, which reads an optional suffix
and then asks `isDirtyEnd` the question the other three exits were already
asking, so `1.5e10f32` is one token on both sides. `corpus/accept/suffixed-literals`
carries the row, and this gate runs the whole case through the second parser, so
the agreement is held by a gate rather than by a paragraph. It cost one spelling:
`1.5e10x` is a syntax error now where the Haskell parser used to read it as an
application — which is the two grammars converging, since this parser has
rejected it all along.

**The formatter prints the suffix and does nothing else to it.** It is kept out
of a literal's *text* on purpose: a hex literal's digits are upper-cased on the
way out, and `0xffu32` must not come back as `0xFFU32`. `0xFFf32` comes back as
`0xFFF32`, because `f`, `3` and `2` are hex digits and it never was a `Float32`
— which the Haskell parser answers by excluding `f32` from what may follow hex
digits, and this one answers by having eaten them already.

## F13 · The second parser refused its own package's sources — **FIXED 2026-09-18** (D352)

§F12's latent disagreement was invisible because `fmt.py` saw corpus sources
alone. So was this one, and it was not latent: two of `compiler-common`'s own
modules, which `geng make` compiles every time the front end is built, did not
parse with `compiler-common`'s parser. `gren-coverage-node`, ported the same
day to index packages with that parser (`m1b-test.md` §TS9), refused them:

- `SemanticVersionRange.fromString`, upstream's code since the fork point: an
  inner `when` that begins a line, with its branches at its own column.
  `open-items.md` had registered this one since 2026-09-15, found by formatting
  the file by hand, as upstream's `gren-lang/compiler-common#11`.
- `Parse.Pattern.topLevelParser`, the fork's own: `withAlias` and then its
  argument, `(Parser.oneOf …`, on the next line at `withAlias`'s column. That is
  `gren-lang/compiler-common#14`, which Gilbert filed on 2026-05-10 against
  stock's `gren-format`.

Both are one rule written differently in each parser. The Haskell parser holds
an argument to the **enclosing** indentation (`Space.checkIndent`), takes a
`case`'s indentation from its **first branch** (`withIndent`), and requires every
later branch **at that column** (`checkAligned`). This parser scoped a call whose
function is a name, and a whole `when`, to the column **their line began at**
(`Space.scopeIndentToLineStart`), and then asked `col > indent`. So a branch at
the `when`'s column failed, and so did an argument at its function's.

The same rule is also #14's mis-parse, where this parser read a different
program rather than refusing one: in `v = \q ->` followed by `fn one` and `two`
on two lines at one column, `two` failed `fn`'s line-start test and became an
argument of the lambda.

**D352 · The second parser takes a `when`'s indentation from its first branch
and holds an argument to the enclosing indentation, as the first does.**
`whenParser` reads the first branch's column after `is`, requires it past the
enclosing indentation (`checkIndent`), scopes the branches to it
(`Space.scopeIndentToColumn`, new, the Haskell `withIndent`), and takes a later
branch only at exactly that column (`aligned`, the Haskell `checkAligned`). A
branch's body is no longer scoped to its own line: the `when`'s column scope is
the Haskell one, and stricter where the first branch sits on the `is` line. A
call's arguments are read under whatever indentation encloses them. The
declaration parser already set a body's indentation to its name's column, so
the line-start crutch was doing nothing the enclosing scope did not.

Each layout was checked against `geng make` before being written down as a
test. `compiler-common/tests`' new `Test.Compiler.Parse.Indentation` has
twelve, six of which fail on the old parser: branches at a line-beginning
`when`'s column, a first branch on the `is` line setting the column, a first
branch at column 1 refused (which the old parser *accepted*), an argument at
its function's column, qualified or not, and #14's lambda. The others hold what
did not change: an argument to the right, a term at the definition's column that
is not one, a branch body ending at the next branch, a misaligned branch
refused, a nested `when` ending at the outer one's branch.

**What stays open upstream:** `compiler-common#37`, a top-level declaration
accepted at any column where the Haskell parser requires column 1. It is the
permissive direction and cannot refuse a program `geng make` compiles. With
#14 fixed it no longer mis-reads a stray row either, since the row is now an
argument in both parsers. *Since closed upstream by 4d2d37f, which the fork
carries (D681, `m3-sweep.md` §SW38); an import off column 1, and a
definition off its annotation's column, which a comment glued in front of
either makes, are refused since D685 (§SW39).*

**Two of the formatter's fixtures pinned the old reading**, and check 5 said
so. Both were layouts `geng make` reads differently, so each is re-recorded
rather than excused:

- `Divergence/D31DeclarationOffColumnOne` held a declaration written at column
  9 with no comment (`noCommentAnywhere`) being normalised to column 1. It was
  reached only because #14 ended the declaration above it early. Now it is that
  declaration's argument in both parsers, and the file is refused, as gren
  0.6.6 refuses it. That half is dropped. The commented half, `{- lead -} foo =`,
  is #37 alone and stays. `gren-format-lib`'s `elmFormatComparison.md` #31 and
  `knownLimitations.md` say so.
- `BracketComments/BlockTailCommentRunEscapes` was written for a comment run
  trailing an `if` that "something follows", an array read as an argument to
  the whole `if`. The Haskell grammar cannot apply an `if` without parentheses,
  and that reading was #14's: the array is `String.join`'s argument. Its
  `.formatted.geng` had been a different program from the one `geng make`
  compiles from the same file. The output is re-recorded, a fixed point, and the
  fixture's header says what it holds now.

**And the gate reads more now** (`fmt.py`'s module docstring). A `packages` tree
holds every other package the fork builds to checks 1 to 3, as `core` has been
since `m1b-str.md` §T24: `node`, `test`, `test-runner-node`, `compiler-common`,
`compiler-node`, this repository's five packages, and the six ported `gilramir`
libraries with `gren-coverage-node`. Only their `src/`, since a package's tests
are its suite's to check.

## F14 · The formatter's fixtures had not caught up with Geng's syntax — **FIXED 2026-09-19** (D361, D362)

The question was whether `gren-format-lib` has a fixture for every piece of
syntax Geng added, and whether each one holds up when the author breaks it
across rows wherever the grammar allows. It did not, and it did not.

**What was there.** `Classes/` had four pairs: a constraint context, a class, an
instance and `@derive`, each written the ordinary way. `@prim`, `@extern` /
`@externPure`, `@capability` and `(e : T)` (D358, the day before) had none, and
neither did an integer literal past 2^53, which §F12 was about. The python gates
could not make up for it, since every one drives the stock-built CLI and that
parser reads none of this syntax. `harness/fmt.py` check 5 was the only thing
holding the Geng pairs, and it holds only the pairs that exist.

**The probes.** One file per construct, with a row break at every place the
grammar allows one (inside an attribute's parentheses, before and after
`where`, `=>`, `:` and each head variable, and across an annotation's type and
expression), formatted with `geng fmt` and formatted again. Two things were
wrong with no comment anywhere:

- `(e : T)` with a type written across rows, or around an `if` whose branches
  break, was **not stable**: the first format left the colon inline, and the
  reparse read the result as a type on a later row and dropped it.
- `(when … : T)` was **refused** (`box: paren when followed by a non-comment
  sibling`): the paren renderer allowed only comments after a `when`.

**The comment sweep.** Then a `{- -}`, and separately a `--`, in each of the
probes' 1,098 inter-token gaps, one gap at a time, the axis
`fuzz-idempotency.py` gives stock syntax. Where `geng fmt` formatted the result,
it was also compiled with the Haskell front end, and the two parsers' first
error titles for the input and the output compared. 22 gaps are refused by the
grammar (between `@` and an attribute's name). The rest found, by cause:

| where the comment was | what happened | cause |
|---|---|---|
| anywhere in a class or instance body, `-- equality` above a method included | `box: empty flow`, refused | a member renderer that never expected a comment among the members |
| beside a body-less `class Marker a` | dropped | the comment was popped as the class's body |
| inside or after an attribute's parentheses | output that does not parse | the attribute is one leaf; a comment in front of it stopped the peel, and the declaration was joined onto the attribute's row |
| a `--` inside a class or instance head | output that does not parse | a header's continuation row went in column 1 |
| a `{- -}` after the last class or instance member | not stable | put on a row of its own, which the reparse took out of the declaration |
| a `--` after `@capability` | not stable | the annotation's name was anchored at the `@` |
| a `--` before or after `=>` | not stable | `=>` is anchored zero-width like `->`, but only `->` had the step-back `Comments` gives it |
| a `--` after the last constraint of a context written across rows | not stable | the list claimed to close where that constraint ends, so the comment fell outside it |
| a `--` almost anywhere in `(e : T)` | not stable | the colon was anchored at the expression's end, where the dropped layout does not render it |

About two hundred sites in all, from nine causes. A sweep with the stability
check off (a temporary debugging patch to `Terminal/Format.geng` that printed the
first pass) reported none of the last five rows; the patch was made opt-in by a
marker in the source, and the counts are from the run with the check on.

**The column-1 head is a stock bug too.** `type Foo -- c` over a column-1 `a` is
what stock `gren-format` writes for `type Foo -- c` over an indented `a`, and
`gren make` 0.6.6 refuses it (`UNFINISHED CUSTOM TYPE`). `compiler-common`
reads it back without complaint, which is why neither formatter's
self-check saw it. The fix is on the fork's branch of `gren-format-lib` only.

**D361 · `(e : T)` stays on one row only when all of it was written on one
row.** Anything else drops the type to its own line at +4, colon first: an
annotation broken before or after the colon (as D358 had it), and now also a
type written across rows, an expression written across rows, and an `if`,
`when` or `let`. The dropped layout is the fixed point, since its type is always
on a later row than its expression. After a call or a pipeline written across
rows, the inline colon also read as annotating the last operand:
`|> g : Int`. The colon is anchored at the type's start when the annotation
drops and at the expression's end when it does not. This amends §EA9's
formatter paragraph (`expr-annotation.md`).

**D362 · The second parser holds a declaration's head to the enclosing
indentation, as the first does.** A type or alias variable, a custom type's or
alias's `=`, a class variable and a class's `where` are each refused in column
1, where the Haskell parser refuses them (`UNFINISHED CUSTOM TYPE`,
`UNFINISHED TYPE ALIAS`, `UNFINISHED CLASS DECLARATION`, `RESERVED WORD`). It
is the permissive direction, as `compiler-common#37` is, so it could not refuse
a program `geng make` compiles. But it is the half of the column-1 bug that let
the formatter's own reparse pass it. `compiler-common/tests`'
`Indentation` holds seven heads, five refused and two accepted. Upstream's half
is `docs/upstream/compiler-common-type-head-column-one.md`, not filed: it was
reviewed 2026-09-24 and the column-1 head is an intended improvement upstream,
which leaves D362 refusing what Gren means to accept (`open-items.md`).
*Reversed 2026-10-10 as D658 (`m3-sweep.md` §SW32.2): both parsers are to
accept those heads, as `compiler-common` and the next `gren make` do. Not
built.*

**What changed, and where** (the fork's `gren-format-lib` unless marked):

- `InsertExpressions.insertAnnotated`: D361's rule and the colon's anchor.
- `MakeRenderBox`: a `when` in parentheses takes an annotation after it;
  `buildBlockBody` stacks a leading comment above the member after it and glues
  a same-row one onto the member before it; a class has no body when it has no
  body *block*; `peelLeadingRows` peels attributes and the comments among them
  into rows of their own; `renderHeader` indents a head's continuation +4 and
  keeps a comment above the keyword as a row of its own.
- `Comments`: `isBlockMemberFlow` lets a same-row `{- -}` ride a class or
  instance member, as `isUnionVariantFlow` lets one ride a variant; `=>` is
  elided as `->` is.
- `InsertTypes.makeContextNodes`: a context written across rows closes a row
  below its last constraint, never past the type's start, with `=>` after it.
- `compiler-common`: `@capability`'s annotation starts at its name, and the
  module declaration still at the `@`; D362 in `typeArgLoopParser` and
  `classParser`.

**The fixtures.** 14 new pairs: `Classes/` gains seven (the author's breaks in a
class, an instance, a context and `@derive`; a context across rows where the
annotation cannot expand; body comments; a `--` in a head),
`Attributes/` is new with four (`@prim`, `@extern`, `@capability`, and comments
in and around all of them), `ExpressionAnnotation/` is new with two (D361's
inline and dropped layouts), and `PatternsAndLiterals/LargeIntegerLiterals`
pins §F12. `formatterRules.md` has a section on Geng's declarations and
annotations, which it did not have, and `testing.md` says which gate the Geng
pairs reach.

`suites.py` records `compiler-common`'s 415, seven more for D362. 10 of 10
gates in 1,730 s: `fmt` reproduces all 385 pairs and moves no Core, and `run`
is unchanged at 955 pass, 33 diverge, 122 skip.

**What stays open** is registered in `open-items.md`, "The formatter and Geng's
syntax": three layouts that are stable but that the author of the rules should
choose, and a gate that re-runs the sweep.

## F15 · A context across rows where the annotation cannot expand — **DECIDED 2026-09-19** (D363)

The first of §F14's three layout questions (`open-items.md`). An instance
head, a class method and a `let` annotation stay on one row, and a constraint
list written across rows hung from where it started, which §G17.1 said the
formatter does not produce:

```gren
instance ( Eq k
         , Eq v
         ) => Eq (Pair k v) where
```

The options were to flatten the list, to keep this and amend §G17.1, or to
expand the whole annotation as the top level does. Flattening is the formatter
deciding a break, which D62 rules out. Expanding puts every `->` on a row of
its own in a class method or a `let` annotation, where stock flattens an
author's broken `->` and that rule is not changing.

**D363 · Where an annotation cannot expand, a context written across rows drops
below the name at +4, and the rest of the annotation stays on its `)` row.**
The list keeps the author's rows, and the rest of the annotation keeps its one
row:

```gren
instance
    ( Eq k
    , Eq v
    ) => Eq (Pair k v) where


class Foldable t where
    fold :
        ( Eq a
        , Ord a
        ) => a -> t -> a
```

It is stock's rule for a record type written across rows in a `let`
annotation (`k :` over `{ x : Int` … `} -> Int`), applied to a context, and it
uses the same mechanism: `NodeClassify.isDroppingTypeBracket` is a record type
or a context, and it is what the flow's drop, its glue exclusion and its
comment pairing ask where they asked `isTypeRecordLiteral`. Stock's rules for
records and `let` annotations do not move. The top level does not move
either: a context there always opens its own segment, so it never follows a
head, and a vertical one still expands the annotation. `Classes/ContextAcrossRows`
and `Classes/InstanceAuthorBreaks` are re-recorded; no other pair moved, and
§F14's sweep is clean. The Haskell front end parses the new instance head.
A parenthesized type broken inside an instance head still hangs, and is not a
context; `open-items.md` has it.

## F16 · A dropped annotation whose type starts with a record — **DECIDED 2026-09-19** (D364)

The second of §F14's layout questions. A dropped `(e : T)` whose type starts
with a record written across rows left the colon alone on its row, because
after a `:` leaf the flow drops a record type below it, as a signature's
`name :` does:

```gren
(identity
    :
        { x : Int
        , y : Int
        } -> { x : Int, y : Int }
)
```

**D364 · A dropped annotation's type that starts with a record is glued to the
colon, with the record's rows under its `{`.**

```gren
(identity
    : { x : Int
      , y : Int
      } -> { x : Int, y : Int }
)
```

The signature precedent does not carry over: a dropped annotation has already
put its colon at the start of a row, as `|>` is, and an operator-first row
carries its first operand. A row holding only `:` is a shape no other rule
produces. The colon is a `PrefixGlue` with a new `PrefixAnnotationColon`
kind, whose `B.prefix` pads the record's continuation rows by the prefix's
width, which is what puts them under the `{`. It owns a same-row trailing
comment, as a unary minus does, since only the `)` follows. A type that starts
with a name is unchanged: `: Dict String` over a dropped record, by stock's
rule for arguments. `ExpressionAnnotation/AnnotationDrops` gains a record
alone, a record after a name and an extensible record; no other pair moved,
the whole `fmt` gate passes with no Core moved, and §F14's sweep, with the new
cases, is clean over 1,348 gaps, and the Haskell front end parses the glued
outputs.

## F17 · Where a dropped annotation goes after `if`, `when` or `let` — **DECIDED 2026-09-19** (D365)

The last of §F14's layout questions. Every dropped annotation goes at `(`+4,
and after the three expressions that always break open, that column is
already taken: by the last branch's body after an `if`, so `2` over `: Int`
read as annotating the branch, and by the branch patterns after a `when`, so
`: Int` read as a third branch. After a `let` it sat past the body and read
well enough.

**D365 · After an `if`, `when` or `let` written directly as the annotated
expression, the colon goes in the keyword's column**, where `else` and `in`
already sit, as parts of the whole expression:

```gren
(if True then
    1

 else
    2
 : Int
)


(when x is
    A ->
        1

    B ->
        2
 : Int
)
```

`let` goes with the other two, one rule for the expressions that always break
rather than two exceptions, though +4 was clear there. Everything else still
drops at +4, including an expression that only contains one of the three (a
record with an `if` field). The annotation is a `BodyBlock`, a new row with no
step in, instead of an `IndentedBlock`, and the paren renderer's `when` arm
takes it as it took the `IndentedBlock`. It holds as a call argument, inside a
`let` body and in an array, and with D364's glued record.
`ExpressionAnnotation/AnnotationDrops` is re-recorded with two more cases; no
other pair moved, the whole `fmt` gate passes with no Core moved, §F14's sweep
is clean over 1,443 gaps, and the Haskell front end parses the outputs.

With this, §F14's three layout questions are decided. What is still open there
is the parenthesized type in an instance head and the sweep as a gate.


## F18 · The formatter's fuzzers read Geng, and the comment sweep is a gate — **DONE 2026-09-19**

§F14's sweep of a comment in every gap was a script in a scratch directory, and
`gren-format-lib`'s own fuzzers, which do that and much more, could not read a
line of Geng. Every one of them drives the `gren-format` CLI, and that CLI was
built by stock Gren against stock `compiler-common`.

**The CLI is built by the fork.** Not `geng fmt` with debugging flags: the
fuzzers use `--show-first`, `--lpt`, `--decisions`, `--audit-predicates`,
`--pre-ast` and `--remove-unused-imports`, and D62's zero options keeps all of
them out of the shipping binary. So `vendor/gilramir/gren-format`'s `geng`
branch is a `geng.toml` application whose `[sources]` are the vendored
checkouts, and `build.sh` builds it with the fork. What that took:

- `gilramir/gren-diff`, which the CLI's `--diff` uses, is vendored
  (`vendor-pins.tsv`) and ported unchanged but for its manifest and file names;
  its suite passes 10 of 10.
- `main` is a `Task`, on `gren-argparse`'s Geng API; the project is read from
  `geng.toml` and its sources are `.geng`.
- `ShiftPositions` and `RemoveUnusedImports`, which walk the whole AST for
  `--remove-unused-imports`, cover Geng's: classes, instances, `@prim`,
  `@extern` with its body, constraint contexts, `@derive` and `(e : T)`. A
  class named only in a constraint or a `@derive`, or a type named only in an
  instance head, an extern or an annotation, keeps its import.
- The CLI's own suite, 92 tests on `gren-unit-node`, runs on Geng. The port and
  effect-module fixtures are replaced by one that keeps an import used only by
  each piece of Geng's syntax and shifts a class body and an attribute's
  comment past the cut.
- The Geng runtime needs Node 22 (`String.prototype.isWellFormed`), and the
  fuzzers ran `node` off the PATH, which here is 18. `tests/appcmd.py` names
  the one they use: `GREN_FORMAT_NODE`, else this repository's devbox node.

**The fuzzers generate Geng.** `gen-random.py` emits constraint contexts on
signatures, flat and as a segment of their own, `@capability`, `@derive`,
classes, instances, `@prim`, `@extern` rows with and without a Geng body, and
`(e : T)` on one row and dropped. `matrix-syntax.py` has three annotated
constructs, an annotation as an expression context, and seven declaration
contexts (a constraint's signature, a two-constraint context, a class method,
an instance head, a `@prim` and an `@extern` signature, an annotation's type),
none asked about elm-format parity, and `--geng` runs only those cells.
`fuzz-project.py` builds `geng.toml` projects.

**What they found**, all fixed in `gren-format-lib` with a fixture or a matrix
cell pinning it:

- A multi-line `{- -}` written after a `{- -}` on its own row in a class body
  came back in front of it, glued onto the method above: `buildBlockBody`
  glued a gluing comment to the last member even when the comment it followed
  was still waiting to lead the next one.
- Under `@derive(...)` the formatter guessed the `type` keyword was on the row
  after the attribute, so a `--` on a multi-line comment's closing row sorted
  after `type` and split the head. The parser records the keyword's position
  now, `Src.Union.keyword`, in `compiler-common`.
- A dropped annotation as a pipeline step's argument, `|> fn ({ a = 1 }` over
  `: { a : Int })`, lost its record's braces or was refused: a paren whose
  second child is an `IndentedBlock` was taken for a lambda. A lambda is now a
  paren whose head starts with the `\`-glued parameter
  (`parenContentIsLambdaHead`), and the whole matrix, 2,872 cells, still
  passes.

**What ran.** On the build before the lambda fix: `fuzz-idempotency.py` over
the whole corpus, no unlabelled finding; `gen-random.py` over 5,300 modules,
all clean; `fuzz-project.py`'s 25 trials; `fuzz-whitespace.py`,
`audit-predicates.py` and `check-decision-stability.py` over the Geng suites,
nothing. On the final build: `fuzz-idempotency.py` over the Geng suites, no
finding; `matrix-syntax.py`, 2,872 of 2,872 cells, and the 423 with Geng in
them crossed with the comment axis, 14,484 of 14,484 but 10 skipped as
unparseable; `gen-random.py` over the gate's 300 seeds; and `fmt.py` whole.

**The corpus baseline moved, and one run is unexplained.**
`idempotency-known-baseline.json` registers findings caused by a known parser
bug. The first whole-corpus run on the Geng CLI reproduced none of its 44
entries and called them all stale. The re-record, run next on the same build,
found 44 again, 8 of them at new places, and two single-file reruns agreed
with it. So the re-record is what is committed. Why the first run saw none is
not known. The 8 moved entries include compiler-common#14's shape, which the
fork's parser still has in one form: a token that a multi-line comment pushes
left of a `when` branch is taken as an argument applied to the whole `when`,
which the Haskell grammar cannot express. D352 fixed the argument column for a
call whose function is a name, not for a block term. `open-items.md` has it.

**The gate.** `harness/fmt-fuzz.py` builds the CLI and runs
`fuzz-idempotency.py` over the Geng suites, `matrix-syntax.py --geng` with and
without the comment axis, and `gen-random.py` over 300 fixed seeds. It is the
eleventh gate. `suites.py` holds `gren-diff`'s 10 and the CLI's 92. What it does
not run: `fuzzrun.py`'s long sweeps, `corpus-check.py` (its corpus is stock
Gren packages), and the two pathological probes, none of which reads Geng
differently. `suites.py` records `compiler-common`'s 416: the `keyword` field
moved five hand-written expectations, and one test pins it below a comment
under `@derive`.

11 of 11 gates, ten in 2,197 s and `suites` again once its expectations
carried `keyword`: `run` 955 pass, 33 diverge, 122 skip; `fmt` moves no Core;
`fmt-fuzz` passes its four fuzzers in 35 minutes beside the others.

## F19 · The second parser applied a block to an argument — **FIXED 2026-09-19** (D366)

§F18's re-recorded baseline held six findings labelled `compiler-common#14`, and
open-items registered what they are: a multi-line comment spliced in front of a
token pushes it left of a `when`'s branches, and `compiler-common` then reads
the token as an argument applied to the whole `when`. `geng make` refuses the
same file. D352 fixed where an argument may sit and did not reach this, because
the fault is not a column. In the Haskell grammar an `if`, `when`, `let` or
lambda is never a term (`Parse.Expression.expressionOpen`). It is the whole
expression, or the last operand of an operator (`chompExprEnd`'s "final term"),
and nothing reads on after it. `compiler-common`'s `parser` ran its
argument-and-operator loop after any first term, blocks included, and after a
block following an operator. So a token the block had refused, because it sat
left of the block's own scope, came back as the block's argument whenever the
enclosing scope would take it.

Checked against `geng make` before anything was written down:

| source | `geng make` | `compiler-common` before |
|---|---|---|
| a `when`, then `2` at column 4, left of its branches | SYNTAX PROBLEM | `(when …) 2` |
| `myFunc 1 \b -> b + 1` | SYNTAX PROBLEM | `myFunc 1 (\b -> b + 1)` |
| `1 + if x then 1 else 2` | compiles | the same |
| `(if x then identity else identity) 2` | compiles | the same |

The second row is the same rule met from the other side. `compiler-common` has
the lambda among `term`'s alternatives, so a lambda can be an argument, and
`-\b -> b` parses as well. Upstream's own suite pins `myFunc a \b -> b + 1` as a
call with two arguments.

**D366 · The second parser reads a block as the Haskell parser does: an `if`,
`when`, `let` or lambda is a whole expression, or an operator's last operand,
and never a term.** `blockParser` is the four. `parser` takes a block alone, or
a term followed by the loop, and `rightOperand` ends the loop with `Done` when
an operator's right side is a block. The lambda leaves `term`. On every source
both parsers accept, the tree is the same as before: the loop only ever ran
after a block on tokens the block had refused, and an accepted lambda was
already an operand or a whole expression. The change only refuses.

`compiler-common/tests`' `Test.Compiler.Parse.Indentation` gains nine tests, a
token left of a `when`'s branches refused as an expression and left unread
after a declaration, the same after an operator, an `if` and a lambda as an
operator's last operand, an operator after the `if` going to its `else`, a
parenthesized block taking an argument, and a lambda refused as an argument
but taken in parentheses. Four fail on the old parser. Upstream's
`function calls with lambda` goes, and the suite is 424.

**The formatter's baseline loses its `#14` entries.** Each of the six probes is
now refused by the parser, `Expected keyword 'else'` for the four where the
`when` sits in a `then` branch, as `geng make` refuses them, and so falls in
`fuzz-idempotency.py`'s "skipped (parser)" bucket. `known_upstream_issue`'s
`#14` signal, a `call` whose function is a bare block, is deleted with them,
since the fork's parser can no longer build that tree. `knownLimitations.md`
says so under the comment-reached misparse. That section's own example, `not`
followed by a comment run and `(isEmpty endpoint)`, now parses with the
parenthesized term as `not`'s argument.

**The lambda half is new upstream.** `#14` is about an argument's column, and
its comments show `(\q -> fn one) two`. Nothing in the tracker has a lambda
accepted as an argument. `docs/upstream/compiler-common-lambda-as-argument.md`
reports it with a three-row table run against stock `gren` 0.6.6 and
`compiler-common` 3.0.0. The proposed fix moves `function` from `term` to
`parserNoArgs`, and was measured against 3.0.0: the table's `bare` row turns to
`rejects`, and upstream's suite passes 280 and fails only the test that pins
the old reading. Not yet filed.

**It may be the intended grammar rather than a bug.** `compiler-common` is
upstream's newer parser, and accepting a lambda as an argument may be a
deliberate relaxation that Gren's grammar will adopt. D366 follows `geng make`
as it is today and is expected to be revisited. `open-items.md` registers it,
and the report asks rather than asserts.
*Revisited 2026-10-10 as D657 (`m3-sweep.md` §SW32.2): upstream said on
`compiler-common#39` that it is intended, and both parsers are to accept a
lambda as an argument. The applied block stays refused. Not built.*

**A sweep must not share the CLI with the gate.** The whole-corpus
`fuzz-idempotency.py` run, started beside `gates.py`, reported four fixtures
non-idempotent that are clean when run alone. `fmt-fuzz.py` and the
`format-cli` suite both rebuild `vendor/gilramir/gren-format/app` in place, and
a probe that runs while the file is being written gets garbage back. One of the
four came back with "0 skipped (parser)" where the clean run skips one. The
sweep was stopped and run again alone: no unlabelled finding, the 38
`compiler-common#35` entries all reproduced, none stale, in 1,753 s.

11 of 11 gates in 2,202 s: `run` 955 pass, 33 diverge, 122 skip; `fmt` moves no
Core; `fmt-fuzz` passes its four fuzzers; `suites` holds `compiler-common` at
424.


## F20 · The formatter keeps the author's `\u{...}` escapes — **DONE 2026-10-06** (D601, superseded by D602, §F22)

§SW13's checkpoint formatted two of the sweep's probes, and `geng fmt`
respelled their `"e\u{0301}a\u{0300}"` and `"🏳\u{FE0F}\u{200D}🌈"` with the
combining marks and the variation selector written as themselves. Their bytes
were the same, and the marks could no longer be seen in the source. The rule
was elm-format's: a code point is escaped when it is invisible (a control, a
format character such as U+200D, a separator other than a plain or
full-width space), and written as itself otherwise. Marks and variation
selectors are category Mn, which counts as printable.

**D601 (Gilbert, 2026-10-06): a code point the author wrote as `\u{...}` stays
an escape.** Of the three ways considered, this is the one that does not
depend on the code point. Escaping every combining mark would respell text
in Devanagari, Thai, Arabic or pointed Hebrew written as text. Escaping only
the variation selectors would leave `e\u{0301}` as it was.

- **The parser records what it decoded** (compiler-common): `Context` has
  `escapes`, one entry for each string or character literal that spells a
  code point as `\u{...}`, with the literal's start and the code points it
  spelled that way, each once. `Compiler.Parse.String`'s `char` and `string`
  push it, so expressions and patterns both have it. A literal with no
  escape, which is most of them, records nothing.
- **The formatter respells them** (gren-format-lib): after `lptFromAst`,
  `Formatter.Logical.Escapes.keepEscapes` finds each recorded literal's leaf
  by its start and rewrites those code points as `\u{HEX}` with
  `LiteralFormat.respellEscapes`, which copies every escape already in the
  text whole. A module with no escape is not walked.
- **Per code point, not per place.** A multi-line string loses its
  indentation and trailing space after it is read, which moves every index
  past them, so the record is the set. A literal that has the same code
  point both ways, `"☃ \u{2603}"`, comes back with both escaped.
- **What stays as it was:** a named escape is still written named
  (`\u{000d}` as `\r`); hex digits are still upper case and at least four
  wide; anything invisible is still escaped wherever it came from.

This is gren-format-lib's divergence #36 from elm-format, pinned by
`Divergence/D36KeptEscapes`. Three fixtures had pinned the old answer, and
now expect the escape: `D09VerbatimLiterals`' `"\u{1F600}"`, `KitchenSink`'s
`'\u{2603}'` and `InvisibleCharacters`' `'\u{00e9}'`. `InvisibleCharacters`'
boundary line now writes U+00A1 and U+D7FF as themselves, so it still
tests the printable range's edges. The two probes are back as they were
written. Upstream's parser has the same limit (compiler-common#34, already
filed), and stock gren-format's `main` keeps elm-format's rule: this needs
the fork's parser.

All eleven gates pass: `run` 2,304 pass, 42 diverge, 360 skip; `fmt` moves no
Core and its 387 fixture pairs reproduce; `fmt-fuzz` passes its four fuzzers.
`beam` failed with the others only on `interop/otp-state-machine`'s timer
line, the flake under load the register already has, and passed alone.


## F21 · D601's mechanism, and ways to keep every spelling — **REVIEWED 2026-10-06: D** (D602, §F22)

Gilbert, on §F20: he does not like that D601 changes what an author wrote in a
multi-line string. This section says what D601 does and where it changes
text. It then gives the ways to change nothing the author wrote. Nothing in
it is built; it waits for his review.

### What D601 does

1. **The parser** (compiler-common `43d1069`). `Compiler.Parse.String`'s
   `char` and `string` note, for each character they decode, whether it was
   spelled `\u{...}`. When a literal ends with at least one such character,
   they push `{ start, codes }` onto `Context.escapes`: the literal's start
   position, and the *set* of code points it spelled that way, each once. The
   AST still holds only the decoded value.
2. **The formatter** (gren-format-lib `6d4458e`). It builds its printing tree
   from the decoded values exactly as before, so a printable code point is
   written as itself. Then `Formatter.Logical.Escapes.keepEscapes` looks up
   each literal's leaf by its start. In that leaf's text,
   `LiteralFormat.respellEscapes` rewrites **every** occurrence of each code
   point in the set as `\u{HEX}`. It copies the escapes already in the text
   whole.

The set is used, rather than the place of each escape, because of how a
multi-line string is read. The parser reads its content whole, then
`trimRight`s it, then strips each line's indentation. An index into the text
as read does not survive into the value, and I chose the set to avoid
tracking that. That choice is the cause of the concern.

### Where it changes what was written

Measured with the fork as built at `55e94ffb`, in a multi-line string unless
the row says otherwise:

| written | after `geng fmt` | why |
|---|---|---|
| `e\u{0301}` on one line, `e` + a raw U+0301 on another | both `e\u{0301}` | the set is per literal, not per place |
| the same two in a single-line string | both `e\u{0301}` | the same |
| `\u{fe0f}` | `\u{FE0F}` | hex is upper-cased; the digits are not recorded |
| `\u{0009}` | `\u{0009}` | kept |
| `a\u{0020}` at the end of the content | `a` | the parser's `trimRight` takes it out of the value, so the formatter never sees it |
| `\u{000d}`, single-line | `\r` | a named escape wins, #9 |

Before D601, all of these were rewritten as well: every printable escape
became the character. So the first row is new with D601. Rows 3–6 come from
the parser handing over decoded values (compiler-common#34), and D601 did
not change them.

**A parser defect, found on the way:** `\u{000A}` in a multi-line string is
refused, with "Multi-line string lines are not indented equally". The
indentation check runs on the decoded text, in which the escape has become a
line break with nothing before it. `geng make` should be checked against the
same source before this is written up. The same check would let `\u{0020}`
pass as indentation.

### Alternatives

**A · Record each escape's place, not the set.** The parser records the
position of each escaped character in the *value*: for a single-line literal
its index, for a multi-line one its line and its index within that line. Each
is shifted by the same `trimRight` and indentation strip the value goes
through. An escape that falls in what is stripped is dropped, as its
character is. The formatter walks a leaf's text counting decoded code points,
where one escape in the text is one code point. It respells exactly the
recorded ones. This fixes rows 1 and 2. Rows 3 and 6 stay as they are. It
stays inside the D601 design, and is the smallest change. The parser's
bookkeeping is the delicate part: the strip has to be mirrored exactly, or an
index lands on the wrong character, silently.

**B · Record the literal's source text, and write it back.** When a literal
contains a `\`, the parser keeps the slice of source it was read from
(`getChompedString`). For a literal without one, the source and the decoded
value already agree. The formatter writes a literal from its source text,
changing only what a rule demands:

- a raw invisible character becomes its escape, as now;
- a multi-line string's lines are re-indented, with the indentation stripped
  from the source lines, as the parser strips it from the value;
- CRLF line ends become LF.

Every spelling the author chose survives: a lowercase hex digit,
`\u{000d}` beside `\r`, an escaped character beside a raw one, a trailing
`\u{0020}`. It fixes rows 1 to 4. Row 6 too, if wanted, and that is a choice,
since #9 currently says a named escape wins. For the fork this answers
compiler-common#34 outright, and it replaces `Context.escapes` and
`Formatter.Logical.Escapes` rather than adding to them. Re-indenting from
source is the work. The formatter would read raw lines, and both parsers'
indentation rules would have to agree on what is stripped. The `\u{000A}`
defect above would have to be decided first, since B writes the escape back.

**C · Keep the set, but per line in a multi-line string.** The parser
records `(line, codes)`. This shrinks row 1's reach to one line, but does not
remove it, and leaves row 2. Listed only to rule it out: it still changes
text an author wrote.

**D · Leave literal contents alone entirely.** A literal is written exactly
as its source, quotes and escapes included, with only a multi-line string
re-indented, as #9 already does for floats. This needs B's source text and
is simpler than B, since it has no per-character rule. It gives up the rule
that turns a pasted no-break space or zero-width space into an escape.
§F20's measurements say nothing about how often that rule fires, and the
fixtures pin it (`InvisibleCharacters`' `pastedFromElsewhere`).

### Recommendation

**B.** It is the only one that keeps every spelling, including the case of
the digits, which A cannot keep. It replaces D601's mechanism rather than
patching it. It also keeps the no-break-space rule that D gives up. If B's
re-indentation proves fragile, A fixes the stated concern with less work, and
D601's tables stay as they are.


## F22 · Literals are left as written, both parsers read one multi-line rule, and direction controls are refused — **DONE 2026-10-06** (D602, D603, D604)

Gilbert, on §F21: D sounds the best, since it is the clearest rule an author
can be given, and the reason written against it may come from a decision
made under other circumstances. It did. This section is the analysis of D
that followed, the three decisions he took from it, and how each was built.

### Where the invisible-character rule came from

elm-format, and gren-format after it, are handed each literal as a decoded
value. Once `\u{00A0}` and a pasted no-break space arrive as the same thing,
the formatter has to invent a spelling for every character, and "a printable
character as itself, an invisible one as an escape" is the least surprising
way to invent one. gren-format-lib's divergence #9 says so: integers and
string escapes are rewritten "because the parser hands it a decoded value
rather than the source text", while a float, whose text the parser keeps, is
printed as written, which #9 calls a considered choice. #35 (2026-09-04,
U+3000 exempted) and #36 (D601) were both decided inside that forced choice.
Neither asked whether the formatter should choose a spelling at all, because
it had to. #35's own example is D's argument: `gren-tui`'s spinner frames
stop being readable once they are escaped.

### What the rule protects, measured

- **It rarely fires on real code.** Over the 1,003 `.geng` and `.gren` files
  in `corpus/`, `packages/`, `bench/` and `vendor/`, with the formatter's
  fixtures left out, there are 38,850 literals. The rule would rewrite 21 raw
  code points in them, all in one file, gren-toml's
  `tests/src/Literals.geng`, where they are a TOML test's deliberate input.
  Most of that code has been through a formatter with this rule, so the count
  cannot say how often a character is pasted in. It says the rule mostly
  meets authors who meant it.
- **Comments were never covered.** A zero-width space, a no-break space and
  U+202E RIGHT-TO-LEFT OVERRIDE in a comment pass through `geng fmt`
  unchanged, and a comment is where Trojan Source puts its overrides (D604).
- **It applies only to code someone formats.**

### What `geng fmt` does to multi-line strings today

The two parsers read a multi-line string by different rules, and the
formatter's check of its own output (`Compiler.Ast.Compare`) reads both sides
with `compiler-common`, so it cannot see where they differ. Measured with the
fork at `55e94ffb`, the value `geng make` compiles, and what
`compiler-common` makes of the same source as `geng fmt` shows it:

| | source | `geng make` | `compiler-common` |
|---|---|---|---|
| A | `"""` at column 5, lines `one` and `  two` at column 5 | `"one\n  two"` | the same |
| B | `"""` at column 5, `one` 4 columns deeper, then `two` 2 deeper | `"one\ntwo"`: the first line sets the indentation, and `two` loses its 2 | `"    one\n  two"` |
| C | content and closing `"""` at column 1 (compiler-common#20) | `"one\ntwo"` | refused, "not indented equally" |
| D | a blank first line, then `one` | `"\n    one\n    "`: nothing is stripped, the closing line's indentation included | `"\none"` |
| D′ | D, moved 2 columns by `geng fmt` | `"\n  one\n  "` becomes `"\n    one\n    "` | unchanged |
| E | `one` and two spaces, `two`, a blank line | `"one  \ntwo\n"`; **after `geng fmt`, `"one  \ntwo"`** | `"one  \ntwo"` |
| F | `one\u{0020}` | `"one "`; **after `geng fmt`, `"one"`** | `"one"` |
| G | `one\u{000A}two` | `"one\ntwo"` | refused, so `geng fmt` refuses the file |

**So `geng fmt` changes what a program computes** in E and F, and in D′. The
Haskell parser measures the indentation from the first content line on the
raw source, and removes only the final line break. `compiler-common`
measures it from the opening `"""`'s column, which upstream says is the
intended rule (compiler-common#20, closed as a syntax change), on the decoded
text, and then `trimRight`s the whole string. The trim and G's refusal are
written up for upstream as
`docs/upstream/compiler-common-multiline-string-ending.md`, against stock
`gren` 0.6.6 and `compiler-common` 3.0.0, not filed. Stock has no formatter
of its own, so there it is a disagreement only a tool built on
`compiler-common` reaches.

### D602 · The formatter writes every literal as its source text

**D602 (Gilbert, 2026-10-06): a string, multi-line string or character
literal, in an expression or a pattern, and a number literal, is written
exactly as the author wrote it.** The formatter moves a multi-line string's
lines with it and changes nothing else between the quotes. It supersedes
D601. The rule an author is given is that `geng fmt` never respells a
literal.

- **The parser keeps each literal's text**, as it already keeps an
  integer's (`lit.text`). This is what compiler-common#34 asks for. D601's
  `Context.escapes` (compiler-common `43d1069`) is taken out, and
  `Formatter.Logical.Escapes` with it.
- **Single-line strings and characters are written verbatim.**
  `"\u{000d}"` is no longer `"\r"`, `\u{001b}` keeps its lower case, an
  unneeded `\"` in a multi-line string stays, a raw tab in a single-line
  string stays a tab, and a pasted no-break space stays raw.
- **Hex integers too** (Gilbert): `0xff` stays `0xff`, as a float already
  keeps its spelling (#9).
- **A multi-line string's lines move by the distance its opening `"""`
  moved**, by adding or removing leading spaces only. Under D603 the
  indentation moves with the quotes, so no move can change a value. Today's
  formatter rewrites each line from the decoded value, which is how E, F and
  D′ above change.
- **What goes away** in gren-format-lib: most of
  `Formatter/Logical/LiteralFormat.geng` (523 lines: the escapers, the
  printable-character tables, `respellEscapes`, `hexLiteral`) and all of
  `Formatter/Logical/Escapes.geng` (133). `Compiler.Ast.Compare`, which
  compares decoded values, stays as it is.
- **Divergences:** #35 and #36 have nothing left to describe and are
  retired. #9 becomes "every literal keeps its spelling".

Seven of the formatter's 387 fixture pairs rewrite a literal today, and
under D602 each keeps what it was given: `D09VerbatimLiterals`,
`D35IdeographicSpace`, `D36KeptEscapes`, `InvisibleCharacters` (with
`pastedFromElsewhere`), `NonPrintableEscapes`, `MultilineStringContent` and
`MultilineStringControlChars`.

#### D602 built, 2026-10-06

- **`compiler-common`**: `CharLiteral`, `StringLiteral`, `PChr` and `PStr`
  carry `{ value, text }`, the text being the literal as written, taken by
  `Parser.mapChompedString` where each is parsed. D601's `Context.escapes` is
  taken out, and `Context.geng` is as it was before it. A raw line break in a
  single-line string or a character is now refused, as the Haskell parser
  refuses it: `compiler-common` had taken one (a CRLF in `"..."` became
  `"\n"`), and the formatter wrote such a string as a multi-line one, which
  respelled it. Stock `compiler-common` 3.0.0 accepts all three shapes,
  and `docs/upstream/compiler-common-raw-line-break-in-string.md` says so,
  not filed. Its suite pins the text of an escaped character, string and
  multi-line string, and the refusal, and passes 428 (424 before), on node
  and on the BEAM; two of its tests had expected the raw line break to be
  read.
- **gren-format-lib**: `InsertExpressions` and `InsertPatterns` write each
  literal's text, hex integers included. A multi-line string's leaf holds its
  lines with the indentation of its opening quotes' column taken off
  (`LiteralFormat.multilineContentLines`, the one function left in
  `LiteralFormat`), so the renderer writes them at the new column; a pattern's
  multi-line string gets the same leaf, where it had been written as a
  single-line one. `Formatter.Logical.Escapes` is deleted, and with it the
  escapers, the printable-character tables, `hexLiteral` and `intToHex`.
  `Compiler.Ast.Compare` compares a literal's value, and a hex literal's text
  exactly, since the formatter no longer changes it. The JSON dump carries
  each literal's `text`. Divergence #9 now says every literal keeps its
  spelling, #35 and #36 are retired as #8 is, and their fixtures' cases are
  in `D09VerbatimLiterals`.
- **The other consumers**: gren-coverage-node renders a literal pattern or
  expression as its text, where it re-quoted the value. gren-format's own
  sources match these constructors with `_` and are unchanged.

Eight fixtures had pinned a rewrite: `NonPrintableEscapes`,
`InvisibleCharacters`, `HexLiteralDigits`, `HexLiteralLarge`,
`MultilineStringContent`, `MultilineStringControlChars`,
`D09VerbatimLiterals` and `D35IdeographicSpace`. Each `.formatted.geng` was
regenerated, and every difference from the old one is a literal coming back as
its `.dirty.geng` wrote it: lower-case hex digits in escapes and literals,
`\u{000d}` beside `\r`, a raw zero-width joiner, a raw no-break space, and
`\"` in a multi-line string. gren-format-lib's suite passes 392: the 13 hex
unit tests are gone, seven for `multilineContentLines` are new, and #35's
entry is retired. `corpus-check.py`: the same 513 of 592 published files
format cleanly, with the same 79 refused.

### D603 · One rule for a multi-line string, in both parsers

**D603 (Gilbert, 2026-10-06): a multi-line string's indentation is the column
of its opening `"""`, and the closing `"""` is in the same column. It is
measured on the raw source, so an escape is never indentation and never a
line break. Only the closing line is removed, never the content's trailing
whitespace.** It is upstream's intended rule, with the ending the Haskell
parser already has, and both parsers change to it (D86).

Under it, A is `"one\n  two"`, B keeps its relative indentation as
`"    one\n  two"`, C is refused, D and D′ are both `"\none"`, E is
`"one  \ntwo\n"`, F is `"one "`, and G is `"one\ntwo"`.

**What it changes:** of the 237 multi-line strings in `corpus/`,
`packages/`, `bench/` and `vendor/`, simulated by both rules, 229 have the
same value and none is refused. The 8 that differ are four gren-format-lib
fixtures, each in its dirty and its formatted file, which use shapes B and D
on purpose: `MultilineStringCommentBackwardPipeBinop`,
`MultilineStringCommentBinopPrecedence`,
`MultilineStringCommentBackwardPipeSeed` and
`MultilineStringTrailingLineComment`. No program's value changes.

#### D603 built, 2026-10-06

- **The Haskell parser** (`compiler/src/Parse/String.hs`):
  `dropIndentationThenMultiString` takes the indentation from the opening
  quotes' column, where `countLeadingWhiteSpaceThenMultiString` took it from
  the first line. A line with fewer spaces is refused unless it is blank, and
  closing quotes anywhere but the opening ones' column are refused, both as
  the new `StringMultilineMisaligned` ("MISALIGNED MULTILINE STRING"). The
  ending is unchanged: the line break before the closing quotes. Closing
  quotes written after content on the same line, which this parser took, are
  now refused, as `compiler-common` already refused them.
  `tests/Parse/MultilineStringSpec.hs` pinned the first-line rule and the
  inline closing quotes. It is rewritten for D603, and the suite passes 414
  examples.
- **`compiler-common`** (`Compiler/Parse/String.geng`): `multiLineString`
  reads each line's indentation as raw spaces (`lineIndentation`) while the
  content is read, so an escape is never indentation and never a line break.
  It drops only the final line break (`dropClosingLine`) where it
  `trimRight`ed the content. The check that the closing quotes are in the
  opening ones' column is as it was. Its suite passes 424, on node and on the
  BEAM.

Measured with both built, every shape above has one value under `geng make`
and under `geng fmt`, and formatting keeps it: A `"one\n  two"`, B
`"    one\n  two"`, D and D′ `"\none"`, E `"one  \ntwo\n"`, F `"one "`, G
`"one\ntwo"`, an empty string `""`, and a short blank line kept as an empty
one. C, closing quotes right of the opening ones, and closing quotes after
content are refused by both. `geng fmt` still rewrites G's `\u{000A}` as a
raw line break, with the same value; D602 is what keeps it.

`accept/multiline-string-indentation` holds nine shapes on every target.
Stock diverges on `deeper` and `blankFirst`, by its first-line rule, which
the case's `divergence.txt` records. `reject/multiline-string-misaligned`
holds C, behind the `multiline-quote-indentation` feature, since stock
compiles it. `fmt.py`: 800 sources parse and format with their Core
unchanged, and the 387 fixture pairs reproduce, the four whose values
`geng make` changes included, since `geng fmt` already read them by the
quote-column rule.

**gren-format-lib's own suite had not run since its manifest became a
`geng.toml`** (gren-format-lib `e9bac85`). `tests/` was still a stock Gren
application, so `run-tests.sh` could not load the library and ran the app it
had built on 2026-09-08, which looked for `.dirty.gren` fixtures that are
`.geng` now. The test app is now a Geng application (`tests/geng.toml`, its
two modules `.geng`, `main` a `Task`), and `run-tests.sh` builds it with the
fork as `gren-format/build.sh` builds the CLI. Its hex unit tests no longer
compiled: `hexLiteral` takes the literal's text now (`m1b-int.md` §I16), and
five `intToHex` rows are past a 32-bit `Int` (D2), so those five are dropped
and the others give text. With D603, 399 pass.

**Real packages.** `corpus-check.py` over the 592 `.gren` files of published
packages in `~/prj/gren-format-preview/pkgs`, with the CLI built from these
sources: 513 format cleanly, and no formatter failure. 79 do not parse: 75 for
syntax Geng retired (`case … of`, `Sub`), and 4 for D603's rule, each a
string whose lines start in column 1 under quotes further right,
`gren-pretty-expressive`'s `Costs.gren` and `OCamlExamples.gren` (the shape
of compiler-common#20), `gren-i18next`'s `Tests.gren` and
`gren-html-autodropdown`'s example `View.gren`. `compiler-common`'s check is
the one it had, so `geng fmt` refused these four before D603 too. What D603
changes is that `geng make` refuses them as well.

### D604 · Direction controls are refused written raw

**D604 (Gilbert, 2026-10-06): both parsers refuse U+202A–U+202E (LRE, RLE,
PDF, LRO, RLO) and U+2066–U+2069 (LRI, RLI, FSI, PDI) written raw in a
string, a character or a comment, doc comments included. In a literal the
escape is accepted. The error names the code point and gives the `\u{...}`
spelling.** It is the set Rust refuses by default.

These are the characters that change the order text is *displayed* in, and
one left open inside a literal or a comment keeps reordering what follows it
on the line. That is Trojan Source (Boucher and Anderson, 2021,
CVE-2021-42574): a line that shows `if accessLevel /= "user" then -- check
if admin` can be read by the compiler as a comparison with a longer string.
Right-to-left text written as letters, with no controls, is untouched, and
the three marks U+200E, U+200F and U+061C, which cannot reorder a run, are
left alone. A no-break or zero-width space is a different hazard, an
accidental bug rather than hidden code, and under D602 nothing checks for one.

#### D604 built, 2026-10-06

- **The Haskell parser**: `Parse.Primitives.bidiControl` reads the nine code
  points at a position from their UTF-8 bytes (E2 80 AA to AE, E2 81 A6 to A9).
  The single-line and multi-line string scanners, the character scanner, line
  and block comments and doc comments each check it where they take an
  ordinary character, and refuse with `StringBidiControl`, `CharBidiControl`
  or the `Space` error `HasBidiControl`. All three are reported as
  "DIRECTION CONTROL CHARACTER", naming the code point and saying to write it
  as `\u{...}` in a literal, or to take it out of a comment, which has no
  escape. `tests/Parse/BidiControlSpec.hs` holds a string, a multi-line string
  and a character refused, and the escape and a right-to-left mark accepted:
  419 examples pass.
- **`compiler-common`**: `Space.isBidiControl` and `firstBidiControl`.
  `String`'s `coreParser` refuses one as `BidiControl`, and line and block
  comments and `Declaration.docParser` refuse a comment holding one. Its suite
  pins each, and the escape, the mark and Hebrew letters accepted: 436 pass.

`reject/bidi-control-in-literal` holds a string with U+202E and U+2066, the
shape of Trojan Source's own example, and `reject/bidi-control-in-comment` a
comment with U+2067, both behind the `bidi-controls-refused` feature, since
stock compiles them. `accept/bidi-control-escape` holds all nine escaped, the
three marks, and Hebrew and Arabic letters written raw, on every target, stock
included. Of the 2,450 `.geng` and `.gren` files in the corpus, `packages/`,
`bench/`, `vendor/` and the published packages, none but those two cases holds
one raw, so D604 refuses nothing that was there.

The error's snippet shows the line as written, so a terminal displays the
snippet reordered too. The caret is placed by column and is right; the line
above it is what the controls make of it. Showing the line with the control
escaped would be clearer, and is not built.

### What is left

In this order, since D602's re-indentation relies on D603:

1. ~~**D603**~~, built (above).
2. ~~**D602**~~, built (above).
3. ~~**D604**~~, built (above).

Nothing of §F22 is left but the snippet above, which is registered.

## F23 · An alias's pattern is written bare — **DONE 2026-11-04**

`gren-format-lib`'s `aliasBaseNeedsParens` put parens around any constructor
or `Int` literal before `as`, and around a record field's aliased value,
because upstream's parser of July 2026 refused `Nothing as whole`, `0 as n`
and `Just n as whole` (compiler-common#31) and read `{ b = Just 1 as whole }`
with the alias outside the record. The fork's parser never had #31
(`scripts/upstream-seen.tsv`, d8dedc6), and reading compiler-common 4.2.0 and
4.2.1's fixes (0441fc4, 2a647b6) measured the rest: every bare form, at the
top of a branch and inside parentheses, arrays, records and a lambda's
argument, parses in the fork's parser and in the compiler, and gives the same
Core as its parenthesized form. `p as a as b` does not parse in either.

So on the `geng` branch (802435b) an alias's pattern takes parens only when it
is an alias itself, and a record field's value takes none; the payload and
argument rule stays, since `Ctor pat as name` is `(Ctor pat) as name` by the
grammar. Of the formatter's 387 fixture pairs, seven outputs change, each on
its alias line, and the two fixtures that pinned the parens are renamed
`AliasPatternIntBare` and `AliasPatternZeroArgCtorBare`. Three lines of
formatted source change: `Os.Path`, `Protobuf.Encode` and
`gren-civil-time`'s `Civil.Date` (b9f46b0). The eighteen gates pass,
`fmt-fuzz`'s comment in every gap among them.

## F24 · Comment groups in a list, and three bugs an audit of Geng's syntax found — **DONE 2026-12-07** (Dnene127)

ohnotype's wishlist (its `docs/geng-wishlist.md`) asked two things of `geng
fmt`: that an exposing list follow `@docs` order, and that a list keep the blank
lines between groups of items headed by comments. Gilbert kept exposing lists
alphabetical and took the second, with "lots of idempotency checking and
fuzzing, as it's really easy to introduce a bug here". The fuzzing found one
bug, then an audit of every piece of syntax Geng added to the formatter, asked
for because of it, found two more, and a third the new generator found was not
Geng syntax at all.

### Dnene127 · In a list, a comment on a row of its own after an item gets a blank row above it

In a list (`[ ]`, a literal or a pattern), one blank line goes above a comment
on a line of its own after an item, or above a run of them, before `]` too.
Records, paren lists and exposing lists keep their rows. It is rule C5's one
exception ("a blank line never separates the parts of one expression") and in
lists it closes elm-format divergence #25, since elm-format adds the same blank
line.

It is decided from the comments' stored roles (`CommentRole`, decided once in
`Comments.geng`), never from the author's blank lines, so a list written with
none gets them and one written with three gets one. `commentBracketListBox`
pushes a blank line before a comment entry that follows an item entry; an entry
is a comment on a line of its own exactly when it is not glued into an item, so
a comment after `[`, one trailing an item and one leading the next item after
its `,` are untouched. That is the whole change: about thirty lines in
`MakeRenderBox.geng`.

Alternatives not taken: keeping the author's blank lines (a format would then
depend on whitespace, which `fuzz-whitespace.py` holds it never does, and two
authors' spellings of one list would stay different), and the rule in records
too (a record's fields are not a sequence, and no wishlist item asked).

Ten fixture outputs gain the blank line, each above an own-row comment in a
list, and `BracketComments/ListCommentGroups` pins the rule: written tight,
written with three blank lines, a run of comments, before `]`, and records and
paren lists untouched. `formatterRules.md` §"Blank lines around comments",
`commentHandling.md`'s C5, `elmFormatComparison.md` #25 and the D22 and D25
fixtures' prose say so.

### The fuzzer's run-order check, and what it was hiding

`fuzz-idempotency.py --run N` and `--mix-pairs` write several comments at one
gap, marked `¤1`…`¤n`, and hold the output to keeping them in order. Inside an
exposing list that check is wrong: `SortSymbols` sorts the names and a comment
travels with its name, so `exposing (b, ¤1 a)` correctly comes back with `¤1`
first. The run over the whole corpus reported 109 findings for `--run 2`, 109
for `--run 3` and 204 for `--mix-pairs`, most of them this. It was never a
regression from Gren: stock gren-format, under the same check, reorders the
same way, and the check had simply never been run over an exposing fixture's
dirty half with a run in it.

`sorting_explains_reorder` now allows a reorder only when every marker is
inside an exposing list's parentheses or the import block, which `SortSymbols`
sorts the same way, and no two markers written glued together (nothing but
spaces between them) have changed order: a run moves as a unit (R5) even when
its owner moves. Two comments at two gaps (`--pairs`) found the import half,
`import {- ¤1 -} Delta` above a run leading `import Charlie`; a comment glued in
front of an import, which stock Gren accepts and Geng refuses (D685), is one
more row the block must count. The same change is in
`~/prj/gren-format/gren-format-lib` (the exposing half its 92d17b3), where the
import fixtures' 64 pairs findings, 54 of them `LeadingGluedComment`'s, go to
none, and `commentAlgorithm.md` §10 says what the oracle allows. A run glued
together and swapped, and any reorder outside the two, still fail.

### The constraint context's `)` was guessed

With the false positives gone, what was left in the Geng suites was
`Classes/`: `( Eq x` ⏎ `, Ord y {- one` ⏎ `two -} -- three` ⏎ `) =>` put `--
three` after the `)`, and the next format moved it again. The parser recorded
no position for a context's `)`, and `InsertTypes.makeContextNodes` guessed it
at the start of the row below the last constraint, so a comment glued after a
multi-line `-}` on that row sorted past it. compiler-common's `Type.context` now
keeps the position after its `)` (`contextClose : Maybe Position` on an
annotation, a value's signature and an instance; `Nothing` for one constraint
without parentheses, and for no context), and the formatter reads it where it
guessed. `(Eq x, Ord y {- c -}) => x` kept its comment past the `=>` the same
way, and now keeps it inside. Five parser tests (`Classes`, "Where the
context's ) is") and the `Classes/ContextCommentRun` fixture pin it; the old
app fails the fixture.

### The audit

The Geng syntax `geng fmt` handles, new since Gren: constraint contexts,
classes and instances, attributes (`@derive`, `@capability`, `@inline`,
`@candidate`, `@measure`, `@affine`), refinements and `taken`/`moved`, the
expression annotation `(e : T)`, `meant`, variants' doc comments, `prim` and
externs. Each has its fixture suite (`Classes/`, `Attributes/`,
`ExpressionAnnotation/`, `Refinements/`, `Meant/`, `VariantDoc/`); the audit ran
every probe the library has over the six: one comment per gap, runs of two and
three, every ordered pair and triple of kinds at one gap, two comments at two
gaps, decision stability with and without runs, whitespace stretch and indent,
and the predicate audit. It read the synthesized anchors and each construct's
layouts by hand too.

**A variant's doc comment moved with the spaces before it.** Only the
whitespace probes found it. `variantDocText` moved a doc's later rows left by
the column the `{-|` was written at, so writing it further right moved the
body. It now re-indents them as a block comment's are: the least-indented row
goes four columns in, under the text after `{-| `, and the rest keep their
indent relative to it. `VariantDoc/VariantDocLayout`'s "over two lines" now
sits under the text, not under the `{-|`; nothing else changes.

**`gen-random.py` wrote none of `meant`, `@measure` or a variant's doc**, so
the generator had no chance at the last bug. It writes all three now, each from
a random stream of its own so the old seeds' modules are unchanged
(`GENERATOR.md`): `meant` on one row or broken, `@measure` on a signed value,
and docs of one to three rows at random indents, on the separator's row or
below it.

**A lambda ended on the next row.** That generator, 3,000 seeds, found four
failures, one formatting twice to two outputs and three that threw an author's
break away. None was in Geng's syntax: with their signatures removed, stock
gren-format formats all four and `geng fmt` did not. `[ \a -> y` ⏎ `, 1` ⏎
`]` was joined to one row. D366 (compiler-common 719ee27, 2026-09-19) made a
lambda a block, parsed by `lambdaParser`, which took its end position after
`function`'s trailing `skip spaceParser`; stock Gren parsed it as a term, whose
end is taken before. So a lambda followed by a `,` on the next row ended on
that row, and every list, record or update with a lambda item looked written on
one row. `if`, `when`, `let` and `meant` record the same ends in both. A lambda
now ends where its body does; a parser test that fails on the old parser pins
it, and `CoreExpressions/LambdaItemRows` (array, record, update, call
argument, lambda last) formats byte for byte as stock gren-format does.

### What was measured

- **The old app, the whole corpus, before the fuzzer fix:** one comment per
  gap clean but for the 38 compiler-common#35 entries the baseline still
  forgave, which the fork's 93a3752 had fixed on 11-22 and no run had removed.
  `--run 2` 109 findings, `--run 3` 109, `--mix-pairs` 204, `--pairs` 621 (66
  fixture-kind lines, every one in an exposing list or the imports),
  decision stability with runs 14 probes (all `ConstraintAuthorBreaks`), the
  whitespace probes one fixture each (`VariantDocLayout`). The comment matrix,
  108,564 cells, and its runs, 179,433, passed.
- **The new app over the six Geng suites:** one comment, runs of two and three,
  pairs and triples of kinds, two gaps, stability with and without runs,
  whitespace stretch and indent, the predicate audit: no finding.
- **The new app, the whole corpus:** one comment per gap clean, and the baseline
  rewritten empty (1,027 s at `-j 12`). `--run 2` and `--run 3`, 109
  findings each with the old app and the old check: none (1,772 s and 1,761 s
  at `-j 6`). The import fixtures' pairs, the 33 fixtures the old pairs run
  named: none.
- **The new app, the rest of the whole corpus (2026-12-08, `-j 6`):** the run
  that finished after the commit, every probe over all 800 fixtures.
  `--mix-pairs` none (4,897 s), `--pairs` none (8,308 s; 621 with the old
  app and the old check), decision stability none, with runs none (1,648 s;
  14 with the old app), whitespace stretch and indent none (93 s and 215 s),
  the predicate audit clean. The syntax matrix 3,146 cells, its comment axis
  108,340 of 108,564 and its runs 179,209 of 179,433 ok, none failing; the
  224 skipped in each are cells whose commented source does not parse.
- **`gen-random.py`:** 3,000 seeds with the new constructs found the four lambda
  seeds; with the lambda fixed, 10,000 seeds (200000–209999) are clean. Against
  the old app, `--diff-against` over 20,000 seeds (500000–519999) finds 1,525
  modules whose output moved, every one attributed: 1,320 a variant doc's rows,
  129 blank lines in a list, 66 a lambda item kept on its rows, 10 two of these;
  every one of the 131 blank lines added sits inside `[ ]` above a comment. Two
  seeds the old app formatted to two different outputs format to one.
- **`geng fmt` over this repository:** fourteen sources move, by 138 blank
  lines above comments in lists and nothing else; they are reformatted in the
  commit after this one. Every corpus case and fixture pair holds.
- **The gates:** all twenty pass: `fmt-fuzz` and `suites` alone first, the
  other eighteen on nene and gmktec7 together (5,833 s); `run`'s
  `geng-c-windows` part, which gmktec7's mirror has no toolchain for, run
  here, with its two known divergences.
- **Tests:** compiler-common 542 (536 before; five for `contextClose`, one for a
  lambda's end, which fails on the old parser), the library 403 (400 before;
  `ListCommentGroups`, `ContextCommentRun`, `LambdaItemRows`), the CLI 91.

### The gate

`fmt-fuzz` missed the constraint bug for two reasons: it fuzzed four of the six
Geng suites, and it never wrote a run. It now fuzzes all six, adds `--run 2`,
`--mix-pairs` and both whitespace modes over them, and its `gen-random.py`
seeds write `meant`, `@measure` and variant docs. At `-j 10` on nene it took
792 s, all eight passing, of which the run, pair and whitespace steps are 366
s; with the old app the run and pair steps fail on `Classes/` and the
whitespace steps on `VariantDoc/`.

Commits: compiler-common 7fbe40a, gren-format-lib `geng` 6e16e8a,
gren-format `geng` 5cffb7a; in `~/prj/gren-format/gren-format-lib`, the check's
exposing half 92d17b3 and its import half e678022. This repository's fourteen
reformatted sources are the commit after this section's.

## F25 · A commit of an unformatted source is refused — **DONE 2026-12-31** (Dgmk159)

`Inline.geng` was committed unformatted, and only the nightly run said so
(`m4-self-host.md` §SH109). Gilbert asked for a hook before a commit, which must
leave the formatter's own fixtures alone.

**Dgmk159: `.githooks/pre-commit` checks and changes nothing.** It runs
`harness/fmt.py --staged`, which reads each staged `.geng` file **as it is
staged**, and refuses the commit with the `geng fmt` command to run. A hook that
formatted and staged again would commit what was left unstaged on purpose.

- **What it leaves alone** is what check 6 does, by the same function (`held`):
  `corpus/`, both `tests/testfiles/`, `std/format/example/`, the templates, and
  `std/test`'s one old file. The hook, the commit gate and the nightly run have
  one list.
- **The compiler it asks is `compiler/app`**: a released one may not read this
  branch's syntax. With none built it says so and lets the commit by, since
  `gates.py --changed` looks again. A source it cannot read is refused, with the
  parser's report.
- **It is turned on in each clone**, by `git config core.hooksPath .githooks`,
  which git leaves to the clone's owner. It is on in gmktec7's alone, to see how
  it goes. `git commit --no-verify` passes it over once.

**Held by** `harness/test_fmt_staged.py`, eight cases run through git in a
repository of their own, in 1.3 s: `fmt.py`'s eighth check.

## F26 · The formatter is built with the released geng-diff — **DONE 2026-12-31** (Dgmk160)

`tools/format` and `std/format/tests` took `github.com/gilramir/geng-diff` from
`vendor/` by a `[sources]` path, written when it became a repository of its own
and had no tag to download (releasing.md §RL21.8). `v0.1.0` is published now, so
both take it by its range, and their `geng.lock` pins the tag's commit. The gates
over them test `geng fmt`, with the `geng-diff` anyone else gets, and a clone
builds the CLI without `scripts/vendor.sh`. A machine's first build with each
compiler version needs the network.
