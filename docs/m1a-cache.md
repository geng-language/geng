# The artifact cache

Status: **built, 2026-09-06** (D96–D100); **the dependencies' half moved to the
package cache, 2026-09-07** (D101, D102).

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

*Half of this was superseded a day later.* `c.dat`, `i.dat` and `k.dat` are
gone: a dependency's interfaces, Core and kernel chunks are one file per package
version in a cache shared by every project on the machine (D101). The
**encodings** are unchanged — C10's wire format for the Core, `Data.Binary` for
the rest, and Core still has no `Binary` instance of its own — and so is
everything below about `ArtifactsCached`.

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

Three things, and any one of them failing throws away everything this project
had compiled:

| | |
|---|---|
| `d.dat` | is there and decodes |
| its `ValidOutline` | equals this build's — platform, source directories, exposed list |
| its `Fingerprint` | equals this build's dependency set, byte for byte |

Then each of the project's own modules is checked separately, by D96's
fingerprint and D99's numbers, and its `.grenc` has to be there and decode as
well.

It was six things until D101, because `i.dat`, `c.dat` and `k.dat` were in this
project and `d.dat` was what said they could be believed. They are not any more,
and the dependencies are not conditional on this file at all: each package's
artifacts are named by a fingerprint of what went into them, so a project that
loses its `d.dat` recompiles its own modules and reads every dependency for
nothing.

**`d.dat` is written last**, at the end of a successful build. A build killed
part way through leaves `.greni` and `.grenc` files that nothing will trust
rather than a claim it did not finish making good on. The cost of getting that
wrong is one rebuild.

*That paragraph was not true until 2026-11-22* (review-2026-11-21 B1, B3).
Something did trust those files: a recompiled module's interface was compared
with whatever `.greni` was on disk, so a build that wrote `Lib`'s new one and
died before `d.dat` left the next build finding `Lib` unchanged and serving
its importers compiled against the old one, a type error turned into a
running, wrong program. A `.grenc` was believed if it decoded, and 17 of one
file's 1,822 prefixes do; truncated to one of them the program built with
`Success!` and failed when it ran. Now `d.dat` records, beside each module's
build numbers, the fingerprints of the `.greni` and `.grenc` that build
wrote (`Details.Local`'s `_interface` and `_core`). A module is cached only
if its `.greni` on disk is the recorded one, its `.grenc` is read only if it
is the recorded one, and a recompiled module's interface is "the same" only
if it is the one recorded. The three files are written to a temporary file
and renamed into place. `harness/cache.py`'s tenth check is both scenarios.

**A module whose Core will not encode is not cached and does not stop the
build.** D91's out-of-range `LIntLegacy` was the one thing a user could write
that `Core.Wire.encode` refuses, and a program containing one still compiled to
JavaScript. So `.grenc` is simply not written for it, and a dependency whose
Core will not encode leaves no file in the shared cache at all rather than a
file with a module missing from it. The cache is allowed to be slower and is
never allowed to refuse a program that would otherwise have compiled.

*As of D2's flag day nothing a user writes reaches that path* (`m1b-int.md`
§I20): the constructor is deleted and D63's range check refuses the literal in
the frontend. What is left in the `Left` branch is an internal invariant, and the
policy is kept unchanged because it is the right policy for that too.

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

What the cache held, for the corpus's own shell: 307 KiB `c.dat`, 253 KiB
`i.dat`, 149 KiB `k.dat`, then 2 KiB of `d.dat` and a few KiB of `.grenc` and
`.greni` per module. The first three are the ones D101 moved out of the project
a day later — 709 KiB of it, in every project, all of it the same bytes.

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
plus three authored scenarios — the last two added by D101, and described in
§A10 rather than here:

1. **A warm build is byte-identical.** Cold, then again with nothing touched:
   the generated JavaScript must be the same bytes and the second build must
   have recompiled **nothing at all**.
2. **The Core the backend was handed is the same Core.** The same two builds
   with `GENG_DUMP_PROGRAM_CORE` on, compared as directories. This is what says
   the round-trip through `.grenc` and the dependencies' file gives back the
   module that went in; check 1 would pass if the backend were handed something
   different that happened to generate the same JavaScript.
3. **The program still prints what it printed.**
4. **A modification time is not a reason to recompile.** Every source is
   `touch`ed and everything must still be reused — D96, as a test.
5. **A changed byte is.** A comment is added to one module; that module, and
   only that module, must be recompiled, because its interface did not move.
6. **A damaged project cache is a slow build and not a wrong one.** One
   `.grenc` deleted with the rest intact (§A5's first bug), and then every file
   under `.gren/` overwritten with garbage. Both must produce the cold build's
   bytes. The same question about the *shared* cache is check 8.
7. **The module nobody rebuilt** — D99's three-build scenario, authored here
   rather than taken from the corpus because it is a sequence of builds and not
   a program. `Lib` gains a constructor *in front of* `Square`, so a stale
   `AppA` tests the wrong tag and prints the wrong answer instead of failing.

**What makes any of this testable is that a build says what it recompiled.**
`GENG_DUMP_CORE` is written by `Compile`, one file per module, as each module is
lowered — so a module that came out of a cache leaves no file, and the dump's
contents are exactly the set that was *not* reused. `Gren.Details` compiles a
dependency with the same function, so this holds for dependencies too, which is
what lets check 8 exist. Without it a cache gate can only say the answers match,
which is what a cache that never hits also does.

`harness/core-golden.py` needed one change for the same reason from the other
side: it compares what the frontend lowered against what the backend was handed,
and a build that reuses anything lowers a subset. It throws the cache away
before any compile that dumps Core, which is what it was doing anyway while the
cache did nothing — both caches, since D101.

**It stays in the default gate set at full size** — asked and answered
2026-09-07. Nineteen checks over six builds a case is **~55 s**, which is the
slowest of the eight gates by a wide margin, and the alternative on offer was a
`--quick` subset. (It was ~65 s before D101, and is faster now for the reason
the change was made: the 46 dependency modules are compiled once for the whole
run rather than once per case.) There is no version of this gate that is quick and still
means anything: every one of the six builds exists because dropping it lets a
specific wrong answer through, and the byte-for-byte comparison is the whole
claim. A gate that a cache bug can pass is not cheaper, it is absent.

## A9 · What was left when the cache was built

**The dependency artifacts are in the wrong place.** `c.dat`, `i.dat` and
`k.dat` are the same bytes for every project that resolves to the same package
versions and is built by the same compiler, and they sit in the *project's*
cache, so every project pays the 175 ms and every fresh checkout pays it again.
They belong in the package cache, keyed by the package set and
`Directories.artifactKey` — which is roughly where stock kept them, as
`artifacts.dat` under `~/.cache/gren/<version>/packages/`, before that half was
removed too. That is a decision with its own questions (what identifies a
package set; what a local-path dependency does to it) and it is not taken here.

> **Taken 2026-09-07 — §A10, D101 and D102.** Both questions turned out to have
> the same answer, and it was already in the compiler.

**Two builds compiling the same package at the same moment both compile it.**
There is no lock, only a rename: the cache deduplicates the *bytes* and not the
work, so a cold machine running two builds at once pays twice. Fixing that means
a lock file and everything a lock file brings — a stale one after a kill, a
timeout to choose — for a case that happens once per package per machine. It is
noted rather than argued.

**`gren docs`, `gren package bump` and `gren package diff` share the project's
cache and should not.** Building the *published* version's docs in the current
project's directory writes that version's artifacts under the current project's
key. It is correct — every fingerprint disagrees, so everything is recompiled —
and it costs one wasted rebuild afterwards. It was already true before this
work, because `Build.fromExposed` already wrote `.greni` and `d.dat` there.

> **Cheaper than it was, and still open — §A11.** The dependencies are no longer
> part of what those commands throw away.

**The release build had never been run.** Getting the `-O2` numbers in §A6 meant
fixing five `-Werror` warnings that had accumulated in the fork's own code: two
shadowed names, an unused binding and an unused parameter in
`Generate.CoreJS.Expression` (both already noted as a tidy-up), and a
non-exhaustive case in `Generate.LowC.repOfExpr` that `Core.Low`'s `XBounce`
had been added past. Only the last was a real gap, and it is unreachable — a
trampoline jump is a statement in tail position and is never asked what it is
worth — but nothing said so until the compiler asked.

---

## A10 · The dependencies are the machine's, not the project's

Compiling `gren-lang/core` produces the same interfaces, the same Core and the
same kernel chunks for every project that compiles it against the same versions
of the same packages with the same compiler. §A6 measured what putting that in
the project cost: **175 ms on every cold build of every project**, essentially
all of it encoding the dependencies' Core to C10, plus 709 KiB per project of
files that are byte for byte identical between them.

§A9 left two questions in the way. **What identifies a package set**, and **what
a local-path dependency does to it** — a dependency whose sources can change
with nothing in anyone's `gren.json` moving, which is the case stock refuses to
cache at all (`containsLocalDeps`). Both dissolve the moment the key stops being
a package *set*.

### D101 · A compiled package is named by what went into it, and that name is machine-wide

One file per package version, at
`~/.cache/gren/<artifact key>/artifacts/<author>/<name>/<version>/<fingerprint>.dat`,
holding that package's interfaces, its Core in C10's wire format, and its kernel
chunks. `Directories.getArtifactCache` and `Directories.packageArtifacts`.

**The fingerprint is a Merkle hash, not a checksum of a directory.** One
package's number is its name, its version, every byte of every one of its
sources — names and sources length-prefixed, as D97 requires — and then **the
fingerprints of the packages it was compiled against**, each as its two 64-bit
halves, in ascending package order.
`Gren.Details.packageFingerprints` computes the whole map at once, defined
recursively through itself, which works because a package dependency graph is
acyclic and `build` already deadlocks on one that is not.

That shape is what answers both of §A9's questions, and it answers them by
making them go away:

- *What identifies a package set?* Nothing has to. A package's artifacts depend
  on that package and on what it was compiled against, and the fingerprint says
  exactly that and nothing more. Two projects sharing `core` but disagreeing
  about everything above it still share `core`. Adding a dependency to a project
  recompiles that dependency and nothing else — where a set-keyed cache would
  have re-paid the whole of it.
- *What does a local-path dependency do to it?* Nothing. Its sources are in its
  fingerprint like any other's (D96 already made sure the compiler is handed
  them), so editing one gives it and everything above it new names, and gives
  everything below it the old ones. The case stock had to exclude is a case that
  invalidates when it changes, one package at a time.

**What is cached is what compiling the package produced, before the project has
a view of it.** `Details.addInterfaces` privatizes a whole package's interfaces
when the *project* depends on it only indirectly, and that is a fact about the
project, not about the package. Caching the privatized map would have let a
project that depends on `url` directly hand its view to one that does not, and
the second project could then import modules it has no right to. So the file
holds `DepArtifacts` as `build` produced it and the privatizing happens on the
way out, every build, for nothing.

**Written by rename** (`File.writeBinaryAtomic`), which nothing in the project
cache needed. Two builds of one project at once were always a race that nothing
here pretends to settle; two unrelated projects compiling `gren-lang/core` at the
same moment is ordinary. The loser must leave a whole file rather than a
truncated one — and both are writing the same bytes anyway, because the file
name is the fingerprint of what went into it.

### D102 · `i.dat`, `c.dat` and `k.dat` are deleted, and with them the second path through `load`

`Details.load` had two paths: `reuse`, which read `d.dat` and the three artifact
files and returned; and `verifyDependencies`, which compiled everything. The
three files are gone, so the first path has nothing left to do and
`verifyDependencies` runs on **every** build, reading each package's file or
compiling it.

One path rather than two is the substance rather than a tidy-up. The path that
skipped `verifyDependencies` was the path that could not notice a package it had
not compiled, and `readArtifacts`' "all three or none" rule existed because a
project holding the interfaces and not the Core would link a program with
modules missing from it. Neither is expressible now: a package is one file, and
every package goes through the one function that reads or builds it.

Two things followed:

- **`Header` loses its foreigns.** `d.dat` stored the map from module name to
  the packages exposing it, because the `reuse` path had no artifacts to derive
  it from. `verifyDependencies` derives it on every build now, so storing it
  would be a second copy that could disagree with the first. What `d.dat` holds
  is exactly what nothing else can say: the project's own modules' fingerprints
  and imports, and D99's build numbers.
- **A project that loses `d.dat` no longer recompiles its dependencies.** It
  recompiles its own modules, and reads all 46 dependency modules for nothing.
  `rm -rf .gren` costs what the project is worth and not what the world is.

### What it cost and what it bought

Same method as §A6: the `-O2` build, a synthetic project of N modules in a chain
on the corpus's three dependencies (46 dependency modules in every row), best of
five, whole-command wall clock including about 50 ms of node starting the
front-end bundle. Both columns were measured in the same session, from two `-O2`
builds of the fork with and without this change, because §A6's numbers were
taken on another day and the two are not comparable to 20 ms.

| own modules | before, fresh checkout | after, fresh checkout | after, nothing cached anywhere | warm |
|---|---|---|---|---|
| 10 | 367 ms | **161 ms** | 381 ms | 153 ms |
| 50 | 411 ms | **202 ms** | 421 ms | 186 ms |
| 200 | 488 ms | **283 ms** | 497 ms | 212 ms |
| 500 | 671 ms | **446 ms** | 642 ms | 274 ms |

"Fresh checkout" is the case this was for: `.gren/` empty, the packages already
compiled by some other project on this machine. It costs **206, 209, 205 and
225 ms less**, which is a constant and not a proportion, because it is the
dependencies and the dependency set is the same in every row. At ten own modules
that constant is 56% of the build.

**The truly cold build did not get slower**, which is what D102 had to be
checked for: `verifyDependencies` runs on every build now, where before a warm
build skipped it entirely. 381/421/497/642 against 387/399/509/671 — the same
within the noise of the measurement. So is the warm build, at 153/186/212/274
against 165/198/223/294; reading three big files and reading one per package are
the same work, and the second parallelizes slightly better.

**And it is 701 KiB once instead of 701 KiB per project**: `gren-lang/core` is
446 KiB of it, `node` 221 KiB and `url` 34 KiB, each one file. What is left in a
ten-module project's `.gren/` is 7.4 KiB — 2.7 KiB of `d.dat` and the rest
`.greni` and `.grenc`. §A6's 709 KiB and this 701 KiB are the same three
packages' artifacts split a different way — one file per artifact kind then, one
file per package now — so the difference is framing rather than content.

### The gate

`harness/cache.py` gains two checks and a `GREN_HOME` of its own.

**The dependencies nobody recompiled** is three projects in three directories:
the first compiles the dependencies, the second must compile **none** of them
and generate the same JavaScript, and the third must survive every file in the
shared cache being overwritten with something that is not an artifact — by
recompiling all of them and still generating the same JavaScript.

**The local dependency nobody special-cased** is the claim above about
`containsLocalDeps`, written down as a build rather than as a sentence. A
package outline in a directory, an application that depends on it as
`local:…`, and then an edit to that package's source: exactly that package and
the project module importing it may be recompiled, and nothing from the
registry. Stock will not cache such a project at all, and the reason this one
can is two decisions old before it reaches the shared cache.

Both can ask what they ask because `GENG_DUMP_CORE` is written by `Compile`,
which is the same function `Gren.Details` compiles a *dependency* with. A
dependency served from the shared cache leaves no file exactly as a project
module served from `.gren/` leaves none, so the dump is the set of modules that
were not reused, dependencies included.

**The home is the harness's, and that is new.** Every gate here could make a
build cold by deleting `.gren/`, which is inside the workspace it owns. The
thing this check is about is deliberately *not* inside any workspace, and the
two ways out of that were both wrong: deleting a directory in the user's real
cache is reaching outside the harness, and leaving it alone makes the result
depend on what the user last compiled. So `run.gren_home` builds a `GREN_HOME`
under `.harness-work/` with the downloaded package **sources** symlinked in from
the real one — they cost a network to make and cannot vary with the compiler
build — and nothing with `-geng.` in its name, which is exactly this fork's
output.

`harness/core-golden.py` needed the same home for the reason it needed to delete
`.gren/` in the first place: it compares what the frontend lowered against what
the backend was handed, and a build that reuses anything lowers a subset. It
threw the project cache away before every compile that dumps Core; it throws
both away now.

## A11 · What is left

**Nothing evicts anything.** A file in the shared cache is named by its content,
so a package rebuilt against a new solution leaves the old file behind, and
every rebuild of the fork gets a fresh `Directories.artifactKey` and therefore a
fresh directory. That is the right default — the cost of a wrong answer here is
a wrong program, and the cost of a stale file is disk — but `~/.cache/gren/`
grows without bound and nothing in the compiler prunes it. Stock has the same
problem with `packages/`, and neither has a `gren clean`.

**Two builds compiling the same package at the same moment both compile it.**
There is no lock, only a rename: the cache deduplicates the *bytes* and not the
work, so a cold machine running two builds at once pays twice. Fixing that means
a lock file and everything a lock file brings — a stale one after a kill, a
timeout to choose — for a case that happens once per package per machine. It is
noted rather than argued.

**`gren docs`, `gren package bump` and `gren package diff` share the project's
cache and should not.** Building the *published* version's docs in the current
project's directory writes that version's artifacts under the current project's
key. It is correct — every fingerprint disagrees, so everything is recompiled —
and it costs one wasted rebuild afterwards. D101 took the dependencies out of
what is thrown away, so what is left is the project's own modules; the fix is
still a scratch directory rather than the project's.
