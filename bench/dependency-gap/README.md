# What a dependency set has to carry, and what carries it anyway

Two programs written to make a *missing* dependency visible, and the answer they
gave: it isn't visible, and §J10 of `docs/m1a-js-on-core.md` explains why for
each of them. They are here because the reasoning only counts if someone tried.

**This is a record of a question that no longer has two sides.** It was asked of
two pipelines disagreeing, and §J18 retired the one that disagreed:
`Generate.FromCore` is gone, and so is `harness/deps-gap.py`, which is what
turned the answer into a check. The programs still compile and still print what
they printed, so they stay — a dependency the emitter needs and the linker does
not record is still a way for a program to break, and these are the two smallest
programs that would show it.

`Generate.FromCore` builds a definition's dependency set from the Core body. Two
names the emitted JavaScript uses are not in the Core:

- `src/Unboxed.gren` — a one-constructor, one-field type is `Can.Unbox`, and
  under `--optimize` an unapplied constructor *is* `Basics.identity`. The
  constructor has to appear unapplied for the reference to be emitted at all:
  `Wrapper 1` is compiled to `1`.
- `src/Chars.gren` — a character is a one-character string wrapped by
  `_Utils_chr` in dev mode, so a literal one costs the whole
  `gren-lang/kernel:Utils` chunk. *Not since 2026-09-12: a `Char` is a
  codepoint (C8, `m1b-str.md` §T12), a character literal is a number, and it
  reaches no kernel module at all. The program is kept as written, because what
  it was evidence about is a dependency the emitter needs and the linker does
  not record, and the way to stop being an example of that is exactly what
  happened to it.*

*And the recipe below no longer runs, for a reason that has nothing to do with
either program: this project's `gren.json` names the **published**
`gren-lang/core` 7.4.2, and the fork cannot compile it — `Basics` there declares
`number` as a type variable, which D144's `Num` class replaced. Building these
two against the fork needs the five `local:` paths the fork's own `gren.json`
uses. Tried 2026-09-12 and not fixed: a bench project pinned to a `core` the
fork rejects is a thing to decide about rather than to patch in passing, and
nothing depends on these two programs running.*

Each program is the smallest one that names the thing and, as far as a
`main : String` on the node platform allows, nothing else that would reach it.

## Running them

From this directory, with the fork built (`devbox run build` in
`vendor/gren-lang/compiler`):

```bash
export GREN_BIN=../../vendor/gren-lang/compiler/gren
APP=../../vendor/gren-lang/compiler/app

node $APP make Unboxed --output=out --optimize && node out
node $APP make Chars   --output=out              && node out
```

`1,2,3` and `x`.

## What they showed

Both run, and both ran before `Generate.FromCore` recorded either dependency —
which is the result, not a disappointment:

- **`Basics.identity` was never missing.** A definition that names an unboxed
  constructor depends on the constructor, the constructor's node is an
  `Opt.Box`, and `Generate.JavaScript` pulls `Basics.identity` in when it emits
  one. The route is structural, so no program can lose it.
- **the kernel `Utils` module was never missing *here*.** Replace `'x'` with
  `"x"` and the emitted JavaScript still defines `_Utils_chr`: every program
  that links `core` reaches that chunk through equality, comparison or append.
  That is a fact about these programs and not about the compiler, so the
  dependency is recorded anyway — the emitter names `_Utils_chr` and something
  has to say so.

Both were recorded by `Generate.FromCore.need`, which is what made the two
dependency sets comparable at all: `harness/deps-gap.py` could assert an equality
outside four listed cases rather than report a difference nobody had read. With
one pipeline the equality has nothing to hold between, and what carries these two
names now is `Core.Program.link` — an unboxed constructor's `Basics.identity`
through `Generate.CoreJS.Expression.ctorDefinition`, and the kernel `Utils`
chunk through the edges C16 puts in the linker's input.
