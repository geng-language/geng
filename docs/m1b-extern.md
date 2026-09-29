# `@extern`, and the kernel splicer's deletion

Status: **survey §H1–§H9, written 2026-09-14; §H7 decided the same day as
D192–D197 (§H10).** The steps are §H8. Steps 1–3 are done (§H10–§H12), and
step 4, the JS backend, had six questions, decided as D198–D203 (§H13, §H14),
and was built at §H15. Step 5 moved `node`'s effects, all but `Sqlite` (§H16).
Step 6 moved `core`'s: `Time`, `Process.sleep`, `Stream` and `Crypto` (§H17).
Step 7 is complete: all four groups are built and `String.js`, `Json.js`,
`Bytes.js` and `Array.js` are deleted (`m1b-str-prim.md` §Z10, `m1b-json.md`
§O22, `m1b-bytes-prim.md` §BY14, `m1b-arr-prim.md` §AR16). Step 8, the hand-over
to close-out item 4, is §H18.

This is the **third item of the M1b close-out** (`open-items.md`, "M1b
close-out — before M2"). `ffi.md` decided the FFI in F1–F8, and F7 decided that
`Gren/Kernel.hs` dies at M1b. `Source`, `main : Task Never {}` and `core`'s
shrink come after this item. So does the manifest, because D50 derives a
package's `target` from its `@extern` languages.

Governing decisions: **F1** (`@extern(lang, …)` on an ordinary declaration, which
must return a `Task`) and **D42**; **F2 / D43** (marshalling is the identity on JS
and the BEAM); **F3** (compiler-generated inbound normalization); **D45 / F7** (the
splicer dies at M1b, and so does the `gren`-organization restriction); **D60 /
`syntax.md` S2** (`@externPure`, counted in the package interface); **D73** (`String`,
`Array` and `Bytes` are `@prim`s, not externs); **D77** (an extern names a
language, not a target); **D81 / C16** (kernel JavaScript is the build system's, not
the IR's); **C13** (the `@prim` table).

The survey was asked to measure the kernel as it stands and to check F1–F7
against it before any of it is built. It found that **F2's central claim holds
only in a development build** (§H2), and that **the splicer cannot be deleted by
this item alone** (§H6).

---

## H1 · What is true today, measured

**The kernel.** Two vendored packages still have kernel JavaScript. `core` has
15 files and 4,174 lines, where F7 counted 3,942 and 17 files. `node` has 9
files and 2,165 lines, which F7 did not count at all. Read from the sources:

| package / file | lines | top-level definitions | called from Gren | `Task` bindings | cancel functions | Gren names it references | record fields it names |
|---|---|---|---|---|---|---|---|
| `core/Crypto` | 905 | 43 | 35 | 35 | 0 | 37 (34 constructors) | 10 |
| `core/Platform` | 624 | 36 | 5 | 3 | 0 | 16 | 5 |
| `core/Json` | 431 | 43 | 32 | 0 | 0 | 8 | 6 |
| `core/Scheduler` | 430 | 26 | 10 | 5 | 1 | 0 | 0 |
| `core/String` | 404 | 30 | 24 | 0 | 0 | 5 | 3 |
| `core/Debug` | 349 | 18 | 2 | 0 | 0 | 2 | 5 |
| `core/Stream` | 290 | 17 | 16 | 14 | 0 | 6 | 4 |
| `core/Bytes` | 249 | 32 | 8 | 1 | 0 | 8 | 3 |
| `core/Array` | 247 | 32 | 30 | 0 | 0 | 5 | 5 |
| `core/Utils` | 79 | 8 | 2 | 0 | 0 | 3 | 0 |
| `core/Time` | 48 | 4 | 4 | 4 | 1 | 5 | 0 |
| `core/Math` | 44 | 19 | 15 | 0 | 0 | 0 | 0 |
| `core/Basics` | 41 | 6 | 6 | 0 | 0 | 0 | 0 |
| `core/Process` | 17 | 1 | 1 | 1 | 1 | 2 | 0 |
| `core/Bitwise` | 16 | 1 | 1 | 0 | 0 | 0 | 0 |
| `node/FileSystem` | 759 | 47 | 42 | 41 | 1 | 21 (14 constructors) | 20 |
| `node/HttpClient` | 369 | 13 | 5 | 5 | 0 | 20 (11 constructors) | 15 |
| `node/WebSocketServer` | 218 | 12 | 9 | 4 | 0 | 9 | 6 |
| `node/ChildProcess` | 214 | 8 | 2 | 3 | 1 | 8 | 23 |
| `node/Sqlite` | 193 | 10 | 8 | 7 | 0 | 15 | 10 |
| `node/Node` | 168 | 13 | 9 | 9 | 3 | 8 | 9 |
| `node/FilePath` | 98 | 9 | 5 | 0 | 0 | 0 | 4 |
| `node/HttpServer` | 92 | 8 | 3 | 1 | 0 | 8 | 8 |
| `node/Terminal` | 54 | 4 | 4 | 4 | 1 | 3 | 4 |

"Called from Gren" counts distinct `Gren.Kernel.X.name` uses in the package's
`.gren` sources: **191 in `core` and 87 in `node`**. "`Task` bindings" counts
`_Scheduler_binding`. "Cancel functions" counts the bindings that hand back a
function to stop the work, which is how `Task.race` and `bracket` cancel (D57).
"Gren names it references" counts the splicer's `__Module_name`. "Record fields"
counts its `__$field`, which `--optimize` renames. The counts are by regular
expression, so they are close rather than exact; three names Gren calls
(`Json.wrap`, `Json.unwrap`, `Debug.log`) are defined per mode and escape the
definition count. The cancel functions were read one by one.

**Much of it is the fork's.** Since the tags, the fork has changed `core`'s
kernel by 802 lines added and 418 removed across 14 files, and `node`'s by 480
added and 28 removed across 5. That work includes D179, D184, D187 and §Q15.
Whatever replaces a kernel file has to keep those fixes, and the corpus cases
that hold them are how that is checked.

**Where the splicer sits.** `Gren/Kernel.hs` (293 lines) parses each file into
`K.Chunk`s. `Generate.CoreJS` receives them beside the linked Core program, as
C16 put it, and splices each kernel module where the linker's `LKernel` falls.
`Core.Low` also keys on kernel names in three places. `Name.isKernel` has two
callers outside its own module: `Canonicalize.Expression`, which enforces the
`gren`-organization restriction, and `Gren.Kernel`. `Core.Low` has an `isKernel`
of its own over Core names.

**`@prim` is half built.** The attribute syntax exists (`Parse.Declaration`,
`Attribute = Derive | Prim`, with a comment reserving the third constructor for
`@extern`). `Canonicalize.Prim` checks a declared type against the table.
`core` declares **106 of `Core.Prim`'s 158 primitives**, all of them integer,
float and conversion ones. The `str_`, `bytes_`, `bt_`, `arr_`, `tr_`, `task_`,
`source_` and `debug_log` groups, 52 primitives, have no declaration in `core` and no
type in `Canonicalize.Prim`, which says why: each is a design question.

**Core has no extern.** `v5.proto` has no message for one, and `core.md` only
mentions externs in passing (C13, and the four mandatory effects at "The four
mandatory effects"). A kernel-backed name reaches the linker today as a
`gren/kernel:` reference that C16 keeps outside the IR. An `@extern` has a
declared type and belongs to a package, so it has to be in Core. That means a
schema version.

## H2 · F2's identity marshalling holds only in a development build

F2: "A Geng record *is* a JS object … a custom type *is* a tagged tuple. There is
nothing to marshal." F3 then generates an inbound normalizer per declared type.

**Measured**, on the fork and on stock 0.6.6, one program with a record inside a
custom type:

| | the fork, dev | the fork, `--optimize` | stock 0.6.6, `--optimize` |
|---|---|---|---|
| `Square { side = 2, label = "sq" }` | `{ $: 'Square', a: { label: 'sq', side: 2.0 } }` | `{ $: 1, a: { A: 'sq', V: 2.0 } }` | `Square({ bU: 'sq', ci: 2 })` |
| `Just x` | `{ $: 'Just', a: x }` | `{ $: 0, a: x }` | — |
| `env.stdout` | `env.stdout` | `env._` | `env.ck` |

Under `--optimize`, **a constructor's tag is its index and every record field is
renamed**, from a table the compiler builds for the whole program. The kernel
survives that only because the splicer rewrites its `__Maybe_Just` and
`__$stdout` at link time. It names 35 distinct fields and dozens of constructors
in `core`, and 83 fields in `node`. An ordinary `.js` file, which is what F1
promises an extern is, cannot know either table. So F2's "nothing to marshal"
is true for scalars, strings, `Bytes` and arrays of those, and false for records
and custom types in the build users ship. Functions are §H4's question.

One kernel function already works the other way. `Time.now` takes
`millisToPosix` as an argument (`_Time_now(millisToPosix)`) rather than naming
it through the splicer. **The Geng side passes the constructor in, and the
JavaScript calls it**, which needs neither table.

## H3 · What a `Task` extern's JavaScript returns

F1 says an `@extern` returns a `Task`. It does not say what the implementation
file hands back, and the kernel's answer is private to `Scheduler.js`. Every
effect in the table above is `_Scheduler_binding(function (callback) { … })`. It
calls `callback` with `__Scheduler_succeed(v)` or `__Scheduler_fail(e)`, possibly
synchronously, and optionally returns a function that stops the work.

Three facts constrain the answer:

- **Cancellation is load-bearing and rare.** 9 of the 137 bindings return a
  function that cancels. Five are subscriptions that leave with item 4's
  `Source`: `FileSystem`'s watcher, `Node`'s three listeners, and `Terminal`'s.
  One is the scheduler's own scope (`Task.concurrent` and `race`). The three an
  extern would carry are `Process.sleep`'s timer, `Time.setInterval`'s, and the
  child process `ChildProcess.spawn` kills. `Task.race` and `bracket` depend on
  them since D57 (`m1b-bracket.md`).
- **Completion can be synchronous.** A `Promise` would make every extern
  resolve on a later microtask, which changes the order of observable effects
  against today's kernel. Whether any corpus case would see it is unmeasured.
- **Node's APIs are callback-shaped**, and `FileSystem.js` alone has 41 bindings
  that wrap them.

## H4 · Calling Geng from JavaScript

The kernel calls Gren functions in two ways, and an extern needs a way too. One
is the curried helpers `A2`–`A9`: 52 calls, most in `Platform`, `Scheduler`,
`Array` and `Sqlite`. The other is the names the splicer resolves. §H2 adds a
third reason to call Geng from JS, because that is how an extern builds a
structured value. A Geng function value in the generated JavaScript is
dual-entry (C3), and nothing outside the compiler's own output is promised its
calling convention.

## H5 · What each file becomes

F7 decided the fates. Here they are against the files as measured, with the
amendments D73 and the classes work made since:

| file | lines | becomes | depends on |
|---|---|---|---|
| `core/Crypto` | 905 | `@extern`s in a `geng/crypto` package (P1) | §H7.1, §H7.2, and D34's move |
| `core/Platform` | 624 | deleted with `Cmd`, `Sub` and effect managers; the rest is the JS runtime's | item 4 (D35, D72, `Source`) |
| `core/Json` | 431 | Geng source (C13, J7) | nothing but the work, over `str_` |
| `core/Scheduler` | 430 | the JS runtime's `Task` interpreter, reached by `task_*` primitives | the `task_` group's types (C13), item 4's `Source` |
| `core/String` | 404 | `str_*` primitives in the backend's runtime, plus Geng | the `str_` group's types (§H7.4) |
| `core/Debug` | 349 | mostly deleted (D10); `debug_log` a primitive | Gren calls two names, `log` and `todo`; how much of the rest the REPL's printer still needs is unmeasured |
| `core/Stream` | 290 | `@extern`s in a `geng/stream` package (P1) | §H7.1, §H7.2, D34 |
| `core/Bytes` | 249 | `bytes_*` / `bt_*` primitives, plus Geng | the `bytes_` group's types |
| `core/Array` | 247 | `arr_*` / `tr_*` primitives, plus Geng | the `arr_`/`tr_` groups' types and C7's transient |
| `core/Utils` | 79 | deleted: `compare` and `identical` are what Gren still calls, after D142 took `eq` | `_Utils_cmp`'s callers moving to `Ord` |
| `core/Time` | 48 | `@extern` (a mandatory effect) | §H7.1, §H7.2 |
| `core/Math` | 44 | Geng source, the fdlibm port (A9) | A9 |
| `core/Basics` | 41 | `pow` goes with A9; `toFloat` and the boolean operators become primitives or Geng | — |
| `core/Process` | 17 | leaves `core` (P1), and `sleep` is a `task_` primitive or an extern | D34 |
| `core/Bitwise` | 16 | `countLeadingZeros`: a primitive C13's rule admits and `Core.Prim` lacks | one table entry |
| `node/*` (9 files) | 2,165 | `@extern`s in `node`, 87 of them | §H7.1–§H7.3, and `Source` for its subscriptions |

**`node` is the first real customer**, not `core`. Every one of its 87 names is
an effect on a host API, which is exactly what `@extern` is for. `core` is mostly
primitives and Geng source, and C13 has left each of those primitive groups
undecided on purpose.

## H6 · The splicer cannot be deleted by this item alone

F7's "the kernel splicer dies at M1b" is one sentence, and the files above make
it three pieces of work with different dependencies:

1. **The `@extern` mechanism**: parse, canonicalize, Core, the wire format, the
   JS backend, and a value convention across the boundary. Nothing else is
   needed first.
2. **The primitive groups**: `str_`, `bytes_`, `bt_`, `arr_`, `tr_`, 52
   primitives whose types C13 left open. They replace `String`, `Bytes` and
   `Array`, and `Json` becomes Geng over them. Nothing needs `@extern` first,
   either.
3. **The runtime files**: `Platform` and `Scheduler` cannot go before item 4,
   which removes `Cmd`, `Sub` and effect managers and adds `Source`. F7 already
   calls what is left of them "the JS runtime's private business". That points
   to a runtime the backend ships beside the program, which is not a splice, and
   `task_*` primitives that reach it.

So the splicer's deletion is the **last** step of item 4, not the end of item 3.
Items 3 and 4 share the scheduler, and `open-items` should say so rather than
list item 3 as "`@extern` and deleting the kernel splicer".

## H7 · The questions that block the work

1. **How a structured value crosses** (§H2). *Leaning: only JavaScript's own
   types cross, and the Geng side builds everything else.* A JS extern takes and
   returns `number`, `BigInt`, `string`, `boolean`, `Uint8Array`, JS arrays of
   those, opaque handles, and functions. A record or a custom type is built by a
   Geng function the declaration passes in, as `Time.now` already does. This
   survives `--optimize` with no second name table, it is what C (handles, F2)
   and Erlang (atoms rather than renamed keys) need anyway, and it shrinks F3's
   normalizer to its scalar rows. The alternative, a generated converter per
   type that renames fields and tags at every crossing, is what F2 and F3 would
   literally require. It costs a walk of every structured value in both
   directions, and it ties every extern's ABI to the optimizer's name table. It
   amends F2's table and F3's record and custom-type rows either way.
2. **What a `Task` extern returns** (§H3). *Leaning: the kernel's shape, made
   public.* The implementation is `function (…args, succeed, fail)`, calls one
   of the two once, possibly synchronously, and may return a function that
   cancels. The compiler wraps it in the runtime's binding. It keeps the
   cancellations and the synchronous completions exactly as they are, maps
   directly onto node's callbacks, and a `Promise`-based library adapts to it in
   two lines. A `Promise` return with an `AbortSignal` was the alternative. It
   changes the timing of every effect, and whether the corpus sees that is
   unmeasured.
3. **How JavaScript calls a Geng function** (§H4). *Leaning: every function
   crossing into an extern is a plain n-ary JS function.* The generated wrapper
   adapts a Geng function value to one at the boundary, so no implementation
   file ever sees `A2` or `F2`.
4. **The order of the primitive groups**, since each is C13's open design
   question. *Leaning: `str_` first*, because `Json` is Geng over it, and `Json`
   and `String` are 835 of `core`'s kernel lines. Then `bytes_`/`bt_`, which
   `geng/protobuf` stands on and whose semantics §Q4, §Q11 and §Q16 have just
   pinned down in the corpus. Then `arr_`/`tr_`.
5. **Core and the wire format.** *Leaning: a module-level `externs` table in
   Core, and `v6.proto`.* Each entry is a binder, the language→(module, name)
   pairs, and `pure`. A reference to an extern is an `EGlobal` as today, so no
   expression node is added. It bumps the schema version, which moves every
   golden, `wire.py`, and `geng/core-wire`, regenerated. Doing it early costs
   the least.
6. **Whether `node` moves to `@extern` in this item, or only proves the
   mechanism.** *Leaning: in this item, all of `node` except its
   subscriptions*, which wait for `Source` (item 4). Without a real customer
   the value convention of question 1 is a guess, and `node`'s 74 `Task`
   bindings exercise it.

## H8 · The steps, in order

1. **Settle §H7**, and amend F2, F3 and F7 with the answers.
2. **`@extern` and `@externPure` in the front half**: the attribute, the
   language table (D77), the `Task` rule, the declared type as the contract, and
   lifting the `gren`-organization restriction for `@extern` only. A parse and
   reject corpus.
3. **Core and `v6.proto`** (§H7.5), with every golden, `wire.py`,
   `geng/core-wire` regenerated, and C10's gate moved in one commit.
4. **The JS backend**: an extern module is imported from `src/Ext/<Name>.js`,
   wrapped per §H7.2 and §H7.3, and checked for arity at load (F1's table). Scalar
   normalization per F3's rows that survive §H7.1. `corpus/accept/ffi-*` per F8.
5. **`node`'s effects as `@extern`** (§H7.6), file by file, the fork's fixes
   carried, the `node` kernel shrinking to its subscriptions.
6. **`core`'s effects**: `Time`, and `Crypto` and `Stream` if D34's move
   happens here rather than in item 4.
7. **The primitive groups**, in §H7.4's order, each with its own short design and
   corpus, deleting `String.js`, `Json.js`, `Bytes.js`, `Array.js`, `Utils.js`,
   `Bitwise.js` and most of `Basics.js` and `Debug.js` as each lands.
8. **Hand over to item 4**: what remains of the kernel is `Platform`,
   `Scheduler`, `Process` and `node`'s subscriptions, and the splicer is deleted
   when those are.

## H9 · Corpus obligations

F8's list stands, less the embedding rows, which are M3's:

| case | what it holds |
|---|---|
| `accept/ffi-roundtrip` | every type §H7.1 lets cross goes out and comes back unchanged, in dev and under `--optimize` |
| `accept/ffi-constructed` | a record and a custom type built by a Geng function the extern calls (§H7.1), under `--optimize` |
| `accept/ffi-normalization` | one violating host return per F3 row that survives §H7.1 |
| `accept/ffi-int64-boundary` | D74's three cases |
| `accept/ffi-task-shapes` | synchronous success, asynchronous failure, and a cancelled extern under `Task.race` whose cancel function runs (§H7.2) |
| `accept/ffi-arity-mismatch` | an implementation of the wrong arity, refused at load |
| `reject/extern-not-task` | an `@extern` whose type is not a `Task` |
| `reject/extern-unknown-language` | a language outside D77's table |
| `reject/extern-target-gating` | F8's, which needs D50's manifest and so moves to D174 step 2. *Built in 5d (`m1b-manifest.md` §MF9)* |

---

## H10 · The decisions, taken 2026-09-14

§H7's six leanings were accepted as written by Gilbert.

- **D192** — §H7.1. Only JavaScript's own types cross an extern boundary:
  `number`, `BigInt`, `string`, `boolean`, `Uint8Array`, JS arrays of those,
  opaque handles and functions. A record or a custom type is built by a Geng
  function the declaration passes in, never by the implementation file. F2's
  table and F3's record and custom-type rows are amended.
- **D193** — §H7.2. A `Task` extern's implementation is
  `function (…args, succeed, fail)`. It calls one of the two once, possibly
  synchronously, and may return a function that cancels. The compiler wraps it
  in the runtime's binding.
- **D194** — §H7.3. A Geng function crossing into an extern arrives as a plain
  n-ary JS function, adapted by the generated wrapper. No implementation file
  sees `A2` or `F2`.
- **D195** — §H7.4. The primitive groups land `str_` first, then `bytes_` and
  `bt_`, then `arr_` and `tr_`, each with its own short design.
- **D196** — §H7.5. Core gains a module-level `externs` table, whose entries are
  a binder, the language → (module, name) pairs, and `pure`. A reference is an
  `EGlobal`, and the wire format becomes `v6.proto`. *Amended at §H12: it stays
  version 5.* The schema's own rule is that the version is "bumped by hand for
  any change that is not a pure addition at an unused tag", and a new table at
  `Module` tag 15, with three new messages beside it, is exactly a pure
  addition. The survey's "v6" was wrong and nothing else in D196 moves.
- **D197** — §H7.6. `node`'s effects move to `@extern` in this item, all but its
  subscriptions, which wait for `Source` (item 4). The splicer's deletion is the
  last step of item 4 (§H6).

## H11 · Step 2 · `@extern` and `@externPure` in the front half — **DONE, 2026-09-14**

Both parsers read an extern declaration, and canonicalization checks every rule
F1, D77 and S2 state. A declaration that passes all of them is then refused as
**not compiled yet**, because Core has no extern until step 3 and the JS
backend emits none until step 4. That is the only thing a well-formed extern
meets today, and the corpus records it so that step 3 has to change it.

**The syntax** is F1's, and a declaration may carry several rows:

```gren
{-| Milliseconds since the Unix epoch. -}
@extern(js, "geng_time", "now")
@extern(erlang, "geng_time", "now")
@extern(c, "geng_time_now")
now : {} -> Task x Time.Posix
```

Each row is `@extern` or `@externPure`, a language written as a bare word, and
its names as strings. The rows are followed by an annotation with no equation, as
`@prim` is. The type is `Type.expression`, not an annotation, so an extern is
never constrained: there is no witness a host function could be handed. Under
an `@extern` row only another extern row may follow.

**In the Haskell front half:**

| where | what |
|---|---|
| `AST.Source` | `Extern [ExternImpl]`, `Prim`'s sibling, as the body of a `Value`; `ExternImpl` is purity, language and names |
| `Parse.Declaration` | the `Extern` attribute, `chompExternArgs`, and `externDecl` reading further rows then the annotation; three syntax errors and two indentation errors |
| `Canonicalize.Module` | `checkExtern`, run where the annotation and the body meet, and the `ExternNotCompiledYet` refusal after it |
| `Reporting.Error.Canonicalize` | six reports |

The parser takes any language and any number of names. The table is
canonicalization's, so a wrong language is refused with a sentence about extern
languages rather than as a malformed attribute. The checks, in the order an
author would fix them:

1. **The language is in D77's table**, `js`, `erlang` or `c`.
2. **It has that language's names**: two for `js` and `erlang`, one for `c`.
3. **One row per language.** The report points at both.
4. **One purity** across the rows. S2 makes purity the declaration's, since one
   Geng function means the same thing on every target.
5. **An `@extern`'s type ends in a `Task`**, through its arguments and aliases
   (`Task.Task` is an alias of `Platform.Task`). An `@externPure` may end in
   anything.

**In the second parser and the formatter** (D86): `compiler-common` gains
`AST.Extern` and `AST.ExternImpl`, the same parse, and a module's `externs`.
`gren-format-lib` lays an extern out as a primitive declaration with one
attribute line per row, and normalizes the spacing inside a row. Its render step
peeled only the first attribute leaf into a line of its own, which was enough
for `@derive` and `@prim`. The first extern it formatted came out as
`@extern(erlang, …) @extern(c, …) now : …` on one line, which its own re-parse
refused. It now peels every leading attribute. A three-row extern and a pure one
format to themselves on the second run.

**The `gren`-organization restriction** is untouched, because it guards kernel
imports and no `@extern` reaches it. F7's lifting of it is for any package
declaring an extern, and nothing here asks who is declaring one.

**What holds it**, seven reject cases recorded for `geng-hs`. Stock Gren refuses
each at the `@`, and every other target is asked only to reject:

| case | refused by |
|---|---|
| `reject/extern-not-task` | the `Task` rule |
| `reject/extern-unknown-language` | D77's table, for `java` |
| `reject/extern-names` | a `c` row with two names |
| `reject/extern-duplicate-language` | two `js` rows |
| `reject/extern-mixed-purity` | an `@externPure` row under an `@extern` |
| `reject/extern-attribute-after-extern` | the parser, for `@derive` under `@extern`, so `"parses": false` |
| `reject/extern-not-compiled-yet` | nothing but step 3: three well-formed languages and a pure extern |

The syntax report's example block also named "the two attributes there are",
which was ungrammatical and is now out of date. It shows all three shapes.

**The gates.** All eight pass, in 579 s. `run.py` has 530 case-runs, 35 more:
the seven new reject cases on each of its five targets. 452 pass, 19 diverge as
recorded, 59 skip. `fmt.py` reads the six that parse, and records the seventh
as refused by design. No golden moved, since no accepted program declares an
extern.

## H12 · Step 3 · Core carries externs — **DONE, 2026-09-14 (D196 amended)**

An extern declaration now lowers to Core, crosses the wire format both ways, and
is read by all three readers. A program that declares one gets as far as the
JavaScript generator. The generator refuses it, and names each module and its
externs, until step 4 emits them.

**Still version 5.** D196 said `v6.proto`. The schema's header says the version
is bumped "for any change that is not a pure addition at an unused tag", and
this is one, so it is an amendment to D196 rather than a bump. What moved
instead is `wire.py`'s `unknown-field` file. It wrote tag 15 as the unknown
field, and tag 15 is `Module.externs` now, so it writes tag 16, a two-byte tag.

**The pipeline, by layer:**

| layer | what |
|---|---|
| `AST.Canonical` | `VarExtern name impls pure annotation`, the body of an ordinary `TypedDef`, and `ExternImpl` / `ExternLanguage` |
| `Canonicalize.Module` | builds that definition after §H11's checks, implementations sorted by language |
| `Type.Constrain` | the node is checked against the declaration's own annotation, `VarPrim`'s way; an extern's type is its contract (F1) |
| `Core.AST` | `Extern { binder, impls, pure }`, `ExternImpl { language, names }`, and `Module._moduleExterns` sorted by name (C6) |
| `Core.Lower.Module` | moves every extern definition out of the binds into the table |
| `Core.Pretty` | `extern now : …` then a line per language |
| `Core.Wire` | tag 15, with the three rules the schema cannot state, in both readers |
| `Generate` | `checkForExterns`, after the Core dump and before linking |

An extern is still a definition while it is type-checked. So a reference to it
from its own module, or through an interface from another, is an ordinary top-level or
foreign name, and lowers to an ordinary `EGlobal`. Nothing downstream of Core
needed a new expression node, which is what D196's "a reference is an `EGlobal`"
asked for.

**The dumped Core** of `reject/extern-not-compiled-yet`, read back through the
Haskell reader unchanged:

```
extern now : ({  } -> Platform.Task x Time.Posix)
  js "geng_time" "now"
  erlang "geng_time" "now"
  c "geng_time_now"

extern pure sha256 : (String.String -> String.String)
  js "geng_hash" "sha256"
```

**The schema** gains `Extern`, `ExternImpl` and `ExternLanguage`, and
`Module.externs = 15`. The three rules the schema cannot state are these: at
least one implementation, languages strictly ascending (so one per language and
one encoding of the set), and each implementation with its language's names.
`Core.Wire.Decode` and `Geng.Core.Wire` both enforce them, each in the order the
Haskell reader reads, with two new Geng rules, `NoImplementation` and
`ExternNames`. `Geng.Core.V5` is regenerated, 3,936 lines to 4,099, and
`proto.py` holds it to the generator.

**What holds it:**

- **`tests/Core/WireSpec.hs`** in the fork. It round-trips externs in all three
  languages, pure and not, and has three modules the encoder writes and the
  reader must refuse. The whole suite, `cabal test`, has 373 examples and no
  failures. The gates do not run it, so it was run by hand.
- **`wire.py`** gains a second file every reader must accept, `valid-extern`,
  beside the valid minimum. It also gains three files both Haskell and Geng must
  refuse: `extern-no-implementation`, `extern-languages-out-of-order` and
  `extern-names-for-language`, all `HASKELL_ONLY` since the Python reader knows
  none of D77's table. The expectations were worked from the bytes first, and
  all matched on the first run. The table is now 2 valid and 39 malformed files.
- **`reject/extern-not-compiled-yet`** is re-recorded. Its refusal moved from
  canonicalization to the generator, and it now names both externs. The
  recording keeps the front end's "Success! Compiled 1 module." after the
  refusal, which is true: the compile succeeded and generation refused.

`--output=/dev/null` skips generation, so a program with externs "compiles"
that way. That is the generator's shape and not a rule, and it ends with step 4.

**The gates.** All eight pass, in 597 s, and no golden or report moved: no
corpus program declares an extern, so no dumped module's bytes changed, and
`wire.py`'s reports count the same 149 modules.

## H13 · Step 4 · The questions D192–D194 did not settle — **DECIDED, 2026-09-14 (D198–D203)**

Step 4 starts from the declared type in Core (`Extern._externBinder` carries
it) and writes, per extern, a wrapper the JavaScript is called through. Before
any of it is written, three measurements show that D192–D194 leave six things
open. Two of them amend a decided row of `ffi.md`.

### H13.1 · What was measured

**An ES module cannot enter the program the generator writes.** The output is
one classic script, `(function(scope){ 'use strict'; … }(this))`, and the
`app` sandwich runs it with `node`. Measured on node 22.22.3, the devbox node:

| an implementation file `export function now(succeed, fail) { … }`, reached by | result |
|---|---|
| its text placed inside the script | `SyntaxError` at `export` |
| `require("./ext.mjs")` from the script | loads, `now.length` is 2, since node 22 has `require(esm)` — but only as a file beside the program at run time, and never in a browser |
| its text inside a function of its own, which returns the names the rows give, the `export` keyword absent | loads, `now.length` is 2 |

F1's "an ES module exporting the named functions" therefore means one of three
things: the output becomes ES modules with the implementation files shipped
beside it, the compiler rewrites the file's `import`s and `export`s (a
JavaScript lexer, and regular-expression literals make that a parser), or the
file is not an ES module.

**Node's kernel, name by name** (read from all nine files and every call site;
there are 92 names, not §H1's 87 by regular expression):

| | names |
|---|---|
| subscription or effect-manager machinery, which waits for `Source` (D197) | 20 |
| in scope for step 5 | **72** |
| … crossing only scalars, `String`, `Bytes`, arrays and handles | 8 |
| … where JavaScript **builds** a record or custom type, in the result or the error | **60** |
| … where JavaScript **reads** a record or custom type it is given | 38, 33 of them only a `Path` or a small record of scalars |
| … taking a function argument | 2, both `Sqlite`'s and pure |
| … calling back into Gren for a `Task` or `Cmd` | **0**; every such callback is in the 20 |
| … returning a function | 0 |
| … taking `{}` as an argument | 0; nine are argument-less `Task` values |
| … whose error type `x` JavaScript never produces | 10 |

JavaScript also calls Gren module functions nobody passes it (`Dict.foldl`,
`Dict.fromStringPairs`, `Time.millisToPosix`, `Json.Decode.decodeValue`,
`Result.isOk`, `Task.perform`) in eight names. Under D192 each becomes Geng
code around the extern: a `Dict` is flattened to an array before the call, and a
record is built after it.

**Handles lie today.** `Sqlite.Database`, `FileHandle` and the rest are custom
types with one dummy constructor (`type Database = Database`) whose runtime value
is whatever JavaScript object the kernel returned. A `FileHandle` is a record,
`{ path, fd }`, whose `path` the error paths read.

**`Bytes` is a `DataView`**, not the `Uint8Array` D192 names, and the kernel
hands a `Buffer`'s memory to Gren as a `DataView` over it without copying
(`FileSystem.js` lines 109 and 525).

### H13.2 · The consequence for D192

Sixty of seventy-two names build a structured value, so D192's builder is the
common case, and a builder's result is at a type the implementation cannot name.
`Time.now`, written as an extern, is

```gren
@extern(js, "geng_time", "now")
nowWith : (Int64 -> posix) -> Task x posix
```

and `Time.now = nowWith millisToPosix`. The extern is only writable if **a type
variable crosses**, and a type variable is exactly where the wrapper has nothing
to normalize against. That was not visible from the survey's single example.

### H13.3 · The questions

1. **The implementation file's form.** *Leaning: a script, not an ES module.*
   `src/Ext/<module>.js` is ordinary JavaScript whose top-level declarations
   include the names the rows give. The compiler places its text, unaltered,
   inside a function of its own that returns those names, and checks each is a
   function of the declared arity when the program loads (F1's table). A host
   module is `require`d on node and a global in a browser, as the kernel does
   now. No text is rewritten, which is the difference from the splicer; the
   program stays one file. F1's convention table is amended. The alternative,
   ES-module output with the files beside it (Gleam's model), changes every
   program's shape, the `app` sandwich and an `Html` main, and is packaging's
   question if it is ever asked.
2. **How a handle is typed.** *Leaning: `core` gains one opaque type* (named
   here `Extern.Handle`) with no constructor Geng can use, crossing as any
   JavaScript value, unnormalized. A package gives it a nominal type by
   wrapping it, `type Database = Database Handle`, which on JS is one-field and
   so costs nothing. It replaces the dummy-constructor lie.
3. **Type variables.** *Leaning: a type variable crosses both ways, unchecked,*
   and that is stated as F3's second sharp edge: what JavaScript returns at a
   type variable is believed. §H13.2 is why it cannot be refused. A type
   variable in a `Task`'s error position that the implementation never produces
   is the ordinary case (10 names), and `fail` there is its own contract.
4. **Functions.** *Leaning: in argument position only*, their own parameters and
   results being crossing types or type variables, adapted to n-ary per D194. No
   function returns a `Task` into JavaScript and no extern returns a function,
   until `Source` (item 4) needs one. The census has no in-scope name that
   wants more. `Time.setInterval`, which takes a `Task` and runs it repeatedly,
   is a subscription and goes with item 4.
5. **`Bytes` across the boundary.** *Leaning: a view, not a copy, both ways*: out
   as a `Uint8Array` over the `DataView`'s memory, in as a `DataView` over the
   `Uint8Array`'s. The rule stated beside it is that an implementation mutates
   neither what it is handed nor what it has returned. This is the kernel's
   practice, and a copy would cost every file read its size again.
6. **`{}`.** *Leaning: refused as an argument, ignored as a result.* A `Task` is
   already lazy and an argument-less pure extern is a constant, so a `{}`
   parameter only adds an argument the implementation must skip; a `{}` result
   means `succeed()` with nothing, or with anything. F1's example is rewritten
   (it also returned `Posix`, which D192 already ruled out).

**Decided here, since each follows from a rule already taken:** a boundary
crash is a thrown `Error` naming the extern and the violated rule, as
`Debug.todo` throws; an extern's `js` module and name must be JavaScript
identifiers, checked when it is canonicalized; the project's own `src/Ext`
files are read with its sources, and a package's are carried in its dependency
artifact beside the kernel chunks, which moves `cache.py`'s bytes once. *The
last two were amended as built (§H15): the module is a module name's part, not
any identifier, and no artifact carries a file, since every source a build is
handed already reaches the generator.*

**Found by the census, not verified:** six apparent defects in `node`'s kernel
(`Sqlite`'s `enableForeignKeySConstraints` misspelling, which ignores the
option; `FileHandle.metadata`'s annotation against its value; `HttpClient`
header values that are strings where the type says arrays; `mkdtemp`'s error
path throwing; `Terminal.init` putting `undefined` into `Bool` and `Int`; and
`ChildProcess.run`'s `exitCode` taking `null` or a string). Step 5 rewrites each
of those files, so each is checked, and taken to the tracker if it is real,
when its file is ported.

## H14 · The decisions, taken 2026-09-14

§H13.3's six leanings were accepted as written by Gilbert.

- **D198** — §H13.3 item 1. A `js` implementation file, `src/Ext/<module>.js`, is
  a **plain script**, not an ES module. The compiler places its text unaltered
  inside a function of its own that returns the declarations the rows name, and
  checks at load that each is a function of the declared arity. The program
  stays one file. F1's convention table is amended.
- **D199** — item 2. `core` gains one opaque handle type, crossing as any
  JavaScript value, unnormalized. A package names a handle by wrapping it.
- **D200** — item 3. A type variable crosses both ways unchecked; what the
  implementation returns there is believed. F3 states it as a second sharp edge.
  *Narrowed on the BEAM 2026-09-22 by D419–D422 (`m2-interop.md` §EI23):
  there, a variable an `erlang` row's own arguments supply is still believed,
  a `Task`'s free failure or value crashes at the boundary if the
  implementation calls it, and anything else is refused — the row answers a
  `Handle` and the Geng function around it carries `Inbound`, whose check is
  made at the type its caller asked for. On JavaScript D200 is unchanged.*
- **D201** — item 4. Functions cross in argument position only, their own
  parameters and results being crossing types or type variables. No `Task`
  callback and no function result until `Source` needs one.
- **D202** — item 5. `Bytes` crosses as a view, not a copy: out as a
  `Uint8Array`, in as a `DataView`, over the same memory. An implementation
  mutates neither.
- **D203** — item 6. `{}` is refused as an extern's argument and ignored as its
  result.

## H15 · Step 4 · The JS backend emits externs — **DONE, 2026-09-14**

A program that declares a `js` extern now builds and runs, in a development
build and under `--optimize`, on all four fork targets. §H12's refusal is gone.

**The pipeline, by layer:**

| where | what |
|---|---|
| `core`'s `Extern` | `type Handle = Handle Never`, D199's handle: no constructor a user can reach, and one field, so it is the value itself on JavaScript |
| `Core.Extern` (new) | `classify`, the one reading of a declared type as the boundary sees it: a `Signature` of arguments (a value, or a function with its own parameter and result values) and an outcome (pure, or a `Task`'s error and success). Values are the ten scalars, `Array`, `Handle`, a type variable, `{}` and `Never`, and each rule of D192 and D199–D203 is one `Problem` |
| `Canonicalize.Module` | `checkJsExtern`, after §H11's checks: the module is a module name's part, the function is a JavaScript identifier, and the type classifies |
| `Reporting.Error.Canonicalize` | three reports: `EXTERN MODULE NAME`, `EXTERN FUNCTION NAME`, `EXTERN TYPE DOES NOT CROSS` (one report, a sentence per `Problem`) |
| `compiler-node`'s `Compiler.Outline` | `findSourceFiles` reads `Ext/*.js` under a source directory, as it reads `Gren/Kernel/*.js`, under the module name `Ext.<Module>` |
| `Core.Program` | `LExtern`: an extern defines a name as a binding, a port or a kernel module does, so it is ordered with them, and `_progExterns` lists the reachable ones. `GENG_DUMP_LINK` prints an `externs` block only when there is one, so no summary moved |
| `Generate` | `checkForExterns` is deleted. `externFiles` finds each reachable extern's file among the sources `Make` and `Repl` were handed, the project's and every dependency's, and refuses an extern with no `js` row or no file (`EXTERN HAS NO IMPLEMENTATION`). A `Task` extern has an edge to the kernel `Scheduler` |
| `Generate.CoreJS.Extern` (new) | the helpers, the files and the wrappers, below |

**No artifact changed.** §H13 expected a dependency's `src/Ext` files to be
carried in its artifact beside the kernel chunks. They do not need to be. The
front end already hands the backend every source of every package, and the
generator reads the file from there. The file is in the package's fingerprint
(D101) because it is one of those sources, so a changed implementation file is
a changed package without a second mechanism.

**What is emitted.** Once per program that has an extern, the boundary helpers:
one inbound check per scalar row F3 keeps, `_Extern_Array`, the `Bytes` views,
and `_Extern_arity`. Once per implementation file, its text inside a function:

```js
var $author$project$Ext$TaskShapes$$ = (function () {
/* src/Ext/TaskShapes.js, unaltered */
;return {block: typeof block === 'undefined' ? undefined : block, …};
}());
```

It returns only the names the program's reachable externs use. Then, in link
order, a wrapper per extern. `block : String -> Task String Int`:

```js
_Extern_arity('Case.block', 'src/Ext/TaskShapes.js', 'block', 3, $author$project$Ext$TaskShapes$$.block);
var $author$project$Case$block = function (p0) {
return _Scheduler_binding(function (callback) {
  var settled = false;
  var cancel = $author$project$Ext$TaskShapes$$.block(p0,
    function (v) { if (settled) _Extern_twice('Case.block'); settled = true; callback(_Scheduler_succeed(_Extern_Int('Case.block', v))); },
    function (v) { if (settled) _Extern_twice('Case.block'); settled = true; callback(_Scheduler_fail(_Extern_String('Case.block', v))); });
  return typeof cancel === 'function' ? cancel : null;
});
};
```

An extern of two to nine arguments also gets the uncurried `name$` and an `F`n
wrapper, and it joins `_arities`, so a saturated call goes straight to it as a
top-level function's does. An argument-less extern is a value: a `Task` built
once, or a pure answer computed when it is emitted. A function argument is
adapted to n-ary (D194): its parameters are checked inbound, since JavaScript
made them, and its result is converted outbound. `Bytes` out is
`_Extern_bytesOut`, and an `Array` holding `Bytes` is mapped. Everything else
goes out as it is.

**A boundary crash** is a thrown `Error` whose message is pinned by
`accept/ffi-normalization`:

```
extern Case.int: the implementation gave "7" where the type says Int
```

The value is `JSON.stringify`'s, a `BigInt` with its `n`, or `String`'s when
neither applies. A second completion is `the implementation completed more than
once`. A failure at a `Never` error is a crash too.

**What holds it**, recorded for the fork's four targets with a new `extern`
feature, and skipped on stock:

| case | holds |
|---|---|
| `accept/ffi-roundtrip` | every crossing type out and back at its edges, `Bytes` as a `Uint8Array` seen from JavaScript, a handle, a type variable at a record, a function passed in |
| `accept/ffi-constructed` | a custom type holding a record, built by functions passed in, and `Time.now` as `nowWith millisToPosix` |
| `accept/ffi-normalization` | F3's rows: masking at `Int`, `UInt32`, `Int64`, `UInt64` and `Float32`, a `Buffer` as `Bytes`, and nine crashes. It is F8's `ffi-int64-boundary` as well, since D74's three cases are its `Int64` rows |
| `accept/ffi-task-shapes` | a synchronous success, an argument-less `Task` run twice, a failure on a later turn, a loser under `Task.race` stopped through its cancel function, a `{}` result, a `Promise` adapted |
| `accept/ffi-arity-mismatch` | the load-time check, as a crash |
| `reject/extern-no-implementation` | was `extern-not-compiled-yet`: a `js` row with no file, and an extern with no `js` row |
| `reject/extern-type-does-not-cross` | F1's first example, `now : Task x Time.Posix` |
| `reject/extern-unit-argument` | D203 |
| `reject/extern-function-returns-task` | D201 |
| `reject/extern-js-module-name` | `"geng_time"` in a `js` row, and not in the `erlang` one beside it |

`accept/ffi-normalization` shows several crashes in one program by catching
them. `catching`, a second extern, calls back into Geng, which reaches the
extern that crashes, and it returns the message it caught. `accept/ffi-arity-mismatch`
cannot do that, because the check runs before anything is called. So
`harness/run.py` gains an accept case whose specified outcome is a crash:
`case.json`'s `stderr-first-line`, with `exit` beside it. The first line is
`Error: extern Case.add: src/Ext/Arity.js declares add with 1 parameter, and the type needs 2`,
and the exit code is 0, since the node sandwich prints a load-time error and
returns. `reject/extern-names`'s recording moved by one example, which now reads
`"GengTime"`.

**All ten were run under `--optimize` by hand** on the four fork targets as well
(`run.py --optimize -f ffi-`), since no gate compiles with it, and
`ffi-constructed` is the one that would fail there if anything had named a field.

**What this found:**

- **A wrong parameter order is invisible to the arity check.** The first draft of
  `ffi-constructed`'s JavaScript took the name first where the declaration passes
  it last. Both have three parameters, so the check passed, and the program
  threw a `TypeError` inside the implementation. Its output was empty and it
  exited 0, because the sandwich catches and prints. That is the memory note's
  "an empty-output FAIL with exit 0 is a crash", met again, and it is what F1's
  check can and cannot say for JavaScript.
- **The `Ext` module prefix is effectively reserved, and nothing says so.** A
  package with both `src/Ext/Time.gren` and `src/Ext/Time.js` gives the front end
  two sources named `Ext.Time`, and one silently replaces the other. Kernel code
  has had the same shape since before the fork. Registered in `open-items.md`.
- **The type in a refusal is Core's rendering**, `Platform.Task Basics.Never {  }`,
  because the classifier reads Core types so that the check and the wrapper cannot
  disagree. It is legible and not pretty.
- **Two paths are built and not exercised by any case:** an extern used from the
  REPL, and an `Html` main, whose program runs in a browser with no `require`.

**The gates.** All eight pass, in 594 s. `run.py` has 575 case-runs, 45 more
than §H11: nine new cases on each of its five targets. 487 pass, 19 diverge as
recorded, and 69 skip, stock's ten among them. `core-golden.py` pins the five
new cases' Core and links, and `deps.sha256` gains `core`'s `Extern` with no
other module's hash moving. `wire.py`'s reports now count 155 modules, those
five and `Extern` added to 149, and they now have `Extern` and `ExternImpl`
messages to count. `cache.py` builds 80 cases twice to the same bytes. The
fork's `cabal test` has 373 examples and no failures.

Two harness changes came with it. The first is `stderr-first-line` in an accept
case's `case.json`, above. The second is in `run_reject`: a refusal at generation
follows a compile that succeeded, and the compiler reports "Success! Compiled 1
module." or just "Success!" depending on whether the workspace had `Main`
cached. The first gate run failed on exactly that, since an earlier run had
compiled the case in the same workspace, so the count is dropped from both
sides. `extern-not-compiled-yet` had the same exposure at §H12 and was never
caught by it.

## H16 · Step 5 · `node`'s effects as `@extern` — **DONE, 2026-09-15 (D204)**

Step 5 moves `node`'s 72 in-scope kernel names (§H13.1) to `@extern`, file by
file. Each file's Gren module keeps its public API, a `src/Ext/<File>.js`
implements the externs, and the kernel file loses what moved. The front end is
a `node` program itself, so every gate compiles through it. Where the corpus can
reach a module, a `node-*` case with no `requires` runs on stock as well, and
stock's `node` 6.1.3, whose kernel is unchanged, is the oracle the port is held
to.

### H16.1 · `FilePath`, `Terminal`, `Node`, `HttpServer`

| module | externs | what crosses | kept in the kernel |
|---|---|---|---|
| `FileSystem.Path` | `fromPosix`, `fromWin32` (pure) | a string in, the four parts out to a Geng builder | `fromString` and `toString`, which `FileSystem.js` and a watcher still call |
| | `toPosix`, `toWin32` (pure) | the record's four fields, flattened | |
| `Terminal` | `init`, `setStdInRawMode`, `setProcessTitle` | a builder for the configuration | `attachListener`, a subscription |
| `Node` | `init` | a seven-parameter builder: the application path, platform and architecture as strings, the arguments, and the three streams at type variables | `log`, and the three listeners |
| | `getPlatform`, `getCpuArchitecture` | a string | |
| | `getEnvironmentVariables` | keys and values as two arrays, paired into a `Dict` in Geng | |
| | `setExitCode`; `exitWithCode` at `Task x a`, performed with `never` | an `Int` | |
| `HttpServer` | `createServer` | host and port in, a `Handle` or a builder's `ServerError` out | listening and responding, the effect manager's |

**What changed besides the move:**

- **`Server` is `Server Handle`** (D199), where it was `type Server = Server`,
  a constructor that was never the value.
- **A one-field constructor is its field only under `--optimize`.** §H13.3 said
  a package's `type Database = Database Handle` "on JS is one-field and so costs
  nothing", and that was wrong for a development build, where it is a tagged
  record (`Generate.CoreJS.Expression`, `Unbox` in `Mode.Prod` only). It was
  found by running a server: the kernel's `addListener`, handed the `Server`,
  called `.on` on the box. `HttpServer.gren` now takes the handle out
  (`serverHandle`) before the kernel sees it. For a pure Geng value the box is
  only a cost. It matters wherever kernel code, or a later extern, is handed a
  wrapper and expects the handle.
- **`Terminal.init` gives what its types say.** The kernel's `isTTY` was
  `process.stdout.isTTY && process.stdin.isTTY`, which is `undefined` rather
  than `False` when stdout is not a terminal, and `columns` and `rows` were
  `undefined` there too. That was invisible, since only `isTTY`'s truthiness was
  read. The wrapper checks types now, so the implementation says `Boolean(…)`
  and `?? 0`. This is the census's fifth defect, confirmed and not reportable:
  no program could observe it.
- **`Node.init`'s application path** was parsed by the kernel with node's own
  `path`, which is `win32`'s on Windows and `posix`'s elsewhere. It is now a
  string, read by `fromWin32String` or `fromPosixString` on the same condition.

**What holds it:**

- `accept/node-filepath`: twelve rows through the four conversions and their
  edges. It passes on all five targets.
- `accept/node-process`: platform, architecture, environment and exit code. It
  passes on all five targets. `Node.init` itself runs in every program the
  corpus has, since the runner starts from the environment.
- `Terminal.initialize` is called by the front end's `Main` on every build.
- `HttpServer.createServer` cannot be held by a case: a listening server keeps
  node running, and `node` has no way to close one. It was run by hand instead,
  in a development build and under `--optimize`. One program answered a request
  (`hello GET http://127.0.0.1:38471/path?q=1`), and a second on the same port
  failed with `EADDRINUSE` through the Geng builder.
- The front end was rebuilt on this `node`, and its bootstrap check passed: the
  new bundle builds itself to the same bytes.
- **Every program's link moved, as it should.** `core-golden.py`'s link
  summaries changed for all 77 accept cases that had one, and no case module's
  Core moved. The kernel `FilePath` and `Node` modules leave a program that
  starts from the environment: `append-class` went from 13 kernel modules to 11
  and from 119 bindings to 112, and gained `externs 3` (`fromPosixWith`,
  `fromWin32With`, `Node.initWith`). `deps.sha256` moved for exactly the four
  ported modules, `FileSystem.Path`, `HttpServer`, `Node` and `Terminal`.
- **`harness/run.py` gains an `init` shape**, for `ChildProcess` and the rest of
  `node` behind a `Permission`. A `Permission` comes only from an `Init.Task`, and
  `Init` cannot lift a plain value into one, so such a case is handed
  `Node.endSimpleProgram` beside the writer and ends the program itself.
  Nothing uses the shape yet.

The gates pass on this checkpoint: `run.py` 585 case-runs (497 pass, 19 diverge,
69 skip), `core-golden.py` 83 items, `cache.py` 82, and `wire.py`'s reports over
the two new cases' modules too.

### H16.2 · `ChildProcess` and `WebSocketServer`

| module | externs | what crosses | kept in the kernel |
|---|---|---|---|
| `ChildProcess` | `run` | fourteen arguments: three builders, then the program, its arguments and every option flattened, with the environment's keys and values as two arrays | `spawn`, which its effect manager calls |
| `WebSocketServer` | `createServer` | as `HttpServer`'s: a `Handle` or a builder's `ServerError`; `Server` is `Server Handle` | the connection and close listeners |
| | `getConnectionId` (pure) | a connection at a type variable, an `Int` out | |
| `WebSocketServer.Connection` | `getReadable` (pure), `send`, `sendBytes`, `close` | a connection at a type variable, and an error builder | |

`ChildProcess.run` is the first extern with more than nine arguments, so its
wrapper is the curried form §H15 emits past `F9`, and `node-childprocess`
exercises that path.

**A connection is still the kernel's.** The kernel's connection listener builds
the object Gren receives as a `Connection`, and that listener is a subscription,
so the object cannot become an `Extern.Handle` in this step: a `Handle` wrapped
in a constructor is a tagged record in a development build, and the kernel would
have to build the box. It crosses at a type variable instead (D200), and
`Connection` keeps its dummy constructor until the listener becomes a `Source`.
The kernel stored the connection's id, client and stream under `__$` fields,
which `--optimize` renames and an implementation file cannot know. It now
stores them under the plain keys `id`, `client` and `readable`, which only the
kernel and `src/Ext/WebSocketServer.js` read.

**`ChildProcess.run`'s `exitCode` is -1 when there is none.** This is the
census's sixth defect, confirmed on stock. After `runDuration` stops a program,
or a signal kills it, node's `err.code` is `null`. After the program writes past
`maximumBytesWrittenToStreams`, it is the string
`ERR_CHILD_PROCESS_STDIO_MAXBUFFER`. The kernel put either into
`exitCode : Int`, and on stock `exitCode + 1` is `1` in the first case and
`"ERR_CHILD_PROCESS_STDIO_MAXBUFFER1"` in the second. The extern's wrapper would
crash on either, so the implementation gives -1, which `spawn` already reports
for a process with no exit code. It is not reported upstream (checked against
`gren-lang/node`'s issues), so `docs/upstream/node-childprocess-exitcode-not-an-int.md`
waits for review, with a reproduction in `gren-bug-reports`
(`2026-09-14-childprocess-exitcode`).

**What holds it:**

- `accept/node-childprocess`, a new `init`-shaped case: a success, an exit
  code, a missing program, a shell, a working directory, merged and replaced
  environments, and both limits. The fork's four targets pass. Stock matches
  every row but the two limits, and its answer there is recorded in
  `divergence.txt`.
- `WebSocketServer` needs the `ws` package, which neither the harness nor the
  front end has, and a server keeps node alive, so it was run by hand with `ws`
  installed in a scratch workspace and node 22's built-in `WebSocket` as the
  client. The run covered creating a server, a connection and its id, sending,
  reading the client's message from the connection's stream, closing with a
  code, a send after the close failing through the Geng builder, the close
  event, and a second server failing with `EADDRINUSE`. The output was the same
  in a development build and under `--optimize`.

The gates pass on this checkpoint: `run.py` 590 case-runs (501 pass, 20
diverge, 69 skip), `core-golden.py` 84 items, and `cache.py` 83, with
`deps.sha256` moving for exactly `ChildProcess`, `WebSocketServer` and
`WebSocketServer.Connection`.

### H16.3 · `Sqlite` is not ported (D204)

`Sqlite` is the one `node` module whose values are JSON. Its parameters are
`Json.Encode.Value`s and each row is read with `Json.Decode.decodeValue`. A
`Json.Encode.Value` is wrapped by `core`'s kernel in a development build and bare
under `--optimize`, as a one-field constructor is, so an implementation file
could neither build one nor read one. Three answers were put to Gilbert: JSON as
text across the boundary, two unchecked host-value functions in `core`'s
`Json`, or waiting for the Json primitive group.

He asked first whether Gren's `Sqlite` was still in development. Checked
2026-09-14, it is:

- **No release has it.** `gren-lang/node` 6.1.3 (2026-04-29), the latest
  release, exposes no `Sqlite` module, and no release tag contains the module's
  first commit (`edd1900`, 2026-04-12, "Initial implementation of new Sqlite
  module"). The fork has it only because its `node` follows upstream `main`.
- **Its API is still changing on `main`.** Upstream is 13 commits past the fork's
  base, and 10 of them touch `Sqlite`: row encoders and decoders moved to modules
  of their own, new encoder and decoder APIs, and custom SQL and aggregate
  functions (`gren-lang/node` PR #62).
- **Three issues are open** (#48, bytes; #50, `setAuthorizer`; #51, nested
  transactions), and the module still says
  `-- TODO: Implement function, aggregate, backup, db encoder, db decoder`.

- **D204** — `Sqlite` is not ported to `@extern` in this step. It keeps its
  kernel code unchanged, and the fork does not track upstream's changes to it.
  The JSON question is not answered here. No other `node` module passes a JSON
  value across, since `HttpClient` can decode a response from its text.
  Deleting the splicer at the end of item 4 needs `Sqlite` either ported
  against a released API or removed from the fork's `node`, and that choice is
  registered in `open-items.md` rather than made now. *Made by D284
  (`m1b-source.md` §SO22.9): removed at §SO24, with `FilePath.js`, which only
  `Sqlite.js` used, and porting it waits for an upstream release.*

The census's first defect is still on upstream `main`: the kernel reads the
option `enableForeignKeyConstraints` from the misspelled field
`enableForeignKeySConstraints`, so setting it does nothing. It is in unreleased code, so no report is written.

### H16.4 · `FileSystem` and `FileSystem.FileHandle`

The largest file, and the most uniform: every one of its 40 in-scope names is
one node call, failing with a `FileSystem.Error` about a path.

| what | how it crosses |
|---|---|
| a `Path` argument | the string node's own `path` formats: `Internal.Host.pathToString`, which is `toWin32String` on Windows and `toPosixString` elsewhere, with `isWindows` a pure extern |
| a `Path` result (`realPath`, `readLink`, `makeTempDirectory`, the four system directories) | a string, parsed by `pathFromString` |
| an operation that answered its input path, or handle, unchanged (16 and 6 names) | `{}`, and Geng answers the path or handle it already had |
| a failure | node's `code` and `message`, handed to `errorAt path`, which Geng passes in closed over the path the operation is about |
| `Metadata` | eleven values to `metadataFromHost`: the entity type as an index, then the numbers, then the four times as whole milliseconds |
| `listDirectory` | names and entity indices as two arrays |
| a file handle | `type FileHandle r w = FileHandle { path : Path, fd : Int }`, a Geng record, so only the descriptor crosses; `makeReadOnly` and `makeWriteOnly` rebuild it at the narrower type |
| read and write streams | the web streams core's `Stream` kernel reads, at type variables, as `Node.init`'s are |

`FileSystem` exposes two more functions, `errorAt` and `metadataFromHost`,
because `FileHandle` fails and answers with them. That is what it already did
for `accessPermissionsToInt`. `Internal.Host` is a new unexposed module. The
kernel keeps `watch`, a subscription, and `FilePath.js` keeps `fromString` and
`toString` for it.

**Two annotations and one path changed with the port:**

- **`FileHandle.metadata` answers `Metadata`.** Its annotation was
  `ReadableFileHandle a -> Task Error (ReadableFileHandle Metadata)`, and its
  kernel code answered the `Metadata` record. The Geng side builds the value now,
  so the annotation has to say what it is. Stock can compile only the uses of
  that answer that crash: reading a field does not type-check, and passing it to
  `FileHandle.read` does and dies with `The "fd" argument must be of type
  number`. This is the census's second defect, confirmed and reported for review
  (`docs/upstream/node-filehandle-metadata-annotation.md`).
- **`makeTempDirectory` fails instead of crashing.** On failure the kernel named
  the error by parsing the callback's directory, which node leaves undefined,
  and threw `The "path" argument must be of type string` inside the callback. The
  error is now about the template the directory was to be made from. This is the
  census's fourth defect, confirmed and reported for review
  (`docs/upstream/node-maketempdirectory-failure-throws.md`).

**What holds it:**

- `accept/node-filesystem`, `init`-shaped, runs inside a fresh temporary
  directory: write, read, append, metadata, access, directories, listing, move,
  copy, soft links, unlink, truncation, a handle's offset write and read, its
  truncation and close, a read stream, recursive removal, `devNull`, and a
  failing `makeTempDirectory`. The fork's four targets pass. Stock diverges in
  two places, both recorded. Its handle row writes at offset 0, which is
  `gren-lang/node#63`, and its program dies at the last row.
- `accept/node-filehandle-metadata` holds the corrected annotation, behind a
  new `filehandle-metadata` feature, since stock cannot compile it.
- The front end reads and writes every project through `FileSystem`, and was
  rebuilt on this `node` and rebuilt itself byte for byte.

The gates pass on this checkpoint: `run.py` 600 case-runs (509 pass, 21
diverge, 70 skip), `cache.py` 85, and `core-golden.py` 86 once the two new cases
were pinned, with `deps.sha256` moving for `FileSystem` and `FileHandle` and
gaining `Internal.Host`.

### H16.5 · `HttpClient`

`HttpClient.send` is one implementation, `request`, behind four declarations,
one per shape of response body: none, text, bytes and a stream. A request
crosses flattened: the method, URL, header names and values, the body as its
kind plus a string, bytes and a stream, and the timeout. A response crosses as
its status, status text, header names and header values, with its body. A
failure crosses as a kind and a detail, except a bad status, which carries a
whole response with its body as bytes. The streaming API (`stream`,
`sendChunk`, `startReceive`, `abort`) is its effect manager's and stays kernel
code.

**One step is taken on trust, and it is named.** `Expect a` fixes the response
body's type only by which constructor it is: `ExpectString` means `a` is
`String`. A `when` on it cannot tell the type checker so, so no typed Geng code
can hand a `Response String` on as a `Response a`, and the kernel never had to,
since it answered whatever it built. The port builds each response at the type
its extern knows, then passes it through
`@externPure(js, "HttpClient", "believe") believe : x -> y`, the identity. That
is D200's rule used deliberately, in one place that can be found by name.
`ExpectJson` does not need it: the text crosses as a `String` and Geng decodes
it with the decoder, so its `a` is a real `a`.

**What changed besides the move:**

- **Response headers are arrays.** `Response`'s headers are a
  `Dict String (Array String)`, and stock's kernel put `fetch`'s string for each
  value there. On stock, `Array.length` of a `text/plain` content type is 10,
  `Array.first` is `"t"`, and `String.join` throws. That throw happens inside
  `fetch`'s promise chain, which catches it after the task has succeeded, so the
  program silently stops. The implementation collects each name's values into an
  array, so `set-cookie`, which `fetch` gives once per cookie, keeps every
  cookie. This is the census's third defect, confirmed, and reported for review
  (`docs/upstream/node-httpclient-header-values-are-strings.md`).
- **JSON is parsed as text, and fails as it did.** `res.json()` became
  `res.text()` then `JSON.parse`, so a body that is not JSON still fails as
  `UnknownError` with the same message. A body of the wrong shape still fails as
  `UnexpectedResponseBody`.
- **A body-less response's builder takes four arguments.** D203 refuses a `{}`
  parameter even on a function passed to an extern, so `noBody` ignores the
  `{}` the implementation passes as a fifth.

**What holds it:**

- `accept/node-httpclient`, `init`-shaped, sends every request to a `data:` URL,
  which node's `fetch` answers without a network or a server, and so reaches
  every `Expect`, a refused URL and a refused header name. The fork's four
  targets pass. Stock matches every row but the last, a header read, where it
  stops silently (recorded in `divergence.txt`).
- Request bodies, repeated request and response headers, a bad status, a
  timeout and a refused connection cannot come from a `data:` URL, so they were
  run by hand against a small node echo server, in a development build and under
  `--optimize`, with the same output in both: a string body with a repeated
  `x-two` header, a bytes body, a stream body read from a file, two `set-cookie`
  values, `bad status 404 not here`, `Timeout`, and `fetch failed`.

The gates pass on this checkpoint: `run.py` 605 case-runs (513 pass, 22
diverge, 70 skip), `cache.py` 86, and `core-golden.py` 87 once the new case was
pinned, with `deps.sha256` moving for `HttpClient` alone. The front end was
rebuilt on this `node` and passed its bootstrap check.

### H16.6 · Where `node` is left

| | before step 5 (§H1) | after |
|---|---|---|
| kernel files | 9 | 9 |
| kernel lines | 2,165 | 964 |
| kernel names Gren calls | 92 by the census (§H13.1) | 29 |
| implementation files, `src/Ext` | 0 | 8, 1,035 lines |

The 29 names left are what D197 and D204 left:

- **The 20 subscription and effect-manager names the census set aside:**
  `ChildProcess.spawn`, `FileSystem.watch`, `HttpClient`'s four streaming
  names, `HttpServer`'s seven listener and response names, `Node`'s three
  listeners, `Terminal.attachListener`, and `WebSocketServer`'s three handler
  names. They wait for `Source` (item 4).
- **`Sqlite`'s 8** (D204).
- **`FilePath.toString`**, which `FileSystem`'s watcher still passes a path
  through. It goes with the watcher.

The kernel still holds helper code those names use, `FilePath.js`'s
parser among it, and `Node.log`, which a `main : String` is handed. §H8 step 6
is next: `core`'s effects, `Time`, and `Crypto` and `Stream` if D34's move
happens here.

All six of the census's apparent defects (§H13) turned out to be real. Each was
checked when its file was ported:

| # | defect | outcome |
|---|---|---|
| 1 | `Sqlite` reads `enableForeignKeySConstraints` | real, in unreleased code; not ported, not reported (§H16.3) |
| 2 | `FileHandle.metadata`'s annotation | real; fixed, `docs/upstream/node-filehandle-metadata-annotation.md` |
| 3 | response header values are strings | real; fixed, `docs/upstream/node-httpclient-header-values-are-strings.md` |
| 4 | `makeTempDirectory` throws on failure | real; fixed, `docs/upstream/node-maketempdirectory-failure-throws.md` |
| 5 | `Terminal.init`'s `undefined` | real and unobservable; fixed, not reported (§H16.1) |
| 6 | `ChildProcess.run`'s `exitCode` | real; fixed, `docs/upstream/node-childprocess-exitcode-not-an-int.md` |

The four reports wait for Gilbert's review.

### H16.7 · A response header sent more than once — **D524, 2026-09-29**

`HttpServer.Response.setHeader` kept one string per header name, so a server
could not set two cookies: `set-cookie` lines cannot be joined into one, since a
cookie's `expires` has a comma in it (RFC 6265 §3). Upstream's `58e0688`, the
commit that finished node#71 on the client, adds `appendHeader` for it
(`docs/upstream/README.md`).

**D524.** The fork carries `appendHeader`, and both it and `setHeader` store the
header name lowercased. A response's headers are a `Dict String (Array
String)`; `setHeader` replaces a name's values with its one, and `appendHeader`
adds a value after them. `respond` in `src/Ext/HttpServer.js` hands each array
to node's `setHeader`, which writes a line per value, so the JavaScript did not
change. The lowercasing is where the fork departs from upstream. Node's
`setHeader` matches names without case, so a Dict keyed on the name as it was
spelled holds `"Set-Cookie"` and `"set-cookie"` apart, and the second
`setHeader` call replaces the first: measured on a server built by stock `gren`
against `58e0688`, appending `a=1` as `"Set-Cookie"` and `b=2` as
`"set-cookie"` sends only `b=2`. The names are lowercase on the wire, which
HTTP/2 requires anyway, and no client may depend on the case of a name.

**What holds it:** `node-http-client`'s suite, which `suites.py` now holds to
19 checks, not 17. Its server gains upstream's `/multi-headers` route, with the
first cookie appended as `"Set-Cookie"`, and `/replaced-headers`, which appends
two values under two spellings and then sets a third under another. The client
reads back both cookies apart, `dups` as the one value `"dup1, dup2"` `fetch`
joins it to, and `three` alone. With the lowercasing taken out, the two new
checks fail (16 pass, 3 fail, the third being the client's exit).

Gates: all ten pass. `suites`, `run` (2,453 case-runs, 2,148 pass, 41
diverge, 264 skip), `native`, `wire`, `cache`, `proto` and `resolve` passed
in the first run (4,424 s). `core-golden`, `fmt` and `beam` failed there on the
goldens this change moves, and passed (1,766 s) once they were recorded:
`deps.sha256` and its `passed` and `mono` copies for `HttpServer.Response` and
`Internal.Response`, and `node-http-server`'s link, which reaches 67 bindings
as emitted, not 54, and 26 fields, not 23. `beam` compares the Geng linker with
that link golden, so it failed with it. `wire`'s reports move by the two
modules.

## H17 · Step 6 · `core`'s effects as `@extern` — **DONE, 2026-09-15 (D205)**

Step 6 moves the kernel code behind `core`'s effects to `@extern`: `Time`,
`Process.sleep`, `Stream` and `Crypto`, 50 externs in all. As in §H16, each
module keeps its public API, a `src/Ext/<Module>.js` implements the externs,
and stock's `core` 7.4.2, whose kernel code is unchanged, is the oracle.

**The files stay in `core`.** §H8 made `Crypto` and `Stream` conditional on
D34's move happening here. It does not: `open-items.md` puts "`Crypto`, `Stream`
and `Process` leave `core`" in item 4, and a package to move them to needs an
identity, which D174 step 2 gives. An implementation file is the same file in
whichever package holds it, so the move is a file move when it comes.

| module | externs | what crosses | kept in the kernel |
|---|---|---|---|
| `Time` | `now`, `here`, `getZoneName` | a builder each: `millisToPosix`, `customZone` with no eras, and `Name` and `Offset` | `setInterval`, which runs a task on a timer and is a subscription |
| `Process` | `sleep` | a `Float` in, and the timer's cancel function back (D193) | `spawn` and `kill`, which are the scheduler's |
| `Stream` | all 16 kernel names | a stream at a type variable (D200); each error as the constructor it will be, handed in; `Bytes` inside a stream converted by the implementation, as the kernel did | nothing: `Stream.js` is deleted |
| `Crypto` | 30 declarations for the kernel's 35 names | a `CryptoKey` at a type variable, described as scalars to a Geng builder; errors handed in; optional arguments as a flag or a zero; a JSON Web Key as its text (D205) | nothing: `Crypto.js` is deleted |

`Process.js` is deleted too. `Platform.js` called `__Process_sleep(0)` for a
port's effect manager, and now builds that binding itself.

`core`'s kernel goes from 15 files and 4,174 lines to 12 and 2,941, and the
kernel names its Gren source calls from 214 to 158. The implementation files
are 644 lines.

### H17.1 · `Stream`

A `Readable`, `Writable` or `Transformation` is a web stream, and node's
kernel, node's implementation files and `core` all make and hand them over. It
cannot become an `Extern.Handle` in a wrapper for the reason `Connection` could
not in §H16.2: the wrapper is a tagged record in a development build, and every
producer would have to build the box. So a stream crosses at a type variable,
and the three types keep their dummy constructors.

`customTransformation` is the one extern that calls back into Geng for every
chunk. Its step function answers `CustomTransformationAction`, which the kernel
read through the splicer's `__$ctor`, `__$state`, `__$send` and
`__$cancelReason`. The implementation is handed the step and four field
readers, `.ctor`, `.state`, `.send` and `.cancelReason`, and calls them. That
is D201's function argument in the shape D192 asks for, and it makes this
extern ten arguments long, so its wrapper is the curried form.

### H17.2 · `Crypto`

`Crypto.js` built a `Key` record itself, naming its fields and the
constructors of `AesLength`, `EcNamedCurve`, `DigestAlgorithm` and
`Extractable`. The port reads a `CryptoKey` in one place, the implementation's
`describe`, which hands the key and five scalars (modulus length, hash name,
named curve, length, extractability) to a Geng function per kind of key:
`rsaKeyFromHost`, `aesKeyFromHost`, `ecKeyFromHost`, `hmacKeyFromHost` and
`plainKeyFromHost`. Generating and importing then need only four externs,
`generateKey`, `generateKeyPair`, `importKey` and `importJwk`, plus
`generateEd25519KeyPair`, which fails where the rest throw. Encryption,
signing, verification, derivation and digests keep one extern each, as the
kernel had one function each.

**Sentinels became types.** The kernel was handed `""` for a missing RSA-OAEP
label, AES-GCM additional data, AES-GCM tag length and HMAC length, and tested
`label == ""` against a `DataView`. The Geng side now hands a flag and
`Bytes.empty` for the two `Bytes`, and `0` for the two lengths, which no valid
tag or HMAC length is. The kernel's `tagLength != ""` already treated `0` as
missing, since `0 == ""` in JavaScript.

**Failures keep their shape.** The kernel threw a string from inside a
promise's `catch` in fifteen places where it thought failure impossible: four
key generations, RSA-OAEP encryption, four signatures, five verifications and
digests. The implementation throws the same strings from the same places.
A verification that does not match fails with `{}`, which D203 allows as an
error.

**D205 — a JSON Web Key crosses an extern as its text.** Import encodes the
`Json.Encode.Value` with `Json.Encode.encode 0` and the implementation
`JSON.parse`s it. Export `JSON.stringify`s the key and Geng decodes it with
`Json.Decode.value`. §H16.3 put the JSON question to Gilbert for `Sqlite` and
it was deferred with `Sqlite`. `Crypto` could not defer it, and JWK is defined
as JSON text (RFC 7517), holds only strings, booleans and arrays of strings,
and is small, so text loses nothing and costs nothing that matters. D205
answers the question for JWK only, and **was accepted by Gilbert on 2026-09-15**. A general
answer, for a large or number-heavy JSON value, is still `Sqlite`'s.

**A defect the port fixed, already fixed upstream.** The kernel's
`_Crypto_constructAesKey` and `_Crypto_constructEcKey` had `switch`es with no
`break`, so every AES key recorded `AesLength256` and every EC key `P521`.
Confirmed on stock 7.4.2 with `Debug.toString`: a 128-bit AES-GCM key prints
`length = AesLength256`, and a P-256 key `namedCurve = P521`. `Key` is opaque,
so only `Debug.toString` and `inspect` can see it. Upstream fixed it on `main`
on 2026-09-10 (`gren-lang/core` 53f295e, "Fix switch statements for bit length
and curve name"), after the fork's base and in no release, so no report is
written. The port's `aesLengthFromInt` and `ecNamedCurveFromString` are
correct.

**Two things stock's released `core` does not have.** Ed25519 and PBKDF2 are on
upstream `main` (2026-05-02 and 2026-05-19) and in the fork, and in no release,
like `Sqlite` in `node`. Unlike `Sqlite`, neither passes JSON and neither is
still changing, so they are ported with the rest. Their case has no stock
oracle, so it was also run against the fork's `core` before the port, where it
passes.

### H17.3 · What holds it

| case | holds |
|---|---|
| `accept/core-time` | the clock is past this date, a 20 ms sleep lets 15 pass, `here`'s offset is whole quarter hours, and node names its zone. All five targets pass |
| `accept/core-stream` | `fromArray` and `readUntilClosed`, a custom transformation's four actions, a cancelling one, `Locked`, write and close, a read after `cancelReadable` (`Closed`), a write after `cancelWritable` (`Cancelled`), `pipeTo`, the text encoder and decoder over a non-BMP character, the three compressions there and back, and `nullTransformation`. All five targets pass |
| `accept/core-crypto` | 19 rows: random lengths and their clamps, a UUID's shape, SHA-256 and SHA-512, HMAC signed, verified and refused, a JWK exported, printed and imported, generated HMAC and AES keys, `HmacLengthNotDivisibleByEight`, AES-CBC, -CTR and -GCM ciphertexts under fixed keys, `AesCbcDecryptionError`, `KeyNotExportable`, ECDSA P-384 through a raw public key, RSA-OAEP with and without a label, through a public JWK, RSA-PSS's salt refusal, and a PKCS1 signature refused. The expected output is stock's. All five targets pass |
| `accept/core-crypto-unreleased` | RFC 8032's first Ed25519 vector signed and verified, `ImportEd25519KeyError`, and a PBKDF2 hash checked against node's `crypto.pbkdf2Sync`, behind a new `crypto-unreleased` feature. The fork's four targets pass |

`Stream.write` needs no case of its own: every `task` and `init` case's runner
writes its lines through it, and `node`'s `FileSystem` and `HttpClient` cases
read streams its implementation files make. All four cases, the `node-*`
cases, the `ffi-*` cases, `task-race` and `concurrent-cancel-waits` pass under
`--optimize` too.

**Every program's link moved.** Every program writes through `Stream.write`,
so `core-golden.py`'s link summaries moved for all 83 accept cases with one:
the kernel `Process` and `Stream` modules leave, `Stream.writeWith` joins the
externs, and `fields` falls by the four record fields the kernel `Stream`
named. `append-class` went from 11 kernel modules to 9
and from 54 fields to 50. No case module's Core moved, and `deps.sha256` moved
for exactly `Crypto`, `Process`, `Stream` and `Time`. The front end was rebuilt
on this `core` and passed its bootstrap check.

**The gates pass on this checkpoint**, all eight in 704 s: `run.py` 625
case-runs (532 pass, 22 diverge, 71 skip), `core-golden.py` 91 items once the
four new cases were pinned, `cache.py` 90, and `wire.py`'s reports over the new
cases' modules.

---

## H18 · Step 8 · What is left of the kernel, and who deletes it

Written 2026-09-15, when step 7's last group landed (`m1b-arr-prim.md` §AR16).

Step 8 is not code. It is the hand-over this item owes close-out item 4: a
census of every kernel name still standing, who is entitled to delete it, and
what has to be decided first. The census was taken against the tree, not against
the plan, and it corrects the plan in two places.

### H18.1 · §H6's sentence is wrong

§H6 said the runtime files are "`Platform` and `Scheduler`", and §H8's step 8
said "what remains of the kernel is `Platform`, `Scheduler`, `Process` and
`node`'s subscriptions". **`Process` is already gone** — it became externs at
§H17 — and **five more files remain that no step of this item was ever going to
delete**:

| file | lines | what is in it | whose |
|---|---|---|---|
| `Platform.js` | 739 | the effect-manager runtime, ports, `worker`, `export` | **item 4** — *deleted at `m1b-source.md` §SO24 (D285): `export` is emitted by the backend* |
| `Scheduler.js` | 430 | the `Task` scheduler and process table | **item 4** — *deleted at §SO24 (D246): the scheduler is emitted by the backend* |
| `Debug.js` | 342 | `_Debug_log`, and the `inspect`-shaped walker the REPL prints with | see §H18.3 |
| `Utils.js` | 79 | `_Utils_compare`, `_Utils_update`, `_Utils_identical` | see §H18.3 |
| `Math.js` | 44 | π, e, the float bounds and the transcendentals | **A9**, the fdlibm port |
| `Basics.js` | 41 | `pow`, `toFloat`, `not`, `and`, `or`, `xor` | see §H18.3 |
| `Time.js` | 19 | `_Time_setInterval` | **item 4** (it is `Time`'s subscription) |
| `Bitwise.js` | 16 | `_Bitwise_countLeadingZeros` | see §H18.3; *deleted by D345, §H18.7* |

1,710 lines in eight files, from 4,174 in fifteen when this item opened.
`node`'s is 964 lines in nine files, of which `Sqlite.js` (193) is D204's
already-registered exception and the other eight are its eight effect managers.

**Eleven effect managers are still declared**: `Random`, `Task` and `Time` in
`core`, and `ChildProcess`, `FileSystem`, `HttpClient`, `HttpServer`,
`HttpServer.Response`, `Node`, `Terminal` and `WebSocketServer` in `node`. Those
are what `Platform.js` and `Scheduler.js` exist to serve, and they leave with
`Cmd` and `Sub` in item 4.

### H18.2 · So the splicer waits on three things, not one

1. **Item 4** — `Source`, `main : Task Never {}`, `core`'s shrink. It takes
   `Platform.js`, `Scheduler.js`, `Time.js` and all eleven effect managers,
   and with them `node`'s eight subscription files. This is the bulk of it, and
   §H6 is right that the splicer's deletion is item 4's last step.
2. **A9, the fdlibm port** — `Math.js` and `Basics.js`'s `pow`. `Core.Prim` has
   no `pow` and no transcendental, deliberately: A9 says every one of them is a
   Geng port of fdlibm, because V8, glibc, musl and Erlang already disagree in
   the last bits. `open-items` allows A9 to run beside M2, which means **the
   splicer cannot go before A9 does**, and nothing had said so.
3. **The four names in §H18.3**, none of which is either of the above.

### H18.3 · The four leftovers, and what each needs

- **`Basics.js`'s `not`, `and`, `or`, `xor`, `toFloat`** are *reached only as
  values*. `Generate.CoreJS.Expression.basicsCall` rewrites every saturated call
  to the JavaScript operator — `&&`, `||`, `!==`, `!` — so the kernel `F2` is
  what an unsaturated reference falls back to, and nothing in the tree makes
  one. They are five lines of fallback for a path no source line takes, and they
  need a decision rather than work: either a `bool_` primitive group, or Geng
  bodies over `when`, or leaving the fallback and accepting that `Basics.js`
  outlives the splicer. *Geng bodies over `when`, D344 (§H18.6). The rewrite
  to `&&` and `||` was also the only place `a && b` short-circuited, which this
  paragraph described and did not see.*
- **`Bitwise.js`'s `countLeadingZeros`** is the file's only survivor; D145 took
  the other seven to `Bits` methods over `@prim`. `Core.Prim` has no `i32_clz`.
  One primitive would close the file.
- **`Utils.js`'s `_Utils_compare`** is the real one: four instance bodies call
  it — `Ord Int`, `Ord Float`, `Ord Bool`, `Ord Char` — and it is a genuine
  curried kernel call, not a rewrite. `_Utils_identical`'s four callers are all
  saturated and the backend writes `===` for them, and `_Utils_update` is
  emitted by the backend for record update and has no Geng call site at all. So
  `Utils.js` needs an `Ord` primitive at the four primitive types, and a home
  for record update, before it can go.
- **`Debug.js`** exists for two things. `_Debug_log` is `Debug.log`, and
  `--optimize` refuses any module that touches `Debug` at all. `_Debug_toAnsiString`
  is emitted in exactly one place, `Generate.CoreJS.printForRepl`, so the whole
  173-line walker is the **REPL's printer** and is dead in every `gren make`
  output. C2's `debug_log` primitive would take the first; the second is a
  question nobody has asked — whether `geng repl` prints through a value walker
  at all, now that D158 made `inspect` the way values become text.

### H18.4 · What the census found that was not on anyone's list

**`Debug.todo` does not crash. It returns a closure, and it type-checks as
anything.** This is a fork regression against stock, and it is silent:

```gren
v : String
v = Debug.todo "this should crash"
-- geng:  prints  reached: function (message) { _Debug_crash(8, moduleName, region, message); }
-- stock: prints  Error: TODO in module `Main` on line 19 / this should crash
```

The kernel binding is `function _Debug_todo(moduleName, region)` returning a
function, and stock's code generator fills those two arguments in. The fork's
does not: `Debug.gren`'s `todo` is a point-free alias of the kernel value, so
`Debug.todo "msg"` calls `_Debug_todo("msg", undefined)` and evaluates to the
inner closure. §L4 predicted this shape and did not notice it was wrong — it
says `Debug.todo` "lowers as the ordinary `Debug` function it still is", and the
ordinary function has the wrong arity for an ordinary call. `ECrash Todo` was
already registered as open on the grounds that it is unfinished; what is now
known is that the interim state is not unfinished but **broken**, and that
`_Debug_crash`, `_Debug_todoCase`, `_Debug_toString` and `_Debug_regionToString`
— 108 of `Debug.js`'s 342 lines — are unreachable behind it.

It is registered, and it is a decision rather than a fix: `ECrash Todo` is C5's
answer and §L4's, and taking it is lowering work, not a kernel patch.

**Dead code the census can retire today**, listed here rather than removed,
because removing it moves goldens and this step is a hand-over:

| lines | why dead |
|---|---|
| `Utils.js` `_Utils_lt`, `_le`, `_gt`, `_ge` (12) | lost their callers when D131 made `Ord` a class whose one method is `compare` |
| `Utils.js` `_Utils_cmp`'s array walk (7) | its one live caller is `_Utils_compare`, whose four instances are all primitive, so the walk and the `length` tail are unreachable (§T14.4 said the same) |
| `Math.js` `_Math_round`, `_floor`, `_ceiling`, `_truncate` (4) | `Math.gren` reaches `f64_floor`, `f64_ceil`, `f64_trunc` and `f64_to_i32_trunc` now, and the backend writes the JS methods itself |
| `Debug.js` `_Debug_todoCase` (5) and everything from `_Debug_crash__PROD` to the end of the file (103, including `_Debug_regionToString`) | unreachable behind the defect above |
| `Expression.hs`'s `lt`/`gt`/`le`/`ge` rows and its `cmp` helper | they fire on an `EGlobal Basics.lt`, and a class-constrained `lt` is an `EWitApp`, so no `_Utils_cmp` is emitted from them |

*2026-09-17: the `Utils.js` rows and the `lt`/`gt`/`le`/`ge` rows' kernel went
with D333, which deleted the whole file when `Eq` and `Ord` at the primitive
types became their primitives (`m1b-classes.md` §G51.4).*

*2026-09-17: the `Debug.todo` defect is fixed by D335 (`m1a-lowering.md` §L4),
and `_Debug_todoCase`, the two `_Debug_crash`es and `_Debug_regionToString`
went with `_Debug_todo`.*

### H18.5 · The item's own state

With this, **`@extern` is done as far as it can go alone**. Steps 1 to 7 are
built: the mechanism, Core, the JS backend, `node`'s effects, `core`'s effects
and all four primitive groups. What is left of `Gren/Kernel.hs` is held open by
item 4, by A9 and by the four questions in §H18.3, and every one of those is
registered in `open-items.md`.

### H18.6 · The kernel names that were already primitives or literals — **D344, 2026-09-18**

`warts.md` X21, the pre-M2 gap review. A kernel reference has no Core node:
it is an `EGlobal` in the pseudo-package `kernel`, the linker lists it as
missing, and the JavaScript backend resolves it by mangling a name. A second
backend gets those link items and has nothing to resolve them against. Twenty-
three were live in `core`, and most of them never needed the kernel at all.

**D344.** What `core` reached in the kernel that was a literal, a primitive or a
`when` is written that way:

| was | is |
|---|---|
| `Math.pi`, `e`, `maxSafeInteger`, `minSafeInteger`, `maxFloat` | `Float` literals, each the shortest decimal that reads back as the host's double; `minSafeInteger` is `-maxSafeInteger`, as `minFloat` was already `-maxFloat` |
| `Math.sqrt` | `@prim("f64_sqrt")`. IEEE 754 requires it correctly rounded, so it was never A9's business |
| `Basics.toFloat` | `intToFloat`, the `i32_to_f64` binding `Num Float`'s `fromInt` already used |
| `Basics.not`, `and`, `or`, `xor` | Geng over `when` |
| `Math.js`'s `truncate`, `ceiling`, `floor`, `round` | deleted; dead since §I15 |

**And the short circuit moves into Core.** Taking `and` and `or` out found what
§H18.3 had described and not seen: `a && b` lowered to `EApp Basics.and [a, b]`,
a call, which evaluates both operands. The only thing that kept `b` from
running was `Generate.CoreJS.Expression.basicsCall`, which printed a saturated
call to `Basics.and` as JavaScript's `&&`. So the rule `Basics` documents and
stock Gren keeps, `False && x` does not evaluate `x`, was a fact about one
backend. A BEAM backend written from `core.md` would have evaluated both, and
no corpus case would have failed, since no case had a right operand whose
evaluation showed. `Core.Lower.Expression.shortCircuit` now lowers `&&` to
`when left is True -> right; False -> False` and `||` to its mirror, with the
alternatives in tag order as an `if`'s are. `basicsCall` loses its `and` and `or`
rows: a call that reaches it is a call to the function, and the function is
strict. Its `not`, `xor` and `toFloat` rows stay. They are inlinings of what the
Geng bodies compute, so a backend without them gets the same answer.

`(&&)` as a value is still the function, and still strict. Stock Gren is the
same: its `Basics.and` is `F2(a && b)`, and both arguments are evaluated before
the call.

**Two cases.** `accept/bool-short-circuit` puts a `Debug.todo` on each right
operand that must not run, so a backend that evaluates one crashes rather than
printing a wrong row. It passes on all six targets, stock Gren's among them,
which is the evidence that the lowering matches the language. Under `run.py
--optimize`, stock Gren refuses the case's `Debug` use. The fork does not, only
because `Debug.todo` has been an `ECrash` since D335 and `checkForDebugUses`
looks for `Debug` globals. The case says so. *D346 (`m1a-lowering.md` §L4) makes the fork refuse
it too, and the case says `"debug": true` so that `run.py --optimize` skips it.* `accept/math-constants` prints the
five constants and `sqrt` at its edges with `String.fromFloat`. It requires
`sized-numeric-types`, because stock Gren types `maxSafeInteger` as `Int`, and
its `expected.txt` is R5 applied to the host's values: node's `Math.PI`,
`Number.MAX_VALUE`, `Math.sqrt(Number.MAX_VALUE)`.

**What moved.**
- The links: 314 missing kernel references across 119 cases, 12 of them with
  none, became 29 across 121, 102 with none. What is left is `Basics.pow` in 16
  cases, `countLeadingZeros` in 4, and the nine transcendentals, which only
  `prim-coverage` reaches.
- `deps.sha256`: 18 modules, each one that uses `&&` or `||` or is `Basics` or
  `Math`.
- `prim-coverage`: `f64_sqrt` leaves `prims-unreachable`, which is seven now.
- The C spike: 25 derived items become 22, because `int-arith` no longer
  reaches `Basics.and` and `Basics.not` as kernel names, and with them goes the
  item about monomorphizing a kernel name by representation
  (`m1a-c-spike.md` §X13).

**What is left of the kernel `core` reaches**: `Basics.pow` and `Math`'s nine
(`sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `atan2`, `log`, `log10`), all A9's; `Bitwise.countLeadingZeros`,
which needs `i32_clz` and is X21's second checkpoint; and `Debug.log`.

Gates: 10 of 10 in 1,366 s. `run.py` 1,020 case-runs, 879 pass, 37 known
divergences, 104 skips: the two new cases' twelve runs, eleven passes and
`math-constants` skipped on stock Gren. `core-golden` 124 items, moved as
above; `cache` 124 checked, 0 failed; `wire`'s reports move with the Core;
`spike` as above; `fmt`, `repl`, `proto`, `resolve` and `suites` unmoved.
`cabal test` 391/0.

### H18.7 · `i32_clz`, and `Bitwise.js` is deleted — **D345, 2026-09-18**

X21's second half. `Bitwise.countLeadingZeros` was the last name in
`Bitwise.js`, `Math.clz32` behind a kernel binding. C13's rule admits it as a
primitive, since it is an operation on a type whose representation the backend
owns, and §H18.3 said one primitive would close the file.

**D345.** `Core.Prim` gains `IClz`, and `allPrims` appends `IntOp I32 IClz` as
code 170, after every existing code, the way D206, D233 and D282 appended theirs.
**One width only.** The int group's comprehension now stops at `IUshr`,
because giving `clz` a code at all four widths inside the group would have
renumbered every code after `i32_ushr`; and nothing wants it at another width.
`countLeadingZeros` is `@prim("i32_clz")`, the JavaScript backend prints it as
`Math.clz32`, which reads the two's complement bits so a negative answers 0,
and `Bitwise.js` is deleted with `Bitwise.geng`'s import of it.

Appending a code is not a schema version: an old reader refuses the new code
by name (`NoSuchPrim`), which is D336's contract. Each of the three readers
pins the table's length on purpose, and each moved: `tests/Core/PrimSpec.hs`
says 171 and that `i32_clz` is 170 with `i64_add` still 15;
`Geng.Core.Wire.primCount` is 171; and `wire.py`'s `malformed/no-such-prim` is
op 171, since at 170 the Haskell reader now accepts it, which is the reminder
that file was written to be.

`accept/prim-coverage`'s row is widened from one value to the edges a
hand-written `clz` gets wrong: `[7, 0, 1, -1, 2147483647, -2147483648]` answer
`[29, 32, 31, 0, 1, 0]`, from the definition rather than from a run.

`core`'s kernel is three files now, `Basics.js`, `Debug.js` and `Math.js`,
290 lines, and what `core`'s Geng reaches in them is `pow`, the nine
transcendentals and `Debug.log`.


Gates: 10 of 10 in 1,305 s. `run.py` 1,020 case-runs, 879 pass, 37 known
divergences, 104 skips, unmoved; `core-golden` moves `prim-coverage` for its
widened row, `deps.sha256` for `core.Bitwise` alone, and three `protobuf` links
that no longer name a kernel; `wire` refuses the moved malformed file in all
three readers; `cache`, `fmt`, `repl`, `spike`, `proto`, `resolve` and `suites`
unmoved. `cabal test` 392/0.
