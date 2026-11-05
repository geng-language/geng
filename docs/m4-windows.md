# M4 · A Windows native target: what it takes (survey)

Status: **survey, 2026-11-04 (§WN1–§WN11); answered 2026-11-05 (§WN12,
D1073–D1081): all nine leanings taken. §WN11's step 1 built (§WN13).** D1062 in the
register: a Windows native target, the first of the Windows work Gilbert
ordered on 2026-11-04 (the compiler first, then visiterm; read as the target,
then the self-hosted compiler cross-compiled with it, D1063). As with the
other surveys, a section stays as written when the work lands below it.

Governing decisions: **D24** (`os` ⊃ `linux` | `darwin` | `windows`), **D489**
(the program's thread, its 1 GiB stack and guard), **D490** (the C flags every
native compile passes), **D496** (clang the default C compiler, gcc the
second), **D527** (the scheduler waits on descriptors in `poll`), **D546**
(every OS-string API has an `…AsBytes` form), **D561** (the nursery), **D616**
and **D644** (each build carries its own Boehm, a library's single-threaded,
an executable's threaded), **D895** (`geng_main`'s thread blocks every
signal), **D897** (a C thread hands the program what it has through a post),
**D1045** (a read that loses a race loses nothing), **D1049** (`writeSome`
and `writable`).

Measured with geng-lang at `fe6ee9cc` and the fork at `a8cbdba3`. The
programs and scripts are in this session's scratchpad, not the repository;
§WN11's first step puts what survives into `bench/windows-survey/`.

---

## WN1 · What was asked, and what Wine can answer

The question is what stands between `geng make` on Linux and an `.exe` that
runs on Windows: the toolchain, the C the backend emits, the runtime, Boehm,
the `os` package, the build driver and the harness. Everything here was run
from Linux. Windows was **Wine 11.0** (`wine-wow64`, reporting "Windows 10").

Wine runs Windows binaries, but it is not Windows. What it says is split
three ways below:

- **Code linked into the binary**, such as mingw-w64's own `strtod` or
  Boehm. That code runs unchanged on Windows, so Wine's answer holds there.
- **Windows' own code**, such as UCRT's `strtod`, console code pages, the
  stack-overflow exception and ConPTY. Under Wine that is Wine's
  reimplementation, so its answer is a hint at most. §WN9 lists what has to
  be measured on Gilbert's machine.
- **Reading**, where nothing was run. It is marked as reading.

## WN2 · The toolchain is in nixpkgs, cached

At devbox.json's nixpkgs pin (`c80073788adf`), everything needed came from
cache.nixos.org with nothing to compile, except the clang wrapper's three
small derivations (compiler-rt's source, its libc part and the wrapper):

| package (nixpkgs attribute) | version | fetched |
|---|---|---|
| `pkgsCross.ucrt64.stdenv.cc` | gcc 15.3.0, binutils 2.46, mingw-w64 14.0.0 | 14 paths, 121 MiB |
| `pkgsCross.ucrt64.buildPackages.clang` | clang 21.1.8, same binutils | 21 paths, 291 MiB, 3 built |
| `pkgsCross.ucrt64.windows.mcfgthreads` | 2.4.2 | 1 path |
| `pkgsCross.ucrt64.windows.pthreads` | winpthreads 14.0.0 | 1 path, 70 KiB |
| `wineWow64Packages.stable` | Wine 11.0 | 17 paths, 128 MiB |

`pkgsCross.mingwW64`, which uses the old `msvcrt`, is cached as well. `ucrt64`
targets the UCRT, which every Windows 10 and 11 machine has.

Three things were found by trying:

- **nixpkgs' mingw gcc uses the `mcf` thread model** (`gcc -v`: `Thread model:
  mcf`). Every link, even a hello world's, asks for `-lmcfgthread`, and the
  wrapper does not supply it. `-L<mcfgthreads>/lib -static` fixes that, and the
  binary then imports only `KERNEL32.dll` and the UCRT's `api-ms-win-crt-*`
  sets. A static `.exe` therefore needs no DLL shipped beside it.
- **The clang wrapper links with GNU ld (`ld.bfd`), not lld.**
  `-fuse-ld=lld` is refused, because no lld is in the wrapper.
- **`-fstack-clash-protection` is ignored by clang for this target**, which
  prints `argument unused during compilation`. The harness already passes
  `-Wno-unused-command-line-argument`. gcc accepts the flag. The probes a
  Windows stack needs are `__chkstk`'s, which every compiler for this target
  emits for any frame over a page.

A C program built by either compiler ran under Wine and returned its exit
status (3).

## WN3 · The emitted C is already portable

Every C file `geng make` gave the C compiler during a `geng-c` run of the
accept corpus was kept: 246 cases, 220 passed, 25 skipped, 1 diverged, which
is `let-generalized-log`, the known §CL3.1 case. That gave 221 distinct
`program.c` files. Each was compiled for `x86_64-w64-mingw32` with
`-std=c11 -Wall -Wextra -ffp-contract=off -fno-fast-math`, against the
runtime's headers, at `-O0` and at `-O2`:

| compiler | programs | fail | diagnostics |
|---|---|---|---|
| mingw gcc 15.3, `-O0` and `-O2` | 221 | 0 | `-Wreturn-type` on `Basics.never`, in 10 programs |
| mingw clang 21.1.8, `-O0` and `-O2` | 221 | 0 | none |

The `-Wreturn-type` warning is not a Windows finding: Linux gcc gives the same
one on the same function, and the gate's `-Werror` build uses clang. 90 of
the programs use `GENG_MUSTTAIL`. clang either honours a `musttail` call or
refuses to compile it, so D14's tail calls hold on this target at `-O2`.

**LLP64.** On Windows `long` is 32 bits. A probe summing 2·10⁶ `long`s twenty
times printed 949,572,352 under Wine and 39,999,980,000,000 on Linux. The
emitted C uses `int32_t` and `int64_t`, and none of the 221 programs warned.
The runtime has four plain `long`s, all counters: `geng_allocations`,
`geng_stress_countdown`, `stress_events` and `stress_copies` in `geng.c`. It
also prints two `%lu` byte counts in `GENG_NURSERY_STATS`, which would wrap past
4 GiB. visiterm's `visiterm_x11.c` has seven, which Windows never compiles.

So the backend (`Geng.C.Low`, `Geng.C.Print`) needs nothing for Windows. The
work is in the runtime, Boehm, the `os` package and the build driver.

## WN4 · The runtime: what it uses that Windows lacks

`geng.c`, `geng_rt.c` and `geng_embed.c` each stop at their first POSIX
header (`sys/mman.h`, `poll.h`, `pthread.h`). Read from the source, here is
everything they use and what Windows has instead:

| mechanism (where) | Linux | Windows | measured? |
|---|---|---|---|
| the program's thread (`geng_main`, D489) | `GC_pthread_create`, 1 GiB stack, 1 MiB guard | `GC_CreateThread` with `STACK_SIZE_PARAM_IS_A_RESERVATION`; Windows' own guard page | no: §WN9 |
| stack exhausted (`on_fault`) | `sigaltstack`, `SIGSEGV`/`SIGBUS` in the guard, `write(2)`, `_exit(1)` | a vectored handler on `EXCEPTION_STACK_OVERFLOW`, with `SetThreadStackGuarantee` for room to run | no: §WN9 |
| `geng_catch` (D764) | `sigsetjmp`/`siglongjmp`, restoring the mask | `setjmp`/`longjmp`; mingw's x64 `longjmp` unwinds through SEH | no: §WN9, out of a vectored handler especially |
| the signal mask (D895) | `pthread_sigmask` around the program's thread | no signals to mask; §WN5's console events instead | reading |
| the nursery (D561) | `mmap` 512 MiB `MAP_NORESERVE`, 8 MiB of marks | `VirtualAlloc(MEM_RESERVE)`, and `MEM_COMMIT` for each chunk as `take_stock` activates it (`geng.c:1107`) | reading |
| a caught overflow's stack given back | `madvise(MADV_DONTNEED)` | `VirtualFree(MEM_DECOMMIT)` below the frame | reading |
| the writable statics a minor collection scans | `dl_iterate_phdr` over the program's `PT_LOAD`s | the image's own section headers (`GetModuleHandle(NULL)`, the writable sections) | reading |
| the CAFs' section (`GENG_CAF`) | `__start_geng_cafs`/`__stop_geng_cafs` | **the same:** GNU ld for PE defines both | **yes**: 3 entries, gcc and clang |
| thread-locals (`catching`, `slow_depth`, …) | `__thread` | `__thread`: clang uses native TLS (`%gs`, `_tls_index`); gcc uses emulated TLS (`__emutls_get_address`, a call each time) | **yes**, in the assembly |
| `String.toFloat` (`geng_prim.h`, §NA9) | glibc's `strtod`, correctly rounded | mingw's `__mingw_strtod` (gdtoa), linked into the binary | **yes**: §WN4.1 |
| stdout, stderr, stdin | bytes | **text mode**: `\n` → `\r\n` on write, `\r\n` → `\n` on read | **yes**: §WN4.2 |
| the scheduler's wait (`geng_rt.c`, D527) | `ppoll` on descriptors, `nanosleep`, `CLOCK_MONOTONIC` | no readiness for pipes, files or the console; §WN6 | reading |
| posts from other threads (D897) | an `eventfd` the loop polls | the loop's own wake: `PostQueuedCompletionStatus` or an event | reading |
| `geng_thread_start` | `pthread_create`, every signal blocked | `CreateThread`, or winpthreads | reading |
| the library's stack switch (`geng_embed.c`, D615) | 15 instructions of SysV x86-64, ELF `.type`/`.size` | the Win64 ABI saves `rdi`, `rsi` and `xmm6`–`xmm15` too, and the TIB's stack bounds must move with the stack; fibers do both | reading |
| the library's link | `-shared -fPIC -Wl,-z,nodelete`, `visibility("default")` | a DLL: `__declspec(dllexport)`, no `-z nodelete` (`GetModuleHandleEx` with `PIN` instead) | reading |

### WN4.1 · `strtod`: two answers, one of them about Windows

§NA9's check (`bench/native-survey/float/parse.c` and `parse_check.py`) was
built two ways and run under Wine. It compares 249,995 strings, hard cases
and 50,000 exact midpoints among them, against Python's correctly rounded
`float`:

| `strtod` | differ | holds on Windows? |
|---|---|---|
| the UCRT's (the default with `ucrt64`: the import is `strtod` from `api-ms-win-crt-convert`) | 0 | **no**: this was Wine's `ucrtbase`, not Microsoft's |
| mingw-w64's, with `-D__USE_MINGW_STRTOX=1` (`stdlib.h` then calls `__mingw_strtod`; no `strtod` import is left) | 0 | **yes**: linked into the binary, so the same code runs on Windows |

So the second one can be relied on now, and the first still has to be measured
on Windows.

### WN4.2 · Text mode

A probe wrote `a\nb\n` with `fwrite`, `c\n` with `_write(1, …)`, and read
`x\r\ny\n` from stdin. Under Wine its stdout carried `a\r\nb\r\nc\r\n`, and its
stdin read 4 bytes: `x\ny\n`. After `_setmode(1, _O_BINARY)` its stdout
carried `a\nb\nc\n`. Microsoft documents the same text-mode default for its
CRT. Geng's output is `Bytes`, and D546 makes every OS string bytes first. So
the runtime must set the three standard streams to binary before the program
starts, and `Os.File` must open every file with `O_BINARY`, or rather with
`CreateFileW`, which has no text mode at all.

### WN4.3 · Boehm

The vendored Boehm (`packages/c-backend/boehm`) is the release's files "less
what a build for Linux does not compile". That is three files:
`win32_threads.c`, `darwin_stop_world.c` and `checksums.c`. With mingw gcc:

- **The library's collector, single-threaded,** compiles from `geng_gc.c`
  unchanged. A probe that builds and drops a list of 2·10⁶ cells twenty
  times ran under Wine with the same 26 collections and 50 MB heap as the same
  probe on Linux (0.40 s against 0.27 s). This is Boehm's own code, root-finding
  included, so it is a good sign for Windows.
- **The executable's collector, threaded,** compiles, but its object leaves
  20 symbols undefined: `GC_stop_world`, `GC_start_world`,
  `GC_push_all_stacks`, `GC_thr_init`, the mark lock and the rest. They are all
  `win32_threads.c`'s. Windows needs that file carried, and the defines at the
  top of `geng_gc.c` for Windows. Those are the release's Linux `configure`
  output today: `HAVE_DL_ITERATE_PHDR`, `HANDLE_FORK` and `USE_MMAP` mean
  nothing on Windows.

Boehm's own `gctest`, built from the release tarball, was not run: the
sandbox refused to run downloaded test code. Building step 1 runs our own
probes against the carried files instead.

## WN5 · The `os` package and the other C a program links

`packages/os/src/Ext` is 1,636 lines. Here are its POSIX calls by file, and
what each becomes on Windows (reading):

| file | what it calls | on Windows |
|---|---|---|
| `geng_os_file.c` (556) | `open`, `read`, `write`, `pipe`, `fstat`, `stat`, `access`, `rename`, `realpath`, `lseek`, `ftruncate`, `fcntl` | `CreateFileW` with a share mode, overlapped `ReadFile`/`WriteFile`, `GetFileInformationByHandleEx`, `MoveFileExW(REPLACE_EXISTING)`, `GetFinalPathNameByHandleW`, `SetFilePointerEx`, `SetEndOfFile` |
| `geng_os_process.c` (456) | `posix_spawn` with file actions, `pipe2`, `pidfd_open`, `waitid`, `kill`, `fork`/`execvp`, a pty's `ioctl`/`tcsetattr` | `CreateProcessW` with a quoted command line; the process `HANDLE` is waitable, as a pidfd is; pipes overlapped only as named pipes (anonymous pipes cannot be); `TerminateProcess`; the terminal is ConPTY (`CreatePseudoConsole`, Windows 10 1809 and later) |
| `geng_os_signal.c` (162) | `signalfd`, `pthread_sigmask` | `SetConsoleCtrlHandler`, run on a thread of its own, which posts (D897) |
| `geng_os_directory.c` (191) | `opendir`/`readdir`, `mkdir`, `rmdir`, `unlink`, `fstatat` | `FindFirstFileExW`, `CreateDirectoryW`, `RemoveDirectoryW`, `DeleteFileW` |
| `geng_os_env.c` (101) | `environ`, `getcwd`, `isatty`, `ioctl(TIOCGWINSZ)` | `GetEnvironmentStringsW`, `GetCurrentDirectoryW`, `GetConsoleMode`, `GetConsoleScreenBufferInfo` |
| `geng_os_error.c` (43) | `strerror` on `errno` | `GetLastError` codes mapped to `ErrorKind`; the detail from `FormatMessageW` |

`packages/log/src/Ext/geng_log.c` uses `clock_gettime(CLOCK_REALTIME)` and
`gmtime_r`. mingw-w64 has `gmtime_s` and, through winpthreads,
`clock_gettime`.

Some of what `os` exposes was designed on Linux and needs an answer for
Windows. These are §WN10's questions 4–6:

- **`Os.Path`** is absolute when its first byte is `/` (`Path.geng:119`), and
  splits on one separator byte. Windows has `\` and `/`, drive letters,
  drive-relative paths (`C:foo`), UNC paths (`\\server\share`) and `\\?\`.
  `m3-os.md` §OS3 already says a path is "in the platform's syntax", and
  there is no Win32 parse. A path's bytes on Windows are UTF-16 units
  (`m3-os.md`, as in Rust's `OsString`). As `Bytes` they would be either the
  units themselves, or WTF-8, which is what Rust keeps inside an `OsString` on
  Windows. WTF-8 is UTF-8 wherever the name is valid UTF-16. In both,
  `toString` repairs to U+FFFD as on Linux.
- **`Os.Signal`** names six POSIX signals. Windows has console control
  events: Ctrl-C, Ctrl-Break, the console closing, log-off and shut-down. Of
  the six, only `Interrupt` is clearly one of them, and `Terminate` and
  `Hangup` are arguably the closing and shut-down events. `Quit`, `User1` and
  `User2` have nothing.
- **`Os.File.writable` (D1049)** is readiness in the API: wait until a pipe
  takes bytes. With overlapped I/O there is no readiness to wait for, only a
  write that completes. It can be had as "the last write has completed",
  which is what a loop racing `writable` against a read needs.
- **D1045's rule, that a read which loses a race loses nothing,** becomes a
  rule about `CancelIoEx`. A read cancelled after its bytes arrived has
  completed anyway, and those bytes must be kept for the next read, in the
  handle. Linux never meets this, because a read there is not started until
  the descriptor is ready.

`../visiterm/packages/x11` declares `runtime = "os"` although it needs X11.
Once `windows` is built, a Windows build of visiterm would try it and fail in
the C compiler. It should declare `linux`, so that the build refuses it by
name (D24). This is visiterm's change to make, at the time visiterm moves.

## WN6 · The event loop: readiness against completion

`geng_rt.c`'s loop is D527's: every wait is `geng_io_wait(fd, POLLIN|POLLOUT,
ready, env)`, and the loop sleeps in `ppoll` until a descriptor is ready or the
earliest timer is due. Four C files call it: `os`'s file, process and signal
rows, and visiterm's X11 connection. Windows gives readiness only for sockets
(`WSAPoll`). For pipes and files it gives completions (IOCP); for processes,
events and the console it gives waitable handles; and the console's input
cannot be read overlapped at all.

| | how | for | against |
|---|---|---|---|
| **A** | IOCP is the loop's wait: a row starts an overlapped read or write and is called on its completion; posts are `PostQueuedCompletionStatus`; timers are the wait's timeout; a process handle by `RegisterWaitForSingleObject`, which posts | the model libuv, .NET and Go's Windows poller all chose; one wait for everything | `geng_io_wait`'s readiness API becomes a completion API on Windows, so `os`'s rows are written twice, and D1045 needs §WN5's buffer |
| **B** | keep readiness: a thread per blocking handle reads into a buffer and posts what it read | `os`'s rows nearly as on Linux; D897's posts exist already | a thread per open pipe and per child; a cancelled read still owns its thread's bytes |
| **C** | `WaitForMultipleObjects` on event handles | simple | 64 handles a wait; a file or pipe still needs overlapped I/O to signal an event |

Even with A, the console's input needs a thread (B's shape), as libuv's TTY
reads have one. The leaning is **A, with B's thread for the console**, and
`geng_io_wait` kept as Linux's interface rather than forced onto Windows.

Timers: Windows' default timer resolution is 15.6 ms. A timeout of 1 ms
sleeps up to about 16 ms, unless the loop waits on a high-resolution waitable
timer (`CREATE_WAITABLE_TIMER_HIGH_RESOLUTION`, Windows 10 1803 and later).
That is from reading; `Time.every`'s accuracy on Windows is in §WN9.

## WN7 · The build driver

`Terminal.Native` already takes `GENG_CC`, `GENG_CFLAGS` and
`GENG_PKG_CONFIG`, so a cross build needs no new mechanism to name the
compiler. What it assumes about Linux:

- The executable is linked with `-lpthread -lm`. Windows needs
  `-L<mcfgthreads> -static` (§WN2) and, for A's loop, nothing else beyond
  kernel32.
- The output is `app`, with no extension. Windows needs `app.exe`. A library
  is `.dll` and an import library, not `.so`.
- Boehm is compiled with `-fPIC -fvisibility=hidden`. Both compilers accept
  both flags for this target. On PE, `-fPIC` changes nothing, and what a DLL
  exports is decided by `__declspec(dllexport)`, not by visibility. GNU ld
  exports every symbol when none is marked (reading), so a library's header
  functions must be marked, to keep the collector's symbols in.
- A library is linked `-shared -Wl,-z,nodelete`. `-z nodelete` is ELF's;
  §WN4 has the PE equivalent.
- `pkg-config` (D890) cross-compiles with its own `.pc` directory.
  visiterm's libraries (xcb and the rest) have no Windows build at all.
- **Which platform a build is for.** A native application lists
  `runtimes = ["os"]` (§NA34), and `os` stands above `linux`, `darwin` and
  `windows` (D24). Today an `os` build is a Linux build by assumption. A
  Windows build has to be one the build is asked for (question 2), and it is
  the build's runtime that decides which packages are allowed: a `linux`
  package is refused, and `os` and `windows` ones are taken.

## WN8 · The harness under Wine

- **Each Wine run costs about 13 ms** once Wine's server is up: 20 runs of a
  hello world took 0.27 s, and a cold start took 0.16 s. The prefix takes 538
  MB, made once. Running the 221 built programs is therefore cheap. The cost
  is in the builds, as it is for `geng-c` today.
- **A crash starts Wine's debugger**, which dumped registers and every process
  of the prefix when a probe trapped (the process still exited, with 29). A
  harness wants that off, through the prefix's `AeDebug` key, and wants
  `WINEDEBUG=-all`. The debugger also tried to open a window and
  reported no display driver. A console program that does not crash printed
  no such thing.
- **UBSan's runtime is not in this toolchain.**
  `-fsanitize=undefined -fno-sanitize-recover=all`, which is D490's gate,
  fails to link (`undefined reference to __ubsan_handle_add_overflow_abort`).
  `-fsanitize-trap=all` links, and traps (`ud1`) under Wine. The emitted C
  is the same on both targets (§WN3), and the runtime's platform code is what
  differs. So UBSan can stay a Linux gate, with trap mode under Wine as a
  check on the Windows runtime.
- The harness itself leans on `systemd-run`, `ulimit -v` and `perf`. Under
  Wine on Linux those still apply to the Wine process. On Windows itself they
  do not, which is D1064's question rather than this one's.

## WN9 · What only a Windows machine can answer

1. **The UCRT's `strtod`** (§WN4.1), with the same 249,995 strings, if the
   UCRT's parser is to be the one used.
2. **Stack exhaustion:** a 1 GiB reserved stack, recursion into the guard,
   the vectored handler's message and exit 1, and `geng_catch`'s `longjmp` out
   of it, with the thread still usable afterwards (D764).
3. **A console:** UTF-8 output under the console's code page (65001 or not)
   and under Windows Terminal; `standardOutputTerminal`; Ctrl-C's event
   reaching an `Os.Signal` listener.
4. **ConPTY** for `Os.Process.terminal` (D1024). visiterm on Windows needs it
   for a local shell, though not for ssh.
5. **Timer resolution:** `Time.every 1` and `Time.monotonic` against the
   15.6 ms default.
6. **Process start time**, with Defender scanning each new `.exe`. That
   matters for the harness and for `geng run`.
7. **Paths:** UNC, `\\?\` and paths longer than `MAX_PATH`; the same name in
   different cases; and a name that is not valid UTF-16, which Wine's
   filesystem cannot hold.

## WN10 · Questions, with leanings

1. **The toolchain.** *Leaning:* `pkgsCross.ucrt64`'s clang as the default
   and its gcc as the second compiler, as on Linux (D496). Both are pinned in
   devbox.json with Wine. Use the UCRT, not `msvcrt`, and link statically, so
   an `.exe` depends on nothing but Windows.
2. **How a build names Windows.** *Leaning:* the platform under `os` is a
   build input beside `--runtime`. It defaults to the machine the compiler runs
   on, and `GENG_CC` names the cross compiler. It is not a manifest key: a
   manifest lists `os`, and each build picks its platform. Packages are checked
   against the platform the build picked (`windows` takes `os` and `windows`
   packages and refuses `linux` ones).
3. **The event loop.** *Leaning:* §WN6's A. IOCP is the loop's wait; posts go
   through it; process exits are registered waits; a thread reads the console.
   `geng_io_wait` stays Linux's.
4. **A path's bytes on Windows.** *Leaning:* WTF-8. Every `…AsBytes` function
   and `Path.toBytes` stay one API on both platforms, valid UTF-16 reads as
   UTF-8, and each call converts to UTF-16 at the boundary. The alternative,
   raw UTF-16 units, makes the same `Bytes` mean different things on the two
   platforms.
5. **Signals on Windows.** *Leaning:* `Interrupt` from Ctrl-C and
   Ctrl-Break, `Terminate` from the console closing and shut-down, `Hangup`
   from log-off. `listen` fails, naming the signal, for `Quit`, `User1` and
   `User2`, which Windows does not have, instead of waiting forever.
6. **Where `os`'s Windows C lives.** *Leaning:* in files of its own
   (`Ext/windows/`, beside `Ext/linux/`), and the build compiles the ones for
   its platform, in the spirit of §NA34's "never conditional compilation".
   The C that is not platform code stays in shared files.
7. **`String.toFloat`.** *Leaning:* `__USE_MINGW_STRTOX`, so the parse is
   mingw's, which is linked into the binary and measured correctly rounded
   (§WN4.1). The UCRT's is measured on Windows only for the record.
8. **The harness.** *Leaning:* a `geng-c-windows` target. It cross-builds
   with clang, runs each case under Wine, and joins the gates once it passes.
   Gilbert's machine runs §WN9's list by hand at each step, until D1064's
   setup can run more. A hosted Windows runner (GitHub Actions has them) is
   the other way, if the repository's CI is to be used for it.
9. **The library (`runtime = "host"`, D619).** *Leaning:* after the
   executable. Neither the compiler nor visiterm needs it, and its stack
   switch is fibers' work (§WN4).

## WN11 · The steps, in order

1. **Toolchain and probes.** Pin §WN2's packages in devbox.json, put this
   survey's probes in `bench/windows-survey/`, and build Boehm's threaded
   collector for Windows with `win32_threads.c` carried (§WN4.3).
2. **A Geng program that prints, under Wine.** The runtime's executable part:
   the program's thread, the nursery's reservation and commit, the statics,
   binary stdio, the strtod, the crash, and a scheduler with timers and posts
   on IOCP. `Terminal.Native` builds `app.exe` when asked for Windows
   (question 2).
3. **`geng-c-windows` over the accept corpus**: first the cases that use
   `core` alone, then `os` and `log` as their rows are written.
4. **`os`'s rows for Windows** (§WN5), each with its corpus cases, and
   `writable` and D1045 restated for completions.
5. **On Windows**, §WN9's list, written down as measured.
6. **The library**, when something needs it.
7. **D1063**: the self-hosted compiler, cross-compiled with this target,
   once it exists.

## WN12 · Gilbert's answers (2026-11-05)

All nine leanings taken.

- **D1073**: the toolchain is `pkgsCross.ucrt64`'s clang by default and its
  gcc second, pinned in devbox.json with Wine; the UCRT, linked statically.
- **D1074**: the platform under `os` is a build input beside `--runtime`,
  defaulting to the host, with `GENG_CC` naming the cross compiler. Not a
  manifest key. Each dependency is checked against the platform the build
  picked: `windows` takes `os` and `windows` packages and refuses `linux`
  ones by name. `visiterm/packages/x11` is to say `linux`.
- **D1075**: the loop is §WN6's A: IOCP is the wait, posts go through it,
  process exits are registered waits, and a thread reads the console.
  `geng_io_wait` stays Linux's.
- **D1076**: a path's bytes on Windows are WTF-8, converted to UTF-16 at
  each call, so every `…AsBytes` function and `Path.toBytes` mean the same
  on both platforms.
- **D1077**: `Interrupt` from Ctrl-C and Ctrl-Break, `Terminate` from the
  console closing and shut-down, `Hangup` from log-off; `listen` fails,
  naming the signal, for `Quit`, `User1` and `User2`.
- **D1078**: `os`'s Windows C is in files of its own (`Ext/windows/` beside
  `Ext/linux/`), and the build compiles its platform's; no conditional
  compilation.
- **D1079**: `String.toFloat` uses mingw's parse (`__USE_MINGW_STRTOX`);
  the UCRT's is measured on Windows only for the record.
- **D1080**: a `geng-c-windows` harness target, cross-built with clang and
  run under Wine, joins the gates once it passes; §WN9's list is run by hand
  on Gilbert's machine at each step.
- **D1081**: the library (`runtime = "host"`) comes after the executable,
  when something needs it; its stack switch is then fibers.

## WN13 · Step 1 built: the toolchain, the probes, Boehm's threads

**The toolchain is pinned, but not in devbox.json.** D1073 put it there,
and that was built first: the four packages, at devbox.json's nixpkgs pin,
were `pkgsCross.ucrt64.buildPackages.clang`, `pkgsCross.ucrt64.stdenv.cc`,
`pkgsCross.ucrt64.windows.mcfgthreads` and `wineWow64Packages.stable`. They
left `cc`, `clang` and `gcc` the Linux ones. But as devbox packages, their
include and lib directories joined the shell's `NIX_CFLAGS_COMPILE` and
`NIX_LDFLAGS`. Every Linux compile then got `-isystem` for Wine's headers,
mcfgthreads' and the mingw compiler-rt's, and `-L` for mcfgthreads' Windows
library. Sixteen of the seventeen gates passed, but `run` failed one case:
`accept/os-write-some` on `geng-c-gc`. Its full terminal took 3,584 more bytes
where it takes none ("then 3584" for "then 0"). It failed three runs of three
alone, and passed two of two with devbox.json put back. The case's
mechanism was not found. It fills a pty and writes again at once, so it
depends on timing.

So the toolchain is `scripts/windows-toolchain.sh`. It builds the same four
attributes, at the nixpkgs revision devbox.json pins clang at, as out-links in
`.harness-work/windows-toolchain`. It prints the lines that put their `bin`
directories on PATH, and `GENG_WINDOWS_LDFLAGS`
(`-L<mcfgthreads>/lib -static`, §WN2):

    eval "$(scripts/windows-toolchain.sh)"

None of those directories holds an unprefixed `cc`, `clang`, `gcc`, `ld` or
`as`, so nothing a Linux build runs changes. devbox.json is as it was.
winpthreads is not pinned, since nothing uses it (below).

**Boehm's threads for Windows.** `packages/c-backend/boehm` now carries
`win32_threads.c`, the release's file, unmodified: its sha256 is the
tarball's, and the tarball's is the README's. `geng_gc.c` includes it where
the release's `extra/gc.c` does, with the pthread files. On Linux it compiles
to nothing: the threaded object is the same as before, symbol for symbol and
size for size (text 166,410, bss 1,237,920). On Windows the three pthread
files, `specific.c` and `gc_dlopen.c` compile to nothing instead.

The Windows defines are what the release's configure gives a static build for
`x86_64-w64-mingw32`, read from `configure.ac` rather than run (the sandbox
refuses to run the tarball's code, §WN4.3). nixpkgs' gcc reports thread model
`mcf`, and configure's `mcf | win32` case defines `GC_THREADS`, parallel
marking, thread-local allocation and `EMPTY_GETENV_RESULTS` (for Wine's
`getenv`), and a static build adds `DONT_USE_USER32_DLL`. `HANDLE_FORK` is
only for POSIX threads. `HAVE_DLADDR`, `HAVE_DL_ITERATE_PHDR` and the pthread
name are link tests that fail on Windows, and `_REENTRANT` is POSIX's. The rest
is Linux's list unchanged. §WN4.3 said `USE_MMAP` means nothing on Windows.
That is wrong: `os_dep.c` refuses `USE_MUNMAP` without it. The heap still
comes from `VirtualAlloc`, and unused pages are given back with
`VirtualFree`. The threads are Win32's (`win32_threads.c`), not winpthreads',
since configure defines `GC_WIN32_PTHREADS` only for the `posix` thread model.

Both compilers build the threaded object with no warning under `-Wall`. It
leaves 61 symbols undefined, every one a Win32 or C library function
(`SuspendThread`, `GetThreadContext`, `VirtualAlloc`, `_beginthreadex`, …),
where §WN4.3's build without the file left 20 of Boehm's own.

`bench/windows-survey/gc-threads.c` holds it to the job. Four threads and the
main one each keep a list of 500,000 cells live while building and dropping
twenty more, and then sum the kept list again. Three runs of each:

| build | lost lists | parallel marking | collections | heap |
|---|---|---|---|---|
| Linux, clang, pthreads | 0 of 5 | on | 19, 21, 21 | 306–322 MB |
| Windows, clang, under Wine | 0 of 5 | on | 21–23 | 282–298 MB |
| Windows, gcc, under Wine | 0 of 5 | on | 21–23 | 242–266 MB |

The probe can fail. With `CreateThread` left unredirected, so that the
collector never learns of the four threads, three of four runs hung until
the 60 s timeout and the fourth faulted writing to address 8.

**The probes are in `bench/windows-survey/`**, and
`devbox run -- bench/windows-survey/run.sh` builds and checks them all, with
the script's toolchain: 19 checks, all passing, in 23 s. The checks are §WN3's corpus compile (a
separate script, since it runs `geng-c` first, which gave 0 failures of 442
compiles per compiler at `-O0` and `-O2`), the CAF section, text mode, TLS,
the trap, both collectors and both `strtod`s. Writing them found the LLP64
point of §WN3 in the probes themselves: `gc-single.c` summed into a `long`,
which overflowed on Windows (the sum printed 949,572,352). Its sums are now
`long long`, and `gc-threads.c`'s too.

**Wine's debugger** (correcting §WN8): deleting `AeDebug`'s `Debugger` value,
in the 64-bit and the 32-bit views, does not stop Wine from starting
`winedbg` on a crash. `WINEDLLOVERRIDES=winedbg.exe=d` does: the crash prints
Wine's one line and exits. Whichever way, the exit status is the low byte of
the Windows status, 29 for `0xC000001D`.

**The carried runtime.** `Geng.C.Runtime`'s Boehm bundle is regenerated
(`native.py --embed`, 53 files), so `geng make` writes `win32_threads.c`
with the rest.

**Gates.** With the toolchain still in devbox.json, sixteen of the seventeen
(all but `fmt-fuzz`, since no syntax changed) passed together in 4,076 s, and
`run` failed only `os-write-some`, as above. With devbox.json back as it was,
`run.py -t geng-c -t geng-c-gc` gives 684 case-runs: 618 pass, 64 skip and the 2
recorded diverges, and `os-write-some` passes on both.
