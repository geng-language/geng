# `geng fmt` — the brief

Status: **no decision taken.** This is the brief that goes before one, in the
shape `m1a-js-on-core.md` §J6, §J7, §J9, §J11, §J12 and §J14 took: what is
already there, what was measured, and what is actually being asked. Three
questions are open at the end; two of them would become `DESIGN.md` decisions
and one is a harness change.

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

**It parses everything.** 34 of 34 formatted with no error. The Gren parser in
`compiler-common` accepts every source file the Haskell parser accepts. This is
the acceptance half of §F5's question, and today the answer is that the two
parsers agree.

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

## F3 · Integrated or standalone — **PROPOSED: integrated, and D62 already says so**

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

## F4 · Vendoring — **PROPOSED: an owner column in the pins file**

`scripts/vendor.sh` clones `https://github.com/gren-lang/$repo.git`, and
`vendor-pins.tsv` is `repo <TAB> fork point <TAB> backup remote`. Neither fits.

There is also a semantic difference worth not papering over. For `compiler` and
`compiler-common`, the pinned commit is **a fork point on gren-lang's `main`**
and `gilramir` is a *backup* of work that exists nowhere else. For
`gren-format` and `gren-format-lib`, `gilramir` **is** origin and there is no
upstream to fork from — so the same third column would mean the opposite thing
in the same file.

Smallest honest change: an **owner column**, defaulting to `gren-lang`, and a
row whose owner is `gilramir` pins a commit on that repo's own `main` with no
backup column (origin is the backup). `scripts/vendor.sh` interpolates the owner
into the clone URL and skips the fork-point ancestry check where there is no
upstream.

---

## F5 · Two parsers is a second accepted duplication — **the real question**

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

## F6 · `harness/fmt.py` — **PROPOSED: the formatter's gate is Core identity**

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

§F2 is that gate, run once by hand, passing: **19 of 19 golden items unchanged
across 18 changed files.**

What it does not cover, and should be said rather than discovered: the corpus is
34 files of deliberately odd source. `gren-format-lib`'s own tests are 424 files
and `gren-format-preview` has a `test-packages` tool that formats every published
Gren package. Those stay where they are — this gate is about *Geng's* two
parsers agreeing, not about the formatter being correct, which is the
formatter's own repository's job.

---

## F7 · What is being asked

Three decisions, none taken here.

1. **`geng fmt` is a subcommand of the one binary, and is not compiler-enforced**
   (§F3). This is D62 restated precisely rather than a new decision — but the
   distinction between *shipped* and *enforced* is not written down anywhere and
   the question came up, so it should be. `gren-format` stays a separate tool
   for stock Gren.
2. **The two parsers are an accepted duplication until M2** (§F5), recorded
   beside C11 as the second one, with §F6 as the reason it is affordable.
   This is the one that deserves a `DESIGN.md` number.
3. **`harness/fmt.py` joins `run.py`, `core-golden.py` and `repl.py` as a gate**
   (§F6), with Core identity as its criterion.

And two pieces of work that follow from D62 as already written, needing no new
decision: `--check` (S4 requires it, it does not exist), and resolving
`--remove-unused-imports` against "zero options" (§F3).
