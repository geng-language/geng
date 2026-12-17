# M2 · Erlang interop: the second half of M2

Status: **survey, written 2026-09-21, before any code.** §BM20.3 is finished,
and what `m2-beam.md` left for M2's second half is here: Erlang calling a Geng
function, a Geng `Task` in a `gen_server` callback, a supervised tree (D368),
and what crosses between the two. Every figure was measured on OTP 27.3.4.17
(§BM27), 16 schedulers, with the fork at `80bd5d48` and `core` at `b20d12c`,
by the programs in `bench/beam-interop/` (`run.sh` rebuilds and reruns all of
them). As with the other surveys, these sections stay as written when the work
lands below them.

*Checked against the tree on 2026-09-22, at `f362317`. Every section from §EI11
on is dated and says what it built, so what a re-check moves is a sentence
looking forward that a later section overtook: each is marked where it stands.
**§EI26 is where this half stands**, with every decision from D399 to D428 and
what is open; §EI27 builds D429 and probes the rest of what was open.
`m2-beam.md` §BM33 is the backend's own summary, and this half's numbers are in
it rather than repeated here.*

Governing decisions: **D367** (a stable term shape for `beam`-only packages),
**D368** (a supervised Geng task is a `Task Never {}`), **D370** (Geng-to-Geng
send waits), **D375** and **D376** (the scheduler and its exit rule), **D24**
and **D320** (the runtime axis and the target gate), **F3** (inbound
normalization), **D55** (no unscoped spawn), and `jvm.md` §V5 (D173) for
anything backend-shaped.

The probe application is `bench/beam-interop/src/Counter.geng`: a record
`State`, a custom type `Msg`, a pure `update`, a `Task` returning
`handle`/`fast`/`held`, a constrained `sumAll`, a `Shape` with awkward
constructor names, and one `erlang` extern. `Main` calls each of them, because
of §EI2's first finding.

---

## EI1 · What was asked, and what the probes added

`m2-beam.md` §BM20.3 closes by naming four things for this half: Erlang
calling a Geng function that returns a `Task`, the `gen_server` callback
(§BM4), `spawn_tree`/`kill_tree` for D368's supervised `Task Never {}`, and a
foreign process crashing inside a scope. §BM5.2 adds a fifth, a typed send to
a foreign pid, and D367 decides the term shape that all of them cross in.

`geng_rt` already has the entry points: `run/1` and `run/2`, `spawn_tree/2`
and `kill_tree/1`, `source_handle/1` for an implementation that emits, and
`geng_rt_rules` holds each to rows. What had not been tried was **a Geng
program built the way an Erlang caller needs it, called from Erlang**. The
probes found that this is where the gaps are. The runtime's entry points
mostly work. The build around them does not have what a caller needs:

| found | § |
|---|---|
| only what `main` reaches is emitted, and there is no build without a `main` | EI2 |
| a constrained function is exported only as `'sumAll$s0'`, `'sumAll$s1'`, numbered by the order the specializer met its uses | EI2 |
| two bad terms from Erlang are answered **silently wrongly**: an `Int` past 32 bits, and a `String` that is not UTF-8 | EI3 |
| F3's inbound normalization is not built on the BEAM at all, for externs either | EI3 |
| `geng_rt:run` inside a running tree is a bare `{badmatch, []}` | EI4 |
| a supervised tree exits `normal` when its supervisor shuts it down, which OTP reports as a `shutdown_error` | EI5 |
| a tree's process is not a `proc_lib` process and never answers a system message | EI5 |
| a `beam` project cannot declare `runtime = "beam"`, so every BEAM program in the tree says `node` | EI6 |
| `geng_rt_server`, `geng_rt_rules`' test glue, is carried into every build | EI2 |

---

## EI2 · What an Erlang caller can reach

A Geng module `Counter` in an application is the Erlang module
`app@Counter`, and `core`'s `Math.Fdlibm` is `core@Math@Fdlibm` (§BM17.3). A
binding whose body is a lambda of *n* parameters is exported as `f/n` and as
`f/0`, the curried value (C3), and a non-function binding as `f/0`. An
`erlang` extern is exported the same way, beside the bindings. So a call from
Erlang is an ordinary remote call, and `bench/fdlibm` has been making them
since §FD3 (`'core@Math@Fdlibm':log/1`).

| call from Erlang | µs a call |
|---|---:|
| `'app@Counter':update({add, 1}, S)`, a pure function, direct | 0.21–0.25 |
| the same through `update/0`, one argument at a time | 0.19 |
| `geng_rt:run('app@Counter':fast({add, 1}, S))`, a `Task` run to its answer | 0.46–0.50 |
| a trivial `gen_server:call` | 0.81–0.89 |
| the same server running `geng_rt:run` of a `succeed` in `handle_call` | 1.16–1.20 |
| the same server running `fast` | 1.25–1.32 |

**Running a Geng `Task` from Erlang costs about 0.3 µs on top of the call that
carries it.** A `gen_server` whose callback is Geng is a `gen_server` at the
price of one `run/1`, which is what §BM4 said and D375 made cheap.

*The first figure for the Geng `gen_server` was 214 µs a call*, which would
have been a finding and was not one. The probe's state carries a log, an
`Array`, and every `add` pushes to it. An `Array` is a flat tuple (C7), so each
push copies the whole log, and by the 50,000th call the copy was the cost:
5.4 µs a call over the first thousand, 12.5 over the second, 34 over the
fourth. `probe2.escript` separates the two. It is C7's cost and the same on
JavaScript, whose `Array` also copies on push.

**Only what `main` reaches is emitted.** `Counter` exposed `describe` and
`total`, and the first build left both out, since `Geng.Beam.Link` starts from
`main` as the JavaScript link does. An Erlang caller can call exactly the
functions some `main` happens to reach. And there is no build without one:
`geng make Counter` stops with `NO MAIN`, whose text still says *"When
producing an HTML file, I require that the given file has a `main` value"* on
a `beam` project, and then prints `Success!`.

**A constrained function has no name of its own.** `sumAll : Num a => Array a
-> a`, used at `Int` and at `Float`, is exported as `'sumAll$s0'/1` and
`'sumAll$s1'/1`, with no `sumAll`. Which is which is the order R1's
specializer met the uses: the `Int` copy is `$s0` because `main` happened to
mention it first. An unspecialized `sumAll` would take a `Num` witness as its first argument
(R1: a witness is a record), which an Erlang caller has no way to build.

**`geng_rt_server` is in every build.** Its header says it is *"glue for
`geng_rt_rules`, not part of the runtime"*, and it is one of the three
modules `Geng.Beam.Runtime.sources` carries, so every `app.ebin/` has a
`gen_server` callback module no program uses.

---

## EI3 · What crosses: D367 as built, and what Erlang can hand in

The shapes are D367's, and the emitter writes them in `-spec`s and
`-type`s (§BM26):

```erlang
-type msg() :: {add, integer()} | reset | {named, #{by := integer(), label := binary()}}.
-type shape() :: {bigCircle, float() | nan | infinity | neg_infinity} | unitSquare | {hTTPError, #{code := integer()}}.
```

- **A constructor's atom is its name with the first letter lowered**, so
  `BigCircle` is `bigCircle` and `HTTPError` is `hTTPError`. Nothing is
  special-cased, so `Result` is `{ok, V}` and **`{err, E}`**, not Erlang's
  `{error, E}`, and `Maybe` is `{just, V}` and `nothing`, not a value or
  `undefined`. A `Bool` is `true` and `false` (§BM17.3), and `Ok` is `ok`,
  the two places where the rule happens to give Erlang's own spelling.
- A record is a map keyed by its fields' atoms, an `Array` a flat tuple, a
  `String` a UTF-8 binary, a `Float` a float or one of A1's three atoms, and
  a `Task` is `geng_rt`'s node, which the `-spec`s write as `any()`.

`probe.escript` hands `Counter`'s functions the terms an Erlang caller could
plausibly get wrong:

| handed in | what happened | kind |
|---|---|---|
| `{add, 1 bsl 40}` to `update` | `count` is `0` | **silently wrong** |
| `2147483647 + 1` through `update` | `-2147483648` | right: D2's wrapping |
| `{add, 1.5}` | `badarith` in `geng_prim:wrap32` | a crash, at the use |
| `{subtract, 1}` | `case_clause` in `update` | a crash, at the use |
| a record missing `by` | `{badkey, by}` | a crash, at the use |
| a record with an extra field | accepted, the field ignored | harmless |
| a list where an `Array` is | `badarg` in `tuple_to_list` | a crash, at the use |
| `<<255, 254, 65>>` to `String.count` | `3` | **silently wrong** |
| `"abc"`, a charlist | `function_clause` in `codepoints_in` | a crash, at the use |
| `undefined` for a `Maybe` | `case_clause` | a crash, at the use |

**Eight of ten crash, and they crash late.** Each is reported where the value
was used, in a `geng_prim` or emitted frame, not where it came in: the
`badarith` names `wrap32`, not the call that handed a float to an `Int`. That
is the BEAM's usual behaviour, and a supervisor will restart whatever it was.
**The other two are the ones that matter.** An `Int` past 32 bits and a
`String` that is not UTF-8 are values no Geng expression can make, and every
operation after them assumes they cannot exist. That is F3's "sharp edge"
exactly, at a boundary F3 was not written for.

**F3 is not built on the BEAM, for externs either.** `Geng.Beam.Emit`'s one
inbound check is D203's, an extern whose success type is `{}` succeeding with
`#{}` whatever the implementation handed back. Its comment says so, and that
*"what Erlang can hand back is a question for the commit that has externs
with scalar results to hand to"*. That commit has not come. `core`'s ten
`erlang` rows answer `{}` or build their value through a Geng function they are
handed (D192's builder shape: `Time.nowWith` hands it an `Int64`, `Random`'s
`entropyWith` two `UInt32`s, `getZoneNameWith` a `String`), so the scalars
already cross, as arguments Erlang passes to a Geng function, unchecked. They
come from `core`'s own implementations, which are held by
`geng_core_ext_rules`. **A `beam` package is the first
place a stranger's Erlang hands Geng a value**, through an extern's `Succeed`
or through a call like the table's. Both are F3's boundary, and both need the
same generated normalizer, built from the declared type.

---

## EI4 · Running a `Task` from Erlang

`geng_rt:run/1` answers `{ok, V}` or `{error, E}` in the caller's process, and
`run(fast({add, 500}, S))` is `{error, <<"too big">>}`. What §BM4 said stands.
The probes added two things:

**A second `run` in the same process is a bare `badmatch`.** `run/2` begins
`undefined = get(geng_queue)`, since the scheduler keeps its state in the
process dictionary, one scheduler per process (D375). So a tree that reaches
Erlang code that runs another tree crashes:

```
{badmatch,[]}  in geng_rt:run/2, line 142
```

The probe reached it twice: an `erlang` extern whose implementation calls
`geng_rt:run` (`interop_ext:reenter/3`), and a `binding` doing the same. It is
not reachable from Geng alone. It is reachable from any Erlang library that
takes a callback and calls it synchronously, which is most of them. **The
crash is right and the report is not.** A nested run in the same process
would block the outer tree for as long as the inner one ran. D375 already has
the answer for blocking work, `call_blocking`, which runs it in a helper
process. What is missing is an error that says so.

**A `gen_server` shut down during a callback runs no release handlers**, as
§BM4 predicted. `probe.escript` starts `geng_rt_server` linked, calls it with
`held`, a callback that holds a `bracket` and sleeps, and sends the server
`exit(Pid, shutdown)`. The server exits `shutdown` and the release never
writes. `run/1` does not know the server's parent, so the parent's exit is not
a cancellation. §BM4's fix, a wrapper that passes the parent to `run/2`, is
not built. `spawn_tree` shows it would work (§EI5).

---

## EI5 · A supervised tree (D368)

`probe3.escript` starts an OTP supervisor whose one child's start function
calls `geng_rt:spawn_tree(Held, Report)`, so the tree's process is linked to
the supervisor, which is its D376 parent.

| probe | answer |
|---|---|
| `supervisor:terminate_child` while the tree waits inside a `bracket` | the release runs, **and the tree exits `normal`** |
| what the supervisor logged for that | `SUPERVISOR REPORT … errorContext: shutdown_error, reason: normal` |
| `exit(Child, boom)` | the supervisor restarts it, and logs `child_terminated, reason: boom` |
| the tree's `initial_call` | `{erlang, apply, 2}`: not a `proc_lib` process |
| `sys:get_status(Child, 500)` | `timeout` |

**D376's parent rule works, and the exit reason is lost.** A tree cancelled by
its parent runs its releases and then returns from `run/2`, so the process
ends `normal`. A supervisor that asked for `shutdown` and got `normal` reports
a `shutdown_error`. So every orderly stop of every supervised Geng tree is
logged as an error. The reason the parent exited with is the one the tree
should exit with.

**A tree is not an OTP process.** It is started with `spawn_link`, so it has
no `'$ancestors'` or `'$initial_call'`, and a crash is not a `proc_lib` crash
report. And it never answers a system message: `sys:get_status` times out,
because the scheduler's `receive` is selective and a `{system, From, Req}`
matches none of its patterns. **Such a message is never taken out of the
mailbox.** §BM5 measured what a backlog costs every later `receive` (6.6 µs
behind 1,000 messages, 370 µs behind 100,000), and it found one backlog the
runtime left behind, late wait answers, which D286's rule now drops. A system
message is a second. So is anything else a foreign process sends to a tree's
pid, since nothing in Geng can receive it. It is not measured here, and it is
unbounded.

`Report` is not called when the tree is cancelled, only when it answers. For a
supervisor's child that is right, since there is nobody to report to, and
`spawn_tree`'s comment should say so.

---

## EI6 · The runtime axis: a BEAM program says it runs on `node`

`Compiler.Runtime` has D24's nine runtimes, `beam` among them, and builds
three: `any`, `browser` and `node`. An application with `target = "beam"` and
`runtime = "beam"` is refused before anything is compiled:

```
at application.runtime: the runtime "beam" is not one this compiler builds for; it builds for any, browser and node
```

So `bench/fdlibm/beam`, this survey's probe and every `geng-beam` corpus
project declare `runtime = "node"`. That means a BEAM program may depend on
`gren-lang/node`, whose 83 extern rows in 12 modules are all `js`, and is stopped only later by D320's gate. `m1b-manifest.md` §MF9.5
deferred this on purpose: *"`runtime` and `target` are not checked against
each other … until there is a second backend it could only be written, not
tested."* There is a second backend now.

**No `beam`-only package can exist yet**, since a package declaring
`runtime = "beam"` is refused the same way, and D367's promise is made to
exactly those packages. So the term shape that §EI3 measured has, for now, no
package to be held to.

**And a BEAM program has no platform beyond `core`.** It has `Console`,
`Time`, `Random` and `Process.sleep`. `geng_main:main/1` drops the escript's
command line, and its comment says why: *"`Node` is a JavaScript package and
the BEAM's answer to it is M2's second half."* `geng_rt:set_exit_code/1`
exists, and nothing on the BEAM can call it. The arguments, the environment
and the exit status are the smallest platform a program needs. Pids, `send`, a
monitor delivered into a `Source` (D376) and the OTP wrappers of §EI4 and §EI5
are what a Geng `gen_server` needs. All of them have been waiting for a `beam`
package, which §BM4 and §BM5.2 both named and nobody has started.

---

## EI7 · Sending to a foreign process

Not probed, because there is nothing to probe. §BM5.2's shape stands:
`send : Pid -> msg -> Task x {}` as a `beam` package extern, with the message
in D367's shape. Receiving is a `Source` fed by an implementation through
`geng_rt:source_handle/1`, which `geng_rt_rules` already holds. Three things
follow from the sections above:

- `msg` is a type variable at the extern, so F3 (as D199 amended it) passes
  it unchecked in both directions. A receiver that decodes what arrives into a
  typed `Source` is the same boundary as §EI3's, and it needs §EI3's
  normalizer at the message's type.
- A `Pid` is a handle, one of `Extern`'s opaque types, so a `beam` package
  owns it and `core` does not grow one.
- A foreign process that sends straight to a tree's pid, rather than through
  a `Source`'s process, adds to §EI5's backlog. The package's documentation
  has to say that a Geng process's pid is not an address, and hand out a
  `Source` for anything that wants one.

---

## EI8 · What the JVM will ask (`jvm.md` §V5)

Everything here is backend-shaped, and none of it touches portable code. That
is how it should stay. The JVM's versions of these questions are the same
questions: which Geng values a host caller may name (static methods on a
class per module), under what names (the specializer's copies again), in what
shape values cross (a record class and a sealed interface against a map and a
tuple), and what a host thread running a `Task` looks like. **The lesson to
carry over is §EI2's and §EI3's.** A library build with named roots, stable
names for them, and F3's normalizer at every entry point are properties of a
backend's link and emitter, not of the BEAM. They should be decided as such,
with the BEAM as the first backend to have them.

---

## EI9 · The questions that block, and the steps

Each question has a leaning. None is decided, since a decision here waits for
Gilbert (§BM12's practice).

**Q1 · What may Erlang call?** *Leaning: a library build whose roots are the
exposed values of the modules the command names.* `geng make Counter
--output=lib` on a `beam` project would link from `Counter`'s exposed values,
not from a `main`, and write `lib.ebin/` with no `geng_main`. An application
that has a `main` and also serves Erlang callers names both. `main` stays what
it is. The alternative, an attribute on each callable value, was also
considered. It marks the same set, at the price of a new attribute, and
`exposing` already says which values are a module's interface.

**Q2 · Under what name?** *Leaning: a root is exported under its Geng name,
and a root the specializer cannot give one name to is refused by name.* A
monomorphic root is already `f/n`. A root with a type variable and no
constraint is too, since D367's shapes carry any type through. A constrained
root, like `sumAll`, has no single copy. It is refused with a message that
says to expose a monomorphic wrapper: `sumInts : Array Int -> Int`. That keeps
the `$sN` names internal, where they can move.

**Q3 · What checks what Erlang hands in?** *Leaning: F3's normalizer, built
once from the declared type, run on every root's arguments and on every
`erlang` extern's `Succeed`.* §EI3's two silent answers are exactly F3's rows
for `Int` and `String`, and the extern boundary needs the same code. F3's
table already says what each row does on the BEAM, so the design is written
and only the building is left. What is not measured is the cost, which a root
pays per call and an in-Geng call never pays. The first step measures it
against §EI2's 0.21 µs before anything is decided about turning it off.

**Q4 · Is D367's spelling the one to promise?** *Leaning: yes, unchanged.*
`{err, E}` and `hTTPError` are unidiomatic, and every alternative is a special
case: `Result` as `{error, E}`, constructors in snake case, or a per-type
override attribute. Each makes the shape depend on something other than the
Geng declaration, and a stable shape that is simple to state is the point of
D367. A `beam` package can convert where a caller wants Erlang's own
`{ok, V} | {error, E}`. The one change worth making is documentation: the
rule, *first letter lowered, nothing special-cased*, written where a
`beam` package author will read it.

**Q5 · A nested `run`.** *Leaning: refuse it with a named error,
`{geng_rt, nested_run}`, and point at `call_blocking`.* Making it work would
mean saving and restoring the scheduler's state around the inner tree while
the outer one stalls. That is a blocking call inside a scheduler, which is
what D375 rules out.

**Q6 · A supervised tree as an OTP citizen.** *Leaning: three runtime
changes.* (a) A tree cancelled by its parent exits with the parent's reason,
so a `shutdown` is a `shutdown`. (b) `spawn_tree` starts the process with
`proc_lib`, for `'$ancestors'` and crash reports. (c) The scheduler's
`receive` takes system messages and answers them, `sys:get_status` at least,
and drops any other message that is not its own. That puts a bound on §EI5's
backlog, at the price of a foreign message to a Geng pid being dropped rather
than kept. Both (c)'s drop and D286's are a rule the runtime already follows,
applied to one more kind of message.

**Q7 · `runtime = "beam"`.** *Leaning: build it.* `Compiler.Runtime.isBuilt`
admits `beam`. A `beam`-target application may declare `beam` or `any`, and
`node` is refused against the `beam` target. That needs §MF9.5's table of
which runtimes each target reaches, and it can be tested now. The corpus's
`geng-beam` projects and the two benches move to `runtime = "beam"`.

**Q8 · The `beam` package.** *Leaning: one package, `geng/beam`,
`runtime = "beam"`, written after Q7 and built in this order:* the platform
(arguments, environment, exit status, which moves `geng_main`'s dropped
argument and `set_exit_code` to real callers); then the OTP wrappers
(`gen_server` with Geng callbacks that pass their parent to `run/2`, per
§BM4 and §EI4, and a supervised `Task Never {}` over §EI5's `spawn_tree`);
then `Pid`, `send`, `self` and a monitor into a `Source` (§BM5.2, D376). With
it, `geng_rt_server` leaves the carried runtime and goes back to being
`geng_rt_rules`' glue.

**The steps, in order:**

1. **Q7**, the runtime axis. It unblocks every package after it, and it
   changes every `geng-beam` project's manifest, so it goes first and alone.
2. **Q5 and Q6**, and `geng_rt_server` out of `Runtime.sources`: runtime-only
   changes, each with `geng_rt_rules` rows, and §EI4's and §EI5's probes
   written into rows.
3. **Q1 and Q2**, the library build: link roots and export names, in the
   frontend and in `Geng.Beam.Link`. `beam.py`'s link check has to learn a
   program with no `main`.
4. **Q3**, F3's normalizer on the BEAM, measured first, for extern results and
   for roots.
5. **Q8**, `geng/beam`, in the order above.
6. **A gate for it.** A corpus case is a program run by `run.py`, and an
   interop case is an Erlang driver calling a Geng library. *Leaning:* a
   `corpus/interop/` of library projects, each with an Erlang driver and an
   expected output, run by `beam.py` beside the link. That is where
   `bench/beam-interop`'s probes go when steps 2–4 turn their findings into
   rules.

**Small things found on the way**, for whichever step touches them (§EI13
took the first):
`NO MAIN`'s text says *"producing an HTML file"* on a `beam` project and is
followed by `Success!`, and a `Task`'s `-spec` is `any()`.

*Where they ended up. The HTML wording no longer reaches a `beam` build, which
has its own `NO MAIN` (§EI13). `Success!` after a refusal from the generate
stage is unchanged, on both targets. And a `Task`'s `any()` is not a defect but
§BM26.2's rule: the link keeps a declaration only where the program reaches its
constructors, and a `Task`'s values are the scheduler's nodes, so deriving an
atom from `type Task err ok = Task` would have been a confident lie.*

---

## EI10 · The decisions, 2026-09-21

Gilbert took all eight of §EI9's leanings as written, and the steps in §EI9's
order, the runtime axis first.

**D399 · What Erlang may call (Q1).** A `beam` build may be a library, whose
link roots are the exposed values of the modules the command names, rather
than a `main`. It writes an `.ebin` directory with no `geng_main`. An
application with a `main` names both.

**D400 · Under what name (Q2).** A root is exported under its Geng name. A
root the specializer cannot give one name to, a constrained value, is refused
by name, and the report says to expose a monomorphic wrapper. `$sN` names stay
internal.

**D401 · F3 on the BEAM (Q3).** F3's normalizer is generated from the
declared type and runs on every root's arguments and every `erlang` extern's
`Succeed`. Its cost is measured before anything is decided about turning it
off.

**D402 · D367's spelling is kept (Q4).** A constructor's atom is its name with
the first letter lowered, and nothing is special-cased: `{err, E}`,
`{just, V}`, `nothing`, `hTTPError`. The rule is documented where a `beam`
package author reads it.

**D403 · A nested `run` is refused by name (Q5)**, as `{geng_rt, nested_run}`,
and the report points at `call_blocking`.

**D404 · A supervised tree is an OTP process (Q6).** A tree its parent cancels
exits with the parent's reason. `spawn_tree` starts it with `proc_lib`. The
scheduler answers system messages and drops every other message that is not
its own.

**D405 · `runtime = "beam"` is built (Q7).** A `beam`-target application
declares `beam` or `any`, and a `js`-target one any of the three it has
always had. The pairs are one table in the frontend, §MF9.5's, and `node`
against `beam` is refused. The corpus's `geng-beam` projects and the benches
declare `beam`.

**D406 · The `geng/beam` package (Q8)**, `runtime = "beam"`: the platform
first (arguments, environment, exit status), then the OTP wrappers (a
`gen_server` whose callbacks pass their parent to `run/2`, and a supervised
`Task Never {}`), then `Pid`, `send`, `self` and a monitor into a `Source`.
`geng_rt_server` leaves the carried runtime when the wrappers exist.

---

## EI11 · D405: `runtime = "beam"` is built — **DONE, 2026-09-21**

§EI9's first step. A `beam` application declares `runtime = "beam"`, a
`beam`-only package can exist, and a `beam` program can no longer say it runs
on `node`.

**What changed.**

- `Compiler.Runtime.toPlatform` (`compiler-common`) builds `beam`, so
  `isBuilt` admits it. **It is built as `node`, not `common`.** The first
  draft mapped it to `common`, on the reasoning that a platform is what the
  backend checks a `main` against and a BEAM `main` asks nothing of Node's.
  The probe's first build answered `BAD MAIN TYPE`: in `Core.Lower.Module`,
  `mainOf` accepts a `Task` main only on `P.Node`, and `common` accepts no
  `main` at all. So a platform decides one thing in the backend outside
  JavaScript's output, the `main` it accepts, and `node`'s is D72's `Task
  Never {}`, which is a BEAM program's too. Nothing of Node's reaches a `beam`
  build through it: D320's gate and the table below keep the `node` package
  out. The one place the substitution shows is the wire's `Program.runtime`,
  which says `RUNTIME_NODE` for a `beam` build. No backend reads that field,
  so `RUNTIME_BEAM` waits until one does, and that is a wire change of its own.
- An application's outline (`compiler-node`'s `Compiler.Outline`) holds a
  `Runtime` where it held a `Platform`, since a `Platform` cannot say `beam`.
  `appPlatform` gives the backend's view. `Init`, `PackageInstall` and `Run`
  in the fork read it.
- **`runtimesFor`, §MF9.5's table**, is checked when the manifest is read:
  `beam` reaches `any` and `beam`; `js` and `wasm` reach `any`, `browser`
  and `node`; and `native`'s row names `any`, `os` and the four below it, but
  none of those is built, so a `native` application is refused on its runtime
  first. A mismatch is refused at the manifest:

  ```
  at application: the runtime "node" is not one the target "beam" reaches; it reaches any, beam
  ```

- An application's `toToml`, which only `geng init` calls, writes its
  `target` when it is not `js`. It had dropped it.

**What it measured.** The interop probe builds and runs with `runtime =
"beam"`, and its figures are §EI2's. A scratch `beam`-only package
(`runtime = "beam"`, `target = ["beam"]`, one `erlang` extern answering
`erlang:system_info(schedulers_online)`) builds into a `beam` application,
which prints `schedulers 16`. A `node` application depending on it is
`INCOMPATIBLE RUNTIME`, by D24's existing check, with nothing added for it.

**The corpus.** `run.py` writes `runtime = "beam"` for any project built for
`beam` and leaves `gren-lang/node` out of its shell, whether the target is
`geng-beam` or the case sets `target = "beam"`. A reject case built for `beam`
is about something else and must not trip on the runtime first. `geng-beam`
is unchanged at 107 pass, 2 diverge and 25 skip, since the cases that import
`node` are the `node` feature's, which it already skipped. Two reject cases,
`runtime-node-for-beam` and `runtime-beam-for-js`, hold the table on every
Geng target. They are the first reject cases whose report is a refused
manifest. That report's heading names the file by its absolute path, wrapped at
the terminal's width, so `run_reject` normalizes the heading to
`-- FAILED TO READ OUTLINE - geng.toml` before it compares. `bench/fdlibm/beam`
and `bench/beam-interop` declare `beam`.

**Eleven gates in 2,546 s.** `run` is 1,341 pass, 35 diverge, 160 skip: the
two reject cases' fourteen passes and stock Gren's two skips, and nothing else
moved. No golden moved, since a manifest's runtime reaches no Core.

---

## EI12 · D403 and D404: the runtime's half — **DONE, 2026-09-21**

§EI9's second step: a nested `run` refused by name, a supervised tree as an
OTP process, and `geng_rt_server` out of the carried runtime. Every change is
in `geng_rt.erl` and `harness/beam.py`. No emitted code moved.

**D403.** `run/2` checks for a scheduler already in the process and raises
`{geng_rt, nested_run}`, where it had matched `undefined = get(geng_queue)`
and crashed with `{badmatch, []}`. The comment says why and names
`call_blocking` as the way to run a tree from inside another. The probe's
re-entrant extern now reports `{geng_rt, nested_run}`.

**D404, and its scope.** (a) A tree cancelled by its parent exits with the
parent's reason, and a `kill_tree` still exits `normal`, since `killed` now
takes the reason it was cancelled for. (b) `spawn_tree` starts the tree with
`proc_lib:spawn_link`. (c) The scheduler answers `{system, From, Req}` through
`sys:handle_system_msg`, and `geng_rt` exports `system_continue/3`,
`system_terminate/4`, `system_get_state/1` and `system_code_change/4`. It drops
every other message that is not its own.

**(c) is built only for a tree that owns its process**, and that is a
narrowing of D404's words that the decision's own question (§EI9 Q6, *a
supervised tree*) supports. Writing it found the reason. A tree run by `run/1`
in somebody else's process shares that process's mailbox. The `gen_server`
of §BM4 runs its Geng callback that way, and while the callback waits, the
server's next `gen_server:call` is queued in the same mailbox. A scheduler
that dropped foreign messages there would drop that call. One that answered
`sys` there would answer for the Geng tree and not the server. So
`spawn_tree` marks its process as owned (`geng_owned` in its dictionary), and
only an owned scheduler takes system messages and drops the rest.
`Task.parallel`'s remote children and `run_main` are not marked. Nothing but
the runtime knows their pids, and marking them waits for a reason.

`sys:get_state` on a tree answers `#{geng_tree => #{processes => N, queued =>
M}}`, a summary, because the scheduler's state is the process dictionary.
`sys:terminate` is a cancellation: the releases run and the tree exits with
the reason given. `sys:suspend` parks the tree in `sys`'s own loop, and
answers that arrive meanwhile wait in the mailbox for `resume`.

**What holds it: eight `geng_rt_rules` rows** (`otp_rows/0`, 41 rows in all).
The nested run is refused and the outer tree still finishes. A parent's
`shutdown` releases and exits `shutdown`, unreported. `kill_tree` exits
`normal`. The tree has its parent in `'$ancestors'` and has an
`'$initial_call'`. `sys:get_state`, `suspend` and `resume` work while a tree
waits. `sys:terminate` runs the releases and exits with its reason. A
thousand foreign messages leave an owned tree's queue empty and the tree still
answers. And a `gen_server` call queued behind a slow Geng callback is
answered. Against the runtime as it was, six of the eight fail. The other two,
`kill_tree` and the queued call, hold either way, as rows that guard what the
change must not break.

**From Erlang, rerun** (`bench/beam-interop/run.sh`). The supervisor's
`shutdown_error` report for an orderly stop is gone, `sys:get_status` on a tree
answers where it had timed out, and a crash is still restarted with
`child_terminated, reason: boom`. A `gen_server` shut down during a callback
still runs no release. That is D406's wrapper, which passes the server's
parent to `run/2`, and it is step 5's.

**`geng_rt_server` is not carried.** `beam.py`'s `carried()` leaves out a
named set, `GLUE`, beside the `*_rules` modules, so `Geng.Beam.Runtime`
carries three modules, and `geng_escript.erl`'s comment no longer says the
glue goes into every archive. `bench/beam-interop/run.sh` compiles it for its
own probes.

**The gates.** Ten of eleven passed together in 2,542 s, with `run` unchanged
at 1,341 pass, 35 diverge and 160 skip. `beam` failed, and the failure was
the change's own: `dialyzer` found a 31st clause where §BM26.3 records 30,
namely *"Function system_terminate/4 has no local return"*. That is true and is
what `sys` asks of the callback, since `killed` ends the process. So the
callback's `-spec` says `no_return()`, and the recorded count stays 30. `beam`
alone after that: 41, 237 and 13 rows held, link 134 of 134, dialyzer at its
30. The only change after the ten passed is that `-spec`.

---

## EI13 · D399 and D400: the library build — **DONE, 2026-09-21**

§EI9's third step. A `beam` build's roots are the named modules' exposed
values beside any `main`, a build with no `main` is a library, and a
constrained root is refused by name.

**The roots are the compiler's.** `Generate.coreRoots` (the fork's
`builder/`) answers each named module's `main` and, on the `beam` target, its
exposed values, `Core.Module`'s `exports`, which C19's lowering already kept.
The roots reach `Geng.Beam.Link` in `program.corepb`'s `roots` (D378), so the
link, the emitter and the wire needed no change for them. The order is
module, then name, as before. JavaScript keeps `main` alone, since a
JavaScript build of a module with no `main` is refused already, and so no
`js` program's roots moved. No corpus root module exposes more than `main`
(the five `shape: main` cases and the generated runner all say
`exposing (main)`), so no `geng-beam` program's roots moved either.

**What a build is now** (`terminal/Make.hs`'s `beamBuild`). A `beam` build
stages its Core whatever its output is, where it had gone through the Node
platform's cases and so needed exactly one `main` for `--output` and silently
generated nothing with none. So:

| `geng make` on a `beam` project | builds |
|---|---|
| `Main`, which has a `main` | the program, as before: `app` and `app.ebin/` |
| `Library`, with no `main` | a library: `app.ebin/` with `Library`'s exposed values exported, no `geng_main`, no escript |
| `Main Library` | the program, and `Library`'s exposed values exported beside `main` |
| `Main Other`, both with a `main` | refused, `TOO MANY MAINS`: a BEAM program has one entry point |
| `Types`, exposing no value and no `main` | refused, `NOTHING TO BUILD`, rather than a directory holding only the runtime |
| any of them, `--output=/dev/null` | nothing, as before |

`Geng.Beam.Emit` writes `geng_main` only for a program with a `main`, and
`Terminal.Beam` runs the escript writer only then. A library's `--output`
names the `.ebin` directory and nothing else. Its escript path is left alone,
since a library writes nothing there, and clearing a file of the user's that
happens to share the name would be worse than leaving a stale one.

**`geng run` on a library is `NO MAIN`.** Before this, the compiler refused a
module with no `main` under `geng run` itself, through `hasOneMain`. Now
that module is a library and the build succeeds, so `geng run` ended in
`escript: Failed to open file .gren/app`, or ran whatever an earlier
`geng run` had left there. `Terminal.Beam.forgetProgram` removes `.gren/`'s
escript before the build, since that path is the compiler's own, and
`requireProgram` refuses by name when the build left none:

```
-- NO MAIN ---------------------------------------------------------------------

geng run runs a program, and Library has no `main`, so for the beam target it
builds as a library: its exposed values, for Erlang to call.
```

**D400.** `Generate.checkRoots` looks at each root's declared type in the
front end's Core, and a `TForall` with a constraint is `Exit.GenerateConstrainedRoots`:

```
-- CONSTRAINED VALUE FOR ERLANG ------------------------------------------------

A build for the beam target exports every value the modules it builds expose, so
that Erlang can call it by its name, and these have a constraint:

    Counter.sumAll, constrained by Num
```

and then says to expose a wrapper at one type. It runs where the Core is made,
before any stage is written, so a staged build's second process never sees a
program the first refused. Only a `beam` root can be constrained, since a
`main` is a `Task Never {}`. So a module like the probe's `Counter`, which
exposes `sumAll`, can be named in a `beam` build only once `sumAll` leaves
its `exposing`. `bench/beam-interop` names `Main` alone and is unchanged.

**What an Erlang caller sees**, measured on `corpus/interop/library-roots`:

- Every exposed value is exported under its Geng name, at C3's arity:
  `update/2` and `update/0`, `init/0`. A point-free binding,
  `total = Array.foldl (+) 0`, has no lambda for a body and is `total/0`
  alone, so Erlang calls `(L:total())({4, 5})`. That is the calling convention
  as it has always been, and the case pins it. Whether a root should be
  eta-expanded so that it has its type's arity is a question for whoever
  first finds `/0` awkward, and is not decided here.
- An unconstrained polymorphic root, `pair : a -> b -> {…}`, is one function,
  `pair/2`, as §EI9 Q2 said.
- **`'sumAll$s0'` is still in the `-export` list.** D400 says `$sN` names stay
  internal, and they do in the sense that matters: nothing names or promises
  them. They are exported because the emitter exports every binding it
  emits, which is how one emitted module calls another. Narrowing `-export`
  to roots and cross-module references is possible, and is worth doing when
  something reads an export list, `-spec`s for a package's documentation for
  instance. Nothing does yet.
- A value no root reaches is not emitted at all (`unreached/1` is not
  exported). The library's `lib.ebin/` is five emitted modules
  (`app@Library`, `core@Array`, `core@Basics`, `core@String`, `core@Task`),
  the carried runtime (`geng_rt`, `geng_prim`) and `core`'s five extern
  modules.

**What holds it.**

- `corpus/interop/`, §EI9 step 6's directory, begun here because this step
  needed a rule and a library is not a program `run.py` can run. A case is
  sources, the modules `geng make` is given (`case.json`'s `modules`), an
  Erlang `driver.erl` whose `main/0` prints what it called, `expected.txt`,
  and, for a build with a `main`, `main.txt`, what the escript prints.
  `beam.py`'s `run_interop` builds each with `--output=lib`, holds it to its
  shape (`geng_main.beam` and the escript exist exactly when there is a
  `main.txt`), and runs the driver with `erl -pa lib.ebin`. Two cases:
  `library-roots` (twenty rows: D367's shapes in and out, a `Task` through
  `geng_rt:run`, a curried call, what is and is not exported, no
  `geng_main`) and `main-and-library` (the escript runs `main`, and Erlang
  calls a `Greeting` value `main` never reaches). Both expectations were
  written from D367 and C3 before the first run, and both passed on it.
  `Make.hs` as it was refuses both builds, going by its code rather than a
  run: `library-roots`'s one module has no `main` (`NO MAIN`, through
  `hasOneMain`), and `main-and-library` names two modules for one executable
  (`TOO MANY FILES`).
- `reject/beam-constrained-root` and `reject/beam-nothing-to-call`, which set
  `target = "beam"` and so run on all seven Geng targets, wording recorded
  for `geng-hs`.

**Found on the way, not changed.** A `beam` build that the compiler refuses,
for a type error as much as for anything here, leaves `<output>.ebin/geng-build/`
behind, and `Terminal.Beam.prepare` has already cleared the previous build's
modules out of `<output>.ebin/` by then. So a failed build costs the last good
one. Registered in `open-items.md`. And every refusal from the generate stage
is followed by `Success!` (§EI9's small things), on both targets, since
the build's progress report finishes before `Generate` runs. The other half
of that small thing, `NO MAIN`'s text about an HTML file, no longer reaches a
`beam` build, since a `beam` build no longer goes through `hasOneMain`.

**The gates.** Eleven of eleven in 2,625 s, `fmt-fuzz` left out since no
syntax moved. `run` is 1,355 pass, 35 diverge and 162 skip. The two reject
cases account for all of the movement from §EI12: fourteen passes, and stock
Gren's two skips. `beam` holds both interop cases, the link at 134 of 134,
and dialyzer at its 30 dead clauses. No golden moved, since no `js` root and
no corpus program's `beam` roots changed. `cabal test` is 400/0.

---

## EI14 · D401: F3's normalizer on the BEAM — **DONE, 2026-09-21**

§EI9's fourth step. What Erlang hands Geng is checked against its declared
type: every argument of a root an Erlang program calls, and everything an
`erlang` extern hands back. D401 asked for the cost to be measured before
anything is decided about turning a check off, and §EI14.4 has it. Nothing is
turned off.

### EI14.1 · What is built

- **`geng_in`**, a fourth carried runtime module beside `geng_rt`, `geng_prim`
  and the escript writer. It holds F3's scalar rows. An integer of the right
  kind is masked to its width. A value of the wrong kind, or one no Geng value
  can be, is a **boundary crash**: `erlang:error({geng_boundary, Where, Given,
  Says})`, raised where the value comes in, with `Where` naming the call and
  the argument or result, `Given` the term, and `Says` what the type admits.
  `String` is checked with `unicode:characters_to_binary/1`, a BIF. It
  refuses surrogates, overlong forms, code points past U+10FFFF and truncated
  sequences exactly as a `/utf8` match loop does, and costs 59 ns on 14 bytes
  and 3.9 µs on 14 KB against the loop's 112 ns and 26 µs.
- **`Geng.Beam.Inbound`** generates the rest from the declared type: one local
  function `'$in$N'(Where, Value)` per type a module needs, the type
  instantiated rather than abstracted over its parameters. So `Maybe Int` is a
  `case` with two clauses and a local call, not a function handed a function.
  A record gets F3's record row, exact fields, **extra fields dropped**, by
  building the map afresh. A custom type gets its constructor row, the tag and
  the arity. An `Array` is checked elementwise, or only as a tuple when its
  element type is a variable. A function Erlang hands in is checked to be a
  `fun/1` and wrapped so that what each step of its curried chain answers is
  checked as it is applied. `Link.Program` now carries every data declaration
  (`declared`), because a type may appear only in a root's signature.
- **A root has two entries.** Its body is emitted as `'f$geng'`, and every
  Geng reference to it calls that. `f/n` under the Geng name (D400) runs each
  argument through its normalizer and calls `'f$geng'`, and `f/0` is the
  curried chain over the checked `f/n`. So a check is paid by Erlang callers
  and never by Geng ones. A root whose type has more arrows than its body has
  parameters (`total = Array.foldl (+) 0`) answers a function, and
  `geng_in:fn_out` wraps it so that the arguments Erlang applies it to are
  checked. A module's `main` is not a checked root, since `geng_main` enters it
  and nothing is handed in. The checked entry's `-spec` takes `term()` for
  each argument (`Spec.boundary`), which is what it accepts.
- **An extern's way back in.** A pure extern's result, what `Succeed` and
  `Fail` are called with, the arguments an implementation applies a Geng
  callback to, and each event it emits into a `Source` (through a new
  `geng_rt:source_handle/2`) are all checked. D203's `{}` is `geng_in:unit`
  now, the same substitution as before. An extern that is also a root is
  checked both ways.
- **Believed, not checked**: a type variable (D200), and the types whose
  values are the runtime's rather than their declaration's (`Task`, `Source`,
  `Process.Id`, `Extern.Handle` and the two `Transient`s, each declared with a
  constructor the compiler replaces). A value inside a believed type is not
  looked at.

### EI14.2 · Two choices F3 left open, for the BEAM

- **A float where the type says `Int` is a boundary crash.** JavaScript's
  wrapper takes any `number` and truncates it with `| 0`, since a JavaScript
  number is both. Erlang keeps integers and floats apart, so `1.5` is not an
  `Int` of any width. `accept/ffi-normalization`'s `Int, 1.5 = 1` is a
  JavaScript row and stays one.
- **An integer where the type says `Float` is a crash too**, as F3's BEAM row
  says ("a bare Erlang `float()` is accepted; the A1 sentinels are accepted;
  anything else is a boundary crash"). `1` is not `1.0` to Erlang either.

### EI14.3 · §EI3's ten, again

| handed in | before | now |
|---|---|---|
| `{add, 1 bsl 40}` to `update` | `count` is `0`, silently | masked to `0` at the boundary: the same answer, now one every later operation agrees with |
| `{add, 1.5}` | `badarith` in `geng_prim:wrap32` | boundary crash, `Boundary.msg, argument 1: 1.5 is not Int` |
| `{subtract, 1}` | `case_clause` in `update` | boundary crash naming `Msg` and its three shapes |
| a record missing `by` | `{badkey, by}` | boundary crash, `a record with the fields by, label` |
| a record with an extra field | accepted, the field kept | accepted, the field dropped |
| a list where an `Array` is | `badarg` in `tuple_to_list` | boundary crash, `Array, which is a tuple` |
| `<<255, 254, 65>>` as a `String` | `3`, silently | boundary crash, `String, which is well-formed UTF-8` |
| `"abc"`, a charlist | `function_clause` in `codepoints_in` | boundary crash, `String, which is a UTF-8 binary` |
| `undefined` for a `Maybe` | `case_clause` | boundary crash naming `Maybe` and its two shapes |

The two silent rows are the ones F3 exists for, and neither is silent now.

### EI14.4 · What it costs

`bench/beam-interop/f3/run.sh` builds `corpus/interop`'s `library-roots` and
`normalize` as one library, then times each checked root against its own
`'f$geng'`. Each figure is the best of five runs, each run in a fresh
process. OTP 27.3.4.17, 16 schedulers.

| µs a call | checked | unchecked | the check |
|---|---:|---:|---:|
| `int(7)` | 0.007 | 0.006 | 0.000 |
| `describe({just, 4})` | 0.142 | 0.136 | 0.006 |
| `update({add, 1}, S)`, `S`'s log empty | 0.211 | 0.176 | 0.035 |
| the same, 10 strings in the log | 0.493 | 0.232 | 0.261 |
| 100 strings | 3.140 | 0.714 | 2.427 |
| 1,000 strings | 32.46 | 7.84 | 24.62 |
| 10,000 strings | 327.3 | 49.8 | 277.5 |
| `sumInts`, 10 `Int`s | 0.335 | 0.251 | 0.084 |
| `sumInts`, 1,000 `Int`s | 34.50 | 21.43 | 13.07 |
| `string`, 14 bytes | 0.060 | 0.044 | 0.017 |
| `string`, 1,400 bytes | 3.636 | 3.229 | 0.407 |
| `twice`, an Erlang fun called twice | 0.023 | 0.007 | 0.016 |
| `give`, an extern's `Int` result, against calling the implementation | 0.024 | 0.010 | 0.014 |

**A scalar costs nothing worth naming, and a structure costs its size.** A
scalar argument, a small custom type, an extern's scalar result and a
function's wrapping are each under 40 ns. That is a fifth of §EI2's 0.21 µs
at most. A structure is walked whole on every call: about 25 ns per string of
an `Array String`, most of it the UTF-8 check and rebuilding the tuple, and
13 ns per `Int`. So a caller that hands a root the same large value every time
pays for it every time. At 1,000 strings that is 3.1 times the call itself.

That is exactly the `gen_server` whose state is a Geng value and whose
callback is a root, if the server hands its state back through `update/2` on
every call. **Not decided, and for Gilbert** (D401 said the cost comes first).
The leaning is to keep every check, because a state that came out of Geng does
not need to go back through a root. D406's `gen_server` wrapper is Geng's own,
so it can hold the state and call `'update$geng'`. The check is then paid on
the message, which is what an Erlang caller actually hands in. A per-root
attribute that turns the check off is the other shape. It would make F3's
sharp edge the author's choice, which F3 was written to prevent.

### EI14.5 · Found on the way, and fixed

- **A tree that crashed out of `geng_rt:run` left its scheduler behind.**
  `run/2` erased its three process-dictionary keys only on the way out of a
  tree that answered. A crash, a boundary crash now as much as a
  `Debug.todo`, left every `{gp, _}` and `{scope, _}` entry in the caller's
  process. So the next `run` in that process was refused as D403's
  `nested_run`, and before D403 it was a `badmatch`. That means any
  `gen_server` that caught a crash in its Geng callback could never run Geng
  again. `run/2` now clears everything the scheduler owns in an `after`. A
  `geng_rt_rules` row holds it (42 rows): it fails on the runtime as §EI12 left
  it, with `{geng_failed, refused}`, and holds now. `corpus/interop/normalize`
  found it, as its first row after a crash inside `run`.
- **A type named in a spec had no module to be declared in.** A root's
  signature may mention `Maybe` where nothing reaches a binding of `core`'s
  `Maybe` module. The spec then named `'core@Maybe':'maybe'(…)`, a type in a
  module that was never written, which `dialyzer` reports as unknown. The
  emitter now writes a module for every home of a reached data declaration,
  holding only its `-type`s when it defines nothing reached.

### EI14.6 · What holds it

- **`corpus/interop/normalize`**: 58 rows. Every scalar row of F3, masked and
  crashing; an `Array`, a `Maybe`, a custom type and a record, each handed a
  good value and a bad one; a root's curried entry; an Erlang function handed
  in, answering well and badly and with the wrong arity; and each way an
  `erlang` extern hands a value back (a pure result, `Succeed`, `Fail`, a
  callback's argument, a `Source` event), each good and bad. Written from F3
  and D367 before the first run. The first run differed only in how the
  driver printed (a Latin-1 binary, map key order) and in the `nested_run`
  rows, which were §EI14.5's bug.
- **`dialyzer` over every interop build.** The checked entries and the
  normalizers are emitted only for roots, and `prim-coverage` has none, so
  `beam.py`'s `run_interop` now dialyzes each library it builds (with `core`'s
  and the case's `Ext` sources) and compares the warnings, positions
  stripped, with the case's `dialyzer` list. `normalize` lists one: *The
  created fun has no local return*, which is the `Fail` handed to
  `Boundary.emit`. Its failure type is `Never`, so calling it is a boundary
  crash, and that is true. The other two cases list none.
- `prim-coverage` reaches every one of `core`'s `erlang` externs with the new
  wrappers, and dialyzer still finds its 30 dead clauses and nothing new;
  every emitted form still names a Geng row.

**Not covered**, and stated: a function *inside* a value that goes out (a
record field that is a function) is not wrapped, only a root's own arrows are.
A `Dict` or a `Set` is checked as the tree of constructors it is, and not
for its ordering invariant, which a structural check cannot see. And the
`'f$geng'` names are exported, as every emitted binding is (§EI13), since one
emitted module calls another's.

**The gates.** Eleven of eleven in 2,602 s, `fmt-fuzz` left out since no
syntax moved. `run` is unchanged at 1,355 pass, 35 diverge and 162 skip, so
every `geng-beam` program reaching `core`'s `erlang` externs through the new
wrappers answers as before. `beam` holds 42 runtime rows (one more, §EI14.5),
three interop cases, the link at 134 of 134, and dialyzer at `prim-coverage`'s
30 dead clauses with 1,640 specs. No golden moved.

### EI14.7 · The decision, 2026-09-21

**D407 · Every one of D401's checks stays on.** Gilbert took §EI14.4's
leaning. No root and no extern opts out, and there is no attribute for it. A
caller that would hand a large Geng value back through a root on every call is
served by keeping that value on the Geng side: D406's `gen_server` wrapper
holds the server's state and calls the root's unchecked `'f$geng'` entry, so
the check is paid on the message Erlang actually hands in.

---

## EI15 · D406: the `beam` package, its platform — **DONE, 2026-09-21**

§EI9's fifth step, first part. D406 builds `geng/beam` in three parts: the
platform (arguments, environment, exit status), then the OTP wrappers, then
`Pid`, `send`, `self` and a monitor. This is the first part.

### EI15.1 · The name, and a rename

**`github.com/geng-language/beam` was taken**, by the BEAM *backend*
(`Geng.Beam.*`, D382), which D406's `geng/beam` did not account for. Two
packages cannot share an identifier. Gilbert chose, 2026-09-21: **the platform
takes `beam`**, parallel to `node` for `runtime = "node"`, and the backend
becomes **`github.com/geng-language/beam-backend`**, in
`packages/beam-backend/`. The backend is a dependency of the compiler and of
`harness/beam-backend` and of nothing a user writes, so the rename touches the
fork's `geng.toml` and `geng.lock`, `run.py`'s and `beam.py`'s paths,
`fmt.py`'s package table and the documents' pointers into it. Its module
names, `Geng.Beam.*`, do not change.

### EI15.2 · What is built

`packages/beam/` is the package: `runtime = "beam"`, `target = ["beam"]`, one
module, `Beam`, whose surface is `Node`'s where the two platforms mean the
same thing.

| `Beam` | what it answers |
|---|---|
| `getEnvironment : Task x Environment` (`@capability`, D258) | `{ args : Array String }`: the escript's command line, or what follows `-extra` under `erl -s geng_main main` |
| `getEnvironmentVariables : Task x (Dict String String)` | `os:getenv/0`, each `NAME=value` split at the first `=` |
| `setExitCode : Int -> Task x {}` | the status `main` exits with when it completes |
| `exitWithCode : Int -> Task x a`, `exit` | ends the node at once, after what was written is written through |

`Environment` has only `args`. Node's has the platform, the architecture, the
program's path and three `Stream`s. The first three are not part of D406's
first part. The streams wait for a `Stream` on the BEAM, which does not exist:
`Console.write` is how a BEAM program writes today.

**The runtime's half.** `geng_main:main/1` had dropped the escript's command
line (§EI6), and now hands it to `geng_rt:run_main/2`. `main/0`, the `erl -s`
entry, hands it `init:get_plain_arguments()`. `run_main/2` keeps the
arguments and `set_exit_code/1` keeps the status as `persistent_term`s, where
the status had been in the scheduler's process dictionary. **That was wrong
for a program with `Task.parallel` in it**, whose children are other Erlang
processes, so a child's `setExitCode` set a status nobody read. It had no
caller until now, which is why nothing found it. Two `geng_rt_rules` rows hold
both (44 rows): a status set from a parallel child is the one `main` exits
with, and `args/0` answers the same from any process of the program.

### EI15.3 · An operating-system string is not a `String`

D401 checks what an extern hands back, so an argument that is not UTF-8
would be a boundary crash in every program given one. `geng_beam:text/1`
repairs such a string to UTF-8, with U+FFFD for each byte that is not part of
a character, as node's decoding does. What it is handed depends on the
emulator's file-name encoding, which is `utf8` under `+fnu` or a UTF-8 locale
and `latin1` otherwise. Measured, with the argument `café` and the bytes
`FF 78`:

| encoding | `café` | `FF 78` |
|---|---|---|
| `latin1` (no locale) | `[99,97,102,195,169]`, bytes | `[255,120]`, bytes |
| `utf8` | `[99,97,102,233]`, code points | `{error, [], <<255,120>>}` |

So each shape is decoded as what it is. **One case cannot be told apart**:
under `utf8`, `os:getenv` hands a value that does not decode back as its
bytes, and a list of bytes looks the same as a list of code points. It is
read as code points, which is right for every well-formed value and gives
Latin-1 mojibake rather than U+FFFD for a malformed one. That is the
emulator's ambiguity, and it is stated in `Beam`'s documentation.

### EI15.4 · What holds it

`corpus/interop/` grew programs. A case with a `main.txt` may give its program
`args`, `env` and the `status` it must exit with, and `beam.py` runs it both
ways a build is entered (D384): the escript, and `erl -s geng_main main
-extra …` over the `.ebin`, which must print the same bytes and exit the same
way. A case with no `driver.erl` calls nothing from Erlang.

- `platform`: four arguments, one of them the bytes `FF 78`, and a
  non-ASCII environment variable holding an `=`. It prints each argument with
  its length, the variable, then sets status 3 and completes.
- `platform-c-locale`: the same program with `LANG=C` and `LC_ALL=C`, so the
  emulator is `latin1` and every string arrives as bytes.
- `platform-exit`: writes, sets status 2, calls `exitWithCode 5`, and would
  write again. It prints the first line only and exits 5.

Each was written before its first run. The first run failed on the
`{error, [], Rest}` shape, which §EI15.3's table came out of, and on
dialyzer, which had not been given the `beam` package's `Ext` sources.
Dialyzer's notes on them are recorded in each case: one of C4's dead clauses
in `Dict` (§BM26.3's kind, which `prim-coverage` does not reach), and
`exitWithCode`'s start function, which never returns because it halts.

`run.py` gives every `beam` project the `beam` package, where a `js` one has
`node`, so any corpus case built for `beam` may import it.

**The gates.** Eleven of eleven in 2,600 s, `fmt-fuzz` left out since no
syntax moved. `run` is unchanged at 1,355 pass, 35 diverge and 162 skip, with
every `beam` project now carrying the `beam` package. `beam` holds 44 runtime
rows (the two new ones fail on the runtime as §EI14 left it), six interop
cases, the link at 134 of 134, and dialyzer at `prim-coverage`'s 30. No golden
moved.

**Next** is D406's second part, the OTP wrappers: a `gen_server` whose
callbacks are Geng and pass the server's parent to `run/2` (§BM4, §EI4), holding
its state on the Geng side and calling `'f$geng'` (D407), and a supervised
`Task Never {}` over `spawn_tree` (§EI5). `geng_rt_server` leaves the rules'
glue when the first exists.

---

### EI15.5 · Since: whether a stream is a terminal (2026-12-17)

`Beam.standardOutputTerminal` and `Beam.standardErrorTerminal` answer as
`Os.Env`'s do, `Maybe { columns : Int, rows : Int }`, from `io:getopts/1`'s
`stdout` and `stderr` and `io:columns/1` and `io:rows/1`, for `argparse-beam`
to colour and wrap by (`releasing.md` §RL22.24, Dgmk98).
`corpus/interop/platform-terminal` holds the pipes' answer, and the `beam`
gate's terminal check a pseudo-terminal's.

## EI16 · D406: the OTP wrappers — **DONE, 2026-09-21**

§EI9's fifth step, second part: a `gen_server` whose callbacks are Geng (§BM4,
§EI4), and a supervised `Task Never {}` (D368, §EI5). Both are in the `beam`
package, as two Geng modules and the two Erlang modules OTP calls.

### EI16.1 · What is built

**`Beam.Server` and `geng_server`.** A Geng module is the callback module, as
an Erlang module is for `gen_server`, and an Erlang program starts it with
`geng_server:start_link('app@Counter', Argument)`, or `start_link/3` with a
name to register. The module exposes:

| exposed value | type | |
|---|---|---|
| `init` | `argument -> Server.Init state` | required |
| `handleCall` | `request -> Server.Call state reply` | required |
| `handleCast` | `request -> Server.Cast state` | a cast is dropped without it |
| `handleInfo` | `message -> Server.Cast state` | a message is dropped without it |

`Init`, `Call` and `Cast` are opaque, built by `Server.init`, `Server.call` and
`Server.cast` from `Task Never state`, `state -> Task Never { reply, state }`
and `state -> Task Never state`. So a callback that can fail does not compile,
which is D368's condition made a type rather than a convention.

**`Beam.Worker` and `geng_worker`.** A function answering a `Worker`, made by
`Worker.worker : Task Never {} -> Worker`, is started by a child
specification's `{geng_worker, start_link, [Module, Function, Arguments]}`.
The root is called in the supervisor's process and its task is run by
`geng_rt:spawn_tree` (§EI12), linked to the supervisor, which is its parent.

**How each is entered.** Each callback, and a worker's function, is a root, so
what Erlang hands it is checked (D401). A root of one argument is `f/1` when
its body takes one parameter and otherwise `f/0` alone, answering a checked
function (§EI14), and both wrappers call either shape. Each answers a D367
term the package owns, `{init, Task}`, `{call, F}`, `{cast, F}` or
`{worker, Task}`, which the wrapper takes apart. A package's own `src/Ext`
knowing its own types' shapes is what D367 promises it.

**D408 · A `geng_server` callback is a root of the message alone, answering a
function of the state.** D407 said the wrapper holds the state on the Geng side
and calls the root's unchecked `'f$geng'`, so that the check is paid on the
message. Built as written, the wrapper would have had to check the message
itself, and no entry checks one argument of a root and not the other.
`'f$geng'` is also not promised to anybody but Geng (§EI13). So the root's only
argument is the message. It is checked as every root's argument is, and it
answers a Geng function the wrapper applies to the state it holds. The state
never passes through a root, and nothing walks it, which is what D407 was
for. It changes D407's mechanism and not its aim, so it went to Gilbert, who
kept it on 2026-09-21.

**The rest of the process.** The server traps exits and passes its parent to
`geng_rt:run/2` (§BM4). The parent is found the way `gen` finds it, the first
of `'$ancestors'`, by name if it is registered. So a supervisor's `shutdown`
during a callback cancels the callback's tree, its releases run, and the server
exits `shutdown`, which OTP does not report. Between callbacks `gen_server`
takes the parent's exit itself. Every other link behaves as if the server did
not trap: an abnormal exit stops it with that reason, and a normal one is
nothing. The scheduler does the same during a callback. A message that is not
a call or a cast goes to `handleInfo`, and a term its type cannot hold is a
boundary crash that stops the server, as an argument would be. So a
`handleInfo` wants a type that holds every message the server can be sent.
Neither wrapper calls `geng_rt:setup_io/0`: the standard streams' encoding is
the host node's.

### EI16.2 · Found on the way, and fixed

**A type parameter only a `Task` mentions made an `-type` `erlc` refuses.**
`type Init state = Init (Task Never state)` was emitted as `-type init(T_state)
:: {init, any()}`, since a `Task` is `any()` (§BM26), and a type variable its
body never binds is an error to `erlc`, not a warning. `Geng.Beam.Spec` already
wrote a phantom parameter as `_T_state`, but it decided what is phantom from the
Geng type, where `state` is mentioned. It now decides from what `render`
writes, case for case, so a parameter under a type written without its
arguments (a `Task`, a builtin, an open record) is `_`-prefixed too. No
package reached it before, and no corpus case did.

### EI16.3 · What it costs

`bench/beam-interop/otp/run.sh` times a `gen_server:call` to a `geng_server`
whose state holds a log of *n* strings, beside a plain `gen_server` that hands
the same state through the checked root `update/2` on every call, which is the
shape D407 rules out, and through its unchecked `'update$geng'`. Best of five
runs, each from a fresh process to a fresh server, OTP 27.3.4.17.

| µs a call, log of | `geng_server` | through the root | through `'update$geng'` |
|---|---:|---:|---:|
| 0 strings | 1.27 | 0.96 | 0.93 |
| 10 | 1.25 | 1.27 | 0.91 |
| 100 | 1.30 | 3.35 | 0.91 |
| 1,000 | 1.25 | 27.08 | 0.89 |
| 10,000 | 1.28 | 284.99 | 0.86 |

**A call costs the same whatever the state holds.** The 0.35 µs over the
unchecked call is `geng_rt:run/2` and the message's check, and §EI2 measured
1.25–1.32 µs for the same server hand-built. The root is 21 times that at 1,000
strings.

### EI16.4 · What holds it

Two `corpus/interop` cases, each a driver that starts the wrappers under a real
supervisor. Each driver registers itself as the observer that the case's
`erlang` extern `note` tells what the Geng code did, and it installs a `logger`
handler that hands it every event's label, so what OTP reported is printed
beside what happened.

- **`otp-server`**: `init`; calls whose callback runs a `map2` over a sleep, so
  a scope inside a callback; a cast; a message to `handleInfo`; the state
  carried through all of them; a call queued behind a callback that sleeps
  answered after it; `sys:get_state` naming the supervisor as the parent. Then
  a bad request, a bad message and a bad cast, each stopping the server with a
  boundary crash that the supervisor restarts from `init`. Then
  `supervisor:terminate_child` while a callback waits inside a `bracket`: the
  release runs, the server and the caller exit `shutdown`, and nothing is
  logged. Its `handleCast` is point-free, so the `f/0` path is taken.
- **`otp-worker`**: a `transient` worker that completes, exits `normal` and is
  not restarted; a point-free root; a `permanent` worker that has its
  supervisor in `'$ancestors'`, answers `sys:get_state`, and, stopped by the
  supervisor inside a `bracket`, runs its release and exits `shutdown`
  unreported; a start argument no Geng value can be (`ms => 1.5` for an `Int`),
  which is a failed `start_child` naming the boundary crash; and a crash in a
  `temporary` worker, which is the supervisor's.

Both were written before their first run. `otp-server` passed as written.
`otp-worker` differed in one line, and the line was mine: a supervisor logs
`start_error` for the children it starts itself, not for `start_child`, which
hands the error to its caller. Each case lists the dialyzer warnings its
externs earn. `note` is a `Task Never {}`, so its `Fail` can only crash, and
the worker's `boom` never returns. With `geng_server` passing no parent to
`run`, as `geng_rt_server` did, `otp-server` fails on the release that no
longer runs.

**`geng_rt_server` leaves the rules.** Its five rows in `geng_rt_rules` were
§BM4's server running a concurrent callback, the state carried, a failing
callback stopping the server, and §EI12's call queued behind a callback.
`otp-server` holds each through the real wrapper, except the failing callback,
which D368's `Task Never` now rules out by type. So the rules hold 39 rows, and
`geng_rt_server.erl` moved to `bench/beam-interop`, whose probes still use it,
along with `beam.py`'s `GLUE` set, which it was the only member of.

**The gates.** Eleven of eleven in 2,590 s, `fmt-fuzz` left out since no
syntax moved. `run` is unchanged at 1,355 pass, 35 diverge and 162 skip, and no
golden moved, so the `Spec` fix changed no `-type` a corpus program has.
`beam` holds 39 runtime rows, eight interop cases, the link at 134 of 134, and
dialyzer at `prim-coverage`'s 30 dead clauses with 1,640 specs.

**Next** is D406's third part: `Pid`, `send`, `self` and a monitor delivered
into a `Source` (§BM5.2, §EI7, D376). What the wrappers leave, registered in
`open-items.md`: a callback cannot stop its server or defer its reply, and a
server has no `terminate`, so a state holding a handle is not closed when the
server stops.

---

## EI17 · D406: `Pid`, `send`, `self` and a monitor — **DONE, 2026-09-21**

§EI9's fifth step, third and last part: §BM5.2's typed send to a foreign pid
and D376's monitor delivered into a `Source`, as `Beam.Process` in the `beam`
package, over `src/Ext/geng_process.erl`.

### EI17.1 · What is built

| `Beam.Process` | what it is |
|---|---|
| `type Pid = Pid Handle` | an Erlang process; to Erlang, `{pid, P}` (D367) |
| `instance Eq Pid` | the same process, by an `@externPure` comparing the two pids |
| `self : Task x Pid` | the Erlang process running the tree |
| `send : Pid -> msg -> Task x {}` | Erlang's `!`: does not wait, does not fail, dropped at an ended process |
| `monitor : Pid -> Source Down -> Task x Monitor` | watch a process and emit one `Down` into the source when it ends |
| `demonitor : Monitor -> Task x {}` | stop a watch; nothing is emitted for it once this completes |
| `type alias Down = { pid : Pid, reason : Reason }` | |
| `type Reason` | `Normal`, `Shutdown`, `Killed`, `NoProcess`, `NoConnection`, or `Other String`, the term as `~0tp` prints it |

**A `Pid` is a package type over `Extern.Handle`**, as §EI7 said, so an
Erlang caller hands one in as `{pid, P}`, which is D402's rule applied with
nothing special-cased. The normalizer checks the tuple and believes the
handle, as F3 believes every handle, so a bare pid is a boundary crash at the
root and `{pid, nope}` gets as far as `send`, whose guard is a
`function_clause`. `Pid` has `Eq` because `Down` needs one to be matched
against the pids a program watches; `github.com/geng-language/` is first
party, so the package may declare the instance (`classes.md` §8.3).

**A message leaves as its Geng value, unchecked.** `msg` is a type variable at
the extern, so F3 passes it through (D199), and a Geng value needs no check
on the way out. What checks it is whoever receives it. A `Beam.Server`'s
`handleInfo` checks it against its declared type, and that is the one place
Geng receives from a pid: **Geng-to-Geng through a server is a send to a
foreign pid that happens to be Geng**, not `concurrency-native.md` §N8's
channel, which D370 still leaves open.

**A watch is a process of its own**, not the host's `erlang:monitor`. The
host's `'DOWN'` would land in its own mailbox. In a server that is a message
for `handleInfo`, whose type cannot hold a tuple headed `'DOWN'` (no
constructor's atom starts with a capital), so the server would stop with a
boundary crash. Anywhere else the runtime drops it. So `monitor` spawns a
watcher that monitors both the target and the host. On the target's `'DOWN'`
it emits the `Down` through F4's handle, which checks it against `Down`
(§EI14), and ends. On the host's it just ends, so **a watch never outlives
the Erlang process that ran the tree**: in a server, the server; under
`geng_rt:run/1`, the caller. The watcher answers `monitor`'s `Succeed`
itself, once both monitors are set, so a process that ends after `monitor`
completes is `Down` with its own reason and never `noproc`. A `monitor`
cancelled before it answers kills its watcher, since nobody will hold the
`Monitor` that could stop it. `demonitor` kills the watcher and answers once
a helper has seen it die (a monitor the host held would again put a
`'DOWN'` in the host's mailbox), so nothing is emitted for that watch after
`demonitor` completes. A `Down` emitted before may already be in the source,
as Erlang's `demonitor` without `flush` leaves one in the mailbox.

**D409 · `main`'s process and a `Task.parallel` child's own their mailboxes**
(D404 extended). D404 made only `spawn_tree`'s trees drop foreign messages,
since a tree run by `run/1` inside a `gen_server` shares the server's
mailbox. `self` hands Geng code the pid of whatever runs the tree, and Geng
code can hand that to anything that sends. `run_main`'s process and a
`Task.parallel` child's are the runtime's own, exactly as `spawn_tree`'s is,
so the scheduler there now answers `sys` and drops what is not its own, and a
`send` to `main`'s own pid cannot build §EI5's backlog. A tree under
`geng_rt:run/1` is still the caller's, and keeps what it is sent. That is
§EI7's third bullet, as `Beam.Process`'s documentation states it: a Geng
process's pid is not an address, and a server is how Geng receives.

### EI17.2 · What it costs

Measured in the `process` case's build, best of five runs of 20,000, each
call a `geng_rt:run` from Erlang, OTP 27.3.4.17:

| | µs a call |
|---|---:|
| `run` of a `succeed` | 0.56 |
| `run` of `self` | 1.18 |
| `run` of `send` of `Bare`, to a process that drains its mailbox | 1.54 |
| the same, of `Record { text = "x", count = 3 }` | 2.21 |
| Erlang's `!` | 0.32 |
| `run` of a bracket over `Source.new` that monitors and demonitors | 8.91 |
| Erlang's `monitor` and `demonitor` | 0.48 |
| `spawn` of a process that ends at once | 3.13 |

`send` costs its extern's binding and the check of the root's arguments on
top of `run`. The monitor round trip is three process starts (the source,
the watcher, `demonitor`'s helper), which is the price of keeping `'DOWN'`
out of the host's mailbox, and it is paid per watch, not per event.

*The first figure for `send` was 78 µs a call*, and it was the probe's.
It sent to its own pid, so its mailbox grew by one message a call, and
every `receive` the scheduler made under `run/1` scanned it all. That is
§BM5's backlog, met by an Erlang caller of `run/1` and not by `send`.

### EI17.3 · What holds it

**`corpus/interop/process`**, two Geng modules and a driver, written before
its first run. `Watch`'s roots are run from the driver's own process:

- `self` is the caller's pid, and `send` delivers `Bare`, `Plain "hi"` and a
  record in D367's shape.
- a bare pid is a boundary crash at `Watch.tell`, and `{pid, nope}` a
  `function_clause` in `geng_process:send/4`.
- six processes watched into one source, one already gone and five ended in
  a known order with `normal`, `shutdown`, `kill`, `{shutdown, <<"bye">>}`
  and `{custom, 1}`: the `Down`s arrive in that order, each `pid` found among
  the six with `==`, the gone one first as `NoProcess`.
- a watch stopped with `demonitor` emits nothing when its process ends
  after: of two watched, the first is demonitored and ended first, and the
  one `Down` read is the second's.
- a watch stopped is gone at once (`monitored_by` is empty), and a watch
  left running is there while its host runs and gone once the host ends.

`Relay` is a `geng_server`. `self` in a callback is the server. A call makes
it `send` to the driver. A `send` from another Geng tree and a plain `!` both
reach `handleInfo`. A callback that monitors a process and waits on its
source answers `Ended "killed"` when the driver kills it, and afterwards the
server is the same process, its state unchanged and its mailbox empty.

It passed on its first run but for one line, the driver's own printing of a
stack frame. Two mutations of `geng_process`: a watcher that does not end
with its host fails the case. **A `demonitor` that answers before its watcher
has died does not**: a local `exit(W, kill)` has taken effect by the time the
driver looks. So that property is argued above and not held.

**`geng_rt_rules`**, two rows for D409, 41 in all: `main` and a `parallel`
child each send themselves a thousand messages no Geng code waits for, and
each has an empty mailbox after a wait and still answers. Both fail on the
runtime as §EI16 left it, with a thousand messages queued.

**The gates.** Eleven of eleven in 2,564 s, `fmt-fuzz` left out since no
syntax moved. `run` is unchanged at 1,355 pass, 35 diverge and 162 skip, and
no golden moved. `beam` holds 41 runtime rows, nine interop cases, the link at
134 of 134, and dialyzer at `prim-coverage`'s 30 dead clauses with 1,640
specs.

### EI17.4 · What D406 leaves

D406 is built. Registered in `open-items.md` beside §EI16's:

- a `Beam.Server` cannot be monitored *into its callbacks*. A monitor there
  is a `Source`, which a callback must block on. What a server wants is
  `'DOWN'` as a `handleInfo` message, which needs a message type D367 can
  spell, so the watcher would send the server a `Down` rather than emit it.
- a program has no way to receive from a pid outside a server, by design
  (§EI7), and nothing to link to a pid, since a link's exit is D376's and
  ends the tree.
- a process cannot be registered or found by name, and `send` takes no
  registered name. *Built the next day as D416's first part (§EI21.7):
  `register`, `whereis`, `sendAfter` and `cancelTimer`. `send` still takes a
  `Pid`, and a name is looked up first.*

---

## EI18 · Closing the interop half — **2026-09-21**

Gilbert's decisions of 2026-09-21, after §EI17: §EI9's sixth step is done,
the refused-build bug is fixed before M2 closes, the `demonitor` property is
probed, and what `geng_server` and `Beam.Process` leave is carried past M2
as registered. `geng repl` is deleted next, as a step of its own (D410).

### EI18.1 · Step 6 is done

§EI9's sixth step was *a gate for it*: `corpus/interop/`, run by `beam.py`
beside the link, and the place `bench/beam-interop`'s probes go once they are
rules. It was built a case at a time from §EI13 on and never declared. Every
finding in §EI1's table is now held:

| finding | held by |
|---|---|
| only what `main` reaches is emitted, no build without one | `interop/library-roots`, `main-and-library` |
| a constrained function exported only as `$sN` | `reject/beam-constrained-root` |
| two bad terms answered silently wrongly; F3 not built | `interop/normalize` |
| a nested `run` is a bare `badmatch` | a `geng_rt_rules` row |
| a supervised tree exits `normal`, logged as `shutdown_error` | rules rows, `interop/otp-worker` |
| a tree is not a `proc_lib` process and ignores `sys` | rules rows |
| `runtime = "beam"` refused | `reject/runtime-node-for-beam`, `runtime-beam-for-js` |
| `geng_rt_server` in every build | gone since §EI16 |

The probes stay in `bench/beam-interop/` as evidence, and `run.sh` still
reruns them. So §EI9 is finished, and so is M2's plan for its second half.

### EI18.2 · A refused build keeps the last good one

`Terminal.Beam.prepare` cleared `<output>.ebin/`'s modules before the
compiler ran, so a build refused for a type error left an empty directory
with the scratch in it where the program had been. Now `prepare` only makes
the scratch directory afresh, since a stage an earlier build left there would
be read as this one's. The modules are cleared in `buildStage`, once the
backend has emitted a program to replace them. `abandon` removes the scratch
whenever the build stops before that point: the compiler's refusal, the
backend's, or any failure on the way. What is still lost is the case where
`erlc` or the escript writer fails after the emit, which is the backend's bug
and not the program's.

`beam.py`'s build-outputs check now rebuilds `prim-coverage` with a
`String` where an `Int` is declared. The refusal must leave all 95 files and
the escript byte for byte, and no `geng-build/`. On the compiler as §EI17 left
it, 95 files were gone and the scratch was left behind.

### EI18.3 · The `demonitor` property, probed

§EI17.3 found that `interop/process` passes with a `demonitor` that answers
before its watcher has died. Two ways of holding it were tried, and neither
can tell the two apart:

- **Delaying the watcher's death.** `erlang:suspend_process` does not do it: a
  suspended process that is sent `kill` is `DOWN` with `killed` at once.
- **Racing it.** 3,000 rounds that kill the watched process and demonitor in
  the same instant, with a marker sent after `demonitor` answers. No `Down`
  arrived after the marker, with the right `demonitor` or the broken one. And
  `is_process_alive` is `false` straight after `exit(W, kill)` in 100,000 of
  100,000 tries, from the killer and from a third process.

On one node, a `kill` has landed before anything the killer does next can be
seen, so the wait never loses to the race it guards against. The watcher is
always local, since `monitor` spawns it. So the wait stays, costs one message,
and is argued rather than held. The open item says so and is closed.

### EI18.4 · Carried past M2

These stay in `open-items.md` with no caller:

- `geng_server`: no stop, no deferred reply, no `terminate` (§EI16).
- `Beam.Process`: no `'DOWN'` in `handleInfo`, no link, no registered names
  (§EI17.4).

*The grid port was the caller the next day, and it took two of the five
(§EI21). Stopping and `init`'s `ignore` are D415, and registered names are
D416's first part. What is still carried, and still registered, is the deferred
reply, `terminate`, a `'DOWN'` in `handleInfo` and a link to a pid.*

### EI18.5 · Next: `geng repl` goes (D410)

**D410 · `geng repl` is deleted** (D69, `warts.md` X13, `state-of-geng.md`
§6 item 5). D69 said there is no REPL, not planned and not wanted, but the one
inherited from Gren was still built and gated by `harness/repl.py`, and it is
the main reason `Debug.js`'s untyped value walker survives. Gilbert confirmed
D69 on 2026-09-21. It is a step of its own, in both repositories: the
command in the fork, `repl.py` and its gate, and as much of the walker as
only the REPL needs. How much that is gets measured, since an incomplete
`case`'s crash message is the walker's other caller.

**The gates.** Eleven of eleven in 2,558 s, `fmt-fuzz` left out since no
syntax moved. `run` is unchanged at 1,355 pass, 35 diverge and 162 skip, no
golden moved, and `beam` adds the refused-build check to its build outputs.

---

## EI19 · D410: `geng repl` is deleted — **DONE, 2026-09-21**

D410 as §EI18.5 set it out, in four checkouts. Measured in lines removed:

| where | what went | lines |
|---|---|---:|
| `compiler`, Haskell | `terminal/Repl.hs`; `Command.Repl` and its decoder; `Build.fromRepl` and `ReplArtifacts`; `Generate.repl` and its link (`linkReplCore`, `replRoots`, `replBackend`); `CoreJS.generateForRepl` and `printForRepl`; `Exit.Repl`; `Dirs.getReplCache`; `Name.replModule`, and the parser's exemption for it; `haskeline` | |
| `compiler`, Geng | `Terminal.Repl`; the `repl` command, its `--interpreter` flag and its branch in `Main` | |
| `compiler`, together | | 1,134 |
| `compiler-node` | `Compiler.Backend.Repl` and its encoder; `Compiler.Paths.repl` | 34 |
| `core` | `Debug.js`'s untyped value walker, 229 lines to 37 | 200 |
| geng-lang | `harness/repl.py`, its eleven sessions, and each target's `repl_ok`, `repl_cmd` and `repl_env` in `run.py` | 800 |

`geng repl` now answers *I don't recognize this command: repl*, which is the
front end's answer to any word it does not know. There is no retired-command
message, since nobody uses Geng yet.

**Geng has one printer now.** D158 left the walker two callers besides
`Debug.log`, an incomplete `case`'s crash message and the REPL (§G46), and
`syntax.md` says Geng *"still has two printers"* because of them. The crash
message stopped calling it at D335, and nothing said so. So when the REPL went,
`printForRepl` was the walker's only caller (`CoreJS.hs` was the only file
naming `_Debug_toAnsiString`), and all of it went: the `Dict` and `Set`
special case §G45 registered, and `Debug.js`'s kernel imports of `Dict` and
`Set` with it. What `Debug.js` keeps is `Debug.log`'s `console.log`.
`inspect` is the one printer. The numeric `$` tags on a task node stay. The
REPL's printer was the reason they were numbers, and nothing else reads them
but the scheduler, so changing them would change nothing.

**The gates are ten** for a non-syntax change, and eleven with `fmt-fuzz`.
`CLAUDE.md`, `gates.py` and `harness/README.md` say so. The README keeps its
2026-09-13 timing table with `repl.py`'s row marked as history, since it is a
measurement. The fork's `cabal test` is 400 of 400. The rebuilt front end is 23
modules where it was 24, and nothing it compiles warns in the files this
touched.

**The gates.** Ten of ten in 2,471 s. `run` is unchanged at 1,355 pass, 35
diverge and 162 skip, and no golden moved, `core`'s `Debug` included: its
walker was reachable only from a REPL entry, so no program's Core had it.

---

## EI20 · `Beam.Process` across two nodes — **DONE, 2026-09-21**

§EI18.3 found the `demonitor` property unobservable on one node, and Gilbert
asked whether two nodes would observe it. They run on this host: two named
nodes over the local `epmd`, the second a `peer`.

**They do not observe it, and the reason is structural.** The watched
process may be on the other node, but everything on `demonitor`'s path is on
the node that runs the tree: `monitor` spawns the watcher there, `demonitor`'s
helper is spawned there, and so is the `Source`. The kill the wait guards
against never crosses a node. Measured anyway, with the watched processes on
the peer: 2,000 rounds racing a remote exit against `demonitor` saw no `Down`
after `demonitor` answered, with the right implementation or the broken one.
§EI18.3's conclusion stands.

**What two nodes do hold is the remote case**, which nothing had reached.
`corpus/interop/process-remote`'s driver makes itself a distributed node,
starting `epmd` if none is running, and starts a peer with the build on its
code path:

- `send` to a pid on the peer delivers `Plain "over the link"` and a record
  in D367's shape.
- three of the peer's processes watched into one source, ended one at a time
  with `shutdown`, `normal` and `{custom, 1}`: each `Down` arrives with its
  reason and a `pid` that `==` finds among the three.
- a watched process whose node is stopped is `Down` with `NoConnection`, the
  one `Reason` no case had produced.

It passed as written on its first run, and again with `epmd` stopped
beforehand and a `PATH` of `/usr/bin:/bin`. The driver leaves the `epmd` it
started running, as `erl -sname` does.

**The gates.** `beam` and `fmt`, the two that read `corpus/interop`, both
pass: `beam` in 445 s with ten interop cases, `fmt` in 908 s. The compiler did
not change, so the other eight were not rerun.

---

## EI21 · What the grid port found, and what is done about it — **decided 2026-09-22**

The first program built on `geng/beam` that is not a corpus case is
`~/prj/beam-experiment/geng`: the `grid` job scheduler, already built
there in Erlang, Elixir and Gleam, ported to Geng at compiler `6045a83d` and
geng-lang `9de17c5`. It passes the experiment's five end-to-end tests and its
supervision experiments. Everything it ran into is in that repository's
`geng/FINDINGS.md`, numbered; this section cites those numbers as *G1.5* and so on.

Gilbert went through the list on 2026-09-22. Most of it is what Geng
chose (no tuples, one field per variant, no shadowing, D367's term shapes,
D368's no-spawn) or what is registered already (32-bit `Int`, §BM28's array
tail pattern). He agreed that five items are to be fixed; one report was the formatter's
diagnosis and is really our own files.

### EI21.1 · The five, and their decisions

**D414 · A reached module that OTP calls into is a root without being named.**
*G2.3*: `Grid.Scheduler` was a `Beam.Server` callback module, reached through
another module's imports, and left off `geng make`'s command line. The build
succeeded and the program died at start with `undefined function
app@Grid@Scheduler:init/0` inside `geng_server:root/3`, because only a named
module's exposed values are roots (D399). A module's being a callback module
is visible in its types: its exposed `init` answers `Beam.Server.Init`, or an
exposed value answers `Beam.Worker.Worker`. So on the `beam` target every
module the program reaches whose exports include either is rooted as a named
module is, and its exposed values are exported. The other fix, refusing the
build and naming the module, was not taken: the refusal would always ask for
the same missing word, and nothing is gained by making the author type it. The
compiler knowing two of `geng/beam`'s type names is the same kind of
knowledge as its knowing `Task`'s.

**D415 · A `Beam.Server` can stop, and its `init` can decline.** *G1.5–G1.7*:
the port's actors stop by an extern that asks their supervisor to terminate
them, which from inside a call would lose the reply, so each has a `StopNow`
message that exists only to stop after the callback. And an actor restarted
for a job that has ended starts and then stops itself, since `init` has no
`ignore`. Built: `init`'s `ignore`, and a call or cast whose task answers
that the server stops, with reason `normal`, after the reply has gone out
(`gen_server`'s `{stop, normal, Reply, State}`). Only `normal`: a server that
should stop abnormally is one that has crashed, and a crash is already how a
`Task Never` says so. A deferred reply (*G1.8*, no caller could tell the
difference) and `terminate` stay in the register.

**D416 · Geng calls and casts to a `gen_server`, names a process, and sends
itself a message later.** *G1.1, G1.3, G1.4, G1.12*: every call between the
port's processes is an extern of its own, and each call extern had to spawn a
process to make the call, because an extern may not block the process running
its tree (D375). That is the runtime's business to get right once. So
`geng/beam` gets a call (with a timeout, failing with a reason rather than
crashing, as the port's `CallError` does), a cast, a registered name to address
either or a `send` by, and `send_after`. What a call's reply is checked
against is D417's question, and D416 waits for its answer before that part is
designed.

**D417 · A type variable and a `Dict` at the boundary are probed and pinned
before anything is built on them.** *G1.2, G5.2*: both compile in an extern's
result, and neither was tried at run time. A type variable is believed (D200,
§EI14.1), so a generic call extern hands its caller any term at all. A `Dict`
is checked as the tree of constructors it is (§EI14.2), so an Erlang map, which
is what an Erlang author would hand in, is a boundary crash, and a tree built
by hand out of order passes. `corpus/interop` cases pin what each does today,
and the decision about each is taken on what they show.

**D418 · A `beam` build can be given a code path for third-party Erlang
libraries.** *G2.1, G2.2*: the port's cowboy and esqlite come from `rebar3`
beside `geng make`, with `ERL_LIBS` set by hand so that `erlc` finds
`cowboy_handler`'s behaviour; `geng make` gives `erlc` no code path, and a
`-include_lib` of a dependency's header fails outright. The register's
"a row may not name a third-party Erlang library" said nothing asked for one;
this does. The path goes to `erlc` and to D413's check, and where it comes
from (a `geng.toml` key, `ERL_LIBS`, or both) is settled when it is built.

### EI21.2 · The formatter report was our files

*G6.1* says `geng fmt --check` on a lone file reported files that `geng fmt`
then left unchanged, seen on `Geng.Beam.Emit`, `Geng.Beam.Erl` and
`harness/wire-codec/Main.geng`. Reproduced on all three: `--check` flags each,
and `geng fmt` **does** change each (on `Erl.geng`, one blank line of three
before a doc comment). The formatter agrees with itself. What is true is that
geng-lang's own Geng sources outside `corpus/` are not all formatted: 40 of
the 101 tracked files. No gate said so, since `fmt.py` asks what formatting
would do to a copy and is content when it changes one. The 40 are formatted,
and `fmt.py` has a sixth check, which holds every tracked `.geng` outside
`corpus/` to `--check` in one `node` run. `Geng.Beam.Runtime` is generated
(`beam.py --embed`), and the generator now writes it as the formatter would,
with its exposing list sorted and a printable non-ASCII character written as
itself, so that the two checks can both hold. The three core-golden probes
gained a blank line and no Core.

### EI21.3 · What stays as it is

Tabled on 2026-09-22, to be revisited if a second program asks: supervisors
written in Geng (*G1.10*), process labels and reading the process tree
(*G1.13*, *G1.14*), `Json.Decode`'s optional field with a default that still
refuses a wrong type (*G5.1*), and `Math.roundFloat` unexposed (*G4.5*).

### EI21.4 · D414 and D415, built

**D414.** `Generate.coreRoots` roots, on `beam`, every module of the project's
own package that the build compiled and whose exports include an `init`
answering `Beam.Server.Init` or any value answering `Beam.Worker.Worker`
(`callbackModule`; `Pkg.beam` names the package). On the grid port, `geng
make Grid.Main Grid.Http`, which leaves out `Grid.Scheduler`, now exports
its callbacks, where the old compiler emitted it with none. What it cannot
reach stays the author's to name: a module that only a child specification
mentions, which no import brings into the build, and a dependency's callback
module, since `cores` holds every dependency module whether reached or not.
`corpus/interop/callback-roots` names only `Front`, which imports a server
module, a worker module and a plain one. The server and worker start under
`geng_server` and `geng_worker`, and the plain module exports only what
`Front` uses of it.

*Amended by D426 (§EI25.1), after the port was written a second time and this
rooting turned out to do nothing for the shape it was quoted against: "the
modules the build compiled" is what the named roots reach, and nothing in that
program imports a server. A `beam` build compiles every Geng module of the
project now, and D414 roots the callback modules out of that set. §EI24.2 is
the finding.*

**D415.** `Beam.Server` has `Next state = Continue state | Stop`, and
`initOrStop`, `callOrStop` and `castOrStop` take a task that answers one.
`init`, `call` and `cast` keep their types and are built on those three, so
the D367 shapes underneath are `{init, Task}` with the task answering
`{continue, State}` or `stop`, and `{call, F}` answering `#{next, reply}`.
`geng_server` turns a `stop` from `init` into `ignore`, from a call into
`{stop, normal, Reply, _}`, and from a cast or a message into `{stop, normal,
_}`. `corpus/interop/otp-server-stop` runs a `transient` child through each
case: `init` declining alone (`ignore`) and under a supervisor (`{ok,
undefined}`, and a child with no process), a call that replies and then exits
`normal`, a cast and a message that stop, none restarted, and nothing logged.
It passed as written. `otp-server` is unchanged.

**The gates**, for D414, D415, §EI21.2 and D417's probe together: 10 of 10
in 2,611 s, `fmt-fuzz` left out since no syntax moved. `run` holds at 1,405
pass, 35 diverge and 168 skip, and `beam` at 14 interop cases and a link of
136 of 136. `core-golden` shows the three probes gained a blank line and no
Core, and the wire report grew by 269 bytes, which is the `beam` package's
longer modules. Compiler `c798eb99`.

### EI21.5 · D417's probes: what crosses unchecked

`corpus/interop/boundary-believed` hands an extern's result terms by name
through three roots. The first run confirmed the prediction in shape and
differed in two details (a `function_clause` where I had written `badarg`,
and the boundary message naming the constructors), and the expectation
records what ran.

| extern's result | Erlang hands | what the Geng caller sees |
|---|---|---|
| `a` (`@externPure`), used as a `String` | `<<"hello">>` | `5`, right |
| | `5` | `error function_clause`, inside `String.count`'s primitive |
| | `"hello"` (a list) | `error function_clause`, the same |
| `Task String a`, mapped by `String.count` | `5` through `Succeed` | `error function_clause` in the scheduler's run |
| `Dict String Int` | `#{<<"a">> => 1, …}` | boundary crash: *not Dict, which is `{rBNode_gren_builtin, _}` or `rBEmpty_gren_builtin`* |
| | the tree, in order | `count` 2, `get "a"` is `Just 1`, right |
| | the tree with `c` left of `b` | `count` 2, `keys` `["c", "b"]`, `get "c"` is `Nothing`, **silently wrong** |

**A believed term is worse than unchecked: it is a crash with no reason.**
The failure lands wherever the value is first used, as a `function_clause`
inside a primitive, and it names neither the extern nor the type. That is
what keep-error-reasons forbids, and it is what a generic call extern gives
every caller whose server answers the wrong thing. **A `Dict` is refused in
the shape an Erlang author would write and accepted in a shape nobody should.**
Building the red-black tree by hand is D367's promise read literally. Nobody
will do it, and the one who does gets no check of the invariant that makes
it a `Dict`.

**Two questions, for Gilbert.**

1. *What a type variable Erlang hands in is checked against.* **Leaning:** an
   `erlang` extern may put a type variable where Erlang hands a value in only
   under a constraint, `Inbound a =>`, whose witness is D401's normalizer at
   the type. Every type has an instance, written by the compiler as the
   structural `Eq` is, so no author writes one. R1 then specializes each use at
   its type, and the backend emits the `'$in$N'` it already emits for a
   monomorphic extern. D416's call becomes `call : Server request reply ->
   request -> Task CallError reply` with `Inbound reply` on it, and its reply
   is checked. An unconstrained type variable stays D200's, believed, for
   `core`'s deliberate uses (`Json.Value`'s builders, `Stream`), which are
   `js` rows. The alternative, refusing a type variable in an inbound position
   of an `erlang` row outright, leaves D416 no generic call at all.
2. *What shape a `Dict` and a `Set` cross in.* **Leaning:** an Erlang map, both
   ways. `Dict` goes out as a map and comes in from one, converted at the
   boundary by D401's normalizer with each key and value checked. `Set` goes
   out as a map to `true` and comes in from one, which is `sets`' version 2
   shape. The tree shape stops being accepted in, since it is not promised and
   cannot be checked. The cost is a rebuild per crossing, *O(n log n)*, and is
   D401's kind: a structure costs its size. D367's rule for every other
   type is unchanged.

### EI21.6 · The decisions, 2026-09-22

Gilbert took both leanings.

**D419 · A type variable that Erlang hands in is checked, under `Inbound`.**
An `erlang` extern may put a type variable where Erlang hands Geng a value (a
result, through `Succeed` or `Fail`, a callback's argument, a `Source`'s
event) only when the variable is constrained by `Inbound`. The compiler
supplies every type's instance, as it does the structural `Eq`, and the
instance's witness is D401's normalizer at that type. R1 specializes each use,
so the backend checks the value at the type the caller uses, as it does for a
monomorphic extern. An unconstrained type variable in such a position is
refused on `erlang` rows. It stays D200's, believed, on `js` rows, where
`core` uses it on purpose. D416's call is the first user. Not yet counted:
which `erlang` rows in `core` and the packages have such a variable today.
The refusal will find them, and each is either given the constraint or
named here with its reason.

**D420 · A `Dict` and a `Set` cross the BEAM boundary as Erlang maps.** A
`Dict k v` goes out as a map from each key to its value, and comes in from one,
with each key and value checked and the tree rebuilt. A `Set a` goes out as a
map from each member to `true`, `sets`' version 2 shape, and comes in from
one. The tree shape is no longer accepted in, since it was never promised and
cannot be checked for order. A crossing costs its size, *O(n log n)*,
D401's rule. D367's shapes for every other type are unchanged.

### EI21.7 · D416's first part: names and timers, built

`Beam.Process` gains four functions over `geng_process`, none of which D419
touches, since nothing in them hands Geng a type variable:

| `Beam.Process` | Erlang | |
|---|---|---|
| `register : String -> Task RegisterError {}` | `register(Atom, self())` | fails with `NameTaken`, `AlreadyNamed String` (this process's name) or `NotAName` (`undefined`, or no atom: over 255 characters) |
| `whereis : String -> Task x (Maybe Pid)` | `whereis/1` | by `binary_to_existing_atom`, so a lookup never makes an atom |
| `sendAfter : Int -> Pid -> msg -> Task x Timer` | `erlang:send_after/3` | a negative delay is 0; the timer is Erlang's and ends only with the process it sends to |
| `cancelTimer : Timer -> Task x {}` | `erlang:cancel_timer/2`, synchronous | cancelling a fired timer is not an error |

A `Timer` is `{timer, Ref}`, D367's shape for the package's own handle type.
`register` names the process running the tree, which in a `Beam.Server` is
the server. That makes it an `init`'s tool, and the documentation says that
an atom is never freed.

`corpus/interop/process-names` holds it. A server registers itself in `init`,
and `whereis` from Geng finds the same pid Erlang's does. A lookup of a name
that was never an atom answers `Nothing` and leaves it not an atom. Each
refusal comes back with its reason: registering twice, a name another process
holds, `undefined`, and 256 characters. Of two timers set in `init`, the one
cancelled never arrives. It passed as written.

**What is left of D416** is the call and the cast. Both wait on D419, since
a call's reply is a type variable Erlang hands in. The cast needs nothing
from D419, but it is designed with the call so that the two take the same
server reference.

*Built at §EI23.6, once D419 to D425 were, and D416 is closed: `Beam.Client`'s
`call`, `callWithin` and `cast` over a `Pid`, with the reply checked at the
type the caller declared. Since D428 (§EI25.3) a call's request and a cast's
message carry `Outbound` as well, so what goes out is in Erlang's shapes too.*

### EI21.8 · D418, built, and an ordering the `process` case overclaimed

**D418.** An application's `[application]` table may have `erlang-libraries`,
directories relative to the manifest, each holding OTP applications as
`ERL_LIBS` has them (`rebar3`'s `_build/default/lib`). `compiler-node`'s
`Compiler.Outline` reads and writes the key into `AppOutline.erlangLibraries`,
and refuses it on an application whose target is not `beam`
(`reject/erlang-libraries-on-js`). `Terminal.Beam` joins each to the project,
refuses a directory that is not there (*AN ERLANG LIBRARY DIRECTORY IS
MISSING*, since `ERL_LIBS` skips one silently), and starts `erlc` and D413's
checker with `ERL_LIBS` set to the libraries, followed by whatever the
environment had there. `geng run` starts the escript with the same setting.
The Haskell half never sees the key.

On a copy of the grid port, the key in place of `geng/build`'s hand-set
`ERL_LIBS` builds with no `behaviour cowboy_handler undefined` warning.
`corpus/interop/erlang-libraries` is a stand-in third-party library,
`greeter`, with a module, a `-callback` behaviour and a header. `beam.py`
compiles it into the workspace first, as `rebar3` would. The case's `src/Ext`
module takes the behaviour and the header under `warnings_as_errors`, and a
Geng row calls `greeter:shout/1` directly, which D413's check accepts because
the library is on the code path. The driver finds `greeter` from the
library's `ebin`. For the case, `beam.py` gained a case's own `[application]`
keys and `libraries`, and gives `dialyzer` the library's sources, since
without them every call into it is an unknown function.

What D418 does not do. The escript does not carry the libraries, so a
program run as `./app` needs them on `ERL_LIBS`, as it needs Erlang on
`PATH`. Nothing fetches them. A package cannot declare them, because what a
program links against is the application's to say.

**`corpus/interop/process` claimed an order nothing promises.** Its
`watchAll` printed the six `Down`s in the order they reached the source, and
a helper ended the processes one at a time, waiting for each to end. That
orders the exits and not the emits. Each monitor is a watcher process of its
own (§EI17), and one watcher's `Down` can overtake another's. It did once on
2026-09-22, under `beam.py` alone, with 4 before 3, after passing every run
since §EI17. `Beam.Process` promises that each `Down` names its process, not
an order across monitors. So the driver prints them by process, and the case
holds what it was about: each `Down` arrives, with its reason.

**The gates**, for §EI21.7 and §EI21.8 together: 8 of 10 on the first run.
`fmt`'s check 6 found `Beam.Process` unformatted, which was this step's
edit. `beam` lost one event in D377's "a deadline racing an emit", the
register's unexplained failure, seen a second time (`open-items.md`). With
the file formatted, `fmt` and `beam` passed on the rerun: `beam` with 16
interop cases and a link of 136 of 136. `run` holds 1,412 pass, 35 diverge
and 169 skip, the new reject case on every target.


### EI21.9 · D377's race row waits for the emit

`geng_rt_rules`' "a deadline racing an emit, 2,000 times" lost one event on
2026-09-20 and again on 2026-09-22, each time under ten gates at once and
never alone (`open-items.md`). The register had named two explanations. One
was the row's own window: it closed the source 2 ms after the race settled,
and an emit into a closed source is dropped by design, so an emitter not yet
run by then was counted as lost though nothing lost it. The other was
D377's give-back failing. On the second sighting Gilbert had the row
changed as the register proposed.

**The source is closed once the emitter has emitted and the source has taken
the event.** The emitter process, after `geng_rt:emit/2`, sends the source
an `unpark` with a reference the source never gave out and waits for the
answer. One sender, so the source handled the emit first, and an unknown
reference changes nothing (`source_loop`'s third `unpark` clause). Then it
tells a meeting process, which answers the binding the row now waits on in
place of `sleep(2)`. So a count of lost events can only be the give-back's,
and the rule is sharper than it was, not easier.

**It still catches what it is for.** With the give-back broken in
`geng_rt.erl`, the clause that puts a cancelled reader's event back dropping
it instead, the row fails with 86 of 2,000 lost, and 1,040 read in the race
and 874 after. With `geng_rt.erl` as it is, three runs of `beam.py` lost
none, reading 1,031/969, 1,023/977 and 1,037/963 in the race and after. So
both orders are still exercised. The rules are not part of the carried
runtime, so `Geng.Beam.Runtime` did not change. Only `beam.py` reads them,
and `beam` is the one gate rerun.

---

## EI22 · D419 and D420: the survey — **measured 2026-09-22 (§EI22.6–§EI22.9); decided as D422 and D423 (§EI22.11)**

D419 and D420 are both about how a value Erlang hands in becomes a Geng value,
and they meet at one question: where the code that checks and builds it
lives. This section starts the way M1b's pieces did, with what reading the
compiler says, before any code. Nothing below has been measured.

### EI22.1 · What the backend knows about a use of an extern

**Nothing about the type it is used at.** Core has `ETyApp`, and nothing
produces it (`core.md` §G27: `Core.Lower.Expression` emits neither type node,
and R1 erases only the two witness nodes). An extern `reply : String -> Task
String a` is an `EGlobal` with its declared type, wherever it is used and at
whatever type. So D401's approach for a monomorphic extern, a normalizer
generated from the declared type, has no type to generate from when the
declared type has a variable. What reaches a use is only what a witness
carries: an `Inbound a =>` constraint becomes an `EWitLam` on the extern's
callers and an `EWitApp` of the instance at each concrete use, and R1
specializes those.

**So the witness has to be the check.** `Inbound`'s one method is,
conceptually, `Term -> a`. The extern's implementation is handed the witness,
or the backend's wrapper around the row applies it to what the
implementation answered, as it applies `'$in$N'` today.

### EI22.2 · Where the instances come from

The compiler supplies every instance, as it does the structural `Eq`, `Ord`
and `Inspect` (`state-of-geng.md`, "Three open classes are derived structurally"). Two ways to write the body, to be
decided by measurement:

1. **The backend generates it**, as `Geng.Beam.Inbound` generates `'$in$N'`:
   an instance is a reference the backend fills per type. That reuses D401's
   generator, but it needs a new kind of global, one whose body no module has,
   and every other backend has to supply one too. On `js`, `Inbound` would be
   refused, since D419 keeps `js` rows believed.
2. **The instance is Geng**, derived structurally over the type from a handful
   of scalar instances in `core` (`Int`, `String`, …), each of which is an
   `erlang` row onto `geng_in`. A record's instance checks its fields through
   theirs, a custom type's its constructors through theirs. This is how
   `Eq (Array (Maybe Int))` is already put together. It costs a call per
   level where `'$in$N'` is one generated function per type, and that cost is
   the measurement to make first.

**D420 falls out of the second.** `Inbound (Dict k v)` would be written in
`core` as Geng: an `erlang` row that answers a map's entries as an array of
pairs, each checked through `Inbound k` and `Inbound v`, and then
`Dict.fromArray` under `Ord k`. That is Geng code the link reaches through the
witness, so the rule that an emitted helper may not name a Geng value is kept,
and the key type's `Ord` is the one the program already has. Under the first
way, the backend's generated normalizer would have to build a red-black tree
in Erlang in Erlang's term order. That is Geng's order for `Int` and
`String`, and not in general for a custom type.

### EI22.3 · The questions the survey answers

1. The cost of a structurally derived `Inbound` instance against D401's
   `'$in$N'`, at `normalize`'s types and at a 1,000-entry `Array` and `Dict`.
2. Whether D401's monomorphic path should become `Inbound` too, so that one
   mechanism checks every inbound value, or whether the two live side by side.
3. How an `Inbound`-constrained extern is written in a row: the witness as an
   extra argument the implementation applies, or applied by the emitted
   wrapper, as `'$in$N'` is now.
4. What D420 does to a `Dict` going **out**: a map built from `Dict.foldl`
   by the same kind of instance, an `Outbound` class, or a conversion in the
   emitted wrapper.
5. The census D419 left: which `erlang` rows in `core` and the packages have
   a type variable Erlang hands in.

### EI22.4 · The census, and what it does to D419's refusal

Question 5 was answerable by reading, so it is answered. A scan of every
`erlang` row in `core`'s and the packages' sources, 2026-09-22, found 33
rows:

- **31 answer `Task x …` with the failure a free variable.** That is the
  idiom for an extern that never fails, and an implementation could still
  call `Fail` with anything at all.
- **7 put a variable in the value, on purpose.** Six are D222's builder
  shape: `Time.nowWith : (Int64 -> posix) -> Task x posix`, `hereWith`,
  `getZoneNameWith`, `Random.entropyWith`, `Bytes.hostEndianness` and
  `Beam.getEnvironmentVariablesWith`. The value at the variable is made by
  calling a Geng function the row was handed, so it is a Geng value already,
  and believing it is right. One, `Beam.exitWithCodeExtern : Int -> Task x
  a`, never answers.

**So D419's second clause, as §EI21.6 records it, is wrong** (amended by D421, §EI22.5). "An
unconstrained type variable in such a position is refused on `erlang` rows"
would refuse 31 of 33 rows, and it rested on a premise the census spends:
that `core`'s deliberate uses of D200 are `js` rows. They are `erlang` rows
too. The first clause, `Inbound a =>` making a variable checked, is
untouched. What the refusal should be is for Gilbert.

**Leaning.** A variable no argument of the row can produce, one that
appears in no function argument's result, is refused unless it is
`Inbound`-constrained. A builder's variable stays believed, as D222 meant.
A `Task`'s failure variable, and a value variable of a row that never
answers, are checked at run time, not refused. Calling `Fail`, or
`Succeed`, at an unconstrained variable is a boundary crash naming the
extern, which needs no type at all, since any value there is wrong. By that
rule D416's generic call must be constrained, all 33 rows build as they
are, and the port's `CallError` shape still gets a checked reply.

### EI22.5 · D421, decided 2026-09-22

Gilbert took the leaning, after going through an example of each of the four
kinds.

**D421 · D419's refusal is for a variable only Erlang can supply.** It
amends §EI21.6's second clause, and the first clause, that `Inbound`
makes a variable checked, stands. On an `erlang` row, a type variable in a
position where Erlang hands Geng a value is one of three things:

1. **Produced by the row's own arguments**, when it appears in the result of
   a function the row is handed (D222's builder, `Time.nowWith`). What
   arrives there was made by Geng code, and it is believed, as D200 said.
2. **A `Task`'s failure variable, or the value variable of a row that never
   answers**, when it appears nowhere else (`Task x Posix`,
   `exitWithCodeExtern : Int -> Task x a`). No value can be right there, so
   calling `Fail` or `Succeed` at such a variable is a boundary crash naming
   the extern, raised by the runtime without any type.
3. **Anything else, which only Erlang can supply.** It is refused unless it
   is constrained by `Inbound`. D416's generic call is this kind.

By the census (§EI22.4), all 33 of today's rows are the first or second kind
and build as they are. The second kind's run-time check is new for all 31 of
those rows, and its cost is measured with the survey's first question.

### EI22.6 · The prototype, and what it measures

`bench/inbound/` (`run.sh` rebuilds it and reruns everything below) is a
first-party package, `github.com/geng-language/inbound-proto`, since only a
first-party package may declare a class. It declares `class Inbound a where
inbound : String -> Handle -> a`, the `Where` and the term, with the instances
§EI22.2's second way would derive written out by hand. An application,
`Bench`, is built as a library and timed from `driver.erl`. Each measurement
is the best of five rounds, each round in a fresh process, with the root call
alone (9 ns) taken off. It was measured on OTP 27.3.4.17 with 16 schedulers,
the fork at `77f882a1` and `core` at `f7911e9`.

Three ways of checking the same term are timed:

- **d401**: an `erlang` row that answers its argument unchanged, declared at
  the type, so the cost is D401's generated `'$in$N'`.
- **proto**: the `Inbound` class. A scalar instance is an identity row at
  `Int` or `String`, so D401's wrapper is its check. A custom type's instance
  asks a row, `tagged`, what the term is (`Bare "nothing"`, `Tagged { tag =
  "just", fields = [ x ] }`) and checks each field through the field's own
  instance. `Array` maps the element's instance over the tuple. `Dict` folds
  `Dict.set` over the map's entries under `Ord k`. The record `State` has no
  instance, since a record cannot have one (§G38), so its check is a function
  of the kind the lowering would build.
- **lean**: the same instances over leaner leaves. `ctorOf` answers only the
  tag and `arg` one field, so no row answers a structure that D401's wrapper
  then has to walk.

**The specializer does what §EI22.1 needed.** Every instance comes out as a
direct function per type (`'$i$Inbound$Maybe$inbound$s0'`, which calls
`'$i$Inbound$Int$inbound'`), with no witness record left at run time. One
thing the specializer does not do: an instance written point-free (`inbound =
int`) emits as a curried `fun`, applied one argument at a time. The timings
below have every instance eta-expanded, as a derived one would be.

### EI22.7 · A Geng-written instance costs 5 to 60 times `'$in$N'`

| type | d401 | proto | lean | proto / d401 | lean / d401 |
|---|---:|---:|---:|---:|---:|
| `Int` | 0.0 ns | 2.6 ns | 2.6 ns | — | — |
| `Maybe Int` | 1.8 ns | 78 ns | 42 ns | 43 | 23 |
| `State` (`{ count : Int, log : Array String }`, 2 strings) | 55 ns | 289 ns | 334 ns | 5.3 | 6.1 |
| `Msg` (`Named { label, by }`) | 19 ns | 212 ns | 172 ns | 11 | 8.9 |
| `Array Int`, 1,000 | 13.1 µs | 69 µs | 74 µs | 5.3 | 5.7 |
| `Array Msg`, 1,000 | 20.7 µs | 196 µs | 168 µs | 9.5 | 8.1 |
| `Dict String Int`, 1,000 | 36 µs\* | 780 µs | 647 µs | — | — |
| `Dict Int Int`, 1,000 | 37 µs\* | 545 µs | 459 µs | — | — |

\* d401's `Dict` column is today's check, a walk over a red-black tree handed
in whole, which is a different job from D420's (building the tree from a map)
and is not a baseline for it.

The table is the third of three runs. The other two agree with it within 20%
on every row but `Dict String Int`'s proto, which read 775 and 1,003 µs. The
ratios for `Maybe Int` move most (43 to 62), since their denominator is 1 or 2
ns.

**The leaves are not where the cost is.** The lean leaves halve `Maybe Int`,
the one type whose check is nearly all leaf, and change the rest by 20% at
most, in both directions. What a Geng-written instance pays is its structure.
At every level of the value it makes a call to a row, and then D401's wrapper
checks what the row answered. On top of that come Geng's own case analysis
and, for an `Array`, a partially applied instance in `Array.map`. `'$in$N'`
is a single Erlang `case` per level with the scalar checks inline. So §EI22.2's
second way, applied to every type, would make every checked boundary crossing
5 to 60 times dearer than it is today.

**A `Dict` crossing costs its rebuild, not its check.** `fillDict`, 1,000
`Dict.set`s into an empty `Dict Int Int` with nothing checked, takes 513 µs.
The lean instance's whole crossing takes 459 µs, and the proto's 545 µs, so
the checks are in the noise of the build. Building the same tree in Erlang
(`map_tree` in `driver.erl`: check each entry, `lists:sort`, and build a
balanced tree) takes 230 µs. That is 2.2 times faster, but it is correct only
where Erlang's term order is Geng's `Ord` (§EI22.9). Only the entries of that
tree were compared against Geng's, not its colours against `Dict`'s
invariant.

**D421's second kind costs nothing measurable.** The check would hand an
implementation `fun(X) -> geng_in:crash(...) end` in place of `Fail`, or in
place of `Succeed` for a row that never answers. That `fun` has no free
variables, so the compiler makes it a literal. Ten million calls of a start
function handed one took 8.87 ns each, against 8.70 ns with the continuation
itself.

### EI22.8 · An instance can be D401's row, and a constraint needs no extern to carry it

Two probes, both in `bench/inbound` (`proto/src/Viaext.geng`), answer §EI22.3's
second and third questions differently from how §EI22.1 and §EI22.2 framed
them.

**An extern cannot be constrained, and does not need to be.** `checked :
Inbound a => Handle -> a` under `@externPure` is a parse error (*UNEXPECTED
SYMBOL … I was not expecting to see a => here*), and the parser says why:
*an extern is never constrained, since there is no witness a host function
could be handed* (`Parse.Declaration.externDecl`). D419 does not need that to
change. The constraint can sit on a Geng function around a row that answers a
`Handle`:

```geng
checkedCall : Inbound reply => Handle -> Task String reply
checkedCall server =
    callExtern server |> Task.map (inbound "Viaext.checkedCall's reply")

@extern(erlang, "viaext", "call")
callExtern : Handle -> Task String Handle
```

It specializes to `'checkedCall$s0'` with the `Maybe Int` instance applied in
Geng. From Erlang, `{just, 5}` comes back as `{ok, {just, 5}}`, and `{just,
<<"5">>}` as `{geng_boundary, …, <<"5">>, <<"Int">>}`. So the witness is
neither an extra argument to the implementation nor something the emitted
wrapper applies. It is Geng code applying a class method, the way
`Json.Decode` applies a decoder. The row's own variable is then a `Handle`,
and D421's third kind is refused with a message that can name this shape.

**An `Inbound` instance can be D401's check.** `Viaext`'s instance for a
type holding the record `Shape` is an identity row declared at `Shape`:

```geng
instance Inbound Box where
    inbound w t =
        believeShape w t |> Box

@externPure(erlang, "viaext", "believe")
believeShape : String -> Handle -> Shape
```

Its emitted body is `'$in$0'(…, viaext:believe(W, T))`. That is the
generator D401 already has, reached through a witness, and it costs 105 ns
against 86 ns for the same `Shape` through a plain row. The 19 ns is the call
through the instance and the `Box`. A bad field is refused by `'$in$2'` as
usual. The one flaw is that the crash names the row, *the extern
Viaext.believeShape's result*, and not the caller's `Where`, since D401's
wrapper labels a row by its own name.

**So the two mechanisms are one** (question 2). If the compiler derives
`Inbound T` for a type as an identity row at `T`, its check is `'$in$N'`,
and a monomorphic row and a generic call are checked by the same generated
function. No new kind of global is needed, and nothing emitted names a Geng
value. What deriving that needs from the compiler is a derived instance whose
method is an extern body. `Canonicalize.Derive` writes Geng bodies today.

### EI22.9 · Where the two meet: a `Dict` inside a structure

D420 in. §EI22.8's shape works for every type whose check `'$in$N'` can
generate. A `Dict` is not one of them once it arrives as a map, since
building it needs `Ord k`. `Dict`'s own instance can be written in Geng, in
`core`:

```geng
instance (Inbound k, Ord k, Inbound v) => Inbound (Dict k v) where
```

That instance covers a `Dict` handed in directly, at a variable (a call whose
reply is a `Dict`). It does not cover a `Dict` nested in a record or a
constructor field that a generated `'$in$N'` is walking, because generated
Erlang may not call a Geng value. Two ways through:

- **(a) The generator builds the tree in Erlang**, as `map_tree` does, for a
  key type whose Erlang term order is Geng's `Ord`: `Int` and the sized
  integers, `Char`, `String` (`str_cmp` is `memcmp`, Erlang's binary order) and
  `Bool` (`false < true` both ways). It excludes `Float`, whose NaN and
  infinities are atoms that sort after every float (A1), and every custom
  type, record and `Array`, which Erlang orders by size or tag first. A nested
  `Dict` with any other key type is refused at build time, by name. This is
  2.2 times faster than (b) (230 against about 500 µs a thousand entries).
  The cost is that a generic call's reply accepts a `Dict (Maybe Int) v` that
  a monomorphic row refuses.
- **(b) The generated function is handed the instance.** A derived row for a
  type that holds a `Dict` takes the `Dict`'s `inbound` as an argument, and
  `'$in$N'` calls it where the `Dict` is. That is a function argument the
  wrapper passes out and whose result it checks. Every key type is then
  accepted the same way on both paths, at `Dict.set`'s cost. It needs the
  generator to take parameters, and the derived row to be written with them.

D420 out needs no class. A `Dict` going out to Erlang has a tree whose shape
`core` declares, and turning it into a map needs no order: `tree_map` in
`driver.erl` takes 88 µs for 1,000 entries. The backend can generate that
where it generates the outbound wrappers now (`Emit.outbound`), for a
concrete type. What stays open is a `Dict` inside a value at a type variable
going out, `Beam.Process.send`'s `msg`. It goes out as the tree, as it does
today, unless an `Outbound` constraint is added. That is question 4, and it is
Gilbert's.

### EI22.10 · For Gilbert

Two decisions, each with a leaning.

1. *Where D419's constraint sits, and what an instance is.* **Leaning:** an
   `erlang` row is never constrained. A row whose value only Erlang can
   supply answers a `Handle`, and the `Inbound` constraint goes on the Geng
   function around it (§EI22.8), and D421's refusal says so. The compiler
   derives `Inbound` for every type as an identity row at the type, so the
   check is D401's `'$in$N'`, one generator for both paths, at about 20 ns
   over D401 per crossing. The alternative, instances derived as Geng code
   (§EI22.2's second way), costs 5 to 60 times as much (§EI22.7) and buys
   nothing the row does not. The crash's `Where` should be the caller's,
   which the derived row's wrapper can take from its first argument.
2. *A `Dict` or `Set` nested in a checked structure* (§EI22.9). **Leaning:**
   (b). One rule for every key type, the same on a monomorphic row and a
   generic call, and `Dict`'s instance written once in `core`. The cost is
   `Dict.set`'s, which D420 already accepted as *O(n log n)*. (a)'s 2.2 times
   is the kind of saving the register should record against a measurement
   and not buy now. Both it and `Outbound` for a `Dict` at a type variable
   going out (question 4) are in `open-items.md`, the second to wait until
   something sends a `Dict` to an Erlang process that reads it.

Nothing was built. The prototype is a bench, not a design, and `core` has no
`Inbound` class yet.

### EI22.11 · D422 and D423, decided 2026-09-22

Gilbert took both leanings.

**D422 · An `erlang` row is never constrained, and `Inbound`'s instances are
D401's check.** A value only Erlang can supply (D421's third kind) comes out
of its row as a `Handle`. The `Inbound` constraint goes on the Geng function
around the row, which applies `inbound` to it (§EI22.8's `checkedCall`), and
D421's refusal names that shape. The parser's rule that an extern is never
constrained stands. `Inbound` is a class in `core`. Its instance for a type is
derived by the compiler, and its method is an identity `erlang` row declared
at the type. So the check at every type is D401's generated `'$in$N'`,
reached statically for a monomorphic row and through a witness for a generic
call, and one generator serves both paths. The boundary crash names the
caller's `Where`, the method's first argument, and not the row.

**D423 · A `Dict` or `Set` nested in a checked structure is built by its
`core` instance, handed to the generated check.** `Dict` and `Set` have
`Inbound` instances written in Geng in `core`, under `Ord` on the key, which
take a map and fold `Dict.set` (D420). Where a `Dict` or `Set` sits inside a
type that `'$in$N'` checks, the generated function takes that instance's
method as an argument and calls it there, so no emitted Erlang names a Geng
value. Every key type is accepted, the same way on both paths, at
`Dict.set`'s cost. Building the tree in Erlang for the key types whose order
agrees (§EI22.9 (a)) stays in the register, not bought.

*D423 is superseded by **D425** (§EI23.4), decided the same day once building
it showed where its mechanism does not reach: a `Dict` in a constructor's field
is in neither half's reach, since the resolver has only its imports'
interfaces and the backend may not call a Geng value. So the BEAM builds the
tree itself, under a comparison generated from the key's type, and D424 — the
refusal that went with D423 — is withdrawn with it.*

---

## EI23 · Building D419–D424 — **plan written 2026-09-22**

### EI23.1 · Two gaps in D422 and D423, and D424

Reading the compiler for the build found two places where D422's words, *an
identity `erlang` row declared at the type*, do not reach. A third needed a
decision.

1. **A type with parameters.** A row declared at `Maybe a` gets a
   `'$in$N'` that believes the `a`, since D401's generator treats a type
   variable as believed. So the `a`'s check has to be handed in, which is
   D423's mechanism (the generated check takes an instance's method as an
   argument) applied to a type variable as well as to a `Dict`.
2. **A record** has no instance and never will (§G38). The lowering already
   builds a record's `Eq`, `Ord` and `Inspect` witness where it is used
   (`Core.Lower.Expression.recordWitness`). `Inbound`'s has to be built the
   same way, so there is no row to declare it on.

Both gaps close if **the lowering builds every `Inbound` witness that no
written instance supplies**, for every type and not only a record. The
witness is the method table `{ inbound = check }`, where `check` is one row
in `core`, `Inbound.check`, referred to with the node's type set to `String ->
Handle -> T`. The backend emits `'$in$N'` at `T` wherever it meets that
reference. That is D422's identity row at the type: the row is shared, and its
type is per use. It needs no new Core node. The specializer's `retype`
already rewrites every node's type in a specialized copy, so a check inside
`checkedCall$s0` is at `Maybe Int` and not at `Maybe reply`. A written
instance, `Dict`'s and `Set`'s (D423), is found by the resolver as any
instance is.

**Holes.** Where `T` still holds a type variable, or a type with a written
instance (`Dict`, `Set`), those subterms are holes. The lowering resolves a
witness for each (a witness parameter, or `Dict`'s instance applied to its
key and value witnesses), and applies `check` to their methods first, so the
reference's type is `(String -> Handle -> H1) -> … -> String -> Handle ->
T`. The backend's generated check calls a hole's function at any subterm of
that hole's type. After specialization a variable's hole is concrete, and
checking it either inline or through the hole is the same check, since
instances are coherent. So matching holes by type is safe. Before
specialization, or where the specializer gives up (D356), the variable is
still a variable and the hole is the only way to check it.

3. **D424 · A `Dict` or `Set` where no witness reaches is refused.** It was
decided by Gilbert on 2026-09-22. D401 has two inbound paths with no witness:
an `erlang` row's declared result (and its `Succeed`, `Fail`, callback
argument and `Source` event), and a root's argument. There the generated
check could build the tree only by naming a Geng value, which it may not. So a
`Dict` or `Set` in such a position, at any depth, is a build error that names
the position. The author declares a `Handle` there and applies `inbound`,
D422's shape, which makes the *O(n log n)* rebuild a visible call, as D373 and
D375 make other costs visible. Going **out**, a `Dict` or `Set` needs no
witness. It becomes a map by a generated walk of the tree `core` declares
(88 µs for a thousand entries), wherever D401's outbound wrappers are. By the
2026-09-22 census the only row this refuses is D417's own probe,
`corpus/interop/boundary-believed`'s `dict`.

***D424 is withdrawn*** (§EI23.4). D425 replaced the mechanism it rested on:
the BEAM builds a `Dict` or a `Set` from an Erlang map itself, under a
comparison generated from the key's type, so there is no position where no
witness reaches and nothing to refuse. `boundary-believed`'s `dict` row takes
the map.

### EI23.2 · The steps

1. **`Inbound` in `core`, and the lowering's witness.** `core/src/Inbound.geng`
   declares `class Inbound a where inbound : String -> Handle -> a` and the
   row `check`. `Type.Resolve` answers a witness for `Inbound` at any type
   with no written instance, and fails only for an extensible record or an
   unconstrained variable. The latter is D419's refusal, as the resolver
   already words it. `Core.Lower.Expression` builds the table. The BEAM
   emitter turns each reference to `check` into the generated check, with the
   caller's `Where` in the crash. No `Dict` yet. A `corpus/interop` case
   holds a generic check at scalars, a record, a custom type, `Array`, a
   function and a nested variable, with the specializer both on and off.
2. **D423 and D424.** `Dict`'s and `Set`'s instances in `core`, over a row
   answering a map's entries, and the generator's holes. `Dict` and `Set` go
   out as maps. D424's refusal is added, and `boundary-believed` changes to the
   `Handle` shape.
3. **D421.** A failure variable, or the value variable of a row that never
   answers, is handed a crashing continuation. A variable only Erlang can
   supply is refused, and the refusal names D422's shape.
4. **D416's call and cast**, on `Inbound reply`.
5. **The documents.** `ffi.md` F3, `state-of-geng.md`'s classes, and what
   `inbound` is on `js`. There `check` has no row, so a program that reaches
   it is refused by the target gate, which D419 allows, since it keeps `js`
   believed.

### EI23.3 · Step 1, built: `Inbound` in `core`, and the check at every type

**`core`** has `Inbound` (`src/Inbound.geng`), with `class Inbound a where
inbound : String -> Handle -> a` and one row, `check`. Its `erlang` side,
`geng_core_inbound:check/2`, raises `geng_internal` if it is ever called,
since the backend replaces every reference with the check it generates, and
it carries a `no_return()` spec for `dialyzer`. Its `js` side answers the
term.

**The `js` row was not in the plan.** Without it, importing `Inbound`
without using it was refused on `js` (*EXTERNS DO NOT SERVE THE TARGET*),
because the target gate reads every module a program is made of and not what
it reaches. Step 2 has `Dict` and `Set` import `Inbound` for their instances,
so every JavaScript program with a `Dict` would have been refused. So
`inbound` on `js` believes the term, as D419 and D200 say it does, and
§EI23.2's step 5 no longer has to say how `js` refuses it.

**The front end.** `Type.Resolve.witnessFor` answers `FromInbound holes
subject witnessType` for `Inbound` at any type with no written instance: a
type constructor, a closed record or a function. The holes are
`inboundHoles`: type variables and types with a written instance, each once,
with a function's arguments not walked, since they go out. Each hole's
witness comes from `witnessFor`, so an unconstrained variable is the
resolver's own *UNCONSTRAINED TYPE VARIABLE*, which is D419's refusal
(`reject/inbound-unconstrained`). `Core.Lower.Expression.inboundWitness`
builds `{ inbound = Inbound.check h1 … hn }` with the reference typed at
`H1 -> … -> Hn -> String -> Handle -> T`. The specializer needed nothing: a
closed built table is its `Built` witness, keyed by its type, as a record's
`Eq` is.

**The BEAM backend.** Before a binding is written, `Emit.checksFor` finds its
references to `Inbound.check` and makes each one's check into the module's
normalizers (`Inbound.check`). The reference is then the curried value C3
asks for, or, when all its arguments are there, a direct call. The generator
takes holes: a subterm that is a hole's type is `Hole i`, a call to the
`i`th function in the tuple `Hs`, and a type with a hole inside it gets a
normalizer that takes `Hs` first. A hole the specializer made concrete, one
with no variable in it and not a `Dict` or `Set`, is not called. It is
checked inline, as the same check it would have been handed, so a
specialized program's checks are D401's own functions. The row's extern is
not written, since nothing calls it. The crash names the caller's `Where`.

**The `js` backend** takes a reference's holes and drops them
(`Generate.CoreJS.Expression.inboundCheck`). Before that, a reference with a
hole called the two-argument row with the hole as its `Where`, and
`maybeOf$s0` came out a string: *is not a function*.

**A `-spec` that was wrong before this.** A constrained binding the
specializer leaves generic takes a witness first, and its value's spec said
it did not. No interop library had been checked by `dialyzer` unspecialized
until this step's case asked for it. `Spec.value` now writes a `fun((map())
-> …)` per constraint.

**The cases.**

- `corpus/interop/inbound`: 38 rows from Erlang, a good term and a bad one
  at scalars, a record (an extra field dropped, a missing one refused), a
  custom type, a recursive one, an `Array`, a function whose result is
  checked when Geng calls it, a variable handed down `maybeOf` and `pairOf`,
  and `callChecked`, D422's shape over a `Task` row. Every bad term is a
  boundary crash naming the caller's `Where`. The case sets
  `"unspecialized": true`, a new key: `beam.py` builds it again with
  `GENG_CORE_PASSES=none`, where the holes carry the checks, and holds it to
  the same output. It passed both ways, and identically before the
  hole-needed filter was added.
- `corpus/accept/inbound-round-trip`: values out through an identity row as a
  `Handle` and back through `inbound`, directly and through two levels of
  constrained helper, on every target: checked on the BEAM and believed on
  JavaScript, with the same output.
- `corpus/reject/inbound-unconstrained`: `inbound` at an unconstrained
  variable, and at `Maybe a` with no constraint.

**The gates**, 10 of 10 in 2,641 s and then 1,029 s for the two reruns,
with `fmt-fuzz` left out, since no syntax moved. `core-golden` and `fmt`
failed the first time for the same three expected reasons: the new accept
case had no golden, and `deps.sha256` gained `core.Inbound`, with every other
module's hash unchanged. They passed once those were recorded. `run` is at
1,426 pass, 35 diverge and 171 skip, with the two new cases passing on every
target that has what they need. `beam` passes with 17 interop cases, and the
wire census grew with the new cases. `suites` passes 23 of 23.

### EI23.4 · D425, and step 2: a `Dict` and a `Set` cross as maps

**What step 2 found.** D423 has a `Dict` nested in a checked type reached
through a hole, and the resolver finds a hole by walking the type as it is
written. A `Dict` inside a **constructor's field** — `type Holder = Holding
(Dict Int String)` — is not in the type as written, so it is not a hole, and
D424 refused it. Walking into the declaration is not open to the resolver
either: it holds the interfaces of the modules this one imports, and a field's
type may come from a module it does not import at all. The backend has every
declaration and cannot call a Geng value. So neither half could build it.

**D425 · A `Dict` and a `Set` coming in are built in Erlang, under a
comparison generated from the key's type.** Decided by Gilbert on
2026-09-22, in place of D423, and D424 is withdrawn with it. `classes.md`
§2.2's structural rule is what a type without a written `Ord` means, and the
written ones in the whole tree are `core`'s: the scalars, `String`, `Char`,
`Bool` and `Array`. So a comparison can be generated from a key's type for
every key a program can have, and it is: a custom type by its constructors'
declaration order and then their fields, a record by its fields in
alphabetical order, an `Array` element by element and then by length, and a
scalar, `String`, `Char` or `Bool` by Erlang's own order, which is the same
order. A `Float` has its own, since `Ord Float` puts a NaN last. A key type
whose `Ord` is **written** and is not one this generator names is refused
rather than ordered by a guess: `Link.Program.writtenOrd` carries the
written instance heads from Core, which is the catch if `core` ever writes
another one.

What that buys: one rule for every key type, no holes for a `Dict`, no
`Inbound` instance in `core`, no `Ord` constraint on a caller's signature,
and D424's refusal is not needed, so an `erlang` row may declare a `Dict`
again and a root may take one.

**What is built.** `Geng.Beam.Inbound` generates the comparison (`$cmp$N`)
and calls `geng_in:dict_in/5` or `geng_in:set_in/4`, which check each key and
value, sort the entries by it, keep the later of two keys it calls equal, as
folding `Dict.set` would, and build a balanced red-black tree: every node
black but the deepest level's, which is red where the tree is not full, so
every path holds the same number of black nodes. *That tree was not the
one `core` keeps (review-2026-11-21 E1, corrected 2026-11-21): `Dict` is a
left-leaning red-black tree, a 2-3 tree, and its `remove` relies on no red
node being a right child and none having two red children. With more
entries on the right, a red node was a right child, and removing one key
from a dict of 5 lost another; 115 of the 820 single removals over sizes 1
to 40 did. `tree/1` now builds a 2-node or a 3-node (a black node whose
left child is red) at each level, the entries spread as evenly as the
children's heights allow, checked for N from 0 to 300; the old builder
failed every N but 2^k - 1. `interop/inbound-collections`' `lostOnRemove`
row removes each key of a dict from Erlang of each size 1 to 60.* Going out, `Inbound.outward`
generates `$out$N`, which turns a `Dict` into a map from each key to its
value and a `Set` into a map from each member to `[]`, which is what
`sets:from_list(L, [{version, 2}])` builds — **D420's text says `true`, and
that is wrong about `sets`' version 2 shape**. It is applied to an extern's
argument, a root's result, what a callback answers, and the value and failure
of a `Task` a root hands back, which Erlang reads with `geng_rt:run`. A root
whose result is converted gets `term()` for its result in its `-spec`, since
the map is not the Geng type the spec would name.

**Where a value still crosses as the tree**: at a type variable. `out : a ->
Handle` hands a `Dict` out unconverted, because nothing at that position says
it is one, which is D424's old note and stays registered. On JavaScript a
`Dict` cannot cross a row at all — F3's rule for a `js` row is that only
JavaScript's own values cross — so this is the BEAM's question only.

**The cases.** `corpus/interop/inbound-collections`: a `Dict` and a `Set` in,
at the top of a checked term, in a record's field and in a constructor's
field, with a bad key, a bad value and a term that is not a map; and out, from
a root's result, a `Task`'s value, an extern's argument and a callback's
answer. It also holds **D425's rule to Geng's own `Ord`**: for ten key types —
`Int`, `String`, `Char`, `Bool`, `Float` with its NaN and infinities, `Maybe
Int`, `Array Int`, a record, a custom type with four constructors of
different shapes, and `Maybe (Array Char)` — the keys the tree holds are in
the order `Array.sort` gives and every key is found in it. With
`geng_in:cmp_plain` reversed by hand, nine of the ten rows fail (the tenth is
the `Float` row, which uses its own comparison), so the check catches what it
is for. The case is built again with `GENG_CORE_PASSES=none` and gives the
same output. `corpus/interop/boundary-believed`, D417's probe, records the
change: the Erlang map its `dict` row hands back is now built, and the trees
it used to accept are refused.

**What it costs.** `bench/inbound` measures it now that it is built, and its
`d401` column for a `Dict` is the generated build rather than the tree walk
it was in §EI22.7: 586 µs for a thousand `String` keys and 360 µs for a
thousand `Int` keys, against 1,141 and 659 for the prototype's Geng-written
instance, so about **twice as fast**, which is §EI22.7's 2.2 measured again
on the built thing. Each figure holds the whole crossing, since a root's
`Dict` answer goes back out as a map (102 µs a thousand). The prototype
package's module was renamed `Proto`, since `core` now has a module called
`Inbound`.

**A root with no parameters of its own** — `counts = inbound "…"` — is a
function, and what it answers is the root's answer, so `geng_in:fn_out` takes
the conversion as well. The bench found that: its roots are all point-free,
and their `Dict`s went out as trees until `fn_out` grew the argument.

**The gates**, 10 of 10, in 2,318 s and then 949 s for the two reruns.
`fmt` and `beam` failed the first time for one reason: the roots in
`bench/inbound` and in `inbound-collections` are point-free, so the `fn_out`
fix above changed what they answer — a map where the recorded output said a
tree — and two `bench` files were unformatted. `run` holds at 1,426 pass, 35
diverge and 171 skip, `beam` at 18 interop cases and a link of 137 of 137,
and `core-golden`, `wire`, `cache` and the rest did not move: nothing in this
step changed the Core a program compiles to, only the Erlang the backend
writes from it.

### EI23.5 · Step 3, built: D421's three kinds

**The refusal** is `Canonicalize.Module.checkErlangVariables`, beside D411's
checks on a row's names, and it is asked of a row with a Geng body too. It
reads the declared type: the positions Erlang hands Geng a value at (a pure
row's result, a `Task` row's failure and value, and, through them, what a
function Erlang hands in answers), and the variables a row's own arguments
hand Geng values of. A variable in the first that is in the second is D222's
builder and is believed; one that appears nowhere else in the row's type is
the second kind; anything else is refused as *EXTERN HANDS IN A TYPE
VARIABLE*, and the message says to answer a `Handle` and put `Inbound` on the
Geng function around the row, which is D422's shape.

**What counts as handing Geng a value of a variable** had to be widened after
the first build refused `core`. §EI22.4's census calls `Bytes.hostEndianness
: endianness -> endianness -> Task x endianness` a builder, and it is one,
but not by answering a function: the row is handed both values and gives one
back. So the rule is the argument itself being the variable, a function the
row calls answering it, or a record field or an `Array`, `Maybe`, `Result`,
`Dict` or `Set` of it. A parameter of any other named type is not one: a
`Server request reply` is a handle, and no `reply` crosses inside it, which
is what makes D416's call the refused kind. All 33 rows build as they are.

**Which variable is which** was sharpened by the first gate run. A *pure*
row always answers, so a free variable in its result is Erlang's to supply and
is refused; only a `Task`'s failure or value, which the implementation may
never call, is the second kind, and only when the whole of that position is
the variable. A variable inside a structure there — `Task x (Maybe a)` — is
refused too, since the value around it does arrive and only the `a` could
not be checked. One row is exempt by name: `Inbound.check`, whose result is a
variable at every use and which no boundary reaches, since the backend puts
the generated check in its place (D422).

**The run-time check** is in `Emit.completion`. Where the type at a `Succeed`
or a `Fail` is such a variable, the implementation is handed
`geng_in:no_value(Where)` in place of the continuation, so calling it is a
boundary crash that names the extern and which of the two it was. It is a
named function with a `no_return()` spec rather than an inline `fun`, because
`dialyzer` reports every created fun that cannot return, and an inline one
would have added a warning to each of the eighteen interop cases' records. It
costs nothing on the way through (§EI22.7).

**The cases.** `corpus/reject/extern-erlang-variable` is the refusal, twice:
at D416's own shape, where the variable is in the row's argument, and at a
pure row whose result is a free variable. `corpus/interop/inbound` gains two rows whose
implementations call the continuation anyway: `failNow : Handle -> Task x {}`
and `neverAnswers : Handle -> Task String a`, each a boundary crash naming
the extern and the position. The case still gives the same output with the
specializer off. `corpus/interop/boundary-believed`, D417's probe, is
rewritten to what its three findings have become: the row that answered a
type variable answers a `Handle` and its caller checks it with `inbound`, the
`Task` row's value is D421's second kind and crashes whatever the term is,
and the `Dict` row takes the map.

**The gates**, 10 of 10 in 2,633 s, after a first run in which `beam` failed
and said what §EI23.5 above now records: D417's probe and the eighteen
interop cases' `dialyzer` records. `run` is at 1,433 pass, 35 diverge and 172
skip, with the new reject case on every target.

### EI23.6 · Step 4, built: D416's call and cast

`geng/beam` gains `Beam.Client`, the caller's side of a `gen_server` where
`Beam.Server` is the callee's:

| | |
|---|---|
| `call : Inbound reply => Pid -> request -> Task CallError reply` | five seconds, `gen_server`'s own default |
| `callWithin : Inbound reply => Int -> Pid -> request -> Task CallError reply` | and this many milliseconds |
| `cast : Pid -> request -> Task x {}` | answers as soon as it is sent |
| `type CallError = NoServer | TimedOut | Crashed String` | the reason as Erlang prints it, without its stack |

**It is D422's shape, and the first thing built on it.** The row answers a
`Handle`, and `call` applies `inbound` to it, so the reply is checked at the
type its caller declared. A `Pid` is what names the server, which
`Beam.Process.whereis` answers for a registered one, so §EI21.7's names and
this fit together without a second kind of reference.

*Replaced 2026-09-24 by D445 (`m2-beam-toptier.md` §TT15.3): the scheduler
waits for the reply itself, and no process is started for a call. What
follows is what was built first.* **The call waits in a process of its own** (D375), which `geng_client.erl`
spawns, since `gen_server:call` blocks and an extern may not stop the
scheduler. Cancelling the task kills it.

**That process is linked**, which the case found the hard way. F3 refused
what the implementation first handed `Fail` — the atoms were `timed_out` and
`no_server` where D367's shapes are `timedOut` and `noServer` — and the
boundary crash was raised in a process nothing watched, so the task waited
for an answer that could never come. Linked, such a crash ends the tree with
its reason (D376), and the `Fail` a wrong term reaches is a crash the caller
sees.

**`corpus/interop/otp-call`** has a Geng module calling an Erlang
`gen_server` and a Geng one: a reply checked at the caller's type, the same
call at a type the reply is not (a boundary crash naming the call), a cast
followed by a call that sees what it did, a server that takes longer than the
caller waits, one that crashes, and a name nothing is registered under. The
servers are started by a keeper process, because `geng_rt:run` runs a tree in
the process that calls it and a linked process ending abnormally ends the
tree with its reason (D376) — so a server the driver itself linked would take
the call that crashed it with it, rather than the call answering `Crashed`.
It gives the same output with the specializer off.

**The gates**, 10 of 10 in 2,645 s, at the first run. `beam` holds 19 interop
cases, and nothing else moved.

### EI23.7 · Step 5: the documents

`ffi.md` F3 gains the amendment for D419–D425: the table of what a variable
on an `erlang` row is, what `Inbound` is for, and `Dict` and `Set` crossing as
maps. `m1b-extern.md` records the narrowing beside D200 itself, since that is
the decision this half undoes on the BEAM and leaves standing on JavaScript.
`classes.md` §1 names the eighth class and says why it is neither group's: its
instances are supplied at every type, as §1.1's three are, but they are not
derived structurally — the witness is built where it is used, out of the check
the backend generates, the way §G38's record witness is.
`state-of-geng.md`'s class list has it too.

With that, D419, D420, D421, D422, D424 (withdrawn) and D425 are built, and
D416 is closed. What is left of this half is in `open-items.md`: a `Dict` at a
type variable goes out as the tree, and a `Dict` whose key type is still a
variable where the backend emits it — a site the specializer gave up on — is
refused rather than built.


## EI24 · The grid port, written again — **2026-09-22**

§EI21 took five items off `~/prj/beam-experiment/geng/FINDINGS.md` and built
them: D414 (a callback module is a root without being named), D415 (a server
stops, an `init` declines), D416 (call, cast, names, timers), D418
(`erlang-libraries`) and D419–D425 (what a type variable on an `erlang` row
is, and a checked reply). The port was then **written again** on top of them,
which is the only way to find out whether what was built is what the program
wanted. It is the same program: the same five end-to-end tests and the same
supervision experiments pass, 468 lines added and 529 taken away.

### EI24.1 · What the program stopped writing

`Grid.Ext`, which was "everything the scheduler asks of Erlang", went from
170 lines to 100, and `grid_ext.erl` from 180 to 132. What left it:

- **The nine call and cast externs** and the Erlang that spawned a process to
  make each call. In their place is `Grid.Call`, 161 lines of Geng over
  `Beam.Client.callWithin` and `Beam.Client.cast`, with one function per
  server so that the reply type is written down —
  `callStore : Int -> StoreCall -> Task CallError StoreReply` is now an
  ordinary Geng function whose `Inbound` constraint is what checks the reply.
  A server is found by `Beam.Process.whereis`; it is still *registered* by its
  Erlang child spec, since the supervision tree is Erlang, and
  `Beam.Process.register` had no caller here.
- **`stopSelf`**, and with it the `StopNow` message a job actor sent itself so
  that a call's reply went out before its supervisor's `shutdown`. A callback
  answers `Server.Stop` now. `Grid.JobActor`'s state is a `Job` rather than a
  `Maybe Job`, and the `tracking` helper that made every callback a no-op
  after the job ended is gone: an actor that is stopping does not run another
  callback. That is the change that reads best.
- **`sendAfter`**, now `Beam.Process.sendAfter` to `self`.
- **The hand-set `ERL_LIBS`** around `geng make`, now
  `erlang-libraries = ["_build/default/lib"]` in `geng.toml`.

Nothing in the five fixes turned out to be shaped wrongly for the program
that asked for them. Two things did turn up.

### EI24.2 · D414 roots what the build compiled, and this program imports no server

`geng/build` dropped the seven server modules from `geng make`'s command line,
since D414 roots a module whose exports include an `init` answering
`Beam.Server.Init`. The build succeeded and the tree died at start:

    exception error: no match of right hand side value {error,nofile}
      in function geng_server:init/1 (geng_server.erl:37)

D414 roots such a module **among the modules the build compiled**, and the
build compiles what the named roots reach. In this program nothing imports a
server: what starts them is an Erlang child spec, which names them as atoms.
With `geng make Grid.Main Grid.Http`, exactly one of the seven was rooted —
`Grid.Scheduler`, which `Grid.Http` happens to import for two pure helpers —
and the other six were not compiled at all, so `code:ensure_loaded` answered
`{error, nofile}`.

So D414 does nothing for the shape §EI21.1 quoted it against. *G2.3*'s
`Grid.Scheduler` was rooted only because something imported it; had the port
left `Grid.Store` off instead, the first port would have failed the same way
this one did. The port names all nine modules again, as it did before.

What could answer it, for Gilbert:

1. **Root every callback module in the project's own source**, not only the
   compiled ones — read the modules the package has, not the ones the roots
   reached. That is what an author means by "this module is started by OTP",
   and it costs compiling modules nothing imports, which is what naming them
   on the command line costs today.
2. **Leave D414 as it is and make the failure say so.** `geng_server:init/1`
   could name the module and say that a `beam` build compiles only what its
   roots reach, instead of a `badmatch` on `{error, nofile}`. The program
   still has to name its modules; it just finds out sooner and in words.
3. **Both**: (1), and (2) for a module that is genuinely absent.

Both are built, in §EI25: a `beam` build compiles the whole project (D426),
and a callback module that is still not there is named by the runtime rather
than found as a `badmatch`.

### EI24.3 · A `Dict` cannot be in a message between two Geng servers

D425 makes a `Dict` that comes in an Erlang map, and the port's second finding
is where that leaves Geng talking to itself. The fairshare tree is a
`Dict String Int`, and the first port sent it as an `Array` of
`{ path, weight }` because its author assumed a `Dict` could not cross at all
(*G5.2*, which the probe then showed was wrong about compiling). With D425 the
obvious simplification is to send the `Dict`. It crashes:

    {geng_boundary,<<"Beam.Client.call's reply">>,
                   {rBNode_gren_builtin,#{color => black,key => <<"default">>,...}},
                   <<"Dict, which is a map">>}

The term that crossed is the `Dict`'s own tree, and the check wants a map.
Both halves are doing what they were built to do. `Inbound.outward` converts a
`Dict` on its way out of an extern's argument, a root's result, a `Task`'s
value, a callback's answer and a point-free root's function (§EI23.4) — but a
`gen_server` reply is none of those: `geng_server` hands the reply straight to
`gen_server:reply`, as a Geng value, and the caller's `Beam.Client.call`
checks what arrives as an inbound value, which since D425 means a map. The
same goes for a cast's message, and for `Beam.Process.send`.

So the rule, unwritten until now, is that **no message between two Geng
servers may contain a `Dict` or a `Set`**, which is narrower than anything
either decision says on its own. Three ways out, for Gilbert:

1. **The check takes either shape.** `geng_in:dict_in` accepts a map or a
   tree the same type would have built. It is a few lines, and it gives up
   D425's guarantee that what is inside a `Dict` was checked, since a tree is
   believed as it stands — unless it is walked, which costs what a map costs.
2. **The reply and the message go out converted.** `Beam.Client.cast`'s
   message, a `Beam.Server` callback's reply and `Beam.Process.send`'s message
   are `outward` sites like the rest, so a `Dict` leaves as a map and arrives
   as one. Geng-to-Geng then pays a conversion both ways for a collection that
   never left Geng, which §EI22.7 measured at 586 µs a thousand keys.
3. **Say the rule and refuse it at compile time.** A `Beam.Client` call or
   cast, or a server callback, whose type contains a `Dict` or a `Set` is
   refused where it is written, naming the `Array` round trip as what to do
   instead. Nothing is converted and nothing is believed; the program writes
   what the port wrote by accident.

Built as (2), in §EI25: a server's reply is an outward site (D427), and the
message of a cast, a call's request and a `send` carry a witness that converts
them (D428), so a `Dict` crosses as a map in every direction. The port keeps
the `Array` of nodes, since nothing made it change, and `FINDINGS.md` 5.2
records the crash that found this.

### EI24.4 · The one thing that had to change in the glue

D415's `ignore` reaches whoever asked for the child: `supervisor:start_child`
answers `{ok, undefined}`. The port's Erlang matched `{ok, Pid} when
is_pid(Pid)` and made everything else an error, so a job actor that declined
to start would have crashed `job_manager`. `Grid.Ext.startJobActor` answers a
`Maybe Pid` now, and `Nothing` is a job that needed no actor. Nothing in Geng
says this; it is what OTP does with `ignore`, and a program that takes D415 up
has to know it. It is in `FINDINGS.md` as 1.16 and is worth a line in
`Beam.Server`'s documentation of `initOrStop`.


## EI25 · The two the second port found, built — **2026-09-22**

§EI24's two findings are D426, D427 and D428. Gilbert took both, and the
`Dict` one in its whole form rather than the interim: one shape at the
boundary, in every direction, rather than a compile-time refusal of the types
that cross wrongly.

### EI25.1 · D426: a `beam` build compiles the whole project

D414 roots a callback module the build compiled, and §EI24.2 is that the build
compiles what its named roots reach. On the `beam` target it now compiles every
Geng module the project has, whether anything imports it or not
(`Build.Reach`, `WholeProject`, which `Make.reachOf` asks for on `beam` and
nowhere else). D414 then roots the callback modules out of that set, and a
server started by an Erlang child specification needs no mention on the
command line.

`Sources` holds more than the project's Geng modules — the frontend puts every
kernel and extern implementation file there too, keyed by the module it belongs
to, because `Generate.extSources` reads them from it. The first draft crawled
all of them and parsed `src/Ext/Terms.js` as Geng. `Build.gengModules` is the
filter.

**What it costs**, and why it is the `beam` target's alone: a module the
program does not use is compiled, so its errors are the build's. On a target
where nothing outside Geng can enter a module, that buys nothing. On the BEAM
it buys the thing D414 was for.

**The error that is left.** A child specification can still name a module that
does not exist, and a dependency's callback module is not rooted, since a
build roots its own package's. `geng_server:init/1` said
`{badmatch,{error,nofile}}` from `code:ensure_loaded`; it now raises
`{geng_no_callback_module, Module, Reason, …}` with a sentence saying a `beam`
build compiles every module of the project, so the name is what to look at.

### EI25.2 · D427: a server's reply crosses as Erlang's shapes

D425 made an inbound `Dict` an Erlang map, and `Inbound.outward` converts one
out of an extern's argument, a root's result, a `Task`'s value and a
callback's answer. A `gen_server` reply was none of those: `geng_server` hands
what the callback answered straight to `gen_server:reply`, so a `Dict` left as
the tree Geng holds it as, and the caller's `Beam.Client.call` refused it,
since a reply is checked as an inbound value. §EI24.3 is that crash.

The backend now emits the walk for the reply type beside the root, as
`f$reply/1`, when the reply holds a collection, and `geng_server` applies it
when the module has one — which is no server the corpus had before this. The
reply type is the `reply` of `Beam.Server.Call state reply`, which the backend
knows by name as D414 knows `Beam.Server.Init`. The state is not converted and
not checked: it never leaves Geng.

### EI25.3 · D428: `Outbound`, the way out through a row that takes anything

Converting the reply left the other half of §EI24.3: a cast's message, a
call's request and a `Beam.Process.send`. Each is an extern argument, which
D425 does convert — but only where the row's declared type says what the value
is. These rows are generic (`cast : Pid -> request -> Task x {}`), so there is
no type to convert from, and a `Dict` left as a tree. The first run of
`corpus/interop/server-collections` is the crash, in the other direction:

    {geng_boundary,<<"Store.handleCast, argument 1">>,
                   {rBNode_gren_builtin,#{…}},<<"Dict, which is a map">>}

**`Outbound` is `Inbound`'s mirror**, and is built the same way (D422,
§EI23.3). `core`'s `Outbound` declares `class Outbound a where outbound : a ->
Handle` with one row, `out`. The resolver supplies an instance at every type,
as a reference to that row typed at the type, with the subterms it cannot walk
itself as holes; the lowering builds the table (`{ outbound = Outbound.out h1
… hn }`) and its type, since a module that calls a constrained function need
not be able to name the class; the BEAM backend puts the conversion it
generates for that type in the reference's place, which is the same `$out$N`
walk D425 already made; and the `js` backend drops the holes and answers the
value, because JavaScript converts nothing (D200).

`Beam.Client.cast`, `call` and `callWithin`, and `Beam.Process.send` and
`sendAfter`, now carry it. Their rows take a `Handle`, so an extern is still
never constrained (D422): the Geng function around the row carries the
constraint, applies `outbound`, and hands the row a value already in Erlang's
shapes.

**What is not built: a hole in an outward walk.** The inbound side calls a
hole at a subterm whose type is still a variable; `Out` is a conversion or
nothing, and has no way to. So a reference to `Outbound.out` whose type still
holds a variable — a site the specializer gave up on, where the use is at a
structure containing the enclosing definition's variable — is refused by name
rather than converted without the hole, which would send a `Dict` as its tree.
No corpus case reaches it, and the first program that does decides whether the
walk grows holes. It is in `open-items.md`.

### EI25.4 · What holds it

`corpus/interop/server-collections`: a `Beam.Server` whose state is a
`Dict String Int` and whose replies carry a `Dict` and a `Set`, started with an
Erlang map. An Erlang caller reads the replies as maps and as `sets`' version 2
shape (`sets:to_list` works on one), casts a map in, and a Geng caller asks the
same questions through `Beam.Client.call`, whose check at the declared type
builds the collections again — it answers at all only because the reply
crossed as a map. `mergeThenAll` is D428's half: a Geng cast whose message is a
`Dict`, which the server's own check builds.

`corpus/accept/outbound-round-trip` holds the pair on **every** target: a
value out through `outbound`, through an identity row, and back through
`inbound` at the same type, for a `Dict` and a `Set` alone, in a constructor,
in a record and in an `Array`. The seven targets print the same thing, which is
what says the two directions are each other's inverse on the BEAM and both
identities on JavaScript.

`corpus/interop/otp-call`, `otp-server` and the rest hold what a reply and a
message were before: a type with no collection in it is converted by neither
half and emits no walk.

**The gates.** 8 of 11 at the first run, then 3 of 3. The three were each this
step's own bookkeeping rather than a claim about the code: `fmt`'s check 6
wanted `Emit.geng` formatted after the edit, `core-golden` wanted `--update`
for `core`'s new `Outbound` module, and `beam` wanted the case's `dialyzer`
row for the dead clause `core`'s specialized `Dict.set` leaves in
`server-collections`, which is the line `platform` and `platform-c-locale`
already record. `run` holds **1,648 case-runs — 1,440 pass, 35 diverge, 173
skip**, and `beam` **20 interop cases** with the link at 138 of 138.

---

## EI26 · Where this half stands, 2026-09-22

§EI9 planned six steps and they are done (§EI18.1). What came after them was
not planned at all: a real program, the grid port, written on what had been
built and then written again on what its own findings changed (§EI21, §EI24).
**Eight of this half's thirty decisions come straight from it** — D414 to D418
and D426 to D428 — and the seven of D419 to D425 come from D417, which is the
probe it asked for. That is the argument for writing a second real program
before calling a half finished.

### EI26.1 · The decisions, and what became of each

| | | |
|---|---|---|
| D399, D400 | the library build, and a constrained root refused by name | built, §EI13 |
| D401 | F3's normalizer generated from the declared type | built, §EI14 |
| D402 | D367's spelling kept: first letter lowered, nothing special-cased | taken; its documentation half written 2026-09-22, `ffi.md` F2 (§EI26.3) |
| D403, D404 | a nested `run` refused by name; a supervised tree as an OTP process | built, §EI12 |
| D405 | `runtime = "beam"` | built, §EI11 |
| D406 | the `geng/beam` package: platform, OTP wrappers, `Pid` and monitors | built, §EI15–§EI17 |
| D407 | every one of D401's checks stays on | taken, §EI14.7 |
| D408 | a callback is a root of the message alone | built, §EI16 |
| D409 | `main`'s process and a `parallel` child's own their mailboxes | built, §EI17 |
| D410 | `geng repl` is deleted | built, §EI19 |
| D411, D412, D413 | an `erlang` row's names, a top-level value computed once, a row that resolves | built, `m2-beam.md` §BM30–§BM32 |
| D414 | a callback module is a root without being named | built, §EI21.4, **amended by D426** |
| D415 | a `Beam.Server` can stop, and its `init` can decline | built, §EI21.4 |
| D416 | call, cast, registered names, timers | closed, §EI21.7 and §EI23.6 |
| D417 | what crosses unchecked, probed before anything was built on it | done, §EI21.5 — it gave D419 and D420 |
| D418 | `erlang-libraries` on `ERL_LIBS` | built, §EI21.8 |
| D419, D421, D422 | `Inbound`; the three kinds of variable on a row; a row is never constrained | built, §EI23.3 and §EI23.5 |
| D420, D425 | a `Dict` and a `Set` cross as Erlang maps, built by the backend under a generated comparison | built, §EI23.4 |
| D423, D424 | the `core`-instance mechanism, and the refusal that went with it | **superseded and withdrawn** by D425 |
| D426 | a `beam` build compiles the whole project | built, §EI25.1 |
| D427, D428 | a server's reply is an outward site; `Outbound` for the rows that take anything | built, §EI25.2, §EI25.3 |

**The shape the half settled into**, which no single decision states: *a value
crossing the BEAM boundary is converted and checked at the type the program
declared, in both directions, by code the backend generates.* D401 built the
inbound half from a declared type, D419–D422 extended it to a type only the
caller knows, D425 made collections cross as Erlang's own shapes, and D427 and
D428 closed the two places going out that had no declared type to convert from.
D200's "believed" survives only where the row's own arguments supply the value,
and on JavaScript, where it is unchanged.

### EI26.2 · What holds it

`corpus/interop/` is §EI9's sixth step and is **20 cases**, each a library or a
program `beam.py` builds and calls from an Erlang driver of its own, with
`dialyzer` run over every build. They are the record of this half: `normalize`
is F3 row by row, `inbound` and `inbound-collections` are D419–D425 in both
directions, `otp-server`, `otp-server-stop`, `otp-worker` and `otp-call` are
the wrappers and the client, `process`, `process-names` and `process-remote`
are `Beam.Process` on one node and two, `server-collections` is D427 and D428,
`library-roots` and `main-and-library` are D399, `callback-roots` is D414 and
D426, `boundary-believed` is D417's probe rewritten as what it found,
`value-once` is D412, `erlang-libraries` is D418, and `platform`,
`platform-c-locale` and `platform-exit` are D406's platform.

Beside them: `accept/inbound-round-trip` and `accept/outbound-round-trip` hold
the two directions as each other's inverse on **all seven Geng targets**, which
is what says the classes are identities on JavaScript; `reject/` holds each
refusal this half added; and `geng_rt_rules` is 41 rows over §E18 and D403,
D404 and D409. The numbers the gate reports are in `m2-beam.md` §BM33.2.

### EI26.3 · What is open

Three things, all registered in `open-items.md`, none blocking. A fourth,
found by this check, is done:

- **D402's documentation half** was not written where a `beam` package author
  reads the rule — *a constructor's atom is its name with the first letter
  lowered, and nothing is special-cased*, so `{err, E}` rather than
  `{error, E}`. It was here (§EI3) and in `m2-beam.md` §BM19.4, which is where
  a compiler author reads it. *Written the same day, 2026-09-22: `ffi.md` F2
  carries it as an amendment beside D192's, and `Beam.Process`'s module
  documentation already stated it for a message.*
- **`geng_server`'s deferred reply and `terminate`**, so that a state holding a
  handle is closed when the server stops (§EI16, §EI18.4).
- **A `'DOWN'` in `handleInfo`, and a link to a pid** (§EI17.4). A monitor
  delivers into a `Source` a callback would have to block on.
  *All three probed and the `'DOWN'` built on 2026-09-23 (§EI27): D429 is
  `monitorMessage`, and the probes turned the rest into §EI27.5's questions.*
- **An outward walk has no holes** (§EI25.3). `Outbound.out` at a type that
  still holds a variable is refused by name rather than converted. *Closed
  as decided, D472 (`m2-beam-toptier.md` §TT43.5).*

The three that are open each wait for a program that asks, which is how the
five of §EI21 arrived.

---

## EI27 · The server's three open items: one built, two probed — 2026-09-23

§EI26.3 left three things on `geng_server` and `Beam.Process` waiting for a
program that asks. Gilbert's call on 2026-09-23 was to build the one that fills
a gap an OTP program meets early, a monitor's `Down` reaching `handleInfo`, and
to write probe programs for the other two, a deferred reply with `terminate`
and a link to a pid, so that what each would mean is measured before anything
is decided. The probes are `corpus/interop` cases, as D417's
`boundary-believed` was (§EI21.5): they record today's behaviour, and a case is
rewritten when a decision changes it. With them and D429's case, `corpus/interop` is
24 cases.

### EI27.1 · D429: a monitor's `Down` as a message to `handleInfo`

**D429 · `Beam.Process.monitorMessage : Outbound msg => Pid -> (Down -> msg)
-> Task x Monitor`.** When the watched process ends, the message `toMessage`
makes of its `Down` goes to the process running the tree; in a `Beam.Server`
that is the server, so it reaches `handleInfo` between callbacks, checked
against the declared type as any message is. It is §EI17.4's sketch with one
change that reading the runtime forced.

The sketch had `monitor`'s watcher process *send* the message rather than emit
it. That loses Erlang's order: the watcher's message and the watched process's
own last messages come from two senders, and Erlang orders signals only per
pair, so a worker that sends its result and then ends could be seen to end
first. D429's watch is instead **the host's own `erlang:monitor`**, so the
`'DOWN'` comes from the watched process's side of one pair and arrives after
everything it sent. `monitor/4`'s watcher existed because a raw `'DOWN'` in a
server's mailbox reaches `handleInfo`, which no Geng type holds; D429 answers
that the other way round:

- `geng_process:monitor_message/4` keeps the Geng function (`toMessage`
  followed by the `Outbound` walk, D428) in the host's process dictionary under
  the monitor's reference, and answers `{monitor, {Host, Ref}}`.
- `geng_server:handle_info/2` asks `geng_process:down/1` about every `'DOWN'`
  before `handleInfo` sees it. One of D429's becomes the Geng message; any
  other goes to `handleInfo` unchanged, as before.
- A host that is not a server never asks. Its scheduler owns its mailbox and
  drops the `'DOWN'` with every other foreign message (D404, D409), so outside a
  server the message is lost, and `monitor` with a `Source` is the watch to
  use there. The documentation says so.
- `demonitor` of a D429 watch is `erlang:demonitor(Ref, [flush])`, so once it
  completes the message will not arrive **even if the process had already
  ended** and its `'DOWN'` was waiting behind the callback that stopped it,
  which is a stronger promise than `monitor`'s. Only the process that made the
  watch can stop it, since `erlang:demonitor/2` from any other would do
  nothing and say nothing, and a `Task.parallel` child is a process of its own
  (D375). From one, it is a crash, `geng_demonitor_elsewhere`, naming the
  owner.

**What holds it** is `corpus/interop/server-monitor`, whose driver prints:

| row | what it shows |
|---|---|
| 500 workers, each sending the server a result and then ending | 1,000 lines; the result before the `Down` for all 500 |
| every `Reason` | `Normal`, `Shutdown`, `Killed`, `Other "{gone,1}"`, and `NoProcess` for a pid that had ended before it was watched |
| a watch stopped, then its process killed | nothing arrives |
| a process killed while a callback sleeps, then the watch stopped in that callback | nothing arrives: the `flush` took the queued `'DOWN'` out |
| a watch stopped from a `Task.parallel` child | the call and the server both exit `geng_demonitor_elsewhere` |

The first row holds the order Erlang documents, but on one node it does not
show that the relayed design would have broken it, since local delivery
happens to be prompt; the reason for D429's shape is the documented guarantee,
not the measurement. Three runs of the case, three passes.

### EI27.2 · The `terminate` probe: what a stopped server leaves

`corpus/interop/probe-server-stop` has a server whose `init` makes the three
things a Geng server can keep across callbacks on the BEAM, with no `bracket`
around any, since a `bracket` ends with the callback that opened it: a
`Source`, a `Time.every` ticking into it every 5 ms, and a process an `erlang`
row started (standing in for a port's owner or a connection). `core` on the
BEAM has nothing else a state can hold: its `erlang` rows are the console,
time, `sleep`, randomness and the two boundary classes. It is stopped each way
a server stops:

| stopped by | the server exits | of the 4 processes its start made, alive after | the ticker still delivering |
|---|---|---|---|
| its supervisor's shutdown | `shutdown` | the helper, the source, the ticker | yes |
| a callback's `Stop` | `normal` | the helper, the source, the ticker | yes |
| a crash on a bad request | `geng_boundary` | the helper, the source, the ticker | yes |

**Every stop leaks all three, and two of them are the runtime's.** The ticker
(`geng_core_time:every`) is a bare `spawn`, linked to nothing and watching
nothing, so it runs until `Time.cancel`; a `Source` watches its creator but
stays alive when the creator ends with it open, for the reason `source_loop`
gives — a fiber the creator handed it to may still read it. Together they
make a queue nobody can read that grows for ever: measured 5 KB one second
after the stop, 33 KB at five, 86 KB at ten, about 40 bytes an event, which is
**about 29 MB an hour for each stopped server at a 5 ms tick**. A supervisor
restarting that server leaks a set per restart.

What a `terminate` callback would be is small: an optional exposed `terminate
: state -> Task Never {}`, which `geng_server:terminate/2` runs when the module
has one. `gen_server` calls it on a callback's `stop`, on a crash in a callback,
and on the parent's exit when the server traps exits, which it does (D376); it
is not called on `kill`. So it would cover all three rows, **but only for an
author who remembers to cancel and close**, and the leak is there without any
mistake in sight: nothing in `Time.every`'s documentation says the ticker
outlives the process that asked for it.

The other answer is that the runtime's processes end with what owns them, as
`monitor`'s watcher already does ("it watches the host too, and ends with it",
`geng_process.erl`). For the ticker that is a monitor on the host; for a
`Source` it is harder, because the host is the wrong owner — a `Task.parallel`
child can make a source and hand it to its parent, and then end — so the owner
is the tree's root process, which a child would have to be told. The helper
is a third case and neither answer's: an `erlang` row that starts a process on
a server's behalf links it, as any Erlang author would, and §EI27.4 shows that
link doing the right thing on each abnormal stop.

### EI27.3 · The deferred-reply probe: a slow call

`corpus/interop/probe-slow-call` has a server whose `Fetch` waits 100 ms on a
slow backend. Five callers send one each at once, and a sixth sends `Ping` 10
ms later. Measured in 100 ms bands from the moment the fetches were sent:

| what | answered in band, quiet | under ten gates at once |
|---|---|---|
| the five `Fetch` | 1, 2, 3, 4, 5 — one at a time | 1, 4, 6, 7, 10 |
| the `Ping` | 5, after every fetch | 10, after every fetch |
| the same five as one `FetchMany`, `Task.parallel` inside one callback | 1 | 1 |

The bands were the case's first expected output, and the gate run under load
broke them, so the case holds only what load cannot move: no two fetches
answered within 50 ms of each other (a server answering at once answers them
together; the backend's 100 ms is a floor and load only stretches it), the
ping after every fetch, and `FetchMany` in less than the 500 ms that five one
at a time must take.

A callback runs to its answer in the server's own process, so **a slow call
holds every caller behind it**, a cheap one included, and N callers wait N
times the latency. Concurrency inside one callback is there; concurrency
*across* calls is not, and a deferred reply alone would not give it: Erlang's
idiom is `{noreply, S}`, a spawned worker, and `gen_server:reply/2` from the
worker, and the spawned worker is D55's unscoped spawn, which a Geng callback
cannot do (D368). What a Geng server could do with a deferred reply is keep the
caller's `From` in its state, hand the work to a process the supervisor
started (a `Beam.Worker` pool, or Erlang), and reply from the `handleInfo` that
receives the result — with D429 to learn if the worker died. So the API would
be a callback form that is handed an opaque `Replier reply` and a
`Server.reply : Outbound reply => Replier reply -> reply -> Task x {}`, and the
work lives elsewhere. The grid port met this and did not need it (its
FINDINGS.md 1.8: "No caller can tell").

### EI27.4 · The link probe

`corpus/interop/probe-link` gives a server a prototype row that is
`erlang:link/1` in whatever process runs it, links it to an Erlang helper that
does not trap exits, and ends one side:

| what ends | linked to the server | the server | the helper |
|---|---|---|---|
| the helper crashes | yes | exits `boom` | exits `boom` |
| the helper ends normally | yes | lives on | exits `normal` |
| the server stops with `Stop` | yes | exits `normal` | **lives on** |
| the server crashes on a bad request | yes | exits `geng_boundary` | exits `geng_boundary` |
| the server is shut down | yes | exits `shutdown` | exits `shutdown` |
| linked from a `Task.parallel` child, then the helper crashes | **no** | lives on | exits `boom` |

The first five are Erlang's rules with `geng_server`'s own exit rule
(§EI16.1), and the third is Erlang's gotcha: a normal exit does not take a
linked process that does not trap. The last row is what a `Beam.Process.link`
would add that Erlang does not have: **the link belongs to whichever process
runs the task, and a Geng author cannot see which that is.** In a
`Task.parallel` child it is the child's, gone when the child ends, so the
server never hears of the crash it linked to catch. Outside a server a link's
abnormal exit ends the whole tree (D376), which is §EI17.4's reason there was
no link.

What a link gives that D429 does not is the other direction: the helper
ending when the server does. That is the helper's business, and the row that
starts it is where it is done, in Erlang, where the process is visible.

### EI27.5 · What is for Gilbert

Four questions, each with the probe that answers it:

1. **Should the runtime's own processes end with what owns them** (§EI27.2)?
   The ticker by a monitor on its host; a `Source` when the tree it belongs to
   ends, which needs the tree's root handed to a child. *Leaning yes*: the
   leak needs no author mistake, grows without bound, and `monitor`'s watcher
   is already built this way.
2. **`terminate`** (§EI27.2)? Small to build and covers every stop but `kill`,
   but only for the resources an author remembers. *Leaning: not until (1) is
   decided*, since (1) removes the leak it would mostly be used for, and what
   is left is an `erlang` row's own process, which the row links.
3. **A deferred reply** (§EI27.3)? It is half of the Erlang idiom, and the
   other half is a place to run the work that Geng does not have by design.
   *Leaning: hold*, with the probe as the measurement of what it costs a
   server to have a slow call (N callers × the latency).
4. **`Beam.Process.link`** (§EI27.4)? *Leaning no*: D429 gives a server the
   notification, a row that starts a process links it itself, and a link from
   Geng binds to a process the author cannot see. `ffi.md` F2 or `Beam`'s
   documentation would say that a row starting a process for a server links it.

**The gates.** Nine of ten at the first run, in 2,757 s: `run` unchanged at
1,440 pass, 35 diverge and 173 skip, no golden moved, and `beam` failing on
`probe-slow-call`'s bands under the load of the other nine (§EI27.3). With
the case holding only what load cannot move, `beam` passes alone, **24
interop cases**, the link at 138 of 138. `fmt-fuzz` left out, since no syntax
moved; `geng fmt --check` holds `Beam/Process.geng`.

---

## EI28 · Gilbert's answers to §EI27.5: D430 built, D431 holds the rest — 2026-09-23

Question 1 taken, and built the same day; questions 2, 3 and 4 held, with the
documentation made good where each author reads it.

### EI28.1 · D430: a source lasts as long as the tree that made it

**D430 · A `Source` belongs to its tree's root — the Erlang process running
the outermost tree — and ends when that process does, open or not; `emit` into
an ended source answers `closed`, and `Time.every`'s ticker stops there.** The
root is a server, `main`'s process, a worker's, or the Erlang process that
called a library root. A `Task.parallel` child is handed its parent's root at
spawn (`geng_root` in its dictionary), because a child may make a source and
answer it to its parent; the creator, which is what a source watched before,
would end it with the child.

It is safe because every Geng reader of a source is in its root's tree, and
every process of the tree ends with the root (D376): nothing is left that
could read it. The one reader outside is a source handed on in a message,
which Inbound believes (§EI23) and nothing promises (D370); it is answered as
a closed, drained source is, `[]`, rather than left waiting on a process that
is gone. Built in `geng_rt.erl`:

- `root/0`, and `remote/1` putting the parent's root in the child;
- `source_new/0` monitoring the root, and the source loop ending on its
  `'DOWN'`, answering a parked reader `[]`, where before it stayed alive while
  open;
- `emit/2` answering `closed` for a source that has ended, and `ok` otherwise,
  so F4's handle tells an implementation when to stop. A source is on its
  root's node, so an emitter on another node is answered `ok`;
- `source_next/1` answering `[]` at once for an ended source;
- **a parked read's cancel watching the source.** The handshake that D377
  gave the cancel waits for the source to say whether it answered, and a
  `Task.parallel` child reading its root's source is cancelled because its
  root died, by which time the source has ended and says nothing. Found by
  reading the handshake before the rule existed, and held by a row.

`core`'s `geng_core_time:tick/3` ends when `emit` answers `closed`. `Source`'s
and `Time.every`'s documentation say how long each lasts, and `ffi.md` F4's
rules for a source gain the rule and `emit`'s answer.

**What holds it.** `geng_rt_rules` gains five rows (46 held): an open source
outlives the task that made it and ends with its root; a source a parallel
child made ends with the root and not the child; an ended source answers
`closed` to `emit` and `[]` to `next`; a reader outside the tree parked when
the root ends is answered `[]`; and a parallel child parked on its root's
source ends when the root is killed. `geng_core_ext_rules` gains one (14 held):
the ticker ends when `emit` answers `closed`. `corpus/interop/probe-server-stop`
is rewritten to what D430 made of it: after each of the three stops, of the
four processes the server's start made, **only the row's helper is alive**,
where the source and the ticker were too.

### EI28.2 · D431: `terminate`, a deferred reply and a link are held

**D431 · `geng_server` has no `terminate` and no deferred reply, and
`Beam.Process` has no `link`, until a program asks; each is documented where
its author looks for it.** *`terminate`'s part is superseded by D464
(`m2-beam-toptier.md` §TT39): a server has a release.* §EI27's probes are the measurement each waits on:

| held | why, from the probe | written down in |
|---|---|---|
| `terminate` | since D430 what a stopped server leaves is only a process an `erlang` row started, and the row links it | `Beam.Server`: what goes and what stays when a server stops; `ffi.md` F4, "A process a row starts" |
| a deferred reply | replying later helps only when the work runs elsewhere, and a callback cannot start a process (D368); a slow call holds every caller behind it | `Beam.Server`: one callback at a time, and where slow work goes |
| `link` | a link from Geng binds to the process running the task, which a `Task.parallel` child's is; D429 gives a server the notification, and the row links what it starts | `Beam.Process`: there is no link, and what to use instead; `ffi.md` F4 |

`probe-slow-call` and `probe-link` stay as they are: each is what its item
would change, and a case is rewritten when a decision does.

**The gates.** Ten of ten at the first run, in 2,640 s: `run` unchanged at
1,440 pass, 35 diverge and 173 skip, no golden moved, and `beam` with the
rules at 46 and 14 rows, 24 interop cases and the link at 138 of 138.
`fmt-fuzz` left out, since no syntax moved; `geng fmt --check` holds
`Beam/Server.geng` and `Beam/Process.geng`.

## EI29 · `sendAfter` to a pid on another node (D573) — 2026-10-04

Found while placing D572's door (`m3-memory.md` §MM22): `erlang:send_after/3`
takes only a pid of this node, or a name, and answers `badarg` for another
node's (OTP 27.3.4.17). `Beam.Process.sendAfter` called it with whatever pid
it was given, so a delayed send to a process on another node ended the tree
with `badarg`, where `send` to the same pid works and the type, `Task x Timer`,
promises nothing can go wrong. Run through Geng in `interop/process-remote`,
`tellLater` and `tellLaterCancelled` each answered `{error,badarg}` and nothing
arrived. Gilbert's rule, given with the fix: a crash is the worst outcome, and
a leak the next worst.

**D573 · A timer to another node's pid is a process of this node's that waits
and then sends.** `geng_process:send_after/5` keeps Erlang's timer for a pid
of this node, `{timer, Ref}`, and for any other spawns one, `{timer, Pid}`,
that monitors the target and either takes its `'DOWN'` and ends without
sending, which a target that ends, or a node that goes away (`noconnection`),
gives, or waits the delay, calls `geng_rt:leaving/2` (D572) and sends. So it
ends when its target does, as Erlang's timer does, and a source in its message
is counted here while it waits and marked only once it goes. `cancel_timer/3`
kills it and waits for its `'DOWN'`, so nothing is sent once the cancel
answers, which is what `{async, false}` gives Erlang's; the wait is for a kill
of a process on this node, not for anything the other node does.

**How it is held.** `interop/process-remote`: `tellLater` answers `{ok,#{}}`
and the peer receives the message; `tellLaterCancelled` (100 ms, cancelled at
once) answers `{ok,#{}}` and nothing arrives in 400 ms, and with the cancel
made to do nothing, the message arrives and the case fails. Run by hand
against a peer, the timer process is gone 100 ms after its target ends, and
100 ms after the peer is stopped. `Beam.Process.sendAfter`'s documentation
says what a timer to another node is.

**Gates.** The ten gates other than `fmt-fuzz` pass (4,628 s; `run` 2,651
case-runs, 2,251 pass, 41 diverge, 359 skip, as before).
