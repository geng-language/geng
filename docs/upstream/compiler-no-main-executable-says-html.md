# An executable with no `main` is refused as an HTML file

**Repository:** `gren-lang/compiler`
**Found against:** `gren` 0.6.6; `main` at d225285b has the same code
**Status:** not yet filed

## Summary

`gren make Main --output=out` in a `node` project, where `Main` has no `main`,
prints a report about HTML:

| project | output | what the report says | expected |
|---|---|---|---|
| `platform: node` | an executable | "When producing an HTML file, I require that the given file has a `main` value. That way I have something to show on screen!", and an example with `Html.text` | that an executable needs a `main`, and an example that runs on node |

## Reproduction

In a `node` application whose `src/Main.gren` has no `main`:

```gren
module Main exposing (two)


two : Int
two =
    2
```

```console
$ gren make Main --output=out
-- NO MAIN ---------------------------------------------------------------------

When producing an HTML file, I require that the given file has a `main` value.
That way I have something to show on screen!
```

## Cause

`terminal/Make.hs`: the executable and the HTML page both ask `hasOneMain`,
whose one error, `Exit.MakeNoMain`, has only the text for HTML.

## Fix

Give `MakeNoMain` what was being made, and a text for each.
