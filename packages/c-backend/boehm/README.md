# Boehm 8.2.12, the collector every native build carries

Every native build compiles its own Boehm from this source and links it: an
executable's threaded, as the release's configure builds it on Linux or for
Windows (`docs/m4-windows.md` D1073, §WN13), and a
library's single-threaded, with the library's stack as its only stack
(`docs/m3-embed.md` D616). Both are hidden, and both have a black list of 2^22
pages where the release's default is 2^18 (`docs/m3-sweep.md` D644, §SW28).
Until D644 an executable linked the machine's shared Boehm (D488). This is the
source the release devbox's Boehm is built from,

    https://github.com/ivmai/bdwgc/releases/download/v8.2.12/gc-8.2.12.tar.gz
    sha256 42e5194ad06ab6ffb806c83eb99c03462b495d979cda782f3c72c08af833cd4e

less what neither a build for Linux nor one for Windows compiles.

| here | in the release |
|---|---|
| `*.c` | the 29 files `extra/gc.c` includes that compile to something on Linux or Windows, unmodified: `win32_threads.c` joined on 2026-11-05 |
| `include/gc/*.h`, `include/gc/private/*.h` | the 22 headers those include, unmodified, under `gc/` so that the runtime's `<gc/gc_mark.h>` finds them |
| `README.QUICK` | the release's, for its copyright and permission notice |
| `LICENSE` | that notice alone, as `README.QUICK`'s first lines have it, so that it is found under the name tools and people look for (puritty `THIRD-PARTY-NOTICES.md`, 2026-11-15) |
| `geng_gc.c` | **not the release's**: `extra/gc.c` less the two files that compile to nothing on Linux and Windows, which are not carried; with `GC_THREADS`, the release's configure's defines for the platform and, for both, `LOG_PHT_ENTRIES`; it ends with `geng_gc_tables_low` and `geng_gc_tables_high`, the bounds of Boehm's `GC_arrays`, which the runtime's minor collection leaves out of the statics it scans (`docs/m3-scaling.md` §SG11, D734) |

The two are `darwin_stop_world.c` and `checksums.c`. Without `GC_THREADS`
seven more compile to nothing and `geng_gc.c` leaves them out:
`pthread_support.c`, `pthread_stop_world.c`, `pthread_start.c`, `specific.c`,
`thread_local_alloc.c`, `gc_dlopen.c` and `win32_threads.c`. With it, on
Linux `win32_threads.c` compiles to nothing, and the threaded object is the
same, symbol for symbol and size for size, as before it was carried; on
Windows the three pthread files, `specific.c` and `gc_dlopen.c` compile to
nothing. Compiled at `-O2
-fPIC -fvisibility=hidden` by gcc 13, the single-threaded `geng_gc.c` and the
release's `extra/gc.c` gave objects with the same 799 symbols and the same
text, data and bss sizes (§EM16), before D644's table.

An executable's defines are the `config.h` the release's `./configure
--enable-cplusplus --with-libatomic-ops=none --enable-mmap` writes, nixpkgs'
flags, less the package's names, `GC_DLL` and what only a header test needs.

Build it as

    cc -c -O2 -fPIC -fvisibility=hidden -I include/gc -o gc.o geng_gc.c                # a library's
    cc -c -O2 -fPIC -fvisibility=hidden -DGC_THREADS -I include/gc -o gc.o geng_gc.c   # an executable's
