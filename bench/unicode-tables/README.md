# What the Unicode tables cost

`docs/unicode.md` U2 takes every Unicode-dependent `String` function off the
host and puts it on a table generated from a pinned version, and switches the
intrinsics rule **off** so that no backend may substitute its own. That is a
correctness decision — `str.trim()` and Unicode's `White_Space` disagree about
two codepoints, and each host disagrees differently — and it has a price, which
is that a C++ scanner becomes a Geng loop with a table lookup in it.

This measures the price. `docs/m1b-str.md` §T16.2, §T17.2 and §T19.3 are where
the numbers are written down and argued about.

Six shapes:

- **`Trims`** is `String.trim` over short strings with a few spaces on each
  end — a line read from a file, a field out of a form. `trim` pays per
  whitespace character it *removes*, so this is the cost of the ends.
- **`Words`** is `String.words` over a 1 KB paragraph. It is the one of the four
  whitespace functions that has to look at every character, so this is the cost
  of the middle.
- **`Uppers`** is `String.toUpper` over short mixed-case words. It reads the
  *other* table — 688 delta runs rather than eleven ranges — so the search is
  deeper, and the answer is a string per character rather than a yes or no.
- **`Lengths`** is `String.graphemeLength` over the same 1 KB paragraph
  `Words` walks: one table lookup and one UAX #29 state machine step per
  character, and no `String` built at all. This is the segmentation and nothing
  else.
- **`Paragraphs`** is `String.graphemes` over that paragraph — the same walk,
  plus the 1,099 substrings it hands back. The gap between the two is
  `Array.pushLast` copying the answer once per cluster, which is registered in
  `open-items.md` and is most of this shape.
- **`Clusters`** is `String.graphemes` over short strings that have clusters in
  them: a combining mark, a flag, a ZWJ sequence, a Hangul syllable in jamo.
  This is the shape a program actually segments.

`../js_unicode.js` is the same three loops in plain JavaScript over `str.trim()`,
`str.trim().split(/\s+/g)` and `str.toUpperCase()`, which is what
`Gren/Kernel/String.js` held until §T16 and §T17. It is the floor, not a target:
it is node with no Gren between.

## Running it

From this directory, with the fork built (`devbox run build` in
`vendor/gren-lang/compiler`):

```bash
export PATH=../../.devbox/nix/profile/default/bin:$PATH
export GREN_BIN=../../vendor/gren-lang/compiler/gren
APP=../../vendor/gren-lang/compiler/app

for m in Trims Words Uppers Lengths Paragraphs Clusters; do
    GENG_CORE_PASSES=case,tailcall node $APP make $m --output=app-$m
    GENG_CORE_PASSES=specialize,case,tailcall node $APP make $m --output=spec-$m
done

for m in Trims Words Uppers Lengths Paragraphs Clusters; do
    time node app-$m
    time node spec-$m
done
node ../js_unicode.js
```

`--optimize` instead of the `GENG_CORE_PASSES` line is what the bundle-size
numbers are measured from: the tables are emitted as array literals, so the
bytes one costs a program are the bytes of its `var` line in the output
(§T17.3, §T18.2, §T19.4).

Node has to be the devbox one: `Array.pushLast` is `toSpliced`, which needs
node 20 or later, and a system node older than that fails inside `core` rather
than in anything here.

Both pass sets are worth running because both are corpus targets:
`geng-hs-nopasses` runs no passes, `geng-hs` runs the specializer as well as the
other two (the default since D169; it was `geng-hs-passes` before), and
the specializer is what decides whether `a < b` at `Int` allocates
(`docs/m1b-str.md` §T16.2).
