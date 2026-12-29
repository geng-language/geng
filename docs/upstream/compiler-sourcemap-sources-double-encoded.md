# `--sourcemaps` encodes every non-ASCII character of the sources twice

**Repository:** `gren-lang/compiler`
**Found against:** `gren` 0.6.6 (and `main` at `d225285`)
**Reproduction:** https://github.com/gilramir/gren-bug-reports/tree/main/2026-12-19-sourcemap-sources-double-encoded
**Filed:** [compiler#408](https://github.com/gren-lang/compiler/issues/408), 2026-12-20.

## Summary

A source map's `sourcesContent` holds each module's text with every
non-ASCII character encoded twice: a module whose string literal is
`"café"` is shown in a debugger as `"cafÃ©"`, and an emoji as four
characters.

## Reproduction

`./run.sh` builds a one-line browser program with `--sourcemaps`, then prints
that line from the file and from the map's `sourcesContent`:

```
$ gren make Main --sourcemaps --output=out.js
in the file:         Html.text "café"
in the map:          Html.text "cafÃ©"
```

## Why

The module's text is read as bytes, turned into a `String` the wrong way,
and then written out as UTF-8. Take `é`, which UTF-8 stores as two bytes,
`0xC3 0xA9`:

1. `gatherSources` in `terminal/Make.hs` reads the module's file, so `é`
   is the two bytes `0xC3 0xA9`.
2. It turns those bytes into a `String` with
   `Data.ByteString.Char8.unpack`. That function does not decode UTF-8: it
   makes one `Char` from each byte. So the `String` holds two characters,
   U+00C3 (`Ã`) and U+00A9 (`©`), where the file has one.
3. `Json.Encode.chars` writes the `String` into the map as UTF-8, which is
   right for a real `String`, but now it encodes `Ã` and `©`, each as two
   bytes of its own.

The map ends up with `Ã©` where the file has `é`. A character of three or
four bytes, such as an emoji, turns into three or four characters the same
way.

## Fix

Decode the bytes as UTF-8 instead of unpacking them, for example with
`Data.ByteString.UTF8.toString`, from `utf8-string`, which the compiler
already depends on:

```haskell
   in Map.map Data.ByteString.UTF8.toString mappedModules
```

Found porting the source map to Geng (geng-lang `m4-self-host.md` §SH16).
The fork has that fix.
