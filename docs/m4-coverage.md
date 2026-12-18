# Coverage in the Geng toolset: a plan

Status: plan (2026-11-08). Nothing moves yet; Gilbert asked for the plan
and said the move can wait. **After 0.1.0** (Gilbert, 2026-12-17, on nene,
asked why `tools/coverage` is not a user's tool): until then the coverage
tool stays in `tools/`, a Node-only tool of this tree, as `tools/format` is.

Gilbert, 2026-11-08: bring coverage into the `geng` toolset, beside
`geng profile` and the new `geng checks` (`m4-proof-report.md`, Dnene20).
The three answer one reviewer's three questions: where the time goes, what
the tests ran, and what the checker showed.

## CV1 · What there is

- **`geng profile Main -- args`** (`docs/user/profile.md`, D1004) is a
  command of the compiler: it builds for the native target with
  `--debug-info`, runs under callgrind, and maps instructions to Geng lines
  through the `#line`s the C backend writes (D511).
- **Coverage is a separate tool**, Gilbert's `gren-coverage-node`, ported to
  Geng on its `geng` branch (`m1b-test.md` §TS9.1). It is for the `node`
  runtime only: the program is built with `--sourcemaps`, run under
  `NODE_V8_COVERAGE`, and `join` maps V8's counts through the source map
  onto an index of every function and branch it builds by parsing the
  sources with `compiler-common`. Four states: hit, never, eliminated,
  absent. `render text` and `render lcov`.
- **`harness/coverage.py`** uses it as a survey of what the corpus and the
  suites run (§TS9.2), merging joins region by region.

## CV2 · The shape: `geng coverage`

The same shape as `geng profile`, and `geng checks`:

```
geng coverage Main -- args        # run a program, report what it ran
geng coverage tests/Main          # a test suite is a program like any other
```

text by default, `--json`, `--html DIR`, and `--lcov` for editors and
`genhtml`, which the tool already writes. The four states stay; a single
percentage is not the headline, as for `geng checks` (Dnene20): what is
reachable and never ran comes first.

## CV3 · What moves into the compiler, and what stays

- **The index** of functions and branches comes from the compiler, not a
  second parse. The compiler already knows every definition's span and every
  `when` alternative, and it knows which were eliminated, which the tool now
  infers from a missing mapping. `geng checks` needs the same index for its
  per-definition rows (PR5 takes line ranges from the text), so it is built
  once, for both.
- **The join and the renderers** are Geng code already
  (`Coverage.Index`, `Command.Join`, `Command.RenderText`,
  `Command.RenderLcov`), so they move into the fork's front end as a
  package, as `refine` and `own` are, with no rewrite.
- **The report model is shared** with `geng checks`: a region (module, span,
  definition) with states from either tool, one text renderer, one JSON
  schema, one HTML page. The page made for `geng checks`
  (`bench/proof-report/template.html`) is the start of it.
- **`gren-coverage-node` stays** as it is for stock Gren; nothing here
  changes it on its `main`.

## CV4 · Each target, and what is to be measured

| target | what counts | how it maps to Geng lines | to measure |
|---|---|---|---|
| node | V8's `NODE_V8_COVERAGE`, as now | the source map, as now | nothing new |
| native | gcc's `--coverage` (gcov), or clang's source-based coverage, or callgrind as `profile` | the `#line`s | whether gcov and `llvm-cov` report by `#line` or by the C file; the cost of each against callgrind's ×45 |
| BEAM | OTP's `cover` | the `-file` and line attributes, which `beam.py` holds to real Geng rows (`m2-beam.md`) | whether `cover:analyse` keeps those lines per Geng file |
| browser | V8 coverage through Playwright | the source map | the same as node, run from `browser.py`'s engines |

Branch counts need more than line counts: an alternative on the same line
as its `when` is not told apart by a line. Node's ranges do it today; for
the others the survey says whether the backends' spans are enough or a
counter per alternative has to be emitted.

## CV5 · Coverage and checks together

The reason to put them in one toolset. Joined on the region:

| checks say | coverage says | what it is |
|---|---|---|
| fallback reachable | never ran | **a gap**: values reach it and no test does; the place to write a test or to read closely |
| fallback reachable | ran | tested |
| fallback never runs | never ran | needs no test; the checker covers it |
| fallback never runs | ran | cannot happen; a bug in the checker or the probe |

The first row is the list a reviewer of LLM-written code most wants, and the
fourth is a check on the checker. puritty has both a test corpus (replay,
the unit tests, esctest) and, now, a checks report, so it is the first
place to try it.

## CV6 · Steps, when it is time

1. Survey CV4's open questions on native and BEAM, with numbers.
2. Emit the region index from the compiler; `geng checks` uses it first.
3. Move the join and the renderers into the front end; `geng coverage` on
   node, held to `harness/coverage.py`'s merged report, which must not move.
4. Native and BEAM by what step 1 found.
5. The joined report of CV5, on puritty.
