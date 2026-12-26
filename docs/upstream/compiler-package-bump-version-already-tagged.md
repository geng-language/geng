# `gren package bump` can move to a version that is already tagged

**Repository:** `gren-lang/compiler`
**Found against:** `gren` 0.6.6
**Status:** not yet filed

## Summary

`bump` checks that the version in `gren.json` is one that some release may
follow. It does not check that the version it moves to is a new one:

| tagged | in `gren.json` | the change | `gren package bump` | expected |
|---|---|---|---|---|
| 1.0.0, 1.1.0 | 1.0.0 | MINOR | "Version changed to 1.1.0!" | not 1.1.0, which is already a release |

A MAJOR change does the same by the code: with 1.0.0 and 2.0.0 tagged, it
moves from 1.0.0 to 2.0.0. That one was not run.

## Reproduction

A package `example/thing` at 1.0.0, tagged `1.0.0`:

```gren
module Thing exposing (one)

{-| Words.

@docs one

-}


{-| One. -}
one : Int
one =
    1
```

Add a second value and its `@docs`, set the version to 1.1.0, commit, and tag
it `1.1.0`. Push both tags. Then set `"version"` back to `"1.0.0"`, as an
older checkout has it, and:

```console
$ gren package bump
Version changed to 1.1.0!
```

## Cause

`Deps.Package.bumpPossibilities` pairs each version with the ones that may
follow it: 1.0.0 may be followed by 1.0.1, and 1.1.0 by 1.2.0. `Package.Bump`
keeps only the first of each pair, so it learns that something may follow
1.0.0, and then adds whatever the change asks for. `Package.Validate` looks
the pair up whole.

## Fix

In `suggestVersion`, look for `newVersion` among the known versions, and
refuse as `BumpUnexpectedVersion` does when it is there.
