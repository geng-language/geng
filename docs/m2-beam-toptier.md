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
