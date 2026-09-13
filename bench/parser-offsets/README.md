# What an offset into a `String` costs

D8's step 6 takes the `*Units` family out of `core`
(`docs/m1b-str.md` §T4), and `String.Parser.Advanced` is the caller that cannot
simply stop using it: its `State` threads a **code-unit offset** through every
combinator, reads the character at that offset, and slices between two of them.
§T9's first question is which offset model replaces it, and it says the answer
wants a measurement first. This is that measurement; §T20 is where the numbers
are read.

Three models, and one shape between them — walk every character of a source,
cut the token that ended there every eighth character:

- **`Units`** was what the parser did: `String.getUnit` to read and
  `String.sliceUnits` to cut. Both index a JavaScript string, so both are O(1)
  — on a backend that has code units, which is the whole problem. The program
  left with the family (`m1b-str.md` §T22), and §T20.2 keeps its numbers.
- **`Codepoints`** is §T4's first option: the offset counts codepoints into the
  same `String`, so reading one character is `String.slice o (o + 1)` and both
  operations walk the prefix.
- **`Chars`** is §T4's second: the source is materialised once as an
  `Array Char` and an offset indexes it.

and three programs that take those apart:

- **`Materialise`** is `String.toArray` alone, which is what `Chars` pays before
  it starts.
- **`CharsPrepared`** is the `Chars` walk over an array built *outside* the
  loop, which is what the model costs when materialising is not quadratic.
- **`Builder`** is materialising through `Array.Builder` instead of
  `String.toArray` — the linear way, which `String` could not use while
  `Array.Builder` imported `Random`. It was the number the registered fix
  would buy; since D163 (§T21) `String.toArray` *is* `Array.Builder`, and the
  two programs measure the same thing.

## Running it

From this directory, with the fork built (`devbox run build` in
`vendor/gren-lang/compiler`):

```bash
export PATH=../../.devbox/nix/profile/default/bin:$PATH
export GREN_BIN=../../vendor/gren-lang/compiler/gren
APP=../../vendor/gren-lang/compiler/app

for m in Codepoints Chars Materialise CharsPrepared Builder; do
    GENG_CORE_PASSES=specialize,case,tailcall node $APP make $m --output=spec-$m
    time node spec-$m
done
```

`lines` and `rounds` are constants at the top of each program and the sweep in
§T20 edits them: 100, 400 and 1600 lines are sources of 3,610, 14,935 and
61,135 codepoints. Two of the six were quadratic when §T20 ran and one still
is (`Materialise` is linear since D163), so its round counts have to
come down as the source grows — `Codepoints` at 1600 lines is 25 seconds a
round.

**`CharsPrepared` pays `String.toArray` once, outside the timed rounds**, so its
per-walk cost is the *difference* between a run at `rounds = 1` and a run at
`rounds = 21`, divided by 20. Reading its wall time directly measures the
materialisation instead, which is how the first version of this bench got the
walk wrong by a factor of 300 (§T20.2).
