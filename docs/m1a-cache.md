# The artifact cache

Status: **built, 2026-09-06.** D96–D100.

Every build wrote compiled artifacts into `<project>/.gren/<key>/` and no build
ever read any of them back, so `gren make` had no incremental build at all: a
rebuild with nothing changed cost what a build from an empty cache cost, because
it *was* one. `docs/upstream/compiler-artifact-cache-is-write-only.md` is the
report of that against stock, and it ends by saying that the middle is the only
bad place to be — restore the cache or stop writing it. This is the restoring.

Governing decisions: **C10** (the Core wire format, which is what a cached
module's Core is written in), **C6** (a thing a second implementation has to
reproduce is stated over the content and never over a traversal or an incidental
property), **C19** (`main` is a declaration in Core, which is where the `Bool`
that used to travel in `d.dat` came from), **N10a** (`.gren/<key>/` names the
compiler *build*, which had to be true before this could be switched on), and
**D90** (the wire format has to be load-bearing rather than merely present).

**What was blocking it, and is not any more.** Four comments in the fork said the
same thing in four places — `Build.Module`'s `Cached` constructor, `Generate`'s
`programCore` and `ownCore`, and `Details.loadCores`' `ArtifactsCached` branch:
a cached module contributed *no Core*, because `.greni` holds an interface and
Core had no file. Restoring the cache with that still true would have produced a
silently smaller program. `docs/m1a-wire.md` §B11 recorded it as a hole the wire
format was going to fill and §B13 said, in as many words, "the artifact cache
stays broken; this work removes the reason it *cannot* be fixed and does not fix
it." D95 finished the format. This is the fixing.

---

## A1 · What the cache was, and the two things wrong with it

Stock's design, as far as it survived: `d.dat` holds the build's `Details` — the
project's module list, each module's imports, and the dependency solution's
shape. `i.dat` and `o.dat` hold the dependencies' interfaces and objects.
`.greni` and `.greno` hold one module's interface and object each. `Details.load`
read `d.dat` back, and a module listed in it that had not changed became
`SCached`, then `RCached`, and was never recompiled.

The reader for `d.dat` was removed upstream in June 2025 (`6a8ba651`) with the
rest of the Haskell package manager. The writer stayed. Because `d.dat` was what
carried the list of reusable modules, removing its reader also stranded the
`.greni` and `.greno` readers, which are still in the source and can no longer be
reached.

**And there is a second removal, which the upstream report does not have and
which matters more.** A month later, `0e9ad397` ("Avoid re-compiling files
multiple times") took the staleness fields out of `Details.Local`:

```haskell
 data Local = Local
   { _path :: FilePath,
-    _time :: File.Time,
     _deps :: [ModuleName.Raw],
-    _main :: Bool,
-    _lastChange :: BuildID,
-    _lastCompile :: BuildID
+    _main :: Bool
   }
```

The comment above the declaration was left in place and still describes all
three. So the cache was not merely unread by then: **it no longer held anything
that could decide whether a module was stale.** A `d.dat` reader put back on its
own would have reused every module it found listed, whatever had happened to the
sources. That is the shape of this work: the reader is the easy half.

## A2 · The insight, and it is a property of the fork rather than a cleverness

Stock reads source files itself, so the cheapest thing it has to compare is a
**modification time**. This fork does not read them. The frontend solves the
dependency graph in JavaScript and hands the builder every byte it will
compile — the project's sources as `Build.Sources`, and every dependency's as
`Gren.Details.Dependency` — before the build starts.

So the question "is this the same source I compiled last time" can be asked of
**the bytes**, and there is no reason to ask a clock instead. That is C6's
discipline arriving somewhere new: the wire format's three tables are ordered by
their content and never by a traversal, for the same reason a cache should be
keyed by content and never by a timestamp — both are properties that a second
implementation, or a second machine, has no way to reproduce.

What it buys, in both directions:

- `touch`, and a `git checkout` that restores a file unchanged, invalidate
  nothing. A time-keyed cache recompiles.
- Two edits inside one filesystem timestamp tick both invalidate. A time-keyed
  cache misses the second, and the coarser the filesystem's stamps the wider
  that window is.

It also disposes of a special case rather than reproducing it. Stock refuses to
reuse `d.dat` at all for a project with a filesystem-path dependency
(`containsLocalDeps`), because such a dependency's sources can change without
`gren.json` being touched. Here a local dependency's sources arrive in the
solution like any other's and are fingerprinted like any other's, so the case
that had to be excluded is just a case that invalidates when it changes.

## A3 · The decisions

### D96 · The cache is keyed on content, not on time

`Details` drops `_outlineTime` and gains `_fingerprint`, over the **whole
dependency set**: every package name, every module name and every byte of every
source, each length-prefixed, in ascending order. `Details.Local` drops nothing
and gains `_source`, the fingerprint of the bytes that module was compiled from.
No modification time is consulted anywhere.

### D97 · A fingerprint is a byte count and a 64-bit FNV-1a

`Gren.Fingerprint`, and it is not a cryptographic hash. Two different sources
with the same length *and* the same FNV-1a would be reported as the same source
and the compiler would reuse an artifact it should have rebuilt. Nothing here
defends against someone constructing that pair on purpose. What it defends
against is the ordinary case, and it is **strictly stronger than the
modification time it replaces**, which collides whenever a filesystem's clock is
coarser than a person's editing.

The count is free — the fold is walking the bytes anyway — and takes the failure
from "these two byte strings collide" to "these two byte strings collide *and*
are the same length". The length prefix on every run is what makes the fold over
a *sequence* of runs injective: without it a module named `Ab` holding `c` and
one named `A` holding `bc` feed the same bytes in the same order. That is D94's
length-prefixed sort key again, in a different place and for the same reason.

`Directories.artifactKey` was already an FNV-1a of its own over the backend
executable's identity; it uses this one now, so there is one such function in
the compiler rather than two.

### D98 · Core gets files, in C10's wire format, and `ArtifactsCached` is deleted

A project module's Core goes in **`.grenc`**, beside its `.greni`. The
dependencies' goes in **`c.dat`**, a `Data.Binary` map from module name to C10
bytes. Both are byte for byte what `GENG_DUMP_WIRE` writes and what
`harness/wire.py` decodes.

**Core does not get a `Binary` instance to suit the cache.** It has a format of
record, a schema, two codecs and a gate that holds them to each other; a second
encoding written for this file would be a format nobody checked. That was the
standing reason the four comments could not be answered before C10 existed, and
`Details`' old `Binary Artifacts` instance said so explicitly — it dropped
`_cores` on the way out and returned an empty map on the way in.

`i.dat` gains a writer at last (it had a reader and none), and `k.dat` is new:
the kernel modules' JavaScript did not travel this way before M1a re-targeted
the backend onto Core.

**`Extras` had two constructors and now has one.** `ArtifactsCached` meant "the
artifacts are on disk somewhere, ask again later", which is why every reader of
it returned a `Maybe` and why `Generate.programCore` had a `fromMaybe Map.empty`
standing exactly where a missing dependency would have produced a silently
smaller program. `load` reads the three files itself and falls back to building
when *any* of them will not load, so by the time anything holds a `Details` the
artifacts are in hand: `loadCores` and `loadKernels` are total functions and the
hazard is gone as a type rather than as a comment.

`Details` also loses its `Binary` instance. What `d.dat` holds is a `Header`,
which is a `Details` without its artifacts, and the two types being different is
what stops the artifacts from being written into it by accident or read back out
of it as empty maps.

### D99 · Build numbers come back, because content is not the only reason to recompile

`Details.Local` regains `_lastChange` — the build at which this module's
*interface* last changed — and `_lastCompile`, the build at which it was last
compiled. A module is recompiled when its `_lastCompile` is less than the
`_lastChange` of anything it imports.

That is a different question from D96's and neither implies the other. The case
it exists for needs three builds and two entrypoints:

1. `gren make AppA`. `AppA` and `Lib` are compiled.
2. `Lib` is edited so that its interface changes. `gren make AppB`. `Lib` and
   `AppB` are compiled; `AppA` is not part of this build at all.
3. `gren make AppA`, from sources that have not moved since step 1.

In step 3 nothing about `AppA`'s *bytes* says it is stale, and nothing about the
bytes of anything it imports does either — `Lib`'s source has not changed since
step 2. But `AppA` was compiled against the interface `Lib` had in step 1. The
pair of numbers is the only thing that catches it, and `harness/cache.py`'s
seventh check is that scenario with the staleness made visible.

### D100 · The gate builds twice and compares bytes

`harness/cache.py`. A cache is a claim that skipping work changes nothing, and
the only way to hold it to that is to do the work both ways and compare — byte
for byte, not answer for answer, for C10's own reason. §A8 is what it checks.

## A4 · What `d.dat` has to agree about, and what happens when it does not

Six things, and any one of them failing means a fresh dependency build:

| | |
|---|---|
| `d.dat` | is there and decodes |
| its `ValidOutline` | equals this build's — platform, source directories, exposed list |
| its `Fingerprint` | equals this build's dependency set, byte for byte |
| `i.dat` | is there and decodes |
| `c.dat` | is there, decodes, and every module in it decodes as C10 |
| `k.dat` | is there and decodes |

Then each of the project's own modules is checked separately, by D96's
fingerprint and D99's numbers, and its `.grenc` has to be there and decode as
well.

**`d.dat` is written last**, at the end of a successful build, and it is the file
that says the other four kinds may be believed. A build killed part way through
leaves artifacts that nothing will trust rather than a claim it did not finish
making good on. The cost of getting that wrong is one rebuild.

**A module whose Core will not encode is not cached and does not stop the
build.** D91's out-of-range `LIntLegacy` is the one thing a user can write that
`Core.Wire.encode` refuses, and a program containing one still compiles to
JavaScript. So `.grenc` is simply not written for it, and `c.dat` is not written
at all if any dependency module is in that position. The cache is allowed to be
slower and is never allowed to refuse a program that would otherwise have
compiled.

## A5 · Two bugs that only a working cache could have

**The one this work introduced and the gate caught.** A module whose own
`.grenc` has gone missing while everything it imports is still cached takes a
path nothing else takes: it is recompiled from a `DepsSame`, where the caller
has *not* loaded any interfaces because nothing changed. The first version
passed `Map.empty` there. `harness/cache.py`'s check 6a is that case — delete
one `.grenc`, leave the rest of the cache alone — and it is in the gate because
it is not in any of the others.

**The one that was already there.** `Make.isMain` decided whether a module is
the program's entry point two different ways. A `Build.Fresh` module was asked
its Core, through C19's `Core._moduleMain`, which is `Just` only when the
binding's *type* makes it a program. A `Build.Cached` module was asked a `Bool`
the builder had put in `d.dat`, set by a syntactic scan for a top-level value
named `main`. Those are not the same question, and a module with a `main` that
is an ordinary value would have been a program when it came from the cache and
not one when it was freshly compiled. Nothing could reach it while `RCached` was
unreachable. Both cases ask Core now, and `Details.Local` no longer stores the
flag — one fewer thing for the cache to carry and keep true.

## A6 · What it cost and what it bought

Measured with the `-O2` build, which is not the one the harness runs. Times are
the best of five, whole-command wall clock, so each includes about 50 ms of node
starting the front-end bundle. "was" is the same binary with the dependency
artifacts not written, which reproduces the pre-D96 build to within 2%.

A synthetic project of N modules in a chain, on top of the corpus's three
dependencies — 47 dependency modules in every row:

| own modules | was, cold | now, cold | now, warm | one edit |
|---|---|---|---|---|
| 10 | 188 ms | 365 ms | **153 ms** | 156 ms |
| 50 | 251 ms | 409 ms | **192 ms** | 185 ms |
| 200 | 381 ms | 551 ms | **239 ms** | 244 ms |
| 500 | 658 ms | 848 ms | **349 ms** | 358 ms |

**The cold penalty is a constant and the warm saving is not.** Every row pays
about 175 ms more on a cold build and that number does not move, because it is
the dependency artifacts and the dependency set is the same in every row. The
saving grows with the project: 19% at ten modules, 47% at five hundred. Builds
to break even: 5.1, 2.7, 1.2, 0.6.

**Where the 175 ms goes, and it is not where it looks.** Split three ways at
`-O0`, writing `i.dat` costs 4 ms, writing `k.dat` costs nothing measurable, and
writing `c.dat` costs 528 of 545. It is not the file — 307 KiB — it is
**encoding 47 modules of Core to C10**, which is the first time the wire format
has been on a build's critical path. `GENG_WIRE=1`, which encodes *and* decodes
everything, costs 672 ms on the same project by the same measurement. D90 asked
for the codec to be load-bearing rather than merely present; this is what that
turned out to mean.

**Writing `.grenc` is free**, which is the one number that had to be checked
before this design was allowed to stand. The `Core.Module` in a `Build.Result`
carries no bang precisely so that a build generating no code never forces the
lowering, and writing the file forces it on every build of every module. It
measured 1246 ms against 1261 ms with the write removed — noise — because
`gren make` generates code and `Generate` was going to force it anyway. So there
is no conditional write and no mode where `d.dat` and the `.grenc` files
disagree about what is cached.

What the cache holds, for the corpus's own shell: 307 KiB `c.dat`, 253 KiB
`i.dat`, 149 KiB `k.dat`, then 2 KiB of `d.dat` and a few KiB of `.grenc` and
`.greni` per module.

## A7 · What the corrupt-file message said, and says now

`File.readBinary` printed eight lines ending in "Please report this to
https://github.com/gren-lang/compiler/issues" for any artifact that would not
decode. That is the upstream report's second consequence, and it was harmless
while nothing read the cache back. It is not harmless now: every caller of that
function reads the artifact cache, every one of them recompiles what it could
not read, and a truncated file is what a killed build, a full disk or a copied
tree leaves behind. It is one line now, still on stderr, and it says the artifact
was ignored and the module recompiled.

## A8 · The gate

`harness/cache.py`, and it is the seventh. Six checks per corpus accept case,
plus one authored scenario:

1. **A warm build is byte-identical.** Cold, then again with nothing touched:
   the generated JavaScript must be the same bytes and the second build must
   have recompiled **nothing at all**.
2. **The Core the backend was handed is the same Core.** The same two builds
   with `GENG_DUMP_PROGRAM_CORE` on, compared as directories. This is what says
   the round-trip through `.grenc` and `c.dat` gives back the module that went
   in; check 1 would pass if the backend were handed something different that
   happened to generate the same JavaScript.
3. **The program still prints what it printed.**
4. **A modification time is not a reason to recompile.** Every source is
   `touch`ed and everything must still be reused — D96, as a test.
5. **A changed byte is.** A comment is added to one module; that module, and
   only that module, must be recompiled, because its interface did not move.
6. **A damaged cache is a slow build and not a wrong one.** One `.grenc`
   deleted with the rest intact (§A5's first bug), and then every file under
   `.gren/` overwritten with garbage. Both must produce the cold build's bytes.
7. **The module nobody rebuilt** — D99's three-build scenario, authored here
   rather than taken from the corpus because it is a sequence of builds and not
   a program. `Lib` gains a constructor *in front of* `Square`, so a stale
   `AppA` tests the wrong tag and prints the wrong answer instead of failing.

**What makes any of this testable is that a build says what it recompiled.**
`GENG_DUMP_CORE` is written by `Compile`, one file per module, as each module is
lowered — so a module that came out of `.gren/` leaves no file, and the dump's
contents are exactly the set that was *not* reused. Without it a cache gate can
only say the answers match, which is what a cache that never hits also does.

`harness/core-golden.py` needed one change for the same reason from the other
side: it compares what the frontend lowered against what the backend was handed,
and a warm build lowers a subset. It throws the cache away before any compile
that dumps Core, which is what it was doing anyway while the cache did nothing.

**It stays in the default gate set at full size** — asked and answered
2026-09-07. Seventeen checks over six builds a case is **~65 s**, which is the
slowest of the eight gates by a wide margin, and the alternative on offer was a
`--quick` subset. There is no version of this gate that is quick and still
means anything: every one of the six builds exists because dropping it lets a
specific wrong answer through, and the byte-for-byte comparison is the whole
claim. A gate that a cache bug can pass is not cheaper, it is absent.

## A9 · What is left

**The dependency artifacts are in the wrong place.** `c.dat`, `i.dat` and
`k.dat` are the same bytes for every project that resolves to the same package
versions and is built by the same compiler, and they sit in the *project's*
cache, so every project pays the 175 ms and every fresh checkout pays it again.
They belong in the package cache, keyed by the package set and
`Directories.artifactKey` — which is roughly where stock kept them, as
`artifacts.dat` under `~/.cache/gren/<version>/packages/`, before that half was
removed too. That is a decision with its own questions (what identifies a
package set; what a local-path dependency does to it) and it is not taken here.

**`gren docs`, `gren package bump` and `gren package diff` share the project's
cache and should not.** Building the *published* version's docs in the current
project's directory writes that version's artifacts under the current project's
key. It is correct — every fingerprint disagrees, so everything is recompiled —
and it costs one wasted rebuild afterwards. It was already true before this
work, because `Build.fromExposed` already wrote `.greni` and `d.dat` there.

**The release build had never been run.** Getting the `-O2` numbers in §A6 meant
fixing five `-Werror` warnings that had accumulated in the fork's own code: two
shadowed names, an unused binding and an unused parameter in
`Generate.CoreJS.Expression` (both already noted as a tidy-up), and a
non-exhaustive case in `Generate.LowC.repOfExpr` that `Core.Low`'s `XBounce`
had been added past. Only the last was a real gap, and it is unreachable — a
trampoline jump is a statement in tail position and is never asked what it is
worth — but nothing said so until the compiler asked.
