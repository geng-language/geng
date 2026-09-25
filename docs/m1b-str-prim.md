# The `str_` primitives, and `String.js`'s deletion

Status: **survey §Z1–§Z8, written 2026-09-15; §Z6 decided the same day as
D206–D211 (§Z9); §Z7 steps 1–5 built the same day (§Z10).** `String.js` is
deleted.

This is **`m1b-extern.md` §H8 step 7's first group**. D195 put `str_` first,
before `bytes_`/`bt_` and `arr_`/`tr_`, because `Json` becomes Geng over it and
`Json` and `String` are 835 of `core`'s kernel lines. §H10 asks each group to
start with a short design of its own, and the working rule is that a milestone
piece starts as a measured survey. This is that survey, and it found something:
**C13's `str_` table, written as it stands, makes Geng string code quadratic on
every backend that is not UTF-32** (§Z2).

Governing decisions: **C13 / D73** (a primitive exists for an operation on a
type whose representation the backend owns, and everything else in `core` is
Geng; the intrinsics rule), **D8** (`String` is opaque with a codepoint API),
**D160** (a match that splits a surrogate pair is not a match), **D163**
(`String` builds arrays through the transient), **D164** (a public offset
counts codepoints), **D143** (a primitive's type is inference against a partial
table, and a primitive with no entry is refused), **U2** (the intrinsics rule
is switched off for anything whose answer depends on a Unicode version).

---

## Z1 · What is true today, measured

**`String.js` is 404 lines and Gren calls 24 names from it**, all from
`String.gren`. No other kernel file calls a `_String_` function, in `core` or in
`node`. Read from the file:

| kernel name | what it is on JavaScript | C13's reading |
|---|---|---|
| `append` | `a + b` | `str_append` |
| `compare` | codepoint order, `<` guarded by a surrogate regex (§T13) | `str_cmp` |
| `slice` | `Array.from(str).slice(start, end).join("")` | `str_slice` |
| `foldl`, `foldr`, `any` | `for (let char of string)` with a callback | `str_foldl`, `str_foldr`; `any` is Geng over a fold |
| `indexOf`, `lastIndexOf`, `indexes`, `contains`, `startsWith`, `endsWith` | native search, then D160's boundary check and §T15's unit-to-codepoint conversion | `str_index_of`, and Geng |
| `split`, `join`, `lines`, `repeat` | native `split`, `join`, a regex `split`, `repeat` | Geng |
| `pushFirst`, `pushLast`, `popFirst`, `popLast` | `fromCodePoint` and `codePointAt` | Geng over `str_append`, `str_slice`, `str_foldl` |
| `fromArray` | a `fromCodePoint` loop | `str_from_codepoints` |
| `toInt` | a digit loop | Geng |
| `fromNumber` | `number + ""`, for `String.fromInt` | Geng (a digit loop, as `fromInt64` already is) |
| `toFloat` | `+s` behind a guard | nothing: C13 has no row for it (§Z5) |

`Eq String` is `Gren.Kernel.Utils.identical`, which is `===`. `count`,
`isEmpty`, `reverse`, `toArray`, the trims, `words`, the case mappings,
`fromInt64` and the other sized renderings are Geng already (§T16, §T17, §T21,
M3). `Bytes.fromString` and `Bytes.toString`, which C13 puts in `str_` as
`to_utf8`, `from_utf8` and `utf8_valid`, are in `Bytes.js`.

**In the compiler, `str_` exists and nothing else does.** `Core.Prim` has all 14
constructors (`SLength` … `SUtf8Valid`), their names and their arities.
`Canonicalize.Prim` has no type for any of them, by D143's rule, so a `@prim`
naming one is `PRIMITIVE NOT AVAILABLE YET`. `Generate.CoreJS.Prim` emits none.
The C spike's kernel has no string at all.

**What the kernel costs a real program is small.** `geng fmt --check` over
`core`'s 42 sources (834 KB) ran 2.84 s under `--cpu-prof`. Self time in
`_String_` functions was 33 ms, **1.2%**, most of it `_String_slice` (18 ms).
`_Array_` functions were 390 ms and the garbage collector 458 ms. The parser
reads an `Array Char` since D164, which is why so little of it is string work.
So `String.js`'s deletion is not a speed question for the front end. It is a
semantics question, and a complexity question, which §Z2 is about.

## Z2 · Codepoint-indexed primitives make a Geng loop quadratic

C13 gives `str_slice` and `str_index_of` **codepoint indices**, because D8's API
does. A codepoint index is O(1) to use only where a codepoint is a fixed width.
On JavaScript a string is UTF-16, so the backend has to convert an index to a
code unit offset by counting the surrogate pairs before it. On the BEAM and on
native, a string is UTF-8, so it has to count bytes. Either way the conversion
is O(n), and it happens on every call.

`Core.Prim` already says this about iteration. `SFoldl`'s comment is "what keeps
every traversal O(n) on a UTF-8 backend rather than O(n) per index". It is just
as true of search, and nothing in C13 covers search: a Geng `split` over
`str_index_of` and `str_slice` makes a call per separator, and each call walks
the string.

**Measured** with `bench/str-prims/split.js` on node 22.23.2. The two
primitives are written the way a JS backend has to write them, with §T15's pair
regex, which V8 answers without reading a one-byte string. The input is a word
of nine characters and a comma, repeated. "index" is `split` in Geng over
C13's primitives. "offset" is the same loop over primitives that take and give
an opaque offset, a code unit offset on JavaScript, with no conversion inside
the loop. All three give the same arrays.

| string | size | native `split` | index | ratio | offset | ratio |
|---|---|---|---|---|---|---|
| one-byte (ASCII) | 10 KB | 0.030 ms | 0.3 ms | 11 | 0.083 ms | 2.8 |
| one-byte (ASCII) | 100 KB | 0.412 ms | 0.6 ms | 1 | 0.220 ms | 0.5 |
| one-byte (ASCII) | 500 KB | 3.70 ms | 3.3 ms | 1 | 1.35 ms | 0.4 |
| two-byte, no pairs (`λ`) | 10 KB | 0.039 ms | 25.5 ms | 648 | 0.045 ms | 1.1 |
| two-byte, no pairs (`λ`) | 100 KB | 0.312 ms | 2,500 ms | 8,005 | 0.212 ms | 0.7 |
| two-byte, no pairs (`λ`) | 500 KB | 2.78 ms | **62,646 ms** | 22,557 | 2.93 ms | 1.1 |
| astral (`😀`) | 11 KB | 0.019 ms | 41.4 ms | 2,151 | 0.021 ms | 1.1 |
| astral (`😀`) | 110 KB | 0.186 ms | 4,101 ms | 22,005 | 0.206 ms | 1.1 |
| astral (`😀`) | 550 KB | 1.10 ms | **102,591 ms** | 92,905 | 1.45 ms | 1.3 |

ASCII hides the problem completely, because V8 decides "no surrogate pairs" from
the string's representation. **Any character above U+00FF anywhere in the
string**, which is all Greek, Cyrillic, CJK and emoji text, makes every call a
scan. Splitting 500 KB of Greek takes a minute. The offset version is native
speed on all three.

The same arithmetic applies on UTF-8 backends with every non-ASCII character,
so this is not a JavaScript quirk to fix with an intrinsic. It is C13's table
being wrong about where the index lives. **The fix is to keep a codepoint index
at D8's public API and give the primitives an opaque offset**, converted to a
codepoint index once, where a public function answers one (`firstIndexOf`,
`indices`). That is §Z6's first question.

## Z3 · What each kernel name becomes, under offsets

Assuming §Z6.1's leaning. The primitive names are this survey's proposal, not
C13's:

| primitive | type | JavaScript | UTF-8 backend |
|---|---|---|---|
| `str_length` | `String -> Int` | codepoints: `length` less the pairs | codepoints |
| `str_append` | `String -> String -> String` | `+` | concatenate |
| `str_eq` | `String -> String -> Bool` | `===` | bytes equal |
| `str_cmp` | `String -> String -> Int` | §T13's guarded compare, answering -1, 0, 1 | `memcmp`, which is codepoint order on UTF-8 |
| `str_end` | `String -> Offset` | `length` | byte length |
| `str_slice` | `String -> Offset -> Offset -> String` | `slice` | byte slice |
| `str_find` | `String -> String -> Offset -> Offset` | `indexOf` plus D160's boundary check, -1 when absent | byte search (a UTF-8 match cannot split a character) |
| `str_find_last` | `String -> String -> Offset -> Offset` | `lastIndexOf` plus D160 | byte search backwards |
| `str_offset_to_index` | `String -> Offset -> Int` | §T15's pair count | codepoint count |
| `str_next` | `String -> Offset -> Offset` | `+1`, or `+2` on a pair | skip a UTF-8 sequence |
| `str_char_at` | `String -> Offset -> Char` | `codePointAt` | decode one sequence |
| `str_foldl`, `str_foldr` | `String -> b -> (Char -> b -> b) -> b` | `for … of` | decode loop |
| `str_from_codepoints` | `Array Char -> String` | a `fromCodePoint` loop | encode loop |
| `str_to_utf8`, `str_from_utf8`, `str_utf8_valid` | as C13 | `TextEncoder`, `TextDecoder` | identity, and a validity check |

`str_to_codepoints` is not needed: `toArray` is already a fold into the
transient (D163) and was measured linear there. `str_index_of` becomes
`str_find`, and `str_find_last` is new, because `lastIndexOf` searching from the
front is O(matches). `str_next` and `str_char_at` are what `popFirst` and a
Geng scanner step with, without a fold's callback.

Then every one of the 24 is Geng over those:

| becomes Geng over offsets | names |
|---|---|
| search | `contains`, `startsWith`, `endsWith`, `firstIndexOf`, `lastIndexOf`, `indices` |
| splitting and joining | `split`, `lines`, `join` (a fold over `str_append`, or a builder), `repeat` (doubling) |
| characters at the ends | `pushFirst`, `pushLast` (`str_append` with a one-character `str_from_codepoints`), `popFirst`, `popLast` |
| iteration | `foldl`, `foldr` (the primitives), `any` (Geng over `str_next` and `str_char_at`, so it can stop) |
| numbers | `toInt`, `fromInt` (digit loops) |
| itself a primitive | `append`, `compare` (Geng wraps `str_cmp` in an `Order`), `slice` (Geng converts two codepoint indices, then `str_slice`), `fromArray` |

**`slice`'s conversion is still O(n)**, and that is right: `slice` and the
`takeFirst`/`dropLast` family over it are the public functions whose arguments
are codepoint counts, and D164 already priced that. What changes is that nothing inside `core` goes through a
codepoint index on its way to a search.

`join` and `repeat` are where "Geng, and let the intrinsics rule win it back"
is most likely to be tested, since native `join` is one allocation. They are
measured in step 2, not assumed.

## Z4 · Where a lone surrogate still gets in

D8's `String` cannot hold half a surrogate pair, and a UTF-8 backend physically
cannot. JavaScript can, so the invariant is kept at every door a JS string comes
in by. D167 closed source escapes, and D198's wrapper refuses one from an extern
(`_Extern_String`'s `isWellFormed()`). Two doors are still open:

- **`Json.Decode.string`**, which hands on what `JSON.parse` made of a `"\uD800"`
  escape (§T12.4 records it). That is `Json`'s group, next after this one.
- **`node`'s remaining kernel code**, its subscriptions (§H16.6), which leaves
  with `Source`.

It matters here because `str_to_utf8` on a lone surrogate has no right answer:
`TextEncoder` writes U+FFFD, and a UTF-8 backend never meets the case. The
primitives can take the invariant as a precondition only once both doors are
shut, so §Z6.4 asks for the rule now even though the fixes land in other groups.

## Z5 · `toFloat` has no primitive

C13 names `String.fromInt` as a digit loop and floats as the Ryu port (R5), and
says nothing about the other direction. `String.toFloat` is `+s` behind a
guard. Reading a decimal into the nearest `Float` is not a loop anyone should
write in Geng without its own survey: correct rounding needs big-number
arithmetic in the hard cases (Eisel–Lemire's fast path with a fallback), and
every host already has it correct, as JavaScript's `Number`, Erlang's
`binary_to_float` and C's `strtod`.

The grammar is the part that differs between hosts and between them and R5,
and that part is easy Geng. So the leaning is **a primitive,
`f64_from_decimal`, whose precondition is a string Geng has already checked
against R5's grammar**, beside `str_`. It is the same shape as `i32_to_char`
behind `Char.fromCode`.

## Z6 · The questions

1. **Offsets.** *Leaning: amend C13 so the searching and slicing primitives take
   an opaque offset, per §Z2 and §Z3's table,* with a codepoint index only at
   D8's public API. The alternative is C13 as written with intrinsics for every
   function that searches, which is a native implementation of most of
   `String.gren` on each of four backends, and a hidden quadratic wherever one
   is missing. *And the offset's type:* the leaning is a type `core` declares
   and does not expose, `String.Offset`, over an `Int`. It is not an `Int`
   directly, because an offset means a different number on each backend, so a
   `core` function that let one escape would be a differential failure the
   type checker could have caught. Whether a one-field wrapper costs anything in
   a development build is measured in step 1 (§H16.1 found the box).
2. **`str_cmp` answers an `Int`**, -1, 0 or 1, and Geng makes the `Order`.
   *Leaning: yes.* §T13.4 left this open because Core has no `Order`, and an
   `Int` keeps it that way.
3. **Geng first, intrinsics only where measured.** *Leaning: every one of the
   24 becomes Geng over §Z3's primitives, and no intrinsic mechanism is built
   until a function measures badly enough to need one.* C13's rule promises
   intrinsics and nothing implements them. The JS backend's only precedent is
   the saturated-call rule (C13, D144), which is keyed on a primitive, not on a
   `core` name, and C13's first corollary deleted the tables that were keyed on
   names. §Z1's 1.2% says the front end would not notice. A string-heavy
   program might, and step 2's benchmarks are where that is found out.
4. **A `String` holds no lone surrogate, on every backend, and a JS door that
   could admit one replaces it with U+FFFD.** *Leaning: yes.* It is what
   `TextEncoder`, and so `Bytes.fromString`, already does with one, so a
   lone surrogate that got in today already comes out of `Bytes` as U+FFFD.
   The alternative for `Json.Decode.string` is to fail, which refuses JSON that
   every JSON library accepts. Decided here, applied in `Json`'s group.
   (`Bytes.toString` is the other direction and refuses ill-formed UTF-8 with
   `Nothing`, which stays.)
5. **`toFloat` is `f64_from_decimal` behind a Geng grammar check** (§Z5).
   *Leaning: yes*, with correct rounding as the primitive's contract, held by a
   corpus row at the hard cases.
6. **Where `to_utf8`, `from_utf8` and `utf8_valid` are built.** *Leaning: in
   this group*, since C13 put them in `str_` and `Bytes.fromString` and
   `Bytes.toString` are their only callers. `Bytes.js` then loses the two
   functions before its own group starts.

## Z7 · The steps, once §Z6 is settled

1. **The table and the types.** `Core.Prim` gains the offset primitives and
   loses `SIndexOf` and `SToCodepoints`. `Canonicalize.Prim` gets a type for
   every one, with `String.Offset` declared in `core`. `Generate.CoreJS.Prim`
   gets the JavaScript, the saturated-call rule applying where an argument is
   used once. C13 is amended in the same commit.
2. **`String.gren` moves to primitives**, a few functions at a time, with a
   benchmark per function against the kernel before its kernel code is
   deleted, on the three string kinds of §Z2. `split`, `join`, `repeat`,
   `lines` and the searches get their own rows.
3. **`toFloat`** (§Z5), and `fromInt` as a digit loop.
4. **`Bytes.fromString` and `Bytes.toString`** move to `str_to_utf8` and
   `str_from_utf8` (§Z6.6).
5. **`String.js` is deleted.** Then `Json`'s group.

## Z8 · Corpus obligations

| case | holds |
|---|---|
| `accept/string-search-astral` | every search function over a string with astral characters, a two-byte string and an ASCII one, answering the same codepoint indices (the existing `string-index-*` cases cover part of this, and are extended rather than duplicated) |
| `accept/string-split-join-edges` | empty separator, empty string, separator at both ends, a separator that is half a surrogate pair in a string that holds the whole pair (D160) |
| `accept/string-tofloat-rounding` | decimal strings at the correct-rounding hard cases, and R5's grammar edges |
| `bench/str-prims` | the §Z2 table, re-run against the built primitives, so a quadratic that comes back is a number that moved |

---

## Z9 · The decisions, taken 2026-09-15

§Z6's six leanings were accepted as written by Gilbert.

- **D206** — §Z6.1. C13 is amended: the `str_` primitives that search and slice
  take and give an opaque offset, a code unit offset on JavaScript and a byte
  offset on a UTF-8 backend, and a codepoint index exists only at D8's public
  API, converted once by `str_offset_to_index`. The offset's type is
  `String.Offset`, declared in `core` and not exposed. §Z3's table is the set.
- **D207** — §Z6.2. `str_cmp` answers an `Int`, -1, 0 or 1, and Geng makes the
  `Order`.
- **D208** — §Z6.3. Every one of `String.js`'s 24 names becomes Geng over the
  primitives. No intrinsic mechanism is built until a benchmark of a function
  shows it is needed.
- **D209** — §Z6.4. A `String` holds no lone surrogate on any backend. A
  JavaScript door that could admit one replaces it with U+FFFD. Applied to
  `Json.Decode.string` in `Json`'s group, and to `node`'s subscriptions when
  they become `Source`s.
- **D210** — §Z6.5. `String.toFloat` is Geng checking R5's grammar, then
  `f64_from_decimal`, whose contract is correct rounding.
- **D211** — §Z6.6. `str_to_utf8`, `str_from_utf8` and `str_utf8_valid` are
  built in this group, and `Bytes.fromString` and `Bytes.toString` move onto
  them.

## Z10 · Steps 1–5 · `String` on the primitives, and `String.js` deleted — **DONE, 2026-09-15**

§Z7's five steps landed together, because the primitives cannot be exercised
until something declares them, and once `String.gren` declared them there was
nothing left for the kernel file to do.

**The compiler.** `Core.Prim` gains eight `str_` constructors (`end`, `find`,
`find_last`, `offset_to_index`, `next`, `prev`, `char_at`) and `ConvOp
F64FromDecimal`. They are appended to `allPrims` after `DebugLog`, so every
existing wire code keeps its number and the schema stays version 5: 158
primitives become 166, and `PrimSpec` pins the codes on either side of the
boundary. `str_index_of` and `str_to_codepoints` keep their codes and have no
type, so no `core` can name them. `Canonicalize.Prim` gives every other `str_`
primitive a type, the folds being the table's first polymorphic entries.
`Generate.CoreJS.Prim` writes `append`, `eq`, `slice`, `end` and `char_at` as
expressions and the rest as calls to helpers that `Generate.CoreJS` emits once
in a program that reaches a string primitive. `Geng.Core.Wire`'s `primCount`
and `wire.py`'s `no-such-prim` file move with the table. The fork's `cabal test`
has 379 examples and no failures.

**Two amendments as built:**

- **`str_prev` was added.** `popLast` has to find the codepoint before the end,
  and with an offset that is a code unit on one backend and a byte on another,
  nothing in §Z3's table could find it portably. It is `next`'s mirror.
- **The table types an offset as `Int`, and `String.Offset` wraps it in Geng.**
  A primitive's JavaScript is an expression, and a one-field constructor is a
  tagged record in a development build (`m1b-extern.md` §H16.1), so a primitive
  cannot build D206's type. `String.gren` declares the primitives with `Int`
  offsets under names no other module sees, and carries `Offset` through its
  loops. D206 asked what that box costs in a development build: nothing
  measurable (below).

**`core`.** `String.gren` declares 16 primitives and `Bytes.gren` three
(`str_to_utf8`, `str_utf8_valid`, `str_from_utf8`, which `fromString` and
`toString` now are, D211). Every one of `String.js`'s 24 names is Geng
(D208): `split` and `indices` are loops over `find`; `join` a fold;
`repeat` doubles; `lines` normalizes `\r\n` and `\r` to `\n` and splits;
`slice` converts its codepoint indices only when the string has a pair in it;
`toInt` and `fromInt` are digit loops; `toFloat` checks the grammar and calls
`f64_from_decimal` (D210). `String.js` is deleted, and `Bytes.js` loses its two
UTF-8 functions. `core`'s kernel is 11 files and 2,522 lines, from 12 and
2,941.

**Two rows moved, both defects:**

- **`String.split ""` cut an astral character in two.** JavaScript's
  `split("")` splits between code units, so `split "" "a😀b"` answered four
  pieces, two of them lone surrogates. It answers codepoints now. Stock does
  the same, the tracker had nothing for it, and the report is filed as `core#163`:
  `docs/upstream/core-split-empty-separator-cuts-characters.md`, reproduced in
  `gren-bug-reports` `2026-09-15-split-empty-separator`.
- **`String.toInt` answered numbers no `Int` holds.** The kernel's loop built a
  JavaScript number, so `toInt "2147483648"` was 2147483648, an `Int` past D2's
  32 bits that the next arithmetic wrapped (`99999999999 + 1` was 1215752192).
  It is `Nothing` now. Stock is not wrong here, since its `Int` is a double.

**What holds it.** `accept/string-kernel-edges` is new: 117 rows over the edges
of all 24 functions on ASCII, BMP and astral strings, recorded against the
kernel before the port. Only the two rows above moved. Stock diverges in four
recorded ways. Every existing `string-*`, `char-*`, `bytes-*`, `graphemes`,
`unicode-*`, `inspect-*`, `parser-*`, `protobuf-*` and `core-*` case passes on
the fork's four targets and under `--optimize`.

**What it costs, measured** with `bench/str-prims/src/Bench.gren` against
`core` at the commit before the port, 10,000 words of nine characters. Each
number is milliseconds for the row's rounds. Only the same row in the other
column compares:

| function | rounds | ASCII kernel → port | BMP kernel → port | astral kernel → port |
|---|---|---|---|---|
| `split` | 50 | 11 → 20 | 9 → 16 | 9 → 18 |
| `join` | 50 | 84 → 27 | 74 → 36 | 74 → 51 |
| `lines` | 50 | 13 → 13 | 12 → 14 | 15 → 15 |
| `repeat` | 200 | 23 → 0 | 23 → 2 | 23 → 7 |
| `indices` | 20 | 5 → 11 | 5 → 9 | 10 → 14 |
| `slice` (100 KB) | 500 | 336 → 0 | 332 → 31 | 335 → 223 |
| `count` (100 KB) | 500 | 367 → 0 | 372 → 32 | 377 → 142 |
| `foldl` | 20 | 15 → 23 | 16 → 21 | 15 → 21 |
| `any` | 20 | 13 → 13 | 7 → 8 | 7 → 9 |
| `popFirst` | 200,000 | 4 → 5 | 3 → 3 | 2 → 4 |
| `toInt` | 200 | 4 → 13 | 2 → 10 | 3 → 10 |
| `fromInt` | 200 | 10 → 13 | 8 → 11 | 8 → 11 |
| `compare` (sort) | 200 | 4 → 9 | 4 → 5 | 4 → 5 |
| `Bytes` round trip | 50 | 39 → 3 | 51 → 32 | 59 → 50 |

Under `--optimize`; the development build's numbers are the same to within a
millisecond or two in every row, so `Offset`'s box costs nothing measurable.
The port is slower at `split`, `indices` (about 2×), `foldl` (1.4×) and `toInt`
(3×), and faster at `slice`, `count`, `join`, `repeat` and `Bytes`, where the
kernel had walked the string with `Array.from` or a regex. Nothing is
quadratic, and no row is bad enough to ask for an intrinsic (D208).

**The gates pass**, all eight in 720 s: `run.py` 630 case-runs (536 pass, 23
diverge, 71 skip), `core-golden.py` 92 items with `deps.sha256` moving for
exactly `String` and `Bytes`, `cache.py` 91, and `wire.py`'s reports over the
new primitives. Every program's link moved, since every program writes through
`Bytes.fromString`: `append-class` loses the kernel `String` and `Bytes` modules
(9 kernel modules to 7) and gains 19 bindings, the primitives themselves. The
front end was rebuilt on this `core` and passed its bootstrap check.

`Json` is the next group, and the first thing it has to do is D209's: a
`Json.Decode.string` of a lone surrogate escape becomes U+FFFD, which moves
`accept/string-index-surrogate-half`, since that case builds its halves that
way.

*`Json`'s group is surveyed in `docs/m1b-json.md` (2026-09-15).*
