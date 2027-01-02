# M2 · A top-tier BEAM target: the D440 items

Status: **written 2026-09-23 as the design of D440's items, one section each,
before each is built.** D440 keeps M2 open until Geng is a top-tier choice for
BEAM programs (`beam-production.md`, `open-items.md` "M2 — a top-tier BEAM
target"); the supervision tree, `geng release` and the appup are
`m2-otp-app.md` §OA10–§OA12. What is here is each remaining item's shape, for
Gilbert, and then what was built.

---

## TT1 · Logging — a strawman

**Status: a strawman for Gilbert, nothing built.** The questions at the end are
the ones to answer before it is.

### TT1.1 · What it is for, and what it is not

A log line is a diagnostic about the program, for whoever runs it: not the
program's output, which is `Console.write`, and not a crash, which is how a
`Task Never` already says it cannot go on. On the BEAM the bar is OTP's
`logger`, since that is where supervisor and crash reports already go, where a
release's `sys.config` sets levels and handlers, and what every Erlang and
Elixir library logs through. A Geng log line that does not reach `logger` is a
second logging system in the node, which is the one thing a top-tier BEAM
language must not have. So:

- **General, not BEAM-specific** (D440): every platform logs, and the API is
  the same everywhere. The BEAM's row is OTP's `logger`; JavaScript's is a
  line on standard error.
- **A package now**, `geng/log` in `packages/log`, `runtime = "any"`, rows for
  both targets. Whether it becomes part of `core` or stays a package of the
  standard collection is M7's question (D439), and moving it costs nothing.

### TT1.2 · The API

```gren
module Log exposing
    ( Level(..), log, logWith
    , emergency, alert, critical, error, warning, notice, info, debug
    , Field, string, int, float, bool
    )

{-| OTP's eight levels, which are syslog's, most severe first. -}
type Level
    = Emergency
    | Alert
    | Critical
    | Error
    | Warning
    | Notice
    | Info
    | Debug

log : Level -> String -> Task x {}
logWith : Level -> String -> Array Field -> Task x {}

error : String -> Task x {}        -- log Error, and one for each level
debug : String -> Task x {}

{-| A structured field: a key and a typed value. -}
type Field
string : String -> String -> Field
int : String -> Int -> Field
float : String -> Float -> Field
bool : String -> Bool -> Field
```

Used:

```gren
Log.logWith Log.Warning "job rejected"
    [ Log.string "job" job.id
    , Log.int "queued" (Array.length state.queue)
    ]
```

- **A log call never fails** (`Task x {}`), as `Console.write` never does. A
  handler that crashes is `logger`'s to remove, as it does for Erlang's.
- **Fields are typed**, so they reach `logger` as the terms a JSON or
  structured handler renders as numbers and booleans rather than strings, and
  no Geng value's representation leaks into a log (D367's shapes are for
  Erlang code, not for log readers).
- **The message is a `String`**, built before the call. A `debug` line in a
  hot loop costs its string even when debug is off; §TT1.5 asks whether that
  wants a lazy form.

### TT1.3 · On the BEAM

`logWith level message fields` is

```erlang
logger:log(Level, #{message => Message, Key => Value, ...}, #{domain => [geng]})
```

a report whose keys are the fields' (as atoms? §TT1.5), from the process that
runs the task, so `logger` adds its time, `pid` and group leader as for any
Erlang call.

- **Levels, handlers, formatters and overload protection are OTP's**, set
  where every BEAM program sets them: a release's `sys.config`
  (`kernel`'s `logger_level` and `logger`), or `logger:set_primary_config/2`.
  OTP's default primary level is `notice`, so `info` and `debug` are dropped
  until a release asks for them.
- **`domain => [geng]`** lets a handler or filter select or drop Geng's lines
  as a group, as OTP's own `[otp, sasl]` lines are selected.
- **In an escript** there is no `sys.config`; the default handler writes to
  standard output. The runtime would point it at standard error at start, so
  that a log line is never part of a program's output — which also moves
  OTP's own crash reports there, where they belong.

### TT1.4 · On JavaScript

One line on standard error, in the browser the console method of the level:

```
2026-09-23T14:05:01.123Z warning job rejected job=j-17 queued=4
```

- **Time in UTC**, ISO 8601 with milliseconds; the level's name; the message;
  each field as `key=value`, a string value quoted when it holds a space or a
  `=`.
- **The level threshold is `notice` unless `GENG_LOG_LEVEL` says otherwise**,
  read once, matching OTP's default so one program logs the same lines on
  both targets.

### TT1.5 · Questions

1. **The eight levels, or fewer?** OTP has eight and so does syslog;
   `Emergency`, `Alert` and `Critical` are rare outside operating-system
   daemons. *Leaning: all eight*, since the BEAM is the bar and a handler
   configured for `critical` should see Geng's.
2. **Process metadata.** OTP's `logger:set_process_metadata/1` attaches fields
   (a request id) to every line a process logs after it. The Geng shape would
   be scoped, `Log.withFields : Array Field -> Task x a -> Task x a`, so the
   fields hold for that task and what it runs, `Task.parallel` children
   included. *Leaning: yes, in the first version*, since it is what makes a
   log of a busy server readable; its cost is the runtime carrying the fields
   with the tree.
3. **Where the line came from.** Erlang's `?LOG_*` macros add `mfa`, `file`
   and `line`. Geng can do the same only with the compiler's help, handing
   the call site's module and line to `log`, as `Debug.todo` is handed its
   place. *Leaning: yes, but after the first version*: it is a compiler change
   and the API does not move for it.
4. **A lazy message** — `Log.debugWith : (() -> String) -> Task x {}`, whose
   function runs only when the level is on. *Leaning: not in the first
   version*; add it when a program measures the cost.
5. **Field keys as atoms.** OTP report keys are usually atoms, and an atom is
   never freed, so a program that makes keys up as it goes fills the table,
   as D416 says of registered names. *Leaning: atoms, documented as fixed
   names*, since that is what every Erlang handler expects.
6. **Setting the level from Geng** (`Log.setLevel`). *Leaning: no*: the level
   is the operator's, in `sys.config` or `GENG_LOG_LEVEL`, not the program's.
7. **The escript's handler on standard error** (§TT1.3). *Leaning: yes.*

### TT1.6 · Gilbert's answers: D441

**D441 · Logging is `geng/log`'s `Log`, as §TT1.2–§TT1.4 have it, with the
leanings of §TT1.5 taken but one.** Gilbert, 2026-09-23. All eight levels;
`Log.withFields` in the first version; the call site's location after it, with
the compiler's help; no lazy message yet; field keys as atoms, documented as
fixed names; the escript's handler on standard error.

**The one he changed: `Log.setLevel : Level -> Task x {}` is in.** A command-line
program's `--verbose` or `--debug` is the program's to turn into a level, so
the program sets it. On JavaScript it moves the threshold `GENG_LOG_LEVEL`
started at; on the BEAM it is `logger:set_primary_config(level, L)`, the
node's primary level, which is what a CLI's flag means because its node is its
own. In a release the operator's `sys.config` sets the level, and `setLevel`
overrides it for the whole node; its documentation says so.

**Built in two steps**, for a reason found designing the build rather than
before: fields scoped to a task have to travel with the task through the
scheduler — across `andThen`, into `concurrent` and `parallel` children — on
both runtimes, since a Geng process's fibers share one Erlang process and OTP's
per-process metadata would put one fiber's request id on another's lines.
**Step 1** is everything else; **step 2** is a per-fiber context in both
schedulers, inherited by children, with `withFields` on it.

### TT1.7 · Step 1 built — 2026-09-23

`packages/log`, `github.com/geng-language/log` 0.1.0, `runtime = "any"`: `Log`
as §TT1.2 has it with `setLevel`, a `js` row (`src/Ext/Log.js`) and an `erlang`
row (`src/Ext/geng_log.erl`). The runtime's `run_main/3` points the default
`logger` handler at standard error when the program owns its node (an escript,
or `erl -s geng_main`), and leaves a release's handlers to its `sys.config`.

**Two things the extern rules changed from §TT1.2's sketch.** A record does not
cross to a JavaScript row (`ffi.md` F2), so the fields reach the BEAM through
`Outbound` (D428), as their D367 shape, and JavaScript as the rendered
`key=value` strings. And a row may not take a function of `{}`, which the
sketch had as the lazy renderer, so a line asks first whether its level is on —
`logger:allow/2` on the BEAM, the threshold on JavaScript — and a dropped line
renders nothing. Each kept line is two row calls.

**What holds it:**

| case | answer |
|---|---|
| `interop/log`, the primary level at start | `notice` |
| eight lines, one per level | the six at `notice` and above reach the handler |
| `logWith Warning "job rejected"` with four fields | a report `#{message, job => <<"j-17">>, queued => 4, load => 0.5, retry => false}` in the domain `[geng]` |
| its `report_cb` | `job rejected job=j-17 load=0.5 queued=4 retry=false` |
| `setLevel Debug`, then eight lines | the primary level is `debug`, and all eight reach the handler |
| `accept/log-lines` on every JavaScript target | standard error, time taken off, is the case's `stderr-js`: six levels, the fields as `key=value` with a spaced value quoted, `debug` once `setLevel Debug`, nothing below `error` once `setLevel Error` |
| the same case on `geng-beam` | standard output is only `done`: no log line is output |

`run.py` gains the case key `stderr-js`; `core-golden` records the new case
and the `log` package's module.

**Step 2**, `Log.withFields`, is the scheduler's per-fiber context, and is next.

---

## TT2 · A task's context, for `Log.withFields` — a strawman

**Status: a strawman for Gilbert, nothing built.** D441 took `Log.withFields`
into the first version of logging; building step 1 found that it cannot live
in the `log` package, because a row cannot tell which fiber called it — on
JavaScript the scheduler is the compiler's and a row sees only its arguments —
so the fields a task is running under have to be the scheduler's to carry.
That is a new capability of `core`'s `Task`, not of logging, which is why it
is here as its own question.

### TT2.1 · What it has to do

`Log.withFields [ Log.string "request" id ] (handle request)` must put the
field on every line `handle request` logs, and on every line of every task it
starts — `Task.concurrent`, `Task.race`, `Task.parallel` children, a
`Process.spawn` — and on no line of any other task running at the same time,
in the same Erlang process or the same JavaScript event loop. When the task
ends, by succeeding, failing or being cancelled, the fields end with it.

That is a **fiber-local, inherited, scoped context**: what Kotlin's coroutine
context, Java's scoped values and OpenTelemetry's baggage are. OTP's
`logger:set_process_metadata/1` is the process-wide version, and it is the
wrong grain here, since one Geng process's fibers share one Erlang process.

### TT2.2 · Two shapes

**A · String baggage** (leaning). The context is a `Dict String String`:

```gren
Task.withContext : Dict String String -> Task x a -> Task x a   -- adds to it
Task.context : Task x (Dict String String)
```

`Log.withFields` adds its fields rendered as strings, and `Log.logWith` reads
the context and puts it on the line. **Sound by construction**: every value is
a `String`, so no two libraries can disagree about a key's type. General enough
for what contexts are used for — request and trace ids, a tenant, a user —
which is why OpenTelemetry's baggage is strings too. What it gives up is typed
context values: a context field reaches `logger` as a binary even when it was
an `Int`.

**B · Typed locals.**

```gren
Task.Local a                                   -- a key, made once, at the top level
Task.local : String -> a -> Local a            -- a name and a default
Task.with : Local a -> a -> Task x b -> Task x b
Task.get : Local a -> Task x a
```

More general — any value, typed — but **unsound when two keys share a name**:
Geng values have no identity, so a key is its name, and two libraries that
both call `Task.local "request"` at different types would read each other's
value as their own type. Making it sound needs the compiler to make each key
unique, which is a language feature of its own.

### TT2.3 · What either costs

The same in both, in both schedulers:

- **A context on each fiber**: JavaScript's process record (`{id, root,
  stack, wait, cancel}` in `Generate/CoreJS/Prim.hs`) and `geng_rt`'s fiber
  records gain a `context`, which a child fiber copies from its parent when it
  is created, and a `Task.parallel` child is handed as it is handed its root
  (D430).
- **`withContext` as a stack frame** that sets the context for its task and
  restores the one before it when the task succeeds, fails or is cancelled,
  the way a `bracket`'s release frame unwinds.
- **Two new primitives** in `core`, so the primitive table, `geng_prim_rules`,
  the prim-diff and `core-golden` move, and a corpus case on every target: a
  context seen by a child, not seen by a sibling, gone after the task, and
  restored after a failure and after a cancellation.
- **What it costs a program that never uses it**: a field copied at each
  fiber's creation, measured before and after on `bench/`'s task benchmarks.

### TT2.4 · Questions

1. **A or B?** *Leaning A*: sound, enough for what contexts are for, and the
   smaller change to `core`.
2. **In `core`'s `Task`, or a module of its own** (`Task.Context`)? *Leaning a
   module of its own*, since most programs never touch it.
3. **Does a `Process.spawn`ed fiber inherit it?** *Leaning yes*: it is started
   by the task it is spawned from, and a request's work spawned off is still
   that request's.

---

## TT3 · Application configuration — built 2026-09-23

No question for Gilbert: its shape follows from D419 and from where OTP keeps
configuration. `Beam.Application` in the `beam` package:

```gren
getEnv : Inbound a => String -> Task ConfigError a              -- the calling code's application
getEnvOf : Inbound a => String -> String -> Task ConfigError a  -- a named one
type ConfigError = NotSet String | NoApplication
```

- **The value is checked at the type the program asks for**, through
  `Inbound`, on the Geng function around a row that answers a `Handle` (D422):
  a value of the wrong type is a boundary crash naming the key, so a
  misconfigured release stops where it reads the key.
- **The calling code's application** is the one whose group leader its
  process has (`application:get_application/0`): a `Beam.Supervisor` tree's
  servers and workers are their application's (D436), and an escript's `main`
  or an Erlang process that is no application's gets `NoApplication`.
- **A `String` is a binary**, so `sys.config` writes `<<"text">>`; a quoted
  `"text"` there is an Erlang list and a boundary crash, which the module's
  documentation says. A key is an atom, so a fixed name.

**What holds it** is `corpus/interop/app-config`: the application `lib`, its
environment set before it starts as a release's `sys.config` would:

| row | answer |
|---|---|
| a tree server reads `port`, `peers` and `limits` in its `init` | `8080`, `{<<"a">>,<<"b">>}` as an `Array String`, and `limits` as a record |
| `getEnvOf "lib" "port"`, `"limits"` | `{ok, 8080}`, `{ok, #{max => 3, name => <<"small">>}}` |
| a key that is not set | `{error, {notSet, <<"nope">>}}` |
| `getEnv` from a process that is no application's | `{error, noApplication}` |
| `port` set to the list `"8080"`, read as an `Int` | a boundary crash at "the application environment's lib.port" |

---

## TT4 · A state machine: `gen_statem` — a strawman

**Status: a strawman for Gilbert; decided as D450 (§TT20) and built (§TT22).**

`big-experiment` ran one `gen_statem` per job for admission
(`beam-production.md` §1). What a state machine has that a server does not:
the state is a value the machine switches on, events arrive as calls, casts,
messages and **timeouts the machine sets** (a state timeout, cancelled by
leaving the state; an event timeout, cancelled by any event; named generic
ones), and an event can be **postponed** until the state changes.

### TT4.1 · The API

A `Beam.StateMachine.Spec`, started by a `Beam.Supervisor` tree as a
`Server.Spec` is (D436), with the machine's states a Geng custom type — so
`gen_statem`'s `handle_event_function` mode, one function over every state,
since a Geng state is a value rather than an atom:

```gren
type Event call cast info
    = Call call
    | Cast cast
    | Info info
    | StateTimeout
    | EventTimeout
    | Timeout String            -- a named generic timeout

type Action reply
    = Reply reply               -- answers the Call being handled
    | Postpone                  -- hand this event again after the next state change
    | StateTimeoutAfter Int     -- ms; cancelled when the state changes
    | EventTimeoutAfter Int     -- ms; cancelled by any event
    | TimeoutAfter String Int   -- a named timeout
    | CancelTimeout String

type Next state data
    = Stay data
    | GoTo state data
    | Stop

spec :
    (Inbound call, Inbound cast, Inbound info, Outbound reply)
    =>
    { init : Task Never { state : state, data : data }
    , handle : Event call cast info -> state -> data -> Task Never { next : Next state data, actions : Array (Action reply) }
    }
    -> Spec state data

Supervisor.stateMachine : String -> StateMachine.Spec state data -> Supervisor.Child
```

- **Every callback is a `Task Never`**, as a server's is (D368), and what
  Erlang sends is checked at the machine's types (D419).
- **A call is answered by a `Reply` action**, which may come in a later
  event, after a postpone — `gen_statem`'s own deferred reply, which a server
  does not have (D431).

### TT4.2 · Questions

1. **`handle_event_function` only**, one `handle` over every state? *Leaning
   yes*: `state_functions` needs a state to be an atom naming a function.
2. **State enter calls** (`state_enter`, a callback when a state is entered):
   *leaning yes, as an optional `withEnter`*, since it is where a state's
   timeout is usually set.
3. **One reply type per machine**, as a server has? *Leaning yes.*
4. **Named timeouts by `String`** (atoms, so fixed names)? *Leaning yes.*

---

## TT5 · ETS: a typed table — a strawman

**Status: a strawman for Gilbert; decided as D451 (§TT20) and built (§TT23).**

`big-experiment`'s hot data was six ETS tables read without going through a
process (`beam-production.md` §1). What a Geng table needs: its keys and
values typed, its ownership a process's (a table ends with its owner), and
reads other processes make without a call.

### TT5.1 · The API

`Beam.Table` in the `beam` package:

```gren
type Table key value

type Access
    = Private                   -- only the owner reads and writes
    | Protected                 -- the owner writes, any process reads
    | Public                    -- any process reads and writes

new :
    (Inbound key, Outbound key, Inbound value, Outbound value)
    => { name : Maybe String, access : Access, readConcurrency : Bool }
    -> Task x (Table key value)

insert : Table k v -> k -> v -> Task x {}
lookup : Table k v -> k -> Task x (Maybe v)
delete : Table k v -> k -> Task x {}
size : Table k v -> Task x Int
foldl : (k -> v -> acc -> acc) -> acc -> Table k v -> Task x acc
named : (Inbound key, Inbound value, …) => String -> Task x (Maybe (Table key value))
```

- **A table is owned by the process that runs the task that made it** —
  a server's, a worker's — and ends with it, as OTP's does; a tree's server
  owning its application's tables makes them the application's (D436).
- **Keys and values cross as D367's shapes through `Outbound`**, and a value
  read back is checked through `Inbound`, since a `Public` table can be
  written by Erlang.
- **A set table, keys unique.** An ordered set orders by Erlang's term order,
  which is not Geng's `Ord` for every type (D425's finding), so it waits.

### TT5.2 · Questions

1. **Check every read** (`Inbound`), or believe what the table's own typed
   writers put there? *Leaning check*, measured, with a believed form only if
   the cost asks for one — a `Public` table is Erlang's to write too.
2. **Named tables** (`named`, an atom so a fixed name), for a reader that did
   not make the table? *Leaning yes.*
3. **Ordered sets, match specs, `select`**: *leaning later*, each when a
   program asks.

---

## TT6 · State migration across an upgrade — to survey first

What D438's `restart_application` cannot do is keep a server's state: the
tree's servers restart on a fresh one (§OA12). Erlang keeps it with
`{update, Module, {advanced, Extra}}` and `code_change/3`. For Geng the
survey has to answer, with probes: can a Geng server stay alive across a
whole-build upgrade at all, when its callbacks are v1's funs (a spec holds
them) and a purge makes them `badfun` (§OA9's finding)? If the spec is
replaced from the new build, how does v2 read v1's state, which is v1's
representation — through `Inbound` at a declared v1 type, or a migration the
program writes over a `Handle`? And what of `upgrades.md`'s finding that data
outlives code in mailboxes and tables too. Nothing is proposed before that.

*Surveyed 2026-09-25 in §TT25; decided as D452–D457 (§TT26).*

## TT7 · Testing on the BEAM — to survey first

The ported test suites run on node only (`harness/suites.py`), so nothing
tests a `beam` program in its own runtime. The survey: what `gren-lang/test`
and the node runner need of a platform, what a BEAM runner is (an escript, a
`geng test` command, a release), and what process-aware testing looks like in
Geng — a server started under test, a message awaited with a deadline — against
ExUnit's and Common Test's.

*Surveyed 2026-09-25 in §TT30 (`bench/beam-test`); five questions for Gilbert
in §TT30.6.*

---

## TT8 · What the console shows — built 2026-09-23

No question for Gilbert. Two things a person at an Erlang shell, observer or a
release's `remote` meets:

- **Process labels** (`proc_lib:set_label/1`, OTP 27): a tree's server is
  `{geng_server, Id}`, its worker `{geng_worker, Id}`, a nested or dynamic
  supervisor `{geng_supervisor, Id}`, a module-based server
  `{geng_server, Module}`, and each application's build watch
  `{geng_nodes, App}` (§TT9). Observer and `sys:get_status/1` show them.
- **The runtime's `geng` module**, since there is no Geng REPL (D410):
  `geng:name('app@Grid@Store')` is `<<"Grid.Store">>`,
  `geng:name('github_dcom@geng_hlanguage@beam@Beam@Server')` is
  `<<"github.com/geng-language/beam Beam.Server">>`, `geng:module("Grid.Store")`
  is `'app@Grid@Store'`, and `geng:modules()` lists every loaded Geng module
  with its Geng name.

`interop/otp-tree` holds both: its tree's children's labels, and the `geng`
module's answers.

## TT9 · One build across nodes, checked — built 2026-09-23

No question for Gilbert: D371 already says every node that exchanges closures
runs one build, and this is that rule checked rather than stated.

- **A build has an identity**: the `.app` writer records `geng_build`, a digest
  over `beam_lib:md5/1` of every module the build wrote — the code, not the
  path it was built at — in the application's environment.
- **Every Geng application runs `geng_nodes`**, which on a distributed node
  watches nodes connect (`net_kernel:monitor_nodes/1`) and asks each one, over
  `rpc`, for its build of the same application. A different one is an `error`
  in the domain `[geng]`: the application, the node, both digests, and "a
  closure or a task sent between them fails with badfun". A node that does not
  run the application is nothing, and neither is a node that is not
  distributed.
- **It logs; it does not disconnect.** A moment with two builds is also what a
  rolling upgrade is, and what to do is the operator's.

`interop/build-check` holds it: the application running on a distributed
driver, a peer loading the same build (reconnected: nothing logged), then the
peer's build made another (reconnected: the error, naming the node and both
builds).

---

## TT10 · The benchmark against Erlang, Elixir and Gleam — measured 2026-09-23

`bench/languages/run.sh`: the same four workloads written as each language
would write them, run in **one VM, OTP 28, 16 schedulers**, timed by one
driver; each run once to warm up and then five times, the median reported,
every language's answer checked against Erlang's before its time counts. OTP
28 because Elixir 1.20 needs it; Geng's side is built with this repository's
OTP 27 toolchain, whose `.beam` files the newer VM loads. Elixir and Gleam
come from `~/prj/beam-experiment`'s devbox.

| workload | Erlang | Elixir | Gleam | Geng |
|---|---|---|---|---|
| `fib 27`, naive recursion | 1,182 µs | 1.11× | 1.40× | **7.16×** |
| `map_sum 200000`: 200,000 inserts, then a fold | 114,875 µs | 0.70× | 1.44× | **4.46×** |
| `word_count`: 200,000 words split and counted | 90,571 µs | 1.04× | 2.62× | **7.34×** |
| `server_calls 100000`: synchronous calls to a counter server, from the same language | 90,557 µs | 0.99× | 1.35× | **4.48×** |

**Geng is 4.5 to 7.3 times Erlang's time on every workload**, where Elixir is
Erlang's equal and Gleam within 1.4–2.6×. `beam-production.md` §4 had
"performance never measured" as the sixth thing Geng lacks; it is the first
now.

### TT10.1 · Where the time goes, for `fib`

The emitted Erlang (`app@Bench:'fib$geng'`) makes every operator a chain of
remote calls: `n < 2` is `core@Basics:'lt$s2'` → `'$i$Ord$Int$compare'` →
`geng_prim:i32_lt`, answering an ordering atom that is then matched; `+` is
`'$i$Num$Int$add'` → `addInt` → `geng_prim:i32_add` → `wrap32`; and the
recursion itself is a qualified, remote call. Erlang cannot inline across
modules, so each is paid. Measured in plain Erlang, `fib 27` three ways:

| | µs | against plain |
|---|---|---|
| plain Erlang | 1,235 | 1.00× |
| the same with D2's 32-bit wrap on each `+` and `-`, inline | 2,343 | 1.90× |
| the same through a chain of remote calls shaped like Geng's | 6,565 | 5.32× |

So **most of it is the call chains**, and the 32-bit wrap (D2: `Int` is 32
bits, and wraps) is roughly a doubling of its own. The map and string
workloads add `Dict`'s balanced tree against Erlang's hash map and `Ord`
through the same chains.

### TT10.2 · What would close it — for Gilbert

Registered as D440's performance item, not built:

1. **An inliner in the Core passes**: small non-recursive functions — an
   instance method that is one call, a specialized comparison — inlined at
   their call sites across modules, which every backend gains from, and
   JavaScript's too.
2. **Primitives emitted inline by the BEAM emitter**: `geng_prim:i32_add(A,
   B)` as the expression it is, and a comparison as Erlang's operator when both
   sides are `Int`.
3. **Local calls for a module's own functions**, not qualified ones, except
   where a hot upgrade needs the qualified call (§OA5 — which a whole-build
   upgrade by `restart_application` does not).
4. **The 32-bit wrap where it can be proved unneeded** — a range the compiler
   knows — or not at all on the BEAM, which would change D2's semantics and is
   not proposed.

### TT10.3 · What each fix is worth — the survey's first measurement

Measured by hand-editing the Erlang the backend emitted for `fib`, each row
adding one fix to the one above, `fib 27` in the benchmark's VM
(`bench/languages/perf_fib.erl`, which reruns it):

| | µs | against Erlang's 1,182 |
|---|---|---|
| as emitted | 8,517 | 7.2× |
| + the recursion a local call (fix 3) | 8,098 | 6.9× |
| + `+` and `-` as the primitive's expression (fixes 1, 2) | 6,172 | 5.2× |
| + `<` as Erlang's operator on two `Int`s | **1,970** | **1.7×** |

**The comparison is most of it**: `n < 2` goes through `'lt$s2'`, the `Ord`
instance's `compare`, which answers an ordering atom, and a match on the atom,
three remote calls and an allocation-free but branching round trip for what
Erlang does in one instruction. With every operator inline, what is left is
D2's 32-bit wrap, at about 1.7×. Local calls are worth 5%, which moves fix 3
last.

The other three workloads are not only operators: `map_sum` and
`word_count` are `Dict`'s balanced tree, whose every step compares keys through
the same `Ord` chain, against Erlang's hash map; and `server_calls` pays, per
call, `Beam.Client.call`'s waiting process (D375, a `spawn_link` so the
scheduler is not blocked) and `geng_rt:run`'s setup in the server. Each is its
own question for the survey: how much of `Dict`'s cost the inline comparison
removes, and whether a call can wait in the scheduler's own mailbox instead of
a process of its own.

---

## TT11 · Speed, step 1: a Core inliner and inline primitives — built 2026-09-23

**D442 · Small functions are inlined across modules in Core, and the BEAM
writes Int arithmetic and comparison in place.** §TT10.2's fixes 1 and 2,
taken together because either one alone leaves most of the chain.

### TT11.1 · The inliner, `Core.Pass.Inline`

A fourth Core → Core pass, the second whole-program one, run after
`Core.Pass.Specialize` and before the per-module `Case` and `TailCall`
(`GENG_CORE_PASSES` names it `inline`; it is in the default list, and since
D487 not in JavaScript's, `pre-m3-js.md` §JS12). What it
inlines is a top-level binding whose value is a lambda, whose optimized body is
at most 24 nodes, that is in no recursive group of the whole program, and whose
body is plain data and control: no lambda, `let rec`, join, witness or type
node, task primitive, or reference to an extern. The last three keep it out of
every place a backend reads a call by name (a boundary row, D222's extern with
a Geng body, a callback). Candidates are optimized first, so a chain collapses
from the bottom: `ltInt` is its primitive, `compare` at `Int` is two
comparisons and three constructors, `lt$s2` is then one comparison.

After a call is inlined, and anywhere else they apply, it folds: a case of a
known constructor or literal takes its branch; a case of a case whose leaves
are all known moves into the leaves (a branch copied into more than one leaf
must be at most 8 nodes); a case whose branches are one nullary constructor, of
a scrutinee with no effect, is that constructor; a case answering each
constructor with itself is its scrutinee; a comparison, negation or
integer arithmetic of literals is its answer; a top-level binding that is a
literal or a nullary constructor is that value; a `let` of a literal or a
nullary constructor is substituted and dropped; and a case of a variable a
`let` bound to a constructor — through `let`s to it — takes that
constructor's branch, or, where the branch binds a field it cannot copy, drops
every branch of another constructor. The first three are what turns
`case compare a b of LT -> True; _ -> False` into `a < b`; the rest are
§TT11.3's dead clauses.

What it keeps: an argument that is not a variable, literal or nullary
constructor is `let`-bound where the call was, so evaluation order is the
source's; the only thing dropped is a scrutinee with no effect (a variable, a
literal, or an `eq`/`lt` primitive of such). Every binder of an inlined copy is
renamed `$nK`. An inlined node's span keeps naming the module it was written
in, and the module it lands in gains that entry in its file table — the first
time a table has had more than its own module, which C5 was written for.

`fib`'s Core, which was three calls and a match on `Order` for `n < 2` and a
call through `$i$Num$Int$add` → `addInt` for `+`, is now
`case prim i32_lt n 2 of …` and `prim i32_add`. `Dict.setHelp`'s specialized
copies compare keys with the primitive directly.

### TT11.2 · Primitives in place, `Geng.Beam.Prim`

`add`, `sub`, `mul`, `eq` and `lt` at the four integer widths, and `str_eq`,
are written as `geng_prim.erl`'s body for them with the macros spelled out —
`i32_add(A, B)` is `(((A) + (B)) + 16#80000000) band 16#FFFFFFFF) -
16#80000000` — so there is still one meaning; each argument appears once. The
prototype's rule that nothing is inlined (§BM19.4) stands for everything else:
dividing, shifting, converting, strings.

### TT11.3 · What the inliner found elsewhere

- **The JavaScript backend chose its runtime helpers by which wrapper bindings
  were reachable** — "every primitive is a binding's whole body in `core`" —
  and an inlined wrapper is linked away, so `_Float_highWord` and
  `_ArrayPrim_trNew` went missing (`core`'s, `test`'s and `compiler-common`'s
  suites, `node`'s file-system integration tests). `Generate.CoreJS` now reads
  the primitives off every linked expression.
- **`-` before a negative literal printed `--42`**, a decrement, once
  `negate` of a literal could be inlined. `Generate.JavaScript.Builder`
  parenthesizes a signed number under a prefix minus.
- **`dialyzer` and `erlc` reported inlined dead branches**: `clamp 0
  2147483647 0` inside `Dict.keys` left `case 0 < 0 of true -> …`, whose
  `true` cannot match, and the cascade said `keys/1` has no local return;
  `Encode.unsignedInt8 250` let-bound `{u8, 250}` and then cased on it over
  every width, which `erlc` warns about and `geng run` prints; `Ryu`'s guards
  on `mantissaBits`, which is 52. The folds of §TT11.1 after the first are
  there to remove these branches rather than teach the checks to ignore them.
  What is left is what only `dialyzer`'s own inference can see: `String.fromInt
  i` inlined where `i` is an `indexedMap` index, whose `i < 0` branch is dead
  there (`interop/platform`, `platform-c-locale`), and three more copies of the
  `Dict` clause `server-collections` already recorded, now inlined in more
  places. Those are recorded in the cases' `dialyzer` lists.
  `accept/prim-coverage`'s dead clauses under `dialyzer` went from 30 to 10
  (`beam.py`'s `DEAD_CLAUSES`).
- **`accept/prim-coverage` stopped reaching `i64_mul`, `i64_sub` and three
  `u32` primitives**, because its operands were literals and the compiler now
  computes them. The case exists to run each primitive on each backend, so its
  operands go through `opaque`, a recursive identity the inliner never looks
  into; its expected output is unchanged.
- `interop/callback-roots`: `Helper.describe` is inlined into `Front`, so
  nothing reaches `Helper` and it is not emitted; the case's claim — a module
  OTP does not call is not rooted — holds more strongly, and its expected
  output says `not_emitted`.
- The link goldens shrink: `accept/annotated-literals` links 72 bindings
  where it linked 249.

### TT11.4 · Measured

`bench/languages/run.sh`, the same VM and method as §TT10:

| workload | §TT10 | D442 |
|---|---|---|
| `fib 27` | 7.16× | **1.45×** |
| `map_sum 200000` | 4.46× | 3.72× |
| `word_count` | 7.34× | 6.39× |
| `server_calls 100000` | 4.48× | 4.63× |

`server_calls` does not use what changed, and it and `word_count` moved by a
few percent either way between runs of the same build during the session (a
first run of the inliner alone read 6.19× and 4.39×); `fib` and `map_sum` are
the two that moved.

`fib` is past §TT10.3's hand-edited 1.7×, because the inliner also removed
`sub`'s chain inside the recursive calls' arguments. What is left there is D2's
wrap and the qualified self call.

`eprof` over `map_sum` says where the Dict workloads' time is now:
`setHelp$s0` 37%, `balance` 15%, and **two `fun`s built inside `balance`, 30%
between them**. They are join points: the emitter writes a join as a named
`fun` bound where the join is (§BM28), so `balance` builds two closures on
every call whether it jumps to them or not, and every `TailCall` loop is a
`fun` built on entry and called each turn. §TT12 measured what removing them
is worth, and it is nothing: `eprof` traces every call, and a traced `fun` call
costs far more than an untraced one.

---

## TT12 · Joins as functions, and local calls — measured 2026-09-23, not built

**Neither pays, so neither is built.** §TT11.4's `eprof` profile put 30% of
`map_sum` in the two closures `Dict.balance` builds for its join points, and
§TT10.3's hand edit put local calls at 5% of `fib`. Both were built and
measured before either went further:

- **Joins lifted to functions of their module**: a pass over the linked
  program before emission (`Geng.Beam.Lift`, drafted and discarded) made each
  join a binding `<definition>$j<N>` whose parameters are the locals its body
  uses and then its own, and each jump a tail call to it with them; a join
  that would take nothing, or that jumps to a join that stays a `fun`, stayed
  one. `balance` became three functions and no closures.
- **Local calls**: a call to a function of the module being written emitted
  as `f(…)` rather than `mod:f(…)`.

`bench/languages/run.sh`, three runs each of the same build with and without,
in the same session (times Erlang's):

| | `fib 27` | `map_sum` |
|---|---|---|
| D442 alone | 1.49–1.52× | 3.72–3.84× |
| + joins lifted and local calls | 1.48–1.62× | 3.91–4.07× |
| + local calls only | 1.56–1.61× | 3.77–3.90× |

Lifting is a little slower on `map_sum`, not faster: a lifted join is called
with every local it uses as an argument (eight, for one of `balance`'s), where
the closure had captured them once, and the BEAM's closures are cheap when
nothing traces them. Local calls are inside the run-to-run noise, which is
about 5% on these two workloads. §TT10.3's hand edit had measured the
recursion alone in a function whose other calls were all remote; with
D442's inlining there is little left for it to save.

**What this says about the method**: `eprof`'s attribution is not a
measurement of what a change will buy, because tracing a call costs more than
most calls do. The next profile of `map_sum` and `word_count` should sample
instead — `perf` against the JIT's symbol maps (`+JPperf true`) — before a
fix is chosen. What is known without one: a `Dict` node is a record, which is
an Erlang map inside a tuple, where Erlang's own `gb_trees` and Gleam's
`dict` use a tuple or a hash map; and `word_count`'s keys are strings compared
through `str_cmp`.

---

## TT13 · Why Gleam and Elixir are faster — the plan, written 2026-09-23

Gilbert's direction, 2026-09-23: sample, analyse and read the generated code
until it is known why Geng is several times slower than Gleam and Elixir on
some workloads; Geng should at least be competitive with Gleam; and if the
cause is one of Geng's own design decisions, the decision goes to him for
review rather than being worked around. This section is the plan and the
tools, made ready for that session; nothing below is a finding yet. *Carried
out the same day: §TT14. Its first finding is that the table below was
inflated by the benchmark's own heap (§TT14.1).*

Where the gap is, after D442 (§TT11.4; Gleam and Elixir from §TT10):

| workload | Elixir | Gleam | Geng | Geng against Gleam |
|---|---|---|---|---|
| `fib 27` | 1.11× | 1.11× | 1.45× | 1.3× |
| `map_sum 200000` | 0.63× | 1.38× | 3.72× | 2.7× |
| `word_count` | 1.05× | 2.54× | 6.39× | 2.5× |
| `server_calls 100000` | 1.02× | 1.34× | 4.63× | 3.5× |

### TT13.1 · The tools

- **`bench/languages/profile.sh LANG WORKLOAD [SECONDS] [sample|perf]`** runs
  one language's one workload over and over (`profile.erl`, through the same
  `driver:call/3` the benchmark times) and writes what it found to
  `bench/languages/profiles/`.
- **`sample`**, the default, samples the working process's stack every
  millisecond from inside the VM and prints the functions most often on top
  (self) and anywhere on the stack (inclusive). It needs no permission and
  does not trace, so it does not overcharge a call, which is how `eprof`
  misled §TT11.4 (§TT12). A BIF's time is charged to its caller: Gleam's
  `maps:put` shows as its `fill`.
- **`perf`** samples from outside with the JIT's symbol map (`erl +JPperf
  true`, which OTP 28 accepts), and sees into BIFs and the emulator itself —
  allocation, garbage collection, map operations. **It needs
  `sudo sysctl kernel.perf_event_paranoid=1` first**: the machine is at 4,
  and `perf record` is refused for a user (checked 2026-09-23).
- **The generated code to read side by side**: Geng's in
  `bench/languages/geng/lib.otp/src/`; Gleam's in
  `bench/languages/gleam/build/dev/erlang/*/_gleam_artefacts/*.erl`, including
  `gleam_stdlib`'s `gleam@dict.erl`; Elixir's `Map` is `maps` itself, and its
  compiled Erlang can be read back from the `.beam`'s debug info
  (`beam_lib:chunks(F, [debug_info])`).

What the sampler already shows, as a check that it works: Gleam's `map_sum`
spends 88% in `fill`, which is `maps:put`; Geng's spends 85% inside
`Dict.setHelp$s0` and `Dict.balance`.

### TT13.2 · The steps

1. **Sample every workload in all four languages**, with `perf` as well once
   it is allowed, and keep the tables. Elixir is not Erlang with other syntax
   here: its `map_sum` runs in 0.63× Erlang's time, and why is itself a
   question for the reading in step 2.
2. **Read the hot functions' generated Erlang side by side**: what each
   allocates, what each compares and how, what each call goes through.
3. **Name each cause only once it is measured on its own**: an Erlang
   micro-benchmark that changes that one thing and nothing else, as §TT10.1
   and §TT10.3 did for `fib`.
4. **Write the findings here**, with the numbers, and for any cause that is a
   design decision, the decision, what it buys, what it costs, and the
   options, for Gilbert.

### TT13.3 · Candidates, from reading the code — to be measured, not yet causes

- **`Dict` is an ordered balanced tree compared through `Ord`**, where
  Gleam's `dict` and Elixir's `Map` are Erlang maps: a hash-array-mapped trie,
  unordered, updated by one BIF. A Geng insert is about 17 key comparisons, a
  rebalance and a new path of nodes; theirs is one hash. **Where the order
  comes from**: it is written in `Dict`'s API, inherited unchanged from stock
  Gren (and Elm) — `foldl` "from lowest key to highest", `keys` "sorted from
  lowest to highest", `first`/`last` the lowest and highest, _O(log n)_
  operations — with Gren's `comparable` keys made `Ord k`
  (`portable-core.md`). No Geng decision chose it; several have since leaned
  on it: `Eq (Dict k v)` compares the in-order traversal, so insertion order
  cannot change equality (`classes.md` §2.5); `Inspect` renders keys in order;
  D331's same-output-on-every-backend holds for any program that folds a
  `Dict`, which a hash map's iteration order — the host's, different on
  JavaScript and the BEAM and free to change between OTP releases — would not
  give; and D425 builds an incoming `Dict` under a comparator made from the key
  type. So the representation is an inherited, never-reviewed decision, and
  the candidate most likely to go to Gilbert.
- **A record is an Erlang map, and a constructor holding a record is a tuple
  around one** (`{rBNode_gren_builtin, #{color => …, key => …, …}}`), so every
  tree node built allocates a five-key map, and every match reads keys out of
  it. A Gleam custom type is a flat tuple. The record representation is a
  backend decision (§BM17.3) and the interop boundary depends on it.
- **D2's 32-bit wrap on every `Int` operation**: about 1.9× on arithmetic by
  §TT10.1's measurement, and it is most of what is left of `fib`.
- **`String` keys in `word_count`**: each comparison is `str_cmp`, and a tree
  makes about 17 of them per insert, where a map hashes the binary once;
  `String.split` against Gleam's `string.split` is the other half of that
  workload.
- **`server_calls`**: `Beam.Client.call` spawns a linked process to wait in,
  per call (D375, so the scheduler is not blocked), and the server runs each
  callback through `geng_rt:run`; Gleam's actor is a `process.call` on a
  subject, one send and one selective receive.
- Small: `modBy` in `map_sum`'s loop still calls `Basics.signsDisagree`
  rather than inlining it.

---

## TT14 · Why Gleam and Elixir are faster — measured 2026-09-23

§TT13's plan, carried out: every workload sampled in all four languages with
`perf` (the kernel now allows it) and the in-VM sampler, the hot generated
code read side by side, and each candidate cause taken apart in an Erlang
micro-benchmark that changes one thing (`bench/languages/micro/`, run with
`micro/run.sh NAME`). Three of the causes are design decisions, and they are
in §TT14.6 for Gilbert; nothing here is built except the benchmark's own
fix (§TT14.1).

### TT14.1 · The benchmark was measuring its own heap

**`driver.erl` timed every run in the one process that had built
`word_count`'s text, and that decided how much of each Dict workload was
garbage collection.** `micro/slowstate.erl` repeats it: `map_sum` timed in
the `-run` process before and after the text is built there (the same
figures from a process spawned by it):

| | before the text | after | |
|---|---|---|---|
| Geng, emitted | 98,429 µs | 441,765 µs | 4.5× |
| the same tree, node a flat tuple | 53,684 | 205,140 | 3.8× |
| Erlang, `maps` | 81,192 | 112,071 | 1.4× |

`perf` puts the difference in the collector (`full_sweep_heaps` 10.5%,
`sweep_new_heap` 10.2% of all samples, against 2.5% and 3.9% in a clean
process), and `micro/gctrace.erl` counts it: the tree's run makes **10 major
collections before the text and 75 after**, Erlang's map 2 and 15. Building
the text leaves the process with a young heap of 1.7 million words and no old
heap, and from there each minor collection's survivors do not fit and become
a major one, which copies the whole live tree. A persistent tree suffers
most because an insert rebuilds a whole path (about 17 nodes) where a hash
trie rebuilds about 4, so more of what survives a minor collection is
garbage by the next.

So `driver.erl` now runs each timed call in a process started for it. Three
runs of `run.sh` after the change, times Erlang's:

| workload | Elixir | Gleam | Geng | Geng against Gleam | §TT13's table |
|---|---|---|---|---|---|
| `fib 27` | 1.11–1.12× | 1.11× | 1.48–1.53× | 1.35× | 1.3× |
| `map_sum 200000` | 0.97–1.08× | 0.78–0.85× | **1.19–1.31×** | 1.55× | 2.7× |
| `word_count` | 1.07–1.09× | 4.76–4.92× | **7.99–8.25×** | 1.7× | 2.5× |
| `server_calls 100000` | 1.00–1.06× | 1.26–1.32× | 4.66–4.71× | 3.6× | 3.5× |

Elixir's 0.63× on `map_sum`, which §TT13 asked about, was this artefact too:
in a clean process Elixir's `Map.put` loop is Erlang's. Erlang's own
`word_count` fell from 90 ms to 39 ms. Every ratio in §TT10 and §TT11.4 was
measured the old way; those sections are left as they were written.

This is not only the benchmark's problem: a long-lived Geng process that
holds a large `Dict` pays the same collections, and more than an Erlang map
would. The representation changes in §TT14.6 reduce it, since a smaller node
leaves less to copy.

### TT14.2 · `map_sum`: the node, not the tree

`micro/dict_micro.erl`, each run in a fresh process, 200,000 inserts and a
fold, median of 9:

| | µs | |
|---|---|---|
| Geng, emitted | 115,330 | |
| the same algorithm by hand, node still a tuple around a map | 110,894 | one match per node, no join closures, no wrap: 4% |
| the same, node one flat tuple `{node, C, K, V, L, R}` | **50,887** | **2.2×** |
| `gb_trees` | 197,122 | |
| `maps` | 86,733 | |

**The red-black tree with a flat node is faster than an Erlang map on `Int`
keys.** What makes Geng's slow is the node: `{rBNode_gren_builtin, #{color
=> …, key => …, left => …, right => …, value => …}}`, a tuple around a
five-key map, because a record is a map (§BM17.3) and Gren's constructors
take at most one argument, so core's `Dict` puts its five fields in a
record. `micro/alloc.erl` counts it:

| | words allocated per insert | live words per key |
|---|---|---|
| Geng / map node | 217 | 17 |
| flat tuple node | 138 | 7 |
| `maps` | 69 | 3.8 |

(`erts_debug:flat_size` counts the map's key tuple once per node, though it
is a shared literal; on the heap a map node is about 11 words.) What §TT11.4
and §TT12 looked at — the join closures in `balance`, the double match, the
32-bit wrap, `signsDisagree` — is the 4% between the first two rows.

### TT14.3 · `word_count`: the split, then the tree

Geng's `word_count` is 317 ms: **143 ms in `String.split`** and 164 ms
counting. Gleam's is 190 ms, and 151 ms of that is Gleam's own
`string.split`. The two languages lose to Erlang in the same place, and
Gleam only wins the other half.

**The split** (`micro/split_micro.erl`):

| | µs |
|---|---|
| core's `String.split`, emitted | 142,576 |
| its loop, `binary:match` + `binary:part`, into `Array.Builder` | 139,131 |
| the same loop into a list | 49,605 |
| the same, pattern compiled once | 34,759 |
| `Array.Builder`: 200,000 `tr_push` and `toArray`, alone | 24,265 |
| `binary:split(Text, <<" ">>, [global])` | **6,504** |

`binary:split` is 22 times faster, and it answers what `String.split` does,
empty pieces kept (`"a  b "` gives four, `""` gives one empty piece, `"ab"`
split on `"ab"` gives two), as JavaScript's `split` does. The builder is 24 ms alone and about
90 ms inside the loop; the rest is collection again, a 200,000-leaf `array`
rebuilt while sub-binaries accumulate. This is not a design decision:
`String.split` on the BEAM can be a primitive over `binary:split` and
`list_to_tuple`.

**The counting**, 200,000 words already split, 5,000 distinct
(`dict_micro.erl`):

| | µs |
|---|---|
| Geng, `Dict.update` emitted | 163,848 |
| by hand, map node | 149,695 |
| flat tuple node | 111,828 |
| flat tuple node, `update` in one descent | **71,692** |
| the same, `=:=` asked before `<` | 70,864 |
| `gb_trees` | 118,652 |
| `maps:update_with` | **33,997** |

Core's `Dict.update` is a `get` and then a `set` or `remove`: two descents,
each comparing `String` keys the whole way. Written as one descent, which is
a change to core and would help the JavaScript backend as well, it is 1.6×
faster. After the node and the descent, what is left is the tree against a
hash trie: **2.1× on `String` keys**, where §TT14.2 found the tree ahead on
`Int` keys. Comparison order makes no difference.

### TT14.4 · `server_calls`: a process per call

`micro/server_micro.erl`, 100,000 calls, each run in a fresh process:

| | µs per call |
|---|---|
| Erlang `gen_server:call` to an Erlang `gen_server` | 0.83 |
| the same to Bench's Geng server | 1.55 |
| a waiter process per call, as `geng_client` spawns, to Erlang | 2.07 |
| `gen_server:send_request` and `receive_response`, to Erlang | **0.83** |
| one `geng_rt:run` of `Task.succeed`, alone | 0.21 |
| Bench's Geng client to an Erlang server | 2.96 |
| Bench's Geng client to its Geng server (the benchmark) | 3.66–3.77 |

Of Geng's 3.7 µs:

- **about 1.2 µs is the waiter process** `Beam.Client.call` spawns per call,
  since `gen_server:call` blocks and D375 says an extern may not block the
  scheduler (`m2-interop.md`, "The call waits in a process of its own");
- **about 0.9 µs is the client's scheduler**: building the `Task.andThen`
  chain, the extern's `Succeed` sending `{geng_answer, …}` back, `deliver`
  and `enqueue` through the process dictionary, the reply's `Inbound` check;
- **about 0.7 µs is the server side**, of which one `geng_rt:run` per
  callback is 0.21 and the rest is the callback's lookup
  (`function_exported`), `Server.call`'s closures and `Task.map`, and the
  reply's `out` lookup.

OTP already has the asynchronous half of a call: `gen_server:send_request`
sends from the caller and monitors the server, and the reply arrives as a
message. It costs what a plain call costs. A scheduler that waited for that
message itself, as it waits for `{geng_answer, …}` now, would need no waiter
and would still never block.

### TT14.5 · `fib`: the wrap

`fib` has one cost left, D2's 32-bit wrap on each `+` and `-`
(`((X + 16#80000000) band 16#FFFFFFFF) - 16#80000000`), which §TT10.3 put at
most of the difference; `perf` has 92% of `fib`'s samples in `fib$geng`
itself and nothing else of note. It is D2's and not new.

### TT14.6 · What goes to Gilbert

Three of the causes are decisions. Each is what the measurement says, what
changing it buys and costs, and a recommendation; none is built.

**Q1 · A constructor whose argument is a record is a tuple around a map
(§BM17.3).** It is 2.2× on `map_sum` (§TT14.2) and 1.35× on `word_count`'s
counting, and it makes a long-lived `Dict` cost more to collect (§TT14.1). It
is not only `Dict`: because Gren's constructors take one argument, every
custom type with several fields is written this way — in core, `Dict`'s
node (and so `Set`'s) and `Json.Value`'s scanner results and work lists.

- **(a) Emit such a constructor as one flat tuple**, `{Tag, F1, …, Fn}`
  with the fields in their declared order, which is how Erlang writes a
  record. A pattern `Ctor { a, b }` matches the tuple; the record is built
  as a map only where the program takes it as a whole value (`Ctor r -> r`)
  or builds a constructor from a record it did not write out. It is a
  backend change with a Core-level question, whether the record is always
  known where the constructor is built and taken apart; D367's shapes and
  every `Inbound`/`Outbound` walk that meets such a constructor change with
  it, and an Erlang author would see a tagged tuple as they would for an
  Erlang record.
- (b) Make every record a tuple. Extensible records need a field's place
  known where only some of the fields are, which is a much larger change for
  the same win.
- (c) Keep it and take 2.2×.

Recommended: **(a)**.

**Q2 · `Dict` is an ordered tree** (inherited from Gren and Elm, never
reviewed; §TT13.3 has what leans on it). With (a) and a one-descent `update`,
the tree beats an Erlang map on `Int` keys (51 against 87 ms) and is 2.1×
slower on 5,000 `String` keys (72 against 34 ms). Keeping the order keeps
D331's same output on every backend for a program that folds a `Dict`, `Eq`
and `Inspect` as they are, and D425's conversion; a hash map would give up
all of that for the `String` case.

- (a) Keep the ordered tree, with Q1(a) and a one-descent `update`.
  Estimated from the parts, not measured whole: `map_sum` about 0.6×
  Erlang's time and `word_count`'s counting 72 ms, both ahead of Gleam.
- (b) Make `Dict` a hash map on the BEAM and on JavaScript, and change its
  documented order.
- (c) Add a second, unordered map type beside `Dict` for code that wants
  hashing, with its own iteration order left unspecified.

Recommended: **(a)**, with (c) revisited if a real program needs it.

**Q3 · A waiter process per `Beam.Client.call`.** It is 1.2 of 3.7 µs per
call (§TT14.4). The alternative keeps D375's rule, that an extern never
blocks the scheduler: `callExtern` becomes a request sent with
`gen_server:send_request`, and the scheduler's receive, which already
matches `{geng_answer, …}`, also takes the reply it is waiting on and hands
it to the task. A timeout becomes a timer message the scheduler owns, and a
dead server the monitor's `'DOWN'`, which `send_request` already sets up.
What it costs: the scheduler's mailbox holds replies addressed to it, so
`geng_rt` learns a second kind of wait (an extern that waits for a message
by reference rather than for a process to send it an answer), and a
cancelled task must drop its reply with `gen_server:check_response` rather
than kill a waiter.

- (a) Build that wait into `geng_rt`, for `Beam.Client.call` and for any
  later row that makes an OTP request (`gen_statem` calls, §TT4).
- (b) Keep the waiter.

Recommended: **(a)**. After it, `server_calls` would be about 2.5 µs a call
against Gleam's 1.1; the scheduler's 0.9 and the server's 0.7 are the next
things to measure, and neither is a decision.

### TT14.7 · Not decisions, to build after Gilbert's answers

- `String.split` as a BEAM primitive over `binary:split` (§TT14.3): 143 →
  about 10 ms.
- `Dict.update` in one descent, in core (§TT14.3), which helps the
  JavaScript backend too.
- Two small things the emitted code does that the micro-benchmarks did not
  price: a witness table built and read in the same expression
  (`maps:get(outbound, #{outbound => fun(V) -> V end})` in
  `Beam.Client.callWithin`), and a function reached through its curried form
  where its arity is known (`(core@Task:map())(F)`, `(core@Array:foldl())(…)`,
  `core@Dict:count()`).
- `Array.Builder`'s `array` under collection (§TT14.3), if a workload
  other than `split` shows it.

---

## TT15 · Gilbert's answers, 2026-09-24, and what they became

Gilbert took §TT14.6's three recommendations as they stood ("yes to all"):

- **D443** (Q1): **a constructor whose one argument is a closed record is one
  flat tuple on the BEAM**, `{Tag, F1, …, Fn}`, the fields in the order Core
  keeps them, which is alphabetical. The record is built as a map only where
  a program takes it as a whole value.
- **D444** (Q2): **`Dict` stays an ordered tree.** Its order, inherited from
  Gren and Elm, is now a decision: `foldl` from lowest key to highest, `keys`
  sorted, `first` and `last` the ends, the same on every backend (D331). A
  hash map is not added beside it until a program asks for one.
- **D445** (Q3): **a `gen_server` call from Geng is waited on by the scheduler
  that runs the task**, with no process started for it. D375's rule is
  unchanged: nothing an extern does blocks the scheduler.

And §TT14.7's two, which were not decisions:

- **D446**: `String.split` has an `erlang` row, `geng_core_string:split/2`,
  over `binary:split` — a D222 extern with a Geng body, which every other
  backend still compiles.
- `Dict.update` walks the tree once (§TT15.2).

### TT15.1 · `String.split` on the BEAM (D446)

`core`'s `String.split` keeps its Geng body and gains an `erlang` row,
`src/Ext/geng_core_string.erl`: `binary:split(String, Separator, [global])`
turned into a tuple, and a character each for an empty separator, as the
body's `foldl` over `fromChar` is (D209). A separator is a `String`, so it
starts on a lead byte and cannot match inside a character, which is D160's
rule on UTF-8 as `geng_prim`'s `str_find` already argues it. It is the first
`erlang` row on a declaration with a body; the JavaScript link still compiles
the body, so the link goldens of the cases that reach `split` grew by one
binding, and the Geng linker, asked for `--language=js` as `beam.py` asks it,
agrees.

### TT15.2 · `Dict.update` in one descent

`update` was `get` and then `set` or `remove`. It is now `updateHelp`, which
runs `alter` at the key's node or where the key would go and rebuilds the path
on the way back up, answering `Unchanged`, `Changed` or `Removed`; only
`Removed` goes on to `remove`, a second descent, since a red-black removal
reshapes the tree on the way down. `updateWithDefault` is `update` with an
`alter` that always answers `Just`. It is `core`'s change, so JavaScript has it
too. `core`'s suite has a test that runs it over 301 keys, inserting,
replacing and removing, against `get` with `set` and `remove`; its count is
806.

### TT15.3 · A call waited on by the scheduler (D445)

`geng_rt:request/4` sends a request as `gen_server:send_request` does — a
monitor that is also the reply's alias, and `{'$gen_call', {self(), [alias |
Ref]}, Request}` — and keeps `{Deadline, OnAnswer}` under the reference in
`geng_reqs`, a new scheduler key. The scheduler's receive takes
`{[alias | Ref], Reply}` and the monitor's `'DOWN'` only for a reference in
that map, with `is_map_key`, as OTP's `receive_response` does, so a tree
inside a `gen_server` callback never takes a message that is the server's
(D404). The time limit is the receive's `after`, the soonest deadline, not a
timer, so nothing is left behind in a mailbox the scheduler does not own when
a reply wins. Cancelling drops the entry, demonitors (which deactivates the
alias) and flushes a reply already delivered; `forget/0` does the same for a
tree that crashed with a call outstanding.

`geng_client:call/5` is now that and the mapping to `CallError` it had:
`noproc` is `NoServer`, `noconnection` (what `gen_server:call` reports as
`nodedown`) is `NoServer`, any other reason `Crashed`, and a deadline passed
`TimedOut`. `Succeed` and `Fail` now run in the scheduler's own process, so a
boundary crash in `Fail` ends the tree without the link the waiter needed.

The request is written out rather than made with `send_request` because
dialyzer holds `gen_server:request_id()` opaque and this module uses it as the
monitor reference it is; the two shapes are `gen`'s, the same in OTP 27 and
28, and `interop/otp-call` is what would see them change.

### TT15.4 · Measured after D445, D446 and the one-descent update

`bench/languages/run.sh`, two runs, times Erlang's, each run in a fresh
process (§TT14.1):

| workload | §TT14.1 | now | Gleam |
|---|---|---|---|
| `fib 27` | 1.48–1.53× | 1.49–1.54× | 1.11× |
| `map_sum 200000` | 1.19–1.31× | 1.24–1.30× | 0.82–0.84× |
| `word_count` | 7.99–8.25× | **3.67–3.92×** | 4.83–4.84× |
| `server_calls 100000` | 4.66–4.71× | **2.99–3.31×** | 1.29–1.32× |

`word_count` is ahead of Gleam now: the split is `binary:split`, and what is
left is the counting, which D443 is next for. `server_calls` is 2.6 to 2.9 µs
a call, down from 3.7, which is the waiter process's 1.2 µs that §TT14.4
measured; the scheduler's 0.9 and the server's 0.7 are what is left against
Gleam's 1.1. `map_sum` does not use what changed.

A gate row moved with this checkpoint that none of it touched:
`geng_core_ext_rules`' "Time.every's ticker ends when emit answers closed"
slept a fixed 100 ms for three 5 ms ticks and saw two under the ten gates'
load. It now waits for the ticker process to end, up to five seconds, which
is what the row holds and what load cannot move.

### TT15.5 · Flat constructors (D443)

`packages/beam-backend/src/Geng/Beam/Flat.geng` finds every constructor whose
one field is a closed record with at least one field, in a type the runtime
does not replace, and rewrites its declaration in the linked program from one
record field to that record's fields. Everything that reads constructors off
the declarations — the `-type`s, `Inbound`'s checks and outbound walks, D425's
comparators — then sees an ordinary constructor of several fields, and changed
not at all. `Geng.Beam.Emit` is where a record value meets the tuple:

- **A constructor expression** whose argument is a record written out in place
  is its fields, put in the tuple's order; any other argument is matched apart
  once, `begin #{f1 := V1, …} = Record, {Tag, V1, …} end`.
- **A constructor pattern** puts a record pattern's fields in their places and
  `_` for a field it does not name. A pattern that binds the record as a whole
  — a variable, or an alias around a record pattern — gives every field a
  variable and builds the map back from them after the match, since an Erlang
  pattern cannot build one.

The order is alphabetical because Core keeps a record's fields that way and
not in declared order; `Dict`'s node is `{rBNode_gren_builtin, Color, Key,
Left, Right, Value}`.

What else moved with it:

- The four Erlang files that read such a value by its old shape:
  `geng_in`'s `Dict` conversion both ways, `geng_server`'s `Spec`,
  `geng_supervisor`'s `Supervisor` and `Child`, and `geng_log`'s `Field`.
- D367's promise (`ffi.md` F3, `m2-beam.md` D367 and §BM17.3's table,
  `Beam.Process`'s and `Outbound`'s documentation), which said a record inside
  a constructor was a map and that nothing was special-cased. This is the one
  special case.
- The interop cases that hand such a value across from Erlang, whose drivers
  and expected output now write it flat: `inbound` (`Square`, `Node`),
  `inbound-collections` (`Diamonds`, and a reply that shows a raw `Dict`),
  `library-roots` and `normalize` (`Named`, `HTTPError`), `process` and
  `process-remote` (`Record`, `Forward`), `server-collections` (`Put`),
  `server-monitor` (`Watch`, `UnwatchAfter`, `Result`), and
  `boundary-believed`'s extern, which builds Geng's own tree to show it
  refused. `normalize`'s "msg named without by" was a record missing a field
  and is now a tuple one short, refused as not a `Msg`.
- The dead clause dialyzer reports in `Dict`'s specialized code, recorded in
  `platform`, `platform-c-locale` and `server-collections`, names the flat
  node's type.

`bench/languages/run.sh`, two runs, times Erlang's:

| workload | §TT15.4 | D443 | Gleam |
|---|---|---|---|
| `fib 27` | 1.49–1.54× | 1.52–1.53× | 1.12–1.13× |
| `map_sum 200000` | 1.24–1.30× | **0.76–0.78×** | 0.83–0.84× |
| `word_count` | 3.67–3.92× | **2.85–3.04×** | 4.49–4.97× |
| `server_calls 100000` | 2.99–3.31× | 2.87–2.99× | 1.26–1.30× |

`map_sum` is faster than Erlang's own map now, as `dict_micro.erl` had the flat
tree (§TT14.2), and ahead of Gleam. `word_count` is ahead of Gleam and 2.9×
Erlang: the tree against a hash trie on `String` keys, which D444 keeps.

### TT15.6 · Where Geng stands against Gleam, and what is left

Ahead of Gleam on `map_sum` and `word_count`; behind on `fib` (1.35×, D2's
32-bit wrap) and `server_calls` (2.2×: the client scheduler's 0.9 µs and the
server's 0.7 µs per call, §TT14.4). Neither of the two left is a decision
already taken: the wrap is D2's, and the call's remaining cost is the Task
machinery around a call on both sides, which is the next thing to measure
part by part rather than a representation to change.

---

## TT16 · `server_calls`, part by part

§TT15.6 left `server_calls` at 2.2× Gleam, the Task machinery on both sides of
a call. This section takes that machinery apart. Nothing in it is built: it
is the measurement, six changes priced by patching the build's runtime and
emitted Erlang, and one decision for Gilbert (§TT16.6).

### TT16.1 · How it was measured

The benchmark's number is a latency across two processes on two cores, and
it moves 5–10% between runs of the same build (`micro/server_micro.erl`'s
"geng → erlang" row was 1.83 and 2.04 µs on one build). Most of the changes
priced here are smaller than that. So each side of the call is also timed
alone, in one process, by `micro/call_loops.erl`:

- **the client**: `Bench.calls` under `micro/variants/selfreply.diff`, which
  makes `geng_rt:request/4` send the caller the reply a server would have
  sent, instead of the request; beside it the same thing done by hand in
  Erlang — an alias monitor, the reply received, the monitor dropped, which
  is what `gen_server:call` does in the caller;
- **the server**: `geng_server:handle_call/3` called a million times on the
  state its `init` answered, beside `server_parts`' Erlang `handle_call`.

Those loops run on one scheduler (`+S 1`). They have a spread of their own,
in two modes 15–20% apart (1,320 and 1,550–1,650 ns on the client), which is
collection: the client allocates about 217 words a call and its heap stays at
1,600–2,600 words, so how often it collects depends on how the heap sized
itself in that run. `MIN_HEAP=100000` starts each run with a heap that does
not collect, which takes the spread to 3% and prices the collection
separately (§TT16.2). Unless a row says otherwise, the nanoseconds below are
with it.

`micro/variant.sh PATCH…` copies the build's `src/`, applies patches from
`micro/variants/` in order, recompiles what changed and runs `server_micro`,
or `MOD=call_loops`, with the patched modules first on the path.
`micro/call_parts.erl` prices single operations, a million times each.

### TT16.2 · What each side costs

`call_loops`, a million calls, median of nine runs:

| | Erlang | Geng | Geng, default heap |
|---|---|---|---|
| client, ns per call | 192–203 | 1,047–1,071 | 1,327–1,561 |
| client, words allocated per call | 8 | 217 | 229 |
| server, ns per call | 8 | 402–406 | 474–541 |
| server, words allocated per call | 6 | 134–138 | 138 |

So the client adds about 860 ns of work and 210 words to a call, and the
collection those words cause another 280–500 ns; the server adds about 400 ns
and 130 words, and 70–135 ns of collection.

Traced with `call_count` over 10,000 calls, with §TT16.3's four client
changes applied (they remove a receive and a closure or two, not a `put`),
one client call makes 9
`put`s on the process dictionary (a Geng process's map written back by the
binding step twice, by `deliver`, and before each of the two continuations;
the run queue twice; `geng_reqs` twice), five `step/4`s, three reads of
`geng_reqs`, one `make_ref`, one `monitor` and `demonitor`, a `maps:put` and a
`maps:take`, and one `monotonic_time`. The `get`s are instructions the trace
does not see; reading the code, about fifteen. `perf` on the same loop puts
21% of its samples in the process dictionary (`make_internal_hash` 9.8%,
`put_2` 5.1%, `eq` 3.9%, the two hash lookups 2.5%) and 6% in map updates
(`erts_gc_update_map_exact` and its helpers).

`call_parts`, one operation, a million times (the loop, 9 ns, included):

| operation | ns |
|---|---|
| `make_ref()` | 13 |
| `atomics:new` and `exchange`, D387's once-only flag | 79 |
| an alias monitor and `demonitor(R, [flush])` | 98 |
| a message to self, received | 54 |
| `receive … after 0` on an empty mailbox | 19 |
| `monotonic_time(millisecond)` | 32 |
| `function_exported/3` | 25 |
| a process-dictionary `put`, `get` and `erase`, `{gp, Ref}` key | 61 |
| one Geng process's map updated and put back | 31 |
| building `callWithin`'s task, and the `andThen` around it | 57, 73 |
| building the server's callback task | 40 |
| `geng_rt:run({succeed, V})` | 304 |
| `geng_rt:run` of the server's callback | 412 |

The monitor is in Erlang's call too, since `gen_server:call` makes the same
alias monitor; what Geng adds is everything else.

`micro/server_parts.erl` builds the server up from an Erlang `gen_server`
one of `geng_server`'s steps at a time, called from Erlang (two runs, µs per
call): an Erlang counter 0.87–0.91; with `geng_server`'s map state and
trapped exits 0.90–0.93; with a `geng_rt:run` of an already-built
`{succeed, _}` per call 1.32–1.34; with Bench's callback built and run as
`geng_server` does 1.51–1.56; with its two `function_exported`s 1.55–1.59;
`geng_server` itself 1.62–1.74. Half the server's cost is the `run`, before
any Geng code.

### TT16.3 · Six changes, priced

Each is a patch in `micro/variants/`. The first five are ones a build could
keep; the sixth is not safe as written and prices what making it safe buys.

- **`direct`**: an answer an extern gives in the scheduler's own process —
  `geng_client`'s, which `answered/2` calls from the scheduler's receive — is
  delivered there and then instead of being sent to the process as a
  `geng_answer` message and received by a second turn of the loop. It is what
  JavaScript does: `_TaskPrim_binding`'s callback enqueues the process
  directly. An answer given inside a step still waits for the next batch,
  since `deliver` only enqueues (§E18.3).
- **`noonce`**: no `atomics` flag in `geng_rt:extern/2`. The scheduler
  already drops a second answer (a wait carries a token); the flag is what
  *reports* one (`m2-beam.md` D387, §BM19.2). This one is a decision
  (§TT16.6).
- **`nodeadline`**: `next_deadline/1` answers `infinity`, which prices the
  bookkeeping for the call's time limit — `maps:values`, `lists:min` and a
  `monotonic_time` on each turn of the receive. Not a change to keep as it
  stands; the cheap part of it is (§TT16.5).
- **`emitted`**: the emitted code as §TT14.7 said it should be written —
  `Beam.Client.callWithin`'s witness tables read where they are built
  (`maps:get(outbound, #{outbound => F})` is `F`), `Task.map` and
  `Task.andThen` called at their arity rather than through `(core@Task:map())(F)`,
  and `Task.map` building its `and_then` node itself.
- **`fastrun`**: `geng_rt:run/2` steps a task on a stack of its own until
  the first binding or bracket, and starts the scheduler only if it reaches
  one, with what is left of the task. Every `geng_server` callback that does
  not wait — a counter's, and most servers' — is then a function call. The
  nested-run check (D403) still comes first, a crash is the same crash, and a
  parent's exit is left in the mailbox as it was, since a task that never
  waits never received it.
- **`nowrite`**: `unwind/5` does not write the Geng process's map back before
  running a continuation, nor read it again after. The write is there because
  a continuation may kill its own process (§E18.5, step 3), but only the
  runtime's own continuations can — a scope's, which settles the scope and
  kills its children. The benchmark has no scope; a build would mark the
  frames that may kill and write back only for those.

The client alone, one change at a time and then added up (`call_loops`,
collection off):

| variant | ns per call | words |
|---|---|---|
| as built | 1,047–1,071 | 217 |
| `direct` | 968 | 212 |
| `noonce` | 942 | 208 |
| `nodeadline` | 1,016 | 213 |
| `emitted` | 1,033 | 217 |
| `direct noonce` | 829 | 203 |
| … `nodeadline` | 804 | 209 |
| … `emitted` | 762 | 201 |
| … `fastrun` | 783 | 187 |
| … `nowrite` | 679–689 | 151–159 |

The server alone, which only `fastrun` touches: 402 → 116–128 ns, 134 → 55
words. With all six and the default heap, the client is 847 ns and the server
152, from 1,327–1,561 and 474.

In the benchmark's setting (`server_micro`, 100,000 calls, two runs each, µs
per call):

| variant | Erlang → Geng server | Geng → Erlang | Geng → Geng |
|---|---|---|---|
| as built | 1.64, 1.64 | 1.83, 2.04 | 2.65, 2.62 |
| `fastrun` | 1.16, 1.17 | 1.86, 1.85 | 2.12, 2.13 |
| `direct noonce nodeadline emitted` | 1.64, 1.63 | 1.51, 1.41 | 2.16, 2.14 |
| all five | 1.14, 1.17 | 1.44, 1.33 | 1.57, 1.71 |

Erlang's own call was 0.84–0.86 µs in every run. With the five, a Geng call
to a Geng server is about 1.6 µs, 1.9× Erlang's, against Gleam's 1.3× and
3.1× as built.

### TT16.4 · What is left

After all six, the client does 680 ns of work and allocates 151 words where
Erlang's does 195 ns and 8 words, and the server 122 ns and 55 words where
Erlang's does 8 and 6. The client's remainder is the Task design itself:
about 27 words of closures and nodes for the task a call builds
(`callWithin`, `Task.map`, the `andThen`, the extern's binding), a token and
an answer closure per wait, the `Succeed`, `Fail` and `OnAnswer` closures, the
request's entry in `geng_reqs`, and the Geng process's six-key map, still
rewritten by the binding step and by `deliver`. That last is §BM19.1's open
item, the scheduler's state in the process dictionary, which §BM13 measured
at 0.37 against 0.25 µs a step and left "until a program's profile asks for
it". This is the profile: before `nowrite`, the process dictionary had 21% of
the client loop's samples (§TT16.2), and `nowrite` took 90 ns of it.
The server's remainder is the callback's lookup (two `function_exported`s),
its closures, and `fastrun`'s stack.

### TT16.5 · Not decisions, to build

In the order they pay:

1. **`fastrun`**, as priced: 0.5 µs off every call to a Geng server, and off
   every `geng_rt:run` from Erlang of a task that does not wait (a library
   root's, D399).
2. **`direct`**, as priced, which is JavaScript's behaviour.
3. **`nowrite`, made safe**: the frames a scope pushes carry a tag of their
   own, and only those write the process back before their continuation.
4. **§TT14.7's emitted-code items** (`emitted`), which the Core inliner or the
   emitter owns and which every Task-heavy program pays, not only calls.
5. **The deadline's bookkeeping**: the soonest deadline kept beside
   `geng_reqs` instead of found with `lists:min` on every turn; the
   `monotonic_time` stays, since the receive's `after` is relative.

Then §BM19.1, measured against what these leave.

### TT16.6 · What goes to Gilbert

**Q · D387's report of an extern answered twice.** `geng_rt:extern/2` gives
every extern call an `atomics` flag so that a second `Succeed` or `Fail`
raises `geng_extern_twice`, as `_Extern_twice` does on JavaScript. It costs
118 ns of a call's work with collection off, and it is the largest single piece of the client's
remainder that is not the Task design. It is a report, not a safety check:
the scheduler drops a second answer by itself, since each wait carries a
token (D286). JavaScript's is a closure's boolean, which the BEAM has no
cheap equivalent of: `Succeed` may be called from any process (D387), so the
flag has to live where every process can see it.

- (a) Keep the flag, and its 118 ns.
- (b) Report from the scheduler instead: a Geng process keeps the token of
  the wait it last finished, and an answer carrying that token is a second
  answer and ends the tree with `geng_extern_twice`. It sees every second
  answer given before that Geng process finishes its next wait, which covers
  an extern that calls `Succeed` twice in a row; it misses one that arrives
  later, and the crash is the tree's, not the process that answered twice.
  Not measured; it is one comparison in `deliver`.
- (c) Drop the report on the BEAM, and say so in D387.

Recommended: **(b)**. The report exists to catch a bug in an extern, and that
bug almost always answers twice at once, which (b) catches; the flag pays for
every call to catch the rest.

---

## TT17 · Gilbert's answer, 2026-09-24, and §TT16.5 built

Gilbert took §TT16.6's (b):

- **D447**: **an extern's second `Succeed` or `Fail` is reported by the
  scheduler, not by a flag of the extern's own.** `geng_rt:extern/2`'s
  `Succeed` and `Fail` hand the scheduler `{extern_answer, Label, T}`; every
  Geng process keeps `done`, the token of the wait it last finished, and
  `deliver` given an extern's answer for that token ends the tree with
  `{geng_extern_twice, Label}`. It sees a second answer given before the
  Geng process finishes its next wait — an extern that answers twice in a
  row, from its own process or another — and drops a later one as it drops
  any stale answer (D286). The crash is the tree's. D387's text in
  `m2-beam.md` and `ffi.md` F3 say so.

§TT16.5's runtime items are built with it, in `packages/beam-backend/runtime/geng_rt.erl`:

1. **`run/2` steps a task until its first wait without a scheduler**
   (`quick/2`): `succeed`, `fail`, `and_then` and `on_error` on a stack of
   its own, and anything else refolded into the task that is left and run as
   before. The run queue is put before the first step and erased after, so
   D403 refuses a nested run the same before the first wait as after, and a
   crash in a step clears it as `forget/0` always did.
2. **An answer given in the scheduler's process is delivered there** rather
   than sent to itself, as JavaScript's callback enqueues. A start function
   that answers before it returns, and `geng_client`'s answer from the
   scheduler's receive, are the two that took the message before.
3. **A program's continuation runs without the Geng process being written
   back first.** Only a scope child's continuations can kill their own
   process, and `child/6` now builds them as `and_then_sys` and
   `on_error_sys` nodes, whose frames (`{sys, Kind, K}`) keep the write-back
   and the read after.
4. **The soonest deadline is a fold over `geng_reqs`**, not `lists:min` of a
   list built on each turn of the receive. *Wrong, and undone in §TT19:
   `maps:fold` goes through an iterator, seven calls for a map of one entry,
   and was 27 ns a call slower.*

And one thing the gate found. `geng_prim_rules`' bracket row read two
`{'EXIT', Pid, normal}` messages in its mailbox, from the `Task.parallel`
children of a row before it. A child is linked to the tree's process (D376),
answers, and then ends, so its exit comes after its answer; the scheduler's
receive used to take it only because the scope's answer to its parent went
through the mailbox too, and with (2) the tree has answered before the exit
arrives. It was always a race, and what it left behind lands in a mailbox
that may be a caller's that traps exits — a `gen_server`, or Erlang calling a
library root. **A child's answer now carries its pid**
(`{remote_answer, Pid, T}`), and `deliver` unlinks it and takes out its
`'EXIT'` if it has already come, which `unlink`'s guarantee makes exact.
`geng_rt_rules`' "parallel leaves no child's EXIT in a trapping caller's
mailbox" fails without it.

`geng_rt_rules` has nine rows more (55): the one above, D447's four — once answers, twice at
once ends the tree, twice from elsewhere before the next wait ends it, twice
after the next wait is dropped, the last ordered by messages and not by a
clock — and four for `quick`: a task that never waits leaves no scheduler
state, a failure before the first wait is the run's, a nested run in the
first steps is refused, and steps before a wait keep their order.

`geng_rt_rules`' cost row "andThen steps per microsecond" now times
`quick/2`, since its chain of `succeed`s never waits: 4.08 steps a
microsecond, where §BM13's scheduler did about 2.7. A row that times the
scheduler's own step needs a wait in front of the chain, and comes with
§BM19.1's work.

§TT14.7's emitted-code items (`emitted` in §TT16.3) are not in this step;
they are the emitter's and the inliner's, and are next.

`bench/languages/run.sh`, times Erlang's:

| workload | §TT15.5 | now | Gleam |
|---|---|---|---|
| `fib 27` | 1.52–1.53× | 1.47× | 1.09× |
| `map_sum 200000` | 0.76–0.78× | 0.78× | 0.83× |
| `word_count` | 2.85–3.04× | 2.99× | 4.97× |
| `server_calls 100000` | 2.87–2.99× | **1.96×** | 1.31× |

`micro/server_micro.erl`: Erlang to Erlang 0.82 µs a call, Erlang to a Geng
server 1.12 (1.64 before), a Geng client to Erlang 1.49 (1.83), Geng to Geng
1.77 (2.63). The patches in `micro/variants/` are against the build before
this step, and four of them no longer apply; they stay as the record of what
§TT16 measured.

---

## TT18 · §TT14.7's emitted code, as three folds in the Core inliner

§TT14.7 listed two things the emitted Erlang did that no micro-benchmark had
priced: a witness table built and read in one expression, and a function
reached through its curried form where its arity was known. Both come out of
Core, not the emitter, so they are fixed in `Core.Pass.Inline` (D442), where
every backend gains them.

**Where they came from.** `Task.map func taskA` is `taskA |> andThen (\a ->
…)`, and `|>` is `Basics.apR`, `\x f -> f x`. Inlining `apR` binds its
arguments where the call was, and the second, `andThen lam`, is not atomic,
so the call became

    let $n0 = andThen (\a -> …) in $n0 taskA

which the BEAM emits as `(core@Task:andThen())(Fun)` and then applies:
two closures and two calls for what is one call of `andThen/2`. Every
`x |> f a` in a program does the same (`|> Dict.foldl f 0`, `|> Dict.count`,
`|> Array.foldl …`). The witness is the other: `Beam.Client.callWithin`'s
`Outbound` and `Inbound` witnesses, once specialization has chosen them, are
records written out in place, and `.outbound` of one was emitted as
`maps:get(outbound, #{outbound => fun(V) -> V end})`.

**The three folds** (`node` in `Inline.hs`):

1. `let v = g a… in v b…`, where `g` is a global, `v` appears nowhere else,
   the two argument lists together are `g`'s arity, and every argument is a
   value — atomic, a global, a lambda, or a global given fewer arguments
   than it takes — is `g a… b…`. Values are evaluated already, so nothing
   moves in evaluation order.
2. A field of a record written out in place, whose other fields are values,
   is that field.
3. A lambda written out in place and applied to as many arguments as it has
   parameters is its body, with the arguments bound as an inlined call's are
   (`bindAll`: an atomic one substituted, any other bound by a `let` in
   order).

What `Bench` emits now: `Task.map` is `core@Task:andThen(fun(A) -> … end,
TaskA)`; `Bench.calls` calls `core@Task:andThen/2`; `mapSum` calls
`core@Dict:foldl/3`, and `wordCount`'s `Array.foldl` and `Dict.count` are
inlined to their helpers; `callWithin` is the extern call and one
`core@Task:map/2`, with `request` passed as it is. What is left there is the
backend's rendering of `Inbound.check` at `Int` given its label,
`(fun(W) -> fun(V) -> geng_in:int(W, V) end end)(Label)`, which is the
emitter's and not Core's.

**Measured**, the same runtime on both sides, the fork built without and with
the change:

| | without | with |
|---|---|---|
| client work, `call_loops`, ns per call | 754 | 760 |
| client allocation, words per call | 188 | 176 |
| server work, ns per call | 135 | 125 |
| Geng → Erlang, `MIN_HEAP=100000`, µs | 1.46–1.47 | 1.40–1.42 |
| Geng → Geng, `MIN_HEAP=100000`, µs | 1.72–1.75 | 1.68–1.69 |
| Geng → Erlang, default heap, µs | 1.47–1.50 | 1.68–1.78 |
| Geng → Geng, default heap, µs | 1.78–1.83 | 2.00 |

With collection out of it the change is a little faster and allocates less.
With the default heap it is slower, and the reason is not the code (§TT18.1).

What moved in the gates: every Core golden but two, since `|>` is in nearly
every program; in the 122 link goldens that changed, every count went down —
122 binding counts, 24 field counts and one data count — and none went up
(a saturated `x |> Array.map f` is now small enough to inline, which is where
most of them go). And one dead branch `dialyzer` can now see:
`interop/process-remote`'s `line` has `String.fromInt` inlined into the
`Maybe.map` over `Array.findFirst`'s answer, whose `index` dialyzer knows is
never negative, so the `index < 0` branch is recorded in the case's
`dialyzer` list, as D442's dead clauses were. `prim-coverage`'s dead clauses
went from 10 to 11 the same way, one being `<<_:40>> =:= <<_:24>>`, a
comparison of two string literals; the inliner's `fold` now computes a
string equality of two literals as it does an `Int` one, and the count is 9.
And a `let` bound to a record written out is known to the fold as a
constructor is, so `access` of it gives an atomic field; the record is
forgotten behind a `let`, whose names its fields may use.

### TT18.1 · A small heap, and where it settles

Traced, the client's process in five identical runs of the new build ended
with a heap of 1,598, 2,586, 1,598, 610 and 2,586 words, and took 13,345,
8,006, 13,337, 19,196 and 8,006 minor collections for 100,000 calls; the old
build ended at 2,586 words every time and took 8,600–9,400. The heap a
process settles at depends on what is live at the collections it happens to
make, and at 176–188 words a call a Geng client collects every few calls, so
where it settles decides the time. The old build's allocation happened to
land it at 2,586; the new one's lands it lower two runs in five. Neither is
the code's speed.

A floor takes the luck out (`server_micro`, `MIN_HEAP` for the client's
process only, µs):

| client's minimum heap, words | Geng → Erlang | Geng → Geng |
|---|---|---|
| 233, the default | 1.78 | 2.00 |
| 1,598 | 1.48 | 1.79 |
| 4,185 | 1.41 | 1.80 |
| 10,946 | 1.37 | 1.64 |
| 100,000 | 1.44 | 1.73 |

Erlang's client allocates 8 words a call and never meets this. It is the
same effect §TT14.1 found in the driver, one level down: a long-lived Geng
process that runs many small tasks sits at a heap too small for what it
allocates.

**Q · What heap a Geng process starts with.** Not a decision yet; the
options, for Gilbert:

- (a) Leave the BEAM's default, and take the allocation down instead, which
  is §BM19.1's work (the scheduler's state out of the process dictionary) and
  the closures a call builds (§TT16.4). That is the cause, and it helps every
  process.
- (b) Start the processes the runtime owns — a `geng_server`, a
  `geng_worker`, `main`'s, a `Task.parallel` child's — with a larger
  `min_heap_size`, 4,185 words say (33 KB against 1.8 KB). It does nothing
  for an Erlang process calling a library root, and a system with 100,000
  Geng servers would hold 3 GB more.
- (c) A per-server option, `Beam.Server`'s spec carrying `spawn_opt`, so a
  hot server says so, as an Erlang author would.

Recommended: **(a)**, with (c) as the knob an author can reach; not (b).

Gilbert took the recommendation the same day:

- **D448**: **a Geng process starts with the BEAM's default heap.** What a
  call allocates is what gets taken down — §BM19.1's scheduler state and the
  closures a call builds (§TT16.4) — and a server that is hot enough to want
  a larger heap says so in its own specification, as an Erlang author would
  with `spawn_opt`. The runtime does not give every process it starts a
  larger heap.

D448's option is built: `Beam.Server.withMinHeapSize : Int -> Spec state ->
Spec state`, in words as `spawn_opt`'s `min_heap_size` is, nought or less
the default. A `Spec`'s flat tuple gains the field (`{spec, Call, Cast, Info,
Init, MinHeapSize}`, alphabetical as D443 has it), and
`geng_server:start_spec` hands `gen_server:start_link` a `spawn_opt` when it
is positive. `interop/otp-tree`'s `Store` asks for 4,185 words, and the
driver reads `process_info(Pid, min_heap_size)` before the bad request and
after the supervisor's restart: 4,185 both times. A module-based server,
which Erlang starts with `geng_server:start_link(Module, Argument)`, has no
such option: that function takes no `gen_server` options, and would need a
form that does for an Erlang supervisor to ask.

---

## TT19 · §BM19.1: one Geng process kept in the loop's arguments

D448 sends the rest of `server_calls` to allocation, and §BM19.1 is the
largest part of it: the scheduler's state is in the process dictionary. §BM13
measured the alternative only as an `andThen` step (0.37 against 0.25 µs) and
said a backend could pass the state as arguments. This section measures
that for the case that matters here, and proposes how to build it.

### TT19.1 · What a call does to the dictionary now

Traced over 10,000 calls on the build at `0bee09a` (`call_count`), a client
call makes 7 `put`s — the Geng process's map at the binding step twice and at
`deliver`, the run queue at `enqueue` and `drain`, `geng_reqs` at the request
and at the answer — and about fifteen `get`s, which the trace does not count
because they are instructions. `perf` puts about 15% of the client loop's
samples in the dictionary's hashing, stores and lookups, and 3% in map
updates, and the samples include the Erlang row.

It also shows one of §TT17's changes was wrong: the deadline "fold" is
`maps:fold`, which goes through an iterator — seven calls for a map of one
entry — where `lists:min` of `maps:values` was two. Put back, it is 27 ns a
call (`micro/variants/listmin.diff`: 729 → 702 ns).

### TT19.2 · The prototype

Most trees that wait have one Geng process at a time: a server's callback, a
worker's loop, a client making one call after another, `main` doing I/O in
sequence. A second one appears only through `Process.spawn`, a scope
(`concurrent`, `race`, `map2`, `parallel`) or a kill's cleanup. For a tree of
one, the queue, the process's map and the drain do nothing that the process's
own task and stack, as arguments of a loop, would not.

`micro/variants/onefiber.diff` is that loop, for measuring only: `one/3`
steps the task on a stack of its own, as `quick/2` does, and at a binding
makes the token and the answer function; an answer given in this process goes
to one slot, `geng_one`, and one from elsewhere is a message the loop's
receive takes beside a request's reply. It refuses anything that would need a
second Geng process.

| client (`call_loops`, collection off) | ns per call | words |
|---|---|---|
| as built (`0bee09a`) | 729 | 182 |
| `listmin` | 702 | 174 |
| `onefiber` | 551 | 120 |
| `onefiber listmin` | 500 | 118 |

| `server_micro`, µs per call, two runs | Geng → Erlang | Geng → Geng |
|---|---|---|
| as built | 1.65, 1.66 | 1.95, 1.97 |
| `onefiber listmin` | 1.22, 1.22 | 1.45, 1.47 |

Erlang's own call is 0.84; Gleam's is about 1.1. The client allocates a third
less, which is also D448's lever on collection.

### TT19.3 · The design to build

**A tree runs as one Geng process in `one/4`'s arguments until a second one
exists, and then as today's scheduler.** The state is the task, the stack, the
parent and the token of the last wait finished (D447's `done`).

- **At a binding**: a fresh token, and an answer function that, in this
  process, puts `{Token, T}` in the slot `geng_one` — or delivers to the
  escalated process if there is one — and from elsewhere sends
  `{geng_answer, one, Token, T}`. A second answer in this process finds the
  slot already full, or `{done, Token}`, and is D447's report; one from
  elsewhere carrying the last finished token is too, and any other stale
  answer is dropped (D286).
- **Waiting** is a receive that takes that answer, a request's reply or
  `'DOWN'` (D445), a linked process's normal exit, and the deadline, as
  `sched/1` does.
- **Escalation**: when a binding's start function creates a Geng process
  (`new_proc` finds the queue it enqueues on non-empty afterwards), or the
  receive meets anything only the scheduler handles — a kill, the parent's
  exit, a `sys` message — the one process is written into the dictionary as
  `{gp, one}`, waiting on its token with its cancel and stack, an answer in
  the slot is delivered to it, and the tree continues in `sched/1` with
  `one` as its main. The Gid `one` is what a message from elsewhere already
  names, so `deliver` finds it.
- **Brackets** push their release frame on the loop's stack, and an unwind
  through one runs the release before the outcome, as `unwind/5` does.
- **What does not change**: the scheduler, scopes, `Task.parallel`, sources
  and kills, which all run after escalation exactly as now; D403's queue
  marker; `forget/0`, which erases the slot too.

The rules that hold it are `geng_rt_rules`' as they stand — every row with a
scope, a spawn or a kill escalates — and rows for what is new: a tree of one
that waits never writes a `{gp, _}`; a second answer in and out of process is
reported in one mode as in the scheduler; a kill, a parent's exit and a `sys`
request while one waits are handled as the scheduler handles them; a spawn in
the middle of one continues correctly.

### TT19.4 · Built

As §TT19.3 has it, in `packages/beam-backend/runtime/geng_rt.erl`: `run_tree/2`
is `one/4`, and `escalate/4` writes the one process into the dictionary as
`{gp, one}` when a binding's start function has made a second one, or when
the receive meets a kill, the parent's exit or a `sys` request. The deadline
is `lists:min` again.

`geng_rt_rules` has three rows more (58): a tree of one that waits writes no
`{gp, _}`, a spawn in the middle of a tree of one goes on in the scheduler
(which then holds `{gp, one}`), and an extern answering twice inside a
`concurrent` — so in the scheduler — still ends the tree. Every row that was
there runs in one mode or escalates from it: the brackets, the kills, the
trees `spawn_tree` starts and `kill_tree` and `sys` stop, and D447's four.

Measured on the build:

| | before (`0bee09a`) | built |
|---|---|---|
| client work, `call_loops`, ns per call | 729 | 508 |
| client allocation, words per call | 182 | 128 |
| Geng → Erlang, `MIN_HEAP=100000`, µs | 1.40–1.42 | 1.16 |
| Geng → Geng, `MIN_HEAP=100000`, µs | 1.68–1.69 | 1.48 |
| Geng → Erlang, default heap, µs | 1.65–1.78 | 1.44–1.55 |
| Geng → Geng, default heap, µs | 1.95–2.00 | 1.72–1.84 |
| `server_calls`, `run.sh`, × Erlang | 2.24–2.30 | 1.90 |

With collection held off a Geng call to a Geng server is 1.48 µs, against
Erlang's 0.83 and Gleam's about 1.1. With the default heap the client still
settles at a heap that collects every few calls (§TT18.1), and where it
settles is most of the spread; D448's answer is the words, 128 a call against
Erlang's 8.

---

## TT20 · Gilbert's answers to §TT2, §TT4 and §TT5, 2026-09-24

Gilbert took every leaning as it stood:

- **D449** (§TT2, a task's context): **string baggage** — a context is a
  `Dict String String`, added to for a task and everything it starts, and
  read back; in **a module of its own**, `Task.Context`, since most programs
  never touch it; and **a spawned process inherits it**, as a scope's
  children and a `Task.parallel` child do. `Log.withFields` is its first user.
- **D450** (§TT4, `Beam.StateMachine`): **one `handle` over every state**
  (`gen_statem`'s `handle_event_function`); **state-enter calls as an
  optional `withEnter`**; **one reply type per machine**; **named timeouts by
  `String`**, which are atoms and so fixed names.
- **D451** (§TT5, `Beam.Table`): **every read checked** through `Inbound`,
  measured, with a believed form only if the cost asks for one; **named
  tables** for a reader that did not make the table; **ordered sets, match
  specs and `select` later**, each when a program asks.

The order of building is the order here: D449 first, since `Log.withFields`
waits on it.

---

## TT21 · A task's context — built

D449 as built, in both schedulers and in `core`:

**Two primitives, appended** (codes 183 and 184, so `Core.Prim.allPrims` is 185
and `Geng.Core.Prim`, `Geng.Beam.Prim`, `wire.py`'s one-past-the-end code and
`core.md` C13 move with it):

```gren
task_context : Task x (Array { key : String, value : String })
task_with_context : Array { key : String, value : String }, Task x a -> Task x a
```

The primitive layer names no `Dict`, so the context crosses it as an array of
entries, and the runtime keeps it without reading it: the empty array is
`[]` on JavaScript and `{}` on the BEAM, which is Geng's empty `Array` there
(C7), not a constructor (D254). `task_context` takes no argument, as
`source_new` does and for D252's reason; `PrimSpec` says so for both.

**`core`'s `Task.Context`** is Geng over them:

```gren
current : Task x (Dict String String)
get : String -> Task x (Maybe String)
with : Dict String String -> Task x a -> Task x a   -- adds to it, an inner key winning
```

**The schedulers.** Every Geng process has a context, the empty one for a
tree's first. A `with` node sets it for its task and pushes a frame that puts
the one before back when the task ends, by succeeding or by failing, as a
bracket's release frame is reached on both; a cancelled process ends, so there
is nothing to put back. A process starts with the context of the process that
made it: on JavaScript `_TaskPrim_rawSpawn` reads the process being stepped
(`_TaskPrim_current`, which `_TaskPrim_step` sets); on the BEAM `new_proc`
reads `geng_ctx`, which is written around a start function, and around a
scope child's own continuations, only when the context is not empty. A `Task.parallel` child is
handed its parent's context as it is handed its root (D430). `one/5`, `quick/3`
and the scheduler's process map carry it, and escalation (§TT19) moves it with
the process.

**`Log.withFields`** puts its fields in the context as strings, and a kept
line reads the context and adds its entries after the line's own fields, a
line's own key winning. On the BEAM they are report keys, atoms, as a line's
fields are.

**What holds it:**

- `geng_rt_rules`, eight rows (66): the empty context first; a task's context
  and the one before back after it, after a failure and across a wait; an
  inner one replacing the outer for its task only; a spawned process, a
  scope's children and a `Task.parallel` child inheriting it, and one child's
  not reaching its sibling.
- `corpus/accept/task-context`, on all seven Geng targets: the same, through
  `Task.Context`, and a race's loser taking nothing with it.
- `accept/prim-coverage` reaches both primitives (`Task.Context = Just "v"`),
  so `beam.py`'s prim-table comparison pins 170 names.
- `accept/log-lines`: a `withFields`'s fields on a `concurrent` child's line,
  a line's own field winning, and none on a line after it, checked word for
  word on JavaScript's standard error; `interop/log`: the same lines as
  `logger` receives them, the context's fields as binaries in the report.

**What a program that uses no context pays**, `call_loops`' client (collection
off, one scheduler): 523–537 ns a call and 120 words, against 508 ns and 128
words at `db298e7` — the context argument `one/5` carries and a test for the
empty one at each wait. The first version wrapped every start function in a
closure to set the context and was 537–557 ns; the test is now inline and the
closure is made only when there is a context to set.

One thing moved that none of it wrote: `Task.Context` builds a `Dict String
String`, and the catch-all clause `dialyzer` reports in specialized `Dict`
code since D443's flat node — recorded already in `interop/platform`,
`platform-c-locale` and `server-collections` — is reached in `interop/log`
three times and in `prim-coverage` twice more, so those are recorded too
(`beam.py`'s `DEAD_CLAUSES` 9 → 11).

---

## TT22 · A state machine, `Beam.StateMachine` — built

D450 as built: `packages/beam/src/Beam/StateMachine.geng`, its `gen_statem`
`packages/beam/src/Ext/geng_statem.erl`, and `Beam.Supervisor.stateMachine`,
which starts one in a tree registered under its id as `server` starts a
`Server.Spec`. Nothing in the compiler or the runtime moved; it is all the
`geng/beam` package's.

**The API is §TT4.1's, with one change the language asked for.** A Gren
variant has one parameter at most, so the two that had two take a record:

```gren
type Action reply
    = Reply reply
    | Postpone
    | StateTimeoutAfter Int
    | EventTimeoutAfter Int
    | TimeoutAfter { milliseconds : Int, name : String }
    | CancelTimeout String

type Next state data
    = Stay data
    | GoTo { data : data, state : state }
    | Stop

spec :
    (Inbound call, Inbound cast, Inbound info, Outbound reply)
    =>
    { init : Task Never { data : data, state : state }
    , handle : Event call cast info -> state -> data -> Task Never { actions : Array (Action reply), next : Next state data }
    }
    -> Spec state data

withEnter : (state -> state -> data -> Task Never { actions : Array (Action Never), data : data }) -> Spec state data -> Spec state data
```

`Event` is §TT4.1's as it stood. `Spec` takes no `reply` parameter: the
supervisor erases it, and the replies are outbound before they leave `spec`.

**Decisions inside D450 that the strawman left open:**

- **An enter call's actions are `Action Never`**, so a `Reply` there does not
  type-check: an enter call has no call to answer, and the machine's reply
  type is not in `Spec`. A `Postpone` there does type-check and stops the
  machine with `{geng_state_machine, <<"a Postpone when a state is
  entered">>}`, which is the error `gen_statem` itself raises for it, said in
  Geng's words.
- **A `Reply` with no call being handled, or a second one to one call,
  stops the machine** with `{geng_state_machine, What}`. `gen_statem` has no
  such case, since its reply action names the `From`; here the `From` is the
  event's, and a reply that has no `From` is a program error, not something to
  drop.
- **The state `gen_statem` compares is the Geng state itself**, so a change of
  state is a different term: that is when the enter call runs, the state
  timeout is cancelled and postponed events come back. `GoTo` the same state
  is `Stay`.
- **`Stop` answers the call first**, then ends the machine with reason
  `normal` (`stop_and_reply`); the other actions given with it are not carried
  out.
- **A timeout's time of nought or less is nought.** `gen_statem` refuses a
  negative one, and a crash for it would be the only way an `Int` could
  crash a machine.
- **There is no module-based form**, unlike `Beam.Server`. A machine is started
  by a Geng tree, which has the callbacks themselves, so an Erlang program that
  wants one starts the Geng tree that holds it.
- **The callback mode is always `[handle_event_function, state_enter]`.**
  `callback_mode/0` belongs to the module, not to one spec, so a spec without
  `withEnter` answers its enter calls with `keep_state_and_data`.

**What it shares with `geng_server`:** each callback runs to its answer with
`geng_rt:run/2` in the machine's process, with the parent as the tree's
parent, so a shutdown during a callback cancels it and runs its release
handlers; it traps exits for that alone, and treats every other link's exit as
a server does; a `'DOWN'` for a `Beam.Process.monitorMessage` watch is its
message; the process is labelled `{geng_statem, Id}`. `gen_statem:call` and
`gen_server:call` send the same `'$gen_call'`, and a cast is `'$gen_cast'` for
both, so `Beam.Client` calls and casts a machine as it does a server, with no
code of its own.

**What holds it:** `corpus/interop/otp-state-machine`, a code lock in an
application's tree:

- three presses open it, and entering `Open` sets a 100 ms state timeout;
- a press while it is open is postponed, and is answered only after the timeout
  has locked it again;
- an event timeout after each press forgets the digits when nothing follows
  for 30 ms, so `1`, a wait, then `2 3` does not open it;
- a cast arms a named timeout that beats and re-arms itself, and another
  cast's `CancelTimeout` stops it;
- messages are counted through `Info`;
- the enter call keeps every transition, the first (`locked -> locked`)
  among them;
- `Beam.Client.call` from Geng answers the machine's reply type, checked;
- a bad request is a boundary crash naming "the state machine lock's call
  request", and a `Reply` from a cast stops the machine with its reason, each
  restarted by the supervisor;
- `Stop` answers `bye` and ends the transient child for good.

**`never` is not used, and why.** `withEnter` first turned its `Action
Never`s into the `Action Handle`s the spec kept with `Basics.never`, and
`dialyzer` refused the case: `Geng.Beam.Spec` writes `Never` as `none()`,
but `core`'s `Never` is `JustOneMore Never`, one constructor, so the spec
it gives `never` contradicts `never`'s own body. No case had reached `never`
on the BEAM before. The spec keeps the enter call's `Action Never`s as they
are, which needs no mapping, and the defect is in the register (`open-items.md`,
"M2 — the BEAM backend").

The build caught one mistake while this was written, and it was the case's:
`Tree.status` first asked `Beam.Client.call` for a `String`, and the reply's
check stopped it with the term and the type, as D419 is meant to.

---

## TT23 · A typed table, `Beam.Table` — built

D451 as built: `packages/beam/src/Beam/Table.geng` and its externs
`packages/beam/src/Ext/geng_table.erl`. Nothing in the compiler or the runtime
moved; like D450 it is all the `geng/beam` package's.

**The API is §TT5.1's, with three changes:**

```gren
type Table key value                         -- {table, Tid}, or {table, Name}
type Access = Private | Protected | Public
type alias Options = { access : Access, readConcurrency : Bool, writeConcurrency : Bool }
type NameError = NameTaken | NotAName

new : Options -> Task x (Table key value)
newNamed : String -> Options -> Task NameError (Table key value)
named : String -> Task x (Maybe (Table key value))

get : (Outbound key, Inbound value) => key -> Table key value -> Task x (Maybe value)
member : Outbound key => key -> Table key value -> Task x Bool
count : Table key value -> Task x Int
foldl : (Inbound key, Inbound value) => (key -> value -> acc -> acc) -> acc -> Table key value -> Task x acc
set : (Outbound key, Outbound value) => key -> value -> Table key value -> Task x {}
setIfAbsent : (Outbound key, Outbound value) => key -> value -> Table key value -> Task x Bool
remove : Outbound key => key -> Table key value -> Task x {}
```

- **The operations are named as `Dict`'s are** (`get`, `set`, `remove`,
  `member`, `count`, `foldl`), and take the table last, as `Dict`'s take the
  dictionary, since a Geng reader knows those names and ETS's are Erlang's.
  `setIfAbsent` is `ets:insert_new`, the one write `Dict` has no name for,
  and the one that is a step no other process's write comes between, so a
  process can claim a key with it.
- **A name is its own function, `newNamed`, and its failure is a type.** The
  strawman's `name : Maybe String` in the options made `new` a `Task x` that
  could fail for a taken name. An unnamed table cannot fail to be made, so
  `new` stays `Task x`, and `newNamed` fails with `NameTaken` or `NotAName`,
  as `Beam.Process.register` does. `named` looks a name up with
  `binary_to_existing_atom`, so a lookup never makes an atom.
- **The constraints are on the operations, not on `new`.** A `Table` is only
  its handle, so it can be held in a server's state, put in a message or a
  reply, and checked coming in (`{table, Tid}` against `Table k v` checks the
  tuple and believes the handle, whose reads are checked anyway). The
  specializer gives each operation the check at its caller's types; the case
  is built with the passes off too (`"unspecialized"`), where the checks go
  through the holes.

`writeConcurrency` is there because `big-experiment`'s admission table set
it; `Options` names both hints and no others.

**Decisions inside D451 that the strawman left open:**

- **A row is `{Key, Value}`**, each the Erlang shape of its Geng value (D367),
  so an Erlang program reads a Geng table with `ets:lookup/2`, and a record
  value is a map, not the columns of a wider tuple. A row of any other shape,
  which only Erlang can write, is a crash naming the operation and the row:
  `{geng_table, <<"Beam.Table.get: a row that is not {Key, Value}">>, Row}`.
- **Misuse is a crash that says what it was**, not a failure in the task's
  type. ETS answers every misuse with `badarg`; `geng_table` catches it where
  it calls ETS and asks the table why: *the table has ended, with the process
  that owned it*; *a Private table is used only by the process that owns it*;
  *a Protected table is written only by the process that owns it*; *there is
  no table named …*. Each is a program error or a race with an owner's crash,
  which the reader's supervisor restarts, as it would in Erlang; a `Task
  TableError` on every `get` would make every caller handle what a correct
  program never meets.
- **Two keys are one key when their Erlang shapes are one term** (`=:=`),
  which is `==` for every Geng type but `Float`, whose `0` and `-0` are two
  terms, and a type whose `Eq` instance is not structural. The module says
  so.
- **`foldl` is in no order a program may rely on**, ETS's own; it reads the
  table with `ets:foldl` into an array and folds that in Geng, so the step
  function is Geng's, never called by ETS.
- **The owner is the process that runs the tree**, as for every extern:
  a server's or a state machine's own, so a table made in `init` lasts as
  long as the server; a `Task.parallel` child's own, so a table it makes ends
  with it.

**What holds it:** `corpus/interop/ets-table`, an application whose `keeper`
server makes four tables in its `init` — `hosts` (`Protected`, read
concurrency, `Table String Host`), `counts` (`Public`), `dicts` (`Public`,
`Table Int (Dict String Int)`), and two unnamed ones, `Protected` and
`Private`, which it hands out in a call's reply. The driver, a process that
owns none of them:

- sees the keeper as `hosts`' owner, and reads its row with `ets:lookup` as
  `{<<"a">>, #{name => <<"alpha">>, port => 4000}}`;
- reads it from Geng through `named` and `get`, and asks for it as a `String`,
  which is a boundary crash at *Beam.Table.get's value*;
- adds the ports with `foldl`; writes `hosts` from Geng and is told a
  `Protected` table is written only by its owner;
- counts through `get` and `set`, claims a key with `setIfAbsent` twice (`True`,
  `False`), and removes it (`member` before and after, `count`);
- writes a binary where `counts` holds an `Int`, and a three-element row,
  from Erlang, and reads each from Geng: a boundary crash, and the row crash;
- puts a `Dict` in `dicts` and gets it back, and sees the row as a map;
- is told `NameTaken` for `hosts` and `NotAName` for 256 characters, and
  `Nothing` for a name that was never an atom, which still is not one;
- is handed the unnamed tables in a reply, reads the `Protected` one and is
  refused the `Private` one;
- kills the keeper: the supervisor's restart makes `hosts` and `counts` anew
  under their names (the names are free once the owner is gone), the old
  unnamed table's read is *the table has ended*, and `counts` starts again;
  after `application:stop`, `hosts` is gone.

### TT23.1 · What a checked read costs

D451 said every read is checked, *measured, with a believed form only if the
cost asks for one*. `bench/table/run.sh` times a Geng loop of `Table.get` on
a table of one row, best of five rounds, each in a fresh process, one
scheduler (`+S 1`); a *believed* row reads the same table typed as a `Handle`,
whose check is the identity, so the difference is the check. Three runs:

| read | ns per read |
|---|---|
| Erlang, `ets:lookup/2` | 19–20 |
| a Geng loop step with no read in it | 38 |
| `Int` | 234–253 |
| `Int`, believed | 295–310 |
| `Host` (a record of two fields) | 258–279 |
| `Host`, believed | 251–279 |
| `Dict String Int` of 10 | 1,166–1,180 |
| `Dict String Int` of 10, believed | 451–479 |
| `Dict String Int` of 100 | 21,540–21,758 |
| `Dict String Int` of 100, believed | 846–864 |
| `set` of an `Int` | 220–225 |
| `set` of a `Host` | 261–267 |

- **For a scalar and a record the check costs nothing measurable.** The
  checked `Int` read was the faster in all three runs; the believed one's
  check is `fun(V) -> V end`, so that is the build's layout, not a cost.
  The loop's numbers move by as much as 100 ns a read with where the heap
  settles: on the build after §TT24 the checked `Host` read was 300–329 ns
  and the believed one 190–202, the other way from the table above. So the
  checks are also timed alone (`bench/table/checkcost.erl`, a million
  calls, best of five, over an empty loop of 9 ns): the `Host` check the
  backend emits is 12 ns, `geng_in:string` 8 ns for five bytes and 34 for a
  hundred, since it asks `unicode:characters_to_binary` whether the binary
  is UTF-8, and `geng_in:int` nothing measurable.
- **What a read costs is the extern, not the check**: about 200 ns over a
  loop step, against ETS's 20. That is the task an extern call builds — the
  `Succeed` and `Fail` closures, `geng_rt:extern`'s binding, the `Task.map`
  and `Maybe.map` over the answer, and the check of the extern's own
  `Maybe Handle` — which is §TT16.4's list, and the next item's to take off
  (open-items, "Geng's speed on the BEAM"). A `set` costs the same.
- **A `Dict` value pays D425's build**: the map comes out of ETS as a copy
  (the believed rows, 450 and 850 ns) and is made a tree with the key type's
  comparator, about 70 ns an entry at 10 and 210 at 100, which is
  `m2-interop.md` §EI22's measurement (780 µs for 1,000) and every `Dict`
  crossing's cost, not the table's. A program that reads one key of a large
  `Dict` per request keeps the entries as the table's rows instead, which is
  what a table is for.

**So there is no believed form.** Nothing in the numbers asks for one: the
check is free where the value is small, and where it is not, the cost is the
`Dict`'s, which a believed read of a `Dict` could not skip either, since Geng's
`Dict` is a tree and the row holds a map.

---

## TT24 · Allocation off the call path

§TT19 left a client call at 508 ns and 128 words, and D449 at 523–537 ns
and 120, against Erlang's 192 ns and 8 words; a server call is 133 ns and
58 words against Erlang's 8 and 6. D448 said the way down was the words, since where
the default heap settles decides how often a caller collects (§TT18.1), and
§TT23.1 found the same cost under every `erlang` row: a `Table.get` was about
200 ns over a task step. This section prices what is left on the path, one
patch at a time as §TT16.3 did, and builds what pays.

### TT24.1 · Measured

On the build at `ffb1c76`, `call_loops` with collection held off
(`MIN_HEAP=100000`, `+S 1`, median of nine), the client is 513–545 ns in
five runs and 120 words, the server 129–133 ns and 58. Each patch is in
`bench/languages/micro/variants/`, against that build:

| patch | what it does | client words | server |
|---|---|---|---|
| `externnode` | an extern is a node, `{extern, Label, Start}`; a tree of one makes its `Succeed` and `Fail` itself, with no answer function, no function around the start function and no `extern_answer` wrapper on an answer given in its own process | 111 | — |
| `keepslot` | an answer taken from the slot stays there instead of `{done, Token}`, which answers a second answer as `done` did, since no later wait has the same token: one `put` a wait fewer | 114 | — |
| `erasereqs` | the request map is erased when its last request goes, rather than an empty map put back | 117 | — |
| `mapnode` | `Task.map` a node of its own, `{map, F, T}`, applied as the stack unwinds, instead of an `and_then` around a closure and a `succeed` | 114 | 55 words |
| `servercache` | `geng_server` finds its call callback and its reply walk once, at `init`, and keeps them in the process dictionary, instead of two `function_exported/3`s a call | — | 88–90 ns |
| all five | | 96 | 87–89 ns, 55 words |

Two things tried did not pay and are not kept:

- **Folding `(fun(W) -> fun(V) -> … end end)(Place)`**, the witness a
  reply's check is emitted as, into one closure: no word and no nanosecond,
  since `erlc` already folds a fun applied where it is made.
- **Keeping the soonest deadline** in the dictionary instead of finding it
  with `lists:min` on each wait: 123 words, three more, since every `put`
  of a new value stores a new tuple.

`servercache` first kept the two in the state map, 64 words, since
`handle_call` copies that map on every call; the process dictionary costs
nothing to read.

With collection held off the client's time barely moves, 490–524 ns with
all five in three runs against 513–545: the words are what is taken. What they buy shows
with the default heap, the benchmark's setting (`server_micro`, 100,000
calls, three runs each, µs per call):

| | Erlang → Geng server | Geng → Erlang | Geng → Geng |
|---|---|---|---|
| as built | 1.16–1.18 | 1.45–1.49 | 1.72–1.75 |
| all five | 1.11–1.14 | 1.30–1.44 | 1.56–1.66 |

Erlang's own call was 0.80–0.82 µs.

### TT24.2 · Built

`externnode`, `keepslot` and `erasereqs` in
`packages/beam-backend/runtime/geng_rt.erl`, and `servercache` in
`packages/beam/src/Ext/geng_server.erl`:

- **An extern is `{extern, Label, Start}`.** `one/5` makes the `Succeed` and
  `Fail`, each closed over the process, the token and the label, and an
  answer in this process goes to the slot, or is D447's report, or after
  escalation is delivered with its label as before. The scheduler (`step/4`)
  turns the node into the binding `extern/2` used to be, so a tree of
  several processes runs externs exactly as it did.
- **The slot keeps a taken answer** until the next answer given in the
  process or the tree's end, so it holds that value a little longer than it
  did; an answer that came as a message still leaves `{done, Token}`.
- **`geng_reqs` is erased when it empties.**
- **`geng_server` keeps its call callback and reply walk in
  `geng_server_call`.** A module's `handleCall/1` is kept as an external
  fun, so a new version of the module is the one called; a root that is
  only `handleCall/0` answers a fun of the module's current version, so that
  one is still asked for on each call. A spec's server keeps `Call(Place)`,
  so the place a boundary crash names is built once, not on every call.
  Casts and messages go the way they went; nothing here measured them.
  The gate caught one thing the patch had left: `callback/3`'s
  `handleCall` branch, dead once a call no longer goes through it, which
  `dialyzer` reported in every interop case until it was taken out.

**`mapnode` is not built.** `Task.map` is Geng code in `core`, and the only
ways to make it a node the runtime knows are a primitive of its own — the
whole of §TT21's checklist, both backends, the wire format — or an `erlang`
row in `core` that builds the runtime's node, which F1 rules out: an extern
never names the runtime (`geng_core_ext_rules.erl`). Six words of a call's
hundred is not worth either; it is priced here for when a profile asks.

`geng_rt_rules` has four rows more (70): an extern's failure, and an answer
from another process, in a tree of one; an extern answered again in its own
process after its wait ended, which the kept slot reports; and a request
that is answered leaves no entry behind it.

Measured on the build (`call_loops`, collection held off, two runs):

| | before (`ffb1c76`) | built |
|---|---|---|
| client, ns per call | 513–545 | 499–524 |
| client, words per call | 120 | 102 |
| server, ns per call | 129–133 | 93–95 |
| server, words per call | 58 | 58–62 |

and with the default heap (`server_micro`, three runs, µs per call):

| | before | built |
|---|---|---|
| Erlang → Geng server | 1.16–1.18 | 1.07–1.15 |
| Geng → Erlang | 1.45–1.49 | 1.21–1.28 |
| Geng → Geng | 1.72–1.75 | 1.42–1.49 |

The words the VM reports are its own and every process's, so a count moves
by three or four between runs of one build; the server's 58–62 is that.
`Table.get` of an `Int` (§TT23.1's loop, default heap, three runs) went from
234–253 ns to 193–212, and a `set` from 220–225 to 176–179, which is
`externnode`.

`bench/languages/run.sh`, two runs: `server_calls` 1.62–1.75× Erlang,
against 1.90× at §TT19 (Gleam 1.27×, Elixir 0.99×); `fib` 1.52–1.58×,
`map_sum` 0.75–0.78× and `word_count` 2.94–2.95×, where they were.

**What is left** is §TT16.4's list less these: the task a call builds
(`callWithin`'s closure and extern node, `Task.map`'s `and_then` and
closure, the caller's own `andThen`), the stack frames, the token and the
two answer closures, the request's monitor, message and map entry, and the
answer's tuples; on the server, the records `Beam.Server`'s API builds
(the callback's `{reply, state}`, `Server.call`'s `{next, reply}` around it)
and `geng_rt:run`'s. Each of those is a node or a closure a program's task
is made of, and taking more of them off is the Task representation itself,
which nothing measured here asks to change.

---

## TT25 · State migration across an upgrade — surveyed 2026-09-25

§TT6's survey. `bench/upgrade` builds an application, `keep`, at 0.1.0, and
four 0.2.0s of it, each a whole build (`build.sh`); `probe.erl` starts 0.1.0
in a node, drives it, and upgrades it to one of them with the steps a relup's
low-level script takes (load the changed modules, suspend, `code_change`,
resume, purge), by hand and one at a time, printing what the application does
after each. `run.sh` runs all nine probes into `results.txt`. No relup was
built: the steps are `release_handler_1`'s, not `release_handler` itself.

The application is a tree of two children:

- **`store`**, a `Beam.Server` from a spec, whose state is
  `{ count : Int, names : Dict String Int, scale : Int -> Int, rows : Table String Row }`:
  a number, a collection, a function made at `init`, and a named table of
  `Row = { count : Int }` it writes on each `Add`. `Get` answers
  `count + step`, `Apply n` answers `scale n`, `Look k` reads the table.
- **`ticker`**, a `Beam.Worker` whose task never ends: it writes a counter
  into a public table and sleeps 20 ms, recurring through a top-level `loop`.

| 0.2.0 | what changed |
|---|---|
| `logic` | `step` is 1000: logic only |
| `shape` | `Row` and the state gain a `total`; and a module `Migrate` (below) |
| `worker` | the ticker counts by two |
| `renumber` | the ticker reads its table before it writes it: a `Table.get` at a second type |

### TT25.1 · What an upgrade reloads

A build's `.beam` files differ from the last build's in every module, 37 of
37 here, because `compile_info` records the source's absolute path and each
variant is built in a directory of its own. Their code (`beam_lib:md5/1`,
which `geng_build` is already made of, §TT9) differs in few:

| 0.2.0 | modules whose code changed |
|---|---|
| `logic` | `app@Store` |
| `shape` | `app@Store`, `Beam.Table`, and `app@Migrate`, new |
| `worker` | `app@Ticker` |
| `renumber` | `app@Ticker`, `Beam.Table`, **and `app@Store`, whose source did not change** |

`Beam.Table` changes with `Row` because a specialization is compiled into the
module that defines the function (`'get$s0'`, `'set$s1'`), and `app@Store`
changes in `renumber` because a specialization's name is a counter over the
build: the ticker's new `Table.get` at `Int` took `get$s0`, and `Store`'s
`get` at `Row` became `get$s1`. So what an upgrade reloads is small, and a
relup that loads only it is possible, but which modules those are is decided
by the whole program, not by the source that changed.

### TT25.2 · Loading the new code without a restart takes the application down

OTP's upgrade for a change of logic is `load_module` of each changed module,
with the process state left alone, and it is what `rebar3`'s and relx's
appup generators write. Here it is, on `logic`:

| step | `store` | `ticker` |
|---|---|---|
| after the load, old code still there | `Get` answers 3: **v1's code** (`step` 0), state kept | ticks |
| `code:soft_purge(app@Store)` | answers `true`: purged | — |
| the next `Get` | **`badfun`**: the server crashes | — |
| its supervisor restarts it | `badfun` again, in `init` | — |
| | the tree's intensity (1 in 5 s) is spent, the tree stops, and `geng_app`'s (0) with it: **the application is not running** | gone with it |

Four things combine:

1. **A server from a spec never runs the new code.** `Server.spec` holds
   `handleCall` as `fun handleCall/1`, a local fun, which is bound to the
   version of `app@Store` that made it, wrapped in `Beam.Server`'s own
   closures, and `geng_server` keeps that in its process dictionary. A
   server a module names holds `fun Module:handleCall/1`, an external fun,
   and follows the new version, as §OA5 found.
2. **A soft purge does not see funs.** Since ERTS 9.0 `check_process_code`
   counts only direct references to old code, and a fun into it is "used
   after a purge … an exception" (`erlang:check_process_code/3`'s own
   documentation). OTP's `soft_purge` protects a process that is *running*
   old code, and every Geng server between callbacks runs `gen_server`'s.
3. **A supervisor keeps the tree it was started with.** `geng_supervisor`'s
   child specifications carry the spec, v1's funs, so the restart that
   follows the first `badfun` is a `badfun` in `init`, and so is every one
   after it.
4. **A kept value keeps v1's term** (D412): after the load
   `app@Store:spec()` answers exactly the term `persistent_term` held, and its
   call function is `badfun` after the purge; erased, it is computed by v2's
   code and works (`memo`). `geng_app:stop` erases them only because
   `restart_application` stops the application (§OA9).

So a change of one constant, upgraded the way OTP upgrades logic, stops the
application at its first restart after the purge. D438's
`restart_application` is the only upgrade that works today, and `geng
release` writes only that.

### TT25.3 · What else meets the new code

**A worker moves to it by itself.** On `worker`, the ticker counts by two
from the first step after the load and lives through the purge. Every call to
a top-level function is emitted qualified (`app@Ticker:loop(...)`, §TT12 left
local calls unbuilt), so the continuation that v1 made is used once, calls
v2's `loop`, and every closure after it is v2's: Erlang's rule for a loop
that makes a fully qualified call. What v2's `loop` is handed, though, is
v1's values, unchecked.

**Old code calls new code by name, and a name can mean another type.** While
v1's store is still running (§TT25.2's first row), its `Look` calls
`Beam.Table:'get$s0'`, which is now v2's:

| 0.2.0 | v1's `Look "a"`, after the load |
|---|---|
| `shape` | `{geng_boundary, <<"Beam.Table.get's value">>, #{count => 1}, <<"a record with the fields count, total">>}` |
| `renumber` | `{geng_boundary, <<"Beam.Table.get's value">>, #{count => 1}, <<"Int">>}` |

Both crash loudly because `Table.get` checks what it reads (D451). In
`renumber` the source of `Store` and its row type did not change at all:
v1's code reached v2's `get` at `Int` because the counter gave that name to
another instance. A specialization with no check in it, `Dict`'s `setHelp$s0`
at another key type, would run on the wrong type without saying so; that is
not measured.

**The table outlives the code, and says so.** A row v1 wrote is
`#{count => 1}`, D367's shape, and v2's read of it at the new `Row` is the
same crash, whoever runs it (`migrate shape` below). A message in a mailbox is
in the same shape and is checked at the receiver's type the same way; that
was not probed.

**Where the upgrade finds the processes.** `release_handler_1:get_supervised_procs/0`
lists the store as `[geng_server]`, the ticker as `[geng_worker]` and the
tree as `[geng_supervisor]`: every Geng server in a node is one module to OTP,
so `{update, geng_server, {advanced, Extra}}` suspends and changes all of them
at once. And **`geng_server` has no `code_change/3`**, which `gen_server`
calls without asking whether it is exported (OTP 27's `gen_statem` does the
same with `code_change/4`, read from its source and not probed, and
`geng_statem` has none): `sys:change_code` answers
`{error, {'EXIT', {undef, …}}}`, which inside a relup is past the point of no
return, where `release_handler` restarts the node on the old release
(`upgrades.md` §3).

### TT25.4 · A code change done by hand

What a `geng_server:code_change` would have to do, done inside the suspended
server with `sys:replace_state` after the load: erase the changed modules'
kept values, take the spec again from v2's code, find the call function again
into the process dictionary, and give the state a `total` for `shape`.

| | `logic` | `shape` |
|---|---|---|
| after the change, old code still there | `Get` 1003, `Add` 4: **v2's code on v1's state**, the table's rows read | `Get` 3, and `Look "a"` the boundary crash above: v1's rows at v2's `Row` |
| after the purge | `Get` 1004; **`Apply 5` is `badfun`**, and the restarts take the application down as in §TT25.2 | the application already down |

So the server can live through the upgrade with its state, as far as its own
code is concerned; what stops it is v1's values: the function in the state,
the rows in the table, and, through the supervisor's retained specification,
the spec.

### TT25.5 · How v2 reads v1's state

The state of a server is Geng's own representation, never walked (D407).
`shape`'s `Migrate` declares v1's state again in v2, less its function, and
exposes a root that takes it, so D401's check is what reads v1's term:

```gren
type alias V1 =
    { count : Int
    , names : Dict String Int
    , rows : Table String { count : Int }
    }

fromV1 : V1 -> Int
```

| handed to `app@Migrate:fromV1/1` | answer |
|---|---|
| v1's state, as the server holds it | `{geng_boundary, <<"Migrate.fromV1, argument 1">>, {rBNode_gren_builtin, black, <<"b">>, …}, <<"Dict, which is a map">>}` |
| the same, its `Dict` made the map an `Outbound` walk makes | `6` |

Inside Geng a record is already D367's map, a constructor its tuple (D443's
flat one included) and a table `{table, Ref}`, so the check reads all of them
as they are, and it keeps only the fields it declares: v1's `scale` was in the
map and is not in what the root received. The one thing that differs is the
collection: inside Geng a `Dict` is `core`'s red-black tree of
`rBNode_gren_builtin` tuples, and D367's `Dict` is an Erlang map. And a
function cannot be declared at all, since no check can hold one.

### TT25.6 · What a state-keeping upgrade would be

From the above, an upgrade that keeps a server's state is five pieces, and
only the fourth is the compiler's:

1. **The appup**, written by `geng release` from the two builds it already
   has side by side (D438): `load_module` for each module whose code changed,
   `add_module` and `delete_module`, the kept values of changed modules
   erased, `{update, geng_server, {advanced, _}}` and `geng_statem`'s, and
   `{update, geng_supervisor, supervisor}`.
2. **The runtime finds every retained value again from v2's roots**: a
   server's spec from the application's tree by the ids on the path to it, a
   supervisor's children the same way, and the process dictionary's call
   function. A value that no root reaches, a dynamic supervisor's children,
   cannot be found again.
3. **What is kept is decided per server, at release time.** Both builds are
   in hand, so `geng release` can compare each server's state type, by id,
   between them: the same type, with no function in it, is kept as it is;
   a changed one is migrated if the spec declares how, and otherwise that one
   server is restarted on v2's spec after the load, instead of the whole
   application.
4. **A migration reads v1's state at a declared v1 type**, as §TT25.5 did,
   with a check that reads a `Dict` or a `Set` as Geng's own tree and builds it
   again with v2's `Ord` (a key type's order can have changed), and refuses a
   declared type with a function in it. It is a `Task` in the server's own
   process, so it can rewrite the tables the server owns, whose rows a check at
   the old row type reads as they are.
5. **Specializations named by their type, not by a counter**, so that the
   same name is the same instance in both builds and a module whose source did
   not change does not change (`renumber`), and an old closure that calls an
   instance v2 no longer has gets `undef` instead of another type's code. This
   helps a `restart_application` upgrade too, whose window is short but not
   empty, and every distributed node pair D371 already asks to run one build.

**What it would not do:** a worker's loop is handed v1's values unchecked
(§TT25.3), a message sent at v1's type arrives at v2's and is a crash naming
it, and a dynamic supervisor's children have no root to be found from. Each
of these is what Erlang has too, except that Geng's checks make the second
loud.

### TT25.7 · For Gilbert

1. **Keep state across an upgrade at all**, or record `restart_application`
   (D438) as the answer to D440's item, as most Erlang and Elixir teams
   choose (`upgrades.md` §6)? *Leaning: build it, in §TT25.6's shape.* The
   measurement says most of it is the runtime finding values again, which a
   restart does for free and a state-keeping upgrade has to do by hand, and
   one compiler piece.
2. **Per server, at release time**: the same state type kept, a changed one
   migrated if declared and restarted if not? *Leaning yes.* The alternative,
   deciding at runtime by walking each state for funs of reloaded modules,
   finds the functions but not a record that grew a field.
3. **The migration's form**: `Server.withMigration : (old -> Task Never state) -> Spec state -> Spec state`,
   `old` checked as §TT25.5 does with collections read as Geng's trees and
   functions refused at compile time, and the same for `Beam.StateMachine`'s
   data? *Leaning yes.*
4. **Workers and dynamic children**: a worker whose code changed restarted
   by the upgrade, and a dynamic supervisor's children kept only when nothing
   of theirs is in reloaded code, else stopped, and that written down?
   *Leaning yes*, since neither has a root to be found again from.
5. **Specializations named by type** (§TT25.6's fifth), whatever the answer
   to the first? *Leaning yes, first*: it is the fork's specializer alone, and
   it changes what every upgrade and every pair of nodes risks.
6. **Until then**, a relup that `load_module`s a Geng application takes it
   down (§TT25.2). *Leaning*: give `geng_server` and `geng_statem` a
   `code_change` that answers an error saying so, so that an OTP-generated
   `update` fails and the node comes back on the old release, and say it in
   `Beam.Server`'s documentation beside "who starts it decides how it is
   upgraded". A bare `load_module` calls nothing and is not caught by it.

---

## TT26 · Gilbert's answers to §TT25.7, 2026-09-25

Gilbert took every leaning, and the sixth as rewritten below:

- **D452** (§TT25.7 Q1): **a server's state is kept across an upgrade**, in
  §TT25.6's shape: the appup `geng release` writes loads what changed and
  updates every Geng server, state machine and supervisor, and the runtime
  finds every retained value again from v2's roots. `restart_application`
  (D438) stays what a release is upgraded by until it is built.
- **D453** (Q2): **what is kept is decided per server, at release time**, from
  the two builds: the same state type, holding no function, is kept; a changed
  one is migrated when the spec declares how, and otherwise that one server is
  restarted on v2's spec.
- **D454** (Q3): **`Server.withMigration : (old -> Task Never state) -> Spec state -> Spec state`**,
  and the same for `Beam.StateMachine`'s data. `old` is read with a check at
  the declared type over Geng's own representation: a `Dict` or `Set` read as
  `core`'s tree and built again with v2's `Ord`, and a function in `old`
  refused at compile time.
- **D455** (Q4): **a worker whose code changed is restarted by the upgrade**,
  and **a dynamic supervisor's children are kept only when nothing of theirs is
  in reloaded code**, else stopped; both written down, since neither has a
  root to be found again from.
- **D456** (Q5): **a specialization is named by the instance it is, not by a
  counter over the build**, and it is built first: the same name is the same
  instance in every build, a module whose source did not change does not
  change, and old code that calls an instance the new build lacks gets `undef`
  rather than another type's code.
- **D457** (Q6, as §TT25's follow-up rewrote it): the `update` case already
  fails safe — `geng_server` has no `code_change/3`, `sys:change_code`
  answers `undef`, and `release_handler` restarts the node on the old
  release — so what is added is **the reason**: `geng_server` and
  `geng_statem` get a `code_change` that answers an error saying a Geng
  application is upgraded by `geng release`, and `Beam.Server`'s and
  `Beam.StateMachine`'s documentation say that a `load_module` upgrade, which
  calls nothing, stops the application at its next restart (§TT25.2).
  D452 replaces the error with the migration when it is built.

Order: D457 now, since it is small; then D456; then D452–D455 together.

---

## TT27 · D457 and D456 built — 2026-09-25

### TT27.1 · D457: an `update` says why it is refused

`geng_server` exports `code_change/3` and `geng_statem` `code_change/4`, and
both answer `{error, {geng_upgrade, Why}}`, `Why` being

> a Geng application is not upgraded in place: its processes hold functions
> of the build that started them, which the new build's code cannot replace.
> Upgrade it with `geng release`, which restarts it on the new build (D438,
> D457)

which `sys:change_code` hands on as `{error, {error, {geng_upgrade, Why}}}`,
where it answered `{error, {'EXIT', {undef, …}}}` before (`bench/upgrade`'s
`migrate` probes). The failure is where it was, past a relup's point of no
return, and the node comes back on the old release; only the log says more.
`interop/otp-tree` and `interop/otp-state-machine` suspend their server and
their machine, ask for the change, resume them and call them again, so the
gate holds both the answer and that the process goes on as it was.
`Beam.Server`'s documentation says to upgrade with `geng release`, what an
`update` meets and what a bare `load_module` does (§TT25.2);
`Beam.StateMachine`'s says its upgrade is a server's.

### TT27.2 · D456: a copy is named by its instance

`Core.Pass.Specialize.assign` names a top-level copy `$s` and the first eight
hex digits of a 64-bit FNV-1a (`Gren.Fingerprint`, D97) over its key: the
generic binding's package, module and name, then each witness, an instance
table by its package, module and name with its own witnesses after it, a
built record witness by its type, every part length-prefixed and tagged by
shape. Two keys of one binding that agree in eight digits give that
binding's whole group all sixteen. A local copy (§G55) keeps its position,
since it is a variable of one function body and nothing outside it names it.
`PassSpecializeSpec` finds a copy by what calls it instead of by `$s0`, and
has two tests more: the same instantiation is named the same with or without
another beside it, and a name is eight hex digits.

`bench/upgrade` again, built by the new compiler:

| 0.2.0 | modules whose code changed, before | after |
|---|---|---|
| `logic` | `app@Store` | the same |
| `shape` | `app@Store`, `Beam.Table` | the same |
| `worker` | `app@Ticker` | the same |
| `renumber` | `app@Ticker`, `Beam.Table`, `app@Store` | **`app@Ticker`, `Beam.Table`** |

and what v1's code met while it was still running:

| 0.2.0 | v1's `Look "a"` after the load, before | after |
|---|---|---|
| `renumber` | a boundary crash reading the row at `Int` | **`1`**: `get$s0187c59d` is the same `get` in both builds, and the whole upgrade goes through the purge with the store and the ticker alive |
| `shape` | a boundary crash reading the row at the new `Row` | **`undef`** of `get$s0187c59d`: the new build has no `get` at the old `Row` |

`core-golden` re-recorded 65 `.core` goldens and the digests, and every line
of them that moved is a rename: with each `$s` suffix blotted out, the 1,590
lines taken out and the 1,590 put in are the same lines. A copy's name is
seven characters longer than `$s0` was: `setHelp$s373c4baf` in `keep`. Over
the Erlang the gate run's builds left in `.harness-work`, 41 distinct copies,
the longest is `$i$Inspect$Result$inspect$s131ae4ff`, 35 characters of
D385's 255, and no binding's group needed sixteen digits.

`wire`'s report counts distinct modules, and the corpus has **328 distinct
post-pass modules where it had 458**: with names by position, a module of
`core` specialized for two programs was two modules whenever their
instantiations sorted differently, and with names by instance it is one
whenever the instantiations that are its own are the same. Its node counts
fall with it, and `COVERAGE.txt` is recorded again. All ten gates hold
(`beam` after `otp-tree`'s and `otp-state-machine`'s new lines were
recorded).

---

## TT28 · D452–D455's design, and what building them changed (D458)

### TT28.1 · D458: what is kept is decided at the upgrade, by the check itself

D453 said a server's state type would be compared between the two builds when
`geng release` writes the appup. Written out, it has no key to compare by: a
server's id is a `String` a program computes when it builds its tree, and a
`Spec` value does not say which binding made it, so a release knows neither
build's servers without running both trees, and would then need each spec to
carry its type's fingerprint anyway. And equal types are the wrong question:
a v2 whose state type only gained a constructor v1 never built can keep every
v1 state there is, and a fingerprint says it changed.

**D458** (amends D453 and D454's refusal of functions): a spec carries a check
of its state type, and the upgrade asks it:

- `Server.spec` and `StateMachine.spec` take `Migrate state` (and a machine's
  `Migrate data`), a class the compiler supplies at every type, as it does
  `Inbound` (D422) and `Outbound` (D428). Its check is `Inbound`'s walk over
  **Geng's own representation**: a record kept to its declared fields, a
  constructor to its arity, an `Array` element by element, and a `Dict` or a
  `Set` read as `core`'s tree and built again under v2's comparator (§TT25.5).
  A function or a `Task` passes it only when the upgrade reloads none of its
  code: a function of a reloaded module is `badfun` once the old code is
  purged (§TT25.4), and one of a module the upgrade leaves alone is not.
  Without that, a server holding a function would be restarted by every
  upgrade, its own code changed or not.
- `geng_server:code_change` finds the server's spec again in v2's tree by its
  id and runs v2's check over v1's state. **It reads: kept**, as the check
  rebuilt it. **It does not, and the spec says `withMigration`: migrated**,
  v1's state read by `Migrate old` and handed to the task. **Neither:
  restarted** on v2's spec once every process has been changed.
- Each outcome is logged, a `notice` in `[geng]` naming the server and what
  happened to its state, so the operator reads what the upgrade did.

A function in `old` is judged where the check meets it, at the upgrade, and
not refused by the compiler: the class has to hold at every type, since
`Server.spec` asks it of every state, a state with a function in it included.

### TT28.2 · The pieces

1. **`core`**: `Migrate`, a class of one method, `migrate : String -> Handle -> a`,
   and its row `check`, as `Inbound` is.
2. **The fork**: `Type.Resolve` supplies it at every type; `Core.Lower`
   builds its table; `Generate.CoreJS` answers the row, which JavaScript never
   calls since no `js` program is upgraded.
3. **The backend** (`Geng.Beam.Inbound`): the check generated in a second
   mode, `'$mig$N'`, whose `Dict` and `Set` are trees and whose function and
   `Task` fail; `geng_in` gets the tree readers.
   *Amended 2026-11-23 (review-2026-11-21 E3): its `String` is
   `geng_in:string_kept`, which takes D608's two parts too, made one binary
   and checked as one from Erlang is. `geng_in:string` refused them, so a
   server whose state held a string of 64 bytes or more built by prepending
   was restarted, its state dropped, at every upgrade. Held by
   `geng_prim_rules`' row for it at every split of the two-part text; no
   release was built to see the upgrade itself.*
4. **The `beam` package**: `Server.spec` and `StateMachine.spec` take the
   constraint and carry the check in the spec; `withMigration` on both.
   `geng_server` and `geng_statem`'s `code_change` do §TT28.1; a module-based
   server has no spec and keeps its state unchecked, as §OA5 found it does.
   `geng_supervisor` finds its tree again from the application's root when it
   starts and when its code is changed, so its children's specifications are
   v2's (§TT25.2's third finding). `geng_upgrade`, a new row module: erasing
   the reloaded modules' kept values (§TT25.2's fourth), restarting what
   `code_change` could not keep, restarting a worker whose task holds a
   function of a reloaded module (D455), and stopping a dynamic child that
   does.
5. **`geng release`**: the appup, in low-level instructions so that every Geng
   process is suspended before the first module is loaded (§TT25.3's window):
   load the changed modules' code, suspend `geng_server`, `geng_statem`,
   `geng_worker` and `geng_supervisor`, load, erase the kept values, change the
   supervisors' code and then the servers' and machines', resume, restart
   what was not kept, purge.

---

## TT29 · D452–D455 built: an upgrade that keeps state — 2026-09-25

§TT28's five pieces, as built:

- **`core`**: `Migrate` (`src/Migrate.geng`), one method,
  `migrate : String -> Handle -> a`, and its row `check`, whose `erlang`
  implementation (`geng_core_migrate`) only raises and whose `js` one answers
  the term.
- **The fork**: `Type.Resolve` supplies `Migrate` at every type, a function
  type included, as `FromMigrate`; `Core.Lower.Expression` builds
  `{ migrate = Migrate.check h1 … hn }`; `Generate.CoreJS` answers the row;
  and `Canonicalize.Module` exempts `Migrate.check` from D421's refusal of an
  `erlang` extern answering a type variable, as it does `Inbound.check`.
- **The backend**: `Geng.Beam.Inbound` makes a check in a second mode,
  `migrating`, whose functions are `'$mig$N'`: a `Dict` or `Set` goes to
  `geng_in:dict_kept`/`set_kept`, which read `core`'s tree and build it again
  under the key type's comparator, and a function or `Task` to
  `geng_in:fun_kept`/`task_kept`, which keep it only when none of its code is
  in the process dictionary's `geng_reloaded`. `Emit` keys a check by type and
  mode.
- **The `beam` package**: `Server.spec` takes `Migrate state` and carries
  `keep` and `migration` in the spec; `Server.withMigration`; the same on
  `StateMachine`, over the record `{ data, state }`. `geng_server` and
  `geng_statem` do §TT28.1 in `code_change`; `geng_supervisor` finds its tree
  again by the path of ids from the root, which a nested tree's start
  arguments now carry; `geng_upgrade` is `prepare`, `forget`, `finish`, and
  what `code_change` asks. A server whose state was not kept is restarted by
  `finish` through its supervisor, after every `code_change`, so it starts on
  the new spec the supervisor's own `code_change` gave it.
- **`geng release`** writes, from each earlier version the directory holds,
  the low-level script of §TT28.2's fifth item when the new build has
  `geng_upgrade`, and `restart_application` when it does not; down is
  `restart_application`. The modules it loads are those whose code
  (`beam_lib:md5`) changed or is new, and those gone are removed.

**Two things building found**, each changed before it was measured:

1. **`forget` erases every kept value of the application**, not only the
   reloaded modules'. `Tree.supervisor` is a kept value of a module the
   upgrade leaves alone, and it holds each server's spec, so with only the
   reloaded modules' values erased the tree the upgrade walked was the old
   one, and `counts` went on calling the old `handleCall` until the purge
   made it `badfun`.
2. **A function in a state is kept when the upgrade reloads none of its
   code** (§TT28.1 says so now). Refused outright, `bench/upgrade`'s `store`,
   whose state holds a function `Store` made, was restarted by an upgrade that
   changed only `Counts`.

### TT29.1 · Measured: five releases of one running deployment

`bench/upgrade/release.sh` releases `keep` at 0.1.0 with `geng release`,
starts it with `bin/keep daemon`, drives it, and upgrades the running
deployment with `bin/keep upgrade` four times. The tree is `store` (whose
state holds a function and a table), `counts` (a count and a `Dict`),
`ticker` (a worker), `toggle` (a state machine) and `pool` (a dynamic
supervisor, given `extra`, a server with `Counts`' spec, and `quiet`, a
machine with `Toggle`'s):

| upgrade to | what changed | `counts` | `store` | `toggle` | others |
|---|---|---|---|---|---|
| 0.2.0 | `Counts`' logic | **kept**: `get` 3 → 1003, same process | kept | kept | `extra` **stopped**, its spec holding reloaded code; `quiet` kept |
| 0.3.0 | `Counts`' state gains `total`, with `withMigration` | **migrated**: `get` 1300, `total` made as 100 × 3 | kept | kept | |
| 0.4.0 | `Counts`' `names` is `seen`, no migration | **restarted**: a new process, `get` 1000, `size` 0 | kept | kept | |
| 0.5.0 | `Store`'s logic, the ticker's step | kept | **restarted**: its function's code was reloaded; its table made again | kept | `ticker` **restarted**, its task changed |

and each outcome is a line in the node's log, as `release_handler` left it:

```
the server counts's state after the upgrade: kept
the child extra after the upgrade: stopped, the new tree drops it or it held reloaded code
the server counts's state after the upgrade: migrated
the server counts's state after the upgrade: restarted: the new type admits a record with the fields count, seen, total
the server store's state after the upgrade: restarted: the new type admits a function whose code the upgrade reloads
the child ticker after the upgrade: restarted, its code changed
```

`release_handler` ends with 0.5.0 permanent and the four before it old.

### TT29.2 · D441's lines were never written, and are now

The first run of `release.sh` logged nothing, and the reason is older than
this section: **OTP's default handler has `filter_default => stop`**, and
logs only an event with no domain or one under `[otp, sasl]`. Every `Log`
line (D441) and `geng_nodes`' build mismatch (§TT9) is in `[geng]`, so on a
node with the default handler none of them was ever written;
`interop/log` did not see it because it captures events with a handler of
its own. `geng_rt:logger_geng/0` adds a filter to the default handler that
lets `[geng]` and every domain under it through, and both ways a Geng program
starts call it: `geng_app:start/2` for an application, and `run_main/3` for
the escript and `erl -s geng_main`. A release whose `sys.config` has no
`default` handler is left alone.

### TT29.3 · The gate

`beam.py`'s release check upgrades `interop/otp-tree`'s deployment from 0.1.0
to 0.2.0, the same sources, and now holds the store to **the same process
with its state** (`get` 5) where it held it to a new one with a fresh state.
`interop/otp-tree` and `interop/otp-state-machine` hold the refusal of an
`update` that is not `geng release`'s, whose words changed.
`core-golden`'s digests gain `core.Migrate`; `dialyzer` holds prim-coverage to
668 specs, where it held 663. One `geng_rt_rules` row, a tree `sys` is asked
about three times while it waits, gave the tree 30 ms, and under all ten
gates at once the tree had finished before `sys:suspend` reached it; it
waits 300 ms now, which no load here reaches. All ten gates hold.

---

## TT30 · Testing on the BEAM — surveyed 2026-09-25

§TT7's survey. `bench/beam-test` holds it: `prepare.py` derives from the
vendored packages a `beam` copy of each pure suite `harness/suites.py` runs on
node, and of the two packages it needs changed, and `run.sh` builds and runs
each, the process-aware probe (`probe/`) and the same questions put to ExUnit
(`exunit/`), into `results.txt`. What the survey added to the packages is two
Erlang files (`ext/`) and a stand-in for `Test.Runner.Node` (`runner/`),
sixty lines on `Beam` and `Console`.

**Every build and every run in it is under a memory cap**, and §TT30.2 is
why: the survey's first run of `gren-lang/test`'s own suite on the BEAM was
not capped, grew to 54 GB and was killed by the kernel with the session that
ran it (2026-09-25, 08:13).

### TT30.1 · What `gren-lang/test` needs of a platform, and the suites that run

`gren-lang/test` is Geng except **one extern, `Test.Runner.runThunkWith`**,
which runs a test's thunk and answers what it threw; it has only a `js` row, so
a `beam` build of any suite is refused (`EXTERNS DO NOT SERVE THE TARGET`).
`ext/geng_test.erl` is its `erlang` row: `try`, with a `geng_todo` answered as
`Debug.todo`'s place and message and anything else as Erlang prints it. The
node runner, `Test.Runner.Node`, needs the clock (the seed), stdout and
stderr, the exit status, and `Terminal.describe` for colour; `beam` has all
but `Terminal`, which is the `node` package's, and the stand-in writes
without colour.

With that, every suite `suites.py` runs whose code is not node's passes on
the BEAM with its node count:

| suite | node | BEAM, tests in the runner's process | BEAM, a process each (64 MB) |
|---|---|---|---|
| `core` | 806, 0.23 s | 806, 0.64 s | 806, 0.72 s |
| `compiler-common` | 424, 0.33 s | 424, 1.91 s | 424, 1.97 s |
| `url` | 105, 0.07 s | 105, 0.14 s | |
| `diff` | 10, 0.06 s | 10, 0.14 s | |
| `test` `SeedTestsMain` | 1 | 1, 0.13 s | |
| `test` `TestsMain` | 382, 5.07 s | **killed at the 3 GB cap after 2.89 s** | 381 and 1 (§TT30.2), 12.68 s |

The times are the whole process, the BEAM's start (about 0.14 s, `diff`'s
whole run) included. `url` needed `erlang` rows for its two externs,
`percentEncode` and `percentDecode`, which are JavaScript's
`encodeURIComponent` and `decodeURIComponent` (`ext/geng_url.erl`, twenty
lines); `core`, `compiler-common` and `diff` needed nothing. `compiler-common`,
the parser, is the one whose time is not the start: 6× node's.

What does not run is what is node's, and the table's split is by what the
suite or its runner imports, not by what is tested:

- `node`, the six `node-*` suites, `compiler-node`, `compiler-node-cli`,
  `argparse`, `format-cli`, `toml-conformance`: node's platform is what they
  test, or they drive child processes and files.
- `unit-node`, `bignum`, `civil-time` and `toml` run on `gren-unit-node`, which
  imports `Node`, `FileSystem`, `Terminal` and `gren-argparse`. The three
  libraries under test are `runtime = "any"`; **only the runner ties them to
  node**, and `toml`'s fixtures, which its suite reads from files.
- `effectful-tests` and `core-integration` run on
  `blaix/gren-effectful-tests`, whose `run` takes a `Node.Environment` and
  which colours with `Terminal`. `prepare.py` ports it in three edits (no
  environment, `Console`, `Beam.setExitCode`); §TT30.4 runs on the port.
  `core-integration`'s own tests use `Crypto` and `Node` and were not built.

### TT30.2 · A test that recurses without end takes the machine

`gren-lang/test`'s suite has a test that throws, `RunnerTests`' "when a test
raises an exception, it is turned into a failure". Since `Debug.todo` did not
throw on Geng (`m1b-extern.md` §H18.4), the fork's edit makes it throw "the
way any program can: by running out of stack", with a recursion that is not a
tail call, and expects node's `RangeError: Maximum call stack size exceeded`.
**A BEAM process has no stack limit**: its stack is in its heap, which grows
until the node cannot allocate. Run in the runner's process, the suite reached
the 3 GB cap in under 3 s; uncapped, 54 GB. With that one test taken out,
`RunnerTests`' other nine pass in 0.15 s at 80 MB.

This is the BEAM's, not Geng's. ExUnit does the same (`exunit/runaway_test.exs`,
the same recursion given a base case it never reaches; without one it ran
for 85 s at a steady 97 MB, as a loop would): **the 3 GB cap in 2.46 s**. Neither
ExUnit, EUnit nor Common Test sets `max_heap_size` anywhere in their sources.

`ext/geng_test.erl` with `GENG_TEST_MAX_MB` set runs each thunk in a process
of its own, spawned with `max_heap_size` and `kill => true`, and answers a
killed one as a failure that says so. It costs `core` 0.64 → 0.72 s for 806
processes and `compiler-common` 1.91 → 1.97 s, and the runaway test is a
failure where it was the machine:

| limit | `TestsMain` | peak RSS | what fails |
|---|---|---|---|
| none | killed | 3 GB (the cap) | the node |
| 64 MB | 381 pass, 1 fails, 12.68 s | 393 MB | the runaway test, on its message: ours, not `RangeError` |
| 8 MB | 378 pass, 4 fail, 1.02 s | 122 MB | the runaway test, and three of `ShrinkingChallengeTests`' (`large union list`, `lengthArray`, `deletion`), which need more |

So the limit has to be generous, and a suite has to be able to raise it. The
peak is about six times the limit because the limit is checked at a garbage
collection and a collection copies.

### TT30.3 · What the runner is on the BEAM

A `beam` build writes an escript and an `.otp` tree holding the `.app`
(D384, D433). They differ in what runs before `main`: **the escript's
`geng_main` runs `main` and nothing else; `geng_app` starts the application's
tree first** (D436, `m2-otp-app.md` §OA11). So a test program whose tests use
the application's tree passes or fails by how it is started (§TT30.4's first
row). The three shapes a runner could have:

| | the tree | what `mix test`/`gleam test` do | cost |
|---|---|---|---|
| the escript, a `main` that runs the tests | not started | — | nothing new; a test of the tree starts it by hand |
| `geng test`: build the tests, start a node, start the application when the manifest names one, run the tests in it | started, once | `mix test` starts the application before the tests; `gleam test` runs `gleeunit`'s `main` over every `_test` module | a command, and a generated `main` |
| a release | started | neither | a release per test run |

### TT30.4 · Process-aware testing in Geng today

`probe/src/Main.geng` asks the questions ExUnit answers with `start_supervised`
and `assert_receive`, in the effectful port's `await`, against a tree of one
dynamic supervisor, `pool`, and a `Counter` server:

| probe | as the escript | as the application |
|---|---|---|
| start `c0` under `pool` | `Err NoSupervisor` | started |
| start `c1`, call it twice | the start fails | `2` |
| start `c1` again, in the next test | `Err NoSupervisor` | **`Err AlreadyStarted`**: the first test's server is still there |
| `callWithin 50` a call that takes 500 ms | | `TimedOut` |
| monitor `c3`, stop it, `Source.next` its `Down` under a 1 s deadline | | the `Down` arrives |
| `Debug.todo` in a test body | a failure with its place and message; the next test runs | the same |
| a call that crashes the server | | `Crashed "{geng_todo,<<\"TODO in module `Counter` on line 30\">>,<<\"the server crashes\">>}"` |
| a task under a 100 ms deadline that takes 5 s | "Task failed: the task failed" | the same |

And `probe/src/Hang.geng`, a passing test and then one `await` on a `Source`
nothing emits into, with no deadline: **the run never ends and writes
nothing**, not the passing test either, until `timeout` kills it.

What it finds:

1. **A test cannot own a process.** The only way Geng starts a server is
   `Supervisor.startChild` under a dynamic supervisor already running, and
   what a test starts outlives it. ExUnit's `start_supervised!` starts it
   under the test's own supervisor and stops it when the test ends; there,
   the second start of the same name passes.
2. **A test cannot receive what it is sent.** `main`'s process, and every
   process a runner would run a test in, drops what is not the runtime's
   (D404, D409), so there is no `assert_receive`: a test can see a `Down`
   through a monitor's `Source`, and a server's messages only by being a
   server. ExUnit's `assert_receive` waits 100 ms by default (measured:
   104 ms).
3. **Nothing bounds a test's time.** `Task.race` with `Process.sleep` is a
   deadline (`within` in the probe) and `Client.callWithin` is one for a call,
   but a task that never ends ends the run, and the effectful runner, which
   runs every `await` before it reports anything, loses every result with it.
   ExUnit fails a test after 60 s (measured: its configuration, and a hung
   test at `timeout: 1000` failed at 1.0 s with the run going on), EUnit after
   5 s (`eunit_internal.hrl`'s `DEFAULT_TEST_TIMEOUT`), Common Test after
   30 minutes (`ct_framework.erl`'s default `timetrap`).
4. **A failed task says nothing.** The effectful `await` answers every error
   as "the task failed", since its error type has no `Inspect`, and so the
   deadline's own `"deadline"` is not shown either. The probe wraps a task in
   `Result` to see its error (`result`), which is how the `NoSupervisor` row
   was found.
5. **A crash reason is Erlang's.** A server's crash reaches the caller as
   `Crashed` with the reason as Erlang prints it; the same `Debug.todo` in a
   test body is shown as its place and message.
6. **OTP's reports share the output.** The application run wrote six
   supervisor, error and crash reports into the test output, about the two
   servers the probe stopped and crashed.

ExUnit runs each test in a process of its own (measured: a different pid per
test), which is what makes a test's `start_supervised`, its mailbox and its
timeout its own. The survey's per-test process (§TT30.2) is that process.

### TT30.5 · Found on the way

*The first two fixed in §TT37.*

- **`GENG_DEP_ERRORS=1` shows nothing for a package whose module imports one
  the platform lacks.** The effectful port's `import Terminal` on `beam` was
  reported as `PROBLEM BUILDING DEPENDENCIES` with the reason empty, and the
  package named as version 1.0.0 where its manifest says 6.0.0; built by
  itself, the package said `You are trying to import a Terminal module`.
- **`erlc` warns about emitted code**, "a term is constructed, but never used"
  (two in `core`'s suite, four in `compiler-common`'s, eight in `test`'s),
  at a Geng file's name and a position no line of it has
  (`FloatWithinTests.geng:21:307`, where line 21 is 118 characters). §BM28
  fixed the same warning once, for `let rec` groups; what emits this one, and
  where its position comes from, was not looked into.
- **A package summary of 80 characters or more crashes the build** with a
  Haskell `DecodeProblem` that prints the whole build's input, every source
  in it (4 MB, for the survey's runner): the front end sends the outline to
  the backend without checking the length its decoder holds it to. Known
  upstream, `gren-lang/compiler#380`; the fork inherits it.
- **`Terminal` is the `node` package's**, and `beam` has nothing like it, so
  a runner on the BEAM cannot ask whether its output is a terminal with
  colour.

### TT30.6 · For Gilbert

1. **The ported suites run on the BEAM, as a gate.** `suites.py` gains a
   `beam` run of `core`, `test`, `compiler-common`, `url` and `diff`, each
   held to its node count, with `runThunkWith`'s and `url`'s `erlang` rows
   landed in the packages? *Leaning yes, first*: it is §TT30.1 as it stands,
   and it would have found `url`'s missing rows.
2. **A test's thunk runs in a process of its own with a heap limit** on the
   BEAM, in `runThunkWith`'s row, the limit generous by default and settable
   per suite? *Leaning yes, at 256 MB*: four times what the largest test
   measured here needs, and a runaway is a failure instead of the machine.
   The fork's "catching exceptions" test then expects a failure that says the
   test threw, not node's words.
3. **The runner is `geng test`**: build the project's tests for its target,
   and on the BEAM run them in a node that has started the application when
   the manifest names one, as `mix test` does? *Leaning yes.* The escript
   runs `main` without the tree (§TT30.3), and a release per run is what
   neither Elixir nor Gleam asks of a test. The suites' own `main`s keep
   working on node meanwhile.
4. **A test owns processes, and receives**: in the `beam` package, a test's
   process is given a supervisor that what it starts is stopped with at the
   test's end (`start_supervised`), and a mailbox checked against a declared
   type that the test reads with a deadline (`assert_receive`)? *Leaning yes,
   for the test's process only*: D409 keeps `main`'s mailbox closed so that
   nothing piles up where nothing reads, and a test that asks for its mailbox
   is reading it.
5. **Task tests** are effectful's `await`, changed three ways: an error shown
   (`Inspect` on it), every test under a deadline (60 s by default, as
   ExUnit), and each result reported when its test ends rather than after
   every task has run? *Leaning yes*, with `gren-unit-node`'s fixtures (a
   suite's set-up and tear-down tasks) as the shape for a server shared by a
   suite's tests.

Steps, in order: the two rows and the `beam` axis of `suites.py` (1); the
per-test process (2); `geng test` (3); the test's own processes and mailbox
(4) and task tests (5), which are one package over `gren-lang/test`'s runner.
§TT30.5's first two items are defects to fix whatever the answers are.

---

## TT31 · Gilbert's answers to §TT30.6, 2026-09-25

Gilbert took every leaning:

- **D459** (§TT30.6 Q1): **the ported suites run on the BEAM as a gate.**
  `suites.py` gains a `beam` run of `core`, `test`, `compiler-common`, `url`
  and `diff`, each held to its node count, and the `erlang` rows the survey
  wrote land in their packages: `runThunkWith`'s in `gren-lang/test`, `url`'s
  two in `packages/url`. It is built first.
- **D460** (Q2): **on the BEAM a test's thunk runs in a process of its own
  with a heap limit**, in `runThunkWith`'s row: 256 MB unless the suite's
  runner says otherwise, and a test that passes it fails, saying so. The
  fork's "catching exceptions" test expects a failure that says the test
  threw, in any words.
- **D461** (Q3): **the runner is `geng test`**: it builds a project's tests
  for its target and runs them, and on the BEAM in a node that has started the
  application first when the manifest names one, as `mix test` does. The
  suites' own `main`s keep working on node meanwhile.
- **D462** (Q4): **a test owns processes and receives**, on the BEAM: what a
  test starts is started under a supervisor of the test's own and stopped when
  the test ends (`start_supervised`), and the test's process has a mailbox
  checked against a declared type that the test reads with a deadline
  (`assert_receive`). Only the test's process: D409 stands for `main`.
- **D463** (Q5): **task tests are effectful's `await`, changed three ways**:
  its error is shown (`Inspect`), every test is under a deadline, 60 s unless
  it says otherwise, and each result is reported when its test ends; with
  `gren-unit-node`'s suite set-up and tear-down as the shape for a server a
  suite's tests share.

Order: D459, then D460, then D461; D462 and D463 are one package over
`gren-lang/test`'s runner, designed in a section of their own before they are
built, as §TT30's fifth question asks of their shape. §TT30.5's first two
items, `GENG_DEP_ERRORS`' empty reason and the `erlc` warnings, are defects to
fix alongside.

---

## TT32 · D459 and D460 built: the suites on the BEAM — 2026-09-25

Built together, since `gren-lang/test`'s own suite cannot run on the BEAM
without D460: its runaway test would take the machine (§TT30.2).

**The rows.** `gren-lang/test`'s `runThunkWith` has an `erlang` row,
`geng_test:run_thunk_with/4` (`src/Ext/geng_test.erl`, in the fork): the thunk
runs in a process spawned with `max_heap_size` and `kill => true`, its answer
comes back as the process's exit reason, and a process killed at its limit
is the failure "the test's process passed its heap limit of N MB". The limit
is 256 MB unless `geng_test_heap_limit` in `persistent_term` says otherwise.
`url`'s `percentEncode` and `percentDecodeWith` have `erlang` rows
(`packages/url/src/Ext/geng_url.erl`), checked against node's
`encodeURIComponent` and `decodeURIComponent` on seven edge cases (a sign
after `%`, an overlong NUL, an encoded surrogate, half a character,
lower-case hex, a trailing `%`, a code point past U+10FFFF): all refused as
JavaScript refuses them, and lower-case hex read. The survey's version read
`%+1` as 1, since `binary_to_integer` takes a sign; this one checks each hex
digit.

**The runner.** `packages/test-runner-beam`, `github.com/geng-language/test-runner-beam`,
exposes `Test.Runner.Beam`: `run` and `runWithOptions`, whose `Options` are
`test-runner-node`'s with a `heapLimit` in megabytes, which it puts where
`runThunkWith`'s row reads it. It writes `Test.Runner.String`'s summary as
`test-runner-node` does, to stdout on a pass and to stderr with status 1 on a
failure, without colour, since `beam` has no `Terminal`.

**The gate.** `suites.py` marks `core`, `test`, `compiler-common`, `url` and
`diff` `beam`, and runs each again as `NAME-beam`: its project derived into
`.harness-work/suites/NAME-beam/project` with `runtime` and `target` `beam`,
`node` and `test-runner-node` dropped, `beam` and `test-runner-beam` added, and
`harness/beam-runner/` among its source directories, whose `Test.Runner.Node`
is three lines handing the suite's tests to `Test.Runner.Beam`, so no suite's
`main` changed. Each escript runs in a `systemd-run` scope capped at 4 GB.

| suite | node | BEAM |
|---|---|---|
| `core` | 806 | 806 |
| `test` `TestsMain` | 382 | 382 |
| `test` `SeedTestsMain` | 1 | 1 |
| `compiler-common` | 424 | 424 |
| `url` | 105 | 105 |
| `diff` | 10 | 10 |

Two things the building found:

- **A `beam` build reads every module of its project**, where a node build
  reads what `main` imports: D414 and D436 root every project module that
  exposes a callback or a tree, and to know which do, each is parsed.
  `gren-lang/test`'s suite has `PerformanceRegressionTests.geng`, still Elm's
  syntax and imported by nothing ("intentionally uncaught failing tests"), so
  its node build never meets it and its `beam` build refuses it. `Suite` has
  `beam_skip`, and that suite's sources are copied without it.
- **A `beam` build writes no specializer report**: `GENG_SPECIALIZE_REPORT` is
  written by the Haskell link, and a `beam` build is linked by the Geng
  backend. A `NAME-beam` run is not held to one; the passes that specialize
  are the Core passes the suite's node run holds to its record.

The fork's "catching exceptions" test (D460) now asks that the failure say
the test threw, in any words: node's `RangeError` and the BEAM's heap limit
both do.

**The gates.** `suites` holds 28 suites where it held 23, the five new ones the
`NAME-beam` runs, and the node ones unchanged: `test`'s 382 still pass on node
with the loosened test. `core-golden`'s dependency digests move for
`url.Url` alone, whose two externs gained `erlang` rows, which a module's Core
records; nothing else moved, and `wire`'s size census grows by the same two
rows, 63 bytes. `fmt` found §TT30's probe sources, committed
unformatted, and they are formatted now. The other seven hold.

---

## TT33 · D461's design: `geng test`

*Built as written, §TT34.*

D461 says what `geng test` does: builds a project's tests for its target and
runs them, and on the BEAM in a node that has started the application first
when the manifest names one. What it leaves to here is what a project's tests
are, how the runner is chosen, and what runs.

**The tests are the project's modules that expose `tests`.** `geng test` with
module names runs those modules' `tests`; with none, every module of the
project's source directories whose `exposing` list names `tests`, which the
command finds by parsing each module's header alone, not by building, as
elm-test finds its tests and Gleam its `_test` functions. The header parser
is `compiler-common`'s `Compiler.Parse.Module.headerParser`, the first four
steps of its module parser exposed on their own. A module that exposes
`(..)` cannot say from its header whether it has a `tests`, so it is run only
when it is named.
Each must be a `Test`, and the build says so when one is not: a module that
exposes a `tests` of another type fails to build, naming it. A module whose
header does not parse is reported as the build would report it.

**The command writes the `main`.** It adds a module to the build, not to the
project: `GengTest`, a name the command refuses to run in a project that has a
module of that name, in the resolution's `rootSources` beside the project's own,
so nothing is written into the project's source directories:

```geng
module GengTest exposing (main)

import A
import B
import Test
import Test.Runner.Beam

main =
    Test.Runner.Beam.run (Test.concat [ A.tests, B.tests ])
```

**The runner is the target's**: `test-runner-node` on node and
`test-runner-beam` on the BEAM, which the project depends on, as it depends on
`test`. A project that does not is refused before the build, with the package
it is missing and the line that adds it. Nothing is added to the manifest by
the command, since no other command does that except `package install`, and
a project's dependencies stay what its manifest says.

**What runs.** The build goes to `.gren/test/`, as `geng run`'s goes to
`.gren/`. On node it is run with `node`, as `geng run` runs a program. On the
BEAM a project whose manifest names no `supervisor` runs the escript; one that
names a `supervisor` is started as the application, in a node of its own,
`erl -noshell -pa <output>.otp/ebin` with `application:ensure_all_started` of
its name, so `geng_app` starts the tree and then runs `GengTest.main` as the
application's `main`, and `init:stop/1` ends the node with the run's status
(D434). An application that does not start ends the command with the reason
`ensure_all_started` gives and status 1. `erl` is found as `escript` is (D390),
beside it, or `GENG_ERL`, or on `PATH`.

**The command's status is the run's**: 0 when every test passed, 1 when one
failed, and the build's own failure otherwise.

**What it does not do yet.** Tests live in the project's source directories,
and their dependencies (`test`, the runner) are the project's. For an
application that is its build's dependencies too, and on the BEAM its test
modules are parsed by every build (§TT32). A `test-directories` in the
manifest, whose modules and dependencies only `geng test` sees, is what
`mix`'s `test/` and Gleam's `test/` are; it is a manifest change the fork's
three manifest readers (`compiler-node`, `gren-toml`, the resolver) all make,
and it waits for a project that has tests beside an application tree
(`grid`, `bench/upgrade`) to show what it needs.

## TT34 · D461 built: `geng test` — 2026-09-25

§TT33 as written. In the fork: `Terminal.Test` (discovery, the module it
writes, the application run), the `test` command in `Terminal.Parser` and its
branch in `Main`, `Terminal.Run.makeProjectWith` (`make`'s build with the entry
points, the output's name and a step between resolving and encoding given),
and `Terminal.Beam.paths` exposed. In `compiler-common`:
`Compiler.Parse.Module.headerParser`.

What it does, run over a scratch `beam` application with a tree, then a node
one, with the same modules:

| run | what happens |
|---|---|
| `geng test`, `beam`, `supervisor = "Tree"` | the tree's worker writes "the tree is running", then the tests of every module exposing `tests` run, `Quiet`'s (`exposing (..)`) left out |
| the same without `supervisor` | the escript; nothing is announced |
| `geng test Other` | only `Other`'s |
| `geng test Nope` | `NO SUCH MODULE` |
| no `test-runner-beam` in the manifest | `A TEST PACKAGE IS MISSING`, naming it, with the `geng package install` line |
| a module named `GengTest` | refused, naming it |
| no module exposing `tests` | `NO TESTS` |
| a test fails | the runner's report and exit status 1 |
| `runtime = "node"` | the same tests on `test-runner-node` |

`GengTest` is written to `.gren/geng-test/GengTest.geng` and the program to
`.gren/test`, `.gren/test.otp` on the BEAM. The application is started with
`erl -noshell -pa .gren/test.otp/ebin -eval` of `ensure_all_started`, the `erl`
being `GENG_ERL`, the one beside a named `escript`, or `erl` on `PATH`.

**What holds it**: `suites.py` has a `geng-test` kind and two fixtures,
`harness/geng-test/beam` and `harness/geng-test/node`, three tests each over
three modules: `Arith`, `Helper`, whose top `describe` has `Arith`'s name, and
`Quiet`, which exposes `(..)` and fails if it is run. The `beam` one's tree
announces itself, and the gate asks that the announcement come before the
first result; with `supervisor` taken out of the fixture, the gate fails
saying so.

---

## TT35 · D462 and D463's design: task tests, and a test's own processes

D463's task tests are one package, portable, and D462's processes are the
BEAM's half of their runner. What `blaix/gren-effectful-tests` is stays as it
is: its API takes a `Node.Environment` and its users are node programs
(`core-integration`, `effectful-tests`), and D463's three changes are to what
a test *is*, which is a different package's shape.

### TT35.1 · `test-tasks`: a test that awaits tasks, run as it goes

**`github.com/geng-language/test-tasks`**, `runtime = "any"`, over
`gren-lang/test`, exposes `Test.Task`:

```geng
type Test

test : String -> ({} -> Expectation) -> Test
wrap : Test.Test -> Test                        -- a pure or fuzz test as it is
await : Inspect x => String -> Task x a -> (a -> Test) -> Test
awaitError : Inspect a => String -> Task x a -> (x -> Test) -> Test
perform : String -> Task Never a -> (a -> Test) -> Test   -- a task that cannot fail
describe : String -> Array Test -> Test
concat : Array Test -> Test
skip : Test -> Test
todo : String -> Test
within : Int -> Test -> Test                    -- the deadline of the awaits in it, ms
```

The names and the nesting are effectful's, so a suite moves by its imports.
The differences are D463's:

- **An error is shown.** `await` takes `Inspect x`, and a task that fails is a
  failure whose message is the awaited step's description and `inspect` of
  the error; `awaitError` a task that succeeds, with `inspect` of the value.
- **Every await is under a deadline**, 60 s unless a `within` around it says
  otherwise: a task past it is cancelled (`Task.race` against
  `Process.sleep`), and is a failure that says which step and how long.
- **A result is reported when its test ends.** `Test` is a tree, not a
  `Task`: an `await` holds its task and the function that makes the tests
  under it, and the runner walks the tree, running each task when it reaches
  it, so a test that hangs costs only its own deadline, and what came before
  it is written already. A failed or timed-out `await` is one failure, under
  its own description, since the tests under it are made from what it would
  have answered and so are never made.

A `Test.Task.Runner` does the walk for any platform: `run : Platform -> Options -> Test -> Task Never Summary`,
where `Platform` is what the platform's runner supplies: write a line, and a
`scope`, a task each `await`'s subtree runs inside. `test-runner-beam` gets
`Test.Runner.Beam.runTasks`, and node gets a package of its own,
`test-tasks-node`, whose `Test.Task.Node.runTasks` is the same few lines with
node's exit status, so that the suites on `test-runner-node` need nothing
more (a dependency of `test-runner-node`'s would be a `[sources]` line in every
one of them). The
summary is `Test.Runner.String`'s, so `suites.py` counts it the same way.
`geng test` cannot see a value's type from a module's header, so task tests go
by name: a module may expose `taskTests : Test.Task.Test`, and when any module
of the run does, `GengTest` runs everything with `runTasks`, each module's
`tests` put in with `Test.Task.wrap`, and the project depends on `test-tasks`.

**A suite's shared set-up** (D463's `gren-unit-node` shape) is an `await`
whose subtree is the suite: what the task starts or makes lives until the
subtree ends. There is no separate tear-down in the API: on the BEAM a process
a test started goes with its scope (below), and anything else a suite makes
it can undo in a last `await`.

### TT35.2 · On the BEAM: a scope's supervisor and a test's mailbox

**A scope is an `await`'s subtree**, and on the BEAM `runTasks` gives each one
a supervisor of its own: a dynamic supervisor from `geng_supervisor`,
registered under a name of the run's, unlinked from the runner so that its
children's crashes cannot end the run, and stopped when the subtree ends,
which stops everything started under it. Its name is in the task context
(§TT21) under `geng.test.supervisor`, so a scope inside a scope finds the
inner one.

`test-runner-beam` exposes **`Test.Beam`**, for a test's tasks:

```geng
start : Beam.Supervisor.Child -> Task StartError Pid        -- start_supervised
mailbox : Task x (Mailbox msg)
pid : Mailbox msg -> Pid
receive : Inbound msg => Int -> Mailbox msg -> Task ReceiveError msg   -- assert_receive
```

`start` starts a child under the scope's supervisor, and fails with
`NotInATest` outside one. `mailbox` is D462's mailbox: an Erlang process of
the scope's, which emits every message it is sent into a `Source` the test
reads, and whose `pid` the test hands to what it tests, since the test's own
process, `main`'s, keeps D409's closed mailbox. `receive` waits for the next
message with a deadline and checks it against `msg` as every inbound term is,
failing with `TimedOut` or with the check's reason, `NotA`. The mailbox's
process ends with its scope.

### TT35.3 · What holds it

`suites.py`'s `geng-test` fixtures gain a module of task tests each: on node
awaits, a failed await's error shown, a deadline passed; on the BEAM those and
a server started by `start` and gone after its scope, a message a server sends
to a mailbox, and one of the wrong type refused by `receive`. The failures are
counted by a second fixture whose counts are its failures.

## TT36 · D462 and D463 built: task tests, a scope's supervisor, a mailbox — 2026-09-25

§TT35 as written, with two changes building it made:

- **`perform`**, for a task that cannot fail. `await` shows a failed task's
  error, so it asks `Inspect x`, and a task whose error type is free —
  `Process.sleep`, `Test.Beam.mailbox` — leaves the compiler no instance to
  choose ("`await` needs an `instance Inspect`, and here it is used at the type
  variable `x`"), and `Never` has none either. `perform` takes a
  `Task Never a`, which a free error type becomes without a word, as Elm's
  `Task.perform` did.
- **Node's runner is `test-tasks-node`**, not a function of
  `test-runner-node`'s, since a dependency of that package's is a `[sources]`
  line in each of the seven suites that run on it.

The packages: `packages/test-tasks` (`Test.Task`, `Test.Task.Runner`),
`packages/test-tasks-node` (`Test.Task.Node.runTasks`), and in
`packages/test-runner-beam`, `Test.Runner.Beam.runTasks` and `Test.Beam`
(`start`, `mailbox`, `pid`, `receive`), with `start_scope`, `stop_scope`,
`mailbox` and `checked` in its Erlang file. `geng test` runs a module's
`taskTests` beside its `tests` (§TT35.1's rule), and asks for `test-tasks` and
the target's task runner only when a module has them.

**What it does**, in `suites.py`'s three `geng-test` fixtures:

| fixture | what is held |
|---|---|
| `beam` | 8 pass: `Arith`'s and `Helper`'s three, and `Processes`': a counter `start`ed in one scope answers 1, and started again under the same id in the next answers 1 again, since the first was stopped with its scope; a mailbox receives the count a server sends it; a mailbox refuses a `String` sent where it expects an `Int`, saying what it was; a `perform` of a short sleep |
| `node` | 6 pass: the same three, and `Waits`' `await`, `awaitError` and `perform` |
| `failing` | 1 passes and 3 fail, exit status 1, each failure written with its reason as its test ends: `The task failed: "the reason"`, `The task failed: it did not finish within 100 ms, and was stopped`, `The task failed: it succeeded with 1` |

A scope's supervisor is stopped with `exit(Pid, shutdown)` and waited for, and
no OTP report reaches the output; a child a test starts is registered under its
id, as `Supervisor.server` registers it, which is why the second counter can
have the first's name only once the first scope is over.

---

## TT37 · The two defects of §TT30.5, fixed — 2026-09-25

### TT37.1 · A dependency that fails says why

`GENG_DEP_ERRORS=1` printed nothing for §TT30's effectful port because its
failure never reached `reportDepError`: the crawl that finds a package's
modules (`Gren.Details.crawlModule`) answered an import nothing provides with
the bare constructor `CrawlCorruption`, as it answered a module two
dependencies both have, a module that is both the package's and a
dependency's, and a file whose header names another module. And every
`BD_BadBuild` was `BD_BadBuild pkg V.one Map.empty`: `V.one` is the "1.0.0"
the report showed, and the empty map the empty "following information". Both
are stock Gren's, on 0.6.6 as on the fork, reproduced in
`~/prj/gren-bug-reports/2026-09-25-dependency-missing-import` and written up
as `docs/upstream/compiler-dependency-failure-says-nothing.md`: the tracker
has nothing on it under "PROBLEM BUILDING DEPENDENCIES", "package constraints
that are too wide" or a dependency's version. *It is not to be filed: the
maintainer knows of it, though no issue is open (Gilbert, 2026-09-26).*

In the fork (compiler, `builder/`): `CrawlCorruption` carries a reason, and
`crawlModule` is told which module imported the one it looks for;
`BD_BadBuild` carries the package's own version (`Nothing` for an application
given as a dependency) and the reason, and the report is the package, its
version and the reason, without the guess about constraints or the note:

| the dependency | the report |
|---|---|
| `Lib` imports `Missing` | `example/lib 3.2.1` · "neither it nor any of its dependencies has a module named Missing, which Lib imports" |
| `Lib.geng` says `module Other` | "the file of its module Lib says it is module Other" |
| `Lib` does not typecheck | "One of its modules does not compile. Set GENG_DEP_ERRORS=1 and build again to see its errors, or build the package on its own." |
| the same, with `GENG_DEP_ERRORS=1` | the type error, and "one of its modules does not compile, and its errors are above" |

A type error is still not in the report without the variable, for
`reportDepError`'s reason: pages of someone else's errors would bury the fact
that a published package is broken. `reject/dependency-missing-import` holds
the first row's wording on `geng-hs`; `reject/capability-in-a-dependency`'s
recording moves to the last row's.

### TT37.2 · The emitted Erlang compiles without a warning

The 14 warnings of §TT30.5 were three shapes, each a value built for a name
nothing reads, and all three are removed in `Core.Pass.Inline`, so every target
gets the smaller Core:

- **A pattern variable the branch does not use.** `expectToFail`'s
  `Just _ -> Expect.pass` over the inlined `Test.Runner.getFailureReason`
  leaves `(Fail $n25) -> Expect.pass`, and a flat constructor's pattern
  (D443) that binds its record builds the record back as a map after the
  match. `thinned` makes a pattern variable its branch's body does not name
  `_`, and an alias it does not name its own pattern.
- **A dead binding whose value is not atomic.** `unused` dropped a dead
  binding only when its value was a variable, a literal or a nullary
  constructor; it drops any `pure_` one now, and `pure_` covers a record, a
  field, an update, an array, a global, a lambda and a `let` of pure parts.
- **A binding the source itself never uses**: `compiler-common`'s
  `pushStateOperator` defines `binopExpression` and does not use it. It is a
  `let` of field reads and a record, which the second rule now drops.

With them the warnings are 0 in `test`'s, `core`'s and `compiler-common`'s
suites, where they were 8, 2 and 4. And a warning, when there is one, names a
Geng line and no column: the emitted modules' `-compile` gains
`{error_location, line}`, since the `-file` attribute makes the line Geng's but
the column is the emitted line's (`FloatWithinTests.geng:21:307`).

**What holds it**: `suites.py` fails a `NAME-beam` build that `erlc` warns
about. `core-golden` moves where the passes now drop a binding or thin a
pattern, which is the change itself: 31 files after the passes and none before
them, 1568 lines out and 787 in, and six link reports reaching fewer data
declarations, fields or bindings (`derive-implicit`, `derive-ord`,
`duration-arithmetic`, `eq-at-a-record`, `inspect-format`,
`record-witness-per-copy`), since a dropped binding was their only reference. `wire`'s census of the corpus's
nodes after the passes falls the same way: 112 fewer `let`s, 215 fewer
`case`s, 101 fewer constructors and 43 fewer records, and nothing before the
passes moves.
`beam.py` compares `dialyzer`'s warnings without their position, and an
emitted module's position is now `file:line:` with no column, which its
pattern now takes. `interop/otp-worker` expects two of `dialyzer`'s "The created fun
has no local return" where it expected three: the Core `dialyzer` reads there
changed only by the thinning — derived `compare`s' one-branch cases on a
constructor whose field nothing reads, in `Beam.Process`, `Beam.Server`,
`Beam.Application`, `Beam.StateMachine`, `Maybe`, `Result` and `Time`, now
`GT` outright, and `Dict`'s unused `color` fields — and which of those was the
fun that could not return was not traced. `interop/otp-state-machine`'s
named-timeout row (at least 3 beats of 20 ms in 150 ms) failed once under all
ten gates at once and held on the next run: it is wall-clock, as §TT29.3's
row was.

---

## TT38 · `terminate`, reviewed with the application's tree — 2026-09-26

`open-items.md` has held this since 2026-09-23: D431 held `terminate` because
what a stopped server left was mostly the runtime's, which D430 fixed, and
Gilbert asked for it to be reviewed once D436's trees own their servers, on
the question of **what a server has to release when its application stops**.
Since D431, four things changed what a stop means: D436 puts every server,
state machine and worker of an application in its tree; D434's `main` ends
with `init:stop`, which stops the applications; D450 and D451 add a state
machine and an ETS table a state can hold; and D452–D455's upgrade restarts a
server whose state it does not keep, and a changed worker, with
`supervisor:terminate_child`.

### TT38.1 · What the application's stop takes

`corpus/interop/probe-app-stop` is a library whose manifest names its tree,
started by its driver as the application it is. The tree starts two workers
and three servers, and `holder`'s `init` makes everything a server can keep on
the BEAM: from Geng a `Source` with `Time.every` ticking into it and a
`Beam.Table`, and from an `erlang` row, in the server's own process, a linked
process, an unlinked one, a port, a listening socket, a DETS table with a row
written, and two files each with a line written through `delayed_write`, one
through a file server and one `raw`, so that the line is in a buffer and not
on disk. Nothing releases any of it. Then `application:stop`:

| what the server held | after the application's stop |
|---|---|
| its ETS table | gone |
| the linked process | gone |
| **the unlinked process** | **gone**: its group leader is the application's master |
| the port | closed |
| the listening socket | closed; its port can be bound again |
| the DETS table | closed properly: the row is there when it is opened again with `{repair, false}` |
| the buffered line, through a file server and `raw` | on disk, 21 bytes in each |
| processes the application made | **none left alive** |

The one row that differs from a server's own stop is the unlinked process.
After a `Stop`, a crash or a supervisor's shutdown of one server, it is alive
(`probe-server-stop`, §EI27.2); after the application's stop it is not,
because the application master kills every process whose group leader is the
application's once the tree has stopped, and a process a row spawns inherits
the group leader of the server that ran the row. The two files are flushed by
OTP's own processes, which monitor their owner and flush when it ends
(`raw_file_io_delayed` does it in its `'DOWN'` clause, **unless the owner was
killed**, when it drops the buffer). So **at an application's stop, nothing a
server holds is left behind**: D431's premise holds, and more strongly than it
said. What a row's unlinked process costs is its life while the application
runs, through each `Stop`, crash and restart of the server, which the row
answers by linking it (`ffi.md` F4).

### TT38.2 · What runs at the stop

The same probe puts each of the other four children in a state a stop meets:

| the child | at the stop |
|---|---|
| `busy`, a server in a call inside a `Task.bracket` that only the stop ends (a minute's sleep; 300 ms until 2026-10-09, `open-items.md`), a second call waiting behind it | the callback cancelled, **its release ran**; both callers exit `shutdown` |
| `buffer`, a server that hands on ten writes at a time, sent 25 | handed on 20; **the 5 in its state went nowhere**, and no Geng code ran |
| `tidy`, a worker waiting for ever inside `Task.finally` | **its `finally` ran** |
| `slow`, the same, whose `finally` takes 1 s, under `withShutdown 200` | killed at 200 ms: its `finally` never finished, and the stop took at least those 200 ms |

That is the asymmetry. **A worker has a way to do work on its way out**, a
`Task.finally` around its whole task, which a shutdown cancels and runs,
within its child's shutdown time. **A server between callbacks has none**, nor
has a state machine: `geng_server` and `geng_statem` export no `terminate`, so
`gen_server` and `gen_statem` call nothing, and a `bracket` ends with the
callback that opened it.

The path is not a rare one. A release stopped by its service manager gets
SIGTERM, and on OTP 27 that is `init:stop()`, which stops every application in
reverse order: measured with a plain Erlang application, a `gen_server` that
traps exits had `terminate(shutdown, _)` called and then the application's
`stop/1`, and the node exited. `geng_app`'s `main` ends the same way (D434), an
upgrade's restart of a server or a worker is `supervisor:terminate_child`, and
so is `Supervisor.terminateChild`. What never runs anything is a kill (a
shutdown time spent, or `brutal_kill`), the escript's `halt`, and a node that
dies: no hook is called there, in Erlang either.

### TT38.3 · What `terminate` is used for

The grid scheduler's three other implementations (Erlang, Elixir, Gleam, in
`~/prj/beam-experiment`) define no `terminate` at all, and Gleam's
`gleam_otp` 1.3.0 actor has no such callback: an actor that wants one traps
exits and selects its parent's exit message itself (`process.trap_exits`,
`select_trapped_exits`). The Elixir implementation's dependencies define 18
`terminate` clauses in eight modules, and they do four things:

| what | where | what the BEAM would do without it |
|---|---|---|
| say goodbye in a protocol before closing | `db_connection`'s connection calls the driver's `disconnect`; `thousand_island`'s handler calls `handle_shutdown` and closes the socket | close the socket with no goodbye |
| delete files | `plug`'s upload terminator deletes every uploaded temporary file | leave them on disk |
| stop processes started elsewhere | `thousand_island`'s shutdown listener stops the listener; `db_connection`'s watcher kills callers; its pool stops a supervised watcher | nothing, if they are not linked |
| undo a registration in someone else's table | `bandit`'s trace detaches its `telemetry` handler | leave the handler registered |

None of them releases something the process owns: the BEAM does that, as
§TT38.1 measured. Each finishes something **outside** the process — a peer, a
file, another process, a shared table — and so does the probe's `buffer`,
whose outside is wherever the writes were going. For a Geng server at an
application's stop, the third is moot (the application's processes all end,
§TT38.1) and so is the fourth when the table's owner is in the same
application; the first two, a server's undelivered state, a peer outside the
node or the application, and a file, are what is left. Geng has no file or
socket API on the BEAM of its own, so the last two come through rows, and
the first is plain Geng: a server that batches or caches writes.

Without a hook, the one way to run Geng code at a server's shutdown is a
worker placed after it in the tree, waiting for ever inside a `finally` that
calls the server to flush: the tree stops children in reverse order, so the
worker is stopped, and its `finally` runs, while the server is still there.
It works because of the order, costs a process for a callback, and does not
cover a crash.

### TT38.4 · What a release would be

If it is built, it is small, and its shape is the one Geng already has for
work on the way out, `bracket`'s release:

    withRelease : (state -> Task Never {}) -> Spec state -> Spec state

with `Beam.StateMachine.withRelease` over the machine's `{ data, state }`,
and, for a module-based server, an exposed `release : Server.Release state`,
a value answering the function, since a root is handed only what Erlang hands
in and the state is never handed through one (D407). It is a `Task Never`, as
every callback is.

- **When it runs**: every stop but a kill — a shutdown, a `Stop`, a crash, a
  linked process's abnormal exit, an upgrade's restart — with the state the
  stopping callback was handed, or the last one when it stops between
  callbacks. Not after `initOrStop`'s `Stop`, which has no state.
- **Its time** is the child's shutdown time, 5 s unless `withShutdown` says
  otherwise, as the slow worker's `finally` was; past it, the process is
  killed and the release with it.
- **A shutdown in the middle of a callback**: `geng_rt`'s `killed/4` runs the
  callback's releases and then exits inside `run`, so `gen_server` would never
  call `terminate`. `geng_server` would catch that exit (`geng_cancelled` is
  already set for it) and answer `{stop, Why, S}`, so the release runs after
  the callback's own, as a nested `bracket`'s does.
- **What it costs** is nothing on a call: one more field on `Spec` (D443's
  flat tuple, whose field order puts `release` last) and a `terminate/2` in
  `geng_server`, `terminate/3` in `geng_statem`.
- **What it is not**: a promise. A kill, a `halt` and a node's death run
  nothing, so a write that must not be lost is made durable in the callback
  that accepts it, as `grid`'s `Store` commits every change; a release is for
  the rest, the best effort OTP's own `delayed_write` makes.

### TT38.5 · For Gilbert

1. **Build `withRelease` for servers and state machines?** *Leaning yes.*
   The need is not a resource, which the BEAM takes (§TT38.1), but work on
   the way out, and the probe's `buffer` lost 5 of its 25 writes on the path
   every release takes to stop; a worker has the hook already; it costs no
   call. Against it: no Geng program asks yet — `grid` commits every change
   and would not use it — and D431's rule was to wait for one.
2. **Is the release told why the server stopped?** *Leaning no*, as
   `bracket`'s release is not: a `Stop` is the server's own decision, made in
   a callback that can do its goodbye itself, which leaves a shutdown and a
   crash, and `thousand_island`'s one use of the reason is to choose between
   those two.
   *Corrected in §TT39.1: `thousand_island` reads the reason for more than
   that, and most of what it reads are reasons its own callbacks chose.*

A deferred reply and a `link` are unchanged by the tree, and stay held under
D431. What the review corrected at once is documentation: `Beam.Server` and
`ffi.md` F4 said a process a row starts and does not link is never ended,
which an application's stop now does.

**The gates.** Ten of ten at the first run, in 3,251 s: `run` at 1,461 pass,
35 diverge and 176 skip, no golden moved, and `beam` with **31 interop cases**,
`probe-app-stop` giving the same output on each of its five runs. Its
`dialyzer` warning is `probe-server-stop`'s: an extern whose failure type is
`Never` is handed a `Fail` that can only crash. `fmt-fuzz` left out, since no
syntax moved.


## TT39 · `withRelease`, built — 2026-09-26

Gilbert's answers to §TT38.5, after asking how Erlang, Elixir and Gleam tell
a `terminate` why:

- **D464** (Q1): **a server and a state machine have a release**, §TT38.4's
  shape: `Beam.Server.withRelease`, `Beam.StateMachine.withRelease`, and a
  module-based server's exposed `release : Server.Release state`.
- **D465** (Q2): **the release is not told why the server stopped.**

### TT39.1 · What the three languages hand a `terminate`

| | the hook | what it is told |
|---|---|---|
| Erlang | `terminate(Reason, State)`, `gen_statem`'s with `Data` too | the exit term: `normal`, `shutdown`, `{shutdown, _}`, `{Error, Stack}` for a crash, a link's reason; the return is ignored and the process exits with `Reason` regardless |
| Elixir | `GenServer.terminate/2`, which is `gen_server`'s | the same term; its documentation warns against relying on the callback at all |
| Gleam | none: `gleam_otp`'s actor stops with `actor.stop()` or `stop_abnormal(String)` and runs nothing, and a panic in a handler runs nothing either | an actor that traps exits itself selects `ExitMessage(pid, reason)`, `reason : Normal \| Killed \| Abnormal(Dynamic)` |

In OTP itself the reason's use is the log: `normal`, `shutdown` and
`{shutdown, _}` are quiet, anything else is a crash report. Of the 18
`terminate` clauses in the grid's Elixir dependencies (§TT38.3), six modules
of eight ignore it. `db_connection`'s connection formats it into the error its
driver's `disconnect` is handed, which is a log line. `thousand_island`'s
handler has eight clauses over it, and most of what they match are reasons its
own callbacks chose to stop with, `{:shutdown, :read_timeout}`, `{:shutdown,
{:upgrade, _}}`, `{:shutdown, {:silent_termination, _}}`: a callback stops with
a reason that says what happened, and `terminate` does the goodbye that fits in
one place. §TT38.5 undersold that use as choosing between a shutdown and a
crash.

In Geng a callback that answers `Stop` can call the same goodbye before it
answers, which is that one place without a reason to carry. What is left is a
shutdown against a crash, all Gleam gives the code that asks for it, and an
Erlang reason would reach Geng only as an opaque term or a string. Geng is
unreleased and has no users to migrate, so a closed argument, a
`Shutdown | Crashed` of Geng's own, is cheap to add when a program asks for it,
and is not added before.

### TT39.2 · What was built

`Server.Spec` and `StateMachine.Spec` each gain a last field, `release :
Maybe (state -> Task Never {})` (for a machine, over `{ data, state }`), which
D443's alphabetical order puts at the end of the flat tuple, so every other
field's position is unchanged. `geng_server` exports `terminate/2` and
`geng_statem` `terminate/3`; each runs the release with `geng_rt:run/2` under
the process's parent, as every callback runs, and answers `ok`. A module-based
server's release is its module's `release/0`, a `Release` value, found when
the server stops; a module without one has none.

**No catch was needed** where §TT38.4 expected one. When a shutdown cancels a
callback, `geng_rt:killed/4` runs the callback's releases and exits inside
`run`, and `gen_server` and `gen_statem` catch an exit from a callback as they
catch an error, and call `terminate` with the state that callback was handed
before exiting with the same reason. So the release runs after the callback's
own, as a nested `bracket`'s does, with nothing in `geng_server` for it. A
release's cost on a call is nothing: `terminate` is read only when the process
stops.

### TT39.3 · What `interop/server-release` holds

A tree of five children, each with a release that sends a note, and a
module-based `Counter` the driver starts itself:

| the stop | what ran |
|---|---|
| `Counter`'s call answers `Stop` | the reply went out, then the release, with the state the call was handed; the server exited `normal` |
| `Counter` handed a request its type cannot hold | the release, with the state before the call; the server exited with the boundary crash |
| `gen_server:stop(Counter, shutdown)`, between callbacks | the release |
| `declines`, whose `initOrStop` answers `Stop` | nothing: there is no state |
| the application's stop, `busy` in the middle of a call inside a `bracket` that only the stop ends (a minute's sleep; 300 ms until 2026-10-09, `open-items.md`) | the bracket's release, **then** the server's, with the state before the call; the caller exits `shutdown` |
| the same, `buffer` holding 5 of 25 writes | its release handed on the 5: **"buffer flushed 25"**, where §TT38.2's lost them |
| the same, `door`, a state machine, between events | its release, handed `open` and the data |
| the same, `slow`, under `withShutdown 200`, a release that takes 1 s | the release began and was killed at 200 ms; the stop took the 200 ms and not the second |

The notes arrive in the tree's reverse order, as its children stop. Not
measured: an upgrade's restart of a server whose state is not kept, which is
`supervisor:terminate_child` at `geng_upgrade:finish/0` and so the shutdown
above, running the old spec's release, a fun of the version the load made old,
on the old state; and a linked process's abnormal exit, which is `{stop,
Reason, S}` from `handle_info` and so the same `terminate` as the crash row.

`Beam.Server`'s "When a server stops" now says what a release is and is not,
`Beam.StateMachine` points at it, and `ffi.md` F4 and D431's row in the
register name D464. §TT38's `probe-app-stop` stays as it was: it is the
measurement of a server with no release.

**The gates.** Ten of ten at the first run, in 3,311 s: `run` at 1,461 pass,
35 diverge and 176 skip, no golden moved, `suites` at 31 of 31, and `beam`
with **32 interop cases**, `server-release` among them, and `erlc` giving no
warning on the 18 modules. `fmt-fuzz` left out, since no syntax moved.

---

## TT40 · D458 reviewed: a migration runs when the check fails — 2026-09-26

Gilbert reviewed D458 (§TT28.1). Its order, keep before migrate, sends a
change of meaning without a change of type through as kept: an `Int` of
seconds that v2 reads as milliseconds passes v2's check, and the migration
written for it never runs.

How Erlang does it: the appup names each module whose processes are
converted, `{update, Mod, {advanced, Extra}}`, and for those `code_change(OldVsn,
State, Extra)` always runs, with no check of the state before it. It tells a
state that needs converting from one that does not by `OldVsn`, the module's
`-vsn` or its MD5, and ends in a clause that answers the state unchanged. A
changed record the appup does not name reaches the new code as the old tuple,
crashes it, and the supervisor restarts it empty. Elixir's `GenServer` has the
same callback, answering the state by default, and `mix release` writes no
appups, so most Elixir deployments restart; Gleam has no upgrade.

Geng's migration is not told a version, and that is what D458's order stands
on: a `withMigration` stays in the source after the upgrade it was written for,
and at the next one the state is already this build's, which the check keeps
and the migration, run first, could not read. Three ways were put to Gilbert:
the order as built, with a change of meaning made a change of type; handing
the migration the earlier release's version, as `OldVsn` is; and running the
migration first when it reads the old state, which runs a leftover migration
again at every later upgrade whose state its old type happens to hold.

- **D466** (on D458): **the order stays as built, and a change of what a
  value means is a change of its type**: seconds that become milliseconds are
  `Millis Int` where `Int` was, which v1's state does not pass, so the
  migration runs. `Beam.Server.withMigration` and
  `Beam.StateMachine.withMigration` say so.

The three other points put with it Gilbert accepted as built, the same day:
the decision is taken at the upgrade rather than at release time, so what
happened to each server is read in the log afterwards; a migration that
crashes restarts its server rather than failing the upgrade; and a
module-based server, which has no spec to carry a check, keeps its state
unchecked. D458 is accepted whole.

---

## TT41 · A tree of several Geng processes, measured — 2026-09-26

§BM19.1 left the scheduler's state in the process dictionary for a tree of
more than one Geng process, until a program asked. No program had been
measured with such a tree: every row of §TT10 to §TT24 was a tree of one.
Gilbert asked for one, and for §TT42's question beside it.

`bench/fanout` is that program. `Fanout.geng` has backend servers, each a
`Beam.Server` holding a `Dict` of 1,000 entries, and three clients:

- `fanout`: requests one after another, each asking every server at once,
  `Task.concurrent` of `Client.call`s, and summing the answers;
- `fanoutRaced`: the same, each request a `Task.race` against a
  `Process.sleep 5000` that fails with `TimedOut`;
- `fibers`: `m` Geng processes at once under one `concurrent`, each making
  its calls one after another to one server;

and `sequential`, the tree of one they are measured against.
`erlang/fanout_erl.erl` is each as an Erlang program would write it:
`send_request` to every server and `receive_response` for each, the race
being the deadline `receive_response` takes, and the fibers Erlang
processes. `run.sh` builds both and `fanout_driver.erl` runs them in one VM,
each row once to warm up and five times in fresh processes, the median
counted, Geng's answer checked against Erlang's. `VARIANTS=` runs the Geng
side against patches to a copy of its runtime, as
`bench/languages/micro/variant.sh` does.

### TT41.1 · As built

Two runs, µs a call:

| row | Erlang | Geng | × Erlang |
|---|---|---|---|
| sequential, 100,000 calls | 0.84–0.91 | 1.41–1.46 | 1.61–1.72 |
| fanout, 1 server × 20,000 | 0.89–0.92 | 3.10–3.15 | 3.37–3.54 |
| fanout, 4 servers × 20,000 | 1.19–1.20 | 2.61–2.63 | 2.18–2.20 |
| fanout, 16 servers × 5,000 | 1.17–1.19 | 2.95–2.98 | 2.48–2.55 |
| fanout raced, 4 servers | 1.16–1.18 | 3.70–3.75 | 3.17–3.20 |
| fanout raced, 16 servers | 1.16–1.20 | 3.25–3.28 | 2.71–2.82 |
| fibers, 16 × 5,000 | 0.32–0.34 | 2.02–2.07 | 6.15–6.29 |
| fibers, 256 × 312 | 0.27–0.28 | 7.63–7.72 | 27.6–28.9 |
| fibers, 4,096 × 20 | 0.33–0.36 | **83.2–83.4** | **231–249** |

`fibers` grows with the number of processes where nothing should: 16 of them
are 2 µs a call and 4,096 are 83.

### TT41.2 · The defect: every wait looked at every request

`perf` of `fibers 4096` (`perf.sh`, `profiles/fibers4096.perf.txt`) puts
62% of the samples, 75% of the time not idle, in one function and what it
calls: `next_deadline/1`'s list comprehension (29.3%),
`hashmap_iterator_next` (14.5%), `__popcountdi2` (9.8%), `lists:min` (6.0%)
and `hashmap_values` (2.3%). D445 keeps a request's deadline in `geng_reqs`,
and the scheduler's receive, every time it waits, takes the soonest with
`lists:min` over `maps:values` of every request outstanding. With 4,096
Geng processes each in a call, every wait reads 4,096 entries, and a run of
N calls costs O(N × processes). A tree of one never has more than one
request, which is why no row before saw it.

Three fixes, each a patch in `variants/`, two runs each:

| µs a call | as built | `deadlineset` | `reqtimer` | `soonest` |
|---|---|---|---|---|
| sequential | 1.41–1.46 | 1.66–1.73 | 1.60–1.65 | 1.42–1.45 |
| fanout, 4 servers | 2.61–2.63 | 2.97–3.05 | 2.99–3.01 | 2.63–2.65 |
| fibers, 16 | 2.02–2.07 | 2.44–2.53 | 2.12–2.17 | 1.69–1.71 |
| fibers, 256 | 7.63–7.72 | 3.81–4.00 | 2.60–2.68 | 2.00–2.05 |
| fibers, 4,096 | 83.2–83.4 | 6.55–6.87 | 5.02–5.04 | **3.99–4.03** |

- `deadlineset` keeps the deadlines in a `gb_sets` beside the map: O(log n)
  a wait, and an add and a delete on every call.
- `reqtimer` gives each request an `erlang:start_timer`, cancelled and
  flushed when the request ends, so the receive has no `after` and no
  deadline to find. It is the timer D445 chose not to use, and a cancel that
  finds the timer fired takes its message out, so no mailbox that is a
  server's is left one (D404).
- `soonest` keeps the soonest deadline and does not look for it: a request
  added takes the minimum, one that ends leaves it as it is. A soonest that
  is too early wakes the receive once, and `expire`, which already reads
  every request, finds the true one. Deadlines are seconds away and answers
  microseconds, so that is one read of the map every few seconds rather than
  one a wait, and a wait reads one key.

`soonest` is the only one that costs the tree of one nothing. The raced
rows looked slower under it (4.07–4.08 µs against 3.70–3.75) and did not
hold: three runs alternating the two builds put `soonest` at 3.69–4.01 and
the build as it is at 3.71–3.74, which is §TT18.1's heap spread, and the
16-server row is 3.12–3.13 against 3.27–3.33.

### TT41.3 · Where a tree of several spends its time

With `soonest`, `fibers 256` and `fanout 4` profiled (`categorize.py`
groups `perf`'s symbols; the VM's whole time, the servers' included, idle
left out):

| share of busy time | fibers 256 | fanout 4 |
|---|---|---|
| messages and signals | 13.7% | 11.0% |
| GC and allocation | 10.5% | 11.5% |
| `geng_rt`'s own code | 7.5% | 9.0% |
| maps | 6.8% | 3.5% |
| **the dictionary's BIFs** | **3.7%** | **6.5%** |
| hashing, the dictionary's and the maps' | 3.3% | 4.8% |
| term compare, some of it dictionary keys | 2.5% | 3.8% |

So the dictionary is at most 10 to 15% of such a tree's time. A scope,
priced alone through the runtime's primitives (`micro/scope_micro.erl`, the
dictionary's operations counted by `call_count` tracing, which sees `put`
and `erase` but not `get`):

| one step of an `andThen` loop | ns | words | `put`s |
|---|---|---|---|
| `succeed` | 38 | 17 | 0 |
| a binding answered at once | 110 | 38 | 1 |
| `concurrent [succeed]` | 964 | 290 | 14 |
| `concurrent [binding]` | 1,171 | 356 | 18 |
| `concurrent` of four bindings | 3,796 | 975 | 39 |
| `race` of two bindings | 1,690 | 510 | 23 |
| `map2` of two bindings | 2,042 | 582 | 25 |

and one operation of the shape the scheduler makes (`micro/pd_micro.erl`):
a `get` of a `{gp, Ref}` key 13 ns, a `put` of one 28 ns, a `put` under an
atom 13 ns; updating the eight-key map a Geng process is costs about 45 ns
wherever the map is kept. A one-child scope's 14 `put`s are about 390 of its 964 ns
before the `get`s beside them, and in `fanout 4`, about ten `put`s a call,
10 to 15% of a call, which agrees with the profile.

**What that says about §BM19.1.** The dictionary is a cost, but moving it
into a loop's arguments does not remove it: a tree of several processes
still needs its processes by id, which in arguments is a map, and a map's
`put` hashes the same key. §TT19 won for the tree of one because such a tree
needs no table at all. For a tree of several, what would pay is **fewer
writes per scope**: fourteen for one child, seven more for each other, each
copying the process's map. No program here asks for that: `fanout`'s
scope is 1.7 µs a request (`fanout, 1 server` against `sequential`) beside a
request that is itself one to four calls.

`Process.sleep` is a process: `geng_core_process:sleep/3` spawns one per
sleep so it can be cancelled, which `fanoutRaced` pays on every request.
§TT42.4 has what would change it.

---

## TT42 · A task's sequential parts as plain Erlang calls — surveyed 2026-09-26

The other half of Gilbert's question. `geng_rt` walks a task as a tree of
nodes (§E18.1): `andThen` builds `{and_then, K, T}`, and the loop reads it.
Could the sequential parts be Erlang calls instead, with no walk at all?

**The constraint.** A task running directly is running on its Erlang
process's stack, and a stack cannot be set aside for another Geng process to
run: the BEAM has no continuations, and D375 has a tree's processes share one
Erlang process. So a direct task can wait only if nothing else in its tree
needs to run meanwhile: the tree of one. A scope's children have to be
interpreted, and a task has to be something both can run.

`bench/task-direct/geng_direct.erl` is that, as §BM13's `geng_gt.erl` was
for D375: **a task is a fun**. Called with `run`, it runs here: `andThen` a
call and a tail call, a failure `throw`n to the nearest `onError`, a bracket
a `try` whose release runs with kills held, a wait a `receive` in place, and
a kill or the parent's exit a `throw` that unwinds through every bracket.
Called with `node`, it answers the node `geng_rt` would have built, and
`hybrid.diff` teaches `geng_rt` to ask, so a scope, a race and a `map2` run a
`geng_rt` tree nested in the direct one, as a wait.

`prep.sh` makes four builds of `bench/fanout`'s emitted code, differing in
the runtime only, all with §TT41's `soonest`:

- `base`: the runtime as it is;
- `direct`: the Task primitives, externs, bindings, requests and every
  `run` pointed at `geng_direct`;
- `directx`: `direct`, and `Beam.Client.callExtern` given a **direct form**,
  which a direct task runs in place: `gen_server:call`'s own receive, with the
  kill and the parent's exit a Geng wait must take;
- `basex`: `base`, with `externdirect.diff`: the runtime's tree-of-one loop
  (`one/5`, §TT19) runs an extern's direct form in place, and the scheduler
  runs it as the extern it always was.

### TT42.1 · Measured

The client's side alone (`client_micro.erl`, one process, a call's reply
sent by the caller to itself as §TT16's `selfreply` did, ns a step, runs of
all four builds):

| | base | direct | directx | basex |
|---|---|---|---|---|
| `andThen` of `succeed` | 43–45 | **33** | **33** | 44–45 |
| `andThen` of a binding answered at once | 126–147 | 109–111 | 110–125 | 130–147 |
| `andThen` of an extern answered at once | 125–138 | | | **78–81** with a direct form |
| a call | 577–651 | 644–660 | **310–314** | **350–366** |
| words a call | 114–118 | 110 | 57 | 63 |
| `concurrent [binding]` | 1,295–1,336 | 1,517 | 1,426–1,484 | 1,338–1,395 |
| `concurrent` of four bindings | 3,856–3,948 | 4,246 | 4,194–4,200 | 3,955–4,102 |
| `race` of two bindings | 1,695–1,816 | 2,090 | 2,043–2,070 | 1,762–1,880 |

Erlang's own client does a call in 192 ns and 8 words (`call_loops`, §TT24).
The whole round trip,
servers in their own processes (`fanout_driver`, µs a call, two runs each):

| | base | direct | directx | basex |
|---|---|---|---|---|
| sequential | 1.40–1.49 | 1.34 | 1.12–1.14 | 1.13–1.29 |
| fanout, 4 servers | 2.62–2.70 | 2.64–2.65 | 2.61–2.72 | 2.68–2.72 |
| fibers, 256 | 2.02–2.05 | 2.15 | 2.23–2.26 | |

Every Geng answer matched Erlang's on every build.

### TT42.2 · What the direct representation buys, and what it costs

- **A step is a quarter cheaper**, 44 ns to 33, and a binding 15 ns: no
  node to read and no frame to push, the BEAM's own stack doing it.
- **A call is not cheaper, or slower** (577–651 to 644–660 ns), because a
  call is not the walk. It is the extern's protocol, the same in both: the
  `Succeed` and `Fail` closures D387 hands the row, `geng_client`'s
  `OnAnswer` around them, the request's entry in `geng_reqs` and its
  deadline, the wait's token and slot, and `Task.map`'s reply check.
- **A scope is 5 to 17% dearer**: each child's node is made by calling its
  fun, and the scope is a nested `geng_rt` tree with its own start and end.
- It touches every Task primitive, the extern ABI, every place the runtime
  runs a task, and D447, contexts, `spawn`, `kill` and sources, which the
  prototype leaves out.

**The direct form is what pays**, and it does not need the representation:
`basex` gets a call to 350–366 ns and 63 words, where `directx` gets 310–314
and 57. The 40 ns between them is the representation's, and costs the scopes
their 5 to 17%.

### TT42.3 · An extern's direct form, and §E18 at it

A direct form is a function of the parent that does the whole wait itself
and answers the outcome. `basex`'s, for `Client.call`
(`geng_rt:call_direct/4` in `externdirect.diff`): monitor with an alias,
send, and a receive that matches the reply and the monitor's `'DOWN'` by the
request only (D404), with `after` the call's time limit, and three clauses
more:

- a **kill** (`geng_kill`) drops the request and answers `{cancel, …}`, and
  `one/5` writes the one process into the dictionary waiting on nothing and
  runs `killed/4` as `one_wait` does, so the brackets' releases run and then
  the killer is answered;
- the **parent's exit**, the same with its reason;
- a **`sys` request**, in a tree that owns its mailbox, is put back in the
  mailbox and the call becomes an ordinary wait on the same request (`adopt`,
  entering it in `geng_reqs` as `geng_client:call` would have), so the
  scheduler's receive answers `sys` as it does today and the reply still
  reaches the call. The first cut had no such clause, and `sys:get_state`
  on a tree in a 1 s call timed out at 200 ms: `geng_upgrade` suspends every
  Geng process through `sys`.

`rules_probe.erl`, the same six rows on `base` and `basex`, printing the
same on both:

| row | both |
|---|---|
| a kill during a call inside a bracket | the release ran before `kill_tree` returned |
| the parent's exit during a call | the release ran; the tree exited `shutdown` |
| a call that times out, under `onError` | `{ok, {caught, timedOut}}` |
| a call to a server that has gone | `{error, noServer}` |
| `sys:get_state` during a call | answered |
| `sys:suspend` and `resume` during a call, then the reply | `{ok, 42}` |

An extern answering at once gains more than a call, 125–138 ns a step to
78–81 with the loop's own 44 in both: a direct form is a function call
where the extern was two closures, a token and a slot. That is `Time.now`,
`Beam.Table.get` (§TT23), `Process.self`, `Console.write` and every other
row that answers before it returns.

### TT42.4 · Questions for Gilbert

1. **Build §TT41's `soonest` now?** It is a defect: a tree of N processes in
   calls pays O(N) a wait, 83 µs a call at 4,096. The fix is a few lines of
   `geng_rt`, costs the tree of one nothing, and the gates hold it with a
   `geng_rt_rules` row for a deadline found after the soonest request ended.
   *Leaning yes.*
2. **Close §BM19.1?** For a tree of several the dictionary is at most 10 to
   15% of its time, and arguments would need a map in its place; what would
   pay is fewer writes per scope, which is registered for when a program's
   profile asks. *Leaning yes.*
3. **Leave the task representation as it is?** A task as a fun buys 11 ns a
   step and 40 ns a call over what `basex` gets without it, costs scopes 5 to
   17%, and touches every primitive and the extern ABI. *Leaning yes: not
   built.*
4. **Give externs a direct form, run in place by a tree of one?** A call's
   client side 577–651 ns to 350–366, a sequential round trip 1.40–1.49 µs
   to 1.13–1.29 (1.3 to 1.5× Erlang, from 1.7), and an extern that answers at
   once about half its cost. `Client.call` first, then the rows that answer
   at once, and `Process.sleep`, whose direct form is a `receive … after`
   with no process. How a row declares its direct form, beside D387's
   `Succeed`/`Fail` shape, is the build's first design question. *Leaning
   yes.*

---

## TT43 · Gilbert's answers to §TT42.4, and what was built — 2026-09-26

Gilbert took all four:

- **D467** (Q1): **a scheduler keeps its requests' soonest deadline** and
  does not find it at every wait: `soonest`, built.
- **D468** (Q2): **§BM19.1 is closed.** A tree of one keeps its state in
  `one/5`'s arguments (§TT19), a tree of several in the process dictionary,
  where it is at most 10 to 15% of such a tree's time. Fewer writes per scope
  is registered, for when a program's profile asks.
- **D469** (Q3): **a task stays the tree of nodes §E18.1 has.** Not built.
- **D470** (Q4): **a tree of one makes its waits in place.**

### TT43.1 · D470's shape: the runtime's waits, not a form per row

§TT42.4 left how a row declares its direct form to the build. Two shapes were
measured, the second after the question was put (`bench/task-direct`,
`inplace.diff`, the build `basei`):

- **declared** (`basex`): an `erlang` row names a second function that does
  its wait in place, and the backend emits it beside the first. The backend
  writes the emitted Erlang before `erlc` has compiled `src/Ext`, so it
  cannot find such a function by looking: `@extern` would carry it, which is
  the front end's syntax, a field in Core's wire format (C10), the backend's
  emission, and a second implementation of every row that has one.
- **in place** (`basei`): a row that waits does so through the runtime
  already — `Client.call` through `geng_rt:request/4`, and now
  `Process.sleep` through `geng_rt:sleep/2`. `one/5` says in the dictionary
  that the tree is a tree of one (`geng_inplace`, set when `run_tree` starts
  it and erased when it escalates), and those two receive their answer
  themselves inside the start function, calling `Succeed` or `Fail` as they
  always did. A kill or the parent's exit met there is a `throw` back to
  `one/5`'s `started/6`, which escalates and is killed as `one_wait` is; a
  `sys` request is put back in the mailbox and the wait becomes the one it
  would have been, entered for the scheduler, so `one_wait` answers `sys` and
  escalates as it does today. Nothing a row, the front end, Core or the
  backend has changes. *Since Dnene252 (`m1b-bracket.md` §E20) a kill and the
  parent's exit take the `sys` request's way too, and nothing is thrown to
  `started`: a release handler killed in its wait goes on with it.*

| client side, ns a step (`client_micro`) | as built | declared | in place |
|---|---|---|---|
| a call, replied to at once | 647–668 | 345–352 | **489** |
| words a call | 118 | 63 | **89** |
| an extern answered at once | 125–142 | 78–81 | 124 |
| `concurrent [binding]` | 1,343 | 1,363 | 1,319 |
| sequential round trip, µs | 1.45 | 1.13–1.29 | **1.28–1.34** |

In place gets a call three fifths of the way; the rest is the `Succeed` and
`Fail` closures, the token and the slot, which a declared form does without,
and it is the declared form's too that an extern answering at once gains 45
ns. Neither is worth a change to Core's wire format and a second
implementation of a row, when nothing measured asks for them: **D470 is
built in place**, and the declared form is registered with these numbers.

### TT43.2 · What was built

- `packages/beam-backend/runtime/geng_rt.erl`: D467 (`requested/3` keeps
  `geng_soon`; `expire/1` finds it again; `set_requests/1` erases it with the
  last request), D470 (`request/4` and `sleep/2` in place under
  `geng_inplace`, `in_place/5` and `slept/5` their receives, `started/6` the
  catch), and the comment on the dictionary D468 closes. `Runtime.geng` is
  embedded again (`beam.py --embed`) and the compiler rebuilt.
- `core`'s `geng_core_process:sleep/3` is `geng_rt:sleep/2` (core fork).
- `Beam.Client`'s documentation says a tree of one waits for the reply itself.
- `geng_rt_rules` has eleven rows more (81): a tree of one enters no request
  while it waits and a scope's call is entered; a call made in place times
  out, meets a server that is gone, is killed and has its parent exit with its
  bracket's release run first, and answers `sys:get_state`, `suspend` and
  `resume` with the reply still reaching it; a sleep made in place answers,
  is killed with its release run, and answers `sys` and still ends; and a
  request's limit holds after a sooner one has ended (D467). A measured row
  puts 4,096 processes in calls at 3.6 µs a call.

### TT43.3 · Measured on the build

`bench/fanout`, two runs, µs a call:

| row | before (§TT41.1) | built | × Erlang |
|---|---|---|---|
| sequential | 1.41–1.46 | **1.27–1.29** | 1.46–1.53 |
| fanout, 4 servers | 2.61–2.63 | 2.68–2.70 | 2.19–2.22 |
| fanout, 16 servers | 2.95–2.98 | 2.74–2.78 | 2.37–2.40 |
| fanout raced, 4 servers | 3.70–3.75 | 3.96–3.99 | 3.38–3.58 |
| fibers, 16 | 2.02–2.07 | 1.81–1.84 | 5.74–5.75 |
| fibers, 256 | 7.63–7.72 | **2.02–2.10** | 7.67–7.81 |
| fibers, 4,096 | 83.2–83.4 | **4.02–4.03** | 11.5–12.0 |

The raced row is where §TT41.2 found it under `soonest` alone, 3.69–4.01:
its sleeps are a scope's children, so not in place, and §TT18.1's heap spread
is the rest. `bench/languages/run.sh`, two runs: `server_calls` **1.55–1.58×**
Erlang, from 1.62–1.75× at §TT24 (Gleam 1.28–1.29×, Elixir 0.97–1.02×);
`fib` 1.47–1.56×, `map_sum` 0.71–0.76× and `word_count` 2.88–3.00×, where
they were.

### TT43.4 · §BM24.4 again, closed as decided (D471)

The second of the three M2 items waiting for a program. `m2-beam.md` §BM24.4
decided on 2026-09-20 not to cache the runtime's `erlc`: 0.30 s of a 5.0 s
build, three modules. The runtime is six modules now, 3,267 lines, and
measured again beside the gates (CPU time, which their load moves least):

| | 2026-09-20 | 2026-09-26 |
|---|---|---|
| the runtime's `erlc` | 0.30 s | 0.44–0.53 s CPU |
| a build of `bench/fanout` (37 modules) | 5.0 s, a small program | 6.7–7.2 s wall, 9.8–10.5 s CPU |

About 5% of a build, as it was.

- **D471**: **§BM24.4 is closed as decided: the runtime's `erlc` is not
  cached.** Half a second a build is still mostly the harness's, and a
  cache's failure, a runtime compiled by another OTP loaded at run time, is
  worse than the half second. The design stays in `open-items.md`.

### TT43.5 · §EI25.3 again, closed as decided (D472)

The third. `m2-interop.md` §EI25.3 left an outward walk without holes: the
backend refuses `Outbound.out` at a type that still holds a variable, rather
than send a `Dict` inside it as Geng's tree, and the first program to reach
the refusal was to decide whether `Out` grows holes as `Norm` has them. Three
probes looked for such a program:

- a generic function sending a value that holds its own variable,
  `castAll : Pid -> Dict String a -> Task x {}` over `Client.cast`, is
  refused by the type checker, which asks for `Outbound a =>`;
- with `Outbound a =>`, called at `Int`, it builds, and the specializer
  leaves no variable for the backend: `Client.cast` specialized at
  `Dict String Int`;
- polymorphic recursion, the way past a specializer, is not a Geng program:
  the type checker refuses it.

So the refusal is reached only where the specializer gives up on a
constrained site, and since D357 it gives up nowhere: every suite's list is
empty (D356) and `run.py`'s `geng-hs-spec` refuses a corpus program with one.

- **D472**: **§EI25.3 is closed as decided: an outward walk grows no
  holes.** The refusal stays and names the site. A give-up that reached it
  would be fixed in the specializer, which also takes away the dictionary
  passed at run time.

With D468, D471 and D472 the three M2 items that were waiting for a program
are closed.

### TT43.6 · The gates

Nine of ten at the first run, in 3,578 s: `run` at 1,461 pass, 35 diverge and
176 skip, no golden moved, and `suites` at 31 of 31. `beam` failed one row:
`interop/otp-worker`'s `later` sleeps 0 ms and its driver monitors it only
once `start_child` has returned, and a sleep of 0 made in place ends before
that, so the monitor answered `noproc` where it had answered `normal`. The
race was the driver's, which a spawned timer had hidden; `later` sleeps 20 ms,
as its neighbour `short` does, and `beam` holds on the run after it, with
`geng_rt_rules` at 81 rows and the link at 140 of 140. `fmt-fuzz` left out,
since no syntax moved.

---

## TT44 · The last gap to Gleam: `fib`'s wrap and a call's extern — surveyed 2026-09-26

D440's one open item is speed, and Gilbert gave it an exit test:

- **D473**: **Geng's speed item under D440 closes when every
  `bench/languages` workload is within 1.1× of Gleam's time.** D2 stays: an
  `Int` is 32 bits and wraps on every platform.

Where it stood (§TT43.3): `map_sum` 0.71–0.76× Erlang and `word_count`
2.88–3.00×, both ahead of Gleam; `fib` 1.47–1.56× against Gleam's
1.09–1.17×, and `server_calls` 1.55–1.58× against 1.28–1.29×. Gilbert asked
for three surveys: the wrap written more cheaply, how much of it a range
analysis can prove unneeded, and the direct form declared per row (§TT43.1).

### TT44.1 · The wrap, written five ways

`bench/int-range/wrap_micro.erl`: `fib` as the backend emits it with only the
wrap changed, two runs, µs for `fib 30`:

| | `band` (today) | range check | check, and `n - 1`, `n - 2` proved | no wrap |
|---|---|---|---|---|
| a remote self-call, as emitted | 8,021–8,178 | 7,250–7,332 | **5,527–5,798** | 5,477–5,512 |
| a local self-call | 5,494–5,606 | 4,841–4,945 | 3,777–3,878 | 4,005–4,124 |

The range check is `case X of V when V >= -2147483648, V =< 2147483647 -> V;
V -> <today's band> end`: two comparisons, and the arithmetic only past them.
It is 10 to 14% off a wrap wherever one is left; as a function the emitted
code calls it is slower than `band`, so it is written in place. A counting
loop of 30 million: `band` 69.7–71.3 ms, the check 58.0–58.2, with the
counter proved 45.3–45.4, no wrap 32.6–33.3.

On the benchmark itself (`rewrap.py`, the emitted sources rewritten and the
driver run over them, three rounds, × Erlang):

| | `fib 27` | Gleam in the same run |
|---|---|---|
| as built | 1.49–1.50 | 1.10–1.11 |
| every wrap a range check | 1.44–1.49 | 1.11–1.16 |
| and `n - 1`, `n - 2` proved | **0.98–1.05** | 1.09–1.17 |
| and `fib`'s self-calls local | 1.10–1.13 | 1.11–1.12 |

**The proofs are what close `fib`**: with the two subtractions unwrapped it
runs at Erlang's time, and the check on the sum costs almost nothing. The
check alone barely moves the benchmark, since the arguments' wraps are most
of what a remote call waits on. Local calls, which the micro favoured, are
slower on the benchmark, as §TT12 found; they are not pursued.
`map_sum`, `word_count` and `server_calls` did not move under either.

### TT44.2 · How much a range analysis proves

`bench/int-range/survey.py` reads the post-pass Core every backend reads
(`GENG_DUMP_PASSED`, which `wire.py` leaves for each corpus case) with
`wire.py`'s second codec, finds every `i32_add`, `i32_sub` and `i32_mul` a
program reaches, and proves a site when its operands' intervals keep the exact
result inside 32 bits. Two strengths:

- **local**: literals, `let`s, and what a `case` on `i32_lt` or `i32_eq`
  says of a variable in each branch, the comparison written in the scrutinee
  or bound first by a `let` (the inliner nests it under one); and the
  primitives bounded on the BEAM whatever they are given: an array's length
  (non-negative and an `Int`; it said "a tuple has at most 2^24 − 1
  elements", but a longer array is a tree, and the bound let `length * 127`
  go unwrapped: review-2026-11-21 E2), a char's code, the narrowing
  conversions, `and` with a non-negative operand, a remainder or quotient by a
  literal (so `modBy 12 x + 1`, which the inliner leaves as `i32_rem`), `clz`,
  `ushr` by a literal. Parameters are unknown.
- **whole**: also every function's, local function's and join's parameters,
  from what its calls and jumps pass, and what a known function returns, to a
  fixed point with widening; a root or a function that escapes keeps unknown
  parameters.

A string's or a binary's length is not bounded, since a BEAM binary can
outgrow 32 bits. A probe of known answers holds it: `fib`'s `n - 1` and
`n - 2`, `i + 1` under `i < n`, `i + 1` under `i < Array.length arr`, both
of `modBy 12 x + 1`'s additions proved; `i + 1` under `not (i > n)` and every
running sum not.

Over the corpus, 140 programs (one stale dump left out), 2,492 reached sites:

| | sites | local | whole |
|---|---|---|---|
| `core` | 2,145 | 20.0% | 22.8% |
| the programs' own code | 269 | 30.1% | 33.5% |
| `protobuf` | 75 | 14.7% | 17.3% |
| all | 2,492 | **20.9%** | **23.8%** |

and what the 1,900 left are made of:

| | |
|---|---|
| a small constant added to a value with no bound on that side | 31.1% |
| two unbounded values added | 21.1% |
| a multiplication | 14.8% |
| a small constant subtracted from a value with no bound on that side | 12.7% |
| an unbounded value with a bounded one, or two unbounded, subtracted | 16.1% |
| two bounded values that can leave the range | 0.4% |

**What an interval analysis cannot prove is mostly a ±1 at the edge**:
`i + 1` under `i <= n`, a count's `c + 1`, `n - 1` under `n /= 0`. Each
wraps only at one value, which no bound rules out, and which the range check
makes two comparisons. `whole` adds three points to `local`; on the benchmark
it adds nothing, since `fib`'s proofs come from its own guard.

### TT44.3 · The direct form, declared by the row

§TT43.1 priced a declared direct form as `@extern` syntax, a field in Core's
wire format and a second implementation of every row, because the backend
emits a program's Erlang before `erlc` compiles `src/Ext`. That order is the
build driver's (`Terminal.Beam` in the fork), not the language's: a driver
that compiled `src/Ext` first, or read its `-export`, could hand the backend
the rows that export a direct form, `call_direct/…` beside `call/…`, and the
declaration would be the row's own Erlang, with no syntax and nothing on the
wire. A row that answers before it returns needs no second function at all:
its direct form is itself, called with continuations that answer the
outcome, so it needs only to say so.

`bench/task-direct/declared.py` puts §TT42's `basex` on the runtime as D470
built it: `extern/3`, `one/5` running a declared direct form in place,
`call_direct` with its kill, parent's exit and `sys` hand-over, and
`Client.callExtern` emitted with one. `rules_probe`'s six rows print the same
on it. `bench/languages`, three rounds, × Erlang:

| `server_calls 100000` | Geng | Gleam in the same run | Geng ÷ Gleam |
|---|---|---|---|
| as built | 1.50–1.56 | 1.22–1.31 | 1.19–1.23 |
| with the declared direct form | **1.36–1.41** | 1.26–1.28 | **1.06–1.12** |

On the line D473 draws, and not clearly under it. What is left of a call
after it is §TT24's list less the extern: `Task.map`'s node and closure
(priced at six words, not built), the caller's `andThen`, and the server's
side.

### TT44.4 · Questions for Gilbert

1. **Emit every wrap as a range check?** 10 to 14% off each wrap left, the
   same values, a change to `Geng.Beam.Prim.inlined` alone. *Leaning yes.*
2. **Build the range analysis at `local` strength, in the BEAM backend?** It
   is what closes `fib` (0.98–1.05× Erlang), removes a fifth of the corpus's
   wraps, and is the BEAM's alone: JavaScript's `| 0` and a native backend's
   32-bit arithmetic wrap for nothing, so it belongs in `Geng.Beam`, as a
   pass over the Core it emits, not in `Core.Pass`. `whole` adds three points
   and a fixed point over the program, and is not asked for by anything
   measured. *Leaning yes, local.*
3. **Build the declared direct form, declared in the row's Erlang?** The
   driver compiles `src/Ext` before emitting and hands the backend each row's
   direct form: `<fn>_direct` for a row that waits, and a declaration for one
   that answers before it returns (`-geng_at_once([...])`, whose form is the
   row itself). `Client.call`, `Process.sleep` and the rows that answer at
   once first. It takes `server_calls` to 1.06–1.12× Gleam. *Leaning yes.*
4. **And if (3) leaves `server_calls` over 1.1×, `Task.map` as a node of its
   own next?** Six words and a closure off every call through
   `Client.call`'s reply check (§TT24). *Leaning yes, measured first against
   the build (3) makes.*

---

## TT45 · Gilbert's answers to §TT44.4, and D474 and D475 built — 2026-09-26

Gilbert took all four:

- **D474** (Q1): **every wrap the backend writes in place is a range check.**
- **D475** (Q2): **the BEAM backend leaves out a wrap it proves unneeded**, at
  §TT44.2's `local` strength, in `Geng.Beam` and not in `Core.Pass`.
- **D476** (Q3): **a row declared in its own Erlang runs in place in a tree
  of one**, with no syntax and nothing on the wire.
- **D477** (Q4): **`Task.map` a node of its own**, if D476 leaves
  `server_calls` over D473's line, measured first.

### TT45.1 · D474 and D475, as built

- `Geng.Beam.Prim.inlined` writes a wrap as
  `case N of V when erlang:is_integer(V), V >= -16#80000000, V =< 16#7FFFFFFF -> V; V -> <the band> end`,
  and the same at 64 bits, `V` a variable of the site's own (`Erl.var` over
  the node's path and `w`): a variable every clause of a `case` binds is bound
  after it, and a second `case` of the same name would match the first's
  value. A mask (`u32`, `u64`) stays one `band`, which two comparisons would
  not beat. The type test is `dialyzer`'s: comparisons take floats as well,
  and without it D386's check (`beam.py`) found `Basics`' `Int` addition
  "might also return float()".
- **At 64 bits the second clause has the type test too** (2027-01-02), `V when
  erlang:is_integer(V) -> <the band>`. No value fails it; `erlc` needs it. The
  daily fuzzer's `clamp 7 15 b - 9223372036854775807` was refused with
  "Internal consistency check failed - please report this bug". It is a fault of
  Erlang/OTP 28.5.0.7 and later, of 29.2.1, and of 27.3.4.21, which 28.5.0.6
  does not have (otp#12578):

  ```erlang
  f(B) when B >= 7, B =< 15 ->
      W = B - 9223372036854775807,
      if
          is_integer(W), W < 0 -> ok;
          true -> W + 1
      end.
  ```

  `B` is a number that nothing says is an integer. Past the guard `erlc`'s
  validator has `W` a float, and the instruction's own type is a number. It was
  seen only where both ends of `W`'s range are the same float, past 2^57, so a
  32-bit wrap is as it was. The test costs 8 ns where a value wraps, 13% of a
  loop that does nothing else, and nothing where it does not.
  `corpus/accept/int64-narrow-range` holds it.
- `Geng.Beam.Range` is §TT44.2's `local` analysis in Geng: bounds in `Int64`,
  so a sum or a product of two 32-bit bounds is exact; a comparison found in
  a `case`'s scrutinee, or bound by a `let` and found by the variable, or under
  the `let`s the inliner wraps it in; the primitives bounded on the BEAM.
  **What it knows is kept by the Erlang variable each binding was emitted
  as**, not its Core name: Core reuses names (a join's parameters are its
  function's again), the emitter gives every binding a variable of its own, so
  a name bound again finds a variable with nothing known of it. Inside an
  expression it walks without emitting, a binding is keyed `#` and its name,
  which no Erlang variable is.
- `Emit`'s `Env` carries the facts: a `let` adds what its value says, a
  `case` narrows them in each branch (`Range.branch`), and an `EPrim` asks
  `Range.unwrapped` whether its `i32` operation is written with no wrap.
- **A proved operation whose value the function returns is written
  `(A - B) bor 0`**, and every other one bare. D386's check found the second
  thing: `Json.Value.hexDigit` returns `c - 0x30` under `c >= 0x30 && c <=
  0x39`, which D475 proves, and `dialyzer` reads `c`, only ever compared, as
  `number()`, so a bare `-` on it "might also return float()"; the `band` had
  said integer. `bor 0` everywhere cost `fib` its gain (1.13–1.24× Erlang on
  the benchmark), and in tail position alone it costs nothing measured: a
  proved call argument or loop counter, where the time is, is bare, and the
  callee's `-spec` types it. `Env.tail` says where: `down` clears it, and a
  `let`'s body, a branch, a join block's body and a lambda's body keep or set
  it.

The range probe (§TT44.2) is emitted as the survey said: `fib`'s `n - 1` and
`n - 2` and `clockHand`'s two additions without a wrap, `countFrom`'s and
`indexFrom`'s `i + 1` without one, and every running sum a range check.
`bench/languages/run.sh`, two runs, × Erlang:

| | `fib 27` | `map_sum` | `word_count` | `server_calls` |
|---|---|---|---|---|
| Geng | **1.00–1.01** | 0.67–0.75 | 2.97 | 1.52–1.58 |
| Gleam | 1.10–1.12 | 0.78–0.87 | 4.91–4.92 | 1.25–1.28 |

and with the type test and `bor 0` in tail position as built, `fib 27` over
three runs is **0.93–0.95×** Erlang against Gleam's 1.09–1.11×; the
benchmark's build has no `bor 0` in it.

`fib` is inside D473's line, ahead of Gleam, as are `map_sum` and
`word_count`; `server_calls` is at 1.19–1.26× Gleam, which is D476's.

---

## TT46 · D476 built: a row declared to run in place — 2026-09-26

### TT46.1 · What building it found

§TT44.3 said a declared row needed a second implementation, and building it
first without one, on the reading that `basex`'s gain was in what `one/5`
does around a call, showed which was right. **A declaration alone saves a call
nothing**: `Client.call` declared, and run by `one/5` with continuations that
only record the outcome (no answer closures, token or slot), is 500–503 ns a
call replying to itself against 500–509 undeclared. What `basex` saved was
its own call function, which waited and answered the outcome with no
`OnAnswer` closure, no mapping of the answer to a continuation, and no check
closure around `Fail`. A row that answers at once is where the declaration
alone pays: an `andThen` step over one is 147–150 ns against 163–180.

So a declaration takes either form, in the row's own module:

- **`-geng_direct([{Fn, Arity}])`**: in a tree of one the row answers before
  it returns. `one/5` hands it `geng_rt:direct_succeed/1` and
  `direct_fail/1`, which record the outcome in the dictionary under
  `geng_direct`, and steps on it at once. A second answer ends the tree with
  D447's `{geng_extern_twice, Label}`, and none with
  `{geng_extern_unanswered, Label}`; an answer given anywhere else is dropped,
  as a late answer is (D286). `Process.sleep` is one, since `geng_rt:sleep/2`
  waits in place there.
- **`-geng_direct([{Fn, Arity, Direct}])`**: `Direct` is the module's function
  of the row's Geng arguments alone, which does the whole wait through the
  runtime and answers `{ok, V}` or `{error, E}`. The backend emits it beside
  the start function, its outcome checked as `Succeed` and `Fail` check
  theirs (`geng_rt:direct_outcome/3`), and `one/5` runs it. `Client.call`'s is
  `geng_client:call_direct/3`, over `geng_rt:call/3`.

Both keep §E18: a kill or the parent's exit met in the wait is thrown to
`one/5`, which escalates and is killed as `one_wait` is; a `sys` request is
put back in the mailbox and the wait goes to the row's **ordinary** start
function, whose `request/4` (or `sleep/2`) enters the request already sent
(`geng_adopt`, and the time it had left), so the scheduler answers `sys`, the
reply reaches the call, and the checks the backend wrote around `Succeed` and
`Fail` still apply. In a scope a declared row is the extern it always was.
*Since Dnene252 a kill or the parent's exit is put back as a `sys` request is.*

The build driver (`Terminal.Beam` in the fork) reads every package's
`src/Ext/*.erl` before emitting, `Geng.Beam.Build.directRows` takes the
attribute at the start of a line, and `Build.emitWith` hands the rows to the
backend. 36 rows are declared: `Client.call` with its direct function and
`Client.cast`; every `Table` row; `Process.self`, `send`, `monitorMessage`,
`register`, `whereis`, `sendAfter` and `cancelTimer`; `Beam`'s arguments,
environment and exit code; `Application.getEnv`; `Log`'s three; and in `core`
`Process.sleep`, `Time.now`, `here`, `getZoneName`, `every` and `cancel`,
`Console.write` and `writeErr`, `Random.entropy` and
`Bytes.hostEndianness`. Not declared, since they answer from a process they
spawn: `Process.monitor`, `demonitor` and the supervisor's `startChild` and
`terminateChild`; nor `exitWithCode`, which never answers.

`geng_rt_rules` has ten rows more (91): a declared row answering at once
leaves no slot, fails as the task, and ends the tree answering twice or not
at all; in a scope it is the extern it was; a direct function's call answers
with no request entered, times out, is killed with its bracket's release run,
and answers `sys` with the ordinary start taking the reply; a declared sleep
answers `sys` and still ends. `bench/task-direct/rules_probe.erl`'s six rows
print the same on the build as on `base`.

### TT46.2 · Where `server_calls` stands, and D477 and D478

Six paired runs, each run's Geng time over Gleam's in the same VM:

| | Geng ÷ Gleam | median |
|---|---|---|
| with D476 | 1.14, 1.14, 1.15, 1.12, 1.19, 1.12 | **1.14** |
| and a map node (prototype, `core@Task:map` emitted as one) | 1.05, 1.12, 1.13, 1.14, 1.06, 1.05 | **1.09** |

A run moves by about 5% with where the client's heap settles (§TT18.1),
which is as large as what is left. Gilbert's answers:

- **D477** (route (a)): **`task_map` is a Core primitive**, appended to
  `Core.Prim.allPrims` as code 185, `core`'s `Task.map` declared over it,
  JavaScript's scheduler and the BEAM's each stepping it as a node of its own.
- **D478**: **D473's test is the median of six paired runs of each run's
  Geng ÷ Gleam, at or under 1.10**.

`fib`, `map_sum` and `word_count` pass D478 already; `server_calls` passes
with the map node and not without it.

---

## TT47 · D477 built, and D473's test met — 2026-09-26

### TT47.1 · `task_map`, a Core primitive

As D449 appended `task_context` and `task_with_context`, D477 appends one:

- **the fork**: `TaskMap` after `TaskWithContext` in `Core.Prim`, code 185,
  arity 2, named `task_map`, typed `(a -> b) -> Task x a -> Task x b` in
  `Canonicalize.Prim`; JavaScript builds it as `core`'s Geng did, over
  `andThen` and `succeed` (`_TaskPrim_map`), so JavaScript's scheduler and its
  speed are as they were; `tests/Core/PrimSpec.hs` pins 186 and the new code,
  and `tests/Canonicalize/PrimSpec.hs` its type. The fork's 404 examples hold.
- **`core`**: `Task.map` is `@prim("task_map")`.
- **`Geng.Core.Prim`**: the name, appended; `Geng.Core.Wire` refuses a code
  at or past 186, and `wire.py`'s authored `NoSuchPrim` is 186 (`BA 01`).
- **the BEAM**: `geng_rt`'s `{map, F, T}` node, a `{map, F}` frame that
  success applies and failure passes, in all four of the scheduler's walks
  (`quick`, `one/5`, `step`, `unwind`); `geng_prim:task_map/2`;
  `geng_prim_rules` five rows more (242), one for each walk and a failure
  through each.

**And the five task nodes written in place.** Built this far, `Client.call`'s
reply check still made three remote calls to build its node:
`core@Task:map`, then `geng_prim:task_map`, then `geng_rt:task_map`. D442
writes an arithmetic primitive's `geng_prim` body in place, and a task node's
body is the node: `Geng.Beam.Prim.taskNode` writes `task_succeed`, `task_fail`,
`task_and_then`, `task_on_error` and `task_map` as their tuples. Six pairs on
the same build, `server_calls`' Geng ÷ Gleam: as built median 1.086, with the
nodes in place 1.075, and two remote calls fewer on every task a program makes.

### TT47.2 · D478's measure

`bench/languages/run.sh`, six runs of the build, each run's Geng ÷ Gleam:

| | runs | median |
|---|---|---|
| `fib 27` | 0.866 0.854 0.862 0.899 0.873 0.854 | **0.864** |
| `map_sum 200000` | 0.887 0.940 0.876 0.927 0.977 0.983 | **0.933** |
| `word_count 200000 words` | 0.623 0.620 0.602 0.615 0.631 0.599 | **0.617** |
| `server_calls 100000` | 1.103 1.084 1.059 1.071 1.043 1.111 | **1.078** |

**Every workload is within D473's 1.10**, and `fib`, `map_sum` and
`word_count` are ahead of Gleam. D440's speed item is closed. From §TT10's
first measurement, 4.5–7.3× Erlang on the same four, to 0.6–1.1× Gleam: the
Core inliner and inline primitives (D442), flat constructor tuples (D443), the
scheduler waiting on a request's reply (D445), a task stepped without a
scheduler until it waits (§TT17), allocation off the call path (D448, §TT24),
a tree of one in a loop's arguments (§TT19), waits made in place (D470), range
checks and a range analysis (D474, D475), rows declared to run in place (D476)
and `Task.map` a node (D477).

### TT47.3 · The gates

Seven of ten at the first run, in 2,928 s, and the three were bookkeeping:
`run` at 1,461 pass, 35 diverge and 176 skip, every Geng target and
JavaScript's `_TaskPrim_map` among them; `core-golden` wanted `--update`,
`core.Task`'s digest and six programs' link one or two bindings shorter,
`map`'s lambda being gone, and nothing else moved; `beam`'s link check
compares against those same link goldens, and held once they were updated,
with the prim table at 171 names, each at its code; and `fmt` wanted
`Geng.Core.Prim` formatted. `wire`'s reports moved with the Core. `fmt-fuzz`
left out, since no syntax moved.

## TT48 · `geng_rt_rules`' four timing rows were one late row — 2026-10-23

### TT48.1 · What was measured

The register's "Two BEAM runtime rules fail under load" had become four rows
failing on every full run of the gates since D893 (`m4-puritty.md` §VA3.3,
§VA4.3, §VA5.3), each getting a neighbouring row's answer, and all 111 holding
when `beam.py` ran alone. Three runs of the rules under 48 busy loops on
sixteen cores held all 111, so CPU alone does not make it; the gates also bring
memory, disk and a dozen VMs at once.

It is one row that runs late and three that read its answer. The rows run in
one process and share its mailbox. "sys during a sleep made in place" gives its
tree a 200 ms nap, sleeps 20 ms itself, and asks the tree for its state. When
the VM stalls past the 180 ms between them, the tree has finished: the row
fails, and the tree's `{reported, {ok, done}}` is still in the mailbox. The
next row that reads `{reported, _}` ("sys during a direct function's call",
wanting `{ok, 42}`) takes it and leaves its own; "sys during a declared sleep"
takes that `{ok, 42}` and leaves its `{ok, done}`; "a parent's shutdown", which
wants no report at all, takes the last one. A copy of the rules with that one
20 ms wait made 250 ms gives exactly those four failures, with exactly the
answers the gates' logs record:

| row | wanted | got |
|---|---|---|
| sys during a sleep made in place | `{1,{reported,{ok,done}}}` | `{'EXIT',{noproc,{sys,get_state,…}}}` |
| sys during a direct function's call | `{1,{reported,{ok,42}}}` | `{1,{reported,{ok,done}}}` |
| sys during a declared sleep | `{1,{reported,{ok,done}}}` | `{1,{reported,{ok,42}}}` |
| a parent's shutdown | `{shutdown,[{released,sup}],none}` | `{shutdown,[{released,sup}],{ok,done}}` |

The first sighting (`m3-sweep.md` §SW45.3) is the same chain started one row
later, at the declared sleep, whose `{'EXIT',{normal,…}}` is the tree caught
exiting rather than gone. Nothing here is the runtime: `geng_rt:slept` answers
a `sys` request in place, which every one of these rows holds when it is on
time.

### TT48.2 · What changed

- **A row's leftovers are dropped when it is done.** `row/3` empties the
  mailbox after the row's function returns or throws, so a late row fails
  alone. A tree's report is sent before it exits, so by the time the late row
  has seen the tree gone, its report is already there to drop.
- **The two sleeps a `sys` request must land in are 1 s, not 200 ms**, the
  sleep made in place and the declared one, which is the same widening §TT29
  gave "sys:get_state and a suspend and resume" (30 ms to 300). The rules take
  1.6 s longer.

The same copy with its wait made 1,100 ms, past the new nap, fails that one
row and holds the other 110.

### TT48.3 · The gates

The fifteen beside each other, fmt-fuzz left out since no syntax moved, in
3,975 s: `beam` held all 111 of `geng_rt_rules`' rows, on the first full run
since D893 that it has. Fourteen pass. `optimize` failed one case-run,
`accept/os-signal` on `geng-c`, `threads blocking SIGUSR1 after stop: 2 of
2` where 1 of 2 is recorded: D895's case, not these rules, and alone it holds
five runs of five with `--optimize` and three of three without. It is
registered.

## TT49 · Processes named by string, `Beam.Registry` — built 2026-11-07

### TT49.1 · Why

The collab spike's finding (`collab-spike.md` CS3 item 2): a dynamic child is
registered under its id, an atom, so a process per board costs an atom per
board for the node's life. Gilbert, 2026-11-05: the real program needs a
registry keyed by string before its walking skeleton.

**Dgmk2** — 2026-11-07, Gilbert. **A registry is OTP's `via`, over a
`Beam.Table`-style ETS table, and a supervisor names a child in it.** Picked
over a child with no name that the program registers itself (with
`Process.register`'s shape over a table), because a supervisor that restarts
a child names the new process itself, with nothing for the program to do and
no moment in which the restarted child has no name; and over `pg`, whose
groups are many processes to a name, not one.

### TT49.2 · What was built

```
-- Beam.Supervisor
registry : String -> Child                 -- a registry, registered locally under its id
withRegistry : String -> Child -> Child    -- name the child by its id in that registry

-- Beam.Registry
whereis : String -> String -> Task x (Maybe Pid)   -- registry, name
count : String -> Task x Int
```

- **`geng_registry`** (`packages/beam/src/Ext/geng_registry.erl`) is a
  `gen_server`, locally registered under the registry's name, owning a
  `protected`, `read_concurrency` ETS table of the same name with rows
  `{Name, Pid, Monitor}`. It is the `via` module: `register_name` is a call to
  it, which monitors the process and adds the row unless a live process has
  the name (`no`, which OTP makes `already_started`); a `'DOWN'` takes out
  only the row that monitor made. `whereis_name` reads the table with no
  call, and answers `undefined` for a process that has ended before its
  `'DOWN'` was handled.
- **A child `withRegistry`** starts with `{via, geng_registry, {Registry,
  Id}}`: a server and a state machine through `gen_server`'s and
  `gen_statem`'s own `via` start, so the name is theirs before `init`; a
  worker and a tree once started (`geng_registry:enrol/2`, which kills a new
  process whose name is taken and answers `already_started`). **Under a
  dynamic supervisor its child id is the string**, where any other child's is
  its atom; `terminateChild` looks the string up first and an atom only if one
  already exists, so it makes no atom either. A dynamic supervisor is always
  registered locally, since `startChild` finds it by that name, and so is a
  registry.
- **`Child` gained a field**, `registry : Maybe String`, so its D443 tuple is
  `{child, Id, Registry, Restart, Shutdown, Start}`; `geng_upgrade` reads the
  new shape, matches a worker's or a tree's start with or without the `via`
  argument, and finds a new build's spec by a child's string id as well as by
  its atom. A server's or a machine's id in its messages may be either.
- **A registry that restarts has forgotten every name.** The documentation
  says to put it before the children it names in a `restForOne` supervisor.

### TT49.3 · The case

`corpus/interop/registry` (`beam.py`'s interop step): fifty children named by
strings no atom has, with child ids the same strings; found from Geng and
from Erlang through `via`; a second start of a name, a server's or a
worker's, `AlreadyStarted`; a child killed and restarted under its name; one
terminated by its string and forgotten; an unknown name and an unknown
registry finding nothing and making no atom; and the registry killed, the
pool restarted after it empty, a name opened again from 0.

### TT49.4 · The gates

The eighteen beside each other, fmt-fuzz left out since no syntax moved, in
7,125 s, on a machine also in use: sixteen pass, `beam` with all 34 interop
cases. Two failed on timeouts in code this change does not reach: `wire`,
its codec worker (`harness/core-pass/worker.js`) past 900 s on the
`accessor-through-shape-copy` dump, and `scaling`, `source/declarations
SHAPE=chain native-make` at 64,000 and `source/records SHAPE=update
native-bin` at 4,000. Neither builds a `Beam` module. Run again alone on
an idle machine the same day, both pass: `wire` in 617 s, `scaling` in
1,245 s with 0 failures. All eighteen hold.

## TT50 · `Json` on the BEAM, at OTP's pace — built 2026-11-07

### TT50.1 · What was measured

hangil-collab's class board is 13 MB of JSON: 24,000 items, most a pen
stroke's points. On the BEAM `core`'s `Json` decoded it in 5.1 s and encoded
it in 9.2 s, where OTP's `json` takes 0.63 s and 1.2 s, and a board process
that encoded the board for each person joining missed its 5-second call.
`bench/beam-json` is a document of the same shape, 9.5 MB, and tprof's call
times:

- **Encoding was number formatting.** Ryu in Geng over emulated 64-bit
  arithmetic (`umul128`, `mask64`, `u64_div`): 7.2 s, 28 times OTP's.
- **Parsing was the scanner**, a character at a time (`str_char_at`,
  `char_to_i32`, the digit loop): 2.06 s, 9 times OTP's. JavaScript skips it
  with D215's fast path over `JSON.parse`; nothing did on the BEAM.

### TT50.2 · The decisions

Gilbert, 2026-11-07, as proposed.

- **Dgmk3** — `erlang` rows, each with its Geng body kept (D222), as
  `String.split`'s (D446):
  - `Json.Value.parseWith`, `decodeString`'s fast path, over OTP's
    `json:decode/3`, which is D215's on JavaScript: its callbacks see an
    object's members in source order, so a duplicate key keeps its last
    value at its first position (D213), and hand each number over as its
    text, read by `geng_prim:f64_from_decimal`, the Geng parser's own
    reading (D214), or by `binary_to_integer`/`binary_to_float` where the
    answer is the same. It gives the text back to the Geng parser where
    `json` raises (a text that is not JSON, whose message is the parser's,
    D217; an escape that is a lone surrogate, which OTP refuses and the
    parser makes U+FFFD, D209), where more than whitespace follows the
    value, and where a `-0` is followed by neither a point nor a digit:
    `json` hands `-0` over as `0` and `-0e3` as `0.0e3`, losing the sign. Only `json`'s own errors are caught, so a fault in the row is a
    crash, not a quiet fall back.
  - `String.shortestDigits` (D328), and `Json.Value.number` laid out in one
    step, over `float_to_binary(F, [short])`, the shortest round trip, which
    is also Ryu.
- **Dgmk4** — **amends D227 on the BEAM**: `Json.Value.encode` has an
  `erlang` row too, a walk over the tree as D367 shapes it, writing the
  body's text: the layout, the escapes (`"`, `\`, and below U+0020, five
  short and the rest `\u00xx`), and `number`'s numbers. On JavaScript D227
  stands.

### TT50.3 · What holds them

Not a gate, as `bench/json/fast`'s differential is not (D226), but run by
hand whenever the rows change, each building `Bench` twice: with the rows,
and with `core` as it was before them (`CORE_REF`, `6dee4df`), whose Geng
code is the reference. Not with `GENG_EXTERN_BODIES=1`: the beam backend
does not read it (`Geng/Beam/Build.geng` chooses the externs with bodies
off), so a build under it takes the rows too.

- `check.sh`: JSONTestSuite's parsing and transform files and `extra/`
  (duplicate keys, the forms of `-0`, overflows, lone surrogates in strings
  and keys, trailing text, 5,000-deep arrays, control characters, U+2028),
  359 texts: each decoded tree, and each re-encoded at indents 0, 2, 11 and
  -3, the same. The fast path answers 131 of them itself; the rest, nearly
  all JSONTestSuite's `n_` files, it gives back. The reference answers none
  itself, which is how the run shows it is the reference.
- `floats.sh`: 1,099,534 floats, from random bit patterns, 100,000
  decimals, and the edges (both zeros, 2^31, 1e21, 1e-7, the subnormals, the
  largest, NaN and the infinities), through `Json.Encode.float` and
  `String.fromFloat`: none differs.

**Twice the differential compared a path with itself.** The first build of
the fast path called the object builder curried, where the boundary hands it
over as a function of two arguments, and caught every error: it gave every
text back, and the Geng parser was compared with itself. `check.sh` now
counts the texts the fast path answers. The second time, the reference was
built with `GENG_EXTERN_BODIES=1`, which the beam backend ignores, so the
rows were compared with themselves, and `-0` read as `0` passed; the gates'
`json-kernel-edges` (`float -0, is negative zero`) caught it on `geng-beam`.
The reference is now the earlier `core`, and `check.sh` counts its fast-path
answers too.

**The gates.** `core-golden` moved as CL22.3 says a new extern moves it:
`Json.Value`'s `Inspect` instance is `encode 0`, and a body that names an
extern is not inlined, so `json-instances` keeps a call to it where it had
`encode`'s, and the three links that reach it (`inspect-core-types`,
`json-instances`, `prim-coverage`) gain that binding; the three dependency
hashes move with `core`. Re-recorded. `fmt` and `beam`'s linker check read
the same goldens. `wire`'s `SIZES.txt` grows by `core`'s new lines.

All 18 gates pass. `wire` and `scaling` timed out when every gate ran at
once on gmktec7 (16 threads, about 50 processes) and pass when run alone,
as after §TT49.

### TT50.4 · The numbers

`bench/beam-json/run.sh 20000`, 9.5 MB:

| | before | after | OTP `json` |
|---|---|---|---|
| `decodeString` to a `Value` | 2,057 ms | 461 ms | 245 ms |
| `decodeString` to records | 3,222 ms | 1,047 ms | |
| `encode` | 7,210 ms | 688 ms | 254 ms |

The `-0` scan, a compiled regular expression, costs 4 ms of the parse.

What is left of `encode` is a third the boundary's: `Outbound`'s walk over
the tree on the way in and the check of the text on the way out. What is
left of decoding to records is the decoders, `field` finding a name by a
linear scan (`Json.Decode`'s costs).
