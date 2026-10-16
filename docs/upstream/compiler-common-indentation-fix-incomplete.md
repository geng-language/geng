# `compiler-common` measures a body and its arguments from the wrong column

**Repository:** `gren-lang/compiler-common`
**Found against:** `gren` 0.6.6, `gren-lang/compiler-common` `main` at
`d8dedc6`, `gren-lang/core` 7.6.0, `gren-lang/node` 6.2.0, node 22
**Reproduction:** in https://github.com/gilramir/gren-bug-reports, `2026-10-16-body-and-argument-columns`
**Filed:** not yet. It follows up
[compiler-common#14](https://github.com/gren-lang/compiler-common/issues/14),
closed by `37df278`.

## Summary

`37df278` accepts an argument at its function's column, and refuses a body
that is not to the right of the definition or the branch it belongs to. It
measures both from the wrong column, so it still refuses three layouts `gren
make` compiles and accepts four `gren make` refuses.

The Haskell-based compiler measures both from the column where the `let`'s
definitions, or the `when`'s branches, begin (`withIndent` in
`Parse/Expression.hs`): a body, and every argument in it, must be to the right
of that column. `37df278` sets the indentation to the body's own column, so an
argument on a later row left of the body's first term is refused, even when it
is to the right of the definition. And it checks the body against the column
where the definition's row begins, so a definition written on the `let`'s own
row may have its body at or left of its name. A destructuring definition's
body is not checked at all.

| module | `gren make` | `compiler-common` |
|---|---|---|
| `t =` ⏎ `␣␣␣␣add 1` ⏎ `␣␣2` | compiles | **refused** |
| in a `let`: `b =` ⏎ `␣␣␣␣add 1` ⏎ `␣␣2` | compiles | **refused** |
| in a `when`: `Just q ->` ⏎ `␣␣␣␣add q` ⏎ `␣␣2` | compiles | **refused** |
| `let a =` ⏎ `␣␣␣␣1`, the `1` under the `a` | UNFINISHED DEFINITION | **parses** |
| `let a =` ⏎ `␣␣1`, the `1` left of the `a` | UNFINISHED DEFINITION | **parses** |
| in a `let`: `{ a } =` ⏎ `{ a = 1 }`, left of the `{` | UNFINISHED DEFINITION | **parses** |
| `let { a } =` ⏎ `␣␣␣␣{ a = 1 }`, under the `{` | UNFINISHED DEFINITION | **parses** |

In every row the second line is indented from the first line's start, as
the cells show. The first three rows were refused before `37df278` as well.

## Reproduction

`./run.sh` fetches `compiler-common` at `d8dedc6` and builds and runs
`src/Main.gren` under `devbox`. Each row hands a module to
`Compiler.Parse.Module.parser`, beside what `gren make` did with the same
module:

```
	gren make	compiler-common
argument left of its function, top level	compiles	refused
argument left of its function, in a let	compiles	refused
argument left of its function, in a branch	compiles	refused
body at its name's column, on the let's row	refuses	parses
body left of its name, on the let's row	refuses	parses
destructuring's body left of its pattern	refuses	parses
destructuring's body at its pattern's column	refuses	parses
```

## Fix

Hold a body, and every argument in it, to the column the definitions or the
branches begin at, as `withIndent` does:

- in `parser`, drop `indentationBumped`'s `scopeIndentToLineStart` around a
  call whose head is a variable, which is what made #14's layout fail, and
  check its arguments with `checkIndent`; `checkIndentAtLeastEqual` is then
  not needed, since a function that begins its row is to the right of the
  definition, and so is an argument under it;
- in `letDefNamedParser` and `whenBranchParser`, drop the body's
  `scopeIndentToCurrentColumn`, and in `letDefNamedParser` check that the body
  begins to the right of the definition's name, `var.start.col`, rather than
  of the row's start;
- in `letDefDestructParser`, check the body against the pattern's column.

Done this way, every row above parses or is refused as `gren make` has it,
while #14's layouts still parse and `37df278`'s three new refusals are still refused.
