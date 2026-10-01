# `geng protobuf`, and a Geng protobuf runtime

Status: **survey §Q1–§Q9, written 2026-09-13; §Q7 decided the same day as
D175–D179 (§Q10).** Steps 1–3 of §Q8 are §Q11–§Q13, all done: `core`'s `Bytes`
defects, K5's table completed as D180–D182, and the runtime library
`geng/protobuf` as D183–D184. §Q14 holds the runtime to a third corpus case,
which found a fourth `Bytes` defect and a nesting cliff. §Q15 reproduces and
fixes the two sites §Q11's audit registered. §Q16 is D187, done: a failed
decode says where and why, and `canonical` names the rule. §Q17 is step 4,
done: `geng protobuf` reads proto3 files, and D188 refuses `packed = false` and
`allow_alias`. §Q18 is step 5, done: the generator, whose `v5.proto` module
round-trips every corpus module (D189, D190). §Q19 is step 6, done: Core's
reader in Geng, `geng/core-wire` (D191).
§Q1–§Q9
record what was measured and what is proposed, and they stay as written once
work goes in below them. The questions that block the work are §Q7, and the
steps are §Q8.

This is the **second item of the M1b close-out** (`open-items.md`, "M1b
close-out — before M2"). M2 moves the Core → Core passes into a Geng program
that consumes **and produces** serialized Core (`core.md` C4's milestone table),
and the BEAM backend reads it. So by M2 Geng needs a Core decoder, and a Core
encoder whose bytes match the Haskell encoder's exactly (C10). K5 says both come
from `geng protobuf`.

Governing decisions: **K5** (`packaging.md`: one Geng module per `.proto` file,
the mangling, a compiler subcommand rather than a plugin), **D52** (K5 as a
decision), **C10** (`core.md`: Core's wire format is a versioned `.proto` with a
canonical encoding profile, and two frontends produce byte-identical Core),
**D88** (`m1a-wire.md` §B4: the codecs are hand-written against the schema,
because the profile makes an unknown field a hard error and proto3 requires
preserving one), **D89** (§B7: the reader enforces the whole profile), **D2**
(`int32`, `int64`, `uint32`, `uint64` are `Int`, `Int64`, `UInt32`, `UInt64`),
**D48** and **D49** (re-exports, several packages per repository), **D86** (two
implementations of one format, held together by a gate), **D68** (an
expectation is authored, never captured).

**The question this survey was asked to settle** is `state-of-geng.md` §2.10's:
§B4 holds generated code to C10's unknown-field hard error, which is right for
Core and wrong for ordinary proto3. §Q2 answers it by measurement, and the
answer is that the question dissolves. A **conforming** generated codec, plus a
check that knows nothing about Core, refuses every file the strict reader
refuses for a protobuf reason.

The survey also found three defects in `core`'s `Bytes` (§Q4). Two are new
upstream reports. One of them made the first Geng protobuf walker **seventy
times slower than CPython**, and it was not the walker's fault.

---

## Q1 · What is true today, measured

**The schema.** `schema/geng/core/v5.proto` is 739 lines: **51 messages, 6
enums with 16 values, 171 fields.** Of the fields, 122 are singular, 39
repeated and 10 `optional`. There are 5 `oneof`s holding 44 members. The
scalars are 59 `uint32` (almost all of them D92–D94's table indices), 10
`sint32`, and one each of `string`, `bool`, `sint64`, `uint64`, `double` and
`float`. The one `double` and the one `float` are both `oneof` members of
`Literal`. It uses no `map`, no import, no `Any`, no extension and no service
(rule 7).

**The codecs that exist.** Two, and neither is generated:

| codec | language | lines | what it is for |
|---|---|---|---|
| `Core/Wire/Protobuf.hs` | Haskell | 139 | varint, tag, length-delimited primitives |
| `Core/Wire/Encode.hs` | Haskell | 864 | Core → bytes |
| `Core/Wire/Decode.hs` | Haskell | 1,328 | bytes → Core, enforcing the profile and the three tables |
| `harness/wire.py` | Python | ~350 of 1,330 | a second codec driven by the schema alone, and its own `.proto` parser for the subset `v5.proto` uses |

`wire.py`'s schema parser is about 95 lines. It reads exactly the subset above
and stops at anything else, which is the right size for what it does and
nowhere near a `.proto` parser for user files (§Q5).

**Nothing to port.** No Gren package for protobuf turned up on
`packages.gren-lang.org` or in a GitHub repository search. Elm has a runtime,
`eriktim/elm-protocol-buffers`, and a `protoc` plugin, `eriktim/protoc-gen-elm`,
which is the shape K5 rejected. There is no existing Geng-shaped code to start
from, and K5 did not assume there would be.

**What `core` offers a runtime.** `Bytes`, `Bytes.Encode` and `Bytes.Decode`:
signed and unsigned 8-, 16- and 32-bit integers, `float32` and `float64` (both
as `Float`), `bytes n`, `string n`, `map` to `map5`, `andThen`, `loop`,
`succeed`, `fail`. What a protobuf runtime needs from it and does not find:

- **No 64-bit integer reads or writes.** `fixed64`, `sfixed64` and the upper
  half of a 64-bit varint are built from two 32-bit reads and `Bits UInt64`
  (`Bitwise.gren` has `Bits` instances for `Int`, `Int64`, `UInt32` and
  `UInt64`, so the arithmetic is there).
- **No position.** A decoder cannot ask how many bytes it has consumed, so every
  length-bounded read either counts its own bytes or slices with `bytes n` and
  decodes the slice separately. The walker in §Q4 does both.
- **No reason for a failure.** `decode` answers `Maybe`, so a malformed file
  cannot say "byte 1,204: field 7 has the wrong wire type" the way
  `Core.Wire.Decode` and `wire.py` do. §B7's refusals are specified by their
  messages (`wire.py`'s `MALFORMED` table checks the Haskell reader's text).
- **`float32` decodes to `Float`,** not D2's `Float32`.
- **Three defects**, §Q4.

**What M2 needs** is both directions: the passes consume and produce serialized
Core (`core.md` C4), and C10's conformance test compares bytes. A Geng decoder
alone would not do.

## Q2 · Strict or conforming — measured, and the answer is both

§B4's argument was about **libraries**: no conforming protobuf library can be
configured to make an unknown field an error, so the Haskell reader had to be
hand-written. It then said that generated Geng code must satisfy the profile
too. That is where `state-of-geng.md` §2.10's question comes from: a generated
decoder held to rule 6 is not a proto3 decoder, and every user of `geng
protobuf` would get Core's strictness.

**The hypothesis tested:** the profile is a property that can be *checked* on
top of an ordinary codec, rather than one that has to be built into the reader.

**The measurement** (`scripts/protobuf-survey/layered.py`, reusing `wire.py`'s
schema parser and encoder). A **conforming proto3 decoder** was written: any field
order, the last value wins for a singular scalar, a repeated singular message
merges, repeated scalars are accepted packed or unpacked, unknown fields are
kept, a known tag with the wrong wire type counts as an unknown field, enums
are open, and non-minimal varints are accepted. On top of it sit three checks
that know nothing about Core:

- **U** — no unknown field anywhere, and no unrecognized enum value.
- **R** — re-encoding the decoded value with an ordinary proto3 writer (ascending
  tags, minimal varints, packed repeated scalars, implicit-presence defaults
  omitted, `optional` and `oneof` members written when set) gives back the input
  bytes exactly.
- **D** — the conforming decode itself failed: truncation.

Everything else is left to a **Core layer (S)**: the file header, a required
submessage, a `oneof` with no member, and the three tables' order and indices.
That layer is what `Core.Wire.Decode` does beyond protobuf, and it would be
hand-written in Geng in any design.

**On the corpus:** all **132 distinct modules** that `wire.py` dumps pass the
conforming decode and all three checks, and the minimal valid file passes too.

**On §B7's authored malformed files**, the 22 in `wire.py`'s `MALFORMED` table
and four more probes written for this survey:

| file | `wire.py` says | refused by |
|---|---|---|
| `bad-magic`, `future-version`, `non-minimal-varint` (in the header) | both | S — the header is not protobuf |
| `unknown-field` | both | U |
| `wrong-wire-type` | both | U |
| `out-of-order` | both | R |
| `repeated-singular` | both | R |
| `present-with-default` | both | R |
| `unpacked-repeated-scalar` | both | R |
| `empty-packed-field` | both | R |
| `truncated-submessage` | both | D |
| `missing-required` | both | S |
| `table-out-of-order`, `table-duplicate`, `table-empty-entry`, `name-table-out-of-order`, `type-table-out-of-order`, `type-table-forward-reference` | both | S |
| `index-past-the-table`, `name-index-past-the-table`, `type-index-past-the-table`, `span-delta-before-the-file` | Haskell only | *accepted*: they need the Core layer in every design, which is why `wire.py` cannot refuse them either |
| *new:* a non-minimal varint inside a message | — | R, and the strict reader refuses it too |
| *new:* an unrecognized enum value | — | U, and the strict reader refuses it too |
| *new:* two members of one `oneof` | — | R, and the strict reader refuses it too |
| *new:* the minimal control of the first probe | — | accepted by both |

**Every file the strict reader refuses for a protobuf reason, the layered
check refuses as well.** Rules 1, 2, 3 and 5 fall to R. Rule 6 and unknown enum
values fall to U. Rule 4 (no maps) and rule 7 (no `Any`, extensions or imports)
are properties of the schema, not of a file.

**What that means for the design.** The generated codec can be an ordinary
proto3 codec. The profile becomes a function beside it,

```
canonical : Bytes -> Maybe Message
-- decode, reject unknown fields and unrecognized enum values, re-encode, compare
```

and Core's reader is `canonical` followed by the Core layer. A user of `geng
protobuf` gets normal proto3 behaviour and never meets Core's strictness.

**What it costs, and what was not measured.** R re-encodes every file it reads,
so a canonical read does roughly twice a plain decode's work. That cost is paid
only where the profile is wanted: the M2 passes reading Core, and the
conformance gate. Its size in Geng is unmeasured. R also moves error text from
the reader to a comparison. "The re-encoding differs at byte 212" is less
helpful than "field 7 is out of ascending order". Where the text matters, the
first differing byte can be located and explained after the fact, but that is
code still to be written.

**One trap in "omit the default".** Whether an implicit-presence `double`
holding `-0.0` counts as its default is not stated on protobuf.dev's
field-presence page, and `wire.py` compares with Python's `==`, which says it
does. `v5.proto` is not exposed: its only `double` and `float` are `oneof`
members, which are written whatever they hold. A user schema is exposed, so the
generated encoder has to settle it against the protobuf implementations rather
than by assumption (§Q7).

**This refines D88 and does not reverse it.** The Haskell codec stays
hand-written for D88's toolchain reasons (no `protoc`, no generated-source stage
in cabal), and the Haskell reader's refusal-with-a-reason is still what the
gate's error text is checked against. What changes is §B4's sentence about
generated code: the generator's *encoder* must be canonical, which an ordinary
proto3 writer already is for a schema without maps. Its *decoder* need not be
strict.

## Q3 · What K5's mangling does not say yet

K5 is a table of nine rows. Held against the proto3 language and the style
guide, it leaves out the following, and one of its rows is wrong.

**Stripping the enum-name prefix collides, measured.** K5 maps
`MY_ENUM_FOO_BAR` to the constructor `FooBar`. Protobuf's style guide requires
the prefix *because* "enum values are semantically considered to not be scoped
by their containing enum name, so the same name in two sibling enums is not
allowed", and it requires every enum's first value to end in `_UNSPECIFIED` or
`_UNKNOWN`. So two enums following the style guide in one file both strip to a
constructor `Unspecified`, and the fork refuses the module:

```
-- NAME CLASH ------------------------------------------------- src/Collide.gren

This file defines multiple `Unspecified` type constructors.
```

K5's rule removes the disambiguation protobuf's own naming relies on. The
collision is the common case, not an edge case: any file with two enums that
follow the style guide hits it. `v5.proto` happens to escape it, because its
zero values are meaningful (`TRANSPARENCY_TRANSPARENT`, `OPENNESS_OPEN`).

There is a second namespace collision. A message is a `type alias` of a record,
and a record alias defines a constructor function of the same name in the value
namespace. So an enum value that strips to the name of a message in the same
file (`KIND_UNIT` beside `message Unit`) collides too.

**Rows the table does not have:**

| proto3 construct | what K5 would have to say |
|---|---|
| an `optional` field | `Maybe a`, presumably, since explicit presence is the point of it |
| a `oneof` | K5 says "`type` where a oneof requires it", but not the constructor names, nor what "no member set" is (proto3 allows it) |
| an unrecognized enum value | proto3 enums are open, and a decoder must keep the number (§Q2's U check needs it). A constructor for it, named so that it cannot collide |
| a `map<K, V>` | `Dict K V` needs `Ord K`, and every proto map key type is an integer, `bool` or `string`, all of which have one in `core`. Rule 4 bans maps only in Core |
| `string` | `String`, and a decoder has to refuse bytes that are not UTF-8, which proto3 requires and `Bytes.toString` already does |
| `bytes` | `Bytes`, with §Q4's defects fixed |
| `float` | `Float32` (D2), which `Bytes.Decode.float32` does not return |
| `sint32`/`sint64`, `fixed32`/`fixed64`, `sfixed32`/`sfixed64` | the same Geng types as their plain siblings; only the wire differs |
| the module name | K5's row shows both a path and a `package` producing `Foo.Bar.Baz` without saying which one decides when they disagree |
| a nested enum | its values are scoped to the enclosing message, so the flattened name needs the message's name as well as the enum's |
| an `import` between files | a Geng `import`. protoc forbids cycles between files, so K5's one-module-per-file argument holds here too |
| well-known types (`google/protobuf/timestamp.proto` and the rest) | shipped with the generator, or out of scope |
| preserved unknown fields | a field in every generated record, with a name no proto field can mangle to (§Q7) |
| `proto2`, editions, `service`, the JSON mapping | out of scope, or in; none is mentioned. Protobuf's editions "replace the proto2 and proto3 designations", and the latest released edition is 2024 |

## Q4 · `core`'s `Bytes` has three defects, and one of them costs 70×

The survey's first Geng program was a schema-free walker (`scripts/protobuf-survey/walk/`):
read each field's key, decode every varint to 64 bits, and try every
length-delimited payload as a submessage, falling back to treating it as a
string. That is the inner loop of any generated decoder, without the records.
A Python walker with the same algorithm ran beside it. Run over the 132 corpus
modules (1,010,645 bytes) on the fork, it found three things, all of them in
stock `core` 7.4.2 as well.

**1 · `Bytes.Decode.fail` crashes the program** instead of making `decode`
return `Nothing`. `fail` throws `0`, and `_Bytes_decode` catches only
`RangeError`. It has done so since `core` 5.0.0 (`397368a`, which answered
core#47 about a stack overflow inside a decoder being turned into `Nothing`). A
protobuf decoder uses `fail` for every unknown wire type and every bad length.
Reproduced against stock: `docs/upstream/core-bytes-decode-fail-crashes.md`,
**new, not yet filed.** Inside a task the crash is silent and the exit status is
0, because of compiler#385 and core#142.

**2 · `Bytes.Decode.bytes` reads past the end of the `Bytes` it is decoding.**
`_Bytes_read_bytes` makes a new `DataView` bounded by the whole `ArrayBuffer`,
not by the view it reads from, so `bytes 4` on a three-byte slice returns the
parent's next byte:

| decoding the 3-byte body `[10, 20, 30]` of `[3, 10, 20, 30, 2, 40, 50]` | result | expected |
|---|---|---|
| `bytes 4` | `Just [10, 20, 30, 2]` | `Nothing` |
| `unsignedInt8` four times | `Nothing` | `Nothing` |
| `string 4` | `Just` the same four bytes | `Nothing` |

Reproduced against stock: `docs/upstream/core-bytes-decode-bytes-reads-past-its-input.md`,
**new, not yet filed.**

**What it cost.** With defect 1 patched, since the walker cannot run at all
without that, it took **10.9 s** over the corpus where Python took
0.15 s per pass. A profile showed ordinary combinator overhead with no single
culprit, and V8 reported two deoptimizations in the whole run. Stack
traces were not the cause either: turning them off saved 7%. The slowdown was a cliff rather than a
slope. Sixty files took 86 ms, and one file, `core`'s `Dict` (23,527 bytes),
took 10.6 s on its own where Python took 3 ms. Counting `decode` calls on that
file:

| walker | `decode` calls | byte reads |
|---|---|---|
| Geng, defect 1 fixed | **10,269,672** | 57,564,533 |
| Python, Geng's exact semantics (32-bit `Int`, strict slices) | 3,840 | 22,400 |
| Python, Geng's semantics with slices bounded by the buffer | **10,269,671** | 57,345,601 |
| Geng, with defects 1 and 2 fixed | 3,841 | — |

A string payload tried as a submessage gets to read past its own end. So
attempts that should fail keep succeeding on the bytes of whatever follows, and
each of those nests further attempts. The two Python rows show the bound alone
accounts for the difference, one call for one call (Geng's extra call is the
top-level `decode`).

**3 · `Bytes.flatten` ignores a slice's offset** and copies from the start of the
backing buffer: `Bytes.flatten [slice]` of the slice `[4, 5, 6]` is `[1, 2, 3]`.
Preserving unknown fields means concatenating slices, which is exactly this.
It was **already open upstream as core#137**, so there is no new report.

**The walker's speed with defects 1 and 2 fixed** (the kernel patched in the
compiled bundle, node 22, five passes over the corpus, three runs each):

| walker | time for 5 passes | throughput |
|---|---|---|
| Geng on node, with defects 1 and 2 fixed | 935–1,023 ms | about 5.3 MB/s, 2.2 million fields/s |
| CPython, same algorithm | 761–775 ms | about 6.5 MB/s |

That is roughly 1.2× CPython: slow for a JIT, and fast enough that reading Core
will not be what M2 waits on. **64-bit varints cost nothing visible.** Decoding
every varint value as a BigInt `UInt64` against a 32-bit `Int` made no
measurable difference (10,973 ms against 10,880 ms before the fix), so D2's
choice of BigInt for `UInt64` on JS is not this runtime's bottleneck. Where the
time goes in the fixed walker (combinator closures, curried application of
`loopHelp`, one record per read) is profiled only coarsely, and it is the place
to look if M2 finds reading slow.

## Q5 · Where the generator lives

K5 decided on a subcommand. It did not say which half of the compiler.

- **In the Gren front end** (`compiler/src/Terminal/`, beside `Format.gren` at
  586 lines, which is where `geng fmt` went in M1a). The generator is then a Geng
  program from the start and survives M4's self-hosting unchanged. The `.proto`
  parser is written over `String.Parser`, which `core` has and the front end's
  own formatter already uses through `compiler-common`.
- **In the Haskell backend** (`terminal/`), beside `make`. That would give the
  generator for free the parser machinery that already reads Gren. M4 then
  deletes it, and it would have to be written again in Geng, which is D41's
  "specialization written twice" once more.

**Leaning: the front end.** The runtime library is Geng either way, and at M2 the
passes are a Geng program that reads Core through generated code. A generator
written in Geng is exercised by the same toolchain that consumes its output.

## Q6 · How it is held to anything

Three gates are available. They are ordered by what they cost to stand up.

1. **Core itself.** Generate `v5.proto`'s codec, and require that it decodes all
   132 corpus modules and re-encodes them byte for byte. `canonical`, followed
   by a Geng Core layer, must refuse the same `MALFORMED` table as `wire.py`,
   with the same `both` and `haskell` split. This is `harness/wire.py` with a
   third codec, and C10's conformance test is already defined over it.
2. **A corpus of user schemas.** Proto files that exercise §Q3's rows (colliding
   enums, maps, `optional`, nested enums, keywords, imports), each with authored
   bytes and authored decoded values (D68). The authored bytes can be checked
   against `protoc --encode` once, by hand, without putting `protoc` in the
   toolchain.
3. **Protobuf's own conformance suite.** `protocolbuffers/protobuf/conformance`
   ships a `conformance_test_runner` that drives any implementation over a pipe,
   and every official implementation keeps a failure list against it. It is the
   only external definition of "conforming" there is. It needs a C++ build of
   protobuf (CMake with `-Dprotobuf_BUILD_CONFORMANCE=ON`) and a Geng testee
   program that speaks `conformance.proto`, which is itself a first customer of
   the generator. **Not measured**: whether devbox can supply the runner, and
   how much of the suite is JSON rather than binary.

## Q7 · The questions that block the work

1. **Strict or conforming.** *Leaning: conforming generated codec, with
   `canonical` as a function beside it* (§Q2). Measured: it refuses everything
   the strict reader refuses for a protobuf reason. What the decision needs is a
   yes to §B4's sentence being amended, since D88's argument stands for the
   Haskell codec.
2. **Enum constructors.** *Leaning: keep the prefix.* `COLOR_RED` becomes
   `ColorRed`, the proto name in PascalCase, and nothing is stripped. It is
   unique because protobuf already makes it unique within its scope. A nested
   enum's values take the flattened message name too, as types do
   (`MyMsg_ColorRed`). The cost is longer constructors than K5 promised.
   Stripping only when nothing collides is rejected, because then adding an enum
   to a file renames another enum's constructors.
3. **Unknown fields.** Preserve them, as proto3 requires, or drop them, as
   `prost` (Rust) does? tokio-rs/prost#2, "Add support for unknown fields", has
   been open since 2017. *Leaning: preserve.* K5 made the mangling part of the
   language specification, and a specification that silently loses data on a
   read-modify-write is a poor thing to specify. The cost is one field in every
   generated record, and core#137 has to be fixed first.
4. **Unrecognized enum values.** *Leaning: one extra constructor per enum
   carrying the number*, named from the enum (`Color_Unrecognized Int`, with the
   underscore that no PascalCase-mangled value can produce).
5. **The `-0.0` default.** Settle it against the protobuf implementations for an
   implicit-presence `float` or `double`, and write the answer into K5. It does
   not affect Core.
6. **Scope.** *Leaning: proto3 binary format only for M1b*, since that is what
   Core and M2 need. `proto2`, editions, services and the JSON mapping are
   registered and not built. Editions matter more than `proto2` does, since they
   are the format going forward.
7. **The `Bytes` defects.** *Leaning: fix all three in the fork's `core` first,
   each with a corpus case*, and keep the two new upstream reports for the user
   to file. A protobuf runtime on top of the unfixed kernel is wrong on slices and
   crashes on `fail`.

## Q8 · The steps, in order

1. **Fix `core`'s `Bytes`** (§Q4): `fail` returns `Nothing`, `bytes` is bounded
   by its input, and `flatten` honours offsets. Add the corpus cases in §Q9.
   Consider the runtime's other needs at the same time: 64-bit reads and writes,
   `Float32`, and a way to fail with a reason.
2. **Amend K5** with §Q3's rows and §Q7's answers, and §B4 with §Q2's result,
   before writing a generator that would bake the current table in.
3. **The runtime library** (`geng/protobuf`, or a module of the generator's
   package): varints over `Int`, `Int64` and `UInt64`, zigzag, tags, fixed-width
   reads and writes, length-delimited framing, packed repeated fields, unknown-field
   capture, and the `canonical` check.
4. **The `.proto` parser** in the front end, for the proto3 subset §Q7.6 scopes,
   with its own corpus of files it must refuse.
5. **The generator, first run on `v5.proto`.** Gate 1 of §Q6: 132 modules
   round-trip byte for byte, and the `MALFORMED` table splits the way it does
   today. This is the point at which M2 has what it needs.
6. **The Geng Core layer** over the generated types: the header, the three
   tables and their invariants, indices, and span deltas. This is
   `Core.Wire.Decode`'s non-protobuf half, and it is measured against the Haskell
   reader on the same table.
7. **User schemas**, gate 2 of §Q6.
8. **Whether to stand up the conformance runner**, gate 3, decided with a
   measurement of what devbox can provide.

## Q9 · Corpus obligations

| case | what it holds |
|---|---|
| `accept/bytes-decode-fail` | `Decode.fail` inside `andThen` gives `Nothing`, beside the two ways that already work: input too short, and a successful decode. Red on `stock-gren`, with core's new report named in `divergence.txt` |
| `accept/bytes-decode-slice-bounds` | `bytes`, `string` and `unsignedInt8` on a slice cannot see past it. Red on `stock-gren` |
| `accept/bytes-flatten-slices` | `flatten` of slices copies the slices. Red on `stock-gren`, core#137 |
| `corpus/accept/proto-mutual-recursion` | K6's, unchanged: two messages in one file that refer to each other |
| `corpus/accept/proto-mangling` | K6's, with §Q3's rows added: two enums with `_UNSPECIFIED`, a nested enum, a keyword, `optional`, a `map` |
| the `wire.py` third-codec check | §Q6 gate 1, as a check in the existing gate rather than a new harness |

---

## Q10 · The decisions, taken 2026-09-13

§Q7's leanings were accepted as written.

- **D175** — §Q7.1. The generated codec is ordinary proto3; `canonical` is the
  profile, checked beside it; Core's reader is `canonical` and a hand-written
  Core layer.
  *Amended 2026-10-01 by D550 (`m3-bytes-access.md` §BA16, §BA17):
  `canonical` checks the profile's rules as it reads, in one pass, rather
  than re-encoding and comparing; the comparison is `harness/wire.py`'s
  checks 6 and 9.*
- **D176** — §Q7.2 and §Q7.4. Enum constructors keep the prefix, and each enum
  has an `_Unrecognized Int` constructor. K5's table is amended.
- **D177** — §Q7.3. Unknown fields are preserved, which puts D179's `flatten`
  fix ahead of it.
- **D178** — §Q7.6. Proto3 binary only, for M1b.
- **D179** — §Q7.7. The three `Bytes` defects are fixed in the fork first.

§Q7.5, the `-0.0` default, is a measurement rather than a decision. It is
still owed, and it goes into K5 when the generator's encoder is written.

Two more were decided on 2026-09-14, before step 4:

- **D185** — §Q5. The generator lives in the Gren front end, beside
  `Terminal/Format.gren`, so it is a Geng program from the start and survives
  M4's self-hosting unchanged.
- **D186** — step 4's scope. M1b's `.proto` parser accepts `map` and refuses
  `import`. `map` is already in K5's table and in the runtime (`Protobuf.Decode.dict`),
  so accepting it costs only the parser. `import` needs an import path, file
  resolution and a module per imported file, and `v5.proto` uses neither. A
  refused `import` names the line and says it is not supported yet. K5's
  `import` row, and its rule that a well-known type works when its file is on
  the import path, wait for a later milestone.
- **D187** — a failed decode says where and why. `core`'s `Bytes.Decode` gains
  a failure that carries a reason and a way to run a decoder that returns it,
  and `geng/protobuf` names the rule at every place it fails. Its error is a
  structured `Rule`, `canonical` names which canonical rule failed, and the
  `core` addition stays in the fork. §Q13 deferred this
  to step 6. It is brought forward, ahead of step 4, because a failure without
  a reason is one that cannot be debugged. §Q16 is the plan.
  *Since D549 (`m3-bytes-access.md` §BA18, 2026-10-01) `geng/protobuf` reads
  on a cursor over `Bytes.get`, and a failure carries its `Rule` rather than
  a `String` through `Bytes.Decode.failWith`; `RuntimeDefect` is gone with
  that `String`. `decodeWithReason` is still what answers `StackExhausted`.*

One more on 2026-09-14, while step 4 was built:

- **D188** — M1b's `.proto` reader refuses `packed = false` and
  `allow_alias = true` as not supported yet. Both change what generated code
  must do on the wire, and `v5.proto` has neither (§Q17.1).

And two while step 5 was built, the same day (§Q18), both accepted by Gilbert
the same day:

- **D189** — generated code is `geng fmt`'s fixed point: exposing lists sorted
  with a name a line, and a one-entry record or list on one line. A project
  that checks its formatting is then not failed by a module it did not write.
- **D190** — `geng protobuf --output=DIR [--proto-path=DIR] FILE...`. The module
  name is the file's path below the proto path, as `protoc` names it, with the
  current directory as the default. A file outside the proto path is refused.

And one for step 6, the same day (§Q19), accepted by Gilbert the same day:

- **D191** — Core's Geng reader is a check over the generated types, in the
  package `geng/core-wire` with the checked-in `Geng.Core.V5`, and its
  Core-layer refusals name a path rather than an offset. A Geng Core AST is
  M2's.

## Q11 · Step 1 · `core`'s `Bytes` defects are fixed — **DONE, 2026-09-13**

D179, in `vendor/gren-lang/core/src/Gren/Kernel/Bytes.js`. It is 20 lines added and 9 removed in the
kernel and no Geng source, so no signature and no Core changed.

| defect | before | now |
|---|---|---|
| `Decode.fail` | `throw 0`, which `_Bytes_decode` rethrew because it catches only a `RangeError` | throws a sentinel object that `_Bytes_decode` answers `Nothing` for, beside `RangeError`. Anything else is still rethrown, which is what core#47 wanted |
| `Decode.bytes` | `new DataView(bytes.buffer, bytes.byteOffset + offset, len)`, bounded by the whole buffer | the length is checked against the view being read first, and a request past it is the `RangeError` `decode` already handles |
| `flatten` | copied `byteLength` bytes from index 0 of each input's buffer | each input is copied with `Uint8Array.set` from a view carrying its own `byteOffset` |

**The corpus cases are §Q9's first three**, and each was checked in both
directions. With the fork's kernel restored to what it was, all three fail on
`geng-hs`. With the fix, all three pass on the four `geng-*` targets, in dev
mode and under `--optimize`. `stock-gren` is recorded in each `divergence.txt`:

- `accept/bytes-decode-fail`: stock dies building `results`, prints nothing,
  writes `0` to stderr and exits 0.
- `accept/bytes-decode-slice-bounds`: `bytes 4` of the three-byte body is
  `[10, 20, 30, 2]`, `bytes 2, then bytes 2` is `[30, 2]`, and `bytes 2` of a
  one-byte slice is `[10, 20]`. `bytes -1` and four `unsignedInt8` reads are
  `Nothing` on stock too, which is why those rows are there.
- `accept/bytes-flatten-slices`: `flatten [last]` is `[1, 2]`, where the slice
  is `[5, 6]`. `Encode.bytes` of the same slice is right on stock, because
  `_Bytes_write_bytes` reads through the view, and its rows protect that.

**`Bytes.fromString` was checked and left alone.** It builds its view from
`TextEncoder`'s `.buffer` with no offset, which would have the same defect if
the encoder handed back a pooled buffer. On node 22 it does not: the offset is
0 and the buffer length is the byte length, for strings of 0, 3 and 5,000
characters.

**An audit of every `.buffer` in the kernels** found two more sites of the same
kind. Neither is reproduced and neither is protobuf's, so they are registered
(`open-items.md`) rather than fixed here. *Both were reproduced and fixed on
2026-09-14, §Q15.*

- `core`'s `Platform.js`, in five places, copies an outgoing or incoming `Bytes`
  with `value.buffer.slice()`. That copies the whole buffer and drops the view's
  offset and length, so a slice sent through a port or given as flags would
  arrive as its parent. Ports leave with P3, which may make this moot.
- `node`'s `HttpClient.js` sends a request body through
  `new Uint8Array(bytes.buffer)`, with the same loss.

Every other `.buffer` in `core`'s and `node`'s kernels (`Stream`, `ChildProcess`,
`HttpServer`, `WebSocketServer`, `FileSystem`, `Crypto`) passes `byteOffset` and
`byteLength`, or builds a fresh buffer.

**Not done in this step, and moved to step 3.** §Q8's step 1 also suggested
adding the runtime's other needs to `core`: 64-bit reads and writes, `Float32`,
and a failure that carries a reason. Those are API additions rather than
defects, and what shape they take is clearer once the runtime library is being
written against them.

## Q12 · Step 2 · K5's table is complete — **DONE, 2026-09-13 (D180–D182)**

*D180–D182 reviewed and accepted by Gilbert on 2026-09-14.*

`packaging.md` K5 now has a row for everything in §Q3's list, and §B4 of
`m1a-wire.md` carries D175's amendment. The decisions are three:

- **D180** — every message is `type MyMsg = MyMsg { … }`. A singular message
  field and an `optional` scalar are `Maybe`, `repeated` is `Array`, `map` is
  `Dict`, a `oneof` is a `Maybe` of a custom type with one constructor per
  member, and every message has `unknown_fields : Array Protobuf.Unknown.Field`.
- **D181** — the scalar types (`float` is `Float32`; the `s` and `fixed`
  variants share their plain siblings' types), and what the encoder writes: a
  float is a default only when its bits are zero, and a map entry holds both
  key and value, in key order.
- **D182** — the names: the module from the path alone, type names with `_` only
  for nesting, oneof member constructors, `decodeX`/`encodeX`/`defaultX`, core
  names qualified in generated code, and a collision after mangling refused by
  the generator rather than renamed.

Four of them rest on measurements, all taken for this step.

**Record aliases cannot be recursive, through anything.** Two aliases that refer
to each other through `Maybe` and `Array`:

```
-- ALIAS PROBLEM --------------------------------------------------- src/P1.gren

This type alias is part of a mutually recursive set of type aliases.
```

So K5's first row, `type alias MyMsg (or type where a oneof requires it)`,
could not have been built. A `oneof` never required a `type` for the message;
recursion does, and messages are recursive in ordinary schemas, `v5.proto`
among them. D180 makes every message a `type` rather than only those in a
cycle, for D176's reason: otherwise adding one field could change how another
message is written. §Q13 then found a second reason. `Array` of a record alias
has no `Eq`, `Ord` or `Inspect` (`m1b-classes.md` §G37.4), so `repeated Point`
would have left every message holding one without `==`.

**Local declarations shadow default imports.** `type alias String = { x : Int }`
compiles, and so does `type Color = Just | Nothing | True | LT | Ok` alongside
`Maybe.Just 3`. A message called `String` therefore breaks every `String` field
in its module unless the field says `String.String`, which is why D182 has
generated code write every imported name qualified. `type alias Int = { x : Int }`
is the extreme case: it is refused as an infinitely recursive alias, because
the field's `Int` is the alias itself.

**§Q3's second collision does not exist.** §Q3 said an enum value stripping to
the name of a message collides with the record alias's constructor. A Gren record
alias defines no constructor: `type Kind = Unit | Other` beside
`type alias Unit = { x : Int }` compiles, and `Unit 1` is `I cannot find a Unit
variant`. That was Elm's rule carried over without being checked. With D176's
prefix kept, the case could not arise anyway.

**`-0.0` is written, and map entries hold their defaults.** §Q7.5's owed
measurement, against two implementations. For an implicit-presence field:

| value | Python `upb` 7.36.1 | Go `protobuf` 1.36.12 |
|---|---|---|
| `double d = 1` holding `-0.0` | `09 0000000000000080` | the same |
| `float f = 2` holding `-0.0` | `15 00000080` | the same |
| `double d = 1` holding `0.0` | nothing | nothing |
| `map<string, int32>` holding `"" → 0` | `0a 04 0a00 1000` | the same |

So the test for a float's default is on its bits, and an entry writes key and
value whatever they hold. The programs are `scripts/protobuf-survey/upb/` and
`scripts/protobuf-survey/go-defaults/`.

## Q13 · Step 3 · The runtime library — **DONE, 2026-09-13 (D183, D184)**

*D183 and D184 reviewed and accepted by Gilbert on 2026-09-14. The review raised
D183's missing failure reason, which D187 (§Q16) addresses.*

`packages/protobuf/` in this repository, a Geng package named `geng/protobuf`
until D174 step 2 gives packages URL identifiers. It is 1,433 lines across four
modules:

| module | lines | exposed | what it is |
|---|---|---|---|
| `Protobuf.Decode` | 591 | yes | `Decoder a` for each proto3 type, `message`, the four field kinds (`field`, `merge`, `repeated`, `dict`), `decode` and `canonical` |
| `Protobuf.Encode` | 456 | yes | `Encoder a` for each type, `message`, `field`, `optional`, `always`, `repeated`, `dict`, `unknown`, `none`, `encode` |
| `Protobuf.Unknown` | 51 | yes | `Field` and `Value`, the preserved unknown fields |
| `Protobuf.Wire` | 335 | no | varints as two 32-bit halves, tags, fixed64, reading and writing an unknown field |

**D183** is its shape. A decoder and an encoder are values that know their
wire type and their type's default. A message is built from a function from field
number to field, which generated code writes as a `when` over integer literals:

```gren
decodeShape_Point =
    Protobuf.Decode.message
        { default = defaultShape_Point
        , field =
            \number ->
                when number is
                    1 -> Maybe.Just (Protobuf.Decode.field Protobuf.Decode.sint32 (\v (Shape_Point m) -> Shape_Point { m | x = v }))
                    2 -> Maybe.Just (Protobuf.Decode.field Protobuf.Decode.sint32 (\v (Shape_Point m) -> Shape_Point { m | y = v }))
                    _ -> Maybe.Nothing
        , unknown = \u (Shape_Point m) -> Shape_Point { m | unknown_fields = Array.pushLast u m.unknown_fields }
        }
```

Recursion needs no `lazy`. A decoder that refers to itself does so inside the
`field` function, and the fork accepts a top-level value whose cycle passes
through a lambda. That was measured with the passes on before the shape was
chosen, and `Demo` has a message that refers to itself three ways.

`decode` is the conforming reader of D175, and **`canonical`** is the profile:
the same loop with unknown fields and unrecognized enum numbers failing the
decode, then `Protobuf.Encode.encode` of the result compared with the input. The
comparison is `==` on `Bytes`, which is D184's.

Five things the writing found or had to settle:

1. **`Bytes.Decode.unsignedInt32` answered an `Int` that was not one.** It
   returned `getUint32`'s number directly, so `FF FF FF FF` was an `Int` holding
   `4294967295`. That value printed as `4294967295`, was `/= -1`, and was `-1`
   after `+ 0`. D2's migration moved `Random.Seed` to `UInt32` and missed this
   one. It is a fork defect, since stock's `Int` is a double and `4294967295` is
   one, so there is no upstream report. **D184** makes both `unsignedInt32`s
   take and give a `UInt32`, with no kernel change, because a `UInt32` on JS is
   already the non-negative number `getUint32` returns. An audit of every
   kernel for another unsigned 32-bit read into an `Int` found none.
   `corpus/accept/bytes-unsigned-int32`.
2. **`Bytes` had no `Eq` and no `Inspect`.** No record holding a `Bytes`, and so
   no generated message, could be compared or shown. **D184** adds both in
   `Bytes.gren`, by content through two kernel functions: `Eq` compares bytes,
   so a slice equals a copy, and `inspect` is `Bytes [106, 97]`, which is
   `Set`'s shape. `corpus/accept/bytes-eq-inspect`.
3. **`Protobuf.Unknown.Field` is a custom type, not a record alias**, because
   `Array` of a record alias does not derive (§G37.4), and every message holds an
   `Array` of these.
4. **A tenth varint byte above `1` is refused.** Python's `upb` drops the bits
   (`18ffffffffffffffffff02` decodes as `-1`) and Go refuses the input with
   `cannot parse invalid wire-format data`. Both refuse an eleventh byte. This
   follows Go, since the bits cannot be put anywhere.
5. **A known field number with the wrong wire type is an unknown field**, and a
   group (wire types 3 and 4) is kept whole as one. Both implementations do the
   first, measured by `go-defaults` and `upb/maps.py`.

**How it is held.** Two corpus cases, run on every `geng-*` target in dev mode
and under `--optimize`. `stock-gren` skips them: they need D2's types, and
stock's shell does not have the package.

- `accept/protobuf-wire`, 57 rows: each scalar type written at its edges (a
  negative `int32` in ten bytes, ZigZag at both ends, `-0.0`), read back, and the
  lone values a reader must refuse.
- `accept/protobuf-messages`, 54 rows, over `Demo`, a module written by hand in
  the shape K5 gives generated code. Unknown fields of every wire type are kept
  and written back, and so are a wrong wire type, an unrecognized and a negative
  enum number, and a group. A string field seen twice keeps the last value, a
  message field seen twice is merged, packed and unpacked numbers mix, a map key
  seen twice keeps the last, and a map entry may be missing either half. Nine
  malformed inputs are refused. Then `canonical` against §Q2's table: out of
  order, a field twice, a default written, a non-minimal varint (at the top and
  inside a submessage), unpacked, empty packed, an unknown field, an
  unrecognized enum, two `oneof` members and a map out of key order are refused,
  while an `optional` 0, a `-0.0` and a map in key order are accepted.

Every expected byte was worked by hand from the encoding specification (D68),
and then **checked once** against Python's `upb`, which agreed on all of them
(`scripts/protobuf-survey/upb/scalars.py`, `shape.py`). Nothing was captured
from a run. With the fork's `core` restored to before D184, all three cases that
need it fail on `geng-hs`.

`harness/run.py` gives every `geng-*` target's project shell the packages in
`packages/` (`LOCAL_PACKAGES`), and the feature `protobuf-runtime` names that.
`harness/core-golden.py` pins the new cases' Core, and the four package modules
join `deps.sha256`. Seven existing digests moved as well. Three are `Bytes`,
`Bytes.Decode` and `Bytes.Encode`, which D184 edited. The other four are
`node`'s `ChildProcess`, `HttpClient`, `HttpServer.Response` and
`WebSocketServer`: each has a transparent type holding a `Bytes`, and those types
now derive `Eq` (§G37) where they could not before. No corpus case's own Core
moved. `harness/wire.py`'s reports count 144 modules where they counted 135: the
four package modules and the five new case modules. All seven gates pass, in
509 s.

**Not done, and why:**

- **A failure has no reason** *(D187 brings this forward, §Q16)*. `Bytes.Decode.decode` answers `Maybe`, so neither
  `decode` nor `canonical` can say which byte or which rule. §Q2 expected this,
  and the Haskell reader's messages stay the reference for §B7's table. Giving
  a reason needs either an API addition to `core` or a decoder that threads a
  `Result` through every read, and what M2 needs from it is clearer at step 6.
- **Speed is unmeasured.** Nothing large enough to time exists until step 5
  generates `v5.proto`'s codec. §Q4's walker, 1.2× CPython, is the nearest
  number. The runtime does more per field than the walker did: a closure per
  field lookup, and a record rebuilt per field.
- **No 64-bit reads or `Float32` were added to `core`.** §Q11 moved them here,
  and the runtime composes both from `unsignedInt32`. That is enough, and an
  API addition nothing needs is not made.

## Q14 · The runtime at its edges — **2026-09-14**

§Q13's two cases pass, and reading them again for what they could not see found
rows whose values hide the fault they are there for. Every 64-bit varint in
`protobuf-wire` is all ones or an extreme, so a byte ORed into the wrong half
changes nothing. `Demo` has no repeated fixed-width number, and its maps have
only `string` and `int32` keys. Nothing nests a length inside another length
that it overruns. So a third case holds what the first two leave.

**`accept/protobuf-edges`, 103 rows**, over `Edges`, a second module written by
hand in K5's generated shape. Its one message has every packed width, maps keyed
by `sint32`, `uint64`, `bool` and `string` (one with a message value), an
`optional` enum, and a `oneof` of a message and a scalar. The rows:

- **Single bits either side of 32**: `uint64` 2^31, 2^32, 2^35 and 2^63, an
  `int64` and a `sint64` one past `Int`'s range, and `0x0123456789ABCDEF`, whose
  bytes are all different, each written and read. An `int32`, a `uint32` and a
  `sint32` read from a varint wider than 32 bits keep the low 32, as Go and upb
  do.
- **UTF-8's edges**: U+1D11E, U+FFFF, a leading U+FEFF, and three byte sequences
  a reader must refuse (a surrogate, an overlong NUL, past U+10FFFF).
- **Repeated numbers**: packed `fixed32` of a length that is not a multiple of
  4, a `double` alone then packed, `bool` 2, an enum packed with an unrecognized
  number, `sint64` packed across 32 bits, and a packed varint running past its
  length.
- **Maps**: the order of each key type, a default message as a value, an entry
  holding an unknown field or its key twice, one key in two entries (the last
  message wins whole), and one entry with its message value twice (merged).
- **Lengths and groups**: a submessage longer than the message holding it, a
  group running past its submessage, a group inside a group, a group never
  closed or closed with the outer group's number, the largest field number
  (536,870,911, a five-byte tag) and one past it, a tag in two bytes, a
  two-byte length prefix, and a message nested 100 deep.
- **Merging**: a message field twice concatenates its repeated and unknown
  fields; a `oneof` message twice merges, and a `oneof` message, then the
  scalar, then the message again does not.
- **`canonical`**: an unrecognized enum inside a packed field, an unknown field
  inside a submessage, an entry holding an unknown field, a tag in two bytes and
  a `double` not packed are refused; an `optional` enum holding 0, an empty
  submessage and a `oneof` scalar holding 0 are accepted.

The bytes were worked by hand from the encoding specification (D68), and then
checked once against Python's `upb` 7.36.1 (`scripts/protobuf-survey/upb/edges.py`)
and, where `upb` disagreed, against Go's `protobuf` 1.36.12
(`scripts/protobuf-survey/go-edges/`). **On its first run, 102 of the 103 rows
matched.** The one that did not was a defect in `core`.

### Q14.1 · `Bytes.toString` dropped a leading U+FEFF

`EF BB BF 61` read as a `string` was `"a"`. `_Bytes_toString` builds its
`TextDecoder` without `ignoreBOM: true`, and the WHATWG decoder then removes
`EF BB BF` at the start of its input as a byte-order mark. Only the first one
goes, so a second U+FEFF, or one after another character, survived.
`Bytes.Decode.string` calls `toString` on the slice it read, so any protobuf
`string` field starting with the character decoded one character short, the
message re-encoded shorter, and **`canonical` refused a valid message**. A
read-modify-write lost the character with no error.

It is fixed in the fork's `core` with the option set, and one line of kernel.
`accept/bytes-tostring-bom` holds it at the `Bytes` level, eight rows, and it
runs on `stock-gren` too, where `divergence.txt` records what stock prints.
With the fork's kernel restored, both it and `protobuf-edges` fail on
`geng-hs`; with the fix, both pass on the four `geng-*` targets, in dev mode and
under `--optimize`. The tracker had nothing for the symptom, so it is a new
upstream report, `docs/upstream/core-bytes-tostring-drops-leading-feff.md`,
filed 2026-09-14 as [core#155](https://github.com/gren-lang/core/issues/155).

`Stream`'s `TextDecoderStream` also takes the default and so also drops a
leading mark. That is left alone and not measured: a text stream is where a
byte-order mark is expected, and nothing here reads one.

### Q14.2 · Nesting has a cliff, and where it is depends on the JIT

The first draft of the case nested a message 1,000 deep, and the program printed
nothing and exited 0. Measured on `geng-hs`, node 22, a message nested through
field 11:

| operation | cold (the first thing the program does) | after smaller depths have run |
|---|---|---|
| `decode` | 600 deep reads; **700 answers `Nothing`** | 800 reads; **1,600 answers `Nothing`** |
| `encode` | **1,000 deep crashes** the program | 1,600 writes; **2,000 crashes** |
| `==` on the value (derived `Eq`) | — | **1,600 deep crashes** |

Each is JavaScript's stack. The limit moves with how much the code has been
optimized, since an optimized frame is smaller, so **the same input can decode
in one run and not in another**.

`decode` answers `Nothing` rather than crashing because a stack overflow in V8
is a `RangeError`, and `_Bytes_decode` turns a `RangeError` into `Nothing`. That
is core#47's symptom, a runtime exception inside a decoder coming back as
`Nothing`, still reachable after 397368a narrowed the catch to `RangeError` to
answer it. core#47 is open, so there is nothing new to report. A deep message is
indistinguishable from a malformed one.

**Core is far from it today.** Walking the 132 corpus modules' Core schema-free
(a payload counts as a submessage whenever it parses as one, so this is an upper
bound), the deepest nests 54 and the median 17. A program that differs from the
corpus in the way that nests (a long `else if` chain, a long pipeline) could go
further, and M4's self-hosted compiler is such a program. `upb` accepted 101
deep, which is as far as it was asked. The case pins 100.

It is registered (`open-items.md`) rather than fixed. A decode that does not
use the stack is a different runtime; a fixed limit, as other implementations
have, is a decision about what Core may contain. Neither is this step's.

### Q14.3 · Where `upb` and Go disagree, `geng/protobuf` is Go's

| input | `upb` 7.36.1 | Go 1.36.12 | `geng/protobuf` |
|---|---|---|---|
| `map<uint64, bool>` holding `2^63` and `1`, written deterministically | `2^63` first | `1` first | `1` first |
| a `map<string, int32>` entry `0a 01 61 18 01`: key `"a"`, then field 3 | the whole entry kept as an unknown field of the message; the map is empty | the entry read as `"a" → 0`, field 3 dropped | the entry read as `"a" → 0`, field 3 dropped |

So D181's "in key order" is numeric for integer keys, unsigned for `uint32`,
`uint64`, `fixed32` and `fixed64`, `False` before `True`, and codepoint order for
strings. Codepoint order is UTF-8 byte order, which is what both implementations
wrote for U+FF61 beside U+1F600, and the fork's `Ord String` (`m1b-str.md` §T14)
is it. Stock's is UTF-16 order (core#143), which puts U+1F600 first. Neither
disagreement reaches Core: `v5.proto` has no `map`.

### Q14.4 · A sized type is qualified by `Basics`

`Edges` first wrote `Float32.Float32`, following D182's rule that generated code
qualifies every imported name. The fork refuses it: `Float32`, `Int64`, `UInt32`
and `UInt64` are types of `Basics`, and the modules of the same names hold only
functions. K5's bullet now says so.

**The gates.** `harness/core-golden.py` pins the two new cases' Core, and no
existing digest moved: the fix is kernel JavaScript, which Core does not carry.
`harness/wire.py`'s reports count 147 modules where they counted 144, the three
new case modules. All seven gates pass, in 518 s.

## Q15 · The audit's two other sites are real, and fixed — **2026-09-14**

§Q11's audit registered two sites that drop a `Bytes` view's offset and length,
not reproduced. Both reproduce on stock 0.6.6 (`core` 7.4.2, `node` 6.1.3), and
both were in the fork unchanged.

**Ports.** `Platform.js` copies a port's `Bytes` with `buffer.slice()` five
times: flags, an outgoing port, an incoming port, and a task port's input and
result. Each copy takes the whole buffer. A 3-byte `Bytes.Decode.bytes` slice of
a 5-byte message leaves as the 5 bytes. A 2-byte window onto 10 bytes arrives in
the program as 10. A Node `Buffer.from([4, 5])` arrives as 8,192 bytes, because
Node allocates small `Buffer`s out of an 8 KiB pool. The tracker had nothing
for it, so `docs/upstream/core-port-bytes-carry-the-whole-buffer.md` is a new
report, filed the same day as [core#153](https://github.com/gren-lang/core/issues/153). It names `core#137` as the same mistake in
`flatten`.

**The request body.** `HttpClient.js`'s `_HttpClient_prepBytes` builds a
`Uint8Array` from the buffer alone, and both `withBytesBody` and the streaming
`sendChunk` go through it. It was already upstream as
[node#57](https://github.com/gren-lang/node/issues/57). Measured here, it leaks
memory. Two bytes of `ChildProcess.run` stdout, sent as a body, put 8,192 bytes
on the wire. Those included an earlier child's output, because `Buffer.concat`
allocates from the same pool.

**The fix**, in the fork's `core` and `node`. `Platform.js` gains
`_Platform_copyBytes`, which slices `byteOffset` to `byteOffset + byteLength`,
and the five sites call it. `_HttpClient_prepBytes` passes the offset and length
to the `Uint8Array`. The stock reproductions, built by the fork, then give
every expected row: six port rows, the slice body as its 3 bytes, and the child's
2 bytes with nothing else.

**What holds it.** No corpus case can, since a port and a request need a host.
`bench/ports` now sends a `Decode.bytes` slice out and a window in, where it
sent buffers the values owned before. The fork's output line is unchanged on the
default and `GENG_CORE_PASSES=none` pipelines, each with and without
`--optimize`. Stock's now differs in the two places the defect predicts:
`toHostBytes 5 [45,45,97,98,99]`, and `note` `"6"` rather than `"4"`. The
request body has no bench, so nothing holds it. It was checked with a scratch
program against a local server, and is registered (`open-items.md`).

**The gates.** All seven pass, in 531 s. `run.py` has 490 case-runs, 413 passing,
19 diverging as recorded and 58 skipped. `core-golden.py` checks 75 items and no
digest moved, because the fix is kernel JavaScript and Core does not carry it.
`cache.py` checks 74 with no failures.

## Q16 · A failed decode says where and why — **DONE, 2026-09-14 (D187)**

§Q16.1–§Q16.3 were written at the end of the session that decided D187, for the
next one to carry out. §Q16.4 is what that session built, where it departed
from the plan, and what it found.

### Q16.1 · Why `Nothing` is all there is today

`geng/protobuf` fails in two ways, and both reach the caller as `Nothing`:

- **It calls `Bytes.Decode.fail`**, which carries nothing. The fork's kernel
  throws a sentinel (D179), and `_Bytes_decode` catches it and returns
  `Nothing`. There are 12 such sites, each of which knows the rule it enforces:

  | module | line | the rule |
  |---|---|---|
  | `Protobuf.Wire` | 64 | a varint with no end in ten bytes, or whose tenth byte holds more than bit 63 |
  | `Protobuf.Wire` | 140 | an unknown length-delimited field whose length is negative or wider than 32 bits |
  | `Protobuf.Wire` | 160 | a tag inside an unknown group that is wider than 32 bits or has field number 0 |
  | `Protobuf.Wire` | 172 | a group closed by the end tag of a different field number |
  | `Protobuf.Wire` | 190 | an unknown field of wire type 6 or 7 |
  | `Protobuf.Decode` | 120 | a scalar decoded at the top level that did not consume the whole input |
  | `Protobuf.Decode` | 321 | `canonical`: an unrecognized enum number |
  | `Protobuf.Decode` | 391 | a message's fields ran past its length |
  | `Protobuf.Decode` | 410 | `canonical`: an unknown field |
  | `Protobuf.Decode` | 423 | a field's tag wider than 32 bits, field number 0, or an end-group tag where a field begins |
  | `Protobuf.Decode` | 465 | a message field whose length is negative or wider than 32 bits |
  | `Protobuf.Decode` | 514, 544 | a packed field's length, and its elements running past it |

  The rules were checked against the code around each site. The line numbers
  are as of 2026-09-14 and will move.
- **It runs out of input.** A `DataView` read past the end throws `RangeError`,
  which `_Bytes_decode` also turns into `Nothing`.

`canonical` has a third way. Order, minimal varints, defaults written, packing and
map order are not checked by a `fail`. They are checked by re-encoding the
decoded value and comparing with `==` (`Protobuf.Decode` line 142), and a
mismatch returns `Nothing` too.

Every decode in the runtime is one `Bytes.Decode.decode` over the whole input.
Submessages are read inline with a count of bytes left, not as slices. So an
offset seen inside any decoder is already an offset into the caller's input.

### Q16.2 · The plan (option 1)

**In the fork's `core`, `Bytes.Decode`:**

```gren
failWith : String -> Decoder a

decodeWithReason : Decoder a -> Bytes -> Result { offset : Int, reason : String } a
```

- `failWith reason` is a `Decoder`, so it receives the current offset as its
  argument, and throws a sentinel carrying `{ offset, reason }`. The offset costs
  nothing.
- `decodeWithReason` catches it and returns `Err`. For `RangeError` it returns
  `Err { offset = Bytes.length input, reason = "the input ended" }`. The offset
  is where the input ended, not where the read that ran off it began. No read
  gets a bounds check, so a decode that succeeds pays nothing.
- `fail` stays and becomes `failWith "Bytes.Decode.fail"`. `decode` keeps its
  `Maybe` and its signature.

`core`'s own failures use it too: `Bytes.Decode.string` on bytes that are not
UTF-8 becomes `failWith "not UTF-8"` rather than `fail`.

**In `geng/protobuf`**, the error is structured (§Q16.3 answer 1), and a
`canonical` failure names its rule (answer 2):

```gren
type alias Error =
    { offset : Int, rule : Rule }

type Rule
    = InputEnded
    | NotUtf8
    | VarintTooLong
    | LengthOutOfRange
    | TagTooWide
    | FieldNumberZero
    | UnexpectedEndGroup
    | GroupEndMismatch { opened : Int, closed : Int }
    | ReservedWireType Int
    | FieldsOverrunLength
    | PackedOverrunLength
    | TrailingBytes
    | UnknownField { number : Int, wireType : Int }      -- canonical only
    | UnrecognizedEnum Int                               -- canonical only
    | NotCanonical Canonical

type Canonical
    = FieldOutOfOrder { number : Int, after : Int }
    | FieldRepeated Int
    | DefaultWritten Int
    | NonMinimalVarint Int
    | NotPacked Int
    | EmptyPacked Int
    | TwoOneofMembers { first : Int, second : Int }
    | MapOutOfOrder Int
```

The constructors are a sketch, one per §Q16.1 site and one per §Q2 rule. The
session fixes the names and payloads.

- **The bridge.** `core`'s `failWith` carries a `String`, because `core` cannot
  name protobuf's rules. A decoder whose failure type is a parameter
  (`Decoder e a`) would change every `Bytes.Decode` signature, for one consumer.
  So the runtime writes each `Rule` as a reason string through a private
  `ruleToReason`, and turns `decodeWithReason`'s `Err` back with
  `ruleFromReason`. That is total on what the runtime writes, and `core`'s own
  two reasons map to `InputEnded` and `NotUtf8`. A corpus row round-trips every
  constructor. An unrecognized string is a runtime defect, and it is reported as
  one rather than hidden.
- `decode` and `canonical` return `Result Protobuf.Decode.Error a`. That is
  D183's signature changing, and generated code calls neither, so the
  generator's output does not move.
- **Naming the canonical rule.** When the input and its re-encoding differ, a
  diagnosis runs. It never runs on success. It walks the input's fields and the
  re-encoding's fields side by side, from the start of the message that holds
  the first differing byte, and stops at the first field where they part. What
  it finds there names the rule:

  | in the input, at that field | rule |
  |---|---|
  | a field number lower than the one before it | `FieldOutOfOrder` |
  | a singular field's number seen a second time | `FieldRepeated` |
  | a field the re-encoding leaves out, because it holds its default | `DefaultWritten` |
  | the same value, written in more bytes | `NonMinimalVarint` |
  | a repeated scalar written one element per tag | `NotPacked` |
  | a packed field with no elements | `EmptyPacked` |
  | a second member of a `oneof` | `TwoOneofMembers` |
  | map entries whose keys are not ascending | `MapOutOfOrder` |

  The offset is that field's tag in the input. §Q2's example of an unhelpful
  message, "the re-encoding differs at byte 212", becomes `FieldOutOfOrder`
  at the byte where the field starts.

**What holds it:**

- A `core` case, `accept/bytes-decode-reason`, requiring a feature for the new
  API so `stock-gren` skips it. Rows: `failWith` at offset 0, after a read, and
  inside `andThen`; running out of input; `fail`; a success.
- `accept/protobuf-messages`, `protobuf-wire` and `protobuf-edges` change
  their refusal rows from `Nothing` to the `Err` they expect, offset and rule.
  Every canonical row names its §Q2 rule, and one row per `Rule` constructor
  round-trips through the reason string.
  Every expected offset is worked out by hand from the bytes, as their other
  rows were (D68).
- The gates, with `core-golden.py`'s moved digests explained in the commit.
- A timing of a successful decode before and after, on a case large enough to
  see a difference, since the claim that success pays nothing is a claim to
  measure.

### Q16.3 · Settled 2026-09-14, as part of D187

1. **A structured error.** `geng/protobuf`'s `Error` is a `Rule` a caller can
   match on, with the offset. `core`'s reason stays a `String`, bridged as in
   §Q16.2.
2. **`canonical` names the rule**, by §Q16.2's diagnosis, and not only the first
   differing byte.
3. **Not upstream.** `failWith` and `decodeWithReason` are the fork's `core`
   only, and nothing is proposed to `gren-lang/core`.

4. **The `String` bridge** of §Q16.2 is confirmed. The runtime writes each
   `Rule` through `core`'s `String` reason and reads it back, and `core` keeps
   `Decoder a` with no error parameter.

### Q16.4 · As built

**In the fork's `core`**, as §Q16.2 planned: `Bytes.Decode.failWith : String ->
Decoder a` and `decodeWithReason : Decoder a -> Bytes -> Result { offset : Int,
reason : String } a`, with `fail` as `failWith "Bytes.Decode.fail"` and `decode`
unchanged. The kernel's failure is an object carrying the offset and the reason,
and `decode` answers `Nothing` for it as it did for the sentinel. `core`'s own
reasons are four, not two:

| reason | offset |
|---|---|
| `"the input ended"` | the input's length |
| `"not UTF-8"`, from `string` | the string's first byte, because `string` is written against the `Decoder` constructor and can fail at the offset it began |
| `"a negative length"`, from `bytes -1` | where `bytes` was reached. It was a `RangeError` before, so it would have said the input ended |
| `"the stack was exhausted"` | 0, because where it ran out is not known |

The last is §Q14.2's cliff. V8 reports a stack overflow as a `RangeError`, the
same class as a read past the end, and without it a message nested 5,000 deep
would have said `InputEnded`. The kernel tells the two apart by the message
(`/call stack/i`), which is V8's wording. A probe decoding `Edges` nested 5,000
and 100,000 deep answered `StackExhausted` both times. No corpus row holds it,
since where the stack ends is the JIT's business (§Q14.2).

`accept/bytes-decode-reason`, 21 rows, requires the new feature
`bytes-decode-reason`, so `stock-gren` skips it: `failWith` at 0, after a read,
inside `andThen`, two `andThen`s deep and inside a `loop`; the input ending in
four ways, one of them inside a slice that has more bytes after it in its
buffer; `fail`; `string` and `bytes` failing; a slice counting offsets from its
own start; and `decode` still answering `Nothing`. The offsets were worked by
hand, and all 21 rows matched on the first run.

**In `geng/protobuf`**, the error is `Protobuf.Decode.Error = { offset : Int,
rule : Protobuf.Rule.Rule }`, in a new exposed module `Protobuf.Rule`, and
`decode` and `canonical` answer `Result Error a`. Five things differ from
§Q16.2's sketch:

1. **The offset is where the offending thing begins**: a varint's first byte, a
   field's tag, the element or field that crossed a length. A rule is found
   after that thing has been read, so `Protobuf.Wire.failWith` takes how many
   bytes back it began, and writes that count into the reason string beside the
   rule. `Wire.error` subtracts it. The two exceptions are `InputEnded`, at the
   input's length, and `StackExhausted`, at 0.
2. **The rules as built.** §Q16.1's twelve sites split where one site enforced
   more than one rule: a tag is `TagTooWide`, `FieldNumberZero`,
   `UnexpectedEndGroup n` or `ReservedWireType w`. The reserved wire type is now
   checked at the tag in every mode, where before a known field number with wire
   type 6 fell through to the unknown-field path and a `canonical` read would
   have called it an unknown field. Added beside the sketch: `StackExhausted`;
   `Canonical.VarintOutOfRange`, for an `int32` or enum whose high bits are not
   its sign, a `uint32` or `sint32` past 32 bits, and a `bool` other than 0 or 1,
   which re-encode shorter and which none of §Q2's rules named;
   `MapEntryIncomplete`, for an entry missing its key or value, which re-encodes
   longer; `ReencodingDiffers`, for a mismatch no rule explains; and
   `RuntimeDefect String`, for a reason from `core` the runtime does not
   recognize, which §Q16.2 said must be reported rather than hidden.
3. **The diagnosis is a third reading, not a byte walk.** §Q16.2 planned to walk
   the input's fields beside the re-encoding's and name the rule from where they
   part. Written out, that cannot tell two of its rows apart. `08 00` followed by
   `12 01 61` re-encodes without the `08 00` both when field 1 is an
   implicit-presence `int32` holding its default (`DefaultWritten`) and when
   fields 1 and 2 are members of one `oneof` (`TwoOneofMembers`). An `optional`
   field holding 0 is a third reading of the same bytes, and there it is not a
   refusal at all. The bytes do not say which; only the schema does, and the
   runtime did not have it. So `canonical`, when the comparison fails, reads the
   input again in a `Diagnose` mode: `Strict`, plus each rule checked as the
   field is read, knowing what the field is. The comparison still decides, and
   `Diagnose` runs only after it has failed. If `Diagnose` finds nothing, the
   answer is `ReencodingDiffers` at the first byte that differs.
4. **So the decoder has to know `optional` and `oneof`**, and generated code
   changes shape, which §Q16.2 said it would not. `Protobuf.Decode` gains
   `optional`, `field`'s twin for explicit presence, and `oneof : Int -> Field a
   -> Field a`, which marks a member with the index of its `oneof` among the
   message's. `Demo` and `Edges` now write `optional` for `weight` and `level`,
   and `oneof 0` around their members. The generator does not exist yet, so
   this is K5's shape settling before step 5 rather than generated code moving.
   A map entry's key and value read as explicit presence, since both are
   written whatever they hold.
5. **Every constructor that crosses the `String` bridge comes from an input.**
   §Q16.2 planned a row per constructor round-tripping through the reason
   string, which would need the bridge exposed. Instead every constructor that
   `failWith` writes is produced by a corpus row from real bytes, which runs the
   bridge in both directions and checks the offset besides. `StackExhausted`
   and `ReencodingDiffers` do not cross the bridge and are reached only by the
   probe below; `RuntimeDefect` is unreachable by construction.

**What holds it.** The three cases' refusal rows now print the error, and each
offset was worked by hand from the bytes (D68):

| case | rows | refusals naming offset and rule | rows added |
|---|---|---|---|
| `accept/protobuf-wire` | 57 | 7 | 0 |
| `accept/protobuf-messages` | 67 | 33 | 13 |
| `accept/protobuf-edges` | 107 | 23 | 4 |

The new rows are the constructors the old rows did not reach: a tag past 32
bits, a submessage's field overrunning it, a message, a packed field and a
`oneof` member each written twice, an empty string written, a default after
another field, a length in two bytes, an enum and an `int32` whose high bits are
not their sign, a `bool` of 2, a map key twice, an entry with no value, an
entry's value before its key, a packed field overrunning its length with input
after it, and a `oneof`'s message then its scalar. Every expected offset
matched the first run. One expected line did not, and it was not a protobuf
row: an edit that turned the rows' `Just` into `Ok` also caught a
`Bytes.Decode.decode` row that still answers `Just`.

**A successful decode costs under 1% more.** `bench/protobuf-decode` reads a
185,012-byte `Demo` message. Four builds at 60 rounds, run interleaved seven
times, medians less the 0.145 s of everything else:

| build | `core` | runtime | `decode` | `canonical` |
|---|---|---|---|---|
| A | before | before | 2.755 s | 6.085 s |
| B | D187 | before | 2.745 s | 6.025 s |
| C | D187 | before, with `unknown` made lazy | 2.605 s | 6.055 s |
| D | D187 | D187 | 2.625 s | 6.105 s |

The spread within a build was about ±0.05 s and ±0.1 s. `core`'s addition
costs nothing measurable (A to B), and the runtime's under 1% (C to D).

**The first build of the runtime cost 5%**, and measuring it is what found why.
In `fields`, the unknown-field branch was a `let` value, so it was built for
every field, known or not. In `Strict` mode it had been the constant
`Bytes.Decode.fail`; with D187 it was a `failWith` that formatted the rule into
a string, once per field. It is a function now. That also stopped `Conforming`
mode building a `decodeUnknown` per field, which it had done since §Q13, and is
why C and D are 5% faster than A.

**A signalling NaN does not survive.** A probe gave `canonical` a `float` field
holding `0x7F800001`, the smallest signalling NaN. It answered
`ReencodingDiffers` at offset 3, the float's third byte: decoded and written
again, the value is `0x7FC00001`, with the quiet bit set on its way through the
JavaScript number `Float32.fromBits` returns. So `canonical` refuses a valid
message, and a read-modify-write changes a float's bits. A `double` holding
`0x7FF0000000000001` came back unchanged. ECMAScript leaves a NaN's bits to the
implementation, so no corpus row pins it and there is nothing to report
upstream. It is registered (`open-items.md`) as a question for D2's `Float32` on
JS. It is also the first input found that reaches `ReencodingDiffers`, which is
what that constructor is for.


**The gates.** All seven pass. `run.py` has 495 case-runs: 417 pass, 19 diverge
as recorded, 59 skip. `core-golden.py` checks 76 items, and what moved is
explained by the change. Four digests in `deps.sha256`: `Bytes.Decode`,
`Protobuf.Decode` and `Protobuf.Wire`, which D187 edited, and the new
`Protobuf.Rule`. The Core of the three protobuf cases' modules, whose rows and
schemas changed. Every link summary's `fields` count went up by one, because
`reason` is a record field `core` did not have, and the three `Bytes` cases that
link `Bytes.Decode` gained a binding, `failWith`. `cache.py` checks 75 with no
failures. `wire.py`'s reports count 149 modules where they counted 147: `Protobuf.Rule`
and the new case's module.

## Q17 · Step 4 · The `.proto` reader — **DONE, 2026-09-14 (D188)**

`geng protobuf` reads proto3 files. It parses each one, checks it, and prints
every refusal as `file:line:column: reason`. With `--describe` it prints what
the file declares instead, every type name resolved, one declaration a line.
Nothing is generated yet; that is step 5, and `geng protobuf FILE` without the
flag says so.

It is in the Gren front end, as D185 put it, in six modules:

| module | lines | what it is |
|---|---|---|
| `Proto.Lexer` | 502 | tokens: identifiers, the three integer bases, floats, strings in either quote with C's escapes, both comments |
| `Proto.Syntax` | 204 | the file as written, every node with its position |
| `Proto.Parser` | 1,004 | tokens into `Proto.Syntax`, stopping at the first syntax error |
| `Proto.Check` | 1,765 | the rules, name resolution, and the schema built once nothing is wrong |
| `Proto.Schema` | 286 | the checked file, which step 5 generates from, and `describe` |
| `Terminal.Protobuf` | 104 | the subcommand: read, parse, check, print |

The parser is written over an array of tokens rather than `String.Parser`,
which §Q5 expected. A hand parser over tokens can say `expected \`;\` after the
field \`x\`, found \`}\`` without a `Problem` type per production, and a loop over
tokens is a self tail call that a long message does not grow the stack for.
The lexer counts columns in codepoints; `protoc` moves a tab to the next
multiple of eight, so the two differ on a line with a tab before the error.

### Q17.1 · What it accepts, and what it refuses

It accepts proto3 as the language specification gives it: messages nested to
any depth, enums, `optional`, `oneof`, `map` (D186), `reserved` numbers, ranges
and names, adjacent strings, and the options `descriptor.proto` declares for
each kind of declaration. An option that does not change the bytes on the wire
is checked for its kind (`true` or `false`, a string, one of an enum's names)
and ignored.

**What `protoc` refuses, it refuses**, in Geng's own words. Every check here was
put to `protoc` 35.1 once, as a file breaking that one rule alone
(`scripts/protobuf-survey/parser/rules.py`, 37 rules, all refused): a field
number that is 0, past 2^29 - 1, in 19000–19999, used twice (a `oneof` member
included) or reserved; reserved ranges that run backwards or overlap, and a name
reserved twice or used; `required`, groups and `extensions`; a `oneof` that is
empty, holds a label or holds a map; a map key that is a float, `bytes`, an enum
or a message; two fields with one JSON name; an enum that is empty, does not
start at 0, gives one number two names, uses a reserved number or name, or holds
a value past `int32`; two enum values that are one name once the enum's name is
stripped from their front; a name declared twice in a scope, with an enum's
values in the scope around it; a map's entry message colliding with a nested
message; a type name that names nothing, or names a field or a package; an
unknown option, an option set twice, an option given the wrong kind of value, a
custom option, `features`, `packed` on a field that cannot be packed, `default`,
`map_entry`; and two `package` statements.

**Name resolution is `protoc`'s.** A relative name's first part is looked up
from the field's message outward, and at each scope a part that is not a
message, an enum or a package is passed over. When the first part is found, the
rest of the name must be under it, and the search does not go on. So `A.B` in a
message that declares its own `A` is not declared, even when a top-level `A.B`
exists. The refusal names what `A` was found as and where the name was looked
for, as `protoc`'s does. `corpus/proto/accept/names.proto` holds the cases that
succeed, and `reject/types.proto` the ones that do not.

**What `geng protobuf` does not read yet, it refuses as not supported**, which
`protoc` accepts:

| construct | why | decided by |
|---|---|---|
| no `syntax`, `syntax = "proto2"`, `edition` | proto3 only | D178 |
| `service`, `extend` | messages and enums only | D178 |
| `import`, a custom option, `weak` | one file on its own | D186 |
| `packed = false` | the encoder packs every repeated number (D181) | D188 |
| `allow_alias = true` | an enum number with two names needs a rule for which constructor it decodes to (D176) | D188 |

**D188** is the last two rows. Both change what generated code must do on the
wire, and neither is in `v5.proto` or needed by M2, so M1b's reader refuses them
with a reason rather than generating code that ignores them. Refusing is also
the form that can be relaxed later without a generated module changing under
its users. Each is registered (`open-items.md`).

### Q17.2 · How it is held

**`harness/proto.py`, the eighth gate.** `corpus/proto/accept/` has 4 files and
`corpus/proto/reject/` 21, each beside an authored `.expected` (D68): an
accepted file's `--describe` output, or a refused file's refusals, 65 lines in
all. Every file's first line says whether `protoc` accepts it, and three
refused files (`no-syntax`, `proto2`, `edition`) are ones it does.
`schema/geng/core/v5.proto` must be accepted too.

| file | holds |
|---|---|
| `accept/demo`, `accept/edges` | the schemas `Demo` and `Edges` were written by hand for (§Q13, §Q14) |
| `accept/names` | scoping: a three-part package, names relative to each scope, a leading `.`, a field named like a message, two enums called `State` |
| `accept/lexical` | both comments, adjacent strings, `\x` and `\u` escapes, hexadecimal and octal numbers, a tab, empty statements, options of each kind, reserved ranges to `max`, negative enum values to `-2^31`, every map key type |
| `reject/` 10 files | one syntax error each: an unclosed string, comment and message; a bad escape; a number running into a name; `09`; a stray character; a missing `;`; a labelled map; a negative field number |
| `reject/` 11 files | the check's refusals by theme: syntax, file statements, duplicates, types, numbers, fields, enums, options |

Every expectation was worked out by hand before the first run, and **all 25
files matched on it.** Working the expectations out found two defects in the
messages first, and they were fixed before a line of expected output was
written: a duplicate enum value was "as a enum value", and the resolution hint
suggested `.A.B` where a package makes the top-level name `.p.A.B`.

**Checked once against `protoc`.** `./harness/proto.py --protoc` agrees with
every file's first line, and `scripts/protobuf-survey/parser/describe.py`, which
writes `--describe`'s format from `protoc`'s own `FileDescriptorProto`, gives
each accepted file's `.expected` exactly. On `v5.proto` the two descriptions are
identical: 51 messages, 6 enums, 171 fields, every type resolved to the same
full name. Reading it takes 0.08 s for the whole command.

### Q17.3 · Not done, and why

- **Names after mangling.** D182 refuses a collision between Geng names, and
  K5's mangling is step 5's; the only name-collision rule here is `protoc`'s
  JSON one. So `foo_bar` beside `FooBar` is accepted now, and step 5 decides.
- **A second syntax error.** The parser stops at the first. `Proto.Check`
  reports everything it finds.
- **Synthetic `oneof` names.** `protoc` gives each `optional` field a hidden
  `oneof` named `_field`, and renames it when a real `oneof` has that name.
  Nothing here needs the hidden name, so no rule about it is checked.

**The gates.** All eight pass, in 550 s. The front end's bundle changed, and
`fmt.py` and `repl.py`, which drive it, are unchanged by that; they were run
again after the last edit to the parser's exports. Nothing in the corpus, the
Core goldens or the wire reports moved, since no Geng program uses the new
modules.

## Q18 · Step 5 · The generator, first run on `v5.proto` — **DONE, 2026-09-14 (D189, D190)**

*D189 and D190 reviewed and accepted by Gilbert on 2026-09-14.*

`geng protobuf FILE` writes a Geng module. §Q6's gate 1 holds: the module
generated from `v5.proto` decodes all 149 distinct corpus modules, writes each
back byte for byte, and `canonical` accepts every one. It also gives every file of
`wire.py`'s authored table the answer written down for it beforehand. Both held
on the first run. What is left of M2's reader is the Core layer, step 6.

**In the front end** (D185):

| module | lines | what it is |
|---|---|---|
| `Proto.Generate` | 1,166 | K5's mangling, D182's refusals, and the module's source |
| `Terminal.Protobuf` | 194, was 104 | `--output` and `--proto-path`, and writing the file |
| `Proto.Schema`, `Proto.Check` | +23 | a position on every message, enum, `oneof`, field and enum value, so a refusal can point at a declaration |

**D190** is the command line. `geng protobuf --output=DIR [--proto-path=DIR]
FILE...` writes each file's module under `DIR` at the path its name gives it.
The module name comes from the file's path below `--proto-path`, as `protoc`'s
`--proto_path` does, and the current directory stands in when it is not given,
as it does for `protoc`. So `geng protobuf --proto-path=schema --output=src
schema/geng/core/v5.proto` writes `src/Geng/Core/V5.gren`. A file that is not
below the proto path is refused rather than named some other way. Both paths
are resolved against the current directory, `.` and `..` included, so a
relative and an absolute path to one file name one module. `--output`
is required, since there is no directory a module belongs in by default.
`--describe` still prints the schema and writes nothing.

### Q18.1 · The shape: `Demo` and `Edges`, then `geng fmt`'s layout

§Q13 and §Q14 wrote `Demo` and `Edges` by hand in K5's shape, to be what the
generator writes. They were fixed before a line of the generator existed, so
they were its expectation (D68). The generator follows them in every choice K5
leaves open. Top-level enums come before messages, and inside a message its
enums come before its messages, which is `Proto.Schema`'s order. A declaration's
types precede its values. A record lists fields in declaration order, with a
`oneof` where its first member is. The encoder lists fields by number.

**On its first run, the generated `Demo` and `Edges` differed from the
hand-written ones in two places.** One was the doc comment, since the
hand-written files explained themselves and a generated one says only where it
came from. The other was `defaultShape_Point`, which the hand-written `Demo`
put on one line. Every declaration, name, type and expression matched.

**D189: generated code is `geng fmt`'s fixed point.** Run over the generated
modules, `geng fmt` changed two things: every exposing list, and every record or
list with one entry. It sorts an exposing list with one name a line, where the
hand-written files grouped them by declaration, and it puts a one-entry record or
list on one line. A project whose CI runs `geng fmt --check` over `src/` would
fail on a module it did not write and must not edit. So the generator writes
that layout. `Demo` and `Edges` in the corpus are now its output, and what
their doc comments explained moved to their `Case.gren` and `.proto` files.
`proto.py` runs `geng fmt --check` over everything it generates, `v5.proto`'s
3,771 lines included.

**Gren refuses a negative pattern**, measured: `-1 ->` in a `when` is "It is not
possible to pattern match on negative numbers at this time". So an enum decoder
matches its non-negative values in the `when` and tests the negative ones with
`if` in the wildcard branch. `corpus/proto/accept/lexical.proto`'s `Signs` has
`-1` and `-2^31`. A probe wrote each value and read it back, and all four came
back, plus `Signs_Unrecognized -2`.

### Q18.2 · What it refuses (D182)

A name that mangles to what another declaration's name mangles to is refused,
and so is a name that mangles to something that is not a Geng name. The
refusal is at the second declaration and names the first. There are four
namespaces: types, which are messages, enums and `oneof`s; constructors, which
are messages, enum values, the constructor for numbers an enum does not name,
and `oneof` members; each message's record fields; and the values, which follow
from the types.

| file | refusals | holds |
|---|---|---|
| `reject/mangling` | 10 | a nested message against a `oneof` member (`Shape_Point`) and against a `oneof` (`Outer_Inner`); `foo_bar` against `FooBar`; `COLOR_RED` against a message `ColorRed`; a nested enum value against a `oneof` member (`Expr_Lit`); a `oneof` against a field (`fooBar`); two enums whose names differ in case, colliding as types, as values and as unrecognized-number constructors |
| `reject/unnamed` | 5 | a message `_9Lives`, fields `_` and `__2`, an enum value `_1`, a `oneof` `_3` |
| `reject/nothing` | 1 | a file declaring no message and no enum, which has no module to generate |

`protoc` accepts all three, and each says so on its first line. The refusals
were written before the first run. **Two of them were wrong**, and the
generator was right. They expected a top-level message `Outer_Inner` to collide
with the nested `Outer.Inner`, and a message `Level_Unrecognized` with enum
`Level`'s unrecognized-number constructor. K5 capitalizes every `_`-separated
part, so those names become `OuterInner` and `LevelUnrecognized`. An underscore
in a Geng type name only ever means nesting, which is why K5 wrote the rule
that way. Those two cases were replaced with collisions K5 does allow, and the
replacements matched.

`proto.py` now runs a refused file as a user generates it, with `--output`
rather than `--describe`, so the reader's refusals and these come out the same
way. The reader's 25 expectations did not change.

### Q18.3 · Gate 1: Core through the generated codec

`harness/wire.py` has a sixth check. It generates `v5.proto`'s module, compiles
it with `harness/wire-codec/Main.gren` on `geng-hs`, and runs it over every
distinct module check 1 decoded and every file of check 3. For each file, the
program prints what a plain `decode` makes of the bytes after the header
(`round-trip`, `re-encoding differs`, or the refusal) and what `canonical` says.

**All 149 distinct modules round-trip and are canonical**, on the first run.

**Check 3's files split the way §Q2's table said they would.** `GENG_SAYS` in
`wire.py` holds the expected answer for all 23 files, offsets included. They were
worked from the bytes before the program ran, and every one matched:

| §Q2's layer | files | what the generated codec says |
|---|---|---|
| the header | `bad-magic`, `future-version`, `non-minimal-varint` | `header`, and nothing else is tried |
| U | `unknown-field`, `wrong-wire-type` | a plain decode keeps the field and writes the same bytes back; `canonical` refuses `UnknownField` at the tag |
| R | `out-of-order`, `repeated-singular`, `present-with-default`, `unpacked-repeated-scalar`, `empty-packed-field` | the re-encoding differs; `canonical` names `FieldOutOfOrder`, `FieldRepeated`, `DefaultWritten`, `NotPacked` and `EmptyPacked` at the offending tag |
| D | `truncated-submessage` | both refuse, `InputEnded` at byte 13 |
| S, and the Haskell-only four | `missing-required`, the six table files, `index-past-the-table`, `name-index-past-the-table`, `type-index-past-the-table`, `span-delta-before-the-file`, and the valid minimum | round-trip and canonical: only the Core layer can refuse them |

`wrong-wire-type` names `UnknownField { number = 4, wireType = 0 }`. A known
field number with the wrong wire type counts as an unknown field (§Q13 item 5),
which is the Haskell reader's "wrong wire type" said the conforming way.

**Speed**, at last on something large enough (§Q13 left it unmeasured). Five
decodes of the 149 modules, 1,259,112 bytes after their headers, three runs
each:

| reader | time |
|---|---|
| generated, `--optimize` | 2.014–2.024 s |
| generated, dev | 2.159–2.176 s |
| `wire.py`'s Python decoder, same files | 4.02–4.07 s |

That is about 3.1 MB/s. §Q4's schema-free walker read 5.3 MB/s and built
nothing. The Python row is not like for like: `wire.py` also takes its census and
checks the tables' invariants. `canonical` was not timed here. §Q16.4 measured it
at about 2.3 times a decode on `Demo`.

### Q18.4 · Not done, and why

- **The Core layer** (§Q8 step 6): the header beyond magic and version, the
  required submessages, a `oneof` with no member, and the three tables' order
  and indices. It is `Core.Wire.Decode`'s non-protobuf half, written by hand
  over the generated types, and it is what turns check 6's twelve accepted files
  into refusals.
- **Paths are not in the corpus**, since `proto.py` runs each file from its own
  directory. They were checked by hand, seven ways: a relative, an absolute and
  a `..` path to a file below the current directory, a proto path with `./` and a
  trailing `/`, an absolute proto path with a relative file and the reverse, and
  two files outside their proto path, which are refused. The first build
  compared the paths as written and refused the absolute one; the check found
  that, and it was fixed before this was written.
- **`import`**, still refused (D186), and with it more than one module per run
  that refer to each other. User schemas are step 7.

**The gates.** All eight pass, in 551 s. `run.py` has 495 case-runs: 417 pass,
19 diverge as recorded, 59 skip. `proto.py` checks 31 where it checked 26: three
new refused files, and the `fmt` and compile checks. `core-golden.py` checks 76
and no digest moved. The regenerated `Demo` and `Edges` differ from the
hand-written ones only in their doc comments and layout, which Core does not
carry. `wire.py`'s `SIZES.txt` moved by one byte in 1,259,112: `Demo`'s layout
moved its span deltas, and a delta is a varint whose length depends on the
number.

## Q19 · Step 6 · Core's reader in Geng — **DONE, 2026-09-14 (D191)**

*D191 reviewed and accepted by Gilbert on 2026-09-14. The review's question about
the version's ten-byte limit found a defect in the Haskell reader, §Q19.2.*

`Geng.Core.Wire.read : Bytes -> Result Error V5.Module` reads a `.corepb` the
way the fork's `Core.Wire.read` does. It checks the header, runs `canonical`, and
then checks every rule `Core.Wire.Decode` enforces that no `.proto` can state. On
the corpus it reads all 149 distinct modules, and it refuses all 34 malformed
files that `wire.py` authors, the Haskell-only ones included. With it, M2 has a
Geng reader of Core.

**D191** is its shape, and it has three parts:

- **A check over the generated types, not a Core AST.** `read` gives back the
  `Geng.Core.V5.Module` that `canonical` decoded, with every index still an
  index. What it promises is that every index finds an entry, every required
  thing is present, and every span resolves. What Core becomes as a Geng value
  (resolved names, absolute spans, a tree the BEAM backend walks) is M2's
  design, and it should be settled against what that backend needs, not
  guessed here. *__Settled, D381__ (`m2-seam.md` §DS6.8, 2026-09-19):
  `Geng.Core` is that value and `read` gives one back rather than the
  generated one, because the Core layer resolves every index in order to check
  it and a second traversal could drift from the first. `Geng.Core.Wire.write`
  is the other direction and rebuilds D92–D94's tables and D95's deltas from
  the content.*
- **A package, `geng/core-wire`**, in `packages/core-wire`. It holds
  `Geng.Core.V5`, generated from `v5.proto` and checked in, and
  `Geng.Core.Wire`. A Geng program depends on it the way it depends on
  `geng/protobuf`. `v5.proto` names the file with `// generates:`, so
  `proto.py` fails if the checked-in module is not what the generator writes.
  Only `wire.py`'s codec shell has it. In `run.py`'s `LOCAL_PACKAGES` it was
  compiled into every case's workspace and moved `core-golden.py`'s
  `deps.sha256` for a package no case imports, so it came out again.
- **A Core-layer refusal names a path, not a byte.** The generated values
  carry no offsets, so where a Haskell error says `byte 41 at
  Module.instances.InstanceDecl.methods…`, the Geng one says
  `instances[0].methods[0].body.node.crash: TodoWithoutMessage`. The path has
  proto field names and each repeated element's position from 0. A oneof
  appears under its own name. The error is structured, as D187's is:
  `Error = Header Header | Protobuf Protobuf.Decode.Error | Core { path, rule }`,
  with 13 `Rule` constructors and 5 `Header` ones. A header or protobuf
  refusal keeps its offset, counted from the start of the file.

**The checks** are `Core.Wire.Decode`'s, in its reading order, so on a file
with one fault both readers stop at the same thing:

| rule | where the Haskell reader has it |
|---|---|
| header: magic, a minimal varint version, version 5 | `Core.Wire.decode`, `readVarint` |
| a required submessage is present (`Missing`) | `msg` |
| a `oneof` has a member (`NoMember`) | `oneof` |
| a name or type field is not 0 (`NoIndex`) | `qual`, `typ`, `resolveQual 0`, `resolveType 0` |
| an index finds its entry, a type-table entry only earlier ones (`PastTheTable`) | `resolve`, `resolveQual`, `resolveType`, `typeTable` |
| the string table has no empty entry and is ascending | `withTable` |
| the name and type tables are in D93's and D94's order; the file table in key order | `withQualTable`, `withTypeTable`, `fileTable` |
| every span coordinate resolves to 0 … 2^32 − 1 (`NotAPosition`) | `coord` |
| `Main`, `Manager`, `Crash`: C19's, C17's and the crash kind's presence rules | `mainP`, `managerP`, `crashP` |
| `EPrim.op` names a primitive (`NoSuchPrim`) | `primP`; 158 is `tests/Core/PrimSpec.hs`'s length |

D94's order is stated a second time, from `typeSortKey`, over the indices
themselves. Because each table is strictly ascending, an index and its content
determine each other, so the order over indices is the order over content.

**How it is held.** `wire.py`'s sixth check now prints three answers per file:
plain decode, `canonical`, and `read`. It builds `harness/wire-codec` against
the package instead of generating a module on the fly. Check 3's table grew
by twelve files, one for each Core rule it had no file for. They are
`header-ended`, `oneof-no-member`, `name-index-zero`, `type-index-zero`,
`missing-submessage`, `file-table-out-of-order`, `program-without-flags`,
`flags-without-program`, `manager-map-for-wrong-kind`, `todo-without-message`,
`message-without-todo` and `no-such-prim`. The Haskell reader refuses each with
the message the table names. The Python reader refuses three and is marked
`HASKELL_ONLY` for the other nine, as its four older files are, for D92's reason.
Every expectation, for all 35 files, was worked from the bytes before the
program ran:

| | files | `canonical` refuses | `read` refuses |
|---|---|---|---|
| §Q18's table | 23 | 11 | 22, all but the valid minimum |
| added here | 12 | 1, `header-ended` | 12 |

**31 of the first 33 expectations matched on the first run; the two added
after that matched too.** The two misses were mine. A oneof's name is in the
path, as `body.node.crash` shows and as `oneof-no-member`'s own expectation
(`types[0].type: NoMember`) had it. The expectations for `name-index-zero` and
`type-table-forward-reference` left it out inside the type table. The program
said `types[0].type.con.name` and `types[0].type.fun.result`, and the
expectations were corrected to that.

Two `Rule`s are reached by only one of their variants. `NotAPosition` is reached
for `span_start_row` only, and `MapNotForKind` for `cmd_map` only. `VersionTooLong`
had no file, because the Haskell reader had no ten-byte limit on the version.
This section first called that difference harmless, and it was not (§Q19.2).

**Cost.** The same 149 modules as §Q18.3, five passes, `--optimize`, three runs:

| | time |
|---|---|
| `decode` | 2.005–2.023 s |
| `canonical` | 4.599–4.618 s |
| `read`: header, `canonical`, the Core layer | 5.220–5.255 s |

So the Core layer costs about 0.63 s in five passes, 12% of a read, and a read
is 2.6 times a plain decode. Most of that is `canonical`'s re-encode and compare.
The Haskell reader was not timed beside it, since its hook, `GENG_WIRE_READ`,
starts a process per file.

**Found on the way: a package summary of 80 characters or more crashes the
backend.** The first `gren.json` for `geng/core-wire` had a long summary. The
front end accepted it, and the backend died with `DecodeProblem` and 1.3 MB of
the request it could not decode. Stock 0.6.6 does the same, and it is
already open upstream as [compiler#380](https://github.com/gren-lang/compiler/issues/380),
so there is no new report.

### Q19.1 · Not done, and why

- **A Core AST in Geng**, and the resolution of indices and spans that would
  build it. That is M2's (D191). *Done at M2: D381, `m2-seam.md` §DS6.8.*
- **Semantic well-formedness**: an `EJump` in tail position naming a join in
  scope, a saturated `EPrim` with its arity, a `Ctor` tag within its data
  declaration. The Haskell reader does not check them either. They are the
  Core linter's (`core.md`), not the wire format's.
- **User schemas** (§Q8 step 7) and **the conformance runner** (step 8).

**The gates.** All eight pass, in 632 s. `wire.py` reads 149 distinct modules and
34 of the 35 authored files are refused by `read`, and its reports did not move.
`core-golden.py` checks 76 and no digest moved. `proto.py` checks 31, and
`schema/geng/core/v5.proto`'s row now also compares the checked-in `V5.gren`.
The Haskell code is unchanged, so the fork has no commit for this step.

### Q19.2 · The Haskell reader took three encodings of one header

§Q19 first said the Haskell reader "reads any length" of version varint and
that it did not matter. Asked why the Geng reader stops at ten bytes, the
answer was in `Core/Wire.hs`. `readVarint` computes `acc + byte * 2 ^ shift` in a
`Word64`, and `2 ^ shift` is 0 from bit 64 on. Measured through `GENG_WIRE_READ`,
each of these read as version 5 and was accepted:

| version bytes | before | now |
|---|---|---|
| `05` | accepted | accepted |
| `85 80 80 80 80 80 80 80 80 80 01`: a 1 at bit 70 | accepted, as version 5 | "the schema version's varint is longer than ten bytes" |
| `85 80 80 80 80 80 80 80 80 02`: a 2 at bit 63 | accepted, as version 5 | "the schema version's varint overflows 64 bits" |

That is three encodings of one header, which C10's profile exists to rule out.
It is the fork's own code, so there is nothing to report upstream. The reader
inside messages, `Core.Wire.Decode.varint`, always had both checks. The header's
reader was written separately and missed them. Its comment says a hand-written
second reader is where a rule gets forgotten, and it had already needed rule 2
added once.

**The fix** gives `readVarint` `Decode.varint`'s two checks, in its words, at the
varint's first byte. **What holds it**: two files join `wire.py`'s table,
`version-eleven-bytes` and `version-overflows`, marked `BOTH`. The Python reader
refuses the first as too long. It refuses the second as version
18,446,744,073,709,551,621, since Python's integers do not wrap: right to refuse,
for its own reason. `Geng.Core.Wire.read` answers `VersionTooLong` to both, which
is now reached. `wire.py`'s table has 37 files. All eight gates pass, in 649 s, and no golden moved.
