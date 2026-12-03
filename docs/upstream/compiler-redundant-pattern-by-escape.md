# A string or character pattern spelled with another escape is not REDUNDANT

**Repository:** `gren-lang/compiler`
**Found against:** `gren` 0.6.6, `gren-lang/core` 7.6.1, `gren-lang/node` 6.2.0, node 22
**Reproduction:** https://github.com/gilramir/gren-bug-reports/tree/main/2026-11-26-redundant-pattern-by-escape
**Filed:** [compiler#401](https://github.com/gren-lang/compiler/issues/401), 2026-12-03.

`gren make` refuses a `when` whose second branch repeats the first's pattern
with REDUNDANT PATTERN. It does not when the second branch writes the same
text with another escape, so a branch that can never be taken builds
without a word.

## Reproduction

| `when` on | first pattern | second pattern | the same text | `gren make` |
|---|---|---|---|---|
| a `String` | `"A"` | `"A"` | yes | REDUNDANT PATTERN |
| a `String` | `"A"` | `"\u{0041}"` | yes, `A` | builds |
| a `Char` | `'\u{0027}'` | `'\''` | yes, `'` | builds |

The reproduction's program has the last two `when`s, and it builds and
prints `the letter / a quote`: each first branch is taken, and neither
second one ever can be.

## Why

`Nitpick.PatternMatches` keeps a `Chr` or `Str` literal as the source spells
it: a `Gren.String`, escapes included, with `\u{...}` written as `\uXXXX`.
`Literal` derives `Eq` and `Ord`, so the check compares spellings, and two
spellings of one text are two literals.

## The fix

Compare the literals by their text with the escapes resolved, and keep the
spelling for the message. Geng's fork gives `Literal` an `Eq` and `Ord` over
the decoded text (the decoder its Core lowering already has), and a reject
case holds both rows.
