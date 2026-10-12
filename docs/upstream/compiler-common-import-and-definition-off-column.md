# `compiler-common` accepts an `import`, or a definition under its annotation, at any column

**Repository:** `gren-lang/compiler-common`
**Found against:** `gren` 0.6.6, `gren-lang/compiler-common` 3.0.0 (and `main`
at `e4d61ec`), `gren-lang/core` 7.6.0, `gren-lang/node` 6.2.0, node 22
**Reproduction:** `~/prj/gren-bug-reports/2026-10-12-import-and-definition-off-column`
**Filed:** not yet. It follows up
[compiler-common#37](https://github.com/gren-lang/compiler-common/issues/37),
closed by `4d2d37f`, which holds a declaration's head to column 1 and neither
an `import` nor the definition under an annotation.

## Summary

The Haskell-based compiler holds an `import` to column 1, and the definition
under a type annotation to the column of the annotation's name. The new parser
holds neither. It takes an `import` at any column, after the module line or
after another import, and a definition at any column under its annotation, at
the top level or in a `let`. So it also takes either one after a block comment
on the same row, which puts it off its column.

| module, after `module M exposing (..)` | `gren make` | `compiler-common` |
|---|---|---|
| `import Dict` | compiles | parses |
| `␣␣import Dict` | TOO MUCH INDENTATION | **parses** |
| `import Dict` ⏎ `␣␣␣import Set` | UNFINISHED IMPORT | **parses** |
| `{- c -} import Dict` | TOO MUCH INDENTATION | **parses** |
| `bar : a -> a` ⏎ `bar x =` ⏎ `␣␣␣␣x` | compiles | parses |
| `bar : a -> a` ⏎ `␣␣bar x =` ⏎ `␣␣␣␣x` | EXPECTING DEFINITION | **parses** |
| `bar : a -> a` ⏎ `{- c -} bar x =` ⏎ `␣␣␣␣x` | EXPECTING DEFINITION | **parses** |
| in a `let`: `x : a` ⏎ `{- c -} x =` | PROBLEM IN DEFINITION | **parses** |

When the annotation's type ends in a type name, `bar : Int` ⏎ `{- c -} bar =`,
the parser reads `Int bar` as one type and refuses the module, with
`InvalidCharacter`; 4d2d37f's test "Should fail if impl doesn't start at col 1"
pins that. A type that ends in a type variable or an arrow stops there, and the
definition is taken from any column.

A formatter built on the parser then writes each at its column, and the module
it writes compiles where the one it read did not, which is #37's consequence
again.

## Reproduction

`./run.sh` builds and runs `src/Main.gren` under `devbox`, which provides
`gren` 0.6.6 and node 22. Each row hands a module to
`Compiler.Parse.Module.parser` and prints whether it parses:

```
import at column 1	parses
import at column 3	parses
second import at column 4	parses
import after a block comment	parses
declaration at column 3	parses
definition under its annotation	parses
definition at column 3 under its annotation	parses
definition after a block comment	parses
let definition after a block comment	parses
```

On `main` at `e4d61ec` the fifth row is refused with `ExpectedColumnOne`, and
the others are the same. The `gren make` column was taken from the same modules
as `src/Main.gren` of an application.

## Fix

For an import, check the column where the `import` keyword starts, as 4d2d37f's
`checkStartOfLine` does for a declaration. For a definition, in
`letDefNamedParser`, where the second name is compared with the annotation's,
compare its column with the annotation name's too.
