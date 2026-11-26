# M3 · The embedding ABI: a survey

Status: **survey, written 2026-10-08, before any code; §EM12's questions
decided the same day (§EM12.1, D615–D620), and a Python host added (§EM14).
§EM13's first step, the compiler's side, built the same day (§EM15,
D621–D623), and its second, the runtime's side (§EM16, D624–D626). The first
part of its third, the generator, built the same day (§EM17, D627–D629): `geng
make` writes a library and its header, with every export but a record's or a
custom type's insides reachable; §EM17.4's questions decided (§EM17.5,
D630–D633) and its second part built (§EM18). The fourth, the gate, built
the same day (§EM19, D634), found that a borrowed String could move under a
threaded host, which D635 fixes: `harness/embed.py`. A Python host against
the generated library found a forked child waiting forever on D20's lock,
which D636 fixes (§EM20).**
This is `m3-native.md` §NA16's tenth step, the last: "the embedding ABI, a
survey first, with D19 on a host's thread prototyped before anything is built
on it". Every figure was measured on Linux 6.8.0 and an AMD Ryzen 7 8845HS (16
threads). The libraries and the C hosts were built with clang 21.1.8 and glibc
2.42 from devbox's toolchain, and the Go host with go1.27.1 through the same
compiler. The fork was at `1c31ed9a`, `core` at `6b0442c` and this repository
at `2e9ed9ce`. The prototypes are in `bench/embed/`. As with the other surveys,
these sections stay as written when the work lands below them.

What was decided before this survey: D7 (a Geng program compiled ahead of time
is loadable from C, Python and Go), D15 (synchronous, pure entry points only,
and no runtime that owns a thread), D20 (one call at a time, behind a lock),
D21 (no entry point may abort: a status, and a `longjmp` to the boundary), and
`ffi.md` F4 and F5, which give the handle table and the header's shape.
`m3-native.md` §NA11 added two findings against them. D19 was written for an
executable, so each call should run on a stack Geng owns, perhaps by
`swapcontext`. And Boehm aborts on an allocation from a thread it does not
know, so each call registers its thread. Both were left as a prototype to
build, and none had been built.

Related sections: `DESIGN.md` §4.3d; `ffi.md` F4, F5; `m3-native.md` §NA8,
§NA11, §NA24 (the program's thread); `m3-memory.md` §MM12 (the nursery),
§MM14 (D565); `concurrency-native.md` §N7.

---

## EM1 · What has moved since the decisions

The decisions were made before the native backend existed. Six of their
premises no longer hold, and a seventh was never checked.

1. **The heap moves.** F4 registers the handle table with `GC_add_roots`.
   Since D561 a minor collection copies young objects out of the nursery, and
   it does not scan Boehm's roots, which F4's 2026-10-02 amendment already
   noted. The table has to be forwarded by every minor collection and pushed
   to Boehm at every whole one (§EM5). One consequence is useful.
   `string_to_utf8`'s borrowed pointer is valid until the next call into the
   library, which F5 took from Lua. That is now not a rule of thumb but
   exactly the condition, since only a call can move the bytes.
   *But a call from any thread, which a threaded host cannot keep without a
   lock of its own; since D635 (§EM19) a lent String is pinned until its
   release.*
2. **The runtime looks for its static data in the wrong object.** The
   nursery scans the writable segments of the first object
   `dl_iterate_phdr` lists, which is the executable. In a library that is the
   host's, so a top-level value the library computes is not a root (§EM3).
3. **D15 rejects a thread the runtime owns because "two schedulers in one
   process" make Boehm in a host harder.** A thread that only runs while its
   caller waits is not a second scheduler. It turns out to make Boehm easier
   (only one thread is registered), so D15's reason does not hold. Its
   conclusion does, for reasons D15 did not give: `fork`, callbacks, and the
   cost of each call (§EM4).
4. **§NA11's `swapcontext` costs 1.4 µs a call**, because `getcontext`,
   `setcontext` and `swapcontext` each save or restore the signal mask with a
   system call. With a switch written by hand a call costs 117–121 ns, and 25
   ns with §EM10's Boehm, against 13 with no boundary at all. A callback into
   Go made on the library's stack kills the host, since Go checks that a
   callback runs on the stack it knows, so a callback goes back to the
   caller's stack (§EM4).
5. **§NA11's per-call registration with Boehm works, but it is the wrong
   fix.** A threaded Boehm installs `SIGPWR` and `SIGXCPU` handlers for the
   whole process, so a `SIGPWR` from outside aborts a Go host (§EM7). Boehm
   built single-threaded into the library is cheaper and installs nothing
   (§EM10).
6. **F5's layer-0 names are `geng_init`, `geng_release` and the rest**, one
   set for every library. Two Geng libraries in one process then collide, and
   with default visibility so does the whole runtime (§EM8).
7. **Nothing declares a library.** `Core.Whole.Runtime` is `Common`,
   `Browser` or `Node`. P8's table has a `host` runtime with no `main`, but no
   manifest or compiler knows it. The inliner also removes an exported
   function's body when the only caller is `main`, so `add1` disappeared
   from the first build. An export has to be a root of the link whose body is
   kept (§EM5).

## EM2 · The prototypes

`bench/embed/lib/src/Main.geng` is a native program with eleven functions and a
top-level value, each a shape an embedding has to carry. `add1` is a call that
does almost nothing. `fib` computes, and `churn` allocates enough to collect.
`build` and `lookup` keep a `Dict` in the host across calls, and `greet` takes
and gives a `String`. `check` is a `Debug.todo`. `deep` exhausts the stack, and
`deepAlloc` does so while allocating on every frame. `fromTable` reads a
top-level value, and `applyTwice` calls a function the host handed in. `main`
calls each once, so that each is reachable.

`embed.py build` makes it with `geng make` and keeps its C. `embed.py so MODE
[FLAG...]` compiles that C again as a shared library: `program.c` with `main`
renamed, then `exports.c` in the same unit, and a copy of `geng.c` with the
edits `embed.py` lists, each of them a change this survey names.
`embed_rt.c`, included into that copy, is the boundary: the lock, the jump,
the handle table, the fault handler and the two ways of reaching the
library's stack. `exports.c` and `probe.h` are what a generator would write
for this module's exports, written by hand. Three hosts load the library:

- `host.c`, in C: `check` (every export and every status, the heap
  afterwards), `crashes N` (N stacks exhausted while allocating, the heap
  read after each), `threads T N`, `time`, `startup` and `fork`;
- `host2.c`, two libraries in one process (§EM8);
- `gohost/`, in Go: `check` (32 goroutines on as many threads, `GOGC=1`
  and `runtime.GC` in a loop beside them, Go's nil-pointer panics recovered
  throughout), `signals`, `sigpwr` and `time`.

Every run was capped by `systemd-run` at 8 GB.

## EM3 · The program's static data

`geng.c`'s `program_statics` takes the writable segments of the first object
`dl_iterate_phdr` reports, with a comment saying that the libraries hold none
of the program's values. In a library the first object is the host
executable. A top-level value the program computes on first use, such as
`table = build 1000`, is kept in a static slot of the library. The minor
collection does not see that slot, so the value is moved or freed under it.

Measured with `nostatics`, which leaves `geng.c` as it is: `fromTable` answers
before a collection and crashes after the next minor one (`GENG_CRASH`, three
of `host check`'s reads). With the edit, which takes the object holding
`geng_nursery_next`, every read passes. Boehm scans every loaded object's
data itself, so only the nursery was wrong. The fix is a few lines, and it is
right for the executable too, where the first object is the one holding
`geng_nursery_next` anyway.

## EM4 · Where a call runs

Every call has to run on a stack Geng owns: 1 GiB with a 1 MiB guard, as
D489's program thread has. On a host's stack, a recursion that a Geng
executable survives would fault in the host's guard, or overwrite it on a
thread that has none. There are two ways to get there, and both were built.

**`thread`.** The library starts a thread at init with the D489 stack.
A call stores its job, wakes the thread through a futex and waits for the
answer. The variant `spin` spins for 20,000 `pause`s before it sleeps. The
thread is the only one Boehm knows: init unregisters the host's thread, which
Boehm allows once for its main thread.

**`switch`.** The caller's own thread moves onto the library's stack (mapped
once at init with its guard) for the duration of the call. It moves with
`swapcontext` in the plain build, and with fifteen instructions of x86-64 in
the `asm` build (six pushes, two moves, six pops and a return). Under a
threaded Boehm the thread is registered on the way in, with the library's stack
top as its base, and unregistered on the way out, so at most one thread is ever
registered. A thread that has no signal stack gets one, since a fault on an
exhausted stack cannot be handled on it. A Go thread already has one.

Per call, single caller (`host time`, `gohost time`; ns):

| mode | C: `add1` | C: `applyTwice`, two callbacks | Go: `add1` | Go: `applyTwice` | 8 C threads at once, per call |
|---|---|---|---|---|---|
| no boundary (`direct`: the floor, no D19) | 13 | 18 | | | |
| `thread`, futex | 5,839 | 5,963 | | | 7,873 |
| `thread`, `spin` | 360 | 351 | 374 | 384 | 1,052 |
| `switch`, `swapcontext` | 1,449 | 1,453 | | | 2,755 |
| `switch`, `asm` | 117–121 | 162 | 139 | 250 | 909 |
| `switch`, `asm`, private Boehm (§EM10) | 25 | 69 | 44 | 158 | 574 |

A call that does work costs the same in every mode. `fib 32` took 4–5 ms
and `churn 4000000` 187–194 ms in all of them, the floor included. With
eight threads, D20's lock is the cost, and that is D20 working as decided.

What decides between the two, besides the cost:

- **`fork`.** A child forked after init has no library thread. Under
  `thread` its first call waits forever, and `host fork`'s child was killed
  by its five-second alarm. Under `switch` the child's calls answer. Python's
  `multiprocessing` forked by default on Linux until 3.14.
- **Callbacks.** Under `thread` a host's function runs on the library's
  thread. Go allows that (cgo binds an extra M to a foreign thread), and so
  does Python under `PyGILState_Ensure`. A host whose state belongs to a
  thread, such as Lua, a JNI environment or a UI toolkit, does not allow it.
  Running the callback on the waiting caller instead would cost two more
  handoffs per callback. Under `switch`, a callback made on the library's
  stack **kills a Go host**: `runtime: morestack on g0`. Go records each
  thread's system stack and checks that a callback from C runs on it. The
  fix is to run the callback on the host's own stack, below where the call
  left it (`embed_on_host`), since that stack is idle while Geng runs. With
  that, `gohost check` made 512 callbacks into Go, and Go's collector
  allocated inside them.
- **Spinning.** `spin` makes `thread` a tenth of the futex's cost by burning
  a core on each side for up to 20,000 `pause`s after every call, which a
  host does not expect from a library.

`switch` with `asm` is the one that passes everything. The switch has to be
written once per architecture, as Go's runtime carries one for each of its
own. x86-64 is the only one here.

## EM5 · Handles and exports

The handle table is F4's: a 64-bit handle made of an index and a generation,
in memory from `malloc`. Every minor collection forwards each live entry
(`embed_minor_roots`), and every whole collection pushes the table
(`embed_push_roots`). Releasing a handle twice, using a released one,
passing one never made, and handing a `String` where a `Dict` is expected
answer `GENG_INVALID_HANDLE` or `GENG_TYPE_ERROR`, never a crash. A `Dict`
of 100,000 entries built in the first call was read correctly after every
other test, in both modes and both hosts.

What the generator will have to do that F5 does not say:

- **An export is a root, and its body stays.** The inliner put `add1`,
  `check`, `lookup`, `applyTwice`, `build` and `churn` into `main` and left
  no function. The prototype keeps them by making each one recursive on a
  value no caller passes.
- **`Bool` is a tag.** `GENG_TRUE` is 0 (`core`'s constructors are
  numbered alphabetically), so F2's `bool` row needs a conversion both ways.
  The prototype's first `string_from_utf8` refused every valid string
  because it tested `!valid`.
- **A string from the host is checked.** `string_from_utf8` copies the bytes
  into a young `String` and runs D209's strict check, and anything else is
  `GENG_BAD_UTF8`. F5's `geng_string_from_utf8` had no status for it.
- **A host function is an atomic closure** of arity one holding the host's
  pointer and context, so it costs a minor collection nothing to scan. A
  host function that fails is a crash of the call it was called from.
- **`release` runs as a call.** It writes the table, which only code
  running under the lock may do.

## EM6 · Crashes (D21)

Every crash in the runtime goes through `geng_crash` or `geng_crash_todo`:
the lines naming them are 14 in `geng.c`, 7 in `geng.h`, 2 in `geng_prim.h`,
43 in this program's `program.c` (41 incomplete matches and 2 closure
arities), and 3 in `os`'s rows. Besides those, there is `handle_open`'s
`exit` (D516) and `geng_exit`, which `Os.Env`'s exit row calls.
A library needs one line at the top of the first two, `embed_crash`, which
jumps back to the boundary when a call is running and otherwise falls through
to the executable's behaviour. An exhausted stack is a fault in the guard. The
process-wide handler recognises it by the address and jumps back the same
way. The jump does not save the signal mask, which would cost a system call
on every call. So after a fault the boundary unblocks `SIGSEGV` and `SIGBUS`
itself, since otherwise the next exhausted stack would be the kernel's to
end.

`Debug.todo`'s message and the exhausted stack's both reach
`last_error`, and the call after either answers normally.

**A crash inside the runtime leaves the heap half done.** A recursion that
allocates on every frame finds the guard wherever the frame happens to be,
and sometimes that is inside a minor collection. The prototype marks the
runtime's slow path (`embed_in_runtime`), where both collections start. A
crash inside it marks the library unusable, and every later call answers
`GENG_NOT_INITIALIZED`. Measured with `noreserve` at a 1 MiB stack: the
library became unusable at round 40 of `host crashes 1000`, the same round in
three runs. At 16 MiB, 3,000 rounds passed twice, so the hazard depends on
where the guard falls, not on whether it exists. The fix is
`embed_reserve_check`: the slow path does not start with less than 256 KB of
stack left, and the call becomes an ordinary stack-exhausted crash before
anything is touched. With it, `switch` passed 1,000 rounds at 1 MiB and at
4 MiB, `thread` 300 at 16 MiB, and each `gohost check` 256 more.

**Found on the way, and not the embedding's:** natively, a recursion that
allocates on every frame takes 1.45 s to reach 8,000,000 frames and more than
588 s to reach 16,000,000 (`deepAlloc`, measured through the library;
`deep`, which does not allocate, reaches the 1 GiB guard in 0.41 s). The
arithmetic fits the reservation filling: each frame keeps one young
`String`, 40 bytes with its header, pinned by the stack, and 16,000,000 of
them are more than the nursery's 512 MiB. From then on every allocation is
old and starts a minor collection that scans the whole stack. That is
inferred, not verified. The executable has the same runtime, so D19's crash
on an exhausted stack can take minutes to arrive there too. On the way Boehm
printed `GC Warning: Repeated allocation of very large block` to stderr, which
in a library is the host's stderr (§EM7). It is registered on its own.

## EM7 · Signals

`gohost signals` prints the handlers before and after init. Go installs its
own for every signal (`flags 0x1c000004`, with `SA_ONSTACK`). After init:

- **`SIGSEGV` and `SIGBUS` are the library's**, installed with
  `SA_ONSTACK`. A fault that is not in the library's guard goes to the
  handler that was there before, called with the same arguments. Go's
  nil-pointer panic was recovered after init, and throughout `gohost check`
  beside 256 exhausted stacks.
- **Under a threaded Boehm, `SIGPWR` and `SIGXCPU` are Boehm's**, its
  suspend and restart signals, installed without `SA_ONSTACK`. With at most
  one registered thread Boehm never sends them. But a `SIGPWR` from outside
  reaches whichever thread the kernel picks, and Boehm's handler, finding no
  registered thread, prints `Lookup self failed` and aborts the process. That
  happened in `thread` and in `switch` alike. It also takes those signals from
  a Go program that asked for them with `signal.Notify`.
- **Under a private, single-threaded Boehm, only `SIGSEGV` and `SIGBUS`
  change**, and `gohost sigpwr` survives 20 of them.

Boehm also writes its warnings to stderr, which is the host's. The library
should hand them to `GC_set_warn_proc`, and from there to `last_error`
or nowhere.

## EM8 · Two libraries in one process

`host2` loads `libprobe.so` and `libprobe2.so`, the same program under two
prefixes, and calls each from four threads at once with collections and
crashes. Results:

- **With the runtime's symbols hidden** (`-fvisibility=hidden`, and only the
  exports `default`), both pass in every mode. In `thread` and in `switch`
  with the shared Boehm they share one heap; with private Boehms each has
  its own. Minor collections were 511 and 508 in one run, and 503 and 503 in
  another.
- **With default visibility**, the second library's references to
  `geng_nursery_next`, `geng_alloc_slow` and the rest bind to the first
  library's copies. The run passed, but the second library recorded no
  minor collections at all (992 and 0): one runtime served both, behind two
  locks, which is a data race on the nursery's bump pointer that this run did
  not happen to lose. With two different versions of the runtime it would be
  one library's code against the other's data. Hiding costs nothing measured
  (`add1` 117–121 ns either way, `churn` 189 against 190–194 ms).

So each library carries its own runtime and hides it, and F5's layer 0 is
prefixed with the library's name (`mypkg_init`, `mypkg_release`), as the
prototype's `probe_` and `probe2_` are. The alternative, one shared
`libgeng.so` that every library uses, ties every Geng library in a process to
one runtime version and adds a file to ship.

## EM9 · The toolchain is part of the ABI

The library links devbox's glibc 2.42 and `libgc.so.1` from `/nix/store`:

- a host built by the system's gcc against Ubuntu's glibc 2.39 cannot load it
  (`version 'GLIBC_ABI_GNU2_TLS' not found`, and the same for `libgc` and
  `libpthread`);
- devbox's own `python3` is built against glibc 2.40 and cannot load it either,
  which is why there is no Python host here;
- the Go host loads it because cgo was pointed at devbox's clang, and so at its
  glibc and dynamic loader.

This is what nix gives an executable too, and §NA20 found that a native
program runs outside devbox through its `rpath`. A library is different: it
is loaded into a process whose C library has already been chosen. A library
for others to load has to be built against an old glibc, as Python's
`manylinux` wheels are, and carry its Boehm inside it. §EM10 does the second.
The first is M7's, for the native target's release notes.

## EM10 · Boehm private and single-threaded

Under `switch`, all Geng code runs on one stack, the library's, whichever
thread is on it, and D20 allows only one call at a time. That is the case
Boehm's single-threaded build is for. `embed.py`'s `privategc` compiles
Boehm 8.2.12, the release devbox's Boehm is built from (fetched once and
checked by its SHA-256), as one file with every symbol hidden and without
`GC_THREADS`. The library's stack top becomes the stack's base
(`GC_set_stackbottom`) at init. `geng.c` then needs three edits: its
`GC_THREADS` and `GC_set_markers_count` go, and its `GC_pthread_create`
becomes `pthread_create`.

What it measured, against the shared threaded Boehm:

- **25 ns a call from C and 44 from Go**, where the shared one took 117–121
  and 139. The registration on every call was most of the boundary's cost.
- **Only `SIGSEGV` and `SIGBUS` change** (§EM7), so `SIGPWR` from outside
  is harmless, and no signal belongs to Boehm.
- **No `libgc.so` to find.** `ldd` lists none, and §EM9's second half is
  done.
- **Two libraries keep two heaps**, which never scan each other. Boehm's heap
  is mapped memory, not a data segment.
- Every check passes: `host check`, 1,000 crashes at 1 MiB and at 16 MiB,
  eight threads, `fork`, `gohost check` with 512 callbacks into Go under
  `GOGC=1`, and `host2`.
- Init takes 0.19–0.29 ms, where the shared one took 0.34–0.51 and
  `thread` 0.64–0.69. Resident memory grows by 0.7 MB. Mapped memory grows
  by 1.5 GB: the 1 GiB stack and the nursery's 512 MiB reservation, neither
  of them touched until it is used.

The cost: a second Boehm in a process that already has one, such as a host
using Boehm itself or two Geng libraries, means two heaps, each growing to
about twice its own live data (D520). The executable is unchanged by this. It
keeps the shared, threaded Boehm and D489's thread, since an executable is
never loaded into a process that already exists.

## EM11 · What was not done

- **No Python host**, for §EM9's reason. A Python built against devbox's
  glibc, or a library built against an old one, would allow it. Whether
  Python objects to a callback on a stack it does not know, as Go does, is
  untested; `embed_on_host` avoids the question. *Done the same day: §EM14.*
- **No aarch64 and no Windows.** `asm`'s switch is x86-64 only. Windows has
  fibers for the switch, and a vectored handler for the guard (D19's own
  note).
- **Records and custom types were not exported.** F5's accessors (`Point_x`,
  `Point_new`) are a generator's work over the same handle table. Nothing
  here tests them beyond what `Dict`'s handle does.
- **No generator.** `exports.c` and `probe.h` are hand-written, and so is the
  list of exports.
- **Thread-affine callbacks under `thread`** were not built, since `switch`
  does not need them.
- **`dlclose`** was not tried. The fault handler and Boehm's roots point into
  the library, so it has to be linked `-z nodelete`.

## EM12 · For Gilbert

1. **Where a call runs.** Should every call run on the library's 1 GiB stack
   on the caller's own thread, moved there by a switch written per
   architecture, with a callback run back on the caller's stack? The other
   way is a thread the library owns. *Leaning: the switch. It is 25 ns a call
   against 360 (spinning) or 5,839 (sleeping), a forked child can still call
   it, and a callback runs on the caller's thread. D15's rejection of a
   library thread stands, for these reasons in place of its own (§EM1, item
   3). §NA11's `swapcontext` is amended to a switch by hand.*
2. **Boehm inside the library, single-threaded.** Should each library carry
   its own Boehm, built from the same release, hidden, without threads, with
   the library's stack as its only stack? *Leaning: yes. It is the cheapest
   boundary measured, it leaves the host's signals alone apart from the
   guard's two, and there is nothing to ship beside the `.so`. The executable
   keeps the shared Boehm.*
3. **Names.** Should F5's layer 0 be prefixed with the library's name, and
   every runtime symbol hidden? *Leaning: yes (§EM8).*
4. **A crash that leaves the runtime unusable.** Should a crash inside the
   runtime's slow path make the library answer a status of its own from then
   on, with `last_error` saying why, and should the slow path refuse to start
   with less than 256 KB of stack? *Leaning: yes to both, with a new status,
   `GENG_UNUSABLE`, rather than reusing `GENG_NOT_INITIALIZED`. The reserve
   made it unreachable in every run here, and the status is for what is left
   (a fault in Boehm's own code, say). It is what the keep-the-reason rule
   asks for.*
5. **How a library is declared.** *Leaning: a `native` application with
   `runtime = "host"` (P8's row) and no `main`, whose exports are the
   functions one module exposes, each monomorphic and over F2's types, kept
   whole by the link. Details in step 1 below, since this is the compiler's
   side and nothing here measured it.*
6. **Still no `Task` across the boundary** (D15)? Since §E18 the native
   runtime has a scheduler, so an export that runs a `Task` to completion
   before it answers is buildable. *Leaning: still refused at M3. It brings
   `os` and its `poll` into the host's process, and every question this
   survey asked about signals and threads would come back for it. The
   register keeps it as D15's later extension.*

### EM12.1 · D615–D620: the decisions, 2026-10-08

Gilbert took all six leanings.

- **D615: every call into a library runs on the library's 1 GiB stack, on the
  caller's own thread**, moved there and back by a switch written per
  architecture, and a host's function called back runs on the caller's stack
  (`embed_on_host`). A library owns no thread: D15's rejection stands, for
  §EM4's reasons (`fork`, callbacks on the caller's thread, the cost of a
  call). §NA11's `swapcontext` is replaced by the switch.
- **D616: each library carries its own Boehm**, built from the release
  devbox's is built from, single-threaded and hidden, with the library's
  stack as its only stack. The executable keeps the shared, threaded Boehm
  and D489's thread. *Since D644 (`m3-sweep.md` §SW29) the executable carries its own
  too, threaded, from the same source.*
- **D617: F5's layer 0 is prefixed with the library's name**
  (`mypkg_init`, `mypkg_release`, `mypkg_last_error`), and every symbol of the
  runtime is hidden.
- **D618: a crash inside the runtime's slow path makes the library answer
  `GENG_UNUSABLE` from then on**, with `last_error` saying why, and the slow
  path does not start with less than 256 KB of stack left.
- **D619: a library is a `native` application with `runtime = "host"`** (P8's
  row) and no `main`, whose exports are the functions one module exposes,
  each monomorphic and over F2's types, kept whole by the link.
- **D620: no `Task` crosses the boundary at M3.** D15 stands, and an export
  that runs a `Task` to completion stays its later extension.

## EM13 · The steps, once answered

1. **The compiler's side.** `runtime = "host"` in the manifest and in
   `Core.Whole.Runtime`, and an export list. An export is a root of the
   link, and the inliner keeps its body. D320's gate holds the exports to
   F2's types. A corpus `reject` case for a polymorphic export.
2. **The runtime's side**, in `packages/c-backend/runtime`: `embed_rt.c`'s
   boundary, the reserve, the unusable status, the statics fix (which the
   executable takes too), `GC_set_warn_proc`, and the private Boehm built by
   `geng make` from a vendored copy of the release.
3. **The generator.** `geng make --output=libx.so` writes the exports, the
   header (layers 0, 1 and 2, F5's record and closure shapes) and the
   library, with `-fvisibility=hidden` and `-z nodelete`.
4. **A harness gate.** The corpus's pure cases as exports, called from a C
   host and a Go host, with `GENG_GC_STRESS`, crashes, threads and `fork`,
   and `host2`'s two libraries. `bench/embed`'s checks become its first
   cases.
5. **The native allocating-recursion cliff** (§EM6) is its own register entry
   and is not part of this work.

## EM14 · A Python host, 2026-10-08

§EM9 left Python out, since both Pythons on this machine were built against
an older glibc than the library's. D616 removed what else the library needed
from nix. With Boehm inside it, the library's only dependency is the C
library, so it can be built against the system's glibc. `embed.py`'s `system`
flag does that with `/usr/bin/gcc` (13.3, Ubuntu's glibc 2.39), and the
library, `host.c` and `gohost/` are then all the system's. `ldd` lists the
system's `libc.so.6` and nothing from `/nix/store`. Any host on glibc 2.39 or
newer can load it, which is §EM9's release rule on a small scale.

`pyhost.py` loads it through `ctypes`, the way a Python user with no build
step would. It ran under the system's Python 3.12.3 and under a 3.14.7 from
the nix store, built against glibc 2.42. Everything below held on both:

- **`check`**: every export and status, as `host check` has them. That
  includes a Hangul string, a string that is not UTF-8, a type error,
  `Debug.todo`, the stack exhausted at the full 1 GiB, and the stack
  exhausted while allocating. Callbacks into Python run on the caller's
  thread (`threading.get_ident` inside the callback is the caller's), can
  call `gc.collect()`, can recurse 900 deep in Python, and a call from one
  answers `GENG_REENTRANT`. Python checks nothing about the stack a callback
  runs on, since the callback is on the caller's own stack (D615).
- **`crashes 200`** at 16 MiB: every round `GENG_CRASH`, the heap intact
  after each.
- **`threads 8 5000`**: eight Python threads. `ctypes` lets go of the GIL
  for each call, so the threads meet at D20's lock, and a callback takes the
  GIL back on the caller's thread. That is 40,000 calls and 400 callbacks
  with no wrong answer, in 0.15 s.
- **`fork`**: `multiprocessing`'s `fork` and `spawn` children both answer.
  A forked child inherits the initialized library, and a spawned one loads it
  afresh.
- **`faulthandler`**: with `-X faulthandler`, a fault in Python's own code
  after init still prints `Fatal Python error: Segmentation fault`, and the
  process ends by `SIGSEGV`. The library's handler hands the fault on to
  Python's.
- **`two`**: `libprobe` and `libprobe2` from six Python threads, three on
  each, with collections and crashes.

What a call costs (ns), against `ctypes`'s own cost for calling libc's
`labs`:

| | 3.12 | 3.14 |
|---|---|---|
| `labs`, one argument | 188 | 268 |
| `add1`, two arguments, one by reference | 386 | 508 |
| `applyTwice`, two callbacks into Python | 1,142 | 1,491 |

Most of a call from Python is `ctypes`. The boundary itself is the 26 ns
`host time` measures against the same library. A Python binding that has to
be fast is a C extension, which the generator could write as it writes the
header. At M3 it does not need to.

**One finding for the generator.** A callback that raises a Python
exception does not fail the call. `ctypes` prints the traceback and returns
0 from the C function, which is `GENG_OK`, with the answer never written:
`applyTwice` answered `(GENG_OK, 0)`. A Python binding must wrap every
function it hands in so that an exception is the callback's failure,
`GENG_CRASH`, as a callback's failure is. Otherwise a host's bug is a wrong
answer, not a crash.

The gcc build is the same C under another compiler. `churn 4000000` took
0.223 s where clang's took 0.188, as `m3-native.md` §NA32 found gcc slower
elsewhere. A call costs the same: 26 ns from C and 45 from Go.

## EM15 · Step 1 built: the compiler's side (D621–D623)

Built 2026-10-08: §EM13's first step. A `native` application can say
`runtime = "host"`, and `geng make Lib --output=libx.so` then checks,
lowers and links the library. It stops after the link with `A NATIVE LIBRARY
IS NOT BUILT YET`, since writing the `.so` and its header is step 3.
Nothing in the runtime moved.

### D621 · `host` is a platform of its own, down to the wire

`Compiler.Runtime.toPlatform` answers `Platform.Host` for `host`. It does not
answer `Common`, the way `beam` and `os` are told `node`. That was the other
way, and it would have touched less, but the backend answers a `host` build
differently in three places: its roots, the gate on them, and Low's entry. A
`common` build has no roots but a `main`, and that is what a `js` build of a
library for JavaScript is. So the name runs the whole way:

- `compiler-common`: `Compiler.Platform.Host`, and `Runtime.built` ends in
  `host`. `builtNames` reads "any, browser, node, beam, os and host", which no
  recording quoted.
- The fork's `Gren.Platform.Host`, binary code 3, and `Core.Whole.Host`.
- The wire's `RUNTIME_HOST = 3`. It is a value no earlier writer wrote, so
  the schema stays version 7, as D544's tag 16 kept it. `Geng.Core.V7` is
  regenerated, and `Geng.Core` and both readers carry it.
- `geng run` of a `host` project answers `NOT AN APPLICATION`, as it does for
  `any`.

`runtimesFor "native"` already listed `host`, and `js`'s row does not, so a
`js` application that says `host` is refused at its manifest by the table
D405 wrote.

### D622 · A library is one module, rooted at what it exposes

`Generate.coreRoots` roots the exposed values of the module a `host` build
names, as it roots every named module's on the `beam` (D399). `Make.hostBuild`
refuses three things before anything is emitted:

- **Two modules**: `A LIBRARY IS ONE MODULE`. Two would be two sets of names
  in one header, with nothing to say which module a name came from. D619
  says one module.
- **A module that exposes no value**: `NOTHING TO EXPORT`, as
  `beam-nothing-to-call` is refused on the `beam`.
- **A `main`**, which `Nitpick.Main` refuses at the `main` itself, as `MAIN
  IN A LIBRARY`. That comes from a new answer of `Core.Lower.Module.mainOf`,
  `MainOnHost`. A `main` with a good `os` type is refused by what it is, not
  as a type nothing runs, which is what `common`'s `BAD MAIN TYPE` would
  have said, with an empty list of types it knows.

**An export is kept whole by being a root.** §EM5's prototype made each
export recursive on a value no caller passes, because the inliner put them
into `main` and the link left no function behind. The inliner was never the
problem. Rooted, the link keeps the binding, whatever the passes inlined
into other callers. The survey's six exports, written plainly in a `host`
module (`add1`, `fib`, `greet`, `applyTwice`, a `Dict` constant `table`, and
`lookup` answering a `Maybe`), each came out of `packages/c-backend` as a C
function or a static slot of its own, with the C signature its type gives:
`int32_t g_app__Lib__add1(void *, int32_t)`,
`void *g_app__Lib__lookup(void *, void *, void *)`, and
`void *g_app__Lib__table(void)` for the constant.

`Geng.C.Build.link` reads the program file's runtime and answers a `Linked`:
the program, and whether it is a library. `Low.lower` takes that, and a
library's entry is `EntryLibrary`, the C names of its exports. `Print` writes
no `main()` for it, and its `noEntry` says why, which is what
`Terminal.Native` refuses on. The spike's value roots (`--root=Main.answer`)
are `library = False` and print as before.

### D623 · What may cross: one type, and nothing that needs a scheduler

`Generate.checkRoots` asks a `host` build's roots their declared types, from
the front end's Core, as it asks a `beam` build's about constraints (D400).
An export is refused, by name and with every reason it has, when its type
holds:

- **a type variable**, an open record's row among them. F2 gives each type
  one C shape, and a variable has none. A constrained variable is named once,
  with its classes.
- **a `Task`, a `Source` or a `Process.Id`**, anywhere in the type: an
  argument's, a field's, or the answer. A library runs no scheduler (D15,
  D620), so none of the three is a value anything in it can use.

Everything else crosses: a scalar by value, and the rest as a handle (F2's C
column). That includes a function, a record, a `Dict`, a `Maybe` and a
constant. The question is put to the type as written. A custom type whose
constructor holds a `Task` passes, because what it holds is reached only
through the accessors step 3's generator writes, and that generator decides
what each one may hand out.

- **a refinement on anything the host gives** (Dnene69, 2026-11-23): an
  argument's predicate, a callback's answer's, or a record whose alias is
  refined (TO17), anywhere the host supplies it. Nothing checks a host's
  value against a predicate, so `pick : (i : Int where 0 <= i && i < 3) ->
  Int` read past its table at `-1` and ended the host at `2000000000`
  (review-2026-11-21 N3). A record crosses as a handle an export made, but
  one answering the same record unrefined is a handle of the same type. A
  refined answer crosses, since it is Geng's to keep and the refinement
  checker holds it to it.

The report is `EXPORT DOES NOT CROSS`:

```
    Main.firstField: the type variable r
    Main.identity: the type variable a
    Main.later: a Task
    Main.sumAll: the type variable a, constrained by Num
```

### Dnene69 · A host's value is never refined

The review offered two fixes: refuse a refinement where the host gives a
value, or have each export's C evaluate the predicate and answer a status.
Refusing is D869's answer for the boundary the other way, an extern's
signature, and it leaves nothing on the C side to get wrong; an author who
wants the check writes it, taking the plain type and answering a `Maybe` or
a `Result`, which the report suggests. Evaluating predicates in C stays open
if a library needs it.

### What holds it

- `reject/host-export-refined`: an argument, `Nat`, a callback's answer and
  a refined record alias refused, a refined answer and the tested wrapper
  crossing.
- `reject/host-export-does-not-cross`, `reject/host-main` and
  `reject/host-nothing-to-export`, recorded on `geng-hs`. Every fork target
  refuses them, and stock skips them on `toolchain-core`. `harness/run.py`'s
  manifest gives a `host` project the tree's packages and no platform
  package, since `host` reaches `any` alone.
- `A LIBRARY IS ONE MODULE` has no case, because a case names one root
  module. It was run by hand.
- The fork's 419 tests, and the gates listed in the commit.


## EM16 · Step 2 built: the runtime's side (D624–D626)

Built 2026-10-08: §EM13's second step. The boundary the survey prototyped is
now the runtime's own, in `packages/c-backend/runtime`, and Boehm's source is
vendored beside it. Nothing writes a library yet: `geng make` still stops at
`A NATIVE LIBRARY IS NOT BUILT YET`, and writing the exports, the header and
the `.so` is step 3. So the prototype's library is what was built against it.
`bench/embed/embed.py so runtime` compiles `lib/`'s program and the
hand-written `exports.c` against the runtime's files as they are, with no edit
made to `geng.c`, and every host's check passes (below).

### D624 · The boundary is `geng_embed.c`, compiled into a library only

`geng_embed.c` and `geng_embed.h` sit beside `geng.c`. A library is the
runtime compiled with `-DGENG_LIBRARY=name`, which prefixes every name a host
sees (D617): `-DGENG_LIBRARY=probe` makes `probe_init`. An executable never
compiles `geng_embed.c`, and for it `geng.c` is what it was, apart from the
statics fix below. Under `GENG_LIBRARY`, `geng.c`:

- leaves out `GC_THREADS`, D489's program thread and `geng_main`, and has
  `geng_library_start` in their place, which starts Boehm and the nursery with
  the library's stack as the only stack (D616);
- tells the boundary of every crash: `geng_crash`, `geng_crash_todo`, and
  `handle_open`'s, which in an executable prints and exits (D516);
- marks the slow path, `geng_alloc_slow` and the old allocation under it,
  as runtime code (`SLOW_ENTER`, `SLOW_LEAVE`), which D618's reserve and
  unusable status read;
- forwards the handle table in each minor collection, and pushes it for each
  whole collection;
- refuses `GENG_NO_NURSERY`, which measures the executable.

`geng_embed.c` is the survey's `switch` mode with `asm` and `privategc`, and
none of the others. It holds:

- the switch, x86-64 only (`#error` elsewhere, since D615 writes one per
  architecture);
- D20's lock, with `GENG_REENTRANT` for a call from a host function that a
  call called back;
- D21's jump, the fault handler, and the 256 KB reserve;
- `GENG_UNUSABLE`;
- the handle table;
- the layer-0 functions: `init`, `last_error`, `release`,
  `string_from_utf8` and `string_to_utf8`.

`GENG_EMBED_PROBES` adds `collect`, `stats` and `crash_in_runtime` for a
harness. A library a person builds will not have them.

Six smaller things were settled while writing it:

- **`GENG_UNUSABLE` is the eighth status**, after the seven the survey's hosts
  numbered, so their numbers do not move. Once it has been answered, `init`
  answers it too. `last_error` keeps the crash that caused it, prefixed with
  "the library is unusable, since this crash came inside its runtime and left
  its heap half done".
- **`release` answers a status**, which F5's `void` did not. A handle
  released twice is `GENG_INVALID_HANDLE`, as §EM5 measured, and `release`
  runs as a call, so it can also be `GENG_REENTRANT` or `GENG_UNUSABLE`.
- **`GENG_TRUE` and `GENG_FALSE` are the program's**, and `geng_embed.c` is
  compiled apart from the program, as a row's C is. It reads them through
  `geng.h`'s `geng_true` and `geng_false`, so the UTF-8 check on a string
  handed in is `geng_prim.h`'s own.
- **Boehm's warnings go nowhere.** They would be written to the host's
  stderr, and `last_error` is for the call that failed, not for a call that
  succeeded with a warning (§EM7).
- **The statics fix is the executable's too** (§EM3). The nursery scans the
  writable segments of the object that holds `geng_nursery_next`, where it
  scanned the first object `dl_iterate_phdr` reported. In an executable these
  are the same object.
- **`GENG_EMBED_STACK`** sets the stack in bytes, for a harness's crash tests,
  and is 1 GiB unless set. A value below 1 MiB is ignored.

### D625 · Init runs its own work on the library's stack

`init` maps the stack and installs the fault handler. Then it runs Boehm's
start and the nursery's on the library's stack, as a call, behind the lock.
So a failure in either, such as running out of memory or getting no
reservation for the nursery, answers `GENG_CRASH` with the reason in
`last_error`, where the prototype's `geng_crash` would have exited the host.
That leaves the runtime half started, so every later call answers
`GENG_UNUSABLE`. A stack that cannot be mapped answers `GENG_CRASH` and
leaves nothing behind.

**Found while doing it: the stack's bottom has to be set before `GC_INIT`.**
On the library's stack, `GC_INIT` took the process's main stack as its one
stack. Its first collection, inside `GC_INIT`, then scanned from the library's
stack up to the bottom of the host's, and faulted in the unmapped memory
between the two (`GC_push_all_eager`, under `GC_init`). The prototype called
`GC_INIT` on the host's stack, which is why it had not seen this. Boehm's
`GC_init` leaves a bottom that is already set alone (`misc.c`), so
`geng_library_start` sets it first.

### D626 · Boehm 8.2.12 is vendored, as the release less what compiles to nothing

`packages/c-backend/boehm` holds the release devbox's Boehm is built from:

- **22 `.c` files**: the ones `extra/gc.c` includes that compile to anything
  in a single-threaded build for Linux;
- **18 headers**: the ones those include, under `include/gc/` so that the
  runtime's `<gc/gc_mark.h>` finds them;
- **the release's `README.QUICK`**, for its notices.

Every one of those is unmodified. The release's `extra/gc.c` is replaced by
`geng_gc.c`, which says it is not the release's. It includes the same files
in the same order, less the nine that compile to nothing:

- the thread files: `pthread_support.c`, `pthread_stop_world.c`,
  `pthread_start.c`, `specific.c` and `thread_local_alloc.c`;
- `darwin_stop_world.c` and `win32_threads.c`;
- `gc_dlopen.c` and `checksums.c`.

`geng_gc.c` refuses `GC_THREADS`. Compiled by gcc 13 at `-O2 -fPIC
-fvisibility=hidden`, it and the release's `extra/gc.c` give objects with the
same 799 symbols and the same text, data and bss: 106,746, 804 and 250,176
bytes. The compile takes 1.3 s.

It is 1.35 MB of source. Carrying it in the compiler, as `Geng.C.Runtime`
carries the runtime (D389), would add about a third to the front end's 4.25 MB
bundle. That is step 3's choice, since step 3 is where `geng make` first
compiles it.

### What it measured

`embed.py so runtime` was built by devbox's clang, and `so runtime system` by
the system's gcc 13 against glibc 2.39. All runs used a 16 MiB stack unless
noted, and each was capped by `systemd-run` at 8 GB.

| host | check | result |
|---|---|---|
| C | `check` | ok: 6 minor and 3 whole collections, 7 handles live |
| C | `crashes 1000`, at 16, 4 and 1 MiB | ok, 0 failed |
| C | `threads 8 20000` | ok, 607 ns a call |
| C | `time` | `add1` 25 ns, `applyTwice` with a host function 58 ns, `fib 32` 4 ms, `churn 4000000` 189 ms |
| C | `fork` | the child's calls answered |
| C | `unusable` (new) | `crash_in_runtime` answers `GENG_UNUSABLE`, and so do `add1`, `release` and `init` after it, with `last_error` kept |
| Go | `check` | ok: 512 callbacks into Go, 637 minor and 18 whole collections |
| Go | `sigpwr`, `time` | survived; `add1` 42 ns, `applyTwice` 149 ns |
| C, two libraries | `host2` | ok: 503 and 503 minor collections, one apart from the other |
| Python 3.12, system gcc | `check`, `crashes 200`, `threads 8 5000`, `fork` (fork and spawn), `faulthandler` | all ok; `add1` 393 ns, of which `ctypes` is 186 |
| C, Go, `stress` (`GENG_GC_STRESS=1000`) | `check`, `crashes 200`, `threads 8 2000`, `unusable`; `gohost check` | all ok; 2,970 minor and 745 whole collections in `check` |

The library built by the system's gcc links only libc and libm (`ldd`).
Devbox's links glibc 2.42, as §EM9 found. The only dynamic symbols either
defines are the `probe_` names. Both compilers compile `geng_embed.c` and
`geng.c` under `GENG_LIBRARY` with no warning at `-Wall -Wextra`. These are
the private-Boehm prototype's figures again (§EM4, §EM14), so the runtime's
boundary costs what the prototype's did.

**The reserve was not what kept the private Boehm usable.** Built without it
(`runtime noreserve`), the library passed 1,000 rounds at 1 MiB and at 4 MiB,
and so did the prototype's `privategc noreserve`. Only the shared, threaded
Boehm reached the unusable state, at round 40 at 1 MiB, as §EM6 measured.
§EM6 measured that run against the shared Boehm, and its finding stands for
that build. D618 keeps the reserve all the same, since a fault inside a
collection is still possible wherever the guard falls. Because no run reached
the unusable state by itself, `crash_in_runtime` tests it directly.

### What holds it

- **The executable's runtime is held by every gate.** The statics fix and the
  hooks, which an executable compiles out, run under `native`, `run`'s
  native targets (`geng-c-gc` among them), `cache` and `suites`. The runtime
  is re-embedded in `Geng.C.Runtime`, which carries `geng.c` and the files it
  had before, and not `geng_embed.c` or Boehm. Those are step 3's to carry.
- **The library's runtime has no gate yet**, since step 4 is the gate. It
  is held by `bench/embed`'s `runtime` mode, by hand, as the table above
  records.


## EM17 · Step 3, first part: the generator (D627–D629)

Built 2026-10-08. `geng make Lib --output=libgen.so` on a `runtime = "host"`
project now writes `libgen.so` and `gen.h` beside it. The header has layer 0
and F5's layer 1, and a host function type for each function an export takes
(F5's "one closure"). Nothing in the library is written by hand. A value that is
not a number, a `Bool` or an enumeration crosses as a handle the host can hold,
release and hand back, but cannot look inside: F5's record accessors, layer 2's
`geng_call`, and anything for a custom type, a `Maybe` or an `Array` are not
built, for the questions in §EM17.4.
§EM18 builds them, from D630–D633.

### D627 · Boehm's source is carried in the compiler, compressed

Gilbert's choice, 2026-10-08, from four: carry it compressed, fetch the release
the first time a library is built, make it a package, or install it beside the
compiler. Carrying it keeps D389's reason for carrying the runtime: one
compiler, no network, no files to find. It is the only one of the four with no
new way to fail. He noted it may be revisited.

`harness/native.py --embed` writes `Geng.C.Runtime.boehm`: every file under
`packages/c-backend/boehm/` but our `README.md`, each its path and then its
text after a NUL, gzipped at level 9 with no name or time in its header, in
base64. The 42 files' 1.35 MB is 0.45 MB as written. The same run writes
`Runtime.library`, `geng_embed.h` and `geng_embed.c`, as strings beside the
runtime's four. Measured:

| | |
|---|---|
| the front end's bundle | 4.81 MB, from 4.26 (+13%) |
| decoding the base64, in Geng, during a library build | 74 ms of a 7.4 s build (node's `--cpu-prof`) |
| Boehm's compile, devbox clang at `-O2 -g` | 1.25 s |
| the library's own compile and link | 0.77 s |

Two things found doing it:

- **`boehmSources` is a function of `{}`, not a value.** As a top-level
  `Task`, its base64 decode ran each time the compiler started, for every
  command. The first decoder, which built its bytes with `Array.pushLast`, was
  quadratic and still running after two minutes. The one built decodes byte
  `i` from its group of four sextets by `Array.map`.
- **`Stream.readBytesAsString` reads one chunk**, not the stream. The
  decompressed bundle stopped inside `allchblk.c`, the second file. The build
  reads to the end with `Stream.readUntilClosed`.

### D628 · What each export is, and how it crosses

`Low` describes the boundary and `Print` writes it, from `Low.Library` alone,
since `Print` reads no Core type (§NA21). For each root, `Low.lower` synthesizes
a Core binding beside it, `name$export = \geng$0 .. geng$n -> name geng$0 ..
geng$n`, with as many arguments as the type has arrows, and lowers it as it
lowers any binding. So an export written point-free (`plus = (+)`), or one
answering a function, is called by the same C as any other, and the C wrapper
takes the type's arguments whatever arity the export was written at. A root
that is not a function is called through its constant's slot.

How a value crosses (F2's C column), as `Low.Cross`:

| Geng | C | |
|---|---|---|
| `Int`, `Char` | `int32_t` | |
| `UInt32`, `Int64`, `UInt64`, `Int16`, `UInt16`, `Int8`, `UInt8` | the C type of the same name | |
| `Float`, `Float32` | `double`, `float` | |
| `Bool` | `bool` | |
| a type whose constructors have no fields (`Order`, a user's `Color`) | its tag, an `int32_t`: the header has `typedef int32_t gen_Color` and `gen_Color_Red = 0` | a tag the type has not got is `GENG_TYPE_ERROR`, before the call is entered |
| `{}` | nothing: no argument, and no answer | |
| everything else | a `geng_handle` | |

**Every handle has a type, which `geng_embed_handle_get` checks.** `String` is
type 1, the runtime's own, and every other type numbers from 2 by its first
mention, the exports' types and then the host functions'. Two types are one
when they spell the same with every name qualified. A `Dict` handed where a
`Shape` is asked for is `GENG_TYPE_ERROR`.

**A host function is made for each function type an export takes.** `(Int ->
Bool) -> Int -> Int` gives the header

```c
typedef geng_status (*gen_fn1_Int_Bool)(void *ctx, int32_t a0, bool *out);
geng_status gen_fn1_Int_Bool_new(gen_fn1_Int_Bool f, void *ctx, geng_handle *out);
```

The closure it makes is a `Low` closure, not a C one. `Low.hostFnMaker` writes
a function of two `I8`s, the host's function and its context, that answers a
closure capturing both. The closure's code calls `geng_host_fn1_Int_Bool_call`,
which `Print` writes in C: it runs the host's function on the host's stack
(D615), answers its result as Geng's, and turns a failed status into a crash of
the call it came from. Being a `Low` closure, it has its `geng_info` and its
partial-application makers. So Geng code may apply a host function of three
arguments to one, which a hand-written C closure would not have allowed. The
closure captures only scalars, so it is allocated atomic.

A type is spelled in a C name with every name's arguments after it, a function
as `fn` and its number of arguments, then them and its answer, and a record as
`rec` and its number of fields, then each field and its type. A name is bare
when it is `core`'s or the library's own module's, and has its module before
it otherwise. Each part's arguments are counted, so the spelling reads back
one way: `(Int -> Int) -> Int` is `fn1_fn1_Int_Int_Int`.

Each export is a struct of its arguments and answer, a job, and the function
the header names. The function checks enumeration tags, hands the job to
`geng_embed_enter`, and copies the answer out when the status is `GENG_OK`. The
job reads each handle and calls the wrapper. All of it names itself with
`GENG_EXPORT`, so `program.c` does not depend on the library's name, which only
the compile's `-DGENG_LIBRARY` and the header carry.

Smaller rules settled while writing it:

- **A handle handed to a host function is the host's to release**, like every
  handle. One it answers is read and stays its own. A host function cannot call
  into the library (D20: `GENG_REENTRANT`), so it cannot read a `String` it is
  handed, or make one. It can only pass a handle through, or answer one it
  made before the call. That is D20 as written, and §EM17.4 asks about it.
- **An export named like layer 0** (`init`, `shutdown`, `last_error`,
  `release`, `call`, `string_from_utf8`, `string_to_utf8`, `bytes_from`,
  `collect`, `stats`, `crash_in_runtime`) would have the same C name as one of
  its functions. The build refuses it, naming each.
- **Two libraries' headers in one host** share `geng_status` and `geng_handle`
  under one guard, `GENG_STATUS_DEFINED`, since they are the same in every
  library. Everything else in a header carries its library's name.

### D629 · The library's name, and its build

**The name is `--output`'s file name, less a leading `lib` and everything from
its first dot.** `libgen.so` builds `gen`, whose functions are `gen_init` and
the rest, and the header is `gen.h` beside it. The name has to be a C
identifier, since every symbol starts with it. `lib9x.so` is refused as `THAT IS
NOT A LIBRARY'S NAME`, with the rule. Putting the name in the manifest was the
other way. It would be one more key for one value, which the output already
says, and which C's convention of `lib<name>.so` names anyway.

**The build** writes `program.c`, the runtime's four files and the boundary's
two, and Boehm's 42 files under `boehm/`. Then it compiles in two steps:

1. **Boehm, on its own**, with the release's flags for a library (`-c -fPIC
   -fvisibility=hidden -I boehm/include/gc`) and none of the program's, since it
   is the release's C and not the backend's (D626).
2. **The library**, with D490's flags, then `-fPIC -shared
   -fvisibility=hidden -Wl,-z,nodelete -DGENG_LIBRARY=<name>`, and Boehm's
   object. Boehm's headers come ahead of anything in `GENG_CFLAGS`, so that a
   machine's own Boehm is not the one compiled against. Nothing is linked but
   libc and libm: no `-lgc` and no `-lpthread`.

`--debug-info` keeps the directory and compiles both with `-g`, as for an
executable (D512).

### What it measured

`bench/embed/embed.py generated [system]` builds `bench/embed/generated/`'s
module with `geng make` alone, with `GENG_CC` as the compiler and no
`GENG_CFLAGS`. Its 24 exports cover every row of D628's table, a point-free
one, a constant `Dict`, a constant record, a user enumeration, a custom type
with fields and three host function types. Then it builds two hosts against
`gen.h`:

- `generated/host.c`, in C, at `-Wall -Wextra -Werror`, calls every export and
  meets every status. That includes a host function that fails (`GENG_CRASH`,
  with `last_error` naming its type), one that calls back in
  (`GENG_REENTRANT`), and handles of the wrong type, released twice, and handed
  to a host function and released by the host.
- `generated/gohost/`, in Go, runs 32 goroutines on as many threads for 64,000
  rounds of `add1`, `greet`, `applyTwice` with a Go function, `table`, `lookup`
  and `isEven`, releasing every handle, with `runtime.GC` in a loop beside them.

| build | `host` | `gohost` |
|---|---|---|
| devbox clang 21, glibc 2.42 | ok | ok: 128,000 callbacks into Go, 0.7 s |
| `system`: gcc 13, glibc 2.39, 218 KB, links libc and libm only | ok | ok |

The system build was also loaded by the system's Python 3.12 through `ctypes`:
`add1`, `applyTwice` with a Python function, and `greet` answered. Called in a
loop from C, `add1` costs 24–27 ns and `applyTwice` with a C host function 60
ns, the prototype's 25 and 58 (§EM16), so generating the boundary cost nothing.

### What holds it

`bench/embed generated`, by hand, as the table above records. Step 4 is the
gate, and `generated/`'s hosts are where its cases start. The executable's path
through `Terminal.Native` is changed only by `compile` being split into its
flags and `cc`, and every gate that builds a native program holds it. The
carried runtime is held by `native`'s check, which now covers the boundary and
Boehm too.

### EM17.4 · What waits on Gilbert

The handles above can be held, released and handed back. Looking inside one
needs a shape for each kind of value, and F5 has given one only for a record
and a closure. Four questions, each with a recommendation:

1. **A record's name.** F5's example is `mypkg_Point_new` and `mypkg_Point_x`.
   Core keeps no type alias (they are gone by the type check), so the
   generator sees `{ x : Int, y : Float }`, which spells as
   `rec2_x_Int_y_Float`. There are three ways to get `Point` back:
   - carry each export's alias names into Core, for the generator alone (a
     wire change, at v7 an addition);
   - spell the record structurally;
   - accessors only for a custom type, so that an export wanting a named
     shape wraps its record in one.

   **Recommended:** carry the alias names. A header is read by people, and
   `rec2_x_Int_y_Float_new` is the generator's convenience, not theirs.
2. **A custom type's shape**, which F5 does not give. `gen_Shape_tag`, and per
   constructor a maker and its fields' readers, `gen_Shape_Circle_new(double,
   geng_handle *)` and `gen_Shape_Circle_0(geng_handle, double *)`, with a
   constructor whose one field is a record (D443's case) read by field name.
   `Maybe` and `Result` would be this rule with nothing special. **Recommended**,
   since it is the BEAM's rule (D367) said in C.
3. **Layer 2's `geng_call`**, F5's call of a Geng closure the host holds,
   takes every argument as a handle. So an `Int` would need a handle of its
   own, which nothing makes. **Recommended:** instead, a typed caller per
   function type an export answers, `gen_fn1_Int_Int_call(geng_handle f,
   int32_t a0, int32_t *out)`, the mirror of the host function's `_new`.
4. **A host function that reads what it is handed.** Under D20, a host function
   cannot call `string_to_utf8` on the `String` it is handed, so it can only
   pass the handle through. **Recommended:** let layer 0's reads, and a typed
   caller's reads of a value, run from inside a host function, since they
   allocate nothing that could move what the call is holding. A call that
   computes would still be `GENG_REENTRANT`.

Until they are decided the handles are opaque, which nothing built depends on.

### EM17.5 · D630–D633: the decisions, 2026-10-08

Gilbert took all four recommendations.

- **D630: a record that crosses is named by its alias.** Each module's Core
  carries the type aliases it declares whose body is a closed record, and
  the types it exposes with their constructors, both pure additions to v7's
  `Module`. The generator names a record by the alias whose body it is, the
  library's own module's first. A record no alias names is spelled
  structurally, as D628 spells it.
- **D631: a custom type's shape is F5's record rule said for each
  constructor**: `gen_Shape_tag`, and per constructor a maker,
  `gen_Shape_Circle_new`, and a reader per field, `gen_Shape_Circle_0`, a
  flat constructor's (D443) by its record's field names. `Maybe` and
  `Result` take the rule with nothing special. Only a type whose module
  exposes its constructors has a shape; any other stays an opaque handle.
- **D632: a function type that crosses has a typed caller**,
  `gen_fn1_Int_Int_call(geng_handle f, int32_t a0, int32_t *out)`, beside
  its host function's `_new`, instead of layer 2's `geng_call` over handles.
- **D633: a read runs from inside a host function.** `string_to_utf8`, a
  tag and a field's reader allocate nothing that could move what the
  suspended call holds, so they run on the host's stack while the call is
  waiting on it, as `release` does. A call that computes or allocates, a
  maker, a caller or `string_from_utf8`, is still `GENG_REENTRANT`.

## EM18 · Step 3, second part: looking inside a handle (D630–D633)

Built 2026-10-08, from §EM17.5's decisions. A host can now make and read the
values the exports take and answer, and call the functions they answer. For
each type that crosses as a handle, other than `String`, the header has a
section:

- **a record**: `gen_Point_new` taking each field, in Core's alphabetical
  order, and a reader per field, `gen_Point_x(geng_handle v, int32_t *out)`;
- **a custom type whose module exposes its constructors**: its tags as
  constants (`gen_Item_Named = 0`), `gen_Item_tag`, and per constructor a
  maker, `gen_Item_Plain_new`, and a reader per field, `gen_Item_Plain_0`, or
  `gen_Item_Named_label` for a flat constructor (D443), whose record's fields
  are its own. A reader handed another constructor's value answers
  `GENG_TYPE_ERROR`;
- **a function type**: the host function's typedef and `_new`, as §EM17 had
  them for a function an export takes, and a caller, `gen_fn1_Int_Int_call`;
- **anything else**, `Dict`, `Array`, a type whose module keeps its
  constructors to itself: nothing, and one comment names them as handles a
  host holds and cannot look inside.

`Maybe Int` is `gen_Maybe_Int_tag`, `gen_Maybe_Int_Just_new` and
`gen_Maybe_Int_Just_0`, with nothing written for `Maybe`. A field that is the
empty record is neither a maker's parameter nor read. A parameter in the
header has its field's name, with `_` after one that C or the header would read
as something else (`int`, `out`), and a positional one is `a0`.

### Which types, numbered how

The types that cross are found breadth first from the exports' types in order:
a function's arguments and answer, a record's fields and an open custom type's
constructors' fields cross too. `Maybe (Int -> Int)` in a record's field brings
`Int -> Int` with it, and so a caller and a host function type, which no export
mentions on its own. Handle types are numbered from 2 in that order, so the
numbers §EM17 gave are not kept, which nothing holds a host to. Two records of
one shape are one type, as they are to Geng.

### D630 · Aliases in Core

Core expands every alias, so `Core.Module` gains `aliases`, wire field 17 at
v7, a pure addition as `inline` was: each alias a module declares whose body,
lowered, is a closed record with a field, its parameters and its body, sorted by
name. The Haskell lowering writes it, `Core.Wire` in both languages reads and
writes it, refusing an alias named in another module or one out of order, the
dump prints it as a section, `v7.proto` and the generated `V7.geng` carry it,
and `Link.Program` gathers every module's. No pass reads it.

A record is named by the first alias whose body it is an instance of, the
library's own module's first and then the others in link order. An alias with
parameters is matched one way, so `Pair String` names `{ first : String,
second : String }` as `gen_Pair_String`. An alias with a parameter its body
does not use cannot be recovered from the record and names nothing. Where two
aliases have one body, the first by name names the type, since it is one C type
either way. A record no alias names is spelled as §EM17 spelled it,
`rec3_add_fn1_Int_Int_name_String_twice_Maybe_fn1_Int_Int`.

### D631 · Which custom types a host may look inside

Whether a module exposes a type's constructors was already Core's to say,
`DataDecl.transparency` (`core.md`, `classes.md` §2.5), but the lowering wrote
`Transparent` for every type. It now writes `Abstract` for a type exposed
without its constructors, which is `Canonicalize`'s own `isAbstract`, and a
type not exposed at all stays `Transparent`, as that function has it. No pass
read the field, and the C backend now does. So `bench/embed`'s `Shape`,
exposed as `Shape`, is opaque, and its `Item`, exposed as `Item(..)`, is not.

### D632 · Callers

Every function type that crosses gets a caller as well as a `_new`, whichever
way it crosses, since a handle a host made with `_new` and one a Geng function
answered are of one type: `gen_fn1_Int_Int_call` on a host function's handle
calls the host function back, through Geng.

### D633 · Reads from inside a host function

`geng_embed_read` is `geng_embed_enter` for a job that allocates nothing: from
inside a host function, which is the only time a thread holding the lock runs
host code, it runs the job there and then on the host's stack, and from
anywhere else it enters as any job does. `string_to_utf8`, each tag and each
field's reader use it, and so does `release`, which writes only the handle
table, `malloc`'s, and was not among the decision's reads but is one by its
rule. A reader that answers a handle makes one in the table, which a minor
collection forwards like every other. The lent bytes of `string_to_utf8` called
from a host function last until the host function returns. A maker, a caller
and `string_from_utf8` allocate, and are still `GENG_REENTRANT` there.

### How it is built

Nothing that reads a value's layout is written in C. For each gate `Low`
synthesizes a Core binding in the library's module, named `geng$host$` and the
gate's name, which no Geng name can be, and lowers it as it lowers any binding:
a maker is `\x y -> { x = x, y = y }` or a constructor applied, a record's
reader `\v -> v.x`, a constructor's reader a `case` with one arm and an
`Unreachable` fallback, the tag a `case` answering each constructor's tag, and
a caller `\f a0 -> f a0`. `Print` writes the job around each, checking the
tag with the tag's own function before a constructor's reader runs. Built with
`-O2`, the readers are the loads they should be: `gen_Item_Plain_0`'s Geng half
is a switch on the tag and one field read.

The refusal of a name a host could not tell apart now covers every name the
header has, not only an export against layer 0. A record with a field `new`
is refused, since `gen_Box_new` would be its maker and its reader:

```
  Box_new: Box's Box_new, which makes one; Box's Box_new, which reads its new
```

### What it measured

`bench/embed generated`'s module gains the alias `Point` and `Pair a`, an open
`Item` with a flat constructor, a positional one and a nullary one, an export
answering a record of two functions and a `Maybe` of one, and `measure`, which
hands a host function a `String`. `host.c` checks every gate the header has
and every status they answer, including a reader of the wrong constructor, a
maker handed a handle of the wrong type, a caller handed a host function's
handle, one that fails, and two host functions that read, and release, what
they are handed from inside the call while a maker there is `GENG_REENTRANT`.
`gohost`'s 32 goroutines add a `Maybe`'s tag and field, a flat constructor's
field, a maker, a record's function called, and a Go host function that reads
its `String`, with `runtime.GC` beside them.

| build | `host` | `gohost`, 64,000 rounds |
|---|---|---|
| devbox clang 21, glibc 2.42 | ok | ok: 256,000 callbacks into Go, 3.0 s |
| `system`: gcc 13, glibc 2.39, 250 KB (§EM17's 218 KB with 24 exports) | ok | ok |

Called in a loop from C, devbox clang, three runs:

| call | ns |
|---|---|
| `add1`, for comparison | 26.6–27.5 |
| `Point_x`, `Point_y` | 26.4–27.7 |
| `fn1_Int_Int_call` on a Geng closure | 26.9–27.7 |
| `Point_new` and `release` | 53.0–53.9 |
| `Point_x` from inside a host function | 5.4–5.8 |

A read from outside a host function costs a call, since it is entered on the
library's stack like one. Run on the caller's stack under the lock it would
cost about what it costs from inside a host function; at 21 ns a read that is
not worth a second path until a host is measured to need it.

### What holds it

`bench/embed generated`, by hand, both builds, as above. Step 4 is the gate.
Core's new field is held by `core-golden`, whose dumps gain an `aliases`
section and `abstract` on a type exposed without its constructors, by the
fork's 422 tests (an alias round trip, and both refusals), by `wire`'s second
codec and by `proto`, which regenerates `V7.geng`. `wire`'s malformed
`unknown-field` case, which wrote field 17, writes 18, and its `SIZES.txt`
grows by the aliases, 2,700 bytes over 264 modules, 0.1%.

### Not built

An `Array`, a `Dict`, `Bytes` and a `Set` stay opaque: F5 gives them no shape
and no export in the corpus wants one read from C. The Python host (§EM14)
still loads the library through `ctypes` with hand-written signatures, and was
not rerun against these gates.

## EM19 · Step 4: the gate (D634, D635)

### D634 · The corpus's pure cases, each a library with one export

`harness/embed.py` is the twelfth gate. Each pure accept case, a module `Case`
exposing `results`, is wrapped in a generated module

    module Library exposing (output)
    output : {} -> String

whose answer is the rows as `run.py`'s runners write them, and built by `geng
make Library --output=libcorpus.so` on `runtime = "host"`, as a person builds
a library. A wrapper is all a case needs: D622 refuses two named modules, not
a module that imports another, so the case's source is untouched, as `run.py`
leaves it.

Every case is the library `corpus` with one export, `output`, so every header
is the same. One host of each kind serves them all: a probe library, whose
`output` answers `"probe\n"`, is built first, and `host.c` and `gohost/` are
built once against its header, linked by name and pointed at each case's
library by `LD_LIBRARY_PATH`. Each case's `corpus.h` is held to the probe's
byte for byte, which is also a check that a header depends on nothing but
the exports' types.

The C is compiled under the native gate's flags, D490's UBSan with
`-fno-sanitize-recover=all` and `-Wall -Wextra -Werror`, through
`GENG_CFLAGS`, so a warning in a gate `Print` writes fails the case, and so
does one in Boehm, which `compileBoehm` compiles with the same flags. §EM13
left open whether UBSan works in a shared library. It does: the library's
references to the sanitizer's runtime are resolved from the host, which is
linked with `-fsanitize=undefined`, the Go host through `CGO_LDFLAGS`.

Each case is built twice and its output held to `expected.txt` five times:

| build | host | what it does |
|---|---|---|
| UBSan | `host once` | one call, written out |
| UBSan | `host threads 4 25` | then 4 threads, 25 calls each |
| UBSan | `host fork` | then a call in a forked child, and one in the parent after it; since D636, 8 children forked while 4 threads call (§EM20) |
| UBSan | `gohost 8 10` | 8 goroutines, 10 calls each, `GOGC=1` and `runtime.GC()` every 8th |
| `GENG_GC_STRESS=1000` | `host threads 4 10` | the nursery collected every 250 allocations |

Every call after the first must answer the first's bytes, and a status other
than `GENG_OK` fails the case with `last_error`. The C host reads each later
call's bytes only after making another call while they are lent, which under
`GENG_GC_STRESS` collects the nursery every time: D635's rule, held on every
case. A case `run.py` skips on
`geng-c` is skipped here for the same reason, and so is one that requires
`os`, which `host` does not have (D621); one `geng-c-gc` skips is not built
with `GENG_GC_STRESS`.

After the cases come two checks that are not cases. **Two libraries** (§EM8):
`record-witness-deep` and `gc-wide-layouts` built as `one` and `two`, each
with its own Boehm and its own layer 0, in one process, called alternately
from 8 threads (`host2.c`). **`bench/embed generated`** (§EM17, §EM18): its
library, and its C and Go hosts, which check every export, status, maker,
reader and caller the header has, a crash, `Debug.todo`, the stack exhausted
and a call that reenters. That is §EM13's list: `GENG_GC_STRESS`, crashes,
threads, `fork` and two libraries.

### What it found

`accept/array-eq-large` failed under UBSan at its first call:
`geng.c:458: null pointer passed as argument 1, which is declared to never be
null`. A minor collection that finds no candidate on the stack sorts its
candidate list anyway, and the list's array is `NULL` until its first push.
glibc declares `qsort`'s base `nonnull`, so sorting nothing is still
undefined. `pin_candidates` now sorts only two or more. The executable has
the same code and no case had reached it there; this was the only case in
which it was reached here. `os-path` failed to build, needing `os`, and is
now skipped for it.

### D635 · A borrowed String is pinned until its release

On the next full run `json-test-suite-messages` failed in the Go host: a
goroutine read 21,760 bytes that were not the first call's 21,760. F5 lends
`string_to_utf8`'s bytes "until the next call into the library", and the next
call is any thread's: another goroutine's call had collected the nursery and
moved the String between the borrow and the copy. The hosts broke the rule as
written, but no host calling from two threads can keep it without a lock of
its own around every borrow and copy, which is D20's lock again, in every
host.

So the rule is now that a borrow is good until the handle's release, whatever
is called meanwhile (`ffi.md` F5, amended). `string_to_utf8` marks the handle
`BORROWED`, a bit of its entry's type, and every minor collection hands each
borrowed String, and the word its bytes start at, to `consider`, as a stack
word is, before anything is forwarded: so the struct and whichever object holds
its bytes (itself, a buffer or a view's block) are pinned where they are. An
old String's bytes are in Boehm, which does not move them. Nothing is
allocated, which matters because since D633 `string_to_utf8` called from
inside a host function runs on the host's stack, where a collection may not
start. The cost is a pinned nursery chunk for each String a host holds lent,
until it releases it.

Measured on `json-test-suite-messages`, 32 goroutines of 100 calls under
`GOGC=1`: without the mark, 3 of 25 runs failed and 16 C threads of 100 calls
none of 23, since the window between borrow and copy is a `memcpy` wide. That
is why the C host now reads after a call in between (above): without the mark,
4 of the 6 `json` cases fail under `GENG_GC_STRESS` every time, and with it all
pass. With it, at those sizes, 25 Go runs and 20 runs of the C host as
it now is failed none, nor did 20 of it against the `GENG_GC_STRESS`
library.

### What it measured

125 pure cases: 119 pass and 6 are skipped, three for `extern-js` and one
each for `node`, `crypto` and `stream` together, and `os`. `json-deep` is not
built with `GENG_GC_STRESS`, as `geng-c-gc` skips it. A library builds in
8.2 s alone, Boehm's 42 files compiled again by every build, and the host runs
take a few milliseconds each. The gate took 1,015 s at `-j 3` beside
`native`, and 2,836 s at `-j 3` among all eleven gates, which with `run` at
5,843 s does not lengthen the run. How much of a build is Boehm's was not
measured; the gate builds a library as a person does, and `geng make` has no
way to be handed a compiled Boehm.

### Not built

The Python host (§EM14) is not in the gate: it needs the library built by the
system's compiler against the system's glibc, which would be a third build of
every case, and the `ctypes` signatures it uses are written by hand. A crash
inside a corpus case is not tested, since no pure case crashes; `generated`'s
hosts test it.

## EM20 · The Python host against the generated library (D636)

§EM18 and §EM19 left the Python host (§EM14) where it was: written by hand
against the prototype, and run against neither the generated library nor the
gate. `bench/embed/generated/pyhost.py` is a second Python host, for `embed.py
generated system`'s library. It types every function from `gen.h` with a few
regular expressions, as a binding generator would, so nothing in it names a
signature by hand. It was run under the system's Python 3.12.3 and the nix
store's 3.14.7, and its modes are:

| mode | what it does | result |
|---|---|---|
| `check` | most of `generated/host.c`'s checks, from Python: every kind of export, maker, reader and caller, statuses, a host function that reenters, calls `gc.collect()`, or reads and releases its String (D633) | ok on both |
| `raises` | a host function that raises a Python exception, and the status the call answers | below |
| `answers` | a host function answering a `Dict` where a `String` is asked for, a released handle, 0, a handle never made, or nothing | each `GENG_CRASH`, "answered a handle that is not one of its type"; the library answers after |
| `borrow 8 2000` | 8 threads: borrow a String, call `build` three times with the GIL let go, then read what was lent (D635) | ok on both, 0.7 s |
| `hoard N WAY` | N answers of `greet` released, kept, or kept and lent | below |
| `finalizers 200` | 4 threads making handles whose `__del__` releases them, collected inside host functions on other threads | 16,000 releases, all `GENG_OK` |
| `forkthreads N` | `os.fork` N times while 4 threads call, and once while a call waits in a host function | below |

### What it found

**A child forked while another thread was inside a call waited forever.**
`forkthreads 20` lost 12 of its 20 children: each was blocked in `futex` on
`libgen.so`+0x32be0, which is `entry_lock`. A child has only the thread that
forked, so D20's lock, held at the fork by a thread the child has not got, is
never released in it. The gate's `host fork` forked from a host with no other
thread, so it never met this. A Python program meets it whenever it starts
`multiprocessing` workers by fork, which was Linux's default until 3.14, while
another thread calls. `harness/embed/host.c` does it too now (below), and
before the fix every one of the 15 `string` cases failed on it.

**A host function that raises answers no status in particular.** §EM14 saw
`applyTwice` answer `GENG_OK` with the answer never written. Against the
generated library both Pythons answered `GENG_CRASH`, 300 times out of 300,
with `fn1_Int_Int_call` and `retitle` alike. CPython does not write a
callback's result when it raises, so the status is whatever libffi's return
slot held: the prototype's happened to be 0 and the generated library's is
not. §EM14's rule stands, for this reason rather than its own: a binding
catches every exception in a host function and answers `GENG_CRASH`.
`KeyboardInterrupt` is one, since a signal's Python handler runs inside a
host function, the only Python code that runs while a call does.

**`ctypes` truncates an `int` to a parameter's type.** `add1(2**40 + 5)`
answers 6, and `next(2**32 + 1)` is `next Green`, past the check that refuses
a tag the type has not got. A binding checks the range itself.

**A lent String costs every minor collection until its release.** D635 pins
each one, and the chunk its bytes are in, at every minor collection, so a
collection's work grows with the Strings lent, and a host that keeps many lent
does quadratic work. `hoard 1000000` makes a million `greet` answers and
releases them, keeps them, or keeps them and lends their bytes (times
cumulative at each quarter, system Python):

| the answers | 250,000 | 500,000 | 750,000 | 1,000,000 | peak RSS |
|---|---|---|---|---|---|
| released | 0.28 s | 0.57 | 0.85 | 1.14 | 18 MB |
| kept | 0.25 | 0.51 | 0.76 | 1.01 | 122 MB |
| kept and lent | 0.87 | 2.33 | 4.37 | 6.90 | 401 MB |

`hoard 10000 lend` takes 0.02 s. A binding that hands out a
String's bytes without copying them, as a `memoryview`, would meet it. This
is recorded and not changed (`open-items.md`); §EM21 changes it.

### D636 · A fork waits for a call whose Geng code is running

`geng_embed.c` registers `pthread_atfork` handlers at `init`; a library is
linked `-z nodelete` (D629), so they never outlive its code. Before a fork,
the forking thread waits for D20's lock, taking it if no call is running; a
call whose Geng code runs gives it up when it ends, since Geng code waits on
nothing. It does not wait on a call suspended in a host function, marked by a
flag `geng_embed_on_host` sets and clears: that function may be waiting on the forking thread itself, for
Python's GIL, which `os.fork` holds, or for another library's lock, whose
handler ran first. So a fork ends in one of three ways:

- **The lock taken:** no call was running, so the child's heap is whole, and
  both the parent and the child release the lock.
- **The forking thread's own call:** a fork from inside a host function. The
  child goes on with the call, holding the lock as the parent does.
- **Another thread's call, suspended in a host function:** that call is not
  in the child, and its Geng code may have left an object half built, an
  `Array.map`'s array half filled for one. The child's lock is made afresh and
  its library is `GENG_UNUSABLE`, with `last_error` saying it was forked while
  another thread's call was suspended in a host function. Nothing waits or
  hangs.

A fork waits for as long as the running call's Geng code runs. Neither a call
nor a host function costs more: the flag is a store on each side of the switch
to the host, and the prototype's `host time` against the runtime's own files,
six runs each before and after, has `add1` at 24–28 and 25–27 ns and
`applyTwice` with a host function at 60–62 and 59–63.

### What holds it

- `harness/embed/host.c`'s `fork`, every case: after the child forked
  alone, 8 children forked 2 ms apart while 4 threads call, each held to the
  first call's bytes, and one still waiting after 20 seconds a failure.
  Without D636, 15 of the 15 `string` cases failed on it; with it, they pass.
- `bench/embed/generated/host.c`: a child forked while another thread's
  call waits in a host function answers `GENG_UNUSABLE` and the reason, and
  the parent's call then answers; and a host function that forks has a child
  that finishes the call and calls again. Built against the runtime without
  D636, the first fails.
- `pyhost.py forkthreads 200` on both Pythons: no child hung, and the child
  forked while a call waits in a Python host function answers
  `GENG_UNUSABLE`. A `multiprocessing` pool of four started by fork, twenty
  times while 4 threads call, answered 160 of 160.

### Not built

`pyhost.py` is not in the gate, for §EM19's reason: the system's Python needs
the library built by the system's compiler. A fork that `posix_spawn` or
`vfork` makes runs no handlers, and needs none, since the child calls nothing
before `exec`.

## EM21 · A young String's lent bytes are a copy the handle owns (D639)

§EM20's `hoard` found D635's price: each String lent is pinned, with the
chunk its bytes are in, at every minor collection until its release, so a
host keeping a million lent took 6.90 s and 401 MB where keeping them unlent
took 1.01 s and 122 MB, and each quarter of the run cost more than the one
before it.

### D639 · Copied once, not pinned

An old String's bytes are in Boehm, which moves nothing, so they are lent in
place, as they were. A String in the nursery, or one over bytes there, is the
case D635 pinned. `string_to_utf8` now copies its bytes, the first time they
are lent, into memory of `malloc`'s that the handle's entry holds; a second
borrow of the same handle lends the same copy, and `release` frees it. Nothing
is pinned: `BORROWED`, `geng_embed_minor_pins` and the minor collection's call
to it are gone, and a handle's entry is a pointer wider.

The register's suggestion was to promote the String when it is lent, and the
first build did, copying it into the old generation and handing the handle
the copy. `bench/embed/generated/host.c` refuted it: since D633 a host
function's read runs on the host's stack, with Geng suspended behind it, and
there a collection may not start, so the promotion was entered as a call, and
a call from inside a host function is `GENG_REENTRANT`. Its check that a host
function reads its String failed. Allocating in the old generation can start
a minor collection (`old_alloc`), so the read could not simply allocate there
either. `malloc`'s memory is what the handle table is already in, which the
host's stack may use.

`ffi.md` F5 is amended: the rule, good until the handle's release, stands.
`pyhost.py`'s `measure` check read a String's bytes after releasing its
handle, which F5 never allowed and the young String, still alive in Geng, had
let pass; it read freed memory under D639, and now reads before the release.
`host.c`'s check never read them at all.

### What it measured

`pyhost.py hoard 1000000`, system Python, cumulative at each quarter:

| the answers | 250,000 | 500,000 | 750,000 | 1,000,000 | peak RSS |
|---|---|---|---|---|---|
| released | 0.29 s | 0.59 | 0.89 | 1.18 | 18 MiB |
| kept | 0.25 | 0.51 | 0.77 | 1.02 | 126 MiB |
| kept and lent, D635 | 0.87 | 2.33 | 4.37 | 6.90 | 401 MB |
| kept and lent, D639 | 0.58 | 1.23 | 1.89 | 2.51 | 310 MiB |

Two runs of the last row agreed within 0.01 s. Each quarter now costs what the
first did, 0.58 to 0.66 s. What lending adds over keeping, 1.5 s and 184 MiB,
is the copies, a wider handle table and the binding's own `ctypes` objects for
each borrow, which `hoard` keeps; the split was not measured. `hoard 10000
lend` takes 0.02 s, as it did.

### What holds it

`generated/host.c` and `pyhost.py`'s `check`, `borrow 8 2000`, `finalizers
200`, `answers`, `raises` and `forkthreads 20` pass against the generated
library. The gate's hosts (§EM19) read each borrow after a call in between,
under `GENG_GC_STRESS` too, which is the case D635 was built for. `native` and
`embed` pass, the gates a library-only runtime change moves: `embed`'s 127
pure cases, 121 passing and 6 skipped as before, in 1,074 s.

## EM22 · `bytes_from` built (D1020), for puritty's fuzzer (2026-10-29)

`ffi.md` F5 lists `geng_bytes_from` in layer 0, and D628 reserved the name,
but it was never built: a library's header had `string_from_utf8` and no way
to hand an export `Bytes`. `m4-puritty.md` §VA9.1 said layer 0 had it,
from the reserved list, and G9 (puritty's fuzzer) went ahead on that; the
first library puritty built for it showed there was none (§VA51).

- **D1020 · `Bytes` is the runtime's handle type 2, and `<lib>_bytes_from`
  makes one**, a copy of the host's bytes, any bytes, into a young `Bytes`:
  `string_from_utf8` without D209's check. A `Bytes` and a `String` are the
  same struct natively, so only the handle's type tells them apart, and a
  `String` handed where `Bytes` are asked for, or the other way, answers
  `GENG_TYPE_ERROR`. `GENG_HANDLE_BYTES` is 2 in `geng_embed.h`, and a
  library's own types are numbered from 3 (`GENG_HANDLE_FIRST_GENERATED`);
  `Low.crossOf` answers 2 for `core:Bytes.Bytes` as it answers 1 for
  `String`, and the header declares no opaque type for it. A length past
  `INT32_MAX` answers `GENG_TYPE_ERROR`, since a `Bytes` is that long at
  most.

**Not built:** reading a `Bytes` an export answers (a `bytes_to`, lent as
`string_to_utf8` lends). Nothing asks for it yet; puritty's fuzzer answers
a `String`.

**What holds it.** `bench/embed/generated/`'s library gains `byteSum : Bytes
-> Int`, and `host.c` hands it a NUL, a lone continuation byte, 0xFF and a
lead byte with nothing after it, and no bytes at all, and hands a `String`
where `Bytes` are asked for and `Bytes` where a `String` is: every check
passes (`embed.py generated`). puritty's fuzzer calls it for every input,
millions a run (puritty `vt-core.md` §VC11).

## EM23 · A read on the host's stack does not crash; `(NULL, 0)` is empty (2026-11-26)

The review of 2026-11-21 found two (its N5 and N6, `review-2026-11-21.md`).

**A read that fails returns a status.** D633's reads run on the host's stack
from inside a host function, where there is no boundary to go back to, so a
`geng_crash` there ended the host's process. `string_to_utf8`'s copy of a
young String's bytes (D639) was the one read that could crash, when `malloc`
answered `NULL`. It now answers `GENG_CRASH`, with `last_error` saying "out of
memory: a String's bytes lent", wherever it runs. Nothing is half done: the
handle still has no copy, and the next read tries again. `geng_embed_read`'s
comment now says a read job reports in its arguments and must not crash.
`release` and the tag and field readers are its other jobs, and none of them
crashes.

**`(NULL, 0)` is the empty String and the empty Bytes.** `string_from_utf8` and
`bytes_from` handed `memcpy` the host's pointer even for no bytes, and
`memcpy`'s arguments may not be `NULL`. They copy nothing now when the length
is 0.

**What holds it.** `bench/embed/generated/host.c` replaces `malloc` with one
that fails on demand, and a host function that `measure` calls starves it
while it reads the young String it was handed: `GENG_CRASH` with the message,
then the same read answers. On the old runtime the host process printed the
message and exited 1. The gate's probe host (`harness/embed/host.c`, §EM19)
makes a String and Bytes from `(NULL, 0)` before every case's call, against a
library built with UBSan, which stopped the old runtime with "null pointer
passed as argument 2" at `geng_embed.c:493`.
