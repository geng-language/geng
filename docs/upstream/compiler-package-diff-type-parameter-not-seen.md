# `gren package diff` does not see a type parameter added or removed

**Repository:** `gren-lang/compiler`
**Found against:** `gren` 0.6.6; `main` at d225285b has the same code
**Status:** not yet filed

## Summary

A custom type that gains or loses a type parameter breaks everyone who writes
the type, since `Thing a` and `Thing` are not interchangeable. When no
constructor's arguments show it, and no exposed value names the type,
`gren package diff` says nothing changed:

| published | now | `gren package diff` | expected |
|---|---|---|---|
| `type Thing a = Red \| Blue` | `type Thing = Red \| Blue` | "No API changes detected, so this is a PATCH change." | a MAJOR change |

`gren package bump` and `validate` use the same comparison, by the code; they
were not run on stock Gren.

## Reproduction

A package whose 1.0.0 is tagged with this module:

```gren
module Thing exposing (Thing(..), one)

{-| Words.

@docs Thing, one

-}


{-| T. -}
type Thing a
    = Red
    | Blue


{-| One. -}
one : Int
one =
    1
```

Take the `a` off `type Thing a`, and:

```console
$ gren package diff 1.0.0
No API changes detected, so this is a PATCH change.
```

## Cause

`isEquivalentUnion` (`builder/src/Deps/Diff.hs`) compares the constructors'
names and arguments. The types' variables are compared only inside `equiv`,
once for each argument of each constructor, so a type whose constructors have
none, or that is exposed without its constructors, is never asked.

## Fix

Also compare the number of variables:

```haskell
isEquivalentUnion (Docs.Union oldComment oldVars oldCtors) (Docs.Union newComment newVars newCtors) =
  length oldVars == length newVars
    && length oldCtors == length newCtors
```

## Beside it

`gren package diff` prints a type with no parameters with a space too many,
`type Thing ` when its constructors are not exposed. `unionToDoc`
(`terminal/Package/Diff.hs`) joins the name to an `hsep` of no variables with
`<+>`, which puts the space there. `D.hsep (map D.fromName (name : tvars))`,
as `aliasToDoc` has it, does not.
