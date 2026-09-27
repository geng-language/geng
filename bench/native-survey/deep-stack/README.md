# D19 with Boehm: a large stack, a guard and a handler

```bash
bench/native-survey/build-boehm.sh
bench/native-survey/deep-stack/build.sh
bench/native-survey/deep-stack/run.sh            # or: run.sh count|sum|rlimit|plain|gcdeep
```

`deep_stack.c`'s header describes the modes and workloads. In short:

- `thread` mode is the prototype: `main` does `GC_INIT()` and runs the program
  on a thread made by `GC_pthread_create` (`#define GC_THREADS` before `gc.h`
  redirects `pthread_create`) with a `GENG_STACK_MiB` stack (1024) and a
  `GENG_GUARD_KiB` guard (1024). The thread installs a `sigaltstack` and a
  `SIGSEGV`/`SIGBUS` handler (both per-thread / process-wide respectively) that
  checks `si_addr` against the guard, writes a Geng-shaped message with
  `write(2)` and `_exit(3)`s. A fault anywhere else re-raises with the default
  action.
- `rlimit` mode raises `RLIMIT_STACK` and re-execs `/proc/self/exe`, then
  runs on the main thread; the guard is the kernel's `stack_guard_gap`.
- `plain` mode does nothing: the 8 MiB default and a bare SIGSEGV.
- `gcdeep` keeps one heap cell per frame referenced only from that frame,
  allocates 2 GiB of garbage at the bottom, times one `GC_gcollect()`, and
  checks every cell on the way back up. `GENG_HIDE_POINTERS=1` is the negative
  control (each frame keeps a disguised pointer; the check must fail, exit 4);
  `GENG_NO_CELLS=1` times the scan of the frames alone; `gcflat` holds the same
  cells from one heap array instead.

Exit codes: 0 answered, 3 stack exhausted (the handler), 4 a live cell was
collected, 139 an unhandled SIGSEGV.

`build.sh` also writes the disassembly of `count` and `sum` to
`.harness-work/native-survey/deep-stack/{count,sum}.s`: `sum`'s frame is 16
bytes (return address and one saved register), `count`'s 32 (it takes a
local's address, so `-fstack-protector-strong`, on by default in Ubuntu's gcc,
adds a canary), `hold`'s 128.
