# `String.Parser.keyword` treats every non-ASCII letter as a word boundary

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

| source | `run (keyword "let")` | should be |
|---|---|---|
| `letters` | `Err` | `Err` |
| `letés` (U+00E9) | **`Ok`** | `Err` |
| `letｚs` (U+FF5A) | **`Ok`** | `Err` |
| `let𝐚s` (U+1D41A) | **`Ok`** | `Err` |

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

## Where this already bites: the two Gren parsers disagree

Non-ASCII identifiers are legal Gren, deliberately. Stock `gren` 0.6.6 compiles
a module whose every name is one:

```gren
café : Int
ｚebra : Int
𝐚stral : Int

type Týpe
    = Éins
    | Zwölf
```

`compiler/src/Parse/Variable.hs` is where that is decided, and it is not an
accident of a byte-oriented scanner — there is a hand-written branch per UTF-8
width, each one decoding the codepoint before asking about it:

```haskell
getInnerWidthHelp :: Ptr Word8 -> Ptr Word8 -> Word8 -> Int
getInnerWidthHelp pos _ word
  | 0x61 {- a -} <= word && word <= 0x7A {- z -} = 1
  | 0x41 {- A -} <= word && word <= 0x5A {- Z -} = 1
  | 0x30 {- 0 -} <= word && word <= 0x39 {- 9 -} = 1
  | word == 0x5F {- _ -} = 1
  | word < 0xc0 = 0
  | word < 0xe0 = if Char.isAlpha (chr2 pos word) then 2 else 0
  | word < 0xf0 = if Char.isAlpha (chr3 pos word) then 3 else 0
  | word < 0xf8 = if Char.isAlpha (chr4 pos word) then 4 else 0
  | True = 0
```

**And that function is also its keyword boundary.** `Parse/Keyword.hs` defines
`type_` as `k4 0x74 0x79 0x70 0x65`, and `k4` ends with:

```haskell
          && P.unsafeIndex (plusPtr pos 3) == w4
          && Var.getInnerWidth pos4 end == 0
          then let !s = P.State src pos4 end indent row (col + 4) in cok () s
          else eerr row col toError
```

`Var.getInnerWidth` is the identifier rule itself. The Haskell frontend derives
"where does this keyword end" *from* "what continues a name", so the two cannot
come apart.

`gren-lang/compiler-common` parses the same language and cannot do that. It has
its own, matching, notion of a name character —
`Compiler/Parse/Variable.gren`:

```gren
isInner : Char -> Bool
isInner char =
    Char.isAlphaNum char
        || char == '_'
        || isLowerCaseLetter char      -- a \p{Ll} regex
        || isUpperCaseLetter char      -- a \p{Lu} regex
```

— but its keywords go through `String.Parser.Advanced`, whose boundary is the
hardcoded predicate above. On `main` (3.0.0) that is **11 call sites**:

```
src/Compiler/Parse/Declaration.gren:180  Parser.keyword "type"
src/Compiler/Parse/Declaration.gren:195  Parser.keyword "alias"
src/Compiler/Parse/Declaration.gren:289  Parser.keyword "port"
src/Compiler/Parse/Expression.gren:306   Parser.keyword "let"
src/Compiler/Parse/Expression.gren:423   Parser.keyword "in"
src/Compiler/Parse/Expression.gren:447   Parser.keyword "if"
src/Compiler/Parse/Expression.gren:451   Parser.keyword "then"
src/Compiler/Parse/Expression.gren:455   Parser.keyword "else"
src/Compiler/Parse/Expression.gren:488   Parser.keyword "when"
src/Compiler/Parse/Expression.gren:492   Parser.keyword "is"
src/Compiler/Parse/Expression.gren:520   Parser.keyword "->"
```

So one package holds both halves of a contradiction: `isInner` says `é`
continues a name, and `keyword` says it ends one. The result is that
`compiler-common` rejects `typeé`, `typeｚ` and `type𝐚` — three declarations the
Haskell frontend compiles.

It cannot be fixed inside `compiler-common` by passing the right predicate,
because there is nowhere to pass it. That is what makes this a `core` issue
rather than a caller's: `variable` takes its `inner` predicate as a parameter
and `keyword`'s boundary is a literal, so a parser using both is telling the
library two different things about what a name is and has no way to stop.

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
holds the two to the same answers (`docs/m1a-fmt.md` §F5, §F10). The section
above is that gate's finding stated without reference to this project: the
disagreement is inside `compiler-common` and predates the fork.

The fork's own fix takes the second shape without changing `core`:
`Compiler.Parse.Variable` gained a `keyword` of its own, over the `isInner`
predicate that module already chomps names with. **23** call sites use it here
against the 11 the section above counts on `compiler-common`'s `main`, because
`649bf46` had already converted twelve `token` uses in `Module.gren` to
`keyword` — the same failure one level up. That fix is available to
`compiler-common` because it owns a grammar; it is not available to a caller who
only has `core`.

The copy that goes upstream is
`~/prj/gren-bug-reports/2026-09-07-non-ascii-tokens`, which names nothing of
this project. Three programs, none of which prints any commentary — the
explanation is that directory's `README.md`. `src/Identifiers.gren` is the
premise made runnable, a module whose every name is non-ASCII.
`src/Boundary.gren` is the `Reproduction` above, verbatim. `src/Language.gren`
is a two-form language built on `keyword`, and it carries the two consequences a
maintainer should weigh: a reference to a variable named `letés` fails at
**column 6**, past the end of a four-character name, and `leté = 1` — which has
no keyword in it and should be an error — parses as the binding `let é = 1`,
giving two different pieces of source one value and no diagnostic.
