# `Char.fromCode` throws a `RangeError` out of range, where its documentation returns U+FFFD

**Repository:** `gren-lang/core`
**Found against:** `gren` 0.6.6, `gren-lang/core` 7.4.2, node 22
**Reproduction:** `2026-09-12-char-fromcode-range`; `./run.sh` prints both halves
of the figure below.
**Filed:** 2026-09-12 as
[core#149](https://github.com/gren-lang/core/issues/149).

## Summary

`Char.fromCode : Int -> Char` is total in its type, and its doc comment says
what a number outside Unicode gets you:

> The full range of unicode is from `0` to `0x10FFFF`. With numbers outside that
> range, you get [the replacement character][fffd].

with `fromCode -1 == '�'` as its own example. It throws instead:
`_Char_fromCode` is `__Utils_chr(String.fromCodePoint(code))`, and
`String.fromCodePoint` raises a `RangeError` below `0` and above `0x10FFFF`.

The documentation is accurate about **Elm**, which the module was derived from —
`elm/core`'s kernel guards the range and returns U+FFFD — and Gren's rewrite to
`String.fromCodePoint` dropped the guard along with the surrogate arithmetic it
replaced. Nothing in the doc comment was changed, so the two have disagreed
since.

## Reproduction

```
> Char.fromCode 65
'A' : Char
> Char.toCode (Char.fromCode 0xD800)
55296 : Int
> Char.fromCode -1
RangeError: Invalid code point -1
> Char.fromCode 0x110000
RangeError: Invalid code point 1114112
```

| expression | documented | actual |
|---|---|---|
| `Char.fromCode 65` | `'A'` | `'A'` |
| `Char.fromCode 0xD800` | *not mentioned* | a `Char` holding a lone surrogate |
| `Char.fromCode -1` | `'\u{FFFD}'` | **`RangeError: Invalid code point -1`** |
| `Char.fromCode 0x110000` | `'\u{FFFD}'` | **`RangeError: Invalid code point 1114112`** |

**In a compiled program the exception is invisible.** The same calls in a
`Node.SimpleProgram`, each line written before the next is built:

```
fromCode 65      = A
fromCode 0xD800  = 55296   (a lone surrogate, and no error)
exit code: 0
```

Two lines are missing, stderr is empty and the exit code is `0`. That half is
two issues that are already open and is not this report — it is only why this is
easy to have and not notice:
[core#142](https://github.com/gren-lang/core/issues/142), an exception raised
after a stream write is swallowed and the scheduler stops for good, which is
exactly the shape here (the throw happens in the task after a write), and
[compiler#385](https://github.com/gren-lang/compiler/issues/385), a crashing
program exits zero.

## The fix

Two, and they are different kinds of change:

1. **Restore the documented behaviour**, which is three lines and no signature
   change:

   ```js
   function _Char_fromCode(code) {
     return __Utils_chr(
       code < 0 || 0x10FFFF < code ? "�" : String.fromCodePoint(code),
     );
   }
   ```

2. **`Char.fromCode : Int -> Maybe Char`**, which is the answer to the question
   the function is being asked. It also covers the surrogates, which the second
   row above shows are accepted today: a `Char` holding an unpaired surrogate is
   not a Unicode scalar value and cannot be encoded in UTF-8. U+FFFD does not
   distinguish "not a character" from "the character U+FFFD", so a caller that
   wants to know has to compare and then ask what the input was.

The first is a bug fix; the second is an API change and a larger conversation.
Either way the doc comment has to change, because it describes neither the code
nor a design anyone would pick today.

[fffd]: https://en.wikipedia.org/wiki/Specials_(Unicode_block)#Replacement_character

## What Geng did with it

The second fix, because C8 had already decided it: `Char.fromCode` is
`Int -> Maybe Char` in the fork as of `docs/m1b-str.md` §T12, refusing the
surrogates and everything outside `0 .. 0x10FFFF`.
`corpus/accept/char-fromcode-invalid` is the case — both ends of the surrogate
block, both ends of the range, the first number past it — and it names
`char-fromcode-maybe` in its `requires`, so `stock-gren` skips it rather than
recording a divergence. **There is no corpus entry for the crash and there
cannot be one**, for the reason `core-random-int-truncates-above-2-32.md` has
none: a corpus case compares what a program computes, and this program does not
compute anything. The reproduction in `~/prj/gren-bug-reports` is the only place
it runs.

It was found by reading, not by running. §T12.4 changed `compiler-common`'s
`\u{...}` escape parser to use the new `Maybe`, which meant looking at what the
old code did — and the old code was checking for U+FFFD coming back from
`Char.fromCode`, which is Elm's contract rather than Gren's. Asking why that
check never fired is what turned up the `RangeError`.
