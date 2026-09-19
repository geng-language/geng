# `compiler-common` accepts a type declaration's head continued in column 1

**Repository:** `gren-lang/compiler-common`
**Found against:** `gren` 0.6.6, `gren-lang/compiler-common` 3.0.0, `gren-lang/core` 7.4.2, node 22
**Reproduction:** in https://github.com/gilramir/gren-bug-reports, `2026-09-19-type-head-column-one`; `./run.sh` prints the table below.
**Filed:** not yet filed.

## Summary

`gren make` refuses a `type` or `type alias` declaration whose head continues on
a later row in column 1:

```gren
type Foo
a
    = Foo a
```

```
-- UNFINISHED CUSTOM TYPE ----------------------------------------- src/Probe.gren

I am partway through parsing a custom type, but I got stuck here:

4| type Foo
           ^
I was expecting to see a type variable or an equals sign next.
```

`compiler-common`'s `Compiler.Parse.Module.parser` accepts it. A tool built on
`compiler-common` therefore passes a file the compiler rejects. A formatter that
reparses its own output as a check has no way to see that it wrote one.

## Reproduction

`./run.sh` asks both parsers about four modules:

| case | `gren make` | `compiler-common` |
|---|---|---|
| `type Foo` / `    a` / `    = Foo a` | accepts | accepts |
| `type Foo` / `a` / `    = Foo a` | rejects | accepts |
| `type Foo -- c` / `a` / `    = Foo a` | rejects | accepts |
| `type alias Bar` / `a =` / `    Maybe a` | rejects | accepts |

The third case is the one that turns up in practice. A `--` comment after the
type's name ends the row, so the variable has to go on the next row. Written in
column 1 there, `compiler-common` reads it as the type's variable, and
`gren make` reads a head with no variable followed by a new declaration.

## The fix

`typeArgLoopParser` in `Compiler/Parse/Declaration.gren` reads each variable,
and the `=`, without the indentation check that `variantParser` makes before a
variant's payload. The same check before each one refuses all three:

```diff
 typeArgLoopParser vars =
-    Parser.oneOf
+    Parser.succeed identity
+        |> Parser.skip (Parser.mapError (\_ -> IndentationError) Space.checkIndent)
+        |> Parser.keep
+            (Parser.oneOf
                 [ Parser.succeed (Parser.Done vars)
                 ...
                 ]
+            )
```

`gren make` refuses the `=` in column 1 as well (`type Foo a` over `= Foo a`),
and the check covers it, because the `=` is read by the same loop.
