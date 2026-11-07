# `Json` as Geng source, and `Json.js`'s deletion

Status: **survey §O1–§O9, written 2026-09-15; §O7 decided the same day as
D212–D220 (§O10), with §O7.4 amended in review. §O8 step 1 is done (§O11):
the kernel is recorded. §O8 step 2 is done (§O12): `Json` is Geng and `Json.js`
is deleted, and D221, taken there, was accepted the same day. §O8 step 3 is
done (§O13): `Value` has `Eq` and `Inspect`, and `Json.Decode.Error` derives
both. §O8 step 4 is done (§O14): JSONTestSuite is two corpus cases. §O8 step 5
is done (§O15): `bench/json` is re-run against `Json` as built. Step 6, the
gates, has been run at every step. Step 7, JavaScript's fast path, is designed
with a prototype (§O16) and decided as D222–D227 (§O17). §O16.6 step 1, an
extern with a Geng body, is built (§O18), step 2, the `geng-hs-bodies`
target (§O19), and step 3, `core`'s fast path (§O20).**

This is **`m1b-extern.md` §H8 step 7's second group**. D195 put `str_` first
because `Json` becomes Geng over it, and `str_` is built (`m1b-str-prim.md`
§Z10). C13 and `m1a-js-on-core.md` §J7 already say what `Json` becomes:
"Geng source, all of it", with no primitive of its own. So this survey is not
about a primitive table. It asks what `Json` means once it stops being
JavaScript's `JSON` object, what that costs, and where it breaks.

It found four things worth knowing before any code:

- **§O2 lists twelve things `Json.js` does that are JavaScript's or its own
  rather than JSON's**, and two of them are defects in stock Gren, now reported
  for review. Porting the file line by line would copy them onto every backend.
- **A Geng parser is 5 to 8 times slower than `JSON.parse`, and decoding costs
  nothing extra** (§O4). The encoder's cost is somewhere else: **`String.fromFloat`
  is about 40 times slower than JavaScript's `Number::toString`**, because
  the Ryu port does its arithmetic in `UInt64`, which is a `BigInt` on
  JavaScript. That is a finding about `String.fromFloat` and `inspect`
  everywhere, not only about `Json`.
- **The prototype and `JSON.parse` agree on every JSONTestSuite file a `String`
  can hold**, 290 of 318, accepting and refusing the same ones (§O5).
- **A recursive parser in Geng crashes at about 1,350 levels of nesting**, where
  `JSON.parse` reads 100,000 (§O6).

Governing decisions: **C13 / D73** (a primitive only for a representation the
backend owns; everything else in `core` is Geng), **D2** (`Int` is 32 bits),
**D8**, **D164** (a public index counts codepoints), **D206** (the `str_`
primitives take an opaque offset), **D208** (no intrinsic until a benchmark
asks for one), **D209** (a `String` holds no lone surrogate, and
`Json.Decode.string` is where that is applied), **U5** (decimal to float is
correctly rounded, and a host may be substituted where hosts agree), **R5** (one
digit generator for `inspect` and `String.fromFloat`), **A2** (`nan == nan`),
**D204** (`Sqlite` is not ported), **D205** (a JSON Web Key crosses an extern as
text).

---

## O1 · What is true today, measured

**`Json.js` is 431 lines.** `Json/Decode.gren` and `Json/Encode.gren` call 31
names from it. Two other kernel files import it:

- **`Platform.js`** imports `run`, `wrap`, `unwrap` and `errorToString`, for a
  program's flags, for incoming ports, and for both halves of a task port.
- **`node`'s `Sqlite.js`** imports `wrap` and `unwrap`. `Sqlite` is not ported
  (D204), so this import goes when that decision is taken.

`_Json_equality`, the structural equality on decoders, has no caller. D142
deleted `_Utils_eq`, which was the only thing that reached it.

**A `Value` is the host's value.** `Json.Encode.Value` is whatever `JSON.parse`
built, or what `Json.Encode` assembled as a JavaScript object or array. In a
development build it is wrapped as `{ $: JSON, a: value }`, and under
`--optimize` it is the bare value. **A `Decoder` is data**, a tree of tagged
objects that `_Json_runHelp` interprets.

**Every program links the kernel `Json`.** All 88 link reports under
`harness/core-golden/link/` list it, because `Platform.js` imports it and the
harness's program has a flags decoder. The port moves every program's link and
`deps.sha256`, as `str_` did.

**The corpus hardly holds `Json`.** Four cases import it (`core-crypto`,
`node-httpclient`, `string-index-surrogate-half`, and `inspect-core-types` in a
comment), and none is about `Json`'s own behaviour. `bench/ports` and
`bench/flags` run the `Platform.js` boundary. Nothing pins what §O2 lists.

**Who uses it.** The front end reads `gren.json` and package metadata and
writes `--report=json`, a few kilobytes a run. `node`'s `HttpClient` and
`HttpServer` decode bodies. `Crypto`'s JWK functions encode and parse text
(D205).

## O2 · What `Json.js` does that is JavaScript's rather than JSON's

Run on node 22 as a corpus case against `stock-gren` and `geng-hs`. The two
agree on every row but the ones marked. RFC 8259 leaves the first two rows to
the implementation, and the rest are JavaScript showing through.

| behaviour | today | why |
|---|---|---|
| **object member order** | `keyValuePairs` of `{"b":1,"2":2,"1":3,"a":4}` is `1, 2, b, a`. `Encode.object [ b, "1" ]` writes `{"1":2,"b":1}`, not the order it was given | a JavaScript object puts keys that look like array indices first, ascending |
| **duplicate keys** | `{"a":1,"b":2,"a":3}` decodes as `a=3, b=2`, and `Encode.object` with `a` twice writes `{"a":3,"b":2}` | the last value, at the first key's position |
| **`field` on an array** | `field "length" int` on `[1,2]` is `Ok 2`, and `field "0"` reads the first element | `field in value` on a JavaScript array. **A defect, reported** (below) |
| **`field` on an inherited name** | `field "constructor" value` on `{}` succeeds, holding a function, which `encode` writes as `undefined` | `in` follows the prototype chain. Same report |
| **a lone surrogate escape** | `"\uD834"` decodes to a `String` holding 0xD834, which encodes back as `"\ud834"` | `JSON.parse` hands on what a `\u` escape names. D209 decided it becomes U+FFFD |
| **`int` past 32 bits** | `int` of `2147483648` is `Ok 2147483648`; **on `geng-hs`** that `Int` plus 1 is `-2147483647` | the decoder checks for an integer, not for D2's range. The fork's defect, the same one `String.toInt` had (`m1b-str-prim.md` §Z10) |
| **`int` of an overflow** | `int` of `1e400` is `Ok Infinity` on stock and **`Ok 0` on `geng-hs`** | `Math.trunc(Infinity) === Infinity`. **A defect in stock, reported** (below) |
| **numbers** | `float` of `1e400` is `Infinity`; `9007199254740993` is `9007199254740992` | a JSON number is read as the nearest double, which every host does |
| **encoding a float** | `[1e+21,1e-7,0.30000000000000004,100,0,null,null]` for `1e21`, `1e-7`, `0.1+0.2`, `100`, `-0`, `NaN`, `Infinity` | `Number::toString`'s layout; `NaN` and the infinities are `null` |
| **encoding a string** | only `"`, `\` and characters below U+0020 are escaped, as `\b \f \n \r \t` or `\u00XX` in lower case; U+2028, DEL and `/` are written as they are | `JSON.stringify` |
| **indentation** | `encode 12` indents 10 spaces, `encode -1` is compact, an empty array or object is `[]` or `{}` | `JSON.stringify` clamps its argument to 0–10 |
| **a parse error's message** | `This is not valid JSON! ` followed by V8's message. For `{"a" 1}`, node 22 says `Expected ':' after property name in JSON at position 5 (line 1 column 6)` and node 18 says `Unexpected number in JSON at position 5` | the text is the JavaScript engine's, and the position counts UTF-16 code units |

Two more rows are the same on both and are what JSON says: a leading U+FEFF is
refused, and so is any whitespace but space, tab, CR and LF.

**The two reports.** Neither `gren-lang/core` nor `elm/json` has an issue for
either. Both were filed 2026-09-24, as `core#159` and `core#160`:

- `docs/upstream/core-json-field-matches-array-and-inherited-properties.md`,
  reproduced in `gren-bug-reports` `2026-09-15-json-field-on-arrays`. The
  broken composition is `oneOf [ field "length" int, array int ]`, which
  decodes `[10, 20, 30]` as a length of 3.
- `docs/upstream/core-json-decode-int-accepts-infinity.md`, reproduced in
  `2026-09-15-json-int-infinity`. An `Int` that `String.toInt (String.fromInt n)`
  does not read back.

`core#45` (`index` with a negative index) and `core#116` (`hasOwnProperty`) are
already open and were not reported again.

## O3 · What a `Value` becomes

On a backend that is not JavaScript there is no host JSON value to hold, so
`Json.Encode.Value` becomes a Geng type. The prototype's is the obvious one,
with the constructors not exposed:

```gren
type Value
    = Null
    | Bool Bool
    | Number Float
    | Str String
    | Arr (Array Value)
    | Obj (Array { key : String, value : Value })
```

Four things follow from that, whatever §O7 decides about the details:

- **A `Decoder` can be a function**, `Value -> Result Error a`. The kernel's
  decoders are data only so that `_Json_equality` could compare them, and that
  has no caller (§O1). `decodeValue` is applying the function, and
  `decodeString` is parsing and then applying it.
- **Every row of §O2 becomes a decision** instead of an accident, because
  nothing JavaScript does reaches the tree.
- **`Inspect` and `Eq` become writable.** The open item "`Json.Encode.Value`
  has no `Inspect` instance" was held back only because a JSON object's key
  order was the backend's. A tree has an order, and it is whatever the parser
  and `Encode.object` put there. Once `Value` has an instance,
  `Json.Decode.Error` derives.
- **`Platform.js`'s boundary needs a walk in each direction.** A flag, an
  incoming port value or a task port's answer is a JavaScript value, and
  becomes a tree. An outgoing port value is a tree, and becomes a JavaScript
  value. While `Platform.js` is kernel code (item 4 deletes it), that walk can
  build the constructors through the splicer, as the kernel builds
  `Json.Decode.Failure` today, so nothing about `--optimize`'s constructor
  numbering leaks (`m1b-extern.md` §H2). A JavaScript value JSON cannot say (`undefined`, a
  function, a `DataView`) needs a rule. `undefined` flags are the case every
  `Node.SimpleProgram` has, and its decoder is `succeed {}`.

`Crypto` is not at this boundary, since D205 moved JWK to text. No `@extern`
declares a `Json.Encode.Value`.

## O4 · What it costs, measured

`bench/json/Proto.gren` is a prototype of `Json` over the `str_` primitives. It
is a recursive-descent parser stepping with `str_next` and reading with
`str_char_at`, a string scan that slices once when there is no escape,
`f64_from_decimal` for a number, an encoder writing `Number::toString`'s layout
over `String.Ryu`'s digits, and decoders as functions. It re-encodes all three
inputs below to exactly the text `Json.Encode.encode 0` wrote.

`bench/json/src/Bench.gren` builds it into a `core` worktree at `997af27` and
times it against `Json.js`, on node 22.23.2. Each number is milliseconds for 20
rounds. "decode" is parsing plus decoding into Gren values (a five-field
record, an `Array Float`, an `Array String`). The **`JSON.parse` + tree**
column is `bench/json/intrinsic.js`, which parses with `JSON.parse` and walks
the result into the tree a Geng `Value` would be, in JavaScript: it is what an
intrinsic for `decodeString` would cost.

| input | row | `Json.js` | prototype | ratio | `JSON.parse` + tree |
|---|---|---|---|---|---|
| **records**, 20,000 objects, 2.1 MB | parse | 143 | 786 | 5.5 | 340 |
| | decode | 295 | 901 | 3.1 | |
| | encode | 169 | 2,437 | 14 | |
| **numbers**, 200,000 floats, 3.3 MB | parse | 178 | 907 | 5.1 | 324 |
| | decode | 415 | 1,004 | 2.4 | |
| | encode | 293 | 11,443 | 39 | |
| **text**, 20,000 Greek strings with an emoji and escapes, 0.73 MB | parse | 20 | 162 | 8.1 | 30 |
| | decode | 27 | 188 | 7.0 | |
| | encode | 58 | 192 | 3.3 | |
| `String.fromFloat` of the numbers' 200,000 floats, alone | | | 12,783 | | |

Under `--optimize`. The development build is within 25% on every row.

**What the table says:**

- **Decoders over a tree cost what the kernel's interpreter costs, or less.**
  Taking parse from decode leaves the decoders' share: 152 ms against 115 for
  the records, 237 against 97 for the numbers. So the design question in
  `Decoder` is free.
- **Parsing is 5 to 8 times `JSON.parse`.** The text input is the worst, since
  V8's scanner is native and the prototype takes a `str_next` per character. An
  intrinsic parse followed by a walk into the tree would be 2 to 5 times faster
  than the prototype. But it would also start from an object `JSON.parse` has
  already reordered and de-duplicated, which is §O7.2's business.
- **`str_next` costs nothing.** An earlier version of the prototype stepped
  past ASCII with `+ 1`, which is true on UTF-16 and on UTF-8 but is no promise
  D206 makes. Replacing it with `str_next` in every loop moved no row by more
  than 1%. V8 inlines the helper. D206's contract needs no amendment for `Json`.
- **Encoding a float is the whole of the encoder's cost, and it is not
  `Json`'s.** `String.fromFloat` alone takes 12.8 s for 4 million floats, **3.2
  µs each**, where `String(x)` takes 75 ns: about 43 times slower. A CPU profile
  of the run puts it in the `UInt64` arithmetic `String.Ryu` is written in.
  Across the whole run, `UInt64`'s `shiftRightZfBy` has 12.5% of the self time,
  `String.fromUInt64` 8.2%, `Ryu.decimal` 7.2%, `UInt64.and` 5.1%, `shiftLeftBy`
  4.6% and `umul128` 3.9%, with the garbage collector at 13%. `UInt64` is a
  `BigInt` on JavaScript (`representation.md` R2). Every `inspect` of a float
  pays this today. `m1b-ryu.md` measured the port's digits and never its speed.
- **The host has what Ryu computes.** `Number.prototype.toExponential()` with
  no argument writes the shortest digits that round-trip. On 1,999,031 random
  finite doubles, its digits and `Number::toString`'s agreed on every one, at
  85 ns a call. U5 and R5 already allow a host to be substituted where hosts
  agree. §O7.8 asks whether this is that case.

**What a real program pays is unmeasured.** The front end's JSON is a few
kilobytes a run. A server decoding request bodies is where parsing's 5 to 8
times would show, and nothing in this repository is that program.

## O5 · The grammar, against JSONTestSuite

`bench/json/suite` runs JSONTestSuite's `test_parsing` directory (commit
`1ef36fa`, 318 files) through `Json.js` and through the prototype. **290 files
can be held in a `String`.** 25 of the 28 left out are not UTF-8, so no
`String` holds them and `Bytes.toString` refuses them before a parser could.
Two are 100,000 levels deep, which crash the prototype (§O6). One holds a
literal U+FFFF, which `compiler#384` would corrupt when written as a Gren
escape.

| files | expected | `Json.js` | prototype |
|---|---|---|---|
| `y_`, 94 | accept | accepts all | accepts all |
| `n_`, 174 | refuse | refuses all | refuses all |
| `i_`, 22 | either | accepts 21, refuses the UTF-8 BOM | the same |

**Every verdict agrees.** Where both accept, the re-encoded text differs in 12
files: 10 lone surrogates, which the prototype turns into U+FFFD as D209 says,
and the two duplicate-key files, where the prototype keeps both members and
`Json.js` keeps the last. The suite has no key that looks like an array index,
so it never sees the order row of §O2.

## O6 · How deep it nests

`bench/json/depth` nests arrays `N` deep, in a development build, node 22:

| reader or writer | deepest that works |
|---|---|
| `Json.js` parsing (`JSON.parse`) | past 100,000 |
| `Json.js` encoding (`JSON.stringify`) | about 4,150 |
| prototype parsing | about 1,350 |
| prototype encoding | at least 1,350, the depth it can parse |

Past the limit, each fails with `RangeError: Maximum call stack size exceeded`.
The program crashes. It does not get an `Err` back. `geng/protobuf`
registered the same kind of cliff (`m1b-protobuf.md` §Q14: decoding at about 700). It is lower than
`JSON.stringify`'s because each level of the prototype is three calls deep:
`parseValue`, `parseArray` and `parseElements`. Other libraries pick a limit: `serde_json` refuses
past 128 levels, Go's `encoding/json` past 10,000, and both return an error.
§O7.5 asks which way `Json` goes.

## O7 · The questions

1. **`Value` is a Geng tree and `Decoder` a function** (§O3). *Leaning: yes*,
   the constructors not exposed. It is the only design a non-JS backend has,
   and §O4 measured that the decoding half costs nothing. The alternative, a
   host value per backend behind an intrinsic parser, makes every row of §O2 a
   fact about each backend.
2. **Member order and duplicate keys.** *Leaning: source order, and last value
   wins at its first key's position*, in `decodeString` and in `Encode.object`
   alike. Source order is what every non-JS backend has without trying, and
   what a program writing `Encode.object [ b, a ]` meant. Last-wins at the first
   position is what JavaScript and Python do with a duplicate, so a Geng program
   and a peer in either see the same members, which is what matters when two
   parsers disagree about a duplicate. It diverges from stock on keys that look
   like array indices, recorded against `stock-gren`. The cost is a lookup per
   member while parsing, linear for the small objects that are most JSON and
   quadratic on a wide one unless the parser switches to a `Dict` past some
   width. Neither is measured. The alternative is to keep every member, which
   is cheaper and faithful to the text, and has `keyValuePairs` answering a
   duplicate that nothing else does.
3. **Numbers.** *Leaning:* a `Number` holds a `Float`, the correctly rounded
   double (U5). `int` accepts only an integral value in D2's `Int` range, which
   fixes the fork's wrap and both infinities. `float` accepts the infinity an
   overflow rounds to, as `JSON.parse` and Python do. `encode` writes `NaN` and
   the infinities as `null`, and floats in `Number::toString`'s layout, which
   the prototype matched on 200,000 floats. Keeping a number's text, so that an
   `Int64` decoder could be exact past 2^53, would be an API addition, and is
   not asked here.
4. **The parser is Geng, and JavaScript gets a fast path later.** *Leaning, as
   amended in review:* the Geng parser is the definition of what
   `decodeString` answers and the implementation on every backend. None but
   JavaScript has a host parser near §O7's rules. The 5 to 8 times §O4
   measured is what D208 waits for, so on JavaScript a fast path is planned, as
   its own step after the port, held to the Geng parser rather than defining
   anything itself. The first draft leaned to no intrinsic, on the ground that
   `JSON.parse` loses §O7.2's order. That is true of only part of the answer:

   | §O7's rule | `JSON.parse`, then a walk into the tree |
   |---|---|
   | last value at its first key's position (§O7.2) | already what it does |
   | a lone surrogate becomes U+FFFD (D209) | the walk fixes each string |
   | source member order (§O7.2) | lost only in an object with a key that looks like an array index, which the walk can detect, handing the whole text to the Geng parser |
   | Geng's parse error (§O7.6) | on failure, the Geng parser runs again for its message, so only the failing path pays |

   §O4's `JSON.parse` + tree column puts that path at 2.3 times faster than the
   prototype on the records and 5.4 times on the text. The index-key check is
   not measured. Two things are open before it is built. **How a `core`
   function gets a JavaScript body**: no intrinsic mechanism exists (D208), and
   a primitive cannot build `Value`'s constructors (`m1b-str-prim.md` §Z10), so
   the likely shape is D198's, JavaScript building the tree through Geng
   builder functions, which leaves `ffi.md` to say whether an extern with no row
   for a backend falls back to a Geng body. **And how much of the gap tuning the
   Geng parser closes first**, which helps every backend: the text input's 8
   times is a scan a character at a time where `str_find` could jump to the
   next `"` or `\`, and every value allocates a result record. Neither is
   measured.
5. **Nesting.** *Leaning: the parser and the encoder keep their own stack*, so
   neither has a limit a program can reach by accident and the parser matches
   `JSON.parse`. The alternative is a depth limit with an error, as
   `serde_json` has. Either way, a crash is not an answer (§O6). A decoder
   recurses as the user's decoder does, and `lazy` is that, so decoding is not
   part of this.
6. **A parse error's message.** *Leaning: Geng's own, naming the reason and the
   position as a line and a codepoint column*, pinned by the corpus. The
   message is `Failure`'s `message`, a `String` in a public type, so this is the
   only place the reason and the position can go. Stock diverges on every
   parse-error row, and already disagrees with itself between node 18 and 22.
7. **Instances.** *Leaning: `Eq Value` derived, with member order significant,
   and `Inspect Value` as `encode 0`*, which closes the open item and lets
   `Json.Decode.Error` derive.
8. **`String.fromFloat` on JavaScript** (§O4). *Leaning: it is its own item,
   registered now and decided with its own short measurement.* **The
   measurement was made 2026-09-17 and the decision is D328** (`m1b-ryu.md`
   §Y16): a primitive answering the shortest digits and the exponent, with
   R5's layout staying in Geng and the Ryu port kept as the portable
   implementation. The alternative named below — cheaper `UInt64` on
   JavaScript — stays R2.1's question and is not spent here. It is not
   `Json`'s to decide, and `Json` does not wait for it. `Json.Encode.float` gets
   whatever `String.fromFloat` gets. The candidate is a primitive answering the
   shortest digits and exponent, written on JavaScript as `toExponential()`
   and on other backends as the Ryu port or the host's shortest printer, which
   R5 and U5 allow where hosts agree. The alternative is making `UInt64`
   arithmetic cheaper on JavaScript, which would help `Int64` too.
9. **The `Platform.js` walk for a value JSON cannot say** (§O3). *Leaning:
   what `JSON.stringify` would keep*: `undefined`, a function and a symbol are
   `Null` in an array and absent in an object, and `undefined` at the top is
   `Null`. A port then sees exactly what JSON could carry. Item 4 replaces the
   boundary, and this rule is only for as long as `Platform.js` lives.

## O8 · The steps, once §O7 is settled

1. **Record the kernel first.** A new `accept/json-kernel-edges`, the rows of
   §O2 and the edges of every exposed function, recorded against `Json.js`
   before the port, with `stock-gren`'s divergence written down. It is what
   `m1b-str-prim.md` §Z10's `string-kernel-edges` was for `String`.
2. **`Value` and `Decoder` in Geng**, the parser and encoder over the `str_`
   primitives, `decodeString` and `decodeValue`. `Json.js` is deleted.
   `Platform.js` gets §O7.9's walk. The rows step 1 recorded move only where
   §O7 said they would, and each one that moves is named in the commit. **The
   parser is profiled and tuned here** (D215), `bench/json` numbers before and
   after, since what tuning closes is what the fast path is left to close.
3. **The instances** (§O7.7), and `Json.Decode.Error` derives.
4. **JSONTestSuite as a corpus case**, generated as `bench/json/suite` does it,
   with every verdict and every re-encoded value, the files a `String` cannot
   hold left out and named.
5. **`bench/json` re-run against the built `Json`**, the prototype column
   replaced by the real one.
6. **The gates.** Every program's link moves (§O1).
7. **JavaScript's fast path** (D215), as its own short design once steps 1–6
   stand: the mechanism, the index-key check measured, and every `json-*` case
   and JSONTestSuite run through both paths, which must agree.

## O9 · Corpus obligations

| case | holds |
|---|---|
| `accept/json-kernel-edges` | §O2's rows and every function's edges, recorded against the kernel before the port |
| `accept/json-test-suite` | JSONTestSuite's 290 files: verdicts, and re-encoded values where they are accepted. **Written** (§O14), with 291 files, and `accept/json-test-suite-messages` beside it |
| `accept/json-object-order` | source order through `decodeString`, `keyValuePairs`, `Encode.object` and `Encode.dict`, with keys that look like array indices and duplicates (§O7.2) |
| `accept/json-numbers` | `int` at D2's edges and past them, the overflows, `-0`, and `encode`'s layout at `Number::toString`'s thresholds (§O7.3) |
| `accept/json-deep` | a value nested past `JSON.stringify`'s limit, parsed and encoded (§O7.5) |
| `accept/string-index-surrogate-half` | moves: its halves are decoded from `\uD834` and `\uDD1E`, which become U+FFFD (D209), so the case has to build them another way or record that it cannot |
| `bench/json` | §O4's table, so a parser that slows down is a number that moved. **Re-run against the built `Json`** (§O15), as `bench/json/built` |

---

## O10 · The decisions, taken 2026-09-15

§O7's leanings were accepted by Gilbert, §O7.4 after an amendment in review:
his concern was the 5 to 8 times, and the answer was that the Geng parser is
what every backend runs and what JavaScript's fast path is held to, not the
last word on JavaScript's speed.

- **D212** — §O7.1. `Json.Encode.Value` is a Geng type whose constructors
  `core` does not expose, and `Json.Decode.Decoder` is a function from a
  `Value`. `Json.js` is deleted.
- **D213** — §O7.2. An object's members are in source order, and in
  `Encode.object`'s and `Encode.dict`'s order. A duplicate key keeps its last
  value at its first position, in `decodeString` and in `Encode.object` alike.
  Stock's reordering of keys that look like array indices is a recorded
  divergence.
- **D214** — §O7.3. A JSON number is the correctly rounded `Float` (U5). `int`
  accepts an integral value in D2's `Int` range and nothing else. `float`
  accepts the infinity an overflow rounds to. `encode` writes `NaN` and the
  infinities as `null` and a float in `Number::toString`'s layout.
- **D215** — §O7.4, amended. The parser is Geng, and it defines what
  `decodeString` answers on every backend. It is profiled and tuned in the
  port. JavaScript gets a fast path afterwards, as its own step (§O8 step 7),
  which has to give the Geng parser's answer on every input and falls back to
  it for an object with an index-like key and for a failure's message.
- **D216** — §O7.5. Neither the parser nor the encoder recurses per level of
  nesting. A decoder recurses as the program's decoder does.
- **D217** — §O7.6. A parse failure's message is Geng's own, naming the reason
  and the position as a line and a codepoint column, and pinned by the corpus.
- **D218** — §O7.7. `Eq Value` is derived, with member order significant, and
  `Inspect Value` is `encode 0`. `Json.Decode.Error` derives both.
- **D219** — §O7.8. `String.fromFloat`'s cost on JavaScript is its own item,
  registered in `open-items.md`, and `Json` does not wait for it.
- **D220** — §O7.9. `Platform.js` walks a JavaScript value into a `Value` by
  what `JSON.stringify` would keep: `undefined`, a function and a symbol are
  `Null` in an array and absent from an object, and `undefined` at the top is
  `Null`. The rule lasts as long as `Platform.js` does.

---

## O11 · Step 1: the kernel, recorded

`accept/json-kernel-edges` is new: **226 rows** over every function
`Json.Decode` and `Json.Encode` expose and every row of §O2, recorded on
`geng-hs` against `Json.js` before the port. The fork's `Json.js` and
`Json/*.gren` are byte for byte stock 7.4.2's, so `stock-gren` answers the same
on every row but two kinds, both recorded in `divergence.txt`: `int` past 32
bits (stock's `Int` is a double) and `String.fromFloat`'s layout (R5). The four
other fork targets and `--optimize` give `expected.txt` exactly.

A decoder's answer is written as `Ok` and the value, or `Err` and
`errorToString`'s text, with each newline written `\n` and every control,
line-separating or invisible character as `\u{XX}`. That last rule was found
the hard way: V8's message for a form feed quotes the form feed, and the
harness split the row in two.

### O11.1 · What the recording found beyond §O2

- **`errorToString` writes every path backwards.** `at [ "a", "b" ] int` on
  `{"a":{"b":true}}` says `json.b.a`, and a failure at `[1][1][0]` says
  `[0][1][1]`. `elm/json` builds the path by consing and reverses it before
  joining; the Gren port kept the prepend and dropped the reverse. The code is
  Geng in `Json/Decode.gren`, not `Json.js`, and upstream `main` still has it.
  **New; filed 2026-09-24 as `core#161`**,
  `docs/upstream/core-json-errortostring-path-reversed.md`
  (`gren-bug-reports` `2026-09-15-json-error-path-reversed`).
- **`Encode.object` drops a member named `__proto__`**, and when its value is
  an object, makes it the prototype, where `field` then finds its fields.
  `JSON.parse` defines the property, so decoding keeps it, and a decode followed
  by an encode loses it. **New; filed 2026-09-24 as `core#162`**,
  `docs/upstream/core-json-encode-object-drops-proto.md`
  (`2026-09-15-json-encode-object-proto`).
- **The fork's `int` is worse than §O2's row said.** It is not only that a
  later `+ 1` wraps: `4294967296` and `9007199254740993` decode as `Ok 0`,
  `1e400` as `Ok 0`, `-1e400` as an `Int` that `String.fromInt` writes as `-0`,
  and `Encode.float` of an infinity through `decodeValue int` as `Ok 0`.
- **`index -1` succeeds into `undefined`.** `index -1 int` fails with a value
  `encode` writes as `undefined`, and `index -1 value` answers `Ok` with it
  (`core#45`, already open). The same `undefined` comes from `field
  "hasOwnProperty"` on `{}`.
- **`oneOf`'s message** puts four newlines between its parts and indents blank
  lines with four spaces. It is recorded as it is. Nothing in §O7 asks for it
  to change.

### O11.2 · What step 2 is expected to move

Counted from `expected.txt`, so that step 2's commit can be checked against a
number rather than against memory:

| decision | rows | which |
|---|---|---|
| D209 | 4 | the three lone-surrogate `string` rows and `value` of `"\uD834"` re-encoded |
| D212 | 12 | `field "length"` and `field "0"` on an array and the `oneOf` built on it; `constructor`, `toString`, `__proto__` and `hasOwnProperty` on `{}`; both `index -1` rows; both `Encode.object` `__proto__` rows |
| D213 | 5 | `keyValuePairs` of the index-like keys, twice; `value` of an object re-encoded; `Encode.object`'s order and index-like keys |
| D214 | 9 | `int` of `2147483648` (twice), `-2147483649`, `4294967296`, `9007199254740993`, `±1e400`; `decodeValue int` of `2147483648.0` and of an infinity |
| D217 | 29 | every parse error, including `succeed 42` of text that is not JSON |
| the path defect | 3 | `at [a,b]`, `field 1a`, and the `lazy` tree |

**62 rows move and 164 stay.** The duplicate-key rows are among those that
stay: `JSON.parse` already keeps the last value at the first position, which is
D213's rule. The last line of the table is not one of §O10's decisions. It is a
defect in Geng code the port rewrites anyway, and fixing it there is what §Z10
did with `split ""`, but it is named here so that it is seen before it lands
rather than after.

---

## O12 · Step 2: `Json` is Geng, and `Json.js` is deleted

Built 2026-09-15, with the path fix §O11.2 named, which Gilbert asked for in
review.

### O12.1 · What was built

- **`Json.Value`**, a new `core` module that `gren.json` does not expose. It
  holds `type Value` with its six constructors, the parser, the encoder, the
  duplicate rule every object goes through, and `foldHost`, which rebuilds a
  value bottom up from one builder per constructor. It is 1,422 lines, most of
  them the parser's messages and the `Number::toString` layout.
- **`Json.Encode`** builds a `Value` directly. `Value` is
  `type alias Value = Json.Value.Value`, and `object` and `dict` go through
  D213's rule.
- **`Json.Decode`**'s `Decoder a` is `Decoder (Json.Value.Value -> Result Error a)`.
  Every function that was a kernel name is Geng over the tree, `map3` to `map8`
  are `andMap` over `map2`, and `errorToString` appends each step of the path
  instead of prepending it, which is the fix §O11.2 named.
- **`Json.js` is deleted.** `core`'s kernel is 10 files and 2,198 lines, from
  11 and 2,522.
- **`Platform.js`** walks a flag, an incoming port value, a task port's answer
  and a task port's rejection into a `Value` by D220's rule, and walks an
  outgoing value back through `foldHost`. It imports `Json.Decode` and
  `Json.Value` in place of the kernel file.
- **`node`'s `Sqlite.js`** takes the same two walks from `Platform.js`. It is
  not ported (D204), and nothing runs it, but it still has to build.
- **The compiler** learns where `Value` lives: `ModuleName.jsonValue`, the
  payload and task-error checks in `Canonicalize.Effects`, and the `Value` type
  `Core.Lower.Port` writes. The task-error check did not dealias, and now does.

### O12.2 · D221: `Value` lives in an internal module

D212 says `core` does not expose `Value`'s constructors. `Json.Decode` has to
take a value apart, and one Gren module can only use what another exposes, so
the constructors cannot live in `Json.Encode` with `Decode` reaching them. Three
ways were open: expose them, which is what D212 refused; put every decoder in
`Json.Encode` and re-export them, which puts them in `Json.Encode`'s public API;
or define `Value` in a module no program can import. The third is taken.

**D221** (accepted by Gilbert, 2026-09-15): `Json.Encode.Value` and `Json.Decode.Value` are
aliases of `Json.Value.Value`, defined in a `core` module outside
`exposed-modules`. The compiler's two checks that recognise the type by name,
a port's payload and a task port's error, look for `Json.Value.Value` after
dealiasing, and port lowering writes that type into Core. What a program sees
does not change: it writes `Json.Encode.Value`, and the two messages that name
the type still say `Json.Encode.Value`. A package's documentation shows the
alias.

### O12.3 · What moved in `accept/json-kernel-edges`

**61 rows moved and 165 stayed**, against §O11.2's count of 62. The row that
did not move is `oneOf [ field "length" int, map Array.length (array int) ]` on
`[10,20,30]`. `field "length"` now fails, as D212 says, and the second decoder
gives the same `Ok 3`, so the text does not move. §O11.2 counted the decoder,
not its answer. Every other row moved as the table said.

`index -1` now fails with `Expecting an index of 0 or more. Need index -1, which
no array has`, which is new text: the kernel read `undefined` there, so there
was no message to keep. A first build answered `Ok 8`, because `Array.get`
counts a negative index from the end.

The parse errors read as follows. Each names the reason and where it was found,
and says what it found there. A control, format or line-separating character is
named as `U+XXXX`, and anything else between quotes (§O14.3 found the first
build naming too few of them, and widened the rule):

| input | message after `This is not valid JSON! ` |
|---|---|
| `{"a" 1}` | `Expected ':' after an object key, but found '1' at line 1, column 6` |
| `[1,]` | `Expected a JSON value, but found ']' at line 1, column 4` |
| `01` | `Unexpected '1' after the JSON value at line 1, column 2` |
| `tru` | `Expected 'true' at line 1, column 1` |
| `"a⇥b"` | `Unescaped control character U+0009 in a string at line 1, column 3` |
| U+FEFF `1` | `Expected a JSON value, but found U+FEFF at line 1, column 1` |
| `[1,⏎2,⏎x]` | `Expected a JSON value, but found 'x' at line 3, column 1` |

A line ends at a line feed, and a column counts codepoints from 1.

**`accept/string-index-surrogate-half` moved**, as §O9 said it would. Its two
halves came from `\uD834` and `\uDD1E`, which now decode to U+FFFD. No other
source a program controls can produce one: a port's string is made well formed
by the walk, and an extern refuses one. So on the fork the case now searches
for U+FFFD, and it gained a row saying what the decode gave. It stays for
stock, whose record is the defect it was written for. D160's guard is now
reachable on the fork only through `node`'s remaining kernel code.

### O12.4 · The boundary

A new hand test drives D220's rule through a real flag, in a development build
and under `--optimize` alike. `undefined`, a function and a symbol are absent
from an object and `null` in an array, and so are `NaN` and `Infinity`. A
`Date` is its `toJSON`, and a boxed number, string or boolean is its primitive.
A lone surrogate is U+FFFD. A key named `__proto__` comes back out as an own
member, with the object's prototype untouched. A BigInt is refused with
`JSON.stringify`'s `TypeError`.

**One departure from `JSON.stringify`'s text:** `-0` comes back out as `-0`.
`JSON.stringify` writes `0`, but the walk hands over the number, not its text,
and the port's `Value` held `-0`.

`bench/ports` and `bench/flags`, pointed at the fork's `core`, print exactly the
lines their READMEs record, in both builds.

### O12.5 · Nesting

`accept/json-deep` is new. It parses, encodes and re-parses arrays and objects
nested 100,000 levels deep, encodes a value built 100,000 levels deep with
`Encode`, and names where an unclosed one fails. A hand test went to 200,000
levels. Stock crashes in `JSON.stringify` and prints nothing.

**D216 rests on `Core.Pass.TailCall`.** The parser and the encoder are each one
self-recursive function, and a self tail call becomes a loop only in that pass.
`geng-hs-nopasses` and `geng-hs-spec` leave it out, so they crash on this case
as stock does. That is recorded as their divergence, since those two targets
are the harness's "without" half and not a build anything ships from (D169).

### O12.6 · Tuning (D215)

`bench/json/port/` builds the same `Bench.gren` against a copy of the ported
`core`, so that its `kernel` rows are the port, and the `proto` rows still check
it. Milliseconds for 20 rounds, `--optimize`, node 22.23.2, all the same afternoon.
The first-build column is an earlier run than the other three, which were taken
one after another. A row moves by about 10% between runs: the prototype's
records parse was 877, 868, 753, 769, 794 and 763 ms across six.

| input | row | `Json.js` | port, first build | port, tuned | `JSON.parse` + tree |
|---|---|---|---|---|---|
| **records** | parse | 160 | 1,013 | **738** | 380 |
| | decode | 325 | 1,246 | **895** | |
| | encode | 178 | 3,745 | **3,187** | |
| **numbers** | parse | 181 | 1,167 | **696** | 329 |
| | decode | 406 | 1,259 | **779** | |
| | encode | 306 | 15,235 | **13,257** | |
| **text** | parse | 20 | 215 | **122** | 29 |
| | decode | 42 | 241 | **130** | |
| | encode | 60 | 263 | **207** | |

Three changes, each measured on a CPU profile of 40 parses of the records and
200 of the text:

1. **No frame per element.** The container being filled is `run`'s own
   arguments, so a frame is allocated when an array or object opens rather
   than each time an element is added. An object is checked for a duplicate key
   only when two of its keys set the same bit of a 32-bit hash of their length
   and first and last characters, so the check allocates nothing for the
   five-field objects of the records input.
2. **No record per string.** `stringEnd` answers the offset of the closing
   quote, and the string is one slice. Only a string with an escape goes to the
   decoding scanner, starting at its first backslash. The collector's share
   went from 35% to 23%.
3. **`Int` comparisons over `i32_lt`.** This one is not `Json`'s. Under the
   default passes, `i >= end` at `Int` compiles to a call of `Basics.ge`'s
   specialization, which calls `Ord Int`'s `compare`, which is
   `A2(_Utils_compare, a, b)`, a kernel call answering an `Order` that is then
   tested. `Json.Value` compares through four small functions over `i32_lt`
   instead. That alone took parsing from 1,058 to 700 ms on the numbers, 191 to
   121 on the text and 920 to 732 on the records, and took `stringEnd` from 19%
   of the profile to 3%. **Every `Int` comparison in `core`'s Geng pays this.**
   It is registered in `open-items.md` rather than fixed here.

**Where the port stands.** Parsing is 3.8 to 6.1 times `JSON.parse`, where §O4's
prototype was 5 to 8. It is 1.9 to 4.2 times the `JSON.parse` + tree path that
step 7's fast path would take. Decoding over the tree adds 8 to 157 ms to parsing,
against `Json.js`'s 22 to 225. Encoding is `String.fromFloat` (D219). The text input's
encode is 3.5 times `JSON.stringify`, with no float in it, and nothing here was
done about that.

### O12.7 · What every program now links

A program that only writes `hello` grew from 105,883 to 176,166 bytes under
`--optimize`, and from 25,157 to 46,150 gzipped, against `core` at `997af27`.
Grouping the bundle by module: `String.Ryu` and its tables are 42.7 KB,
`Json.Value` 20.0 KB, and `Basics`, `Bitwise` and `Math` 12.2 KB more, most of
that `UInt64`'s `BigInt` arithmetic. The kernel `Json` was 9.5 KB.

The path is `Platform.js`'s import of `Json.Decode.errorToString`, which it
calls only in a development build, to crash with a readable message when a
program's flags do not decode. `errorToString` renders the failing value with
`Json.Encode.encode`, and the encoder writes floats with Ryu. A kernel import
cannot depend on the build mode, so every program links all of it.

A first build was 194,154 bytes, because `escapeChar` lowercased two hex digits
with `String.toLower`, which linked `Unicode`'s case tables. It writes the
digits directly now.

Nothing further is done here. D219's item, a primitive for the shortest digits
that is `toExponential()` on JavaScript, would take Ryu out of every JavaScript
bundle, and that item now carries this number too. Item 4 deletes
`Platform.js`, and the import with it.

*__Both sentences are answered, 2026-09-17__ (`m1b-ryu.md` §Y16). The primitive
is D328, measured at 7.0×. "Out of every JavaScript bundle" was true only while
`Platform.js` lived: item 4 did delete it, and a program writing `hello` is now
48,632 bytes with no Ryu symbol and no table in it, so the primitive takes the
tables out of the programs that print a float and out of no others (§Y16.5).*

### O12.8 · Next

Step 3, the instances (D218), then step 4, JSONTestSuite as a corpus case. The
`Ord Int` finding is the first thing to look at in any later speed work, since
it affects `String` as much as `Json`.

---

## O13 · Step 3: the instances

Built 2026-09-15.

### O13.1 · What was built

- **`instance Eq Value`** in `Json.Value`. Two values are equal when they are
  the same tree: the same constructor, `Float`'s `==` at a number, so a NaN
  equals a NaN and `-0` equals `0` (A2), `str_eq` at a string, and an array's
  elements and an object's members compared in order, the keys as well as the
  values. `{"a":1,"b":2}` and `{"b":2,"a":1}` are not equal, which is D218's
  "member order significant".
- **`instance Inspect Value`** is `encode 0`.
- **`Json.Decode` imports `Inspect`**, and `Error` derives both, as §G44 left
  it waiting to (`open-items.md`). Nothing in `Json.Decode.Error` is written by
  hand.

### O13.2 · `Eq` is written, not derived

D218 says `Eq Value` is derived. **It cannot be**, and was not going to be:
`Obj` holds an `Array` of records, and a record that is a type constructor's
argument has no instance to hand `Eq (Array a)` as its witness
(`classes.md` §2.1, `m1b-classes.md` §G37.4). A probe type
`O (Array { key : String, value : V })` in a program gets `NO INSTANCE`, as
`Value` did before this step. Changing `Obj`'s payload to a custom type would
make it derive, and would change what the parser, the encoder, `foldHost` and
every decoder build, for an instance.

So the instance is written, and **it answers what a derived one would**: the
same constructor order, the same `Eq Float`, the members in the array's order.
It differs in one thing a derived instance could not do. **It keeps a stack of
its own**, as the parser and encoder do, so that comparing two values
100,000 levels deep does not run out of JavaScript's, and it stops at the first
difference. That is D216's reasoning carried to `==`, not a new decision: a
value the parser reads without a limit should compare without one. Like the
parser, it relies on `Core.Pass.TailCall` (§O12.5).

### O13.3 · What `inspect` writes

`inspect` of a value is its compact JSON text, so the rows follow D214's layout
rather than R5's scalars:

| value | `inspect` |
|---|---|
| `Encode.float 1.5`, `1e21` | `1.5`, `1e+21` |
| `Encode.float -0.0` | `0` |
| NaN, `-infinity` | `null` |
| `Encode.string "a b"` | `"a b"` |
| `Just (Encode.string "a b")` | `Just "a b"` |
| `{ id = 1, body = … }` | `{ body = {"a":[true]}, id = 1 }` |
| a parse error | `Failure { message = "This is not valid JSON! Expected ':' after an object key, but found '1' at line 1, column 6", value = "{\"a\" 1}" }` |

Two things follow that D218 did not spell out, and both are recorded rather
than changed:

- **`inspect` does not tell every unequal pair apart.** A number that is NaN or
  an infinity renders as `null`, as JSON has no other way to write it, so
  `Encode.float (0 / 0)` and `Encode.null` inspect alike and are not equal.
  `-0` renders as `0`, and those two are equal. Every other value round-trips
  through its rendering.
- **`Inspect.arg` never parenthesizes a value.** JSON's compact text has a
  space only inside a string, and `arg` skips strings, so `Just [1,"x y"]` is
  bare, as R5 wants a record or an array to be.

### O13.4 · Corpus

- **`accept/json-instances` is new**, 84 rows: `==` at every constructor, at
  arrays and objects that differ in length, in an element, in a key and in
  order; a parsed value against the one `Encode` builds, with D213's duplicates
  and `Encode.dict`; values inside `Maybe`, `Array`, a record and `Result`; and
  `Json.Decode.Error` at each of its constructors. Then `inspect` at each
  scalar, the non-finite numbers, escapes, a value inside other types, and every
  `Error` constructor. It requires the `inspect` feature, so `stock-gren` skips
  it. It is `expected.txt` on the four fork targets and under `--optimize`.
- **`accept/json-deep`** gained three rows: a value built 100,000 levels deep
  against itself parsed back (equal), against one differing at the bottom, and
  against one a level shallower. Its divergence on `geng-hs-nopasses` and
  `geng-hs-spec` already covers them.
- **`accept/inspect-core-types`** gained its `Json.Decode.Error` row, which its
  docstring had said was deliberately absent.

**No other program's link moved.** The instances are linked only where a
program uses them, so of the 88 link reports only the three cases above change,
and a program that writes `hello` is the size §O12.7 measured. `deps.sha256`
moves for `Json.Value`, `Json.Decode`, and `node`'s `Sqlite`, which imports
`Json.Decode` and whose interface records the instances it sees. All eight
gates pass.

### O13.5 · Next

Step 4, JSONTestSuite as a corpus case.

---

## O14 · Step 4: JSONTestSuite in the corpus

Built 2026-09-15.

### O14.1 · What was built

- **`scripts/json-test-suite.py`** fetches JSONTestSuite into
  `vendor/JSONTestSuite` at `1ef36fa`, refuses any other commit, and writes
  `test_parsing` as `src/Suite.gren`, the same module into each of the two
  cases below. The module's header names every file left out and carries the
  suite's MIT licence. `bench/json/suite/gen.py` was the model, and stays as
  §O5's bench.
- **`accept/json-test-suite`**, 294 rows. Three count the verdicts against
  what each prefix asks for. Each of the other 291 is one file: `refuses`, or
  `accepts`, the value re-encoded with `encode 0`, and whether that text parses
  back to an equal value, which is step 3's `Eq`.
- **`accept/json-test-suite-messages`**, 182 rows: the whole message for each
  of the 175 files the parser refuses, which pins D217 across the grammar
  rather than at §O12.3's seven inputs, and seven rows of characters the suite
  does not have (§O14.3).

**291 files are in and 27 are out**, where §O5 held 290. The literal U+FFFF
file is in, since the fork writes a `\u{FFFF}` escape correctly and only stock
does not (`compiler#384`). The 25 files that are not UTF-8 are out, as no
`String` holds them. The two nested 100,000 deep are out too, though the
parser now refuses both correctly. On the two harness targets without
`Core.Pass.TailCall` they crash, and a crash would lose all 291 rows there.
`accept/json-deep` already diverges on those targets for that reason, so it
holds both files instead, byte for byte: `n_structure_100000_opening_arrays`
was already its unclosed row, and `n_structure_open_array_object` is a new one.

### O14.2 · What it found

- **Every verdict is what its prefix asks for.** All 95 `y_` files are
  accepted, all 174 `n_` refused, and 21 of 22 `i_` accepted. The one `i_` file
  refused is `i_structure_UTF-8_BOM_empty_object`, as §O2 records.
- **111 of the 116 accepted values parse back equal.** The other five are the
  `i_number` files whose number overflows to an infinity (`1.5e999` and its
  kin): D214 reads the infinity and `encode` writes it as `null`, so the text
  parses back as `[null]`. That is D214 as decided and is recorded as it is.
  The two underflows read as `0` and round-trip.
- **The duplicate-key files agree with stock now.** §O5 found the prototype
  keeping both members. The port applies D213, which is `JSON.parse`'s rule, so
  `y_object_duplicated_key` is `{"a":"c"}` on both.
- **Stock diverges on 11 rows of the verdict case, and every verdict agrees.**
  The ten lone-surrogate `i_` files are U+FFFD on the fork (D209), and the
  U+FFFF file is `compiler#384`. On the messages case stock diverges on every
  row (D217) and refuses exactly the same files.

### O14.3 · A message showed an invisible character

`n_structure_U+2060_word_joined` said `Expected a JSON value, but found '⁠'`,
with a word joiner between the quotes, which is nothing a reader can see.
§O12.3 says a control, format or line-separating character is named as
`U+XXXX`, but the parser named only C0, DEL, U+0080 to U+00A0, U+2028, U+2029
and U+FEFF. U+FEFF was the one format character it had.

**Fixed in `Json.Value.describeChar`.** A character is named by number when
its general category in Unicode 17.0.0 (U3) is `Cc`, `Cf`, `Zs`, `Zl` or `Zp`,
other than U+0020. That is 253 codepoints in 25 ranges, taken from
`vendor/unicode/17.0.0/UnicodeData.txt` and written as comparisons, since
linking `Unicode`'s tables into every parse would cost what `String.toLower`
did in §O12.7. The rule adds the spaces that look like U+0020 (U+2003,
U+3000) to what §O12.3 listed, because between quotes they mislead in the same
way. Both U+2060 rows moved, and the messages case gained seven rows:
U+200B, U+00AD, U+2003, U+3000, U+E0001 and U+200F, which are each named, and
`é`, which is quoted. No row of `json-kernel-edges` moved. The six existing programs
that parse JSON link one more binding, `invisible`, and nothing else moved.

### O14.4 · Next

Step 5, `bench/json` re-run against the built `Json`.

---

## O15 · Step 5: `bench/json` against `Json` as built

Measured 2026-09-15, node 22.23.2.

### O15.1 · How

`bench/json/built/` is §O4's `Bench.gren` with the prototype taken out and a
row for `==` put in, built against `vendor/gren-lang/core` itself rather than a
copy. `built/run.sh` runs four programs one after another, five times over:
`bench/json/opt`, which is §O4's program built against `core` at `997af27` and
so holds the `Json.js` rows and the prototype's, then the built `Json` under
`--optimize`, the same in a development build, and `intrinsic.js`. It prints
each row's median. No gate or other benchmark ran beside it.

Every row printed the same check value on every run, and each built row's
check matches its `Json.js` row's, so the two did the same work. The text input
is 728,895 codepoints and 748,895 UTF-16 units, which is why `intrinsic.js`'s
text encode prints the second.

### O15.2 · The table

Medians of five runs, milliseconds for 20 rounds, `--optimize`. §O4's table had
the prototype where "built" is; its column from these runs is kept on the right
for comparison.

| input | row | `Json.js` | **built** | ratio | `JSON.parse` + tree | prototype |
|---|---|---|---|---|---|---|
| **records** | parse | 143 | **639** | 4.5 | 346 | 765 |
| | decode | 298 | **902** | 3.0 | | 939 |
| | encode | 169 | **2,969** | 18 | 192 | 2,569 |
| | `==` | | **239** | | | |
| **numbers** | parse | 173 | **669** | 3.9 | 323 | 923 |
| | decode | 410 | **756** | 1.8 | | 997 |
| | encode | 326 | **12,470** | 38 | 349 | 11,305 |
| | `==` | | **113** | | | |
| **text** | parse | 18 | **109** | 6.1 | 29 | 165 |
| | decode | 28 | **125** | 4.5 | | 187 |
| | encode | 59 | **186** | 3.2 | 47 | 218 |
| | `==` | | **14** | | | |
| `String.fromFloat` of the 200,000 floats, alone | | 12,618 | **13,038** | | | |

The `JSON.parse` + tree encode column is the tree walked back into objects and
given to `JSON.stringify`. `String.fromFloat` is the same function in both
programs, so its two numbers are the noise between them, 3%.

**The development build is within 5% of `--optimize` on every row**, faster on
some. §O4 said 25% for the prototype.

### O15.3 · What it says

- **Parsing is 3.9 to 6.1 times `JSON.parse`**, and 1.8 to 3.8 times
  `JSON.parse` + tree, which is what step 7's fast path would pay. §O12.6's
  tuned build said 3.8 to 6.1 from single runs, and these medians agree. Against
  the prototype, the built parser is 1.2 to 1.5 times faster.
- **Decoding past the parse costs 263, 87 and 16 ms** on records, numbers and
  text, against `Json.js`'s 155, 237 and 10. On the numbers the built decoders
  are cheaper than the kernel's interpreter. On the records, whose decoder is
  `map5` of five `field`s, they cost 1.7 times as much, and on the text 1.6
  times, though 6 ms of that row is within its noise.
- **Encoding is still `String.fromFloat`'s.** The numbers input's encode is
  12,470 ms and `fromFloat` of the same floats alone is 13,038, which is 3.3 µs
  a float. The records hold 20,000 fractional floats among their 40,000 numbers
  (an integral one below 2^31 skips Ryu), which by that rate is about 1.3 s of
  their 2,969 ms. That is arithmetic, not a profile. The text input has no
  number and encodes at 3.2 times `JSON.stringify`, as §O12.6 found. D219's
  item is where the float cost goes.
- **`==` costs about a third of a parse** on the records, a sixth on the
  numbers and an eighth on the text. The two values compared are equal and are
  different objects, so every comparison walks both trees to the end.

### O15.4 · Next

Step 6, the gates, which every step so far has run at its own checkpoint, and
then step 7, JavaScript's fast path, as its own short design.

---

## O16 · Step 7: JavaScript's fast path, designed

Written 2026-09-15. §O16.5's six leanings were accepted the same day as
D222–D227 (§O17).

D215 put the Geng parser in charge of what `decodeString` answers on every
backend, and gave JavaScript a fast path that must give the same answer on every
input, falling back to the Geng parser where it cannot. §O7.4 left two things
open, how a `core` function gets a JavaScript body and how much tuning the Geng
parser closes first. §O12.6 and §O15 answered the second: parsing is 1.8 to 3.8
times `JSON.parse` + tree. This section is the first, with a prototype.

### O16.1 · The prototype

`bench/json/fast/` is an application, not `core`, because only `core` can build
a `Json.Value`. It declares its own copy of the tree, `V`, with the same six
constructors and `Obj`'s `Array` of records, and two `@externPure`s in
`src/Ext/FastJson.js`:

- **The walk.** `JSON.parse`, then a recursive walk that hands each value to
  the Geng builder for its constructor, six functions passed in as D192 has it,
  and returns `found tree` or `notFound`. An object's keys and values reach the
  Geng side as two arrays, which the builder zips into records.
- **Where it gives up**, leaving the answer to the Geng parser:
  - **`JSON.parse` fails.** The message has to be the Geng parser's (D217).
  - **An object's first key is an array index.** JavaScript orders an object's
    own keys with every array index first, ascending, and then the rest in
    creation order, so only the first key needs looking at: if it is not an
    index, none is. An index is a canonical decimal below 2^32 − 1.
  - **The walk runs out of stack.** It gives up somewhere between 1,000 and
    10,000 levels, where `JSON.parse` itself read 100,000.
- **What it does not give up on**, because `JSON.parse` already answers as §O7
  does: a duplicate key keeps its last value at its first position (D213); a
  number is the correctly rounded double, with `-0` and the overflows (D214);
  `__proto__` is an own member. A lone surrogate, in a key or a value, is made
  well formed with `toWellFormed` (D209).
- **The same walk is declared twice.** `checked` declares the builders'
  parameters at their own types, `Bool`, `Float`, `String` and `Array v`, so the
  generated wrapper checks each call as F3 says, a `String` for well-formedness
  and an `Array` copied element by element. `loose` declares them at type
  variables, which cross unchecked (D200).

### O16.2 · Does it give the Geng parser's answer?

`Fast.gren` runs every JSONTestSuite file in `accept/json-test-suite` and 22
inputs of its own through both paths, and compares the fast path's tree, turned
into a `Json.Encode.Value`, with `decodeString`'s by step 3's `==`.

- **No input gave a different value, and none that the Geng parser refuses was
  accepted.** 307 of the 313 agreed or were refused alike, `checked` and
  `loose` both. The other six gave up and were the Geng parser's: four with an
  index key (first, later, nested, and `4294967294`), and 10,000 and 100,000
  levels deep. `4294967295`, `01` and `-1` are not indices and did not give up.
- **The first run had a bug the suite found.** `y_object_empty_key`, `{"":0}`,
  gave up, because the index check read the empty key as `0`. A give-up is
  safe, so the answer was still right, but it was a fallback for nothing. The
  check now refuses an empty key first.

### O16.3 · What it costs

Medians of five runs of `bench/json/fast/run.sh`, milliseconds for 20 rounds,
`--optimize`, node 22.23.2. All five rows of an input are in one program, so
they are comparable with each other. They are not comparable with §O15's table:
**the same Geng parser takes 830 ms on the records in this program and 639 in
§O15's**, and on the numbers its runs split between about 680 and 940.

| input | Geng parser | `checked` | `loose` | `loose`, no index check | `JSON.parse` alone | `JSON.parse` + tree (§O15) |
|---|---|---|---|---|---|---|
| records | 830 | 475 | **393** | 390 | 147 | 346 |
| numbers | 931 | 365 | **337** | 331 | 176 | 323 |
| text | 118 | 47 | **44** | 42 | 18 | 29 |

- **The fast path parses 2.1 to 2.8 times faster than the Geng parser in the
  same program**, and against §O15's faster Geng numbers, 1.6 to 2.5 times.
- **Handing values to Geng builders costs little.** `loose` is within 14% of
  `intrinsic.js`'s walk on the records and numbers, which built the tree's
  objects directly and which D192 forbids. The text row is 44 against 29.
- **The index check costs nothing measurable**, since it reads one key an
  object.
- **The wrapper's checks cost 21% on the records** and 8% and 7% on the others.
  The records hold the most arrays and strings per value.
- **A refusal pays both.** `JSON.parse` fails, and then the Geng parser runs for
  its message. Where `JSON.parse` stops is where the text is wrong, so the
  wasted work is up to that point. Not measured.

### O16.4 · The mechanism

`core` cannot use the prototype as it stands. `@extern(js, …)` alone gives a
module a `js`-only target (F1's gating), and `core` has to build on every
backend. What is missing is a declaration that is an extern on JavaScript and
Geng everywhere else. Three shapes:

1. **An extern with a Geng body.** F1's attribute on a declaration that also
   has a definition. A backend with a row for the language calls the
   implementation. Every other backend compiles the body, and the declaration
   counts as `any` in the gating table. For `Json` the extern is the walk, and
   its body is the answer "not taken":

   ```gren
   @externPure(js, "Json", "parseWith")
   parseWith : v -> (Bool -> v) -> … -> (v -> r) -> r -> String -> r
   parseWith null bool number string array object found notFound text =
       notFound
   ```

   `Json.Value.parse` asks `parseWith` first and runs the Geng parser on
   `Nothing`. On a backend with no row, and in a build told to ignore rows that
   have a body, the fast path is never taken and the program is what it is today.
2. **A JavaScript backend table keyed on a global's name**, the backend
   substituting a helper for `Json.Value.parse`. Nothing in the source says so,
   which is the kernel splicer's shape, and F7 is deleting that.
3. **A primitive.** C13 makes a primitive every backend's obligation, and this
   one builds a structured value, which `m1b-str-prim.md` §Z10 found a
   primitive cannot.

### O16.5 · The questions

1. **The mechanism is an extern with a Geng body** (§O16.4 shape 1). *Leaning:
   yes.* It keeps the fast path in a named file beside `core`'s other externs,
   it is general enough for an Erlang or C fast path later, and the body is the
   same Geng code every other backend runs. It is a language change: F1 gains a
   row, the front half accepts a definition under an attribute (today one is a
   signature alone), Core's extern entry refers to a definition, and gating counts
   such a declaration as `any`.
2. **The builders cross at type variables** (`loose`). *Leaning: yes.*
   D200 already lets a type variable cross
   unchecked. The walk makes each string well formed itself, and it is `core`'s
   own file, held to the Geng parser by the corpus. The checks cost 7 to 21%.
3. **What the fast path gives up on is §O16.1's three**: a failure, a first key
   that is an array index, and a walk out of stack. *Leaning: yes, with the
   recursive walk kept.* An iterative walk would take the depth to
   `JSON.parse`'s own limit, and a document past 1,000 levels is rare enough
   that paying `JSON.parse` twice for it is fine. `accept/json-deep` holds
   that case either way.
4. **Both paths run in the gate as a new target.** A build option, which the
   harness sets for a target `geng-hs-bodies`, has the JavaScript backend compile
   the body of every extern that has one. *Leaning: yes, running the whole
   corpus*, so that every `json-*` case and both JSONTestSuite cases go through
   the Geng parser on JavaScript as well as through the fast path, and a later
   extern with a body is covered with no new work. The alternatives are to fold
   it into `geng-hs-nopasses`, which already means "without" (D169) but would
   then mean two things, or to run only the `json-*` cases. From the run gate's
   five targets in about 676 s, a sixth would add about two minutes. That is an
   estimate, not a measurement.
5. **A differential run beyond the corpus.** *Leaning: yes, in
   `bench/json/fast`,* extended to generated documents (random nesting, keys that
   are and are not indices, duplicates, escapes, lone surrogates, numbers at
   D214's edges), run by hand whenever `Ext/Json.js` changes. It is not a gate,
   since a random input that fails has to become a corpus row anyway.
6. **Where the fast path applies: `decodeString`, and nothing else.** *Leaning:
   yes.* `decodeValue` takes a tree already built, and `Platform.js` walks host
   values without parsing (D220). The encoder is `String.fromFloat`'s cost
   (D219), which a fast path for `encode` would not reach.

### O16.6 · The steps, once §O16.5 is settled

1. **The language change**: `ffi.md` F1 amended; the front half, Core's extern
   entry and gating; a corpus case with an extern that has a body, run with and
   without the build option; and `wire.py` and `core-golden.py` following.
2. **`geng-hs-bodies`** in `harness/run.py`, and the gates.
3. **`core`'s `src/Ext/Json.js`** and `Json.Value.parse` asking it first. Every
   `json-*` case must be `expected.txt` on both `geng-hs` and `geng-hs-bodies`.
4. **`bench/json/built` re-run**, with the fast path in the built column.
5. **§O16.5.5's generated documents.**

---

## O17 · The decisions, taken 2026-09-15

§O16.5's six leanings were accepted by Gilbert as written.

- **D222** — §O16.5.1. An `@extern` or `@externPure` declaration may have a
  Geng body. A backend with a row for its language calls the implementation, and
  every other backend compiles the body. Such a declaration serves every target
  in F1's gating table. `ffi.md` F1 is amended.
- **D223** — §O16.5.2. `Json`'s fast path declares its builders' parameters at
  type variables, which cross unchecked (D200), and its implementation makes
  every string well formed itself.
- **D224** — §O16.5.3. The fast path gives up, leaving the answer to the Geng
  parser, on exactly three things: `JSON.parse` failing, an object whose first
  key is an array index, and its walk running out of stack. The walk stays
  recursive. *Amended by D228 (§O22.2): a fourth give-up, an object two of
  whose keys are the same once made well formed.*
- **D225** — §O16.5.4. A build setting has the JavaScript backend compile the
  body of every extern that has one, and the harness runs the whole corpus with
  it as a target of its own, `geng-hs-bodies`.
- **D226** — §O16.5.5. `bench/json/fast` grows a differential run over generated
  documents, run by hand whenever `Json`'s implementation file changes. It is
  not a gate.
- **D227** — §O16.5.6. The fast path is `decodeString`'s and nothing else's. *Amended on the BEAM by Dgmk4 (`m2-beam-toptier.md` §TT50): `encode` has
  an `erlang` row there; and Dgmk3 gives the BEAM a fast path for
  `decodeString` like JavaScript's.*

---

## O18 · §O16.6 step 1: an extern with a Geng body

Built 2026-09-15.

### O18.1 · What was built

| where | what |
|---|---|
| `AST.Source` | `Extern [ExternImpl] (Maybe Expr)`: the rows, and the body when there is one; the body's arguments are the `Value`'s own |
| `Parse.Declaration` | after an extern's type, a definition of the same name on a fresh line is read as the body. The name is read under `lookAhead`, so a following declaration with another name is left whole |
| `Canonicalize.Module` | an extern with a body is held to every rule a bodiless one is, and is then an ordinary typed definition of its body; `Can.Module._externBodies` records its rows by name |
| `Core.AST` | `Extern._externHasBody`. The body is the module binding of the same name |
| `Core.Lower.Module` | an extern entry beside the binding, its type the declaration's |
| `Core.Wire`, `v5.proto` | `Extern.has_body = 4`, a pure addition, so still version 5. A fourth rule both readers enforce: `has_body` is set exactly when a binding has the extern's name |
| `Core.Pretty` | a last line `body` under the rows |
| `Core.Program.chooseExterns` | before linking, each extern with a body keeps one of its two definitions: the implementation when the backend's language has a row and `GENG_EXTERN_BODIES` is not `1`, the binding otherwise. `Generate` calls it for a build, `--optimize`, the REPL, the link dump and the C spike |
| `compiler-common` | `Extern.definition`, read by `Parse.Declaration.externDefinitionParser` with the name backtrackable, over `Expression.defArgsAndBodyParser` |
| `gren-format-lib` | an extern with a body is `StExternSignature`: laid out as `StPrim`, and followed by its equation with no blank line, as a signature is. `Compare` and the JSON dump carry the definition |
| `geng/core-wire` | `Geng.Core.V5` regenerated, and the rules `BodyWithoutBinding` and `BindingWithoutBody` |

**Nothing downstream of the link had to change.** After `chooseExterns` a name
is an extern or a binding and never both, which is what the linker, the passes
and the JavaScript backend already expected. Core passes see the body as the
ordinary binding it is.

### O18.2 · What holds it

- **`accept/ffi-extern-body`** is new. `double`, `twice` and `later` have a
  `js` row and a body that agree. `triple` has only an `erlang` row and `sumTo`
  only a `c` row, so JavaScript compiles both bodies, and `sumTo`'s recurses and
  calls `triple`'s. `path` answers `js` from its implementation and `geng` from
  its body. The case is `expected.txt` on all four fork targets, in both builds.
  With `GENG_EXTERN_BODIES=1` it differs in exactly the `path` row, in both
  builds, which is the setting working. `stock-gren` skips it (`extern`).
- **The parsers agree on the shapes that matter.** By hand: a blank line
  between the annotation and the body, a bodiless extern followed by an
  unrelated annotated declaration, and a two-row `@extern` with a comment in the
  body all compile, and `geng fmt` lays each out with the body directly under
  its annotation and a bodiless extern kept apart from what follows. `--check`
  agrees on the result.
- **`wire.py`** has a third valid file, `valid-extern-body`, and two malformed
  ones, `extern-body-without-binding` and `extern-binding-without-body`, which
  the Haskell reader and `Geng.Core.Wire` both refuse. The Python reader cannot
  know the rule, so they are `HASKELL_ONLY`, as the other extern files are.
- **`tests/Core/WireSpec.hs`** round-trips an extern with a body beside its
  binding and refuses both mismatches.

**The gates.** All eight pass, in 886 s. `run.py` has 660 case-runs: 558 pass,
29 diverge as recorded, 73 skip. The only golden that moved is the new case's
own, and `wire.py`'s reports count one more module. `cabal test` has 381
examples and no failures; the gates do not run it, so it was run by hand.

### O18.3 · Next

§O16.6 step 2: `geng-hs-bodies` in `harness/run.py`, which records
`accept/ffi-extern-body`'s `path` row as its one divergence.

---

## O19 · §O16.6 step 2: the `geng-hs-bodies` target

Built 2026-09-15.

`harness/run.py` has a sixth target, **`geng-hs-bodies`**: `geng-hs` with
`GENG_EXTERN_BODIES=1`, so every extern with a Geng body is compiled as its body
(D225). Everything else is `geng-hs`'s, all three passes and no wire round trip,
so a case that differs only here is an implementation and its body disagreeing.

- **The whole corpus runs on it**, 132 cases, in a development build and under
  `--optimize`. Every case passes but `accept/ffi-extern-body`, whose `path` row
  answers `geng`. That is recorded as its divergence, with `resolved-by: never`,
  since the row is there to show the setting is on.
- **`accept/json-deep` passes here**, where it diverges on `geng-hs-nopasses`
  and `geng-hs-spec`, because the tail-call pass runs.
- **`harness/repl.py`** runs every target too, and its five sessions name the
  fork's targets in their divergence headers. Each gained `geng-hs-bodies`, and
  the target's transcripts match what the other fork targets record.
- `harness/README.md`'s target table has the row.

**What it costs, measured.** §O16.5.4 estimated two minutes more. The `run`
gate went from 711 s to 778 s, 67 s more, with 792 case-runs where it had 660
(689 pass, 30 diverge as recorded, 73 skip), and `repl` from 370 s to 376 s.
The gates run side by side, so the whole run went from 886 s to 875 s, which is
within its noise. All eight pass.

Until step 3 no `core` extern has a body, so the only program this target
compiles differently is `accept/ffi-extern-body`.

### O19.1 · Next

§O16.6 step 3: `core`'s `src/Ext/Json.js`, and `Json.Value.parse` asking it
first.

---

## O20 · §O16.6 step 3: `core`'s fast path

Built 2026-09-15.

- **`src/Ext/Json.js`** in `core` is the prototype's walk, as D223 and D224
  settle it: builders at type variables, every string made well formed with
  `toWellFormed`, and `notFound` on a failure, a first key that is an array
  index, or a walk out of stack. The index check also refuses an empty key
  first, which is the prototype's bug (§O16.2) fixed where it lands.
- **`Json.Value.parseWith`** is its declaration, an `@externPure` with the Geng
  body `notFound` (D222). **`Json.Value.parse`** asks it, with `Json.Value`'s
  own constructors as the builders and a zip of keys and values into `Obj`'s
  records, and runs the Geng parser, now `parseGeng`, on `Nothing`. Its only
  caller is `decodeString` (D227).

**What holds it.** Every `json-*` case is `expected.txt` on `geng-hs`, where
the fast path is taken, and on `geng-hs-bodies`, where it is not: 226 rows of
kernel edges, 84 of instances, 294 verdicts and 182 messages over JSONTestSuite,
and 100,000 levels of nesting. The generated program for a `json-*` case holds
`JSON.parse(text)` on `geng-hs` and does not on `geng-hs-bodies`, so the two
targets ran the two paths. All eight gates pass.

**What moved.** The eight corpus programs that call `decodeString` link one more
extern, `Json.Value.parseWith`, and two more bindings, `parseGeng` and
`object`. `deps.sha256` moves for `Json.Value`. No other program's link moved,
so a program that never parses text carries none of it.

### O20.1 · Next

§O16.6 step 4: `bench/json/built` re-run with the fast path in the built column.

---

## O21 · §O16.6 step 4: `bench/json/built` with the fast path

Measured 2026-09-15, node 22.23.2, against `core` at `95886b9`.

### O21.1 · How

§O15.1's run, with one more program. `built/opt` and `built/dev` were rebuilt,
and so hold the fast path. **`built/bodies`** is the same `Bench.gren` under
`--optimize` with `GENG_EXTERN_BODIES=1`, so its `decodeString` is the Geng
parser alone. Its generated file has no `JSON.parse`, and `built/opt` has it.
`run.sh` runs `../opt` (`Json.js`), `opt`, `dev`, `bodies` and `intrinsic.js`
one after another, five times over. No gate or other benchmark ran beside it.

Every row printed the same check value on every run, and the check values agree
across all five programs, but for `intrinsic.js`'s text encode, which counts
UTF-16 units (§O15.1).

### O21.2 · The table

Medians of five runs, milliseconds for 20 rounds, `--optimize` but for the
`dev` column. The decode rows are `decodeString` of a decoder over the text, so
they include a parse.

| input | row | `Json.js` | **fast path** | ratio | Geng parser (`bodies`) | `dev` | `JSON.parse` + tree | §O15 built |
|---|---|---|---|---|---|---|---|---|
| **records** | parse | 148 | **397** | 2.7 | 670 | 398 | 371 | 639 |
| | decode | 316 | **616** | 1.9 | 956 | 657 | | 902 |
| | encode | 174 | **3,026** | | 3,146 | 3,038 | 195 | 2,969 |
| | `==` | | **117** | | 255 | 130 | | 239 |
| **numbers** | parse | 179 | **340** | 1.9 | 703 | 328 | 329 | 669 |
| | decode | 425 | **463** | 1.1 | 790 | 454 | | 756 |
| | encode | 305 | **12,725** | | 12,944 | 12,834 | 367 | 12,470 |
| | `==` | | **109** | | 126 | 112 | | 113 |
| **text** | parse | 19 | **40** | 2.1 | 115 | 40 | 29 | 109 |
| | decode | 29 | **59** | 2.0 | 125 | 55 | | 125 |
| | encode | 62 | **184** | | 187 | 181 | 45 | 186 |
| | `==` | | **14** | | 17 | 13 | | 14 |

`JSON.parse` alone took 156, 183 and 20 ms. `String.fromFloat` of the 200,000
floats alone took 13,141 ms in `../opt`, 13,548 in `opt` and 13,458 in `bodies`,
the same function in three programs, so about 3% is their noise.

### O21.3 · What it says

- **Parsing is 1.9 to 2.7 times `Json.js`**, where §O15 had 3.9 to 6.1. It is
  within 3% of `JSON.parse` + tree on the numbers and 7% on the records, and 1.4
  times it on the text (40 against 29 ms). **The fast path is 1.7 to 2.9 times
  the Geng parser in the same source**, which is §O16.3's 2.1 to 2.8 from the
  prototype, and its own times, 397, 340 and 40, are the prototype's `loose`
  column's 393, 337 and 44.
- **The Geng parser, in `bodies`, is where §O15 left it**: 670, 703 and 115
  against 639, 669 and 109, within 6%. Every backend but JavaScript, and a
  refusal on JavaScript, still pays that.
- **Decoding costs 1.1 to 2.0 times `Json.js`**, parse included, where §O15 had
  1.8 to 4.5. The numbers row, 463 against 425, is the nearest `decodeString`
  has come to the kernel.
- **`==` on a tree the fast path built takes 117 ms on the records, and 255 on
  one the Geng parser built**, every run: 115 to 129 against 238 to 267. The
  numbers are 109 against 126 and the text 14 against 17. `==` is the same
  code in both programs and the two trees are equal, so what differs is how the
  objects were made. **This is measured, not explained**; no profile was taken.
  The decode rows past their parse, by subtraction, do not show the same thing
  (219 against 286 on the records, 123 against 87 on the numbers).
- **Encoding did not move**, as D227 says it should not: the three columns are
  within 4% on every input.
- **The development build is within 7% of `--optimize`** on the parse and
  decode rows, and 11% on the records' `==` (130 against 117).

### O21.4 · Next

§O16.6 step 5: the differential over generated documents in `bench/json/fast`
(D226), after which §O8 is complete.

---

## O22 · §O16.6 step 5: the differential over generated documents

Built and run 2026-09-15, node 22.23.2.

### O22.1 · What was built

D226's run, in `bench/json/fast`:

- **`src/Differential.gren`** reads documents from stdin, separated by U+0000,
  and writes one line for each: `decodeString D.value`'s answer, spelled out. A
  float's sign and infinity are named, which `encode` would write as `null`;
  every object member is written in order, duplicates included; and the line is
  ASCII, every other codepoint a decimal number, because stdout's UTF-8 would
  turn a lone surrogate left in a string into the U+FFFD the Geng parser gives
  (§O22.3 found that). Below 200 levels a value is written by `encode`, so a
  `-0` or an infinity that deep is not told apart.
- It is built twice: **`diff-fast`** as it is, and **`diff-geng`** under
  `GENG_EXTERN_BODIES=1`, which never takes the fast path (D225). `diff-fast`'s
  generated file holds `JSON.parse` and `diff-geng`'s does not.
- **`differential.js SEED COUNT`** generates the documents from a seeded
  generator, runs both programs over them, and compares the two outputs line by
  line, printing the first documents that differ. It also loads `core`'s own
  `src/Ext/Json.js` and asks it, for each document, whether the fast path took
  it, so an agreeing run can be seen to have gone down both paths.

Seven kinds of document, by weight:

| kind | weight | what |
|---|---|---|
| values | 35 | random nesting up to 5 levels, with whitespace between tokens |
| keys | 15 | objects whose keys come from a pool: index keys and near misses (`0`, `4294967294`, `4294967295`, `01`, `-1`), names on `Object.prototype`, one key by two spellings (`a`, `a`), lone surrogate escapes, pairs and reversed pairs, and U+FFFD raw and escaped, so that keys repeat |
| numbers | 10 | D214's edges (`-0`, the largest double and just past it, `1e400`, the smallest subnormal and the halfway points, 2^53 + 1) and random spellings with fractions and exponents |
| strings | 10 | every escape, `\u` of any unit, lone halves, pairs and reversed pairs, and raw codepoints across the planes, U+2028, U+FEFF and U+FFFF among them |
| bad space | 5 | a valid document with one of `\f`, `\v`, U+00A0, U+FEFF, U+2028 or U+0085 inserted anywhere |
| mutated | 23 | one of the first four with one to three edits: an insertion from a pool of JSON's and JavaScript's tokens, a deletion, a truncation, or a copied span |
| deep | 2 | 500, about 1,000, 1,500, 2,000, 5,000, 10,000 or 50,000 levels of arrays and objects, sometimes with an index key, a collision (§O22.2) or an error at the bottom |

### O22.2 · What it found

**The fast path answered differently on an object with two keys that are the
same once made well formed.** `{"\ud800":1,"\udc00":2}` gave two members, both
keyed U+FFFD, where the Geng parser gives one, `U+FFFD: 2`. D209 makes each lone
half U+FFFD and D213 then keeps the last value at the first position. The walk
made each key well formed, but after `JSON.parse` had already told the two
apart. A hand test of five documents, written while building the printer,
showed it first; the generator's first run, 2,000 documents, found six on its
own, five `keys` documents and one `mutated`.

The walk cannot answer as the Geng parser does from `JSON.parse`'s object.
`{"\ud800":1,"\udc00":2,"\ud800":3}` should give `U+FFFD: 3`, and
`JSON.parse` hands back `\ud800: 3` and `\udc00: 2` in first-seen order, which
has lost whether `\udc00`'s one value came before or after `\ud800`'s last. So
it gives up:

- **D228** — The fast path gives up on a fourth thing besides D224's three: an
  object two of whose keys are the same once made well formed. It checks only an
  object in which some key was not well formed, with a `Set` of the keys it
  built. Keys that differ once made well formed differed as `JSON.parse` read
  them, so no other object can have lost a duplicate. D224 is amended. *Accepted
  by Gilbert 2026-09-15.*

`accept/json-kernel-edges` has four rows for it beside `keyValuePairs int
duplicate`: two halves that become one, the same with the first repeated last,
a half and an escaped U+FFFD with a key between them, and a half and a pair that
stay two. With the `Set` check taken out, `geng-hs` fails on the first three
and `geng-hs-bodies` passes. `stock-gren` keeps the halves (D209), recorded in
the case's divergence.

### O22.3 · Whether it would find a mistake

With the fix in, `core`'s `src/Ext/Json.js` was broken one way at a time, both
programs rebuilt, and seed 1's 20,000 documents run:

| mistake | documents that differ |
|---|---|
| no index check | 962 |
| string values not made well formed | 3,120 |
| keys not made well formed | 1,513 |
| no collision check (D228) | 85 |
| an index is below 2^32 instead of 2^32 − 1 | 0 |

The last is not a miss: it makes `4294967295` look like an index, and a give-up
hands the text to the Geng parser, whose answer is the right one. **String
values not made well formed agreed on every document until the printer wrote
codepoints by number**; before, stdout's UTF-8 did the replacement for it.

### O22.4 · The run

Seeds 1 to 10, 20,000 documents each, after the fix: **every document agrees.**
181 million UTF-16 units, both programs over each seed in 8.5 to 11 seconds.

| kind | documents | fast path took | `JSON.parse` refused | gave back |
|---|---|---|---|---|
| values | 70,267 | 63,129 | 0 | 7,138 |
| keys | 29,929 | 19,863 | 0 | 10,066 |
| numbers | 19,868 | 19,868 | 0 | 0 |
| strings | 19,664 | 19,664 | 0 | 0 |
| bad space | 10,126 | 1,175 | 8,815 | 136 |
| mutated | 46,051 | 7,303 | 38,162 | 586 |
| deep | 4,095 | 524 | 196 | 3,375 |
| **all** | **200,000** | **131,526** | **47,173** | **21,301** |

"Gave back" is `JSON.parse` accepting and the walk giving up, on an index key, a
collision, or its stack. A `bad space` document the fast path took is one whose
character landed inside a string.

It is run by hand whenever `src/Ext/Json.js` changes (`bench/json/README.md`).

**The gates.** All eight pass, in 910 s. `run.py` has 792 case-runs: 689 pass,
30 diverge as recorded, 73 skip. The only golden that moved is
`json-kernel-edges`'s own, for its four rows, and `wire.py`'s reports count its
larger module.

### O22.5 · Next

§O8 is complete: `Json` is Geng source on every backend, `Json.js` is deleted,
and JavaScript's `decodeString` takes a fast path held to the Geng parser by the
corpus on two targets and by this run. §H8 step 7 goes on with the next
primitive groups in D195's order, `bytes_` and `bt_`, each with its own short
design (`m1b-extern.md`).
