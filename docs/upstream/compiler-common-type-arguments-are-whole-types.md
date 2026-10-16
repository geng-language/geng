# `compiler-common` parses a type's arguments as whole types, so `Dict String Int -> Int` is `Dict (String (Int -> Int))`

**Repository:** `gren-lang/compiler-common`
**Found against:** `gren` 0.6.6, `gren-lang/compiler-common` `main` at
`d8dedc6` and 3.0.0, `gren-lang/core` 7.6.0, `gren-lang/node` 6.2.0, node 22
**Reproduction:** in https://github.com/gilramir/gren-bug-reports, `2026-10-16-type-arguments-are-whole-types`
**Filed:** not yet. It follows up
[compiler-common#32](https://github.com/gren-lang/compiler-common/issues/32),
closed by `e149122`, which fixed the variant and left the cause.

## Summary

`typeArgsParser` in `Compiler/Parse/Type.gren` reads each argument of a type
application with `expression`, the parser for a whole type. A whole type can
be an application, and an arrow, so the first argument takes everything after
it: `Dict String Int -> Int` is `Dict` given one argument, `String` given one
argument, `Int -> Int`. The annotation in the tree has no arrow at the top.

| annotation | `compiler-common`'s tree | `gren make`'s reading |
|---|---|---|
| `Dict String Int` | `Dict (String Int)` | `Dict` given `String` and `Int` |
| `Dict String Int -> Int` | `Dict (String (Int -> Int))` | `(Dict String Int) -> Int` |
| `Result String Int -> Maybe Int -> Bool` | `Result (String (Int -> Maybe (Int -> Bool)))` | `(Result String Int) -> (Maybe Int) -> Bool` |
| `Maybe Maybe Int` | `Maybe (Maybe Int)` | `Maybe` given two arguments: TOO FEW ARGS |

#32 was this in a custom type, where `Person String Int` is `String` given
`Int`, a single argument. `e149122` makes the variant's argument a `term` and
leaves `typeArgsParser` as it was, so the annotations above are still read so.
The Haskell-based compiler reads each argument with `term` (`chompArgs` in
`Parse/Type.hs`).

## Reproduction

`./run.sh` fetches `compiler-common` at `d8dedc6` and builds and runs
`src/Main.gren` under `devbox`. Each row hands `x : T` to
`Compiler.Parse.Declaration.parser` and prints the tree: `->` in parentheses,
and an application as its head with each argument in brackets.

```
Dict String Int	Dict [String [Int]]
Dict String Int -> Int	Dict [String [(Int -> Int)]]
Result String Int -> Maybe Int -> Bool	Result [String [(Int -> Maybe [(Int -> Bool)])]]
Maybe Maybe Int	Maybe [Maybe [Int]]
Dict String (Int -> Int)	Dict [String [((Int -> Int))]]
```

## Fix

In `typeArgsParser`, keep `term` instead of `expression`.
