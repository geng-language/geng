# The portable `core` boundary

Status: **decided.** This is the O3 deliverable from `docs/open-items.md`.
It defines what `core` contains, what "portable package" means, what `main`
is on each runtime, and the shape of the `runtime = "os"` API.

Governing decisions: **D17** (no target-specific syntax), **D18** (M3's native
runtime interprets `Task` synchronously, Linux only), **D24** (the runtime axis
is a hierarchy and the native runtime is portable `os`, not POSIX), **D15**
(embedding exposes synchronous pure entry points only), **D7** (embedding as a
`.so`).

Line references are into `vendor/gren-lang/` at the fork point.

---

## P1 · What `core` contains — **DECIDED**

> **`core` is pure computation, the `Task` type and its combinators, and
> exactly four effects that every *executing* runtime must implement:
> the wall clock, a monotonic clock, OS entropy, and standard output/error.**

***Amended by D339, 2026-09-18*** (`warts.md` §6, §7 item 6). As built,
`core`'s host effects are ten `@extern` declarations, and a monotonic clock is
not one of them:

| module | effects | P1's category |
|---|---|---|
| `Time` | `now`, `here`, `every`, `cancel`, `getZoneName` | the wall clock, and the time zone and timers that go with it |
| `Process` | `sleep` | a timer |
| `Random` | `entropy` | OS entropy |
| `Console` | `write`, `writeErr` | standard output and error |
| `Bytes` | `hostEndianness` | not in P1's list: a fact about the host, asked once |

This table is the mandate on an executing runtime, and the BEAM's `erlang`
rows are written against it. **`Time.monotonic` is registered as work, not
built**: one `@extern` on JavaScript (`process.hrtime.bigint`) and an `erlang`
row at M2, when a program needs one (`open-items.md`). *Built by D894, 2026-10-23
(`m4-visiterm.md` §VA4), for visiterm: `Time.monotonic : Task x Duration`, as
the table below has it, an eleventh `@extern`, in whole milliseconds.* The reasoning below —
why a few effects and not zero, why not more — is unchanged.

Everything else that performs an effect — files, directories, environment,
processes, sockets, terminals, crypto, streams, timers — is a package outside
`core`, selected by the `runtime` axis.

**Why four and not zero.** A package with no effects at all is the cleanest
rule, but it makes a portable library unable to read a clock, log a line, or
seed a generator without depending on a runtime package — which shrinks the set
of genuinely portable packages to almost nothing. Four is a small mandate and
every plausible runtime has all four: the browser has `Date.now`,
`performance.now`, `crypto.getRandomValues` and `console`; node, the BEAM and
`os` obviously do.

**Why not more.** Every capability in `core` is a capability each future runtime
must implement to claim conformance. Keeping `Crypto` and `Stream` in `core`
would mean a new runtime owes us WebCrypto and Web Streams.

**`runtime = "host"` and the four effects.** D15 restricts an embedded `.so` to
synchronous pure entry points, so a host build has no scheduler and runs no
`Task` at all. This is consistent rather than an exception: a `Task` is a *value*
and can be constructed purely on any runtime; only *running* one needs a
scheduler. A host build may name `Time.now` and never execute it.

**`Source` is in `core` and is not a fifth effect** (D71, `ffi.md` F4). It is
the receive half of a mailbox — `Source.new`, `Source.next`, `Source.close` —
and it is how every subscription reaches a `Task` now that `Sub` is gone.
`next` blocks the process and `new` allocates, but neither reaches outside the
process; they are scheduler primitives like `Task.andThen`, and every runtime
that executes a `Task` already has a scheduler. So the mandate on a runtime is
unchanged: four effects, plus a scheduler that can park a process on a queue.

## P2 · The module table

### Stays in `core`, `runtime = "any"`

| Module | Notes |
|---|---|
| `Basics` | also home to the class declarations: `Eq`, `Ord`, `Inspect`, and the closed `Num`, `Integral`, `Fractional`, `Bits` (`classes.md` §1, `arithmetic.md` A5) |
| `Maybe`, `Result` | |
| `Array`, `Array.Builder`, `Dict`, `Set` | `Dict`/`Set` keys become `Ord k` (`classes.md` §3) |
| `String`, `String.Parser`, `String.Parser.Advanced` | `String` opaque per D8; the `*Units` family leaves for a `target = "js"` package |
| `Char` | |
| `Bytes`, `Bytes.Decode`, `Bytes.Encode` | lengths stay `Int` per `int64-migration.md` §M1 |
| `Json.Decode`, `Json.Encode` | |
| `Math` | shrinks and changes character — see below |
| `Random` | pure generators; `Seed` becomes `UInt32`-based (`int64-migration.md` §M4) |
| `Time` | `Posix` on `Int64` millis, plus `Duration` (`int64-migration.md` §M3) |
| `Task` | the type and its combinators — `andThen`, `map`, `onError`, `sequence`, **`concurrent`, `race`**, **`bracket` and `finally`** (`concurrency-native.md` §N9.4); no interpreter. All four are built as of 2026-09-07, and `race` took a signature amendment: `Task x a -> Array (Task x a) -> Task x a`, because a race between no tasks has no answer to give (D110, `m1b-bracket.md` §E15). `concurrent` and `race` stay here, where Gren has `concurrent` today, and are *specified* as a scope with a fixed child set; the general `scope`/`spawn` form is the concurrency package's (D56, amended in review) |
| `Source` | `new`, `next`, `close` — the mailbox a `Task` reads events from (D71, `ffi.md` F4). Scheduler primitive, not an effect |
| `Debug` | `Debug.todo` and `Debug.log`, dev-only per D16 and `syntax.md` S8 (`log` is an optimization barrier). `Debug.toString` **is gone** (§G45); `inspect` replaces it and is the `Inspect` class's method, in `core`'s default-imported `Inspect` module (§G43). Note what that leaves for a backend: nothing to walk. **`log` carries `Inspect a =>` as of D158** (`m1b-classes.md` §G46), so it renders with `inspect` in Gren and `debug_log` (C13) is handed the finished line — which is what P1's "a backend should need no walker" asks for. The kernel's untyped printer is gone: its last callers were a crash message for an incomplete `case`, which stopped at D335, and the REPL, which D410 deleted (`m2-interop.md` §EI19) |

**`Math` is now two different things merged.** Its `round`, `floor`, `ceiling`,
`truncate` move to the conversion family (`arithmetic.md` A10, as `Int.round`
and friends); its `modBy`, `remainderBy`, `abs` become class members
(`Integral`, `Num`). What remains is the transcendental family and the
constants — and per `arithmetic.md` A9 that is now an **fdlibm port written in
Geng**, so `Math` becomes ordinary portable Geng source with no kernel behind
it, on every backend.

### The four mandatory effects

Declared in `core`, interpreted per runtime:

**`Task` also gains resource safety at M1b.** Gren's `Task` has no `bracket`,
no `finally` and nothing like them, which means P7's `os` file API would open
files at M3 with no way to close them on the failure path — in a runtime with no
concurrency at all. So:

```gren
Task.bracket : Task x r -> (r -> Task Never {}) -> (r -> Task x a) -> Task x a
Task.finally : Task Never {} -> Task x a -> Task x a
```

Release runs on success, on failure, and on cancellation. See
`concurrency-native.md` §N9.4; this is scheduled M1b work, not future work —
and it is **built**, as of 2026-09-07: `docs/m1b-bracket.md` records what the
guarantee is (§E2), why it is a scheduler primitive (§E3, D103) and what
cancelling waits for (§E11, §E12, D107 and D108).

**P2's "specified as a scope with a fixed child set" is load-bearing, and was
not being kept.** Read with `concurrency-native.md` §N9.3, it says
`Task.concurrent` may not answer before every child it cancelled has finished
releasing — a guarantee about `concurrent` as it exists today, not one that
arrives with the concurrency package. D107 is the scheduler being made to keep
it, and `corpus/accept/concurrent-cancel-waits` is what holds it there.

```gren
Time.now       : Task x Posix          -- wall clock, Int64 milliseconds
Time.monotonic : Task x Duration       -- monotonic; unrelated to wall time
Random.seedFromEntropy : Task x Seed   -- OS entropy, not a PRNG
Console.write    : String -> Task x {} -- stdout
Console.writeErr : String -> Task x {} -- stderr
```

`Console` is a new `core` module, replacing `Stream.Log`'s role for the one
case every runtime can serve. It is deliberately `String`-only and
best-effort-free: it is for logging, not for I/O. Anything richer is `Stream`,
in a package.

### Leaves `core`

| Module | Goes to | Why |
|---|---|---|
| `Crypto` | `geng/crypto` package | it is WebCrypto behind a `SecureContext` (`core/src/Crypto.gren:2`, `:443`). Portable *API*, per-runtime implementation via FFI: WebCrypto in the browser, `node:crypto`, OTP's `crypto`, libcrypto or a portable implementation on `os`. *Moved 2026-09-16* (`m1b-source.md` §SO21) |
| `String.Regex` | `geng/regex` package | today it is JS `RegExp`, which bakes JS regex **dialect and semantics** into the language spec — the differential harness would fail on it the first day. Reimplemented portably in Geng |
| `Stream`, `Stream.Log` | `geng/stream` package | Web Streams. A runtime that has streams provides them; `Console` covers the universal case. *Moved 2026-09-16* (`m1b-source.md` §SO21) |
| `Process` | the concurrency package | see P4. *Amended:* `Process.Id`, `spawn` and `kill` do not survive — concurrency is structured, with `Nursery`, `Fiber` and `cancel` (`concurrency-native.md` §N9) |
| `Platform`, `Platform.Cmd`, `Platform.Sub` | the TEA package | see P3 |

## P3 · `main`, TEA, and the death of `effect module` — **DECIDED**

> **`main : Task Never {}` is the entry point on every runtime. `Cmd`, `Sub`,
> `Platform.worker` and the `effect module` construct leave the language.**
> *(Amended from `Task x {}` by D72 — see P8.)*

TEA is not removed — it is demoted from language to library. `Browser.*` and
node's `defineProgram` keep the full Elm Architecture, built on `Task` plus a
runtime-supplied event loop, and produce a `Task x {}` that never completes.
Native and `.so` builds use the Task main directly and never see `Cmd` or `Sub`.

*Amended by D271* (`m1b-source.md` §SO19), 2026-09-16: node keeps no TEA.
`Node.defineProgram` and `defineSimpleProgram` were deleted with `Platform`,
because the only TEA program in the tree was the CLI, a task program in
costume, and a library TEA without `Cmd` needs a command type of its own that
nothing on node could check. TEA as a library is registered with the browser
package, where the architecture is the point.

### What this costs, concretely

`gren-beam/docs/concurrency.md` §2 counts **eleven `effect module`
declarations** in stock Gren — `core`'s `Random`, `Time` and `Task`, and
`node`'s `FileSystem`, `HttpClient`, `HttpServer`, `HttpServer.Response`,
`WebSocketServer`, `ChildProcess`, `Terminal` and `Node`. Every one is
rewritten. Ports are effect managers too (`_Platform_outgoingPort` /
`_Platform_incomingPort` synthesize entries in `_Platform_effectManagers`), so
the port mechanism is rebuilt on the same replacement.

The replacement: a package that owns a long-lived subscription takes a
`Source msg` from the caller and has its host-side implementation *emit* into
it through the §3.5 FFI; the program reads the source with `Source.next` in an
ordinary `Task` loop. No compiler-privileged `Router` / `sendToSelf` /
`onSelfMsg`. The shape is decided in `ffi.md` F4 (D71) — the first draft's
callback sketch was type-broken, since a pure `event -> {}` can do nothing —
and it lands at **M1b** on the JS runtime, because TEA in the browser and node
packages is rebuilt on it the day `Sub` leaves. It remains the least-exercised
mechanism in the design until then, and every `Sub`-shaped program depends on
it.

### What it buys

- **`Platform.Router`, `sendToSelf` and the whole effect-manager protocol leave
  the compiler.** That is compiler privilege carried onto three new backends
  where nothing wants it, and it is the least documented corner of the language.
- **The BEAM story gets simpler, not harder.**
  `gren-beam/docs/concurrency.md` §4 maps "effect manager → `gen_server`" and
  then spends Q4.2 and Q4.6 on who supervises the managers and what happens when
  one crashes. With effect managers gone, a package that wants a long-lived
  BEAM process spawns a *real* `gen_server` under a *real* supervisor through
  the FFI, and those questions are answered by OTP rather than by us.
- **`Scheduler.js`'s 212 lines become the JS runtime's private business**, not a
  language-level contract three other backends must reproduce.

### D17 re-confirmed against the BEAM design — **HOLDS**

O3 asks whether every OTP feature wanted for v1 is expressible as an FFI package
with no new syntax. It is. `spawn`, `send`, `exit`, `link`, `monitor`,
`gen_server`, `gen_statem`, `supervisor` and `application` are all ordinary
functions in the Erlang standard library and reachable through a typed FFI.

The one construct that genuinely *is* Erlang syntax is **selective `receive`**,
which pattern-matches over the mailbox. It does not need new Geng syntax either:
Geng messages are tagged `{geng, Ref, Payload}`, so a selective receive on `Ref`
is an ordinary syntactic Erlang pattern with a bound variable, generated by the
FFI shim. Arbitrary user-supplied mailbox patterns are **not** offered in v1,
and that is the stated limit rather than an oversight.

This closes O3's last item and leaves D17 standing, strengthened.

## P4 · Capabilities — **DECIDED**

> **Every capability is an opaque token, obtained at initialization and threaded
> to whatever needs it — on `os` and `beam` builds as well as `node`.**

Gren already does this on node (`FileSystem.Permission` at
`node/src/FileSystem.gren:118`, `ChildProcess.Permission` at `:57`,
`Terminal.Permission`). It generalizes rather than being replaced.

A signature that says `FileSystem.Permission -> Path -> Task Error Bytes`
states, in the type, that this function reaches the filesystem. That is exactly
the property an embedding host (D7) and any sandbox want, and it is the
strongest static claim the language can make about what a dependency can do.

Cost, accepted: token threading is the most common complaint about Gren's node
platform, and it now spreads to three more runtimes.

Rejected: one `Capabilities` record (less noise, but a signature stops saying
*which* capability is used, so reading a file and spawning a process become
indistinguishable in a type); dropping tokens (gives up the one auditable
guarantee at the moment D7 makes embedding a headline feature).

## P5 · The `runtime = "os"` API surface — **DECIDED (shape)**

D24 requires this to be portable over Linux, macOS and Windows even though only
Linux is implemented at M3. The constraints, restated as rules:

1. **No file descriptors.** A handle is an opaque `Os.File`, never an `Int`.
2. **No `errno`, no signal numbers.** Errors are a Geng custom type.
3. **No POSIX-only concepts in any signature.** `fork`, process groups, `umask`
   and POSIX signals are absent; a `linux` package may expose them.
4. **`Path` is abstract.** See P6.
5. **Sizes and offsets are `Int64`; in-memory lengths are `Int`**
   (`int64-migration.md` §M1).

### Errors

A single portable error kind, after Rust's `std::io::ErrorKind` — which exists
for precisely this reason and has been tested against all three platforms:

```gren
type ErrorKind
    = NotFound
    | PermissionDenied
    | AlreadyExists
    | NotADirectory
    | IsADirectory
    | DirectoryNotEmpty
    | WouldBlock
    | Interrupted
    | StorageFull
    | InvalidPath
    | Other

type alias Error =
    { kind : ErrorKind, operation : String, path : Maybe Path, detail : String }
```

`detail` carries the platform's own message for humans and is explicitly **not**
part of the pinned behaviour — no program may branch on it, and the differential
harness ignores it.

### Modules

| Module | Contains |
|---|---|
| `Os.Path` | the abstract `Path` type and its constructors, accessors and combinators (P6) |
| `Os.File` | open, read, write, seek (`Int64`), truncate, close, stat |
| `Os.Directory` | create, read, remove, rename, temp directory |
| `Os.Env` | environment variables, program arguments, working directory, and `exit : Int -> Task x Never` for a chosen exit status (P8) |
| `Os.Process` | spawn, wait, exit status. **Not** `fork`; not Geng-level concurrency |
| `Os.Net` | post-M3 |

`node/src/FileSystem.gren:264-266`'s `deviceID`, `userID`, `groupID` and
`changeOwner` at `:367` are POSIX identifiers. They are **not** in the `os` API;
they move to a `runtime = "linux"` (and `darwin`) package. This is the concrete
instance of the leak D24 exists to prevent, and `int64-migration.md` §M5 flags
it.

## P6 · `Path` is abstract — **DECIDED**

`node/src/FileSystem/Path.gren:55` is a transparent record
`{ root : String, directory : Array String, filename : String, extension : String }`.
Under `classes.md` §2.1 a transparent type derives structurally, and structural
equality on that record is **wrong on two of the three target platforms**: path
comparison is case-insensitive on Windows and on default macOS, and case
sensitive on Linux. Windows additionally has drive-relative paths, UNC paths and
two separators.

So `Path` becomes abstract, and per `classes.md` §2.5 its module declares its
instances explicitly:

- `Eq Path` and `Ord Path` are **platform-defined**, not structural.
- `Inspect Path` renders the platform's display form.
- Constructors, accessors and combinators (`join`, `parent`, `extension`,
  `withExtension`, `toString`, `fromString`) are the whole public surface.

This is the first real case of `classes.md` §2.5 outside `Dict` and `Set`, and
it is worth a corpus entry precisely because the structural answer looks right
and is not.

## P7 · The M3 native `Task` interpreter (D18) — **DECIDED**, amended (D495)

> **Amended 2026-09-27 by D495 (`m3-native.md` §NA7).** The table and the two
> rules below predate `Task.race`, `Process.sleep` and `Time.every` in `core`
> and cancellation that waits (D107, D108), and five portable corpus cases
> fail under them. The native runtime is `m1b-bracket.md` §E18's scheduler on
> one thread: `concurrent` and `race` run as §E18 says, not sequentially;
> `Source.next` parks a reader as it does on every runtime; timers are
> `core`'s, held in the scheduler's heap; and a stalled `main` exits 1. What
> stands: one thread, Linux only, `os` I/O blocking where nothing else could
> be waiting, and `concurrent`'s order unspecified. Original text follows.
>
> **Amended again 2026-10-20 by D790 (`m3-closeout.md` §CL31).** The
> interleaving of effects no longer differs between JavaScript, the BEAM and
> native: all three run §E18's scheduler. What `core` promises about order is
> in `Task`'s and `Console`'s doc comments: results in the order the tasks
> were given, the first failure to happen, and each `Console` write whole;
> and no order between the effects of tasks that do not wait for each other,
> in one scheduler or across `Task.parallel`'s processes (§N7.3, §N7.6).

Single-threaded, blocking, Linux only. What it supports at M3:

| Supported | Via |
|---|---|
| the four mandatory `core` effects | P1 |
| `Os.File`, `Os.Directory`, `Os.Env` | blocking syscalls |
| `Os.Process` spawn and wait | blocking |
| `Task.andThen`, `map`, `sequence`, `onError` | direct interpretation |
| `Task.concurrent` | **runs sequentially** — see below |

**`Task.concurrent` runs its tasks sequentially, in an unspecified order,
rather than being refused.** For pure tasks concurrency is unobservable except
in timing, and this keeps `core`'s `Task` API genuinely portable instead of
having a hole in it on one runtime. Interleaving of effects differs from JS and
BEAM; that is documented, and it is the reason the differential harness must
not assert on effect interleaving. The order is deliberately *not* stated here
— an implementation, not a semantics (`concurrency-native.md` §N7.3).

**`Source.next` on an empty source** with no pending emitter is a Geng-shaped
crash at M3, "no event source can deliver", since nothing in a single-threaded
blocking runtime could ever wake it (`ffi.md` F4).

**Nothing needs to be *refused*.** This is the payoff of P1: `Process`,
`Cmd`/`Sub`, sockets and timers are packages, and the `os` runtime at M3 simply
does not provide them. A program that wants them fails to resolve a dependency
with a clear message, rather than typechecking and then hitting an
`unsupported on this runtime` crash. No refusal machinery is needed anywhere.

macOS and Windows are post-M3 ports, and P5's rules are what keep them cheap.

## P8 · `main` per runtime — **amended: `main : Task Never {}` (D72)**

P3 wrote `main : Task x {}`, and that left the failure case unspecified: a
`main` that fails with an `x` carrying no `Inspect` instance cannot be printed,
and nothing said what the exit status was. D55's own argument decides it — this
is the language that deleted exceptions so that errors would be values you
cannot ignore, and `main` was the one place an error could still fall off the
end of the program. So:

> **`main : Task Never {}` on every executing runtime.** A program handles its
> own errors before they reach `main`:
> `main = run |> Task.onError (\e -> Console.writeErr (inspect e))`.

Exit status is `0` when `main` completes, and non-zero on a crash
(`Debug.todo`, incomplete match, stack exhaustion). A program that wants a
chosen non-zero status uses its runtime package's explicit exit (node's
`exitWithCode`, `Os.Env.exitWithCode` on `os`, `m3-os.md` §OS18); `core` has no exit, because the browser
has none.

Rejected: `Inspect x => Task x {}` (prints an unstable format and picks an exit
status on the program's behalf — the runtime deciding what an error means);
keeping `Task x {}` and ignoring a failure (the erased error D55 exists to
forbid).

| runtime | `main` | notes |
|---|---|---|
| `browser` | `Task Never {}`, produced by `Browser.element`/`document`/`application` | full TEA in the browser package; never completes |
| `node` | `Task Never {}`. *Amended by D271:* no TEA; `defineProgram` was deleted in §SO19 | capability tokens acquired in the Task, replacing today's `Init.Task` (`node/src/Init.gren`) |
| `beam` | `Task Never {}` run inside a `gen_server` under a supervisor in an OTP `application` | OTP shapes reachable through the FFI |
| `os` | `Task Never {}`, interpreted synchronously (P7) | |
| `host` | **no `main`** | D15: exported pure functions only; no scheduler, no `Task` executed. *Built for `native` 2026-10-08 (`m3-embed.md` §EM15, D622): a `main` is refused as `MAIN IN A LIBRARY`, and the exports are the values the one module exposes* |

Node's permission acquisition — today `Init.await` threading `Init.Task` — is
subsumed: capability tokens are acquired by ordinary Tasks inside `main`, so
`Init` as a separate concept disappears while the guarantee it provided (only
`main` can mint capabilities) is preserved by the tokens being opaque and their
constructors unexported.

*Corrected by D258* (`m1b-source.md` §SO12.4), 2026-09-16: opacity does not
preserve it. An unexported constructor stops a dependency forging a token, not
asking for one, and an ordinary `Task` that mints can be run by any dependency.
What `Init` guaranteed is that the *application* decides where a capability is
minted, and that is kept by the compiler instead: a declaration that mints a
capability may be referenced only from the application or from its own package.

## P9 · Corpus and follow-on obligations

- `corpus/accept/path-equality` — the same path written with different casing
  compares per platform rule, not structurally (P6).
- `corpus/accept/task-concurrent-order` — `Task.concurrent` produces the same
  *results* on all four backends; the harness asserts results, never effect
  interleaving (P7). *Never written under that name: `task-combinators` holds
  the results' order on every target, and D790 audited the corpus's concurrent
  cases against P7 (`m3-closeout.md` §CL31).*
- `corpus/accept/console-write` — the one effect every runtime has, on all four.
- The `geng/regex` package needs a portable engine written in Geng. Not M0
  work, but `String.Regex` leaves `core` at M1b regardless, so anything
  depending on it breaks at that point. *It left 2026-09-13 (`m1b-str.md`
  §T23, D165). The one dependent was `compiler-common`, which was using it to
  ask what a letter is, and it reads a generated table now. The package is
  registered and not written.*
- ~~The FFI subscription-source mechanism that replaces `effect module` is an
  **O4 obligation**: P3 depends on it and O4 must specify it.~~ Specified as
  `Source` (`ffi.md` F4, D71); its corpus entries are in `ffi.md` F8.
- `corpus/reject/main-error-type` — a `main : Task String {}` is rejected with
  an error that names `Never` and suggests `Task.onError` (D72).
- `corpus/accept/main-exit-status` — a completing `main` exits `0` on node,
  BEAM and `os`; a crashing one exits non-zero.
