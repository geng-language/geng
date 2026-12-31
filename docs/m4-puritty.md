# M4 · The native application, puritty: what it asks of Geng

*puritty was called visiterm until 2026-11-07; commit messages and older
references use that name, and `git log --follow` finds this file under its
old name, `docs/m4-visiterm.md`.*

*The ownership mark is written `taken` here; it was `moved` until 2026-11-07
(Dnene18, `open-items.md`), and commit messages before then use that word.*

Status: **§VA2 to §VA6 built 2026-10-23; §VA7 surveyed 2026-10-24 (G7), and Gilbert's choice of A and D built the same day (§VA7.7); §VA8, the core's throughput budget, measured the same day, which ends puritty's phase 0; §VA9, phase 1's survey, the same day: no immutable grid meets the budget, and `Array.Builder`, which halves it, is not sound on a stale read (§VA9.2); Gilbert took every leaning (§VA9.4), and D903 makes the builder a persistent array (§VA10), built the same day; D904 and D905, a run written in one call and `core`'s one-call builders and encoder, the same day (§VA11); D906, `Unicode.Grapheme` exposed with a state that is one `Int`, the same day (§VA13); D907's measurement of the builder probe on 2026-10-25 (§VA14): one input of thirteen meets the budget, and a cell's handle is where `ls`'s time goes; §VA14.1's first item surveyed in `m4-unique.md` (2026-10-25), and done another way by `m4-own.md` §OW35 (2026-10-26); §VA15, where puritty's core spends its time on that runtime, surveyed 2026-10-26, with five questions for Gilbert; §VA16 his answers built the same day (D978–D983): the screen's ring holds recent scrollback, six inputs of thirteen meet the budget, and in-place updates of affine records surveyed, with two questions; §VA17 his answers: `Core.Pass.InPlace` writes 80 of the probe's 84 updates of affine records in place (D984–D988), and eight inputs of thirteen meet the budget; §VA18 D14's tail calls made `musttail` calls under clang (D989), and ten inputs of thirteen meet it; §VA19, the three scrolls still over, surveyed, with two changes to the probe and three questions; §VA20 his answers: the two changes and `Builder.rotate` (D990–D992), and eleven inputs of thirteen meet the budget; §VA56, what phase 2's survey asks of Geng, 2026-10-30; §VA57, Gilbert put a pty in `os` (D1024); §VA58, `Builder.repeat` for puritty's resize, built 2026-11-01 (D1025).** puritty is D797's difficult native
application (D888): a terminal emulator Gilbert will use every day, Linux
first, written in Geng for the native target. It is used on Gilbert's Linux
Mint machine first; RHEL8 is platform 2, which it must also run on (D889).
Its design and its plan live in its own repository and are not repeated here:

- `~/prj/puritty/docs/synthesis.md`: the language-neutral design, from five
  reference terminals;
- `~/prj/puritty/docs/geng-plan.md`: the Linux product in Geng, its phases,
  the probes that measured where Geng stood on 2026-10-23, and Gilbert's
  answers. Its G numbers are the changes to Geng it proposes.

This document is the Geng side: each change the application asks of the
language, the compiler, the runtime or a first-party package, surveyed and
built here like any other Geng work, with its decisions. The register's
"The native application: puritty" section under M4 tracks what is open. As
with the other surveys, a section stays as written when the work lands below
it.

Governing decisions: **D797** (a difficult native application after
refinement types), **D888** (it is puritty; its documents stay with it, its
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
size), **D901** (puritty keeps cold scrollback as joined pages), **D902**
(puritty's core is at least as fast as Alacritty's, headless), **D903** (an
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
shows; `~/prj/puritty/probes/rhel8/inspect.sh` asks a real host.

---

## VA2 · A package names the C libraries it links (D890, D891)

### VA2.1 · What was measured first

The probe's package (`~/prj/puritty/probes/geng/c-call`) has one `c` row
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
libraries named the same way; puritty's C that executes its display lists is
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
  is not built: a later section, in puritty's platform-2 phase.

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
`erlang:monotonic_time(nanosecond)`, answering nanoseconds. puritty is that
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
puritty computes from the clock. A second, finer clock is a separate row if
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

puritty must close its shells in order on `SIGTERM` and `SIGHUP` (G2), and a
native program could not take a signal at all: the runtime handled `SIGSEGV`
and `SIGBUS` for the stack's guard, and every other signal ended the program
with no release handler run. The plan's proposal was a row that blocks the
signal and reads it from a `signalfd` in the scheduler's `poll`.

`~/prj/puritty/probes/geng/signal` is that row and nothing else:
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
  `Os.Process` already gave it (D531); puritty's PTY spawn, which is its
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
  make its threads so. Whether any library puritty links makes threads of
  its own is not yet looked at, and is puritty's to check.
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

`~/prj/puritty/probes/geng/answer` is that pattern: a hundred rows each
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
  fifty races whose fifty losers' answers are refused, each loser holding its
  answer until its race is won (one that only slept 300 ms could send before
  the loop had closed its post, or not run in time to be counted, on a loaded
  machine: 12 of 24 runs short at 40% of a CPU, and 0 of 48 now); a hundred
  thousand messages from one thread into a `Source`, in order; and a thread
  from `geng_thread_start` blocking `SIGTERM` and `SIGUSR1` but not `SIGSEGV`.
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

## VA7 · GC pauses on a heap like puritty's (G7)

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
puritty's soak tests will watch pauses.

**The probe**, `~/prj/puritty/probes/geng/gcpause`, is the grid probe's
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
  D705 working as designed; puritty should use the ring.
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

- **puritty's real heap**: style tables, the glyph cache's keys, the display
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

**puritty's own data**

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
  either, and binary `Bytes`, which puritty's cells and runs will be, cannot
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

**Recommendation**: A for puritty, which is a design choice its plan already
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

**D901: puritty keeps cold scrollback as pages joined into one `Bytes` of
text and one of attribute runs** (§VA7.6's A), and the page, not the row, is
the unit of cold storage; the screen and the page being filled stay `Array
Int` rows. It is puritty's decision, recorded here because Geng's pause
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

puritty's phase 0 ends with a budget for its core, set from the reference
terminals on the same inputs. The measurements are puritty's
(`geng-plan.md` §1.2, `probes/throughput/`, 2026-10-24) and are not repeated
here beyond what Geng needs from them.

**D902: headless, puritty's core takes each input at least as fast as
Alacritty's core does with its default 10,000 lines of scrollback, while
keeping puritty's own 100,000 lines a pane** (`geng-plan.md` §1.3, with the
table of thirteen inputs). Alacritty is the fastest of four terminals in a
window, on every input; its core takes §1's `ls` workload, 24.3 MB, in
195 ms, against a floor of about 170 ms that a shell's pty sets by itself
(the line discipline's newline handling, in the writer's `write`), so a
slower core would be what the user waits for. Ghostty's core is faster on
most inputs (84 ms on `ls`) and is kept as the reference, not the bar. It is
puritty's decision, recorded here because phase 1's exit holds Geng code to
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
development moved; puritty `geng-plan.md` §1.4, `phase1-core.md` §10), D902's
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

puritty's phase 1, the headless core, began as a survey
(`~/prj/puritty/docs/phase1-core.md`): two probe cores that do what D902's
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
  state machine puritty needs and exposes only the `String` functions over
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

`~/prj/puritty/probes/geng/builder-stale/case/` is a corpus case for it,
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
  Sound, and puritty's screen has no in-place buffer.

*Leaning: A now, with the corpus case; C registered as what would make a
builder's write cost what a C store does.*

### VA9.3 · For Gilbert, from the survey

1. §VA9.2's options. *Leaning A.*
2. **G4 is `Array.Builder`**: no new type, the builder made sound and given a
   write of a run, a fill and a block move, each one call (one handle).
   *Leaning: yes, before puritty's core is written on it.*
3. **`core`'s element-at-a-time builders and the missing encoder**
   (§VA9.1) are `core` work with no language question; *leaning: do them
   with 2.*
4. **Expose `Unicode.Grapheme`**. *Leaning: yes; one copy of UAX #29.*
5. puritty's own: D902 stays the bar until 1–3 are built and the builder
   probe is measured again (`phase1-core.md` §8).

### VA9.4 · Gilbert's answers (2026-10-24)

Gilbert took every leaning, A first:

- **D903: the stale read is fixed by §VA9.2's A**, the old handle made the
  record of what the write replaced. Built in §VA10, which measures what it
  costs; the leaning's "one more store a write and nothing else" was not
  what it cost.
- **D904: G4 is `Array.Builder`.** No new type: the builder, sound by D903,
  is given a write of a run, a fill and a block move, each one call and one
  handle. Before puritty's core is written on it.
- **D905: `core`'s `repeat`, `initialize` and `flatten` stop pushing an
  element at a time, and `core` gains an encoder from code points to UTF-8
  `Bytes` in one call**, with D904.
- **D906: `core` exposes `Unicode.Grapheme`**, the streaming UAX #29 state
  machine, so that there is one copy of the rules, on the version `core`
  pins.
- **D907: D902 stays the bar** until D903 to D905 are built and the builder
  probe is measured again; it is not relaxed now.

puritty's fifth question, its cell wider than Geng's 32-bit `Int`, is
puritty's: decided in the core's design by measurement, between `Int64`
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
is always live, keep alive the value its write replaced; on puritty's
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
| puritty's builder probe, `ls` | 260–275 ms | 323–340 ms |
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

**`Array.get` and `Array.set` are left as they were.** They had the same
two compares, and were tried two ways against the gates.
- *SF's shape written straight in*, each side ending in its own `Nothing`
  or `Just`: `Maybe` came back into nine programs' emitted code
  (`core-golden`'s and `beam`'s link checks counted one more data type in
  `closure-in-tail-loop`, `derive-implicit`, `eq-at-a-primitive`,
  `grapheme-api`, `graphemes`, `inspect-nonprintable`, `nested-type-eq`,
  `nested-type-long` and `task-combinators`). D998 relies on `get` ending in
  one test with two leaves, which the case pass pushes a caller's match
  into; with four leaves it did not, and the caller built a `Just` it
  matched at once.
- *An index or `-1` first, then one `at < 0` test*, as `Builder` does, with
  or without a helper: `Maybe` stays gone, but `get` is 7 Core nodes larger
  once inlined, and the inline pass (`GENG_INLINE_REPORT`, a limit of 24
  nodes) stops inlining `Array.popFirst` (28 nodes), one binding more in
  fifteen programs' emitted code. Callers already over the limit grow too
  (`Math.Fdlibm.intAt` 27 → 34, `String.Ryu.at` 27 → 34).

Nothing measured `Array.get`'s check as costing time, and this is a
measured cost, so it was not taken; it is registered.

- **D1017 · A builder's index that may count back from the end is tested
  on its sign first.** `Array.Builder`'s `actualIndex`, which `get`, `set`,
  `update` and `swap` share, tests `index < 0` first and then makes the one
  compare that side needs, answering an index or `-1`; the callers' one
  `at < 0` test is as it was. Nothing a caller sees changes.

**What the gates re-record.** `corpus/refine/core` gains `actualIndex`'s
two new branches' goals, both proved, and its later lines move.
`core-golden`'s Core moves in the two cases that reach the builder's index
(`builder-runs`, `partial-application-holds-a-call`); no link golden moves.

## VA46 · H3 surveyed: what keeping scrollback costs, and D901's pages (2026-10-29)

Gilbert asked for H3's survey after D1017. H3 (`m4-puritty-scrolls.md`)
was written against the probe before H4, at 30 cycles a line of
`vte-scrolling`. This measures it again on the probe as it is (puritty
b99e31b, `core` with D1017) and finds that the question is not the one H3
asked.

**The finding.** Every figure of the builder probe (`Hot.geng`) was taken
with `PACK=cells`, its default since it was written (puritty b3513d4): a
page is its rows' cells, 4 bytes each, trimmed to their extents, in one
`Array Int`. D901 decided on pages joined into one `Bytes`
of text and one of attribute runs, about a byte a character, and the probe
does not run that way. In D901's form (`PACK=points`, D905's encoder) the
probe takes 5.6× as long on `vte-scrolling`, 3.5× on `gitlog` and 4.2× on
`ls`. All thirteen inputs meet D902 only with pages that hold 2.3–3.6× the
memory D901 promised.

D901 was made for the collector's pauses, a few large atomic objects in
place of a row each (§VA7.7). A cells page is one atomic `Array Int`, so it
keeps that reason; what it gives up is the memory.

### VA46.1 · How it was measured

The probe's own times (`in N ms`, least to most of three), cycles and
instructions the least of five `perf stat` runs, and the heap the
collector reports at its last full collection (`GENG_GC_PAUSES`, D899).
Each input keeps up to 100,000 lines (390 pages of 256); `gitlog` (542,103
lines) and `ls` (200,000) fill it, and `vte-scrolling` (2,666,667 lines of
one character) fills it many times over.

- `bench/compare/va46/ablate.sh` builds variants that each take out one
  piece of the scrollback's work. Their output is wrong by design; only
  their cost is read.
- `bench/compare/va46/packs.sh` times each `PACK`, builds `onepass` (below)
  and holds its pages to `PACK=points`' with a check build whose summary
  sums every page's bytes: the same on all six inputs it was run on.

### VA46.2 · What the cells pages cost

| ms | `vte-scrolling` | `gitlog` | `ls` |
|---|---:|---:|---:|
| budget (D902) | 42 | 132 | 124 |
| the probe (`PACK=cells`) | 35–36 | 64–68 | 51–53 |
| `nopage`: the oldest rows leave the ring with no page made | 21–22 | 47–48 | 32–33 |
| `nopush`: the page is made and not kept | 30 | 60–62 | 40–42 |
| `whole`: a page is the rows' cells untrimmed, two `appendSlice`s | 220–225 | 103–107 | 59–63 |
| `nokeep`: `SCROLLBACK=0` | 30–31 | 48–49 | 32 |

- **Making cells pages is 24 cycles a line of `vte-scrolling`** (36% of
  its cycles), 120 of `gitlog`'s and 227 of `ls`'s: a `get` of the extent,
  an `appendSlice` and a `pushLast` a row, and two `toArray`s a page.
- **Keeping rows untrimmed is far worse**, 6× on `vte-scrolling`: 644
  bytes a line copied and promoted where a trimmed row of one character is
  4. H3's "rows kept unpacked" is out.
- `nokeep` is slower than `nopage`: with no scrollback, a full-screen
  scroll is not `feedFull`'s path (§VA41).

### VA46.3 · D901's pages

| ms | `vte-scrolling` | `gitlog` | `ls` |
|---|---:|---:|---:|
| cells | 35–36 | 64–68 | 51–53 |
| `points`: D905's `fromCodePoints` over the flattened rows | 199–200 | 230–233 | 216–219 |
| `string`: `String.fromArray`, then `Bytes.fromString` | 235–238 | 323–326 | 304–306 |
| `onepass`: `points`' bytes made in one pass | 77–80 | 107–110 | 89–90 |
| `onepass7`: `onepass` with the run bytes through `fromCodePoints` too | 52–54 | 101–102 | 80–83 |

| heap at the last full collection | `vte-scrolling` | `gitlog` | `ls` |
|---|---:|---:|---:|
| `nopage` (no pages kept) | 8 MB | 26 MB | 24 MB |
| cells | 16 | 85 | 125 |
| `points`, `onepass` | 16 | 48–51 | 52–54 |

So the pages hold 59 MB of `gitlog` and 101 MB of `ls` as cells, and 22–25
and 28–30 MB in D901's form.

- **`onepass`** (`bench/compare/va46/onepass.py`) walks the ring's slots
  as the cells pages do, pushes each cell's code point into one
  `Builder Int` and each row's extent and style runs into another, then
  makes the text with one `fromCodePoints` and the attributes with one
  `Bytes.Encode` of the run bytes. Its pages are `points`' byte for byte,
  and it is 2.4–2.6× faster than `points`. `gitlog` and `ls` meet the budget
  in D901's form; `vte-scrolling` is 77–80 against 42.
- **Where `onepass` spends**, by `geng profile`:
  - On `ls`, about 70 instructions a cell. Building the code point array is
    about 38 (a `get` with its index check, a `pushLast` with its ownership
    test, `textPoint`), and `fromCodePoints` reading it twice is about 29.
    Copying cells costs about 2 cycles a cell.
  - On `vte-scrolling`, 480 of a line's 1,024 instructions are the run
    bytes: an `Encoder` for each byte, `mapHelp`, `Encode.write`.
- **`onepass7`** sends the run bytes through `fromCodePoints` as well,
  masked to 7 bits so that each is one byte (wrong attributes, by design).
  It bounds what writing them straight into bytes would save: 62 cycles a
  line of `vte-scrolling` where `onepass` takes 114 and cells 24, and still
  52–54 ms.

**What Geng lacks for D901's form** is a way to write `Bytes` a piece at a
time. `Bytes.Transient` is `core`'s own, and a public bytes builder over it
is already registered as a candidate (§OW6.6). With one, a page would be
written straight from the screen's cells: each code point as UTF-8 into the
text and each run into the attributes, with no array of code points, no
second pass and no `Encoder` a byte. That removes most of `onepass`' 70
instructions a cell on `ls`. It is not measured; what it would do to
`vte-scrolling`, whose rows are one cell and where a row's fixed cost is
what remains, is the open number.

For scale: Alacritty at 100,000 lines takes 119 ms of `vte-scrolling`,
261 of `gitlog` and 202 of `ls` (`geng-plan.md` §1.4), so `onepass` is
already faster than Alacritty at puritty's own scrollback. D902's bar is
Alacritty at its default 10,000.

### VA46.4 · For Gilbert

1. **D901's pages or cells pages?**
   - *Cells* is what meets the budget today, with room (`vte-scrolling`
     35–36 against 42). It holds 2.3–3.6× the memory: about 100 MB for a
     pane of 100,000 lines of `ls`, against 30.
   - *D901* meets the budget on `gitlog` and `ls` already, with `onepass`
     and no change to Geng. On `vte-scrolling` it is 77–80 ms, and a bytes
     builder is the only measured way to close that gap.

   **Leaning: keep D901, and survey a public bytes builder next**, built
   first as a probe patch to `core` and measured on `vte-scrolling` before
   anything is exposed. It is a general piece (any program making `Bytes`
   a piece at a time), already registered, and §OW6.6's ownership rules
   cover it. If it cannot bring `vte-scrolling` under 42, the choice
   comes back here, with that number.
2. **Packing off the line's path** (H3's second option) moves the work but
   does not shrink it. A burst still has to pack at the rate it scrolls,
   unless another thread does it. Not surveyed. **Leaning: leave it
   registered** until puritty's threads are designed.

## VA47 · Gilbert's answers to §VA46.4, and D901's pages through a byte builder (2026-10-29)

Gilbert took both of §VA46.4's leanings: **D901 stays**, and a way to
write `Bytes` a piece at a time is surveyed next; **packing off the line's
path stays registered** until puritty's threads are designed.

**What was tried first is smaller than a new builder.** Natively a bytes
transient is a `geng_bytes` of fixed length, with no count of what is
written; a growable builder over it, written in Geng, would carry that count
in a value of its own and answer a new one at each push. `Array.Builder`
already grows and writes in place, and an `Array.Builder UInt8` stores a
byte an item natively (`GENG_ELEMENT(I1, int8_t, 0)`; its pushes are
`geng_prim_tr_push_I1`). What it lacks is the step to `Bytes`. So the patch
(`bench/compare/va47/from-uint8s.patch`) adds one function to `core`:

    fromUInt8s : Array UInt8 -> Bytes

a loop over the bytes transient whose indexes the refinement checker
proves, as `fromCodePoints`' are. The probe (`va47/u8.py`, as a patch
`d901-pages.patch`) writes each page's text as UTF-8 and its extents and
style runs straight from the ring's cells into two `Builder UInt8`, then
makes each `Bytes` with one `fromUInt8s`. No array of code points, no
second pass, no `Encoder` a byte.

### VA47.1 · What it measures

`bench/compare/va47/va47.toml` has `PACK=points` as its base, with a check
build that sums every joined page's bytes (`joined-pages.patch`), so `u8`
is held to D901's pages byte for byte: the same on all fourteen inputs.
`va47-cells.toml` is the probe as it is, timed in the same session.

| ms | budget | cells | `points` | `u8` |
|---|---:|---:|---:|---:|
| `vte-scrolling` | 42 | 37–39 | 201–204 | **42–43** |
| `vte-scrolling_fullscreen` | 45 | 19–20 | 76–80 | 23–25 |
| `gitlog` | 132 | 72–74 | 235–243 | 86–88 |
| `ls` | 124 | 56–58 | 220–223 | 71–73 |
| the other ten | | | | as cells, ±0.0% instructions |

- `vte-scrolling` is 518 instructions a line where cells is 429 and
  `points` 2,182. **It is at the budget, not under it**: the probe's own
  timer says 38–40 ms, the whole run 42–43.
- The heap at the last full collection is D901's: 43 MB for `gitlog` and 50
  MB for `ls`, against 85 and 125 as cells (§VA46.3).
- **What is left over cells**, 25 M cycles of `vte-scrolling` (9.5 a line):
  - **`fromUInt8s`' loop**, 4.5 instructions a byte by `geng profile`. A
    build whose `fromUInt8s` allocates the bytes and writes none
    (`core-nocopy`, wrong output by design) runs 14.6 M cycles fewer on
    `vte-scrolling` (5.5 a line, about 2.8 ms), 12 M on `ls`, and level on
    `gitlog`. That bounds `fromUInt8s` as a primitive, which natively is
    one `memcpy`.
  - The rest is the cell walk: a `get` of the extent and of the cell, and
    four pushes a one-cell row (a byte of text, the extent, a run's style
    and count), each with its ownership test.

### VA47.2 · For Gilbert

1. **`Bytes.fromUInt8s` in `core`, as a primitive.** It is one function,
   general (any program that makes `Bytes` a piece at a time, with the
   builder it already has), and it covers what §OW6.6 registered a bytes
   builder for. As a primitive, a copy natively, a `Uint8Array` on node
   and `list_to_binary` on the BEAM, it takes back the 2.8 ms that leave
   `vte-scrolling` at the budget. Written in Geng over the transient, as
   surveyed, it works on every backend with no new row but costs that loop.
   **Leaning: the primitive**, with a D number, a corpus case on every
   backend and its row in each kernel. A new `Bytes.Builder` type is not
   needed for this, and is not proposed.
2. **Its name.** `fromUInt8s` pairs with `fromCodePoints` and names its
   element; `fromArray` is shorter and reads as `Array.Builder`'s
   `fromArray`. **Leaning: `fromUInt8s`.**
3. **The probe** (puritty §23) makes D901's pages this way by default,
   and `PACK=cells` stays as an option for measuring. **Leaning: yes**,
   once the primitive is built, so that the budget figures are taken in
   D901's form from then on.

## VA48 · D1018 built: `Bytes.fromUInt8s`, and the probe pages in D901's form (2026-10-29)

Gilbert took all three of §VA47.2's leanings: the primitive, the name
`fromUInt8s`, and the probe paging in D901's form by default.

- **D1018 · `core` gains `Bytes.fromUInt8s : Array UInt8 -> Bytes`, the
  primitive `bytes_from_array`, typed again.** D233 retired the code and
  kept it (128), so no wire code moves and `Core.Prim` stays 198
  primitives; three of the bytes group stay retired. With `Array.Builder
  UInt8`, which writes a byte an item in place natively, it is how a
  program makes `Bytes` a piece at a time, and it stands in for the bytes
  builder §OW6.6 registered.
  - **Natively** one `memcpy` from the array's items into a new atomic
    `geng_bytes` (`geng_prim.h`). The type says the items are a byte each.
  - **On node** a `Uint8Array` filled from the array or the `_Slice` it is
    (`_BytesPrim_fromArray`, emitted with the bytes group's helpers and
    reading both forms itself, since a program reaching it need not have
    the array helpers).
  - **On the BEAM** `list_to_binary` of `arr_to_list`, a tuple's or a
    tree's.
  - Its arguments are borrowed, as every `bytes_` primitive's are, and an
    `Array UInt8` holds nothing affine.

**What holds it.**
- `corpus/accept/prim-coverage` calls it, from a literal, a builder's array
  and an empty one, so every target reaches it: it passes on all eleven
  that run the case, `geng-c` under UBSan and `geng-c-gc` under the
  collector's stress among them.
- `harness/beam-prim-diff/gen.js` gives it seven rows, the empty array, 0,
  255 and one of seventy values among them, which `check.c` (narrowing the
  row's `Int` array to bytes first) and `check.erl` hold the C and the
  Erlang to; `geng_prim_rules.erl` adds three rows, a builder's array of
  200 (a tree on the BEAM) among them.
- `core`'s suite gains three tests (995, `suites.py`): against
  `Bytes.Encode` a byte at a time, of a builder's array and a slice of one,
  and at the edges. They pass on node, the BEAM and natively.
- The compiler's `PrimSpec` names it typed and the other three retired.

**The probe** (puritty §23) writes D901's pages by default: `pageOut`
writes each page's text as UTF-8, and each row's extent and style runs,
straight from the ring's cells into two `Builder UInt8` (`va47/u8.py`), and
`PACK=cells` stays for measuring. Its pages are `PACK=points`' byte for
byte on the six inputs §VA46 checked.

`bench/compare/va48/va48.toml`, the probe against `fromUInt8s` as §VA47's
Geng loop (`geng-loop.patch`), every output the same:

| ms | budget | cells (§VA47) | loop | **D1018** |
|---|---:|---:|---:|---:|
| `vte-scrolling` | 42 | 37–39 | 41–43 | **39–41** |
| `vte-scrolling_fullscreen` | 45 | 19–20 | 23–25 | 22–24 |
| `gitlog` | 132 | 72–74 | 84–89 | 81–86 |
| `ls` | 124 | 56–58 | 71–73 | 68–70 |
| the other ten | | | as D1018 | as cells |

- **All thirteen of D902's inputs meet the budget with D901's pages**, at
  D901's memory (§VA47.1: 43 and 50 MB for `gitlog` and `ls` against 85 and
  125 as cells). `vte-scrolling` is 499 instructions a line, 1–3 ms under.
- The primitive is 3.8–5.0% fewer instructions than the loop on every input
  that pages.

**What the gates re-record.** `core-golden`'s `prim-coverage` (its Core
and its link, which `beam.py`'s link check reads too) and the dependency
hashes `core` moves; `corpus/refine/core`, whose lines past `fromUInt8s`
move; `harness/wire`'s two reports; `suites.py`'s count for `core` (995);
and `beam.py`'s count of dead clauses `dialyzer` finds in `prim-coverage`,
12 where it was 11: the new row (`Case.geng:315`) reaches one more of
D449's kind, the catch-all clause after a flat `Dict` node.

## VA49 · D1019: `inplace`'s hoist and a `let`'s own bindings; puritty's core begun (2026-10-29)

puritty's phase 1 core is begun (puritty `docs/vt-core.md`): a package,
`vt/`, built from the builder probe, with a whole parser, modes, replies and
D901's pages, and held from its first day to libghostty-vt on a replay
corpus. Building it found one defect in the fork.

**What failed.** The core's dump maps a closure over the scrollback's rows
that calls `phys t.screen y`, `t` the term the closure captures. Inlined,
that is one `let` whose first binding is `t.screen` and whose second reads
`turn` from the first:

```
\y -> … let $n54 = t.screen
            $n55 = $n54.turn
        in …
```

`Core.Pass.InPlace`'s hoist (D986) makes a closure's read of a number from
an affine record it captures when the closure is made. It gathered
`$n54.turn` from the `let`'s values and dropped only what the `let`'s
*body* read of the `let`'s own names, so the read was made outside the
closure, naming `$n54`, which is bound only inside it. The C backend
refused the program: "the local `$n54` is not in scope". Without `inplace`, or without the
`inline` or `float` passes that make the `let`, the program builds.

- **D1019 · A `let`'s names screen what its values read as well as what its
  body reads** (`InPlace.hs`, `hoist`'s `ELet` case). A binding's value may
  read the bindings before it in the same `let`, so a read rooted at any of
  the `let`'s names stays where it is. It is the conservative fix: a value
  that reads an outer local of the same name as a later binding is not
  hoisted either, which costs a record a copy at most.

**What holds it.** `corpus/accept/inplace-hoist-let`, two rows, the shape
above in forty lines, which failed to build on `geng-c` before the fix and
answers on every target after it.

**What the gates re-record.** Only the new case: its Core, passed Core,
mono Core and link under `harness/core-golden/`, its name in
`mono/deps.sha256`, and one module more in `harness/wire`'s two reports. No
other case's Core moved, so no program in the corpus had a read the fix now
keeps inside its `let`. All sixteen gates pass.

## VA50 · A hot path's speed turned on clang inlining a function called once (2026-10-29)

puritty's core now runs esctest2 headless (puritty `vt-core.md` §VC10).
The replies that took — DECRQCRA, CSI 18 t, DECSCUSR's report, XTSAVE —
and three more fields in the core's `Term` are each off the hot path and
each free alone, and together they took `cup` from 49–54 ms to 56–58
against its budget of 56: 3% more instructions and an IPC of 5.5 where it
was 5.9, 15 cycles more for each of its two million CSI sequences. Nothing
in Geng's output moved but its size: the in-place report has the same
updates in place and no new copy.

**What it was.** `Vt.dispatch`, a CSI's action, is 602 Core nodes, far
over the Inline pass's limit of 24, and is called from one place, the
parser's `csi` loop. clang inlined it there anyway, by the bonus LLVM's
inliner gives a static function with a single caller (15,000 against its
cost). The whole of it had grown to about 19,000, and past the bonus it is
an out-of-line call for every sequence, with `csi`'s live values saved
around it. Splitting a smaller part off did not help: clang inlines that
part back into its one caller first, and the joined function is over again
(`-Rpass-missed=inline` on the build's `compile.sh`, D1002, says so at each
step). Raising clang's threshold for a cold call site changed nothing.

**What puritty did.** `dispatch` takes SGR and CUP itself and hands the
rest to `dispatchRest`, called from two places, so clang never treats it as
called once and keeps it out of line while `dispatch` stays small and
inlined. Instructions are level or fewer on all thirteen inputs and the
times are §VC7's again.

**What it says about Geng.** A program's speed on its hottest path depended
on a heuristic of the C compiler that the program cannot see, that Geng has
no word for, and that a change elsewhere in the same function moved. The
Inline pass's account (`inline.tsv`, D1005) says why Geng left a call; it
does not say what clang then did with it. Nothing is changed here, and it is
registered (`open-items.md`).

## VA51 · G9: the fuzzer, and `bytes_from` built for it (D1020) (2026-10-29)

puritty's core is fuzzed (puritty `vt-core.md` §VC11), as G9 planned: the
core built as a `runtime = "host"` library, one export, `Fuzz.dump : Int ->
Int -> Int -> Bytes -> String`, and libFuzzer in C calling it.

**What Geng lacked.** §VA9.1 said the embed ABI's layer 0 had `bytes_from`.
It had the name, in D628's reserved list, and `ffi.md` F5 specifies it, but
no header declared it and no runtime defined it, so a host could make a
`String`, which must be UTF-8, and no `Bytes`. D1020 builds it
(`m3-embed.md` §EM22): `Bytes` is the runtime's handle type 2, beside
`String`'s 1, and `<lib>_bytes_from` copies the host's bytes in.

**What else it took, all puritty's side.** `geng make` compiles a library's
C with no flags of the host's, and keeps no `compile.sh` for a library as
it does for a program (D1002), so the fuzzer's build compiles the kept
directory's C again with `-fsanitize=fuzzer-no-link` into one program,
Boehm's object as the build made it. The library loads in no Python here:
it needs the glibc of devbox's clang, which neither the system's Python nor
devbox's own has (§EM20 met the same), so the minimizer is C too.

**What it found.** One defect of the core's, in its first minute, a byte
cut between reads: a row cleared by its extent alone keeps its old cells
past the extent, and `splitWide` read one there as a wide character's
spacer and blanked the cell before it in the old style. Nothing in Geng.


## VA52 · `FloatIn` and a builder reached through a local the inliner made (D1021) (2026-10-29)

puritty's fuzzer ran two hours on eight jobs (puritty `vt-core.md`
§VC11): 1.8 million inputs, five splits and a time limit, all the core's.
The fix of one of them met a miscompile.

**What the core did.** `printUnicode`, the core's fast path for UTF-8, cut
a wide character the cursor stood on before its run wrote anything, so a
combining mark, which stops the run at once, found the character's head
gone. The fix reads the cell under the cursor first and cuts the head only
once the run has written:

```
first = Maybe.withDefault 0 (Builder.get (o + t.x) s.cells)
r     = decodeRun ... (reachAt o ext t.x s.cells)
in if r.next == i then ... else (... uses first ...)
```

**What `FloatIn` did with it.** `first` is read only in the `else`, so the
pass moved it there, past `decodeRun`, which writes `s.cells` in place, and
`first` read the run's character: `run-over-wide-tail` lost the head the
read was there to cut. D976's rule refuses to move a binding that names an
affine local a later binding or the body names, and both name `s`. But the
inliner had expanded `Builder.get` and bound its builder argument to a
local, `$n0 = access .cells s`, as it binds every argument that is not
atomic (a variable, a literal, a constructor without fields; `bindAll`);
`first` then named `$n0`, and the write named `s`. The rule compared names.
The name is not special: neither the pass nor the checker treats a `$` name
apart, and any second name would have hidden the write. Nor is the shape
rare: any inlined reader of a builder handed a field makes it. D976's case,
`passes-order`, names its builder by a local, which the inliner
substitutes, so it could not make the alias; the oracle's corpus had no
builder in a field, and `run.py`'s no read in one branch past a write.
`accept/float-in-field` is the shape in twenty lines: `99` natively, on
`geng-c` and `geng-c-gc`, where `2` is right.

**D1021 · `FloatIn` compares what names alias, not the names.** For each
local in scope that can hold an affine value, the pass keeps the locals it
may share one with: a `let`'s binding with every such local its right-hand
side reads (a field of one, a call on one), and a pattern's binder with
those its scrutinee reads, transitively. A binding moves only if what it
reads and what the code it would cross reads share none, its own name left
out of the second, since it is read where it moves to. It is a superset: a
binding that reads only a builder's length is taken as sharing the builder.

**What it cost.** Nothing measured: `core-golden`'s pinned Core moved
nowhere but the new case's. A first cut that counted the binding's own name
moved the Core of `Json.Value` and of protobuf's `Decode`; the census showed
`Json.Value.run`'s `more = Builder.pushLast v elements` kept out of the
branch that reads it, which is how the own name was found. puritty's core is at the same instructions (§VC11).

**What the ownership oracle says.** `own.py` runs the checker over the
passes' Core (D976), and it refuses this program with or without the fix,
and with `inline` alone: the checker counts `$n0 = s.cells` as taking the
field, as it does in source, where binding a builder to a name is a take.
So the ownership corpus cannot hold the case; `run.py` does, on every
target. The register has the choice, the inliner's or the checker's.


## VA53 · The inliner substitutes a field of a local (D1022) (2026-10-30)

§VA52 left a choice: the inliner's `$n0 = access .cells s`, which the
ownership checker counts as a take of the field and so refuses the program
`accept/float-in-field` holds, is either not made, or the checker reads a
binding of a field that only reads follow as a borrow. The first was
measured.

**D1022 · `bindAll` substitutes a field of a local, or a field of one of
its fields, at each use, as it substitutes the local.** An argument such as
`s.cells` or `s.a.cells` is no longer bound to a local of its own, so it
makes no second name for what the field holds. `fieldOfLocal` in
`Core/Pass/Inline.hs`. D1021 stays: a local bound to a call on a local, and
a pattern's binder, still alias.

**What it moved.** No Core before the passes. After them, the case's own
module in 66 cases, and `Harness.Runner`, which every case links: 172 of
`core-golden`'s 212 items, re-pinned. The change in each is the one in
`accessor-through-shape-copy`: `let $n0 = access .name f in prim str_eq
$n0 "b"` is `prim str_eq (access .name f) "b"`; where the argument was read
more than once, the access is now at each read. `wire`'s census has 1,332
fewer `var` and 1,326 fewer `let` nodes after the passes, 1,732 more
`access`. `beam`'s link differs from the compiler's in five pins
(`derive-implicit`, `derive-parameterized`, `eq-at-a-record`,
`evaluation-order-as-written`, `record-witness-per-copy`), re-pinned with
the rest.

**What it cost, natively.** The 55 changed cases that build natively
(eleven more are node's or FFI's, and do not), instructions by `perf stat`:
53 within ±0.25%; `gc-leftover-words` −2.2% and
`remembered-pinned-copies` +3.2%, each within the collector's run-to-run
spread, three runs under each compiler overlapping. 52 of the 55 binaries
are smaller, by up to 0.33%; `record-witness-deep` is 0.53% larger.
puritty's core, its thirteen bench inputs: 0.0 to −0.7% instructions
(`vte-scrolling` 1,400 M to 1,390 M), the binary 240 bytes smaller, the
125 replay cases passing.

**What the oracle says now.** `own.py` accepts the shape, so the ownership
corpus holds it: `corpus/own/passes-field`, `readThenWrite` from
`accept/float-in-field` checked over the passes' Core, its builder proved
`taken` and the write in place. All sixteen gates pass.


## VA54 · A top-level value of literals is computed on first use, in a loop too (2026-10-30)

puritty's core packs the oldest scrollback into pages (`vt-core.md`
§VC6), a loop over every cell that leaves the screen. Its fifth sample of
the differential fuzzer (§VC19) needed a cell's protection kept there, and
the loop's commonest case became one test, a plain cell found by a mask of
four constants:

```
packSpecial : Int64
packSpecial =
    Bitwise.or 0xE00000 (Bitwise.or bgBit protectBit)
```

`bgBit` and `protectBit` are top-level literals. Written so, the core took
331 M more instructions on `gitlog` (3,441 M against 3,109 M), 365 M more
on `ls`, 133 M more on `vte-scrolling_fullscreen`, than with the same mask
written `0x3E00000`. Nothing else differed between the two builds.

**What the C is.** The inliner replaces a top-level binding that is a
literal by the literal, and folds a primitive of two literals into its
answer, for `+`, `-`, `*`, negation, `==` and `<`
(`Core/Pass/Inline.hs`, `fold`). `Bitwise.or` is `IOr`, which `fold` does
not compute, so `packSpecial`'s optimized body stays a primitive call, not
a literal, and the backend makes it what it makes any top-level value it
computes: a `geng_done_…` flag, a `geng_slot_…` and a function that fills
the slot the first time. clang inlines that function into `packRows`,
where `packCells` is inlined too, and shrinks the slot to a byte, since it
holds 0 or the one value; `packRows` is five bytes larger.

**Where the instructions go.** callgrind on `ls`: `packRows`'s own
instructions are 287 M with the literal and 653 M without, over 21.4 M
cells, about 17 a cell. 128 M of them it puts on `packSpecial`'s line, six
a cell; the rest it puts on no line of the source. Which instructions the
flag's branch made clang keep in the loop was not looked into.

**What puritty did.** Writes the literal, with a comment naming the bits
it is made of. Its core has ten other top-level values the backend computes
on first use; nine are records, arrays and dictionaries, which have to be,
and `highMask = Bitwise.complement 0xFFFFFFFF` is read in three places, none
of them a loop measured here.

**What it says about Geng.** A constant a program names, to say what its
bits are, costs a test on every read when it is made of operators `fold`
does not compute, and in a loop much more than a test. `fold` computing the
bitwise primitives and the shifts of two literals would make `packSpecial`
a literal, since the inliner's constants are read from the optimized bodies
(`constantOf`). It is registered (`open-items.md`).


## VA55 · The inliner folds the bitwise primitives and the shifts (D1023) (2026-10-30)

§VA54 registered the fix; it is built.

**D1023 · `fold` computes `and`, `or`, `xor`, `not`, `shl`, `shr` and `ushr`
of literals at each of the four widths**, in two's complement at the
literal's own width, as every backend computes them (`Core/Pass/Inline.hs`,
`fold`, `logical` and `shifted`). A shift is computed only when its count is
in `[0, width)`, the raw primitive's precondition (A4); `Bitwise` clamps a
count to it in Geng before it calls one, so a count outside it is never
reached and the call is left as it is. `ushr` of a signed value shifts its
unsigned reading, so `ushr 1 -32` at `Int` is `2147483632` and an `Int`
(A10). Since the inliner's constants are read from the optimized bodies
(`constantOf`), a top-level value that folds to a literal is that literal at
every use: §VA54's `packSpecial` is `65011712i64` in the Core after the
passes, and the program has no `geng_done_…` for it.

**The case.** `accept/bitwise-fold-literals`: every argument a literal, the
opposite of `bitwise-primitives` and `shift-count-saturates`, which keep
theirs from folding; thirty rows over the four widths, with a left shift into
and past the sign bit, logical and arithmetic right shifts of negative
values, unsigned complements, the counts A4 clamps, and the two masks of
§VA54. Its expected output was computed apart from Geng, in Python's
arbitrary-precision integers wrapped to each width, and every Geng target
prints it, `geng-hs-nopasses` (which folds nothing) and `--optimize` on
`geng-c` among them. Its pinned Core after the passes holds no bitwise
primitive.

**What it moved.** `core-golden`: the new case, and two cases' Core after
the passes and monomorphized, re-pinned: `bitwise-primitives`, whose rows
are literals, now has each answer in place of its primitive, and
`sized-integer-widths` has `1 << 63` as `-9223372036854775808i64`, whose
sign test then folds too. `wire`'s census: the new module, and 15 fewer
`prim` nodes after the passes over the corpus. All sixteen gates pass
(`fmt-fuzz` not run: no syntax changed).

**What it did for puritty.** Its core built with the `Bitwise.or` form of
`packSpecial` is at the literal's instructions on all thirteen bench inputs
(`gitlog` 3,107 M against 3,109 M, where §VA54 measured 3,441 M), each dump
the same, and the core writes the mask so again (puritty `vt-core.md`
§VC19). `highMask = Bitwise.complement 0xFFFFFFFF` folds too.

---

## VA56 · What phase 2's survey asks of Geng (2026-10-30)

puritty's phase 2, a window on X11, began as a survey the same day
(`~/prj/puritty/docs/phase2-window.md`). What it measured of Geng:

- **The renderer reads the core's screen and keeps its own copy.** The
  screen is one `Array.Builder` written in place and used once (D963), so a
  renderer cannot keep last frame's handle; it diffs the screen against a
  shadow of what it drew, about 80 µs a frame when every one of 8,000 cells
  changed, and finds scrolls by hashing rows, since the core's ring slots
  are not a row's identity once a region is settled. The core records no
  damage. Nothing in Geng changes.
- **A pty fits the one loop** with no new runtime: `posix_spawnp` with
  `POSIX_SPAWN_SETSID` and the slave as fd 0, the master read through
  `geng_io_wait`. `cat` of `ls` through the pty into the core takes
  150–161 ms on a loaded machine, against Alacritty's 236–268 in a window.
  Where it lives, `os` or puritty, is a question for Gilbert (register,
  "A pty").
- **C rows built against devbox's libxcb, xcb-render-util, FreeType and
  fontconfig** through `[native] pkg-config` (D890) with no flags by hand.
- **Two ownership shapes a renderer writes first were refused** though they
  only read: a field bound to a local and read again, and a reading lambda
  handed to `Array.initialize`. Registered; neither blocks.

---

## VA57 · Gilbert's answer: a pty in `os` (D1024) (2026-10-30)

Gilbert took §VA56's leaning, with puritty's other two (its
`phase2-window.md` §10).

**D1024 · A program can be started on a pty by `os`.** `Os.Process` gains
a terminal `Connection` of a given size: the child starts as every child
does (`pidfd_spawn`, or `posix_spawn` and `pidfd_open`; an empty signal
mask, D531, D774), in a session of its own (`POSIX_SPAWN_SETSID`) with the
pty's slave opened as its descriptors 0, 1 and 2, which makes it the
child's controlling terminal. The parent gets the master as a handle that
reads and writes as a pipe's does, waiting in the scheduler's `poll`, and a
resize (`TIOCSWINSZ`). puritty has no `pty` package (its `geng-plan.md`
§5). Not built yet: it starts as a design section in `m3-os.md`, with the
API, the end of the output (a master reads `EIO` once every slave is
closed), and what `node` and the BEAM do, which have no pty.

## VA58 · `Builder.repeat` (D1025) (2026-11-01)

puritty's core makes its screen's ring again at each resize: `rows + 513`
rows of `cols + 1` cells, about 40,000 cells at 80 by 50. It made it as
`Builder.fromArray (Array.repeat n 0)`, which is two copies: the array, and
the builder's copy of it at its first write (D903). Asked whether a builder
made directly would help, Gilbert said to add it to `core` if it did.

**D1025 · `core`'s `Array.Builder` gains `repeat : Int -> a -> Builder
a`,** `n` copies of a value, as `Array.repeat` makes an array of them, and
an empty builder for `n <= 0`. It is written in Geng as one `fill` of a new
transient, so no target needed a runtime change, and its first write
copies nothing.

**What holds it.** `core`'s suite gains five tests (1000, `suites.py`):
`repeat` written into, pushed onto, of 0, of a negative count, and of
70,000 (past the 65,536 a size hint is held to) against `Array.repeat`.
They pass on node, the BEAM and natively.

**What moved.** `core-golden`'s pins of `core.Array.Builder` (one in
`deps.sha256`, one in `passed/`, thirteen in `mono/`), its Core changed
and nothing else's; `fmt` checks against the same pins. `refine`'s `core`
case gains `repeat`'s two goals, `fill`'s `i` and `n`, both proved, and
three goals' lines move by the 24 lines `repeat` adds above them.

**What it measured** (puritty `vt-core.md` §VC35), `core-bench FILE
resizes N 80 50` natively, least of eight runs interleaved; "slice" is the
resize's own change, a row cut as a slice of its line, made first:

| input | resizes | before | slice | slice and `repeat` |
|---|---:|---:|---:|---:|
| empty | 2000 | 49 ms | 49 | **30** |
| 50 full rows | 2000 | 301 | 116 | **67** |
| 1,000 short lines | 400 | 195 | 57 | **42** |
| a 500-row line | 400 | 240 | 76 | **57** |
| 10,000 short lines | 100 | 91 | 57 | **52** |
| a 10,000-row line | 100 | 81 | 42 | **39** |

- `repeat` saves 10 µs a resize at 80 by 50 on an empty screen and 24 µs
  on a full one (58 to 34), where less allocation also means fewer
  collections: on the 1,000 short lines the collector ran 46 times in 400
  resizes against 79.
- In instructions `repeat` is worse on the larger inputs (4.2 M a resize on
  the 1,000 lines against 3.7 M): the copies it saves were `memcpy` and
  `memset`, which `perf` counts as one instruction each whatever their
  length. Time is the measure here, not the count.

## VA59 · D1024 built: a pty in `os` (D1042–D1044) (2026-11-02)

§VA57's pty, designed in `m3-os.md` §OS25 and built there (§OS26).
`Os.Process.spawn` with `Terminal { columns, rows, utf8 }` starts a program
on a terminal of its own; `Process.terminal` gives its master as an
`Os.File` handle, read as a pipe's with `EIO` as the end, and `resize`.
`utf8` sets `IUTF8` (D1043), and a size is 1 to 65,535 each (D1044).
puritty's pty probe runs on it, with the same bytes, screen and
instructions as on its own `Pty` package, which is gone.

## VA60 · The window's loop surveyed (2026-11-02)

puritty's `phase2-window.md` §12 surveys §7's first item, the loop: each
turn races the terminal's read, the X connection's events and, while a
read is not drawn yet, a timer for the frame that is due. It draws output
that stops inside a frame within 12 ms where §5's loop left it 300 ms, and
costs 8,300 to 16,900 instructions a turn, 8% of the wall time at most.
It found `m3-os.md` §OS27: a read that loses a race loses its bytes, on
which the loop's design waits.

Answered the same day (puritty §12.6): D1045 (`m3-os.md` §OS27), a race
loses nothing a branch took, and V23, the loop is a race each turn.
`ssh -X` from gmktec7 runs the probe built here unchanged, its burst's
frames 11 to 12 ms late at most, as on one machine.

D1045 built (`m3-os.md` §OS28): `x11 double` reads every byte of `gitlog`
and `vte-scrolling`, and the loop's terminal read can lose a race without
losing what it read.

---

## VA61 · What phase 3's survey asks of Geng (2026-11-02)

puritty's phase 3, input, clipboard, IME and EUC-KR, began as a survey
(`~/prj/puritty/docs/phase3-input.md`). Two gaps in Geng, both waiting on
Gilbert with puritty's other leanings (its §9):

- **A write cannot be raced** (its §5). A pty takes 15–37 KB and then
  waits for its program, which, if it echoes, waits for puritty to read.
  The loop waits for each `Os.File.write`, so a large paste into `cat`
  hangs it. Raced instead, a cancelled write says nothing of the bytes it
  had written. This is §OS27's question for writes. Leaning: a write in
  `os` that takes what the handle takes now and answers the count, and a
  wait for the handle to take more, which the loop races with its read.
- **User code has no byte writer** (its §6). An EUC-KR decoder in Geng is
  within 1.3× of C on ASCII and 4× slower on Korean text, where it builds
  each byte into an `Array.Builder UInt8` that `toArray` and
  `Bytes.fromUInt8s` then copy; `core` keeps `Bytes.Transient` to itself
  (D233). The decoder adds 72% to the core's time on Korean text, 12–15% on
  `gitlog`. Leaning: register it; nothing blocks on it.

Nothing else in the survey asks anything of Geng: the IME, keys and the
font's size are C and Geng code that exists today can call.

## VA62 · Gilbert's answers to phase 3's survey: D1049, D1050 (2026-11-02)

Gilbert took §VA61's leanings and more (puritty `phase3-input.md` §10):

- **D1049 · A write the loop can race** (`m3-os.md` §OS30):
  `Os.File.writeSome`, which never waits and answers the count it wrote,
  and `Os.File.writable`, a wait that takes nothing.
- **D1050 · A byte builder in `core`.** puritty's EUC-KR decoder is to be
  fast, and Gilbert asked for a builder in Geng if that is what it takes:
  `Bytes.Builder`, an affine buffer of bytes that grows, over the
  transient `Bytes.Encode` writes into (D233), so that user code builds
  `Bytes` a byte at a time without `Array.Builder UInt8` and two copies.

## VA63 · D1050 built: `Bytes.Builder` (2026-11-02)

`core` gains **`Bytes.Builder`**, exposed beside `Bytes.Encode`: a record
of the transient `Bytes.Encode` writes into (D233) and the count of bytes
written, used once as an `Array.Builder` is (D963).

- `empty n`, room for `max 16 n` bytes;
- `pushLast byte`, the low eight bits written in place; the room is tested
  inline, and only a full buffer calls out to grow, which copies it into one
  twice the size;
- `pushCodePoint cp`, the code point's UTF-8, one to four bytes with one
  test for room, U+FFFD for a surrogate, a negative number or one past
  U+10FFFF, as `Bytes.fromString` would have it;
- `append bytes`, one `bt_set_bytes`;
- `length`, and `toBytes`, a slice of the buffer frozen, no copy.

It is made of the transient's primitives alone (`bt_new`, `bt_set_u8`,
`bt_set_bytes`, `bt_to_bytes`), which every backend has, so it is portable
`core`. A builder that would pass 2^31 − 1 bytes ends the program with
`bt_new`'s message naming the limit, as `Bytes.flatten` does (D863).

**Every goal in it is proved**, as `core`'s must be, since natively the
primitives index without a check. The first form tested `b.count` and then
wrote at `b.count`: the checker takes each read of a record's field as a
value of its own, so the test proved nothing about the write, and three of
its sums could wrap. `refine`'s `core` case refused it (one refuted goal in
`pushLast`, others in `append` and `roomFor`, the sums `undecided` in
`pushCodePoint`). Now each function takes the fields into locals once,
tests the locals, and writes its tests as differences that cannot wrap
(`n <= capacity - count`, `n > 2147483647 - count`); its 29 goals are
proved and `corpus/refine/core/expected.txt` gains them.

**Speed.** A first form called the growth test (`roomFor`) on every push
and wrote UTF-8 a byte at a time: clang inlined neither, they took 21% and
15% of a decode of Korean text, and the decoder ran 103 ms. Testing the
room inline and `pushCodePoint` took it to 63–65 ms. The proved form, with
`roomFor` on every push again, ran 88–90; testing the room on the locals
first and calling `roomFor` only when it is short, 64–66.

**How it is held.** `accept/bytes-builder` passes on the eleven targets
that run it (one skips it): a builder of hint 0 grown to
5,000 bytes through nine doublings, the low eight bits, `append` across the
buffer's end and of nothing, `pushCodePoint` at each UTF-8 length's edges
and against `Bytes.fromString`, the four values that are not scalar values,
`length` and an empty `toBytes`; `core-golden` pins its Core, and no other
module's Core moved (`deps.sha256` gains `Bytes.Builder` and the case's
name beside unchanged hashes). Its rows were first 100,000 bytes long, and
the two JavaScript targets without the tail-call pass ran out of stack in
`Array.foldl` itself. Each rule broken in turn, on `geng-c`:

| broken | what fails |
|---|---|
| `toBytes` answers the whole buffer | every row: the bytes past the count |
| growth does not copy | 5,000 bytes not their indices' low bytes; `append` loses its first byte |
| surrogates and past U+10FFFF written as they are | `not scalar values`: `ed a0 80 …` |
| `pushLast` without its `and 255` | nothing: natively `bt_set_u8` stores the low byte itself |

**puritty** (`phase3-input.md` §15). Its EUC-KR decoder, `Vt.Charset`,
copies an ASCII run of 16 bytes or more with `append` and writes the rest
with `pushCodePoint`: 12–13 ms on `gitlog` in CP949 (C 9.5–10.2), 64–66 ms
on 24 MB of Korean text (C 27.0–27.5), where §VA61 had 15–17 and 120.
Beside the core, measured interleaved on a loaded machine, that is +6–15%
and +36–41% (+72% before). What is left on Korean text
is the loop's own: each byte read through `Bytes.get`'s `Maybe` and the
index through `Array.get`'s. Reading with `Bytes.getProven` under the checker's
proof that the index is in range changed nothing measurable (62–78 ms,
ASCII 14–15).

## VA64 · A directory watched for changes (Dnene39) (2026-11-10)

puritty's settings plan (puritty `docs/settings.md` ST3, V58) has each
terminal follow `config.toml` as the settings window and hand edits change
it, which needs `os` to say when a file changes. It could not: `Os.File`
has `metadata`, with the modification time, and nothing that waits.

### Dnene39 · `Os.Directory.watch`: a directory's changes into a `Source`

```gren
type Change
    = Added Path      -- made, or moved in
    | Removed Path    -- removed, or moved out
    | Changed Path    -- contents or attributes
    | Lost            -- the system dropped changes: list the directory again
    | Gone            -- the directory itself went; the watcher has stopped

watch : Permission -> Path -> Source msg -> (Change -> msg) -> Task Error Watcher
unwatch : Watcher -> Task x {}
```

It is `Os.Signal.listen`'s shape (§VA5): changes are events, delivered into
a `Source` the program races with its others, until `unwatch`, the source
closing, or `Gone`. `Os.File.Permission` is the permission, as for the rest
of `Os.Directory`. A directory is watched rather than a file because a
careful writer replaces a file by a rename, which a watch on the old file
does not see; only the directory's own entries are watched, not those of
the directories in it. A change names the entry as `list` names it: the
directory's path with the entry's name appended.

**Linux**: one inotify descriptor a watcher, on the scheduler's poll
(`geng_io_wait`, D527), re-armed after each wake. `IN_CREATE` and
`IN_MOVED_TO` are `Added`; `IN_DELETE` and `IN_MOVED_FROM` `Removed`;
`IN_MODIFY`, `IN_ATTRIB` and `IN_CLOSE_WRITE` `Changed`; `IN_Q_OVERFLOW`
`Lost`; the directory's own removal, move, unmount or `IN_IGNORED` `Gone`.

**Windows**: a handle on the directory opened for overlapped I/O
(`FILE_FLAG_BACKUP_SEMANTICS`, shared for delete so that the directory can
still be removed), bound to the loop's completion port (D1075), with one
`ReadDirectoryChangesW` of 64 KB outstanding: an add or a rename's new
name is `Added`, a removal or a rename's old name `Removed`, a
modification `Changed`. A read completing empty, or with
`ERROR_NOTIFY_ENUM_DIR`, is `Lost`; any other failure, completing or
starting the next read, is `Gone`. `unwatch` cancels the read
(`CancelIoEx`), and the handle is closed when the system hands the read
back.

**The row's message.** A row calls the program's function through an
adapter (`geng_call`), and every C row so far calls one of one argument,
so the message is one `Bytes`: the kind in its first byte, the name after
it (WTF-8 on Windows), which `Os.Directory.changeOf` makes a `Change`. The
watcher is allocated in the old generation, as `Os.Signal`'s listeners
are, since the callback holds it across the allocations its messages make.

**Measured, 2026-11-10.** One operation is told in different numbers of
events (a file written: create, modify, close on Linux; add and modify on
Windows), so `accept/os-directory-watch` ends each step by making a
directory and writes the set of changes before its `Added`. Where the
three systems differ:

| step | Linux | Windows 11 (beelink1) | Wine |
|---|---|---|---|
| a file written, appended, renamed, removed | the same on all three | | |
| a file moved over `b` | `Added b` | `Removed b` and `Added b` | as Linux |
| the watched directory removed with two entries | each `Removed`, then `Gone` | one `Removed`, then `Gone` | nothing: the read never completes |

So the case leaves out the replaced file's `Removed`, and `Gone` is
`accept/os-directory-watch-gone`'s, which is POSIX's; Windows' `Gone` was
measured on beelink1 by the same program. Wine also puts each
`FILE_NOTIFY_INFORMATION` at the offset after the last one's name, not
rounded up to four bytes as Windows does, which UBSan's alignment check
trapped on; the row reads each entry's fields by copy, which holds either
way.

`Lost` is not held by a case: overflowing inotify's queue takes more than
16,384 events between two reads, and Windows' buffer more than 64 KB.

**How it is held.** `accept/os-directory-watch` passes on `geng-c`,
`geng-c-gc` and `geng-c-windows`, with and without `--optimize`, and its
program gave the same lines on Windows 11; `accept/os-directory-watch-gone`
on `geng-c` and `geng-c-gc`. The new C compiles with `-Wall -Wextra
-Werror` under gcc, clang and the Windows toolchain's clang.

## VA65 · A program's own file (Dnene40) (2026-11-10)

puritty's terminals open its settings window by starting the program
again as `puritty settings` (puritty `docs/settings.md` ST9, V57), so a
program needs its own file's path; `os` had none.

### Dnene40 · `Os.Env.executable : Task Error Path`

The file the program was started from, absolute. On Linux it is
`readlink` of `/proc/self/exe`, with a buffer that grows until the path
fits, so a link the program was started through is read through and a
file removed since reads with the kernel's ` (deleted)` after it; on
Windows `GetModuleFileNameW` of the program itself, its buffer grown while
the system cuts the path to it. A failure is the system's code, as
`workingDirectory`'s.

**How it is held.** `accept/os-executable` writes whether the path is
absolute, the file's name without `.exe`, and whether it is there: the
same three lines on `geng-c`, `geng-c-gc` and `geng-c-windows`, with and
without `--optimize`, and on Windows 11 (beelink1), where the program was
renamed and answered its new name. The C compiles with `-Wall -Wextra
-Werror` under gcc and the Windows toolchain's clang.

## VA66 · Connections over TCP, and secure random bytes (Dnene41) (2026-11-10)

puritty's built-in ssh client (puritty `docs/ssh-client.md`, its step 2 of
SC11, which Gilbert took with every leaning of its SC12 on 2026-11-10)
needs a connection to a host and more secure random bytes than
`Random.seedFromEntropy`'s eight. `m3-native.md` §NA had left `Os.Net` for
after M3, and `os` had no socket on either platform.

### Dnene41 · `Os.Net` and `Os.Random` in `os`

**`Os.Net.connect : Permission -> { host, port } -> Task Error Socket`.**
The name is looked up on a thread of the runtime's (`getaddrinfo` on
Linux, `GetAddrInfoW` on Windows), which answers through a post (D897), so
the program runs meanwhile; a cancelled lookup closes its post and the
thread's answer is dropped. The addresses are then tried as RFC 8305 says:
one family's and the other's in turn, starting with the first address's,
each attempt started 250 ms after the one before unless that one failed
sooner, and the first to connect is the answer. The schedule is Geng, in
`Os.Net`; C does one attempt. Waiting on an attempt does not stop it, so
the race that waits on several cancels nothing it should not, and every
attempt is started inside a `Task.bracket` whose release closes it: a
connect that ends however it ends, a race against a timer included, leaves
no socket but the one it answered. A connect has no timeout of its own;
the program races it against `Process.sleep`, as `core`'s `Task.race` doc
shows for any task.

**A connection is a handle.** The connected socket is the
`geng_os_handle` a pipe to a child is, so `Os.File`'s rows read, write,
wait to write and close it: on Linux non-blocking in the scheduler's
`poll`, with `SIGPIPE` blocked around its writes; on Windows overlapped
`ReadFile` and `WriteFile` through the completion port, with
`ConnectEx`, and a new `socket` flag on the handle that makes its close
`closesocket`. D1045 (a read that loses a race keeps its bytes) and D1049
(`writeSome`, `writable`) hold for it as they do for a pipe. `Os.Net`
names the rows over again, with its own operation names in errors:
`connect host:port`, `read host:port`. `TCP_NODELAY` is set on every
connection, since the first user is a terminal's keys.

**Listening**, `listen`, `listenerPort`, `accept` and `closeListener`,
is there so that a case can be its own server on both platforms, and a
Geng server can follow. An accept that loses a race keeps the connection
it took for the next, as a read keeps bytes. On Windows the listener is
`SO_EXCLUSIVEADDRUSE`, not `SO_REUSEADDR`, which there lets another socket
take the port.

**Four kinds join `Os.Error.ErrorKind`**, before `Other`:
`ConnectionRefused`, `ConnectionReset` (reset or aborted), `TimedOut`
(the system's own wait for a connection) and `Unreachable` (no route to
the host or its network, the network down, or a lookup the resolver could
not finish). A name that names nothing is `NotFound`. On Linux a lookup's
failure is `getaddrinfo`'s code added to `GENG_OS_GAI` (-1000), with
`gai_strerror` for its words; Windows' are its own `WSA` codes, which
`FormatMessageW` has words for.

**Every Windows executable links `ws2_32`**, in the fork's
`Terminal.Native`, as every one links `m`: `os` is the platform, its
Windows rows call Winsock, and Dnene36's `[native]` libraries are a
package's for every platform, so `os` could not name it there without
Linux's link failing. `ConnectEx` and `AcceptEx` are asked of Winsock
through `WSAIoctl`, so `mswsock` is not linked. What the extra import
costs a program's start was not measured.

**`Os.Random.bytes : Int -> Task Error Bytes`**, `n` bytes from
`getrandom(2)` on Linux, and on Windows from the UCRT's `rand_s`, four
bytes a call, which asks the generator `BCryptGenRandom` does and needs no
library linked, as `core`'s entropy row already does (D499).

**How it is held.** `accept/os-net` is its own server: it listens on
127.0.0.1, connects by the name `localhost`, sends both ways, writes 4 MiB
while the other side reads to the end, races a read against timers (with
nothing sent the timer wins; with bytes sent, whichever wins, they are
read once), closes, connects to the closed port (`ConnectionRefused`),
gives a bad port and no host, races a connect against a timer, and draws
random bytes. The same fifteen lines on `geng-c`, `geng-c-gc` and
`geng-c-windows` (Wine), and on Windows 11 (beelink1) fifteen runs gave
one output. Measured with `getent ahosts` and .NET's lookup: on nene
`localhost` names 127.0.0.1 alone, and on beelink1 `::1` first, so there
the case's connect is refused by `::1` and falls back to 127.0.0.1, and on
nene it does not exercise that. Happy Eyeballs' 250 ms stagger, an
unreachable address and `TimedOut` have no case: each needs a network the
harness does not have.

## VA67 · A Unix-domain connection (Dnene42) (2026-11-10)

puritty's ssh client asks an agent for signatures (its `ssh-client.md`
SC11 step 6), and OpenSSH's `ssh-agent` on Linux listens on a Unix-domain
socket whose path is `SSH_AUTH_SOCK`. `Os.Net` connected only over TCP.

### Dnene42 · `Os.Net.connectLocal : Permission -> Path -> Task Error Socket`

A connection to a Unix-domain stream socket by its path, the same `Socket`
`connect` answers, read and written by the same rows. connect(2) on such a
socket is answered at once, so it is made in place; a path with no socket
is `NotFound`, a file that is not one, or one nothing listens on,
`ConnectionRefused`. On Windows it fails with `Other`
(`ERROR_NOT_SUPPORTED`): an agent there, OpenSSH's or Pageant, listens on a
named pipe, which is `Os.File.open`'s to open, and Windows' own `AF_UNIX`
sockets are not known to work with the overlapped reads a `Socket` uses
(not measured). There is no `listenLocal`: nothing has needed one.

**How it is held.** `accept/os-net-local` (`posix`) holds the two
refusals on `geng-c` and `geng-c-gc`. A connection it makes is held by
puritty's `packages/ssh/tests/sshd.py`, whose four agent cases connect to
an `ssh-agent` of their own, list its keys, and have it sign a login
OpenSSH 9.6 takes.


## VA68 · A socket that keeps little unsent (Dnene62) (2026-11-19)

puritty's ssh client runs channels beside a session on the same
connection, an upload beside the shell (its `sftp.md` FT12). Its loop
sends the upload a packet at a time, racing `Os.Net.writable` (D1049), but
measured to gmktec7 a key's echo still took 32.5 ms (median) during a
256 MiB upload against 3.9 ms idle: the keys waited behind about 1.5 MB in
the socket's send buffer, which `writable` reports room in long before it
is sent.

### Dnene62 · `Os.Net.limitUnsent : Int -> Socket -> Task Error {}`

At most about that many bytes written and not yet sent in the system's
buffer: `writable` waits until less is left, and `write` between its
pieces. On Linux it is `TCP_NOTSENT_LOWAT`. On Windows it does nothing
yet, and the register says so (M7). It is a call of its own, not a
default for every socket, since it changes when `writable` answers for
everything a socket carries, and only a loop that sends urgent bytes
beside a bulk transfer gains from it.

**Measured** (puritty's `ssh-tests session --echo` to gmktec7, 80 echoes
50 ms apart during a 256 MiB upload on a side channel, the limit at
64 KiB and 32 KiB sent each time the socket has room): the echo 5.4 ms
median over three runs (p90 7.2 to 7.8 ms), the upload 34.5 MB/s, against
32.5 ms and 49 MB/s without the limit. The same code reaches 385 MB/s to
a local sshd, so the loop is not what costs the 30% on that link; the
small buffer is. puritty takes the latency (its FT12 has the table).

**How it is held.** puritty's `packages/ssh` tests build against it and
run on Linux; the Windows build compiles its stub. No corpus case holds
it: the effect is a timing, which a case cannot pin.

