# Running Geng natively

*First draft, 2026-10-20, at the end of M3. For people writing Geng who build
for `target = "native"`. It gathers what M3 accepted rather than fixed: the
holes, the costs and the limits a native program meets, where they differ from
JavaScript and the BEAM. Every number was measured; the design documents named
in brackets say how. Before the first release each target gets a page like
this one (register, M7).*

A native program is a Linux executable built by a C compiler from the C that
Geng writes. It means what the same program means on JavaScript and on the
BEAM: the corpus holds all three to the same output, case by case. What
differs is what it costs, how it fails, and what it needs from the machine.

The short version:

1. You need a C compiler, clang by default, and Linux on x86-64.
2. An executable runs on the machine that built it; the toolchain is not yet
   set up to make one for another machine.
3. A program has a 1 GiB stack, and out of stack or out of memory it ends with
   exit status 1 and a message, as a crash does.
4. The collector is conservative: a value can live longer than it should,
   never shorter.
5. One thread runs every task. `Task.parallel` is `Task.concurrent` natively.
6. `stream`, `crypto` and `node` have no native implementation, so a program
   that imports one does not build.
7. Native is faster than node on most workloads, and where it is not, the
   reason is written down below.

## What a build needs

**A C compiler** (D496). `geng make` writes C and runs the compiler on
`PATH` as `clang`, or the one `GENG_CC` names. Without one it says so:

```
The C compiler is not part of this compiler. Put clang on your PATH, or tell
me which compiler to run with the GENG_CC environment variable.
```

clang 21 is the default, and gcc 15 is held to the same output by the native
gate. Every build passes `-ffp-contract=off -fno-fast-math
-fstack-clash-protection` whatever else is asked, since the math functions'
bit-for-bit results depend on them (D490), and the target is x86-64's SSE.
`GENG_CFLAGS` adds flags after the optimization level, so an `-O` in it is the
one the compiler takes.

**Optimization.** `geng make` compiles at `-O2`, `geng run` and `geng test` at
`-O0`, since their build is scratch and run once ([`m3-native.md` §NA28]).
`--optimize` changes what Geng emits, not the C compiler's level.

**Build time.** Every build compiles the collector, Boehm, from the source the
compiler carries, so the machine needs no Boehm of its own (D644). That is
about 1.4 s of every `-O2` build; a one-line program took 4.4 s to build here.
A cache is registered and not built.

**Linux, x86-64.** Nothing else is built: `darwin` and `windows` are platform
names with no runtime behind them (D500), and a library's stack switch is
written for x86-64 alone. The `os` package starts and waits for children
through pidfds, so it needs a kernel from Linux 5.4 on.

## What a build makes

A program with a `main` is an executable. `hello` is 313 KB, and starts in
4.6 MB resident.

**It is tied to the machine that built it.** With the toolchain `devbox`
provides, the executable's loader and C library are the ones in the build
machine's Nix store:

```
app: ELF 64-bit LSB pie executable, x86-64, dynamically linked,
     interpreter /nix/store/…-glibc-2.42-84/lib/ld-linux-x86-64.so.2
```

It runs outside `devbox` on that machine, and nothing more has been tried.
Built with the system's own compiler instead (`GENG_CC=/usr/bin/gcc`, gcc 13
on Ubuntu here), it uses the system's loader and links only its libc and libm,
as a library for other programs must ([`m3-embed.md` §EM9], below).

**Address space.** The program thread's 1 GiB stack and the young generation's
512 MiB are reserved at start, not used. A program run under an address-space
limit (`ulimit -v`) below about 1.6 GB does not start: `could not start the
program's thread`, or `the nursery: no reservation`, and exit 1. A memory
limit (a cgroup's) does not count reservations.

**Debugging.** `--debug-info` compiles with `-g` and keeps the C, and every
build carries `#line`s from the Geng source, so gdb, perf and gcov report Geng
files and rows (D511–D513, [`m3-native.md` §NA30]). The kept directory has
`compile.sh` in it, the C compiler's command as the build ran it: `sh
compile.sh [OUTPUT [FLAG...]]` compiles the directory's C again, into OUTPUT
or where the build put it, with any extra FLAGs after the build's own, so a
copy of the directory edited by hand compiles as the build did (D1002,
[`m4-profile.md` §PF7]). Beside it, `inline.tsv` is the compiler's account of
the calls it did not copy into their caller, and why, a line a call (D1005),
and `inplace.tsv` its account of each update of an affine record, written in
place or why it copies (D987, D1006); [profile.md](profile.md) reads both.

## How a native program ends

| what happens | natively | on node |
|---|---|---|
| a crash, `Debug.todo` | exit 1, the message | exit 1, the message and a JavaScript stack |
| deep recursion | exit 1, `stack exhausted: the program recursed deeper than its 1 GiB stack` | exit 1, `RangeError: Maximum call stack size exceeded`, far sooner |
| out of memory | exit 1, `out of memory`, after one to ten `GC Warning:` lines | exit 134, V8's `FATAL ERROR … heap out of memory` |
| a cgroup's memory limit | killed, 137, no message | the same |
| `main` waits for what nothing can deliver | exit 1, `main cannot complete: …` | exit 1 |
| a write to a pipe nobody reads | ended by `SIGPIPE` | |

What was written before a crash is not lost with it: `Console` writes with
`write(2)` and no buffer (D532). That costs a system call a write, 100,000
short lines in 95–145 ms where a buffer took 52–57 and node takes 191–249
([`m3-os.md` §OS15]). A program that writes many small pieces builds its text
and writes it once.

**The stack.** Ten million frames of non-tail recursion is the floor every
release must meet (D489, `accept/recursion-ten-million`). Two things to know
about it:

- **A runaway recursion may never end.** clang turns `1 + f (n + 1)`, with no
  base case reached, into a loop that touches no stack, so the program spins
  where node would end it. A recursion that does anything through the runtime
  after the call, allocate for instance, exhausts the stack and ends
  ([`m3-closeout.md` §CL13]).
- **`Bytes.Decode.guard` does not catch it.** On JavaScript a decode that
  recurses too deep answers `Err "the stack was exhausted"`; natively the guard
  is the identity, so a decode deep enough to fill 1 GiB ends the program.
  Its depth natively is not measured, and is far beyond node's.

**Boehm's warnings.** An executable lets Boehm write `GC Warning: …` lines to
standard error, such as `Repeated allocation of very large block`, also when
it then does not run out of memory. A library silences them.

**Signals.** The runtime handles `SIGSEGV` and `SIGBUS`, for the stack's guard,
and nothing else: `SIGINT` and `SIGTERM` end the program at once, and its
`Task.bracket` release handlers do not run, unless the program listens for
them with `Os.Signal.listen`, which delivers them into a `Source` instead
([`m4-puritty.md` §VA5]). A C row that blocks a signal itself with
`pthread_sigmask` blocks it for the whole program, since the runtime's other
thread blocks every signal (D895). A thread a C row starts should be started with
`geng_thread_start`, which blocks every signal in it, so that a signal the
program listens for is never handed to it (D897).

## Memory

**The collector is conservative** (D5). A minor collection copies young objects
into Boehm's heap, which never moves (D561). Any word that looks like a
pointer keeps what it points at, so:

- a value can be kept after the program is done with it, if a stale word on
  the stack points at it, and with it everything it reaches, until that word
  is overwritten. This is bounded and a leak, never a crash: in the case that
  found it, one parse node a minor collection ([`m3-remset.md` §RS13]);
- there is no compaction, and the heap grows to about twice what is live
  (D520);
- marking stops the program, on one thread (D558), for about 4 ms for
  each 100,000 small objects that are live, such as rows of a terminal's
  scrollback each a short `String`. A string's or a `Bytes`' contents are
  never read as pointers, so binary data cannot keep anything alive by
  accident (D900). A minor collection is a fraction of a
  millisecond. A large structure of few objects (one `Bytes` per page of rows
  rather than one per row) is nearly free to mark ([`m4-puritty.md`
  §VA7]). `GENG_GC_PAUSES=<file>` makes a program write every collection it
  ran, and how long it took, when it exits (D899).

**A slice keeps its buffer.** An array is a view over a buffer, and a slice is
a view over the same one, so a small slice of a large array keeps all of it
alive, up to four times what the slice holds (D705). [Keeping Geng programs
linear], "What a slice costs", says when to copy.

**A string costs 48 bytes before its text**, where V8's cost 16 to 20
([`m3-closeout.md` §CL18]). A program that holds millions of short strings
uses more memory natively: 16,384,000 strings built into an array take
943–1,011 MB, where node takes 545–797. The 128 one-character ASCII strings are shared
and allocate nothing (D779). A smaller layout is left to a later release.

**UTF-8.** A string is UTF-8, so Chinese, Japanese and Korean text takes three
bytes a character, where JavaScript's UTF-16 takes two.

**A large array copied costs more than on node**: 0.62 s against 0.22 s at
16,000 elements in the case measured, since Boehm grows its heap before its
first collections. Registered.

## Strings

`String.length` counts a string once and keeps the count (D778). A string
whose count says it is all ASCII indexes, slices and drops in O(1), so a loop
over ASCII text by `String.slice`, `dropFirst` or `takeFirst` is linear, and
ahead of node.

**On other text, an index is O(n)**: a codepoint index is found by counting
UTF-8 from the start. A loop that indexes non-ASCII text is quadratic, as it is
on node, with a constant 1.0 to 1.6 times node's. Walk such text with
`String.popFirst`, which is O(1) on both.

**Strings are bytes to the operating system.** The runtime never sets a
locale, and every operating-system string in `os` has an `…AsBytes` form, so a
file name or an argument that is not UTF-8 is read exactly (D546).

## Tasks and the `os` package

**One thread runs every task** (D495). `Task.concurrent`, `race` and `map2` are
light-weight processes on it, as on JavaScript, and **`Task.parallel` is
`Task.concurrent`**: CPU-bound work does not spread across cores natively.
Only the BEAM gives `parallel` more than one core.

**A regular file's call holds the thread.** Reading or writing a file runs in
place, so every other task waits while it does: 1 ms for a cold 1.3 MB file,
80 ms for 100 MB, and as long as a stalled network file system takes. A
`Time.every` fires that much late ([`m3-os.md` §OS4], registered). A pipe, a
socket and a FIFO's `open`, `read` and `write` wait in the scheduler instead
(D775); `readFile` and `writeFile` on a FIFO still hold it.

**A program on a terminal.** `Os.Process.spawn` with `Terminal { columns,
rows, utf8 }` starts a program as a terminal emulator starts a shell: on a
terminal of its own, in a session of its own (D1042, [`m3-os.md` §OS25]).
`Process.terminal` gives this program's side, a handle read and written as a
pipe's is, waiting in the scheduler, and `Process.resize`. Its read answers
the end once the program and everything it left on the terminal have ended,
after every byte it wrote; closing it hangs the program up (`SIGHUP`).
`utf8` sets `IUTF8`, so that erasing a typed character erases all its bytes;
a terminal showing EUC-KR sets it `False` (D1043). A size is 1 to 65,535
each, and anything else fails before the program starts (D1044). `os` sets
no `TERM`: the program's variables are yours to give.

**Connections.** `Os.Net.connect permission { host, port }` looks the
name up on a thread, tries its addresses as RFC 8305 says (Happy Eyeballs:
one family and the other in turn, each 250 ms after the last), and answers
the first that connects, closing the rest ([`m4-puritty.md` §VA66],
Dnene41). It has no timeout: race it against `Process.sleep`, and what it
had started is closed. A `Socket` is read and written as a pipe is, with
`read`, `write`, `writeSome` and `writable`; `listen` and `accept` take
connections. A failure's kind says `ConnectionRefused`, `ConnectionReset`,
`TimedOut`, `Unreachable`, or `NotFound` for a name that names nothing.
`Os.Random.bytes n` is `n` bytes from the system's secure generator.

**A C row's blocking work goes on a thread of its own**, started with
`geng_thread_start`, and comes back through a *post* (D897,
[`m4-puritty.md` §VA6]): the row opens one on the program's thread, the
thread sends it `malloc`'d messages, and the loop hands each to the row's
`ready` on the program's thread, which builds the Geng values and answers.
The thread must hold no Geng value, not even the wait it answers: the
collector moves and frees them without looking at it. `geng.h` has the
rules and the dozen lines a row takes.

**Order.** What `core` promises about order is in `Task.concurrent`'s and
`Console.write`'s documentation, and it is the same on every target: results
in the order the tasks were given, and no order between the effects of tasks
that do not wait for each other (D790).

## Packages and externs

A package reaches C through `@extern(c, …)` rows, whose implementations are
the package's `src/Ext/*.c` ([`m3-native.md` §NA31]).

**A package names the C libraries it links** in its `geng.toml`, and a
native application may too ([`m4-puritty.md` §VA2], D890, D891):

```toml
[native]
pkg-config = ["xcb", "xcb-render"]
```

The build asks `pkg-config` (the one on `PATH`, or `GENG_PKG_CONFIG`) for
those modules' flags, compiles that package's C with their `--cflags`, and
links their `--libs` after every object. A module `pkg-config` does not know
is an error naming the package and the module. With devbox's toolchain the
libraries must come from Nix too: devbox's clang does not search
`/usr/include`, and its `pkg-config` reads `PKG_CONFIG_PATH`.

A library the system provides that has no `pkg-config` module, such as
Windows' `gdi32` or `user32`, is named under `libraries`, and linked as
`-l<name>` after every object and every module's libraries (Dnene36):

```toml
[native]
libraries = ["gdi32", "user32", "imm32"]
```

**A Windows program with a window** is built for the GUI subsystem, so that
Windows opens no console beside it when it is started from the desktop. An
application says so; a package cannot, since it is linked into a program
(Dnene37):

```toml
[native]
subsystem = "gui"
```

It is `"console"` when not given, and a Linux build does not read it. A GUI
program started from the desktop has no console, so what it writes to its
standard output goes nowhere: the write answers an error, and the program
goes on.

**`stream`, `crypto` and `node` have no `c` rows**, so a native program that
imports one is refused before any C is written, as `EXTERNS DO NOT SERVE THE
TARGET`, naming what it reached. `node` is the node runtime's; `os` is
native's. `url` builds natively, its two externs having Geng bodies.

**A `c` row is checked against how the program calls it** (D893,
[`m4-puritty.md` §VA3]). The build compiles each `src/Ext/*.c` with the
prototype of every row the program calls after it, so a row with a wrong
number of arguments, a wrong scalar type, or a plain function where the
program calls a `Task` row, does not compile:

```
probe.native-build/geng_rows.h:14:20: error: conflicting types for 'probe_add_task'
.../src/Ext/probe.c:6:13: note: previous definition is here
```

**Below that, a `c` row is trusted** (D773, `ffi.md` F3). Every Geng value
that is a pointer is `void *` in the prototype, so passing a `String` where an
`Array` was meant compiles. A number where a pointer belongs is caught at the
boundary and ends the program, naming the extern. A wrong pointer, a record
where a `String` is declared, is read as the type says and can corrupt memory.
A `Bool` or a tag out of range answers wrong. Write a `c` row as carefully as
any C.

## Speed against node

Native beating node is a goal, not a promise (D758). Where it holds:

| workload | native | node |
|---|---|---|
| `map_sum`, a `Dict` threaded through a loop | 0.99 s | 1.44 s |
| `word_count` | 1.07 s | 2.59 s |
| `geng fmt` over real sources | 1.30 s | 4.19 s |
| the C backend compiling itself | 0.79 s | 2.32 s |
| `sin`, `log`, `^` and the rest of `Math` | 4 to 9 times faster | |

([`m3-memory.md` §MM12], [`warts.md` §9.4].) Where node is ahead, and why
([`m3-closeout.md` §CL18]):

- many short strings, by the 48 bytes above (`SplitCount`, splitting short
  lines, 8.2 ms a round against 7.4);
- indexing non-ASCII text, quadratic on both;
- a large array copied;
- decoding one long JSON string, 0.060 s against 0.042, its memory being the
  input's copies;
- a program that recurses very deep while allocating, whose minor collections
  each walk the deep stack (D737).

## Building large or unusual sources

C compilers have limits Geng's syntax does not. M3 cut the emitted C so that
the shapes it measured build in linear time: a long `if` chain or `when` in a
tail is cut into functions (D784), and an expression is never nested past 64
levels (D783). What is left, registered:

- a long `when` or `if` **not** in a tail, a 16,000-arm `when` on a `String`
  used as an argument, crashes clang's parser (`stack nearly exhausted`); gcc
  builds it;
- reading a field of a record with thousands of fields grows with the record
  in the build (D781).

## A library for other programs

A build with `runtime = "host"` and no `main` is a shared library and a header
that C, Go or Python load ([`m3-embed.md`]). What its users must know:

- **Build it against an old C library.** One built by `devbox`'s compiler links
  glibc 2.42 and does not load on a host with 2.39. Built by the system's
  compiler it links only libc and libm and loads on that glibc and later
  (§EM9, §EM14).
- **One call at a time.** Calls from any number of threads are serialized by
  a lock (D20). Each runs on the library's own 1 GiB stack, switched to on the
  caller's thread (D615).
- **Forking.** A fork waits for a call in progress, but a child forked while
  another thread's call is inside a host callback finds the library
  `GENG_UNUSABLE` (D636). Fork when no thread is in a callback, or spawn.
- **A string's bytes** from `_string_to_utf8` are good until its handle is
  released (D639).
- **A crash inside the runtime's own slow path** makes the library answer
  `GENG_UNUSABLE` from then on, with the reason in `_last_error` (D618).
- **A Python binding** must catch every exception in a callback,
  `KeyboardInterrupt` included, and range-check integers.
- No `Task` crosses the boundary, and every export is monomorphic (D619,
  D620).

## `geng test` natively

`geng test` runs a native project's tests with `test-runner-os`, and a test
that crashes, runs out of stack or out of memory fails alone (D764). A crash
inside a collection is not caught, and ends the run with status 1. `core`'s
910 tests and four more suites pass natively at their counts on node.

## What differs from the other targets

The corpus holds native to the same output as JavaScript and the BEAM, and one
case differs ([`m3-closeout.md` §CL3.1]): a `let` value used at two types is
computed once for each natively, since the program is copied per type, so a
`Debug.log` inside it prints twice. Only `Debug` can show it, and an
`--optimize` build refuses `Debug`.

[`m3-native.md` §NA28]: ../m3-native.md
[`m3-native.md` §NA30]: ../m3-native.md
[`m3-native.md` §NA31]: ../m3-native.md
[`m3-embed.md`]: ../m3-embed.md
[`m4-puritty.md` §VA2]: ../m4-puritty.md
[`m4-puritty.md` §VA7]: ../m4-puritty.md
[`m4-puritty.md` §VA3]: ../m4-puritty.md
[`m3-embed.md` §EM9]: ../m3-embed.md
[`m3-os.md` §OS4]: ../m3-os.md
[`m3-os.md` §OS15]: ../m3-os.md
[`m3-os.md` §OS25]: ../m3-os.md#os25--a-program-on-a-terminal-d1024-the-design
[`m3-closeout.md` §CL3.1]: ../m3-closeout.md
[`m3-closeout.md` §CL13]: ../m3-closeout.md
[`m3-closeout.md` §CL18]: ../m3-closeout.md
[`m3-remset.md` §RS13]: ../m3-remset.md
[`m4-puritty.md` §VA5]: ../m4-puritty.md
[`m4-puritty.md` §VA6]: ../m4-puritty.md
[`m4-puritty.md` §VA66]: ../m4-puritty.md
[`m3-memory.md` §MM12]: ../m3-memory.md
[`warts.md` §9.4]: ../warts.md
[Keeping Geng programs linear]: performance.md
[`m4-profile.md` §PF7]: ../m4-profile.md
