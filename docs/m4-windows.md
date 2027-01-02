# M4 · A Windows native target: what it takes (survey)

Status: **survey, 2026-11-04 (§WN1–§WN11); answered 2026-11-05 (§WN12,
D1073–D1081): all nine leanings taken. §WN11's step 1 built (§WN13), and
step 2 (§WN14, D1082–D1086): a Geng program built by `geng make
--platform=windows` prints under Wine.** D1062 in the
register: a Windows native target, the first of the Windows work Gilbert
ordered on 2026-11-04 (the compiler first, then puritty; read as the target,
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
4 GiB. puritty's `puritty_x11.c` has seven, which Windows never compiles.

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

`../puritty/packages/x11` declares `runtime = "os"` although it needs X11.
Once `windows` is built, a Windows build of puritty would try it and fail in
the C compiler. It should declare `linux`, so that the build refuses it by
name (D24). This is puritty's change to make, at the time puritty moves.

## WN6 · The event loop: readiness against completion

`geng_rt.c`'s loop is D527's: every wait is `geng_io_wait(fd, POLLIN|POLLOUT,
ready, env)`, and the loop sleeps in `ppoll` until a descriptor is ready or the
earliest timer is due. Four C files call it: `os`'s file, process and signal
rows, and puritty's X11 connection. Windows gives readiness only for sockets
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
  puritty's libraries (xcb and the rest) have no Windows build at all.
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
4. **ConPTY** for `Os.Process.terminal` (D1024). puritty on Windows needs it
   for a local shell, though not for ssh. §WN18 lists what Wine could not
   show: a resize, `^C` typed and the close event reaching the program on
   the console, and Ctrl-Break reaching a handler.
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
   executable. Neither the compiler nor puritty needs it, and its stack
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
  ones by name. `puritty/packages/x11` is to say `linux`.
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

## WN14 · Step 2 built: a Geng program prints under Wine

`geng make --platform=windows` builds `app.exe`, and it runs under Wine.
`accept/array-edges` printed its expected output byte for byte, with `\n`
line endings. The program imports only `KERNEL32.dll` and the UCRT's
`api-ms-win-crt-*` sets. Measured with geng-lang at `83893333` plus this
step, and the fork at `a8cbdba3` plus this step.

**D1082: the runtime's platform code is in files of its own.** The shared
runtime (`geng.c`, `geng_rt.c`) asks the system for nothing directly. It
calls `geng_sys.h`, which `linux/geng_sys.c` and `windows/geng_sys.c`
define, and a build compiles the shared files and its platform's, with the
platform's directory on the include path. That directory also holds
`geng_platform.h`, which has the one thing that must be a macro: the catch's
jump. This is D1078's rule, applied to the runtime as well as to `os`. What
moved into `linux/geng_sys.c` is unchanged: the reservation, `dl_iterate_phdr`,
D489's thread and its fault handler, D895's signal masks, the loop's `ppoll`,
the posts' eventfd, and `geng_thread_start`. The scheduler's timers and the
posts' queue stay shared. The platform supplies the wait, the wake and the
lock (`geng_sys_loop_wait`, `geng_sys_post_wake`, `geng_sys_post_lock`), and
calls `geng_posts_ready` when it is woken. `geng_io_wait` is Linux's alone
(D1075): a Linux row compiled for Windows fails to link, rather than
stalling. A package's C follows the same rule, as
`src/Ext/*.c` plus `src/Ext/<platform>/*.c`:

| package | shared | `linux/` | `windows/` |
|---|---|---|---|
| `core` | bytes, json, `Process.sleep`, `Time.now` and `every` | console, random, `Process.work`, `Time.monotonic`, `here`, `getZoneName` | the same four: `WriteFile`, `rand_s`, `GetProcessTimes`, the performance counter, `_mkgmtime64` |
| `os` | none | all of it, moved as it was | none yet: step 4 |
| `log` | `geng_log.c`, now portable: the runtime's wall clock, and Hinnant's `civil_from_days` instead of `gmtime_r` | none | none |

`os` had to move before any Windows build of the harness's workspace would
compile, since a build compiles every dependency's C, and `os`'s is POSIX.

**D1083: `--platform` and what a build for Windows is.** `geng make` takes
`--platform=linux|windows`. Without it the platform is the machine's, and
`darwin`, which has no runtime, is refused by name. Resolution of an `os`
application now accepts packages for every platform under `os`, since one
`geng.lock` serves them all (§NA34's rule for runtimes). The native build
then refuses a package declared for another platform: "THIS PACKAGE IS FOR
ANOTHER PLATFORM". Before this, an `os` application refused a `linux`
package outright, so puritty's `x11` could not have said `linux` (§WN5). A
Windows build:

- writes `app.exe` when `--output` names nothing;
- links `-static` and no `-lpthread` (D1073);
- compiles with `-D__USE_MINGW_STRTOX=1` (D1079);
- leaves out `-fstack-clash-protection`, since clang refuses it for this
  target and `__chkstk` probes the stack instead;
- adds `GENG_LDFLAGS`, a new variable split on spaces, to the link alone.
  That is where the toolchain's `-L<mcfgthreads>/lib` goes; in
  `GENG_CFLAGS` it reached Boehm's `-c` compile too;
- refuses a library (`runtime = "host"`), which D1081 left for later.

**D1084: the stack exhausted on Windows.** A vectored handler takes
`EXCEPTION_STACK_OVERFLOW` on the program's thread. It does not run the crash
there. It changes the faulting context so that the thread goes on in
`geng_stack_exhausted`, as if the faulting instruction had called it, on stack
that is free: just below the innermost `geng_catch`'s frame, whose callees
are all done with, or 64 KiB below the stack's top when there is no catch,
since the process is then ending. Leaving the handler normally leaves the
system's dispatch as it expects to be left. Two things were found by running
it:

- **Wine commits a thread's whole stack before it runs.** `StackLimit` was
  8 KiB above the reservation's base at the program's first line, with a
  single guard page at the bottom. Wine's `grow_thread_stack` (read in
  Wine 11.0's `virtual.c`) raises the overflow only for a guard page inside
  the guaranteed space, so here it was raised on the last page.
  `SetThreadStackGuarantee`'s 64 KiB had been taken (it read back 65,536),
  but there was no guard page inside that space. The exception's own setup
  then needed 3,392 bytes, faulted on the last page, and Wine ended the
  thread: "stack overflow 3392 bytes … unrecoverable". Whether there was
  room depended on where the frames happened to fall, so the same recursion
  was caught in one binary and not in another. The runtime now places a
  guard page of its own at the top of the guaranteed space. Wine raises the
  overflow there and commits the guarantee for the dispatch. On Windows,
  which grows a stack a page at a time, the system's moving guard would
  raise the overflow at the same place, so the page only changes Wine. A
  catch puts the page back (`_resetstkoflw` would place the guard just
  below the stack pointer instead).
- **A thread the system ended was status 0.** `geng_sys_program` returned
  the program's status, which was never written. A thread that ends without
  finishing is now the crash "the program's thread ended without finishing",
  with status 1.

A caught exhaustion's pages are not given back, unlike Linux's `madvise`.
Decommitting stack below the thread's recorded `StackLimit` would leave a
stack probe that trusts it touching memory that is gone. So on Windows a
caught 1 GiB recursion stays committed for the rest of the run, a leak and
not a crash (register M7).

`bench/windows-survey/catch.c` checks it with both compilers: three catches
in a row, each 1,023 MiB deep, then the uncaught crash with D489's message
and status 1. `accept/os-stack-crash` built by `geng make` gives status 1,
the message, and the line it wrote first.

**D1085: the catch's jump on Windows** is `_setjmp(buf, NULL)` and `longjmp`.
mingw's `setjmp` passes its frame, and `longjmp` then unwinds through the
system's unwinder, which C frames do not need. Given a null frame,
`longjmp` restores the registers and nothing else. The compiler's own
`__builtin_setjmp` was tried first. Built by clang, a `geng_crash` inside a
catch came back to the catch as if it had just been set, and the job ran
again, for ever.

**D1086: the loop on Windows is the completion port from the start**
(D1075). `geng_sys_loop_wait` waits in `GetQueuedCompletionStatusEx`, with the
timer's wait rounded up to whole milliseconds, since one rounded down would
wake early and wait again. A post's wake is a packet with its own key. The
lock is an `SRWLOCK`. The port is made with the first post, and until then a
timer is a `Sleep`. A row's thread is `_beginthreadex`, not known to the
collector, as on Linux (D897). The program's thread is `GC_CreateThread`
with a 1 GiB reservation (`STACK_SIZE_PARAM_IS_A_RESERVATION`). The nursery's
512 MiB is reserved, and each 32 KiB chunk is committed when it is first
taken. The statics are the image's writable sections, read from its own
headers. The standard streams are set to binary before `main` (§WN4.2).

**gcc for Windows did not link a program with no top-level value.** The CAF
section's bounds were weak references, which GNU ld for PE leaves undefined
under gcc. The runtime now has an empty slot of its own in the section, so
the section always exists.

**Checks.** `bench/windows-survey/run.sh` has 26 checks and passes all of
them. The new ones are the catch with each compiler, and `programs.py`'s
five: `posts/` built for Linux and for Windows printing the same four lines
(a timer race, a hundred threads answering through posts while the program
allocates, fifty races whose losers' answers are refused, and a hundred
thousand messages in order), `accept/array-edges`, and
`accept/os-stack-crash`'s status, message and kept line. `posts/` passed
three runs of three under Wine.

**A first look at step 3.** Every accept case that needs only `core` (198
of them; no `os`, no packages of its own) was built with `geng make
--platform=windows` and run under Wine, once, by a scratch script, not a
harness target yet. 193 printed their expected output and status. Three
more differ only in a trailing space, which the harness's comparison
ignores, and the Linux build prints the same. Two differ:

- `core-time`: "the zone is named: no, an offset", which is D1082's
  `getZoneName` with no `TZ` (below).
- `process-work`: "a loop adds to it: no". Its loop takes a few
  milliseconds, and Wine's process times move in steps of 10 ms: a probe
  reading `GetProcessTimes` around a 0.62 s loop read 0, then exactly
  620,000 µs. Windows' own counts advance at its clock tick, 15.6 ms, so
  `Process.work` is likely as coarse there. That is for §WN9 and for step 3
  to record.

**Still to measure on Windows (§WN9).** Added by this step: a console
whose code page is not 65001 shows the UTF-8 bytes as its own code page;
`getZoneName` answers the offset unless `TZ` is set, since Windows' zone
names are not IANA's and the table is in Windows' ICU; and a `Time.every 1`
waits whole milliseconds, at the system's 15.6 ms resolution unless it is
raised.

## WN15 · Step 3 built: `geng-c-windows` over the corpus

**`harness/run.py` has a `geng-c-windows` target** (D1080). It builds each
case as a person cross-building would, and runs it as Wine runs a Windows
program:

    geng make Main --output=app.exe --platform=windows
    wine ./app.exe

The compiler is `scripts/windows-toolchain.sh`'s mingw clang, and the link
takes `-L<mcfgthreads>/lib` through `GENG_LDFLAGS`. Wine runs in a prefix of
the target's own, `.harness-work/geng-c-windows/prefix`, made by `wineboot
--init` before the workers start, since two first runs would each start
making it. Its debugger is off (`winedbg.exe=d`, §WN13), and `DISPLAY` is not
passed. A run is capped by `ulimit -v 4000000`, as `geng-c`'s are. The cap is
on Wine's processes, and the 1 GiB stack reservation, the nursery's 512 MiB
and `accept/os-stack-crash`'s full recursion all fit under it.

**UBSan traps.** UBSan's runtime is not in this toolchain (§WN8), so the C is
compiled with `-fsanitize=undefined,float-cast-overflow -fsanitize-trap=all`
at `-O1`, with `-Wall -Wextra -Werror`. Undefined behaviour is an illegal
instruction, which ends the run with status 29 and no message. That holds the
Windows runtime and Boehm's Windows build to D490's gate, and leaves the
message to Linux. No case trapped.

**Its features are `geng-c`'s less `os`**, which has no rows for Windows
until step 4. `log` needs nothing more: its C has been portable since D1082,
and every `log-*` case passes.

**The corpus.** Run whole, accept and reject, at `-j 6`:

| | cases |
|---|---|
| pass | 284 (195 accept, 89 reject) |
| recorded divergence | 2 |
| skipped by name | 1 |
| skipped for a feature | 55: `os` 24, and the 31 about JavaScript that `geng-c` skips too |
| fail | 0 |

The reject cases are compile-time and say nothing new about Windows. They
run because a build that refuses a program for the wrong platform would show
there, and they are cheap.

- **`accept/core-time`**, recorded. `Time.getZoneName` answers the offset,
  since Windows' zone names are not IANA's and `TZ` is the only name the
  Windows row reads (§WN14). The target takes `TZ` out of its environment,
  so the record is the same on every machine. A name could come from CLDR's
  `windowsZones` table, mapping `GetDynamicTimeZoneInformation`'s key
  ("Pacific Standard Time") to its zone for territory `001`
  ("America/Los_Angeles"). That is about 140 rows carried in `core`, kept
  in step with CLDR. It is registered and not built.
- **`accept/let-generalized-log`**, recorded. This is Mono's copy for each
  shape, which `geng-c` and `geng-c-gc` record already (§CL3.1). Windows
  adds nothing to it.
- **`accept/process-work`**, skipped by name. Wine's process times move in
  10 ms steps (§WN14), and the case's loop is far shorter than one: the
  whole run under Wine takes 10 ms of wall time. The answer to "a loop adds
  to it" is "no" unless the loop happens to straddle a step. Twenty runs of
  twenty said no. A divergence record would turn stale on the run that
  straddled one, so it would fail the gate by chance. A probe confirmed that
  Wine counts every thread (300 ms of spinning read as 300,000 µs on the main
  thread and on a second one), so the program's thread being
  `GC_CreateThread`'s is not the cause. `QueryProcessCycleTime`, which on
  Windows counts cycles exactly, reads 0 under Wine, so it is no way to a
  finer count that this harness could check. Windows' process times are
  likely to move at its clock tick, 15.6 ms, so `Process.work` is coarse there
  too, which §WN9's list is to measure. That goes in
  the native release notes (register M7).

**Joining the gates.** The target is in `TARGETS`, so the `run` gate runs
it. A machine without the toolchain skips it, naming
`scripts/windows-toolchain.sh`. The `run` gate passed with it in 3,363 s:
4,446 case-runs, 3,764 pass, 60 recorded divergences, 622 skipped. Measured
with geng-lang at `a8753e07` plus this step, and the fork at `73ed476f`.

**Next is step 4**: `os`'s rows for Windows (§WN5), each with its corpus
cases. That brings the 24 `os` cases in, together with `writable`, and with
D1045 restated for completions.

## WN16 · Step 4a: `Os.Path`, `Os.Error` and `Os.Env` on Windows

Step 4 is `os`'s rows for Windows. They come a module at a time, each at a
checkpoint of its own: 4a is `Os.Path`, `Os.Error` and `Os.Env`; 4b
`Os.File` and `Os.Directory`; 4c `Os.Process` and `Os.Signal`; 4d the
terminal.

**The harness skips what is not written yet.** `geng-c-windows` now has
`os` among its features. A case whose program reaches an `os` row with no
Windows C yet fails to link, and the linker names each missing symbol.
`Target.unbuilt` makes that a skip that names the rows ("no Windows row yet
for 12 of os's: geng_os_directory_list, …"), as `geng-beam`'s skip names the
bindings it has no Erlang for. A case is skipped only while every symbol its
link misses is an `os` row (`geng_os_*`). A link that misses anything else
fails. Nothing in the harness changes as rows are written.

**D1087: `Os.Path` reads the platform's syntax** (Gilbert, 2026-11-05).
In a Windows build it reads a path as Rust's `Path` reads one there:

- `\` and `/` both separate components;
- a path may start with a prefix: a drive (`C:`), a UNC share
  (`\\server\share`), a device (`\\.\COM1`) or a verbatim path
  (`\\?\C:\x`, `\\?\UNC\server\share`), in which only `\` separates and `.`
  is a name;
- the prefix is part of the root, not a component; every prefix but a drive's
  has a root whether a separator is written or not, so `\\server\share` is
  absolute;
- a path is absolute only with a prefix and a root: `\x` starts at the root
  of the working directory's drive, and `C:x` in drive `C:`'s working
  directory, so neither is;
- two paths are equal when their prefixes are equal (a drive letter compared
  without its case, a UNC prefix's separators as `\`), their roots are, and
  their components are by their bytes. `a` and `A` are two paths, as in
  Rust, though Windows' file systems usually take them for one;
- a path the module writes (`append`, `withExtension`, `relativeTo`) uses
  `\`. Appending to a bare drive writes no separator, so `C:` and `b` give
  `C:b`.

The module stays one module. A pure `c` row of each platform's,
`geng_os_path_windows`, says which syntax it is built for, and every other
line is shared. On Linux the prefix is always empty and "rooted" is
"absolute", so every answer is what it was: `accept/os-path` passes
unchanged on `geng-c`.

**A case whose spec is the platform's says which.** `posix` and `windows`
are new corpus features: `geng-c` and `geng-c-gc` have `posix`, and
`geng-c-windows` has `windows` in its place. A divergence record would be
the wrong tool here, since it records a target that misses the spec, and
here each platform's spec is different. `accept/os-path` now requires
`posix`. `accept/os-path-windows` is its twin: 38 rows over drives, UNC,
devices, verbatim paths, parents, `append`, `withExtension`, `relativeTo`,
equality and order. Its expected output was written from the rules above,
before any run, and the first run matched it.

**`Os.Error` on Windows.** A row fails with `GetLastError`'s code. The kinds
are Rust's `decode_error_kind` for Windows: `ERROR_FILE_NOT_FOUND`,
`ERROR_PATH_NOT_FOUND` and the network-path codes are `NotFound`,
`ERROR_ACCESS_DENIED` is `PermissionDenied`, `ERROR_DIRECTORY` is
`NotADirectory`, `ERROR_DIRECTORY_NOT_SUPPORTED` is `IsADirectory`, and so
on. The detail is `FormatMessageW`'s text in the user's language, without its
line break. A path whose bytes are not WTF-8 names nothing on Windows, and
fails with a code of the package's own, `InvalidPath`.

**WTF-8 (D1076)** is `windows/geng_os_text.c`. A name that is valid UTF-16
is its UTF-8. A lone surrogate is the three bytes UTF-8 would give it. A
surrogate pair is always its code point's four bytes, so that one name has
one spelling. Going back, a high surrogate's three bytes followed by a low
one's are refused, since they would be a second spelling of a pair.

**`Os.Env` on Windows.**

- The arguments come from `GetCommandLineW` and are split by the C runtime's
  rules, as Rust splits them on Windows. `main`'s `argv` has been through
  the ANSI code page, which loses what it cannot spell, and
  `CommandLineToArgvW` would make every program import `shell32`.
- The variables come from `GetEnvironmentStringsW`, split as on Linux, at the
  first `=` after the first character. So the system's `=C:=C:\x` entries
  are named `=C:`.
- The working directory is `GetCurrentDirectoryW`'s. The home directory is
  `USERPROFILE`, as Rust's `home_dir` answers on Windows; it fails with
  `NotFound` when that is unset.
- `standardOutputTerminal` is the console window's size, or `Nothing` when
  standard output is not a console.

`accept/os-env` hands its program arguments and a variable that are not
UTF-8. Under Wine they arrive as U+FFFD, because a Windows process's
arguments are UTF-16, and Wine converts the harness's bytes when it starts
one. So that case is `posix`. `accept/os-env-windows` is its twin, with
arguments that test the splitting: a quote inside an argument, a backslash
before a quote and one at the end, a character outside the BMP, and an empty
argument. Wine quotes the harness's arguments into a command line, and the
row splits them back into what was given.

**Still open: a variable's name has no case on Windows.** Windows spells
`PATH` as `Path`, and `GetEnvironmentVariableW` finds it under either
spelling. `Os.Env.getEnvironmentVariables` answers a `Dict`, which compares
names by their bytes. So on Windows itself, `Dict.get "PATH"` finds
nothing. `os-env-windows` looks for the name ignoring case, which only
avoids the question. Rust's `env::var` ignores case on Windows, since it
asks the system for one name. `Os.Env` has no such call; it has the whole
`Dict`. This is registered in open-items.

**Two corpus cases outside `os` needed a Windows build.**

- `accept/c-post`'s package of C threads used `pthread.h` and `nanosleep`.
  Its C is now shared, with a sleep and a signal check in `linux/` and
  `windows/`, by D1078's rule. On Windows the check, that a row's thread never
  gets a signal the program listens for, holds by construction, since a
  console's control event runs on a thread the system starts for it. Both
  `c-post` cases pass under Wine.
- `accept/native-pkg-config` links zlib through `pkg-config` (D890). devbox's
  `pkg-config` is nixpkgs' wrapper for Linux, and it answered the Linux zlib
  whatever `PKG_CONFIG_LIBDIR` said. `scripts/windows-toolchain.sh` now also
  builds the wrapper for the Windows target and zlib for Windows, and the
  target points `GENG_PKG_CONFIG` and the wrapper's variable at those. The
  Windows build links `libz.a`, and the case passes.

**Gates.** All seventeen a change outside the syntax needs. The first run
passed sixteen in 4,613 s; `fmt` failed on two files `bench/windows-survey/
posts/` that step 2 committed unformatted, which are formatted now, and
`fmt` then passed alone in 761 s. `run`
gave 4,472 case-runs, 3,775 passing, 60 recorded and 637 skipped. On
`geng-c-windows` 295 cases pass, eleven more than at step 3: the two `c-post`
cases, `native-pkg-config` and `reject/native-pkg-config-not-a-module`,
which needed `pkg-config` for Windows, `os-stack-crash` and the two
native-shape crash cases, which use no `Os` module, `os-exit`,
`os-exit-status`, `os-path-windows` and `os-env-windows`. Thirteen `os` cases are skipped naming the rows they still
need, all of them `Os.File`'s, `Os.Directory`'s and `Os.Process`'s.

## WN17 · Steps 4b and 4c: `Os.File`, `Os.Directory` and `Os.Process` on Windows

4b and 4c are one checkpoint. A pipe's read and write cannot run without a
child at the other end, so `Os.File`'s pipe code would otherwise have been
committed untested.

**The runtime's overlapped operations** (D1075, D1086). Windows answers a
pipe's read or write when it completes, not when the pipe is ready, so
`geng.h` has a completion interface beside the posts, declared on every
platform and defined only in `windows/geng_sys.c`. It mirrors
`geng_io_wait`, which is Linux's alone: a row of one platform's compiled for
the other fails to link.

- A row binds a handle opened overlapped to the loop's port once
  (`geng_overlapped_bind`).
- For each operation it takes a `geng_overlapped` with a buffer
  (`geng_overlapped_new`), and hands the operation's `OVERLAPPED` and its
  buffer to `ReadFile` or `WriteFile`. Both are malloc's and never move, so
  the system and other threads may hold them. The row's environment, a Geng
  object, is kept in a slot of an array the collectors see through a static,
  and the malloc'd block holds only the slot's number.
- `done(env, buffer, bytes, error)` runs once, on the program's thread, when
  the packet arrives, and both blocks are freed after it. The error is the
  packet's NTSTATUS mapped to a Win32 code by ntdll's
  `RtlNtStatusToDosError`, looked up once, so the link needs no new library.
- `geng_overlapped_post` completes an operation from any thread. A blocking
  read on a thread uses it, and so does the thread pool's wait on a process
  handle.
- An operation counts for the stall rule unless it is quiet
  (`geng_overlapped_quiet`, D774): a read that lost a race, or a child's end
  nothing waits for yet.

**UBSan's trap found a header.** `os-process-run-windows`' first run ended
with an illegal instruction in `geng_sys_loop_wait`. The compiler had
replaced the whole of the packet's handler with a trap, so every packet
that was not a post trapped. The cause was mingw's `CONTAINING_RECORD`,
which takes a field's offset as `&((type *) 0)->field`. UBSan's `null` and
`object-size` checks each see a constant null pointer there, and the
compiler drops the code as always undefined. Without the sanitizer the same
macro compiles as intended, so a build without UBSan would not have shown
it. The runtime uses `offsetof` instead. This is what §WN8's trap mode is
for.

**`Os.File` on Windows.**

- A file on a disk is opened without `FILE_FLAG_OVERLAPPED`, shared for
  reading, writing and deletion as a POSIX file is, and its calls run in
  place and answer at once, as Linux's do.
- A child's pipe is a named pipe, overlapped and bound to the port. A read
  is started and answered when it completes. A write is copied into the
  operation's buffer, so the Geng `Bytes` may move meanwhile.
- A handle that is neither (a standard stream, or a pipe or a device `open`
  found) is read on a thread of its own, which posts what it read through
  the same port, and is written in place.

The portable kinds are kept where Windows names a failure less closely
(`m3-os.md` §OS8):

- `ERROR_ACCESS_DENIED` on a path that is a directory is `IsADirectory`;
- a path not found because a component on the way is a file is
  `NotADirectory`;
- `createAll` through a file reports `NotADirectory` for the file on the way,
  and `AlreadyExists` only for the last component.

`metadata` reads `GetFileInformationByHandle`, and a link is a reparse
point tagged `IO_REPARSE_TAG_SYMLINK`. `realPath` is
`GetFinalPathNameByHandleW`'s verbatim form (`\\?\C:\x`), as Rust's
`canonicalize` answers on Windows, which `Os.Path` reads (D1087).

**D1045 for completions.** On Linux a read is made only once the descriptor
is ready, so a read that lost a race has taken nothing unless its answer was
ready and unread. On Windows a read is in flight from its start, and one that
lost may still complete with bytes. Its cancel asks the system to stop it
(`CancelIoEx`; a thread's read cannot be stopped). What it took when it
completes is kept on the handle for the next read, in the order the reads
took it. A read started while a lost one is still in flight waits behind it,
so the bytes stay in order, and the lost one's operation counts for the stall
rule again while something waits behind it.
`os-process-spawn-windows`' "a read beside a timer" holds this: the timer
wins, the read is in flight, and the next read answers "late", which the
lost read took.

**D1049 restated for completions.** Windows has no readiness to wait for. A
pipe with no write in flight takes everything `writeSome` hands it, and the
system writes it as the reader makes room; while a write is in flight it
takes nothing. `writable` answers once no write is in flight. A failure of a
write nobody waited for is kept on the handle, and the next write answers
it. So on Windows a full pipe's `writeSome` answers the whole of the first
write and then 0, where Linux answers some of it and then 0. That needs
`os-write-some`'s twin, which comes with the pseudo console in 4d.

**`Os.Directory` on Windows.**

- `createAll` makes directories as Rust's `create_dir_all` does: it makes
  the last one, and when what is missing is on the way, it makes the parent
  first and tries again. So a drive, a share or a root is never made, only
  found.
- `list` is `FindFirstFileExW`'s, sorted by the names' WTF-8 bytes.
- `removeAll` walks without following a link.
- `temporary` is `GetTempPathW`'s, without its trailing separator.
- `makeTemporary` adds six letters and digits from `rand_s`, as `mkdtemp`
  does.

**`Os.Process` on Windows.**

- A child starts with `CreateProcessW`. Its command line is quoted by the C
  runtime's rules, the inverse of §WN16's split.
- The child inherits only its three handles, through
  `PROC_THREAD_ATTRIBUTE_HANDLE_LIST`, which Wine honours:
  `os-process-spawn-windows`' "a second child does not hold the first one's
  pipes" passes.
- A replaced or merged environment is a block sorted by name, case ignored,
  as `CreateProcessW` asks, with a given name replacing the program's
  whatever its case.
- The program is looked up as Rust's `Command` looks it up on Windows: a
  name with a separator or a drive is used as it is, and any other is looked
  for in the child's `PATH`, then the system directory, the Windows
  directory and the program's own `PATH`, with `.exe` added when the name
  has no extension.
- **A batch file is refused** (`ERROR_BAD_EXE_FORMAT`). `CreateProcessW` would
  run it through `cmd.exe`, which quotes by other rules than the C runtime's,
  so an argument could become a command (the "BatBadBut" class of bug). A
  program that wants `cmd` names it.
- The child's end is a wait in the system's thread pool
  (`RegisterWaitForSingleObject`), which posts to the port. The child is
  reaped when it ends, waited for or not (D774): the wait is quiet until a
  `waitForExit` parks on it, and the process handle is closed then.
- `kill` is `TerminateProcess`, which ends the child at once, since Windows
  has no request to end that any program can catch. A child it ended
  answers -1, as one a signal ended does on Linux.

**The process cases' twins.** Every process case starts POSIX's programs
(`sh -c`, `cat`, `sleep`, `true`), so each is now `posix`, and its twin
runs Windows': `cmd /c` for `sh -c`, `sort` for `cat`, which reads its input
to the end, and a `cmd` loop for `sleep`.

- `os-process-run-windows` has every row of the POSIX case but "arguments no
  shell reads". It includes 330,000 bytes to each output, read at once.
- `os-process-spawn-windows` has every row but "arguments no shell joins",
  since Windows always joins a child's arguments into one command line. Its
  integrated child writes with `set /p`, which ends no line, because the
  harness reads a CR the way a terminal shows one, and `cmd` ends a line
  with CR LF.
- `os-process-reaped-windows` forgets a hundred children, not four hundred
  under a limit of 64 files, and has no row for zombies.
- `os-stalled-beside-child-windows` is the POSIX case with `sort`.
- `os-names-windows` is `os-non-utf8-name`'s twin: names outside ASCII and
  outside the BMP go through a listing, and a Latin-1 name is refused as
  `InvalidPath`.

Every expected output was written before the case first ran. Two runs failed
on the cases and passed once the rows were fixed: `createAll`'s kind, and an
environment block that ended after its first variable because of an empty
entry.

`os-no-file-leak` is `posix` as well. Its `open-files` limit is
`ulimit -n 64` around `wine`, and Wine cannot run under it. The Wine server
that the run started inherited the limit and stalled, and every other
program sharing that server stalled with it: three unrelated cases timed out
in the same run.

**Waiting for 4d.** `os-race-give-back`, `os-process-terminal` and
`os-write-some` run a child on a terminal, which on Windows is a pseudo
console. Until 4d writes it, `spawn` with `Terminal` and `resize` fail as
not implemented, and the target skips those cases by name. `os-signal` is
`posix`. Its twin comes in 4d too, since a console's control events need a
console.

**Gates.** All seventeen a change outside the syntax needs passed in
4,978 s. `run` gave 4,537 case-runs: 3,781 pass, 60 are recorded
divergences and 696 are skipped. The 65 runs more than at 4a are the five
new twins on each target. On `geng-c-windows`, 301 cases pass, two are
recorded (`core-time`'s zone names and §CL3.1's `let-generalized-log`,
the same two as at 4a), and 46 are skipped. No `os` case is skipped any
longer because a row is missing. Eleven `os` cases are `posix`. Three are
skipped by name until 4d gives them a pseudo console (`os-process-terminal`,
`os-race-give-back` and `os-write-some`), and `process-work` is skipped by
name as at step 3.

## WN18 · Step 4d: the pseudo console and signals on Windows

With this step every `os` row has its Windows C, and no case is skipped
because one is missing.

**`Os.Signal` on Windows (D1077 built).** A console's control events reach
a handler that the system runs on a thread of its own. While anything
listens, one handler is installed. The listeners themselves are the loop's,
as on Linux.

- An event a listener wants is added to a set of pending signals. The
  first event since the loop last read that set posts an operation to the
  loop's port (`geng_overlapped_post`, §WN17). Events are therefore counted
  by kind and not by sending, as Linux's signals are, and the listener
  gets them on the loop's thread.
- The handler answers TRUE for Ctrl-C and Ctrl-Break, and the system does
  nothing more with them. For the console closing, log-off and shut-down,
  the system ends the program once the handler returns, whatever it
  answers. So the handler does not return: the program's own end ends it,
  or the system does when its time is up (five seconds for a console
  closing). An event nobody listens for is answered FALSE, and Windows'
  own handler then does its default: Ctrl-C ends the program with
  `STATUS_CONTROL_C_EXIT`.
- `Quit`, `User1` and `User2` fail `listen` with a code of their own
  (`GENG_OS_NO_SIGNAL - n`), whose detail names the POSIX signal: "Windows
  has no event for SIGQUIT, so it cannot be listened for".
- A program started with Ctrl-C ignored is not handed Ctrl-C by the system
  at all, so it stays ignored, as on Linux. That needs no code.

**What Wine does with console events, measured with C programs of their
own before the rows were written:**

| event | under Wine 11 |
|---|---|
| `GenerateConsoleCtrlEvent(CTRL_C_EVENT)` with no console (the harness's pipes) | fails, error 12; the process is attached to a console that refuses it |
| the same after `FreeConsole` and `AllocConsole` | reaches the handler, every time; with no handler the program ends with status 58, `STATUS_CONTROL_C_EXIT`'s low byte |
| `CTRL_BREAK_EVENT` the same way | ends the program with status 0 and never reaches the handler |
| a Unix `SIGINT` sent to the Wine process | reaches the handler as `CTRL_C_EVENT` |
| `^C` typed into a pseudo console | ends the program on it with status 0, handler not called |
| `ClosePseudoConsole` | ends the program on it with status 0, handler not called |

**`os-signal-windows`** is `os-signal`'s twin. Ctrl-C is raised by a C
package of the case's own (`console-event`), on a console it makes once with
`FreeConsole` and `AllocConsole`, keeping the program's standard handles,
which `AllocConsole` would replace. On Windows that console opens a window.
The rows:

- Ctrl-C reaches two listeners.
- After one source closes, Ctrl-C still reaches the others.
- `Quit`, and `Hangup`, `User2`, `User1` together, are refused by name.
- After the last listener stops, Ctrl-C ends the program with status 58.

Ctrl-Break is not raised, since Wine never hands it to a handler.
`os-signal`'s rows about thread masks and a child's signals have nothing
like them on Windows. The expected output was written before the case
first ran, and it passed on the first run.

**The pseudo console (D1088).** `spawn` with `Terminal` makes a pseudo
console from two named pipes, what is typed and what the console writes.
The program's ends are overlapped and bound to the port, as a child's pipes
are (§WN17), and the child is started with
`PROC_THREAD_ATTRIBUTE_PSEUDOCONSOLE`.

- `STARTF_USESTDHANDLES` is set with no handles. A child given none at all
  inherits the program's own redirected handles and writes there instead
  of to the console: measured under Wine, where the child's output arrived
  on the harness's pipe.
- The terminal's one `Os.File.Handle` holds both pipes: a read reads the
  console's output and a write writes what is typed.
- A pseudo console does not end when the programs on it do. Its output
  pipe stays open until `ClosePseudoConsole`, so a read would never answer
  the end. So the child's end closes the console. The console then writes
  what it holds and exits, and the read answers the end. A program the
  child left on the console ends with it, where on Linux it keeps the
  terminal open. Windows Terminal closes a console the same way when its
  program ends.
- Closing the handle closes the pipes and then the console, which Windows
  tells the program on it as the console closing: `Terminate` (D1077). On
  Linux the same close sends `SIGHUP`.
- `ClosePseudoConsole` waits until the console has written what it holds,
  so it runs on a thread of the system's pool and not the loop.
- A console's size is a `COORD`, two `SHORT`s, so a size above 32,767
  fails the spawn and the resize with `ERROR_INVALID_PARAMETER`.
  `TerminalOptions.utf8` does nothing: a pseudo console reads and writes
  UTF-8.
- `resize` is `ResizePseudoConsole`. A console already closed is left as
  it is, as Linux leaves a terminal whose program has ended. A failed
  HRESULT becomes a Win32 code (`E_NOTIMPL` becomes
  `ERROR_CALL_NOT_IMPLEMENTED`).

Under Wine, the probes (a pseudo console of 160 by 50 with a C child)
found:

- The child's `GetConsoleScreenBufferInfo` says 50 by 160.
- A line typed is echoed and read.
- 297,000 bytes written all arrive before the end.
- `ResizePseudoConsole` answers `E_NOTIMPL`.
- `^C` and closing the console end the child without its handler, as in
  the table above.

**The twins whose child is the case's own program (D1089).** Windows has no
`stty`, `trap` or `cat` to start on a console, and its `sort` reads all its
input before it writes. So these twins start their own program again, as
`./app.exe` with an argument naming what it is to do, and the child reports
with Geng's own API. A console writes what its program writes wrapped in
escape sequences of its own: Wine's hides and shows the cursor around each
character written one at a time, and Windows' may position lines with
escapes rather than CR LF. So a row compares the words left once CSI, OSC
and two-character escapes are taken out.

- **`os-process-terminal-windows`**, `os-process-terminal`'s twin, has 13
  rows. A Wine run gives the expected answer on nine of them: the size the
  console starts with, 300,000 `y`s before the end, the echo, the three
  sizes refused (0 columns, 65,536 rows, and 40,000 columns, which a
  console cannot have), a resize to 0 rows, a program that is not there,
  and pipes apart from a console. Four rows are Wine's, held to a
  divergence record: the resize, which Wine does not implement, and Ctrl-C
  typed, closing the console, and closing it with a second child running.
  On Windows each of those three children says it was signalled and ends
  with status 7.
- **`os-race-give-back-windows`** keeps `os-race-give-back`'s four rows
  that need no terminal, and races two reads of a console while the child
  writes the 36,364 numbered rows. Every row arrives once and in order.
- **`os-write-some-windows`** is `os-write-some` on a pipe, since a
  console's input is a pipe of the same kind. A pipe whose program does
  not read takes the whole of a 400,004-byte `writeSome`, and then 0,
  where Linux's terminal takes some and then 0 (§WN17). A paste loop moves
  every byte through a `cat` written in Geng and back. `writable` raced
  against a timer, with a write in flight, loses.

`os-process-terminal`, `os-race-give-back` and `os-write-some` start `sh`,
`cat` and `stty`, so they are `posix`, and `geng-c-windows` no longer skips
them by name. `process-work` is the one case it still skips that way.

Each expected output was written before its case first ran. The failures
on the way were the case's own Geng and none was in the rows: `Task.map4`,
`String.Builder` and tuples, none of which exist, and `Task Never` where
`Task Error` was due.

**On Windows itself (§WN9's list):** Ctrl-Break reaching the handler, a
pseudo console's resize, `^C` typed and the close event reaching the
program on it, the console window `console-event` opens, and how a
pseudo console on Windows writes the twins' output.

**Gates.** All seventeen a change outside the syntax needs passed in
4,968 s. `run` gave 4,589 case-runs: 3,784 pass, 61 are recorded
divergences and 744 are skipped. The 52 runs more than at 4b and 4c are
the four new twins on each of the thirteen targets, skipped on the twelve
that are not Windows. On `geng-c-windows`, 304 cases pass, three are
recorded (`core-time`'s zone names, §CL3.1's `let-generalized-log`, and
`os-process-terminal-windows`'s resize row under Wine), and 46 are
skipped. `process-work` is the one case skipped by name.

## WN19 · Step 5's kit: §WN9's list, packed for a Windows machine

Gilbert asked what Windows needs in order to run step 5. The answer is
Python 3.11 or later, and nothing more. Every `.exe` is static and imports
only `KERNEL32.dll` and the UCRT (§WN2). He is installing Python, so the
kit's runner is Python, and it judges each case with the harness's own code.

`bench/windows-kit/build.py` builds the kit on Linux, inside devbox, into
`.harness-work/windows-kit/geng-windows-kit.zip`. It holds:

- **Every accept case `geng-c-windows` runs**, built as that target builds
  it (the same `Workspace`, staging and `compile_cmd`), each `app.exe` beside
  its `case.json`, `expected.txt` and `divergence.txt`: 217 cases, the 40
  others skipped for the same reasons as in the `run` gate. The gate's
  353 for this target also counts the reject cases, which only compile.
- **`harness/run.py` itself.** The Windows runner, `kit_run.py` (`run.py` in
  the kit), hands each case to `run_accept` with a workspace that copies the
  `.exe` into a new folder and runs it there, so a case is judged on Windows
  by the code that judges it under Wine. What has no Windows form is left
  off and said on the case's line: `open-files`' `ulimit` and
  `peak-resident-mb`'s measurement. Every run is timed.
- **Three probes in Geng** (`bench/windows-kit/probes/`), built as cases:
  `timer` (item 5: the gaps `Time.every`, `Process.sleep` and
  `Time.monotonic` give), `paths` (item 7: `\\?\`, `\\localhost\C$`, 365
  characters deep by the plain and the `\\?\` path, `Name.txt` against
  `name.txt`, a lone surrogate's WTF-8), and `console` (items 3 and 4, by
  hand: Ctrl-C and Ctrl-Break, the window closing, and the text under each
  code page and Windows Terminal, written to `console-events.txt` too).
- **`run.sh`'s `strtod` and stack probes** (items 1 and 2): mingw's and the
  UCRT's `parse.exe` with `parse_check.py`, and `catch.exe`.
- **A start-time probe** (item 6): five copies of one `.exe` made new by
  appended bytes, each run twice, the first run carrying Defender's scan.

The kit's `README.md` says what to install, to unblock the zip before
unpacking, what each mark means (`STALE` is Windows doing what Wine did
not: `os-process-terminal-windows`'s resize is the one expected), how to
run the console probe three ways, and what to send back.

**Checked under Wine** before it went to Windows. `GENG_KIT_WRAP=wine` puts
`wine` in front of each program, and the runner ran on Linux. The eleven
`-windows` twins gave the `run` gate's answers: ten pass, and
`os-process-terminal-windows` matches its record. `core-time` and
`let-generalized-log` matched theirs. The stack probe printed its four
lines. The probes' answers under Wine, to set beside Windows':

| probe | Wine 11.0 |
|---|---|
| `Time.every 1`, 200 ticks | 211 ms; gaps of 1 ms ×190, 2 ms ×12 |
| `Process.sleep 1`, 100 times | 105 ms; 1 ms ×96, 2 ms ×6 |
| `Time.monotonic` | moves in 1 ms steps |
| `\\?\` path | wrote and read back |
| `\\localhost\C$` | `NotFound` |
| 365 characters, plain path | made, and read back: Wine has no `MAX_PATH` |
| `Name.txt`, then `name.txt` | one file, holding `lower`, listed as `Name.txt` |
| lone U+D800 | `NotFound` (§WN9: Wine's file system cannot hold it) |
| start time | 4.2 s a run, first or second: Wine's own start, which hides the program's |

`strtod`'s checker cannot start a `.exe` from Linux, so its rows ran only
in `run.sh`.

The probes' Geng failed four times on the way to compiling, every time on
the probe's own code: `String.left` and `String.length`, which `core` does
not have; `Task Never` where an error type was due; and `Path.append`'s
order (it is `base |> Path.append child`), which the first run under Wine
showed as `file.txt\aaa…\Temp`.

**The first run on Windows** stopped at the first case whose expected output
is not ASCII, with a `UnicodeDecodeError` reading `expected.txt`. Python on
Windows reads a file in the ANSI code page unless told otherwise, and
`harness/run.py` reads its files without saying, which Linux's UTF-8 locale
had always let it, and Wine ran under Linux's Python. The runner now starts
itself again in UTF-8 mode (`-X utf8`), and the harness is left as it is.

## WN20 · Step 5 on Windows: what Gilbert's machine measured (D1090, D1091)

Gilbert ran the kit (§WN19) on 2026-11-05 on Windows 11 build 26200,
AMD64, 16 processors, with Python 3.13.4 in UTF-8 mode and the console's
code page 437 (ANSI 1252). Then he ran the console probe three times: in the
old console window started with `conhost.exe cmd`, the same after
`chcp 65001`, and in Windows Terminal. He sent screenshots of each.

**§WN9's list, as measured:**

| item | Windows 11 |
|---|---|
| 1. `strtod` | mingw's: 0 of 249,995 differ. The UCRT's: 13 differ, each by one ulp (`18275082029251.822265625` gives `…d3` for `…d2`). D1079 stands |
| 2. the stack | caught three times at 1,023 MiB, then the crash, exit 1, as under Wine |
| 3. a console | sizes right (120×30, and 270×72 in Windows Terminal). UTF-8 text is garbled under code page 437, in both hosts, and right only after `chcp 65001`: D1090. Ctrl-C, Ctrl-Break and the window closing each reach a listener: `Interrupt`, `Interrupt`, `Terminate` |
| 4. pseudo consoles | resize, typed `^C` and the close event all reach the program, where Wine reached none (§WN18) |
| 5. timers | `Time.every 1`: gaps of 16 ms. `Time.every 20`: 32 ms. `Process.sleep 1`: 16 ms. `Time.monotonic` moves in 1 ms steps. The wait moves in the system's 15.6 ms tick: D1091 |
| 6. start time | a new `.exe` 130 to 147 ms the first time, 15 to 21 ms the second: about 125 ms of Defender's scan for each new program |
| 7. paths | `\\?\` and `\\localhost\C$` work. A 366-character plain path fails, `InvalidPath`, "The filename or extension is too long": the `.exe` has no long-path manifest. `Name.txt` and `name.txt` are one file. A name holding U+D800 alone is written, listed as `ed a0 80` and read back |

The corpus: 211 of 217 cases pass, the two recorded ones match their
records, and four failed. None of the four was Geng's:

- **`os-process-reaped-windows` and `os-process-spawn-windows`** asked Wine's
  `cmd` for two things Windows' does not do. In `(for … do @rem)& exit /b 6`,
  Windows' `rem` takes the rest of the line for its comment, the block's `)`
  with it, and the command ends with status 1 before it runs. And
  `<nul set /p =…` ends with status 1 on Windows, since `set /p` read
  nothing; Wine's ends with 0. The loops now end in `set x=%i)`, which costs
  what `rem` did and leaves the `)` to close the block, and `set /p` is
  bracketed with `& exit /b 0` after it.
- **`os-signal-windows`** ended with `STATUS_CONTROL_C_EXIT` itself,
  0xC000013A, where the case records its last byte, 58, the status Wine
  hands the harness. The kit's runner now compares a Windows status by its
  last byte and prints the whole one on the case's line. The harness stops
  at a wrong status before it compares the output, so this run did not show
  that the case wrote nothing at all: §WN21.
- **`os-process-terminal-windows`** matched the spec on the rows Wine could
  not run: typed Ctrl-C, closing, and the second child. Two rows failed
  because a Windows pseudo console draws its screen again. After the resize
  it wrote `ready` a second time, and it wrote 301,825 `y`s for 300,000. The
  twin had compared what the console wrote as a stream of words, which held
  only under Wine. Now the resize row reads the numbers after the child's
  last `size`. The 300,000 bytes are 3,000 lines, each ending in its number,
  and the row asks that every number is read. A repeat changes neither
  answer.

**Ctrl-C in `conhost.exe`.** Started as `conhost.exe app.exe`, the probe was
never handed Ctrl-C, though Ctrl-Break and the close reached it. Started as
`conhost.exe cmd`, with the probe run from that `cmd`, Ctrl-C printed
`Interrupt`. `conhost.exe` starts its program with Ctrl-C ignored, which a
process inherits, and the handler then never sees the event. In one later
run under `conhost.exe cmd`, Ctrl-C again did nothing, and in the next it
worked. The likeliest cause is the old console's QuickEdit: a click that
focuses the window starts a selection, and Ctrl-C then copies it. This was
not tried a second time.

**Closing takes seconds.** Closing the window ends the probe about five
seconds later. That is the design (D1077, §WN18): the handler does not
return from a close, the program has until the system's time is up to end
itself, and the probe never does.

### D1090 · A console is written UTF-16

Gilbert took the recommendation. When standard output or error is a
console, the runtime converts what a program writes from UTF-8 and hands it
to `WriteConsoleW`, which every code page shows as written. Rust's and
Python's standard output do the same. A byte that is not UTF-8 is shown as
U+FFFD. A sequence split across two writes is held back until the rest of
it comes. A pipe or a file gets the bytes as they are, as on Linux, so the
harness, and `os-euc-kr`'s EUC-KR (D546), see what they saw before. The
road not taken was `SetConsoleOutputCP(65001)` at start: that changes the
console of the shell that started the program, and it stays changed if the
program crashes.

`geng_std_write(which, data, length)` in each platform's `geng_sys.c`, and
declared in `geng.h`, does it. On Linux it is `write` until every byte is
taken. `Console`'s Windows rows, `os`'s writes on a standard handle, and the
runtime's crash and `Debug.log` lines all write through it.

Each write is converted whole and handed to `WriteConsoleW` in one call. The
first version wrote 8 KiB at a time, and under Wine
`os-race-give-back-windows`' console row then read 399,999 characters of
words for 400,003, the same on three runs. With 1 KiB pieces it read
399,967. With 64 KiB pieces, seven calls in all, it read every character.
Wine's pseudo console loses characters when one write comes in several
calls. One call is also what `WriteFile` was given before.

What a console types is not changed. A read of a console's standard input
still answers its code page's bytes. Reading it with `ReadConsoleW` is the
same decision's other half, and is the register's, unmeasured.

### D1091 · The loop's timer is a high-resolution waitable timer

Gilbert took the recommendation. The loop waits in
`GetQueuedCompletionStatusEx`, whose timeout moves in the system's tick. Now
a wait with a timeout sets a waitable timer made with
`CREATE_WAITABLE_TIMER_HIGH_RESOLUTION` (Windows 10 1803) for it, to the
100 ns. The port cannot wait on a timer, so a thread of the runtime's waits
on it and posts a packet when it fires. Only the loop sets or cancels it. A
packet from a timer set before the loop last woke wakes the loop once more,
which a wait already allows. Where the system will not make such a timer,
the port's timeout is the timer, as before. The road not taken was
`timeBeginPeriod(1)`, which shortens the tick for the whole machine while
the program runs, and costs every other program's battery. Go took a third
road, an undocumented `ntdll` call that hands a timer to the port.

Under Wine the timer probe gives what it gave before D1091: `Time.every 1`
in gaps of 1 and 2 ms, `Time.every 20` in 20 and 21. Wine's own timeouts
already move in 1 ms steps, so only Windows can show what D1091 changes.
The kit, rebuilt with both decisions (116 MiB), goes back to Gilbert's
machine.

**Gates.** All seventeen a change outside the syntax needs. The run of all
of them at once passed sixteen in 4,989 s. `suites` failed one suite:
`compiler-node-cli`'s integration tests, two of whose ten subtests wait for
a file lock ("Lock Aquired"). The JavaScript compiler's lock is nothing this
change touches, and `suites` run again alone passed 41 of 41 in 110 s.
`run` gave 4,589 case-runs: 3,784 pass, 61 are recorded and 744 are
skipped, the same counts as at §WN18. On `geng-c-windows`, 304 pass, three
are recorded and 46 are skipped. `native.py --embed` rewrote
`Geng.C.Runtime` from the runtime's files, and the fork was rebuilt, since
the compiler carries the runtime.

## WN21 · Step 5 again: D1090 and D1091 on Windows

Gilbert ran the rebuilt kit (geng-lang `a7e91145`) on 2026-11-06, on the
same machine, from Windows Terminal, with the console's code page still 437.
He ran the console probe in the same three places and sent a screenshot of
each.

**D1090 holds.** In all three, the old console under code page 437, the
same after `chcp 65001`, and Windows Terminal, the probe's line reads
`café · 日本語 · Ωmega · 😀 · ─│┼` as written. The old console draws the
emoji as a plain face in a box, which is its font. Each run's log is
`Interrupt`, `Interrupt`, `Terminate`: Ctrl-C, Ctrl-Break and the close
all reached the listener, Ctrl-C under `conhost.exe cmd` too.

**D1091 holds.** The waits are now near what was asked, where they were
the 15.6 ms tick:

| probe | before (§WN20) | with D1091 |
|---|---|---|
| `Time.every 1`, 200 ticks | mean gap 15.91 ms | 1.745 ms: 52 of 1 ms, 150 of 2 |
| `Time.every 5`, 100 ticks | 16.14 ms | 5.52 ms: 49 of 5, 53 of 6 |
| `Time.every 20`, 50 ticks | 32.26 ms | 20.68 ms: 18 of 20, 33 of 21, 2 of 22 |
| `Process.sleep 1`, 100 times | 16.21 ms | 1.81 ms: 21 of 1, 80 of 2, 2 of 3 |
| `Process.sleep 5`, 50 times | 16.16 ms | 5.5 ms: 26 of 5, 26 of 6 |

A wait runs up to a millisecond past what was asked, as under Wine. Where
that millisecond goes was not measured.

**The corpus: 213 of 217 pass.** The two recorded cases match their
records. The fixed `cmd` loops pass, but `os-process-reaped-windows` now
takes 11.9 s and `os-process-spawn-windows` 8.0 s. Before the fix, `cmd`
stopped at once with status 1; now it runs its loops, and Windows' `cmd`
runs them slower than Wine's. Both are well inside the runner's 120 s.
`os-process-terminal-windows` is `STALE`, as expected: Windows does what
the spec says, where its `divergence.txt` records Wine. The record stays,
since `geng-c-windows` runs under Wine.

**`os-signal-windows` wrote nothing.** Compared by its status's last byte,
it now showed that it ended with `STATUS_CONTROL_C_EXIT` at the first
Ctrl-C, before writing any line. The case's helper raises Ctrl-C on a
console of the program's own, which it made at the first raise with
`FreeConsole` and `AllocConsole`. By then the case was listening, and
`Os.Signal`'s handler was installed. On Windows `AllocConsole` drops the
control handlers a program has installed; Wine keeps them. So the event
found only the system's default, which ends the program. The helper now has
`ConsoleEvent.own`, which makes the console, and the case calls it before it
listens. `ctrlC` crashes if `own` has not run. Under Wine the case still
passes, and on Windows, in the kit rebuilt at `7ce39e0d`, it passed
(`python run.py -f os-signal`, 2026-11-06). With that, all 217 cases pass
or match their records on Windows.

That `AllocConsole` drops handlers is inferred from these two results: the
handler installed before it was not called, and the one installed after it
was. It was not tested apart from the case. It touches `Os.Signal` only for a
program that makes itself a console after it listens, and Geng has no call
that makes a console.

**Start time and the rest** are as in §WN20: a new `.exe`'s first run
129 to 155 ms, its second 14 to 17 ms. The paths, the stack and `strtod`
give what they gave.

## WN22 · The manifest (Dnene1)

§WN20's item 7 found a plain path over 260 characters refused, "The
filename or extension is too long", because the `.exe` had no manifest. A
Windows program allows a long plain path only when its manifest says
`longPathAware` and the machine's `LongPathsEnabled` setting is on; the
setting is the machine owner's, and is off unless someone turned it on.

### Dnene1 · Every Windows program carries a manifest

The Windows runtime's `geng_sys.c` carries an application manifest,
resource 24 number 1, which the loader reads before the program starts. It
says three things:

- **`longPathAware`** (Windows 10 1607): a plain path may be longer than
  260 characters, where `LongPathsEnabled` is on.
- **`activeCodePage` UTF-8** (Windows 10 1903; earlier ones ignore it): the
  ANSI code page is UTF-8. Geng's own rows use the UTF-16 calls and do not
  read it. A C library a package links, which takes a narrow path or reads
  `getenv`, then reads the UTF-8 Geng hands it, and the runtime's own narrow
  calls (`getenv("TZ")`, `fopen` of `GENG_GC_PAUSES`' file) read UTF-8 too.
  A console's code page is not the ANSI one, and D1090 does not change.
- **`asInvoker`**: the program runs with its caller's rights. A program
  with no `requestedExecutionLevel` whose name holds "setup", "install",
  "update" or "patch" is taken by Windows for an installer, and starting
  it asks for an administrator.

The resource is written as top-level assembly in the runtime's C, as the
tables a resource compiler makes (root table, type 24, resource 1,
language 0x409, then an entry giving the XML's address and length), in the
`.rsrc` section the linker gathers resources from. So every Windows build
has it, and no build needs `windres`. `x86_64-w64-mingw32-windres` was used
once to see the layout, and `objdump -p` reads the program's resource
directory as it reads `windres`' own. The road not taken was writing a
`.rc` file and running `windres` from `geng make`: a second tool that
`GENG_CC` does not name, and nixpkgs' needs a C preprocessor named
`x86_64-w64-mingw32-gcc` that the toolchain lacks.

A package whose C carries a manifest of its own clashes with this one. None
does, and a way to give a program its own manifest waits until one is
wanted.

**Measured under Wine.** A test program carrying the resource reads
`GetACP()` as 65001, and with the runtime rebuilt the kit's new `manifest`
probe gives the same. Copies of it named `setup.exe` and `update.exe` start,
which says nothing of Windows' guess at installers, so that row is
Windows'. Wine has no `RtlAreLongPathsEnabled`. `geng-c-windows`
gives what it gave before: 304 pass, three recorded, 46 skipped.

**The kit** has a `manifest` probe. It asks the system for the ANSI code
page and `RtlAreLongPathsEnabled`, which answers yes only when both the
manifest and `LongPathsEnabled` allow long paths, and the runner starts its
copies named `setup.exe` and `update.exe`. The runner also reports the
machine's `LongPathsEnabled`. With it on, the `paths` probe's plain-path rows
should pass where §WN20 measured them failing.

**Measured on Windows.** Gilbert ran the kit rebuilt at `34d68960` on
2026-11-06, on §WN20's machine, after turning `LongPathsEnabled` on. The
`manifest` probe read the ANSI code page as 65001, where the Python
running the kit reads 1252, and `RtlAreLongPathsEnabled` as yes. The
copies named `setup.exe` and `update.exe` started without asking for an
administrator. The `paths` probe made the 366-character directory by its
plain path and read the file in it back by its plain path, both of which
§WN20 measured failing. 214 of 217 cases pass, and the other three are the
two recorded ones and `os-process-terminal-windows`' expected `STALE`. The
timers read as at §WN21. Dnene1 holds.

**Gates.** All seventeen a change outside the syntax needs passed together
in 4,985 s. `run` gave 4,589 case-runs, 3,784 pass, 61 recorded and 744
skipped, the counts of §WN20. `native.py --embed` rewrote `Geng.C.Runtime`
and the fork was rebuilt.

## WN23 · A console's input (Dnene2)

D1090 wrote a console UTF-16 and left its input as it was: a read of a
console's standard input answered the console's code page's bytes. Measured
under Wine before the change, with a row added to
`os-process-terminal-windows` that types `café 日本語 😀` and a return into
a child's pseudo console: the child read `63 61 66 82 20 3f 3f 3f 20 3f 3f
0d 0a`. `é` came as 0x82, its byte in code page 437, and the rest as `?`.

### Dnene2 · A console is read UTF-16

A read of a handle that is a console (`GetConsoleMode` succeeds) is
`ReadConsoleW`, and what it read is converted to UTF-8. This is D1090's
other half, and what Rust's and Python's standard input do. A pipe or a file
is read with `ReadFile`, its bytes as they are, as before.

- **At most `CHUNK / 3` units** (21,845) are read, since a unit becomes at
  most three bytes and a surrogate pair, two units, four. A read answers at
  most the 64 KiB a read answers on any handle.
- **A high surrogate that ends a read** is held back for the next one, and
  a read that would answer only it reads again. One lock covers the held
  unit, since two handles can read the one console.
- **Ctrl-Z.** `ReadFile` on a console answers the end when a line starts
  with Ctrl-Z, and `ReadConsoleW` answers the character. So a read whose
  first character is Ctrl-Z answers the end, as Python's does.
- **Ctrl-C and Ctrl-Break** interrupt a read: it answers no characters and
  `ERROR_OPERATION_ABORTED`. A program the event did not end listens for it,
  so the read starts again, as Linux restarts a read a handled signal
  interrupts. Without that, a Ctrl-C would read as the end of the input.
- **Lines** come as the console gives them, ending in `\r\n`, as
  `ReadFile` gave them.

The read stays in `os`'s `geng_os_file.c`, on the thread a standard handle's
read already has, since nothing outside `os` reads a console. A conversion
that fails answers the read's failure.

**Measured under Wine.** The row now reads `63 61 66 c3 a9 20 e6 97 a5 e6 9c
ac e8 aa 9e 20 f0 9f 98 80 0d 0a`, what was typed, and a second row, a line
holding only Ctrl-Z, reads as the end. Both rows read the same under Wine
and in the spec, so both are in `expected.txt` and in the case's Wine record.
The kit's console probe, given `caf\xc3\xa9 \xff` through a pipe, read
those bytes as they are. The held surrogate and the restart after Ctrl-C
are not reached under Wine: a pseudo console hands a typed line whole, and
Wine does not hand it Ctrl-C (§WN18).

**The kit's console probe** now reads a line before it listens: press Ctrl-C
once, then paste `café 日本語 😀` and press Enter. The line and its bytes
are printed and written to `console-events.txt`, and the Ctrl-C's
`Interrupt` comes after them. That measures the old console under code page
437, and the restart, on Windows.

**Gates.** The seventeen ran together in 4,676 s, and sixteen passed. `fmt`
failed on one of this repository's own sources: the `manifest` probe of
§WN22, committed without `geng fmt`, and checked for the first time now
that it is tracked. It and the console probe were formatted, and `fmt`'s
check of them passed. `run` gave 4,589 case-runs, 3,784 pass, 61 recorded,
744 skipped, as before: the two new rows are in a case already counted.

## WN24 · The zone's name (Dnene3)

`Time.getZoneName` on Windows named the zone from `TZ` and answered the
offset without it (§WN14), since Windows names its zones itself ("Pacific
Standard Time") and IANA's names need a table. `accept/core-time` recorded
it: "the zone is named: no, an offset".

### Dnene3 · Windows' zone is named from CLDR's table

Gilbert chose CLDR's table, carried in `core`. Without `TZ`, the Windows
row asks `GetDynamicTimeZoneInformation` for the zone's key and looks it up
in CLDR's `windowsZones` table: the row for the user's country
(`GetUserGeoID`, `GetGeoInfoW`) if there is one, else the zone's default
(territory `001`). A key the table does not hold is answered by the offset,
and so is a zone with daylight saving whose user has turned it off
(`DynamicDaylightTimeDisabled`), since no IANA zone keeps standard time all
year where its zone does not. `TZ`, where set, still names the zone, as on
Linux. The road not taken was Windows' own ICU
(`ucal_getTimeZoneIDForWindowsID`, Windows 10 1903): loaded at run time by a
static `.exe`, missing before 1903, and not measurable under Wine.

`scripts/windows-zones.py` writes the table, `geng_core_time_zones.c` in
`core`'s Windows rows, from two of CLDR 49's files, pinned by checksum and
fetched into `vendor/cldr/`, and `--check` says whether the table on disk is
the pin's. CLDR 49 maps 142 Windows zones in 505 rows. The table keeps each
zone's default and the 221 territories whose name differs from it, 363 rows,
and of a row naming several zones the first, CLDR's choice. CLDR names a
zone by its own identifier, which keeps IANA's older names (`Asia/Calcutta`);
CLDR's `bcp47/timezone.xml` gives IANA's current name for the 19 that
differ (`Asia/Kolkata`), and the table holds IANA's, the name Linux's
`/etc/localtime` gives. Keeping it in step with CLDR is moving the pin.

**Measured under Wine.** With the harness's `TZ` taken out, `core-time`
names the zone, as the spec says, and its record is gone. The kit's new
`zone` probe, run under Wine with the host's `TZ` set and the program's
cleared: New York, Adelaide, London, Tokyo, Kolkata and Kathmandu come back
as themselves. Wine picks the Windows zone for a host zone by its rules,
not its name, and some picks are another country's: Berlin and Amsterdam
became "Central Europe Standard Time", so `Europe/Budapest`; UTC became
"Greenwich Standard Time", so `Atlantic/Reykjavik`; São Paulo became
"Argentina Standard Time"; Indianapolis became "Eastern Standard Time",
so `America/New_York`. Each is the table's right answer for the key Wine
gave. On Windows the user picks the zone by its key, which the probe's run
there will show beside the answer (`tzutil /g`).

**Gates.** All seventeen a change outside the syntax needs passed together
in 4,983 s. `run` gave 4,589 case-runs, 3,785 pass, 60 recorded and 744
skipped: `core-time` moved from recorded to passing. `Time.getZoneName`'s
doc comment was edited after the gates had started; a doc comment does not
change Core.

## WN25 · The kit's fourth run, and a terminal's size (Dnene6)

Gilbert ran the kit built at 57259ff5 on his Windows 11 machine on
2026-11-06 (`results5.txt`). 215 of 217 cases passed, `let-generalized-log`
matched its record, and `os-process-terminal-windows` was `STALE`: every
row the spec's, the two typed rows of §WN23 among them, the bytes of
`café 日本語 😀` and a return, and Ctrl-Z as the end. The `zone` probe,
without `TZ`, answered `America/Chicago`, where `tzutil /g` said "Central
Standard Time" and the user's country is the US (Dnene3). The `manifest`
probe gave code page 65001 again; `LongPathsEnabled` was off on this run, so
long plain paths were refused, as the probe says they are then. Timers,
paths, the stack and `strtod` were as at §WN21.

**The console probe by hand** (`/tmp/ce5`), in the old console under code
page 437, again under 65001, and in Windows Terminal. Gilbert pressed Ctrl-C
while it waited to read, then pasted `café 日本語 😀` and a return. Each
time the `text:` line showed as written, and the probe read `63 61 66 c3 a9
20 e6 97 a5 e6 9c ac e8 aa 9e 20 f0 9f 98 80 0d 0a`, the line's UTF-8 with
CR LF, whatever the code page: the emoji's surrogate pair whole, and the
Ctrl-C during the read restarting it and arriving afterwards as `1:
Interrupt` (Dnene2). Ctrl-C and Ctrl-Break then gave `Interrupt` twice
more, and closing the window `Terminate`. A console's input is done.

**A dialog.** While `os-process-terminal-windows` ran, Windows showed
"app.exe - Application Error: The application was unable to start correctly
(0xc0000142)" (`STATUS_DLL_INIT_FAILED`). The row asking for a terminal of
40,000 columns did it. `Os.Process` held a size to 1 to 65,535, Linux's
`unsigned short` (D1044), and the Windows C cast 40,000 to the `SHORT` of a
`COORD`, −25,536. Windows' `CreatePseudoConsole` took it, the child it then
started could not attach to the console, and its loader stopped it with the
dialog. The spawn still failed, so the row matched; under Wine the size was
refused with no child, and nothing showed.

### Dnene6 · A terminal's size is 1 to 32,767 each, on every platform

Gilbert's choice: one limit, the smaller, rather than one per platform. A
Windows console's size is a signed 16-bit number, so 32,767 is the most it
can be; a terminal that size is wider than any screen, and a program that
works on Linux works on Windows. `Os.Process`'s check, before anything
starts, says `1 to 32,767`, and the Windows C no longer sees a size it
would wrap. D1044's 65,535 is replaced.

`os-process-terminal` and its Windows twin refuse 32,768 rows where they
refused 65,536, and the twin's 40,000 columns now fail with the check's
reason, not the system's. `os-process-terminal` starts a terminal of 32,767
columns, which `stty size` reports. Both pass on Linux (`geng-c`,
`geng-c-gc`); the twin matches its Wine record.

**Gates.** The eighteen a change outside the syntax needs passed together in
5,040 s. `run`: 4,628 case-runs, 3,821 pass, 60 recorded, as at §RF41;
`os-process-terminal`'s new row is one of the passes on `geng-c` and
`geng-c-gc`, and its twin matches its Wine record.

## WN26 · A package's system libraries, and the GUI subsystem (Dnene36, Dnene37)

puritty's window on Windows (puritty `docs/windows.md` WS15) calls `gdi32`,
`user32` and `imm32`, which no `pkg-config` module names, and has to be
linked for the GUI subsystem, or Windows opens a console beside it. Gilbert,
2026-11-09, took both leanings of WS13: keys in the `[native]` table.

| where | what |
|---|---|
| `compiler-node`, `Compiler.Outline` | `[native]`'s `libraries` (names as `pkg-config`'s are, each once) for applications and packages, and `subsystem`, `"console"` or `"gui"`, for applications; a package's `subsystem` is refused at `native.subsystem`; written back by the encoder; an application not built for native may have neither, as D891 holds `pkg-config` |
| fork, `Terminal.Native` | each linked package's libraries, once each, as `-l<name>` after every object and every module's `--libs`, in an executable's link and a library's; `-mwindows` in a Windows executable's link when the application's subsystem is `gui` |
| fork, `Main` | a package with libraries and no `pkg-config` modules is a linked one too |
| corpus | `accept/native-libraries`: a package that names `m` and calls `cbrt` and `hypot` from its C, on `geng-c`, `geng-c-gc` and `geng-c-windows`; `reject/native-subsystem-in-package` |

On beelink1, puritty's window probe (`bench/windows/geng-window`) built with
`libraries = ["gdi32", "user32"]` and `subsystem = "gui"`, and no flag in
`GENG_LDFLAGS`, is a GUI program (`objdump`: subsystem 2), and started from
the desktop with no console it opened its window and ended with status 0.

**A defect the first platform package found.** puritty's `x11`, declared
for Linux (`runtime = "linux"`, as D1074 said it would be), could not be
built at all: `compiler-common`'s `Runtime.toPlatform` had no case for
`linux` and `windows`, so such a package reached the Haskell backend under
its runtime's name, which the backend's outline decoder refuses, and the
build ended in a `DecodeProblem`. D1083's refusal of another platform's
package had never met one, since no package had declared a platform. The
two platforms under `os` are now `os`'s to the backend (`Platform.Node`),
and two cases hold them: `accept/package-for-linux`, a package declared for
Linux built for Linux (`posix` targets), and
`reject/package-for-linux-on-windows`, the same refused by name in a build
for Windows.

### Dnene36 · A package names its system libraries in `[native]`

`libraries = [...]` in a `[native]` table names libraries the system
provides with no `pkg-config` module, linked as `-l<name>` after everything
`pkg-config` gave.

### Dnene37 · An application chooses its subsystem in `[native]`

`subsystem = "gui"` in an application's `[native]` table links a Windows
program for the GUI subsystem; `"console"` is the default, a package may
not say, and a Linux build does not read it.

## WN27 · A package's headers for other packages' C (Dnene38)

puritty's window on Windows (its `docs/windows.md` V52, WS18) draws with the
same C as its window on X11: the face lookup, the shaping, the rasterising,
the box drawing and the ink. That C is a package of its own,
`puritty-text`, which `puritty-x11` and `puritty-win32` both depend on, and
their C calls its functions and it calls theirs. A package's C was compiled
with the runtime's directories and its `pkg-config` modules' `--cflags` on
its include path and nothing else, so one package's C could not include a
header of another's: the only ways were a path out of the package
(`#include "../../../text/..."`), which holds only while the packages sit
side by side in one checkout, or each package declaring the other's
functions and types again.

### Dnene38 · A package's `src/Ext/include` is on every C file's include path

A package that has a `src/Ext/include` directory puts it on the include
path of every C file a native build compiles, executable or library, after
the runtime's own directories (so a package's header cannot stand in for
`geng.h` or `geng_sys.h`) and in the order the packages come. The package's
own `src/Ext/*.c` define what its headers declare, and the link joins them,
as it joined every package's objects already. No `.c` file in
`src/Ext/include` is compiled. Every package's directory is given to every
file, not only to the packages that depend on it: the dependency is in the
manifests, and a header no file includes costs nothing.

`accept/native-package-header` holds it: `scale`'s header declares
`scale_by`, its own C defines it, and `doubler`'s row calls it through the
header, on `geng-c`, `geng-c-gc` and `geng-c-windows`.

## WN28 · A child's hidden console outlives it under Wine (2026-12-04)

*Why.* `accept/os-write-some-windows` and `accept/outbound-round-trip`
timed out on `geng-c-windows` in gate runs from 2026-11-30 (m3-os.md
§OS56), and passed again once the Wine processes were cleared by hand,
for a run or two.

**Measured.** Run by hand on its build, `os-write-some-windows` hung in
about half the runs with its outputs on pipes, and never in five runs with
them on files. In a hung run `wine` had already exited with status 0,
every line written, and no `app.exe` was alive. What held the program's
standard error open was a `conhost.exe --server 0x28 --headless`, whose
parent was init. Twenty-one such servers were left after twenty-odd runs,
one or more a run, each sleeping with no client.

A child that a program spawns with pipes gets a hidden console of its own
on Windows (`CREATE_NO_WINDOW`, m3-os.md §OS42, 2026-11-28). Under Wine,
that console is a headless `conhost.exe`. It inherits the Unix
descriptors of the process that made it, the program's standard error
among them, and it outlives the child. A harness that reads a run's
outputs to their end then waits for that server. The program does what
it should. This is Wine's, and Windows' own conhost ends with its last
client.

**Changed in the harness.** `geng-c-windows` runs a program with its
outputs in files outside the workspace, given back once `wine` has ended,
so a server that outlives it holds a file and not the harness's pipe. A
new `Target.finish`, after a target's cases, ends the prefix's Wine
(`wineserver -k`), and `prepare` does too before `wineboot`, which a Wine
left running by a killed run had made wait past its 600 s. Both reach
only the harness's prefix.

**Tested.** Every `geng-c-windows` case twice: 396 pass, 2 diverge (the
recorded ones), 51 skip, each time, and no Wine process left after. The
first of the two began with the 21 servers in place, which `prepare`
ended. `os-write-some-windows` then passed five runs of five.

## WN29 · Wine loses a stalled main's exit status, rarely (2026-12-05)

**What happened.** In the full gate run after the merge of the other
host's `geng help` and `geng docs` work, `run` failed one case on
`geng-c-windows`: `accept/c-post-stall` printed D263's stall line, as it
should, but exited 0 where the case says 1. Run alone, the case passed 3
times of 3. The gate had been sharing the machine with puritty's unit
gate and its build.

**Measured.** The same `app.exe` under the gate's Wine prefix:
- 40 runs, 10 at a time: 40 exited 1;
- 100 runs, 20 at a time, beside 40 busy loops: 99 exited 1 and 1 exited 0.

On beelink1, real Windows: 200 runs, 20 at a time, beside 8 busy jobs:
200 exited 1.

**The likely cause.** The program's C thread (`post_thread.c`'s
`forget_work`) lets go of its post and returns 0 as `main` returns 1 and
the process ends. Windows gives a process its last thread's exit code.
Under Wine, the thread's 0 can win that race against the process's own
exit, rarely. Real Windows never let it win in the 200 runs. Wine's code
was not read to confirm this.

**Decided.** Nothing is changed in the runtime or the case: Windows
itself keeps the status. A `run` failure of this case on
`geng-c-windows`, exited 0 with the stall line printed, is this. Rerun
it before looking further.

## WN30 · Geng itself on Windows: `geng.exe` (2026-12-31)

**What it is.** The native compiler, cross-compiled from Linux as any program
is (§WN3's toolchain), runs on Windows 11 and builds for `node`, `browser`,
`beam` and `native` there. A user installs what their programs need:
`INSTALL.md`'s "On Windows", which the Windows zip's README
(`release/windows/README.md`) repeats.

**Changed for it.**

| Where | What |
|---|---|
| `compiler/native/src/Ext/windows/geng_host.c` | the compiler's own C for Windows. It answers with Linux's `errno` numbers, which the Geng side reads. What both systems share is `Ext/geng_host_requests.c` |
| `compiler/native/src/FileSystem.geng` | `realPath` drops Windows' `\\?\` and `\\?\UNC\`: clang does not find an `#include` by such a path |
| `compiler/src/Terminal/Run.geng` | `geng run` and `geng test` name a native program `.exe` |
| `compiler/src/Terminal/Native.geng` | `-D_WIN32_WINNT=0x0A00`, without which llvm-mingw's headers hide `GetCurrentThreadStackLimits` |
| `compiler/src/Main.geng` | `help` is also looked for beside `bin` |
| `internal/c-backend/runtime/geng.h`, `geng.c` | the CAFs' section has marks of its own on Windows, `geng_cafs$a` and `$z`: LLD defines no `__start_` and `__stop_` for COFF |
| `std/os`'s `geng_os_file.c` | a rename over a file another process has open is tried again, up to 40 times. Windows refuses it for as long as the file is open, and builds at once share a cache |
| `internal/beam-backend/build/geng_release.erl` | a release made on Windows has `bin/<name>.cmd` (m2-otp-app.md §OA12) |

**The collector's limit on heap sections.** Boehm's collector allows 1,024
sections on Windows with threads, and Geng's heap reached that at about
0.7 to 1.2 GB. The collector then opened a message box, which a build with no
window waits on for ever. The limit is now 81,920, and a collector that cannot
go on says so on standard error and ends the program.

**Measured.** On a laptop with 16 GB.

| | |
|---|---|
| the rename, one writer against readers | about 73% of writes failed before; 0 of about 9,900 after, with 157,000 reads |
| five builds at once from an empty cache | 15 of 15 in three rounds |
| the heap | aborted at 682 MB before; 3,500 MB live in 6,501 sections after, a full collection in 1.10 s |
| puritty's 95 modules, built on Windows | 706 s, 8.3 GB at the peak, 7.6 GB of it Geng's |
| `geng.exe`, cross-compiled | 7.9 GB at the peak with `GENG_C_PARTS=2`, 10.0 GB with 8; Geng's own part is about 5.2 GB in both |

puritty then opened, ran a command in a terminal and drew Korean.

**What the limit costs puritty** (2026-12-31, on beelink1, Windows 11): nothing
on a quiet machine. The collector before the change and after it, the same
puritty otherwise. Replaying four recorded outputs, 9 rounds on a quiet
machine, from the first collection to the last:

| | time, before and after | longest pause, before and after |
|---|---|---|
| a `git log` | 167, 162 ms | 1.7, 1.8 ms |
| Unicode text | 118, 115 ms | 1.9, 1.8 ms |
| a long scroll | 2,213, 2,193 ms | 9.2, 9.5 ms |
| full screens at 4K | 331, 326 ms | 2.8, 2.5 ms |

`puritty.exe` itself, maximized at 4K, 4 rounds beside a nightly run, so its
times are rougher. The long scroll was 4% slower and the full screens 10%, which
the quiet replays do not show; whether that is the nightly run or the collector
is not settled:

| | before | after |
|---|---|---|
| a `git log` | 6.24 s | 6.22 s |
| a long scroll | 25.3 s | 26.3 s |
| Unicode text | 9.81 s | 9.74 s |
| full screens | 49 ms a frame | 54 ms a frame |
| longest pause of each | 7.5, 6.5, 7.8, 4.5 ms | 7.6, 6.1, 7.6, 3.9 ms |

Memory was within 2 MB. A program that keeps 1 GB ran in 7.31 and 7.34 s, and
both collectors finished it.

**The release's start script**, run on Windows with Erlang not on `PATH`, from
a path with a space in it: `foreground`, `stop`, `ping`, `eval`, two upgrades
of a running node and a restart on the newest version. `remote` was not run.

**The zip.** `release/windows/zip.py` packs a `geng.exe` with `std/`, `help/`,
the licences and the README: 9.9 MB, 537 files. It carries `core-proved`
beside the program. Without it, a warm build of a new node project took about
8.0 s on the laptop, against 2.9 s with it. `geng.exe` links mingw-w64's
runtime, whose notice is now in `THIRD-PARTY-NOTICES.md`.

**Not done.** No gate runs `geng.exe`: a build of it and a short run belong to
the nightly machine. The long gates ran on gmktec7 when this came into its
`main`, `stage0`, `self`, `self-faults` and `run` with `geng-c-windows` among
them, and pass. `stage0` had run out of memory on the
laptop, whose WSL has 9 GB: it builds two compilers at once, 8.3 GB together.

## WN31 · A signed `geng.exe` and an MSI (Dgmk162, 2026-12-31, on gmktec7)

0.2.0 ships a zip and an MSI for Windows, both with a signed `geng.exe`. In
order, on Linux:

| Step | Command |
|---|---|
| the program, cross-compiled | `release/windows/build.sh geng.exe` |
| signed | `release/windows/sign.sh geng.exe` |
| the zip | `release/windows/zip.py geng.exe OUTDIR` |
| the MSI, of what the zip holds | `release/windows/msi.py ZIP` |
| signed | `release/windows/sign.sh MSI` |

**The MSI is for the user who runs it alone** (Dgmk162; Gilbert's choice). It
installs to `%LOCALAPPDATA%\Programs\geng`, or the folder chosen, adds its `bin`
to that user's `PATH`, and asks for no administrator's rights. Any version
replaces the one there, an older one too, in its folder. WiX builds it on
beelink1, and Windows Installer's checks are run on it there, but for the three
that an install for one user cannot pass (`msi.py` says why).

**Signing is puritty's**: Certum's certificate, its key in Certum's cloud, used
by `signtool` on beelink1 while SimplySign is logged in there. `sign-check.py`
then holds what came back to what was sent, and its signer to the certificate.

**Held by** two tests that no gate runs. `scripts/nightly/windows.sh` builds the
program, the zip and the MSI, unsigned, and runs both, on beelink1 after each
nightly run's gates:

- `release/windows/try.ps1`, run on Windows: it installs an MSI as a user
  without an administrator's rights, builds and runs `geng init`'s program for
  node, native and the BEAM and builds the browser's, installs another version
  over it, and removes it, with nothing left and `PATH` as it was.
- `release/windows/test_sign_check.py`: files signed by a certificate made for
  it pass, and are refused changed before or after the signing, unsigned, or
  signed by another. It found that an MSI whose last sector is short, as WiX
  leaves one, was refused whoever signed it.

**A program's C in parts did not build on Windows**, nor did a package's C++:
each source is compiled to an object of its own then, and the object's name was
taken from the source's path by its `/`, which has `\` there. `Native.geng` reads
either. `try.ps1` makes a program with `GENG_C_PARTS=2`, and
`corpus/accept/c-row-cxx` was built and run there by hand with llvm-mingw, less
its `--defsym`, which LLD has not on Windows.

**Measured.** `geng.exe` takes 3 min 7 s to build here with `GENG_C_PARTS=8` and
is 27.0 MB; the zip is 10.1 MB and the MSI 8.3 MB. `try.ps1` takes 1 min 53 s on
beelink1 beside its nightly run.

**Signed by Certum** the same day: `geng.exe`, then the MSI made of the zip that
holds it, each verified by `signtool verify /pa` there and by `sign-check.py`
here.

**Not done.** The MSI's screens were not looked at: `try.ps1` installs without
them. The BEAM release's start script is still by hand.

## WN32 · Wine loses the exit status of a program whose thread ends with it (2027-01-01, on gmktec7)

beelink1's nightly run of `4ca050be6` was red for one case of 545 on
`geng-c-windows`: `accept/c-post-stall` printed its message and ended with 0, and
not 1. Its C thread ends just as `main` returns 1. It is Wine's doing:

| program | where | ended with 0 |
|---|---|---|
| the case | Wine, 16 at a time, then 48 | 1 of 300, 0 of 400 |
| the case | Windows, beelink1 | 0 of 100 |
| 30 lines of C: four threads let go, then `return 1` | Wine, 16 at a time | 29 of 500 |
| the same, ending by `TerminateProcess` | Wine, 16 at a time | 6 of 500 |
| both of those | Windows, beelink1 | 0 of 800 each |

So nothing changes in the runtime: no way to end tried here escapes it, and on
Windows there is nothing to escape. **Dgmk166: the harness runs such a case again**,
twice at most, where a program under Wine ends with 0 and its case says another
status (`Target.status_lost`). One that always ends with 0 still fails. One that
does so by its own fault now and then may pass, on this target alone: `geng-c` runs
the same cases once.

## WN33 · A path on Windows is taken apart at `\` too (2027-01-01, on gmktec7)

`geng.exe` writes a path as Windows does, and five places looked for a `/` in one.
Two refused a build. Each was met with the `geng.exe` of §WN31 under Wine, with a
stand-in C compiler that records how it is called:

| Where | What it did |
|---|---|
| `Native.sourceMaps` | found no directory the modules are in, so that the C compiler had a `-ffile-prefix-map` for each. Windows refuses a command past 32,767 characters: a program of 300 modules did not build, `I CANNOT RUN THE C COMPILER`, `ENAMETOOLONG` |
| `Native.cxxOf` | with `GENG_CC` at `C:\gcc\bin\gcc.exe`, named the C++ compiler `C:\g++\bin\gcc.exe`, and a package with C++ did not build. `cc.exe` had none |
| `Test.erlBeside` | ran the `erl` on `PATH`, and not the one beside the `escript` a path names |
| `Beam.shown` | wrote the whole path of a project's file in an error |
| `Make.moduleNote` | wrote `require("./out\lib.js")`, whose `\l` JavaScript reads as `l`, and `./` before a drive |

The first four, and `Profile`'s and `steps`' own copies of the same, ask
`Cli.FileNames` now, which takes either separator and knows no platform: its tests, in
the `cli` suite, hold Windows' paths on Linux. `require`'s `\` is doubled.

**After.** The same two projects build. The 300 modules are one map,
`-ffile-prefix-map=app/=Z:\...\src\`, and the command 1,010 bytes. With `gcc.exe` in
a directory `gcc`, the C++ is compiled and linked by the `g++.exe` beside it.

## WN34 · Few maps for many source directories (Dgmk168, 2027-01-01, on gmktec7)

After §WN33 the directory most modules are in was one map, as D646 has it, and every
module of another directory had its own. The C names a module `app/A/B.geng`
whichever directory it is in, so a directory cannot be a map; the names in it can.

**Dgmk168 · A map is a prefix of the modules' names, and not a module's**
(`Cli.SourceMaps`). `app/` is the directory most are in. Below it, `app/A/` has a map
where most of what it holds is from elsewhere, and so on down to a file; the last that
matches is used (D646). 300 modules in `src/` and 200 in `gen/`, under `Made.`, are 2
maps, where they were 201. Directories whose names are mixed at one level cost a map for each
module of the fewer.

**A response file was tried, and is not used.** Each compiler reads `@file`. Of 3,000
maps, 310 KB:

| | |
|---|---|
| clang 21 for Linux and for Windows, and llvm-mingw's clang 23 on Windows 11 | reads all |
| gcc 15 for Linux and for Windows, run on Linux | fails past 128 KB: 1,250 maps pass and 1,300 do not. It hands what it read to `cc1` in one string of its environment |
| gcc run on Windows | not tried |
