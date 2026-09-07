# `keyword` ends a word at ASCII, so `let` matches the front of `letés`

**Repository:** `gren-lang/core`
**Found against:** `gren` 0.6.6, `gren-lang/core` 7.4.2, node 22

## Summary

`String.Parser.keyword` exists because `token` is not enough. Its documentation
is explicit about what it adds:

> **Note:** this would fail to chomp `letter` because of the subsequent
> characters. Use [token](String.Parser.Advanced#token) if you do not want that
> last letter check.

The check is there, and it decides where a word ends with `Char.isAlphaNum`,
which is **ASCII by contract** — its own docs say "Detect upper case and lower
case ASCII characters" and give `isAlphaNum 'π' == False` as an example. So the
boundary holds for `letters` and fails for every name whose next character is a
letter outside ASCII:

| source | `keyword "let"` | should be |
|---|---|---|
| `letters` | refused | refused |
| `letés` (U+00E9) | **matched** | refused |
| `letｚs` (U+FF5A) | **matched** | refused |
| `let𝐚s` (U+1D41A) | **matched** | refused |

The caller cannot fix this from outside. `keyword`'s boundary predicate is not
a parameter, and `Char.isAlphaNum` is the right function for what it says it
does — the mismatch is that `keyword` uses it to mean "part of a name", which
is a decision belonging to the language being parsed, not to ASCII.

The failure is quiet. `keyword` succeeds, the branch that follows it commits,
and the error that eventually surfaces is about whatever came after the
supposed keyword — so a parser reports a problem several tokens away from the
name that actually confused it, or, where the grammar allows it, produces a
different parse and no error at all.

The three rows are the three widths a UTF-8 decoder has to get past — two
bytes, three, four — and all three behave the same way here. In particular the
astral row is **not** an instance of
[core#138](https://github.com/gren-lang/core/issues/138): with that bug fixed,
`isSubChar` asks `Char.isAlphaNum` about U+1D41A instead of about the lead
surrogate, and the answer is still `False`, so `keyword` still matches.

## Reproduction

`Err` is correct for all four: each is a single name, and no keyword occurs in
any of them.

```gren
module Boundary exposing (main)

-- `keyword "let"` against four names that begin with the letters `l`, `e`, `t`.
-- None of them contains the keyword `let`, so all four should be `Err`.

import Node
import Stream
import String.Parser as P
import Task exposing (Task)


keywordLet : String -> String
keywordLet source =
    when P.run (P.succeed {} |> P.skip (P.keyword "let")) source is
        Ok _ ->
            "Ok "

        Err _ ->
            "Err"


main : Node.SimpleProgram a
main =
    Node.defineSimpleProgram (\env -> Node.endSimpleProgram (emit env))


emit : Node.Environment -> Task Never {}
emit env =
    [ "letters", "let\u{00E9}s", "let\u{FF5A}s", "let\u{1D41A}s" ]
        |> Array.map (\source -> keywordLet source ++ "   " ++ source)
        |> String.join "\n"
        |> (\text -> Stream.writeLineAsBytes text env.stdout)
        |> Task.map (\_ -> {})
        |> Task.onError (\_ -> Task.succeed {})
```

```
Err   letters
Ok    letés
Ok    letｚs
Ok    let𝐚s
```

| source | character after `let` | | correct | actual |
|---|---|---|---|---|
| `letters` | `s` | U+0073, ASCII | `Err` | `Err` |
| `letés` | `é` | U+00E9, 2 UTF-8 bytes | `Err` | **`Ok`** |
| `letｚs` | `ｚ` | U+FF5A, 3 UTF-8 bytes | `Err` | **`Ok`** |
| `let𝐚s` | `𝐚` | U+1D41A, 4 UTF-8 bytes | `Err` | **`Ok`** |

`Ok` means the parser took `let` to be a whole keyword and consumed it, leaving
`és` behind for whatever the grammar expects next.

## Cause

`core/src/String/Parser/Advanced.gren`:

```gren
keyword : String -> x -> Parser c x {}
keyword kwd expecting =
  …
    if newOffset == -1 || 0 <= isSubChar (\c -> Char.isAlphaNum c || c == '_') newOffset s.src then
      Bad { pred = False, bag = (fromState s expecting) }
```

`String.Parser.keyword` calls straight through to it.

The predicate is written inline, so there is no way to pass another one, and
the docs for `token` — which describe `keyword` as `token` plus "a trick to
peek ahead a bit" — present the boundary as a caller-supplied `isVarChar` in
their illustrative code:

```gren
    isVarChar : Char -> Bool
    isVarChar char =
      …
```

The illustration is what a caller wants; the implementation hardcodes one.

## Suggested fix

Two shapes, and the second is the one that solves it.

**Widen the predicate.** `\p{L}`, `\p{N}` and `_` are what "part of a name"
means in most languages that this parser would be pointed at, and
`String.Regex` is already in `core`:

```gren
wordCharRegex : Regex
wordCharRegex =
  Regex.fromString "[\\p{L}\\p{N}_]"
    |> Maybe.withDefault Regex.never
```

That fixes every case above and costs a regex test per keyword. It is still a
guess about the caller's language — a parser for an identifier syntax that
allows `-` or `'` is no better off than before.

**Take the predicate as an argument.** The honest fix, since the boundary
belongs to the grammar:

```gren
keywordWith : (Char -> Bool) -> String -> x -> Parser c x {}
```

with `keyword` defined as `keywordWith (\c -> Char.isAlphaNum c || c == '_')`,
so nothing that exists today changes. A caller with non-ASCII identifiers then
passes the same predicate it already chomps names with, and the two can no
longer disagree — which is the actual defect: `variable`'s `inner` predicate is
a parameter and `keyword`'s boundary is not, so a parser using both is telling
the library two different things about what a name is.

The two are not exclusive. Widening the default is the fix for callers who
never notice the question; the parameter is the fix for callers who have
already answered it.

## What Geng did with it

`corpus/accept/identifier-keyword-prefix`, which is a program whose top-level
names are `typeé`, `letｚ`, `import𝐚` and `portö` and which every target has to
agree on. It passes on stock `gren` 0.6.6, because stock's frontend is the
Haskell one, whose `Parse/Variable.hs` decodes the UTF-8 sequence and asks
`Char.isAlpha`.

It was found because Geng has a second frontend — the Gren-language parser in
`gren-lang/compiler-common`, which the formatter is built on — and a gate that
holds the two to the same answers (`docs/m1a-fmt.md` §F5, §F10). The second one
was splitting all four of those names in two.

The fork's own fix takes the second shape without changing `core`:
`Compiler.Parse.Variable` gained a `keyword` of its own, over the `isInner`
predicate that module already chomps names with, and all 23 call sites in
`compiler-common` use it. That is available to `compiler-common` because it
owns a grammar; it is not available to a caller who only has `core`.

The copy that goes upstream is
`~/prj/gren-bug-reports/2026-09-07-non-ascii-tokens`, which names nothing of
this project. Two programs, neither of which prints any commentary — the
explanation is that directory's `README.md`. `src/Boundary.gren` is the
`Reproduction` above, verbatim. `src/Language.gren` is a two-form language built
on `keyword`, and it carries the two consequences a maintainer should weigh:
a reference to a variable named `letés` fails at **column 6**, past the end of a
four-character name, and `leté = 1` — which has no keyword in it and should be
an error — parses as the binding `let é = 1`, giving two different pieces of
source one value and no diagnostic.
