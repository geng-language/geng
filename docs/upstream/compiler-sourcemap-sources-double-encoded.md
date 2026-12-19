# `--sourcemaps` encodes every non-ASCII character of the sources twice

**Repository:** `gren-lang/compiler`
**Found against:** `gren` 0.6.6 (and `main` at `d225285`)
**Reproduction:** https://github.com/gilramir/gren-bug-reports/tree/main/2026-12-19-sourcemap-sources-double-encoded
**Filed:** not yet.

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

`gatherSources` in `terminal/Make.hs` turns each module's bytes into a
`String` with `Data.ByteString.Char8.unpack`, one `Char` a byte, and
`Json.Encode.chars` writes that `String` back out as UTF-8. So each byte of
a multi-byte character becomes a character of its own, encoded again.

## Fix

Decode the bytes as UTF-8 instead of unpacking them, for example with
`Data.ByteString.UTF8.toString`, from `utf8-string`, which the compiler
already depends on:

```haskell
   in Map.map Data.ByteString.UTF8.toString mappedModules
```

Found porting the source map to Geng (geng-lang `m4-self-host.md` §SH16).
The fork has that fix.
