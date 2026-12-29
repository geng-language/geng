# Resource safety in `Task`

Status: **built, 2026-09-07.** `Task.bracket`, `Task.finally` and `Task.race`
are in the fork's `core`, `Task.concurrent` keeps the promise P2 makes for it,
four corpus cases hold all of it, and the fork's targets compile against the
fork's `core` for the first time. This is M1b's first landed piece.

The document is in three layers, written in that order on one day, and each
amends the one before rather than rewriting it: §E1–§E10 are `bracket` and
`finally` (D103–D106); §E11–§E13 are `Task.concurrent` waiting for what it
cancelled (D107, D108), which supersedes what D106 said it would not do; and
§E14–§E17 are `Task.race` (D109, D110), which the other two had already built
everything for.

Governing decisions: **D57** and `concurrency-native.md` §N9.4 (`bracket` and
`finally` join `core`'s `Task` at M1b, and release runs on success, on failure
and on cancellation), **P1** and **P2** (`portable-core.md`'s module table, and
`Console.write` as one of the four mandatory effects), **§N9.3** (first failure
cancels the siblings), **§N7.4** (release handlers hang off the process's
state, not the C stack), **D68** (an expectation is authored from the
specification, never captured from a run).

**What the deliverable is.** Not "a `bracket` combinator" — that is nine lines
of Gren, and §E3 is why writing those nine lines would have been the wrong
answer. It is **the guarantee that a resource acquired inside a `Task` is
released however the `Task` ends**, which on a runtime that can cancel a
process is a property of the scheduler and not of the library above it.

---

## E1 · What was missing

Gren's `Task` has no resource-safety combinator at all: no `bracket`, no
`finally`, no rethrow idiom in the documentation, nothing. That is not an
oversight about concurrency. It is an oversight about **failure**, and it was
found while answering the concurrency question rather than by asking about it.

The bill comes due at M3. `portable-core.md` P7's `os` file API opens files in
a synchronous, single-threaded interpreter with no concurrency anywhere, and
without `bracket` every one of those programs leaks its handle on the failure
path — because the only tool for "do this afterwards" is `andThen`, and a task
that failed does not reach its `andThen`. The one mechanism a pure language has
for guaranteeing an effect happens is a combinator that owns both paths out.

Structured concurrency needs it too, and needs it more sharply: §N9's promise
is that *children cannot outlive the scope that owns the open file*, which is
worth nothing if closing the file is what the scope skips. D57 decided the two
together for that reason, and scheduled only this half.

## E2 · What `bracket` promises — **DECIDED**

The signatures are §N9.2's, unchanged:

```gren
Task.bracket : Task x r -> (r -> Task Never {}) -> (r -> Task x a) -> Task x a
Task.finally : Task Never {} -> Task x a -> Task x a
```

Four clauses, and the corpus holds the first three:

1. **The body succeeded.** Release runs after the body and before the value
   reaches the caller.
2. **The body failed.** Release runs, and then the body's error — *that* error,
   not another — is what the caller sees. The release handler's error type is
   `Never`, so there is no second failure that could replace the first on the
   way out. This is the clause `andThen` cannot express.
3. **Acquisition failed.** Release does **not** run: there is no resource, and
   handing a release handler something that was never acquired is worse than
   not running it at all. `bracket` acquires first, so this is the boundary of
   the guarantee rather than a hole in it.
4. **The task was cancelled.** Release runs. §E7 is what that cost and what it
   does not yet promise, and §E19 and §E20 are a cancellation between two of
   its steps.

Nested brackets release **innermost-first** — the acquisition order reversed.
It is the clause that makes `bracket` compose rather than merely exist: the
inner resource is the one that may hold the outer one, so unwinding the other
way would close the file underneath the writer flushing into it.

`finally` is `bracket` with nothing to acquire, written in Gren in three lines
against it. One primitive, one derivation.

**Not chosen: an argument order that pipes.** `acquire release use` means
`bracket` never reads well at the end of a `|>` chain — it reads well with the
body as a trailing lambda, which is the shape it has in every language that has
this function. §N9.2 fixed the order and this keeps it.

## E3 · Why it cannot be a library — **D103**

> **`Task.bracket` is a scheduler primitive.** The release handler is a third
> kind of frame on the process's stack, which the interpreter answers to on
> success, on failure and on cancellation alike. `Task.finally` is written in
> Gren on top of it.

The library version is short enough to be tempting:

```gren
bracket acquire release use =
    acquire
        |> Task.andThen
            (\r ->
                use r
                    |> Task.andThen (\a -> release r |> Task.map (\_ -> a))
                    |> Task.onError (\e -> release r |> Task.andThen (\_ -> Task.fail e))
            )
```

It satisfies clauses 1, 2 and 3, and it fails clause 4 — not subtly, and not in
some future runtime. `Gren/Kernel/Scheduler.js` before this change:

```js
function _Scheduler_rawKill(proc) {
  var task = proc.__root;
  if (task && task.$ === __1_BINDING && task.__kill) {
    task.__kill();
  }

  proc.__root = null;
}
```

A killed process drops `proc.__stack` whole. Everything a library `bracket` had
parked there — the `andThen` frame, the `onError` frame, both closing over the
resource — is discarded unrun, and `__root = null` means the interpreter never
looks at the stack again.

**Cancellation is not hypothetical today.** `_Scheduler_concurrent`'s failure
handler is `killAll()`, one `_Scheduler_rawKill` per sibling, and
`Task.concurrent` is Gren's ordinary way to do two things at once. So on stock
Gren, in a program with no concurrency package and no scheduler anybody wrote,
a bracket in a sibling of a failing task leaks. Measured, and §E9 is the
transcript and the surprise it contained.

D57 says release runs on cancellation. A library `bracket` would have made that
sentence false in the same commit that had the document assert it, which is the
outcome this project's rules exist to prevent. So: primitive.

**What it costs**: 58 lines of JavaScript and two new tags in
`Gren/Kernel/Scheduler.js`. **What it buys beyond the clause**: the JS
scheduler is the reference every later runtime is written from (§N7.2), and
§N7.4's M3 constraint — *release handlers hang off the process's state, not the
C stack* — now has a worked example rather than a sentence.

## E4 · The corpus needs the fork's `core` — **D104**

> **A `geng-*` target compiles against `vendor/gren-lang/core`. `stock-gren`
> keeps the published 7.4.2.**

Nothing can be added to `core` at M1b without this, and what it replaces was
quietly false in a way worth naming: the harness's one project shell pinned
`gren-lang/core: 7.4.2` from the registry, so **every gate in this repository
was running the fork's compiler against stock's `core`**. The fork's checkout
was already five source files ahead of the published release — including
`core#138`, a `String.Parser` bug the formatter gate itself found — and the
corpus could not see any of it.

The split is per target, not per case, because `stock-gren` is the pre-fork
oracle (`DESIGN.md` §9) and a forked `core` would stop it being one. `Target`
grows a `core()` and a `shell()`, and the five other gates that read
`PROJECT_SHELL` — `repl.py`, `core-golden.py`, `cache.py`, `wire.py` and
`spike.py` — now ask their target for it instead. A case that needs an M1b `core`
API names it in `requires` and is skipped on stock, which is the mechanism that
was already there for `char-fromcode-maybe`.

**What moved, measured.** `deps.sha256` pins the Core of all 46 dependency
modules. Three changed: `Crypto` (upstream's PBKDF2 work),
`String.Parser.Advanced` (`core#138`) and `Task` (this change). The other 43
are byte-identical, which is the useful half of the measurement — swapping the
whole of `core` for the fork's moved nothing that was not already known to have
moved.

The corpus itself did not move at all: 92 case-runs, 49 pass, 37 diverge, 6
skip, with and without `--optimize`, and every divergence file that was
accurate against stock's `core` is accurate against the fork's.

**One gate did move, and for a reason that is not about `core` at all.**
`repl.py` compares a live transcript against `stock-gren`'s, and a transcript
opens with the compiler's download banner — which stopped cancelling out the
moment the two targets stopped downloading the same packages: stock fetches a
`gren-lang/core` that a `local:` path does not. All fifteen comparisons failed
on that one missing line. The fix is `run.py`'s: compile a throwaway module
first, so the session never sees the banner. §8 says the compiler's own reports
are not the specification, and the gate is stronger for not comparing them.

## E5 · A corpus case that is an effect — **D105**

> **A case may declare `"shape": "task"` and expose
> `run : (String -> Task Never {}) -> Task Never {}`. Its observable output is
> the lines it writes, in the order it writes them.**

A corpus case has until now been `results : Array { name : String, value : String }`
— a pure value the generated runner prints. That shape cannot ask this question
at all, and the reason is the type: `bracket`'s release handler is
`r -> Task Never {}`, so **there is nothing it can contribute to the answer**.
Release running is observable only as an effect, and its position relative to
the body is the whole of what clauses 1–4 assert.

The writer is **handed in rather than imported**. What the case wants is
`Console.write` (P1), one of M1b's four mandatory effects, which does not exist
yet; what a node program has instead is `Stream.writeLineAsBytes` over a
`Node.Environment`, which is a platform package and which the corpus rule keeps
out of case sources so that the BEAM and native runners can supply their own. A
parameter is both: the case is written against the effect, and the runner —
already per-runtime by construction — is where the runtime's spelling of it
goes. When `Console` lands in `core`, the parameter is deleted and the case
imports it.

Cost, accepted: two runner templates in `harness/run.py` instead of one, and a
`shape` on `Case` that four gates read. `core-golden.py` needed a second change
in the same area — it skipped every case with a `requires`, on the reasoning
that a case naming a feature *no compiler has* cannot have a golden. D104 makes
that reasoning wrong, and it now skips only what the fork cannot compile.

## E6 · The implementation

*Superseded by §E18 (D350, 2026-09-18). The names below were the kernel's and
D246 deleted them. What a backend implements is §E18, which says the same
thing in terms that are not JavaScript's.*

Three tags where there were two. `__1_BRACKET` is an expression; `__1_RELEASE`
is a stack frame; the existing frames are tagged `__1_SUCCEED` and `__1_FAIL`,
and the interpreter's unwind loop pops frames whose tag is not the outcome's.

A release frame's tag is neither, so **the unwind loop always reaches it** —
which is clauses 1 and 2 in one piece of control flow rather than two paths
that have to be kept in agreement. Reaching one runs the handler and then
carries the outcome on unchanged:

```js
if (proc.__stack.$ === __1_RELEASE) {
  proc.__root = _Scheduler_releasing(proc.__stack, proc.__root);
  proc.__stack = proc.__stack.__rest;
  continue stepping;
}
```

`_Scheduler_releasing` is `andThen (\_ -> outcome) (release ())`, and the type
of `release` is what makes that safe: a `Task Never {}` cannot fail, so the
outcome on its way out cannot be lost to a failure raised behind it.

Clause 3 falls out of the construction. `bracket` is
`andThen (\resource -> BRACKET …) acquire`, so the frame is pushed *by* the
resource the acquisition produced; an acquisition that failed never produces
one and never pushes a frame.

Nesting falls out too: frames are pushed as they are entered, the head of the
list is the innermost, and both the unwind loop and §E7's cancellation walk it
head-first.

`Gren.Kernel.Scheduler.bracket` is the **first kernel name the fork adds to
`core`**, which is a debt to two later decisions rather than to this one: C13's
`@prim` table is what replaces kernel names, and `ffi.md` F7 retires the
splicer that puts them there. Both are M1b's, both are ahead of this, and a
scheduler primitive is what either of them would have had to express anyway —
`bracket` is not a JavaScript function that happens to be written in
JavaScript, it is a property of whatever executes a `Task`.

## E7 · Cancellation, and the one thing it does not do — **D106**

> **A killed process's release handlers run, innermost-first, in a process of
> their own. The task that did the killing does not wait for them.**

`_Scheduler_rawKill` now collects the release frames before abandoning the
stack, chains them innermost-first, and spawns that chain. Two constraints
shaped it, and running it is what found both:

**`__root` is the only field a kill may clear.** The first version also set
`proc.__stack = null`, and the corpus crashed. `rawKill` is reachable from
*inside* a callback that `_Scheduler_step` is part-way through running — a task
of a `concurrent` fails, and the failure handler kills its siblings and itself —
and the line after that callback returns is `proc.__stack = proc.__stack.__rest`.
The old `rawKill` was safe by accident, in that clearing only `__root` left
every field its caller was still going to read. So each release handler is
taken out of its frame as it is collected instead, which also means killing an
already-killed process releases nothing twice.

**A process of their own, rather than the dying one's.** Reusing the dying
process makes the same reentrancy hazard worse — its caller's next statement
assigns over `__root` — and a separate process is the better handle anyway: a
scheduler that must wait for a cancelled child has something to wait *on*.

**What is not promised.** *— Amended by D107 and D108 (§E11, §E12): all three
paragraphs below are superseded, and `Task.concurrent` waits. They are kept
because the argument in the last one was wrong in a way worth being able to
find again.*

~~`Task.concurrent` does not wait.~~ `killAll()` returns as soon as the
finalizers are spawned and the parent fails immediately after, so a release
handler can still be running when the caller's error handler runs.

§N9.3's "`scope` does not complete until every fiber has finished" is a
guarantee about `scope`, which is the concurrency package's and does not exist
yet; `Task.concurrent` is *specified as equivalent to* a scope with a fixed
child set (P2), so it acquires the same waiting when that package lands.

That is registered in `open-items.md` rather than fixed here — and it is why
§N9.8's `scope-cancel-runs-release` is a case for the package and not for this
milestone. ~~What a corpus case could assert today about a release racing its
caller's continuation is an interleaving, and P7 and §N7.3 forbid asserting on
interleavings.~~

## E8 · What the corpus holds

Two cases, both `"shape": "task"`, both `"requires": ["task-bracket"]`, both
from §N9.8's list:

| Case | What it pins |
|---|---|
| `accept/bracket-release-on-failure` | clauses 1, 2 and 3, and `finally` on the failure path |
| `accept/bracket-nested` | innermost-first, on the failure path, on the success path, and with a handler caught between two brackets |

`bracket-nested`'s third section is the one worth naming: the failure is caught
*between* two brackets, so the inner release has run by the time the handler
does and the outer has not. A scheduler that ran its releases in one batch at
the end would pass the first two sections and fail that one.

§N9.8's third M1b entry, `reject/no-file-leak`, needs `os` and a file API, and
is therefore M3's.

## E9 · Found on the way: two processes cannot write to one `Stream`

The first cancellation transcript was missing a line, and the line it was
missing was the *caller's*, not the release handler's. The cause is not
`bracket`: the release handler and the parent's error handler both write to
stdout in the same tick, and one of the two writes fails.

Reduced to stock Gren 0.6.6 and published `core` 7.4.2, with no `bracket`
anywhere — three concurrent `Stream.writeLineAsBytes` to `env.stdout` — the
program prints one line, reports one failure, and loses the third write
entirely, reporting nothing. It is written up in `docs/upstream/`, and it is
also a constraint on the corpus: an effectful case must write from one process,
which both of these do.

## E10 · What this leaves — *superseded by §E17*

- ~~`Task.concurrent` waiting for its cancelled children's releases~~ — taken
  the same day, in §E11.
- `Console.write` in `core`, which deletes D105's parameter (P1).
- The native scheduler's version of all of this at M3, where clause 4 is
  unreachable until there is cancellation, and where §N7.4 is the constraint
  that keeps adding it cheap.
- `reject/no-file-leak`, and the `os` file API it is about. *Written at M3 as
  `accept/os-no-file-leak` (`m3-os.md` §OS19).*

---

## E11 · `Task.concurrent` waits for what it cancelled — **D107**

> **`Task.concurrent` does not answer until every one of its tasks has
> finished, and a task cancelled by a sibling's failure is finished when its
> `bracket` release handlers have run.**

§E7 deferred this and got the reason wrong, which is worth being precise about
because the wrong reason is a plausible one. The argument was: what a case could
assert is *an interleaving*, and P7 and §N7.3 forbid that. But an interleaving
is the order in which effects from two **running** children reach the world, and
that is not what is being asserted here. What is asserted is a **happens-before
edge** — the release handler had finished before `concurrent` answered — and a
synchronization guarantee is exactly the kind of thing a specification is for.
§N9.3 states it (*"`scope` does not complete until every fiber has finished"*)
and P2 hands it to `concurrent` (*"specified as a scope with a fixed child
set"*), so it was already specified, and the implementation simply did not do
it. It was not scheduled work waiting on the concurrency package. It was a bug.

The second half of §E7 stands and is what keeps the corpus honest: the case
below has exactly **one** child that writes, so there is no pair of concurrent
effects whose order it could accidentally pin.

## E12 · Cancellation is a task, not a signal — **D108**

> **`_Scheduler_rawKill` returns what the cancellation has left to do — a
> `Task Never {}`, or nothing — and every caller waits for it rather than
> starting it. A binding's kill function may return one too.**

D106 had `rawKill` spawn the release chain and return nothing, which is why
§E7's last paragraph had nothing to offer a caller who wanted to wait. Handing
the chain back instead is a smaller change than it sounds — the chain was
already being built — and it settles three things at once:

**`concurrent` can keep D107's promise.** Its `cancelAll` kills each child,
collects what each hands back, and sequences them; `settle` spawns that and
answers when it completes. Two flags rather than one: `settled` says an outcome
has been chosen, `abandoned` says nobody is listening any more because this
task was itself cancelled — so a `callback` deferred behind a finalizer chain
cannot revive a process that has since been killed.

**`Process.kill` completes when the kill is complete.** It answers after the
killed process's release handlers, not after they are queued. That is what
§N9.2's `cancel : Fiber x a -> Task Never {}` will have to mean, and this is
the same function under the name the language has today.

**Innermost-first survives a scope boundary.** A binding's kill function may
return a task, and `rawKill` sequences *that* before the process's own release
frames. So a `bracket` whose body is a `concurrent` releases after the children
of that `concurrent` do, rather than racing them in a second process — which
is what D106 shipped, and which would have made §E2's innermost-first quietly
false wherever a scope appeared in the middle of a nest.

The contract is a truthiness test rather than a type test, and that is safe by
inspection. There are eleven kill functions in `core` and `node`. Ten of them
are a `clearTimeout`, a `clearInterval`, a `controller.abort()`, a
`watcher.close()`, two `subProc.kill()`s and four `process.off(...)`s, and
every one answers `undefined`. The eleventh is `concurrent`'s, which is the one
being written here.

**What is still not promised.** Killing a `concurrent` that is *already*
settling — its finalizers spawned, its answer deferred behind them — does not
wait for that chain a second time, because the spawned process is not a handle
anything holds. It is a kill racing a failure in the same scope, it costs an
ordering rather than a release, and closing it means a process this scheduler
can join. Registered.

## E13 · What the corpus holds, amended

A third case, `accept/concurrent-cancel-waits`, in three sections:

| Section | What it pins |
|---|---|
| no cancellation | one child, bracketed, no failure: release then the answer, so the ordinary path is unchanged |
| cancelled sibling | the cancelled child's release handler — **both its lines** — before `concurrent`'s error reaches the caller |
| nested scope | a scope inside a bracket inside a scope: `released inner`, then `released outer`, then the error |

Two fences, both structural rather than timings. `Process.sleep 0` fires on the
next turn of the event loop, which is necessarily after every child has been
started, so the failing sibling cannot fail before the bracketed one has
acquired — no margin is being relied on, only that a timer cannot fire inside a
synchronous scheduler round. The blocked child's five seconds is "until
cancelled": the whole program runs in under a tenth of a second.

The case's release handler writing **two** lines is the part that earns its
keep. A `concurrent` that answered once the handler had *started* would put the
second line after the error, and a one-line handler would not notice.

**It fails against the scheduler D106 shipped this morning**, which is the
check that says it pins something: run against that version it loses
`caught: the sibling's error`, `released outer` and `caught: from the top`.
Three lines, and two of them go missing because the parent's write raced a
release handler's write and lost — §E9's `Stream` defect showing up as a corpus
diff rather than as a puzzle.

**No Core moved.** All 46 digests in `deps.sha256` are unchanged, and the only
new golden is the new case's — because everything D107 and D108 changed is
kernel JavaScript, and C16 keeps that out of Core. A semantics of `Task` that
every backend will have to reproduce is, in the IR, invisible. That is the
right answer for this milestone and a thing to remember at M3: the native
scheduler cannot be checked against Core, only against this corpus.

`Process` leaves `core` for the concurrency package at M1b (P2), and this case
follows it there with the `sleep` its two fences want. It is the one place the
corpus depends on an API the design deletes, and it is deliberate: `core` has
no other way to say "still running".

---

## E14 · `Task.race` is the first to settle — **D109**

> **`race`'s answer is the first of its tasks to settle — succeeding or
> failing — and the rest are cancelled and awaited.**

`race` was in P2's module table and §N9.2's signature list and had never been
built; Gren has only `concurrent`. §N9.2 describes it as "≡ scope + first
result", and *result* reads both ways. The difference is the whole function:

- **First to settle** — whatever finishes first is the answer, `Promise.race`.
- **First to succeed** — a failure only counts once every task has failed,
  `Promise.any`.

Three things pick the first, and the first of the three is decisive:

**A deadline is what `race` is for, and a deadline fails.**

```gren
Task.race
    (HttpClient.get url)
    [ Process.sleep 5000 |> Task.andThen (\_ -> Task.fail Timeout) ]
```

Under first-to-succeed the timeout branch can never win. `race` would sit there
until the request it was supposed to give up on came back, which is the exact
opposite of what was asked for.

**The signature has nowhere to put the losers' errors.** `Array (Task x a) ->
Task x a` returns one `x`. Under first-to-succeed, every-task-failed has to
answer with one error chosen from *n*, and choosing is not something a library
gets to do quietly. Under first-to-settle the question never arises: the error
that wins is the error of the task that got there first, and the others were
cancelled before they had one.

**§N9.3's default is fail-fast everywhere else.** First failure cancels the
siblings and fails the scope; the variant that collects outcomes instead is
explicitly a package-level addition. A `race` that swallowed failures would be
the only place in the design where one does not propagate.

An earlier draft of the register said `race` is "`concurrent`'s `settle` with
the success and failure roles exchanged". That is first-to-succeed, and it is
wrong. `race` is *simpler* than `concurrent`, not a mirror of it: any child
settling settles the scope, and only `concurrent` has to count.

**Ties are unspecified**, and stay that way: two tasks settling in the same
round are two running children, and which one is seen first is exactly what P7
and §N7.3 keep out of the specification.

**What D107 hands it for free**: the losers are cancelled, their release
handlers run, and `race` does not answer until they have. By the time a caller
sees `Timeout`, the request has been aborted and anything it held is back. That
is the whole reason this was a small change rather than a second scheduler.

## E15 · A race between no tasks — **D110**

> **`race : Task x a -> Array (Task x a) -> Task x a`.** The first task is a
> separate argument. This amends §N9.2's signature.

`race []` cannot answer. There is no `a` to produce and no `x` to fail with,
and no amount of care in the implementation invents one. Three ways to live
with that:

| | |
|---|---|
| **Never complete** | Denotationally the honest answer — a scope waiting for the first of no children waits forever — and what `Promise.race([])` does. It is also a program that hangs with no message, which is the one failure mode §N9.1 says this language exists to not have: "errors are values you cannot ignore" is worth nothing against an error you cannot *observe*. |
| **`Task x (Maybe a)`** | Total, and it puts a `Maybe` at every call site to describe a case almost no caller can reach. |
| **Non-empty by construction** | The empty array stops being expressible. |

The third. It costs a signature that does not match `concurrent`'s beside it,
and that asymmetry is the point rather than an inconsistency: `concurrent []`
is `succeed []` and total, `race []` is not, and the types should say so.

It also puts the decision where the information is. A dynamic `race` is a real
thing to want — racing a set of mirrors — and the caller is who knows what an
empty set means:

```gren
when Array.popFirst mirrors is
    Just { first, rest } -> Task.race first rest
    Nothing -> Task.fail NoMirrors
```

Precedent, both directions. P7 already refuses to let an unanswerable wait hang
— `Source.next` on an empty source is a crash at M3, "no event source can
deliver" — so "never complete" is against the grain of a decision already
taken. And C8's `Char.fromCode : Int -> Maybe Char` is this project changing a
`core` signature at M1b to make a partial function total, which is the same
move in the shape the second row would have taken.

**Reversible, and cheap to reverse.** The kernel takes one array and the Gren
side is `Array.pushFirst first rest`; going back to `Array (Task x a)` is
deleting a line.

## E16 · What the corpus holds, amended again

A fourth case, `accept/task-race`, and a second feature name, `task-race`:

| Section | What it pins |
|---|---|
| the deadline wins | the winner **failed**, and the bracketed work it beat released before the caller saw the error |
| the work wins | the winner **succeeded**, and the bracketed loser released before `race` answered |
| one task | D110's floor — one task and no losers is a race |

The two sections are the same guarantee from opposite sides, which is what
makes them worth having both: a `race` that only cancelled on success, or only
on failure, passes one of them.

Nothing there is an interleaving. Each expectation is a chain of happens-before
edges — a task's write completes before that task settles, which is before
`race` cancels the others, which is before their handlers run, which is before
`race` answers.

**One digest moved**, and it is the right one. §E13's change touched only
kernel JavaScript and left all 46 of `deps.sha256`'s modules alone; this one
adds a binding to `core`'s `Task`, so `gren-lang-core.Task` moves and the other
45 do not. The `_Scheduler_scope` refactor underneath `concurrent` is invisible
to Core, which is C16 again and is worth seeing twice: what a backend must
reproduce about `Task` is almost entirely *not* in the IR.

**One function in the kernel, not two.** `concurrent` and `race` are the same
scope and differ in one question — what a child *succeeding* means — so
`_Scheduler_scope` asks it and they supply the answer. `concurrent` counts and
answers on the last; `race` answers on the first. Failure, cancellation, the
waiting D107 added and the two flags D108 needed are shared, which is the
useful part: there is one place where a scope's fail-fast lives, and the second
scope did not get to reimplement it.

## E17 · What this leaves, amended

- **A sequential `race` is not a race**, and §N9.2 and P7 both currently say M3
  runs one. Sound for `concurrent`, where running the children in order still
  produces every result; unsound for `race`, where it makes the first task
  *started* the first to settle, so `race` returns element 0 always, a deadline
  never fires, and P7's carefully unspecified **order** becomes the specified
  **answer**. §N7.2's "scheduler with one process, not an evaluator" is what
  fixes it, and this is the first thing that makes that obligation
  load-bearing. Registered; M3's.
- A kill racing a settle in the same scope (§E12). Registered.
- `Console.write` in `core`, which deletes D105's parameter (P1).
- `reject/no-file-leak`, and the `os` file API it is about. *Written at M3 as
  `accept/os-no-file-leak` (`m3-os.md` §OS19).*

## E18 · The scheduler's mechanism, as a specification — **D350**

§E6 described `bracket`'s implementation in the kernel's names:
`__1_RELEASE`, `_Scheduler_releasing`, `proc.__stack`. D246 moved the
scheduler out of `core` and into the backend (`m1b-source.md` §SO24), and
those names are gone. What exists is about 500 lines of JavaScript that
`Generate.CoreJS.Prim.taskHelpers` and `sourceHelpers` emit into every
program. `warts.md` X5 found that the mechanism's guarantees were specified,
as D103–D110 and D286, and its **mechanism** was not: the drain-and-swap queue, the wait
token, cancellation that hands back a task, `runMain`'s exit protocol. A second
backend could only have learned them by reading the emitted JavaScript.

**D350 · This section is the scheduler's specification.** It is written from
the emitted helpers as they stand (the fork at `515a8626`), in terms a backend
without JavaScript can implement. A backend's scheduler is held to it and to
the corpus cases each rule names. §E6 is superseded, and it is left as
written, as this document's other superseded sections are. What is
JavaScript's own is listed at the end so that nobody reproduces it.

### E18.1 · Tasks are values, and a process owns everything that moves

A task is an immutable tree of six kinds of node:

| node | holds | built by |
|---|---|---|
| SUCCEED | a value | `task_succeed` |
| FAIL | an error | `task_fail` |
| BINDING | a *start* function (§E18.4) | `source_*`, every `Task` extern, `spawn`, `kill`, the scopes |
| AND_THEN | a continuation and a task | `task_andThen` |
| ON_ERROR | a continuation and a task | `task_onError` |
| BRACKET | *release*, *use* and the task that acquires what they take (§E19) | `task_bracket` |

A node is a value and may be run by any number of processes at once, even
the same node: an extern with no arguments is one BINDING for the whole
program. So **no node holds run-time state.** Everything that changes belongs
to the process running it:

| process field | meaning |
|---|---|
| `root` | the task this process is working on, or *nothing* once it is killed or finished |
| `stack` | a list of frames, innermost first: CONTINUE-SUCCESS *k*, CONTINUE-FAILURE *k*, ACQUIRING *release* *use* (§E19), RELEASE *r*, or RELEASING *outcome* *context* (§E20) |
| `wait` | the identity of the wait in progress, or *nothing* |
| `cancel` | that wait's cancel function, or *nothing* |

`bracket acquire release use` is a BRACKET node over `acquire`. Its ACQUIRING
frame becomes a RELEASE of `release resource`, over `use resource`, when the
resource reaches it. A failed acquisition passes the frame, so it releases
nothing, which is §E2's clause 3. *Amended by Dnene251: it was `acquire`
followed by a BRACKET over `use resource`, so a process killed between the two
had no frame (§E19).*

### E18.2 · The step

A process advances by repeating, while `root` is not nothing:

1. **SUCCEED or FAIL.** Pop frames until the top is a CONTINUE of the same
   outcome. A popped RELEASE frame is not discarded. RELEASING, which holds this
   outcome and the context, takes its place, `release ()` becomes the root, and
   the step continues. When the handler's end reaches RELEASING, the frame is
   popped, its outcome is the root again, and the kills waiting for it are
   answered (§E20). A release handler is a
   `Task Never {}`, so the outcome cannot be replaced by a second failure. If
   the stack empties first, the process is finished. A SUCCEED that reaches an
   ACQUIRING frame replaces it with RELEASE, `release resource`, and `use
   resource` becomes the root. Otherwise apply the frame's continuation to the value,
   make the result the root, and pop the frame.
2. **AND_THEN or ON_ERROR.** Push CONTINUE-SUCCESS or CONTINUE-FAILURE with its
   continuation. The inner task becomes the root.
3. **BRACKET.** Push ACQUIRING with its two functions. The inner task becomes
   the root.
4. **BINDING.** Begin a wait (§E18.4) and **stop stepping this process.**

RELEASE matches neither outcome, so both unwinds reach it. That is §E2's
clauses 1 and 2 as a single control path. `bracket-release-on-failure`
and `bracket-nested` pin it: innermost first, on both paths out, with the
body's error surviving its release.

### E18.3 · The run queue

A process is **enqueued** when it is spawned and when a wait answers it. The
queue is drained in **batches**. The first enqueue while nothing is draining
starts a drain. The drain takes the whole queue as a batch and replaces it
with an empty one, steps each process in the batch in order, and repeats until
the queue is empty. An enqueue during a drain appends to the next batch and
returns.

What follows, and what a backend must keep:

- **No process steps inside another's step.** A process woken synchronously,
  by a wait answered inside a BINDING's start function, is stepped in a later
  batch and not recursively.
- **FIFO within a batch, batches in order.** `task-combinators` pins that
  answers are placed by the position of their task, not by the order they
  arrive in. P7 leaves the interleaving of `concurrent`'s children
  unspecified, and this rule is what JavaScript does, not a promise to a
  program.
- **One drain at a time.** On JavaScript that is a flag, since there is one
  thread. A backend with real parallelism needs the same property per process,
  that a process is never stepped by two threads at once, and §N7 is where
  that is designed.

### E18.4 · Waits

Stepping a BINDING calls its start function with an **answer** function.
First the process gets a fresh wait identity (`wait := new token`,
`cancel := nothing`):

- The start function may call `answer(task)` **before it returns**, which is a
  synchronous completion, **later**, or **never**. `answer` does anything only
  while the process's `wait` is still the token it was made for. It then
  clears `wait` and `cancel`, sets `root` to the task, and enqueues the
  process. A second answer, or an answer after a kill, finds a different
  token or none and is ignored. This is D286, and without it a killed process
  ran on when an operation with no cancel function finished
  (`m1b-source.md` §SO22.3). `task-cancel-stops` pins both halves.
- The start function returns a **cancel function** or nothing. It is kept only
  if the wait is still current when the start function returns, since one
  that answered synchronously has nothing to cancel.
- A cancel function returns nothing, or **a task that its own cancellation
  has left to do**. Only a scope (§E18.6) returns one.

`ffi-task-shapes` pins the three completions and a cancel through `race`.

### E18.5 · Cancellation hands back a task

`rawKill process` answers the task that the cancellation still has to run, or
nothing if there is nothing left. A process with a RELEASING frame is §E20's.
Otherwise:

1. If the process is waiting, clear `wait` and `cancel` **first**, so that a
   late answer is ignored whether or not the wait can be cancelled. Then call
   the cancel function if there was one, and put what it returns first in the
   list of steps. That orders an inner scope's releases before this process's
   own. If it is not waiting, it has an answer it has not stepped: give the
   answer back if it can be (D377), and otherwise find what it had acquired
   (§E19), whose release and any inside it come first.
2. Walk the stack from the innermost frame. Each RELEASE frame with a thunk
   adds the thunk to the steps and **clears it**, so that a second kill
   releases nothing twice.
3. Set `root` to nothing. **Only `root`**: a kill can come from inside a
   continuation the step is part-way through running, when a child of a scope
   fails and its handler cancels the siblings and itself, and the step reads
   `stack` again after that continuation returns.
4. Answer the steps in order as one task, each run after the one before, or
   nothing if there are none.

**Every caller waits for that task and does not merely start it.**
`Process.kill` answers when the cancellation is finished, and so does a scope
(§E18.6). That difference is what makes a release handler a guarantee and not
a hope (D106–D108). `concurrent-cancel-waits` pins it.

### E18.6 · Scopes: `concurrent` and `race`

Both are one scope over a fixed list of children. They differ only in what a
child's success means:

| | on a child's success | on a child's failure |
|---|---|---|
| `concurrent` | record it; answer SUCCEED of all results in argument order when the last arrives | settle with that failure |
| `race` | settle with that success | settle with that failure |

The first settle wins, on success or failure, which is D109. A timeout that
fails is what wins a `race` against work. `concurrent []` is SUCCEED `[]`
without a scope, and `race` cannot be given no tasks (D110). `map2` is
`concurrent` of two, then the function, unless an argument is already settled
(D606, `m3-sweep.md` §SW15). `task-race` and `task-combinators` pin
these.

The scope is a BINDING whose start function spawns one process per child, each
running the child with the success and failure handlers above. It keeps two
flags, *settled* and *abandoned*, and it settles **at most once**. To settle:

1. Mark settled.
2. `rawKill` every child. Killing a finished child costs nothing, and is how the
   winners are disposed of too. Collect what the kills leave, in child order.
3. If nothing is left, answer the outcome now. Otherwise spawn a process that
   runs what is left and then answers the outcome, **unless the scope has been
   abandoned meanwhile**.

The scope's cancel function marks it abandoned and answers what killing every
child leaves. So a scope cancelled from outside is waited for like any other
(§E18.5). This is D107 and D108: a scope does not complete before its
children, release handlers included (`concurrency-native.md` §N9.3).

### E18.7 · `main`, and how a program ends

`main : Task Never {}` runs in a process of its own (D72). The program ends in
exactly one of three ways, and each **ends the program**, even if a host
resource `main` opened would otherwise keep the host running (D257):

| how | report | status |
|---|---|---|
| `main` completes | nothing | 0, or what `Node.setExitCode` set |
| a crash, synchronously while `main` starts or in any later step | the error, on standard error | 1 |
| `main` is waiting and nothing still running can answer it | `main cannot complete: it is waiting for an event that nothing still running can deliver` | 1 |

Before exiting, **standard output and standard error are written through**,
since a pipe write is asynchronous on POSIX and exiting drops what is queued
(§SO12 measured 64 KiB of 8 MiB arriving). `main-exit-status`,
`main-crash-exit-status` and `main-stalled-exit-status` pin the three rows.

The third row is where a backend must decide something. On JavaScript it is
node's `beforeExit`, the event loop having emptied. Knowing that nothing can
answer means knowing everything that can still emit, which is timers, externs
holding a cancel, and foreign processes. That is `warts.md` X23 and the BEAM
survey's question, and until a backend answers it, the case is that backend's
divergence to record with a reason.

### E18.8 · `Source`

D71's mailbox is a queue of values, at most one parked reader and a closed
flag:

- `emit v`: ignored if closed. Otherwise it answers the parked reader with `[v]`,
  or appends `v` to the queue if nobody is parked.
- `next`: answers `[head]` if the queue is not empty, `[]` if closed and
  drained, and parks otherwise. Its cancel function unparks.
- `close` (`source_close`, and the `close` an extern is handed): sets closed, and
  answers a parked reader with `[]` rather than leaving it parked.

`next` answers an array and not a `Maybe`, so that no emitted helper names a
Geng constructor (D254). Nothing checks that there is only one reader (D245).
`source-fan-in` and `time-every` pin it.

*Amended by D377, 2026-09-19 (`m2-beam.md` §BM16).* **A kill gives back an
answer that was never read.** A reader answered with an event (by `emit` or by
a `next` that found the queue non-empty) is queued to step. If it is killed
before it steps, which is what a `race` does when a sibling settles it in the
same batch, the event goes back: to a reader parked on the source since, or to
the front of the queue. A closed source still delivers it before answering
`[]`, since it was emitted before the close. Once the reader has begun stepping
the answer, the event is read, and a kill from inside that step, the race's
winner killing itself as it settles, gives nothing back. On JavaScript the
answer is a SUCCEED node carrying a `giveBack` function, which `rawKill`
calls and the step clears. `source-race-give-back` pins both orders, and a
race against a sibling that fails at once, which lost the event before D377
with no extern involved. This rule is why `Source.next` inside a `race` loses
nothing on a scheduler that steps a whole tree, and D375's BEAM scheduler is
one.

*Amended by Dnene122, 2026-12-07 (`releasing.md` §RL19).* **A race keeps
what its readers took.** Two rules join D377's, on all three schedulers:

- **A reader's answer commits its race.** A process that steps a reader's
  answer, and is a branch of a race, cancels the race's other branches then.
  What those cancellations leave to do, their release handlers, runs when the
  race settles, which is when it ran before. The race answers when that branch
  does.
- **A race carries its winner's give-back.** A process that steps a reader's
  answer holds its give-back until it next waits. A race whose winner still
  holds one answers with a node that carries it (JavaScript: `giveBack` and
  `carried`; C: `A_CARRIED`; BEAM: `{carried_answer, Pid, E, V}`). So an outer
  race that kills the inner one before stepping its answer gives the item
  back. A carried answer gives back but does not commit the race around it,
  or a race that reads a signal and then waits, as `Os.Process.run`'s
  `givenUp` does, would cancel its sibling.

`source-race-shapes` holds both.

### E18.9 · What is JavaScript's and is not specified

- The numeric node tags and `$`, which exist for the REPL's printer.
- `A2` in `map2`, the curried call convention.
- `process.on("uncaughtException")`, `beforeExit` and the write-callback flush:
  the JavaScript form of §E18.7's three rows.
- The identity of a wait being a fresh object. Any value that is unequal to
  every earlier one will do.
- The recursion-free drain being a `while` loop over a swapped array. §E18.3's
  properties are what matter, and a BEAM backend may keep them with
  processes, as the survey's exit-signals question will decide.

Two behaviours stay open, as X5 said. A kill racing a settle inside the same
`concurrent` is not waited for (§E12), and `map2` is unexplainedly slow (X5,
§1.8). A backend that finds either is expected to report it rather than copy
it.

## E19 · Killed between the acquisition and the body — **Dnene251**

> **An acquisition that has been answered has acquired. If its process is
> killed before it goes on, what is pure between the answer and the resource is
> run to find the resource, and the resource is released. A wait there is not
> begun, and then nothing was acquired.**

*2026-12-28.* A process is answered in one batch of the run queue and goes on
in the next (§E18.3), and a kill can come between. The specification made
`bracket` an `andThen` after `acquire`, whose continuation pushed the RELEASE
frame, so in that state the resource was open and no frame said so. Nothing
released it. It was found writing the JVM's scheduler from §E18, and it was in
all three that were already there, since they are the same specification:

```gren
Process.spawn (Task.bracket (say "acquired") (\_ -> say "released") (\_ -> Process.sleep 50))
    |> Task.andThen Process.kill
```

printed `acquired` and never `released` on JavaScript, the BEAM and natively. A
scope does it with no `Process` in sight: a `race` or a `concurrent` whose
settle comes in the batch that answered a sibling's acquisition kills the
sibling there. That is §E2's clause 4 not held.

**The frame is there from the start.** BRACKET now holds `acquire` and pushes
ACQUIRING before it, which becomes RELEASE when the resource arrives. A kill
that finds a process with an answer it has not stepped, and an ACQUIRING frame
on its stack, goes on from the answer as the step would, through continuations,
`map`s and contexts:

- **It reaches the frame with a success.** That value is the resource, and
  `release resource` joins the steps.
- **It reaches the frame with a failure.** Nothing was acquired. If another
  ACQUIRING frame is further out, the failure may still be recovered from inside
  that one's acquisition, so it goes on. If none is, it stops, and nothing
  outside a bracket's acquisition is ever run by a kill.
- **It comes to a wait, or to a bracket of its own.** It stops, and nothing was
  acquired.
- **It passes a RELEASE frame**, which is an acquisition that is itself a
  `bracket`. That handler joins the steps first, so a lock is given up before
  the file it was held to open is closed, as without a kill.

The rest of the stack's releases follow, so the order is innermost first
throughout.

**Not chosen: release only when the answer is the resource itself.** It is
simpler, and `open path |> Task.map wrap` would leak. Running the pure steps is
running what the process was about to run, and they can have no effect.

**Not chosen: let the process run on to its next wait and kill it there.** It
is the same rule, but a kill would then finish in a later batch than the one it
came in, for every process and not only one that is acquiring.

**An event is given back and not released.** An acquisition that is
`Source.next`, or a race that carries one, keeps D377 and Dnene122: the event was
never read, so it goes back to its source.

**What is still the program's.** An acquisition that waits twice is two
acquisitions, and a kill at the second wait releases neither: each wants a
`bracket` of its own. And an operation that has not answered has not acquired by
this rule, though its host may finish it later; the answer is dropped (D286),
and what it carried is the row's to close.

`bracket-killed-after-acquire` holds each line of the rule, and failed in its
eight releasing rows on the three targets before the change. A row of
`geng_rt_rules.erl` holds the BEAM's own.

## E20 · Killed inside a release handler — **Dnene252**

> **A release handler that has begun runs to its end. A kill that comes while
> it waits lets it, and waits for it, and then runs the releases of the
> brackets around it.**

*2026-12-28, the same day.* The step took the RELEASE frame off the stack to run
its handler, as `andThen (\_ -> outcome) (release ())`. So a kill that came
while the handler waited found no frame, cancelled the wait, and answered. A
handler that flushes and then closes did not close. Measured with a handler that
is `Process.sleep 100` and then a write, killed at 30 ms: JavaScript, the BEAM
and native all answered at once and never wrote. The frame was cleared so that
no handler runs twice, and what it cost was that one might not run once.

A handler begun *by* a kill never had this: it runs in a process that nothing
has a handle to (§E12). This is the same promise for one begun by the body's own
end.

**RELEASING says that a handler is running, and for what.** It stays under the
handler with the outcome the handler was run on and the context to go back to.
`rawKill` of a process that has one:

1. Finds the **outermost** RELEASING frame, since a handler may hold a bracket
   whose own handler is running, and it is the whole handler that runs to its
   end.
2. Cuts the stack below it. The process is not otherwise touched: its wait
   stands, an answer it has not stepped is not given back, and it goes on until
   it reaches the frame, and there it ends.
3. Answers these steps: wait for that end; then what a kill of a process with
   RELEASING's outcome and the frames below would do, §E19's first. So a file
   opened under a lock is closed after the lock that was being given up is.

A second kill finds the frame again with nothing below it, and waits for the
handler as the first does.

**A handler that kills its own process** cannot wait for its own end. That kill
answers at once and takes effect when the handler ends. Two handlers that each
kill the other's process, or one that waits for a child that kills it, do wait
for each other for ever, as two tasks that each await the other do.

**What it costs.** A kill may now take as long as a handler that had begun, as it
always took as long as one that had not. A handler that never ends is a kill
that never answers, in both.

**On the BEAM a wait may be made in place** (D470, D476), inside the start
function, and a kill met there was thrown out through it, which lost the wait. It
is now put back in the mailbox while the wait becomes the scheduler's, which is
what a `sys` request met there already did, so every kill finds its process
waiting on a wait that still stands.

**Found on the way: a tree being killed did not take a server's reply.**
`sched_to_end`, the BEAM's loop from a tree's kill to its end, took answers and
not D445's requests or their time limits. A release handler that called a
`gen_server` when its whole tree was killed waited for ever, and so did the
killer. It takes both now.

`bracket-killed-while-releasing` holds the rule on every target and failed in
every section before. Eight rows of `geng_rt_rules.erl` hold the BEAM's waits in
place, the time limit and the reply: before, seven lost the handler's end and one
hung.
