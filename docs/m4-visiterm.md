# M4 · The native application, visiterm: what it asks of Geng

Status: **§VA2 to §VA6 built 2026-10-23; §VA7 surveyed 2026-10-24 (G7), and Gilbert's choice of A and D built the same day (§VA7.7); §VA8, the core's throughput budget, measured the same day, which ends visiterm's phase 0; §VA9, phase 1's survey, the same day: no immutable grid meets the budget, and `Array.Builder`, which halves it, is not sound on a stale read (§VA9.2); Gilbert took every leaning (§VA9.4), and D903 makes the builder a persistent array (§VA10), built the same day; D904 and D905, a run written in one call and `core`'s one-call builders and encoder, the same day (§VA11); D906, `Unicode.Grapheme` exposed with a state that is one `Int`, the same day (§VA13); D907's measurement of the builder probe on 2026-10-25 (§VA14): one input of thirteen meets the budget, and a cell's handle is where `ls`'s time goes; §VA14.1's first item surveyed in `m4-unique.md` (2026-10-25), and done another way by `m4-own.md` §OW35 (2026-10-26); §VA15, where visiterm's core spends its time on that runtime, surveyed 2026-10-26, with five questions for Gilbert; §VA16 his answers built the same day (D978–D983): the screen's ring holds recent scrollback, six inputs of thirteen meet the budget, and in-place updates of affine records surveyed, with two questions; §VA17 his answers: `Core.Pass.InPlace` writes 80 of the probe's 84 updates of affine records in place (D984–D988), and eight inputs of thirteen meet the budget; §VA18 D14's tail calls made `musttail` calls under clang (D989), and ten inputs of thirteen meet it; §VA19, the three scrolls still over, surveyed, with two changes to the probe and three questions; §VA20 his answers: the two changes and `Builder.rotate` (D990–D992), and eleven inputs of thirteen meet the budget.** visiterm is D797's difficult native
application (D888): a terminal emulator Gilbert will use every day, Linux
first, written in Geng for the native target. It is used on Gilbert's Linux
Mint machine first; RHEL8 is platform 2, which it must also run on (D889).
Its design and its plan live in its own repository and are not repeated here:

- `~/prj/visiterm/docs/synthesis.md`: the language-neutral design, from five
  reference terminals;
- `~/prj/visiterm/docs/geng-plan.md`: the Linux product in Geng, its phases,
  the probes that measured where Geng stood on 2026-10-23, and Gilbert's
  answers. Its G numbers are the changes to Geng it proposes.

This document is the Geng side: each change the application asks of the
language, the compiler, the runtime or a first-party package, surveyed and
built here like any other Geng work, with its decisions. The register's
"The native application: visiterm" section under M4 tracks what is open. As
with the other surveys, a section stays as written when the work lands below
it.

Governing decisions: **D797** (a difficult native application after
refinement types), **D888** (it is visiterm; its documents stay with it, its
Geng work is tracked here), **D889** (native executables run on RHEL8: glibc
2.28, kernel 4.18), **D890** (a package names the C libraries it links through
`pkg-config`), **D893** (a `c` row is checked against how the program calls
it), **D894** (`Time.monotonic` is a `Duration` of whole milliseconds), **D895**
(`geng_main`'s thread blocks every signal a process is sent), **D896**
(`Os.Signal` delivers signals into a `Source`), **D897** (a C thread hands
the program what it has through a post, and `geng_thread_start` makes a
row's thread with every signal blocked), **D898** (a promotion zeroes what
its object never wrote), **D899** (`GENG_GC_PAUSES` writes every
collection), **D900** (a self-contained string or bytes is atomic at every
size), **D901** (visiterm keeps cold scrollback as joined pages), **D902**
(visiterm's core is at least as fast as Alacritty's, headless), **D903** (an
array transient is a persistent array: an older handle reads what it held),
**D904** (G4 is `Array.Builder`, with a run write, a fill and a block move),
**D905** (`core`'s element-at-a-time builders and a code-point encoder),
**D906** (`core` exposes `Unicode.Grapheme`), **D907** (D902 stays the bar),
**D908** (four transient primitives, a run recorded as it is replaced),
**D909** (`Bytes.fromCodePoints` refuses with the index of the first value
that is not a scalar value), **D910** (a memory-bounded case runs on 16 BEAM
schedulers), **D911** (a package's cached build is named for its exposed
modules and platform too), **D912** (`Unicode.Grapheme.State` is one opaque
`Int`, read by `isBoundary`).

---

## VA1 · Where Geng stood, 2026-10-23

`geng-plan.md` §1 has the measurements; in short, with geng-lang at
`218cdf09` and the fork at `6d12eb99`, natively at `-O2`:

| probe | result |
|---|---|
| a pure `c` row, 100 M calls | 100–106 ms, about 1 ns a call |
| a `Task` `c` row answering at once, 10 M calls | 332–341 ms, about 33 ns a call |
| a package's C calling libxcb | works, with the system gcc and `-Wl,--no-as-needed` in `GENG_CFLAGS` (§VA2) |
| 24.3 MB of `ls`-like output into a 160×50 grid of immutable rows | 148–154 ms, about 160 MB/s |
| 2,000,000 cursor-addressed single cells into the same grid | 234–238 ms, about 118 ns a cell |

An AlmaLinux 8 container gives RHEL8's userland (D889): glibc 2.28, HarfBuzz
1.7.5, FreeType 2.9.1, fontconfig 2.13.1, libxcb 1.13.1, libxkbcommon 0.9.1,
ibus 1.5.19, tmux 2.7 packaged (Gilbert's hosts run 3.6), and no xcb-imdkit or
fcitx5 even with EPEL. RHEL8's kernel, 4.18, is not something a container
shows; `~/prj/visiterm/probes/rhel8/inspect.sh` asks a real host.

---

## VA2 · A package names the C libraries it links (D890, D891)

### VA2.1 · What was measured first

The probe's package (`~/prj/visiterm/probes/geng/c-call`) has one `c` row
that calls `xcb_connect`. Built as every native program was:

- **with devbox's clang**, `#include <xcb/xcb.h>` is not found: the Nix
  toolchain searches the Nix store, not `/usr/include`, and a package's
  `src/Ext/*.c` was compiled with no include path of its own;
- **with the system gcc and `GENG_CFLAGS="-lxcb"`**, every xcb symbol is
  undefined: `Terminal.Native` puts `GENG_CFLAGS` before the program's C and
  the packages' objects, so a linker that drops a library nothing before it
  needs, as Ubuntu's does, drops `-lxcb`;
- **with `-Wl,--no-as-needed` ahead of `-lxcb`**, it links and runs.

So the only lever was the application builder's environment, which said
nothing about which package needed the library, and put it where it does not
work.

### VA2.2 · What changed

**The manifest** (`compiler-node`'s `Compiler.Outline`). A package's
`geng.toml`, and a native application's (D891), may have a `[native]` table:

```toml
[native]
pkg-config = ["xcb", "xcb-render"]
```

`pkgConfig` is a field of `PkgOutline` and `AppOutline`. A table with any
other key is refused, as every table's unknown key is. A module name is
letters, digits and `. _ + -`, starting with a letter or digit, since a name
starting with `-` is an option to `pkg-config`; a name given twice is refused.
An application whose `target` is not `native` is refused a non-empty
`pkg-config` (D891), as `erlang-libraries` is off the BEAM (D418). `geng init`
writes none, and `toToml` writes the table when there is one. A package
bundle's JSON keeps no `[native]`, as it keeps no `target`: a build reads a
dependency's `geng.toml`.

**The build** (`Terminal.Native`, and `Main.nativeLinked`, which hands it the
build's packages that name modules, the application first). For each such
package, in order:

1. `pkg-config --cflags <modules>` and `pkg-config --libs <modules>`, split on
   white space;
2. each of its `src/Ext/*.c` compiled with `-c` to an object in the build's
   scratch directory, with every flag the program's own C is compiled with,
   `GENG_CFLAGS` among them, and then the modules' `--cflags`;
3. the link: the program's C, the C of the packages that name no modules, the
   objects, the libraries, then the runtime's `-lpthread -lm`.

A library build (`runtime = "host"`) does the same, its objects compiled with
the library's flags less `-shared` and `-z nodelete`. A package that names no
modules is compiled with the program, exactly as before (D892), so no build
that does not use the table has a different command line.

`pkg-config` is the one on `PATH`, or the one `GENG_PKG_CONFIG` names; its
search path is the environment's, `PKG_CONFIG_PATH`. Three reports are new:

```
-- A PACKAGE'S C LIBRARY IS NOT FOUND ----------------------------------------

github.com/gilramir/probe-c links the C library pkg-config calls no-such-lib, in
its [native] table, and pkg-config does not know it.

Install its development files, or add the directory holding its .pc file to
PKG_CONFIG_PATH.
```

The same heading, for a `pkg-config` that fails for another reason, gives its
status and what it printed; and for an answer holding a backslash, which is how
`pkg-config` writes a space in a path, says that such a path cannot be passed
on yet rather than splitting it wrong. `I CANNOT RUN PKG-CONFIG` names the
package and the program, and says to put `pkg-config` on `PATH` or name one with
`GENG_PKG_CONFIG`. A module the build cannot find is named by asking
`pkg-config --exists` of each module once the whole list has failed, so a build
that succeeds asks nothing extra.

**The toolchain.** geng-lang's `devbox.json` gains `pkg-config` and
`zlib.dev`, from the nixpkgs commit clang and gcc come from. The harness's
native targets set `GENG_PKG_CONFIG` to devbox's `pkg-config` and
`PKG_CONFIG_PATH` to the profile's `share/pkgconfig` and `lib/pkgconfig`
(`harness/run.py`'s `pkg_config_env`), so a gate's library comes from Nix and
never from the machine: Nix's `pkg-config` wrapper, given that path, does not
see `/usr/lib`'s `.pc` files at all (measured: it does not find `xcb`).

### VA2.3 · Decisions

**D890, 2026-10-23 (Gilbert): a package names the C libraries it links
through `pkg-config`**, as `geng-plan.md` G1 proposed: a `[native]` table, its
`pkg-config` list, `--cflags` on that package's C, `--libs` after every
object, an unknown module an error naming the package and the module. Nix
libraries through devbox for development and the gates; a release built in an
AlmaLinux 8 container for D889, its compiler reached through `GENG_CC`, not
yet built.

**D891: a native application may have the table too.** An application's own
`src/Ext/*.c` is compiled into its program like a package's, so it needs its
libraries named the same way; visiterm's C that executes its display lists is
the application's. An application built for another target is refused one,
since nothing would read it.

**D892: only a package that names modules is compiled apart.** Compiling every
package's C on its own would move every native build's command line, and
`cache.py` and the embed gate would measure a change that is not one. A
package whose table is empty or absent stays in the one compile.

### VA2.4 · What it was checked against, and what moved

- The libxcb probe builds with the system gcc and **no `GENG_CFLAGS`**, its
  package naming `xcb`, and prints "xcb: 1 screen(s)" against `DISPLAY=:0`.
  The same C moved into the application, with the application's table naming
  `xcb`, does the same (D891).
- Each report above was produced by hand: an unknown module, `--libs` as a
  module name, a name given twice, `GENG_PKG_CONFIG` naming nothing, and a
  table in a `js` application. The unknown-module and no-`pkg-config` reports
  come only from a build that compiles C, which a reject case's build is not
  (`run.py` compiles a reject case with no `--output`), so they are not in the
  corpus.
- `corpus/accept/native-pkg-config`: a package beside the case,
  `example.com/geng-corpus/zlib-crc`, whose table names `zlib` and whose C
  includes `<zlib.h>`, which only zlib's `--cflags` reach, and calls `crc32`.
  devbox's zlib answers `--libs` with its static directory first, so the link
  takes `libz.a`, which a linker resolves only against objects before it: a
  library ahead of the objects fails this case whatever the linker's
  defaults. Its output, the CRC-32 of the empty string, `hello` and
  `123456789` (0, 907060870 and -873187034, the last being 0xCBF43926 in 32
  bits), was computed by Python's zlib, not by a run. It passes on `geng-c`
  and `geng-c-gc`, and every other target skips it for `os`.
- `corpus/reject/native-pkg-config-not-a-module`: a package whose table names
  `--libs-only-other`, refused where the manifest is read; the wording is
  recorded for `geng-c`.
- The fifteen gates (all but `fmt-fuzz`, the syntax being unchanged) pass on
  the first run beside each other, in 3,892 s: run 3,684 case-runs with its
  55 recorded diverges, suites 41 of 41, the oracle's 7,909 questions, embed
  142 of 149 with 7 skipped, scaling with its 87 expected flags, and the rest
  as before. No output moved. Fork `ef3d5738`, compiler-node `bd88b85`.

### VA2.5 · What it does not do

- A `pkg-config` answer with a space in a path is refused, not passed on.
- `geng package validate` does not ask whether a package's modules exist,
  since what exists is the building machine's business.
- `GENG_CFLAGS` still comes before the objects. It is the application
  builder's, for flags; a library belongs in a table.
- The release toolchain of D889, an AlmaLinux 8 container behind `GENG_CC`,
  is not built: a later section, in visiterm's platform-2 phase.

---

## VA3 · A `c` row is checked against how the program calls it (D893)

### VA3.1 · What was there

`ffi.md` F1 decided that the C toolchain checks a `c` row: the compiler emits a
header with the expected prototype and the implementation includes it. It was
not built (`m3-native.md` §NA31): nothing held a row's C to its declared type,
and a wrong one corrupts memory or answers wrong. `program.c` already declares
each row it calls, `extern int32_t probe_add(int32_t, int32_t);` and
`extern geng_cancel probe_add_task(int32_t, int32_t, geng_wait *);`, but in its
own translation unit, which never sees the row's definition.

Counted the same day: the tree has 74 `c` rows (`core`, `os`, `log`, the
corpus), and 72 of their pointer parameters are written `void *`, as the
program's declarations write every pointer.

### VA3.2 · What changed

- **The backend** (`packages/c-backend`'s `Geng.C.Print`) answers `rows`, the
  text of `geng_rows.h`: `geng.h` and then each row's prototype exactly as
  `program.c` declares it (`rowPrototype`, which `program.c`'s declarations
  now use too). `Terminal.Native.serve` writes it beside `program.c`.
- **The build** (`Terminal.Native.checkRows`) writes, for each `src/Ext/*.c`,
  a file `geng_row_check_<n>.c` holding `#include "<the file>"` and then
  `#include "geng_rows.h"`, and compiles that file in the C's place, in the one
  compile and in a package compiled apart (D892) alike.

The first version passed the header with `-include`, before every file. It
broke `geng.c`: `geng.h`, and the system headers with it, then came before
the `_GNU_SOURCE` the runtime defines first, and `sigset_t` was unknown. A
declaration after a definition that conflicts with it is refused just as one
before it is, so the header goes after, where it can disturb nothing; and the
runtime's and the program's C are not given it at all.

A file's own `#include "…"` still searches its own directory first, since the
included file is where it was; its `#line`s and debug information name it.

**D893: `ffi.md` F1's header is built, included by the build after each
`src/Ext/*.c` and not by the file.** A package's C is unchanged by it, and a
file cannot forget to include it.

### VA3.3 · What it was checked against

- The c-call probe builds and runs as before. Its `probe_add_task` defined
  with an `int64_t` second argument stops the build:

  ```
  probe.native-build/geng_rows.h:14:20: error: conflicting types for 'probe_add_task'
  .../pkg/src/Ext/probe.c:6:13: note: previous definition is here
  ```

  and its pure `probe_add` defined as a `Task` row does too. The report around
  it is `THE C COMPILER REFUSED THIS PROGRAM`, as before.
- No corpus case holds the refusal: a reject case is built with no
  `--output`, so no C is compiled for it (§VA2.4). The gates are the
  measurement that the tree's own rows agree: every native build of the corpus,
  the suites, the probes and the embed libraries compiles every row it reaches
  through the check.
- The fifteen gates beside each other: fourteen pass, `run` with 3,684
  case-runs and its 55 recorded diverges, `embed` 142 of 149 with 7 skipped,
  `native` 12 of 12; no output moved. `beam` failed on four of
  `geng_rt_rules`' timing rows, the family `open-items.md` registers
  ("sys during a declared sleep…"), each row getting its neighbour's answer;
  `beam` alone passes. fmt-fuzz was not run, the syntax being unchanged.

### VA3.4 · What it does not check

- **Which pointer.** Every Geng value that is a pointer is `void *` in the
  prototype, as in `program.c`, so a row taking a `String` where its
  declaration says `Array` compiles. Typed prototypes would catch it, at the
  cost of every row's signature. Registered.
- **A row the program does not call.** The header holds the rows the program
  reaches; a package's row that nothing calls is checked by the first program
  that calls it.

## VA4 · `Time.monotonic` is built (D894)

### VA4.1 · What was there

P1 names a monotonic clock among the effects every executing runtime has, and
its table gives `Time.monotonic : Task x Duration`. D339 amended P1 to what was
built, which had no such clock, and registered one "when a program needs
one", sketched over `process.hrtime.bigint` and
`erlang:monotonic_time(nanosecond)`, answering nanoseconds. visiterm is that
program (G6): frame pacing, the paint cooldown after output and the
synchronized-output timeout each measure how long since something happened,
and the wall clock moves when someone sets it.

### VA4.2 · What changed

```gren
monotonic : Task x Duration
monotonic =
  monotonicWith milliseconds

@extern(js, "Time", "monotonic")
@extern(erlang, "geng_core_time", "monotonic")
@extern(c, "geng_core_time_monotonic")
monotonicWith : (Int64 -> duration) -> Task x duration
```

`now`'s shape, D192's builder: a `Duration` is a Geng value, so each row is
handed the function that builds one. The rows:

| target | reads | note |
|---|---|---|
| JavaScript | `performance.now()`, floored | on node and in browsers; `process.hrtime` is node's alone. Zero is when the program started |
| BEAM | `erlang:monotonic_time(millisecond)` | a direct row (D476), as `now` is. Zero is the node's to choose and is often far below it |
| C | `clock_gettime(CLOCK_MONOTONIC)`, in integers | the clock the runtime's timers already use (`geng_now_monotonic`) |

**D894: `Time.monotonic` is P1's `Task x Duration`, a `Duration` of whole
milliseconds since a moment the host chooses, and only differences between
two readings mean anything.** D339's sketch answered nanoseconds. Not taken:
`Duration` is the type `Time` has for a length of time, `Process.sleep` and
the timers take milliseconds, and so does `poll`'s timeout, which is what
visiterm computes from the clock. A second, finer clock is a separate row if
a measurement ever needs one; none does yet.

### VA4.3 · What it was checked against

- `corpus/accept/time-monotonic`: a thousand readings in a row never go
  backwards, and a 20 ms sleep measures at least 15 ms and under ten seconds.
  The lower bound is `core-time`'s, for node's timers, which can fire a
  millisecond early. It passes on all eleven of the fork's targets, the BEAM
  and native among them, and under `GENG_GC_STRESS`; stock skips it (the
  `time-monotonic` feature).
- `geng_core_ext_rules`: a row calls `geng_core_time:monotonic/3` with a
  builder and holds its reading between two of the node's own.
- `core-golden`: `core.Time`'s Core moves in every case that links it, and
  nothing else; the goldens are re-recorded.
- The fifteen gates beside each other: twelve pass on the first run, `run`
  with 3,696 case-runs and its 55 recorded diverges. `core-golden` and `fmt`
  failed on `core.Time`'s hashes, recorded first for the new case alone, and
  pass with all of them recorded; `beam` failed on the same four timing rows
  as §VA3.3's run and passes beside those two, its `geng_core_ext_rules`
  16 of 16. fmt-fuzz was not run, the syntax being unchanged.

## VA5 · Signals are events (D895, D896)

### VA5.1 · What was measured first

visiterm must close its shells in order on `SIGTERM` and `SIGHUP` (G2), and a
native program could not take a signal at all: the runtime handled `SIGSEGV`
and `SIGBUS` for the stack's guard, and every other signal ended the program
with no release handler run. The plan's proposal was a row that blocks the
signal and reads it from a `signalfd` in the scheduler's `poll`.

`~/prj/visiterm/probes/geng/signal` is that row and nothing else:
`blockHere` blocks `SIGTERM` on the calling thread, `waitFor` opens a
`signalfd` for it and waits in `poll` through `geng_io_wait`, and `run.sh`
starts the program 20 times and sends each `SIGTERM` once it has printed its
pid.

| build | 20 runs |
|---|---|
| the row as proposed | 20 killed, status 143 |
| `SIGTERM` also blocked on the process's first thread, by a constructor | 20 read the signal from the `signalfd`, status 0 |

A native program runs on two threads (D489): `geng_main`'s, which waits in
`GC_pthread_join`, and the program's, with its 1 GiB stack, which every row
runs on. A `signalfd` reads only a signal that is pending, and a signal
pending on the process stays pending only while every thread blocks it:
with the program's thread blocking `SIGTERM`, the kernel hands it to
`geng_main`'s thread, which does not, and its default ends the process. So
the proposal could not work from a package alone.

### VA5.2 · What changed

**D895: `geng_main`'s thread blocks every signal a process is sent before it
makes the program's thread, and the program's thread starts by setting the
mask the process started with.** The program's thread is then the only one
the kernel can hand a signal to, so what a signal does is decided there
alone: a signal the program does not block does its default, as before, and
one it blocks stays pending for a `signalfd`. Left unblocked on
`geng_main`'s thread are the faults a thread raises in itself (`SIGSEGV`,
`SIGBUS`, `SIGFPE`, `SIGILL`, `SIGTRAP`, `SIGSYS`, `SIGABRT`) and Boehm's
signals for stopping the thread during a collection
(`GC_get_suspend_signal`, `GC_get_thr_restart_signal`). Blocking before the
program's thread exists, rather than after, leaves no moment in which the
program has blocked a signal and `geng_main`'s thread has not. A library
(`runtime = "host"`) has no `geng_main`: its host owns the signals.

**D896: `Os.Signal`, in `os`, delivers the signals a program listens for into
a `Source`, as `Time.every` delivers ticks.**

```gren
type Signal = Hangup | Interrupt | Quit | Terminate | User1 | User2

initialize : Task x Permission          -- @capability
listen : Permission -> Array Signal -> Source msg -> (Signal -> msg) -> Task Error Listener
stop : Listener -> Task x {}
```

- **A capability.** A signal is the whole program's, so taking one needs a
  `Permission` only the application can make (D258), as `Os.Process`'s.
- **One `signalfd`.** The listeners are a list in C; the signals any of them
  listens for are blocked on the program's thread and read from one
  `signalfd`, which the scheduler's `poll` waits on while anything listens.
  Each signal read goes to every listener for it. Listening is not a quiet
  wait (D774): a program whose `main` waits only for a signal is waiting,
  not stalled.
- **Giving a signal back.** When a listener stops, or its source is closed,
  a signal nobody listens for any more is unblocked again, after what is
  pending on the `signalfd` has been read and delivered to the listeners
  left. One for the stopped listener alone is dropped rather than ending the
  program after the fact.
- **Failing.** `listen` fails with `Os.Error` when the `signalfd` cannot be
  opened (`EMFILE`, `ENFILE`, `ENOMEM`), with nothing blocked.
- **Six signals.** `SIGKILL` and `SIGSTOP` cannot be caught; `SIGCHLD` is not
  needed, since `Os.Process` waits on pidfds; `SIGPIPE` is answered as
  `EPIPE` already (D527). `SIGWINCH` is what a terminal sends, not what it
  receives.
- **What it does not change.** A signal the program was started with ignored
  stays ignored, as `nohup` means and as a shell ignores `SIGINT` for a
  background job: the probe's `SIGINT` from a shell's `&` job was never
  delivered, `SigIgn` 0x6. A child starts with an empty mask, which
  `Os.Process` already gave it (D531); visiterm's PTY spawn, which is its
  own C, must do the same.

### VA5.3 · What it was checked against

- The probe, with D895 and without its constructor: 20 of 20 read
  `SIGTERM`; `SIGUSR1`, which it does not block, still ends it with 138.
  `/proc`'s masks: `geng_main`'s thread `fffffffe1f7bfa07`, everything but
  the faults and Boehm's two; the program's `0x4000`, `SIGTERM` alone.
- `corpus/accept/os-signal`, on `geng-c` and `geng-c-gc`: a child shell
  sends `SIGUSR1`, `SIGTERM` and `SIGUSR2` to the program, and each arrives
  in the source, `SIGUSR2` to both of two listeners; a child started while
  listening blocks nothing; with one of `SIGUSR2`'s sources closed the other
  still gets it; both threads block `SIGUSR1` while it is listened for and
  one of two after `stop` (stopped twice, which is not an error); and
  `SIGUSR1` sent after that ends the program by its default, the case's
  status. Ten runs of ten pass. UBSan found `1 << 31` in the first version
  of the row's set arithmetic, which is unsigned since.
- The fifteen gates beside each other: fourteen pass, `run` with 3,708
  case-runs and its 55 recorded diverges, `native`, `embed` and `suites` on
  the new `geng_main`; no output moved. `beam` failed on §VA3.3's four timing
  rows again and passes alone. fmt-fuzz was not run, the syntax being
  unchanged.

### VA5.4 · What it does not do

- **A thread a C row makes.** It starts with the program's thread's mask,
  which blocks only what the program listened for when the thread was made.
  A signal listened for later can be handed to it, and its default ends the
  program, as §VA5.1's was by `geng_main`'s thread. A row's thread must
  block every signal; G5's helper for answering from another thread will
  make its threads so. Whether any library visiterm links makes threads of
  its own is not yet looked at, and is visiterm's to check.
- **`node` and `beam`.** `os` is native's; the register holds the same
  module for the other two.

### VA5.5 · The case read `posix_spawn`'s mask — 2026-10-23

Beside the gates of `m2-beam-toptier.md` §TT48, `optimize` read
`threads blocking SIGUSR1 after stop: 2 of 2` once, and alone the case held
eight runs of eight. `Signal.stop` is not late: it gives the signal back and
unblocks it on the program's thread before it answers. The reading is.

The case's shell is started by `Process.run`, which is `posix_spawn`, and
glibc's `posix_spawn` blocks every signal on the calling thread around its
`clone` and restores the mask only once the child has `exec`'d. The child is
the shell that reads `/proc/$PPID/task/*/status`; under load it can get
there before the parent's thread has run again to restore it. A C program
doing only that, a `posix_spawn`ed shell reading its parent's `SigBlk` with
`SIGUSR1` never blocked, against glibc 2.39:

| | runs reading `SIGUSR1` blocked |
|---|---|
| idle | 0 of 300 |
| 48 busy loops on 16 cores | 4 of 300, each `fffffffffffbfeff`: everything but `SIGKILL` and `SIGSTOP` |

The same window can make "2 of 2 while listening" true for the wrong reason;
that line is held by `SIGUSR1 sent: User1` as well, which only a blocked,
read signal gives.

**The check waits for the window to close.** A thread inside it blocks
`SIGSEGV`, which neither of the program's threads otherwise does
(`geng_main`'s leaves the faults unblocked, §VA5.2; the program's starts
with the process's mask), so the shell reads every thread's mask until none
blocks `SIGSEGV`, 10 ms apart, and counts `SIGUSR1` then. It reads only
each mask's last four hex digits, signals 1 to 16: `dash` takes a mask past
`7fffffffffffffff`, as `geng_main`'s thread's is, as `7fffffffffffffff`,
every bit set. The first version of the wait read whole masks and so never
ended; the old count of `SIGUSR1` was right only because `geng_main`'s
thread does block it. The runtime is unchanged.

Checked: under 48 busy loops on sixteen cores the case holds six runs of
six on `geng-c`, three with `--optimize`; on every target that has `os`
(`geng-c`, `geng-c-gc`) with and without `--optimize`. With the row's
`SIG_UNBLOCK` taken out of `update`, it prints `threads blocking SIGUSR1
after stop: 2 of 2` and `the program went on`, so the wait does not hide a
signal `stop` fails to give back. `fmt` and `cache` hold the case; no
golden names it.

---

## VA6 · A C thread answers through a post (D897)

### VA6.1 · What was measured first

G5 asks for one runtime call through which a C thread completes a row's
`Task`, so that each package does not write its own eventfd and queue. The
plan's §3.1 said the pattern already worked by hand: a row starts a thread,
the thread does its blocking work and writes an eventfd the loop waits on,
and the loop answers the wait the row was handed. It does not.

`~/prj/visiterm/probes/geng/answer` is that pattern: a hundred rows each
start a thread that sleeps 200 ms and writes its eventfd, while the program
builds 20,000 arrays of a thousand records. The row keeps the `geng_wait *`
it was handed in the `malloc`'d job it gives the thread.

| build | 5 runs |
|---|---|
| the wait kept in `malloc`'d memory | 5 killed, `SIGSEGV` in `geng_succeed`, from the eventfd's `ready` |
| the wait also held from a static array | 5 answered, the sum right |

A wait is a Geng object like any other: the nursery moves it at a minor
collection, and keeps it only while something it scans points at it — the
program thread's stack, the program's static data, objects it has reached
(`m3-memory.md` §MM12). `malloc`'d memory is none of these, so after the first collection
the job's pointer names a forwarding header or a freed chunk. A package can
get it right — the signal rows hold their listeners from a static, in the
old generation (§VA5.2) — but only by knowing the collector's rules, and a
thread that touched the wait itself, or allocated, would be wrong in a way
no build catches.

The threads the probe started also inherit the program thread's mask, which
§VA5.4 had already registered: a signal listened for after the thread starts
may be handed to it, and end the program.

### VA6.2 · What changed

**D897: a C thread hands what it has for the program to a *post*, which the
program's thread opens and the scheduler's loop delivers; and
`geng_thread_start` makes a row's thread with every signal blocked.** In
`geng.h`:

```c
geng_post *geng_post_open(void (*ready)(void *env, void *message),
                          void (*drop)(void *message), void *env);
int geng_post_send(geng_post *post, void *message);    /* any thread */
void geng_post_done(geng_post *post);                  /* any thread */
void geng_post_close(geng_post *post);
int geng_thread_start(void *(*run)(void *arg), void *arg);
```

- **What a thread holds.** Only the post. It is allocated old, so it never
  moves, and a static list holds it until both its holders have let go, so
  it never dies under a sender's pointer. Its environment, which `ready`
  and `drop` are handed, may be any Geng object — the wait, a `Source` —
  and is reached through the post, by the program's thread only.
- **Messages.** A message is a pointer the sender owns. Once
  `geng_post_send` answers 1 it is the runtime's, handed to exactly one of
  `ready` or `drop` on the program's thread, in the order sent; a post that
  is closed answers 0 and the message stays the sender's. `ready` turns the
  message into Geng values, as any row does, and answers, emits or both.
- **Two holders.** The program's thread lets go with `geng_post_close`
  (a row's cancel does it: a race's loser, a killed process), after which
  no `ready` runs and what is queued goes to `drop`. The senders let go with
  `geng_post_done`, once, after their last send.
- **The stall rule.** A post the senders still hold and the program has not
  closed is a wait, as a descriptor is (D527): `main` waiting on it is not
  stalled. A post whose senders are done is not, so a thread that ends
  without sending what it owed is reported as the stall it causes (D263),
  not a hang.
- **One eventfd for every post**, made at the first `geng_post_open` and
  waited on beside the descriptors. A send wakes the loop only when it finds
  the queue empty, since the loop takes the whole queue at once.
- **`geng_thread_start`** makes a detached thread blocking every signal but
  the faults a thread raises in itself, the mask `geng_main`'s thread has
  (D895). Blocked around `pthread_create` and restored, since glibc 2.28,
  RHEL8's, has no `pthread_attr_setsigmask_np`. The thread is the C
  library's and not the collector's: `geng_rt.c` is compiled without
  `GC_THREADS`, so Boehm neither scans nor stops it, which is right for a
  thread that holds no Geng object, and is why it may hold none.

Not taken:

- **A one-shot call, `geng_answer_from_thread(wait, …)`**, as G5 sketched.
  A thread could only hand it a `geng_slot`, and every slot that is not a
  scalar is a Geng object the thread cannot make. The post leaves the
  conversion to `ready`, on the program's thread, and serves a stream as well
  as an answer: `fonts`' fallback discovery and an X event thread are
  streams. A row answering once is a dozen lines (`geng.h` has them).
- **A descriptor per post.** One eventfd is one entry in `poll` however many
  rows are waiting.

### VA6.3 · What it costs

`probes/geng/answer/app/src/Bench.geng`, at `-O2`, three runs each:

| | before coalescing wakes | after |
|---|---|---|
| a million messages from one thread into a `Source`, read with `Source.next` | 529–537 ms | 166–175 ms, about 170 ns a message |
| two thousand rows in turn, each a thread started that answers at once | 162–165 ms | 163–166 ms, about 82 µs a row |

Before coalescing every send wrote the eventfd, a system call each. A row's
82 µs is the thread's start and end; a package that answers often keeps its
thread and sends to a post per request.

### VA6.4 · What it does not do

- **A library.** `runtime = "host"` has no scheduler loop, so nothing
  delivers a post's messages; no `Task` crosses a library's boundary
  (D620, `m3-embed.md`).
- **A sender that never lets go.** A post is freed when both holders have
  let go, so one whose thread never calls `geng_post_done` stays in the list,
  a few words, for the whole run. A send after `geng_post_done` is a defect
  of the sender the runtime cannot see.
- **ThreadSanitizer.** The post's shared state is three counts and a queue
  under one mutex, and the probe holds 30 runs of 30 under load (§VA6.5),
  but TSan was not run: the runtime's Boehm is not built for it.
- **`node` and `beam`.** A JavaScript row's callback and an Erlang process
  are what a thread is here; neither needs a post.

### VA6.5 · What it was checked against

- The probe's `run.sh`: the wait kept in `malloc`'d memory, 5 of 5 killed;
  held from a static, 5 of 5 answered; through a post, 5 of 5, and its fifty
  races each refuse the slow thread's late answer. Under sixteen busy loops on
  sixteen cores the post build gives the same output 30 runs of 30.
- `corpus/accept/c-post`, on `geng-c` and `geng-c-gc`: a hundred threads'
  answers while the program allocates 3,000 arrays of a thousand records;
  fifty races whose fifty losers' answers are refused; a hundred thousand
  messages from one thread into a `Source`, in order; and a thread from
  `geng_thread_start` blocking `SIGTERM` and `SIGUSR1` but not `SIGSEGV`.
  `corpus/accept/c-post-stall`: a thread that lets go of its post without
  answering leaves `main` stalled, status 1 and D263's line.
- Three mutations of the runtime, each caught: a post that always counts
  as a wait (`c-post-stall` hangs until the harness's timeout); a close that
  does not close (`c-post` reads 0 answers refused); `geng_thread_start`
  without its mask (`c-post` reads `no`).
- The fifteen gates beside each other: 15 of 15 on the first run, `run` with
  3,732 case-runs and its 55 recorded diverges, `optimize` with its 4.
  fmt-fuzz was not run, the syntax being unchanged.

---

## VA7 · GC pauses on a heap like visiterm's (G7)

Surveyed 2026-10-24. **The pauses are over the plan's budget in the shape the
plan measures**, and the measuring found a leak first, which is fixed here
(D898). The options for the pauses are §VA7.6's, for Gilbert; none is taken.

### VA7.1 · How it was measured

**D899: `GENG_GC_PAUSES=<file>` makes a native program write every
collection it ran, at exit**, one line each: `m` for a minor collection, `f`
for a full one (Boehm's), its start on `CLOCK_MONOTONIC` in µs (the clock
`Time.monotonic` reads, D894), its wall time, a full one's marking time, and
the bytes a minor one promoted or the heap a full one ended at. A full
collection Boehm runs inside a minor one, while promoting, is written as
well and marked nested; the minor one's time includes it. The minor ones are
timed around `minor()`, the full ones by Boehm's
`GC_set_on_collection_event`. With the variable unset the cost is a branch a
minor collection. It is a diagnostic, like `GENG_NURSERY_STATS`, and is how
visiterm's soak tests will watch pauses.

**The probe**, `~/prj/visiterm/probes/geng/gcpause`, is the grid probe's
parser (§VA1) grown into panes. Each pane has a 160×50 screen of `Array Int`
rows and a scrollback of rows in pages of 256, filled to 100,000 lines
before anything is timed. A row that scrolls off the screen goes to the
scrollback as the plan's cold row (`ROWS=packed`: its text as a `Bytes`, its
attribute runs as another), or as its cells trimmed of trailing blanks
(`ROWS=cells`). The pages are a queue (`BACK=queue`: `pushLast` the new page,
`dropFirst` the oldest) or a ring (`BACK=ring`: `Array.set` over the oldest).
Then pane 0 takes 200 MB of `ls`-like output with colour, in 64 KB reads, one
read a step of the task, as a `cat` of a large file would arrive while the
other panes sit idle. `run.py` runs a matrix and keeps the pauses that start
within the `cat`. Every run is under `systemd-run`'s `MemoryMax`.

The probe's own throughput, about 31 MB/s packed and 70 MB/s as cells, is
not phase 0 item 7's number: packing a row a byte at a time with
`Bytes.Encode` is most of it. What matters here is that it allocates a lot,
54 GB in a 6.5 s `cat`, which is a heavy load on a collector, not a light one.

### VA7.2 · A leak first: the nursery's leftover words (D898)

The first run, one pane, packed rows, a queue, had Boehm's heap at 52 MB when
the `cat` began and at 908 MB when it ended, while the scrollback held 100,000
rows throughout. The longest full collection was 98 ms. With 10,000 lines of
scrollback instead the heap stayed at 28–68 MB, so whatever kept rows needed
the larger heap to run away.

A census (`patches/census.patch` in the probe: at the Nth full collection,
Boehm's reachable objects by size, and the chain of objects that holds the
oldest row whose text is still reachable) gave, with the ring:

| | live | objects | the oldest row reachable |
|---|---:|---:|---|
| before | 396 MB | 5,136,893 | about 1.7 M of the 1.94 M rows the `cat` made |
| after D898 | 23 MB | 306,699 | none older than the ring |

The chain from an old row upward was always the same shape: a row's text
held by **word 19 of another row's text**, a `Bytes` of 160 bytes whose data
ended at byte 154; that row by a page buffer; the page by an old ring of
pages; the ring by word 13 of another text; and so on to a root. Three places
put words the program never wrote into a Boehm object that Boehm scans:

1. **The end of a `String` or `Bytes`.** The nursery's memory is not zeroed
   (D561), and an object's body is rounded up to a word. A promotion copies the
   whole body, so the bytes past the last character are whatever the nursery
   held there before, often part of an old pointer. A small string is not
   atomic (it comes from Boehm's pointer free lists, §CL18), so Boehm reads
   that word, its low bytes text and its high bytes an old address, as a
   pointer into whatever object lies near it. With every displacement below
   4 KB registered (D521), it keeps that object.
2. **An append buffer's room** (D607). `arr_append` makes a buffer with room
   on one side and writes only from `front` to `used`; the rest is the
   nursery's leftovers, and the promotion copies them too. A page built by
   `pushLast` to 256 rows sits in a buffer of 318.
3. **The last word of a granule.** A copy of up to 256 bytes comes from
   Boehm's lists 16 bytes at a time, and a body an odd number of words long
   leaves the granule's last word as the list's object had it. The census
   found list objects holding old text, so they are not always cleared.

In a heap of ring versions, pages and rows, each leftover is a chance to
keep a page, and a page has 256 more rows to carry leftovers of their own: at
100,000 rows the chain closed and nothing the `cat` scrolled away was freed.

**D898: a promotion zeroes what its object never wrote.** In `forward`, a
string's or a bytes' copy past its last byte, and a pointer buffer's copy
outside `[front, used)`; in `copy_alloc`, the last word of a granule the body
does not reach. A young object is unchanged: the chunks in use are Boehm's
roots and still hold leftovers, but only until the next minor collection.
The cost is a `memset` of a few bytes a promoted string and of a buffer's
room, which no timing in §VA7.3 could separate from noise.

Measured step by step (one pane, packed, the longest full collection in the
`cat` and the heap at its end):

| | queue | ring |
|---|---|---|
| before | 57 ms, 564 MB | 64 ms, 556 MB |
| the buffer's room zeroed where it is made (an experiment) | 19 ms, 164 MB | 69 ms, 420 MB and growing |
| D898 | 18 ms, 124 MB | 12 ms, 100 MB |

**How it is held**: `corpus/accept/gc-leftover-words`, the same scrollback
small and portable: 4,000,000 short `String` rows through pages of 256 built
with `pushLast` and a ring of 400 written with `Array.set`, under a bound of
250 MB on peak memory. `geng-c` peaks at 111 MB with D898 and at 657 MB
without it (279 MB at 2,000,000 rows: it grows with the rows). node peaks at
177–181 MB and the BEAM at 150. `geng-c-gc` skips it (`SLOW`): collecting
102,400 live rows every thousand allocations does not finish, and that
build's Boehm objects are typed, so no leftover is read as a pointer there.
`geng-hs-nopasses` and `geng-hs-spec` keep something on node that grows with
the rows, 590 MB, and live (node with a 300 MB old space runs out), so they
are recorded with a bound of their own and registered; what they keep was not
looked into.

Not fixed: **a `geng_slot`'s padding.** Its `shape` is 4 bytes of an 8-byte
word, and a slot written as a compound literal may leave the other 4 as the
stack had them; a slot array that is promoted, or an `ANY` object, carries
them to Boehm, where the word can read as a pointer. Rarer than a string's
end, and registered.

### VA7.3 · The pauses

With D898, one run each (the longest pauses repeat to within a few percent
between runs), 100,000 lines of scrollback a pane, a 200 MB `cat` into pane 0:

| rows, scrollback | panes | rows held | heap | longest full | its marking | fulls in the `cat` | minor p99 |
|---|---:|---:|---:|---:|---:|---:|---:|
| packed, queue | 1 | 100 k | 124 MB | 18.0 ms | 14.0 | 19 | 0.13 ms |
| | 4 | 400 k | 284 MB | 31.4 | 24.7 | 9 | 0.12 |
| | 8 | 800 k | 532 MB | 60.5 | 50.5 | 5 | 0.15 |
| packed, ring | 1 | 100 k | 100 MB | 11.8 | 8.8 | 27 | 0.12 |
| | 4 | 400 k | 276 MB | 35.8 | 30.1 | 9 | 0.13 |
| | 8 | 800 k | 524 MB | 57.4 | 45.2 | 5 | 0.14 |
| cells, queue | 1 | 100 k | 212 MB | 16.0 | 9.7 | 28 | 0.30 |
| | 4 | 400 k | 588 MB | 38.0 | 26.8 | 14 | 0.31 |
| | 8 | 800 k | 1,044 MB | 61.1 | 41.7 | 10 | 0.32 |
| cells, ring | 1 | 100 k | 180 MB | 13.9 | 9.1 | 36 | 0.29 |
| | 4 | 400 k | 500 MB | 36.1 | 27.2 | 20 | 0.28 |
| | 8 | 800 k | 1,116 MB | 61.8 | 43.8 | 7 | 0.32 |

- **Minor collections are not the problem.** Their 99th percentile is
  0.12–0.32 ms, and their median 0.05 ms packed, 0.12 ms as cells, well
  inside the 4 ms goal. A minor collection longer than that is one Boehm ran
  a full collection inside.
- **Full collections are.** Boehm marks the whole old heap with the program
  stopped, on one thread (D558), about 7.5 ms for each 100,000 rows of
  scrollback, so one pane is at the budget and four are twice over it. At 4
  panes a full collection comes about every 0.7 s of a heavy `cat`, and none
  comes while the program is idle, since only allocation starts one. The
  longest read of the `cat` is the longest pause plus 1–2 ms.
- **Most of it is marking**: 75–85% of a full collection with packed rows,
  60–72% with cells, the rest
  stopping the world and starting the sweep.
- **A queue of pages keeps more than it holds**: 39.5 MB live where the
  ring keeps 23 MB for the same rows. `dropFirst` answers a view while it
  keeps no more than four times what it holds (D705), and `pushLast` appends
  in place, so the dropped pages stay in the buffer until it is copied. That is
  D705 working as designed; visiterm should use the ring.
- **What Boehm marks is nearly all "pointer" objects**: of the in-use heap
  `GC_PRINT_STATS` counts, 2–16 MB is atomic and the rest is scanned word by
  word, the rows' text with it, since a string under 256 bytes comes from the
  pointer free lists.

### VA7.4 · What three cheap changes do

Each an experiment, not a decision: the two runtime ones are
`patches/options.patch` in the probe (`GENG_MARKERS=n` sets Boehm's marker
threads; `GENG_ATOMIC_BYTES=1` promotes every self-contained string or bytes
from Boehm's atomic allocator), the third a variant of the probe
(`ROWS=page`: when a page fills, its rows' texts are joined into one `Bytes`
and their attribute runs into another, WezTerm's cold rows, so a page is a
few objects instead of about a thousand). Packed rows, the ring, the longest
pause in the `cat`:

| | 4 panes | heap | 8 panes | heap |
|---|---:|---:|---:|---:|
| as built (§VA7.3) | 35.9 ms | 268 MB | 56.6 ms | 524 MB |
| 4 markers | 19.0 | 268 | 27.9 | 524 |
| 8 markers | 14.6 | 268 | 22.7 | 524 |
| atomic strings and bytes | 18.7 | 148 | 33.2 | 284 |
| atomic, and 4 markers | 15.7 | 148 | 20.9 | 308 |
| rows as cells, 4 markers | 24.5 | 500 | 35.1 | 996 |
| **a page joined into one `Bytes`** | **4.5** | **60** | **4.1** | **108** |
| a page joined, and 4 markers | 2.7 | 60 | 4.0 | 108 |

The joined page is under the 16 ms budget at eight panes and at the 4 ms goal,
with a fifth of the memory. Its heap is small enough that Boehm collects
more often, 127–142 full collections in a run where packed rows had 14–17,
and each one is short. Markers halve the pause and no more; atomic strings
take half of it away and half the memory with it.

### VA7.5 · What it does not measure

- **visiterm's real heap**: style tables, the glyph cache's keys, the display
  list, tmux's state. The probe's heap is scrollback and screens, which the
  plan says is most of it.
- **Rendering** and frame cost on the one loop, phase 2's measurement.
- **RHEL8's VM**, whose cores and memory speed are not known; marking is
  memory-bound, and markers need cores the VM may not have.
- **Repeated runs.** One run a row; the full collections in a run, 5 to 142 of
  them, vary within a run more than between runs.

### VA7.6 · For Gilbert

Gilbert asked (2026-10-24) for a wide discussion before anything is chosen if
G7 came in over the budget. It did: one pane is at 16 ms, four at 31–38 ms,
eight at 57–62 ms. Every pause over the budget is a Boehm full collection;
the minor ones are 0.3 ms at worst. The options, across the design:

**visiterm's own data**

- **A. Cold pages joined into one `Bytes`** (measured: 4.5 ms at 4 panes,
  4.1 at 8, a fifth of the memory). No Geng change. The plan's §3.3 already
  wants cold rows compressed; this makes the page, not the row, the unit. A
  cold row is then read by slicing its page, and reflow or search decodes a
  page at a time. Hot rows, the screen and the page being filled, stay `Array
  Int`.
- **B. Cold scrollback outside the Geng heap**, in C memory behind a handle,
  G3's rule for long-lived objects. Nothing to mark at all, at the cost of a
  row to read a page and a table to free them; A gets most of it in pure Geng.
- **C. One process per pane** rather than per window. A heap is one pane's
  (12–18 ms, at the budget, not under it), at the cost of tmux `-CC`, which
  needs a window's panes in one process.

**The runtime**

- **D. Atomic self-contained strings and bytes** (measured: half the pause and
  half the heap). A string or bytes whose data is in itself holds no pointer,
  and Boehm need not read it: no text misread as a pointer, no leftover
  either, and binary `Bytes`, which visiterm's cells and runs will be, cannot
  keep anything by accident. An atomic list beside the pointer lists in
  `copy_alloc`. Worth doing whatever else is chosen.
- **E. Parallel marking** (D558's question again; measured: 4 markers halve
  the pause, 8 take a little more). A setting, at the cost of cores while
  marking, which RHEL8's VM may not have. A knob, not the answer.
- **F. Collecting when idle.** The loop knows when it has nothing ready; a full
  collection there, when the heap has grown since the last, moves most of
  them out of the way of input. It does not help during a long `cat`, which is
  where the pauses are, but makes them rarer everywhere else. Small.
- **G. Incremental marking in Boehm** (`GC_enable_incremental` with
  `GC_set_time_limit`, manual dirty bits). Bounds each step's pause. §MM5
  measured its generational mode 2× slower and found it crashing on writes
  the runtime does not report; the barrier now has a known, short list of
  sites, but the scheduler's `ANY` objects are written often. Expected cost
  high; not measured now.
- **H. Boehm's typed allocation everywhere.** `geng-c-gc` already allocates
  every Boehm object with its header's map as Boehm's descriptor, so Boehm
  reads only the words that are pointers. That ends D898's class of leak
  wherever it is left, and the text in rows is never read. Not measured for
  speed; typed allocation is slower to allocate and may mark no faster.

**The collector itself**

- **I. An old generation of Geng's own**, a mark-region heap (Immix) with
  precise layouts, which the header word (D559) already gives, marked
  incrementally or on a second thread. Geng's objects are written only while
  built, so a snapshot barrier sits at the short list of mutating sites. The
  long-term answer to pauses and to conservative leaks both, and months of
  work.
- **J. Reference counting with reuse** (D525's first arm), which has no
  marking pauses at all, though freeing a large structure at once is a pause
  of its own. Reopens D5.

**The language and the compiler**

- **K. Threads**, as Gilbert offered (§9.1 of the plan): a pane's VT core on a
  thread with a heap of its own, so one pane's collection does not stop the
  others or the renderer. A large change (`concurrency-native.md`), and it
  does not shorten a pause, only who waits for it.
- **L. Rendering on a C thread** fed by the display list: the window keeps
  repainting during a pause, but input and the parser still stop. Partial.
- **M. Pretenuring** rows the program keeps: saves copying them, not marking
  them. Not a pause answer.

**Recommendation**: A for visiterm, which is a design choice its plan already
leans toward and which alone is under the budget at eight panes and at the
goal; and D in the runtime, independent of A, for the memory and for the
safety of binary `Bytes`. E stays a setting to reach for if the real heap
proves larger than the probe's, F is cheap enough to add when the loop is
built, and I is where the collector goes if pauses come back in a shape A
cannot answer.

Gilbert chose A and D (2026-10-24), §VA7.7.

### VA7.7 · Chosen: joined pages and atomic strings (D900, D901)

**D900: a string or bytes that points only into itself, or at a literal's
bytes, is atomic at every size.** §CL18 made one atomic only past the free
lists, over 256 bytes, since the free lists were for objects with pointers
and allocating each small one from Boehm had been a sixth of a collection's
time. `copy_alloc` now has pointer-free lists beside them: Boehm's
`GC_generic_malloc_many` hands over a block of pointer-free objects of a
size, which link through their first words, words Boehm never reads, so
each one waits in a static array Boehm scans (at most 256 a size, one 4 KB
block's worth) and its slot is cleared when it is taken. A short string
`forward` copies out of a young buffer (D612) is self-contained once copied,
so it takes the atomic list too, and so do small flat arrays and raw
objects, which went to Boehm one at a time before. `geng-c-gc` allocates
every object typed anyway and is unchanged.

**D901: visiterm keeps cold scrollback as pages joined into one `Bytes` of
text and one of attribute runs** (§VA7.6's A), and the page, not the row, is
the unit of cold storage; the screen and the page being filled stay `Array
Int` rows. It is visiterm's decision, recorded here because Geng's pause
budget rests on it, and its plan carries it (`geng-plan.md` §3.3).

Measured with the probe, four panes, the ring, three runs each of a build
against the runtime before D900 and one after, alternated:

| | longest full | heap | peak RSS | the `cat` |
|---|---:|---:|---:|---:|
| packed rows, before | 29.0–31.6 ms | 268 MB | 298–367 MB | 6.27–6.28 s |
| packed rows, D900 | 14.3–19.6 | 148 | 169 | 6.42–6.44 |
| joined pages, before | 2.0–3.6 | 60 | 71–72 | 6.19–6.23 |
| **joined pages, D900** | **3.0–3.7** | **60** | **71–72** | **6.21–6.23** |

and at eight panes with both, 3.0 ms at a heap of 84 MB.

- **A is what meets the goal**, under 4 ms at four and at eight panes. Three
  runs put the joined pages at 2.0–3.7 ms either way: §VA7.4's 4.5 ms was
  one high run, and D900 does not move them, since a page is already a few
  large atomic objects.
- **D900 halves the pause and the heap of rows kept one object each**, as
  §VA7.4's experiment did, and costs the packed `cat` 2.4%: a heap half the
  size collects more often under divisor 1, 45 full collections where there
  were 17. Its reason is §VA7.6's: no text, binary `Bytes` or leftover in a
  self-contained string is ever read as a pointer, whatever the program
  keeps.
- Why the heap halves was not looked into: §VA7.2's census with
  `GENG_ATOMIC_BYTES` would say which objects the text was keeping.
- `accept/gc-leftover-words` holds on every target, its native peak
  105–113 MB as with D898 alone.

## VA8 · The core's throughput budget (phase 0 item 7, D902)

visiterm's phase 0 ends with a budget for its core, set from the reference
terminals on the same inputs. The measurements are visiterm's
(`geng-plan.md` §1.2, `probes/throughput/`, 2026-10-24) and are not repeated
here beyond what Geng needs from them.

**D902: headless, visiterm's core takes each input at least as fast as
Alacritty's core does with its default 10,000 lines of scrollback, while
keeping visiterm's own 100,000 lines a pane** (`geng-plan.md` §1.3, with the
table of thirteen inputs). Alacritty is the fastest of four terminals in a
window, on every input; its core takes §1's `ls` workload, 24.3 MB, in
195 ms, against a floor of about 170 ms that a shell's pty sets by itself
(the line discipline's newline handling, in the writer's `write`), so a
slower core would be what the user waits for. Ghostty's core is faster on
most inputs (84 ms on `ls`) and is kept as the reference, not the bar. It is
visiterm's decision, recorded here because phase 1's exit holds Geng code to
it.

**What it says about Geng today.** §1's grid probe, a row an immutable
`Array Int` in an `Array` of rows, built again on `ac0225e5`:

| | probe | budget |
|---|---:|---:|
| `ls`, 24.3 MB | 149–156 ms | 195 ms |
| `cup`, 2,000,000 cells, each after a CUP | 222–230 ms | 85 ms |

`ls` is under, though the probe does a fraction of a core's work. **`cup` is
2.6× over**, 113 ns a cell where Alacritty's and Ghostty's cores take 42 and
34. As the probe is written, writing one cell allocates its run
(`Array.initialize`), copies its 160-cell row (`Array.setMany`) and copies
the 50-row array (`Array.set`), about 210 words, where the reference cores
write the cell in place. How much of the 113 ns the copies are, and whether
a pass could already take them away (§IP10's transient is for a value
threaded through a loop, not one held inside another), was not measured.
Whether the real core's cell write is over too is phase 1's measurement; if
it is, the choices are an in-place update the compiler proves safe for a row
held in its grid (`m3-inplace.md`'s question, one level deeper), or G4's
mutable buffer. Registered; not surveyed.

**On the second machine** (2026-10-24: a Ryzen 9 9950X, 32 threads, where
development moved; visiterm `geng-plan.md` §1.4, `phase1-core.md` §10), D902's
rule is unchanged and its numbers are measured again: Alacritty's core is
1.3–1.8× faster there (`ls` 124 ms, `cup` 56, `gitlog` 132), and a probe is
held to the budget of the machine it ran on. The builder screen with D903 is
1.7× over on `ls`, 2.4× on `cup` and 1.9× on `gitlog`, about where it was on
the first machine (1.7×, 2.2×, 1.6×), and meets the budget on one input of
thirteen. G7's joined pages pause 1.3–1.9 ms at four panes and 1.7 at eight,
marking still serial. All fifteen gates but `fmt-fuzz` ran there first: twelve
passed, `refine` failed on `core`'s positions alone (re-recorded, `d027d333`),
and `run` and `optimize` failed `accept/source-parallel-children-freed` and
`accept/source-bracketed-readers-freed` on node under the gates' load, 160–177 MB
against the case's 150, where alone they peak at 60 and 63 MB and pass.


## VA9 · What phase 1's survey asks of Geng (2026-10-24)

visiterm's phase 1, the headless core, began as a survey
(`~/prj/visiterm/docs/phase1-core.md`): two probe cores that do what D902's
thirteen inputs ask, one on immutable rows as `geng-plan.md` §3.3 proposed
and one on a screen of `Array.Builder`s, and each grid operation timed alone.
The numbers are there and not repeated beyond what Geng needs from them.
Measured on `572b6571`, the fork at `a6522467`, `core` at `3d676f7`.

### VA9.1 · What it found

- **No immutable grid meets D902.** A cell written through a row and the
  screen costs 34 ns alone (`Array.set` copies the 160-cell row, 17 ns, and
  the 50-row array, 14), where Alacritty's core takes 42 ns for the CUP and
  the cell together. The probe core on immutable rows is 1.2–15× over on
  twelve inputs, level on the thirteenth. This is the measurement §VA8
  registered for phase 1: §VA8's item and G4's are answered by it.
- **`Array.Builder` is the in-place buffer G4 asked for, and halves most
  inputs** (`cup` 264 → 144 ms, `vte-scrolling` 1,054 → 347); a cell
  through a builder of row builders costs 12 ns. **It is not sound**
  (§VA9.2).
- **What is left between the builder screen and D902 is per-call cost**:
  each `tr_set` allocates a 32-byte handle, half of `ls`'s time; a row moved
  within a builder costs 18 ns, so a 25-row scroll region takes 1,250 ms
  against Alacritty's 179. A builder has no write of a run, no fill and no
  block move.
- **`Array.repeat`, `initialize` and `flatten` push an element at a time**
  through `tr_push`, 3–6 ns an element natively, where `prepend` is one
  `memcpy`. A blank row made with `repeat` at each scroll was 58% of
  `vte-scrolling`; joining slices with `prepend` instead of `flatten` took
  the region scrolls from 1,018 to 462 ms.
- **No encoder from code points to UTF-8 `Bytes` in one call.** D901's
  joined pages cost 2.5 µs a line through `String.fromArray` and
  `Bytes.fromString`, 5 µs through `Bytes.Encode.sequence`, where a page of
  raw cells (an atomic `Array Int`) costs 0.7.
- **`Unicode.Grapheme` is not exposed.** `core` has the streaming UAX #29
  state machine visiterm needs and exposes only the `String` functions over
  whole strings.
- **G9 can go ahead**: the embed ABI's layer 0 has `bytes_from`, so a
  libFuzzer host can hand an export `Bytes`; devbox's clang links
  `-fsanitize=fuzzer`. Whether `bytes_from` copies more than it must is
  still the register's question.

### VA9.2 · A builder read after another was made from it sees the newer write

**What happens.** `tr_set` on a handle that has not escaped writes into the
buffer in place, marks the handle escaped, and answers a new handle over the
same buffer (`geng_prim.h`, `geng_transient_writable`). A later write through
the old handle copies first, which is what `Array.Builder`'s documentation
promises. A later **read** through the old handle reads the shared buffer
and sees the newer value; so does an `Array` that `toArray` handed out from
the old handle after the newer write. Node's kernel does the same. A
top-level builder written once is changed for every later reader.

```
pushed = [1,2,3] as a builder
after (Builder.set 0 9 pushed) pushed    -- older [9,2,3], newer [9,2,3]
```

`~/prj/visiterm/probes/geng/builder-stale/case/` is a corpus case for it,
six rows (set then read, set then `get`, `toArray` before and after a set, two
pushes onto one builder, a builder inside a builder). Run in
`corpus/accept/`: **11 of 12 targets fail**, every node target and both
native ones; `geng-beam`, whose builder is a persistent tree, passes, and
`stock-gren` does not compile it. It is not in the corpus, since nothing
records a fork target's expected failure; it goes in with the fix.

**Whose it is.** Stock Gren's `Array.Builder` has `pushLast`, `append` and
`toArray` only, and a push writes past the end of every older handle's view,
so stock is sound and the finalized flag is enough for it. D753
(`m3-cost.md` §CO11, 2026-10-16) published `set` and `get`, and a `set`
writes inside an older handle's view; its eleven tests checked that
`fromArray` leaves its array alone and that loops are linear, not a stale
read. Nothing upstream to report.

**What it reaches today.** In the tree, only `core`'s merge sort calls
`tr_set` (`mergeRuns`, which reads one transient and writes another, both
linearly) and one bench probe calls `Builder.set`; neither reads a stale
handle. Any program that does gets the wrong answer, silently.

**The options**, for Gilbert:

- **A · The old handle becomes the write's undo.** `tr_set` already
  allocates the new handle; it also turns the old one into a record of the
  index and the value it overwrote and a pointer to the new handle (Baker's
  persistent arrays, 1991; Conchon and Filliâtre's version for persistent
  union-find, 2007). A read through an old handle answers from its record
  when the index matches and follows the pointer otherwise; a write or a
  `toArray` through it copies the newest buffer and applies the records back.
  The newest handle stays in place; a linear loop pays one more store a
  write and nothing else. An old handle's chain keeps newer handles alive,
  not the reverse, so dropped versions are collected. Push needs no record
  (it writes past every old view), so `tr_push` is unchanged. Same on node.
- **B · Copy on every set.** Sound, and a loop of builder sets is quadratic
  again, which is what D753 was made to end.
- **C · Prove linearity in the compiler** and write in place only where the
  old handle is dead, copying elsewhere. The biggest change, a uniqueness
  analysis or a type rule, and the only one that could also drop the handle
  each write allocates (§VA9.1). It can come after A, as the optimization
  that A makes safe to attempt.
- **D · Take `set` and `get` back out of `Array.Builder`**, as stock has it.
  Sound, and visiterm's screen has no in-place buffer.

*Leaning: A now, with the corpus case; C registered as what would make a
builder's write cost what a C store does.*

### VA9.3 · For Gilbert, from the survey

1. §VA9.2's options. *Leaning A.*
2. **G4 is `Array.Builder`**: no new type, the builder made sound and given a
   write of a run, a fill and a block move, each one call (one handle).
   *Leaning: yes, before visiterm's core is written on it.*
3. **`core`'s element-at-a-time builders and the missing encoder**
   (§VA9.1) are `core` work with no language question; *leaning: do them
   with 2.*
4. **Expose `Unicode.Grapheme`**. *Leaning: yes; one copy of UAX #29.*
5. visiterm's own: D902 stays the bar until 1–3 are built and the builder
   probe is measured again (`phase1-core.md` §8).

### VA9.4 · Gilbert's answers (2026-10-24)

Gilbert took every leaning, A first:

- **D903: the stale read is fixed by §VA9.2's A**, the old handle made the
  record of what the write replaced. Built in §VA10, which measures what it
  costs; the leaning's "one more store a write and nothing else" was not
  what it cost.
- **D904: G4 is `Array.Builder`.** No new type: the builder, sound by D903,
  is given a write of a run, a fill and a block move, each one call and one
  handle. Before visiterm's core is written on it.
- **D905: `core`'s `repeat`, `initialize` and `flatten` stop pushing an
  element at a time, and `core` gains an encoder from code points to UTF-8
  `Bytes` in one call**, with D904.
- **D906: `core` exposes `Unicode.Grapheme`**, the streaming UAX #29 state
  machine, so that there is one copy of the rules, on the version `core`
  pins.
- **D907: D902 stays the bar** until D903 to D905 are built and the builder
  probe is measured again; it is not relaxed now.

visiterm's fifth question, its cell wider than Geng's 32-bit `Int`, is
visiterm's: decided in the core's design by measurement, between `Int64`
cells and a style table a page. Nothing in Geng asks for a change.

## VA10 · D903 built: a builder is a persistent array (2026-10-24)

**What a handle is now.** Natively (`geng.h`, `geng_prim.h`) and on node
(`Generate/CoreJS/Prim.hs`) a transient handle is in one of three states:

- **owner**: the newest handle on its buffer, the only one that writes it
  in place;
- **passed**: a write in place was given it. Its link is the handle that
  write answered, and it holds the record of the item the write replaced,
  index and value (a push, which writes past every older handle's view,
  records nothing). This is Baker's persistent array (1991), the old
  version as a diff toward the new;
- **frozen**: its buffer is written by nothing any more (an `Array`'s, one
  `toArray` handed out, one a write copied away from), so it reads it as it
  is.

A read through a passed handle follows the links to the first record of
its index, or to the buffer at their end; a walk longer than 32 links
freezes the handle on a copy of its own items, so that reading one handle
many writes old costs that copy once and not the walk at every read. A
write or `toArray` through a passed handle rebuilds its items into a copy:
the buffer, with the first record of each index put back. `accept/
builder-stale` holds it, the survey's six rows and seven more (a read after
forty writes, which freezes; a write through an older handle after two at
one index on the newer; a push onto an older handle; strings, so that a
record is a pointer; floats; a builder that outgrew its room; twenty writes
onto a three-item builder, past the bound below). It passes on the 11 fork
targets; stock has no `Builder.set`, and the case requires a new
`builder-set` feature, which only the fork's targets have.

**Where the record goes.** The record is the *older* handle's, not the new
one's. Kept in the new handle, the first build had the newest handle, which
is always live, keep alive the value its write replaced; on visiterm's
screen that value is a row's previous handle, passed, whose links reach
every handle written on that row since, and the screen probe promoted
298 MB where it had promoted 93. A linear use drops the older handle and
its record with it.

**Two bounds, because an older handle's links keep what follows it alive.**
A handle something still holds keeps every handle after it alive, and the
collector is both generational and conservative, so "holds" includes a word
of the stack left pointing at it, and an object a minor collection promoted
and remembered. Without bounds, each minor collection promoted all the
handles a loop had made since the last: 808 MB on the probe's cell through
both levels, about the whole nursery each time, and 3× the time a write
(40 ns where it had been 12.5). So:

- **A buffer is passed on at most as many times as it has room for items**
  (on node, its length and 8 more, since a push lengthens it); then the
  owner copies and is frozen with its buffer. A held older handle keeps at
  most that many handles alive, and the copy is one item a write at most.
  This also keeps a top-level builder from holding the history of every
  builder made from it, on any collector.
- **Natively, an owner a minor collection has seen copies instead of
  passing on**, up to buffers of 1 MiB. Passed on, it would link an object
  that outlived the collection to the young handles after it, and the next
  collection promotes them for that link alone. A handle keeps the
  collection count it was made in, in 16 bits beside its state; a wrap costs
  one extra link, not correctness. The test is the count and not the
  nursery's address range, because an object a stack word pins stays in
  the nursery and still looks young (`m3-memory.md` §MM12). The slow path that allocates a
  handle old gives it the count before, so a handle of the current count is
  always young, and a pass skips the write barrier.

A native handle is 40 bytes and its header, 48 in all, where it was 32; a
handle is made with the two fields only a passed handle reads left
unwritten, except a pointer record, which a collection reads. `owner`
(§N7.1) stays.

**What it costs, measured** on the working trees over `bb345790` and the
fork's `a6522467`, against the binaries built before the change, 3–5 runs,
least to most:

| natively | before | D903 |
|---|---:|---:|
| `Builder.set`, a 160-cell row | 3.8–3.9 ns | 4.8–5.1 ns |
| `Builder.set`, a cell through the screen's and the row's | 12.3–13.4 ns | 11.9–12.6 ns |
| visiterm's builder probe, `ls` | 260–275 ms | 323–340 ms |
| the same, `cup` | 144–153 ms | 183–189 ms |
| the same, `gitlog` | 317–337 ms | 376–394 ms |
| promoted on `ls`, `cup`, `gitlog` | 93, 0.4, 82 MB | 123, 47, 115 MB |

| on node, each loop in a process of its own | before | D903 |
|---|---:|---:|
| `tr_set` into a 160-item row | 3.2–3.3 ns | 5.4–5.5 ns |
| a cell through both levels | 14.0–14.2 ns | 18.3–18.8 ns |
| `tr_push`, 1,000 at a time | 5.1–5.4 ns | 5.9 ns |

The probe's time is the builder's calls, not the collector: `set` and
`Array.pushAll` take 106 and 76 ms of `ls` where they took 74 and 52, and
the collector 54 ms where it took 44. Each call is a 48-byte handle with
more fields written and two more checks. D904 makes a run of cells one call
and one handle, which is most of the probe's `set`s, and D905 takes
`repeat`'s and `flatten`'s pushes out of `pushAll`; D907 measures again
after both. On node, run after other transient loops in one process, a
push loop measured 10 ns against the old kernel's 5 (V8's type feedback
for the handle's fields, shared between loops); run alone, 5.9.

**What would remove the handle per write** is §VA9.2's C, the compiler
proving the older handle dead and writing with no record, which D903 makes
safe to attempt; registered.

**What the gates found.** Beside each other, 12 of the 15 a non-syntax change
needs passed (fmt-fuzz did not run); core-golden and fmt failed only for the
new case's missing goldens, and scaling on two series:

- `canary/nursery-record` did not build: `bench/sweep/canaries/d592.patch`
  takes D592 back out of `geng.c`, and its last hunk's context had run on
  `patch`'s fuzz since D733 took `N.candidates.count = 0;` out of
  `minor_scan`; the epoch's line beside it was one line more than fuzz
  allows. The hunk is written again over `geng.c` as it is, three lines
  of context each side, and applies with no fuzz; both canaries pass.
- `source/comments` `KIND=nested` on `fmt-native` flagged at 23.65 and 6.97
  against 6. The formatter on deeply nested comments pins a deep stack of
  older builders, each of which now keeps the handles after it alive: at
  16,000 it pinned 1.17 MB where it pinned 0.91, promoted 26.6 MB where
  21.1, and ran 7 of Boehm's collections where 5, for 2.12 billion
  instructions against 1.42 with the runtime before. At 64,000 both run 7,
  and D903's takes 6.00 billion to the old 6.27: it is where a collection
  falls, not a steeper growth, and the series' first step, ×19–24 on
  both runtimes, is what keeps it on the bound. Like `member-scan`'s
  (D730) its sizes now start at 4,000, where it passes at 6.95 and 2.88.

`core`'s suite has five tests more, 915 on node, the BEAM and natively,
the four reads of §VA9.2 and a fuzz of every version of a chain of sets
read newest first against `Array.set`'s. `core.Array.Builder`'s and
`core.Array.Transient`'s digests move for their documentation, which says
what an older builder costs, and the wire report counts the new case's
module.

## VA11 · D904 and D905 built: a run in one call (2026-10-24)

**What `core` has now.** `Array.Builder` gains three writes of a run, each
one call and one builder (D904), and `append` becomes one:

- `setMany index values`: `Array.setMany`'s rules exactly, which are
  `splice`'s: a negative index counts back from the end and one far below
  it is 0, and values past the end make the builder longer.
  `accept/builder-runs` holds it to `Array.setMany` at every index from −7
  to 7.
- `fill from to value`: the elements from `from` up to `to`, each index read
  as `Array.slice` reads one; the length does not change.
- `copyWithin at from to`: JavaScript's `copyWithin`, each index read the
  same way, as many copied as fit before the end, read before written where
  the runs overlap. A scroll region is `copyWithin top (top + 1) (bottom +
  1)` and a write of the bottom row.

`Array.repeat`, `initialize` and `flatten` each make their array in one call
(D905), and `mapAndFlatten`, which shares `flatten`'s loop, with them; and
`Bytes.fromCodePoints` encodes an `Array Int` of code points as UTF-8 with
no `Char` or `String` on the way (D909, below).

**D908: four transient primitives, appended as codes 191 to 194**, so that
no earlier code moved (the table is 195; `wire.py`'s no-such-primitive case
is 195 now):

| primitive | writes | its length after |
|---|---|---|
| `tr_fill t i n v` | `v` at `i` to `i + n − 1`, `0 <= i <= length` | the length, or `i + n` past it |
| `tr_set_array t i a` | `a`'s items from `i`, `0 <= i <= length` | the same, with `length a` |
| `tr_copy_within t to from n` | the `n` items at `from` copied to `to`, both runs within the length | the length |
| `tr_generate t first n f` | pushes `f first` to `f (first + n − 1)`, the sum wrapping | the length and `n` |

A fill or a write of an array may start at the end and run past it, as a
push does, so `repeat` is `tr_fill (tr_new n) 0 n v`, and `flatten` and
`append` are `tr_set_array` at the length: one primitive each for the write
within and the write that lengthens. Their refinements say the length after
as two linear cases (`i + n <= length t && length r == length t`, or
`length t < i + n && length r == i + n`), since a refinement has no `max`.
`tr_generate` is the third primitive kind that calls a Geng function, after
the string folds and the task primitives: natively it is handed an adapter
from `Int` to the element's shape at the call site (D507's), so the function
may be a closure of any arity and the element any shape; at the unit shape
the call is still made, since `geng_get_U` does not read its slot and the
first build dropped it. On the BEAM, whose builder is a tree, each is a loop
of `tr_write` or `tr_push`: the contract, not a faster path.

**What a run records.** A write of a run in place keeps the run it
replaced, as D903's single write keeps one item, so an older builder still
reads what it held:

- **On node** the handle the write was given goes to state 3, its `index`
  the run's first item and `undo` an array of the run.
- **Natively** a handle's `undo` is a pointer only when the items are, which
  its header says from when it was made, so a run is kept in a `RANGE`
  record: an object of a handle's shape made with `undo` a pointer, to an
  exact array of the run, linked between the handle the write was given and
  the one it answered. A walk, a rebuild and a `get` through an older handle
  read a record's run as they read a single item.
- A run of one item is `tr_set`'s record, and the part of a run past the
  old length records nothing, as a push does; `tr_generate` records nothing.
- `depth` counts the **items** recorded, not the writes, so D903's bound
  holds: a buffer passes on at most its length of recorded items before it
  copies, and an older handle something holds keeps at most that much alive.
  The epoch rule is unchanged.

**On node, `copyWithin` is a loop.** V8's `Array.prototype.copyWithin` on a
builder's array, which `new Array(n)` makes holey, took its generic path:
24 rows moved cost 480 ns, four times a loop of `tr_set`s. A loop in the
direction that reads before it writes costs 50.

**What holds it.** `accept/builder-runs` (each write, at negative and
outside indexes, of nothing, of ints, strings and floats, a run past the
buffer's room, forty runs and then the older read twice, a write and a push
through an older builder after a run, a builder of row builders),
`accept/array-repeat-initialize-flatten` (every element shape, a function
that answers closures of one and two arguments, 2,000 strings made while
the nursery collects; stock passes it too), `accept/bytes-from-code-points`
(each width's ends, the surrogates either side, every refusal): all pass on
the 11 fork targets, `geng-c-gc` among them. `harness/c-prim-diff` and
`beam-prim-diff` hold four compositions, each a transient built by pushes so
that it writes in place, the primitive applied, and the older transient read
after: they agree with the JavaScript natively under clang, gcc and UBSan,
and on the BEAM. `core`'s suite is 929 on node, the BEAM and natively,
fourteen more: a fuzz of every version of a chain of the six builder writes,
read newest first against the same writes made on arrays by definitions of
their own, and `initialize`, `repeat`, `flatten`, `mapAndFlatten` and
`fromCodePoints` against what they were.

**D909: `Bytes.fromCodePoints : Array Int -> Result Int Bytes`**, refusing
with the index of the first value that is not a scalar value, which
`Char.fromCode` refuses too: below 0, past `0x10FFFF`, or a surrogate. A
cell of visiterm's is built from a code point it decoded, so it never sees
the error; a value it cannot encode says where it is (keep the reason, not
a bare `Nothing`). It is Geng over the bytes transient, a pass for the size
and one for the writes, each write tested against what is left so that the
checker proves it (D863), not a primitive: at 0.86 ns a code point natively
a primitive has little to win. Bytes longer than 2^31 − 1 end the program
as `flatten`'s do.

**What it costs, measured** with `bench/builder-runs` (each operation in a
loop of its own, a million calls, three runs, least to most, ns an element;
the "loop" column is the element-at-a-time way, written with the primitives
that did not change, in the same binary): natively at `-O2` with `geng-c`'s
passes, and on node each operation in a process of its own.

| | natively, loop | natively, one call | node, loop | node, one call |
|---|---:|---:|---:|---:|
| 80 cells erased: `set`s, `fill` | 2.01–2.03 | 0.18–0.19 | 3.91–4.15 | 0.93–0.96 |
| 25 rows scrolled, a row: `get` and `set`, `copyWithin` | 2.96–3.36 | 0.48–0.52 | 4.80–4.88 | 1.96–2.04 |
| a 160-cell row: `initialize` as it was, `repeat` | 3.30–3.36 | 0.11 | 3.68–3.79 | 0.89–0.93 |
| a 160-cell row: `initialize` as it was, as it is | 3.30–3.36 | 1.59–1.61 | 3.68–3.79 | 1.08–1.13 |
| 8 rows of 160: pushes, `flatten` | 2.25–2.26 | 0.13 | 6.56–6.58 | 1.71–1.76 |
| 160 code points to UTF-8: through `String`, `fromCodePoints` | 10.41–10.46 | 0.86 | 19.29–19.55 | 5.09–6.56 |
| a run of 40 cells: `set`s, `setMany` of an `initialize` | 2.10–2.28 | 2.30–2.40 | 4.20–4.23 | 3.43 |
| a run of 8 cells: the same | 2.38–3.00 | 4.13–5.25 | 4.88–5.13 | 10.13–10.75 |

`repeat` was `initialize` of a constant, so the first column of its row is
`initialize`'s; pushes of the value alone cost 1.86–1.89 natively.

**What it does not do: a printable run.** visiterm's probe writes a run of
printable text a cell at a time, each cell made from an input byte and the
pen. Made into an array by `initialize` and written with one `setMany`, the
run is no faster natively, and for 8 cells slower: making each element
through `initialize`'s function costs 1.6 ns natively, the adapter's slot
there and back, which is most of what the `set` it replaces cost, and the
array and the record are a fixed cost on top. So D904's run write takes the
handle a cell out of an erase, a scroll and a row copied in, and not out of
the text itself. What would is a write whose elements come without a call
each: a builder write from a function, saving the array (`initialize`'s 1.6
against `set`'s 2.1, natively), or a cheaper call from a primitive than the
adapter's. Neither is built; D907's measurement of the builder probe with
what is built says whether the text is still where the time goes.
Registered.

**What the gates found.** Of the fifteen a non-syntax change needs (no
`fmt-fuzz`), the first run passed eight. What moved:

- `core-golden`, `fmt` and `beam`'s link check, on the same goldens: 46
  programs' Core lost `appendHelp`, `initializeHelp` and `pushAll`'s loop
  for `tr_set_array`, `tr_generate` and `tr_fill`, and `repeat`, now small,
  is inlined where it is called; recorded again. `accept/prim-coverage`
  reached no `tr_copy_within`, and reaches `tr_length` now through
  `append`: its builder row calls `copyWithin`, and `tr_length` is off its
  unreachable list.
- `wire`: its no-such-primitive case was 191, now `tr_fill`; it is 195. The
  coverage and size reports count the new cases.
- `refine`: `core` had goals not proved, all in the new code: `bound` tested
  a sum it had not bound with a `let`, `utf8From` wrote its tests as `1 <=
  size - offset` where the checker reads `offset <= size - 1`, and
  `utf8SizeFrom` tested `width == 0` where `width <= 0` says the rest is
  positive. Written as the checker reads them, `core` proves all 536 goals,
  449 before; the report is recorded again, the goals of the loops that went
  gone and the rest moved.

On the second run thirteen passed, and `run` and `optimize` failed on
`accept/source-parallel-children-freed` and `accept/source-bracketed-
readers-freed` alone. **§VA8's note on them names the wrong target**: they
fail on `geng-beam`, not node, and alone, not only under the gates' load,
at 166–177 and 151–157 MB against the cases' 150. With `core`, the BEAM
backend and the fork as they were before this work they measure the same
(166–172, 152), so it is not this work's; it is the second machine's.
Registered.

## VA12 · The BEAM's peak follows its schedulers (D910, 2026-10-24)

§VA11 left `accept/source-parallel-children-freed` and `source-bracketed-
readers-freed` over their 150 MB on `geng-beam`, alone, on the second
machine, and the register asked whether the bound or the BEAM's memory
moved. Neither case changed: the BEAM starts a scheduler a hardware thread,
32 here where the 8845HS had 16. Each built program, run with its scheduler
count set by `ERL_FLAGS`, under `harness/peak-resident.py`:

| schedulers | `parallel-children-freed` | `bracketed-readers-freed` | idle `erl` |
|---:|---:|---:|---:|
| 32 (this machine's default) | 168 MB | 151 MB | 84 MB |
| 16 (the 8845HS's) | 120 | 114 | 74 |
| 8 | 94 | 93 | |
| 4 | 81 | 82 | |
| 1 | 72 | 70 | 66 |

At 16 the first is D569's own figure, 119–121 (`m3-memory.md` §MM18). Idle
grows 18 MB from 1 to 32; the cases grow 80–100, so it is not the
emulator's start. Each scheduler has its own allocator instances, a
case's processes are spread across all of them, and each instance keeps
the carriers its share freed. At 32 schedulers with the instances off
(`+Mea min`) the first case peaks at 97 MB, where live data would not have
moved; so what the extra schedulers hold is free memory, not a leak.

**D910: a case that bounds its peak memory runs on `geng-beam` with
`ERL_FLAGS=+S 16`**, through a new `Target.measured_env` that only
`GengBeam` fills and that a case's own `env` overrides. The bound is there
for a runtime that keeps what the case frees, and that grows with the work,
not the threads: this case peaked at 670 MB before D569. Sixteen is the
machine the bounds were set on, so every figure already written down still
compares, and the gate answers the same on a machine with more threads. A
bound raised to fit 32, or a recorded divergence, would fail again on the
next machine; setting allocator flags in the escript would change what a
user's program gets, to settle a gate, and was not done.

With it, all six memory-bounded cases pass on `geng-beam`, with and without
`--optimize`: `parallel-children-freed` at 120–123 MB. Its bound set to 100
for one run, it failed at 123, so the gate still fails. A program run by a
user still gets one scheduler a thread and the peak that goes with it; that
belongs in the BEAM's release notes (register M7).

## VA13 · D906 built: `Unicode.Grapheme` exposed, a walk that allocates nothing (2026-10-24)

`core`'s manifest lists `Unicode.Grapheme` beside `Unicode`. The module was
`String`'s since §T19 (`m1b-str.md`): UAX #29's sixteen rules on the version
`core` pins, `step : Char -> State -> { break : Bool, state : State }`, with
`State` a record of the previous character's packed class and the three
counters the context rules read (GB9c, GB11, GB12–13). Made public as it
was, the record's fields would have been API, `previous` among them, which
is a table's bit layout; and the walk cost more than a terminal has.

**What it cost, as it was.** `bench/grapheme-step` walks a 160-character
line by `step`, natively at `-O2` with geng-c's passes and on node with
geng-hs's, beside the same loop with no segmentation (0.3 ns a character
natively, 1.0 on node). Natively a printable ASCII character cost 7.1 ns.
D902's budget for `ls` is 124 ms for 24.3 MB (§VA8), 5.1 ns a byte for all
of the core's work; `step` alone was over it.

**D912: `Unicode.Grapheme.State` is opaque and one `Int`; `step : Char ->
State -> State` answers the walk after the character, and `isBoundary :
State -> Bool` says whether there is a boundary before it.** The class takes
7 bits, the three counters 5, the "no character yet" of GB1 and the
boundary one each, so the state is a number and a step allocates nothing:
the record the old `step` answered and the record it held are gone. And a
printable ASCII character, `Other` with no pictographic or `InCB` bit, is
joined only by GB9b, to a `Prepend`, so `step` answers it without the table,
and the walk after it is the same whatever came before. The rules are the
ones they were, in the same order with the same comments; `String`'s
`foldlGraphemes` reads `isBoundary`.

ns a character, a 160-character line; node's each in a process of its own,
since one probe's run moved the next one's by up to 20%:

| line | native, before | native, D912 | node, before | node, D912 |
|---|---:|---:|---:|---:|
| `ls`-like ASCII | 7.1 | **1.6** | 9.2 | **3.2** |
| Hangul syllables | 5.7 | 4.3 | 10.1 | 7.1 |
| Thai | 15.1 | 14.0 | 43.3 | 42.4 |
| mixed: Hangul, Thai, Devanagari, a combining mark, a ZWJ family, a flag | 12.2 | 10.9 | 34.5 | 31.5 |
| `String.graphemeLength`, ASCII | 13.0 | 8.2 | 20.2 | 14.7 |
| `String.graphemeLength`, mixed | 21.5 | 20.5 | 37.1 | **41.1** |

ASCII is a quarter of what it was natively: 1.3 ns over the loop, a
quarter of the byte's budget. Anything else costs what the table costs: a
Hangul syllable is arithmetic (D162), a Thai or Devanagari character is a
binary search of 833 ranges, about ten `Array.get`s, 14 ns natively and 42
on node. That is `Unicode.Lookup`'s, shared with `trim`, `toUpper` and
`inspect`, and U2's rule (ranges and a search) is what a faster table would
change; registered, for after D907 says whether non-ASCII text is where
visiterm's time goes. `graphemeLength` of mixed text on node is 10% slower,
which was not looked into: the walk under it is faster in isolation, and
most of its time is building a cluster's string.

**Tests.** `core`'s suite gains 19 (948): `start` is no boundary; each rule
that reads what came before, and each context ended by a printable ASCII
character, which is the path that skips the table; Thai SARA AM joining its
consonant; and a fuzz over twenty characters, one per rule, that a walk
carried from one piece of a text to the next makes the clusters
`String.graphemes` makes of the whole. With GB9b broken in the ASCII path
two of them fail. `corpus/accept/graphemes`, `GraphemeBreakTest.txt` in
full, holds the rules through `String.graphemes` on every target, and its
pairs include each class before a space.

### VA13.1 · A package's cached build did not see its exposed list (D911)

Building the probe against `core` with `Unicode.Grapheme` newly listed
answered `MODULE NOT FOUND`: the fork handed back `core`'s cached artifacts.
D101 names them by a fingerprint of the package's name, version, sources
and dependencies' fingerprints, and not its manifest; D321 had already
found that for `target`, and answered it by checking a declared `target`
against the artifacts each time they are read. The exposed modules are
where `compileDep`'s crawl starts and which interfaces the artifacts make
public, and the platform is what `compile` is handed, so neither can be
checked afterwards.

**D911: a package's fingerprint includes its exposed modules, sorted, and
its platform** (`Gren.Details.manifestOf`). Their order and grouping in
`geng.toml` are documentation and are left out; so are the summary, the
license and the constraints, which do not reach the artifacts, and `target`,
which D321 checks. Three tests in the fork's suite (431): the fingerprint
moves when a module is exposed and no source changes, moves with the
platform, and stays with the order and the grouping. By hand: with
`Unicode.Grapheme` taken back out of the list, the probe is `MODULE NOT
FOUND` again, and builds when it is put back. Every package's fingerprint
moves once, so every cache is cold the first time; the compiler's own build
moves the artifact key anyway.

## VA14 · D907: the builder probe measured again (2026-10-25)

D907 kept D902 as the bar until D903 to D905 were built and the builder
probe measured again. visiterm's `probes/geng/core/src/Hot.geng` is
rewritten on D904's writes: an erase in line is one `Builder.fill`, the rows
a scroll moves are one `copyWithin` of the screen and one of the extents for
each stretch of the ring the move covers (at most three; one row stays two
`set`s, which cost less than a `copyWithin`'s bounds and record), an erase
in display is a `fill` for each stretch, and `PACK=points` joins a page's
text with `Bytes.fromCodePoints` (D901's pages). A printable run is still a
`set` a cell, as §VA11 found. On all thirteen inputs the rewritten probe
leaves the screen, the pages and the styles as they were (`checksum`).

Five runs, least and most, ms, natively; the budget is Alacritty's core on
this machine (§VA8); "§10" is visiterm's `phase1-core.md` §10, D903 built;
"probe as it was" is the same source built on `core` with D904, D905 and
D906:

| input | budget | §10 | probe as it was | rewritten | ÷ budget | rewritten, joined pages |
|---|---:|---:|---:|---:|---:|---:|
| `ls` | 124 | 203–205 | 151–155 | 155–157 | 1.3 | 422–435 |
| `cup` | 56 | 129–135 | 132–134 | 133–158 | 2.4 | 131–136 |
| `gitlog` | 132 | 248–252 | 199–202 | 201–209 | 1.5 | 462–468 |
| vte-cursor_motion | 28 | 62–64 | 63–66 | 63–66 | 2.3 | 64–66 |
| vte-dense_cells | 28 | 61–63 | 60–63 | 59–61 | 2.1 | 59–63 |
| vte-light_cells | 24 | 36–37 | 36 | 38–39 | 1.6 | 37–39 |
| vte-scrolling | 42 | 254–256 | 258–260 | 264–266 | 6.3 | 417–428 |
| vte-scrolling_bottom_region | 37 | 195–197 | 195–199 | 206–211 | 5.6 | 207–208 |
| vte-scrolling_bottom_small_region | 132 | 858–870 | 860–874 | **247–254** | 1.9 | 247–249 |
| vte-scrolling_fullscreen | 45 | 62–67 | 45–47 | 45–48 | 1.0 | 136–143 |
| vte-scrolling_top_region | 223 | 194–200 | 195–198 | 197–204 | **0.9** | 197–203 |
| vte-scrolling_top_small_region | 125 | 866–875 | 886–894 | **333–343** | 2.7 | 331–338 |
| vte-unicode | 25 | 59 | 59–63 | 59–62 | 2.4 | 59–61 |

- **D904 and D905 took the two small-region scrolls from 7× to 2–2.7×**, and
  `core`'s one-call `flatten` and `repeat` alone took `ls` from 203 to 153
  and `gitlog` from 250 to 200, with the probe unchanged.
- **The builder screen meets the budget on one input and is level on a
  second** (`top_region`, `fullscreen`), and is 1.3–6.3× over on eleven.
  D902 stays the bar, as D907 says; nothing here is a reason to move it.
- A row moved by `copyWithin` is a little slower than by two `set`s where a
  scroll moves one or two rows: `bottom_region`, whose scroll moves one, is
  206–211 against 195–199. The text inputs are within 1–3% of the probe as
  it was, in the code they share.

**Where the time goes now** (`perf`, the rewritten probe, cells):

- `ls`: **39% is `Builder.set`**, the printable text a cell at a time, a
  48-byte handle each (§VA10); the parser's ASCII run is 11% and its CSIs
  6%. The text is still where `ls`'s time goes, which is the register's
  question about a printable run: neither `setMany` of an array (§VA11) nor
  anything in D904 writes a run from the input without a call or a handle a
  cell. §VA9.2's C, the compiler proving the older handle dead, is what
  takes the handle out.
- `cup`: the parser, the cursor's record update and `Builder.set` share it,
  none over 12%.
- `vte-scrolling`: the scroll and the scrollback, a row handed to it a line
  (`regionUp` 25%, inlined `pushBack` and its page).

**Joined pages cost 270 ms of `ls`** (422–435 against 155–157), and 130 to
260 of the other scrolling inputs. A first version, `mapAndKeepJust` a cell
into `fromCodePoints`, was 484: a one-element array a cell made minor
collections frequent, and after each D903's rule copies a builder under
1 MiB. Written as `flatten`, `keepIf` and `map` it is 425, and what is left
is `keepIf` and `map` writing their result an element at a time, a handle
each (the allocation is the hot loop), and `attrRuns`' `Bytes.Encode`
sequence, 16%. `fromCodePoints` itself is not in the profile's first
twenty. `core`'s element-at-a-time `map`, `keepIf` and `mapAndFlatten` are
the next instance of §VA9.1's finding, registered.

### VA14.1 · For Gilbert

D903 to D907 are done. What the measurement says is next, in the order the
time is:

1. **The handle a builder write allocates** (register; §VA9.2's C). 39% of
   `ls`, and the cost under `keepIf`, `map` and every element-at-a-time
   builder loop in `core`. A uniqueness rule that lets the compiler write in
   place with no record or handle where the older builder is dead is the
   only change that reaches all of them. *Leaning: survey it next, as a
   refinement-era analysis (it is a proof about uses), before visiterm's
   core is written.*
   *Surveyed 2026-10-25 in `m4-unique.md`, which widens it to Geng's memory
   management as a whole; its §UQ11 has the questions.*
2. **`core`'s `map`, `keepIf` and `mapAndFlatten` written as runs** where
   the result's length is known or bounded. Cheaper than 1 and narrower.
   *Leaning: only if 1 is far off.*
3. **Start visiterm's core** on the builder screen with D902 as the exit
   bar, the oracle and esctest2 harnesses from the start, and come back to
   1 when its own profile says so. *Leaning: in parallel with 1's survey.*

## VA15 · visiterm's core: where the time goes, on the runtime that writes in place (2026-10-26)

§VA14.1 named three next steps. The first, the handle a builder write
allocates, is done another way: the ownership checker refuses every program
that could see an older builder, and a write is a store (`m4-own.md` §OW35,
D976). This section takes the other two. The second, `core`'s `map`,
`keepIf` and `mapAndFlatten` building an element at a time, is measured
again. The third, starting the core, starts as this survey: the builder
probe, which is the core's design in small, sorted by where its time goes,
input by input, against D902, with three fixes measured. Nothing is built.
geng-lang at `95d0356b`, the fork at `84bc52cb`, visiterm at `0d7b6df`; the
tools are `bench/core-survey/`. Times are ms, least–most of five runs, on the
9950X; D902's budget is Alacritty's core with 10,000 lines (`geng-plan.md`
§1.4).

### VA15.1 · What was found

| found | § |
|---|---|
| **`map`, `keepIf` and `mapAndFlatten` no longer cost anything to speak of**: with joined pages `ls` is 252–262 ms where D903 took 424–427, and `Array.mapHelp` is 0.16% of it. What is left there is the probe's own `attrRuns` and `textPoint` | VA15.2 |
| **Four inputs of thirteen meet the budget** (`ls`, `light_cells`, `fullscreen`, `top_region`), `gitlog` is 2–4% over, and the other eight 1.3–5.3× over. The worst are the scrolls: `vte-scrolling` 220 ms against 42, `bottom_region` 172 against 37 | VA15.3 |
| **The time is instructions, not memory.** `vte-scrolling` runs 5.56 G instructions at 4.7 a cycle with 3.4% of loads missing L1: 2,085 instructions a `y\r\n` line, where the budget leaves room for about 400. Making less garbage does not help by itself: cutting a scroll's allocation by a third moved its time 2% | VA15.4 |
| **Priced one operation at a time**: a line feed that scrolls costs 1,243 instructions (49 ns), a cursor move 701, an SGR of seven parameters 1,425, a one-character print about 460 and each further character about 80. A `\r`, which copies the 20-field `Term`, costs 60 | VA15.5 |
| **No one cost dominates; the layers do.** A one-character print passes through four functions, two trampoline bounces, a closure made and applied, a `Term` and a `Screen` copied and two bounds-checked builder calls, each 30–140 instructions | VA15.5 |
| **Three fixes in the probe**: a CSI's parameters in one `Builder` (`dense_cells` 54 → 35 ms); a width table instead of two binary searches (`vte-unicode` 46 → 13, in budget); and reusing a scrolled-away row, which helps the scrolls 2% and costs `ls` 17% | VA15.6 |
| **Two in the compiler and runtime, measured or bounded**: updating an affine record in place is worth 10–25% on the scrolls, and is unsound under D933 as it stands; `tr_new`, which does not know its element's size, allocates twice for every new builder, about a fifth of a cursor move | VA15.7 |
| **With every fix measured, the scrolls are still 3–4× over.** What is left is the screen's design: each line scrolled is copied into a scrollback page and pushed onto a page array, where Alacritty's grid is one ring holding its scrollback too, and a scroll moves an index | VA15.8 |

### VA15.2 · `core`'s builders an element at a time

The register's item (§VA14) had joined pages (`PACK=points`) costing `ls`
270 ms of 425 in `map`, `keepIf` and `mapAndFlatten`'s handles and D903's
copies. On the new runtime each element is a store into the transient:

| `ls` | D903 | in place |
|---|---:|---:|
| `PACK=cells` | 155–179 | 81–86 |
| `PACK=points` | 424–427 | 252–262 |

`perf` on the second puts `attrRuns` at 26%, `regionUp` 21%, `writeAscii`
9%, `textPoint` 6% and `join` 5%, and `Array.mapHelp` at 0.16%. Writing
`core`'s three as runs (§VA14.1's second item) has nothing left to win; the
register item closes.

### VA15.3 · Against the budget

| input | D903 | now | budget | over |
|---|---:|---:|---:|---:|
| `cup` | 129–133 | 89–91 | 56 | 1.6× |
| `gitlog` | 204–217 | 134–137 | 132 | 1.02× |
| `ls` | 154–159 | 79–82 | 124 | — |
| `cursor_motion` | 60–62 | 44–47 | 28 | 1.6× |
| `dense_cells` | 59–65 | 54–55 | 28 | 1.9× |
| `light_cells` | 36–38 | 13–14 | 24 | — |
| `scrolling` | 273–275 | 220–223 | 42 | 5.2× |
| `bottom_region` | 228–235 | 172–178 | 37 | 4.6× |
| `bottom_small_region` | 270–273 | 170–177 | 132 | 1.3× |
| `fullscreen` | 45–47 | 21–22 | 45 | — |
| `top_region` | 238–243 | 182–186 | 223 | — |
| `top_small_region` | 419–423 | 255–260 | 125 | 2.0× |
| `unicode` | 59–61 | 46–49 | 25 | 1.8× |

By function (`perf`, the probe as built): the CSI parser (`csi`) is a
quarter to half of `cup`, `cursor_motion` and `dense_cells`, with
`arr_append` and `geng_array_alloc` another quarter: each parameter is an
`Array.pushLast` onto an array made for the sequence. `Width.find` is 59% of
`vte-unicode`, two binary searches a codepoint over 121 and 359 ranges. The
scrolls are `regionUp`, `ground`, `copyRows`, `setRow` and `memmove`.

### VA15.4 · Instructions, not memory

On `vte-scrolling` (`y\r\n` 2,666,667 times), `perf stat`: 5.56 G
instructions in 1.19 G cycles, 4.7 a cycle; 2.66 G loads, 3.4% of them
missing L1; 3.0 M L2 misses in all. That is 2,085 instructions and about 81
ns a line, where Alacritty takes 16 ns. Sampled profiles put most of
`regionUp` on one load of the `Screen` record it copies, which looked like a
store-forwarding stall or a miss; neither is it. Copying records a word at
a time instead of 16 bytes changed nothing, and a smaller nursery, which
would fit the L2 where the default 4 MB does not, made every input slower
(128 KB: `vte-scrolling` 381 ms; 4 MB, the default, 216; 8 MB 211), from the
collections it adds. The sample sits where an instruction-bound loop's skid
puts it.

Nor is allocation the cost. The probe allocates 480–600 bytes for every
byte of a scroll input (`GENG_NURSERY_STATS`: 4.5 GB on `vte-scrolling`,
1,089 minor collections), against 3–66 on the others. Reusing the row a
scroll sends away (§VA15.6's P2) cut that to 3.0 GB and 719 collections, and
the time from 221–225 to 216–219.

### VA15.5 · One operation at a time

`ops.py` writes 2,000,000 of one operation; `perf stat` counts the
instructions, less the file it builds on. On the probe with P1 and P2
(§VA15.6):

| operation | instructions | ns |
|---|---:|---:|
| `\r` alone (a `Term` copy and the dispatch) | 60 | 5 |
| a line feed at the bottom row: a scroll, the row to the scrollback | 1,243 | 49 |
| a one-character print run (`y\r` less `\r`) | ~460 | 13 |
| each further character of a run (an 80-column line) | ~80 | ~3 |
| `y\r\n`, one line of `vte-scrolling` | 2,098 | 82 |
| a cursor move, `ESC[10;10H` | 701 | 24 |
| an SGR of seven parameters | 1,425 | 44 |

Callgrind, on 200,000 of each, says where each operation's instructions go,
exactly. **A one-character print** (`y\r`, 522): `written` 138 (it copies
`Term` and `Screen`, sets the extent and calls `Builder.update`);
`ground`'s step 83 and `printAscii`'s 73, the two bounces between them
through D14's trampoline, whose dispatch is 28 more; the `writeAscii`
closure `written` is handed, made and applied, 56, and `Builder.update` 49;
minor collections 27; `memset` 16. **A scroll** (`\n`, 1,242): `regionUp`'s
records and the `Screen` copies 375; the scrollback, `geng_array_alloc` 144
and `arr_append` 88, the row and the page it is pushed onto; clearing 160
cells with `Builder.fill`, an element at a time, 169; minor collections 72;
`memset` 44. **A cursor move** (`cup`, 722): the parser and dispatch in
`csi` 310; P1's parameter builder 176, of which `tr_new`'s second allocation
and `toArray`'s shrink are most (§VA15.7); `escape` 70; `ground` 93.

So no one cost is the gap. Each operation goes through several functions
each 30–140 instructions, a record copied at most of them, where Alacritty's
parser is a table walk writing into a cell array.

### VA15.6 · Three fixes in the probe

Each a patch in `bench/core-survey/variants/`, every checksum the same:

| input | now | P1 | P1+P2 | P1+P2+P3 | budget |
|---|---:|---:|---:|---:|---:|
| `cup` | 89–91 | 85–87 | 86–89 | 86–88 | 56 |
| `gitlog` | 134–137 | 143–146 | 155–158 | 150–151 | 132 |
| `ls` | 79–82 | 81–85 | 95–95 | 101–104 | 124 |
| `cursor_motion` | 44–47 | 43–43 | 42–45 | 42–45 | 28 |
| `dense_cells` | 54–55 | **35–38** | 37–37 | 36–37 | 28 |
| `scrolling` | 220–223 | 221–225 | 216–219 | 210–212 | 42 |
| `bottom_region` | 172–178 | 173–178 | 169–171 | 166–170 | 37 |
| `fullscreen` | 21–22 | 21–22 | 28–29 | 30–31 | 45 |
| `top_small_region` | 255–260 | 256–258 | 251–256 | 252–254 | 125 |
| `unicode` | 46–49 | 47–49 | 46–48 | **13–14** | 25 |

- **P1, a CSI's parameters in one `Builder`**, `Builder.empty 16` at the
  sequence's start and `toArray` at its final byte, where each parameter was
  an `Array.pushLast` onto an array of its own. `dense_cells`' SGRs of seven
  parameters go from 54 to 35 ms; a cursor move's two, a few ms.
- **P2, the row a scroll sends away cleared in place and reused** as the new
  bottom row, with a `slice` of it to the scrollback, where a fresh blank
  row (a frozen `Array` its first write copies) came in. It is a loss: a
  slice copies the row's cells where `toArray` handed its buffer over, and
  `ls`, `gitlog` and `fullscreen`, whose rows are long, are 8–35% slower;
  the scrolls gain 2%.
- **P3, the width a lookup**: every codepoint below U+20000 as 2 bits, 8,192
  `Int`s built once from the same ranges, where each codepoint did two binary
  searches. `vte-unicode` goes from 46 to 13 ms. The table is built in the
  timed run, at first use, which is the 3–5 ms `light_cells`, `ls` and
  `fullscreen` gain in the last column; generated as a literal it would cost
  nothing.

### VA15.7 · What the compiler and runtime could take away

- **An affine record updated in place.** `Term` and `Screen` hold builders,
  so they are affine (D921) and the checker proves each used once; the
  compiler could write `{ t | x = 0 }` into `t`. `inplace_records.py` does
  it to a build's C for those two records, a pointer field written passing
  the barrier: the scrolls go from 210–212 to 176–179 (`scrolling`),
  166–170 to 134–138 (`bottom_region`), 252–254 to 214–215
  (`top_small_region`), `cup` 86–88 to 75–79, `dense_cells` 36–37 to 30–32.
  **And it is wrong**: `cup`, `ls` and `dense_cells` answer other
  checksums. D933 lets a plain field be read after its record was moved,
  and such a read now sees the write. Sound, it needs the compiler to know
  the old record is not read again; the checker knows where every use is,
  and could say so of each update.
- **`tr_new` does not know its element's size** (C7's primitive is not told
  it), so it allocates an empty buffer that the first write replaces: two
  allocations and the copy routine for every new builder. With P1 a cursor
  move pays 176 instructions of its 722 in the parameter builder, most of
  them that and `toArray`'s shrink.
- **D14's trampoline** between top-level functions that tail-call one
  another: each bounce stores the next call's arguments in a struct, returns
  and is dispatched by a `switch`. The parser's functions are such a group;
  a one-character print bounces twice, and the dispatch alone is 28 of its
  522 instructions, about 50 with the stores. Not measured apart.
- **A closure per print run**: `written` takes the row's write as a
  function, so each run makes a partial application of `writeAscii` and
  `Builder.update` applies it, 105 instructions of a one-character print.
  `Core.Pass.FoldSpec` copies six folds for a known lambda; `Builder.update`
  and a program's own higher-order functions it does not. The probe could
  write the row without the callback.
- **`Builder.fill` an element at a time**: clearing a row of 160 cells is
  169 instructions; a `memset`-like fill for a narrow element would be a
  tenth.

### VA15.8 · What is left: the scroll

With all of it, the unsound in-place records included, the scrolls are
still 3–4× over:

| input | now | everything above | budget |
|---|---:|---:|---:|
| `scrolling` | 220–223 | 176–179 | 42 |
| `bottom_region` | 172–178 | 134–138 | 37 |
| `bottom_small_region` | 170–177 | 139–144 | 132 |
| `top_small_region` | 255–260 | 214–215 | 125 |
| `cup` | 89–91 | 75–79 | 56 |
| `cursor_motion` | 44–47 | 36–37 | 28 |
| `dense_cells` | 54–55 | 30–32 | 28 |

A scroll here takes the leaving row out of the ring, trims it into an
`Array`, pushes it onto the page being filled, and every 256 rows joins the
page into D901's two `Bytes`; then it brings a blank row in, moves the
region's rows and copies the records around them. Alacritty's grid keeps its
scrollback in the same ring as the screen: a scroll moves the ring's start,
and the row coming in is the oldest one, cleared. The probe's design pays a
copy of every line into the scrollback at the moment it scrolls, which
D901 chose for the collector's pauses (§VA7.7), and which no fix above
touches.

Not measured: a screen whose ring holds recent scrollback as rows and joins
them into pages in batches as they age, which is what would test that; the
fixes' effect on node; and graphemes, the wrapped flag, tabs and OSC, which
the probe still leaves out (§VA9, `phase1-core.md` §7) and which only add.

### VA15.9 · For Gilbert

1. **The scroll is the design question.** The scroll inputs are where the
   core is 4–5× over, and nothing measured here closes it. *Leaning:
   prototype next, in the probe, a ring that keeps recent scrollback as row
   builders and joins rows into D901's pages in batches as they leave a
   window of rows, Alacritty's design with D901's pages behind it, and
   measure it against D902 and G7's pauses together.*
2. **P1 and P3 go into the core.** *Leaning: yes*, as parameters in a
   builder and a generated width table; P2 does not.
3. **In-place updates of affine records.** 10–25% on the inputs that copy
   `Term` and `Screen` most, a guarantee the checker already has, and wrong
   as long as a plain field may be read after a move (D933). *Leaning:
   survey it as a compiler change*: the checker marks each record update
   whose old record nothing reads again, and the backends write those in
   place, D933 kept.
4. **The runtime and backend items** (`tr_new`'s size, a fill for narrow
   elements, D14's bounces measured apart). *Leaning: `tr_new` and the fill
   are small runtime changes worth making when the core is written; the
   trampoline is measured on its own before anything is decided.*
5. **The closure a print run makes.** *Leaning: write the core's print
   without the callback; a specializer for a program's higher-order
   functions only if the core shows it more than once.*

## VA16 · Gilbert's answers to §VA15, and the screen's ring built (2026-10-26)

Gilbert took all five of §VA15.9's leanings. This section is what each
became. Two came out other than leaned: the print without a callback is done
by the compiler, since written by hand it costs more (D982), and the fill
for narrow elements is measured and left as it is (D981). The ring needed
`Builder.slice` to be one copy, which is a new primitive (D983). The fork
at `bfd4dfdb`, `core` at `4507587`, and geng-lang and visiterm at the
commits that land this section; the tools are `bench/core-survey/`. Times are ms, least–most of five runs, on
the 9950X.

- **D978 · The screen's ring holds recent scrollback as rows, and pages are
  joined from it 256 rows at a time.** The main screen's ring is 563 row
  builders: the 50 of the screen, up to 512 rows of scrollback before them,
  and a free one after. A full-screen scroll moves `base`, which makes the
  top row scrollback, and clears the free row in place as the new bottom
  row: nothing is copied and nothing allocated. When the ring is full, the
  oldest 256 rows of its scrollback are copied out trimmed (`Builder.slice`)
  and joined into D901's page, and their builders are free to be written
  again. A region that touches the top scrolls the same way; any other
  region moves its own rows while the ring holds scrollback, and the
  alternate screen, which keeps none, is a ring of 51 and turns as before.
  Built in visiterm's probe (`Hot.geng`).
- **D979 · P1 and P3 are in the probe, P2 is not.** A CSI's parameters are
  one `Builder`, and a codepoint's width below U+20000 is two bits of an
  8,192-word table, generated as a literal by `gen-width.py`, so nothing
  builds it at run time.
- **D980 · Updating an affine record in place is surveyed as a compiler
  change** (§VA16.4), and the survey has a question for Gilbert (§VA16.6).
- **D981 · `tr_new` is told its element.** The C backend names it by its
  element's shape, as `tr_generate` is (D505), and its buffer is of that
  element's size from the start, so the first write no longer replaces it.
  Plain `tr_new` stays for an element no shape is known for. The fill for
  narrow elements is measured and not changed, and D14's trampoline is
  measured on its own and not changed (§VA16.3).
- **D982 · A higher-order function's call given a partial application is a
  direct call, once the function is inlined.** `Core.Pass.Inline` already
  made a partial application bound by a `let` and applied at once into the
  one call. It now does so where the application is further in: inside the
  body's `let`s and `case`s, under no lambda, join or recursive group, with
  every argument the partial application holds free of effects and no
  binder on the way naming one of them. `core`'s `Array.Builder.update` is
  `@inline`, so `update p (write a b) row` is `T.set row at (write a b
  (T.get row at))` with no closure. The probe's print writes `written`'s
  work out so that the call is visible to the pass.
- **D983 · `Array.Builder.slice` is one primitive, `tr_slice`** (code 195,
  after every code that existed): one `memcpy` natively, `Array.prototype.slice`
  on JavaScript, and on the BEAM the range of the tree as a list. It was a
  loop of `get` and `push`, about eight instructions an element. The
  ownership checker reads it as a read of the builder that keeps a value of
  its element twice, as the loop it replaced did, so `slice` is still
  refused on a builder of builders (D932); `corpus/own/slice-rows` holds
  that.

### VA16.1 · Against the budget

Each column adds to the one before it. "§VA15" is the probe and toolchain
§VA15 measured; "P1, P3, `tr_new`" adds D979 and D981; "print" adds D982;
"ring" adds D978 and D983 and is the probe as committed; "+ in place" is
§VA16.4's ceiling, 54 of the 55 record updates written in place by
`inplace_sites.py`. One run of all five builds, one input at a time,
just after the gates; the §VA15 binary read 220–223 on `vte-scrolling`
earlier the same day and 237–240 here, in a second run as well, so compare
the columns with each other and not with §VA15.3. Every build gives every
input the same checksum.

| input | §VA15 | P1, P3, `tr_new` | print | **ring** | + in place | budget |
|---|---:|---:|---:|---:|---:|---:|
| `cup` | 91–93 | 77–79 | 70–75 | **72–74** | 63–65 | 56 |
| `gitlog` | 140–142 | 133–136 | 128–131 | **110–113** | 93–96 | 132 |
| `ls` | 82–86 | 78–80 | 72–76 | **67–70** | 61–64 | 124 |
| `cursor_motion` | 45–47 | 38–40 | 34–37 | **35–37** | 30–32 | 28 |
| `dense_cells` | 54–57 | 33–35 | 33–35 | **34–36** | 26–28 | 28 |
| `light_cells` | 12–14 | 11–13 | 10–11 | **12–13** | 10–11 | 24 |
| `scrolling` | 237–239 | 221–224 | 214–216 | **143–145** | 117–118 | 42 |
| `bottom_region` | 191–195 | 174–181 | 167–170 | **160–163** | 124–127 | 37 |
| `bottom_small_region` | 189–192 | 170–171 | 164–169 | **158–160** | 125–127 | 132 |
| `fullscreen` | 22–24 | 22–23 | 20–23 | **20–22** | 18–20 | 45 |
| `top_region` | 200–202 | 183–186 | 174–177 | **167–170** | 143–147 | 223 |
| `top_small_region` | 277–278 | 257–262 | 250–258 | **237–239** | 213–215 | 125 |
| `unicode` | 46–47 | 13–14 | 13–14 | **15–16** | 13–14 | 25 |

- **Six inputs of thirteen meet the budget**, where §VA15 had four: `gitlog`
  (110–113 against 132) and `unicode` (15–16 against 25) join `ls`,
  `light_cells`, `fullscreen` and `top_region`. With the records written in
  place `dense_cells` would be a seventh.
- **The ring takes `vte-scrolling` from 214 to 144**, and a `y\r\n` line
  from 2,085 instructions to 1,339 (callgrind). The other scrolls gain
  3–6%: `bottom_region` and `bottom_small_region` run on the alternate
  screen, which keeps no scrollback, and `top_small_region`'s region moves
  the rows below it.
- **The scrolls are still 1.2–4.4× over**, `scrolling` 3.4× and
  `bottom_region` 4.4×, and 2.8× and 3.4× with the records in place;
  `cup`, `cursor_motion` and `dense_cells` 1.25–1.3×.

### VA16.2 · The ring, and what it cost to get right

The first ring copied each row out with `Builder.slice`, which was a loop of
`get` and `push`: `vte-scrolling` went from 214 to 153, and `ls` from 72 to
90 and `fullscreen` from 21 to 27, whose rows are long, with `slice` 19% of
`ls`. Handing each row over instead (`toArray`, as the old screen did, and a
fresh blank row in its slot) took `vte-scrolling` to 251: the free row is
then a shared blank, which its clearing copies before it fills. With
`slice` one copy (D983), the first ring is the table's: no row is allocated
on a scroll, and each row is copied once, into its page. Every row the ring
holds is a builder of `Int`s, which Boehm does not scan.

**G7's pauses, with D901's joined pages** (`PACK=points`), one screen with
100,000 lines of scrollback, three runs each (`GENG_GC_PAUSES`,
`pauses.py`):

| input | build | minor collections | minor p99 | longest minor | full | longest full |
|---|---|---:|---:|---:|---:|---:|
| `ls` | print | 333 | 0.89–1.03 | 0.95–1.08 | 33 | 0.87–1.00 |
| | ring | 310 | 0.77–0.82 | 0.81–0.86 | 33–34 | 0.75–0.80 |
| `vte-scrolling` | print | 1,445 | 0.06–0.19 | 0.79–0.86 | 13 | 0.74–0.79 |
| | ring | 844 | 0.06–0.07 | 0.84–0.89 | 6 | 0.80–0.82 |
| `gitlog` | print | 577 | 0.87–0.92 | 0.92–0.93 | 26 | 0.86–0.89 |
| | ring | 469 | 0.08–0.21 | 0.84–0.90 | 25–27 | 0.80–0.85 |

Level or better on every column, and well inside 4 ms. The ring adds 563
rows of 640 bytes a screen, about 360 KB of pointer-free objects; four or
eight panes were not measured with it (§VA7's probe is not the ring).

### VA16.3 · The runtime and backend items (D981)

- **`tr_new`**: a cursor move is 701 → 576 instructions, `cup` 86–88 → 77–79.
- **The narrow fill is already vectorized.** Clearing a row of 160 `Int`s
  is 142 instructions in a loop of 16-byte stores, which is what the
  baseline x86-64 the C is compiled for has; §VA15.7's "a tenth" was wrong.
  Written as 64-byte blocks it is 122, 1.5% of a scroll, and the runtime
  keeps the loop. Wider stores would need a build for one CPU, or the
  runtime choosing its fill at start-up.
- **D14's trampoline, measured on its own** (`variants/d14-off.patch`, no
  group trampolined, so a tail call to a sibling is a plain C call, which
  clang makes a jump where it can): a print is 64 instructions cheaper and
  the scrolls 3–5% faster, but `cup` goes from 77 to 132 ms, `gitlog` 134
  to 261 and `cursor_motion` 38 to 68. The CSI parser's functions take
  eight arguments, more than the registers that carry a call's, so clang
  cannot make those calls jumps, and each one grows the stack. Nothing is
  changed: a better trampoline bounces only where a jump cannot be made, or
  uses `musttail` where both compilers have it, and the register says so.

### VA16.4 · Updating an affine record in place, surveyed (D980)

`inplace_records.py` wrote every update of `Term` and `Screen` into the old
record, and three inputs answered wrong (§VA15.7). `inplace_sites.py` does
it at chosen sites. With one site at a time against `cup`, one of the 55
breaks it:

```gren
2 ->
    csi bytes n 0 { t | ps = 0, params = [] } (Builder.fromArray t.params) t.cur t.priv
```

Arguments are evaluated in order, so the update is made first, in place,
and `t.params`, `t.cur` and `t.priv` are then read from the record it wrote:
`params` is `[]`. It is D933's read, a plain field read after its record was
moved, and the only one in the probe. With the other 54 in place every input
gives its checksum, and the table's last column is the gain: 10–24%.

So the compiler needs to know, for each update of an affine record, whether
anything reads the old record after it, and the checker is where that is
known: it walks every use of every local in evaluation order (D934), and an
update's base is a use. A built version would be:

- the checker marks each update of an affine record whose base is a local
  that nothing reads after the update, on any path, and the mark goes into
  Core with the update (a flag on `EUpdate`, a C10 wire field);
- the C backend writes a marked update into the old record, each pointer
  field through the barrier as `geng_transient_copy` does, and JavaScript
  assigns the fields of the old object; the BEAM, whose tuples are values,
  copies as it does now;
- an update the checker does not mark is copied, as every one is now. A
  program loses nothing by a D933 read; it loses the in-place write at that
  site, and the `csi` call above, written with the three reads bound first,
  is marked.

What it does not settle: whether a marked update stays marked through the
passes after the checker (the oracle of §OW35 checks the passes up to
`floatin`, and `FloatIn` moving a read past an update would make a mark
wrong), and what a record that is not affine gets, which is nothing: no
proof says it is used once.

### VA16.5 · What is left

At 1,339 instructions a `y\r\n` line on the ring (callgrind, 200,000
lines): `regionUp` and the ring's turn 305; the print, with the `Term` and
`Screen` copies it makes, 285; clearing the free row 287, of which `fill`
is 169; `ground` and the trampoline's dispatch 175; minor collections 69. A
copy of the 20-field `Term` is in most of them, which is §VA16.4's 10–24%.
Not measured: the fixes on node, where the probe does not build (it is
native); four or eight panes with the ring; and graphemes, the wrapped flag,
tabs and OSC, which the probe still leaves out (§VA9) and which only add.

A new primitive cannot be built in one step: the CLI that builds the new
compiler is the old one, and its ownership checker cannot read a module
that holds code 195. `tr_slice` went in as two builds, the first without
`core`'s use of it.

### VA16.6 · For Gilbert

1. **Build in-place updates of affine records** (§VA16.4)? 10–24% on the
   inputs over budget, and one site in the probe that keeps its copy
   because of D933. *Leaning: yes, as §VA16.4 sets out*, with the passes
   after the checker held to the marks as §OW35 holds them to the checker,
   and no warning where a D933 read costs a site its mark (no compiler
   warnings); `GENG_OWN_REPORT` can list the sites for a program that wants
   to know.
2. **D14's trampoline** (§VA16.3): a print pays 64 instructions in it, and
   taking it away costs the parser twice that. *Leaning: register it, and
   take it up after (1)*, since (1) is the larger gain and touches the same
   records.

## VA17 · Gilbert's answers to §VA16.6, and records updated in place (2026-10-27)

Gilbert took both of §VA16.6's leanings: build the in-place updates of affine
records, and leave D14's trampoline registered until after them. The first
is built, though not where §VA16.4 put it. The mark is made by a pass of the
compiler's, the last one, over the whole program, rather than by the
ownership checker (D984), because the survey's premise left out the read
that matters most. Its first form was too dear for a large program, which
the scaling gate found, and D988 makes its work linear.

- **D984 · An update is written in place by `Core.Pass.InPlace`, the last
  pass, which proves for itself that nothing reads the old record.** §VA16.4
  had the checker mark each update whose base nothing reads after it, in the
  function it is in. But the read D933 allows is not only there: a caller
  that hands `t` to a function and reads `t.cur` when it returns reads the old
  record after the callee's update, and only a walk of the whole program sees
  both. The pass has the whole program and the build's roots, so a function's
  parameter is taken as its own only when every call of it hands it a value
  nothing else holds, a fixed point over the program. It runs after every
  pass that moves an expression, so no pass can move a read past a mark,
  which was §VA16.4's open question. It rests on nothing the checker proves,
  and marks only an update of a record that holds an affine value, as D980
  asked; the analysis itself would hold for any record.
- **D985 · The mark is `EUpdate`'s third field, `Copy` or `InPlace`, and
  `in_place`, field 3 of the wire's `EUpdate`.** A `bool` the canonical
  profile leaves out when false, so an update the pass does not mark changes
  no byte. The C backend writes the fields into the record, every value made
  before the first is written and each pointer through the nursery's barrier
  (D561); JavaScript calls `_Record_assign`, which assigns the fields of an
  object made first; the BEAM, whose tuples are values, copies. The pass is
  in the defaults natively and on JavaScript.
- **D986 · A lambda's read of a number from an affine record it captures is
  made when the lambda is.** A closure may be called after any write, so a
  record it captures is shared for as long as it lives, and one it only reads
  an `Int` from would never be written in place. `\row -> set t1.x c row`
  becomes `let $hoisted0 = t1.x in \row -> set $hoisted0 c row`, which under
  copying is the same program: `t1` never changes. A join's body is not a
  closure and is left as it is, and a join's parameter, like a lambda's,
  hides a local of its name from the replacement.
- **D987 · `GENG_INPLACE_REPORT=<file>` lists every update of an affine
  record, in place or why it copies**, every call and jump that hands one on
  shared, and each function's facts; `GENG_INPLACE_ROUNDS=<n>` stops the
  fixed point after `n` rounds, which is unsound and is for reading the
  report, since the first round's copies are what the rest follow from. Both
  are reports, as `GENG_FLOATIN_CENSUS` is.
- **D988 · The pass costs a build linear work in its size, and the scaling
  gate holds it there.** Its first form failed four of the gate's `source`
  probes (§VA17.2): the fixed point walked every definition twice a round,
  and the walk asked of each node's type, and of each lambda's body and each
  access chain, things that walked them whole, n² in a nest n deep, as D780
  found of `mono`. A round now walks again only a definition one of whose
  facts changed: its own parameters', or those of a function it names, which
  are all a walk reads, so the rounds' facts are the ones walking everything
  would give. What a type can hold is asked once per type, by its interned id
  (D743). An access chain is walked from its record out, `hoist` gathers a
  lambda's reads from its children rather than walking its body again, and a
  program with no update the pass could mark is left unwalked. The report's
  lines are not made when no report is asked for. Each change left the
  probe's Core and binary the same byte for byte. `NATIVE_PASSES`, the list
  `geng-hs-mono` and `core-golden.py`'s `mono/` goldens use, gains `inplace`,
  so the marks are pinned: three cases' goldens move, by marks and by D986's
  hoisting only.

### VA17.1 · What the pass proves

An update may write its record in place when the record is reached only
through the update's base: nothing evaluated after the update reads it, or
reaches it through another name, and the record came to the base whole. The
walk follows Core's order of evaluation (a call's arguments left to right,
an update's base and then its fields, a `let`'s value before its body, into
a join from every jump to it) and carries two sets down: what is read after
an expression is evaluated, which a write inside it may not be read by, and
what holds or reads its value once it is handed on, which decides whether
the value is anyone else's.

- **Places and snapshots.** Every local is a root, or an alias of a place in
  one: a `let` of a local's field, a pattern's binder. An alias holds what
  was read when it was bound, so a later read of it does not see a write to
  the record above it: `csi`'s arguments written with `t.params` bound first
  (§VA16.4) are in place, and so is an update whose fields read the old
  record, since every field's value is made before the first is written.
- **Roots that are their own.** A record, constructor, array or update just
  made; a call of a function whose result holds nothing but what it made and
  what it was handed (`fresh`); a function's parameter when every call of it
  hands one, and a join's when every jump does. A global, a primitive's
  result, a lambda's parameter and a function's whose callers are not all
  known (a root, or one used as a value) are not.
- **What may share.** A value made from others may share objects with them:
  a call's result with its arguments, a record with its fields. A root bound
  to one is linked to the places it was made from, and a read of a linked
  place after a write counts as a read of the record. A link says only that
  two subtrees may share somewhere, so the other place stands whole, and a
  link to a root nothing reads after the binding is dropped, since no read
  can see it. Whether two parts of one value share is asked of one part's
  own places against the other's linked ones; a field holds the record it is
  written into only if the field's type can hold the record's type.
- **Escapes.** A value handed while it is still read to something that may
  keep it where nothing follows it (an extern, a function value, a closure,
  a builder's primitive, a join's parameter) makes the place it came from
  shared, and nothing under that place is written in place. A function's
  parameter that such a thing may keep is a fact of the function's (`kept`),
  so its callers know.

The facts move one way each (a parameter's and a result's from true to
false, `kept` from false to true), so the program's fixed point ends; one
that has not settled in a hundred rounds is given the facts that mark
nothing, and a definition's own is bounded the same way. A copy is always
right, and the pass leaves one wherever it cannot prove the write unseen.

**How the facts came apart, and back.** The first form of the pass marked 2
of the probe's 84 updates. `GENG_INPLACE_ROUNDS=0` showed why: a call's
result counted as its own only when every argument was handed on alone, so
`eraseDisplay`'s `line = eraseLine how t`, with `t.y` read after it, made
`eraseDisplay`'s result shared, and that made `dispatch`'s, `csi`'s and at
last `ground`'s parameter shared, and with it every function the parser
reaches. Linking `line` to `t` instead, and counting a later read of `t` as
one of `line`, keeps the copy where it belongs. Three narrower things came
out the same way: a closure that read one number from the record it
captured (D986); `{ t | screen = $fscreen }`, whose base was taken to read
the `screen` it replaces; and a link that mapped a path through a value made
from another, which is unsound (`{ held = t }` holds `t` at `held`, not at
the root) and was taken out.

### VA17.2 · Measured

**The probe.** Built with native's passes and with them and `inplace`,
`PACK=cells`, five runs of each input one at a time on an idle machine
after the gates, least and most of the times the probe reports. Both builds
give all thirteen inputs the same checksum under `PACK=cells` and
`PACK=points`. "ring" and "+ in place" are §VA16.1's, the probe as
committed and §VA16.4's ceiling, for comparison across days.

| input | ring (§VA16.1) | + in place (§VA16.4) | **copy** | **in place (D984)** | budget |
|---|---:|---:|---:|---:|---:|
| `cup` | 72–74 | 63–65 | 72–91 | **60–63** | 56 |
| `gitlog` | 110–113 | 93–96 | 109–111 | **90–94** | 132 |
| `ls` | 67–70 | 61–64 | 67–70 | **60–62** | 124 |
| `cursor_motion` | 35–37 | 30–32 | 35–37 | **29–31** | 28 |
| `dense_cells` | 34–36 | 26–28 | 33–34 | **25–26** | 28 |
| `light_cells` | 12–13 | 10–11 | 11–12 | **9–11** | 24 |
| `scrolling` | 143–145 | 117–118 | 144–148 | **109–110** | 42 |
| `bottom_region` | 160–163 | 124–127 | 160–166 | **114–117** | 37 |
| `bottom_small_region` | 158–160 | 125–127 | 158–161 | **115–120** | 132 |
| `fullscreen` | 20–22 | 18–20 | 21–22 | **19–20** | 45 |
| `top_region` | 167–170 | 143–147 | 165–169 | **112–115** | 223 |
| `top_small_region` | 237–239 | 213–215 | 237–240 | **190–191** | 125 |
| `unicode` | 15–16 | 13–14 | 13–15 | **13–13** | 25 |

- **Eight inputs of thirteen meet the budget**, where §VA16 had six:
  `dense_cells` (25–26 against 28) and `bottom_small_region` (115–120
  against 132) join them.
- **The pass does better than §VA16.4's ceiling** on the scrolls (`scrolling`
  109 against 117, `top_region` 112 against 143), though it leaves 4 of 84
  copies where the ceiling wrote 54 of 55. The ceiling's script rewrote the
  source's 55 updates; the pass marks the 84 in Core after `inline`, which
  copies functions into their callers. Which of the extra marks the scrolls
  gain by was not measured.
- **The scrolls are still over**: `scrolling` 2.6×, `bottom_region` 3.1×,
  `top_small_region` 1.5×; `cup` and `cursor_motion` 1.1×.

**What it costs a build.** The Haskell binary's bytes allocated
(`GHCRTS=-t`), which the scaling gate counts, and wall time; each the same
on three runs.

| build | without `inplace` | with it |
|---|---:|---:|
| the probe, native, with the report and the passed Core written | 2.34 GB, 4.52 s | 3.71 GB, 4.93 s |
| `custom-type` 4,000, the passes | 6.04 GB, 2.08 s | 6.94 GB, 2.48 s |
| `custom-type` 16,000, the passes | 17.5 GB, 6.30 s; most resident 402 MB | 19.7 GB, 7.14 s; 411 MB |
| `nesting` `record` 1,024, native | 2.34 GB | 2.91 GB |
| `nesting` `record` 4,096, native | 2.64 GB | 3.23 GB |

The pass's own cost on a small program is about 0.57 GB, its walk of
`core`, and grows with the program as the other passes do. Its first form
cost 4.3 GB more on `custom-type` at 4,000, with 520 MB resident against
97, and passed the gate's 4 GB cap at 16,000; on `nesting` `record` it added
1.66 GB above the size-2 build at 4,096 against 0.08 at 1,024, and an
equality on that record, whose `Eq` is lambdas nested as deep, 31 GB.
`GENG_INPLACE_ROUNDS` and a profiling build located each of D988's causes.
The sixteen gates pass, the scaling gate among them with no flag it does
not expect.

### VA17.3 · What it leaves

- **Four of the probe's 84 updates copy.** `csi`'s, which reads `t.params`,
  `t.cur` and `t.priv` after it, by D933, as §VA16.4 found; it is the one
  that answered wrong when every update was written in place. Two of
  `eraseLine`'s, whose caller `eraseDisplay` reads `t.y` after handing `t`
  to it, which is the hazard D984 is for. And one of `blankRows`', which a
  finer analysis would write: `eraseDisplay`'s `line.screen` is linked to the
  whole of `t` while `t.y` is still read, though a `Screen` cannot be where
  `t.y` is. The register has it, with the other places the analysis is
  coarser than it need be: what a value escapes into is shared for the rest
  of the definition, not only after it, and a function's result is fresh or
  not for the whole function, not by branch.
- **A record that holds no affine value is never marked** (D980). Nothing in
  the analysis needs the record to be affine: it proves the old record
  unread for itself. Writing every record in place where it can is a larger
  change to measure, natively and on node, and is registered.
- **Not measured on node.** The probe is native; the compiler's own CLI is
  built with the pass, writes 5 updates in place and builds itself byte for
  byte, and the corpus runs on `geng-hs` with it.
- **D14's trampoline** (§VA16.3) is next, as Gilbert said.

## VA18 · D14's tail calls made `musttail` calls under clang (2026-10-27)

§VA16.3 measured D14's trampoline on its own: a one-character print paid 64
instructions in it, and making a sibling tail call a plain C call cost the
CSI parser twice that, since clang cannot make a call of eight arguments a
jump and each one grew the stack. The register's two ways out were a
trampoline that bounces only where a jump cannot be made, and `musttail`
where the C compiler has it. The first rests on what an optimizer chooses,
which `-O0` does not choose, so it is not a guarantee; the second is one, and
is built.

- **D989 · A group's members call one another with `musttail` under clang,
  and through the trampoline elsewhere, from one text.** Both C compilers make
  a `musttail` call only between functions of one signature (clang refuses
  any other; gcc refuses at `-O0` a callee with more stack arguments), so
  every member's step now takes the group's parameters: each C type gets as
  many slots as the member with the most parameters of it, a member's
  parameter is the next slot of its type, and a slot a member does not use is
  handed a zero. The closure argument is kept only when a member captures,
  which a top-level function does not, so the parser's group takes 7 where
  `csi` took 8. A step returns its answer, so its body is printed once: a
  sibling tail call is `GENG_MUSTTAIL return geng_step_<sibling>(…)` under
  `#ifdef GENG_MUSTTAIL`, and otherwise stores the slots and the member's
  number in the entry's struct and returns, and the entry calls the next step
  through a `switch`, as before. `geng.h` defines `GENG_MUSTTAIL` under clang
  when `__has_attribute(musttail)` (clang 13 on), and not when
  `GENG_NO_MUSTTAIL` is defined. A call from outside the group is a call of
  the member's entry, which under clang calls the step directly, with no
  struct and no loop. The guarantee is the same either way: a chain of tail
  calls between members runs in constant stack.
- **gcc goes through the trampoline.** gcc 15 has the attribute, but 15.3
  crashes at `-O2` on the probe with it (`cc1` recursing until it is killed,
  which `-fno-inline` avoids), on two sites only, `escape`'s tail call to
  `ground` and `ground`'s to `escape`; each site alone compiles, and a
  two-function reduction by hand did not crash. gcc's Bugzilla has two open
  `musttail` bugs near it, 124532 (the attribute's flag never reset within
  a scope) and 121389 (valid calls refused under ASan at `-O0`), and not this
  one. Not reduced or reported: it is gcc's, and the register has it. gcc 13,
  the system's, has no attribute.
- **Both forms stay held.** `native.py`'s `clang -O2` and UBSan builds take
  `musttail`, its `gcc -O2` build the trampoline, over the spike's
  `mutual-recursion` ten million deep among the rest, and every binary has to
  agree. The sixteen gates pass. Their first run failed six, on the slots a
  member does not use, which `-Wunused-parameter` refuses under `-Werror`;
  each is now `(void)`, which changes no instruction of the probe.

**Measured.** The probe as §VA17 built it, with native's passes and
`inplace`, `--debug-info`, five runs of each input one at a time, least and
most. "fallback" is the new C compiled with `-DGENG_NO_MUSTTAIL`, which is
what gcc and a clang before 13 run. Every build gives every input the
checksum the baseline gives, and so does the probe built with gcc 15 and with
the system's gcc 13.

| input | §VA17 | **`musttail`** | fallback | budget |
|---|---:|---:|---:|---:|
| `cup` | 60–77 | **45–48** | 64–65 | 56 |
| `gitlog` | 91–94 | **82–86** | 96–101 | 132 |
| `ls` | 59–64 | **57–60** | 61–62 | 124 |
| `cursor_motion` | 29–30 | **22–23** | 31–32 | 28 |
| `dense_cells` | 25–27 | **17–18** | 27–27 | 28 |
| `light_cells` | 10–11 | **9–10** | 10–11 | 24 |
| `scrolling` | 108–111 | **100–102** | 110–112 | 42 |
| `bottom_region` | 112–114 | **105–106** | 118–120 | 37 |
| `bottom_small_region` | 117–119 | **111–112** | 120–129 | 132 |
| `fullscreen` | 19–20 | **18–20** | 19–21 | 45 |
| `top_region` | 110–112 | **103–107** | 115–118 | 223 |
| `top_small_region` | 190–192 | **180–185** | 195–199 | 125 |
| `unicode` | 13–13 | **12–14** | 12–13 | 25 |

Instructions per operation (`ops.py`, 2,000,000 of each, `perf stat`, less
the `\r` each file adds to as §VA15.5 does):

| operation | §VA17 | `musttail` | fallback (clang) | gcc 15 (fallback) |
|---|---:|---:|---:|---:|
| a one-character print (`y\r`) | 352 | **269** | 366 | 397 |
| a cursor move (`cup`) | 527 | **450** | 535 | 600 |
| an SGR of seven parameters | 1,157 | **1,050** | 1,182 | 1,174 |
| a line feed that scrolls | 700 | 714 | 699 | 979 |

- **Ten inputs of thirteen meet the budget**, where §VA17 had eight: `cup`
  (45–48 against 56) and `cursor_motion` (22–23 against 28) join them, and
  `dense_cells` goes from 25 to 17. A print is 83 instructions cheaper, more
  than §VA16.3's 64, since the call into the group from outside no longer
  sets up a struct either; the scrolls are 5–7% faster.
- **The scrolls are still over**: `scrolling` 2.4×, `bottom_region` 2.8×,
  `top_small_region` 1.4×.
- **The fallback is 2–7% slower than the old trampoline**, whose steps took
  each member's own parameters; a step of the group's slots passes and
  stores the ones a member does not use. Storing no zeros measured the same,
  and they keep a stale pointer from holding its object, so they stay. A
  dispatch by function pointer instead of the `switch` was tried first and
  was 50% slower on `cup` (90 ms), since clang inlines a step into a
  `switch` and cannot through a pointer.
- **D14 as a preemption point** (`concurrency-native.md` §N1) is spent under
  clang: a `musttail` call does not return to a loop that could look at a
  flag. A check can be put before the call when there is a scheduler to ask.

## VA19 · What the scrolls still cost, surveyed (2026-10-27)

After §VA18 three inputs of thirteen are over the budget, all scrolls:
`scrolling` 100–102 ms against 42, `bottom_region` 105–106 against 37,
`top_small_region` 180–185 against 125. This section measures where a
scroll's instructions go on the probe as §VA18 left it, tries two changes to
the probe, and ends with questions.

**What the budget asks.** `vte-scrolling` is 2,666,667 lines of `y\r\n`.
`perf stat` counts 1,145 instructions and 208 cycles a line: the probe runs
5.5 instructions a cycle already, so 42 ms, 87 cycles a line, is about 480
instructions at that rate. `bottom_region` is 1,271 a line and asks about
the same; `top_small_region` is 2,066 and asks about 1,430.

| input | instructions a line | cycles a line | ms | budget | instructions the budget allows, about |
|---|---:|---:|---:|---:|---:|
| `scrolling` | 1,145 | 208 | 100–102 | 42 | 480 |
| `bottom_region` | 1,271 | 216 | 105–106 | 37 | 450 |
| `top_small_region` | 2,066 | 370 | 180–185 | 125 | 1,430 |

**Where a scroll goes.** Callgrind, 200,000 operations or lines, per
operation. Callgrind sees a `musttail` jump as a call, so a group's
functions show inclusive costs that run round the cycle (`csi` at 234 a
line on an input with one escape); the figures below are self costs and
the callees of `regionUp`, which is outside the group.

- *A line feed at the bottom of the main screen* (`ops.py`'s `lf`), 691:
  `regionUp` 681 of it. Clearing the row that comes in is 309, of which
  `Builder.fill`'s 160 cells are 170; the row going to the scrollback,
  trimmed with `Builder.slice`, allocates an array even when it is empty,
  about 50; the builder's checks that it owns its buffer (`state`, `owner`,
  `size`, `pointers`, `length`) about 67; the nursery's `geng_young` and
  the barrier about 64; the record updates, `phys` and the branches the
  rest.
- *A line of `top_small_region`*, 2,066, on the alternate screen, which
  keeps no scrollback, its region rows 25 to 50: `regionUp` about 1,800,
  `moveRows` 860 of it for the 23 rows it moves back down each scroll.
  The `memmove` that moves them is 32. Allocation is about 270, almost all
  of it `holeRow {}`, the `Builder.empty 0` a moved row leaves in its
  place, which is a transient and an array; ownership checks about 230;
  `geng_young` and the barrier about 200; core's own bounds checks in
  `Builder` about 150.
- *A line of `bottom_region`*, region rows 1 to 49: besides the move, the
  row the scroll brings in is `blankRow {}`, `Builder.fromArray` of a
  shared array, which the next print copies (`geng_transient_copy`, 293 a
  line with its allocation and `memcpy`). Copies of the ring's own builder
  of rows, which D975 makes once a collection has seen it, are rare: fewer
  than 2,000 in 200,000 lines.

So the scroll's own work, moving some pointers and clearing a row, is a
small part of it; most is what each `Builder` call costs around its work,
paid once for every row a scroll moves, and the allocations of the
placeholders and blank rows the probe's moves need.

### VA19.1 · Two changes to the probe

Each a patch in `bench/core-survey/variants/`, against visiterm `183a04b`,
F2 on top of F1. Every input gives the checksum §VA18's build gives.

- **F1, a row cleared only to its extent** (`f1-clear-extent.patch`).
  `clearRowAt` filled all 160 cells; the probe keeps beside every row the
  column past which it is blank, and every move carries it, so `fill 0
  (extentAt y s)` is enough. Alacritty's grid clears a row the same way, to
  its occupied width.
- **F2, a region scroll reuses the row it drops**
  (`f2-reuse-row.patch`). On the alternate screen a region scroll
  overwrote a row and put a new `blankRow {}` in at the bottom. With a
  region at the top (`bottom_region`) the free row the move would overwrite
  is taken out first and becomes the bottom row, cleared to its extent;
  with one at the bottom (`top_small_region`) the row leaving the region is.
  The first attempt cleared the ring's free slot in the second case, which
  there holds a hole, not a row, and two checksums changed; the patch is the
  second attempt.

| input | §VA18 | F1 | F1 + F2 | budget |
|---|---:|---:|---:|---:|
| `scrolling` | 100–103 | 89–91 | 88–90 | 42 |
| `bottom_region` | 105–107 | 105–108 | 97–98 | 37 |
| `bottom_small_region` | 111–112 | 109–111 | 109–111 | 132 |
| `top_region` | 104–107 | 104–108 | 98–102 | 223 |
| `top_small_region` | 180–180 | 179–180 | 176–178 | 125 |
| `ls` | 56–59 | 57–60 | 55–56 | 124 |

The other seven inputs are level. F1 takes `scrolling` 11% and only 47
instructions a line, since `fill` keeps its fixed cost; F2 takes
`bottom_region` 8%. Neither closes a gap: the three are 2.1×, 2.6× and 1.4×
over with both.

### VA19.2 · What could close it (not built, not measured)

- **A rotation in core** (`Builder.rotate from to by`, a new `tr_`
  primitive). A region scroll is a rotation of the region's rows by one,
  the row that falls off becoming the blank one, which is how Alacritty
  scrolls a region. As one call it is one `memmove` and a saved pointer,
  one ownership check and one barrier decision for the run, and no
  placeholder, where the probe pays a hole's two allocations and a check per
  piece of the move. Applied to the rows and to the extents it would take
  the place of `moveRows`, `copyRows` and F2's row-taking. On
  `top_small_region` that is most of `regionUp`'s 1,800, and the input
  would be inside its budget if the rest of a line stays as it is, an
  estimate from the profile and not a measurement. `bottom_region` would
  still be over: its region is the screen less one row, which the ring
  already turns in one step.
- **Holes that cost nothing**: `Builder.empty 0` allocating no array (a
  shared empty one, which any write replaces) halves a hole's cost without
  a new API. A runtime change; it does nothing a rotation would not do
  better.
- **The checks around each call**: a `Builder` call on the probe's hot
  paths pays core's bounds checks and the runtime's ownership checks, and
  the nursery's for a pointer, each about 20–40 instructions, many times a
  scroll. The compiler cannot drop them today: the ownership checker proves
  a builder is used once, not that its buffer is still the one it owns
  after a collection (D975). Larger than either item above; to be surveyed
  apart if the two do not do enough.
- **`scrolling` needs the print halved too.** Its lines are a one-character
  print (269 instructions, §VA18), a carriage return and a scroll; with
  F1 the scroll is about 640, and 480 for the whole line asks for both to
  shrink. §VA15.5's closure per print run (`written` takes the row's write
  as a function) is the print's largest single item.

### VA19.3 · For Gilbert

1. **Take F1 and F2 into visiterm's probe?** Both rest on invariants the
   probe already keeps (a row's extent; what each ring slot holds), and
   every checksum is the same. *Leaning: yes, both.*
2. **A rotation in core's `Builder`** for the region scrolls? An addition
   to core's API and a new primitive, which goes in as two builds (§VA16.5).
   *Leaning: yes, measured first as a probe change once the primitive
   exists*, since §VA19.2's figure for it is an estimate.
3. **What next for `scrolling`**: its scroll and its print both have to
   roughly halve. *Leaning: the print run's closure first* (§VA15.5), since
   it is in every print, not only the scrolls', and the checks around each
   `Builder` call after it, as a survey of their own.

## VA20 · Gilbert's answers to §VA19.3, and `Builder.rotate` built (2026-10-27)

Gilbert took the three leanings: F1 and F2 into the probe, a rotation in
core's `Builder` measured as a probe change once the primitive exists, and
the print run's closure next for `scrolling`.

- **D990 · visiterm's probe clears a row only to its extent and reuses the
  row a region scroll drops** (§VA19.1's F1 and F2), in visiterm's
  repository.
- **D991 · `Array.Builder.rotate from to by` turns the elements from `from`
  up to `to` by `by` places toward the start, those that pass it coming back
  in at the end; `tr_rotate`, code 196, appended after `tr_slice`.** Its
  indexes are read as `slice` reads them and `by` modulo the run, a negative
  one turning toward the end; the primitive takes `0 < by < n` as a
  refinement, which `rotate` guards. Natively the smaller side, at most 64
  bytes, is held on the C stack while a `memmove` moves the other, and three
  reversals in place turn a run neither side of which fits: no allocation
  either way, so no collection runs while elements are out of the buffer.
  The write is barriered as `tr_copy_within`'s is. JavaScript saves the
  front with `slice` and moves the rest in a loop; the BEAM reads the run as
  a list and writes it back turned. The ownership checker reads `tr_rotate`
  as a write and `rotate` as a writer of its builder, and nothing more:
  each element is in one place afterwards, so a builder of builders may be
  rotated, where `moveWithin` needs the value it leaves behind.
  `docs/user/affine.md` names it for a builder of rows.
- **D992 · `scrolling`'s print run comes next** (§VA19.3's third), its
  closure per run (§VA15.5) first, and the checks around each `Builder`
  call as a survey of their own after it.

**How it went in.** As `tr_slice` did (§VA16.5), in two builds: the fork,
the backends, the wire table and the ownership checker first, with core not
yet using the primitive, and then core. Core's suite is 981 on every target,
ten tests of `rotate` beside `moveWithin`'s, one of them a run of 40 turned
each of the C's three ways, and `rotate` a twelfth write in the fuzz of
every version of a chain of writes. The prim diffs hold `tr_rotate` on C and
the BEAM to JavaScript at every start and turn of the five-element run and
nine turns of a forty-element one; `prim-coverage` reaches it; the fork's
`PrimSpec` pins 197 primitives and code 196, and `wire`'s no-such-primitive
is 197. The sixteen gates pass. `refine`'s core case gains `rotate`'s six
goals, all proved, its other lines moving by row only; `core-golden`'s moves
are `prim-coverage`'s new call, its link's two bindings, and the hashes of
`Array.Builder` and `Array.Transient` alone; `fmt` and `beam`'s link follow
those goldens. The fork's Haskell suite is 434.

**The probe on it.** A region scroll whose rows are one stretch of the
ring is one `rotate` of the rows and one of the extents, and `clearRowAt`
of the row that came in; one that wraps the ring's end keeps §VA19's path.
`regionDown` is the same turned the other way. Built as §VA18 builds it,
five runs of each input, every checksum the one §VA18's build gives:

| input | §VA18 | F1 + F2 | **+ `rotate`** | budget |
|---|---:|---:|---:|---:|
| `cup` | 45–48 | 45–58 | **45–57** | 56 |
| `gitlog` | 82–86 | 86–90 | **87–90** | 132 |
| `ls` | 57–60 | 55–56 | **55–58** | 124 |
| `cursor_motion` | 22–23 | 22–23 | **21–22** | 28 |
| `dense_cells` | 17–18 | 17–18 | **17–18** | 28 |
| `light_cells` | 9–10 | 9–10 | **9–10** | 24 |
| `scrolling` | 100–102 | 88–90 | **90–91** | 42 |
| `bottom_region` | 105–106 | 97–98 | **90–92** | 37 |
| `bottom_small_region` | 111–112 | 109–111 | **86–88** | 132 |
| `fullscreen` | 18–20 | 18–20 | **18–20** | 45 |
| `top_region` | 103–107 | 98–102 | **89–91** | 223 |
| `top_small_region` | 180–185 | 176–178 | **85–88** | 125 |
| `unicode` | 12–14 | 12–13 | **12–13** | 25 |

- **Eleven inputs of thirteen meet the budget**: `top_small_region` halves,
  180 to 85–88 against 125. `cup`'s highest run, 57, is one slow run of five
  in each of the last two builds; its other four are 45–48.
- **`scrolling` and `bottom_region` are still over**, 2.1× and 2.4×. Every
  region scroll is now 1,150–1,180 instructions a line (`perf stat`), as
  near `scrolling`'s 1,098 as their different paths allow; what is left is
  the print and the costs around each call, which D992 takes next.
- **`bottom_region`'s 49-row turn is 373 instructions a line** (callgrind,
  the two `rotate`s): the `memmove`s, the ownership check, and the barrier
  item by item, 54 a line by itself, measured by a build with the run
  barrier taken out (unsound, for the count only). That barrier runs only
  when the ring's builder of rows is old when it turns, which D975 means to
  make rare; why it is not here was not traced, and the register has it.

## VA21 · What a line of `scrolling` costs, by kind (D992, 2026-10-27)

D992 took the print run next, its closure per run first (§VA15.7). **That
closure is gone already**: §VA16's D982 made a partial application handed to
an inlined `Builder.update` one direct call, and the probe's `printAscii`
writes `written`'s work out so that the pass sees it. The C of a build of
visiterm `13dfbf8` calls `writeAscii` directly, with no closure made or
applied. A one-character print run (`y\r` less `\r`, callgrind) is 271
instructions. So this section prices the rest of the line, sorted by what
each instruction is for, which is the survey of the checks around each
`Builder` call that D992 put after it, and measures four changes.

**The bar.** Alacritty's core (`probes/throughput`, scrollback 10,000) runs
`vte-scrolling` at 431 instructions and 69 cycles a line, 6.3 a cycle, and
`bottom_region` at 465 and 72. The probe runs them at 1,106 and 184, and
1,183 and 187 (`perf stat`), about 6 a cycle. So the probe needs about as
many instructions as Alacritty to meet 42 ms. Alacritty's scrollback costs it
14 a line of `y\r\n` (421 with none, 435 with 10,000).

**How.** `bench/core-survey/costs.py` reads a callgrind run made with
`--dump-instr=yes`, asks `addr2line -i` for each instruction's chain of
inlined frames, and charges it to the first frame that says what it is:
*ownership* (`geng_transient_owns`, `_writable`, `_run`, `_copy`: whether a
builder owns its buffer as it is), *barrier* (`geng_young`,
`geng_write_barrier`, `geng_remember`), *alloc*, *collect* (anything under the
minor collector or Boehm), *memory* (libc's `memcpy`, `memmove`, `memset`),
*core* (a line of a library's Geng source: core's bounds checks and what they
inline), *probe* (a line of `Hot.geng`), and *prim* (a primitive's own load or
store). It does the same by the probe function an instruction runs under, and
by source line within one. Every figure is per line of 200,000 `y\r\n`, and
holds the run's start-up, 22 a line (19 of it `memory`).

**A line of `y\r\n`**, 1,092 by callgrind:

| kind | instructions |
|---|---:|
| probe: the probe's own logic | 375 |
| ownership checks | 170 |
| core's bounds checks | 139 |
| allocation | 116 |
| a primitive's own load or store | 101 |
| barrier | 94 |
| `memcpy`, `memmove`, `memset` | 54 |
| collection | 42 |

By what it is for:

- **Paging the scrollback out is the largest part, about 390** (`perf stat`
  with `SCROLLBACK=0` is 718; callgrind says 354). Every 256 lines
  `pageOut` slices each of 256 rows into an `Array` (`tr_slice`: an
  allocation of 40 and a `memcpy` for a row of one cell), pushes it onto a
  builder of rows, freezes it, and `join` flattens it (`Array.flatten`, a
  `geng_transient_run` ownership check of 35 a row) and maps it to the rows'
  lengths; then the collector sees the garbage, 25. D901 chose pages for
  the collector's pauses (§VA7.7). Alacritty pages nothing: its scrollback is
  rows in the same ring.
- **Dispatching the line's three bytes in `ground`, 188**: the byte read and
  its bounds (22), the range tests (25), the record updates of `\r`.
- **The scroll's clearing, 236**: `clearRowAt` 163 and `Builder.fill` 58,
  for a row of one cell. `clearRowAt` hands `update` the partial
  application `Builder.fill 0 (extentAt y s) blank`, and D982's fold refuses
  it because one argument it holds is a call, not known to be free of
  effects; so each scroll allocates a closure and applies it (18 and 8).
- **`regionUp` itself, 117 without the paging inlined into it**: `keep`,
  `isAlt`, the `room` record, `screenUp`'s tests.
- **`phys`**, 39, out of line and called four or five times a line.

So the checks around each call are about 400 of the line wherever they
fall: the ownership check of each `Builder` call and run (170), core's bounds
checks (139), and the barriers (94).

### VA21.1 · Four changes

Two to the probe, patches in `bench/core-survey/variants/` against visiterm
`13dfbf8`, V2 on top of V1, and two to the C a build emits, made by
`bench/core-survey/same_value.py` on V2's `--debug-info` build and compiled
as `Terminal.Native` compiles it (with `-g`; a hand compile of the base
times the same as the build).

- **V1, the extent bound first** (`v1-extent-let.patch`): `clearRowAt`
  binds `extentAt y s` by a `let`, so the partial application of `fill`
  holds only variables and D982 makes it a direct call. 30 a line. The pass
  could do this itself: bind each argument a partial application holds that
  is not known free of effects by a `let` where the partial application
  was, which keeps the order things are computed in, and saturate it later.
- **V2, a page written straight into two builders**
  (`v2-flat-page.patch`): for the `cells` packing, `pageOut` appends each
  row's slice to one builder of cells and pushes its extent onto one of
  lengths, where it built a builder of rows and flattened it. 57 a line.
  The probe's checksum reads the screen and not the pages, so V2 was checked
  by a build of each whose checksum also folds every page's cells and
  lengths: the same on every input.
- **U3, a pointer field written in place only when it changes**: §VA17's
  in-place record update writes each field and passes the barrier, though
  most of the probe's writes put back the pointer the field holds already
  (a builder answers itself natively). `if (o->f != v) { o->f = v;
  barrier }` at each of the 53 sites. Sound: a slot that holds the value
  already is accounted for, seen by the last collection or remembered when
  it was written. 51 a line, of 67 that the sites' barriers cost altogether
  (a build without them, unsound, for the count).
- **U4, `tr_set` of a pointer the same**, so that `Builder.update` putting a
  row back where it came from writes nothing. 12 a line.

| | `scrolling` instructions a line | ms | `bottom_region` instructions a line | ms |
|---|---:|---:|---:|---:|
| §VA20's probe | 1,106 | 90–93 | 1,183 | 90–92 |
| V1 | 1,076 | 87–88 | 1,153 | 87–90 |
| V1 + V2 | 1,019 | 82–85 | 1,156 | 87–89 |
| + U3 | 968 | 80–81 | 1,086 | 86–88 |
| + U4 | 956 | 79–80 | 1,073 | 84–89 |
| budget | about 480 | 42 | about 450 | 37 |
| Alacritty | 431 | | 465 | |

Five runs of each input; every checksum is §VA20's. The other eleven inputs
are level or a few ms faster with all four, `top_small_region` 85–87 to
79–81, but for two: `light_cells` 9–10 to 11–14 and `fullscreen` 18–20 to
19–23, with fewer instructions and no more branch misses. **That is code
layout, not the tests**: compiled with `-falign-loops=64`, the base, U3 and
U4 run `light_cells` in 50, 51 and 50 million cycles, and `gitlog`, which
U3 alone had made 6% slower (and a build with no barriers at all, strictly
less work, 4%), in 474, 467 and 463. The probe's hot loop is that sensitive
to where it lands, by up to 30%. With all four `scrolling` is 1.9× over its
budget and `bottom_region` 2.3×.

**Three ownership tests carry meaning, one does not.** A build whose
`geng_transient_owns` tests only that the buffer has room changes three
inputs' checksums: `state` is what makes a builder `fromArray` made copy the
shared array at its first write, and the element's `size` and `pointers` are
how a new builder's first buffer, made before its element's shape is known
(§VA15.7), is replaced. Only the test that the builder belongs to the main
thread is defence alone, 17 a line of `scrolling`; it holds if the ownership
checker's proof and the runtime agree that no builder crosses a thread.

### VA21.2 · What is left, with all four

953 a line of `y\r\n` (callgrind):

- **The paging, about 270**: per row a slice (`geng_array_alloc_unset` 39
  and its `memcpy`), the append's ownership check of the run (35), V2's loop
  (81) and `pageOut`'s (74), and the collections it brings (25).
- **`ground`'s dispatch, 202; the clearing, 185** (`clearRowAt` 120 with an
  ownership check of 37, `fill` 58); **`regionUp`, 117; the print, 82**
  (`printAscii` 39, `asciiEnd` 24, `writeAscii` 19); **`phys`, 39**.
- By kind: probe 445, ownership 147, core 111, allocation 81, prim 70,
  memory 53, collection 40, barrier 6.

On `bottom_region` (1,123 net) the 49-row turn is about 375 (`tr_rotate` 145,
its two `memmove`s about 150, `turnRegion` 78) and the ownership checks of
its two runs 76; the rest is the line's, the same as `scrolling`'s less the
paging.

No item closes either gap. For `scrolling` the paging has to go almost
entirely, since the line less it is 718 before these changes and still above
480; and then the checks around each call, about 260 a line after U3 and
U4, and `ground`'s dispatch.

### VA21.3 · For Gilbert

1. **Take V1 and V2 into visiterm's probe?** Both keep every checksum, V2's
   checked against its pages too. *Leaning: yes, both.*
2. **U3 and U4 in the C backend and runtime?** An in-place update of a
   pointer field, and `tr_set` of a pointer, skip the store and the barrier
   when the slot holds the value already. Sound, 63 a line of `scrolling`,
   and no other backend is touched (JavaScript has no barrier; the BEAM
   copies). *Leaning: yes, timed with the loops aligned as well as not*,
   since layout alone moves the probe by more than either saves.
3. **D982's fold binding an argument that is a call by a `let`**, so V1's
   by-hand binding is not needed anywhere else. *Leaning: yes, with V1 kept
   in the probe until it lands.*
4. **The paging.** Three ways, none measured: (a) a primitive appending a
   run of one builder to another, so that a row goes into the page with one
   `memcpy` and no slice, which takes the slice's allocation and copy (about
   60, an estimate) but not the per-row checks or the loop; (b) the
   scrollback kept as rows in the ring, as Alacritty keeps it, and paged
   only when it ages past a bound much larger than two pages, which removes
   the cost from the line for all but the oldest rows; (c) D901 revisited
   outright. (b) and (c) trade against D901's reason, the collector's
   pauses with a large scrollback of row builders, so they need §VA7.7's
   pause measurement again (`pauses.py`). *Leaning: measure (b)'s pauses
   first, since it is the only one that takes the cost off the line rather
   than shrinking it; (a) if the pauses rule it out.*
5. **The checks around each call** (ownership about 150 a line, core's
   bounds checks about 110 after U3 and U4). Only the thread test (17) is
   defence alone; the rest carry meaning or are bounds the compiler cannot
   yet see past. *Leaning: after the paging, as their own survey: what the
   refinement checker already proves of the probe's indexes (`phys`'s
   answer is in range), and whether that could drop core's bounds checks.*

## VA22 · D993 and D994 (2026-10-27)

Gilbert took §VA21.3's leanings, all five, and on the fourth to measure
(b)'s pauses first. visiterm's probe takes V1 and V2 (its `phase1-core.md`
§16); the C backend and runtime take U3 and U4 (D993); and
`Core.Pass.Inline` binds an argument a partial application holds that is a
call (D994). The paging is §VA23.

- **D993 · A pointer written in place over the same pointer is not written.**
  An in-place record update's pointer field (§VA17) is `if (o->f != v) {
  o->f = v; geng_write_barrier(...); }`, where it was the store and the
  barrier, and `tr_set` of a pointer the same, through `GENG_STORE_P` in
  `geng_prim.h` (the other shapes store as before). Sound, since a slot that
  holds the value already is accounted for: seen by the last collection, or
  remembered when the value was written into it. No other backend has a
  barrier to skip: JavaScript has none and the BEAM copies.
- **D994 · A partial application holding a call is bound and then folded.**
  D982 folds a partial application into the one call it is applied in only
  when every argument it holds is free of effects. When one is not (`fill 0
  (extentAt y s) blank`), each such argument is now bound by a `let` where
  the partial application was, in order, so it is computed where and when it
  was, and the application holds its name, which D982's rule then moves.
  `corpus/accept/partial-application-holds-a-call` pins the shape: its
  `update`'s Core after native's passes is one call of `fill`.

### VA22.1 · Measured

The probe with V1 and V2 (visiterm's §16), five runs, ms, every checksum
§VA20's:

| | before | D993 |
|---|---:|---:|
| `vte-scrolling` | 81–84 | 79–81 |
| `vte-scrolling_bottom_region` | 87–89 | 85–89 |
| `vte-scrolling_bottom_small_region` | 84–85 | 80–82 |
| `vte-scrolling_top_region` | 87–88 | 84–87 |
| `vte-scrolling_top_small_region` | 83–84 | 79–80 |
| `vte-light_cells` | 9–9 | 10–13 |
| `vte-scrolling_fullscreen` | 18–20 | 20–23 |

`vte-scrolling` is 1,019 → 956 instructions a line and `bottom_region`
1,156 → 1,074, U3's and U4's (§VA21.1). `light_cells` and `fullscreen` are
§VA21.1's layout again, which `-falign-loops=64` shows (million cycles, least
of three):

| | before | aligned | D993 | aligned |
|---|---:|---:|---:|---:|
| `vte-light_cells` | 51.7 | 50.9 | 60.2 | 50.4 |
| `vte-scrolling_fullscreen` | 79.9 | 79.1 | 82.0 | 80.1 |
| `vte-scrolling` | 437 | 438 | 421 | 422 |
| `vte-scrolling_bottom_region` | 485 | 483 | 468 | 470 |
| `gitlog` | 435 | 460 | 432 | 459 |

Aligned, D993 is level or better on all five but `fullscreen`, 1% over;
and `gitlog` is 6% slower aligned either way, so aligning the loops is no
cure for layout either.

**D994 does V1's work.** The probe with V1 taken back out builds `clearRowAt`
with `fill` called directly, where the compiler before D994 made a closure
of it and applied it, and runs `vte-scrolling` in the same instructions as
with V1 (2,569.6 million either way, 2,569.8 with V1 and no D994); every
checksum is the same. The probe keeps V1, which is clearer to read anyway.
In the corpus D994 moves the Core of four accept cases after the passes:
`Task.andMap`'s partial applications in `task-combinators` and
`task-map2-settled` hold a call of `later` or `Task.succeed`,
`bytes-decode-slice-bounds`'s `Bytes.Decode.decode` one of
`Bytes.Decode.bytes`, and `array-transient`'s `pushLast` one of arithmetic,
each now bound first and the application one call; `array-transient`'s
program links one binding fewer. No module of `core` moves.

### VA22.2 · The scaling gate

All sixteen gates but `fmt-fuzz` (no syntax changed) ran with both; fifteen
passed. `scaling` flagged `source/type-depth` on `fmt-native`: the native
formatter driver's instructions above its size-2 baseline grow 6.06× and
6.39× from 16 to 256 in steps of four, against linear's bound of 6. Built
without D994 they are 5.87× and 6.31×, one step past it, which the
two-step rule lets pass; D994 makes the formatter cheaper, 2.5% at 16 and
less further up, and so lifts the first step. Measured on to 4,096 the steps
are 6.06, 6.39, 5.44 and 6.86, where the bytes the driver allocates grow
3.4–3.9× a step and the same driver on node 3.2–3.5×, and what it promotes
4.6–10×. So the formatter's instructions on nested types grow faster than
its work, natively only, and before D994 too: the register has it, and
`harness/scaling/expected.tsv` holds the flag until it is traced.

## VA23 · The paging (2026-10-27)

§VA21.3's fourth question leaned to (b), the scrollback kept as rows in
the ring and paged only past a bound much larger than two pages, its pauses
measured first, because it "removes the cost from the line for all but the
oldest rows". **That premise does not hold for `vte-scrolling`.** The input
is 2,666,667 lines and the scrollback 100,000: once the pages fill,
`pushPage` puts each new page where the oldest was, so in steady state every
row that leaves the ring is paged, once, whatever the ring's size. A larger
ring moves when a row is paged, not whether. Alacritty pays nothing because
it keeps 10,000 rows and drops what ages past them; visiterm keeps ten
times that, packed, and packing a row is the cost.

So (b) was measured for what it does do, and then the paging itself.

### VA23.1 · (b), a ring of 40 pages

`ringRows` as `lines + 40 * pageRows + 1`, 10,290 rows (Alacritty's 10,000
of scrollback), everything else today's probe (V1, V2, D993, D994):

| `instructions:u` | ring of 2 pages | of 40 |
|---|---:|---:|
| `vte-scrolling` | 2,570 M | 2,607 M (+1.4%) |
| `ls` | 1,510 M | 1,535 M (+1.6%) |
| `gitlog` | 2,099 M | 2,146 M (+2.2%) |

A little more work, from rows the ring has not touched in a while, and
every checksum the same. G7's pauses, one screen, three runs each
(`GENG_GC_PAUSES`, `pauses.py`), ms:

| input | pack | ring | minor collections | minor p99 | longest minor | full | longest full |
|---|---|---|---:|---:|---:|---:|---:|
| `vte-scrolling` | cells | 2 | 130 | 0.83–1.13 | 0.90–1.39 | 3–4 | 0.84–1.33 |
| | | 40 | 132 | 0.97–1.02 | 1.01–1.29 | 5 | 0.91–0.97 |
| `ls` | cells | 2 | 51 | 0.13–0.18 | 0.13–0.18 | 10 | 0.48–0.50 |
| | | 40 | 51 | 1.01–1.05 | 1.01–1.05 | 9 | 0.63–0.69 |
| `gitlog` | cells | 2 | 104 | 0.14–0.15 | 0.75–0.82 | 12 | 0.73–0.80 |
| | | 40 | 105 | 0.69–0.72 | 0.83–0.87 | 10–11 | 0.81–0.84 |
| `vte-scrolling` | points | 2 | 492 | 0.81–0.84 | 0.86–1.00 | 5 | 0.83–0.95 |
| | | 40 | 491 | 0.91–1.03 | 0.97–1.08 | 10 | 0.93–1.03 |
| `ls` | points | 2 | 242 | 0.72–0.82 | 0.81–0.90 | 33 | 0.72–0.82 |
| | | 40 | 232 | 0.68–0.96 | 0.87–0.99 | 28 | 0.81–0.94 |
| `gitlog` | points | 2 | 319 | 0.18–0.85 | 0.84–0.91 | 25 | 0.78–0.86 |
| | | 40 | 316 | 0.91–0.96 | 0.96–1.03 | 24–25 | 0.90–0.99 |

Every pause is under 1.4 ms, well inside 4; the larger ring lifts the
minors' 99th percentile where it was low (`ls`, `gitlog` with `cells`) to
about 1 ms, which scanning the ring's builder of 10,290 rows at each would
explain (not traced). Four panes were not measured.
So the pauses do not rule (b) out, and it buys nothing on this input.

### VA23.2 · What paging a row costs

A line of `y\r\n` with today's probe (callgrind, 2,000,000 lines) is 964,
about 230 of it paging a row: `pageOut`'s and `flatRows`' loop about 150
(`phys` and two `Builder.get`s for the row and its extent, each answering a
`Maybe` that is allocated, and core's bounds checks), the row's
`Builder.slice` an `Array` (`geng_array_alloc_unset`, 39) and its copy, and
`Builder.append`'s ownership check of the run (`geng_transient_run`, 35)
and core's bounds of it. The collections, about 66 a line, are not the
slices' garbage: (a) below takes the slices away and leaves them at 68.
Two changes, measured:

- **V3, a page read by physical slot** (`variants/v3-physical-page.patch`,
  against visiterm `deda87b`): a page's rows are one or two runs of the
  ring's physical slots, so `pageOut` walks the slots (`physCells`) with no
  `phys` a row and no record of two builders threaded through, and takes
  the page's lengths as one `Builder.slice` of the extents for each run. The
  probe's checksum and the one that folds every page in (§VA21.1) are the
  same on every input; the first version joined the two runs with
  `Array.append`, which puts its first argument last, and the page checksum
  caught it on `ls` and `gitlog`, whose pages wrap the ring's end.
- **(a), prototyped**: `bench/core-survey/append_run.py` rewrites V3's C so
  that `physCells` appends a row's run straight onto the page's builder
  (`geng_transient_run` on it, a `memcpy`, `geng_array_written`), with no
  `Array` made. Every checksum the same, the pages' too.

| per line of `vte-scrolling` | instructions | ms |
|---|---:|---:|
| today's probe | 956 | 79–81 |
| V3 | 914 | 77–80 |
| V3 + (a) | 832 | 68–71 |
| budget | about 480 | 42 |
| Alacritty | 431 | |

`ls` goes from 56–57 to 53–54 ms with both; the other eleven inputs are
level, but for `light_cells`, 10–12 to 11–13, the layout of §VA21.1 again.
`vte-scrolling` is 1.6× over its budget with both.

What is left of the paging with both (callgrind, 844 a line of `y\r\n`)
is `physCells`, 98 (its allocation, 19, the two `get`s' `Maybe`s; core's
bounds checks 35), and the run's ownership check, 35: about 135 a line,
against Alacritty's 14 for its scrollback. The `Maybe`s are question 5's territory: a `get` whose index is
known in range need not answer one.

### VA23.3 · For Gilbert

1. **V3 into the probe?** Sound and checked against the pages; 42 a line.
   *Leaning: yes.*
2. **(a) as a core primitive: `Builder.appendSlice from to source
   builder`**, the items `from` to `to - 1` of one builder appended to
   another, clamped as `slice` is, one primitive (`tr_append_slice`, code
   197, after `tr_rotate`) on every backend: natively a `memcpy` into the run, on JavaScript a
   `push` of the range, on the BEAM the range of the tree appended. The
   ownership checker reads it as `slice` followed by `append`, so it is
   refused on a builder of builders as `slice` is (D932). 83 a line and
   about 10 ms of `vte-scrolling`. *Leaning: yes, the probe's `physCells`
   using it.*
3. **(b) is not worth building**: it keeps the cost on the line and adds a
   little, though its pauses are fine. *Leaning: keep the ring at two pages.*
4. **Then question 5, the checks around each call**, as §VA21.3 had it,
   with the `Maybe` a `get` answers added to it: at 832, the probe is still
   350 over its budget, and the paging is no longer the largest part.

## VA24 · Gilbert's answers to §VA23.3: V3 and `Builder.appendSlice` (2026-10-27)

Gilbert took §VA23.3's four leanings. V3 is in the probe, `physCells`
appends each row with a new primitive in core, the ring stays at two pages,
and the checks around each call are §VA25.

- **D995 · A page of the `cells` packing is read by physical slot.**
  visiterm's `pageOut` takes the page's rows as one or two runs of the
  ring's slots, and their lengths as a slice of the extents for each run,
  where it turned each logical row into its slot (V3, §VA23.2). `flatRows`,
  which it replaces, is gone. visiterm's §17.
- **D996 · `Builder.appendSlice from to source builder`**, the elements of
  `source` from `from` up to `to` pushed onto `builder`, the indexes read
  as `slice` reads them and `source` left as it was. It is one primitive,
  `tr_append_slice`, code 197 after `tr_rotate` (fork, core's
  `Array.Transient.appendSlice`):
  - natively one `memcpy` into the run `geng_transient_run` makes, the
    source's buffer read after the destination's is writable, so that the
    two being one builder reads the buffer written, and the items passed to
    `geng_array_written` as `tr_set_array`'s are;
  - on JavaScript a loop of the range into the array `_ArrayPrim_trRun`
    hands it;
  - on the BEAM the range read with `tr_get` and written as `tr_set_array`
    writes an array's.

  The ownership checker reads it as a write of its first argument and a
  look at its second, and counts it as keeping a value of its element twice,
  as `tr_slice` does (D935). So it is refused on a builder of builders as
  `slice` is (D932): `corpus/own/append-slice-rows`. `Builder.appendSlice`'s
  four goals are proved (`corpus/refine/core`), core's suite gains ten tests
  and the primitive is a thirteenth write in its fuzz of a chain of writes
  (991 on every target), and the prim diffs hold it on C and the BEAM, onto
  a transient pushed from empty and onto one made from an array.

Adding a primitive the checker reads takes the two builds §OW28.1 describes
for a Core field. The CLI as it was refuses the new core (`NoSuchPrim (197
: UInt32)`), so it first builds the new CLI with core as it was, whose wire
reader knows the code, and that CLI then builds itself with core's change.

### VA24.1 · Measured

Today's probe (the ring of two pages, V1, V2, D993, D994) against the probe
with D995 and D996, and against §VA23.2's hand-edited prototype of (a). Every
input's checksum is the same, and so is every page's: the build that folds the
pages into the checksum (§VA23.2) agrees with the base's on all thirteen
inputs.

| `instructions:u` | today's | D995 + D996 | change |
|---|---:|---:|---:|
| `vte-scrolling` | 2,550 M | 2,227 M | −12.6% |
| `ls` | 1,507 M | 1,468 M | −2.6% |
| `gitlog` | 2,104 M | 2,016 M | −4.2% |

`vte-scrolling` is 835 instructions a line, where the prototype was 832: the
three more are `appendSlice`'s clamp of its indexes, which the prototype did
not need. Five runs each, ms:

| input | today's | D995 + D996 | prototype |
|---|---:|---:|---:|
| `vte-scrolling` | 78–79 | 68–70 | 68–71 |
| `gitlog` | 84–85 | 80–82 | 81–83 |
| `ls` | 55–60 | 53–56 | 54–55 |

The other ten inputs are level. Two are over their budget: `vte-scrolling`
1.6× (42 ms) and `bottom_region` 2.3× (84–87 against 37); the other eleven
meet theirs.

## VA25 · The checks around each call (2026-10-27)

§VA21.3's fifth question, which §VA23.3 put after the paging, with the
`Maybe` a `get` answers added to it: what the checks around each `Builder`
call cost the probe once D995 and D996 are in, which of them carry meaning,
and three ways to make them cheaper, each measured. The probe is visiterm's
as §VA24 left it, and every build below gives every input's checksum.

**Where they fall.** A line of `y\r\n` is 847 instructions (callgrind,
`costs.py`, which gains `--checks`: each check charged to the probe line it
is inlined into and the function called there):

| kind | instructions a line |
|---|---:|
| the probe's own logic | 349 |
| ownership checks | 145 |
| core's bounds checks | 134 |
| a primitive's own load or store | 72 |
| collection | 68 |
| allocation | 45 |
| `memcpy`, `memmove`, `memset` | 24 |
| barrier | 8 |

- **The ownership checks are the test a write makes of its builder**,
  `geng_transient_owns`, about 17 at each `set`, `fill` and `update`
  of a line and 35 at `appendSlice`'s run: `clearRowAt`'s two writes 37,
  `fill`'s 21, `ground`'s 20, `printAscii`'s `set` 19, `writeAscii`'s 13.
  The test reads the builder's state, its owner, its buffer's element size,
  shape and length, the nursery's epoch, and whether the buffer is young.
  Everything but the length is the same at every write between two minor
  collections, and the owner the same always: every builder's owner is
  `geng_main_thread`, so that test never fails (§VA21.1's "defence alone").
- **Core's bounds checks are five calls**: `physCells`' two `get`s (18) and
  `appendSlice`'s clamp of its run (34), `clearRowAt`'s and `printAscii`'s
  `get` of the extent (8 and 9), and the rest out of line (35). Every one of
  these indexes is in range: `phys` answers a slot in the ring, and an extent
  is at most its row's length. Nothing in the program tells the checker so.
- **`physCells`' allocation is its two `get`s' `Maybe`s**, 21 a line:
  `Builder.get` is a call, not inlined (only `Array.get` and
  `Builder.update` are `@inline`, D545), so its `Just` is built and then
  matched.

**D997 · The checks surveyed.** Four changes, each measured on the probe as
§VA24 left it. Patches for the ones that are source are in
`bench/core-survey/variants/`, and `fused.py` rewrites a build's runtime:

- **E1, `@inline` on `Builder.get`** (`e1-inline-get.patch`, core). A caller
  that matches the answer, `when Builder.get p s.rows is`, then takes the
  branch with no `Just` built. One that hands it to `Maybe.withDefault`
  does not: inlining `withDefault` binds its argument by a `let`, and no
  rule folds a `case` of a name bound just before it.
- **E4, that rule** (`e4-case-of-bound.patch`, the fork's
  `Core.Pass.Inline`): `let x = e in case x of …`, with `x` used nowhere in
  the branches, is `case e of …`. `e` is evaluated where it was, first in the
  body, so the order things are computed in is kept, and case-of-case then
  reaches the constructors `e` is built of. With E1, `physCells` builds no
  `Maybe`.
- **E3, one compare for the ownership test** (`fused.py`, the C runtime).
  The transient gains `key`, the nursery's epoch and the element's shape it
  was last found to own its buffer for, and `room`, the buffer's length
  then. A write whose epoch and shape match the key and that ends within the
  room goes in place. Any other runs the test as it is, which sets the key
  when it passes. A copy of the buffer and `toArray` clear the key. Within
  one epoch nothing else the test reads can change: `state` and `link`
  change only where the key is cleared, the owner never, and a young buffer
  stays young until the next minor collection, which moves the epoch. The
  owner test stays, in the slow path, so it is made once each epoch and
  holds as before. Every checksum is the same, also under
  `-DGENG_GC_STRESS=64` on six inputs' first 1.5 MB, against the base built
  the same way.
- **E2, the five bounds checks gone** (`e2-core-get-at.patch`,
  `e2-probe-get-at.patch`): a `Builder.getAt` made as `Array.getAt` is,
  `(i : Int where 0 <= i && i < T.length builder) -> (builder : Builder a)
  -> a` with no test, and an `appendSliceAt` with no clamp, at the five
  sites. **The checker proves none of them**, and the build is refused at
  each: nothing tells it that `phys` answers a slot below `s.size`, that
  `s.size` is `Builder.length s.rows` and `Builder.length s.extent`, or that
  an extent is at most its row's length. Those are facts about the
  `Screen` record's fields, which D816 left for later, "until the native
  application has shown whether they are wanted". So E2 was built with
  `GENG_UNCHECKED_REFINEMENTS`, as a bound on what refined fields would
  buy, and is not sound as it stands.

### VA25.1 · Measured

`instructions:u`, millions; every checksum the same:

| build | `vte-scrolling` | a line | `bottom_region` | `ls` | `gitlog` |
|---|---:|---:|---:|---:|---:|
| §VA24's probe | 2,227 | 835 | 2,856 | 1,469 | 2,028 |
| E1 | 2,176 | 816 | 2,859 | 1,456 | 2,007 |
| E1 + E4 | 2,128 | 798 | 2,789 | 1,428 | 1,964 |
| E1 + E3 | 2,004 | 751 | 2,645 | 1,399 | 1,996 |
| **E1 + E4 + E3** | **1,969** | **739** | **2,583** | **1,373** | **1,930** |
| E1 + E2 | 1,981 | 743 | 2,733 | 1,432 | 1,962 |
| E1 + E2 + E3 | 1,812 | 680 | 2,521 | 1,357 | 1,922 |

`gitlog`'s count moves by up to 0.8% between runs of one binary (2,011 to
2,028 for §VA24's), so its smaller differences are not findings.

Five runs, ms:

| build | `vte-scrolling` | `bottom_region` | `ls` | `gitlog` |
|---|---:|---:|---:|---:|
| §VA24's probe | 68–69 | 85–86 | 54–56 | 81–82 |
| E1 | 66–68 | 84–86 | 55–58 | 80–85 |
| E1 + E4 | 65–69 | 82–83 | 52–56 | 76–79 |
| E1 + E3 | 61–62 | 80–81 | 53–57 | 79–82 |
| **E1 + E4 + E3** | **61–64** | **76–79** | **51–54** | **78–83** |
| E1 + E2 | 63–66 | 82–83 | 52–56 | 78–80 |
| E1 + E2 + E3 | 58–62 | 77–78 | 51–54 | 78–80 |
| budget | 42 | 37 | 124 | 132 |

The other nine inputs are level or a ms or two faster. With the three sound
changes, `vte-scrolling` is 1.5× over its budget and `bottom_region` 2.1×.

**What is left, with all four** (callgrind, a line of `y\r\n`, 683): the
probe's own logic is half of it, 349. `ground`'s dispatch of the line's
three bytes is 129, `regionUp` 101, `clearRowAt` 32, `phys` 30, `asciiEnd`
25. Ownership checks are 92, a primitive's own load or store 83, collection
75, and core's bounds checks 30. The fused test is still made at every write,
in fewer instructions. Alacritty's whole line is 431, so even with every
check gone the probe's own logic and its stores are over the budget.

### VA25.2 · For Gilbert

1. **E1, `@inline` on `Builder.get`?** D545 put the mark on `Array.get` and
   on nothing else "until a count like §BA12.2's shows another"; this is
   that count, 19 a line. *Leaning: yes.*
2. **E4, the fold of a `case` of a name bound just before it, in
   `Core.Pass.Inline`?** It is every backend's, and moves the Core of any
   program that matches an inlined call's answer through a `let`, which
   core-golden will show. 18 a line, and 2% on `ls` and `gitlog`. *Leaning:
   yes, measured on JavaScript too (`bench/`, the suites), since D792's
   narrow set exists because a fold can cost there.*
3. **E3, the ownership test as one compare of a key and the room, in the
   C runtime?** 65 a line of `vte-scrolling` and 7.5% of `bottom_region`'s
   instructions, the same checksums with and without GC stress, and the
   owner test kept in the slow path. *Leaning: yes, with the core suite
   natively, `geng-c-gc` and `embed` (a library run from a host's
   threads and from `fork`) as its gates.*
4. **E2, refined record fields?** 73 a line is the most they could buy the
   probe here, and they are a language feature, not a fix: refinements on a
   record's fields, held at every update of the record. D816 deferred them
   until a native program showed whether they are wanted. *Leaning: not
   now. Record the probe's `Screen` as their first case in the register,
   with this bound, and come back once the probe's own logic is smaller.*
5. **Then the probe's own logic**, 349 of the 683 left: `ground`'s
   dispatch and `regionUp` above all. *Leaning: the next survey, after the
   first three are built.*

## VA26 · Gilbert's answers to §VA25.2: D998, D999 and D1000 (2026-10-27)

Gilbert took §VA25.2's five leanings. The three sound changes are built,
refined record fields are in the register with the probe's `Screen` as their
first case, and the probe's own logic is the next survey (§VA27).

- **D998 · `Builder.get` is `@inline`** (core). A caller that matches its
  answer takes the branch with no `Just` built. D545's rule, that the mark
  goes on a function only once a count shows it, is met by §VA25's.
- **D999 · A `let` whose body is a `case` of the name it binds is that
  `case` of the bound value** (fork, `Core.Pass.Inline`), when the name is
  used nowhere in the branches. The value is evaluated where it was, first
  in the body, and case-of-case then reaches the constructors it is built
  of: what inlining `Maybe.withDefault d (Builder.get i b)` leaves. Only
  when the value's type is the name's: a binder may say more than its value
  (inlining refines it from the argument), and a backend reads a
  scrutinee's shape from its type. Without that the native build of
  `test`'s suite matched a pointer against `Bool`'s constructors.

  Two more rules came with it, for what a decided `case` leaves, which the
  BEAM's suite of `test` showed as `erlc`'s "a term is constructed, but
  never used". A `case` whose one branch's pattern always matches and binds
  nothing the branch reads, a wildcard or a record of them, is a `let` of
  its scrutinee that nothing names. And a `let` nothing names whose value is
  a record or a constructor keeps only its fields that may have an effect,
  in order, each bound to a name made from the binding's: the structure has
  no effect, and what is computed for it still is, when it was. Before, a
  binding nothing named was dropped only when its whole value was free of
  effects (§TT30.5), and a failure record holding an `inspect` is not.
  The rule's first form asked, for every binding, which names the rest of
  the `let` reads, which is O(N²) in a chain of N; `scaling` flagged the
  compiler's allocation on `source/let` (10× and 13.6× a step) and
  `source/records`' updates, and the names are now asked for only once a
  binding is a record or constructor that could go, as for a value free of
  effects before.
- **D1000 · A builder's ownership test is one compare of a key and its
  room** (the C runtime). The transient's `key` is the nursery's epoch and
  the element's shape the full test last passed for, and its `room` the
  buffer's length then. A write of that shape in that epoch that ends
  within the room goes in place with no other test, and any other runs the
  full test, the owner's among it, which sets the key when it passes. A
  copy of the buffer and `toArray` clear it. §VA25's argument for why
  nothing else the test reads can change within an epoch is in the comment
  above `geng_transient_owns`.

### VA26.1 · Measured

The probe built by the toolchain with the three is §VA25's prototype of
them to the instruction: `vte-scrolling` 1,969 M (739 a line),
`bottom_region` 2,583 M, `ls` 1,373 M, `gitlog` 1,930 M, every checksum the
same and every page the same.

**`accept/c-post`.** D1000's gates failed it alone, which no gate had
before. It was not the change: the case's C helper mallocs on 100 threads at
once, glibc makes up to 256 arenas on 32 cores, and under the harness's 4 GB
address-space cap the case fails about half its runs whichever runtime and
compiler build it (16 of 30 as committed, 23 of 30 with the three). The
native targets now run a program with `MALLOC_ARENA_MAX=8` beside the cap,
and it passes 30 of 30 either way (open-items).

On JavaScript D999 is level. `bench/js-languages`, ms a round, best of
seven, with D998 in both:

| | without D999 | with D999, two runs |
|---|---:|---:|
| `Fib` | 10.9 | 11.4, 11.1 |
| `MapSum` | 34.1 | 34.2, 34.1 |
| `SplitCount` | 6.8 | 6.2, 5.6 |
| `WordCount` | 74.3 | 75.1, 75.0 |

**The Core it moves.** core-golden's Core after the passes moves in 81
accept cases, with only the generated names renumbered in 19 more. 45 are
smaller and 34 larger, 0.24% more lines in all. The largest growth is
`json-unescape-row`'s `results`, 585 → 1,628 lines: with the fold,
`Case.string`'s body fits under the inliner's size limit, so it is opened at
each of its twenty call sites. That is the size rule doing what it does,
and the case's output is the same.

## VA27 · The probe's own logic (D1007, 2026-10-28)

§VA25.2's fifth question: the probe's own logic, `ground`'s dispatch and
`regionUp` above all, once D998–D1000 were built. It is the first survey
made with `m4-profile.md`'s tools from the start. `geng profile` read where
a line of `vte-scrolling` goes, and `bench/compare` built each change,
held its output and its pages to the probe's on all thirteen inputs, and
measured it. The spec and its patches are `bench/compare/va27/`.

The profile of the probe as it is (visiterm 51a1ec3), 738 a line, by the
innermost function of the program's:

| function | a line | what it does on a line of `y\r\n` |
|---|---:|---|
| `ground`, with `printAscii`, `asciiEnd`, `writeAscii` inlined into it | 245 | reads three bytes, writes `y` into its row and its extent into the extents |
| `clearRowAt`, and `tr_fill` it calls | 140 | blanks the row the scroll brings in, to its extent, one cell |
| `regionUp` | 112 | the line feed: whether to page, the ring turned |
| `physCells` | 83 | the row paged out, copied into its page (every row is paged once, §VA23) |
| `extentAt`, `phys` | 59 | the slot of a row, and its extent |
| the collector, allocation | 83 | |

What it showed, each from a line of the report:

- **Each write is two.** A row's extent is a builder beside the rows, so
  printing a cell reads and writes both, each with its index check and
  its ownership test, and every move of rows in a region scroll moves
  both (`copyRows` and `moveRows` are one of each).
- **A line feed that does not page allocates.** `regionUp` builds
  `{ screen, back }` to have one shape for both branches: 10 a line of
  `alloc`, and its collection.
- **The scrollback's pages are copied whole at every page.** `pushPage`
  sets a page into an `Array` of 390, which copies it: the report's
  costliest call into the runtime, 23 a line on its line, with what the
  collector then does with the copies.
- **A page reads each row twice**, once for its cells and once for its
  extent.
- **Clearing one cell costs 49 in `tr_fill`**, a call, its checks and its
  loop, and the row's update around it as much again.

### VA27.1 · Seven changes, measured

| | the change |
|---|---|
| P1 | a row's extent in its own last cell, past its 160, and no extents builder |
| P2 | a line feed that does not page builds no record |
| P4 | the pages in a `Builder`, set in place |
| P5 | a page's rows each read once, for cells and extent |
| P6 | `phys` a `wrap` of the sum, each under the inliner's limit |
| P7 | a row made blank by its extent alone: the cells past a row's extent are not read, and a write that starts past it clears the cells between first |
| R1 | the runtime: `tr_fill` always inlined, as `tr_set` is |

`bench/compare`, instructions (millions, and a line) and five runs' ms;
every variant's output and pages are the probe's on every input. The last
row is a third run, whose probe ran 62–64, 79–80 and 81–86 ms:

| variant | `vte-scrolling` | a line | ms | `bottom_region` | ms | `ls` | `gitlog` | ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| the probe | 1,969 | 738 | 63–67 | 2,582 | 80–81 | 1,372 | 1,931 | 83–87 |
| P1 | 1,829 | 686 | 61–63 | 1,893 | 56–59 | 1,325 | 1,878 | 84–87 |
| P2 | 1,838 | 689 | 57–60 | 2,481 | 74–75 | 1,352 | 1,878 | 79–82 |
| P4 | 1,903 | 714 | 59–62 | 2,585 | 80–81 | 1,360 | 1,923 | 83–86 |
| R1 | 1,971 | 739 | 63–66 | 2,585 | 79–82 | 1,372 | 1,926 | 81–88 |
| P1 + P2 + P4 | 1,708 | 640 | 56–59 | 1,780 | 51–52 | 1,315 | 1,841 | 83–85 |
| + P6 | 1,708 | 640 | 56–58 | 1,780 | 51–54 | 1,315 | 1,836 | 81–85 |
| + P5 | 1,652 | 620 | 55–58 | 1,777 | 52–53 | 1,311 | 1,830 | 83–85 |
| **+ P5 + P7** | **1,482** | **556** | **51–53** | **1,607** | **47–49** | **1,282** | **1,783** | **72–74** |
| budget (§VA10) | | 480 | 42 | | 37 | | | 132 |

The three region scrolls the table leaves out move as `bottom_region` does:
`top_region` 2,564 → 1,583 M, 79–80 → 47–48 ms, and the two small regions
the same. The other inputs are a few percent fewer instructions and level
in time. `gitlog`'s count moves by up to 0.8% between runs of one binary
(§VA25.1).

- **P1 is most of the region scrolls**, 27%: a region scroll moves its
  rows, and with P1 it no longer moves their extents beside them.
- **R1 and P6 change nothing.** Inlined, the fill does the same work; and
  `phys` was already inlined by the C compiler where it mattered.
- **P7 changes what a row is.** Before it, every cell past a row's
  extent is blank; with it, those cells hold whatever a row in that slot
  last held, and nothing reads them: a page takes a row to its extent, the
  checksum reads a row's cells to its extent and blanks after it, and the
  three writes that can start past a row's extent (`printAscii`'s run,
  `printUnicode`'s, and `written`'s, for a character whose UTF-8 a read cut
  short) fill the gap first
  (`reach`). A new kind of write past the extent that forgets `reach`
  would show an old row's cells, and the checksum would see it.

### VA27.2 · What is left

The profile of P1, P2, P4, P5 and P7, 557 a line:

| | a line |
|---|---:|
| the print, `ground`'s dispatch and the run written | 232 |
| the line feed: `regionUp`, `screenUp`, `phys` | 128 |
| a row paged out, `physRows` | 84 |
| the incoming row blanked, `clearRowAt` | 63 |
| collection | 25 |
| the C library: `memcpy`, a page's cells, and start-up | 20 |

By kind, ownership tests are 75 of the 557 and a primitive's own loads and
stores 49. The print's 232 has each byte read twice, once by `asciiEnd` to
find the run and once by `writeAscii` to write it, each read an index
check and a `Maybe`; and the row's update, its own index check and
ownership test, then the cell's. Alacritty's whole line is 431. The budget
in time is 42 ms for `vte-scrolling` and 37 for `bottom_region`: they are
1.2× and 1.3× over it, from 1.5× and 2.1× at §VA26.

### VA27.3 · What the tools did

The profile pointed at P1, P2 and P4 directly (§PF10), and `bench/compare`
measured seven variants, their sums and their page checks in two runs of
some minutes each, where §VA21–§VA25 built and timed each by hand. Using
them found two things in the tools, both changed (D1008, and a variant's
own check patch, `m4-profile.md` §PF10). A missing input is profiled as a
program that says it cannot read the file; the report has the program's
output first, which is where to look.

### VA27.4 · For Gilbert

1. **P1, P2, P4, P5 and P7 into the probe?** 738 → 556 a line, the region
   scrolls about 38% fewer instructions, and every input's output and pages the
   same. P7 changes the row's invariant (above), and the comment at the
   head of `Hot.geng` would say so. *Leaning: yes, as visiterm's §18.*
2. **R1 and P6 not taken?** Neither changed a count. *Leaning: not taken;
   R1's measurement in the register, against a fill of runs short enough
   that its call is the cost.*
3. **Then what?** At 556 the line is 76 over its budget of 480. The
   print's double read of each byte is the largest piece the probe can
   change (a scan that writes as it goes, P8), and the rest are the
   builders' per-call checks, which are the compiler's and the runtime's,
   not the probe's. *Leaning: P8 as the next probe change, measured the
   same way, and then a look at what the line costs against Alacritty's
   by function, before any more work on the checks.*

## VA28 · Gilbert's answers to §VA27.4 (2026-10-28)

Gilbert took §VA27.4's three leanings.

- **P1, P2, P4, P5 and P7 are in the probe** (visiterm d462226, its §18),
  with the head of `Hot.geng` saying what a row's cells past its extent
  are. `bench/compare/visiterm.toml` measures it as P7's sum did:
  `vte-scrolling` 1,482 M (556 a line), 51–53 ms; `bottom_region` 1,607 M,
  48–49 ms; and a spec holding it to visiterm 51a1ec3's probe gives the
  same output and pages on all thirteen inputs. Its page check now reads the
  pages from their builder, and §VA25's E2 variant, which patched the
  extents builder, is out of the spec; `bench/compare/va27/` keeps the
  survey's patches and the old page check, against 51a1ec3.
- **R1 and P6 are not taken.** R1 is in the register.
- **P8, a print that reads each byte once,** is next (§VA29).

## VA29 · P8, the print reading each byte once (2026-10-28)

§VA27.2 found the print reading each byte of a run twice: `asciiEnd` to
find where the run ends, then `writeAscii` to write it, each read an index
check and a `Maybe`, and `ground` reads the first byte before either. One
pass has to give back two things, the row and where the run ended, and
`Builder.update` takes a function from the row to the row. Three shapes,
against visiterm d462226 (`bench/compare/va29/`):

| | the change |
|---|---|
| P8d | `ground` hands `printAscii` the byte it read; the scan starts after it, and `asciiRow` writes it with a `Builder.set` of its own |
| P8e | as P8d, with the byte handed into `writeAscii`'s loop, which reads each next byte once, so the loop keeps one write |
| P8b | on P8d, one loop that writes as it scans and leaves the run's end in a cell past the row's extent, read back after the update |

The fourth shape, the row taken out with `Builder.swap` and a record
returned, as `printUnicode` does, needs a new empty builder as the hole at
every run, which allocates (§VA16 measured it costing more than the
closure it replaced). It was not built.

Instructions, millions, and the change against the probe; every output and
page the probe's:

| variant | `vte-scrolling` | a line | `bottom_region` | `ls` | `gitlog` | `light_cells` | `fullscreen` |
|---|---:|---:|---:|---:|---:|---:|---:|
| the probe | 1,482 | 556 | 1,607 | 1,282 | 1,779 | 334 | 368 |
| P8d | 1,426 | 535 | 1,551 | 1,314 (+2.5%) | 1,803 (+1.4%) | 349 (+4.5%) | 383 (+4.0%) |
| P8e | 1,426 | 535 | 1,551 | 1,331 (+3.9%) | 1,818 (+2.2%) | 357 (+6.9%) | 390 (+6.1%) |
| P8d + P8b | 1,524 | 572 | 1,649 | 1,208 (−5.8%) | 1,717 (−3.5%) | 303 (−9.4%) | 337 (−8.3%) |

In time, five runs, only P8b's scrolls move by more than a run's spread,
slower: `vte-scrolling` 51–53 ms for the probe, 50–52 with P8d and 54–57
with P8b; `ls` 52–55, 50–55 and 49–53.

- **A run of one byte, a line of `y\r\n`, pays for P8b.** Its round trip
  through the row, a write of the end and two reads of it back, is about
  37 instructions a run; a run of one saves one read for it. A long run
  saves a read a byte.
- **P8d's loss on long runs is not the logic**, which does strictly less.
  `geng profile` of `light_cells` (8.1 M bytes, nearly all in runs) shows
  the same ownership checks (65.9 M) and `core` bounds checks (65 M) in
  the probe and P8e, the C compiler's code for the loop different around
  them.
- **What a byte of a run costs**, from that profile, 42 instructions in
  all: the scan's read, 9; the ownership test at each `Builder.set`, 8;
  `core`'s index checks, the read's and the write's, 8; and the write and
  the loop. The scan is the only one of
  these the probe can remove, and only by giving back a second value from
  the loop.

### VA29.1 · For Gilbert

1. **P8d into the probe?** 21 a line on the scrolls, which are the inputs
   over their budget, at 1.4–4.5% more instructions on inputs under theirs,
   and level in time everywhere. *Leaning: yes; P8e and P8b not.*
2. **The checks at each write of a run, as a compiler question?**
   `writeAscii`'s loop writes one builder it owns and allocates nothing,
   so nothing in it can change what the ownership test reads (the
   nursery's epoch and the buffer, D1000's argument): the test could be
   made once before the loop. And a loop that gives back two values, a
   row and an index, would let the probe scan once with no round trip
   through the row. Neither is built anywhere today. *Leaning: survey them
   as one (`m4-own.md`'s and the C backend's), with this loop and
   `physRows`' as the cases, rather than more probe changes: at 535 the
   scrolls are 55 over 480, and what is left in the probe's own logic is
   its line feed (128) and the paging (84), each a few small calls.*

## VA30 · Where a line of the two scrolls goes, by what it does (2026-10-28)

Gilbert took §VA29.1's first leaning, P8d (visiterm 1fbe568, its §19), and
asked, before the compiler survey, for the two scrolls' profiles in terms of
the work done. Each line of both inputs is `y\r\n`: print `y`, return the
cursor, feed a line. `vte-scrolling` feeds it on the full screen, so the
top row goes to the scrollback; `bottom_region` sets a scroll region of
rows 1–49 first (`ESC [ 1 ; 49 r`), so the line feed turns those 49 rows and
nothing goes to the scrollback. The figures are callgrind's, per line, each
instruction of `geng profile`'s run read in the machine code with its source
line (`objdump -d -l`) and put with the work it does. A "check" is an
index check (a negative index wrapped, then the bound) or a builder's
ownership test (D1000's key and room), with the clamping of a slice's
bounds to the builder; "entry and exit" is a call's
saving and restoring of registers.

**`vte-scrolling`, 536 a line** (the hardware counter says 535):

| work | a line | of it, checks | of it, entry and exit |
|---|---:|---:|---:|
| **Reading the three bytes and choosing what each is** (`ground`) | 60 | 12 | |
| **Printing `y`** (`printAscii`, `asciiRow`, inlined into `ground`) | 151 | 49 | |
| · where the run ends (`asciiEnd`: its limit, a scan of `\r`) | 29 | 2 | |
| · the cursor row's slot (`phys`) | 11 | | |
| · the row taken from the screen (`Builder.update`'s get) | 19 | 10 | |
| · the row's extent read, and the gap past it (`extentOf`, `reach`) | 13 | 2 | |
| · `y` written (`Builder.set`) | 24 | 15 | |
| · the extent written (`Builder.set` of the last cell) | 17 | 11 | |
| · the row put back (`Builder.update`'s set; the barrier skipped, the same pointer) | 17 | 9 | |
| · the cursor and the records (`x`, `wrapNext`; `screen`, `rows` in place) | 21 | | |
| **The carriage return** (`x = 0`) | 2 | | |
| **The line feed** | 316 | 70 | 55 |
| · into it from `ground` (`lineFeed`: at the bottom?) | 11 | | |
| · deciding what it does (`regionUp`: the region, keep the row, page now?) | 63 | | 17 |
| · the ring turned (`screenUp`: `base`, `hist`) | 44 | | 20 |
| · the new bottom row blanked (`clearRowAt`: its slot, its extent set to 0) | 74 | 26 | 18 |
| · paged rows: copying each row that leaves into its page (`physRows`, a 256th of a page a line) | 84 | 44 | |
| · `memcpy` of a row's cells into its page | 16 | | |
| · the collector (the pages: `GC_mark_from` 10, allocation and the minor collection) | 21 | | |
| · the rest of the C library (`memset` of a page's new buffers) | 3 | | |
| **The rest**: the runtime's small calls (the ownership test's slow path, the collector's locks) and start-up | 7 | | |

**`bottom_region`, 615 a line** (the hardware counter says 582; the 33
between them is not yet explained, so the shares are callgrind's):

| work | a line | of it, checks | of it, entry and exit |
|---|---:|---:|---:|
| Reading the three bytes, printing `y`, the carriage return (`ground`) | 222 | 61 | |
| deciding what the line feed does (`regionUp`) | 52 | | 17 |
| the region turned (`screenUp`, with `turnRegion`'s two slots) | 58 | | 20 |
| · `Builder.rotate` of the region's 49 rows by one: its bounds, a `modBy`, the ownership test, the barrier's record of the run written | 114 | 26 | 17 |
| · `memcpy`: the leaving row's pointer out, the other 48 moved up, the pointer put back at the bottom | 91 | | |
| the region's new bottom row blanked (`clearRowAt`) | 74 | 26 | 18 |
| the rest | 4 | | |

What the two tables say:

- **Printing one cell is 151 instructions, a third of them checks.** The
  row is a builder inside a builder, so the cell's write is a get of the
  row (an index check), a write of the cell (an index check and an
  ownership test), a write of the extent (both again), and a set of the
  row back (an ownership test). Alacritty's write of a cell is a store.
- **A line feed is three calls.** `regionUp`, `screenUp` and
  `clearRowAt` are each over the inliner's limit (`screenUp`'s body is 440
  nodes, `clearRowAt`'s 67; `regionUp` is recursive), and their entries and
  exits are 55 a line by themselves.
- **Every row that scrolls off is copied out**, 84 a line plus its
  `memcpy` and the collector's 21: the cost of keeping the scrollback as
  packed pages (D901), where Alacritty keeps the rows themselves.
- **A region scroll moves 49 pointers**, 205 a line in `rotate` and its
  `memcpy`, where the full-screen scroll moves `base`.

### VA30.1 · A byte of a long run

`vte-light_cells` writes 8.1 M bytes, nearly all in runs of `A` of a row's
width; a byte of a run is 40 instructions in `ground`, read the same way
(the probe at d462226, before P8d, which changes only a run's first byte):

| work | a byte | of it, checks |
|---|---:|---:|
| the scan for the run's end (`asciiEnd`): the bound, the load, printable?, the loop | 10 | 2 |
| the byte read again to write it (`byteAt`: its `Maybe`'s −1, the bound, the load) | 5 | 3 |
| the write's index (`Builder.set`: the builder's length read again, a negative index wrapped, the bound) | 8 | 7 |
| the builder's ownership test (the nursery's epoch, the key, the room) | 7 | 7 |
| the store: the style joined to the byte, the buffer's address read, the store | 5 | |
| the write loop | 5 | |
| **in all** | **40** | **19** |

The ownership test and the write's index checks are 15 of the 40: the two
things every `Builder.set` does before it stores. They are made at every
byte of the run though the loop writes one builder it owns, allocates
nothing and stays inside the row, so nothing they read changes between one
byte and the next. The builder's length is read again at each byte because
the C compiler cannot know that the store does not change it. The scan and
the second read are a further 15, the price of finding the run's end before
writing it (§VA29). What is left, the store and the loop, is 10.

## VA31 · The checks at each write, measured in time (D1011, 2026-10-28)

Gilbert asked whether the affine types should have let the C skip the
ownership tests and index checks (§VA30's "a third of the print is
checks"). They answer different questions: the ownership checker proves no
one else holds a builder, which is what lets a write be a store in place
(D963, D976), and the runtime's test is of the buffer's state, which the type
does not say (shared with an `Array` until the first write, its element's
shape learned at that write, its room, whether the collector has seen it);
the index checks are `Builder.set`'s and `get`'s meaning (an index out of
range leaves the builder as it is, a negative one counts from the end),
which only a proof that the index is in range can drop (`m4-refine.md`).
Before designing either away, three variants measured what they cost
(`bench/compare/va31/`, against visiterm 1fbe568):

| variant | the change |
|---|---|
| K64 | a transient's `key` and `room` 64 bits wide, so that by C's aliasing rules a store of an `int32` cell cannot change them, and the C compiler could test once for the loop |
| SAME | a `set` of the pointer a builder already holds at that index stores nothing and makes no ownership test (the buffer's shape checked first): `Builder.update` putting back the row it took out |
| NOIDX | a bound, unsound: `Builder.set`, `get` and `update` with no index check |

Every variant's output and pages are the probe's on all thirteen inputs:

| variant | `vte-scrolling` a line | ms | cycles a line | `bottom_region` a line | ms | `ls` | `light_cells` |
|---|---:|---:|---:|---:|---:|---:|---:|
| the probe | 535 | 51–52 | 96 | 582 | 46–47 | 1,313 M | 349 M |
| K64 | 539 | 53–55 | 105 | 584 | 48–52 | +0.3% | 0.0% |
| SAME | 520 | 50–52 | 95 | 568 | 46–47 | −0.4% | −0.1% |
| NOIDX | 467 | 50–54 | 96 | 524 | 45–47 | −12.7% | −16.4% |

- **The index checks are 68 instructions a line and no time.** NOIDX
  takes `vte-scrolling` under the 480 a line §VA21 set as its budget in
  instructions, and its cycles are the same, 257 M against 256 M: the probe
  runs at 5.6 instructions a cycle, and 4.9 without them. The CPU, a Ryzen 9
  9950X (Zen 5, eight wide), makes the checks in issue slots that would
  otherwise go unused, and their branches nearly always go the same way.
- **The C compiler does not hoist the ownership test** even when nothing
  in C's aliasing rules stops it (K64): the loop still tests at each byte.
  Hoisting it would be the compiler's (`m4-own.md`), and on this machine it
  would buy instructions, as NOIDX shows, rather than time.
- **SAME is sound and saves 15 a line**, the test of putting a row back,
  level in time.

**What the time is.** `perf stat -M PipelineL1`, of the issue slots of a
line:

| | `vte-scrolling` | `bottom_region` |
|---|---:|---:|
| cycles a line | 98 | 91 |
| retiring | 61.6% | 73.3% |
| waiting on memory | 35.4% | 25.3% |
| front end, mispredicted branches | 3.5% | 0.4% |
| L1 misses a line | 5.0 | 0.07 |

- **`vte-scrolling` misses the L1 five times a line**, and the samples of
  those misses are in the paging (`physRows` 34%, the `memmove` of a page's
  cells 11%), the incoming row's clearing (`clearRowAt` 17%, the store of
  its extent the most) and the collector (6%). Those are the scrollback's
  rows in the ring (§VA16): a row is written, and read again 512 lines
  later to be paged and cleared, by which time it has left the L1 (48 KB;
  the ring is 563 rows of about 700 bytes each, with their headers).
- **`bottom_region` misses almost never and still takes 91 cycles a line**,
  at 6.4 instructions a cycle. What bounds it, the instructions themselves
  or a chain of loads each waiting on the one before (the term, its
  screen, the rows, a row, its buffer, each a pointer read from memory, and
  the term's fields stored at one line and read back at the next), is not
  measured yet.
- **callgrind's 615 a line of `bottom_region` against the counter's 582**
  (§VA30) is the `memmove`: on the machine glibc picks its AVX-512 copy, and
  under valgrind, whose simulated CPU has no AVX-512, its AVX2 one.

### VA31.1 · For Gilbert

1. **The budget is in time, and on this machine the checks are not where
   the time goes.** *Leaning: turn this survey to the cycles. For
   `vte-scrolling`, measure the misses against the ring's size and the page's
   (`pageRows` 256 now; §VA23 measured a ring of 40 pages in instructions,
   not in misses). For `bottom_region`, find whether its 91 cycles are a
   chain of dependent loads, by a probe written to shorten it (a line's state
   kept in fewer objects) and timed.*
2. **SAME into the runtime?** Sound, 15 instructions a line, no time on
   this machine. *Leaning: not now; into the register with this
   measurement, with the hoisted ownership test and NOIDX's bound beside
   it, to revisit on a narrower machine (an ARM core, or JavaScript's
   engines), where instructions are closer to time.*

## VA32 · What the two scrolls' cycles wait on (D1012, 2026-10-28)

Gilbert took §VA31.1's two leanings: the survey turns to the cycles, and
SAME, NOIDX's bound and the hoisted ownership test go to the register,
measured, to revisit on a narrower machine. Against visiterm 1fbe568
(`bench/compare/va32/`, and `perf stat` and `perf record` of the probe's
build on the Ryzen 9 9950X):

| per line | `vte-scrolling` | `bottom_region` |
|---|---:|---:|
| cycles | 98 | 91 |
| instructions | 535 | 582 |
| L1 misses | 5.2 | 0.07 |
| demand fills from the L2 / the L3 / DRAM | 1.0 / 0.17 / 0.01 | ~0 |
| loads that had to wait for a store that overlapped them | 0.9 | 1.7 |
| loads that crossed a cache line | 0.4 | 8.6 |

### VA32.1 · `bottom_region`: the region's turn

**65% of `bottom_region`'s cycles are the turn of the region's 49 rows**
(`Builder.rotate` 41%, its `memmove` 18%, the call to it 5%), for 205 of
its 582 instructions. The turn by one holds the leaving row's pointer on
the stack, moves the other 48 up with a `memmove` of 384 bytes at an
8-byte offset, which is the 8.6 cache-line-crossing loads, and puts the
pointer back; and core's `rotate` first takes `by` modulo the run's
length, an `idiv`. The store-to-load conflicts are in `rotate` and
`memmove` (61% of them) and in `screenUp` and `regionUp` (28%), loads of
what was just stored.

| variant | the change | cycles | ms |
|---|---|---:|---:|
| the probe | | 241 M | 46–48 |
| RA | the turn by one a loop of word moves, no `memmove` | 259 M | 49–51 |
| **RB** | **core's `rotate` makes no `modBy` of a turn already in range** | **226 M** | **43–45** |
| RC | an exact array's items found from its address by a predicted branch, not a load | 247 M | 47–51 |
| P11 | a region with fewer rows outside it than in it, and no scrollback, scrolls by turning the ring | 2,646 M instructions | 77–78 |

RB is sound and level everywhere else (`top_region` 46–47 → 43–46,
`bottom_small_region` 44–45 → 41–44). P11 uses the probe's own branch
that turns the ring and moves the rows outside the region back, which
swaps each row out with a new empty builder as its hole, an allocation a
line; the region inputs run on the alternate screen, whose ring is the
screen.

### VA32.2 · `vte-scrolling`: the misses do not cost much

The five L1 misses a line are nearly all met by the L2 (1.0 demand fill a
line) or the prefetchers; 0.17 come from the L3 and almost none from DRAM.
Neither a smaller ring nor smaller pages move them (measured; both change
the pages, so neither can be held to the probe's page check):

| variant | cycles a line | L1 misses a line |
|---|---:|---:|
| the probe | 97.8 | 5.2 |
| RING1, a ring of one page of scrollback, 307 rows | 97.1 | 4.9 |
| pages of 16 rows, a ring of 83 | 115.5 | 4.8 |

RC, one load fewer at each builder, is 5% fewer cycles here (257 M →
245 M).

### VA32.3 · What the cycles are

Neither scroll is bound by its instructions (§VA31) or by misses. What is
left is latency: a load waiting on the one before it, and on stores. A cell
of a row is the end of a chain of eight loads, each the address of the
next: the term, its screen, the rows' builder, its buffer, the buffer's
items, the row's builder, its buffer, its items. A builder is three
objects deep, the handle, its buffer and the items pointer, where
Alacritty's grid reaches a cell in two: the pointer to its rows, and a
row's pointer to its cells. And the term's and screen's fields, updated in place, are stored at
one step and loaded at the next, which is where `screenUp`'s and
`regionUp`'s conflicts are. RC, which removes one link at each builder,
shows the chain is part of it, and is not all of it (`bottom_region`
gains nothing).

### VA32.4 · For Gilbert

1. **RB into core?** `Builder.rotate` skips the `modBy` when the turn is
   already within the run: 6% of a region scroll's cycles, 2–3 ms, the same
   answers. *Leaning: yes, with core's suite on every target.*
2. **A builder whose items are one load from its handle?** The handle would
   keep its buffer's items pointer beside its buffer, updated wherever the
   buffer changes, and the nursery's collector would have to move that
   interior pointer with the buffer, which it does not do for any field
   today. RC's 5% is a part of what it could buy. *Leaning: survey it as a
   runtime design, the collector's part first, before building anything.*
3. **The turn of a region without a `memmove` at an offset?** The probe's
   other way, turning the ring, costs more as it is (P11); a region turned
   by swapping rows into a hole it keeps, rather than one made each line,
   might not. *Leaning: measure it as the next probe change.*
4. **The store-to-load conflicts in `screenUp` and `regionUp`.** Not
   located to the store yet. *Leaning: locate them, with the C beside the
   samples, as part of question 3's work.*

## VA33 · Gilbert's answers to §VA32.4, and RB in core (D1013, 2026-10-28)

Gilbert took all four of §VA32.4's leanings: RB goes into core with
core's suite on every target; a builder whose items are one load from its
handle is surveyed as a runtime design, the collector's part first,
before anything is built; a region turned by swapping rows into a hole it
keeps is measured as the next change to the probe; and the store-to-load
conflicts in `screenUp` and `regionUp` are located, with the C beside the
samples, as part of that work.

- **D1013 · `Builder.rotate` takes a turn already within its run as it
  is, and takes `by` modulo the run only otherwise.** A `by` with
  `0 <= by && by < count` is the places itself; the turn's answers are
  the same, and the `idiv` a region scroll paid each line is gone. The
  refinement checker proves `tr_rotate`'s `by` from the guard as before.
  Core's 991 tests pass on JavaScript, the BEAM and natively. They take
  both ways: a turn of none, and a run of 38 by six turns that take each
  of the C's three paths, are now the places as given; a turn toward the
  end, of more than the run and of the whole run still take the `modBy`;
  and the fuzz of chains of writes turns by -10 to 10.
  Three gates move with it, and only as they must: `core-golden` pins
  `core.Array.Builder`'s new Core (its 26 hashes, nothing else);
  `refine`'s `core` case names every goal it named before, each below the
  change three lines further down; and the wire reports grow by 169
  encoded bytes, the test and branch added. The other thirteen pass as
  they were.

## VA34 · A builder's items one load from its handle (2026-10-28)

§VA32.4's second question, surveyed as a runtime design, the collector's
part first. A read of a builder's element today loads the handle's `link`
(its buffer) and then the buffer's `data` (its items): two links of
§VA32.3's chain of eight. The handle would keep the items pointer beside
`link`. Against visiterm 1fbe568 and core with D1013
(`bench/compare/va34/`), every variant's output and pages the same as the
probe's.

### VA34.1 · What the collector would have to do

§VA32.4 said the nursery's collector moves no interior pointer for any
field. That was wrong: a view's `data`, inside its block, and a string's
bytes, inside its buffer or block, are rebased when what they point into
moves (`scan`, `geng.c`). What it does not have is a way to say that a
field of a `WORDS` object is one, and the handle is a `WORDS` object (a
map of its pointer words). All eight of the header's three-bit kinds are
taken. The design that fits:

- **The handle a `LAYOUT` object.** A `LAYOUT` table lists its pointer
  fields by offset, and an offset's low bit already marks a `geng_slot`;
  offsets are multiples of 8, so bit 2 can mark an interior pointer of the
  field before it. `scan`, once it has forwarded `link`, takes the items
  again from the moved buffer: an exact array's or a buffer's `data` is set
  when it is copied, and a view's is rebased against its block, since the
  view's copy may not be scanned yet (and D703 may have made it an exact
  array of its own).
- **An old handle remembered whole.** `geng_transient_copy` gives an old
  handle a young buffer, and the barrier remembers the slot `&t->link`,
  which a collection forwards alone, leaving `items` behind. It must
  remember the handle as an object instead, as a large object is, so that
  `scan` reads it.
- Nothing else moves the pointer: Boehm does not move, the two places that
  write `link` (`geng_transient_new`, `geng_transient_copy`) set `items`
  with it, a pinned handle and a promoted one are scanned, and a build
  without the nursery needs nothing. JavaScript and the BEAM have no such
  handle.

That the collector's part is needed was shown the hard way: the handle
keeping the pointer with no check, its reads and sets through it, and an
unchanged collector crashes the probe on its first input (`cup`, a
segmentation fault).

The other way is no change to the collector: the handle keeps the items
with the count of minor collections it took them in, 64 bits so that it
cannot wrap, and a read trusts them while the count is current, since
nothing moves between two collections (RD).

### VA34.2 · The handle's size is what decides it

| variant | the change | `vte-scrolling` | `bottom_region` |
|---|---|---:|---:|
| PAD | the handle 16 bytes longer, nothing reads them | +14.8% | +10.5% |
| PAD8 | the handle 8 bytes longer | +12.6% | +6.1% |
| NOOWN | the handle without `owner`, 8 bytes shorter | +1.0% | −1.0% |
| RD | items and a count of collections, checked at a read | +5.1% | +9.8% |
| RD+W | RD, and a set takes the items from the handle | −6.2% | +17.8% |
| RF | items, 8 bytes, moved by the collector (§VA34.1); reads | +5.3% | +5.0% |
| RF+W | RF, and sets | −7.8% | +6.2% |
| RG | RF with `items` in `owner`'s place, 32 bytes as today | −4.3% | −2.7% |
| **RG+W** | **RG, and sets** | **−9.5%** | **−3.1%** |
| RC | §VA32's: an exact array's items by its address | −4.2% | +2.4% |

Cycles against the probe built in the same run (260–263 M for
`vte-scrolling`, 226–231 M for `bottom_region`). A handle's body is 32
bytes, and a promoted copy goes into Boehm without its header, so it is in
the 32-byte class, two to a cache line; 8 bytes more puts it in the 48-byte
class and costs 6–15% of a scroll by itself. That some 48-byte handles
straddle two lines is the likely reason, not measured apart. Against the pad of their own size the items pay (RF+W is 18% under
PAD8 on `vte-scrolling`), but only a handle that stays 32 bytes keeps the
gain. The count RD needs makes 16 bytes, so it is out.

`owner` is what can go: it is `&geng_main_thread` in every handle today,
read only on the ownership test's slow path, and kept for §N7.1's threads.
A thread's number would fit in `state`'s spare bits (one bit of sixteen
is used), and RG and RG+W drop it.

**RG+W is 238 M cycles to the probe's 263 M on `vte-scrolling`, 46–49 ms
to 51–53**, 88.6 cycles a line to 96.8, at about the same instructions
(532 a line to 535): its store-to-load conflicts fall from 0.89 a line to 0.26, since a
set no longer loads the buffer's `data` that the last write may have just
stored near. Three of the four region scrolls are 1.6–3.4% fewer cycles
and `bottom_small_region` level, and the rest level in time; `light_cells` runs 2 cycles a line more at the same
instructions, which the aligned build does not (10.6–11.2 ms, the same
as the probe's), the layout effect of §VA21.1.

### VA34.3 · For Gilbert

1. **Build RG+W?** The handle keeps its items pointer in `owner`'s place,
   32 bytes as now; the owner becomes a thread's number in `state`; the
   handle's header a `LAYOUT` whose table marks the items as interior to
   `link`, which `scan` takes again; an old handle given a young buffer
   remembered whole; reads and sets through it. *Leaning: yes, held to
   `GENG_GC_STRESS`, `native.py`, `embed.py`'s threads and `fork`, and
   core's suite natively, beside the gates.*
2. **The handle's 32 bytes as a rule.** *Leaning: a `_Static_assert` in
   `geng.h` naming this measurement, with RG+W, so that a field added
   later has to answer for the 6–15%.*

Gilbert asked whether RG+W gives up tracking a builder's thread. It does
not: §N7.1's rule, that a write from a thread other than the owner's
takes the copy path, holds as it is. The owner moves from a pointer to a
thread's number in `state`, which uses one bit of its sixteen; the slow
path compares that number with the running thread's where it now compares
the pointer. A number past fifteen bits would be one value that names no
thread and always copies, slower and still safe. Today the pointer is
always `&geng_main_thread`, so the test cannot fail, and `m3-inplace.md`
§IP7 already notes that it must become the thread's once there are
threads; a number in `state` is that change made smaller.

What RG+W does fix is the handle's room. It was full at 32 bytes before
(`live`, `state`, `epoch`, `key`, `room`, `owner`, `link`), and RG+W swaps a
pointer for a pointer, so a field added later costs the 6–15% either way;
the owner is left 15 bits instead of 64.

Whether the check is still needed for Geng code is a separate question,
registered: since D963 and D976 the ownership checker refuses every use of
a builder after it is given up, so two threads cannot hold one live builder
through Geng code, and handing one to another thread gives it up. A host
that calls in from its own threads (`jvm.md` §V5 point 6, `m3-embed.md`'s C and Go
hosts) is outside the checker, and whether one can hand the same builder
to two threads is not checked. Until it is, the check stays.

§VA32.4's third and fourth questions, a region turned through a hole it
keeps and `screenUp`'s and `regionUp`'s conflicts, are next as agreed.

## VA35 · Gilbert's answers to §VA34.3, and RG+W built (D1014, 2026-10-28)

Gilbert took both of §VA34.3's leanings, once it was settled that the
handle still tracks its builder's thread.

- **D1014 · A builder's handle keeps its items, and its owner as a
  thread's number.** `geng_transient` is `live`, `state`, `epoch`, `key`,
  `room`, `link` and `items`, 32 bytes as before: `items` is `link`'s
  items, where `tr_get` and `tr_set` find them in one load, and it takes
  `owner`'s place. `state`'s low bit is `OWNER` or `FROZEN` as before, and
  an owner's other fifteen bits are its thread's number; the ownership
  test's slow path and `tr_to_array` compare `state` with
  `GENG_TR_MINE`, the running thread's (`GENG_TR_THREAD`, one global, 1,
  as the pointer was one global), so §N7.1's rule holds as it did. The
  handle's header is a `LAYOUT` (`geng_transient_layout`) whose table
  gives `link` and then `items` with bit 2 set, a new entry: a pointer
  into what the field before it points at. `scan`, at that entry, takes
  the items again from the forwarded `link`, an exact array's or a
  buffer's `data`, or a view's rebased against its block. Boehm is told
  the word may be a pointer, as every table entry's is. When
  `geng_transient_copy` gives an old handle a young buffer it remembers
  the handle whole (`geng_remember_object`), not `&t->link`, since a
  remembered slot is forwarded alone. The two places that write `link`
  write `items` with it. A `_Static_assert` in `geng.h` holds the handle
  to 32 bytes and names §VA34.2, so that a field added later has to
  answer for the 6–15%.

Held, beside the gates: `native.py`'s twelve programs under its three
compiles; `embed.py`'s 157 pure cases as libraries, 150 pass and 7 skip as
before, with its host threads, `fork` and `GENG_GC_STRESS`; and core's
991 tests natively, plain and with `-DGENG_GC_STRESS=1000` (the nursery
collected every 250 allocations), which `suites.py` does not build and
was run by hand.

Against the runtime before it (`bench/compare/va35/`, `before.py` writes
6973dce1's runtime over a kept build), every input's output and pages the
same:

| input | instructions | cycles | ms | aligned ms |
|---|---:|---:|---:|---:|
| `vte-scrolling` | 1,412 M (1,426 M) | 235–240 M (256–265 M) | 46–49 (50–52) | 46–49 (50–54) |
| `vte-scrolling_bottom_region` | 1,516 M (1,532 M) | 226 M (226–229 M) | 43–44 (43–46) | 43–44 (43–45) |
| `vte-light_cells` | 341 M (349 M) | 54 M (48–50 M) | 12–13 (11–13) | 11–12 (11–12) |

Before D1014 in brackets. `vte-scrolling` is 530 instructions a line to
535 and 9% fewer cycles, as RG+W was in §VA34.2. `bottom_region` is level
in cycles, where RG+W measured 3.1% fewer; the other region scrolls are
1.1% fewer instructions and level in time. `light_cells` runs 8% more
cycles at 2.5% fewer instructions and its aligned build is level in time,
§VA34.2's layout effect again. Every other input is 1–4% fewer
instructions and level or faster in time.

§VA32.4's third and fourth questions, a region turned through a hole it
keeps and `screenUp`'s and `regionUp`'s conflicts, are next as agreed.

## VA36 · A region turned through a hole it keeps (2026-10-28)

§VA32.4's third question, measured as a probe change: does a region turned
by turning the ring, with the rows outside it put back through a hole the
screen keeps, cost less than the `Builder.rotate` of its rows? Against
visiterm 1fbe568, core with D1013 and the runtime with D1014
(`bench/compare/va36/`), every variant's output and pages the same as the
probe's.

| variant | the change |
|---|---|
| P11 | §VA32's: the ring turned and the rows outside moved back, a new hole row made at each move |
| KH | the ring turned; the screen keeps one hole row (`hole`, a field of `Screen`), the row that must move lifted out with it by `swap`, and the rows outside walked into place by `swap`s, the hole coming back at the last; nothing allocated |
| KR | the ring turned, and the rows outside the region turned back with the free row by one `rotate` of them: two rows for `bottom_region` and `top_region`, not 49; no hole at all |
| RW | `tr_rotate` holds a held side of one 8-byte item in a word, where two `memcpy` calls of a size known only at run time held it on the C stack; the `memmove` stays |

| variant | `bottom_region` | `top_region` | `bottom_small_region` | `top_small_region` |
|---|---:|---:|---:|---:|
| the probe | 226 M, 43–45 ms | 224 M, 43–44 | 216 M, 41–43 | 213 M, 41–42 |
| P11 | 405 M, 76–79 | 418 M, 78–84 | 219 M, 42–44 | 668 M, 123–125 |
| KH | 311 M, 59–62 | 309 M, 58–61 | 220 M, 42–43 | 1,140 M, 211–215 |
| KR | 242 M, 46–47 | 235 M, 45–48 | 220 M, 43–44 | 226 M, 43–45 |
| **RW** | **216 M, 41–43** | **214 M, 40–44** | **201 M, 39** | **200 M, 38–39** |
| KR+RW | 233 M, 44–47 | 227 M, 43–46 | 208 M, 39–42 | 213 M, 41–43 |

Cycles, least of five, and the clock. On every other input each variant is
level with the probe, inside its spread.

**A kept hole costs more than the turn it replaces.** A `swap` is about 90
instructions: it answers a record and a `Just`, both allocated, and its
store is tested for ownership and barriered. KH's `bottom_region` is three
`swap`s a line, 751 instructions to the probe's 569; `top_small_region`,
whose region leaves 24 rows above it, walks 26 and is 2,960 a line. What
P11 lost was not only the hole it made at each move.

**Nor does turning the ring pay without one.** KR moves two row pointers
where the probe moves 48, and is 7% more cycles: the turn of the ring, the
second branch and the `rotate`'s setup cost more than the bytes. Under
callgrind the probe's `rotate` and KR's make the same three libc calls a
line (799,839 in a tenth of `bottom_region`, the same count of
instructions in them), so what the region's turn costs is its calls, not
its length: the 384-byte `memmove` at an offset that §VA32.1 named is a
few AVX-512 instructions.

**RW removes two of the three calls**: the held row pointer is a word in
a register, and only the `memmove` is a call. It is 45 instructions a
line fewer on every region scroll (569 → 524 on `bottom_region`), 4–6%
fewer cycles, and 1–3 ms; `vte-scrolling` and every other input level.
It is sound as it stands: the same items in the same places, through the
same `geng_transient_run` and `geng_array_written`. Under KR it still
loses to RW alone.

### VA36.1 · For Gilbert

1. **RW into the runtime?** `tr_rotate` holds one 8-byte item in a word
   when the turn is by one item either way, the case of every region
   scroll by a line. *Leaning: yes, with `native.py`'s primitive
   differential and core's suite natively, beside the gates.*
2. **The kept hole and the turned ring?** *Leaning: neither; the
   region keeps its one `rotate`. Recorded in the register with what a
   `swap` costs, which a probe that moves rows one at a time pays too.*

§VA32.4's fourth question, `screenUp`'s and `regionUp`'s store-to-load
conflicts, is next.

## VA37 · Gilbert's answers to §VA36.1, and RW built (D1015, 2026-10-28)

Gilbert took both of §VA36.1's leanings: RW goes into the runtime, and the
kept hole and the turned ring go no further.

- **D1015 · `tr_rotate` holds a side of one 8-byte item in a word.** When
  the turn is by one item toward the start (`by == 1`) or toward the end
  (`n - by == 1`) and an item is 8 bytes, the item is a `uint64_t` while
  the `memmove` moves the rest, and the turn makes one libc call where it
  made three. Any other turn is as before. Nothing else changes: the same
  `geng_transient_run` before and `geng_array_written` after.

Core's tests turned only `Int`s, 4 bytes natively, so none reached the
word; a test turns 38 `String`s and 38 `Float`s by 1, by 37 and by -1, and
a build whose word went back to the wrong end fails it, and only it. Core's
992 pass on JavaScript, the BEAM and natively, natively with
`-DGENG_GC_STRESS=1000` too, and `native.py`'s twelve programs and its
primitives against the JavaScript pass.

Against `tr_rotate` before it (`bench/compare/va36/built.toml`,
`without-rw.py`), every input's output and pages the same:

| input | instructions | cycles | ms |
|---|---:|---:|---:|
| `vte-scrolling_bottom_region` | 1,396 M (1,516 M) | 216–217 M (226 M) | 42–43 (43–44) |
| `vte-scrolling_top_region` | 1,372 M (1,492 M) | 214–215 M (224 M) | 41–42 (42–44) |
| `vte-scrolling_bottom_small_region` | 1,375 M (1,495 M) | 202–203 M (215–216 M) | 39–41 (42–44) |
| `vte-scrolling_top_small_region` | 1,351 M (1,471 M) | 200–201 M (213–214 M) | 38–41 (41–42) |

Before D1015 in brackets: 45 instructions a line fewer and 4–6% fewer
cycles on each region scroll; every other input the same instructions and
level in time. `bottom_region` is 524 instructions a line.

§VA32.4's fourth question, `screenUp`'s and `regionUp`'s store-to-load
conflicts, is next.

## VA38 · `screenUp`'s and `regionUp`'s store-to-load conflicts (2026-10-29)

§VA32.4's fourth question: where in `screenUp` and `regionUp` are the
loads that wait on a store they cannot take their value from? **D1014 has
removed most of them, and what is left is under 1% of a scroll's cycles.**

Measured on the probe as built (visiterm 1fbe568, D1013–D1015), and on the
same C with the runtime from before D1014 (`bench/compare/va35/before.py`)
or without RW (`bench/compare/va36/without-rw.py`), clang `-O2 -g`, Zen 5,
best of three, a line of 2,666,667:

| build | input | cycles a line | conflicts a line | in `screenUp` and `regionUp` |
|---|---|---:|---:|---:|
| before D1014 | `vte-scrolling` | 97.4 | 0.85 | 0.30 |
| without RW | `vte-scrolling` | 88.4 | 0.18 | |
| the probe | `vte-scrolling` | 88.2–89.3 | 0.18–0.19 | 0.03–0.05 |
| before D1014 | `bottom_region` | 85.0 | 0.01 | |
| without RW | `bottom_region` | 84.8 | 0.08 | |
| the probe | `bottom_region` | 81.1–81.2 | 0.03 | 0.005 |

§VA32 counted 1.7 conflicts a line of `bottom_region`, 28% of them in the
two functions; D1013's `rotate` without its `modBy` took the rest of the
turn's away before D1014 was built, which is why the build before D1014
has 0.01.

**A fixed sample period aliases.** `perf record -c` with one period puts a
different function first at each period, its total the same: `ground` 64%
of the conflicts at 1,499 and 20% at 1,009, `regionUp` 32% at 499. The
program is deterministic and its lines alike, so a period lands on the
same few loads each time. `bench/compare/va38/stli.py` sums eight prime
periods, weighting each sample by its period, and still differs between
two runs by a few points a function; the table gives the range.

**Where they are.** Before D1014, a third of `vte-scrolling`'s conflicts
were in the two functions and another third in `clearRowAt`, which
reached a row's items through its handle's `link` and its owner through
`owner`. With the handle keeping its items
and its owner as a number, what is left in `screenUp` falls on its entry
and exit (`Hot.geng:321`, the pushes and pops of the registers it saves
around `clearRowAt`), on `if whole` (326), and on its reads of the screen's
`base`, `hist` and `size` for `phys screen 1` (`incl 0xc(%rbx)`, `hist`
counted up in place, 327); in `regionUp`, on its entry and `count <= 0`
(1407), on `top == 0` (1413), `top` reloaded from the stack where the loop
its tail call became keeps it across the call to `screenUp`, and on that
call (1429). The event is not precise on this machine: its sample lands a few
instructions past the load, and IBS, which would name the load, needs root
here. So no one load is named, and none is worth a change: the build
before D1014 had 0.66 more conflicts a line and 8–9 more cycles, along
with the loads D1014 removed, so a conflict costs at most 13 cycles, and
0.05 of them under 0.7 cycles of 88.

**What else the samples show.** 10–12% of `vte-scrolling`'s remaining
conflicts are in `pthread_mutex_trylock` and `pthread_mutex_unlock`, and
the two are 2.3% of its cycles (`perf record -g`): the minor collection
promoting the ring's pages, `forward` → `old_alloc` →
`GC_malloc_explicitly_typed` → `GC_malloc_kind_global`, which takes
Boehm's lock for each object. Boehm's thread-local free lists serve only
its first kinds (`THREAD_FREELISTS_KINDS`), and an explicitly typed object
is not one of them, so `THREAD_LOCAL_ALLOC` does nothing for a promotion.
On `bottom_region` the lock is 0.02% (it pages nothing), on `gitlog` 0.6%
and on `ls` 0.4%.

### VA38.1 · For Gilbert

1. **The conflicts in `screenUp` and `regionUp`?** 0.03–0.05 a line,
   under 1% of `vte-scrolling`'s cycles. *Leaning: nothing to change;
   §VA32.4's fourth question is answered, and the register's entry
   closes.*
2. **Promotion under one lock?** The minor collection could take Boehm's
   lock once and allocate each promoted object inside it (an entry in
   `geng_gc.c` over Boehm's inner allocator), where it takes it once an
   object; 2.3% of `vte-scrolling` is the most it could buy. *Leaning:
   register it with its number and design, and measure it only if a scroll
   that pages needs 2%.*

## VA39 · Gilbert's answers to §VA38.1 (2026-10-29)

Gilbert took both of §VA38.1's leanings.

1. **The conflicts in `screenUp` and `regionUp` stay as they are.** 0.03–0.05
   a line, under 1% of `vte-scrolling`'s cycles; §VA32.4's fourth question
   is answered, and with it all four of §VA32.4's.
2. **Promotion under one lock is registered, not built.** The register's
   entry keeps its number, 2.3% of `vte-scrolling`, and its design, an entry
   in `geng_gc.c` over Boehm's inner allocator taken once a collection; it
   is measured only if a scroll that pages needs 2%.

The two scrolls are still over their budget: `vte-scrolling` 46–49 ms to
42, `bottom_region` 42–43 ms to 37 (§VA35, §VA37).

## VA40 · Where a scrolled line goes, for stepping back (2026-10-29)

Gilbert asked for the two scrolls' time and instructions mapped to Geng
code, to judge whether the next changes should be higher-level. The report
is its own document, `m4-visiterm-scrolls.md`. Its time comes from
variants with one piece of a line's work taken out
(`bench/compare/va40/ablate.sh`), since sampling here lands on stalls, not
work: an instruction-count sample gives `memmove` 61% of
`bottom_region`'s instructions, where the count is about 10%.

The line feed is two thirds of both lines (60 of 89 cycles, 52 of 81).
Keeping scrollback as pages is 30 cycles of `vte-scrolling`, the region's
turn 24 of `bottom_region`, and deciding each line what kind of scroll it
is 18–19 of both. Each is a design choice. The report gives four
higher-level changes (H1–H4) with a measured ceiling for three of them, and
leans to H2, the scroll's kind decided once, first.

## VA41 · Gilbert's answer to §VA40: H2 built, the line feed's kind decided once (2026-10-29)

Gilbert took the report's leaning: H2 first, then H1 if the scrolls are
still over.

**H2** (visiterm, its `phase1-core.md` §20): `Term` keeps a `scroll`
kind, which `withScroll` sets where the region (DECSTBM), the screen
(1049) or the scrollback limit change. A line feed at the region's bottom
goes straight to one of two functions. `feedFull` handles the whole main
screen with scrollback kept; it is `screenUp`'s first branch, after
`pageOut` when the ring is full. `feedRegion` handles a region with none
kept; it is `screenUp`'s region branch, and it falls back to `regionUp`
when the region crosses the ring's end. Every other kind still takes
`regionUp`.

Against the probe (`bench/compare/va41/va41.toml`, two runs of it), every
input's output and pages are the same:

| input | instructions a line | cycles | ms | budget |
|---|---:|---:|---:|---:|
| `vte-scrolling` | 530 → **464** | 238–240 M → **214–217 M** | 46–48 → **42–44** | 42 |
| `bottom_region` | 524 → **461** | 216–217 M → **191 M** | 41–43 → **36–38** | 37 |
| `bottom_small_region` | | 202 M → 177 M | 38–39 → 34–35 | 132 |
| `top_region` | | 214 M → 186–188 M | 40–42 → 36–37 | 223 |
| `top_small_region` | | 200–201 M → 173–174 M | 38–40 → 34–35 | 125 |

The region scrolls have 10–12% fewer instructions and 12–13% fewer
cycles. `gitlog` has 1.6–1.8% fewer instructions and `ls` 0.9%, and
every other input is level. The ceiling in §VA40 was 82–98 instructions;
H2 takes 63–66 of them.

**The two scrolls are at their budget, not under it.** Each one's range
straddles it. A `physRow` of a screen row in one test, which the inliner
copies where `phys` is a call (31 nodes against 24), takes `vte-scrolling`
to 453 instructions a line and no time off; the region scrolls are level
or a little slower. It was not taken.

H1, a region that keeps its own turn, is next for `bottom_region`. It does
not touch `vte-scrolling`, whose remaining choices are §VA40's H3 and H4.

## VA42 · H1 built: a region keeps its own turn (2026-10-29)

After H2 both scrolls were at their budget, not under it (§VA41), so H1
was built as Gilbert asked (visiterm, its `phase1-core.md` §21).

**The change.** A `Screen` keeps its region (`top`, `height`) and a
`turn`. `phys` maps a row inside the region through the turn, as `base`
maps the screen into the ring, and `slot` is `phys` as it was. A line feed
at the bottom of a region (`feedRegion`, H2's) counts the turn on by one
and blanks the row that left, where it turned 49 row pointers. `settle`
puts the region's rows where the turn says they are and sets the turn
back to 0. It runs before anything that works on runs of slots
(`screenUp`, `turnRegion`, `rotate`, `moveRows`, `blankRows`,
`regionDown`), and wherever the region or the screen changes
(`withScroll`). A turn is only made while the region is one stretch of the
ring, and nothing moves `base` without settling first, so `settle`'s one
`rotate` is always one stretch.

Against the probe with H2 (`bench/compare/va42/va42.toml`, two runs of
it), every input's output and pages are the same:

| input | instructions a line | cycles | ms | budget |
|---|---:|---:|---:|---:|
| `bottom_region` | 461 → **373** | 191–196 M → **155 M** | 36–38 → **30–32** | 37 |
| `bottom_small_region` | −17.7% | 177–182 M → 157 M | 34–36 → 30–32 | 132 |
| `top_region` | −19.0% | 186–187 M → 155–156 M | 35–37 → 30–31 | 223 |
| `top_small_region` | −17.7% | 173–174 M → 156–157 M | 33–35 → 30–32 | 125 |
| `vte-scrolling` | 464 → 477 | 212–219 M → 214–220 M | 42–44 → 42–45 | 42 |

The other inputs are level in time: `cup` and `cursor_motion` have 1.2%
more instructions, and `ls` and `light_cells` 1.2% and 2.2% fewer.

**`bottom_region` meets the budget.** It is 30–32 ms against 37, where
§VA40's ceiling for H1 was about 28. **`vte-scrolling` does not.** It
never takes a region's path, and it pays 13 instructions a line for the
turn's test in `phys`, which is level in time. Taking the whole screen's
feed through `slot`, since its turn is always 0, saves 5 of the 13 and no
time, and was not taken.

**How it was held.** The thirteen inputs only scroll regions, while
`settle` matters when other operations meet a turned region.
`bench/compare/va42/fuzz.py` writes random mixes of every sequence the
probe handles: regions set and reset, line feeds in runs, `S`, `T`, `L`,
`M`, reverse index, cursor moves, erases, the alternate screen, SGR, and
ASCII and UTF-8 runs. On 800 such inputs (200 of 3,000 operations, 600 of
2,000), the probe and H1, built with and without the pages patch, print
the same line. A mutant whose `settle` drops its `rotate` differs on 17 of
the first 200.

`vte-scrolling` is left at 42–45 ms against 42. Its remaining choices are
§VA40's H3 (scrollback kept another way, 30 cycles of its 89 before H2)
and H4 (a cell written through one builder), which are Gilbert's to
decide.

## VA43 · H4 surveyed: the screen's cells in one builder (2026-10-29)

Gilbert asked for H4 of `m4-visiterm-scrolls.md` as a survey: the probe
with its screen as one builder of cells, measured on the thirteen inputs
and on one that moves rows as an editor does, and held to the probe. The
survey found **two bugs in the probe, one of which is a hole in Geng's
ownership checker** (§VA43.2). H4 itself is correct, and it differs from
the probe only where the probe is wrong.

### VA43.1 · The flat screen

`Screen.cells` is one `Builder Int` of `stride = cols + 1` cells a slot:
a row's cells, then its extent, as before. Slot `p`'s row starts at
`p * stride`, and H1's `phys`, turn and `settle` are unchanged. Every row
function takes the row's offset `o`, so there is no row to take out and
put back:

- a print is `Builder.set (o + x)` on the screen's builder;
- blanking a row sets its extent;
- a row moved by `moveRows` is a `copyWithin` of its 644 bytes, where the
  probe moves an 8-byte pointer;
- a region turned by one (`turnRegion`, the line feed's general path, `ESC
  M`, `CSI T`) is a `copyWithin` of its rows, since the row that leaves is
  blanked;
- paging reads a row with `appendSlice o (o + ext)`.

The two `screenUp` branches that lifted a row out through a hole become a
turn of the ring and a `moveRows`. The patch is
`bench/compare/va43/h4-flat-screen.patch`, against visiterm 48501ac.

**Three shape problems, fixed in the patch.** Each is what a first
writing of a flat screen meets:

1. A region turned by `Builder.rotate` by a whole row of cells went to
   `tr_rotate`'s three-reversal path, item by item, because both sides are
   over its 64-byte buffer: 191,000 instructions an edit. `copyWithin`
   replaced it.
2. `blankRows` looping through `clearRowAt` left the in-place pass unable
   to prove `clearRowAt`'s screen exclusive at every call, so every line
   feed copied the screen record: 11 instructions of allocation a line.
3. `extentIn`, `Builder.get (o + cols)` with its `Maybe`, is 38 nodes
   against the inliner's 24, so it became a call. It is written out by
   hand in `asciiRow` and `physRows`.

### VA43.2 · Two bugs in the probe

**B1 · A builder stored in many slots, written through one (Geng's
checker).** The probe's `blankRows` erased with
`Builder.fill pf (pf + run) (blankRow {}) s.rows`, which stores one row
builder in every slot. Natively a write through any slot is in place, so
it writes them all. After `CSI 2 J`, one printed character lands in every
erased row: `ESC[2J` then `y` gives a different checksum from `y` alone.

The ownership checker accepts this. `bench/compare/va43/fill-aliases.geng`,
30 lines, prints `7 7 7` where value semantics give `7 0 0`:

| how the three slots are filled | the checker | prints |
|---|---|---|
| `Builder.fill 0 3 (Builder.fromArray [0, 0]) …` | accepts | `7 7 7` |
| `Builder.fromArray (Array.repeat 3 (Builder.fromArray [0, 0]))` | accepts | `7 7 7` |
| `let r = … in Builder.fromArray [ r, r, … ]` | refuses: used twice | |
| `Builder.fromArray (Array.initialize 3 0 (\_ -> …))` | accepts | `7 0 0` |

§OW14 measured exactly this. `Array.repeat` and `Builder.fill`, "through
`tr_fill`, which the census reads as using its value once and which stores
it n times", were among the five real second owners the census missed. It
said "a checker reads a primitive's duplication from the primitive's
declaration". D935's inference was built, but `Geng.Own.Check.primModes`
gives `tr_fill`'s value the mode `Consume`, so the inference sees one use,
and `repeat` and `fill` are not marked as keeping their value twice.
`Builder.moveWithin`'s filler goes the same way, which is how D913's hole
rows are stored in several slots; they are overwritten before they are
read. Only the native backend was run; JavaScript and the BEAM were not.
None of the thirteen inputs erases and then prints into the erased rows,
so no recorded checksum was wrong.

**B2 · A hole above the screen becomes a row (the probe's logic).**
`screenUp`'s branch for a region reaching the bottom with few rows above
it swaps row 0 out, turns the ring, and puts row 0 back. The hole the swap
left stays in the slot just above the screen. On the alternate screen,
whose ring is 51 slots, the next turn of the ring makes that slot the free
row, and the turn after makes it the screen's bottom row. A write past an
empty builder's end is a no-op, so whatever is printed there is lost. The
smallest case is 80 bytes: the alternate screen scrolled twice, so the
region crosses the ring's end, then `CSI M` at row 3, a scroll, and a
print. With the print and without it, the checksum is the same.

H1's fuzz (§VA42) compared two builds with both bugs, so it saw neither.
The flat screen has no holes, and its erase blanks each row, so H4's fuzz
found them. **`probe-fixes.patch` fixes both**: `blankRows` blanks each
row in place, and the hole's slot gets a row of its own. It is level on
every input, and it is the base H4 is held to.

**How H4 was held.** On all fourteen inputs every output and page is the
probe's. `va42/fuzz.py`'s mixes are 800 earlier ones and 600 new ones of
4,000 operations each, run through the main and the pages-check builds.
H4 and the fixed probe agree on all 1,400. H4 and the probe as it is
differ on 1,244 of 1,600 runs, each traced to B1 or B2.

### VA43.3 · What it measures

The fourteenth input, `editing.txt` (`va43/gen-editing.py`), is 200,000
edits on the alternate screen with a status line:

- lines inserted (`CSI L`) and deleted (`CSI M`) at random rows, each
  with a line of text written;
- reverse index at the top;
- scrolls up and down (`CSI S` and `CSI T`);
- lines typed at the cursor.

None of D902's thirteen inputs moves a row this way.

Against the probe (`va43/va43.toml`; the fixed probe is level with it on
every input):

| input | instructions, M | cycles, M | ms | budget |
|---|---:|---:|---:|---:|
| `vte-scrolling` | 1,271 → **1,223** (477 → 459 a line) | 214–221 → **201–208** | 42–45 → **39–42** | 42 |
| `bottom_region` | 995 → 940 | 155–156 → 143–144 | 30–31 → 28–29 | 37 |
| the other three region scrolls | −5.6% | 155–157 → 143–145 | 30–32 → 28–30 | 125–223 |
| `cup` | −2.0% | level | 45–47 | 56 |
| `cursor_motion` | −3.0% | level | 22–23 | 28 |
| `unicode` | −2.9% | level | 13–15 → 14 | 25 |
| `dense_cells` | level | 79–80 → 81–82 | 17–18 → 18–19 | 28 |
| `gitlog` | +4.9% | 314–317 → 332–337 | 70–73 → 71–73 | 132 |
| `ls` | +9.6% | 206–229 → 219–226 | 50–55 → 55–58 | 124 |
| `fullscreen` | +11.9% | 63–67 → 72–76 | 18–20 → 20–21 | 45 |
| `light_cells` | +14.8% | 46–48 → 55–56 | 10–11 → 12 | 24 |
| `editing` | +53% | 109–116 → 214–216 | 22–24 → 41–43 | |

- **All thirteen inputs meet D902's budget, `vte-scrolling` included.**
  It is 39–42 ms against 42, the first time it has been under.
  - A print no longer takes its row out and puts it back. Ownership tests
    fall from 74 to 53 instructions a line, and the barrier from 8 to 2.
  - Blanking a row is one store.
- **The inputs that print long runs pay 6 instructions a byte.** The
  per-byte loop is 46 instructions where it was 40, from identical C. In
  the flat build clang holds the write's index as a constant on the stack
  plus the byte counter, so each byte loads two values from the stack, and
  it compiles the bound check without a branch. All four inputs stay far
  inside their budgets. The cause is the C compiler's register allocation,
  not the design. It has not been taken further.
- **A moved row costs its cells.** An edit is 0.2 µs where it was 0.1
  (41–43 ms for 200,000). The bulk is `memmove` of up to 48 rows, about
  31 KB. At the rate a person types or scrolls, that is hundreds of
  microseconds a second at most.

### VA43.4 · For Gilbert

1. **B1, the checker.** Should a primitive's argument that it stores more
   than once (`tr_fill`'s value, `tr_move_within`'s filler) have its own
   mode in `primModes`, so that D935 marks `Array.repeat`, `Builder.fill`
   and `Builder.moveWithin` as keeping their value twice and refuses them
   at an affine element type? The refusal would take with it the probe's
   hole rows (D913) and anything else that fills with a builder.
   - A corpus case, `fill-aliases.geng` as an `own` case with its error,
     would hold it.
   - JavaScript and the BEAM should be run on it first.
   - *Leaning: yes, and before the next probe change. Correctness comes
     first, and §OW14 already decided it.*
2. **`probe-fixes.patch` into the probe?** It has no cost, and it is what
   H4 was held to. *Leaning: yes, if H4 is not taken. H4 replaces both
   functions.*
3. **H4 into the probe?** It brings all thirteen inputs under the budget,
   has no holes, and needs no `fill` of builders. It costs 6 instructions
   a byte of a long run, from the C compiler, and an edit twice as dear,
   at 0.2 µs. *Leaning: yes, with the per-byte loop's codegen looked at
   next, since the C is the same and only clang's choice differs. The
   guide's lesson for Geng programs: a grid written in place is one
   builder with offsets, not a builder of builders.*

## VA44 · Gilbert's answers to §VA43.4: D1016, H4 in the probe (2026-10-29)

Gilbert took all three of §VA43.4's leanings.

1. **B1 is closed by D1016** (`m4-own.md` §OW37).
   - `tr_fill` and `tr_copy_within` keep their element twice, and
     `moveWithin` keeps what its body keeps.
   - So `Array.repeat`, `Builder.fill`, `copyWithin` and `moveWithin` are
     refused at an affine element.
   - Run first on every backend: JavaScript printed `7 7 7` as native did,
     and only the BEAM, whose builders are persistent, printed `7 0 0`.
   - `corpus/own/fill-rows` holds it, and `docs/user/affine.md` lists the
     four functions.
   - The probe as it was is refused for its `fill`, its `moveWithin`s and
     the `swap`s through D913's hole rows.
2. **`probe-fixes.patch` was not needed.** H4 replaces both functions it
   fixed.
3. **H4 is in the probe** (visiterm, its `phase1-core.md` §22). It is
   `va43/h4-flat-screen.patch`, with the row builders' leftover helpers
   (`blankRow`, `holeRow`, `reach`, `reached`, `cleared`, `withExtentOf`,
   `setExtent`, `downTo`) taken out and the module's comment written for
   the flat screen. It builds under D1016, and its output on the fourteen
   inputs is the surveyed H4 build's. The thirteen inputs' times are
   §VA43.3's.

**The per-byte loop.** H4's loop runs 46 instructions a byte where the
probe's ran 40, from the same C.
- *C1* writes it with one counter, the column, and reads the byte at a
  fixed offset from it (`bench/compare/va44/one-counter.patch`). That is
  2.2% fewer instructions on `light_cells`, 1.8% on `ls`, and 1.1–1.4% more
  on the scrolls. It was not taken.
- What remains is `Builder.set`'s index check. In the probe's loop clang
  made it a branch on the sign and a compare. In the flat screen's it makes
  it seven instructions with no branch (`setns`, `setl`, `and`, `cmp`).
- The fix belongs in `core`'s `Builder.set`, an unsigned compare of the
  wrapped index, or in the C backend. Either reaches every builder write,
  so it is registered, not built.

**Where it ends.** All thirteen of D902's inputs meet the budget.
`vte-scrolling`, over it since §VA14, is 39–42 ms against 42.
`bottom_region` is 28–29 against 37.
