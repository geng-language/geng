# `"\u{FFFF}"` compiles to two wrong characters

**Repository:** `gren-lang/compiler`
**Found against:** `gren` 0.6.6, node 22
**Not filed:** already open as
[compiler#384](https://github.com/gren-lang/compiler/issues/384), which names
the same two comparisons and the same fix. Written before that was known; kept
because `corpus/accept/string-literal-codepoints` needs an explanation.

## Summary

A `\u{...}` escape for U+FFFF is emitted as the two-character JavaScript string
`'\uD7FF\uDFFF'` instead of `'\uFFFF'`. The program gets a string of length two
whose characters are U+D7FF and U+DFFF — neither of which is the character that
was written, and U+D7FF is not a surrogate at all, so the pair is not even a
malformed encoding of something. Every other code point is correct, on both
sides of the boundary.

It is silent: no warning, no error, and the string keeps working as a string.

## Reproduction

```gren
module Main exposing (probe)


probe : Array String
probe =
    [ "\u{FFFD}", "\u{FFFE}", "\u{FFFF}", "\u{10000}", "\u{D800}", "A\tB" ]
```

Counting code points with `String.toArray >> Array.map Char.toCode`:

| literal | expected | actual |
|---|---|---|
| `"\u{FFFD}"` | `65533` | `65533` |
| `"\u{FFFE}"` | `65534` | `65534` |
| `"\u{FFFF}"` | `65535` | **`55295+57343`** |
| `"\u{10000}"` | `65536` | `65536` |
| `"\u{10FFFF}"` | `1114111` | `1114111` |

The generated JavaScript shows it directly — this is the array above, compiled:

```js
[ '\uFFFD', '\uFFFE', '\uD7FF\uDFFF', '\uD800\uDC00', '\uD800', 'A\tB' ]
```

The third entry should be `'\uFFFF'`.

## Cause

`compiler/src/Gren/String.hs`:

```haskell
        CodePoint code ->
          if code < 0xFFFF
            then do
              writeCode mba offset code
              …
            else do
              let (hi, lo) = divMod (code - 0x10000) 0x400
              writeCode mba (offset) (hi + 0xD800)
              writeCode mba (offset + 6) (lo + 0xDC00)
              …
```

The surrogate-pair path is for astral code points, which begin at U+10000, but
the test admits U+FFFF as well. For `code == 0xFFFF` the subtraction is
negative: `divMod (-1) 0x400` is `(-1, 1023)`, giving `hi + 0xD800 == 0xD7FF`
and `lo + 0xDC00 == 0xDFFF`.

`chunkToWidth` in the same module draws the boundary in the same place, so the
allocation and the write agree and no memory is corrupted — the two characters
written are exactly the two the code asks for.

## Suggested fix

Compare against the first astral code point, in both places:

```haskell
chunkToWidth (CodePoint c) = if c < 0x10000 then 6 else 12
```

```haskell
        CodePoint code ->
          if code < 0x10000
```

## A related question

`eatEscape`/`eatUnicode` accept a lone surrogate: `"\u{D800}"` compiles to
`'\uD800'` and the program holds an unpaired surrogate, as the last row of the
array above shows. Whether that should be rejected at parse time is a separate
question from this one, and a larger one — a language decision rather than an
off-by-one.
