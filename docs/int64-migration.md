# D2 migration — which APIs change width

Status: **decided, and applied 2026-09-11** (`m1b-int.md` §I19). This is the O5
deliverable from `docs/open-items.md`. With this list written and the two
benchmarks run, **D2 is final** and its register row loses the "not final" note.

**Every row of M5 is in the code**, except `FileSystem.Metadata`'s
`deviceID`/`userID`/`groupID`, which the table says stay `Int` and O3 will
revisit. M5's `node` section turned out to be three rows short: `FileHandle`'s
`truncate`, `readFromOffset`'s offset and `writeFromOffset`'s offset are file
positions by M1's own rule and were not listed. They are `Int64` too. And
`Math.maxSafeInteger`/`minSafeInteger`, which no section named, were typed `Int`
at 2^53 − 1 — a value that stopped being an `Int` the day `Int` became 32 bits —
and are `Float` now, which is what they describe.

**This document is the API table and not the plan.** `docs/m1b-int.md` is the
implementation brief, surveyed 2026-09-09, and its first finding is that the
table below is the small half of D2: about a dozen signatures move, and the
work is that `class Num a` has no methods and one JavaScript `+` currently
serves both `Int` and `Float`.

Governing decisions: **D2** (`Int` is 32-bit wrapping; `Int64`, `UInt32`,
`UInt64`, `Float32` added), **D23** (Gren package compatibility ends at the
fork, so breaking `core` signatures costs nothing extra).

Line references are into `vendor/gren-lang/` at the fork point.

---

## M1 · The rule

> **An index into something in memory is `Int`. The size, offset or position of
> something outside the process is `Int64`.**

`Array.length`, `String.length`, `Bytes.length` and every index they feed stay
`Int`, capping an in-memory container at 2^31−1 elements. For `Array` that is a
17 GB allocation and nobody will meet it. For `Bytes` it is 2 GB, which a large
file genuinely reaches — so a 3 GB file is streamed, not slurped. That is the
accepted cost, and it is what keeps `Bytes.get` taking an ordinary `Int`.

Everything on the other side of the line — file sizes, file offsets, stream
positions, timestamps, database row ids — is `Int64` regardless of how large the
value usually is, because the bound is set by the outside world rather than by
our allocator.

Rejected: `Int64` for byte-oriented APIs only (`Bytes` and `Array` stop having
parallel shapes, and the boundary becomes a judgement call per module);
`Int64` for every length and index (`Array.get` would take an `Int64`, so every
loop counter and literal index needs a conversion and the 32-bit `Int` stops
being the default integer).

## M2 · The benchmarks, and D2's finality

Both are in `bench/`, runnable as `devbox run bench:beam` and
`devbox run bench:js`.

### BEAM masking — 30M iterations, best of 5, OTP 27 with the JIT

| workload | baseline | masked | ratio |
|---|---|---|---|
| bare additive loop | 1.44 ns/iter | 2.06 | **1.42×** |
| LCG, vs the `rem` an Erlang programmer writes instead | 32.65 | 35.94 | **1.10×** |
| record build + match + 3 arithmetic ops | 1.87 | 3.32 | **1.78×** |
| mask after each of 3 ops vs once at the end | 2.88 | 3.11 | 1.08× |

The wrap is branchless and three operations:

```erlang
((X + 16#80000000) band 16#FFFFFFFF) - 16#80000000
```

A four-operation spelling (`band`/`band`/`bsl`/`-`) measures the same; take the
shorter one. Sub-2ns rows carry roughly ±30% run-to-run noise, so read these as
"about 1.5×", not to two digits.

Two findings beyond the headline:

- Where 32-bit semantics are actually **wanted** — hashing, LCGs, protobuf
  varints — masking is *cheaper* than the `rem` an Erlang programmer would
  otherwise write. D2 costs nothing in the code that most needs it.
- **Mask coalescing buys 8%.** The backend does not need a pass that proves
  intermediates stay in fixnum range and masks once per expression. Worth
  knowing before someone builds it.

### JS coercion — 200M iterations, best of 5, node 22

| workload | float64 | `\|0` / `imul` | ratio |
|---|---|---|---|
| bare additive loop | 0.610 ns/iter | 0.408 | **0.67×** |
| LCG | 1.212 | 0.805 | **0.66×** |
| object build + read + 3 ops | 0.623 | 0.680 | 1.09× |

**The "cheap on JS" claim was understated: `|0` is a third *faster* than
float64**, because V8 keeps the value as a SMI rather than a double.

And the baseline is producing wrong answers while it does it. The float64
additive loop returned `19999999867108864` where the true sum is
`19999999900000000`; the float64 LCG returned `Infinity`. That is
`DESIGN.md` §3.1's "the contract and the implementation have drifted",
measured rather than asserted.

**Verdict: D2 stands.** The BEAM tax is ~1.5× on arithmetic-dominated code and
~1.1× on code that wants 32-bit semantics — nowhere near the 3× that would have
reopened it — and the JS side is a correctness fix and a speedup at once.

### JS `Int64` — measured in review

This document left `Int64` on JS unmeasured. `bench/js_int64.js`
(`devbox run bench:js64`) fills the gap and `representation.md` R2.1 records
the decision (D74): **`BigInt`**, at ~2.2× on timestamp-shaped code against a
float64 that is wrong past 2^53, and 20–30× on arithmetic-dominated 64-bit
loops — which is the code §M1 gives `Int` and `UInt32` to.

## M3 · `Time` — the API that forced this

`core/src/Time.gren:68` is `type Posix = Posix Int`, and epoch milliseconds
passed 2^31 in January 1970. Under D2 this is wrong on every platform on day
one.

**`Posix` widens to `Int64` milliseconds, and a real `Duration` type is added.**

| today | under D2 |
|---|---|
| `type Posix = Posix Int` | `type Posix = Posix Int64` — still milliseconds |
| `posixToMillis : Posix -> Int` | `posixToMillis : Posix -> Int64` |
| `millisToPosix : Int -> Posix` | `millisToPosix : Int64 -> Posix` |
| — | `type Duration`, `Time.add : Duration -> Posix -> Posix`, `Time.diff : Posix -> Posix -> Duration`, and unit constructors/accessors |

Milliseconds, not nanoseconds: it is the unit `Date.now()` hands you, it is what
every existing timestamp value means, and `Int64` nanoseconds spans only
1678–2262 — the well-known pandas and Go range limit. `Int64` milliseconds spans
±292 million years.

`Duration` is added now because D23 already breaks compatibility, so this is the
one free moment. Elm and Gren have never had one, which is why adding a timeout
to a timestamp is bare arithmetic on milliseconds that nothing checks.

**Unchanged in `Time`:** `Zone` offsets (minutes, `Int`), and `toYear`,
`toMonth`, `toDay`, `toHour`, `toMinute`, `toSecond`, `toMillis`, all `Int`.
These are calendar components, not epoch offsets.

## M4 · `Random` is a `UInt32` case, not an `Int64` one

`core/src/Random.gren:636` is `Seed { state : Int, increment : Int }`, a 32-bit
PCG whose unsigned arithmetic is emulated on float64 by `Bitwise.shiftRightZfBy
0` after every step (lines 648, 661, 758). It works today only because
`state * 1664525` stays under 2^53.

***That last sentence is the part to read twice, and it is wrong about the other
multiply*** (measured 2026-09-10, `m1b-int.md` §I12.5). `next`'s
`state * 1664525` does stay under 2^53 — it reaches 2^52.6. **`peel`'s
`* 277803737` does not**: it reaches 2^59, so the low bits are gone before
`shiftRightZfBy 22` reads them, and stock Gren's generator has never been the
RXS-M-XS its own comment cites — under a name the comment also gets wrong.
Filed 2026-09-11 as
[core#146](https://github.com/gren-lang/core/issues/146);
`docs/upstream/core-random-multiply-loses-low-bits.md` is the report.

| today | under D2 |
|---|---|
| `Seed { state : Int, increment : Int }` | `Seed { state : UInt32, increment : UInt32 }` |
| `peel : Seed -> Int` | `peel : Seed -> UInt32` |
| `initialSeed : Int -> Seed` | `initialSeed : UInt32 -> Seed` |
| `shiftRightZfBy 0` after every step | **deleted** — `UInt32` is unsigned by construction |
| `unsignedRemainderBy`, `unsignedGreaterThan`, `unsignedToFloat` | **deleted** — they exist only because §I12 made the shift an identity before this type arrived |

~~Wrapping `UInt32` multiplication gives the same low 32 bits as the current
float64 emulation, so the generator is preserved bit-for-bit and existing seeds
reproduce existing sequences.~~ **It does not, and that is a feature.** Wrapping
multiplication gives the low 32 bits the algorithm asks for; float64 gives
something else whenever the product passes 2^53, which is all but about one
draw in 66. So **D2 changes `Random`'s
stream for every seed** — `accept/random-is-the-documented-pcg` is the eight
draws either way, with the expected rows computed from an independent BigInt
implementation rather than from either compiler. The sentence above was a
prediction made by reading `next` and assuming `peel` was the same shape; it is
the kind of claim that should have been a measurement from the start.

D2 still makes this module simpler and faster rather than harder, and it makes it
**correct**, which the original claim did not know was on the table.

**Two hazards, and the second arrived early.**

1. `Random.int : Int -> Int -> Generator Int` computes a range as `hi - lo`,
   which overflows for `Random.int minInt maxInt` once `Int` is 32-bit. The range
   computation moves to `UInt32`. Still wants a corpus entry —
   `accept/random-full-range` below.
2. **`shiftRightZfBy 0` stopped being a conversion at §I12, two steps before
   `UInt32` arrives to replace it.** A logical right shift yields an `Int`, so it
   is the identity, and a seed's state is a negative `Int` whenever its top bit
   is set. Four of `Random`'s five uses were sign-agnostic; two *readers* were
   not — `int`'s remainder and `float`'s `n0 > n1`, which swaps `nHi` and `nLo`
   for half of all pairs. Both are written unsigned in `Random` now, one over an
   exact `Float` path, both marked interim, and **both are deleted by this
   migration** rather than being carried into it. `Random.int 0 0xFFFFFFFF` in
   `independentSeed` is a third thing waiting on the same day: a literal outside
   `Int`'s range, which D63's check refuses at §I8 step 6. Reading it found an
   upstream defect that this migration deletes rather than fixes —
   `Random.int`'s power-of-two test truncates to int32, so a `range` of 2^32 + 1
   masks to `0` and every draw is the lower bound
   (`docs/upstream/core-random-int-truncates-above-2-32.md`, filed as
   [core#147](https://github.com/gren-lang/core/issues/147)). A `UInt32` `Seed`
   and a range computed at a declared width is the version of `int` that cannot
   have it.

## M5 · The full migration table

### `core`

| Module | API | Today | Under D2 | Why |
|---|---|---|---|---|
| `Time` | `Posix`, `posixToMillis`, `millisToPosix` | `Int` | **`Int64`** | epoch millis, §M3 |
| `Math` | `maxSafeInteger`, `minSafeInteger` *(added 2026-09-11)* | `Int` | **`Float`** | 2^53 − 1 is not an `Int`; it is the largest integer a `Float` holds exactly (R2) |
| `Time` | `Duration` and its combinators | — | **new** | §M3 |
| `Time` | `Zone` offset, `toYear` … `toMillis` | `Int` | `Int` | calendar components |
| `Random` | `Seed` state/increment, `peel`, `initialSeed` | `Int` | **`UInt32`** | §M4 |
| `Random` | `int` range arithmetic | `Int` | **`UInt32`** internally | overflow at `minInt`/`maxInt` |
| `Bytes` | `length` (`core/src/Bytes.gren:108`) | `Int` | `Int` | in-memory, §M1 |
| `Array`, `String` | `length` and all indices | `Int` | `Int` | in-memory, §M1 |
| `Stream` | `readCapacity`, `writeCapacity` | `Int` | `Int` | in-memory buffer sizes |
| `Crypto` | bit lengths, iteration counts, `getRandom*Values` counts | `Int` | `Int` | bounded by construction |

### `node`

| Module | API | Today | Under D2 | Why |
|---|---|---|---|---|
| `FileSystem` | `Metadata.byteSize` (`:267`) | `Int` | **`Int64`** | file size |
| `FileSystem` | `Metadata.blocks` (`:269`) | `Int` | **`Int64`** | scales with file size |
| `FileSystem` | `truncateFile` length (`:518`) | `Int` | **`Int64`** | file offset |
| `FileSystem` | `Metadata.blockSize` (`:268`) | `Int` | `Int` | a device constant |
| `FileSystem` | `deviceID`, `userID`, `groupID` (`:264-266`), `changeOwner` (`:367`) | `Int` | `Int` | **but see O3** — POSIX identifiers in what D24 wants to be a portable `os` API |
| `FileSystem.FileHandle` | `truncate` *(added 2026-09-11)* | `Int` | **`Int64`** | the same operation as `truncateFile`, through a handle |
| `FileSystem.FileHandle` | `readFromOffset`'s `offset`, `writeFromOffset`'s *(added 2026-09-11)* | `Int` | **`Int64`** | a file offset, by M1. The `length` beside it stays `Int`: it is a count of bytes about to be in memory |
| `Sqlite` | `lastInsertRowid` (`:157`) | `Int` | **`Int64`** | SQLite rowids are 64-bit |
| `Sqlite` | `changes` (`:156`) | `Int` | `Int` | a row count |
| `HttpClient` | `timeout`, `defaultTimeout` (`:143, 178, 188, 472`) | `Int` | `Int` | milliseconds; 2^31 ms is 24 days |
| `HttpClient` | `statusCode` (`:510`) | `Int` | `Int` | |
| `HttpServer`, `WebSocketServer` | `port_`, `connectionId`, close `code` | `Int` | `Int` | |
| `ChildProcess` | `maximumBytesWrittenToStreams` (`:85`), `runDuration` (`:280`) | `Int` | `Int` | in-memory cap; millis |
| `Node` | `exitWithCode`, `setExitCode` | `Int` | `Int` | 0–255 |
| `Terminal` | `colorDepth`, `columns`, `rows` | `Int` | `Int` | |

Anything file-shaped that O3's portable `os` API adds later — `seek`, `tell`,
`pread`/`pwrite` offsets, `sendfile` counts — is `Int64` by the §M1 rule and
does not need re-litigating per function.

## M6 · Corpus obligations

- `corpus/accept/time-past-2^31` — a timestamp after 1970 round-trips through
  `Posix` on every backend. Named in `DESIGN.md` §8 item 8.
- `corpus/accept/random-full-range` — `Random.int minInt maxInt` is uniform and
  does not overflow.
- ~~`corpus/accept/random-sequence-stable` — a fixed `initialSeed` reproduces the
  same sequence on all four backends, and the same sequence stock Gren
  produces.~~ **Written as `accept/random-is-the-documented-pcg`** (§I12.5), and
  the second half of that sentence is deleted rather than met: the sequence
  stock Gren produces is not the algorithm's. The case holds the four fork
  targets to the PCG stream, computed independently, and records stock's as a
  divergence.
- `corpus/accept/file-size-past-2^31` — `Metadata.byteSize` on a >2 GB file.
- `corpus/accept/duration-arithmetic` — `Time.add`/`Time.diff` round-trip.
