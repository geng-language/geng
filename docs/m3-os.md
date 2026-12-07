# M3 · The `os` package: a survey

Status: **survey, written 2026-09-29, before any code.** This is `m3-native.md`
§NA16's ninth step. §NA12 left it as its own survey, as `geng/beam` was
(`m2-interop.md`), with the six `node` cases §NA4 names as its first corpus.
Every figure was measured on Linux 6.8.0 and glibc 2.39, on an AMD Ryzen 7
8845HS (16 threads) with an NVMe disk and ext4. Native code was built with gcc
13.3 at `-O2`, and node was v22.23.2 from `devbox.json`. The fork was at
`a7e161e7` and `core` at `756b576`. The programs are in `bench/os-survey/`. As
with the other surveys, these sections stay as written when the work lands
below them.

Governing decisions: **D24** (the runtime axis: `os` is portable, Linux first),
**P4** and **D258** (capabilities, and only the application mints them), **P5**
(the `os` API's shape: no descriptors, no `errno`, no POSIX-only concepts,
`Int64` sizes), **P6** (`Path` is abstract), **P7** as amended by **D495** (one
thread, §E18's scheduler, and a blocking call only where nothing else could be
waiting), **P8** (`main : Task Never {}`, and exit in the runtime's package),
**D57** and `m1b-bracket.md` (`bracket` closes what a failure would leak),
**D509** (`packages/os` exists, with `Os.setExitCode` as a stopgap), **D519**
(an application lists the runtimes it can build for) and §NA34.1 (a platform
package that is itself portable), and `open-items.md`'s M7 entry (an
operating-system string is bytes before it is a `String`).

---

## OS1 · What was asked, and what the measurements found

P5 designed the shape of `os` in 2026-09 and left the contents. §NA12 names
three things that have moved since then: `Stream` exists, operating-system
strings are M7's, and capabilities are minted only by the application. Step 8
added a fourth: `gren-format` natively, the last macro benchmark, waits for
files and a directory walk (§NA32). D519 added a fifth, which is where `os` sits
beside `node`.

Nothing here is built. What the survey measured:

| found | § |
|---|---|
| outside the corpus and `node`'s own tests, programs use **43** of the 156 values `node`'s platform modules expose, and HTTP only in `compiler-node`'s package download | OS2 |
| **36 lines in five projects** use the fact that node's `Path` is a transparent record. Six accessors cover every one | OS3 |
| a `stat` costs **1.1 µs** in place and **7.8 µs** through a worker thread. node, whose callback API always uses its thread pool, takes **9.5 µs** | OS4 |
| walking and reading `/usr/include` (7,576 files, 83 MB) takes **54 ms** in place, 161 ms through a worker, 73 ms on node's `Sync` API and 400 ms on its callback API | OS4 |
| the longest a regular-file read keeps the thread is the whole read: **1 ms for a cold 1.3 MB file** and 80 ms for a cold 100 MB one | OS4 |
| **node forks**: with 1 GB of heap, starting `/bin/true` costs **34 ms** a child on node and **0.6 ms with `posix_spawn`** | OS5 |
| **node loses a file name that is not UTF-8**: `listDirectory` gives `caf�` for the bytes `caf\xE9`, and opening that name fails with `ENOENT` | OS6 |
| `Stream` is Web Streams with `js` rows only. A Geng program cannot emit into a `Source`, so natively it is C rows, not Geng | OS7 |
| the native runtime ignores `argc` and `argv` (`geng_run_main`), so no native program can read its arguments today | OS9 |
| the BEAM has **no file API at all** | OS10 |

---

## OS2 · What the tree's programs use of `node`

`bench/os-survey/census.py` reads every `.geng` file outside `node`'s own
`src/`, groups files by the project whose `geng.toml` is nearest, and counts
references to each value the platform modules expose. A reference counts
whether it is qualified through the import's alias or exposed by name. The
corpus counts as one project, `.`. 46 projects import `Node`, but for most of
them that is a benchmark writing its result to `stdout`.

**By module**, with the projects that import it outside `node`'s own tests:

| module | projects | what they use |
|---|---:|---|
| `Node` | 46 | `getEnvironment` (37 projects: arguments, `stdout`), `setExitCode` (7), `getEnvironmentVariables` (6), `getPlatform` (2), `exitWithCode` (1), signal listeners (1) |
| `Stream` | 26 | `writeLineAsBytes` (20 projects, every one writing to `stdout`), `readUntilClosed` (4), gzip and `textDecoder` (2: package download) |
| `FileSystem.Path` | 16 | `fromPosixString` (268 sites), `append` (129), `toPosixString` (79), `filenameWithExtension` (35), `parentPath` (15), `prepend` (12) |
| `FileSystem` | 14 | `errorToString` (74 sites), `readFile` (39), `writeFile` (31), `remove` (22), `makeDirectory` (18), `initialize` (18), `listDirectory` (16), `checkAccess` (16) |
| `Terminal` | 8 | `initialize` and `describe` only: is `stdout` a terminal, and how wide |
| `ChildProcess` | 6 | `run` (13 sites), `spawn` (14), `waitForExit` (8), `streams` (4), `kill` (2) |
| `HttpClient` | 2 | `compiler-node`'s package download, and the corpus |
| `FileSystem.FileHandle` | 1 | the corpus only |
| `HttpServer`, `WebSocketServer` | 1, 0 | the corpus only |

**The four programs that matter most:**

| program | values used | what they are |
|---|---:|---|
| the compiler's CLI (`vendor/gren-lang/compiler`) | 43 | 16 `FileSystem` (`readFile`, `writeFile`, `listDirectory`, `makeDirectory`, `remove`, `checkAccess`, `metadata`, `move`, `realPath`, `copyFile`, `homeDirectory`, `currentWorkingDirectory`), 9 `Path`, 6 `ChildProcess` (`git`, the BEAM and C toolchains), `Node`'s environment, variables, platform and exit code, `Stream` for `stdin` and a child's pipes |
| `compiler-node` | 31 | the same file set, and `HttpClient` with gzip for package download |
| `gren-format` | 14 | `readFile`, `writeFile`, `listDirectory`, `metadata`, `move`, `errorToString`, four `Path` values, the environment and `Terminal.initialize` |
| `gren-coverage-node` | 17 | files, a temporary directory, `ChildProcess.run` |

Leaving `Stream` aside, the platform modules expose 156 values, and programs
outside the corpus and `node`'s own tests use 43 of them. **These are the ones
no such program uses**: `FileSystem.FileHandle` as a whole (only the corpus
opens a handle), 10 of `FileSystem`'s 12 `errorIs…` predicates, `Node.exit` and
`exitWithCode`, `changeOwner`, `hardLink`, `watch`, `Terminal`'s raw mode,
resize and title, and everything under `HttpServer` and `WebSocketServer`.
The error is used in two ways: printed (74 sites) and tested for one kind,
not-found (6) or already-exists (1).

---

## OS3 · `Path`: how much depends on the record

P6 makes `Path` abstract because the structural equality of node's transparent
record is wrong on Windows and on default macOS. 65 files import
`FileSystem.Path`. Grepping them for `.root`, `.directory`, `.filename` and
`.extension`, for a record update of those fields, and for `Path.build`, and
reading each hit, finds **36 lines in eight files of five projects**: the
CLI's `Terminal/Format`, `PackageInstall` and `Protobuf`, `compiler-node`'s
`Compiler/Outline` and `Cli/Parser`, `gren-format`'s `Format` (a copy of the
CLI's module), `gren-coverage-node` and `gren-argparse`'s tests. Hits on other
records with a field of the same name (`Git.geng`'s `remote.root`, `Native`'s
package `p.root`, `Corpus.root`) are left out, and so is `node-filepath`, which
tests the record. What the 36 lines do:

| they ask | lines | an accessor that answers it |
|---|---:|---|
| the extension, compared with `"geng"`, `"gren"` or `"js"` | 11 | `extension : Path -> String` |
| whether the path is absolute (`root == ""`) | 5 | `isAbsolute : Path -> Bool` |
| the file name, for a source-name or walkable-directory test | 4 | `filename : Path -> String` |
| the same path with another extension (`{ path \| extension = "tmp" }`) | 3 | `withExtension : String -> Path -> Path` |
| a path relative to a base, from the common prefix of two `directory` arrays (three functions: `Format`'s two copies and `Protobuf`'s) | 13 | `relativeTo : Path -> Path -> Maybe Path`, and `components : Path -> Array Path` for `Protobuf`'s comparison |

So the abstract type costs these programs the six accessors and nothing else.
Everything else in the tree goes through `fromPosixString`, `append` and
`toPosixString`, which P6's surface keeps under other names. `fromWin32String`
(23 sites) is the CLI and `compiler-node` asking node's question, "which syntax
does this platform write?". On `os` that question is the platform's own, so the
`Path` API parses the platform's syntax and has no Win32 variant.

---

## OS4 · Where a file operation runs

D495 says the native runtime blocks "only where nothing else could be waiting".
A file operation is where that rule meets a real choice. There are three
places a call can run:

1. **In place**, on the scheduler's thread. This is P7's original rule, and it
   is how Rust's standard library and C do it. While the call is in the
   kernel, nothing else in the program runs: no timer fires and no other
   process in the tree takes a step.
2. **On a worker thread.** The scheduler queues the request, a worker makes
   the system call and writes an eventfd, and the scheduler, parked in
   `poll(2)`, takes the answer. This is libuv's shape, so it is node's, and
   Tokio's `spawn_blocking`.
3. **Non-blocking, with readiness.** On Linux this means io_uring for files,
   since `epoll` reports a regular file as always ready. The toolchain does not
   have it, and it was not measured.

`bench/os-survey/fsops.c` measures the first two, with one request outstanding
at a time as a `Task` chain has it. `fsops.js` measures node's two APIs. The
callback API runs each call on libuv's pool, and the `Sync` API runs it in
place. Best of five, run twice, with the second run within 3% of the first:

| | in place | worker thread | node `Sync` | node callback |
|---|---:|---:|---:|---:|
| one `stat` of a cached path | **1.1 µs** | 7.8 µs | 1.4 µs | 9.5 µs |
| walk the compiler's `src/` (3 directories, 25 files, 0.6 MB): list, stat, read | 0.2 ms | 0.6 ms | 0.5 ms | 1.5 ms |
| walk `/usr/include` (298 directories, 7,576 files, 83 MB) | **54 ms** | 161 ms | 73 ms | 400 ms |

A worker costs about 7 µs a call, which is two context switches and the
eventfd. Node pays about as much, because every call of node's `FileSystem`
externs is a callback. So **native in place is about 7× node on the walk that
node's `FileSystem` does, and native with a worker is 2.5×.** Either way, I/O
is not what `gren-format` natively will measure. The 74-file tree that `geng
fmt --check` takes 4.2 s over on node (`pre-m3-js.md` §JS7) is well under a
millisecond of I/O.

**What in place costs is latency, not throughput.** `coldread.c` reads a file
whole after `posix_fadvise(DONTNEED)` has dropped its pages, which needs no
root, and then reads it again from the page cache. Best of three:

| file | cold | cached |
|---|---:|---:|
| 1.3 MB | 1.0 ms | 0.06 ms |
| 100 MB | 80 ms | 44 ms |

So on a local disk a regular-file call holds the scheduler for as long as it
takes to read what was asked for. For a source file that is under a
millisecond. For a whole 100 MB file it is tens of milliseconds, and a
`Time.every` of 10 ms would fire late by that much. A network filesystem or a
stalled disk can hold it indefinitely. That case is the argument for a worker
that measurement alone does not make. Go hands the thread's scheduler context
to another thread once a system call has taken more than 20 µs, and the
runtime would need threads to do the same.

**Pipes, a terminal's `stdin`, a child's exit and sockets are different.**
They can wait forever, and the program has to go on while they do:
`node-childprocess-spawn` reads a child's output beside a timer. These need
readiness, and Linux has it for all of them. A pipe and a terminal are
`poll`able descriptors made non-blocking. A child's exit is a pidfd
(`pidfd_open`, Linux 5.3), which `poll` reports readable when the child ends
and which `waitid(P_PIDFD)` reaps. That was checked on this kernel with
`posix_spawn` and `sleep 0.2`. None of this needs a thread.

**So `poll` goes in the loop §NA7 described.** Today `geng_run_main` does this:
drain the run queue, and when it is empty, `nanosleep` to the earliest timer,
or report the stall. With `os`, the sleep becomes `poll` over every descriptor
some process waits on, with the earliest timer as the timeout. The stall rule
becomes "no timer and no descriptor being waited on". A regular-file call runs
in place, as P7 has it. A worker thread is the known way out if a program shows
the latency, and the only way out for a network filesystem. Because `Os.File`
is opaque (`concurrency-native.md` §N5), moving a call to a worker changes no
signature.

A worker thread would be a second thread in a Boehm program. D489 already runs
`main` on a thread made by `GC_pthread_create`. A worker that only makes system
calls into a buffer the requesting process keeps reachable does not need to be
registered with Boehm, but one that allocates does.

---

## OS5 · Starting a process

`ChildProcess` is used by six projects: the CLI runs `git`, the C compiler and
the program it just built, and `gren-coverage-node` runs the program under test.
`spawn.c` starts `/bin/true` and waits for it, 1,000 times, after first
touching a heap of 10 MB or 1 GB. It does this by `fork` and `execve`, and by
`posix_spawn`. `spawn.js` does the same on node, with `spawn`, as
`ChildProcess.spawn`'s extern calls it, and with `spawnSync`:

| | heap 10 MB | heap 1 GB |
|---|---:|---:|
| `fork` + `execve` | 1.05 ms | **33.3 ms** |
| `posix_spawn` | 0.60 ms | **0.60 ms** |
| node `spawn` | 1.90 ms | 34.3 ms |
| node `spawnSync` | 2.08 ms | 34.6 ms |

`fork` copies the parent's page tables, so its cost grows with the heap. Node
forks too, because libuv's `uv_spawn` uses `fork` on Linux. glibc's
`posix_spawn` uses `clone(CLONE_VM | CLONE_VFORK)` and copies nothing, so its
cost does not depend on the heap. A Geng program that holds a large live
heap, a compiler for one, and starts a child per file would pay node's 34 ms
every time with `fork`.

**So `os` starts a process with `posix_spawn`.** It also leaves nothing to get
wrong between `fork` and `exec` in a program that has Boehm's threads.
`posix_spawn_file_actions` covers what the six projects ask for: a working
directory (`addchdir_np`, glibc 2.29), a replaced environment, and
`stdin`/`stdout`/`stderr` inherited, sent to `/dev/null` or made pipes. `run`'s
duration limit (`RunDuration`) is a timer that kills the child. Its output
limit (`maximumBytesWrittenToStreams`) is a count kept on the pipes.

`ChildProcess.run`'s `Shell` option (`DefaultShell` is `/bin/sh -c`) is P5
rule 3's problem: a shell's syntax is a platform's. Node spells it `shell:
true` everywhere, and gets `cmd.exe` on Windows. `os` can keep the option and
say that what the shell accepts is the platform's.

---

## OS6 · Operating-system strings are bytes

On Linux, a file name, a program argument and an environment variable are byte
strings with no encoding. `open-items.md`'s M7 entry registers that Geng hands
them over only as `String`, repaired to UTF-8, and that Gilbert may run in an
EUC-KR locale. `m2-interop.md` §EI15.3 measured the BEAM's side. Node's was
measured here with two files in one directory, `café` written in UTF-8 and the
Latin-1 bytes `caf\xE9`:

| node reads | it gets | and then |
|---|---|---|
| `readdirSync` of the directory | `café`, and `caf�` (bytes `63 61 66 EF BF BD`) | reading `café` gives its contents; **reading `caf�` fails with `ENOENT`** |
| `process.argv` holding `FF 78` | `�x` | the argument's bytes are gone |
| `process.env` holding EUC-KR `B0 A1` (가) | `��` | the value's bytes are gone |

The first row is the one that matters for `os`. **A directory listing hands a
program a name that it cannot then open**, and a formatter walking a tree that
holds such a file would report it missing. Node's own API can take a `Buffer`
for a path and give `{ encoding: "buffer" }` listings, and `node`'s
`FileSystem` uses neither.

So, for `os`:

- **`Path` holds the platform's bytes.** On Linux that is the byte string. On
  Windows it would be the UTF-16 units, as Rust's `OsString` does it. `append`,
  `parent`, `filename` and `extension` split on the separator byte, which is
  never part of a multi-byte UTF-8 or EUC-KR character. So every path a
  listing gives back opens, whatever its bytes. `toString` repairs to UTF-8
  with U+FFFD, for printing. `toBytes` and `fromBytes` are exact.
  `Eq` and `Ord` compare bytes on Linux, which is P6's "platform-defined".
- **Arguments and environment variables come both ways**, as M7 asks: the
  `String` form, repaired as today's are, and the `Bytes` form beside it,
  with the decoding left to the program. M3 would build the API that M7 would
  otherwise have to replace.

---

## OS7 · `Stream`

`geng/stream` is `runtime = "any"`, but it is Web Streams. Its 604 lines of Geng
call 16 `js` rows in 239 lines of `Stream.js`, and it has no other
implementation. In `node` it is what `stdin`, `stdout` and `stderr` are, and a
child's pipes, `readFileStream` and `writeFileStream`, and an HTTP body.

What the census says the tree needs from it:

- **`stdout`**: 20 projects write lines to `env.stdout` with
  `writeLineAsBytes`. Every one is a benchmark or a test runner that predates
  `Console`, and D281 left their writers alone on purpose. `Console.write` is
  the portable way, and it is already native (§NA6).
- **`stdin`**: the CLI reads a yes or no from it (`PackageBump`), and
  `bench/json/fast` reads a document.
- **A child's pipes**: the CLI uses `ChildProcess.streams` once.
- **Transformations**: `gzip` and `textDecoder` are in `compiler-node`'s package
  download, which is HTTP and so post-M3 (`Os.Net`).

**A Geng body cannot implement it.** A `Stream` is a queue with a parked
reader and a parked writer: the writer waits for room, which is backpressure.
Core's `Source` has the parked reader, but only a host can emit into one (F4),
so nothing written in Geng can be the other end. Natively that makes `Stream` a
set of C rows: a bounded queue in the runtime, with its two waits as §E18
waits, plus `customTransformation`, which is handed a Geng function and so is
§NA31's open "a `c` row handed a Geng function". It is a separate piece of work
from `os`.

What `os` needs instead is **reading and writing a handle in pieces**, and P5's
`Os.File` already is that: `read` answers the next chunk, and an empty chunk at
the end. The same handle type serves a file, a pipe to a child, and `stdin`.
The difference is only where the call runs (OS4). A `Stream` over a handle can
be added once `Stream` has native rows, as `node` builds its streams over its
descriptors.

---

## OS8 · Errors

P5's `Error` is `{ kind : ErrorKind, operation : String, path : Maybe Path,
detail : String }`, with Rust's `ErrorKind`. Node's `FileSystem.Error` is
`{ path, code, message }`, with 12 predicates over `code`. The census says
programs do two things with an error: print it (74 sites) and ask whether it
is not-found (6) or already-exists (1). Both are served by the kind. The
`errno` mapping, after Rust's `decode_error_kind`:

| `ErrorKind` | Linux `errno` |
|---|---|
| `NotFound` | `ENOENT` |
| `PermissionDenied` | `EACCES`, `EPERM` |
| `AlreadyExists` | `EEXIST` |
| `NotADirectory` | `ENOTDIR` |
| `IsADirectory` | `EISDIR` |
| `DirectoryNotEmpty` | `ENOTEMPTY` |
| `WouldBlock` | `EAGAIN` |
| `Interrupted` | `EINTR` (retried by the row, so a program should not see it) |
| `StorageFull` | `ENOSPC`, `EDQUOT` |
| `InvalidPath` | `ENAMETOOLONG`, `ELOOP`, `EINVAL` on a path |
| `Other` | everything else, with `strerror` in `detail` |

`Interrupted` and `WouldBlock` describe the mechanism rather than the outcome,
and with OS4's design neither reaches a program. P5 listed them after Rust's
enum, where they exist for callers of raw non-blocking I/O, and `os` has no
such callers. **Keeping them in the type is a promise nothing will keep**, so
the survey's leaning is to drop both.

`node-filesystem` and `node-childprocess` print node's codes (`ENOENT`) in
their expected output. An `os` twin prints the kind.

---

## OS9 · The environment, capabilities and exit

- **Arguments are not wired.** `geng_run_main(int argc, char **argv, void
  *task)` discards both. The row that answers them is small. What it answers
  is OS6's question.
- **Capabilities** follow `node`'s shape: an opaque `Permission` per module
  that touches the world (`File`, `Directory`, `Process`), minted by a
  `@capability` `initialize` that only the application can call (D258).
  Reading the environment is `@capability` as `Node.getEnvironment` is. `node`
  has three permissions (`FileSystem`, `ChildProcess`, `Terminal`). P4 leaves
  the granularity open. One permission for files and directories together is
  `node`'s choice, and the census has no program that holds one without the
  other.
- **Exit.** `Os.setExitCode` exists (D509), with its `Int` or `UInt8` question
  still open (§NA27). An `exit` that ends the program at once (`Node.exit`,
  `exitWithCode`, which no program outside the corpus uses) has to flush what
  `Console` wrote, and that is §NA26's undecided stdio question. A native
  `exit` makes that question concrete: `fflush` and then `_exit`, or
  `write(2)` everywhere and nothing to flush.
- **Platform and architecture.** `node-process` asks for them and P5 does not
  list them. Two projects in the census ask for the platform, to choose a path
  syntax, which is OS3's `fromWin32String` question and goes away with it.
- **`Terminal.describe`** (is `stdout` a terminal, and its width) is used by
  every test runner, for colour. It is `isatty` and `TIOCGWINSZ`, and is
  portable in meaning.

---

## OS10 · Where `os` sits: its own API, or the portable one

§NA34.1 leaves this open: whether `os` should be a platform package that
`node` and `beam` could also implement, so that most applications would need no
`[runtime.R]` table under D519. The measurements bear on it:

- **The BEAM has no file API.** `geng/beam` has processes, servers, tables and
  application configuration, and nothing for files, directories or child
  processes. A BEAM program that needs a file today writes its own `erlang`
  row. So `os`'s API with `erlang` rows would be the BEAM's first file API, not
  a second one.
- **`node`'s API is what 14 projects are written against**, and P5 and P6 differ
  from it in ways that are fixes, not taste: OS3's `Path`, OS6's bytes, OS8's
  kinds, OS5's `posix_spawn` (behind the same signature). The 43 values of OS2
  each have a `node` call that implements them. Given `js` rows, `os`'s API
  would run on node over `fs`, with `Buffer` paths for OS6.
- **The API's size is set by the census, not by `node`'s surface.** 43 values
  cover every program in the tree outside the corpus. `node`'s 156 include HTTP,
  WebSockets, watching, signals and ownership. Those stay in `node`, or move
  to a `linux` package (P5 rule 3, D24).

So **`os`'s API can be written portable from the start**. It can be written to
P5 and P6, with every value checked against a `node` call and an Erlang
`file`/`os`/`open_port` call before it lands, and built with `c` rows only at
M3. §NA34.1's hierarchy question, whether `os` widens or a level goes above
it, is D24's and does not have to be settled first. What must not happen is
an `os` API that only C can implement.

---

## OS11 · The corpus

§NA4's six `node` cases are the first corpus, as §NA12 said. Each gets an
`os` twin that `geng-c` runs:

| `node` case | `os` twin needs |
|---|---|
| `node-filepath` | `Path` from and to strings, `parent`, `append`, `filename`, `extension` |
| `node-filehandle-metadata` | `open`, `metadata`, `close` |
| `node-process` | arguments, variables, the exit code |
| `node-childprocess` | `run`: success, failure in the program, failure to start, working directory, environment, duration, output limit |
| `node-filesystem` | read, write, list, move, remove, a temporary directory, errors with their path and kind |
| `node-childprocess-spawn` | `spawn` with pipes, reading a pipe beside a timer, `wait`, `kill`, failure to start. This is the case that needs OS4's `poll` |

And the cases the documents have owed since M1b:

- **`reject/no-file-leak`** (`concurrency-native.md` §N9.8, `m1b-bracket.md`):
  an `os` program whose body fails closes its file, on every backend.
  Natively, "closed" is checkable: a failing body in a loop of 10,000 opens
  under `RLIMIT_NOFILE` 256.
- **`accept/path-equality`** (P9): the same path with different case compares
  by the platform's rule. On Linux, only `Linux` can be run, so the case holds
  byte equality there, and the other platforms' rows wait for their ports.
- **A name that is not UTF-8** (OS6): list a directory holding `caf\xE9`, open
  what the listing gave, and read it back. Node fails this, so the `node`
  twin records it as a divergence.
- **An argument and a variable that are not UTF-8**, as
  `interop/platform` does on the BEAM, run under `LANG=C` and under a UTF-8
  locale.

---

## OS12 · For Gilbert

1. **Is `os`'s API the portable one (OS10)?** It would be written to P5 and
   P6, sized by the census, each value checked against a `node` and an Erlang
   call, with `c` rows only at M3. The other way is `node`'s API copied
   natively, which gives a port by swapping one dependency, at the cost of
   node's `Path`, errors and lost file names. *Leaning: portable, with
   §NA34.1's hierarchy question left to D24.*
2. **Where a file call runs (OS4).** Should regular-file calls run in place, with
   `poll` in the scheduler loop for pipes, `stdin` and a child's pidfd? The
   other way is a worker thread from the start. *Leaning: in place plus
   `poll`. In place is 3× faster than a worker on a walk, and the worker is a
   change behind an opaque handle when a program shows the latency. The
   register gets the network-filesystem case.*
3. **`Path` and operating-system strings are bytes (OS6).** Should `Path` hold
   the platform's bytes and give `toString` (repaired), `toBytes` and
   `fromBytes`, with arguments and variables in both forms? This answers M7's
   entry for `os` now. *Leaning: yes.*
4. **No `Stream` in `os` at M3 (OS7).** Should `os` have handles that are read
   and written in pieces, for files, pipes and `stdin`, with native `Stream`
   rows as their own later piece? *Leaning: yes.*
5. **`ErrorKind` without `WouldBlock` and `Interrupted` (OS8).** *Leaning:
   drop both.*
6. **Processes start with `posix_spawn` (OS5).** This is not a question of
   API, only of how it is built, and it is listed so that it is seen: node
   pays 34 ms a child at 1 GB.
7. **§NA26 comes due with `exit`.** An `Os.exit` that ends the program at
   once has to decide what happens to what `Console` buffered. *No leaning:
   Gilbert postponed it (§NA26), and this is where it comes due.*

## OS13 · The order, once answered

1. The runtime: `poll` in `geng_run_main`'s loop, with a descriptor wait as a
   §E18 wait beside the timer heap, the stall rule widened, and `argc`/`argv`
   kept. `core`'s corpus must not move.
2. `Os.Path`, pure Geng over bytes, and `node-filepath`'s twin.
3. `Os.Env` (arguments, variables, exit) and `node-process`'s twin.
4. `Os.File` and `Os.Directory`, and the twins of `node-filesystem` and
   `node-filehandle-metadata`, `no-file-leak`, and the non-UTF-8 name.
5. `Os.Process`: `run`, then `spawn` with pipes, and the twins of
   `node-childprocess` and `node-childprocess-spawn`.
6. `gren-format` natively: §NA32's last macro benchmark, and the fourth program
   of D525's memory survey.

## OS14 · The decisions, 2026-09-29

Gilbert took the leanings on §OS12's first six questions. The seventh had no
leaning and stays open: what an `exit` that ends the program at once does with
what `Console` buffered is §NA26's question, and it has to be answered before
§OS13's third step builds `exit`. *Answered the same day as D532 (§OS15): `Console` is unbuffered.*

- **D526 · `os`'s API is the portable one.** It is written to P5 and P6, and
  sized by §OS2's census rather than by `node`'s surface. Every value is
  checked against a `node` call and an Erlang `file`, `os` or `open_port` call
  before it lands, so that `js` and `erlang` rows can be added later. It is
  built with `c` rows only at M3. §NA34.1's question, whether `os` widens in
  D24's hierarchy or a level goes above it, is left to D24.
- **D527 · A regular-file call runs in place, and `poll` joins the scheduler.**
  `geng_run_main`'s sleep becomes `poll` over every descriptor a process waits
  on, with the earliest timer as its timeout. A pipe, `stdin` and a child's
  pidfd are waited on there, and the stall rule becomes "no timer and no
  descriptor". A worker thread for regular files waits for a program that
  shows the latency (§OS4; in the register).
- **D528 · `Path` and operating-system strings are bytes.** `Path` holds the
  platform's bytes: `toString` repairs to UTF-8 with U+FFFD, `toBytes` and
  `fromBytes` are exact, and `Eq` and `Ord` compare bytes on Linux. Arguments
  and environment variables come as `String`, repaired, and as `Bytes`. This
  answers `open-items.md`'s M7 entry for `os`.
- **D529 · No `Stream` in `os` at M3.** Files, pipes to a child and `stdin`
  are handles read and written in pieces, where `read` answers the next chunk
  and an empty one at the end. Native `Stream` rows are a later piece of their
  own, and a `Stream` over a handle comes with them.
- **D530 · `ErrorKind` has no `WouldBlock` and no `Interrupted`.** Neither can
  reach a program: `EAGAIN` on the runtime's own descriptors parks the process
  until `poll` says it is ready, and `EINTR` is retried by the row. A raw one
  that slipped through a row would arrive as `Other`, with the platform's
  message in `detail`, which is where a row's bug belongs. Geng has no
  `#[non_exhaustive]`, so a kind that cannot happen is a dead arm in every
  exhaustive match. A later non-blocking API answers "not ready" in its own
  result type, not as an error kind.
- **D531 · A process starts with `posix_spawn`.** Its cost does not grow with
  the heap (§OS5), and nothing runs between `fork` and `exec` in a program with
  Boehm's threads.

## OS15 · `Console` is unbuffered (D532)

Gilbert, 2026-09-29, answering §OS12's seventh question: make `Console`
unbuffered. The fault is §NA26's. D489's handler ends a program that ran out of
stack with `_exit`, which flushes nothing, so when standard output was a file
or a pipe, whatever `Console.write` had put in stdio's buffer was lost with the
program.

**D532 · `Console.write` and `writeErr` are `write(2)` to descriptor 1 or 2,
until every byte is taken.** What §NA6 said and §NA24 did not build. A write
interrupted by a signal is retried. A write that would block, because a parent
that shares the descriptor made it non-blocking, waits in `poll(2)` until the
descriptor can take more. Any other failure drops the rest, since `Console`
cannot fail. The task completes once the bytes are in the file, the pipe or the
terminal, so `exit` has nothing to flush, and neither has the fault handler.
This is Go's `os.Stdout` (§NA26). A program that wants a buffer builds its
text first and writes it once.

The rows are `core`'s `src/Ext/geng_core_console.c`. `writeErr` no longer
flushes standard output first, since nothing holds it. The runtime's own
messages (the stall, a crash, `Debug.log`, `Log`'s lines) still go through
stdio's `stderr`, which C leaves unbuffered, and still `fflush(stdout)` first,
which is now a no-op for anything `Console` wrote.

**How it is held.** `accept/os-stack-crash` is `main-crash-exit-status`'s
native twin, owed since §NA24. It writes a line and then recurses until the
stack runs out, and demands the line, status 1 and D489's message as the first
line of standard error. The harness reads standard output through a pipe. With
the stdio rows the case fails on both `geng-c` and `geng-c-gc`: the output is
empty. Node's case recurses with `1 + deeper (n + 1)`, which clang makes a loop
at `-O2`. The twin pushes onto an array after the call returns, which no C
compiler can turn into a loop, and has a base case that is never reached,
because without one clang refuses the function (`-Winfinite-recursion`).

**Measured** with `bench/os-survey/console.py`: `console/src/Lines.geng`
writes 100,000 lines, 2.5 MB, one `Console.write` each, best of seven:

| | `/dev/null` | a file | a pipe |
|---|---:|---:|---:|
| native, stdio's buffer (before) | 52 ms | 57 ms | 52 ms |
| native, `write(2)` (D532) | 95 ms | 145 ms | 133 ms |
| node | 191 ms | 249 ms | 216 ms |

So a system call per write costs 0.4 to 0.9 µs, which is up to 2.5× the
buffered time for a program that does nothing but write short lines. That is
still faster than node, which writes to a file or a pipe on every call as well.

## OS16 · Step 1: `poll` in the scheduler's loop

§OS13's first step, built 2026-09-29 as D527 has it, in
`packages/c-backend/runtime/geng_rt.c`.

**A descriptor wait is a timer's twin.** `geng_io_wait(fd, events, ready,
env)` registers one, and `geng_io_cancel` stops one that has not run. It is
one-shot, as a timer is: `ready` runs once from the loop with poll(2)'s
`revents`, which carry `POLLHUP` and `POLLERR` whatever was asked for, and a
row that wants more waits again. A row makes its descriptor non-blocking and
waits here on `EAGAIN`. That is D530's promise that `WouldBlock` never reaches
a program. Cancelling marks the wait and takes its `ready` away, and the loop
drops marked waits before it next polls, so a cancel costs nothing and is safe
from inside another `ready`.

**The loop.** When the run queue is empty it drops cancelled timers and
cancelled waits. If neither a timer nor a wait is left and `main` has not
completed, that is the stall, and the message and status 1 are D263's as
before. Otherwise, with a wait registered, it calls `ppoll` with the earliest
timer's deadline as the timeout, at nanosecond resolution, or with no limit
when there is no timer. It hands on every ready descriptor in the order the
waits were registered, and each `ready` runs what it wakes to its end, as a
timer's `fire` does. Then it fires the earliest timer if its deadline has
passed, read afresh, since a `ready` may have cancelled it or ended `main`.
With no wait registered it sleeps in `nanosleep` exactly as before, so a
program that only uses timers takes the path it took.

**The arguments are kept.** `geng_run_main` stores `argc` and `argv`, and
`geng_argc()` and `geng_argv()` answer them to the rows §OS13's third step
writes.

**How it is held.** Nothing in `core` or the corpus waits on a descriptor
until `Os.File` and `Os.Process`. `harness/c-runtime/loop.c` drives the loop
from C, through the runtime's own calls, as a row will. `native.py` builds it
under its three compiles and runs six scenarios, each as its own process:

| scenario | what it holds |
|---|---|
| `order` | a 0 ms timer, then a 20 ms timer that writes into a pipe, then the wait on the pipe's other end |
| `timer-beside-io` | a timer ends `main` while a wait on a pipe that nothing writes is still registered |
| `cancel-in-round` | two pipes ready in one `poll`; the first `ready` cancels the second, which does not run |
| `hangup` | a wait on a pipe whose write end is closed is answered with `POLLHUP` |
| `io-only` | no timer, a wait that another thread answers after 50 ms: the loop waits and does not stall |
| `stall` | a wait registered and cancelled, and no timer: the stall message and status 1 |

Each checks the arguments were kept. With the cancel's `ready = NULL` removed,
`cancel-in-round` fails with `saw "a b"`. A loop that never fires a timer while
a wait is registered, which this step's first draft was, hangs
`timer-beside-io`, and the harness gives each scenario 10 s.

`Console`'s rows (D532) still wait in their own `poll` when standard output
would block, holding the scheduler. A parent that makes the descriptor
non-blocking is rare, and D532 chose that. Parking the writer on a
`geng_io_wait` is possible now, if a program shows the need.

## OS17 · Step 2: `Os.Path` over bytes (D533)

§OS13's second step, built 2026-09-29: `packages/os/src/Os/Path.geng`, pure
Geng, and `Os.Internal`, which is not exposed and holds what `os` needs of
`Bytes` that `core` does not give: a byte by its index, a slice, and the
repair to text. `accept/os-path` is `node-filepath`'s twin, and runs on
`geng-c` and `geng-c-gc`.

**D533 · What a `Path` is.** D528 said bytes; these are the rules that were
left to the build.

- **Exact at the edges, plain in between.** `toBytes (fromBytes b) == b` for
  every `b`, and `fromString` keeps its text, trailing separator and all. A
  path that `parent`, `append`, `withExtension` or `relativeTo` makes is
  written plainly: its components joined by one separator, after one for the
  root. Rust's `parent` keeps the prefix as written; nothing in §OS3's census
  depends on that, and keeping it costs an offset array on every path.
  *Reviewed by Gilbert 2026-10-01 and changed, as D548 (§OS23): with a `Path`
  bytes and a slice a view, `parent` and `append` keep the bytes as written
  and cost nothing more, and are faster. Equality stays the components'.*
- **Components.** Repeated separators, a `.` and a trailing separator are not
  components. **`..` is one, and nothing resolves it**, because when `a` is a
  link to `x/y`, `a/..` is `x`: node's `fromPosixString` normalizes
  `a/../b` to `b`, which is wrong for that tree. This is Rust's
  `components()`, except that a leading `./` is dropped as well, so `./a`
  equals `a`. *Reviewed by Gilbert 2026-10-01 and kept.*
- **Equality and order are the components'** (P6's "platform-defined"). On
  Linux, a component compares by its bytes, so `a` and `A` differ (P9). Absolute
  paths come first, then component by component, a prefix first. Comparing
  components rather than the whole byte string puts a directory just before
  what it holds: `a`, `a/b`, `a-b`, where the bytes would give `a-b` before
  `a/b`. *Reviewed by Gilbert 2026-10-01 and kept.*
- **`append child base`** takes the child as relative to the base even when it
  is absolute, as node's `append` does and Rust's and Python's `join` do not:
  a name read from outside cannot reach out of the directory it is appended
  to by starting with `/`. It can still name `..`. *Reviewed by Gilbert
  2026-10-01 and kept, with the reason changed (§OS23): `append` never
  discards its base. It is not a fence, since `..` still leaves.*
- **Text is repaired by maximal subparts.** `toString`, `filename` and
  `extension` give U+FFFD for each maximal subpart of a sequence that is not
  UTF-8 (Unicode §3.9, WHATWG's decoder, JavaScript's `TextDecoder`), so
  `E2 82` is one U+FFFD and `ED A0 80` three. `geng/beam`'s `text` gives one
  per byte; see the register.
  *Reviewed by Gilbert 2026-09-30 and kept, as D547 (§OS22): the repair moves
  to `core` as `Bytes.toStringLossy`, and the BEAM changes to match. With it,
  D546: every operating-system string `os` handles can be had as bytes.*
- *Reviewed by Gilbert 2026-09-30, in part.* On the two representations below:
  a `Path` is bytes, and `Text` exists only because `core` has no cheap way to
  read a byte, so `Path` is to become bytes alone once `core` has one. First a
  survey, `m3-bytes-access.md`, which finds `get` and `slice` 20× to 100×
  `Bytes.Decode` on every backend and a byte `Path` level with `Text`
  natively. Point 5, the repair, was reviewed the same day (§OS22), and the
  other four on 2026-10-01 (§OS23).
- **The surface** is §OS3's: `fromString`, `toString`, `fromBytes`, `toBytes`,
  `isAbsolute`, `components`, `filename` (with its extension, Rust's
  `file_name`), `extension`, `parent`, `append`, `withExtension` and
  `relativeTo` (Rust's `strip_prefix`). P6's `join` is `append`, node's name.
  There is no Win32 parse: a path is in the platform's syntax (§OS3).

**Two representations.** A first version held every path as its bytes and
split them with `Bytes.Decode`, one `unsignedInt8` at a time, since `core`
exposes no other way to read a byte. `bench/os-survey/path.py` measures
100,000 paths of 40 bytes, natively against the same work on node's
`FileSystem.Path`, best of seven, where each step includes building the
string (the `strings` row):

| | strings | `fromString` | `filename`, `extension` | `parent` | `append` |
|---|---:|---:|---:|---:|---:|
| bytes through `Bytes.Decode` | 17 ms | 955 ms | 563 ms | 1,401 ms | 1,199 ms |
| bytes, with a UTF-8 path split as a `String` | 17 ms | 129 ms | 104 ms | 143 ms | 115 ms |
| **`Text` and `Raw` (built)** | 18 ms | **74 ms** | **64 ms** | **90 ms** | **75 ms** |
| node, `FileSystem.Path` | 16 ms | 74 ms | 67 ms | 91 ms | 59 ms |

The first was 9.5 µs a parse, most of it Boehm allocating the decoder's
state for each byte. So a `Path` is one of two variants. `Text` is a path that
is UTF-8, which is almost every path, held as its `String` and its
components as `String`s, and it does all its work with `String`'s primitives.
A code point order is UTF-8's byte order, so ordering by `String` is ordering by
bytes. `Raw` is one that is not, with its bytes and its components as `Bytes`,
and only it walks bytes. The two are never equal: a separator is never part of
a longer UTF-8 character, so some component of a `Raw` path is not UTF-8.
`toBytes` of a `Text` path encodes it again, which a row does once before a
call. What is left of node's lead on `append` is the `String.join` that writes
the plain form.

**How it is held.** `accept/os-path` has 48 rows: node-filepath's POSIX rows,
where they differ on purpose (a leading `./`, `..`, the trailing separator),
the parent chain to the root, `append` with a trailing separator, an absolute
child, an empty side and `..`, `withExtension` on a dot file and on `..`,
`relativeTo` on a longer name and on itself, equality over separators, case
and `..`, the order above, and a `Raw` path through every function, in a mixed
order with `café`, and through the repair's maximal subparts. With `Raw` dropped and bytes that are
not UTF-8 repaired on the way in, three rows fail: the exact round trip,
`append` and `withExtension` keeping the bytes. The other `Raw` rows print
text, which is the same either way.

## OS18 · Step 3: `Os.Env` (D534)

§OS13's third step, built 2026-09-29: `packages/os/src/Os/Env.geng` and its
rows in `src/Ext/geng_os_env.c`. `accept/os-env` is `node-process`'s twin,
and `accept/os-exit` is `interop/platform-exit`'s. The `Os` module is gone:
D509's stopgap `setExitCode` is `Os.Env.setExitCode`, as §NA27 said it would
move, and `accept/os-exit-status` and `bench/native-self` call it there.

**The surface is `Beam`'s**, which is `Node`'s without the platform, the
architecture and the streams (§OS9), with the bytes beside the text as D528
asks:

| value | type | as |
|---|---|---|
| `getEnvironment` | `Task x { args : Array String, argsAsBytes : Array Bytes }` | `Node.getEnvironment`, `@capability` (D258) |
| `getEnvironmentVariables` | `Task x (Dict String String)` | `Node.getEnvironmentVariables` |
| `getEnvironmentVariablesAsBytes` | `Task x (Array { name : Bytes, value : Bytes })` | Python's `os.environb`, Rust's `vars_os` |
| `exit`, `exitWithCode` | `Task x a`, `Int -> Task x a` | `Node.exit`, `Node.exitWithCode` |
| `setExitCode` | `Int -> Task x {}` | `Node.setExitCode` (D509) |

**D534 · What `Os.Env` answers.** The rules the build settled:

- **The arguments are those after the program's name**, as `Beam`'s are. The
  text and the bytes are two arrays of the same length, and the text is
  `Os.Internal.repair` of the bytes, so an argument is repaired by maximal
  subparts as a path is (§OS17): `E2 82 !` is one U+FFFD and `!`.
- **The bytes form of the variables is exact.** It is every entry of `environ`,
  in its order, a name that appears twice appearing twice, split at the first
  `=` after the entry's first byte, so `A=b=c` is `A` and `b=c`. An entry with
  no `=` there is not a variable and is left out, as Rust's `vars_os` and
  Python's `os.environb` leave it. So it is an array of pairs and not a
  `Dict`: `Bytes` has no `Ord`, and a `Dict` would lose a duplicate.
- **The text form is a `Dict` in which the first wins.** Where a name appears
  twice, or two names repair to the same text, the value kept is the first in
  the environment, which is the one C's `getenv` answers. `Node` and `Beam`
  build theirs with `Dict.fromStringPairs`.
- **Only the arguments are a capability.** `getEnvironment` is `@capability`
  as `Node`'s and `Beam`'s are, and the variables are not, as theirs are not.
- **The locale changes nothing.** The rows never call `setlocale` and read
  `argv` and `environ` as bytes. The built `os-env` program, run by hand with
  the case's arguments and variables under `LANG=C` and under `C.UTF-8`, wrote
  the same output, the case's.
- **`exitWithCode` is `geng_exit`**, which the runtime now has beside
  `geng_set_exit_status`: `fflush` of stdio's two streams and `exit` with the
  status, from the program's thread, as a crash ends the program with 1.
  `Console` holds nothing (D532), so what it wrote is written already, and
  `fflush` is for the runtime's own messages. Nothing still running is waited
  for: not a timer, not a descriptor wait, and not `main`. Its argument stays
  an `Int`, and §NA27's question is still open.

**Not built of P8's row.** The working directory waits for step 4, where a
`Path` first meets the file system. The platform and the architecture are not
in `os` (§OS9).

**How it is held.** `run.py` now runs a case's program with `case.json`'s
`args` and `env`, a byte that is not UTF-8 written as a lone surrogate
(`\udcff` for `FF`), as `beam.py` did for `interop/platform`. `accept/os-env`
passes six arguments (`café`, `FF x`, `E2 82 !` and an empty one among them)
and two variables (a value holding `=`, and EUC-KR's `B0 A1`), shows each as
text and as bytes, checks `PATH` and that every name of the bytes form is in
the text form, and ends with status 3. `accept/os-exit` sets 2, spawns a
process that exits with 5 after 10 ms while `main` sleeps for a minute, and
demands `before`, status 5 and nothing after the exit. Both pass on `geng-c`
and `geng-c-gc`. With the arguments decoded strictly instead of repaired,
`os-env` fails on the two that are not UTF-8, and with an `exitWithCode` that
only sets the status, `os-exit` times out, since `main` sleeps on. Neither case holds
the first-wins rule: `run.py` hands a program its environment from a Python
`dict`, which cannot hold a name twice.

## OS19 · Step 4: `Os.File` and `Os.Directory` (D535)

§OS13's fourth step, built 2026-09-29: `packages/os/src/Os/File.geng`,
`Os/Directory.geng` and `Os/Error.geng`, with their rows in `src/Ext/`
(`geng_os_file.c`, `geng_os_directory.c`, `geng_os_error.c`, and `geng_os.h`,
which they share). `Os.Env` gains the working directory and the home
directory, which §OS18 left for this step. The twins are `accept/os-filesystem`
for `node-filesystem` and `node-filehandle-metadata` together,
`accept/os-no-file-leak` for §N9.8's `reject/no-file-leak`, and
`accept/os-non-utf8-name` for §OS6's first row. §N9.8 filed the leak case under
`reject/`, but a program that runs and prints is an accept case.

**The surface**, sized by §OS2's census: every value a program in the tree uses
of `FileSystem`, with the handle calls P5 lists and without links, ownership,
times and watching, which only the corpus uses. D526 asks for each value to be
checked against a `node` call and an Erlang call before it lands. Each is
below, and the Erlang calls marked † were run on this machine's OTP 27:

| value | node | Erlang |
|---|---|---|
| `File.readFile`, `writeFile`, `appendFile` | `fs.readFile`, `writeFile`, `appendFile` with a `Buffer` path | `file:read_file`, `file:write_file` (with `[append]`) |
| `File.copy` | `fs.copyFile` | `file:copy`, and `file:change_mode` for the permissions |
| `File.move` | `fs.rename` | `file:rename` |
| `File.remove` | `fs.unlink` | `file:delete` |
| `File.exists` | `fs.stat`, `ENOENT` and `ENOTDIR` answering `False` | `file:read_file_info`, `enoent` and `enotdir` answering `false` |
| `File.realPath` | `fs.realpath` with `{ encoding: "buffer" }` | none: OTP has no `realpath`, so a row walks the path with `file:read_link_info` and `file:read_link_all` |
| `File.metadata`, `linkMetadata` | `fs.stat`, `fs.lstat` | `file:read_file_info`, `file:read_link_info`, with `{time, posix}` |
| `File.open` | `fs.open` with numeric flags | `file:open` with `[raw, binary]`, `exclusive` for `ExpectMissing`; `ExpectExisting` for writing has no flag, and is a `read_file_info` before the open, which races |
| `File.read`, `write` | `fs.read` and `fs.write` at a position the row keeps, since node has no `seek` | `file:read(Fd, 65536)`, `eof` answering none; `file:write` |
| `File.seek` | the row's own position | `file:position` |
| `File.setLength` | `fs.ftruncate` | `file:position` to the length, `file:truncate`, and back, since `truncate` cuts where the device is |
| `File.handleMetadata` | `fs.fstat` | `file:read_file_info` on the device † |
| `File.close` | `fs.close` | `file:close` |
| `Directory.create`, `createAll` | `fs.mkdir`, with `{ recursive: true }` | `file:make_dir`, `filelib:ensure_path` † |
| `Directory.list` | `fs.readdir` with `{ withFileTypes: true, encoding: "buffer" }` | `file:list_dir_all` †, which gives a name that is not UTF-8 as a binary, and `file:read_link_info` for each kind |
| `Directory.remove`, `removeAll` | `fs.rmdir`, `fs.rm` with `{ recursive: true }` | `file:del_dir`, `file:del_dir_r` † |
| `Directory.temporary`, `makeTemporary` | `os.tmpdir()`, `fs.mkdtemp` | `os:getenv("TMPDIR")`; OTP has no `mkdtemp`, so a row makes a random name until `file:make_dir` does not answer `eexist`, and sets mode 0700 |
| `Env.workingDirectory`, `homeDirectory` | `process.cwd()`, which is a `String`, so a directory that is not UTF-8 loses its bytes; `os.homedir()` | `file:get_cwd`, `os:getenv("HOME")` |

**D535 · What `Os.File` and `Os.Directory` answer.** The rules the build
settled:

- **An error is its kind, the call, the path and the platform's words.** A
  row the platform refuses fails with `errno` and nothing else, because a Geng
  record's layout is the backend's and a row does not build one.
  `Os.Internal.Row` asks two more rows for the code's kind, mapped in C as
  §OS8's table has it without D530's two, and for `strerror`'s text, and
  builds the `Error` with the call's name as `operation` and the path it was
  handed. A call with two paths says which one: `copy` adds `2^20` to a code
  about its second path. `rename(2)` does not say, so a failed `move` names
  `from`, as node's does. A path holding a NUL, which no C call can take, is
  `InvalidPath` (the row's own code, -1). `EINVAL` is `Other`: §OS8 put it
  under `InvalidPath` "on a path", and no row here can tell whether it was.
- **One `Permission` serves both modules.** It is `Os.File.Permission`, minted
  by `@capability Os.File.initialize` (D258), and `Os.Directory` takes it, as
  node's `FileSystem.Permission` serves `FileHandle` (§OS9).
- **A listing answers paths, in order.** `Directory.list` gives each entry's
  path, the directory's with the name appended, as Rust's `read_dir` does.
  node's `listDirectory` gives the bare name (found writing `walk/node`, whose
  first draft failed with `ENOENT`). `.` and `..` are left out, the entries are
  sorted by their bytes, which is `Os.Path`'s order for one component, so a
  listing is the same on every run and every file system, and each carries its
  `Kind` from the entry's `d_type`. A link is `Link` whatever it leads to. A
  file system that does not fill `d_type` gets an `lstat`.
- **`Kind` is `File | Directory | Link | Other`.** Sockets, devices and pipes
  are `Other`, which is what P5's rule 3 leaves of node's six. `Metadata` is
  the kind, the size as an `Int64` (P5 rule 5), and the times of the last
  change and the last read, to the millisecond. It has no creation time, which
  nothing in the census reads and Linux gives only through `statx`, and no
  owner or device, which are P5's `linux` package's.
- **`exists` is `False` for `ENOENT` and `ENOTDIR`**: nothing is at
  `a.txt/x` when `a.txt` is a file. Any other failure is an error, since the
  answer is not known. This is Rust's `try_exists` with `ENOTDIR` added, and
  node's `checkAccess []` answered as a `Bool`, which is how 16 sites use it.
- **`createAll` succeeds when the directory is there**, as `mkdir -p` and
  Rust's `create_dir_all` do; a file where a directory should be is
  `AlreadyExists` at the end and `NotADirectory` on the way. **`removeAll`**
  removes a file, a link or a tree, depth first, never following a link
  (`nftw` with `FTW_PHYS`), and nothing there is `NotFound`, as Rust's
  `remove_dir_all` and not as `rm -f`.
- **A handle is opaque, and a closed one cannot reach a descriptor.** A
  `Handle` wraps an `Extern.Handle` over a C struct holding the descriptor
  (P5 rule 1), and `close` sets it to -1, so a handle used after `close` fails
  with `EBADF`, `Other`, and never reads a file that a later `open` was given
  the same number for. `close` gives the descriptor up even when close(2)
  fails, as Linux does. `open` takes an `Access`, `ForRead`, `ForWrite` or
  `ForReadAndWrite`, and for writing a `Creation`, node's four under clearer
  names. `withHandle` is `Task.bracket` over `open` and `close` (D57), and is
  the way to use a handle.
- **`read` answers the next piece**, at most 65,536 bytes, and none at the
  end (D529). `readFile` reads the whole file into one block sized by `fstat`
  and grows it when the size was wrong, as `/proc`'s are. The contents are in
  a block Boehm does not scan (`geng_alloc_atomic`).
- **The temporary directory is `TMPDIR`, or `/tmp`**, as Rust's `temp_dir`
  answers. `makeTemporary prefix` is mkdtemp(3) there, mode 0700. **The home
  directory is `HOME`, or the password database**, as Rust's `home_dir` is.
  Both are in `Os.Env`, as P5's table has the working directory there.

**How it is held.** All three cases pass on `geng-c` and `geng-c-gc`.

- `accept/os-filesystem` goes where `node-filesystem` goes, `metadata` of an
  open handle included, printing kinds where node prints codes (§OS8), and then
  through each kind a file call can meet: `AlreadyExists` from `create` and
  from an `open` that expects no file, `NotADirectory` from `createAll` through
  a file and from listing one, `IsADirectory` from reading and from unlinking a
  directory, `DirectoryNotEmpty`, `NotFound` naming the second of `copy`'s
  paths, `InvalidPath` for a NUL, and `Other` for a handle used after `close`
  and closed twice.
- `accept/os-no-file-leak` runs under a limit of 64 descriptors, which
  `case.json`'s new `open-files` sets with `ulimit -n` (this machine allows a
  million). It opens a file a thousand times through `withHandle` with a body
  that reads and then fails, and then opens it with `open` alone and closes
  nothing until an open fails. With a `withHandle` that closes only after a
  body that succeeded, the output is `61 bodies failed, then Other in open`.
- `accept/os-non-utf8-name` makes `café`, the Latin-1 bytes `caf E9` and a
  directory `d E9` through paths made from bytes, lists the directory, and
  reads each file and lists the directory by the path the listing gave, then
  moves the Latin-1 file to another name that is not UTF-8 and reads it there.
  With the listing's names repaired on the way in, node's behaviour, it stops
  at the second entry with `NotFound in readFile`.

**Measured** with `bench/os-survey/walk.py`: `fsops.c`'s walk, which lists
every directory, asks the metadata of every entry, following links, and reads
every file, written in Geng on `os` (`walk/os`) and on node's `FileSystem`
(`walk/node`). Best of five, with the survey's C figures from §OS4 beside them:

| tree | `os`, native | node's `FileSystem` | C in place (§OS4) | node callback (§OS4) |
|---|---:|---:|---:|---:|
| the compiler's `src/` (3 directories, 25 files) | 1 ms | 6 ms | 0.2 ms | 1.5 ms |
| `/usr/include` (298 directories, 7,576 files, 83 MB) | **85 ms** | **470 ms** | 54 ms | 400 ms |

So the Geng walk is 5.5× node's, and 1.6× the C that reads every file into
one buffer it reuses. `perf` puts 78% of the Geng walk's samples in the kernel,
whose symbols this machine does not show, so what the kernel does with the
extra time was not measured. The walk allocates a new block for each of the
7,576 files, 83 MB in all, where `fsops.c` allocates nothing.

**Not built.** Links (`softLink`, `readLink`, `hardLink`), `changeTimes`,
permissions, ownership and watching, which no program in the census uses
(§OS2). A `Stream` over a handle (D529). A node twin of
`accept/os-non-utf8-name`, which would record node's `ENOENT` as a divergence.
A FIFO or a device opened with `Os.File` blocks the scheduler in `open` and
`read`, since every call here runs in place; see the register.

## OS20 · Step 5: `Os.Process` (D536)

§OS13's fifth step, built 2026-09-29: `packages/os/src/Os/Process.geng` and its
rows in `src/Ext/geng_os_process.c`, with `Os.File`'s `read` and `write`
taught to wait on a pipe. `accept/os-process-run` is `node-childprocess`'s twin,
and `accept/os-process-spawn` is `node-childprocess-spawn`'s.

**The surface** is `ChildProcess`'s, which §OS2's census found used as `run`
(13 sites), `spawn` (14), `waitForExit` (8), `streams` (4) and `kill` (2), with
node's names kept where the meaning is kept, so that a port changes what
changed and nothing else. D526's check against node and Erlang, with the
Erlang calls marked † run on this machine's OTP 27:

| value | node | Erlang |
|---|---|---|
| `run` | `child_process.execFile` with `encoding: "buffer"`, `maxBuffer` and `timeout` | `open_port({spawn_executable, os:find_executable(P)}, [{args, A}, {cd, D}, {env, E}, exit_status, binary])` †, which answers standard output and the status. It has no option for standard error apart: `stderr_to_stdout` merges it and `{stderr, _}` is `badopt` †. A row would give the child a temporary file for it |
| `spawn` | `child_process.spawn` with `stdio` `"inherit"`, `"pipe"` or `"ignore"` | the same `open_port`, `nouse_stdio` for `Integrated`; `erlang:port_info(Port, os_pid)` † names the child |
| `pipes`, and `Os.File.read`, `write` and `close` on one | the child's `stdin`, `stdout` and `stderr` streams | `port_command` and `{Port, {data, D}}`. A port closes its input only by closing itself (`port_close`), after which nothing it writes is read, so writing to `cat` and then reading what it wrote back needs a second port or a file |
| `waitForExit` | the `exit` event, a code or a signal | `{Port, {exit_status, S}}` † |
| `kill` | `subprocess.kill()`, `SIGTERM` | none: OTP has no call to signal another process, so a row runs `kill` on the port's `os_pid` |

`run` is written in Geng over `spawn`, the pipes, `waitForExit`, `kill` and a
`Process.sleep`, so a platform needs rows for the four and not for `run`.

**D536 · What `Os.Process` answers.** The rules the build settled:

- **No shell.** node's `Shell` option is gone, and with it `DefaultShell`,
  which joins the program and its arguments with spaces and hands the line to
  `/bin/sh`, so that an argument holding a space is two. What a shell accepts
  is the platform's (P5 rule 3), and a program that wants one runs it:
  `run permission "sh" [ "-c", line ]`. In §OS2's census the CLI's `git`,
  C compiler, `erl` and `escript` calls and `gren-coverage-node` ask for
  `NoShell`, the last three with a comment saying why. The rest take node's
  default without using a shell's syntax: `gren-format`'s test support (`ln
  -s` and the app under test), two test runners, and `geng run`'s `node
  <path>`, each passing a program and its arguments apart, which the shell
  splits again on a space.
- **A program is found as execvp(3) finds it**: a name with a `/` is a path,
  and one without is looked for in each directory of `PATH`, the first regular
  file that can be executed winning and `EACCES` answering when only files that
  cannot be were found. The lookup happens in the parent, before the spawn, in
  the `PATH` the options give the child when they give one, and otherwise in
  the program's own, as Rust's `Command` has it. `posix_spawnp` would search
  only the parent's.
- **The program and its arguments are `String`s**, as the census uses them.
  D528's bytes are what a program is handed; handing bytes on is registered.
- **A failure to start is an `Os.Error`**, `InitError` for `run`, whose path is
  the program's, or the working directory's when that was the trouble: the
  row opens the directory before the spawn and has the child change to it by
  its descriptor, so a missing directory is `NotFound` naming the directory.
  node answers `ENOENT` naming the program for both (checked).
- **`run`'s standard input is empty** (`/dev/null`). node's `execFile` gives
  the child a pipe that nothing writes and nothing closes, so `cat` under it
  waits until its `timeout` kills it (checked: 1,503 ms under a 1,500 ms
  limit).
- **`run` reads both outputs at once**, since a child blocked on a full pipe
  never closes the other, and holds each to `maximumBytesWrittenToStreams`, as
  node's `maxBuffer` is per output. A child past the limit is sent `SIGTERM`,
  its output is cut at the limit, and the run fails with `exitCode` -1
  whatever its status, as the fork's `node` answers (§H16). Past its
  `runDuration` a child is sent `SIGTERM` by a `Process.spawn`ed timer, and
  the -1 is the signal's; a child that catches it and exits with 0 has
  succeeded, where node reports the timeout whatever the child did.
- **A child is its pidfd.** `pidfd_spawn` (glibc 2.39) starts it and answers
  the descriptor, and a glibc without it uses `posix_spawn` and `pidfd_open`.
  `waitForExit` waits on the pidfd in the scheduler's `poll` (D527) and reaps
  with `waitid(P_PIDFD)`, keeping the code, so waiting twice answers the
  same. A signal's end is -1. `kill` is `pidfd_send_signal` with `SIGTERM`,
  node's default, and does nothing once the child has been reaped. No pid is
  ever used, so a signal cannot reach a process that was given the number
  after the child was reaped.
- **`Connection` is `Integrated`, `External` or `Ignored`.** node's `Detached`
  is `Ignored` that does not keep node's event loop alive. On `os` nothing but
  `main` keeps a program alive (§OS16), and a child is never killed with its
  parent, so the two would be the same.
- **A pipe is an `Os.File.Handle`** (D529), so `Pipes` is `{ input, output,
  error }` of handles, `Os.File.Handle` is now an alias of the type in
  `Os.Internal.Handle`, and a handle's path is a `Maybe`. The parent's end is
  non-blocking, and every end is close-on-exec, so a second child does not
  hold the first one's pipes open. `read` and `write` on any handle now wait
  in `poll` on `EAGAIN` rather than answering at once, and the wait is what a
  cancel stops. A write to a pipe whose reader has gone fails with `EPIPE`,
  `Other`: the row blocks `SIGPIPE` around the write and takes the signal the
  write raised, so it never ends the program. The handles are the program's
  to close.
- **The child starts with an empty signal mask and `SIGPIPE` at its
  default**, as Rust's `Command` starts one.

**How it is held.** Both cases pass on `geng-c` and `geng-c-gc`, and on
`geng-c` through the `posix_spawn` and `pidfd_open` path as well, with the
glibc test forced off.

- `accept/os-process-run` has node's nine rows, with `sh -c` asked for by name
  where node's case asked for a shell by option, and then a working directory
  that is not there and one that is a file, each named in the error, a
  replaced `PATH` that the program is looked for in, arguments holding a
  space, a `$` and a `*` that reach `printf` as they are, `cat` ending on its
  empty input, and 300,000 bytes to standard error before 300,000 to standard
  output.
- `accept/os-process-spawn` has node's seven rows, with the pipes read and
  written in pieces, and then a working directory that is a file; a read of
  a pipe raced against a 50 ms sleep while `sh` writes after 300 ms, which
  the sleep wins; `cat` ending when its input is closed while a `sleep`
  started after it runs on; a write to a child that has ended; and an
  `Integrated` child's line between two of the program's own.

Each row that guards a rule was checked by breaking the rule:

| broken | what fails |
|---|---|
| the parent's end of a pipe left blocking | `os-process-run` times out, both outputs being read by one blocked call; `os-process-spawn`'s race says `the read won with late` |
| the outputs read one after the other (`Task.sequence`) | `os-process-run` times out on the 300,000 bytes |
| the parent's ends made inheritable after the spawn | `cat still running after three seconds` |
| `SIGPIPE` not blocked around the write | `os-process-spawn` ends with signal 13 |
| the program looked for only in the parent's `PATH` | `looked for in the PATH given: ok, stdout x` |

**Measured** with `bench/os-survey/spawn.py`: `spawn` of `/bin/true` and
`waitForExit`, and `run` of it, a thousand times each, while the program holds
a heap of 10 MiB or 1 GiB, written in Geng on `os` (`spawn/os`) and on node's
`ChildProcess` (`spawn/node`). Best of five, with §OS5's C beside them:

| | heap 10 MiB | heap 1 GiB |
|---|---:|---:|
| `os`, native: `spawn` and `waitForExit` | 0.58 ms | **0.60 ms** |
| `os`, native: `run` | 0.59 ms | **0.60 ms** |
| node's `ChildProcess.spawn` and `waitForExit` | 1.87 ms | 35.1 ms |
| node's `ChildProcess.run` | 2.09 ms | 35.2 ms |
| §OS5's C, `posix_spawn` | 0.60 ms | 0.60 ms |

So a child costs what `posix_spawn` costs in C, at any heap, and `run`'s pipes
and its Geng over `spawn` add nothing that shows. At 1 GiB node's `fork` makes
it 58× slower.

**Not built.** Standard input as a handle, which D529 lists and nothing in the
census but `PackageBump`'s yes-or-no reads. Arguments and variables handed on
as bytes. A `Stream` over a pipe (D529). A child that nobody waits for stays a
zombie until the program ends, and its pidfd stays open; node reaps every
child on `SIGCHLD`. See the register.

## OS21 · Step 6: `geng fmt --check` natively

§OS13's last step, built 2026-09-30: `bench/native-fmt/`, the last of
`m3-native.md` §NA14's macro half and the fourth program of D525's memory
survey. Nothing in `packages/os` moved. The formatter is the first real
program to run natively over `os`: `gren-format-lib` and `compiler-common`'s
parser, both `runtime = "any"` packages that built natively unchanged, and a
directory walk and file reads.

**What it runs.** `src/Fmt.geng` is what the fork's `Terminal.Format` does to
a file, with its `Path`s taken out: parse, render, parse again, compare the two
trees, render again and hold the two renderings to a fixed point, then ask
whether the first rendering and a newline are the file's bytes.
`native/Main.geng` walks each directory it is given as `geng fmt` walks one
(no dotted directory, no `node_modules` or `gren_packages`, a capitalized
`.geng` file) with `Os.Directory.list`, reads the files with
`Os.File.readFile`, and times `Fmt.check` by its own clock. `node/Main.geng`
does the same over `FileSystem`. Both sort what the walk found, since node's
`listDirectory` answers in the directory's order and `os`'s in `Path`'s.

**How it is held.** As `bench/native-self` is held, and not as a gate:
`run.py` stops unless the three drivers print the same thing and the front
end's own `geng fmt --check` lists the same unformatted files. The input is
`core`'s and the compiler's `src/`, the two directories §JS7's "1.3 MB of
`core` and the compiler's own source" names; §JS7 did not record its 74 files,
and the directories hold 75 today, 1,351,687 bytes. **59 of the 75 are not
formatted**, by the front end and by both drivers alike: the fmt gate asks
only checks 1 to 3 of `core`'s source (§T24), which do not include whether it
is formatted, and its sixth check covers this repository's own files, not the
vendored checkouts. The work is the same either way, since
`--check` formats every file in full before it compares.

**Measured** with `./run.py --runs 5`, best of five, in a 4 GB scope. `format`
is the driver's own clock after the reads; `whole` is the wall time:

| | native, clang | native, gcc | node, the same driver | the front end's `geng fmt --check` |
|---|---:|---:|---:|---:|
| `format`, ms | **3,692** | 3,793 | 4,205 | |
| whole run, ms | **3,718** | 3,834 | 4,286 | 4,389 |
| user CPU, ms | 3,589 | 3,707 | 6,840 | 6,603 |
| peak RSS, MB | **47** | 47 | 190 | 216 |

So the formatter natively is **0.87× node's whole run, at 0.52× its CPU and a
quarter of its memory**. What the whole run adds to `format`,
starting, walking and reading 75 files, is 26 ms natively and 81 ms on node.
The front end's column is about 100 ms more than the driver on node: it
starts the whole compiler's bundle.

**Where the time goes.** `perf` over the clang build: **66% is `libgc`**.
Grouped by symbol, allocating (`GC_malloc_kind` alone 19%, with `GC_malloc`,
both PLT stubs, the thread-local lookup and `geng_alloc`) is about 37%,
marking 20%, sweeping 13%, and the program 19%; the rest is `memset`,
`memmove` and the loader. `GC_PRINT_STATS=1`: **590 collections**, 1,033 ms
together, over **7.75 GB allocated**, while the live data never passed
7.3 MB and the heap grew to 41 MB. This is the other end from `map_sum`
(§NA38.1), where a 22 MB tree is live and marking it is the cost: here nearly
everything dies young, and the cost is allocating it and sweeping it. node's
`--trace-gc` over the same run: 1,258 scavenges, 630 ms, and 6
mark-compacts, 20 ms.

For D525's arms that says: a nursery with inline bump allocation (§NA38.2) is
aimed at exactly this program's 37% and 13%, and there is little old data for
it to promote; reuse under reference counting would find few values held once
and rebuilt, since the formatter builds new trees rather than updating old
ones; D518's transient has no loop over a `Dict` to fire on. The survey
measures all three.

Parallel marking (§NA38.1, in the register), from the environment on the same
binary, best of three: one marker 3.71 s wall and 3.57 s CPU, `GC_MARKERS=2`
3.47 s and 3.80 s, `GC_MARKERS=4` 3.29 s and 3.95 s. It helps less than on
`map_sum`, since marking is a smaller share here.

**`bench/native-self` runs over `os` too.** Its native driver had four C rows
of its own for the environment, a listing and two file calls, "until `os` has
them" (§NA32.2). They are gone: it reads `SELF_IN` and `SELF_OUT` with
`Os.Env.getEnvironmentVariables` and the stage with `Os.Directory.list` and
`Os.File`, and writes the same C as node's driver: 11.50 MB from a stage
that has grown to 85 files since §NA32.2.

## OS22 · D546: every operating-system string as bytes, and D547: one repair

Decided by Gilbert 2026-09-30, from point 5 of D533's review (§OS17): "I
want to make sure we can do everything with byte filenames. I have colleagues
in Korea that work with EUC-KR encoding, not UTF-8. Geng has to work there."
Codecs are for later, in a package of their own.

- **D547 · One repair, maximal subparts, in `core`.** Bytes that are not UTF-8
  become text with one U+FFFD for each maximal subpart (Unicode §3.9, Table
  3-8), which is what WHATWG's decoder and so node, Rust's
  `from_utf8_lossy` and Python's `errors="replace"` do. It is
  `Bytes.toStringLossy : Bytes -> String`, beside `Bytes.toString`, and
  `os` and `beam` both call it: `Os.Internal.repair` is gone, and
  `geng_beam:text/1`, which gave one U+FFFD a byte, is now `bytes/1`,
  answering the bytes for `Beam` to repair in Geng. `E2 82`, the start of `€`
  cut short, is one U+FFFD on every platform; it was two on the BEAM.
- **D546 · Nothing in `os` takes or gives an operating-system string only as
  a `String`.** Every such function has a form over the bytes, named
  `…AsBytes` as `Os.Env`'s already were, and text is a decoding the program
  chooses. `beam`'s environment follows the same rule.

**What there was, and what is added.** A survey of `os`'s surface before
building:

| | already bytes | added |
|---|---|---|
| `Os.Path` | the path (`fromBytes`, `toBytes`), `components`, `parent`, `append`, `relativeTo` | `filenameAsBytes`, `extensionAsBytes`, `withExtensionAsBytes` |
| `Os.File`, `Os.Directory` | every path, every listing, file contents | `File.standardInput`, `standardOutput`, `standardError` as handles; `Directory.makeTemporaryAsBytes` |
| `Os.Env` | `argsAsBytes`, `getEnvironmentVariablesAsBytes` | |
| `Os.Process` | the output it captures | `runAsBytes`, `spawnAsBytes` (the program's name and its arguments), and `MergeWithEnvironmentVariablesAsBytes`, `ReplaceEnvironmentVariablesAsBytes` |
| `Beam` | | `argsAsBytes`, `getEnvironmentVariablesAsBytes` |

`/` is `2F`, and both bytes of an EUC-KR character are `A1` or above, so a
Korean path splits as it should without ever being decoded.

- **The process rows were bytes already**: `spawnExtern` took `Bytes`, so
  `run` and `spawn` are now `runAsBytes` and `spawnAsBytes` after
  `Bytes.fromString`, and the byte variables are handed over as given, in
  order, a name given twice twice, which is what
  `getEnvironmentVariablesAsBytes` answers. A program can read its
  environment as bytes and give it to a child unchanged.
- **Standard input, output and error are `Os.File.Handle`s** (and D529's
  standard input is built with them), from one row,
  `geng_os_file_standard`. Their descriptors are the parent's and are left
  as they are: never made non-blocking, a read waits for `POLLIN` in the
  scheduler before it reads, so a program waiting on its input does not stop
  its other processes, and `close` gives up the handle without closing the
  descriptor, so that `Console` still writes. A write is `write(2)` as
  `Console`'s is (D532), so the two interleave in order, and a write to a pipe
  nobody reads ends the program with `SIGPIPE`, as `Console`'s does. `Console`
  stays text: it is `core`'s and portable, and a browser has no byte stream.
- **The locale.** No Korean locale is installed on this machine, and none is
  needed: the runtime calls `setlocale` nowhere (§OS18), so its behaviour is
  the same under `ko_KR.EUC-KR` as under `C`. The case sets `LC_ALL` to it
  anyway, for the children.

**On the BEAM, measured.** `interop/platform` and `platform-c-locale` now pass
`E2 82 !` and a variable 가, `B0 A1` in EUC-KR, and print every argument and
that variable as bytes. Under the C locale, where the emulator's file-name
encoding is `latin1`, everything arrives as its bytes. Under a UTF-8 locale
an argument does, but the variable arrives as `C2 B0 C2 A1`: `os:getenv`
hands a value that does not decode as a list of its bytes, which cannot be
told from a list of code points (§EI15.3), and is read as code points. Under
an EUC-KR locale the encoding is `latin1`, so a program in Korea gets the
bytes; one run under a UTF-8 locale with EUC-KR variables does not, and
`getEnvironmentVariablesAsBytes` says so. Registered.

**How it is held.**

- `accept/os-euc-kr` on `geng-c` and `geng-c-gc`, under
  `LC_ALL=ko_KR.EUC-KR`: an argument 한국 and a variable 가 in EUC-KR read as
  bytes, 문서 read from standard input, a temporary directory named with an
  EUC-KR prefix, a file 한국.txt made, listed, renamed to 한국.문서 with
  `withExtensionAsBytes` and read by `cat` given its name as an argument,
  `env` given three byte variables (a name twice) that prints them back in
  order, and `sh` given an EUC-KR argument writing to the shared standard
  output, everything written back through `File.standardOutput`. Passing
  `runAsBytes`'s arguments through the repair makes it fail.
- `run.py` takes two new keys in `case.json` for it: `"stdout": "bytes"`,
  which compares the output's exact bytes with every byte above `7F` written
  `\xb0` in `expected.txt` (some EUC-KR pairs, such as 한's `D1 B1`, are UTF-8
  by chance, so escaping only what does not decode would be harder to read),
  and `stdin`, written as `args` are.
- `accept/bytes-to-string-lossy` on every fork target: Table 3-8's example,
  overlong forms, a surrogate, above U+10FFFF, sequences cut short, Latin-1 and
  EUC-KR, each checked against Python's `errors="replace"` first.
- The BEAM's dialyzer list is unchanged. A first `toStringLossy` wrote
  `index + max 1 taken`, and with `taken` known to be 0 on one branch the
  emitted comparison was a constant, a new dead-clause warning; the invalid
  lead is its own branch now.
- The ten gates other than `fmt-fuzz` (no syntax changed) pass, 4,723 s.
  `core-golden` and `fmt` moved only on `core.Bytes`'s three digests and the
  new case's goldens, updated and run again; no case's link count moved, since
  nothing that was built before calls `toStringLossy` but through `os` and
  `beam`, which `core-golden` does not pin.

**Not done.** A codec, EUC-KR or other, is a separate package, later
(Gilbert). On node, `process.argv` and `process.env` are strings before Geng
sees them (§OS6), so the byte forms are `os`'s and `beam`'s, not `node`'s.
D533's points 1–4 are still to be reviewed.

## OS23 · D548: `parent` and `append` keep the bytes as written; the rest of D533 reviewed

Gilbert reviewed D533's first four points on 2026-10-01 (§OS17), after `Path`
became bytes alone (D541) and `Bytes.get` came to inline (D542, D543).

**D548 · `parent` and `append` keep the bytes they are given as written.**
D533 wrote every path these two make plainly, because a `Text` path that kept
its text would have had to carry an offset for every component. A `Path` is
bytes now and `Bytes.slice` is a view, so that reason is gone:

- `parent` is a slice of the path's own bytes up to the end of the component
  before the last, found by walking back over separators and `.`s, or `/` when
  that leaves nothing of an absolute path. So the parent of `/usr//lib/./x.so`
  is `/usr//lib`, and the parents of `./a/./b/.` are `./a` and the empty path.
  The separators after that component are not kept, as Rust's `parent` does
  not keep them.
- `append` is the base's bytes, a separator unless the base is empty or ends in
  one, and the child's bytes, less the separators that start it, so that an
  absolute child is relative in its bytes as in its components. `/a/` with
  the empty path appended is `/a/`.
- Equality and order stay the components' (D533). A path's bytes always split
  into its components, so a built path is the path its own bytes are, and
  `accept/os-path` checks that over nine built paths.
- `link/` and `link` stay equal, though to the platform the first is the
  directory a symbolic link names and the second the link. Rust and Python
  compare them the same way, and `toBytes` hands the platform what was
  written. `Os.Path`'s documentation says so.
- `withExtension` and `relativeTo` still write plainly, since each makes bytes
  that were not there before.

Measured first, as Gilbert asked, with `bench/os-survey/path.py`, per 100,000,
best of seven, natively against node's `FileSystem.Path`:

| | `fromString` | `filename`, `extension` | `parent` | `append` |
|---|---:|---:|---:|---:|
| written plainly (§BA11) | 51 | 39 | 74 | 73 |
| `append` as written | 51–52 | 38–39 | 73 | 52 |
| **both as written** | **51–53** | **39–41** | **56–58** | **52–53** |
| node, `FileSystem.Path` | 71–76 | 68–72 | 91–97 | 57–60 |

`append` was the one row node led; a byte `Path` is now faster than node on
every row.

**Points 2–4 kept.** `..` is a component and nothing resolves it; equality and
order are the components', each by its bytes. `append` takes an absolute child
as relative, but the reason is no longer "a name read from outside cannot
reach out", which reads as a promise of safety that `..` breaks: it is that
`append` never discards its base, and a path meant to replace one is used in
its place. `Os.Path`'s documentation says it is not a fence.

**How it is held.** `accept/os-path` gains five rows: the parent as written,
the parents of `./a/./b/.`, `append` as written, an absolute child appended to
the empty path, and the nine built paths read back as themselves, which fails
when `append` keeps an absolute child's separators (checked). `append empty`
is now `/a/`. The ten gates other than `fmt-fuzz` (no syntax changed) pass,
4,714 s, `beam` after a second run alone: under the full load its one failure
was `interop/otp-state-machine`'s timer line, the flake already registered.
No golden moved: `core-golden` does not pin `os`.

## OS24 · A child nobody waits for, and a FIFO's `open` (D774, D775)

The close-out's fifth item (`m3-closeout.md` §CL6, §CL3.1), built 2026-10-18.
§OS20 left a child reaped only in `waitForExit`, and §OS19 left `Os.File.open`
calling open(2) in place, which on a FIFO blocks until the other end comes.

**A child nobody waits for.** With only `waitForExit` reaping, each child that
is never waited for keeps its process-table entry and its pidfd until the
program ends, and a program that starts children and forgets them runs out of
descriptors. node reaps every child it started: libuv's `SIGCHLD` handler
writes to a pipe its loop polls, and the loop calls `waitpid` on each child it
knows.
§CL6 leaned the same way, a `SIGCHLD` handler that walks the pidfds. Built
instead is the register's own sketch, a wait on each child's pidfd from its
spawn that the stall rule does not count, because the pidfd
already says when the child exits, in the `poll` the scheduler already makes
(D527), and a handler would add a process-wide signal disposition to a
runtime that is also a library loaded into another program (`m3-embed.md`),
whose own `SIGCHLD` handling it would replace.

- **D774 · A child is reaped when it exits, waited for or not.** The spawn
  leaves a wait on the child's pidfd that the stall rule does not count, a
  *quiet* one (`geng_io_quiet`, in `geng.h` beside `geng_io_wait`). When it
  fires the child is reaped, its code kept, its pidfd closed and every
  `waitForExit` parked on it answered. `waitForExit` parks on the child, not
  on the pidfd, and makes the wait count while anything is parked, so a
  program waiting for a child has not stalled, and one waiting on nothing but
  a forgotten child has. The pidfd is closed only at the reap, which also
  cancels its one wait, so no wait is left on a number the program may be
  given again. A child is reaped when the loop next polls,
  which is when every process is waiting: a chain that starts children
  without ever waiting reaps none of them until it waits, as node reaps none
  until its loop turns.

The quiet wait costs a `poll` entry a running child and a small object each.
`bench/os-survey/spawn.py`'s thousand `spawn`s and `waitForExit`s of
`/bin/true`, best of five: 0.61 ms a child at a 10 MiB heap and 0.55 at
1 GiB, and `run` 0.61 and 0.59, where §OS20 measured 0.58 to 0.60.

**A FIFO's `open`.** open(2) on a FIFO waits for the other end: to read, for a
writer, and to write, for a reader. Made non-blocking it does not wait, and
each side is wrong in its own way, which a C probe on this kernel showed:

| non-blocking | what Linux answers |
|---|---|
| open to read, no writer yet | a descriptor; `poll` reports nothing, and read(2) answers 0, the end |
| once a writer has written | `POLLIN`, and the bytes |
| once the writer has gone | `POLLHUP`, and 0 |
| open to write, no reader | `ENXIO` |
| open to write, a reader blocked in its own open(2) | a descriptor |

- **D775 · `Os.File.open` opens without blocking, and a FIFO is a pipe.**
  - Every descriptor `open` makes is `O_NONBLOCK`, which a regular file and a
    block device ignore. A character device's read or write that would block
    answers `EAGAIN` and waits in `poll`, as §OS20 taught every handle to.
  - A FIFO's handle is a pipe's (`fstat` after the open says which): a write
    once the reader has gone fails with `EPIPE`, `Other`, and does not end the
    program, and a read waits for `POLLIN` or `POLLHUP` before it reads, as a
    standard handle's does, since read(2) answers the end while no writer has
    come. So an open to read answers at once and its first read waits for a
    writer, where a blocking open waited and the read did not.
  - An open to write that answers `ENXIO` on a FIFO is made again on a timer,
    1 ms and doubling to 64 ms, until a reader has come. Nothing announces a
    reader: `poll` has no event for it, and inotify's `IN_OPEN` comes only once
    the reader's own open(2) has returned, which for a blocking reader is once
    a writer has come, so waiting for it would wait forever. A blocking reader
    is counted while it waits, so the next try succeeds. Cancelling the open
    stops the timer. `ENXIO` on what is not a FIFO, a socket or a device with
    nothing behind it, fails as before. The other way out, a worker thread
    blocked in open(2), costs a thread and a cancel that has to open the other
    end to free it, which other readers would see.

**Cases**, each passing on `geng-c` and `geng-c-gc`, and each failing with
the rule it holds broken:

| case | holds | with the rule broken |
|---|---|---|
| `accept/os-process-reaped` | 400 children never waited for, 20 at a time with a 40 ms sleep between, under 64 open files; then no zombie among the program's children in `/proc`; a code kept by a child reaped before anyone asks, answered twice; two waits at once; a wait lost to a timer, then waited again | with §OS20's rows, every row `Other in spawn`: the descriptors ran out in the first |
| `accept/os-fifo` | an open to read before any writer, its read losing a race to a 50 ms sleep, then reading `hi` and the end; an open to write waiting for a reader while a timer writes its line and only then starts `cat`; a write after the reader has gone | with §OS19's `open` the program hangs; with a FIFO's read not waiting first, `the read won with ` an empty piece; with a FIFO's handle not a pipe, signal 13 |
| `accept/os-stalled-beside-child` | `main` waiting on a source nothing emits into while a `cat` it started runs on: the stall, at once, exit 1 | with the child's wait counted, the program waits until the harness's limit |

`harness/c-runtime/loop.c` has three scenarios more, run by `native.py`: a
quiet wait answered between two timers, one made quiet and counted again,
which the loop must wait for, and one alone, which is the stall.

**Not built.** `readFile`, `writeFile`, `appendFile` and `copy` still open
and read in place, so one of them on a FIFO holds the scheduler as `open`
did; they are whole-file calls for regular files, and the register keeps it.

## OS25 · A program on a terminal (D1024): the design

D1024 (`m4-puritty.md` §VA57) put a pty in `os`: `Os.Process` starts a
program on a terminal of a given size, and the parent gets the terminal's
master as a handle and a way to resize it. puritty's phase 2 needs it
(its `phase2-window.md` §4), and its probe (`probes/geng/pty`, 126 lines of
C) is what this replaces. This section is the design, written before the
code, as D1024 asked.

### What the kernel does

`bench/os-survey/pty-end.c` starts `sh -c` on a pty as the probe does
(`posix_openpt`, the slave opened by the child as its descriptor 0 in a
session of its own), on Linux 7.0 and glibc 2.39:

| | what the master answers |
|---|---|
| the child writes 300,000 bytes and ends | all 300,000 read, then `poll` says `POLLHUP` and read(2) `EIO`: the end |
| the shell ends with a background job still sleeping | the job is sent `SIGHUP` with the session's end, and the end comes at once |
| write(2) after the end | succeeds; the byte goes nowhere |
| `TIOCSWINSZ` after the end | succeeds and does nothing |
| the master closed while the child runs | the child gets `SIGHUP` (a `trap` on it exits 7) |
| `TIOCSWINSZ` while it runs | the child gets `SIGWINCH`, and `stty size` says the new size |
| a read straight after the spawn, the child writing 200 ms later | `EAGAIN`, never the end, in 100 of 100: glibc's spawn answers only once the child has opened the slave and run the program |
| the slave's modes as the kernel makes them | `icanon echo isig onlcr`, and **`-iutf8`** |

`IUTF8` tells the line discipline that a character may be several bytes,
so that a backspace in a cooked read erases the whole character. Ghostty
(`src/pty.zig`) and Alacritty (`tty/unix.rs`) both set it on every pty
they open.

### The API

```gren
type Connection
    = Integrated
    | External
    | Ignored
    | Terminal TerminalSize

type alias TerminalSize =
    { columns : Int
    , rows : Int
    }

{-| The terminal of a child started with `Terminal`, and `Nothing` for any
other connection. -}
terminal : Child -> Maybe Terminal

{-| What this program reads the child's output from and writes its input
to: an `Os.File.Handle`, read and written as a pipe's, and this program's
to close. -}
terminalHandle : Terminal -> File.Handle

{-| The terminal made this size; the program on it is told (`SIGWINCH`). -}
resize : Terminal -> TerminalSize -> Task Error {}
```

`Terminal` is opaque, so `resize` can only be given a terminal, never
some other handle. `run` keeps its pipes; a terminal is `spawn`'s, with
`spawn`'s working directory, variables and `runDuration`.

### The rules

- **The child starts as every child does** (D531, D536, D774): looked up as
  execvp(3) looks, in the directory opened before the spawn, through
  `pidfd_spawn` or `posix_spawn` and `pidfd_open`, with an empty signal mask
  and `SIGPIPE` at its default, and reaped when it ends whether or not it is
  waited for. A `Terminal` connection adds `POSIX_SPAWN_SETSID`, and file
  actions that open the slave by its name as descriptor 0, without
  `O_NOCTTY`, which makes it the session's controlling terminal, then
  `dup2` it to 1 and 2. Nothing of Geng's runs between the fork and the
  exec, which is why the slave is opened by name rather than handed down:
  only an open made after `setsid` acquires a controlling terminal, and
  `posix_spawn` has no action for `TIOCSCTTY`.
- **The parent never holds the slave.** The master is opened `O_NOCTTY |
  O_CLOEXEC`, so a second child does not inherit it, and its size is set
  with `TIOCSWINSZ` before the spawn, so the program never sees a
  terminal of 0 by 0. The master is made non-blocking after it.
- **The handle is a pipe's, and reads `EIO` as the end.** `geng_os_handle`
  gains a `terminal` flag beside `pipe` and `fifo`. A read waits in `poll`
  and answers what is there, and an `EIO` answers empty, the end, as a
  pipe's 0 does. A write that would block waits; a write after the end is
  lost, as the kernel has it, which a program sees by its next read being
  the end.
- **Closing the handle hangs the terminal up**: the program on it gets
  `SIGHUP`. `kill` stays `SIGTERM` through the pidfd.
- **The end of the output is the session's end**, not the child's. When the
  child ends, its background jobs get `SIGHUP` with it, and a job that
  ignores it and keeps the terminal open delays the end; `waitForExit`
  says when the child itself ended.
- **A size outside 1 to 65,535** (the kernel's `unsigned short`) fails the
  spawn or the resize with `Other`, before anything is started, and the
  detail says so. `os` sets no variable: `TERM` and `COLORTERM` are the
  program's to give, through `environmentVariables`.
- **`node` and the BEAM.** `os` is native only (its `geng.toml`), so
  nothing changes there. node's own `ChildProcess` has no pty (node-pty is a
  native add-on) and neither has an OTP port.
- **RHEL8** (glibc 2.28): `posix_openpt`, `ptsname_r` and
  `POSIX_SPAWN_SETSID` (2.26) are all there; its kernel's want of pidfds is
  the register's question already, not this one's.

### How it would be held

`accept/os-process-terminal`, on `geng-c` and `geng-c-gc`: the program's
descriptors are a terminal (`test -t 0 -a -t 1 -a -t 2`) and its
controlling one (`tty`); `stty size` says the size it was started with;
`stty -a` shows `iutf8`; a resize reaches a `trap … WINCH` with the new
size; 300,000 bytes are all read before the end; a line written to `cat`
comes back twice, the terminal's echo and `cat`'s, with `\r\n`; closing the
handle ends a program that traps `SIGHUP` with its own status; a size of
0 and of 65,536 fail, naming the size; a missing working directory and
program fail as `spawn`'s do. Each rule checked by breaking it, as §OS20's
were. Then puritty's probe moves to `Os.Process` and its `Pty` package
goes.

### For Gilbert

1. **The API above** (`Terminal` in `Connection`, an opaque `Terminal`
   with its handle, `resize`)? Leaning yes.
2. **`IUTF8`.** Set on every terminal, as Ghostty and Alacritty do, or a
   field of the connection (`Terminal { columns, rows, utf8 }`, with
   `TerminalSize` still `resize`'s argument), so that a terminal emulator
   showing EUC-KR (D546) can leave it off? Leaning: the field. `os` does
   not otherwise assume UTF-8 of what it hands a program, and a terminal
   in another encoding would want a backspace to erase that encoding's
   character, which only `IUTF8`'s absence approaches.
3. **A size out of range fails** with `Other`, rather than being clamped?
   Leaning yes: a clamped size is a terminal the program and the window
   disagree about.
4. **The pixel size** (`ws_xpixel`, `ws_ypixel`), which programs that draw
   images read, left at 0 and registered until puritty draws images?
   Leaning yes.

**Answered** (2026-11-02): all four leanings, after Gilbert asked why a
terminal belongs in `os` at all. Few programs start one: terminal emulators
and multiplexers, programs that drive another as a person would (expect,
the tests of a terminal program), ones that make a child think it is on a
terminal, and servers that hand out a shell; of the standard libraries,
Python's has `pty` and Go's, Rust's, node's and OTP's do not. It is `os`'s
because starting the child is `spawn`'s with two differences, and outside
`os` it would be a second copy of the lookup, the pidfd and the reaping, or
a lower spawn `os` exposed for it, and its handle needs `os`'s own (an
`EIO` read as the end). A module of its own in `os` was the other choice.

- **D1042 · A child can be started on a terminal of its own.**
  `Connection`'s `Terminal TerminalOptions`, `terminal`, the opaque
  `Terminal`, `terminalHandle` and `resize`, with the rules above.
- **D1043 · `IUTF8` is the program's to say**: `TerminalOptions` is
  `{ columns, rows, utf8 }`, and `utf8 = False` clears it, for a terminal
  showing another encoding (D546).
- **D1044 · A terminal's size is 1 to 65,535 each**, and a size outside it
  fails the spawn or the resize with `Other` before anything starts, the
  detail naming it.
  *Replaced 2026-11-06 by Dnene6 (`m4-windows.md` §WN25): 1 to 32,767,
  what a Windows console can have, on every platform.*
- The pixel size is left at 0, registered until puritty draws images.

## OS26 · D1042–D1044 built: a program on a terminal

§OS25's design, built 2026-11-02 in `packages/os`: `Os.Process`'s
`Terminal` connection, `terminal`, `terminalHandle` and `resize`;
`geng_os_process_spawn` taking a terminal's size and `utf8`, and
`geng_os_process_resize`; `geng_os_handle`'s `terminal` flag, with which a
read's `EIO` answers the end. The size is checked in Geng, before the row,
so that the error can name it.

**How it is held.** `accept/os-process-terminal`, fourteen rows, passes on
`geng-c` and `geng-c-gc`, with the fifteen other `os` cases. The row §OS25
did not list is the master's close-on-exec: a terminal child's handle is
closed while a `sleep` started after it runs on, and the child must end on
the hang-up at once, not when the `sleep` does. Each rule broken in turn:

| broken | what fails |
|---|---|
| no `POSIX_SPAWN_SETSID` | the case times out: no controlling terminal, so no `SIGWINCH` for the resize's `trap` |
| `IUTF8` not set | `utf8 True: -iutf8` |
| the size not set before the spawn (`TIOCGWINSZ` for `TIOCSWINSZ`) | `the size it was started with: 0 0` |
| `EIO` not read as the end | every row that reads to the end: `failed: Other in read` |
| the master not close-on-exec | the case times out: the second child holds the terminal open |
| the size not checked | the three out-of-range rows start a program |

**puritty's probe on it.** puritty's pty probe (`probes/geng/pty`, its
`phase2-window.md` §4) now starts `cat` through `Os.Process` and reads
with `Os.File.read`, and its own `Pty` package and its 126 lines of C are
gone. Against the same probe on its old package, both on today's core,
`cat FILE` into the core: the same bytes and the same screen; `ls`
115–153 ms against 111–150, `cup` 87–91 against 87; `gitlog`, ten runs
each in turn, a median of 203.5 ms against 196.0, in the same instructions
(3,619–3,638 M against 3,640–3,666 M, `cat` included) and the same CPU
time. `gitlog` comes in 17,000 to 70,000 reads, which vary from run to run
on either; the difference is in how they fall, not in work.

## OS27 · A read that loses a race (survey, 2026-11-02)

puritty's loop survey (its `phase2-window.md` §12) races the terminal's
read against the X connection's events and a frame's timer. To price the
race, it also raced two reads of one terminal (`x11 double`). **It loses
bytes.** On `gitlog`, 26,344,379 bytes, three runs read 21,051,866,
19,476,696 and 19,387,076.

### Why

A race's branches are processes, spawned and stepped in turn in one drain
of the run queue. `geng_os_file_read` tries the descriptor at once and
answers then and there when there are bytes (`try_read`), so a read taken
from the kernel can be an answer still waiting for its process to step.
When two branches answer in the same drain, the first to step settles the
race, and `cancel_all` kills the other with its answer in it. The bytes
are gone: the kernel has given them, and nothing gives them back.

This is D377's loss (`m2-beam.md` §BM16), met again outside `Source`.
D377's rule, that a process killed while holding an unread answer gives
it back, is built natively as `geng_task_answer`'s `give_back`, and only
`Source.next` can use it: it is the runtime's own, and a C row has no way
to say what giving back means.

### When it does not happen

A row that answers from `poll` or from a timer is safe. Each callback runs
the queue to quiescence before the next one (`enqueue`), so the race has
settled and cancelled the other branches' waits before they take anything,
and `io_poll` does not hand on a wait cancelled earlier in its round. The
probe's own loop races `File.read` first, then the X events, then a timer,
and loses nothing: with a 1 ms timer armed in every turn (`x11 stress`),
3,000 lines 0.7 ms apart arrive whole in five runs out of five, 159,000
bytes each, and `gitlog` whole in three of three.

That holds only because the read is the branch that steps first, and
`Task.race`'s documentation says which one wins when two finish together
is not specified. A program may not rest on it.

### What else has the shape

Every row that takes something and can answer before it waits. In `os`,
that is `File.read` on a pipe, a terminal or a regular file. Not measured:
whether `Process.wait`, which reaps, is another; the JavaScript and BEAM
`os`, whose reads are a callback and a port message, and whose schedulers
step a tree as D375 says. *Corrected in §OS28: `Process.wait` is not
another, and `os` is native only (`target = ["native"]`), so there is no
JavaScript or BEAM `os` to measure.*

### For Gilbert

1. **A race loses nothing a branch took.** Leaning: make it the rule for
   C rows, as D377 made it for `Source`. The runtime gains
   `geng_answer_giving_back(wait, task, give_back, env)`, and killing a
   process that holds such an answer calls `give_back`. `os`'s read gives
   its bytes back to the handle, which keeps them and answers them first at
   the next read. It is held by a case that races two reads of one pipe
   with bytes waiting and requires every byte exactly once, and by
   `x11 double` reading all of `gitlog`. The JavaScript and BEAM `os` are
   measured against the same case before it is called done. The other
   answer, documenting that a branch that takes something may lose it,
   leaves every program that races a read one scheduling change from
   losing data, and correctness comes first.

### Answered (2026-11-02)

**D1045 · A race loses nothing a branch took.** Gilbert took the leaning:
the runtime gains a give-back for C rows, as D377 gave `Source` one, and
`os`'s read gives its bytes back to the handle, which answers them first
at the next read. Held by a case racing two reads of one pipe with bytes
waiting, every byte exactly once, and by puritty's `x11 double`; the
JavaScript and BEAM `os` are measured against the same case.

## OS28 · D1045 built: a race loses nothing a branch took

**What was found while building it.** §OS27 and D1045 say to measure "the
JavaScript and BEAM `os`" against the same case. There is none: `os` is
native only (its `geng.toml` says `target = ["native"]`), and on those
targets a program reads through `node` or its BEAM rows, other packages
whose reads are not `os`'s. The give-back for `Source` that D377 built is
on every backend; the one for C rows is native, as C rows are. Nor is
`Process.wait` another row of §OS27's shape: a child is reaped when it
exits, waited for or not (D774), its code kept, and every wait answers
the same code, so an answer a race drops takes nothing.

**The runtime** (`packages/c-backend/runtime`). `geng_task_answer`, the
answer a kill hands back, held a `geng_source *`; it now holds a function
and its environment, and `raw_kill` calls the function. A source's answer
is one such, with `source_give_back` as the function, so D377 is
unchanged. `geng.h` gains

```c
void geng_succeed_giving_back(geng_wait *wait, geng_slot value,
                              void (*give_back)(void *env, geng_slot value), void *env);
```

`geng_succeed` for a row whose answer took something: a process killed
with the answer unstepped hands `value` to `give_back(env, value)`, on the
program's thread, inside the kill, where it may allocate. `env` is a Geng
object. `Geng.C.Runtime` is regenerated from the files
(`harness/native.py --embed`).

**`os`.** `geng_os_handle` gains `kept`, a list of pieces read and given
back, and `taken`, which numbers the reads that took something; it is now
an object with a pointer, no longer raw. A read that takes a piece answers
it with `geng_succeed_giving_back`, its number in its `pending`; a piece
given back goes into `kept` by its number, so that two losers' pieces go
back in the order they were read, and a handle closed since drops it. A
read answers the first kept piece before it reads the descriptor, with its
own number, so a piece can be given back again. A regular file's offset is
past what is kept, so a seek, a write or `setLength` first moves it back
over the kept pieces and drops them; a pipe's, a terminal's or a standard
handle's stay for the next read. `File.read`'s documentation says a read
that loses a race loses nothing.

**How it is held.** `accept/os-race-give-back` passes on `geng-c` and
`geng-c-gc`: two reads of a 400,004-byte file raced to the end, three
reads, a read against a 0 ms timer, two reads of a terminal while `cat`
writes the file to it (436,368 bytes, each `\n` as `\r\n`), and a seek
from where the handle is after a race in which both reads took a piece.
Each rule broken in turn:

| broken | what fails |
|---|---|
| no give-back (`geng_succeed`) | two reads: 203,396 bytes of 400,004; three: 137,860; the terminal: 230,804; the seek: at 131072 |
| a kept piece not answered first | the same three rows lose bytes |
| kept pieces not in the order they were read | three reads: 334,468 bytes, the end given back ahead of pieces |
| a seek that does not move back over what is kept | `at 131072`, and the bytes there are not the file's |

The timer row does not fail under any of them: a timer is not answered in
the drain that steps a race's branches, so it never wins with a read's
answer waiting. It holds that a read beside a timer still loses nothing.

**puritty.** `x11 double`, two reads of a terminal raced, now reads all of
`gitlog` (26,344,379 bytes) and `vte-scrolling` (10,666,668), three runs
each. `x11 read` on `gitlog` takes 204–208 ms and `x11 race` 215–228, as
before (§OS27, puritty `phase2-window.md` §12.2).

## OS29 · D1048: whether standard output is a terminal, and its size (2026-11-02)

puritty's command line wants `gilramir/gren-argparse`, whose runner colours
help only on a terminal and wraps it to the terminal's width, which node's
`Terminal.describe` says. `os` had no way to ask. Gilbert had the package
split into a runtime-free parser and a runner each for node and `os`
(puritty `renderer.md` §R11, `gren-argparse` 3.0.0), and the `os` runner
needs the answer.

**D1048: `Os.Env.standardOutputTerminal : Task x (Maybe { columns : Int,
rows : Int })`**, `Nothing` when standard output is not a terminal
(`isatty(1)`), else `TIOCGWINSZ`'s size, 0 and 0 for a terminal nobody has
sized. It is not a capability: it says nothing a program could not learn
by writing, as node's `Terminal.describe` is not one either. The runner
treats a 0-column terminal as having no width and wraps at its 80-column
fallback.

`accept/os-env` prints it: through the harness's pipe, `False`. The
terminal answer was checked by hand, since no case starts its own program
on a pty: `gren-argparse`'s `examples/os-no-subcommand` under `script`
wraps its help at 100 columns after `stty cols 100` and colours it, and
through a pipe does neither.

## OS30 · A write the loop can race (D1049, 2026-11-02)

puritty's phase 3 survey (its `phase3-input.md` §5) found that its loop
hangs on a paste: a pty takes 15–37 KB and then waits for the program on
it, which, if it echoes, waits for puritty to read, while puritty waits
for `File.write` to finish. Raced instead, a write that loses is cancelled
and says nothing of what it wrote: §OS27's question, the other way round.

**D1049** (Gilbert, 2026-11-02, taking puritty's leaning):

- **`Os.File.writeSome : Bytes -> Handle -> Task Error Int`** writes what
  the handle takes now and answers how many bytes that was, 0 when it takes
  none. It never waits, so there is nothing in it for a race to lose: it is
  not meant to be raced, and needs no give-back.
- **`Os.File.writable : Handle -> Task Error {}`** waits until the handle
  takes bytes again (`POLLOUT`), and answers at once if it does now. It
  takes nothing, so a race may cancel it freely.

A loop keeps what is left to write, writes it with `writeSome` each turn,
and races `writable` beside its read while anything is left. `write` stays
as it is, for a program that may wait.

## OS31 · D1049 built

`geng_os_file_writeSome` writes until the descriptor says `EAGAIN` and
answers the count; a failure after some bytes went answers those, and the
next call fails. `geng_os_file_writable` polls the descriptor once with no
timeout and answers at once if it takes bytes, else waits in the scheduler's
`poll` for `POLLOUT` as a pending write does; its cancel stops that wait,
and there is nothing else to undo. A closed handle fails with `EBADF`
(`Other`) rather than waiting on descriptor -1, which `poll` ignores.

**How it is held.** `accept/os-write-some` passes on `geng-c` and
`geng-c-gc`: a terminal whose program never reads takes some of 400,004
bytes and then 0; a loop that writes with `writeSome` and races `writable`
beside its read moves the 400,004 bytes through `cat` on a raw terminal and
back, every byte once and in order; `writable` raced against a 20 ms timer
on a full terminal loses (full meaning a write after a 50 ms pause takes
nothing: the kernel moves what a write left on to the program's side after
it answers, and without the pause `writable` won on `geng-c-gc` in 5 of 9
runs, `m4-memory-proofs.md` §MP10); a regular file takes everything and is writable
at once; `writable` on a closed handle and `writeSome` to a pipe whose
reader has gone fail. Each rule broken in turn:

| broken | what fails |
|---|---|
| `writable` answers without waiting | the timer row: `writable won` |
| `writeSome` answers 0 when the pipe fills after some bytes | a full terminal: `took 0`; the loop: 401,850 bytes of 400,004 |
| `writeSome` waits for every byte, as `write` does | the case times out: the loop hangs, as puritty's did |

## OS32 · What runs in a terminal's foreground (Dnene45, 2026-11-11)

puritty's local tabs (its `docs/tabs.md` TB1 item 5) ask before closing a
tab whose shell is running something, as the survey of tabbed terminals
found users expect, and not before closing an idle shell, which is the
nag they complain of. That needs to know, from the terminal alone, whether
the shell is in front.

**Dnene45.** `Os.Process.foreground : Terminal -> Task Error (Maybe
String)`, and `foregroundAsBytes` for the name as the system's bytes
(D546): `Nothing` while the program started on the terminal is in front,
else the name of the program that is. A program that has ended has
nothing in front. The answer is a name and not a bare `Bool`, so that the
question can say what would be ended.

- **Linux.** `tcgetsid` on the master gives the session, whose id is the
  started program's (it was spawned with `POSIX_SPAWN_SETSID`, §OS26), and
  `tcgetpgrp` the foreground process group. The same id is `Nothing`;
  another is the group's leader's name from `/proc/PID/comm`, empty when it
  cannot be read. A session that has ended answers `ENOTTY`, which is
  `Nothing`. Only a shell with job control (an interactive one, or `set
  -m`) puts a command line in a group of its own, so a non-interactive
  `sh -c` running `sleep` answers `Nothing`; a terminal emulator runs an
  interactive shell.
- **Windows.** A console has no foreground group. The newest process whose
  parent is the started program, created after it (an older one had a
  parent of that id that ended), stands for one, from a Toolhelp snapshot;
  its name is its executable's. `geng_os_handle` keeps the started
  program's id, in the field that was padding.

**How it is held.** `accept/os-process-terminal` gains a row: `sh` with
`set -m` reading a line has nothing in front, `sleep` once it runs, and
nothing once the shell has ended; without `set -m` the middle answer is
`nothing` and the row fails. It passes on `geng-c` and `geng-c-gc`.
`accept/os-process-terminal-windows` gains its twin: the case's own
program reading a line, then starting itself again as a 1.5 s nap
(`app.exe` in front), then ended. Under Wine it is in the recorded
divergence's file with the same answer as Windows'; on beelink1 (Windows
11), run in the desktop session, every row matches `expected.txt`.

## OS33 · A terminal's program's working directory (Dnene46, 2026-11-11)

puritty's new local tab opens where the user is (its `docs/tabs.md` TB1
item 6). A shell reports its directory with OSC 7 only when configured to;
its own working directory, which `cd` moves, is there without asking.

**Dnene46.** `Os.Process.directory : Terminal -> Task Error (Maybe Path)`:
the working directory of the program started on the terminal, `Nothing`
once it has ended. A `Path` carries its bytes, so it needs no `…AsBytes`
form (D546).

- **Linux.** `/proc/SID/cwd`, read with `readlink`, where `SID` is the
  terminal's session from `tcgetsid` (§OS32), the started program's id. A
  session that has ended (`ENOTTY`) or a process gone (`ENOENT`, `ESRCH`)
  is `Nothing`.
- **Windows.** The process's current directory, read from its memory: the
  process parameters' pointer at 0x20 in its PEB (from
  `NtQueryInformationProcess`), the directory's `UNICODE_STRING` at 0x38 in
  them, the layout of 64-bit Windows since XP, which Process Explorer and
  others read the same way. `cmd`'s `cd` moves it; PowerShell's
  `Set-Location` does not, so a PowerShell answers where it started. A
  trailing separator is dropped except a drive's root's. A 32-bit build
  answers `Nothing`.

The local named `directory` inside `spawn` is `inDirectory` now, since
Geng does not shadow.

**How it is held.** `accept/os-process-terminal` gains a row: `sh` after
`cd /tmp` answers `/tmp`, and `Nothing` once it has ended; it passes on
`geng-c` and `geng-c-gc`. `accept/os-process-terminal-windows` gains one:
the case's program started in `C:\Windows` answers it (compared in lower
case, since Wine spells it `C:\windows`), and `Nothing` once it has ended;
the same answer under Wine and on beelink1, where every row of the case
matches `expected.txt`.

**A race in the case, found on the way.** Run eleven times under load
(`geng-c`, `geng-c-gc` and `geng-c-windows` at `-j 6`), the older row "the
terminal's echo" once answered `exit -1` for `exit 0`. `head` closes its
descriptors 0, 1 and 2 before `exit_group` (`strace`), so the read can
answer the end while it still runs, and the case's `readToEnd` then closed
the handle, hanging `head` up: ended by `SIGHUP`, whose status is -1. The
case's fault, not `Os.Process`'s: `readToEnd` now waits for the child and
closes after.


## OS34 · A lookup's cancel read freed memory (2026-11-11)

Found while running the `os` cases eleven times under load for §OS32:
`accept/os-net` on `geng-c-gc` once ended in UBSan's "member access within
misaligned address 0x…012 for type `geng_post`", in `geng_post_close`. Its
own binary, run 200 times eight at a time, did it twice, each time in the
row "a connect raced against a timer ends"; the stack, symbolized, was
`geng_post_close` ← `lookup_stop` ← `raw_kill` ← the race's `cancel_all`.

**The cause.** `geng_os_net_lookup` started the lookup's thread and then
returned `{lookup_stop, l->post}`, reading `l` after the thread was
running; the thread frees `l` when it ends, which can be before
`geng_thread_start` answers. The value read was the freed chunk's word,
which glibc's safe-linking writes as a mangled free-list pointer, so the
cancel's post was garbage, misaligned, and a race that then cancelled the
lookup closed it. Not the collector's doing: `geng-c-gc` only made the
timing likelier. Windows' lookup did the same.

**The fix.** Both lookups read the post into a local before the thread
starts, and use it after. No other `geng_thread_start` caller touches what
it handed the thread afterwards (Windows' file reader does not).

**How it is held.** With a 20 ms sleep put after the thread's start, the
old code fails `accept/os-net` every time on `geng-c` and `geng-c-gc`,
with the same message, and the fixed code passes; the sleep is not kept.
The fixed binary on `geng-c-gc`, run 800 times eight at a time: no
failure, against 2 of 200 before. No case can force the order without
such a hook, so the row that found it stays the one that would catch it,
at about one run in a hundred under the stress collector.

**What it could do in puritty.** Any `Os.Net.connect` by name that a race
gives up while its lookup runs, as closing an ssh tab or window while it
connects would, cancelled with that garbage post: a crash, or a write to
whatever the word happened to point at.

## OS35 · A lock on a file, taken without waiting (Dnene49, 2026-11-12)

*Why.* puritty restores a window's tabs after a restart (puritty
`docs/tabs.md` TB10), one window to a process. A window's saved state
must say whether the window that wrote it is still running: a starting
puritty claims only the states whose window is gone, and a window closed
by its button is remembered only when no other is open. A lock held for
the window's life says it with no pid and no pid reused, and the platform
lets it go however the process ends, a crash or a kill included. Gilbert,
2026-11-12: Geng's stdlib may change for it.

**`Os.File.tryLock : Handle -> Task Error Bool`** takes an exclusive lock
on the whole file without waiting: `True` taken, `False` held by another
handle, in this program or another. It lasts until the handle closes or
the process ends. There is no unlock and no waiting lock: closing the
handle is the unlock, and no caller yet wants to wait.

- Linux: `flock(LOCK_EX | LOCK_NB)`, `EWOULDBLOCK` answering `False`. The
  lock belongs to the open file description, so two `open`s in one
  process refuse each other, as two processes do. Advisory: only other
  locks heed it.
- Windows: `LockFileEx(LOCKFILE_EXCLUSIVE_LOCK | LOCKFILE_FAIL_IMMEDIATELY)`
  over every byte, `ERROR_LOCK_VIOLATION` answering `False`. Mandatory:
  the bytes it covers cannot be read or written through another handle,
  so the documentation says to lock a file kept for the lock. The
  package's handles are synchronous, so it answers at once.

**Tested.** `accept/os-filesystem` gains a row: two handles on one file,
the first's lock taken, the second's refused, the second's taken once the
first is closed. It passes on `geng-c`, `geng-c-gc` and `geng-c-windows`
(Wine), and on beelink1 (Windows 11), where the case's program, built by
`bench/windows-kit/build.py -f os-filesystem`, prints `expected.txt` to
the line. The release at a process's end is what both platforms promise;
puritty's restore measures it by killing windows (TB10), on Linux and on
beelink1.

## OS36 · Children on a kernel without pidfds, and glibc 2.28 (Dnene53, 2026-11-13)

puritty's RHEL8 build (puritty `docs/rhel8-etx.md`, D889, `geng-plan.md`
G10) answered the question this register held open: on RHEL 8.10's kernel
(4.18.0-553) `pidfd_open` answers `ENOSYS`, measured on Gilbert's VM by
`probes/rhel8/inspect.sh`. Red Hat did not take it back. And building
against RHEL8's glibc 2.28 found two more things this package and the
compiler took for granted.

**Dnene53: a child is named by its pid where the kernel has no pidfds.**
The first spawn whose `pidfd_open` answers `ENOSYS` sets the package to name
every child from then on by its pid (`by_pid`). That is as safe against pid
reuse as a pidfd while only this program reaps its children, which `os`
already requires (§OS20): the kernel gives a pid to no other process until
it is reaped, and `waitpid` and `kill` on it are made only before the reap.
The exit is learned from `SIGCHLD`, whose handler (`SA_RESTART`,
`SA_NOCLDSTOP`) writes a byte to a non-blocking pipe the scheduler's `poll`
waits on; each read of the pipe asks every such child with
`waitpid(WNOHANG)`, since `SIGCHLD`s merge while pending. A byte is written
when the handler is installed, so a child that ended before it is asked
about too. The pipe's wait is quiet unless a `waitForExit` is parked on one
of them, as the pidfd's is (D774). Those children are listed from a static,
so they are allocated with `geng_alloc_old`. Only the program's thread takes
the signal (D895). `ECHILD` (the program started with `SIGCHLD` ignored) is
an exit with no code, as `waitid` gives it on the pidfd path.

Also: a `pidfd_open` that fails otherwise no longer leaves the child
running and unreaped (it is killed and reaped, and the spawn fails); a
`pidfd_spawn` answering `ENOSYS` (glibc 2.39 on an old kernel) falls back to
`posix_spawn`; `SYS_pidfd_open` and `SYS_pidfd_send_signal` are given their
numbers where the C library does not name them.

**`posix_spawn_file_actions_addfchdir_np` is glibc 2.29.** Below it, the
parent changes its own directory to the child's for the moment of the
spawn (`O_PATH` of `.` kept, `fchdir`, spawn, `fchdir` back), which the
child copies. A thread of the program's that opened a relative path in
that moment would see the other directory; Geng's program has one thread,
and the runtime's own threads open no relative paths. Failing to change
back crashes the program, since every relative path after it would be
wrong.

**The compiler links `-ldl` on Linux** (`Terminal.Native`): Boehm's
`dlopen` is in libc only from glibc 2.34, and 2.28 keeps it in libdl. On a
newer glibc libdl is an empty stub.

**How it is held.** `GENG_OS_NO_PIDFD_OPEN` and `GENG_OS_NO_ADDFCHDIR`
force the two fallbacks on a machine that does not need them, and
`harness/run.py`'s `geng-c` adds a run's own defines from
`GENG_RUN_CFLAGS`. The four `os-process` cases (`spawn`, `run`, `reaped`,
`terminal`) pass with both defines, and failed when the fallback was made
not to compile, so the defines reach the build. puritty's RHEL8 build,
run in an AlmaLinux 8 container under Xvfb with and without
`GENG_OS_NO_PIDFD_OPEN`, ends by itself when its program does
(puritty `docs/rhel8-etx.md` RE5). The real kernel is Gilbert's VM.

## OS37 · A child gets descriptors 0, 1 and 2, and no others (2026-11-15)

Gilbert, on puritty: the shell it starts held puritty's font files.
Measured on gmktec7, a zsh under puritty had descriptors 4 and 5 open on
`Fira_Code_Light.ttf`, and every program it ran had them too. `os` opens
every descriptor of its own close-on-exec (§OS20), but a library's need
not be: FreeType opens a face's file with `fopen`, which is not, and keeps
it open while the face lives.

**Now** a spawn closes every descriptor from 3 in the child, whoever opened
it: with glibc 2.34 and later by the spawn's own last file action,
`posix_spawn_file_actions_addclosefrom_np(3)`, after the ones that set up 0,
1 and 2; before 2.34 (RHEL8's 2.28) the parent marks every descriptor from
3 close-on-exec just before the spawn (`closed_on_exec_from`, by
`/proc/self/fd`, or every number up to the limit without it), which a
thread of the program's opening one in that moment could still leak. Windows
needs nothing: a child on a pseudo console inherits no handles, and a piped
one only those its handle list names.

Measured, puritty built three ways and a shell run under it on a virtual
display listing `/proc/$$/fd`: without the change, 0, 1, 2, the shell's own
10 and the four DejaVu Sans Mono faces (4 to 7); with it, by either path
(the fallback forced), 0, 1, 2 and 10. The `os` cases pass on `geng-c` and
`geng-c-gc` (46, the rest Windows').

## OS38 · A terminal's size in pixels (Dnene61, 2026-11-17)

puritty draws images (Sixel, Kitty's, iTerm2's), and a program that draws
one sizes it by the terminal's pixels: timg reads them from `TIOCGWINSZ`
when they are set, other programs read only that. `Os.Process` gave the
size in cells alone, so every pty puritty started said 0 by 0 pixels.

**Dnene61**: `TerminalOptions` and `TerminalSize` carry the terminal's
size in pixels beside its cells, `widthInPixels` and `heightInPixels`, 0
when not known, 0 to 65,535 each (Linux's `unsigned short`); a value
outside is refused before anything starts, as a size in cells out of
range is (§OS25). On Linux they are the pty's `ws_xpixel` and
`ws_ypixel`, at the start and at each `resize`. On Windows a pseudo
console has no size in pixels: they are checked and not passed on. A
record field each, not a second function: Geng has no users to keep
(the callers were puritty's three and five corpus cases).

Measured: `os-process-terminal` gains three rows, the pixels a program
reads at the start (800 by 480) and after a resize (990 by 660), by
Python's `ioctl` since no shell command prints them, and 65,536 refused;
it and the other changed cases pass on `geng-c` and `geng-c-gc`, their
Windows forms unchanged (`os-process-terminal-windows` keeps its known
Wine divergence). puritty's pty under the gate's font says 720 by 408
for 80 by 24 cells of 9 by 17 (puritty `docs/images.md` IM21).

## OS39 · Setting a file's times (Dnene63, 2026-11-20)

*Why.* puritty's transfer engine keeps a file's modification time across
a copy (puritty `docs/sftp.md` FT17). An upload's is set by the server
(`fsetstat`); a download's has to be set here, and `Os.File` could read a
file's times (`metadata`) but not set them, so a download came down with
the time it was written.

**Dnene63**: `Os.File.setTimes : Permission -> { modified : Maybe
Time.Posix, accessed : Maybe Time.Posix } -> Path -> Task Error {}` sets
when a file was last changed and last read, to the millisecond,
following links. A `Nothing` leaves that time as it is, which both
platforms can say: a copy wants its source's modification time and has
no reason to invent a read time. By path, not by handle: the caller
sets the time once the file is written and closed, and a later write
through a handle would move it again.

- Linux: `utimensat(AT_FDCWD, path, times, 0)`, a time not given as
  `UTIME_OMIT`. Seconds are rounded down, so a time before 1970 keeps
  its milliseconds.
- Windows: the path opened with `FILE_WRITE_ATTRIBUTES` and
  `FILE_FLAG_BACKUP_SEMANTICS` (a directory too), then `SetFileTime`,
  a time not given as `NULL`. A `FILETIME` has nothing before 1601: such a
  time is refused with `ERROR_INVALID_PARAMETER`, whose kind is `Other`.

Neither platform lacks it. The creation time Windows keeps is not set:
Linux has none to set, and no caller wants one.

**Tested.** `accept/os-filesystem` gains three rows: both times set and
read back to the millisecond, the read time alone set with the changed
time kept, and a missing file's `NotFound`. They pass on `geng-c`,
`geng-c-gc` and `geng-c-windows` (Wine), and on beelink1 (Windows 11),
where the case's program built by `bench/windows-kit/build.py -f
os-filesystem` prints `expected.txt` to the line; every other `os-*`
case passes as before. puritty's `transfer.py` `download` pin now says
the file's time is the host's.


## OS40 · A pipe's server cannot act as the user, and a handle's owner is asked (Dnene75, 2026-11-27)

*Why.* puritty's code review W5. puritty reaches Windows' ssh agents through
named pipes (`\\.\pipe\openssh-ssh-agent`, Pageant's) with `Os.File.open`,
whose `CreateFileW` passed no `SECURITY_SQOS_PRESENT`. Under Windows'
default, the pipe's server may then impersonate the client
(`ImpersonateNamedPipeClient`) with the client's full token. A pipe's name
is anyone's to take first, and OpenSSH's agent service is off by default,
so its name is usually free. A service account with
`SeImpersonatePrivilege` that creates it gets the user's token at the next
login through it: a local escalation of privilege. A fake agent also sees
each sign request and chooses what to answer. PuTTY guards against both
on these same pipes: it asks for identification only, and compares the
pipe's owner with the user.

**Dnene75**, two parts.
- **Every Windows open** passes `SECURITY_SQOS_PRESENT |
  SECURITY_IDENTIFICATION` (`open_file`, used by `open`, `readFile`,
  `writeFile`, `copy` and the rest). A pipe's server can tell who the
  client is and cannot act as them. On a file that is not a pipe the flags
  mean nothing. It is the default and not an option. The alternative, an
  option on `open`, would leave every other caller with the impersonation
  default, which no caller in this repository or puritty wants, and a
  program that wants a server to act as its user can be given a way when
  one exists. `open`'s documentation says it in a paragraph.
- **`Os.File.owner : Handle -> Task Error Owner`**, with `type Owner =
  ThisUser | TheSystem | Administrators | AnotherAccount`, says who owns
  what a handle has open. It asks the open handle, so what is checked is
  what is then read and written, with no window between a check by path
  and an open. On Windows it is `GetSecurityInfo(SE_KERNEL_OBJECT,
  OWNER_SECURITY_INFORMATION)`. The owner is `ThisUser` when it is the
  process token's user or the token's default owner: an elevated
  administrator's is the Administrators group, and what it makes is its
  own. Otherwise it is `TheSystem` for LocalSystem, `Administrators` for
  that group, and `AnotherAccount` for anything else. On Linux it is
  `fstat`'s `st_uid`: the effective user, root, or another account.
  Linux has no `Administrators`.

**Tested.** `accept/os-filesystem` gains a row: a file the program made is
`ThisUser`'s. It passes on `geng-c`, `geng-c-gc`, `geng-c-gcc` and
`geng-c-windows` (Wine), and on beelink1 (Windows 11), where the case's
program from `bench/windows-kit/build.py -f os-filesystem` prints
`expected.txt` to the line. Before the token's default owner was counted,
the row said `administrators` there, since the test runs elevated over
ssh. Every `os-*` case on those four targets passes as before, apart from
the recorded `os-process-terminal-windows` divergence. In puritty (its
`docs/ssh-client.md` SC46), logins through OpenSSH's agent, whose pipe
beelink1 shows as `NT AUTHORITY\SYSTEM`'s, and through Pageant's work with
the owner checked. The refusal of `AnotherAccount` was not made to happen:
that needs a pipe made by another account on beelink1.

## OS41 · A name is looked up without `AI_ADDRCONFIG` (2026-11-28)

*Why.* puritty's code review OS1. `Os.Net`'s lookup passed `AI_ADDRCONFIG`
to `getaddrinfo` (and `GetAddrInfoW`). Measured in a network namespace whose
only address besides loopback is IPv6 (`unshare -rn`, a dummy interface
with `fd00::5/64`): glibc 2.39 refuses `127.0.0.1` with `EAI_ADDRFAMILY`
and answers `localhost` with `::1` alone. `accept/os-net`, built for
native and run there, failed at its first step, `listen 127.0.0.1:0:
Address family for hostname not supported`. With loopback alone, this
glibc answers both. The flag is gone on both platforms. Every address is
tried, and Happy Eyeballs (§OS30) makes a family the machine cannot reach
cost one failed attempt.

**Tested.** `os-net`'s program prints `expected.txt` to the line in that
namespace, with loopback alone, and on the host. The namespace run is not
in a gate, since the harness does not make namespaces. Its recipe is
here.

## OS42 · A child with pipes gets no console window on Windows (2026-11-28)

*Why.* The review's OS2. From a program with no console of its own (a
GUI-subsystem one, as puritty is), Windows gave a console child whose
streams were pipes or the null device a visible console window of its
own: one for every `ssh -G` puritty runs. Measured on beelink1: a
GUI-subsystem Geng program ran `python -c` printing whether
`GetConsoleWindow()` is set, through `Process.run`, and it said "console
window". `CreateProcessW` now passes `CREATE_NO_WINDOW` for `Ignored`,
`External` and captured children. `Integrated` shares this program's
console and `Terminal` has its pseudo console, so neither changes. It
said "no console window" after, its output still read. puritty's helpers
with `External` pipes run `ssh` with `BatchMode=yes` and never prompt, so
none needed the window.

## OS43 · `run` ends a child that holds on, and `killForcibly` (Dnene76, 2026-11-28)

*Why.* The review's OS3. `Process.run`'s duration and output limit sent
`SIGTERM` once and then waited for both outputs' ends and the exit. A
child that ignores `SIGTERM`, or a child of it that holds the outputs
open, kept `run` waiting. Measured, with `accept/os-process-run`'s three
new rows: `sh -c "trap '' TERM; sleep 5; echo late"` under a 100 ms
duration answered *ok*, `late`, after the whole 5 s, with the limit not
honored at all. `sleep 5 & sleep 5` and an output limit with `SIGTERM`
ignored each took the 5 s too.

**Dnene76**: `Os.Process.killForcibly : Child -> Task x {}` ends a child
in a way it cannot catch: `SIGKILL` on Linux, through the pidfd and never
to a child that has exited, so never to a process that has its id since.
On Windows it is what `kill` already is, `TerminateProcess`. `kill` keeps
its meaning, asking. A function and not a constructor of `kill`'s: the
two calls are the two things a caller means.

`run`, once stopped by its duration or an output's limit, asks
(`SIGTERM`), forces a second later (`SIGKILL`), and a second after that
stops waiting for the outputs and fails with exit -1. A child that ends,
and whose outputs close, in between answers as before, with what it
wrote. One whose outputs a grandchild still holds answers -1 with none
(`stopGrace`, 1,000 ms each; a `Source` tells the watcher of a stop
inside a reader).

**Tested.** The three rows now end within 3 s, at exit -1. Every
`os-process` case passes on `geng-c`, `geng-c-gc`, `geng-c-gcc` and
`geng-c-windows`, apart from the recorded Wine divergence.

## OS44 · `readFile` of a FIFO, a device or a socket goes through a handle, and stops at 2^31 - 1 bytes (2026-11-28)

*Why.* The review's OS5. `readFile` opened its path for reading in place
and read to the end, doubling its buffer, and tested the 2^31 - 1 limit
after. Measured with a probe that races `readFile` against a 500 ms
timer. On a FIFO with no writer the open held the scheduler, the timer
never fired, and `timeout` ended it after 5 s. On `/dev/zero` the program
ran out of memory and died.

**Built.** On Linux the path is opened `O_NONBLOCK` and `fstat`ed: a FIFO,
a character or block device or a socket answers `GENG_OS_STREAM` (-2),
read nothing of. On Windows a handle whose `GetFileType` is not a disk
does. `Os.File.readFile` then reads the path through a handle with
`read`, which waits without holding the scheduler, failing past
2147483647 bytes as `Other` ("it holds more than 2147483647 bytes"). A
regular file whose size is past 2^31 - 1 fails with `EFBIG` before a byte
is read, and one that grows while it is read (or, as `/proc`'s, says no
size) stops there too. A directory still reads as before.

**Tested.** The probe: a FIFO with no writer, the timer wins; with a
writer, its 6 bytes; a regular file and `/dev/null` as before;
`/dev/zero` fails at the limit in 0.68 s at a 2.2 GB peak, where it
grew until it died before.

## OS45 · A listened signal is handed on, so a collection cannot let it end the program (2026-11-28)

*Found* while §OS43 was tested: `accept/os-signal` on `geng-c-gc` (a
collection every 250 allocations) died of `SIGTERM` in three runs of
three, where it passed three of three without §OS43's change. The case
listens for `SIGTERM`, and a child shell sends it, `kill -TERM $PPID`.
`strace -f` showed the program's first thread (`geng_main`'s, which
blocks every signal, D895) take `SIGPWR`, Boehm's stop-the-world, and then
`SIGTERM`, and be killed by it. Boehm's suspend handler waits in
`sigsuspend` with a mask from `GC_remove_allowed_signals`, which takes
`SIGINT`, `SIGQUIT`, `SIGABRT` and `SIGTERM` out. So for as long as a
collection has a thread stopped, those four can be delivered to it, and
their default action ends the program, listened for or not. §OS43's
`run` allocates more, and the stress collector now stopped the world at
that moment every time. The window was there before: any program that
listens for `SIGTERM` and collects while one arrives. Programs link
Nix's `libgc`, so the vendored Boehm (`packages/c-backend/boehm`, a
library's) is not what to patch.

**Built** (`geng_os_signal.c`). While a signal is listened for it also
has a handler, `forward`, which hands it to the program's thread with
`pthread_kill`, which is async-signal-safe. There it is blocked, so it
waits for the signalfd as one sent there would. The handler runs only on
a thread that did not block the signal: in a stopped thread's
`sigsuspend`, or on a thread a C library started unblocked. The
disposition it replaced comes back when nobody listens any more, before
the signal is unblocked, so "a signal nobody listens for ends the
program" holds as before. A child starts with `CLONE_CLEAR_SIGHAND`, so
it does not inherit the handler.

**Tested.** `os-signal` passes three runs of three on `geng-c-gc`,
`geng-c` and `geng-c-gcc` each, `geng-c-gc` among them with §OS43's
change, where it had failed every time.

**On beelink1** (`bench/windows-kit`), 16 of the 18 `os-*` cases pass with
§OS41 to §OS44, `os-filesystem`, `os-net`, `os-process-run-windows`
and `os-process-spawn-windows` among them. `os-process-terminal-windows`
and `os-signal-windows` time out there, with these changes and without
them. Both want a console of the program's own, which a run over ssh
does not give. Not looked into further.

## OS46 · `copy` refuses to copy a file onto itself, which emptied it (2026-11-29)

*Why.* puritty's code review's OS6. `copy` opened `to` with `O_TRUNC`
(Windows `CREATE_ALWAYS`) after opening `from`, with no test that the two
were one file, so a copy of a file onto itself, by one path, two
spellings or a link, emptied it before its first read and succeeded.
`cp` refuses this by the device and inode.

**Built.** `to` is opened without emptying it (`O_WRONLY | O_CREAT`;
Windows `OPEN_ALWAYS`), and compared with `from`: on Linux by `fstat`'s
`st_dev` and `st_ino`, on Windows by `GetFileInformationByHandle`'s
volume serial and file index. One file is refused with a new code,
`GENG_OS_SAME_FILE` (-3), about the second path: kind `Other`, detail "it
is the file copied from, which copying would empty". Otherwise a regular
file (on Windows a file on a disk) is emptied (`ftruncate`,
`SetEndOfFile`) and written as before; a FIFO or a device, which cannot
be emptied and was not by `O_TRUNC` either, is written as it is.

**Tested.** `accept/os-filesystem` gains two rows, a copy of `b.txt` onto
itself refused and `b.txt` still `hello world`, on `geng-c`, `geng-c-gc`
and `geng-c-windows`. `Os.Path` takes a `.` out of a path, so a second
spelling of one path is the same path, and `os` makes no links: a probe
on Linux copied a file onto a symlink to it (refused, the file kept),
onto `/dev/null` (written), and over a longer file (cut to the copy).

**Not done.** A copy that fails partway still leaves `to` cut short; a
copy to a temporary name and a rename would keep the old file whole, at
the cost of its owner, its mode and its links, which `copy` keeps now.

## OS47 · Windows' random bytes fail when the system's generator does, where they waited without end (2026-11-29)

*Why.* puritty's code review's OS11. `Os.Random.bytes` on Windows asked
`rand_s` again until it answered, with no limit, on the scheduler's
thread, where Linux's row answers `getrandom`'s failure; and
`makeTemporary` ignored a failed `rand_s` and named every directory
`prefix` and `aaaaaa`. A key's maker (puritty's ssh client) must not
hide that it has no randomness, and must not hang the window either.

**Built.** A failed `rand_s` fails the row at once with a new
Windows-only code, `GENG_OS_NO_RANDOM` (-4): kind `Other`, detail "the
system's random generator failed". `rand_s` answers a C `errno`, not a
Windows error code, so its own value says nothing `FormatMessageW` could
put in words. `makeTemporary` fails the same way.

**Tested** by reading only: `rand_s` wraps `RtlGenRandom`, which no case
can make fail. The `os` cases pass on `geng-c-windows` as before.

## OS48 · A batch file is refused whatever trailing dots and spaces its name has (2026-11-29)

*Why.* puritty's code review's OS14. `Os.Process` refuses a batch file
(`m4-windows.md`), which `CreateProcessW` would run through `cmd.exe`
with its own reading of the command line, by the name's last four
characters. Win32 takes trailing dots and spaces off a name's last part,
so `run.bat.` and `run.bat ` named the batch file, passed the test, and
ran it: the hole Rust closed after its first fix (CVE-2024-43402).

**Built.** `is_batch` tests the extension with the name's trailing dots
and spaces taken off, as Rust does.

**Tested.** `accept/os-process-run-windows` writes a `run.bat` that
writes a file, runs it by its name, with a trailing dot and with a
trailing space, and says whether the file was written. Under Wine all
three were refused before the fix too, so the case was also built for
Windows, before and after, and run on a Windows 11 machine. Before, the
two names with a trailing character ran the batch file and its file was
written; after, all three are refused, kind `Other`, and it is not.

## OS49 · A kernel without `waitid(P_PIDFD)` reaps a child by its pid, where every child read as ended (2026-11-29)

*Why.* puritty's code review's OS12. `reap` asked `waitid(P_PIDFD)` and
took any failure as the child's exit, with code -1. §OS36 covered a
kernel without `pidfd_open` (4.18, by `ENOSYS`), but Linux 5.3 has
`pidfd_open` and the `clone3` `pidfd_spawn` uses, and answers `EINVAL`
to `waitid(P_PIDFD)`, which came in 5.4: every child, a tab's shell, read
as ended as soon as it was started, its pidfd closed, the child left
running and later a zombie. SLES 15 SP2 and Leap 15.2 run 5.3.

**Built.** A child with a pidfd keeps its pid beside it, from
`posix_spawn`, or from `/proc/self/fdinfo` for `pidfd_spawn`'s. `waitid`
answering `EINVAL` or `ENOSYS` sets `no_waitid_pidfd` for the program
and is not an exit; from then on a child is still woken by its pidfd's
`poll`, which 5.3 has, and reaped by `waitpid` on its pid, `ECHILD` an
exit with no code of its own as before. The child stays where it is, so
nothing young is listed from a static. Only `ECHILD`, and a real answer,
are an exit through `waitid`.

**How it is held.** `GENG_OS_NO_WAITID_PIDFD` sets the flag from the
start, as `GENG_OS_NO_PIDFD_OPEN` does for §OS36's fallback, through
`GENG_RUN_CFLAGS`. The four `os-process` cases pass on `geng-c` and
`geng-c-gc` as they are, with the define, and with §OS36's two. An
`#error` behind the define failed the build, so it reaches it; and the
old reading, with `waitid` made to answer `EINVAL`, failed all four
cases, which pass now.

## OS50 · A child starts with every signal at its default, not only `SIGPIPE` (2026-11-29)

*Why.* puritty's code review's OS4. The spawn emptied the child's signal
mask and set `SIGPIPE` back to its default, and no other: a handler is
reset by `exec`, an ignored signal is not. A program started by `nohup`,
or by a launcher that ignores `SIGHUP`, `SIGINT` or `SIGQUIT`, gave that
to every child, and puritty to every shell in every tab and all they
ran: a tab closed hangs its terminal up, and its programs, ignoring
`SIGHUP`, were left running.

**Built.** `posix_spawnattr_setsigdefault` is given `sigfillset`'s set,
every signal but the two glibc keeps for itself; the spawn passes over
`SIGKILL` and `SIGSTOP`.

**Tested.** A probe runs `grep SigIgn /proc/self/status` in a child, from
a shell that ignores `SIGHUP`, `SIGINT` and `SIGQUIT`: the shell's own
mask is `7`, the child's was `7` before and is `0` now. `os` has no way
to ignore a signal (it listens, and a handler is reset by `exec`), so no
case can start ignoring one. The `os` cases pass on `geng-c` and
`geng-c-gc`, and the process cases with §OS36's defines.

## OS51 · A link-local IPv6 address keeps its scope, so `fe80::…%eth0` can be reached (2026-11-29)

*Why.* puritty's code review's OS13. A looked-up address was held as its
family and 16 bytes; `getaddrinfo` answers a link-local address's
interface in `sin6_scope_id`, which was dropped, and a `connect` to
`fe80::…` with scope 0 fails with `EINVAL`. `ssh fe80::1234%enp3s0`, the
usual way to reach a device with no configured address, failed with
kind `Other`, "Invalid argument".

**Built.** An entry is 21 bytes, the family, the 16 bytes and the scope
in 4, the machine's order, 0 for none and for IPv4 (`ENTRY` on both
systems, `Os.Net`'s `entrySize`); the lookup writes the scope and both
`sockaddr_in6`s made from an entry, to connect and to listen, read it.

**Tested.** A probe listens on `::` and connects to an address: to this
machine's own `fe80::…%wlp7s0` it failed with `Invalid argument` before
and connects now, and to `::1` as before; built for Windows, to a
Windows 11 machine's own `fe80::…%16`, it connects. `accept/os-net`
passes on `geng-c`, `geng-c-gc` and `geng-c-windows`.

## OS52 · Closing a handle fails the reads and writes parked on it (Linux), where they watched whatever took its number next (2026-11-29)

*Why.* puritty's code review's OS15. A read or a write that waits in
the scheduler's `poll` holds the descriptor's number, not the handle.
`close` gave the number up and left them waiting: when nothing took the
number, `poll` answered `POLLNVAL` and they failed; when an `open`, a
pipe, a pty or an `accept` in the same turn was given it, they watched
that file instead, and stayed parked until it was ready, or for ever,
counting all the while as a wait for the stall rule. A tab closed while
its reader waited, and another opened at once, is that. Windows cancels
what is in flight in `close`.

**Built.** A parked read, write or `writable` is on its handle's
`parked` list while it waits (a field the handle's header names, the
list doubly linked through the `pending`s, every link written through
the write barrier), and leaves it when it is answered or cancelled.
`close` takes each off, cancels its wait in `poll` and fails it with
`EBADF`, before giving the descriptor up. A connection's reads and writes
are the same rows, so sockets have it too.

**Tested.** A probe spawns `sleep 3` with its output piped, parks a read
on the pipe, and 100 ms later closes it and spawns another `sleep 3`,
whose pipe takes the number: the read failed `EBADF` after 3.1 s before,
when that other pipe ended, and after 0.1 s now. The `os` cases pass on
`geng-c` and on `geng-c-gc`, which collects every 250 allocations, and
the process cases there with §OS36's defines. puritty, built with it,
passes its window gates that close tabs while their reads wait.

## OS53 · Eight small ones from puritty's review: a deleted executable, `move`'s second path, Windows' pipes and hidden files, a verbatim `append`, Happy Eyeballs after a failure, `makeTemporary`'s prefix, and a socket's write (2026-11-29)

puritty's code review's OS7, OS8, OS10, OS17, OS18, OS19, OS20 and
OS21, each measured where it could be.

- **OS7, `Os.Env.executable` of a file removed since.** `/proc/self/exe`
  reads as the path and " (deleted)", which names nothing: a terminal
  starting its settings window after a package upgrade failed
  `NotFound`. When the suffix is there and nothing is at the path, the
  answer is `/proc/self/exe` itself, which a spawn runs as the program's
  own image (`geng_os_deleted`). `Process.directory` answers none for a
  working directory removed since. A probe that removes its own file and
  starts itself again: before, the path with the suffix, and the spawn
  failed; now `/proc/self/exe`, and the child runs.
- **OS8, `move`'s failure about `to`.** The row adds `GENG_OS_SECOND` for
  a `to` that cannot be a path, and `move` decoded with `Row.attempt`, so
  a NUL in `to` failed `Other`, about `from`, "Unknown error 1048575". It
  decodes with `attemptBetween`, as `copy` does: `accept/os-filesystem`'s
  new row fails `InvalidPath` about `x<NUL>y`.
- **OS10, Windows' `make_pipe` on failure** closed what it made and left
  the closed values in its out-parameters, which the spawn's cleanup
  closed again, perhaps another thread's handle by then. Both are
  `INVALID_HANDLE_VALUE` after a failure. By reading: no case makes a
  named pipe fail.
- **OS17, `Path.append` onto a verbatim base** pasted a child's bytes as
  written, so `\\?\C:\dir` and `sub/file.png` made `\\?\C:\dir\sub/file.png`,
  one name with a `/` in it to Windows, while its names said two. A child
  that is not verbatim is written as its names joined by `\`:
  `accept/os-path-windows`'s new row is `\\?\C:\dir\sub\file.png`, and its
  built paths read back as themselves, which with the old `append` they
  did not.
- **OS18, Windows' replacing writes on a hidden or system file.**
  `CREATE_ALWAYS` refuses one whose attribute the call does not name, so
  saving a hidden settings file failed `PermissionDenied`. `writeFile` and
  `open` with `CreateOrEmpty` open with `OPEN_ALWAYS` and then empty a
  disk file (`SetEndOfFile`), as Rust's `File::create` does. A probe built
  for Windows and run on a Windows 11 machine: a file made, hidden by
  `attrib +h`, written by both: "Access is denied" before, written now,
  and still hidden.
- **OS19, Happy Eyeballs after a failure.** A failure while another
  attempt was in flight went back to the race, which began a new 250 ms
  wait for the next address; RFC 8305 §5 starts the next at once. A
  failure now starts the next address when one waits. By reading: no
  case resolves a name to several addresses that fail in turn.
- **OS20, `makeTemporary`'s prefix with a separator** made the directory
  outside the temporary directory (`../x`) or failed about a path not
  written (`a/b`). A prefix holding `/`, and on Windows `\` or `:`, fails
  `InvalidPath` (`GENG_OS_SEPARATOR`, -5). `accept/os-filesystem`'s row
  that made a prefix of `no-such-directory-geng/x` to reach `NotFound`
  now says it holds a separator, `InvalidPath`, on Linux and Windows.
- **OS21, a pipe's write in four calls.** Every write on a pipe was
  `rt_sigpending`, `rt_sigprocmask` twice and `write`, so that `EPIPE`
  raised no `SIGPIPE`. A connection's handle is marked (`GENG_OS_SOCKET`)
  and written with `send` and `MSG_NOSIGNAL`, one call; a pty's master,
  which fails `EIO` and never raises `SIGPIPE`, is written plainly; a
  child's pipe keeps the mask. `strace -c` of a probe writing 200 single
  bytes over a loopback connection: 207 `write`, 421 `rt_sigprocmask` and
  200 `rt_sigpending` before; 200 `sendto` now.

**Tested together.** The `os` cases pass on `geng-c`, `geng-c-gc` and
`geng-c-windows`, but for `os-process-terminal-windows`'s known
divergence. Two Windows cases that timed out on two runs did so on a
Wine prefix holding orphans of earlier runs (`services.exe` and the rest
from servers that had gone, which `wineserver -k` does not reach); with
those ended, every case passes. puritty built with all of it passes
`sshwindow` 35 of 35 (a connection's writes), `tabpaste`, `paste` and
`keys` (a pty's), and `closedterm`.

## OS54 · Dnene80: whether standard error is a terminal (2026-11-30)

puritty's code review (its `docs/code-review/15-dep-libs.md` LB14) found
that `gren-argparse`'s `os` runner decided color and width for the errors
it writes to standard error from standard output, the only stream
§OS29's D1048 could ask about. `program --bad 2> errors.log` from a
terminal wrote color codes into the file, and `program --bad | cat`
printed the error uncolored and wrapped at 80 columns.

**Dnene80: `Os.Env.standardErrorTerminal : Task x (Maybe { columns : Int,
rows : Int })`**, D1048's answer for standard error: `isatty(2)` and its
`TIOCGWINSZ` on Linux, `GetConsoleScreenBufferInfo` of
`STD_ERROR_HANDLE` on Windows. The runner renders help for standard
output's terminal and errors for standard error's.

`accept/os-env` and `accept/os-env-windows` print it after standard
output's answer: `False`, as the harness reads standard error through a
pipe too. They pass on `geng-c`, `geng-c-gc`, `geng-c-gcc` and
`geng-c-windows`. The terminal answer was checked by hand under `script`
with `gren-argparse`'s `examples/os-no-subcommand`, given an unknown flag:
with standard error sent to a file the file holds no escape codes, and
with standard output piped the error on the terminal is colored.

node's `Terminal` (stock and this fork's `Terminal.describe`) says only
whether standard output is a terminal, so `gren-argparse`'s node runner,
and the Gren version on its `main`, still render errors for standard
output. Their documentation says so.

## OS55 · Dnene81: a directory only its owner can enter (2026-11-30)

puritty's SSH client made a missing `~/.ssh` with `createAll`, which is
`mkdir(…, 0777)` under the umask, 0755 usually, so other users could
list it and read `known_hosts` (a security review, puritty
`ssh-client.md` SC47). `os` had no way to ask for less: permissions are
OS16's open feature.

**Dnene81: `Os.Directory.createPrivate : Permission -> Path -> Task
Error {}`**, `create` with `mkdir(…, 0700)` on Linux, which the umask
can only narrow. On Windows a new directory inherits its parent's ACL,
which under the user's profile is the user's alone, so it is `create`
there. It is not OS16's permissions API, which is still open; it is the
one thing a program keeping secrets needs before that.

Checked by hand: under umask 002 a directory it makes is 700, and a
second call on it fails, as `create` does.

## OS56 · A security review of the native runtime (2026-11-30)

Gilbert asked for a review of Geng and puritty for security problems,
and for the ones that need no decision of his to be fixed. The native
runtime's findings, each checked against the code first, and each fixed
here but where said:

- **N1, `removeAll` followed a directory swapped for a link** and removed
  what the link led to (the class of Rust's CVE-2022-21658). nftw(3)
  reopens each directory by path. The Linux walk is now relative to
  descriptors: a directory is opened from its parent's with `O_NOFOLLOW |
  O_DIRECTORY`, and each entry is `unlinkat` relative to the directory it
  is in, so a swapped link is refused (`ELOOP`), never followed. Measured
  with a probe racing a thread that swaps `tree/d` for a link to a victim
  directory: nftw lost the victim's eight files at round 1,124; the new
  walk lost none in 6,000 rounds. **Windows** walked by path; it walks
  by handle since §OS57 (Dnene85).
- **N2, a spawn's `argv` and environment were filled without the write
  barrier** (review-2026-11-21 N1's kind, missed in `geng_os_process.c`).
  An array of 4,093 or more pointers is old from the start; each argument
  copied into it is young. Under `geng-c-gc`, `/bin/echo` given 6,000
  arguments printed 54,496 characters of the 124,890 sent. Every store
  is barriered now, on both platforms; `accept/os-process-many-arguments`
  is the case.
- **N3, Windows opens a named pipe could impersonate**: `metadata`,
  `exists`, `realPath`, `setTimes` and `watch` opened without
  `SECURITY_SQOS_PRESENT | SECURITY_IDENTIFICATION`, which §OS40 gave
  `open_file` alone. All now have it. By reading.
- **N4, every native program wrote at exit to a file the environment
  named** (`GENG_GC_PAUSES`, `GENG_NURSERY_STATS`), as whatever privilege
  it ran with. The runtime reads its settings with `secure_getenv` on
  glibc, so a setuid or setcap program reads none, and opens a report
  with `O_NOFOLLOW`. Checked by hand: the named file is written, and a
  link named instead is refused, its target untouched.
- **N5, `writeFile` and `copy` on a FIFO stopped the whole program** in
  `open(2)` (§OS44's kind, which fixed `readFile` alone). Both open
  without blocking and answer `GENG_OS_STREAM` for a FIFO or a device,
  and `Os.File` writes those through a handle, whose wait is a task's.
  `accept/os-file-fifo-write`: the old code printed nothing for five
  seconds; now the tick prints while the write waits for its reader.
  `GENG_OS_STREAM` is -6: it was -2, which on Windows is also
  `GENG_OS_NOT_WTF8`, so a path that is not WTF-8 was taken for a stream
  (`accept/os-names-windows` found it when `writeFile` began to look).
- **N6, a read on a closed standard or FIFO handle waited forever** on
  descriptor -1, which `poll` never reports; it fails `EBADF` now.
- **N7, closing a listener left a parked `accept` watching its number**,
  which the next socket or pipe may take (§OS52's kind for listeners). The
  listener keeps its parked accepts, and `listenerClose` fails them
  `EBADF`. By reading: a probe could not open the window, as the event
  loop's next `poll` reports the dead descriptor first.
- **N8, Windows child pipes had predictable names**, so another user could
  make one first or connect to a child's end before this program; each
  name has 64 bits from `rand_s` now.
- **N9, a terminal's size packed into an `int32` overflowed** for 32,768
  columns or more; each is held to 32,767.

`os-process-run` fails on `geng-c`, `geng-c-gc` and `geng-c-gcc` with and
without these changes: its row "an output limit, SIGTERM ignored" gets
`stdout more`, where the expected output has none. That is the documented
behavior ("the run fails with what it wrote up to the limit"), so the
expected line is likely what is stale, but which of the run's two racing
endings wins depends on the `sh` and the timing, and it is left for a
look of its own. *It was the `sh`, §OS58.* On Windows, `os-write-some-windows` and
`os-stalled-beside-child-windows` timed out with and without these changes
until the harness's Wine prefix was cleared of orphans; after, every
Windows case passes.

## OS57 · Dnene85: `removeAll` on Windows walks by handle (2026-11-30)

§OS56's N1 left Windows: its walk looked at a child's attributes by path
and then listed it by path, so a directory swapped for a junction between
the two had the walk go into the junction's target and delete what was
there. Gilbert decided (Dnene85) on the walk Rust's std took for
CVE-2022-21658, and `geng_os_directory.c` has it:

- The path is opened with `FILE_FLAG_OPEN_REPARSE_POINT`, so a link at the
  root is opened as itself and deleted, as before.
- A directory's entries are listed from its handle
  (`GetFileInformationByHandleEx`, `FileIdBothDirectoryInfo`), and each child
  is opened relative to it: `NtCreateFile` with the parent's handle as
  `RootDirectory` and `FILE_OPEN_REPARSE_POINT`. ntdll is in every process;
  `NtCreateFile` and `RtlNtStatusToDosError` are looked up in it at run time.
- Whether a child is a directory to go into is read from the handle it was
  opened as (`FileAttributeTagInfo`: a directory and not a reparse point),
  not from its name, so a child swapped for a junction is opened as the
  junction and deleted as one.
- Everything is deleted by its handle: `FileDispositionInfoEx` with POSIX
  semantics, so a name goes at once, and ignoring the read-only attribute,
  as `unlink` ignores a file's mode on Linux (the old `DeleteFileW` refused
  a read-only file); where the file system or Windows lacks it (FAT, before
  Windows 10 1607), the plain `FileDispositionInfo`.

Measured on Windows 11 (beelink1) with a probe holding both walks: each
round makes `tree` of 200 directories of two files each, and a thread
renames them away from the end of the listing back and puts a junction to
`victim` (eight files) in each one's place while the walk removes `tree`.
The old walk: 300 rounds, 26,553 swaps, and the victim lost its files in
two of them, the first at round 259. The new walk: 1,500 rounds, 109,807
swaps, and none. Under Wine every `os-` case that removes a tree passes on
`geng-c-windows`; `os-write-some-windows` timed out there in two of three
runs, and with the old walk too: it races 400,004 bytes through a pipe and
removes nothing, a Wine timing of its own, noted and not changed.

## OS58 · `os-process-run`'s limit row was left to the shell (2026-12-04)

*Why.* The row "an output limit, SIGTERM ignored" (§OS43) failed on
`geng-c`, `geng-c-gc` and `geng-c-gcc` from 2026-11-30 (§OS56): `stdout
more` where the expected line has none. The child is `sh -c "trap '' TERM;
echo more than four bytes; sleep 5"`, and what `run` answers depends on
who holds the output when `SIGKILL` comes:

- **dash** (Ubuntu's `/bin/sh`) forks `sleep`. `SIGKILL` ends `sh`;
  `sleep`, a grandchild, still holds the output, so a second later `run`
  gives the outputs up and answers -1 with none. That is the expected
  line.
- **bash** (devbox's `sh`, nix's bash 5.3) execs a last simple command,
  trap or not, so `sleep` is the child. It ignores `SIGTERM` as `sh` did,
  `SIGKILL` ends it, the output closes, and `run` answers -1 with what it
  read: `more`.

Measured: the same build passes with a directory holding `sh` → dash put
first on the `PATH`, and fails without it. devbox has not changed since
2026-11-09, so the expected line was recorded where `sh` was dash. The
runtime was right both ways.

**Fixed in the case**: the row's `sleep` is `exec`ed, so on either shell
the child that ignores `SIGTERM` is the one `SIGKILL` ends, and the row
tests that, `stdout more`. Leaving the output to a grandchild is the row
before it, "a duration, a grandchild holding the output". The row passes
on the three targets with `sh` as bash and as dash.

The case's other `sh` rows were looked at for the same thing: "a
duration, SIGTERM ignored" has `echo late` after its `sleep`, so neither
shell execs it; "a grandchild" backgrounds one `sleep`, which holds the
output whichever shell runs the other.

## OS59 · Outputs given up answer what they gave (2026-12-04)

*Why.* §OS43's `run`, once it stopped waiting for outputs a grandchild
still held, failed with exit -1 and no output: what the readers had read
was theirs until they finished, and the give-up raced past them. §OS58
showed the cost. The same row answered `more` or nothing by whether the
shell left a grandchild, and a run's last words, often the reason it
hung, were the ones lost. Gilbert chose to keep them.

**Built.** Each output's reader races every read against a source of its
own (a source has one reader, D245). The give-up keeps §OS43's timing,
`SIGTERM`, `SIGKILL` a second later, a second more, then tells both
readers instead of failing. Each answers what it has read, marked given
up, and `run` fails with -1 and those bytes, without waiting for the
exit, as before. A reader that has not answered a second after that is
not waited for, and the run fails with none, as before.

**Tested.** `accept/os-process-run`'s new row, "a duration, a grandchild
holding the output it wrote to" (`echo early; echo late >&2; sleep 5 &
sleep 5`, 100 ms), answers `stdout early, stderr late` at -1 within
3 s on `geng-c`, `geng-c-gc` and `geng-c-gcc`, with `sh` as bash and
as dash. Without the change, it answers both empty. The code is the same
Geng on Windows, whose twin, `os-process-run-windows`, has no timed rows
and passes unchanged.

*Amended by Dnene122, 2026-12-07.* A branch that takes an item from a
reader now wins its race (`releasing.md` §RL19). So the give-up reads
`stopped` inside a race of its own, as it already did with a duration.
Read directly, `stopped` cancelled the readers and lost "more" from the
output-limit rows on the C targets (§RL19.7).
