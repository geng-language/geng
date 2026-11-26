# The Core wire format

Status: **brief, written 2026-09-06. Nothing is built.** §B1–§B14 are what is
proposed and are meant to be left as written once the proposals in §B14 are
taken; what happens then goes below them, the way `m1a-c-spike.md` §X12 does.

C10's serializer is **M1a's last unbuilt deliverable**. `DESIGN.md`'s M1a is
"define typed Core, lower `Canonical` → Core, **serialize it**, and re-target
the JS backend onto Core"; the lowering is done, the backend reads Core, the
Core → C spike is built, and this is the remaining verb.

Governing decisions: **C10** (a versioned `.proto`, a pinned canonical encoding
profile, and a serializer conformance test), **C11** (the golden test compares
pre-pass Core), **D1** and `DESIGN.md` §8 (byte-identical Core is the gate for
the whole self-hosting plan), **K5** (`geng protobuf` at M1b generates the Geng
side from this same `.proto`), **C5** (every node carries a span), **C6** and
**C14** (the orders that make Core reproducible), **D2** (`Int` becomes 32-bit
at M1b, which moves a `Literal` constructor).

**What the deliverable is.** Not "Core can be written to a file" — Core can
already be written to a file, as text, and `harness/core-golden.py` pins 20 of
them. It is **a format that two independently written frontends can be held to
byte-for-byte**, because that comparison is the only machine-checkable oracle
M4's self-hosting port has. Everything below is chosen to keep that property
reachable by a frontend nobody has written yet.

---

## B1 · What C10 already decided, and the two words it left open

C10 is decided and this brief does not reopen it. It fixes:

- a versioned `.proto` schema, one definition serving the Haskell frontend, the
  Geng passes and backends, and any later Rust component;
- seven canonical-encoding rules — ascending tag order, minimal varints, packed
  repeated scalars, no `map` fields, absent rather than present-with-default,
  unknown fields a hard error, no `Any` and no extensions;
- a conformance test asserting that the Haskell and Geng serializers produce
  byte-identical output for the whole corpus.

What it does not say is **who writes the encoder** and **what the message
graph looks like**. Those are §B4 and §B6, and they are the two that cost
something.

It also, read carefully, contains a contradiction with itself that §B5 has to
resolve. `Core.Pretty`'s header says "It is __not__ the golden-test artifact.
That is the serialized form (C10), byte-compared" — but `harness/core-golden.py`
already exists, already byte-compares, and compares *text*. One of the two is
wrong about what the goldens are for.

## B2 · What is on disk

`Core.AST` is 543 lines and complete: 21 expression nodes, 7 pattern forms, 9
literal constructors, 5 type forms, and eight declaration types —
`DataDecl`, `Ctor`, `ClassDecl`, `InstanceDecl`, `Manager`, `Port`,
`Converter` and `Main`. C17, C18 and C19 each added one of the last four during
§J13–§J14, which is why the register's note on C10 says the `.proto` must carry
`Port`, `PortFlow`, `Converter`, `Manager` **and `Main`**: they were decided
after C10 was written.

Two things are already done that would otherwise be part of this work.

**The primitive codes are pinned.** `Core.Prim` has `allPrims`, `primCode` and
`primFromCode`, and its comment already says what a wire format needs it to
say: "Every primitive, in the order that defines their wire codes. __Append
only.__ A primitive's code is its index here, so inserting one in the middle
renumbers everything after it and silently reinterprets every previously
serialized module." So `EPrim` costs one varint and no schema surface.

**The orders are specified.** C14 fixes the order of a list of bindings and
`Core.Order` implements it; C6 fixes naming; `docs/m1a-determinism.md` is the
audit and `harness/core-golden.py` is its regression net. A wire format
inherits all of that: it serializes a list in the order the list is in, and the
list is in a specified order already. **The wire format adds no ordering
question except the ones it introduces itself**, which is §B6's tables.

One thing is *not* done and is the reason to be careful about what gets pinned:
**`Core.Lower.Expression` emits no `EPrim`, `ETyLam`, `ETyApp`, `EWitLam` or
`EWitApp` today** (D81 keeps `@prim` out of M1a; specialization is M1b's). Five
of the 21 expression nodes have no producer, so the corpus cannot exercise
them and a round-trip gate will not cover them. §B12 says what to do about it.

## B3 · What was measured, 2026-09-06

One corpus program — `accept/pattern-shapes` staged the way `run.py` stages it,
compiled to JavaScript with `GENG_DUMP_PROGRAM_CORE` set — is **48 modules**
and **530,761 bytes** of text Core.

That number is the floor and not the estimate, because the text dump elides the
two things every node carries. `Core.Pretty`'s `defaultOptions` sets
`_showTypes = False` and `_showSpans = False`, in its own words because "every
node carries one, so printing them all turns a readable dump into a wall". The
wire format has no such option: C5 is explicit that every node carries a span,
and C2 that every node carries a type.

**About 15,000 expression nodes.** 16,608 indented lines across the 48 modules,
1,432 of which are structural (a `.field`, an `of`, a fallback arm, a comment),
leaves 15,176 — near enough one node per line, since `Core.Pretty` starts every
expression on its own line.

**A qualified name appears six times for each distinct one.** In the largest
module, `String.Parser.Advanced`, 985 qualified-name occurrences and 151
distinct; in `Dict`, 433 and 66. That is in the dump *with types elided* — a
`QualName` in a type is not counted, and `TCon` is the common type form.

**A `QualName` is four strings.** `ModuleName.Canonical` is a `Pkg.Name` and a
module name, and `Pkg.Name` is an author and a project. So
`gren-lang/core:Basics.add` written out is `gren-lang`, `core`, `Basics`,
`add` — about 30 bytes with four length prefixes, and it is the *smallest*
thing a type can be.

**The estimate, stated as an estimate.** 15,000 nodes × a type written inline
is the dominant term in the file and nothing else comes close: at ~35 bytes for
the cheapest possible type and more for anything with an argument, per-node
types alone are on the order of 500 KB to 1 MB for a program whose entire
type-elided text dump is 530 KB. Spans are ~5 varints each, call it 90 KB, and
they are not the problem. **This is arithmetic, not a measurement, and §B12
makes measuring it part of the deliverable** — the encoder must be able to run
with interning off so that the ratio is a number in a file rather than a
sentence here.

## B4 · The schema is protobuf; the codec is ours

**Proposal: the `.proto` is the schema of record, and the encoder and decoder
are hand-written in each language against it.** This is not a retreat from
C10 — the bytes on disk are protobuf and any protobuf tool can read them — and
it is not chosen for packaging convenience. It is forced by rule 6.

**Rule 6 contradicts the proto3 specification.** "Unknown fields are a hard
error on read, not preserved" is the opposite of what a conforming proto3
implementation does: preserving unknown fields is required behaviour, and it is
required *because* it is what makes schema evolution work in a world of mixed
versions. A conforming library cannot be configured to violate its own
specification, and a library that could would not be worth depending on. So the
reader is ours whatever else happens.

Rules 1 and 2 are the same shape from the other side. Ascending tag order and
minimal varints are what every sane writer happens to do and what no reader
*checks*; the profile's value is that a violation is caught, and catching it is
reader-side work no library offers.

The rest is corroboration rather than argument:

- The fork's toolchain is `ghc`, `cabal-install`, `nodejs` and `ormolu`
  (`devbox.json`). Every Haskell protobuf library worth using — `proto-lens`,
  `proto3-suite` — needs `protoc` and a code-generation step in the build.
  That is a new binary in the toolchain and a generated-source stage in a cabal
  file that currently has neither.
- There is precedent inside the compiler: `.greni` is hand-written `binary`
  instances, and `Data.Utf8` already carries its own `putUnder256` /
  `getVeryLong` pair.
- The profile is small. Varint, tag, length-delimited, fixed64 — the primitives
  are on the order of 120 lines, and the C10 rules are then properties of a
  hundred-line `Core/Wire/Encode.hs` rather than a configuration nobody can
  check.

**What this costs, and it is real.** K5 ships `geng protobuf` at M1b, which
generates a Geng codec from a `.proto` — so at M1b there will be a *generated*
Geng reader and a *hand-written* Haskell reader for the same schema, and C10's
conformance test is exactly the thing that catches them disagreeing. That is
the intended shape, not an accident: **the generator's output must satisfy the
profile too**, which makes the profile a constraint on K5 and is worth writing
into `packaging.md` when this lands.

*Amended 2026-09-13 by D175 (`m1b-protobuf.md` §Q2, §Q12). "Satisfy the
profile" is true of the generator's **encoder** and not of its **decoder**. An
ordinary proto3 writer already writes the profile for a schema without maps, so
the encoder needs nothing special. The decoder is an ordinary proto3 reader:
it keeps unknown fields and does not check order. The profile is
`Protobuf.Decode.canonical` beside it, which decodes refusing unknown fields
and unrecognized enum numbers, re-encodes, and compares bytes. §Q2 measured
that this refuses every file the Haskell reader refuses for a protobuf reason.
Core's Geng reader is `canonical` followed by a hand-written Core layer. The
argument above still stands for the Haskell codec.*

Rejected: `proto3-wire` or a similar low-level library, which would supply the
varint primitives and none of the rules — it is the 120 lines, as a dependency
with a version bound, and it still leaves every rule to be implemented by hand.

## B5 · The unit is a module, and the goldens keep their text

**Proposal: one file per `Core.Module`.** It is the unit the frontend produces,
the unit `Core.Dump` already writes, the unit `.greni` is written in, and the
unit `Details.Cores` is keyed by. Nothing else is a candidate.

**The linked `Core.Program` is not serialized.** It is derived — `link` is a
pure function of the module set, the roots and the `Backend` — and the
`Backend` half is names the build system knows and Core deliberately does not
(C16). Serializing a program would put the build system's knowledge into the
IR, which is the thing C16 exists to prevent.

**Proposal: the byte form joins the text goldens rather than replacing them,
and `Core.Pretty`'s header is corrected.** Text goldens are 348 KB of
reviewable diff and their whole value is that a human reads them; `git diff` on
45 KB of protobuf is not a review. The byte form gets what the dependency
modules already get in `core-golden.py` — **a digest per module**, in
`wire.sha256` beside `deps.sha256` — which fails the day the encoding changes
and costs nothing to carry.

**Proposal: the extension is `.corepb`**, beside `.core` in the same dump
directory, so the two forms of one module sort together and `Core.Dump.fileName`
is reused unchanged.

## B6 · Two tables, and the order that makes them reproducible

This is the decision with the largest consequences and the one §B14 most wants
looked at.

**Proposal: a module carries a string table and a type table, and every name
and every type in the module is a varint index into one of them.**

The string table is every `Name`, `Field`, author, project, module name and
`Text` the module mentions. The type table is every distinct `Type`. A
`QualName` becomes four string indices — or, since `ModuleName.Canonical`
repeats far more than it varies, a small `QualName` table of its own is worth
measuring against.

Interning is not an optimization here so much as the difference between a
format and a transcript: §B3's arithmetic says per-node types are most of the
file, and 15,000 nodes referring to a few hundred distinct types by index is
one to two bytes each.

**The hazard interning introduces is a new order**, and C6's whole discipline
is that an order which is not written down is a dependency on a container's
implementation. A table built in traversal order is exactly that dependency:
two frontends walking the same module in two different orders would produce two
different tables and two different files, and C10's gate would fail for a
reason that is not a bug in either.

**Proposal: both tables are sorted by their own encoded bytes.**

- The string table is sorted by UTF-8 byte order. That is a total order on the
  content itself, reproducible from this sentence, and independent of every
  traversal.
- The type table is sorted by the bytes of each entry's own encoding — where an
  entry's leaves are string indices, so the string table must be built first.

The type table entries are **whole types, not hash-consed**. Hash-consing —
where a `TFun` names its argument types by index into the same table — is
tempting and is the wrong trade here: entries would reference one another, so
the sort would have to respect a topological order as well (by height, then by
bytes), and the reader would need two passes. Storing each type whole makes
every entry independent, makes one sort key sufficient, and gives up only the
sharing *inside* a type, which is small. The sharing that matters is between
the 15,000 nodes and the few hundred types, and whole entries capture all of
it.

**What this costs the second implementation, stated plainly.** A generated Geng
codec (K5) reads the `.proto`'s messages; turning indices back into a
`Core.AST` is hand-written glue on top of it. So each side is two layers rather
than one. Without interning the generated codec would map almost 1:1 onto Core
and the glue would be thin — at the cost of a file several times larger whose
dominant content is `Basics.Int` written out three thousand times. §B12 makes
the encoder able to answer that trade with a number.

## B7 · The reader enforces the profile

**Proposal: the decoder rejects any file that is not in canonical form** —
tags out of ascending order, a non-minimal varint, an unpacked repeated scalar,
a field present with its default value, an unknown field, an unknown enum value.

C10 writes the seven rules as properties of the writer. Making them properties
of the *reader* as well is what turns them from a convention into a checkable
one, and it is what gives the conformance test its third leg: not only "the two
writers agree" but "each reader would have rejected the other's output if it
had not". It also makes a subtle encoder bug — a field written at the wrong
position, a `repeated` accidentally unpacked — a loud failure at the next read
instead of a byte difference discovered at M4.

The cost is that the format has no forward compatibility at all: a file written
by a newer schema is an error, not a partially-understood file. That is C10's
rule 6 already, and §B8 is why it is affordable.

## B8 · The version stamp

**Proposal: an eight-byte magic, then a varint schema version, then the
message.** The magic makes a wrong file diagnosable rather than a varint
parse error at offset 0 — the failure mode `.greni` has today, where a
corrupted cache file reports "Byte Offset: 1 / Message: not enough bytes".

**The version is the schema's, bumped by hand, and nothing else.** Not the
compiler version, not a build hash, not a timestamp: byte-identical Core is the
gate, and a stamp that varies between two builds of the same compiler would
break it before the second frontend was ever written. The rule is that any
change to the `.proto` that is not a pure addition at an unused tag bumps it.

C10's reason for wanting a stamp at all is `gren-beam`'s note about Hamler's
unstamped `.info` sidecars, and the failure it describes is a stale sidecar
being read as a current one. A magic plus a version, checked before anything
else, is the whole of the fix.

## B9 · The four literals that need care

`Literal` is nine constructors and five of them are uninteresting. Four are not.

**`LFloat !Double` and `LFloat32 !Float`.** Encoded as their IEEE 754 bits,
fixed64 and fixed32 — protobuf's `double` and `float` already are exactly that.
The hazard is NaN: a `Double` NaN is many bit patterns, and two frontends
producing different payloads would differ byte-for-byte while agreeing about
the value. It is not reachable — a Gren float literal is written by a human and
there is no way to write NaN as one, so the frontend never constructs one — but
it must be *written down*, because "no literal is NaN" is a property of the
lowering that a second frontend has to know it is expected to preserve.
`-0.0` is reachable, is a distinct bit pattern, and is a distinct value; the
bits carry it correctly and nothing needs doing.

**`LString !Text`.** `Text` is `Utf8.Utf8 CORE_TEXT`, and `Core.AST`'s comment
already explains why it is not `Gren.String`: the latter holds JavaScript
string-literal *source* with escapes unresolved, so `"A"` and `"\u{41}"` would
be two different values standing for one string, and "C10's byte-identical Core
cannot rest on a representation where that is true". The phantom type is what
makes putting the wrong one here a type error. On the wire it is
length-delimited UTF-8 and there is nothing else to decide — the decision was
taken when `Core.Lower.Literal` was written.

**`LIntLegacy !Integer`.** Unbounded, and protobuf has no bignum. It is also
the spike's one absent entry: `harness/spike/FINDING.txt` records that an M1a
integer literal carries neither its width nor its type, so the `2` in `x / 2`
over `Float` is an integer literal in Core.

**Proposal: `sint64`, and a value outside its range is a hard error naming the
literal.** The constructor exists because real programs hold literals past
`Int32` — every millisecond timestamp since 1970 — and `Int` is a JS double
today, exact to 2⁵³. `sint64` covers that with three orders of magnitude to
spare, and a literal beyond it is a program that is already broken under the
backend it is compiled for. The alternative — two's-complement bytes, so the
format can carry a bignum — is schema surface built for a constructor D2
deletes at M1b.

## B10 · Tag policy, and the constructor that is going to move

The spike went before the serializer deliberately, and §X15 gives the reason:
its most valuable possible outcome was "Core needs a new node", and pinning a
wire format before hearing that is the expensive order. **It heard the
opposite.** 17 things `Low` derived from Core, 2 it computed itself, 1 Core
could not say — and the one is `LIntLegacy`'s missing width, which is D2's
known M1b change and not a new node.

So the node set is safe to pin, and exactly one constructor is known to be
moving.

**Proposal: `Literal`'s tags are allocated with D2 in mind now.** `LIntLegacy`
takes a tag that is `reserved` the day it is deleted, and `LInt`'s
successor — D2's 32-bit `Int` literal, which will carry a width — is left an
unused tag beside the others rather than being given `LIntLegacy`'s. Reusing a
tag across a schema version is the one thing protobuf's evolution story asks
you not to do, and this is the case it was written for.

**Proposal: every enumeration gets its wire codes from a table in the source,
the way `Core.Prim.allPrims` already does, with the same append-only comment.**
That covers `Transparency`, `Openness`, `Origin`, `ManagerKind`, `CrashKind`
and `Main`'s three kinds. The alternative is deriving `Enum` and trusting
constructor order, which makes reordering a data declaration — an edit no
reviewer would stop — silently reinterpret every previously serialized module.

## B11 · Where the bytes go, and the three latent holes

*Answered, 2026-09-06: `m1a-cache.md`, D96–D100. All four comments below are
gone, and the fourth one's hazard is gone as a type rather than as a comment —
`Details.loadCores` is total, so there is no longer a `fromMaybe Map.empty` in
`Generate` standing where a missing module would have been. A project module's
Core is in `.grenc` beside its `.greni`; a dependency's was in `c.dat` and is,
since D101, one file per package version in the package cache. Both are this
format. The paragraphs below are kept as they were written.*

There are three places in the fork that say the same thing in three comments,
and all three are waiting on this work:

- `Build.Module`'s `Cached` constructor has no `Core.Module` field, because
  "a cached module's artifacts come from `.greni`, which holds an interface and
  no Core";
- `Generate.programCore` says a `Build.Cached` module contributes nothing, so a
  restored cache would silently produce a smaller program;
- `Generate.ownCore` adds the second consequence — a cached module's `Debug`
  use would go unreported, which is `--optimize`'s check.

`Details.loadCores`' `ArtifactsCached` branch is the fourth.

All four are unreachable today for one upstream reason: nothing reads `d.dat`
back, so every module is `Fresh`
(`docs/upstream/compiler-artifact-cache-is-write-only.md`).

**Proposal: this work does not restore the cache.** Restoring it is fixing an
upstream bug — a removed `d.dat` reader, and `.greni`/`.greno` readers left
stranded behind it — and it is a different piece of work with a different gate.
What C10 owes those four comments is the *file format* they are waiting on, and
what this brief should leave behind is the comments updated to say "the format
exists; the cache is what is missing" rather than the other way round.

**But the serializer must be load-bearing at M1a, not merely present.** A codec
that nothing calls is a codec whose bugs are found at M2. So:

**Proposal: `GENG_WIRE=1` makes `Generate` encode every module and decode it
back before linking**, so the program the JS backend is handed has been through
the bytes. That is a switch in the shape `GENG_CORE_PASSES` already has, and it
makes a fourth harness target — `geng-hs-wire` — which runs the whole corpus
through the serializer and compares observable output against the same
expectations as every other target. **20 more case-runs on every `run.py`** is a far
better test of a codec's totality than any round-trip unit test, because it
fails on the thing that actually matters: a program that computes a different
answer.

**Proposal: `GENG_DUMP_WIRE=<dir>` writes the `.corepb` files**, the way
`GENG_DUMP_CORE` writes the text, so the goldens have something to digest.

## B12 · The gate

**Proposal: a sixth gate, `harness/wire.py`, with five checks.**

1. **Round-trip.** For every module of every corpus case and every dependency,
   `decode (encode m) == m` — a structural comparison, which `Core.Module`'s
   derived `Eq` already supports.
2. **Canonical form is a fixed point.** `encode (decode (encode m)) == encode m`,
   byte-compared. This is the check that covers what structural equality cannot:
   a field written at the wrong position round-trips through `Eq` perfectly.
3. **The reader rejects what §B7 says it rejects.** A small corpus of
   hand-made malformed files — an unknown field, a non-minimal varint, tags out
   of order, an unpacked repeated scalar, a field present with its default, a
   bad magic, a future version — each with the error it must produce. These are
   authored, not captured: they are the specification of §B7 rather than a
   recording of an implementation.
4. **The size measurement.** Encoded size per module with interning on and off,
   written to a generated file the way `harness/spike/FINDING.txt` is generated.
   §B3's estimate becomes a number here or §B6 was decided on a guess.
5. **The node coverage report**, also generated: which of Core's 21 expression
   nodes, 7 pattern forms and 9 literal constructors the corpus actually
   encoded. §B2 says five nodes have no producer today; a report that says so
   out loud is what stops "the round-trip passes" from being read as "the
   codec is exercised". The five uncovered nodes get hand-built `Core.Module`
   values in the Haskell test suite instead — `tests/Core/WireSpec.hs`, beside
   the seven `Core.*Spec` files already there.

And **one line added to `core-golden.py`**: `wire.sha256`, a digest per module
of the encoded bytes, regenerated by `--update` and read the same way
`deps.sha256` is — a diff means the encoding changed, and the commit had better
say why.

## B13 · What M1a's C10 is not

Three things, so that "the serializer is done" is not read as more than it is.

**The conformance test cannot run.** C10's real guarantee is that the Haskell
and Geng serializers agree byte-for-byte over the corpus. There is no Geng
serializer and there will not be one until M1b ships `geng protobuf` and M2
writes a backend that reads Core. What M1a can deliver is **the thing that test
will compare** — a pinned schema, a pinned encoding, and a digest per module —
which is exactly the position `core-golden.py` is already in and describes
itself as being in: "the goldens above are what the second frontend will be
compared against".

*__Half of it runs now__ (D381, `m2-seam.md` §DS6.8, 2026-09-19). There is a
Geng serializer: `Geng.Core.Wire.write`, over a model that carries no tables,
so writing rebuilds §B19's, §B20's and §B21's orders and §B22's deltas from
the content. `wire.py`'s check 7 holds every distinct module of the corpus to
a byte-identical round trip through it. What that is not is a second
__frontend__ — the Core it writes is the Core the Haskell frontend lowered, so
what is tested is the encoding's reproducibility and not the lowering's.*

**Five expression nodes stay untested by the corpus** (§B2), and the schema
pins them anyway. That is correct — a format that only covers what today's
lowering emits would need a version bump the day `@prim` lands — but it means
the tags for `EPrim`, `ETyLam`, `ETyApp`, `EWitLam` and `EWitApp` are asserted
rather than exercised, and §B12's checks 3 and 5 are what keep that honest.
*`@prim` landed on 2026-09-09 and needed no version bump, which is this
paragraph's own argument coming true: `EPrim`'s tag was already there and the
corpus now exercises it.*

**The artifact cache stays broken** (§B11). This work removes the reason it
*cannot* be fixed and does not fix it. *Fixed since, `m1a-cache.md` D96–D100,
and the format is what it was waiting on: a cached module's Core is a `.grenc`
in this encoding. It is also the first thing that puts the codec on a build's
critical path rather than behind `GENG_WIRE=1`, which D90 asked for and which
turns out to cost 175 ms of a cold build.*

## B14 · Proposals, and the questions handed back

**Proposals**, each of which becomes a decision if taken:

1. **The `.proto` is the schema of record and both codecs are hand-written**
   against it, because rule 6 contradicts the proto3 specification and no
   conforming library can implement it (§B4).
2. **The unit is a module; the linked program is not serialized** (§B5).
3. **The byte form joins the text goldens rather than replacing them**, as a
   digest per module, and `Core.Pretty`'s header is corrected (§B5).
4. **A module carries a sorted string table and a sorted type table**, both
   sorted by their own encoded bytes; type entries are whole, not hash-consed
   (§B6).
5. **The reader enforces the canonical profile**, so a non-canonical file is an
   error rather than a file that reads (§B7).
6. **Magic, then a hand-bumped schema version, and nothing that varies between
   two builds of one compiler** (§B8).
7. **`LIntLegacy` is `sint64` and out-of-range is a hard error** (§B9).
8. **Every enumeration's wire codes come from an append-only table in the
   source**, as `Core.Prim.allPrims` already does (§B10).
9. **The serializer is load-bearing at M1a through `GENG_WIRE=1` and a fourth
   harness target**, not merely present (§B11).
10. **`harness/wire.py` is a sixth gate**, and two of its five checks are
    generated reports rather than pass/fail (§B12).

**Questions this brief hands back**, because they are trades rather than
derivations:

- **Is §B6's interning worth the second layer it puts on K5's generated Geng
  codec?** The proposal says yes on §B3's arithmetic, and proposal 10's check 4
  is designed to replace that arithmetic with a measurement — but the
  measurement arrives *after* the schema is written. The alternative order is to
  build the flat encoding first, measure it, and then intern; that is honest and
  it is a week rather than a day.
- **Should the wire round-trip be a corpus target or a separate gate?** A
  fourth `geng-*` target takes `run.py` from 60 case-runs to 80, which is the
  strongest available check and a real addition to the time every run costs. The proposal takes it; a `--target wire` opt-in is the cheaper answer.
- **Is `LIntLegacy` as `sint64` too narrow to be worth a hard error?** The
  proposal says the constructor is transitional and D2 deletes it. If M1b slips,
  the error is user-facing, and its message has to be one.

---

## B15 · The decisions, taken 2026-09-06

All ten proposals were taken, three of them as amended by the answers to §B14's
three questions. Four became numbered decisions — **D88** through **D91** — and
the rest are rules of this document.

**D88 · The `.proto` is the schema of record and both codecs are hand-written
against it** (§B4). The argument is rule 6 and not packaging: "unknown fields
are a hard error on read, not preserved" is the opposite of what conforming
proto3 does, and a library cannot be configured to violate its own
specification. Rules 1 and 2 are the same from the other side — ascending tags
and minimal varints are what every writer happens to do and what no reader
checks, and the profile's value is that a violation is *caught*. So the reader
is ours whatever else happens, and a writer paired with a reader that verifies
it may as well be. Rejected: `proto3-wire` or another low-level library, which
supplies the varint primitives and none of the rules; `proto-lens` or
`proto3-suite`, which add `protoc` to a toolchain that is `ghc`,
`cabal-install`, `nodejs` and `ormolu`, and a code-generation stage to a cabal
file that has none.

**D89 · The flat encoding is built and measured before any interning** (§B6, as
amended). §B6 proposed a sorted string table and a sorted type table on the
arithmetic in §B3 — 15,000 expression nodes each carrying a type, against a
type-elided text dump of 530 KB — and that arithmetic is not a measurement.
`CLAUDE.md` says to write down what was measured, so the order is: build the
1:1 encoding this schema describes, run §B12's size check, and add the tables if
the number says so. Nothing is thrown away, because §B12's check 4 already
required the encoder to run with interning off; what changes is which
codepath is written first. The cost is that the schema is written twice and that
C10's format is not final until the measurement lands. **§B6's sort rule stands
unchanged for when it does**: both tables keyed on their own encoded bytes, type
entries whole rather than hash-consed, because the one new order a wire format
introduces must not be a traversal order (C6).

**D90 · The serializer is load-bearing at M1a** (§B11). `GENG_WIRE=1` makes
`Generate` encode every module and decode it back before linking, so the program
the JS backend is handed has been through the bytes; a fourth harness target,
`geng-hs-wire`, is **in the default set**, taking `run.py` from 60 case-runs to
80. A codec that nothing calls is a codec whose bugs are found at M2, and a
whole-program run fails on the thing that matters — a program that computes a
different answer — where a round-trip assertion cannot. Rejected: an opt-in
`-t geng-hs-wire`, which is cheaper and is a gate nobody runs by default; no
target at all, which is the codec nothing calls.

**D91 · `LIntLegacy` is `sint64`, and a literal outside its range is a hard
error naming the literal** (§B9). The constructor is transitional — D2's `LInt`
deletes it at M1b — and `sint64` covers every millisecond timestamp since 1970
with three orders of magnitude to spare, on top of an `Int` that is a JS double
exact only to 2⁵³. A literal beyond it is a program already broken under the
backend it compiles to. Cost, accepted: the error is user-facing surface and has
to read like one. Rejected: two's-complement bytes so the format can carry a
bignum, which is schema surface built for a constructor M1b deletes and which
the second frontend would have to implement.

***Spent 2026-09-11*** (`m1b-int.md` §I20). D2's flag day deleted `LIntLegacy`,
so there is no unbounded literal for `sint64` to be too small for, and D63's
range check refuses an out-of-range literal in the frontend — with a region and
a snippet, which is what a user-facing error should have had all along. Tag 9 is
`reserved` in `v5.proto`; `i32` at tag 1 is what an `Int` literal is now. **The
encoder's failure list survives and is now only ever an internal invariant** — a
name or a type missing from its table — so `Core.Wire.encode`'s `Either` is
still the right shape and nothing a user writes reaches it.

*And the plan in the schema comment was half wrong, which is worth recording:*
it said "D2's width-carrying `LInt` takes tag 10 and does not inherit this one".
It did not need to. `i32` was **already** tag 1 and always had been, so nothing
moved and nothing was renumbered — the transitional constructor was the only
thing that had to go.

**Taken as rules of this document, without numbers:** the unit is a module and
the linked program is not serialized (§B5); the byte form joins the text goldens
as a digest per module rather than replacing them, and `Core.Pretty`'s header is
corrected (§B5); the reader enforces the canonical profile (§B7); magic, then a
hand-bumped schema version, and nothing that varies between two builds of one
compiler (§B8); every enumeration's wire codes come from an append-only table in
the source (§B10); `harness/wire.py` is a sixth gate and two of its five checks
are generated reports (§B12).

**One clarification rule 5 needed before anything could be written.** "Optional
fields absent, never present-with-default" reads three ways once a `Maybe Text`
has to be encoded, and the schema settles it: an *implicit-presence* field is
omitted when it holds its default; an `optional` field has explicit presence and
is written exactly when the `Maybe` is `Just`, whatever the value; and a `oneof`
member is always written when selected, default or not — otherwise `LInt 0`
could not be encoded at all. That is an application of C10 and not a change to
it, but it was not derivable from the sentence.

## B16 · The schema

`schema/geng/core/v1.proto`, 541 lines, and it is meant to be read beside
`compiler/src/Core/AST.hs`. Every message corresponds to a Haskell declaration
there.

**The file is not a bare message.** A `.corepb` is the eight bytes `GENGCORE`,
then a varint schema version, then — since version 7 (§B26) — a varint saying
which message follows, then that message to the end of the file. Until version
7 the message was always a `Module`, and the format said so. The
magic is why a wrong file is diagnosable rather than a varint parse error at
offset 0 — which is the failure `.greni` has today, reporting "Byte Offset: 1 /
Message: not enough bytes" for a corrupted cache file.

Four things in it that are not mechanical transcriptions of `Core.AST`:

- **`Unit`, an empty message, is how a nullary `oneof` member is spelled.**
  `PWild` is the only one, and two bytes — a tag and a zero length — is
  unambiguous where an implicit-presence scalar would not be.
- **Three shapes are shared, and the `Expr.node` tag is what distinguishes
  them.** `Abs` is `ELam` and `EWitLam`; `App` is `EApp` and `EWitApp`; `Binds`
  is `ELet`, `ELetRec` and `EJoin`. The four specialization nodes and the join
  nodes differ from their ordinary counterparts in what they *mean* and not in
  what they carry, and C2 keeps them separate nodes so that "has this module
  been specialized?" stays a syntactic question — which the tag answers.
- **Three messages carry a well-formedness rule the decoder enforces**, because
  the schema cannot: `Main.flags` is present exactly when the kind is
  `MAIN_KIND_PROGRAM`, `Crash.todo` — and since D335 `Crash.message`, the
  `Debug.todo`'s message as an `Expr`, field 3 — exactly when the kind is
  `CRASH_KIND_TODO`,
  and `Manager.cmd_map` / `sub_map` exactly for the kinds C17 says have them.
- **`Literal`'s fields are `i32`, `i64`, `u32`, `u64`, `f64`, `f32`** rather
  than `int32` and `float64`, which are protobuf's own type keywords. The
  spellings are `Core.Prim`'s.

**Nothing validates it yet.** There is no `protoc` in the toolchain and D88 says
there will not be one, so `harness/wire.py` carries a parser for the dialect
this file uses — message, enum, `oneof`, `optional`, `repeated`, comments — and
that parser is what makes the anti-drift check possible: the codec declares the
field table it implements, and the gate compares it against the schema. A `.proto`
that nothing reads is a `.proto` that drifts.

## B17 · The codec, built 2026-09-06

Four modules in the fork, 1,682 lines, and a corpus program goes out through the
bytes and back and computes the same answers.

| module | lines | what |
|---|---|---|
| `Core.Wire.Protobuf` | 139 | wire types, tag packing, zigzag, varint sizing, `Error` |
| `Core.Wire.Encode` | 445 | `Core.Module` → bytes |
| `Core.Wire.Decode` | 966 | bytes → `Core.Module`, enforcing the profile |
| `Core.Wire` | 132 | the file: magic, version, and the two directions |

Plus `Data.Utf8.fromByteString`, which is 12 lines and did not exist: a
length-delimited field arrives as a slice of the input and `fromChars` would
have decoded it to `[Char]` only to encode the same bytes back.

**Three things worth not rediscovering.**

**The profile makes the decoder shorter, not longer.** Rule 1 says fields arrive
in ascending tag order, so a message is read by walking the schema's fields in
order and taking each one *if it is next*. That walk is rule 1's check: a field
out of position is simply not there when its turn comes, and is an unexpected tag
at the end of the message. There is no dispatch table, no accumulator record and
no post-hoc ordering check anywhere in `Core.Wire.Decode` — the strictness paid
for itself.

**Rule 3 is vacuous for this schema.** "`repeated` scalar fields always packed"
applies to numeric scalars, and there is not one repeated numeric scalar field in
`v1.proto`: every repeated field is a message or a string, neither of which can
be packed. So the rule has no instance to enforce and §B12's malformed corpus has
no case for it. Written down rather than quietly dropped, because the day someone
adds `repeated uint32` the rule wakes up.

**Sizes are arithmetic, not a second pass.** `Enc` carries the byte count beside
the builder, so a length-delimited submessage knows its own length without being
rendered and measured. The naive encoder renders every nesting level once per
level; a Core expression tree is ten to twenty deep, so that is ten to twenty
copies of every subtree.

### D89's number

`accept/pattern-shapes` compiled with `GENG_DUMP_WIRE`, 48 modules:

|  | bytes |
|---|---|
| `.corepb`, flat | **2,931,450** |
| `.core` text, types and spans elided | 530,761 |

The comparison is indicative and not the answer, because the text dump elides
exactly what the wire format is heavy with. `String.Parser.Advanced` is 469,905
bytes encoded against 85,034 printed; `Crypto` is 329,978 against 64,511. **What
D89 actually wants is where those bytes go**, and that is §B12's check 4 — a
per-message attribution, which `harness/wire.py` produces from the schema rather
than from a Haskell instrumentation, and which is what decides whether §B6's
tables are worth their second layer.

### D90 in place

`GENG_WIRE=1` makes `Generate.programCore` encode every module and decode the
bytes back, and the backend is handed what came out. It sits in `programCore`
rather than beside the emitter so that one switch covers a build, an
`--optimize` build and a `GENG_DUMP_PROGRAM_CORE` dump; `linkReplCore` has its
own assembly and calls it too, which is why `harness/repl.py` went from 10
comparisons to 15 without being touched.

`harness/run.py` grew `geng-hs-wire` and is **80 case-runs**, all accounted for:
39 pass, 37 known divergences, 4 skips. The nine M1b divergences gained the new
target in their `divergence.txt`, which is correct rather than a concession —
the divergence is a property of the compiler and this target is the compiler.

**A failure fails the run, which was checked rather than assumed.** A deliberate
break in the decode branch was built and run: `geng make` exits 1 and writes no
output file. Without that check D90 would be decoration, since a compiler that
reports a crash and still writes a correct `app` is a gate that passes.

**One bug, and the round-trip found it on the first program.** `Converter.bytes`
is the schema's only `bool`, and the decoder read it through the implicit-presence
helper, which returns the default when the field is absent and then rejected the
default as not being `true`. Every port and every `Program` main has a converter,
so the very first real program failed — at `Module.main.Main.flags.Converter`,
byte 16505, which is the error path working exactly as §B7 wanted it to.

## B18 · The gate, and what it found

`harness/wire.py` is the sixth gate, 933 lines, and most of it is **a second
codec**. It parses `schema/geng/core/v1.proto` — 52 messages, 6 enums, 166
fields — and drives a protobuf encoder and decoder from the schema alone.

That is the closest thing to C10's conformance test that M1a can run. The real
one compares two *frontends* and the Geng one waits on `geng protobuf` at M1b;
this compares two *codecs*, and it is worth having because the two are not
written to the same strategy. `Core.Wire.Decode` walks the schema's fields in
order and takes each one if it is next, which is how it gets rule 1 for free;
`harness/wire.py` reads records in stream order and checks the ordering
afterwards. Two implementations that agreed by construction would prove nothing.

**Five checks, run over every accept case compiled as a whole program** — 63
distinct modules after de-duplication, `char-fromcode-invalid` skipped for the
`requires` reason `run.py` skips it for:

1. every `.corepb` decodes using the schema and nothing else;
2. re-encoding it reproduces the bytes exactly;
3. ten authored malformed files are refused by *both* readers, and the Haskell
   one is checked against the error it must give;
4. `harness/wire/SIZES.txt`;
5. `harness/wire/COVERAGE.txt`.

The Haskell reader is fed those files through `GENG_WIRE_READ`, a debug hook in
the shape `GENG_DUMP_LINK` and `GENG_SPIKE_C` already have: a measurement hung
off the binary, needing no project and no subcommand.

### What the second codec found immediately

**The schema version's varint was not held to rule 2.** It is written and read
*outside* the `Module` message — that is the whole point of a version stamp —
and so outside `Core.Wire.Decode`, in a nine-line reader in `Core.Wire` that
did not check minimal encoding. `MAGIC 0x81 0x00 …` was accepted as version 1.
Nothing else in the format has a second reader and nothing else had the bug.
That is the argument for a second implementation, arriving on its first run.

### D89's answer

`harness/wire/SIZES.txt`, generated. 63 modules, **3,088,805 bytes** encoded.

| | bytes | |
|---|---|---|
| under a `Type` | 2,476,979 | **80.2%** |
| everything else | 611,826 | 19.8% |

Every byte is charged to exactly one message — its own key and length prefix,
its scalar fields, and nothing belonging to a submessage — because that is the
only attribution that adds up. A subtree total would double-count everything
nested, and an `Expr` contains `Expr`s. The charged total plus nine bytes of
magic and version per file is the size on disk, exactly.

**§B3's arithmetic was right about the conclusion and wrong about the reason.**
It expected per-node types to dominate, and they do — 80% of the file. But the
largest single line is not type *structure*:

| message | bytes | share of the file |
|---|---|---|
| `ModuleName`, under a `Type` | 1,408,021 | 45.6% |
| `QualName`, under a `Type` | 484,751 | 15.7% |
| `Type`, `TCon`, `TFun`, `TRecord`, `TForall`, `FieldType` | 584,207 | 18.9% |
| `Span` | ~193,000 | 6.3% |

**Names are 69% of the file and type structure is 19%.** A `TCon`'s head is a
`QualName`, which is a `ModuleName`, which is `gren-lang` + `core` + `Basics`
written out — three length-delimited strings, about twenty bytes, tens of
thousands of times.

That refines §B6 rather than confirming it. **A string table alone recovers
most of what there is to recover**; a type table is a second and much smaller
win, and hash-consing types would have been a third smaller one still — which is
the ordering §B6 guessed at and could not have known. Spans, which §B3 worried
about, are 6%.

The tables themselves stay as §B6 specified: sorted by their own encoded bytes,
so that the one new order a wire format introduces is not a traversal order.

### What the corpus does not reach

`harness/wire/COVERAGE.txt`, generated. **16 of 21 expression nodes, 7 of 7
pattern forms, 4 of 9 literals** — the report is the number, and this line has
followed it (13 when it was written, 15 by `m1b-classes.md` §G43, 16 since
`@prim`). The report keeps three facts apart, because
showing them the same way would be worse than not showing them:

- **Seven nodes nothing can emit yet.** `EPrim` (D81 keeps `@prim` out of M1a);
  the four specialization nodes (R1 is M1b's); and `EJoin`/`EJump`, which have
  producers — `Core.Pass.Case` and `Core.Pass.TailCall` — but which **a pre-pass
  dump cannot contain by C11**, whatever `GENG_CORE_PASSES` is set to. *Since
  D343 (§B25) the report has a post-pass column, and they are counted there.* The same
  goes for five of the nine literals: D2's sized integers and `Float32` arrive at
  M1b, so every integer literal in the corpus is an `LIntLegacy` and every float
  an `LFloat`. *`EPrim` left this list on 2026-09-09 (`m1b-int.md` §I10):
  `@prim` is built, `Bitwise` uses it, and the report reads `prim 4` over four
  corpus occurrences. Six nodes, and the paragraph above is otherwise
  unchanged.* *`prim` reads **33** as of §I12 — 4 at step 1, 12 at step 2, 33
  now — which is the number to watch rather than the node count: the node is
  covered once and then the coverage of the **set** grows, and nothing in this
  report says how much of `Core.Prim`'s table any corpus program reaches. That
  is the gap `tests/Core/WireSpec.hs` fills for the nodes and nothing fills for
  the primitives.*
- **One node with a producer that the corpus simply does not build**: `ECrash`.
  No corpus program writes `Debug.todo`. *Since D335 (2026-09-17)
  `accept/debug-todo` does, and the lowering produces one, so it is covered.*
- Everything else, with counts.

**The five the corpus cannot reach are round-tripped by hand instead**, in
`tests/Core/WireSpec.hs`: a module built in Haskell holding every constructor of
`Expr_`, `Pattern`, `Literal` and `CrashKind`, plus the three declarations C17,
C18 and C19 added after C10 was written — `Manager`, `Port` and `Main`, including
C18's input-less task port. That is coverage of the *codec*; the report is
coverage by the *corpus*, and they are different claims.

Two of those tests exist because structural equality cannot make them:
`-0.0 == 0.0` is `True` for `Double` and therefore for `Literal`, so a
round-trip that dropped the sign bit would pass. The bytes are compared instead —
which is the same reason C10 compares bytes.

The fork's suite is **215 examples, 0 failures**.

### The direction of an ordering error

Check 3's `out-of-order` case took two tries, and the reason is worth keeping.
The sequential reader reports a field that arrives **too late** as an unexpected
tag at the end of its message, and one that arrives **too early** as *missing* —
because it is simply not there when its turn comes. Both are refusals, which is
what §B7 asks for, but the message differs by direction and a test that does not
know which it is testing will assert the wrong string.

## B19 · The string table, and what the second measurement says — **D92**

**D92 · Strings are interned; the type table waits on a second measurement.**
`Module` carries a table of every string it mentions, once, in ascending UTF-8
byte order, and every field that held a `string` in version 1 holds a **1-based
index** into it. Zero is the empty string and is not an entry.

That is §B6's proposal, taken in the order §B6's own measurement argued for
rather than the order §B6 proposed: **the string table first, alone, and measure
again.** §B18 is why — names were 69% of the flat encoding and type structure was
19%, so a string table alone was most of the available win and a type table was a
second, smaller one.

The sort rule is §B6's unchanged, and it is the whole of what makes the table
reproducible: **ascending UTF-8 byte order, a property of the content and not of
any traversal**, so two frontends that walked a module differently still sort the
same set the same way (C6). One thing made that free — `Ord (Utf8 t)` in the
compiler *is* byte order already: it compares the common prefix and breaks ties
by length, which is exactly `memcmp` order. No comparator had to be written, and
the `-- TODO: is it fine to sort by length` above that instance is answered by
reading it: it does not sort by length.

**One-based is what keeps rule 5 saying what it said.** An omitted
implicit-presence field reads back as index 0, which is the empty string, which
is exactly what an omitted `string` meant in version 1. Nothing about rule 5
changed; the type of thirty fields did.

### Schema version 2, and the tag rule it looks like it breaks

`schema/geng/core/v2.proto`. Thirty fields change type and `Module` is
renumbered, so tags are reused across the bump — and §B10 says a tag is never
reused.

**It is not a contradiction, and saying why sharpens §B10 rather than weakening
it.** What the rule protects against is a reader mistaking one version's bytes
for another's. The version stamp is checked before anything else and a mismatch
is a hard error, so no reader ever sees version 1's tags. D91's `LIntLegacy` is a
genuinely different case and still stands as written: its successor keeps the
**same wire type**, so an old file could be read as plausible data rather than
refused, and only a fresh tag prevents that. §B10's rule is therefore about a
tag's meaning *within* a version, and the version stamp is what separates one
version's tags from the next's.

### Rule 3 stopped being vacuous

§B17 recorded that C10's rule 3 — repeated scalar fields always packed — had no
instance in version 1, and that "the day someone adds `repeated uint32` the rule
wakes up". That day was this one: `TForall.vars`, `DataDecl.params` and
`ETyLam.vars` were lists of names and are now lists of indices. Both codecs
implement packing, and the malformed corpus gained two cases for it.

### How the encoder collects the table

**The same `Enc` is run twice** — once `Collecting`, where only the strings it
reports are read, and once `Resolved`, where only the bytes are. Not a separate
collecting traversal: a separate traversal is a second exhaustive walk of
`Core.AST` that can drift from the encoding one, and drift there is a string
missing from the table, which is a crash at encode time or — worse — a table a
second frontend would not reproduce. Two passes of one definition cannot drift
from itself.

`Enc` became a reader over the table to make that possible, which left every
per-message encoder's shape untouched: `typeEnc`, `exprEnc` and the rest read
exactly as they did.

One incidental: both codec modules carry `{-# LANGUAGE NoPolyKinds #-}`.
`Utf8.Utf8`'s phantom parameter is poly-kinded, and the table holds `Name`,
`Pkg.Author`, `Pkg.Project` and `Core.AST.Text` as one type by coercion —
which needs the kinds to agree. One pragma per file, rather than a kind
annotation on a dozen signatures.

### The second measurement

`harness/wire/SIZES.txt`, 63 modules, regenerated:

| | version 1 | version 2 |
|---|---|---|
| encoded | 3,088,805 | **1,484,152** |
| under a `Type` | 80.2% | 70.8% |
| the table itself | — | 44,434 (3.0%) |

**A 52% cut, and the table costs 3% to save it.**

**The dominant cost moved from a name's letters to a name's shape**, which is the
finding neither §B3 nor §B6 anticipated:

| | bytes | share |
|---|---|---|
| `ModuleName` (both columns) | 476,566 | **32.1%** |
| `QualName` (both columns) | 226,223 | 15.2% |
| `Type`, `TCon`, `FieldType`, `TFun`, `TRecord`, `TForall` | 423,012 | 28.5% |
| `Span` | 207,224 | **14.0%** |

`ModuleName` and `QualName` together are **47.3%** of the file, and not one byte
of it is a letter any more — it is key, length and three varint indices for a
message that occurs tens of thousands of times. §B18 said "names are 69% of the
file"; that is still true at 47%, in a different sense. Version 1's problem was
what a name spelled. Version 2's is that a name is a nested message at all.

`Span` did not move — 207,224 bytes then and now — so its share tripled from 6%
to 14% by everything around it shrinking. Nothing was done to it and nothing is
proposed.

### What the next table would be, in order

Not taken here. The measurement ranks them and the ranking is not what §B6
guessed:

1. **A `QualName` table**, which subsumes `ModuleName` entirely: 47.3%, and a
   `TCon`'s head becomes one varint instead of a nested message holding four.
2. **A `Type` table**, §B6's original second: 28.5%.
3. **Spans**, 14%, where the lever is delta encoding against a parent rather
   than a table.

§B6's sort rule carries to any of them unchanged. What has changed is which one
is first, and that only a measurement could say.

## B20 · The qualified-name table, and the third measurement — **D93**

**D93 · Qualified names are interned; the type table is next and is not taken.**
`Module` carries a table of every `QualName` it mentions, once, ordered by
**(author, project, module, name)**, each part compared as UTF-8 bytes. Every
field that held a `QualName` in version 2 holds a 1-based index into it. Schema
version 3.

*Amended by D295 (`m1b-manifest.md` §MF7), 2026-09-17: a package is one
identifier string, so the order is (package, module, name). `ModuleName`'s
`author` and `project` are reserved and its `package` is tag 4, within version 5.*

§B19 ranked this first and §B6 had ranked it nowhere: §B6 proposed a string
table and a type table, and the thing that turned out to be worth doing between
them was a table §B6 did not think of, because the cost it removes did not exist
until the string table existed. Version 1's problem was what a name spelled.
Version 2's was that a name is a nested message at all. Version 3 removes the
message.

### The order is stated over the content, which is where D92's rule generalized

§B6 said "sorted by their own encoded bytes". For a string that is both, because
a string's encoding *is* its content. For a `QualName` it is wrong: the encoding
is four varints, so sorting by it would let an index's varint width decide the
order — 127 and 128 differ in length, not just in value. So the rule generalizes
to **a total order stated over the content**, which for strings is byte order and
for qualified names is the tuple.

**And the derived instance is not that order.** `Ord QualName` compares
`_qnHome` first, and `Ord ModuleName.Canonical` compares the *module* before the
*package* — so the derived order is (module, author, project, name). A perfectly
good total order, and a surprising one for a second frontend to have to
reproduce. This is C6's hazard in its purest form: the instance is right there,
it works, and reading it is the only way to find out what it does. Strings got
away with the derived instance because `Ord (Utf8 t)` *is* UTF-8 byte order —
checked, not assumed (§B19). Qualified names do not, so `qualOrder` is written
out in both codecs.

### The one bug, and it is the tables' dependency on each other

`withQual` collected the qualified name and not its four strings. The name
table's entries index into the **string** table, so a `QualName` that is only
ever *seen* as an index still puts four strings into the table it indexes into —
and the collecting pass is the only place that can know it. Every module failed
with `"Basics" is not in the string table`.

That is why the string table is tag 1 and the name table is tag 2: **the tables
are ordered by their dependency**, both on the wire (rule 1 delivers the string
table first, so a reader needs no second pass) and in the encoder (the string
table is resolved before the name table's entries can be written).

### The third measurement

`harness/wire/SIZES.txt`, 63 modules:

| | v1, flat | v2, strings | v3, + names |
|---|---|---|---|
| encoded | 3,088,805 | 1,484,152 | **922,056** |
| against v1 | — | −52% | **−70%** |
| under a `Type` | 80.2% | 70.8% | 56.3% |
| both tables | — | 44,434 | 45,445 (4.9%) |

**The two tables together cost 4.9% and have taken 70% off.**

And the ranking has flipped again, to the one §B6 proposed in the first place:

| | bytes | share |
|---|---|---|
| `Type`, `TCon`, `FieldType`, `TFun`, `TRecord` | 519,495 | **56.3%** |
| `Span` | 207,224 | **22.5%** |
| `Expr` framing | 46,920 | 5.1% |
| the two tables | 45,445 | 4.9% |
| `ModuleName` + `QualName` (now only the table's own entries) | 36,564 | 4.0% |

Names went from **47.3% to 4.0%**, and what is left of them is the table itself.

**`Type` and `TCon` are almost exactly equal — 209,428 against 203,240 — and
that is the interesting number.** `Type` is a message whose only content is a
`oneof`, so every type on the wire pays a key and a length for the wrapper and
*again* for the `TCon` inside it. The wrapper costs as much as the thing it
wraps. A type table collapses both into one varint per occurrence; inlining the
`oneof` into each parent would collapse one of them and is the cheaper, smaller
move.

**`Span` has not moved once**: 207,224 bytes in version 2 and 207,224 in version
3, the same bytes it was in version 1. Its share has gone 6% → 14% → 22.5%
purely by everything around it shrinking. It is now the second-largest line in
the file and nothing has been proposed for it; the lever there is delta encoding
against a parent, not a table.

### What the next table would be, in order

Not taken. Third time of asking, and the ranking has been different each time:

1. **A `Type` table**, §B6's original proposal, now measurably first: **56.3%**.
   Sorting it needs the same care as D93's — a type's encoding is not its
   content — and §B6's "whole entries, not hash-consed" argument should be
   re-read against a measurement rather than taken as written.
2. **Spans**, 22.5%, where the lever is delta encoding rather than a table.
3. **The `Type` wrapper alone**, if a table is too much: inlining the `oneof`
   into its parents is roughly half of item 1 for much less machinery.

## B21 · The type table, and the fourth measurement — **D94**

**D94 · Types are interned and hash-consed; spans are next and are not taken.**
`Module` carries a table of every `Type` it mentions, once, **including every
type nested inside another** — and a nested type is written as an index into
that same table, not inline. Every field that held a `Type` in version 3 holds a
1-based index into it. Schema version 4.

This is §B6's original second table, arriving fourth: §B19 put a name table
ahead of it and §B20 put it back at the top with 56.3% of the file. The
measurement it rests on is the sharing itself — **83,566 type occurrences in the
corpus are 4,084 distinct types**, twenty occurrences apiece, and version 3
wrote each one out at every occurrence.

### The order, and why it has a first key the other two did not

> **By height, then by content: the constructor's tag, then the member's fields
> left to right, each list compared by its length and then element by element,
> and every leaf compared as its index in the table it points into.**

Two things in that sentence are new and one is not.

**The leaves are indices, and it is still an order over the content.** D93's
rule was that a sort key is stated over the content and never over the encoded
bytes. A type's leaves are strings and qualified names, both of which are
already indices — and index order *is* content order, because each of those
tables is itself sorted by its content. So the whole key below the tag is
integers, and nothing about C6 is given up to get there. That is the third
table's dividend: the rule that made the first two reproducible makes the third
one cheap.

**Height is the first key, and it is not an aesthetic choice.** Hash-consing
means an entry references other entries, so the table has to be topologically
ordered or a reader cannot resolve an entry when it reaches it. A type is taller
than every type inside it, so ordering by height *is* that topological order —
and within one height every child already has an index, which is what lets the
rest of the key be integers rather than a recursive comparison.

**A list is compared by its length first**, which looks like a detail and is
load-bearing. Without it the key is ambiguous: `TForall` with two variables and
no constraints and `TForall` with one variable and one constraint would flatten
to the same four integers. Length-prefixing every list makes the key injective,
which is what stops the sort from silently falling back on whatever order the
encoder's `Set` happened to produce.

### §B6 argued for whole entries, and the measurement says the opposite

§B6 decided this on reasoning, and said so plainly: entries are **whole types,
not hash-consed**, because hash-consing "gives up only the sharing *inside* a
type, which is small" and because "the reader would need two passes". Both
halves are wrong, and only building it could say so.

| the table, 63 modules | bytes |
|---|---|
| whole entries — a nested type written out inside its parent | 183,612 |
| hash-consed — a nested type as an index | **41,430** |

**The sharing inside a type is 4.4×**, not small. It is 142,182 bytes, which is
15% of the whole version-3 file — more than the string table and the name table
put together cost. The reason it is large is the same reason the whole table is:
`Basics.Int` is not just a type ten thousand expressions have, it is a type
that appears inside hundreds of *other* types, and whole entries write it out
again in each of them.

**And the reader needs one pass, not two.** §B6 read the topological order as a
second constraint stacked on the sort; it is the sort's first key, and it hands
the reader the property for free. `Core.Wire.Decode` reads the table one entry
at a time with the entries before it already in scope, and an entry naming a
later one is the ordinary "type index N is past the end of the table" — a hard
error, with no second pass and no fixup list. The whole cost of hash-consing to
the reader is that the environment grows while the table is being read.

Whole entries would have left the file at roughly 625,000 bytes against the
477,949 that was built. That number is computed from the corpus rather than
built, and it is the only part of this section that is.

### What the gate gained

Three malformed files, which takes the authored corpus to 21 — `type-table-out-of-order`,
`type-table-forward-reference` and `type-index-past-the-table`. The middle one
is the interesting one: it is the first case the schema-driven second codec
refuses that it has to be *told* how to refuse. A `uint32` in the `.proto`
cannot say it is a type index, so `harness/wire.py` writes out by hand which of
`TCon`'s and `TFun`'s fields are children — which is exactly the second layer
§B6 predicted interning would put on any generated codec, one table further on
than D92 first measured it. The third case stays `HASKELL_ONLY` for the same
reason the string and name equivalents do: outside the table, an index is
indistinguishable from `Ctor.tag`.

### The fourth measurement

`harness/wire/SIZES.txt`, 63 modules:

| | v1, flat | v2, strings | v3, + names | v4, + types |
|---|---|---|---|---|
| encoded | 3,088,805 | 1,484,152 | 922,056 | **477,949** |
| against v1 | — | −52% | −70% | **−84.5%** |
| under a `Type` | 80.2% | 70.8% | 56.3% | **8.7%** |

**The one thing that beat its own estimate was the framing.** The model said
481,967 and the build came in 4,018 bytes under it, in messages whose content
did not change at all: `App` 7,076 → 6,289, `Abs` 2,987 → 2,796, `Alt` 2,920 →
2,746, `Bind` 3,303 → 3,156. A message's own bytes are its key and its length
prefix, and a length prefix is a varint — so shrinking what is inside a message
shrinks the frame around it. Every version has collected a little of this and
this is the first one where it was worth naming.

Where the bytes are now:

| | bytes | share |
|---|---|---|
| `Span` | 207,224 | **43.4%** |
| `Expr` | 74,515 | 15.6% |
| `Module` (mostly the string table's letters) | 45,445 | 9.5% |
| the type table | 41,430 | 8.7% |
| the name table (`ModuleName` + `QualName`) | 36,564 | 7.7% |

The three tables and the framing around them are 25.8% of the file, and what
they index is the rest.

### What the next one would be, in order

Not taken, and for the first time the ranking is not close.

1. **Spans — 43.4%.** `Span` has not moved once: **207,224 bytes in all four
   versions**, the same bytes it was in the flat encoding, its share going 6% →
   14% → 22.5% → 43.4% purely by everything around it shrinking. It is now
   almost half the file and nothing has ever been proposed for it. The lever is
   **delta encoding against a parent** — a child's span usually starts within a
   few characters of its parent's — and not a table, because spans are nearly
   all distinct and interning would replace five small varints with one large
   one.
2. **`Expr` framing — 15.6%.** Every expression is a message with a key, a
   length, a type index and a span, and the last two are now most of what an
   `Expr` costs. This is not separable from item 1.
3. **The string table's letters — 9.5%.** What `Module` holds is a module's
   identifiers spelled out once, which is the irreducible part, and compression
   rather than structure is the only lever left on it. That is C10's line: the
   format is not compressed, and the day it is, this is the number it acts on.

## B22 · The span brief, and the five candidates — **taken, as §B23**

**Nothing here is decided.** This is §B1–§B14's shape rather than §B19–§B21's:
the measurement, the candidates it prices, and the questions handed back. The
decision is **D95** and §B23 records it — including the two places this section
got the answer wrong. `harness/span-model.py` and `harness/wire/SPANS.txt` are
deleted; the numbers below are what it said.

Spans are what is left. §B21 put them at 43.4% of the file with nothing ever
proposed for them, and they have earned that position by standing still:
**207,224 bytes in version 1, in version 2, in version 3 and in version 4** — the
same bytes each time, a share that went 6% → 14% → 22.5% → 43.3% purely by
everything around them shrinking. They are now more than four times the next
line in `SIZES.txt`.

`harness/span-model.py` is what this section is written from, and
`harness/wire/SPANS.txt` is what it generates. **It is a model and not a gate**:
it reads the `.corepb` files the fork writes today and prices five encodings of
the same 17,793 spans under C10's profile, byte by byte. No encoder writes any
of them.

### What a span costs, and where inside it

11.65 bytes each, 17,793 of them, and they divide like this:

| | bytes | share of spans |
|---|---|---|
| `start_row` | 50,248 | 24.2% |
| `end_row` | 50,271 | 24.3% |
| `start_col` | 35,549 | 17.2% |
| `end_col` | 35,570 | 17.2% |
| framing — the `Span` submessage's key and length | 35,586 | 17.2% |
| `file` | 0 | 0.0% |

**Rows cost more than columns because a row number is bigger, not because there
are more of them.** There are exactly as many of each; a column fits in one
varint byte and a row in a module of any size does not. That is the whole
asymmetry, and it is what makes a delta scheme worth pricing rather than a
compression scheme.

**`file` is already free.** Every span in the corpus has file index 0 — one file
per module — so rule 5 omits it, and it stays free under every candidate below.

### What is actually repeated, which settles one candidate immediately

| | | |
|---|---|---|
| distinct spans, per module and summed | 15,430 of 17,793 | **86.7%** |
| identical to the enclosing span | 1,653 | 9.3% |
| starting and ending on one row | 16,304 | **91.6%** |
| of the 15,732 that have an enclosing span: same `start_row` | 11,845 | **75.3%** |
| …same `start_col` | 4,134 | 26.3% |
| …starting on an *earlier* row than it | **0** | 0.0% |

**A span table loses.** Interning is what the last three versions did and it is
the wrong tool here: a span is very nearly a unique identifier for its node, so
the table is 179,850 bytes plus 46,921 of indices against the 207,224 of writing
them out — **9.4% worse**. That is the one candidate a measurement disposes of
rather than ranks, and it is worth having disposed of it with a number, because
"interning worked three times" is exactly the reasoning that produced §B6's
hash-consing mistake.

**Everything else in the table above says the same thing twice**: a span is
nearly always on one row, and nearly always on the *same* row as the node that
encloses it. Three quarters of the expensive field is a zero waiting to be
omitted.

### The five candidates

Priced in `harness/wire/SPANS.txt`. A model is a floor, not a saving: §B21
predicted 481,967 for the type table and the build came in 4,018 under it,
because a smaller payload shrinks the varint length prefixes around it
everywhere and pricing one message cannot see that.

| | | spans | of spans | the file |
|---|---|---|---|---|
| **0** | as written today | 207,224 | — | 477,949 |
| **A** | the end relative to the start | 160,124 | −22.7% | 430,849 (−9.9%) |
| **B** | A, and the start relative to the enclosing span | 115,242 | −44.4% | 385,967 (−19.2%) |
| **C** | B, and the field absent when it equals the enclosing span | 107,923 | −47.9% | 378,648 (−20.8%) |
| **D** | a span table, the way names are interned | 226,771 | **+9.4%** | 497,496 (+4.1%) |
| **E** | C, with `Span`'s fields inlined into `Expr` and `Binder` | 75,643 | −63.5% | **346,368 (−27.5%)** |

E would put the format at **−88.8% against the flat encoding**.

**A stands alone and the rest stack.** A consults nothing outside the span it is
encoding, so a reader stays stateless and the change is four lines in each codec.
B is where the state appears. C is B plus one presence rule. E is C plus a schema
shape.

### The five questions, and none of them is answered here

1. **Is "the enclosing span" a legitimate thing to depend on?** This is the
   crux, and it is C6's question. The answer looks like yes: only `Expr` and
   `Binder` carry a span, so the enclosing span of a span is the span of the
   innermost `Expr` or `Binder` it sits inside — **a property of the message
   tree, which is the same tree for every frontend**, and not of a traversal.
   It is a weaker dependency than it sounds like, but it is a new *kind* of
   dependency: every table so far has been a property of the module's *content*,
   and this is the first thing in the format whose meaning depends on **where it
   sits**.

2. **What does that cost the reader, and is it still one pass?** It looks like
   one pass and no more: an `Expr` writes its type at tag 1 and its span at tag
   2 before any child, so rule 1 delivers the enclosing span before anything
   that needs it, exactly as it delivers the three tables before their indices.
   The encoder is where the work is — `Enc` has no parent in scope today, so
   `exprEnc` and `binderEnc` would have to carry one.

3. **Does C break rule 5?** C says an absent span field *means* "the same as the
   enclosing one", which is a new meaning for absence: everywhere else in the
   schema, absent means the default. Whether that is rule 5 working or rule 5
   being reinterpreted is a judgement, and it is worth making deliberately —
   D92's one-based indices were exactly this question answered the conservative
   way.

4. **Is E worth what it does to the schema?** Inlining means five fields
   duplicated into `Expr` and into `Binder`, `Span` deleted as a message, and
   `Expr` renumbered across all 23 of its tags. It is worth 32,280 bytes — the
   framing, which no delta scheme touches — and C5's "every node carries one"
   reads worse in a schema that spells it twice. **E is also close to the floor**
   for a format that keeps one protobuf field per value: under E a written span
   averages 4.7 bytes and the two fields it usually needs cost 4. Anything below
   that means bit-packing several numbers into one varint, which is perhaps
   35,000 bytes more and costs C10's "the bytes are protobuf and any protobuf
   tool can read them". That trade is a separate decision and this brief does
   not open it.

5. **Does anything need to be signed?** No `start_row` in the corpus is earlier
   than its parent's — 0 of 15,732 — but `start_col` is, 58 times. `sint32`
   everywhere is what the model prices and it costs nothing when the value is
   zero, which is the common case; assuming rows are non-negative would save
   nothing and would be an assumption about the *elaborator* rather than about
   the format.

## B23 · Spans are deltas, and the fifth measurement — **D95**

**D95 · A span is five fields inlined into `Expr` and `Binder`, four of them
deltas, against three different bases.** There is no `Span` message. `span_file`
stays an absolute index into `Module.files`; `span_start_row` and
`span_start_col` are written against the **enclosing span**'s start — the span of
the innermost `Expr` or `Binder` the field sits inside — `span_end_row` against
**this span's own start row**, and `span_end_col` against the **enclosing span's
end column**. All four are `sint32`, and absent means a zero delta, which is
rule 5 saying exactly what it has always said. Schema version 5, and it
renumbers `Expr`: all 21 `oneof` members moved up by four tags to make room.

This is §B22's candidate E, with its one borrowed rule removed and its bases
measured rather than assumed. It is also the first of the five versions that is
**not an interning table**, and that is the finding §B22 was written to produce:
86.7% of the corpus's spans are distinct, so a table costs **9.4% more** than
writing them out. Three tables had worked in a row, which is precisely the
reasoning that produced §B6's hash-consing mistake, and this time the
measurement was taken before the build instead of after.

### What it cost

`harness/wire/SIZES.txt`, the same 63 modules:

| | v1, flat | v2, strings | v3, + names | v4, + types | v5, + spans |
|---|---|---|---|---|---|
| encoded | 3,088,805 | 1,484,152 | 922,056 | 477,949 | **340,122** |
| against v1 | — | −52% | −70% | −84.5% | **−89.0%** |
| spans | 207,224 | 207,224 | 207,224 | 207,224 | **70,967** |
| spans' share | 6.7% | 14.0% | 22.5% | 43.4% | **20.9%** |
| bytes per span | 11.65 | 11.65 | 11.65 | 11.65 | **3.99** |

**1,327 of the 17,793 spans now cost nothing at all.**

> Every number in this document was measured over the **63** corpus modules of
> 2026-09-06. The corpus gained a case on 2026-09-07
> (`accept/identifier-keyword-prefix`, `docs/m1a-fmt.md` §F10), so the generated
> `harness/wire/SIZES.txt` now reports **64 modules and 341,598 bytes**. The
> ratios are unmoved and the readings above are left as they were taken; the
> file is the live number.


**The model priced the spans exactly and the file too high**, which is the
opposite way round from §B21 and has the same explanation. 70,967 bytes was the
prediction and 70,967 is what they cost: a span is five scalar fields with no
length prefix of its own, so there is no frame around it to shrink. The file
came in **1,570 bytes under** the 341,692 that predicts, and every one of those
is a varint length prefix on a message *containing* a span that lost a byte
because its contents did. §B21 saw the same dividend from the inside; this is it
seen entirely from the outside.

### Three bases, not one, and that is the part §B22 did not think to price

§B22 proposed writing the end against the start and the start against the
enclosing span. That is one of 108 assignments of a base to each of the four
coordinates, and it is fifth:

| `start_row` against | `start_col` against | `end_row` against | `end_col` against | |
|---|---|---|---|---|
| enclosing start | enclosing start | **own start row** | **enclosing end col** | **70,967** |
| enclosing **end** row | enclosing start | own start row | enclosing end col | 72,786 |
| enclosing start | enclosing start | own start row | own start col | 80,013 — §B22's E |
| enclosing start | enclosing start | enclosing end row | enclosing end col | 82,120 |
| nothing — all four absolute | | | | 177,083 |

The 9,046 bytes between the first and the third row are 2.7% of the whole file,
and they are there because **rows and columns are not predicted by the same
thing**:

| a span's… | …agrees with | |
|---|---|---|
| end row | **its own start row** | **91.6%** |
| end row | the enclosing span's end row | 74.1% |
| start row | the enclosing span's start row | 75.3% |
| start col | the enclosing span's start col | 26.3% |
| end col | **the enclosing span's end col** | **29.0%** |
| end col | its own start col | **0.3%** |

A span is a far better predictor of its own end *row* than its enclosing span
is — spans are one row long — and a hopeless predictor of its own end *column*,
because a span's width in columns is never zero. What does predict the end
column is where the enclosing span ends: a last argument, a last field, a body
that runs to the end of the thing containing it. **The tidy rule and the cheap
rule are different rules**, and the last row of the first table is what makes
that worth saying — the fully symmetric scheme, every coordinate against the
enclosing span's matching one, is the tidiest sentence and the *worst* of the
four real candidates.

### Where a span's bytes went, and what is left of one

| | v4 | v5 | | share of v5 |
|---|---|---|---|---|
| `end_row` | 50,271 | **2,999** | −94.0% | 4.2% |
| the `Span` submessage's key and length | 35,586 | **0** | gone | — |
| `start_row` | 50,248 | **13,753** | −72.6% | 19.4% |
| `end_col` | 35,570 | **26,800** | −24.7% | 37.8% |
| `start_col` | 35,549 | **27,415** | −22.9% | 38.6% |
| `file` | 0 | 0 | — | 0.0% |

**The rows collapsed and the columns did not, and a span is now 76.4% columns.**
That is the measurement's shape read straight back: a row is predicted twice
over, by the span's own start and by the enclosing span's, and a column is
predicted once and badly. There is nothing cheaper left to write a column
against — the search above tried all of them.

### The five questions §B22 handed back

**1. Is "the enclosing span" a legitimate thing to depend on? Yes.** Only `Expr`
and `Binder` carry a span and a `Binder` has no submessage under it, so "the
innermost one this sits inside" is a node of the message tree, and the message
tree is the same tree for every frontend. It is still a new *kind* of
dependency — the three tables are properties of the module's content, and this
is the first thing in the format whose meaning depends on where it sits — and it
is written down in the schema at `Expr`, which is what C6 asks of anything a
second frontend has to reproduce.

**2. Is it still one pass? Yes, and the encoder was the work.** `Expr` writes
its span at tags 2 to 6, below the `oneof` that holds its children, so rule 1
delivers the enclosing span before anything needs it — the same argument that
puts the three tables at tags 1 to 3. `Core.Wire.Decode`'s `Env` gained a field
and nothing else about the reader changed. `Core.Wire.Encode`'s `Enc` was a
reader over the tables and is now a reader over an environment, which is eight
combinators threaded through and no new pass.

**3. Does C break rule 5? It is worse than that, and it is also nearly
pointless.** §B22 asked whether "absent means the same as the enclosing span"
was rule 5 working or rule 5 being reinterpreted, and treated it as a judgement
to make deliberately. It is not a judgement. With the `Span` submessage gone,
**all five fields absent already means something** — starts where the enclosing
span starts, one row long, ending in the column the enclosing span ends in — and
**1,327 spans of the corpus are exactly that and write no bytes, of which 5 are
not their enclosing span.** C's rule would not have reinterpreted absence; it
would have made five representable values unrepresentable, in exchange for the
handful of bytes the right bases had already collected.

That is the second place §B22 was wrong, and both of its errors are one error:
it priced its candidates as independent choices that stack, and they are not
independent.

**4. Is E worth what it does to the schema? Yes, and the schema reads better
for it.** The framing was 35,586 bytes that no delta scheme touches, and
deleting the `Span` message is the only way to reach it. What it costs is five
fields spelled twice and a renumbering of `Expr` — an edit rather than a hazard,
because the version stamp is checked before anything else and is a hard error,
so version 4's tags cannot be read as version 5's. C5's "every node carries one"
is now stated once, at `Expr`, with `Binder` said to follow it at its own tags.

**5. Does anything need to be signed? All four deltas, and nothing else.**
`file` is an index rather than a position and stays `uint32`. `span_end_row`
could have been unsigned — a span ends at or after it begins, which is a
property of a span rather than an assumption about the elaborator — and it is
worth **21 bytes** across the corpus. One rule for four deltas beats 21 bytes.

### What the second codec cannot check, one step further along

`harness/wire.py` decodes and re-encodes a `sint32` without knowing that adding
it to something is the point of it. D92 put index resolution past the
schema-driven codec; D95 puts **delta resolution** past it, and neither is an
oversight — a `.proto` has no way to say that a field is a delta, let alone what
it is a delta from. The malformed table gains a fourth `HASKELL_ONLY` case for
it: `span-delta-before-the-file`, a top-level `Expr` whose `span_start_row` is
−1, which resolves to row −1 and is refused by `Core.Wire.Decode.coord` and by
nothing else.

`tests/Core/WireSpec.hs` gained the three things the corpus cannot say either: a
tree whose every span differs from the one enclosing it and moves backwards in
both coordinates, which the corpus's 0-of-15,732 backwards rows never exercise;
the span that writes no bytes at all and must come back as itself rather than as
its parent, which is question 3 written as a test; and the size claim, two
identical trees at row 5000 where only the distances differ.

### What the next one would be, in order

Not taken, and for the first time the ranking is flat — which is the finding.

| | | bytes | share |
|---|---|---|---|
| 1 | the message tree's own framing | 147,749 | **43.4%** |
| 2 | spans | 70,967 | 20.9% |
| 3 | the string table's letters | 44,434 | 13.1% |
| 4 | the type table | 41,430 | 12.2% |
| 5 | the name table | 35,542 | 10.4% |

1. **The framing — 43.4%, and it is not one thing.** An `Expr` costs **8.95
   bytes** of its own, of which 3.68 is now its span and **5.27 is a key, a
   length prefix, a type index and the selected `oneof` member's own key and
   length**. A `Binder` costs 11.45, of which 5.09 is span. There is no table to
   add and no delta to take: this is what it costs to be one length-delimited
   protobuf message per node, and the only lever is leaving protobuf. C10 says
   the bytes are protobuf and any protobuf tool can read them, so it is not a
   lever.
2. **Spans again — 20.9%, and 76.4% of that is the two columns.** The floor for
   one protobuf field per value is close: a written span averages 3.99 bytes and
   the fields it usually needs cost 2 to 4. Below that is bit-packing several
   coordinates into one varint — §B22 put that at perhaps 35,000 bytes against a
   baseline 5,000 larger than this one — and it costs the same sentence item 1
   does.
3. **The string table's letters — 13.1%.** A module's identifiers spelled out
   once, which is the irreducible part; compression rather than structure is the
   only lever on it, and C10's format is not compressed.

**After five versions the file has no dominant item left.** Every measurement
before this one had a single line at 43% or more and an obvious thing to do
about it. This one's largest line is the encoding's own shape and the three
under it are tables already as small as their content — so this is where C10's
format stops being worth optimizing, and the next number that matters is not in
this document. It is what a second frontend produces for the same program.

## B24 · Version 6 is a stamp — **D336, 2026-09-17**

`warts.md` §7 item 4 (D332), X12. Version 5 was stamped by D95 and then
absorbed eight changes without a bump. Each was argued safe the same way: the
only writer and the only reader were one binary, and the artifact cache's key
fingerprints that binary, so no reader could meet a file of the other shape.
M2's BEAM backend reads Core through `packages/core-wire`, a Geng program
outside that binary, and it is the first reader the argument does not cover.

**D336.** The schema is version 6. Nothing is renumbered; version 6 is version
5 as it stood, stamped. `schema/geng/core/v5.proto` is `v6.proto`, its package
`geng.core.v6`, the module generated from it `Geng.Core.V6`, and all three
readers refuse any other version by name. The Haskell reader says `this Core
file is schema version 5 and this compiler reads version 6`; the Python codec
`schema version 5, expected 6`; `Geng.Core.Wire.read` `SchemaVersion 5`.
`harness/wire.py`'s `malformed/version-five` holds all three.

**The tags version 6 reserves, in one place.** Each is reserved rather than
reused, because reusing one inside a version's history is exactly the mistake
the version stamp exists to prevent, and there is nothing to gain by it:

| message | reserved | was | left with |
|---|---|---|---|
| `ModuleName` | 1, 2 (`author`, `project`) | Gren's two-part package name | D295: one `package` string at 4 |
| `Module` | 12, 13 (`manager`, `ports`) | C17's effect manager and C18's ports | D274, `m1b-source.md` §SO19 |
| `Main` | 2 (`flags`) | a `Program` main's flags decoder | D273 |
| `MainKind` | 1, 2 (`MAIN_KIND_HTML`, `MAIN_KIND_PROGRAM`) | `main : Html msg`, `main : Program …` | D273; 0, `MAIN_KIND_UNSPECIFIED`, cannot be reserved in proto3 and is refused |
| `Literal` | 9 (`int_legacy`) | D91's `LIntLegacy` | reserved since version 4, the one reservation older than version 5 |

**What version 6 adds over version 5 as stamped by D95**, all at unused tags:
`ModuleName.package` (4, D295), `Module.externs` (15, D196), `MAIN_KIND_TASK`
(3, D274) and `Crash.message` (3, D335).

**What it did not do.** `jvm.md` §V5 asks for a closed target or language
enumeration in the schema; that is not this change, and it is still open.
The artifact cache needed nothing: its key already fingerprints the backend,
so every cached `.corepb` of version 5 is simply a miss.

Gates: 10 of 10. `wire` reads 202 distinct modules and the Haskell reader
refuses 44 malformed files, the new one included, 28 of them refused by the
Python codec too and 44 by `Geng.Core.Wire.read`; `proto` regenerates `V6.geng`
and finds it identical; `cache` 119 checked, 0 failed; `run.py`, `core-golden`,
`fmt`, `repl`, `spike`, `resolve` and `suites` unmoved. `cabal test` 391/0.

## B25 · The Core a backend reads crosses the wire — **D343, 2026-09-18**

`warts.md` X19. Every gate on the wire saw pre-pass Core only. `Generate`
built a program as `Pass.run <$> programCore`, and `throughWire`, D90's round
trip, sits inside `programCore`; so `geng-hs-wire`, `wire.py`, `cache.py` and
`core-golden.py` all held the frontend's Core, and the passes' output reached
the backend without being encoded. §B12's census said as much: `join` and
`jump` were `NOT_IN_A_PRE_PASS_DUMP`. That was the right gate for C11's first
half, since two frontends must agree on pre-pass Core. It is not a gate for the
second half. At M2 the passes become a Geng program between the wire and both
backends (C11, D1), and that program has to produce what `Core.Pass` does byte
for byte. Nothing recorded those bytes.

**D343.** The passes' output goes through the wire and is pinned.

- `Generate.passed` is `Pass.run` and then a second round trip. All three call
  sites use it: `linkCore`, `linkReplCore` and the C spike. `GENG_WIRE=1` now
  encodes and decodes each program twice, once before the passes and once
  after, so `geng-hs-wire` runs the corpus on post-pass Core that has been
  through the bytes.
- `GENG_DUMP_PASSED=<dir>` writes the post-pass program, each module as
  `Pkg.Module.core` and `Pkg.Module.corepb` side by side. The other dumps did
  not change and are still pre-pass Core.
- `wire.py` sets it on every case. Checks 1, 2 and 6 now cover the post-pass
  files as well: they decode with the schema alone, re-encode to the same bytes,
  and the generated codec and `Geng.Core.Wire.read` read them. `COVERAGE.txt`
  has a `pre` and a `post` column, and `NOT_IN_A_PRE_PASS_DUMP` is gone.
  `SIZES.txt` still measures pre-pass Core only, so D92's figures read the same
  way.
- `core-golden.py` sets it on the compile that already writes the link.
  `passed/<case>/<Module>.core` pins each accept case's own modules after the
  passes. Probes have no `main`, so no passes run over them.

**The post-pass dependency Core is not one set**, and the manifest has a
different shape because of it. Pre-pass, a dependency module's Core is the same
in every program, which is what lets `deps.sha256` be one digest per module.
After the passes it is not: specialization writes each copy into the module that
declared the generic binding (`m1b-classes.md` §G27), so `core.Array` after the
passes depends on what the program asked of it. Measured on the corpus: 68
dependency modules, 34 of which differ between cases, `core.Array` in 19
versions. `passed/deps.sha256` gives each module the digest most cases share,
marked `*`, and one line for each other digest, naming the cases that produce
it: 268 lines. A tie goes to the smaller digest, so the file is a function of
the mapping. `-f` checks the slice of cases it compiled, and `--update -f`
rewrites only that slice.

**What it measured.** `geng-hs-wire` passed on all 168 case-runs with the
second round trip. `wire.py` decoded 205 distinct pre-pass modules and 405
distinct post-pass ones, re-encoded each to the same bytes, and the generated
codec read 559 distinct files. `join` is 1,918 and `jump` 5,166 in the post-pass
column. `ty_lam` and `ty_app` are still 0 and 0: no lowering or pass constructs
them, since specialization makes copies rather than type abstractions, and their
note says so now instead of "specialization is M1b's". `wit_lam` and `wit_app`
still appear after the passes (1,715 and 1,837). This is whole-program Core
before linking: a generic binding stays beside its copies until the linker drops
what nothing reaches, and D127 lets a site the pass gives up on keep the witness
path. `GENG_SPECIALIZE_STRICT` is still the check on the linked program. The
pre-pass goldens, links and `deps.sha256` did not move. `passed/` is 2.7 MB,
the same size as `accept/`.

**What it does not do.** It is not the Geng pass program. It is the target that
program will be held to. `cache.py` still compares pre-pass bytes. The artifact
cache stores what a module lowers to, and post-pass Core belongs to a program,
not a module, so it has no cache entry to compare.

Gates: 10 of 10 in 1,317 s. `run.py` 1,008 case-runs, 868 pass, 37 known
divergences, 103 skips, unmoved; `core-golden` 122 items, with `passed/` new
and nothing pre-pass moved; `wire` as above; `cache` 122 checked, 0 failed;
`fmt`, `repl`, `spike`, `proto`, `resolve` and `suites` unmoved.

## B26 · Version 7 is the whole-program message and a kind — **D378, D379, 2026-09-19**

`m2-seam.md` §DS5 item 4. The driver seam puts a second thing on the wire: what
a build is, besides its modules. Until now nothing in a `.corepb` carried the
roots, the target, the mode or the runtime, so a stage outside the Haskell
binary — the BEAM backend, or C11's Geng pass program — could read every module
of a build and still not know what the build was for.

**D378: it bumps the schema to version 7.** The message could have been added
at an unused tag inside version 6, since nothing reads what is not there. D336
is why it is not: the version is how a reader outside this binary tells a schema
change, and M2's reader is the first such reader. So every reader refuses a
version-6 file by name, exactly as version 6's refuse a version-5 one.

**D379: the header says which message the file holds.** `"GENGCORE"`, the
version, then a kind varint — 0 a `Module`, 1 a `Program` — then that message.
The alternatives were a second magic per message and a `File` wrapper with a
`oneof`; the kind varint keeps one header for every stage file the seam will
write, and costs one byte. It is held to rule 2 like the version, and a kind a
reader does not know is refused by number, the way a version it does not read
is. This is what makes the bump a bump rather than an addition: a version-6
file's first message byte sits where version 7 reads the kind.

**The message.** `Program` carries `roots` (a `Root` each: package, module and
name written out), `target`, `mode` and `runtime`, with `Target`, `Mode` and
`Runtime` as enums whose codes are the schema's table. It carries no string,
name or type table: a program holds a handful of names, each mentioned once, so
interning them would cost more than writing them out — the measurement D95 made
for spans. Its strings are therefore the only version-1-shaped string fields
left in the schema.

**It is not the linked `Core.Program`**, which §B5 says is not serialized and
still is not. The link is derived from the modules, these roots and a `Backend`,
and the `Backend` half is the build system's knowledge C16 keeps out of the IR.
What version 7 carries is the question the link answers from.

**What each reader says.** The Haskell reader: `this Core file is schema version
6 and this compiler reads version 7`, `this Core file says its kind is 2, and
this compiler knows 0 (a module) and 1 (a program)`, and
`this Core file holds a program and this reader wants a module` for a caller
that asked for the other one. The Python codec: `schema version 6, expected 7`
and `file kind 2, expected 0 (a module) or 1 (a program)`.
`Geng.Core.Wire`: `SchemaVersion 6`, `NoSuchKind 2`, and `WantedModule` /
`WantedProgram`. `harness/wire.py` holds the first two of each in
`malformed/version-six`, `malformed/kind-unknown`, `malformed/kind-non-minimal`,
`malformed/kind-ended` and `malformed/kind-says-program`, and a valid program
file — `valid-program`, two roots and three non-default enums — is read by all
three readers and re-encoded byte-identically by the Python one.

**What it did not do.** Nothing is renumbered, and no tag is reserved. `jvm.md`
§V5's closed target or language enumeration is adjacent — `Target` is now in the
schema — but the question §V5 asks is about a package's declared targets, and it
is still open. No build wrote a program file when this landed; `m2-seam.md` §DS6.6 is the
other half of the commit, and `Core.Stage` writes one as `program.corepb` beside
a stage's modules. The wrong-kind refusal is held by the fork's `WireSpec` on
the Haskell side, and §DS6.6 gave it its first caller: a stage directory whose
`program.corepb` is a module is refused with `this Core file holds a module and
this reader wants a program`. `Geng.Core.Wire`'s `WantedModule` and
`WantedProgram` are still reached by nothing the harness drives.

## B27 · A 32-bit field is refused past 32 bits, and two highest tags — **2026-11-26**

The review of 2026-11-21 (B5) found that the Haskell reader narrowed every
32-bit varint to its low 32 bits: `u32`, `s32` and `enum_` through
`fromIntegral`, and a literal's `i32`, `u32` and `char` members through
`unzigzag32` and `narrow32`. A file holding 2^32 + 1 in `EPrim.op` read as
primitive 1, and 2^32 in a `u32` literal read as 0. Both were accepted, so one
value had two spellings, against §B7. `Geng.Core.Wire` already refused them:
`canonical` says `VarintOutOfRange`, since `Protobuf.Decode.uint32` and
`sint32` take only a varint whose high word is 0.

**The reader now refuses.** `within32` fails with `field N is V, past 32 bits`,
and `u32`, `s32`, `enum_`, each step of a packed `Named.path`
and the literal's three 32-bit members (`varint32`) all go through it. The
string, name and type indices were never narrowed. They are looked up as 64-bit
values, so one past 32 bits was already "past the end of the table".

**Two messages had the wrong highest tag** (the review's B8, and one the review
did not name). `message` takes the highest tag a message has, so that a key
left over after the body has been read is reported as out of order or repeated
when it is at or below that tag and as unknown above it. `Module` said 18,
four fields behind version 7's 22. `Literal` said 9, from before Dgmk30 gave
tag 10 to `big`. A script that compared every `message "X" N` in `Decode.hs`
with the schema's highest tag found no others.
The two shapes now say `field 20 is out of order or repeated` (`Module.measures`
twice) and `field 10 is out of order or repeated` (a literal with `i32` and
then `big`), not `unknown field`.

**The schema codec had both gaps.** `harness/wire.py`'s reader returned a
`uint32` or `sint32` varint unchecked, and it let a packed field come in two
runs. It now refuses both. So all four new malformed files are `BOTH`:
`prim-op-past-32-bits`, `literal-past-32-bits`,
`module-field-past-18-repeated` and `literal-two-members-big-second`. Each of
the four was accepted, or refused with the wrong message, by the reader before
the fix. The gate refuses 63 malformed files, 38 of them in the schema codec
as well.
