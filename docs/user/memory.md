# How Geng manages memory

*Draft, 2026-10-26, brought up to date 2026-11-01. For people writing Geng
who want to know what happens underneath the values they write: what is
copied, what is written in place, what makes that safe, and how each target
gets memory back. Every claim is from a decision or a measurement, cited,
and the figures are from the documents they name. What is decided and not
yet built says so. [affine.md](affine.md) is the
guide to the rules a builder follows; this page is the picture they fit in.*

## The short version

1. **Every Geng value is immutable.** Nothing you write can change a value
   someone else holds. A function that "updates" a `Dict` answers a new
   `Dict`, and the old one still says what it said.
2. **Underneath, some updates are writes in place.** The compiler and the
   runtime write in place wherever they can tell that no one can see the
   difference: an `Array` push at the end of its buffer, a `Dict` threaded
   through a loop that keeps no old version, and a builder. That is a
   speed, and it never changes what a program prints.
3. **A builder is the one place you can see it.** `Array.Builder` is a
   mutable buffer behind a pure interface. Since 2026-10-26 it is an
   **affine** type: the compiler refuses a program that uses one builder
   twice, so that it can always be written in place.
4. **Natively, memory comes back through a collector, not reference
   counting**: a nursery of Geng's own for young values, in front of the
   Boehm collector for the ones that live. JavaScript uses V8's collector
   and the BEAM its own. The collector stays (D1028).
5. **What you own is freed when you drop it** (D1026, built 2026-11-01).
   Natively, a builder a record holds gives its buffer back to the
   allocator where the compiler sees the record read for the last time,
   instead of waiting for the collector. Owned values are freed; shared
   ones are collected.

## 1. The model you program against: values never change

Geng is pure, as Gren and Elm are. A value cannot be changed after it is
made, so sharing it is always safe:

```gren
let
    before = Dict.fromArray [ { key = "a", value = 1 } ]
    after = Dict.set "b" 2 before
in
-- `before` still has one entry; `after` has two.
```

This is the model, and it is the whole of it as far as what a program means:
there is no way to observe a write. Everything below is about what that
model costs and how the implementation keeps it cheap.

Done naively, "answer a new value" means "copy the old one", which would make
every update O(n). Geng's types avoid that in one of three ways.

### Sharing structure: `Dict`, `Set`, records, custom types

A `Dict` is a balanced tree. `Dict.set` copies the path from the root to
the changed leaf, about log₂ n nodes, and the new tree points at every
other node of the old one. Both versions exist; they share almost
everything. Records and custom types are the same: `{ r | x = 1 }` makes
one new record whose other fields point at the same values `r` points at.

This is called a *persistent* data structure, and it is why sharing is
free: the old version is still a valid tree.

### A view over a buffer: `Array`

An `Array` natively and on JavaScript is a **view over a buffer**: a pointer
into a block of memory, a length, and room past the end (D703, D709;
[`m3-pushlast.md` §PL12–§PL15]). It is the shape of a Go slice, and it
behaves like Go's `append`:

- `Array.pushLast x arr` **writes in place** when `arr` ends exactly where
  the buffer's written part ends, which is the usual case in a loop that
  grows an array, and copies into a bigger buffer when it does not.
- A slice (`Array.slice`, `dropFirst`, `takeFirst`) is another view over
  the same buffer, so it costs nothing to make, and **a small slice of a
  large array keeps all of the buffer alive**, up to four times what the
  slice holds before Geng copies it instead (D705).
- `Array.set` copies the array (D750), except in a loop that sets
  elements of the array it hands back to itself, in the loop's own body (a
  recursion or a fold's function), which the compiler writes in place
  natively and on JavaScript (Dgmk34). An `Array` is for building once and
  reading; a builder is for writing, and is the only way that is promised
  ([`performance.md`]).

The trick that keeps this pure is that a push writes only *past* the end of
every view that exists. If two arrays share a buffer and one of them is
pushed onto, the other never sees the new element, because its length says
it stops before it. If both are pushed onto, the second push finds the
buffer's end already taken and copies.

On the BEAM an `Array` is an Erlang tuple, which cannot be written after it
is made (D706); a pass, `arraytr`, rewrites the loops that grow one into a
builder instead (§PL16, §PL17).

### Strings and `Bytes`

A `String` is UTF-8 with a 48-byte header natively, and is never written
after it is made. `String.length` counts once and keeps the count (D778).
The 128 one-character ASCII strings are made once and shared (D779). A
`Bytes` is the same idea for binary data. Neither has an in-place update
you can reach; building them is done through encoders that write into a
transient `core` keeps to itself (D233).

## 2. Where Geng writes in place underneath

The rule is the one in `core.md` C7 and D518: **a backend may write in place
where it can prove no one else holds the value, and the program must not be
able to tell**. Each of these is invisible to the program; each is a speed.

### A `Dict` or `Set` threaded through a loop (the transient, D583)

```gren
countWords : Array String -> Dict String Int
countWords words =
    Array.foldl (\w counts -> Dict.update w (\n -> Just (Maybe.withDefault 0 n + 1)) counts) Dict.empty words
```

Each step hands the next only the `Dict` it just made, and nothing keeps an
older one. A compiler pass, `transient`, sees that shape and calls a twin of
`Dict.set`, `update` or `remove` that writes the tree's nodes in place
instead of copying the path ([`m3-inplace.md` §IP10]).

What makes it safe is an **owner**: each node remembers which loop made it,
in spare bits of its colour natively and in a property only these nodes
carry on JavaScript. A node the loop made itself is written in place; a node
it did not make, one that came from before the loop and may be shared, is
copied first, as the persistent `Dict.set` would. So even a `Dict` that came
into the loop from somewhere else is safe: the loop copies what it did not
make, once, and writes what it did.

Natively this took a word-count loop from 1.08 s to 0.76 and a cache
benchmark from 2.34 s to 0.88 ([`m3-inplace.md` §IP10]). Where the pass does
not apply (a loop that also stores the `Dict` in a record, say), the code is
persistent and correct, only slower.

### An `Array` pushed onto

As above: a push at the end of the buffer is a write, with no pass and no
proof needed, because the length of every other view protects it.

### Inside `core`

`Bytes.Encode`, `Bytes.flatten`, `Json.Value` and the array functions build
their results in transients that never leave the function that made them,
so no program can hold one. `core` is trusted to use them once each; the
refinement checker proves each write is in bounds (D863).

### What is not written in place

Records, custom types and `String` are always persistent, and a `Dict` or
`Set` outside a loop the transient takes. A program does not get a mutable record. Values never
change in place where a program could see it; the cost of that is a copy
where the compiler cannot prove the write is unseen, and Geng tells you
where that cost is ([`performance.md`]).

## 3. Builders, and why they are affine

### A builder is a buffer

`Array.Builder` is the one in-place write you ask for by name. It is a
mutable buffer with a pure interface: each write answers "the builder after
the write", and you hand that on.

```gren
squares : Int -> Array Int
squares n =
    Array.foldl (\i acc -> Builder.pushLast (i * i) acc) (Builder.empty n) (Array.range 0 (n - 1))
        |> Builder.toArray
```

(There is no type called `Buffer`. "Builder" is the name; "buffer" is what
it is.)

Because the interface is pure, nothing stops a program from keeping an
older builder and using it again:

```gren
let
    a = Builder.pushLast 1 b
    c = Builder.pushLast 2 b    -- b used again
in
...
```

If both writes went into the same buffer, `a` would see the 2 that `c`
wrote. That broke purity, and D753 found a program that read a stale value
that way.

### The builder before the checker: correct however it was shared (D903)

From D903 until the checker refused every program that shares one, a
builder was a *persistent array*: a write
went into the buffer, and the older handle became a record of what that
write replaced. Reading the older builder walked the record back, so `a` and
`c` above both read what they should. The common case, where each builder
is used once, paid one small allocation a write for the record. The rare
case, where an older one is read, paid the walk and a copy. It was always
correct, and silently slower when a builder was shared
([`m4-puritty.md` §VA10]; `Builder.set` went from 3.8 ns to about 5).

### Affine: the compiler refuses a builder used twice (D922)

The affine rule removes the reason for the record. A value of an **affine**
type can be used once: written, stored, answered or handed to a function that
takes it, at most once on each path through the code. It may be looked at
(`Builder.length`, `Builder.get`) as often as you like before that. A
program that breaks the rule does not compile; it gets an `OWNERSHIP` error
saying where the value was used up and where it was used again. The example
above is refused.

What is affine (D921, D922):

- `Array.Builder`, and `core`'s own transients;
- a record with an affine field, with nothing to declare;
- a custom type that holds one, which says so with `@affine`.

Everything else, `Array`, `Dict`, `String` and records of them, is shared
freely, as it always was. Affinity is not "Geng is becoming mutable". It is
the narrow set of types whose writes you can see, made safe by the type
checker instead of by the runtime.

What you write for it:

- **`taken`** on a function's parameter says the function takes the value,
  so the caller cannot use it after the call. An unmarked affine parameter
  only looks. Since 2026-10-26 the compiler holds a signature to its marks
  ([affine.md](affine.md), D920, D965).
- **`Builder.copy`** and **`Builder.slice`** when you do want two: an
  explicit copy, paid where you wrote it (D931).
- Nothing else. Borrowing (reading a builder from inside a closure a fold
  runs, reading an element without taking it) and what generic code may do
  with a value are worked out by the compiler from the code (D928–D930,
  D935).

### The runtime relies on it (D976)

Every build is checked ([`m4-own.md` §OW27]), so no program can reach an
older builder, and since D976 the runtime counts on that: natively and on
JavaScript a builder is one handle on a buffer for as long as it lives, and
a write is a store into the buffer that answers the same handle, with no
record. Nothing builds a program the checker refuses, not even a development
switch, since such a program may answer wrong (D977). puritty's builder
screen runs 1.1–3× faster than it did under D903 ([`m4-own.md` §OW35]).

Natively one cost stays: a buffer of pointers of at most 1 MiB that a minor
collection has seen is copied once, at its next write, so that the collector
need not remember every element written into an old buffer (D975, §OW34.3).
On the BEAM a builder stays the persistent tree it is, which is correct
whatever the checker says, so the BEAM gains nothing from the rule and pays
nothing for it.

### Freed where it is dropped (D1026)

A value of an affine type that is used for the last time without being
handed on is *dropped*. Natively, the compiler gives a dropped record's
builders back to the allocator there, so that the next allocation of that
size reuses the memory at once rather than leaving it for the collector to
find. This is puritty's resize ([`m4-free.md` §FR11]):

```gren
resizeTo : Int -> Int -> (taken t : Term) -> Term
resizeTo cols rows t =
    let
        old = settle t.screen              -- takes the screen out of t
        made = resizeScreen cols rows old  -- only looks at it
    in
    { t | screen = made.screen }
```

`old` is read for the last time by `made`'s value, so the old screen's
buffer is freed once `made` is computed. That is what Ghostty does by hand
when it reflows its pages, and what Rust does with drop. JavaScript and the
BEAM do nothing there.

A buffer is freed only where nothing can still reach it:

- nothing after the binding reads the record, or anything that may share
  its builders, such as a borrow of one of its rows;
- the binding's own value does not hold them (`made` holds new rows, not
  `old`'s), which the compiler reads off each function's body;
- the record was its own: made in this function, handed over by every
  caller as their last use of it, or taken by a `taken` parameter, which
  the checker guarantees no caller uses again;
- the builder still owns its buffer: one that handed it out with `toArray`
  is frozen, and the buffer is now an `Array` anyone may share.

Where the compiler cannot show all four, the collector frees the buffer,
as it did before. Two more limits for now: only a builder a record holds
is freed, not one held in a local of its own, and only a buffer of plain
values (numbers, characters), not one of pointers.

In puritty it frees each screen a resize leaves (20 resizes of a
10,000-row line, 15 ms to 12). Most of what a resize leaves is the pages'
text, which is `Bytes`, a shared type, so the compiler cannot free it.

### Owned bytes, and what holds them (D1031, D1032)

[`Bytes.Owned`](../m4-owned-pages.md) is bytes with one owner, for what a
program makes once, reads many times and then drops as a whole, such as a
terminal's pages of scrollback:

```gren
import Array.Builder as Builder
import Bytes.Owned as Owned exposing (Owned)

type alias Page = { text : Owned, cols : Int }

pageOut : (taken b : Builder UInt8) -> Int -> Page
pageOut b cols =
    { text = Owned.fromBuilder b, cols = cols }   -- the builder is taken
```

It is written into a `Builder UInt8` and made `Owned` with `fromBuilder`,
which copies the bytes once at their exact length and takes the builder.
After that it is only read: `length`, `get` and `getProven` (whose index the
compiler proves, as `Bytes.getProven`'s), `appendTo`, which copies a range of it
onto another builder, and `takeFirst`, which shortens one it takes. It is
affine, as a builder is, so a function that only reads a page borrows it, and
the compiler refuses a program that uses one after handing it on. Nothing
takes a `Bytes` view out of one; `toBytes` makes a `Bytes` that may be kept
anywhere, natively a copy.

Natively the compiler gives its bytes back where it is dropped, under the
same four conditions, and drops what holds them too: a record of owned
fields, and an `Array` or `Builder` of such records or of owned values,
element by element, when the container is dropped. A borrow of an element
read after the container is the case that must not be dropped, and is not:

```gren
let
    first = firstText pages     -- a borrow of the first page's text
    total = pagesTotal pages    -- pages' last mention: not dropped here,
in                              -- since `first` is read after
Owned.length first + total
```

What is left to the collector, on purpose: the pages `Array.takeFirst`
leaves behind when it keeps the first ones, and the containers' own arrays
of pointers, which are small (D1033). On JavaScript and the BEAM an owned
value is bytes as `Bytes` are, and the collector frees it.

### How it compares

- **Rust** moves by default and borrows with `&`; Geng only looks by default
  and takes with `taken`, and only for the few affine types. Most Geng code
  never meets the rule.
- **Clean's uniqueness types** and **Linear Haskell** put the same idea on
  every type; Geng puts it only where a write in place is visible.
- **Koka's Perceus** and **Swift's copy-on-write** find unique values at run
  time by a reference count, which Geng's native runtime does not keep
  (below).

## 4. Getting memory back, on each target

A pure language makes a lot of short-lived values: every `Dict.set` makes
log n nodes, and most are garbage by the next step. How each target reclaims
them:

| target | collector |
|---|---|
| native (C) | a nursery of Geng's own in front of Boehm; no reference counting |
| JavaScript | V8's, generational and moving |
| BEAM | Erlang's, per process |
| host library (C or Go calling Geng) | the native one, with handles for values the host holds |

### Native: a nursery in front of Boehm

**The nursery** (D554–D566, [`m3-memory.md` §MM10–§MM14]). New values are
allocated by bumping a pointer into 32 KB chunks: a few instructions, no
call. Most values die young: §MM4 measured 3.5% of what `geng fmt` allocates
surviving a 4 MB nursery, 6–12% for most other programs. When the nursery
fills, a minor collection copies the survivors out and the chunks are reused,
so the dead cost nothing at all.

**Boehm** holds what survives. It is a *conservative* mark-and-sweep
collector (D5): it treats any word that looks like a pointer into the heap
as one. That lets the C backend run without telling the collector every
pointer's place, and it costs four things (native.md, "Memory"):

- a stale word on the stack can keep a value alive until it is overwritten:
  a bounded leak, never a crash;
- Boehm never moves an object, so there is no compaction, and the heap grows
  to about twice what is live (D520);
- it stops the program to mark, on one thread (D558), for about 4 ms for
  each 100,000 small live objects; a minor collection is a fraction of a
  millisecond, and a `String`'s or `Bytes`' contents are never read as
  pointers (D900);
- it cannot see a pointer a C or Go host keeps, which is why an embedded
  library hands the host an integer handle from a rooted table instead of a
  pointer (D7).

The stack is scanned conservatively too, so a nursery value a stack word
points at is pinned rather than moved. The runtime's own structures, the
scheduler's, are laid out precisely (D565). A write of an older value into
a newer one is recorded so that a minor collection does not miss it
([`m3-remset.md`]).

**Why not reference counting.** Swift, Koka and Lean count references, free
a value the moment its count reaches zero, and reuse a value's memory in
place when its count is 1. That is the in-place update of section 2, found
at run time. It was measured twice and not taken:

- **D557** (2026-10-01), over core's `Dict` in C: it tied the collector on
  `map_sum`, lost to the transient on the cache benchmark (1.7–2.1 s against
  1.11), and would pay an increment and a decrement on every other program.
- **D914** (2026-10-25), after the nursery: on six of eight programs the
  collector is within 0.1 s of an allocator that never frees at all, so
  there is little left for counting to win. The one shape where it would
  win, a program that keeps every version (an undo history), is registered,
  to revisit if a real program has it ([`m4-unique-questions.md` Q3]).

- **D1028** (2026-11-01), after puritty's resize was measured: with the
  buffers it drops freed where they are dropped, a resize with no collector
  at all is no faster than one with it ([`m4-free.md` §FR4]). What owned
  values cost is freed without counting; what is shared is where the
  collector is nearly free.

So the in-place writes Geng does get are proved before the program runs
(the transient, affine builders), not found by a count while it runs, and
the same proof is what frees owned memory (D1026).

**The heap is not mapped ahead.** Boehm's heap grows as a program needs it,
and while it is small it collects more often. A heap given ahead
(`GC_INITIAL_HEAP_SIZE`) saves collections on some programs and touches
more memory on others; freeing what is dropped did as well on both,
without guessing a size ([`m4-free.md` §FR10]). Whether an application
may ask for a heap at start is registered, to be measured once D1027 is
built.

**Where native stands.** On six of seven programs of `bench/memory` native
was ahead of node before the nursery, and the nursery took most of the
collector's time away ([`m3-memory.md` §MM1], [`m4-unique.md` §UQ4]).
A program that holds millions of short strings uses more memory natively,
because of the 48-byte header: 16,384,000 strings take about 1 GB natively
and 0.55–0.8 on node.

### JavaScript

Values are JavaScript objects and arrays, collected by V8. The `Array`
view, the `Dict` transient's owner property and the builder are Geng's;
everything else is V8's: a generational, moving collector.

### BEAM

Each Erlang process has its own heap and collects it alone, so one task's
garbage never pauses another. Nothing is written in place: a tuple is never
written after it is made (D518), a builder is a persistent tree, and the
`Dict` transient does not run there.

## 5. What this means when you write code

- **Write as if every value were copied**; it means what it says. Then know
  which updates are cheap: a `Dict` update is log n, a push is O(1) at the
  end, `Array.set` is O(n), a builder write is O(1).
- **Grow arrays by pushing, or use a builder.** Both write in place. A loop
  that `Array.set`s the array it threads, in its own body, is written in
  place too; one that hands the array to another function to set it, a
  step function, copies it every step, and is a builder's.
- **Thread a `Dict` through a loop** and do not keep the old one, and it is
  written in place; keep the old one and it still works, persistently.
- **Use each builder once**, hand on what each write answered, mark a
  function `taken` when it takes one, and `Builder.copy` when you mean two.
  The compiler tells you when you do not.
- **Keep large buffers you replace in something you own.** A record holding
  a builder of plain values, dropped, is freed at once natively (D1026),
  and marking a function's parameter `taken` when it takes one helps the
  compiler see it. A large `Array` or `Bytes` you replace waits for the
  collector.
- **Copy a small slice of a large array** that you keep, if the large one
  should be freed ([`performance.md`], "What a slice costs").
- Natively, **few large objects mark faster than many small ones**: one
  `Bytes` per page of rows is nearly free to mark where one `String` per row
  is not ([`m4-puritty.md` §VA7]).

[`m3-pushlast.md` §PL12–§PL15]: ../m3-pushlast.md
[`m3-inplace.md` §IP10]: ../m3-inplace.md
[`m3-memory.md` §MM10–§MM14]: ../m3-memory.md
[`m3-memory.md` §MM1]: ../m3-memory.md
[`m3-remset.md`]: ../m3-remset.md
[`m4-puritty.md` §VA10]: ../m4-puritty.md
[`m4-puritty.md` §VA7]: ../m4-puritty.md
[`m4-own.md` §OW27]: ../m4-own.md
[`m4-own.md` §OW35]: ../m4-own.md
[`m4-unique.md` §UQ4]: ../m4-unique.md
[`m4-free.md`]: ../m4-free.md
[`m4-free.md` §FR4]: ../m4-free.md
[`m4-free.md` §FR10]: ../m4-free.md
[`m4-free.md` §FR11]: ../m4-free.md
[`m4-unique-questions.md` Q3]: ../m4-unique-questions.md
[`performance.md`]: performance.md
