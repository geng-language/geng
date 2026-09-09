# The conformance corpus

One suite that every Geng backend must pass, so that "supported platform" has a
definition rather than a vibe. `DESIGN.md` §8.

## Why it exists before the fork does

Two of these tests are not about Geng at all — they pin properties of **stock
Gren** that Geng design decisions depend on. `DESIGN.md` §9 argues the baseline
is only trustworthy if it predates the fork, so entries are recorded against a
stated stock compiler version and re-checked when that version moves.

## Layout

| Path | Meaning |
|---|---|
| `reject/<name>/` | Must **fail** to compile. |
| `accept/<name>/` | Must compile and run; output compared across every backend. |

A case is source and expectations, not a project: `src/`, `case.json`,
`expected.txt`, and an optional `divergence.txt`. The harness generates the
project shell around it, so the package pins live in one place
(`harness/run.py`) rather than once per case, and so an accept case's source
stays free of any platform package — the BEAM and native targets have no
`gren.json` to pin.

`harness/README.md` has the full layout, the `case.json` keys, and what a
`divergence.txt` means.

## Running it

```bash
./harness/run.py                     # every target this machine can run
./harness/run.py -t stock-gren -j 8
```

## Entries

The table is the index; each case's `case.json` says what decision it backs.

| Case | Backs | State against stock Gren |
|---|---|---|
| `reject/polymorphic-recursion` | D9 | rejected, error text recorded |
| `reject/main-bad-type` | C19, D85 | rejected, error text recorded |
| `reject/main-bad-flags` | C19, D85 | rejected, error text recorded |
| `reject/main-in-a-cycle` | C19, D85 | rejected, error text recorded |
| `reject/class-third-party` | `classes.md` §8.3, §8.4 | rejected — but as a parse error, since `class` is an ordinary identifier there |
| `reject/higher-kinded-class` | `classes.md` §5, §8.3 | rejected — likewise |
| `reject/instance-third-party` | `classes.md` §8.3, §8.4, §8.5 | rejected — likewise, `instance` being an ordinary identifier |
| `reject/constraint-unknown-class` | D111 | rejected — likewise, `=>` not being in its type grammar |
| `accept/int-division-by-zero` | A3 | passes |
| `accept/int-remainder-by-zero` | A3 | diverges — `NaN` in an `Int` |
| `accept/int-mod-by-zero` | A3 | diverges — crashes, and exits 0 |
| `accept/pow-negative-exponent` | A7 | diverges — `0.5` and `Infinity` in an `Int` |
| `accept/int-wrapping` | D2, A6 | diverges — `Int` is a double |
| `accept/float-eq-total` | A2 | diverges — `Ord Float` is not antisymmetric |
| `accept/float-nan-dict-key` | A2 | diverges — a NaN key makes `Dict` lose entries it still lists |
| `accept/eq-at-a-primitive` | `classes.md` §2.1, D142 | passes — the five primitive `Eq` instances, `Char`'s dev-mode box included |
| `accept/char-astral` | C8 | passes |
| `accept/char-fromcode-invalid` | C8 | skipped — needs `char-fromcode-maybe`, an M1b signature change |
| `accept/char-predicates-ascii` | U2 | passes |
| `accept/string-literal-codepoints` | C8 | diverges — a `\u{FFFF}` literal comes out as a surrogate pair |
| `accept/string-compare-codepoint-order` | D8 | diverges — `compare` orders UTF-16 code units |
| `accept/string-case-mapping` | U2 | diverges — JS case mapping, not `unicode.md`'s |
| `accept/string-trim-whitespace` | U2 | diverges — JS `WhiteSpace`, not `White_Space` |
| `accept/identifier-keyword-prefix` | D86 | passes |
| `accept/partial-application` | C3 | passes |
| `accept/pattern-shapes` | C4 | passes |
| `accept/bracket-release-on-failure` | D57 | skipped on stock — `Task.bracket` is the fork's `core` |
| `accept/bracket-nested` | D57 | skipped on stock — `Task.bracket` is the fork's `core` |
| `accept/concurrent-cancel-waits` | D107 | skipped on stock — `Task.bracket` is the fork's `core` |
| `accept/task-race` | D109, D110 | skipped on stock — `Task.race` does not exist there |

The three class cases are the first whose `expected.txt` is recorded for
`geng-hs` alone. Stock Gren rejects all three, which is what the corpus asks of
every target, but it rejects them in the parser for a reason that has nothing to
do with what they are testing, so there is no stock wording worth pinning.

Nine of the twenty-one accept cases diverge, which is the point: they are the
M1b work list written as tests that change colour when the work lands. Most of
the nine are not design divergences at all but stock defects, filed in
`docs/upstream/`.

### The four `Task` cases

**Back D57, D107, D109 and D110**, and they are the first cases that are an
**effect** rather than a value. A case is normally `module Case exposing (results)`, a pure array the
runner prints; `Task.bracket`'s release handler is a `Task Never {}` and has
nothing it can contribute to a result, so what these two assert is the order of
the lines a task writes. `case.json` says `"shape": "task"` and the case exposes
`run : (String -> Task Never {}) -> Task Never {}`, taking the writer as an
argument because `Console.write` (`docs/portable-core.md` P1) does not exist
yet and every runtime spells the stand-in differently
(`docs/m1b-bracket.md` §E5, D105).

They are also the first cases stock Gren is skipped on for a reason other than
an unwritten feature: `Task.bracket` is in the **fork's** `core`, which the
`geng-*` targets now compile against and `stock-gren` does not (§E4, D104).

`concurrent-cancel-waits` is the third, and the one that constrains how the
other two may be written. `Task.concurrent` answers only once the children it
cancelled have released (D107), which is a **happens-before edge** and is
specified; the order two *running* children's effects reach the world is an
**interleaving**, which P7 and §N7.3 forbid the corpus asserting on. The case
keeps to the first by having exactly one child that writes anything. It is also
the one place the corpus uses an API the design deletes — `Process.sleep`, as a
structural fence for "still running" — because `core` has no other way to say
it (`docs/m1b-bracket.md` §E13).

`task-race` uses the same two fences and the same one-writer discipline, and
pins the guarantee from both sides: a section where the winner **failed** — a
deadline, which is what `race` is for — and one where it **succeeded**. Either
way the loser has released before the caller is told anything. A `race` that
cancelled on only one of the two outcomes passes exactly one of those sections.

`accept/identifier-keyword-prefix` is the odd one, and worth saying why it is
here. It passes on stock and always did — stock's frontend is the Haskell one.
It is in the corpus because Geng has a *second* frontend, the Gren parser
`geng fmt` reads with (D86), and that one rejected all four of the case's
top-level names. Nothing else in the corpus is aimed at a divergence between
two of the fork's own halves; `harness/fmt.py` is what catches those, and this
case is the part of that finding a corpus can hold (`docs/m1a-fmt.md` §F10).

### The three `reject/main-*` cases

**Back C19 and D85.** Verified against **stock `gren 0.6.6`**, whose wording
they record, and against the fork.

They are the only user-facing rejections the *old* pipeline owned.
`Optimize.Module` made all three on its way to building a graph — a `main` the
platform cannot run (`BAD MAIN TYPE`), a `Platform.Program` whose flags cannot
come from JavaScript (`BAD FLAGS`), and a `main` inside a recursive group
(`BAD MAIN`) — so retiring that pipeline had to move them somewhere that is
about the question rather than about the graph. These three cases are what says
the wording did not move with them; `Nitpick.Main` is where they went, reading
the one classification of `main` that `Core.Lower.Module.mainOf` states (C19).

`main-in-a-cycle` is the subtle one. Canonicalization rejects a cycle of plain
values on its own, so the check is only reachable through a cycle of
*functions*, which is legal Gren — `main s = helper s` and `helper s = main s`.
Its `main` also has a type no platform can run, so the case pins the *order* of
two rejections as much as either one.

### `reject/polymorphic-recursion`

**Backs D9.** Verified against **stock `gren 0.6.6`**.

Full monomorphization terminates only if the set of type instantiations
reachable from a monomorphic root is finite, and polymorphic recursion is
exactly what makes it infinite — `depth` would need instances at `Nested a`,
`Nested (Array a)`, `Nested (Array (Array a))`, without end.

Gren rejects it **even with a full type annotation**: the recursive occurrence
is typed monomorphically, as in textbook Hindley–Milner. This matches
`constrainRecursiveDefs` (`compiler/src/Type/Constrain/Expression.hs:478`),
where an annotated definition's body is checked against rigid skolems that its
own recursive occurrence shares.

**This is a property of the current type system, not a permanent fact.**
`SEED.md` anticipates syntax changes; if any of them admits polymorphic
recursion, higher-rank types, or first-class polymorphism, layer 2 of
`DESIGN.md` §3.3 silently stops terminating and collapses back to witness
passing everywhere. This test is how we find out loudly instead.
