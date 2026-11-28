# M4 · puritty's pages held affinely (survey for D1027, 2026-11-01)

*The ownership mark is written `taken` here; it was `moved` until 2026-11-07
(Dnene18, `open-items.md`), and commit messages before then use that word.*

Status: **survey, answered 2026-11-01 (§OP10, D1031–D1035): all five
leanings taken; §OP11 explains D1034, which Gilbert then asked built
first, and §OP12 builds it. §OP13 builds D1031 and D1032. §OP15 builds
puritty's rewrite (D1035) and finds two things in the compiler it needs
first, the marks over a builder of affine records and the drops through a
loop; §OP16 asks Gilbert about them, and §OP17 has his answers (D1036–D1039):
the marks are surveyed next. §OP18 builds D1036 and D1037, and §OP19
lands the rewrite in puritty (D1038). §OP20 leaves `dropOver`'s page to
the collector (D1040), which closes D1027. §OP21 measures what freeing it
buys, finds §OP20 underestimated it, and asks Gilbert about a rule;
§OP22 has his answers and builds it (D1041). §OP23 fixes a wrong drop
puritty's fuzzer found (D1046), and §OP24 the root numbers it found
colliding (D1047).** Measured against
puritty 60a4d07, geng-lang 83114c9a and the compiler 60bf73b8. The census
is `bench/owned-pages/census.sh`, which needs nothing built beyond the
compiler.

Governing decisions: **D901** (cold scrollback as pages of `Bytes`),
**D918**–**D922** (affine builders; a record holding one is affine),
**D928**–**D937** (borrows, lends, splitters refused at an affine element),
**D996**/**D1016** (primitives that keep an element twice), **D1018**
(`Bytes.fromUInt8s`), **D1026** (a builder's buffer freed where the checker
sees it dropped), **D1027** (this), **D1028** (the collector stays).

D1027 says: puritty's pages hold their bytes affinely, with an owned bytes
type in `core` (`m4-free.md` §FR6 a), so that the resize that consumes the
old pages drops them and D1026's pass frees them. It starts as a survey of
what reads a page and whether each read can borrow. The pages are three
quarters of what a resize leaves dead, and all of the gain on large
histories (§FR4).

## OP1 · What was asked, and what was found

| found | § |
|---|---|
| **Every read of a page can borrow.** 40 functions read one; none keeps a page or a view of one past the resize or dump it serves, except `Recut`'s three records that hold a `Bytes` view while new pages are written | OP2, OP4 |
| **A page made affine, with nothing else changed, gives 16 refusals in three modules**, in five shapes: a record update that reads a page after moving it (3), a copy of the pages' builder (2), a function that answers a page it was only lent (4), an array of pages split and read again (3), and a lent page handed to `Maybe.map` (4) | OP3 |
| **Each shape has a rewrite in puritty under today's rules.** No new checker rule is needed. One refusal is the checker being less exact than it could be (`Maybe.map` over a borrow whose callback only looks), and `when` gets around it | OP3, OP7 |
| **What a page holds makes three more sites the census cannot show**: `Recut`'s `Out.pend`, `Span.text` and its chunk source each store a `Bytes` view of an old page's text. Under an owned type they hold the page's index instead, and the copy reads the page at that point | OP4 |
| **Pages die in six places**: a resize's old pages after they are cut again, the pages a resize takes back into the ring, the oldest page over the byte limit (`dropOver`, during output as well as at a resize), and the whole scrollback at ED 3 and at RIS | OP5 |
| **Dropping pages during output saves memory, not collections.** Feeding `gitlog` at the default 4 MB limit runs 3 full collections, the same as with no limit, and the heap ends at 49 MB against about 5 MB live | OP5 |
| **`Builder UInt8` as the owned type works natively, and costs memory everywhere else.** Natively it holds a byte an item. On node it is an array of numbers and on the BEAM a tuple or tree, so a page would take several times its bytes there. That loses D901's point | OP6 |
| **A new affine `Bytes` type in `core`, read-only and laid out as `Bytes` is, fits all three backends.** Natively it is a `geng_bytes`, the struct a `Bytes.Transient` already is, and its drop is one `GC_free`. On node it is a `Uint8Array` and on the BEAM a binary, and its drop does nothing there | OP6 |
| **The compiler needs two things D1026 does not do**: the new type's drop, and dropping through an `Array` or `Builder` of affine records, element by element. D1026 drops only a record's own fields | OP7 |
| **What it buys is §FR4's measurement**: the pages column against the ring column, for example 57 ms to 43 for 20 resizes of the 100,000-row line. Nothing more is copied than today: a resize copies each old byte once either way | OP8 |

## OP2 · What reads a page

Read from the code. A page is `{ text : Bytes, heads : Bytes, runs : Bytes,
cols : Int, plain : Plainness }` (`Vt.Term`). The scrollback, `Back`, holds
them in `pages : Builder Page` from slot `head` on, so `Back` is already
affine through the builder (D921). `Page` is not affine today.

| reader | module | what it does with a page | can it borrow |
|---|---|---|---|
| `pagesOf` | `Pages` | copies the live slots into an `Array Page` (`Builder.slice`) | it is the copy. Under an affine page it goes, and its callers read the slots in place |
| `pageBytes`, `lastWrapped`, `plainHeads`, `pageRowsOf`, `unpackPage`, `unpackRows` | `Pages` | read lengths, headers, text and runs, and answer fresh arrays of cells | yes: they only look |
| `u16At`, `unpackRuns`, `unpackText`, `startsMark`, `decodeAt` | `Pages` | read a `Bytes` handed to them (a page's field) | yes. Retyped to the owned type |
| `settlePlain` | `Pages` | answers the page with `plain` decided | no: it answers the page. A resize settles the pages in place first (OP3 c) |
| `pushPage`, `backOf`, `dropOver`, `compact` | `Pages` | move pages into or within `back.pages`, and read their lengths | they take pages, as they should; three read a page after moving it (OP3 a) |
| `readPages` | `Resize` | `pageRowsOf` each page, reflowed to the screen's width | yes |
| `resizeScreen`, `pullUntil`, `lineStart` | `Resize` | read the last page's header, split the array to read the newest `k` pages (`Array.dropFirst`), and keep the oldest (`Array.takeFirst`) | the reads can, with ranges for the splits (OP3 d). The kept pages are moved |
| `recut`, `lines`, `anyLine`, `gather`, `lastSource`, `plainSpans`, `fastLine`, `slowLine`, `rowAt` | `Recut` | read headers, text and runs, and write new pages | yes, apart from three records that store a view of a page's text (OP4) |
| `scan`, `runsEnd`, `zeros`, `skipCells`, `copyRange`, `styleCells` | `Recut` | read a `Bytes` handed to them | yes. Retyped |
| `popLast` | `Recut` | takes the last new page's last row off it, as slices of the page | no: it answers the page. It takes the last page moved and shortens it (OP3 c) |
| `historyRows` | `Dump` | `readPages` of `pagesOf` | yes, over the slots in place |
| `recutHolds` | `Vt` | `readPages` and `recut` of `pagesOf`, for the fuzzer | yes, as `historyRows` |
| `byteAt` | `Cell` | one byte of a `Bytes` | yes. It also reads the parser's input, which stays `Bytes`, so the owned type needs its own |

That is 40 functions, counting `byteAt`. None outside the core reads a page: the harness, the fuzzer and the probes see
the scrollback only through `Vt.dump`, `historyBound` and `recutHolds`. The
`gcpause` and `core` probes have pages of their own.

## OP3 · What the checker refuses

`bench/owned-pages/census.sh` copies puritty's `vt` and `core-bench`, adds
one field to `Page`, `own : Builder UInt8`, set to `Builder.empty 0`
wherever a page is made (`affine-page.diff`, three lines), and builds with
the checker on. The builder makes the page affine (D922) and changes
nothing a page holds, so each refusal is a place that copies, splits or
keeps a page. 16 refusals (`refusals.txt`):

| shape | where | the refusal | the rewrite |
|---|---|---|---|
| **a. read after a move** | `pushPage` (Pages:252), `backOf` (274), `dropOver` (299) | `{ back \| pages = Builder.pushLast page …, bytes = … pageBytes page }` moves the page, then reads it (D934's order) | read the lengths first, in a `let` |
| **b. a copy of the builder** | `compact` (313), `pagesOf` (370) | `Builder.slice` keeps its element twice (D996) | `compact` moves: `Builder.fromArray (Array.dropFirst head (Builder.toArray pages))`, each step taking what the last answered. `pagesOf` goes: its readers fold over slots `head` to the end with `Builder.get`, which lends |
| **c. a lent page answered** | `settlePlain` (Pages:327), `blank` (Recut:99), `popLast` (358), `recut`'s `Array.map settlePlain` (92) | a parameter that only looks is answered or stored (D920); `Array.map` lends each element (D956) | `blank` and `popLast` take theirs `taken`. `settlePlain` is run by the resize over its own pages with `Builder.update` before it lends them to `recut`, so `recut` only reads. `popLast` takes the last page out with `Builder.swap` and shortens it |
| **d. a split read again** | `pullUntil` (Resize:382, twice), `resizeScreen` (200) | `Array.dropFirst (count - k) pages` takes the array, which is then read again, and `pullUntil`, `recut` and `Array.takeFirst` each take it in turn | `readPages` and `recut` take a range of indexes and lend the array. The one branch that keeps old pages as they are (no change of width) moves them with `Array.takeFirst` as its last use |
| **e. a lent page to `Maybe.map`** | `fastLine` (Recut:611, and the fold's closure at 608), `anyLine` (229, which follows from 611), `resizeScreen` (Resize:168) | `Maybe.map .text (Array.get i pages)` and `Maybe.map lastWrapped (Array.last pages)`: `Maybe.map` hands its contents over (D936), and a borrow cannot be handed over | `when Array.get i pages is Just p -> p.text`. The callback only looks, and the result holds nothing affine, so a checker could accept it (OP7) |

The census stops at the refusals it finds. The rewrites were read, not built. So
a second round, after them, may find more. `Dump` and `Vt` gave none,
since they reach the pages only through `pagesOf`, whose result is a fresh
array.

## OP4 · What the census cannot show: views of a page's text

The census leaves `text`, `heads` and `runs` as `Bytes`, so it says nothing
about where a page's bytes are held apart from the page. Under an owned
type, a value read out of a page's field is a borrow (D928). It may be
read and handed to what only looks. It may not be stored. Three records in
`Recut` store one:

- **`Out.pend`** (Recut:53), the slice of a source page's text that the
  next slice of the same page extends (`sliceIn`), flushed into
  `Out.pieces` as a `Bytes.slice`, a view.
- **`Span.text`** (Recut:480), each page's part of a plain line
  (`plainSpans`, `pushSpan`, `takeSpans`).
- **the chunk source** (Recut:770), `{ text, runs, styled, pi, plain }`,
  made a row at a time in `fastLine`'s fold.

Each already carries the page's index (`pendPi`, `Span.pi`, `src.pi`), so
the change is to drop the `Bytes` and look the page up where the bytes are
copied. Today the copy is `Bytes.flatten` of the pieces in `finish`. Under
an owned type it is a range copied from the borrowed page straight into
the new page's `Builder UInt8`, so `Out.pieces`, `pend` and `flatten` go,
with no extra copy (OP8).

`popLast` makes the new last page out of `Bytes.slice`s of itself (Recut:375). Those are views
of a page that is new, not old, and the old block stays alive through
them. Under an owned type they become one function that shortens an owned
value it takes.

The readers that only look (OP2's helpers that take a `Bytes`, 12 functions in `Pages`,
`Recut` and `Cell`) change only their parameter's type.

## OP5 · Where a page dies

| where | when | what dies |
|---|---|---|
| `resizeScreen`, after `recut` | a change of width | every old page: `recut` writes new ones. The old array dies at the end of the resize |
| `resizeScreen`, the pages taken back | any resize that takes rows back into the ring | the newest `k` pages, read into rows by `readPages` |
| `popLast` | a line the pages run on into the ring | the last new page when it had one row; otherwise it is shortened |
| `dropOver` | each `pushPage` past the byte limit (V21), during output and at a resize | the oldest page, replaced by an empty one. `Builder.set` drops it silently today. Taken out with `Builder.swap`, it is a local that D1026's pass can drop |
| `clearScrollback` | ED 3 | the whole scrollback: `{ b \| pages = Builder.empty 0 }` |
| `reset` | RIS | the whole term, scrollback with it |

`compact`'s emptied slots hold empty pages, which have nothing to free.

**During output.** At the default limit (4 MB, 25,000 rows of 160
columns), every page pushed after the first 4 MB drops one. Feeding
`gitlog.txt` (25.8 MB) with `GC_PRINT_STATS=1`, `core-bench FILE resizes 0
80 50`:

| limit | full collections | the heap's last growth |
|---|---:|---:|
| default, 4 MB | 3 | 49,968 KB |
| none | 3 | 58,160 KB |

So output already runs few full collections (§FR5), and freeing the pages
`dropOver` drops will not make fewer. Whether it keeps the heap near what
is live is measured with the build. The heap is ten times the 4 MB of pages
here, which matters to a terminal of many panes.

## OP6 · The owned bytes type

What a page needs from it: written once (`pageOut` from the ring, `finish`
from `recut`), read many times by index, a range copied out into a new
page's builder, shortened once (`popLast`), and dropped. Nothing writes a
page's bytes after it is made.

**A. `Builder UInt8` in the page.** It exists, is affine, and D1026 frees
it today. `pageOut` would keep the builders it fills instead of freezing
and copying them (D1018's `fromUInt8s`), which saves a copy natively. But:

- **On node and the BEAM it is not bytes.** D1018 says natively a
  `Builder UInt8` is a byte an item. On node it is an array of numbers,
  and on the BEAM a tuple or tree. D901 put cold scrollback in `Bytes` to
  make it small and keep the collector from reading it. A page as a
  builder there would be several times its bytes and all scanned. puritty's core is
  `runtime = "any"`.
- **A builder grows by doubling**, so a page's text would carry its slack
  unless each builder were made at its exact size. `finish` knows the size,
  but `pageOut` does not.
- **Reads go through `Builder.get`**, which answers a `Maybe` and tests
  the index. The readers today use `Bytes.getProven`, whose index the
  refinement checker proves (D863). A refined `Builder.getProven` would be new
  in `core` too.

**B. A new affine type in `core`, read-only, laid out as `Bytes`.**
`@affine` and opaque, as `Bytes.Transient` is, with primitives of its own:

| function | what it does |
|---|---|
| `fromBuilder : (taken b : Builder UInt8) -> Owned` | its bytes, one copy at their exact size. The builder's buffer goes back at once, since it is taken |
| `length`, `get`, `getProven` | `getProven`'s index proved, as `Bytes.getProven`'s is |
| `appendTo : Int -> Int -> Owned -> (taken b : Builder UInt8) -> Builder UInt8` | a range copied onto a builder, the page only lent. `recut`'s copy |
| `takeFirst : Int -> (taken o : Owned) -> Owned` | the first `n` bytes, in place. `popLast` |
| `toBytes : Owned -> Bytes` | a copy, for anything that wants a `Bytes` to keep |

Natively it is a `geng_bytes` made by `geng_bytes_new`, which is what a
`Bytes.Transient` already is (`geng_prim.h`, `bt_new`). The data is inside the
block, so dropping it is D1026's test on one block (old, the start of its
block) and one `GC_free`. On node it is a `Uint8Array` and on the BEAM a
binary, as `Bytes` is, and dropping it does nothing. No view can be taken
out of it as a `Bytes` without a copy. A `Bytes` view is persistent and could be stored, which
would make the free unsafe. So reads are its own functions, not `Bytes`'.

**C. `Bytes.Transient` made public, with reads.** It is affine already, a
`geng_bytes` natively, and §OW6.6 registered a bytes builder over it. But
it has a fixed length set at `new`, and the pages are written a byte at a
time to a length found as they go. So its writers would still go through a
`Builder UInt8` and copy, as with B, and it would add a write API that no
page wants.

B is the one that keeps D901's pages bytes on every backend and adds the
least to `core`. Its name is Gilbert's: `Bytes.Owned` says what it is.
`appendTo` and `takeFirst` are what the pages need, and nothing in it is
specific to a terminal.

## OP7 · What the compiler needs

1. **The type and its primitives** (a small group like `bt_`), with rows in
   each kernel and the beam-prim-diff tables, as D1018's `fromUInt8s`
   had.
2. **Its drop.** D1026's `tr_drop` takes a transient handle, tests that it
   is `OWNER`, and freezes it on an empty array. An owned value is not a
   transient: it is the bytes, with no handle and no second state. Its drop
   is a sibling primitive that frees the block when it is old and its own
   start, and does nothing otherwise. The proof is the same walk
   (`InPlace.runDrops`), with the new type counted where it counts a
   builder.
3. **Dropping through a container.** A resize's old pages die as an `Array
   Page`, and the scrollback at ED 3 as a `Builder Page`. D1026 drops a
   record's builder fields, not the elements of an array or builder of
   such records. Dropping a container of affine records means looping over its
   elements and dropping each one's fields. The container's own buffer is
   a buffer of pointers, which `geng_tr_drop` already declines (§FR11),
   and it is small: one word a page. The element loop is new code in the
   drop pass and the C backend, with corpus cases: an array of records
   dropped whole, one dropped after `Array.takeFirst` (its tail is left to
   the collector, below), and one that must not be dropped because a
   borrow of an element is read after.
4. **A value taken out by `Builder.swap` and dropped** is a `let` local of
   a record, which D1026 already drops once its fields are of a type it
   counts.

**What is left to the collector, on purpose.** `Array.takeFirst n pages`,
as the last use of an array it takes, answers the first `n` and leaves the
rest. Natively the rest may share the old buffer, and the drop pass sees
the array consumed, not dropped. The rest is the pages a resize took back
into the ring, a screen's rows or a few pages. They are collected as they
are today. A `takeFirst` that dropped what it leaves would be D937's B,
and nothing measured asks for it.

**The checker's one imprecision**, OP3 e: `Maybe.map f m`, where `m` is a
borrow and `f` only looks and answers nothing affine, is refused because
`Maybe.map` hands its contents over (D936). It is sound to accept, since
nothing affine leaves the call. puritty can write `when`. It is a
register entry, not part of D1027.

## OP8 · What it costs and what it buys

**Copies.** A resize that changes the width copies each old byte once
today: as a slice into `Out.pieces`, then by `Bytes.flatten` into the new
page. Under B it copies each old byte once, by `appendTo` into the new
page's builder, then once more by `fromBuilder` at the page's end. That
second copy is the one `finish` already makes for `heads` and `runs`
(`fromUInt8s`), and for text written byte by byte. For text copied as slices it is
new. §VC33's plain pages copy their text as slices, so this is the case
to measure. If it shows, `fromBuilder` can adopt the builder's buffer when
it is within some slack of its length, rather than copy it.

**Gain.** §FR4 measured both halves by hand. §FR11 measured the ring
half as built. The pages column is what D1027 adds:

| input, resizes | the ring (D1026, §FR11) | ring and pages (§FR4) | Ghostty |
|---|---:|---:|---:|
| one line of 10,000 rows, 20 | 12 ms | 11 | 10.4 |
| one line of 10,000 rows, 100 | 40 | 33 | 42 |
| 10,000 short lines, 100 | 49 | 48 | 75.6 |
| one line of 100,000 rows, 20 | 57 | 43 | 172 |
| 100,000 short lines, 20 | 82 | 68 | 365 |

The columns come from two sessions' runs, so read them to a millisecond
or two. The build is measured with §FR4's matrix and D1029's two numbers,
the first 20 resizes and the cost of each after them.

## OP9 · For Gilbert

1. **The owned type: B, a new affine read-only bytes type in `core`**
   (OP6), with `fromBuilder`, `length`, `get`, `getProven`, `appendTo`,
   `takeFirst` and `toBytes`, laid out as `Bytes` on every backend.
   *Leaning: yes.* A keeps the pages small only natively, and C adds a
   write API the pages do not use. **Its name**: *leaning `Bytes.Owned`.*
2. **Dropping through a container** (OP7 3), an `Array` or `Builder` of
   affine records dropped element by element, natively. *Leaning: yes, as
   part of D1027*, since the resize's old pages die as an array. Its
   corpus cases are OP7's three.
3. **What is left to the collector**: the tail `Array.takeFirst` leaves,
   and the container buffers. *Leaning: yes*, as D1026 leaves pointer
   buffers. Revisit if a measurement shows them.
4. **`Maybe.map` over a borrow** (OP7). *Leaning: register it as checker
   precision.* puritty writes `when`, and D1027 does not wait on it.
5. **The order**: the type, its drop and the container drop in geng-lang
   with their corpus cases. Then puritty's rewrite (OP3's five shapes and
   OP4's three views), checked by replay, esctest2, the differential
   fuzzer and the dump hashes. Then measured with §FR4's matrix, D1029's
   two numbers, and the heap after a feed at the default limit (OP5).
   *Leaning: yes.*

## OP10 · Gilbert's answers (2026-11-01)

All five leanings of §OP9, as asked.

- **D1031 · `core` gains `Bytes.Owned`, an affine read-only bytes type
  laid out as `Bytes`** on every backend (§OP6 B): `fromBuilder`,
  `length`, `get`, `getProven`, `appendTo`, `takeFirst` and `toBytes`.
  Natively a `geng_bytes`, on node a `Uint8Array`, on the BEAM a binary.
  No `Bytes` view can be taken out of it without a copy.
- **D1032 · A value of an affine type dropped is dropped through its
  containers, natively**: an `Array` or `Builder` of affine records dropped
  drops each element's owned fields, and a `Bytes.Owned` dropped gives its
  block back under D1026's tests (old, the start of its block). Its corpus
  cases are §OP7's three.
- **D1033 · What `Array.takeFirst` leaves, and the containers' own
  buffers, are left to the collector**, as D1026 leaves buffers of
  pointers. To revisit if a measurement shows them.
- **D1034 · `Maybe.map` over a borrow is registered as the checker's
  imprecision** (§OP11), not built. puritty writes `when`.
  ***Amended the same day**: Gilbert asked for it built now rather than
  registered, before D1031, since D1031 makes borrows of pages common and
  the fact enters every package's interface. Built in §OP12.*
- **D1035 · The order**: D1031 and D1032 in geng-lang with their corpus
  cases; then puritty's rewrite (§OP3's five shapes, §OP4's three views),
  held by replay, esctest2, the differential fuzzer and the dump hashes;
  then measured with §FR4's matrix, D1029's two numbers, and the heap after
  a feed at the default limit (§OP5).

## OP11 · Why `Maybe.map` over a borrow is refused, and why it need not be

Gilbert asked why §OP3's shape e is an imprecision and not a rule.

**What the checker knows about `Maybe.map`.** It summarizes each function
once, a fact a parameter (`Geng.Own.Check`'s `Param`): only looked at
(`PBorrow`), used once (`POnce`), or used more than once. `Maybe.map f
maybe` takes `maybe` apart and hands `value` to `f`, and never touches it
again, so under D936 `f` is *given* `value`, not lent it. Given away is a
use, so `maybe` is `POnce`: the summary says `map` consumes its `Maybe`.
That summary is made without knowing `f`, so it is the worst case over
every `f`, `Maybe.map Builder.toArray` among them, which really does
consume.

**What happens at the call.** `Array.last pages` answers a borrow of
`pages` when its elements are affine (D930). The borrow goes to a `POnce`
parameter, and a borrow may not be consumed, so the call is refused as
"keeps a borrow" (`borrow-escapes`). The callback is not looked at.

**Why accepting it is sound.** All `map` does with `value` is hand it to
`f`. So `value` is used exactly as `f` uses its argument, and nothing
else. At `Maybe.map lastWrapped (Array.last pages)`:

- `lastWrapped`'s parameter is `PBorrow`: it only reads `page.heads`;
- its result is a `Bool`, which holds nothing affine and is not a borrow of
  its parameter (D930's fact for `lastWrapped` says so).

So no part of the page leaves the call, and the borrow ends with it. The
same holds for `Maybe.map .text (Array.get i pages)` today, since `.text`
is a `Bytes` and only read. Under D1031, `.text` would be a `Bytes.Owned`,
the accessor would answer a borrow of the page, and `Just` would hold it:
that case must stay refused, and is, by the same rule (the callback answers
a borrow of its argument).

**What a precise checker would record.** A parameter whose only use is to
be handed to a callback, as `maybe`'s `value` is handed to `f`, would have
the fact "used as callback `k` uses its argument `j`" instead of `POnce`.
The call would then read that fact off the callback it is given, a
lambda's own walk or a global's summary, as the checker already does in
the other direction for a callback it lends (`handedLent`). `Maybe.map`,
`Maybe.andThen` would have it too. (`Result.map` would not, as built: its
`Err` branch keeps the error it is handed, §OP12.)
Rust gets the same result another way: `Option<&T>` is an ordinary value,
and `map` over it hands on a reference whose lifetime the type carries.

**Measured.** `census.sh`'s copy with the three sites written as `when
Array.get i pages is Just p -> p.text` (two in `fastLine`, one in
`resizeScreen`) gives 12 refusals where it gave 16: all four of shape e.
The fold closure at Recut:608 and `anyLine`'s double use at 229 go with
the sites at 611, as §OP3 said, and nothing new appears. So the workaround costs three `when`s
in puritty, and the precise rule is a change to every summary. That is
why it is registered (D1034) rather than built: worth weighing before the
public release (M7), where users will meet `Maybe.map` over `Array.get`
more often than puritty does.

## OP12 · D1034 built: a borrow handed through a callback (2026-11-01)

Gilbert asked whether improving the checker makes it more correct, and why
wait. It makes it more exact, not safer: the checker never accepted an
unsafe program here, it refused a safe one. The case for waiting was three
sites and a cheap rewrite; the case for now was D1031, which will make
borrows of pages common, and the fact entering every package's interface
and `geng package diff` before anything depends on it. He chose now.

**The fact** (`Geng.Own.Check`, `Hand`). A parameter whose every use that
takes it, on every path, hands it once to one callback, as one argument of
one count, has a hand `i.k.j.n`: parameter `i` handed to the callback that
is parameter `k` as its `j`th argument of `n`. The walk already marks such a
use: a value given to a callback parameter is used in `Lend` mode (D936),
which counts as taking it. The call that makes the use now records where
(`Out.handed`), and `handOf` reads a hand off the parameter's uses when
each one that takes it is one of those. Its summary stays `POnce`, so a
value of the caller's own is still taken, as before. A use list `seqU` has
kept short (four spans) may have lost one, so a full list gives no hand.

**At a call** (`app`). When the argument at a hand's parameter is a borrow,
the call only looks at it, and lends the callback at `k` its `j`th
argument, so the lend rules (D936) hold the callback to looking: a lambda
through `lambdaWith`, a named function through `handedLent`, a callback of
the caller's own by lending it in turn. That is applied only when:

- the callback is one of those three, which the lend rules can hold;
- its type takes exactly `n` arguments, so the call does not answer a
  function still waiting for more, which would hold the borrow;
- its result is not a function, cannot hold an affine value, and cannot
  hold a function (`mayHoldFn`), with type variables counted as able to.

Otherwise the call is what it was, and refused as it was.

**Its error.** A callback that does not only look is refused as a lend is,
but the lend is there because the callee was handed a borrow, not because
it uses the value again, so the message says so: "`Maybe.map` was handed a
borrow, which it hands to `Array.Builder.toArray`, and
`Array.Builder.toArray` keeps it", with a hint to look, copy out or take
out.

**In the interface.** The `I` line says `hands:i.k.j.n:name` in place of
`takes:i:name`, and the report a `P` line. `geng docs` words it "takes
`maybe` only to hand it to its 1st argument". `geng package diff` ranks it
between `takes` and nothing (`Deps.Diff`): `takes` to `hands` is MINOR ("It
now takes `v` only to hand it to its 1st argument, which asks less of a
caller") and `hands` to `takes` MAJOR. The checker's records are version 2,
so a record kept by an earlier build is checked again.

**What it accepts** (`corpus/own/hands`): `Maybe.map Builder.length
(Array.get 0 rows)`, a lambda that only looks, and a function of the
program's own (`apply f x = f x`) handed a borrow. **What it still
refuses**: a callback that answers the row (`identity`), one that writes it,
`toArray`, a two-argument lambda handed one argument, a function that also
keeps what it hands (`applyKeep`), and a `Maybe` of the program's own handed
to `Maybe.map` twice. Six refusals, each of which the checker made before
the change too; the three accepted were refused before it.

**Measured over the code Geng builds** (`bench/own/measure.py`, the 46
builds of 38 programs dumped on 2026-10-26, the checker before and after):
no `V` or `W` line moves in any program. 29 functions gain a `P` fact, and 8
of `core`'s exposed functions say `hands` where they said `takes`:
`Maybe.map`, `andThen`, `map2`, `map3`, `Maybe`'s and `Result`'s
`checkValue`, and `Basics.apL` and `apR`, which are `<|` and `|>`, so
`Array.get 0 rows |> Maybe.map Builder.length` and `row |> Builder.length`
over a borrow are accepted too. `Result.map` is not a hand: its `Err` branch
keeps the error, which is a use that takes `result` without handing it.
That is right for an error that holds a builder, and less exact than it
could be for one that cannot hold one; it is left so.

**puritty.** `census.sh` with the `Maybe.map` sites left as written now
gives 12 refusals, where it gave 16, and none at a `Maybe.map`: §OP3's
shape e is gone without the `when` rewrite.

**The gates.** The sixteen pass (not `fmt-fuzz`: no syntax changed). In
`own`, the new case, and three that move as the fact says: `known`'s
`Lend.mapMaybe` gains its `P` line; `semver/minor`'s `call`, which goes
from lending to handing, gains "It now takes `v` only to hand it to its 1st
argument", and its documentation says `hands`; `semver/major`'s `call`,
from handing to lending, gains "It now takes `v`", MAJOR as it was. The
fork's unit tests pass, 436.

## OP13 · D1031 and D1032 built: `Bytes.Owned`, and drops through containers (2026-11-01)

**`Bytes.Owned`** (`core`'s `Bytes.Owned`, exposed under "Bytes"). An
`@affine` type with a constructor nothing builds, as `Bytes.Transient` is, and
seven primitives appended to `Core.Prim` as codes 199–205 (`core.md` C13):

| function | primitive | what it does |
|---|---|---|
| `fromBuilder : (taken builder : Builder UInt8) -> Owned` | `bo_from_builder` | the builder's bytes at their exact length, one copy; natively the builder's buffer is given back as `tr_drop` gives one back |
| `length`, `get`, `getProven` | `bo_length`, `bo_get_u8` | `getProven`'s index proved: `Bytes.Owned.length` is a measure, in the compiler's list (`Canonicalize.Type.measures`) and the refinement checker's |
| `appendTo : Int -> Int -> Owned -> (taken builder : Builder UInt8) -> Builder UInt8` | `bo_append_to` | `Array.slice`'s rule for the two indexes, then one `memcpy` natively, as `tr_append_slice` |
| `takeFirst : Int -> (taken owned : Owned) -> Owned` | `bo_take_first` | in place natively; none for a count of 0 or less |
| `toBytes : Owned -> Bytes` | `bo_to_bytes` | natively a copy; on JavaScript and the BEAM the same value |
| | `bo_drop` | the drop pass's alone, as `tr_drop` is |

The ownership checker reads the group as §OP6 asked: `from_builder`,
`append_to`'s builder and `take_first` take, the rest look
(`Check.primModes`), and its message for a value used twice says an `Owned`
has one owner, where a builder's says it is written in place. On JavaScript an
owned value is a `DataView`, on the BEAM a binary, and `Mono`, the C backend
and the BEAM's `Inbound` count it among the types the runtime provides.

**One change from §OP6 B, natively.** §OP6 had the bytes inside the
`geng_bytes` block, as `bt_new` makes them, so that a drop is one `GC_free`.
Built so, a drop the proof got wrong would leave a struct that the next
allocation reuses, read as bytes. Instead the bytes are a RAW block of their
own, which `block` names as a view's does (`geng.h`), so `geng_bo_drop` gives
the block back and empties the struct (length 0, `data` at a static byte), as
`geng_tr_drop` freezes a builder on an empty array: a read through it finds no
bytes, and a second drop does nothing. It costs a 32-byte struct an owned value,
which the collector frees, and no extra load on a read. It paid at once (below).

**D1032, the drop pass** (`InPlace.runDrops`). What a dropped binder frees is
now a list of targets (`dropTargets`), each at a path of fields: a builder
(`tr_drop`, only inside a record, as D1026 made it), owned bytes (`bo_drop`,
bare or a field), and the elements of an `Array` or `Builder` whose element
is owned bytes or a closed record with targets of its own. A container's
elements are dropped by a loop the pass writes after the binding's value is
bound, counting down from the container's length (`dropOf`); an element's
targets come before the container's own buffer, which the loop reads. The
loop is plain Core, a `join` of `arr_get` or `tr_get` and the drops, so no
backend gained a loop of its own; the C backend keeps `bo_drop` where it is
written (`Low.ordered`), as it keeps `tr_drop`.

Three changes to the walk, each found by `accept/drop-owned`:

- **`Mono`'s pointer shape can hold anything.** In monomorphized Core a
  record's `Owned` field, a primitive's result at an element type, and a
  specialized copy's parameters are typed `Basics.$P`, and the walk counted a
  `Basics` type as plain: the borrow `arr_get` answered lost its link to the
  array. Row 5 (a borrow of an element's bytes read after the array's last
  mention) dropped the array's elements while the borrow was live; under
  `geng-c-gc` the borrow read 0 bytes where it should have read 126,556,
  and natively without the stress it answered right only because its block
  was young. Emptied rather than freed, it was a wrong answer and not a read
  of freed memory. `$P` now can hold a transient or owned bytes
  (`isPointerShape`).
- **A read of an element hands nothing on.** With `$P` tracked, a primitive
  whose result is tracked "keeps" its arguments, so `arr_get` on an array the
  function reads again tainted it as handed on while still read, and no
  array read in a loop could be dropped. A read of an element is a part of
  the container, as a field read is a part of a record, and its links say
  so: for the drops, `arr_get` and `tr_get` link and do not taint
  (`readsPart`). The marks keep the taint.
- **A primitive's result holds what it holds.** The walk took every
  primitive's result as holding all its arguments, so a builder `appendTo`
  copied a page's bytes onto would be taken as holding the page. Each
  primitive now says which arguments its result may hold (`primHolds`):
  `Bytes.Owned`'s copy out of the owned value, the rest are as before.

One imprecision stays, registered: the walk numbers its roots afresh for each
of a literal's items, so the items of an array literal share root numbers, and
a taint in one item lands on the same number in the others. It only refuses
drops, never makes one; `accept/drop-owned`'s rows, an array literal, met it
before the second change above.

**The corpus.** `accept/drop-owned`, nine rows: owned bytes bare, a record's
fields, an array of records dropped whole, one kept by `Array.takeFirst` (its
tail left to the collector, D1033), a borrow of an element's bytes read after
the array (not dropped), a builder of records in a record, owned bytes copied
out as `Bytes` read after the drop, two ranges of one copied onto a builder,
and owned bytes shortened in place. It answers the same on every target and
under `--optimize`. Its values are small, so natively they start young and
the nursery reclaims most of them; with each of them 40,000 bytes, past the
32 KB chunk, both native builds answer as JavaScript does and give back 29
blocks, 1.16 MB. The three of the 32 dropped the report proves that are not
given back are row 6's second record, whose last read, `c.count`, is in both
arms of `String.fromInt`'s inlined `case` and bound by a `let` in only one,
the arm that does not run: a drop is made only at a `let` (D1026).
`own/owned-bytes` holds the checker to the group: four shapes accepted (a lent
page's bytes read, a range of them copied onto a builder, owned bytes
shortened, a lent page's bytes copied out) and three refused (a builder used
after `fromBuilder`, owned bytes read after `takeFirst`, a lent page's bytes
answered). `prim-coverage` reaches the six a program can and lists `bo_drop`
with `tr_drop`; the C and BEAM prim diffs hold five composed rows to the
JavaScript; `core`'s suite is 1,009, nine of them `Bytes.Owned`'s, on node,
the BEAM and natively.

**After it.** The sixteen gates pass (not `fmt-fuzz`: no syntax changed),
three of them after a change each explains: `refine`'s `core` gains
`Bytes.Owned`'s thirteen goals, all proved, and nothing else moves;
`reject/refinement-content`'s message names `Bytes.Owned.length` among the
measures; `wire`'s malformed `no-such-prim` names code 206, one past the
table, and its coverage and sizes count the new modules. `beam`'s dialyzer
calls 14 clauses unreachable where it called 12: `prim-coverage`'s new row
prints `Owned.length` through `String.fromInt`, whose test for a negative is
on a `byte_size`. `core-golden` moves by the two new cases alone: D1026's
drops elsewhere, `mono/update-in-place`'s and `drop-builder`'s, are what they
were, so the walk's three fixes took no drop away. The fork's unit tests pass,
438. Upstream drift: nothing past either fork's base. Fork commits: core
e89ee0a, compiler 6643a223.

## OP14 · The marks read `$P` as the drops now do (2026-11-01)

Gilbert asked whether the in-place pass should be looked at before puritty's
rewrite, since §OP13 left it reading `Mono`'s pointer shape as holding no
affine record, the reading that made a wrong drop, and the rewrite makes
puritty's pages affine records whose `Owned` fields `Mono` types `$P`.

**What was changed.** `holdsRecAffineNode` and `declHolds` take `$P` as able to
hold an affine record, as a type variable is, and not as affine itself, so it
makes no record eligible for a mark that was not.

**What it moved.** No mark. `core-golden`'s 215 items, its `mono/` among them,
are byte for byte what they were. In puritty's `core-bench`, built with
`GENG_INPLACE_REPORT` by the binary before and after, every update's decision
is the same, 302 in place of 630, and the only lines that differ are three
explanations in `Json.Value`; the two `core-bench` binaries are identical, so
its dumps and throughput cannot move. The facts the walk keeps of `$P` copies
of `core`'s functions change (most are no longer fresh), and decide nothing
that was not already decided.

**Why no mark was wrong before it.** An update in place writes its base, so the
base must be the update's own. For a value whose type `Mono` erased to hold
that same record, the record would have had to be handed to it, which the
checker counts as taking it (a later update is a use after the move), or a
borrow of it written, which the checker refuses. So the checker covered what
the walk did not see. The change is taken anyway: D984 says the pass proves
for itself what it marks and does not rest on the checker, and with `$P` read
as plain it did, the same day the same reading was found unsound in the drops.

**After it.** The sixteen gates pass (not `fmt-fuzz`).

## OP15 · D1035's rewrite built, and two things in the compiler it needs first (2026-11-01)

puritty's core was rewritten as §OP3 and §OP4 say, against puritty 60a4d07,
geng-lang 72ebe71f and the compiler 44b2fc24. It is not committed in
puritty: it fails `harness/perf.py` by up to 126%, for a reason in the
marks, and the drops it was written for do not fire, for a reason in the
drop pass. The diff is `bench/owned-pages/rewrite.diff`, and
`bench/owned-pages/rewrite.sh DIR` builds it and prints the two numbers
below.

**The rewrite.** A page is `{ text, heads, runs : Bytes.Owned, cols, plain }`.

- `pageOut` makes each field with `Owned.fromBuilder`, one copy, as
  `Bytes.fromUInt8s` made one, and the builder's buffer goes back.
- **Shape a** (a read after a move): `pushPage`, `backOf` and `dropOver` read
  a page's sizes in a `let` before it is moved.
- **Shape b** (a copy of the builder): `compact` moves the slots with
  `Builder.toArray`, `Array.dropFirst` and `Builder.fromArray`. `pagesOf` is
  gone. A resize takes the pages out of the scrollback (`takePages`), and
  `Dump` reads them in place with a loop over the slots (`readBack`). It is
  a loop, not a fold with a function: puritty found earlier that a part
  of the term handed to a function value is taken as kept for every
  in-place update in the program.
- **Shape c** (a lent page answered): `settlePlain` became a question,
  `plainPage : Page -> Bool`. A page's settled plainness lived only as long
  as the resize that cut it, since the pages a resize writes carry their
  own, so `recut` works it out once a page into an `Array Bool` and
  nothing rewrites an old page. `popLast` takes the array, swaps the last
  page out (`Array.popLast` may keep an element twice, D996, and is
  refused) and shortens it with `Owned.takeFirst`.
- **Shape d** (a split read again): `readPages` takes a first index, and
  `recut` a count. `resizeScreen` is split by whether the width changes. If
  it does, `recutPages` only reads the pages, and the `let` that binds its
  result is the pages' last use. If not, `keepPages` takes them and keeps
  all but the ones taken back.
- **Shape e** needed nothing, since D1034 accepts it.
- **§OP4's three views are gone.** `Out.pieces`, `pend` and `Bytes.flatten`
  are gone, and `Span` and the chunk source hold a page's index. A range is
  copied from the lent page into the new page's builder with
  `Owned.appendTo`, whether the row is plain or not, so `copyRange`'s loop
  of one byte at a time went too.

The checker accepts it with no refusal.

**It answers what 60a4d07 answers.** Both were built with the same compiler:

- replay: 324 of 324;
- esctest2: 392, as before;
- dumps: 153 of 153 the same hash. That is the 17 perf inputs, each fed and
  then resized nine ways: `dump`; drags of 20 and 21 to 80×50; 7 to 37×20;
  5 to 211×60; 3 to one column; 4 to 160×20; 20 with no limit; and one
  resize to 100×30.

The fuzzers were not run, since the rewrite cannot land as it is.

**What fails: the marks** (`InPlace`, D984). The marks put 21 record updates
in place where 60a4d07 has 302 (`GENG_INPLACE_REPORT`).

Why:

- A page is now an affine record, so the marks follow every `Builder Page`.
- The marks take a primitive's result as never its own. §OP13 gave the drops
  a per-primitive rule (`primHolds`), and the marks kept the old one.
- So `Builder.empty`, `pushLast`, `set`, `toArray` and `fromArray`, and
  `Array.dropFirst`, are not fresh to the marks, and neither are
  `pushPage`, `pageOut`, `dropOver` and `compact`, which call them.
- So the term handed to `lineFeed` and every function above it is not its
  own, and each write to the screen copies the term.

Before the rewrite none of this showed: `Page` held `Bytes`, so a
`Builder Page` held nothing the marks follow.

`perf.py`'s instruction counts, against its record, which 60a4d07 built
with this compiler matches (cup 1,619.8 M, vte-scrolling 1,428.6 M):

| case | rewrite | against the record |
|---|---:|---:|
| vte-scrolling | 2,744.1 M | +92% |
| the four scrolling-region cases | 2,254–2,256 M | +126% |
| cup, vte-cursor_motion | 2,021.3 M, 1,052.0 M | +25% |
| vte-light_cells | 383.6 M | +17% |
| gitlog | 3,458.2 M | +13% |
| the other four | | +7% to +10% |
| resize, 10,000 short lines and the 10,000-row line | 231.9 M, 166.8 M | −11%, −12% |
| resize, gitlog | 5,389.6 M | −18% |
| resize, 100,000 short lines | 1,465.7 M | +8% (+3% unlimited) |
| resize, the 100,000-row line | 212.2 M | −2% (+7% unlimited) |

The resize counts mix the rewrite's own copies with the copies the marks
now make, so they say nothing yet about §OP8.

**A try at the marks, not kept.** The marks were given the drops' rule for
a primitive's result: own when every argument it may hold is handed over
by nothing else. A read of an element (`readsPart`) stayed not its own.
With it:

- 25 updates go in place;
- the builder functions above are fresh, all but `Builder.swap`, whose
  taken element is such a read;
- `dropOver`, once back on `Builder.set`, is still refused. It is a loop,
  and the marks cannot show that its parameter, written as
  `{ back | pages = Builder.set head … back.pages }` with `back.pages` a
  `Builder Page`, is its own at each jump. The report names
  `set$kP`'s argument.

So the marks over a builder of affine records are more than one rule: no
program the gates build has had one before. The compiler was put back as
it was, and the build's `geng` is byte for byte the one before.

**What fails: the drops** (D1026, D1032). The only drop of a page that runs
is `reset`'s, at RIS, which gives back the whole scrollback. The pass also
drops pages in thirteen functions that the inliner has already inlined
everywhere, whose code is not in the binary (§FR11; `nm` finds only
`reset`). Of the six places
§OP5 lists:

- **A resize's old pages are not dropped.** The pass reports `recutPages`'
  result as one that "may hold" them. `recut` cuts them in loops (`lines`,
  `takeSpans`, after `tailcall`), and the drop pass takes a loop's result
  as holding everything the loop reads, not what its jumps hand it
  (`joins`, `loopCo`). Its facts say `recut` answers its `pages`.
- **`dropOver`'s page is not dropped.** It comes out of a loop's builder,
  so it is not its own to the pass, for the same reason.
- **ED 3** makes no drop. `clearScrollback` replaces the builder in a
  record update, and the report has no line for it.

The ownership checker already proves that `recut` cannot answer a page it
was lent (D920), but its facts are a Geng package's (`Geng.Own.Check`) and do
not reach the Haskell pass, which takes only the `taken` marks from the
signatures (D1026).

**Found on the way, apart from D1027.** puritty's `clearScrollback`
(ED 3) empties the pages but leaves `Back.bytes` and `rows`. Each page
pushed after it is then taken as over the limit and dropped. Measured on
60a4d07's `core-dump`, 20×5 with a 12,000-byte limit: 3,000 lines, ED 3,
then 1,500 more leaves 476 rows of scrollback, where the 1,500 lines alone
leave 1,500.

## OP16 · For Gilbert

1. **The marks over a builder of affine records** (§OP15). Without it, the
   rewrite costs up to 126% of throughput and cannot land. *Leaning:
   survey it as §OP3 surveyed the checker. Build the rewrite (`rewrite.sh`)
   and chase each update the marks copy that 60a4d07 put in place, with a
   corpus case for each shape. The first step is measured: a primitive's
   result counted as its own by `primHolds`, as the drops count it. That
   is not enough alone, since `dropOver`'s loop stays refused.*
2. **The drops through a loop** (§OP15). Without it, the rewrite gives back
   pages only at RIS. *Leaning: link a loop's result to what its jumps
   hand each of its parameters, worked out over the loop's group, in place
   of everything it reads. The pass then proves it for itself (D984).
   Taking the ownership checker's word that a lent parameter is not in a
   function's result would be shorter, but it would need the checker's
   facts carried into the Haskell passes, and it would rest the drops on
   the checker beyond the `taken` marks.*
3. **The order.** *Leaning: 1, then 2, in geng-lang with their corpus
   cases. Then the rewrite lands in puritty, held by replay, esctest2, the
   fuzzers and the dumps as D1035 says, and is measured.* Both items are
   compiler work that D1035 took D1031 and D1032 to cover. They did not:
   the census (§OP3) asked the checker, not the marks or the drop pass.
4. **`clearScrollback`** is puritty's bug, apart from D1027. *Leaning:
   fix it in puritty now, with a replay case of ED 3 and then more output
   under a limit.*

## OP17 · Gilbert's answers (2026-11-01)

All four leanings of §OP16, as asked.

- **D1036 · The marks over a builder of affine records are surveyed** as
  §OP3 surveyed the checker: the rewrite built (`rewrite.sh`), and each
  update the marks copy that 60a4d07 put in place chased to its shape,
  with a corpus case for each. Primitive results counted by `primHolds`,
  as the drops count them, is the first step measured (§OP15).
- **D1037 · The drops link a loop's result to what its jumps hand each of
  its parameters**, worked out over the loop's group, instead of to
  everything the loop reads. The pass proves it for itself (D984); the
  checker's facts are not carried into the Haskell passes.
- **D1038 · The order**: D1036, then D1037, in geng-lang with their corpus
  cases; then the rewrite lands in puritty, held and measured as D1035
  says.
- **D1039 · puritty's `clearScrollback` is fixed now**, apart from D1027.
  *Done the same day: puritty 9db8e51, `vt-core.md` §VC38. ED 3 sets
  `Back.bytes` and `rows` to 0; the replay case
  `scrollback-erase-3-limit`, seeded from Ghostty, failed before it (464
  rows of 2,000 kept) and passes after. Replay 325, esctest2 392.*

## OP18 · D1036 and D1037 built: the marks over a builder of affine records, and the drops through a loop (2026-11-01)

**The survey (D1036).** The rewrite was built with the marks' report
extended for the purpose. A `facts` line whose function is not fresh now
says why: the walk that decides freshness, which takes every parameter as
handed over, gives its first reason and the reasons of its jumps. A jump's
reason is now printed for any argument the walk follows, where it was
printed only for an affine record. 60a4d07 built this way has no function
that is not fresh without a callee to blame. The rewrite had 22. Following
each to its leaf gave four shapes, three in the marks and one in `answers`,
the fact both walks read:

| shape | where in puritty | what the marks did | what they do now |
|---|---|---|---|
| **a primitive's result** | `Builder.empty`, `pushLast`, `set`, `toArray`, `fromArray`; `Array.dropFirst` | never its own | its own when every argument it may hold is handed over (`primHolds`, as the drops count it since §OP13). A read of an element (`arr_get`, `tr_get`) is still not its own, since its container holds it too |
| **a read of an element** | `dropOver`'s `Builder.get` before its `Builder.set` | taints the container, as handing it on | links to the container, as a field access does, and hands nothing on, as the drops since §OP13 |
| **a call's result** | `takeSpans pages … (sliceIn pages … o)`, `popLast`'s copy of a borrowed page | holds every argument, and is its own only when every argument is handed over | holds only the arguments whose parameter its result may hold (`answers`, counted over what the marks follow), and needs only those handed over |
| **a loop's answer** (D1037) | `lines`, `takeSpans`, `plainRows` and `recut` over them | `answers` took a loop's parameters as holding everything the loop names, so `recut` answered its `pages` | a loop's parameter holds what the jumps to it hand it, to a fixed point over the loop's group, and a jump out of the group hands on to the joins around it |

The last is D1037, and it was found here first: the marks read `answers`
too, so the loops kept `takeSpans` not fresh until `answers` followed jumps.

Two leaves were puritty's, and the rewrite changed them:

- `resizeScreen` handed the screen to `recutPages` and then to `resized`,
  which read only `s.saved`. It now takes the saved cursor.
- `popLast` took the last page out with `Builder.swap`. The element `swap`
  answers is a read of an element, which stays not its own, so the page
  shortened from it was not either. A page is one in a resize, so
  `popLast` now copies its rows but the last from the lent page
  (`shortened`).

**What it moved.**

| | 60a4d07 | the rewrite |
|---|---:|---:|
| updates in place, before | 302 | 21 |
| updates in place, with D1036 and D1037 | 312 | 312 |

The ten more in 60a4d07 are updates that the old rules copied for one of
the three marks shapes. `core-golden`'s 215 items, `mono/` among them, are
byte for byte what they were: no corpus program had a builder of affine
records before the two new cases.

The rewrite's instruction counts, against 60a4d07, both with the new
compiler (`perf stat`, address randomization off):

| input | 60a4d07 | the rewrite | |
|---|---:|---:|---:|
| cup | 1,619.8 M | 1,619.8 M | 0.00% |
| gitlog | 3,058.3 M | 3,062.4 M | +0.14% |
| ls | 2,709.9 M | 2,698.6 M | −0.42% |
| vte-scrolling | 1,428.8 M | 1,438.2 M | +0.66% |
| vte-scrolling_top_region | 998.0 M | 998.0 M | 0.00% |
| vte-unicode | 575.3 M | 575.3 M | 0.00% |
| vte-dense_cells | 757.2 M | 757.2 M | 0.00% |

**The drops (D1037).** With `answers` following jumps, `recutPages`' result
no longer holds the old pages, so `resizeScreen` drops them where the
`let` that binds the cut is bound (`drop pages [each .heads .runs .text]`).
`recutPages` drops them on the path that cuts after taking pages back,
since its one caller hands them over. A second drop of an emptied `Owned`
does nothing (§OP13). `dropOver`'s page is still not dropped: it is written
over by `Builder.set`, which drops nothing.

The resize's instructions, 20 resizes less the feed (`perf.py`'s count):

| input | 60a4d07 | the rewrite |
|---|---:|---:|
| one line of 10,000 rows | 181 M | 149 M |
| 10,000 short lines | 220 M | 227 M |
| one line of 100,000 rows | 220 M (715 M unlimited) | 195 M (656 M) |
| 100,000 short lines | 1,283 M (1,795 M) | 1,279 M (1,783 M) |
| gitlog | 6,337 M (37,021 M) | 5,219 M (30,684 M) |

Counts include the collector, which a freed block moves (§VC37). The times
are D1035's, measured when the rewrite lands.

**The corpus.**

- `accept/drop-through-loop` (D1037), six rows of 40,000-byte values,
  which are old when made, so that a wrong drop empties them. An array a
  loop only reads is dropped where the loop's answer is bound, alone or
  inside a second loop. An array a loop hands back is not dropped there:
  directly, after swapping two parameters each round, through a second
  loop, or as its first part kept by `Array.takeFirst`. Built with a loop's
  parameters holding nothing, the four rows that must not drop answer 0 on
  `geng-c` and `geng-c-gc`. With the 2,000-byte values `drop-owned` uses,
  the blocks are young, nothing is given back, and only one row failed,
  under GC stress.
- `accept/inplace-affine-elements` (D1036), six rows over a record holding
  a `Builder` of pages of `Bytes.Owned`: pushed in a loop, the oldest
  emptied over a limit, lent to a loop that fills a record of its own, a
  page copied from a borrowed one, the slots moved down through an array,
  and a record a loop hands back, updated with the record before it read
  after. The loops write in place (`fill` copied before), and each row reads
  an old record where a wrong write in place would show.

Both answer the same on every target and under `--optimize`.

**The gates.** All sixteen pass (3,303 s). Neither new case moves any other
case's Core: `core-golden` adds only theirs, and `wire`'s coverage counts
grow by their two modules (310 to 312 pre-pass, 971 to 973 post-pass).

## OP19 · The rewrite landed (D1038, 2026-11-01)

puritty 9496e75 is the rewrite of §OP15, built with the fork at
9cb38c60, with two changes since `rewrite.diff`: `popLast` shortens the
last page by copying its kept rows into a page of their own, and the
resize hands `resized` the saved screen apart from the pages. puritty's
`vt-core.md` §VC39 has it in full. `rewrite.diff` and `rewrite.sh` stay
as §OP15's record, against 60a4d07.

**Held.** Replay 325 of 325, with §VC38's ED 3 case. esctest2 392, as
recorded. The dumps are 60a4d07's on 153 of 153. Both fuzzers, 24 jobs for
600 s each, found nothing. `perf.py` is within the record and every
budget, and records the lower resize counts.

**D1029's two numbers**, the first 20 resizes and each one after them
(`resizes N 80 50 2000000000`, the median of seven; Ghostty `gdrag`). Both
cores were built with the same compiler:

| input | 60a4d07 | the rewrite | Ghostty |
|---|---:|---:|---:|
| one line of 10,000 rows | 15 ms / 0.26 | 9 / 0.25 | 9.1 / 0.42 |
| 10,000 short lines | 11 / 0.44 | 10 / 0.44 | 14.8 / 0.74 |
| one line of 100,000 rows | 56 / 2.45 | 42 / 1.91 | 174 / 8.6 |
| 100,000 short lines | 72 / 3.4 | 68 / 3.3 | 369 / 18.6 |
| `gitlog` | 1,372 / 71 | 1,084 / 54 | 2,276 / 114 |

§FR4's matrix, with the rewrite in place of the experiment's freeing
mode. Rows are 60a4d07 → the rewrite, net of the feed:

| input, resizes | user | system | faults | full collections |
|---|---:|---:|---:|---:|
| 10,000-row line, 20 | 7.9 → 6.3 ms | 5.1 → 2.6 | 7,075 → 3,517 | 10 → 7 |
| 10,000-row line, 100 | 31.1 → 26.0 | 5.0 → 4.8 | 7,560 → 5,207 | 30 → 19 |
| 10,000 short lines, 100 | 42.9 → 43.2 | 2.4 → −0.1 | 4,589 → 2,619 | 8 → 6 |
| 100,000-row line, 100 | 233.9 → 195.1 | 21.2 → 3.2 | 25,556 → 5,823 | 83 → 26 |
| 100,000 short lines, 100 | 340.5 → 331.9 | 7.8 → 2.6 | 8,321 → 2,979 | 53 → 15 |
| `gitlog`, 100 | 7,087 → 5,410 | 22.4 → 9.0 | 29,058 → 14,163 | 56 → 18 |

§FR4's experiment reached 11 ms and 33 ms on the 10,000-row line, 20 and
100 resizes. The rewrite reaches 9 and 29. Ghostty measured 9.1 and 42.3
in the same session.

**The heap after a feed** of `gitlog.txt` at the default limit is
unchanged: 3 full collections and a last growth to 49,968 KB on both,
34 MB in use at the last collection. The pages a feed pushes past the
limit are not freed: `dropOver` writes over the oldest with `Builder.set`,
and `set` drops nothing. Taking the page out with `Builder.swap` (§OP5) was
tried while building §OP15, before D1037, and was not dropped. That is
what remains of D1027. The heap is about ten times the 4 MB of pages, and
§OP5 notes that this matters for a terminal with many panes.

## OP20 · `dropOver`'s page, tried and left to the collector (D1040, 2026-11-01)

`dropOver` writes over the oldest page with `Builder.set` and drops nothing.
It was tried again on the fork at 9cb38c60, with D1037.

**`Builder.swap` takes the page out, and costs the marks.** `dropOver`
took the page with `swap`, read its sizes in a `let` (so the page's last
use is where the drop pass drops), and built the next `Back` fresh from
its fields. The checker accepts it, but:

- The marks put 29 updates in place instead of 312. `swap`'s result is not
  fresh to them (`GENG_INPLACE_REPORT`: "a part is shared: parameter
  builder was handed on while it was still read"). Its body reads the
  element (`T.get`) and then hands the builder to `T.set`. The result
  holds both, and D1036 counts an element read as a part of its container.
  The marks cannot see that `set` replaced the slot, so the element left
  the builder. Every caller of `dropOver`, up to `lineFeed`, then copies
  the term.
- The drop pass did not drop the page either. The builder handed to `swap`
  is a join's parameter that the pass did not count as its own.

**What the page costs.** `core-bench` holds its whole input through the
feed, so §OP5's heap is mostly the file. At the last collection of a feed
at the default limit, `GC_PRINT_STATS=1`:

| input | file | in use | in use less the file | last growth |
|---|---:|---:|---:|---:|
| `gitlog.txt` | 25,197 KB | 34,371 KB | 9.2 MB | 49,968 KB |
| `ls.txt` | 23,687 KB | 33,650 KB | 10.0 MB | 48,456 KB |
| 100,000 short lines | 5,566 KB | 9,740 KB | 4.2 MB | 12,104 KB |

The terminal's share is about 9 MB at a 4 MB limit: the live pages, the
pages dropped since the last collection, the ring and the screen. §OP5's
"ten times the 4 MB of pages" was the harness, not the terminal. The
collector already gives the dropped pages back, and the feed runs 3 full
collections with or without the rewrite (§OP19). At most, freeing them
where they are dropped would keep the heap nearer the limit between
collections.

**Two ways to free it, both compiler rules where a mistake is a wrong drop:**

- **The marks learn `swap`**: a `get` and then a `set` of the same slot
  answer an element that the builder no longer holds. This is narrow, and
  it holds only while `swap` is written that way.
- **The drop pass drops what `set` writes over**, in a builder of affine
  elements that is its own. The new value can hold the old one's parts,
  as an `update` whose function moves fields of the old element into the
  new does, so the drop has to know the old value is not handed on. That
  is a new fact the pass does not have.

- **D1040 · `dropOver`'s page is left to the collector.** The measured
  gain is a few MB of heap between collections, with no fewer collections.
  Either compiler rule could turn a leak into a wrong drop, and Gilbert's
  order puts the crash first. Both rules are registered with these numbers,
  to be weighed again if a terminal of many panes measures this heap as a
  cost. With it, D1027 is closed: a resize frees the pages it replaces
  (§OP18, §OP19), and the feed's pages are collected.

## OP21 · What `dropOver`'s page costs, measured, and a rule that frees it (survey, 2026-11-01)

Gilbert asked to start D1040. §OP20 judged the gain from a snapshot: the
heap in use at a feed's last full collection, less the input file, about
9 MB. That snapshot is from mid-feed, with 2 or 3 collections in a feed.
This measures the gain directly (`bench/owned-pages/dropover.sh`).

**The experiment.** puritty a46a997's `core-bench` was built with
`--debug-info`, so that its C is kept. Three `geng_bo_drop` calls were put
by hand into `dropOver`'s C, on the old page's `text`, `heads` and `runs`,
after its sizes are read and before `Builder.set` writes over it. The
checker already says nothing else holds the page there. `GENG_EXP_DROPOVER=1`
turns the frees on, so one binary measures both. With the frees on, the
dumps are the same on `gitlog`, `ls`, `vte-scrolling` and `cup`, both after
the feed and after 20 resizes.

**The feed at the default limit** (4 MB), each of D902's 13 inputs.
Without → with the frees: `GENG_NURSERY_STATS`' `heap_bytes` and
`dropped_owned_bytes`, `GC_PRINT_STATS`' full collections, `perf stat`'s
faults, and the peak resident set (`/usr/bin/time`, the median of three):

| input (file) | heap | peak resident | faults | full collections | freed |
|---|---:|---:|---:|---:|---:|
| `gitlog` (25.8 MB) | 49,968 → 33,584 KB | 57,576 → 41,736 KB | 7,719 → 3,838 | 3 → 2 | 17,311 KB |
| `ls` (24.3 MB) | 48,456 → 32,072 | 50,684 → 38,416 | 6,375 → 3,330 | 4 → 2 | 19,349 |
| `vte-scrolling` (8.0 MB) | 24,328 → 24,328 | 27,608 → 25,580 | 4,598 → 4,130 | 3 → 3 | 3,856 |
| `vte-scrolling_fullscreen` | 24,328 → 24,328 | | 4,698 → 3,904 | 4 → 3 | 3,812 |

The other nine inputs never fill the limit, and nothing moves on them.
Feeding time does not move on any of the 13 (`gitlog` 97 → 96 ms, `ls` 77
→ 74).

**What it means.** `core-bench` holds its input through the feed, so the
terminal's own part of `gitlog`'s peak is about 57.6 − 25.8 = 32 MB
without the frees and 16 MB with them. A terminal pane that has filled its
scrollback holds about half as much, and that halving is per pane. §OP20's
"a few MB of heap between collections" was wrong, and D1040's premise with
it.

**A rule: the drop pass drops what `tr_set` writes over.** At a `tr_set`
whose builder is its own and whose element type holds owned bytes, the
pass would read the slot and drop what it held, then set. "Its own" is the
same fact D1032 drops a whole builder on: no part of the builder is still
read, and a `taken` parameter is its function's own on the checker's word.
`Builder.set`'s builder is `taken`. The checker lends what `Builder.get`
answers (`tr_get` is `Borrow`) and refuses to store a borrow, so a value
`set` stores cannot be the element it writes over. `dropOver` keeps
`Builder.set`, and the marks stay at 312 (§OP20's `swap` cost them 283).

Where the element written over lives on, the rule must not drop:

- **`Builder.update`** is `T.set builder at (f (T.get builder at))`. The
  checker trusts its read (D913) and hands the element to `f` (D936), so
  the new value can hold the old one's `Owned` fields. Its `tr_set` is
  handed the builder while a part of it, in the third argument, is held, so
  the builder is not alone there and the pass would not drop.
- **`Builder.swap`** answers the element it reads. Its `tr_set` is handed
  the builder while that element is still read: the same fact that makes
  its result not fresh (§OP20), and the pass would not drop there either.

Both are what the pass already says. A corpus case would hold them, with
40,000-byte values so that a wrong drop shows as emptied bytes (§OP18):
`update` keeping the old element's fields, `swap`, a `set` over a slot read
before it, and a `set` in a loop past a limit. A wrong drop natively
empties the bytes the other holder reads, which is a wrong answer and not
a read of freed memory (§OP13).

Not covered: `tr_set_array` (`setMany`), and the slots `Array.dropFirst`
and `takeFirst` give up (D1033). `compact` drops only empty pages, which
hold nothing.

### For Gilbert

1. **Build the rule (D1041)?** Leaning yes: it halves a full pane's memory
   in the experiment, uses facts the pass has, and leaves the marks alone.
   It would land with the corpus case above, the 16 gates, puritty's
   replay, esctest2, dumps and fuzzers, and this table measured again on
   the build.
2. **`setMany` too?** Leaning no. Nothing writes affine elements with it
   yet.
3. **The marks learning `swap` (§OP20's other way)?** Leaning no: with the
   rule, nothing needs it.

## OP22 · D1041 built: what `Builder.set` writes over is dropped (2026-11-01)

Gilbert took §OP21's three leanings: build the rule, leave `setMany`, and
leave the marks without `swap`.

- **D1041 · A call of `Array.Builder.set` whose builder's elements hold
  owned bytes is followed natively by a drop of the element it writes
  over.**

**Where it is.** The rule is on the call, not on the `tr_set` primitive.
`Mono` builds one `set$kP` for every pointer element, and inside it the
element's type is erased, so a rule on the primitive cannot see owned
bytes there. At the call the builder's type is concrete. `setDrops`, a
step of `runDrops` after its walk, rewrites each such call:

    set i v b   ⟹   let i' = i; v' = v; b' = b; n = tr_length b'
                        a = (i' < 0 ? n + i' : i')
                    in if a < 0 || not (a < n) then set i' v' b'
                       else let e = tr_get b' a; r = set i' v' b' in r, then e's drops

The slot is the one `set`'s `actualIndex` resolves: from the end for a
negative index, and none outside the builder. Its drops are D1032's for the
element's type. Because the rule rests on the checker and not on the walk,
the walk's imprecision about a loop's parameter (§OP20, the reason
`dropOver`'s `back.pages` is "not its own" to it) does not stop it:

- `set`'s builder is `taken`, so nothing else holds it.
- What `Builder.get` answers is lent (`tr_get` is `Borrow`), and a borrow
  is not stored, so nothing else holds the element in the slot either, and
  `set`'s value is not that element.
- `update` and `swap`, whose elements live on, write with the primitive,
  not with `set`, so they are not rewritten. Nor is anything in
  `Array.Builder`. No code in `core` calls `Builder.set`.

A definition that names no `set` is not walked. The first build walked
every definition and joined each node's children with `++`. The `scaling`
gate flagged 12 `native-bin` series as too steep: the `source` probes'
literals and `let` chains have thousands of children, so the compiler's
allocation grew quadratically. The step now uses `mapAccumL` and skips such
definitions, and the gate passes.

**The corpus.** `accept/drop-over-set` has eight rows of records of
40,000-byte `Owned`, which are old when made:

- slots written over in a loop, the builder read after;
- `update` keeping the element's bytes;
- `swap` answering the element;
- a slot whose size was read before it is written over;
- a negative index;
- indexes outside the builder;
- a builder of bare `Owned`;
- an element swapped out of one slot and set into another.

It passes on every target and under `--optimize`. Built to drop the value
`set` stores instead of the one it writes over, five rows fail on `geng-c`
and `geng-c-gc`, each showing emptied bytes.

`core-golden` moves one other case, `accept/inplace-affine-elements`: its
`trim` writes over a slot with `Builder.set`, and now drops what it wrote
over. Its output is the same on every target. puritty's bench has one
such call, `dropOver`'s (`GENG_DROP_REPORT`: `drop over set {each .heads
(owned) .runs (owned) .text (owned)}`). The marks stay at 312.

**The gates.** All sixteen pass (3,310 s). Beam failed once, in the first
run, on a test of the BEAM runtime's process-held sources ("wanted {1,0},
got {2,0}"); the drop pass is native only, and the rerun passed.

**puritty** (`vt-core.md` §VC42): replay 325 of 325, esctest2 392, the
dumps the same on 153 of 153, both fuzzers clean (`--diff` coverage 6,272,
the core's own 6,144). The feed at the default limit, against a46a997
built before D1041 (`dropover.sh`'s build with the frees off):

| input | peak resident | heap | faults | full collections | feed |
|---|---:|---:|---:|---:|---:|
| `gitlog` | 57,672 → 41,792 KB | 49,968 → 33,584 KB | 7,782 → 3,833 | 3 → 2 | 97 → 94 ms |
| `ls` | 50,644 → 38,372 | 48,456 → 32,072 | 6,438 → 3,331 | 4 → 2 | 77 → 75 |
| `vte-scrolling` | 27,656 → 25,556 | 24,328 → 24,328 | 4,661 → 4,131 | 3 → 3 | 41 → 41 |
| `vte-scrolling_fullscreen` | 27,920 → 25,060 | 24,328 → 24,328 | 4,761 → 3,902 | 4 → 3 | 24 → 24 |

The other nine inputs do not move. These are §OP21's experiment's numbers,
to within a few pages. `perf.py`'s throughput counts fall 1.0% on `ls` and
0.65% on `gitlog`, since the collector does less. The rest are within the
record, which keeps the new counts, and every time is within its budget.

## OP23 · D1046: a scalar read off a record is no alias for the drops (2026-11-02)

**How it was found.** puritty V33 (`phase2-window.md` §15.6) made a page's
rows a field of `Back`, and `resizeScreen` reads it first:

```gren
resizeScreen clear reflow keep cols rows cursor saved clusters s back =
    let
        pageRows = back.pageRows
        left = withoutPages back
        pages = takePages back      -- Array.dropFirst back.head (Builder.toArray back.pages)
    in
    if reflow && cols /= s.cols then
        let made = recutPages pageRows ... pages in ...
```

Twenty minutes of `fuzz.py` found an input that crashes the core natively,
a read of address 0x2 in `resizeScreen`. The C after `recutPages` held two
drop loops: one over `pages`, the array, as D1032 makes it, and one over
`back.pages`, the builder `tr_to_array` had already taken, through
`tr_get_P`. The core before the field built none.

**Why.** In `lets`, a binding whose value is a place (`placeOf`) is bound
as an alias of the place, so a mention of the name is a mention of the
place. `pageRows` was `back` at `.pageRows`, and its last mention, the
argument to `recutPages`, was a read of `back` there, after `takePages`
had handed the pages on. The drops took `back` as read last at `made` and
dropped what they took it to hold, its pages. `GENG_DROP_REPORT` on
`accept/drop-owned`'s new row says it: `drop ring .pages{each .heads
(owned) .text (owned)} .pages` at the branch's binding, before the fix.
For a field that holds a builder or owned bytes the alias is right: the
name is that part of the record. For an `Int` it is not: the value was
read where it was bound and holds nothing.

**D1046: for the drops, a binding of a place aliases it only when the
bound value's type can hold what they free** (`tracks`); any other is a
root of its own, its record read where it is bound. The marks keep the
alias, where a later read only makes them more careful.

**The corpus.** `accept/drop-owned` gains a tenth row, the shape above: a
ring of 40 pages from slot 1, a field read, the pages taken out and read in
one branch with the field. It answers the same on every target. Its answer
does not show the fix: the drop the bug made finds the pages the right
drop has just emptied, or, with the pages read after, is not made at all;
three shapes tried (pages read again, 40,000-byte pages past the nursery's
chunk, a builder grown past its capacity) answered right without the fix.
The fix shows in the drop report (`drop left .pages …` and `drop pages
[…]`, no drop of `ring`) and in the C, and puritty's crashing input runs
clean. `core-golden` holds it all the same: the monomorphized golden is
the Core after the drops, so the row's pins `tr_drop` on `left.pages` and
no drop of `ring`, and the bug back would move it.

**What else moved: `accept/inplace-affine-elements`, by renumbering.** Its
monomorphized Core changes in two rows that bind no scalar field. In the
second, `u` is dropped after `show u`, where the drop report said before
"no drop of u: it was handed on while still read"; in the third, the
bytes `Owned.fromBuilder acc.out` made are no longer dropped after `total`
("no drop of $n23: it was handed on while still read"), and `acc.out` is
instead, after `bo_from_builder`, which has already given the buffer back,
so that drop does nothing. Three more refusals change only their reason.
A trace of the bindings D1046 turns from aliases into roots finds three in
`results`, all `Int`: `before` (rows one and four), `head` (row five) and
`$n54`. None is in rows two or three.

They move those rows because a root is a number, and `siblings` walks each
element of a literal from the same environment, so row two's roots and row
four's are numbered from the same start. The taint a function's walk
gathers is a set of places, root and path, fed back as `_taint` for the
next round of the fixed point (`definition`'s `go`), and it is not scoped: a
local of row four that is handed on taints the local of row two with its
number. Before D1046 `u` had such a twin; `before` and `head`, roots now,
take a number each and move the rows after them, and `u` loses it while
`$n23` gains one. `_outDerived` and `_outDropped` are keyed the same way,
and a binding's value is numbered from the binding's own number, so they
collide too.

Every use of the three found can only refuse a drop: taint refuses, the
stash `_outDerived` closes only grows, and `_outDropped` skips a drop. The
reads, which place a drop, are what a `let` takes its own root out of on
the way out. So a collision costs a drop the proof would have allowed, not
a wrong one, and both rows answer the same on every target; what it breaks
is that one binding's drops depend on unrelated code beside it.
Registered (`open-items.md`); the leaning is numbers no two walks share,
since scoping the taint by hand would lose the fixed point, which needs a
local's taint from one round in the next. Gilbert asked it fixed before
anything else: §OP24.

**The gates.** Sixteen, `fmt-fuzz` left out (no syntax changed): thirteen
pass at once; `core-golden`, `fmt` and `beam`'s link fail on
`drop-owned`'s new row, whose goldens are new, and `core-golden` and `fmt`
on `inplace-affine-elements`, the renumbering above. Re-recorded, the three
pass. `run` is 3,385 pass, 58 diverges, 553 skip; `optimize` 592, 4, 115;
`embed` 158 pass, 7 skip; `wire`'s reports move by the new row's nodes.

## OP24 · D1047: no two walks share a root number (2026-11-02)

§OP23 found the drops' root numbers colliding between a literal's
elements. Reading every place the pass numbers a root found four more
shapes: a binding's value was numbered from the binding's own number; a
case's scrutinee from its hidden root's; a case's arms, a letrec's values
and an update's base and fields all from one start, as a literal's
elements are; and every join of a group numbered its parameters from the
group's start, which `jump` relied on, handing each argument to `start + i`.

**D1047: each walk numbers in a range of its own.** `rootsIn` bounds what a
walk of an expression may number: a binding, a parameter, a pattern's
binder, a case's hidden root, each one. A node's children start where what
the children before them may number ends; a let's value starts after the
binding's number and its body after the value; a case's scrutinee after
the hidden root, each arm after the scrutinee and the arms before it; each
join of a group after the joins before it, its own start in its
`JoinInfo` for `jump`, and the group's body after them all. The bound is
an upper one, so a range may leave numbers unused, and a walk's start
reads only the walks before it, so the siblings' lazy walks stay lazy. The
filters that tell an outer root from a local (`_root < start` for a
lambda or a join group) hold as before, since every local still numbers
from at least the start.

**What moved.** `core-golden` moves on five cases, all drops, none of the
marks. Taken from `GENG_DROP_REPORT` before and after:

| case | drops in `results`, before | after | the new ones |
|---|---|---|---|
| `inplace-affine-elements` | 2 | 9 | `b` in five rows, `t`, `$n23` back |
| `drop-builder` | 6 | 10 | `g .cells` in three rows, `w .cells` in one |
| `drop-over-set` | 7 | 8 | `$n25`'s elements, after `pagesTotal` reads it last |
| `drop-owned` | 20 | 20 | none: the drop loops' names, which carry the root's number |
| `drop-through-loop` | 14 | 14 | the same |

Each new drop was refused before with "it was handed on while still read",
the colliding taint; none of these rows hands one on to a function that
stashes it (no `Case` function's summary stashes anything). Read against
the source: `inplace-affine-elements`' `b` is moved into `push` and
dropped after `b2`, which holds its pages, is read last; `drop-over-set`'s
`$n25` is the builder `Builder.set` answers, `b` moved into it, read by
nothing after `totalsFrom`. `drop-builder`'s third row, "a builder frozen
into an array, the array read after", now drops `g.cells` around
`a = Builder.toArray g.cells`: an `Array Int` holds no transient, so the
proof does not link `a` to the builder, and the drop is safe because
`tr_to_array` freezes the builder and `geng_tr_drop` does nothing to a
frozen one (D1026). The row was built to hold that test, and it was
being held by a collision instead. An element loop, the drop §OP23's
crash was, is made only for elements with owned bytes, whose type is
tracked and keeps the link.

The summaries move the same way, more precise: parameters exclusive that
were not (`Array.mapAndFlattenHelp`'s first, `Json.Value.foldrHelp`'s
first, `String.Parser.Advanced.skip`'s second, `map2`'s second), one
stash bit cleared (`Array.partitionHelp`'s fifth), and
`Protobuf.Encode.fixed`'s result fresh; in the cases, `drop-builder`'s
`rowAt` and `drop-owned`'s `ownedFrom` gain an exclusive parameter.

puritty's drop report, its fuzzer built with the compiler before and
after: every line under `Vt` the same, 451 drops; what differs is eight
library summaries and four reasons.

**The gates.** All sixteen pass with the five goldens re-recorded, at
§OP23's counts: `run` 3,385 pass, 58 diverges, 553 skip; `optimize` 592,
4, 115; `embed` 158, 7 skipped; `native` 12; `suites` 41.

## OP25 · An element written back where it was read: why the marks lose it, and what fixing it would take (survey, 2026-11-28)

*Why.* puritty's VC81: `Vt.Compact.remapPages` read each page out of the
scrollback's builder and wrote it back updated. Its result was never fresh,
and through `compacted`, `compactIfDue` and `Vt.feed` the whole terminal was
copied at every feed, 1.41 G instructions to 2.59 G on `vte-scrolling`.
puritty copies each page into a new builder now. This section asks what the
marks would need to keep the in-place form.

**A program of fifty lines shows it** (native, a builder of `{ n : Int,
text : Owned }` handed in fresh). Each loop is `taken` on its builder:

| loop | its result |
|---|---|
| `Builder.get i b`, then `Builder.set i { p \| n = p.n + 1 } b` | not fresh: "a call of `set$kP`, argument 1: an update: not its own" |
| `Builder.update i (\p -> { p \| n = p.n + 1 }) b` | not fresh: "not its own: a join's parameter b" |
| `Builder.swap i placeholder b`, updated, `Builder.set` back | not fresh: "`swap$kP`, whose result is not fresh" |
| the builder passed on untouched | fresh |

Each parameter is exclusive. It starts in `core`. `Array.Builder.update`
is `T.set builder at (f (T.get builder at))`, and `swap` is `let old =
T.get builder at in { old = Just old, builder = T.set builder at value
}`. The report says of both that the builder is "handed on while it was
still read". To the marks, an element read is a part of its container
(D1036): its place is the builder's own, with no step, as `Step` has only
`SField`. So a value read from slot `at` and the builder it came from
cannot be told apart, and handing the builder to `set` while that value
lives, or is written back, makes the builder share with itself. That is
right in general: `set i (get j b) b` leaves two slots holding one
object. It is too strict only where the index is the same, since `set`
then overwrites the very slot the value was read from, and the old value
is in the builder no more.

**What it would take.** Either of:

1. *An element place with its index.* A `Step` for an element read at an
   index variable, `b.[at]`, carried through every place operation that
   compares paths: prefixes, the parts of D1057, links and taints. Two
   element places of one builder would be taken to overlap unless their
   indices are the same variable, and a `set` at `at` would detach what
   was read at `at`. That is a change to the walk's core type, felt in
   most of `InPlace.hs`'s 3,200 lines and in the drops' walk beside it.
2. *A primitive that takes an element out.* `TrTake b at` answers the
   element and the builder, the slot left to be written. The marks would
   take the element as the builder's to give, its own when the builder is
   exclusive, and `update` and `swap` would be written with it. That is a
   new primitive in Haskell, the C backend's runtime and BEAM's: the
   two-stage build, both runtimes embedded again, and the wire's count.

**What it would buy now.** In puritty's application build
(`GENG_INPLACE_REPORT`, 7,575 functions, 815 of them not fresh), the
pattern reaches four directly: `core`'s `Array.Builder.update`, `swap`
and `Array.update`, and puritty's `Main.reopenTab`. None of them is on a
hot path. The causes that dominate are other ones: a callback, which the
walk cannot see into ("a call of a call of a function value"), and a
loop's accumulator. `remapPages`, the one that cost something, is
written another way now, and puritty's `scripts/inplace.py` keeps
`feed`'s path fresh.

**Not built.** Neither form is worth its size for four functions. This is
for when a hot path needs `Builder.update` of records. Option 1 is the
general one, and option 2 the smaller. The open item stays registered,
pointing here.
