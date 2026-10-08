# Boehm 8.2.12, for a library's private collector

A Geng library carries its own Boehm, single-threaded and hidden, with the
library's stack as its only stack (`docs/m3-embed.md` D616). This is the
source it is built from: the release devbox's Boehm is built from,

    https://github.com/ivmai/bdwgc/releases/download/v8.2.12/gc-8.2.12.tar.gz
    sha256 42e5194ad06ab6ffb806c83eb99c03462b495d979cda782f3c72c08af833cd4e

less what a single-threaded build for Linux does not compile. An executable
does not use it: it links the machine's shared, threaded Boehm (D488).

| here | in the release |
|---|---|
| `*.c` | the 22 files `extra/gc.c` includes that compile to something, unmodified |
| `include/gc/*.h`, `include/gc/private/*.h` | the 18 headers those include, unmodified, under `gc/` so that the runtime's `<gc/gc_mark.h>` finds them |
| `README.QUICK` | the release's, for its copyright and permission notice |
| `geng_gc.c` | **not the release's**: `extra/gc.c` less the nine files that compile to nothing, which are not carried |

The nine are `darwin_stop_world.c`, `win32_threads.c`, `pthread_support.c`,
`pthread_stop_world.c`, `pthread_start.c`, `specific.c`,
`thread_local_alloc.c`, `gc_dlopen.c` and `checksums.c`. Compiled at `-O2
-fPIC -fvisibility=hidden` by gcc 13, `geng_gc.c` and the release's
`extra/gc.c` give objects with the same 799 symbols and the same text, data
and bss sizes (§EM16).

Build it as

    cc -c -O2 -fPIC -fvisibility=hidden -I include/gc -o gc.o geng_gc.c

without `GC_THREADS`, which `geng_gc.c` refuses.
