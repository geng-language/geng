# `compiler-common` parses `a-1` as `a` applied to `-1`, which `gren make` subtracts

**Repository:** `gren-lang/compiler-common`
**Found against:** `gren` 0.6.6, `gren-lang/compiler-common` 4.2.1 (`11a4cb8`), `gren-lang/core` 7.6.1, `gren-lang/node` 6.2.0, node 22
**Reproduction:** https://github.com/gilramir/gren-bug-reports/tree/main/2026-11-22-minus-without-space-before
**Filed:** [compiler-common#54](https://github.com/gren-lang/compiler-common/issues/54), 2026-12-03.

`gren make` reads `a-1` as `a - 1`, but `Compiler.Parse.Declaration.parser`
reads it as a call of `a` with the argument `-1`. So do `(a)-1` and `f a-1`.
A tool built on `compiler-common`, a formatter, then writes the call back as
`a -1`: the program it prints is not the one it read, and it says nothing.

## Reproduction

Each row is an expression, the body of `x =`, given to
`Compiler.Parse.Declaration.parser`, and the tree it built: a call as
`call(f; args)`, an operator as `(left op right)`, a negation as `neg(e)`.
The last line is what `gren make` made of `a-1` with `a = 5`.

```
a - 1	(a - 1)
a -1	call(a; neg(1))
a-1	call(a; neg(1))
(a)-1	call(a; neg(1))
f a-1	call(f; a, neg(1))
gren make: a-1 = 4
```

| Source | `gren make` | `compiler-common` |
|---|---|---|
| `a - 1` | `a - 1` | `a - 1` |
| `a -1` | `a (-1)` | `a (-1)` |
| `a-1` | `a - 1` | `a (-1)` |
| `(a)-1` | `a - 1` | `a (-1)` |
| `f a-1` | `f a - 1` | `f a (-1)` |

## Cause

`gren make`'s parser (`compiler/src/Parse/Expression.hs`, the `-` case of
the operator loop) takes a `-` as a negation when a space is before it and
none after. `argOrOperatorLoop` in `src/Compiler/Parse/Expression.gren`
checks only that no space follows it (`operator.end.col == pos.col`, the
row check added for compiler-common#35).

## Fix

Negate only when the `-` is also not tight against what is before it: the
operator's start is past the end of the last term or argument parsed
(`state.currentArgs`' last, else `state.currentTerm`). Otherwise it is
subtraction, as when a space follows.
