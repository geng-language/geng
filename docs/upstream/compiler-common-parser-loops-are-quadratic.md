# Parsing takes time quadratic in the number of declarations, list items, branches and fields

**Repository:** `gren-lang/compiler-common`
**Found against:** `gren` 0.6.6, `gren-lang/compiler-common` 3.0.0 (and `main` at
`11ef95a`, which has the same parser), `gren-lang/core` 7.4.2,
`gren-lang/node` 6.1.3, node 22
**Reproduction:** https://github.com/gilramir/gren-bug-reports/tree/main/2026-10-05-parser-loops-quadratic
**Filed:** not to be filed. Robin opened it himself from the reproduction
repository, as [compiler-common#40](https://github.com/gren-lang/compiler-common/issues/40)
(2026-10-11), and closed it as fixed on `main` by `fbb5972` (2026-10-16), not
yet released. One loop is left, `Pattern.recordInnerLoop`, and is slower than
before: see [After `fbb5972`](#after-fbb5972), posted as a comment on #40.
`358b45d` (2026-10-18) fixes that loop for fields without a pattern of their
own; a field with one, `{ a = x, ... }`, is still quadratic: see
[After `358b45d`](#after-358b45d), a second note for #40, not yet posted.

`Compiler.Parse.Module.parser` takes time quadratic in the number of top-level
declarations in a module, and in the number of items in a list literal. A
module of 80,000 one-line declarations takes 12.9 s to parse, and a list of
80,000 integers takes 12.4 s. Each doubling of the input multiplies the time
by about four. The same happens with the branches of a `when`, the fields of a
record, the variants of a custom type, and every other construct the parser
collects with a loop.

An ordinary module doesn't show it: the cost only takes over at a few thousand
siblings. Those do turn up in practice: a generated module, a table of data
written as one list literal, or a long `when`. Every tool built on
`compiler-common` pays it, including formatters.

## Reproduction

`./run.sh` (it runs itself under `devbox`, which provides `gren` 0.6.6 and node
22) does three things:

1. It writes the inputs into `inputs/`. `WideN.gren` is a module of N one-line
   declarations, `xK =\n    K`. `ListN.gren` is one declaration whose body is
   a list of N integers, one per line. N is 10,000, 20,000, 40,000 and 80,000.
   The largest is 1.7 MB. `RpN.gren` is one function whose body is a `when` on
   a record pattern of N fields, written on one line. N is 8,000, 16,000,
   32,000 and 64,000.
2. It builds `src/Main.gren` with `--optimize` against `compiler-common` 3.0.0,
   and runs it over the inputs.
3. It builds the same program against `compiler-common` 3.0.0 with
   `builder.patch` applied (see [Fix](#fix)), as a `local:` package, and runs
   that too.

`src/Main.gren` reads each file named on its command line. It then times
`Parser.run Module.parser Context.empty` on that file with `Time.now`, so the
time to read the file is not included.

```gren
timeParse : String -> Task Never { answer : String, ms : Int }
timeParse source =
    Time.now
        |> Task.andThen
            (\t0 ->
                let
                    answer =
                        when Parser.run Module.parser Context.empty source is
                            Ok ast ->
                                String.fromInt (Array.length ast.values) ++ " values"

                            Err _ ->
                                "error"
                in
                Time.now
                    |> Task.map (\t1 -> { answer = answer, ms = Time.posixToMillis t1 - Time.posixToMillis t0 })
            )
```

The output on one machine (times vary between runs and machines):

| input | 3.0.0, ms | with `builder.patch`, ms |
|---|--:|--:|
| `Wide10000.gren` | 246 | 217 |
| `Wide20000.gren` | 756 | 429 |
| `Wide40000.gren` | 3,509 | 797 |
| `Wide80000.gren` | 12,943 | 1,589 |
| `List10000.gren` | 176 | 162 |
| `List20000.gren` | 650 | 309 |
| `List40000.gren` | 3,352 | 621 |
| `List80000.gren` | 12,431 | 1,241 |
| `Rp8000.gren` | 84 | 92 |
| `Rp16000.gren` | 219 | 103 |
| `Rp32000.gren` | 3,286 | 199 |
| `Rp64000.gren` | 14,459 | 443 |

## Cause

Each loop that collects its results does it by adding one item at a time to the
end of an `Array`:

```gren
declarationLoopParser decls =
    Parser.oneOf
        [ Parser.succeed
            (\decl ->
                Parser.Loop <|
                    Array.pushLast decl decls
            )
            |> Parser.keep (Parser.mapError DeclarationError Declaration.parser)
            |> Parser.skip spaceParser
        , Parser.succeed (Parser.Done decls)
            |> Parser.skip (Parser.end ExpectedEnd)
        ]
```

`Array.pushLast` copies the array (it is a JavaScript array, and a Gren `Array`
is immutable). So the k-th item costs a copy of k − 1 items, and a loop that
collects n items copies about n²/2 of them. At 80,000 declarations that is
3.2 billion element copies, plus collecting the garbage they leave behind.

These are the loops at 3.0.0, all in `src/Compiler/Parse/`:

| function | file:line | grows with |
|---|---|---|
| `declarationLoopParser` | `Module.gren:452` | top-level declarations |
| `importLoopParser` | `Module.gren:361` | imports |
| `operatorLoopParser` | `Module.gren:436` | infix declarations |
| `parseExposingArray` | `Module.gren:258` | entries in an exposing list |
| `innerArrayParser` | `Expression.gren:761` | list literal items |
| `innerRecordParser` | `Expression.gren:855` | record literal and record update fields |
| `whenBranchLoopParser` | `Expression.gren:527` | `when` branches |
| `ifElseLoop` | `Expression.gren:460` | `else if` branches |
| `letDefLoopParser` | `Expression.gren:420` | `let` definitions |
| `functionArgsParser` | `Expression.gren:563` | a lambda's or definition's arguments |
| `variantLoopParser` | `Declaration.gren:269` | custom type variants |
| `typeArgLoopParser` | `Declaration.gren:205` | type parameters |
| `typeArgsParser` | `Type.gren:128` | type arguments |
| `innerRecordParser` | `Type.gren:245` | record type fields |
| `recordInnerLoop` | `Pattern.gren:117` | record pattern fields |
| `arrayInnerLoop` | `Pattern.gren:173` | array pattern items |

The first five are the ones that grow with a file's size in practice.
`Variable.gren`'s `foreignUpperLoop` and `foreignVarLoop` use the same pattern,
but they only collect the segments of one qualified name, and are not in the
table.

`pushStateArg` (`Expression.gren:214`) collects the arguments of one call the
same way. That grows too, with a generated call: in a formatter built on this
parser, a call of 32,000 arguments on one line spent 18% of its time there, and
a `Builder` took it out.

## Fix

`Array.Builder`, which is in `gren-lang/core` from 7.4.0 (`compiler-common`'s
lower bound already), is meant for this. `Builder.pushLast` is amortised O(1).
A builder that is used again after it has been pushed to copies itself first,
so a backtracking parser still gets the right answer. Each loop keeps a
`Builder` as its state and turns it into an `Array` once, when it finishes. The
loop's own result is still an `Array`, so nothing outside the loop changes:

```gren
declarationLoopParser decls =
    Parser.oneOf
        [ Parser.succeed
            (\decl ->
                Parser.Loop <|
                    Builder.pushLast decl decls
            )
            |> Parser.keep (Parser.mapError DeclarationError Declaration.parser)
            |> Parser.skip spaceParser
        , Parser.end ExpectedEnd
            |> Parser.map (\_ -> Parser.Done (Builder.toArray decls))
        ]
```

The obvious translation of the `Done` branch has a trap:
`Parser.succeed (Parser.Done (Builder.toArray decls))`. Its argument is
evaluated when the `oneOf` is built, on every pass of the loop, before any
alternative has run. Converting the builder on every pass makes the next
`Builder.pushLast` copy it, so the cost is quadratic again. Written that way
in `declarationLoopParser` alone, `Wide40000.gren` took 9.7 s, against 3.8 s
for 3.0.0 and 0.9 s for `builder.patch`. The conversion has to be inside a
function that runs only when its alternative matches:
`Parser.map (\_ -> …)` after the token that ends the loop, or
`Parser.succeed {} |> Parser.map (\_ -> …)` where nothing ends it.

`Pattern.recordInnerLoop` needs a little more than the mechanical change. Its
inner `oneOf`s push to the accumulator in the argument of each `Parser.succeed`,
`Loop` and `Done` branches alike. So with a builder, two branches would push to
the same builder on every pass. Each push has to move behind the `,` or `}`
that selects its branch.

`builder.patch` makes this change to every loop in the table, against 3.0.0.
It builds with `gren` 0.6.6 unchanged. The second column of the table above is
that patch. Its ASTs were checked against 3.0.0's by building `gren-format`
twice, once with each, and comparing `gren-format --pre-ast` (the parsed module
as JSON, or the parse error) on 5,383 `.gren` files:

- On 5,126 files the ASTs are byte-for-byte the same.
- On 219 files both give the same error.
- The other 38 are pathological nesting tests that overflow the stack under
  both. Only the JavaScript stack trace differs.

## After `fbb5972`

`fbb5972` makes the parser linear in declarations and list items. It leaves one
loop quadratic: the fields of a record pattern, `Pattern.recordInnerLoop`. That
loop is also slower than it was before `fbb5972`.

### Measurements

Measured 2026-10-18 with this reproduction's `src/Main.gren`. It was built
with `gren` 0.6.6 against `compiler-common` at `fbb5972` and at its parent
`d8dedc6`, each as a `local:` package. `fbb5972` needs core 7.5.0 or later,
so both builds use core 7.6.0 and node 6.2.0.

The inputs are the ones `run.sh` makes, `RpN.gren` among them (added
2026-10-18).

| input | `d8dedc6`, ms | `fbb5972`, ms |
|---|--:|--:|
| `Wide10000.gren` | 254 | 215 |
| `Wide20000.gren` | 753 | 448 |
| `Wide40000.gren` | 3,537 | 807 |
| `Wide80000.gren` | 12,925 | 1,613 |
| `List10000.gren` | 184 | 150 |
| `List20000.gren` | 636 | 299 |
| `List40000.gren` | 3,305 | 591 |
| `List80000.gren` | 12,325 | 1,197 |
| `Rp8000.gren` | 87 | 107 |
| `Rp16000.gren` | 216 | 710 |
| `Rp32000.gren` | 3,266 | 4,738 |
| `Rp64000.gren` | 14,363 | 19,744 |

For `Wide` and `List`, each doubling of the input now doubles the time. For
`Rp`, each doubling still multiplies it by about four, and every size is
slower than at `d8dedc6`.

### Why `recordInnerLoop` is still quadratic

After a field name, `recordInnerLoop` chooses between branches with a
`Parser.oneOf`. Two of them end the loop, at a `}`, and their results are
written like this:

```gren
Parser.succeed (Parser.Done <| Builder.toArray <| Builder.pushLast { field = field, pattern = Nothing } acc)
    |> Parser.skip (Parser.chompChar '}' (ExpectedChar '}'))
```

The argument to `Parser.succeed` is evaluated when the `oneOf` is built, which
happens for every field, before the parser has looked for the `}`. So for
every field, even one followed by a `,`:

1. The `Done` branch pushes the field onto `acc` and converts `acc` to an
   array.
2. The `Loop` branch, the one that matches at a `,`, then pushes the same field
   onto the same `acc`.

A builder that has been converted, or pushed to already, copies itself before
the next push. So step 2 copies every field collected so far, and n fields
cost about n²/2 copies, as with an `Array`. Step 1 is extra work on top, which
is why it is slower than before.

### Fix

Each push and conversion has to happen only after the `,` or `}` that selects
its branch has matched, for example in a `Parser.map` after the
`chompChar`. `builder.patch` above does this to `recordInnerLoop`, and the
`Rp` rows of the first table are what it gives: 443 ms at 64,000 fields,
where 3.0.0 takes 14,459.

A record pattern with thousands of fields is rare, so this matters much less
than the loops `fbb5972` fixed. It is a note for #40, not an issue of its own,
and Gilbert posted it there as a [comment](https://github.com/gren-lang/compiler-common/issues/40#issuecomment-6250479200) (2026-10-18).

## After `358b45d`

`358b45d` (2026-10-18) moves the two `Done` branches' push and conversion
behind their `}`, which makes `{ a0, a1, ... }` linear. A record pattern whose
fields have patterns of their own, `{ a0 = x0, a1 = x1, ... }`, is still
quadratic. This is a second note for #40, not yet posted; the reproduction
carries it as `after-358b45d.sh`, `after-358b45d.patch` and its README's
"After `358b45d`" section.

### Measurements

Measured 2026-10-19 by `after-358b45d.sh`: this reproduction's `src/Main.gren`
built with `gren` 0.6.6 against `compiler-common` at `358b45d`'s parent
(`48067b4`), at `358b45d`, and at `358b45d` with `after-358b45d.patch`, each as
a `local:` package, with core 7.6.0 and node 6.2.0. `RpEqN.gren` is `RpN.gren`
with ` = xK` after each field.

| input | parent, ms | `358b45d`, ms | `358b45d` + patch, ms |
|---|--:|--:|--:|
| `Rp8000.gren` | 111 | 65 | 65 |
| `Rp16000.gren` | 737 | 99 | 100 |
| `Rp32000.gren` | 4,847 | 239 | 249 |
| `Rp64000.gren` | 20,175 | 405 | 419 |
| `RpEq8000.gren` | 274 | 187 | 141 |
| `RpEq16000.gren` | 2,094 | 865 | 306 |
| `RpEq32000.gren` | 14,656 | 5,261 | 539 |
| `RpEq64000.gren` | 61,384 | 21,025 | 1,133 |

At `358b45d` each doubling of `RpEq` multiplies the time by four to six; with
the patch it doubles it.

### Why fields with a pattern are still quadratic

The two `Loop` branches, which match at a `,`, still push in the argument of
`Parser.succeed`:

```gren
Parser.succeed (Parser.Loop <| Builder.pushLast { field = field, pattern = Nothing } acc)
    |> Parser.skip (Parser.chompChar ',' (ExpectedChar ','))
```

The `oneOf` after a field name is built for every field, so that push runs for
every field. For a field without a pattern it is the branch that matches, and
`acc` is pushed to once. For a field with one, the `=` branch matches, and
after the pattern the inner `oneOf`'s `,` branch pushes onto the same `acc`
again, which copies every field collected so far.

### Fix

`after-358b45d.patch` moves both `Loop` pushes behind their `,`, as `358b45d`
did for the `Done` pushes, which is the shape the fork's `recordInnerLoop` has
had since D594 (`m3-array.md` §AR13):

```gren
Parser.succeed acc
    |> Parser.skip (Parser.chompChar ',' (ExpectedChar ','))
    |> Parser.map (\a -> Parser.Loop <| Builder.pushLast { field = field, pattern = Nothing } a)
```

It changes only when each push runs, not what is pushed; the ASTs were not
compared.
