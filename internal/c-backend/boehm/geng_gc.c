/* Boehm 8.2.12 as one unit, for every Geng build's collector: a library's
 * private, single-threaded one (geng-lang docs/m3-embed.md D616, §EM16), and
 * an executable's, threaded (docs/m3-sweep.md D644). Not part of the
 * release: it is the release's extra/gc.c, in the same order, less the two
 * files neither Linux nor Windows compiles to anything (darwin_stop_world.c
 * and checksums.c), which are not carried. Without GC_THREADS seven more
 * compile to nothing, and are left out here: pthread_support.c,
 * pthread_stop_world.c, pthread_start.c, specific.c, thread_local_alloc.c,
 * gc_dlopen.c and win32_threads.c. With it, on Linux win32_threads.c
 * compiles to nothing, and on Windows the three pthread files, specific.c and
 * gc_dlopen.c do (m4-windows.md §WN13).
 * Every other file here is the release's, unmodified.
 *
 * Compiled with `-I include/gc` and with every symbol hidden: for a library
 * without GC_THREADS, for an executable with the defines the release's
 * configure gives it on Linux (D644) or on Windows (D1073). */

/* An executable's collector is built as the release's configure builds it
 * on Linux, by the machine's devbox among others: these are its config.h,
 * less the package's names, GC_DLL and what only a header test needs. */
#if defined(GC_THREADS) && !defined(_WIN32)
# define _REENTRANT 1
# define ALL_INTERIOR_POINTERS 1
# define ENABLE_DISCLAIM 1
# define GC_ATOMIC_UNCOLLECTABLE 1
# define GC_BUILTIN_ATOMIC 1
# define GC_ENABLE_SUSPEND_THREAD 1
# define GC_GCJ_SUPPORT 1
# define HANDLE_FORK 1
# define HAVE_DLADDR 1
# define HAVE_DL_ITERATE_PHDR 1
# define HAVE_PTHREAD_SETNAME_NP_WITH_TID 1
# define JAVA_FINALIZATION 1
# define MUNMAP_THRESHOLD 6
# define NO_EXECUTE_PERMISSION 1
# define PARALLEL_MARK 1
# define THREAD_LOCAL_ALLOC 1
# define USE_MMAP 1
# define USE_MUNMAP 1
#endif

/* On Windows, what the release's configure gives a static build for
 * x86_64-w64-mingw32 whose gcc's thread model is mcf (geng-lang
 * m4-windows.md D1073): the defines above less the five that are POSIX's
 * (_REENTRANT, HANDLE_FORK, HAVE_DLADDR, HAVE_DL_ITERATE_PHDR and the
 * pthread name), with Wine's getenv allowed for and no user32 import. The
 * threads are Win32's, win32_threads.c's, not winpthreads'.
 *
 * MAX_HEAP_SECTS is not configure's: it is what the release's LARGE_CONFIG
 * sets for 64 bits. Every growth of the heap is a section on Windows, never
 * joined to the one before, and the default, 1,024, was reached at a heap of
 * 0.7 to 1.2 GB, where the collector aborts. */
#if defined(GC_THREADS) && defined(_WIN32)
# define MAX_HEAP_SECTS 81920
# define ALL_INTERIOR_POINTERS 1
# define DONT_USE_USER32_DLL 1
# define EMPTY_GETENV_RESULTS 1
# define ENABLE_DISCLAIM 1
# define GC_ATOMIC_UNCOLLECTABLE 1
# define GC_BUILTIN_ATOMIC 1
# define GC_ENABLE_SUSPEND_THREAD 1
# define GC_GCJ_SUPPORT 1
# define JAVA_FINALIZATION 1
# define MUNMAP_THRESHOLD 6
# define NO_EXECUTE_PERMISSION 1
# define PARALLEL_MARK 1
# define THREAD_LOCAL_ALLOC 1
# define USE_MMAP 1
# define USE_MUNMAP 1
#endif

/* The black list's table, 2^22 pages, 16 GiB of address space, where the
 * release's default is 2^18, 1 GiB. A deep stack and the nursery are false
 * references to one run of up to 1.5 GiB, which at 2^18 set nearly every
 * entry, so that Boehm refused every new page and grew its heap to tens of
 * GB (D644, docs/m3-sweep.md §SW28). Four tables of 512 KiB each. */
#ifndef LOG_PHT_ENTRIES
# define LOG_PHT_ENTRIES 22
#endif

#define GC_SINGLE_OBJ_BUILD

#ifndef __cplusplus
# define GC_INNER STATIC
# define GC_EXTERN GC_INNER
#endif

#include "backgraph.c"
#include "blacklst.c"
#include "gcj_mlc.c"
#include "headers.c"
#include "new_hblk.c"
#include "obj_map.c"
#include "ptr_chck.c"

#include "gc_inline.h"
#include "allchblk.c"
#include "alloc.c"
#include "dbg_mlc.c"
#include "finalize.c"
#include "fnlz_mlc.c"
#include "malloc.c"
#include "mallocx.c"
#include "mark.c"
#include "mark_rts.c"
#include "reclaim.c"
#include "typd_mlc.c"

#include "misc.c"
#include "os_dep.c"
#if defined(GC_THREADS)
# include "thread_local_alloc.c"
#endif

#include "dyn_load.c"
#if defined(GC_THREADS)
# include "gc_dlopen.c"
#endif
#if !defined(PLATFORM_MACH_DEP)
# include "mach_dep.c"
#endif
#if defined(GC_THREADS)
# if !defined(PLATFORM_STOP_WORLD)
#   include "pthread_stop_world.c"
# endif
# include "pthread_support.c"
# include "specific.c"
# include "win32_threads.c"
# ifndef GC_PTHREAD_START_STANDALONE
#   include "pthread_start.c"
# endif
# ifndef GC_NO_THREAD_REDIRECTS
#   define GC_PTHREAD_REDIRECTS_ONLY
#   include "gc_pthread_redirects.h"
# endif
#endif

/* Not the release's: where Boehm's own tables are, which hold no pointer the
 * program made and which the runtime's minor collection leaves out of the
 * statics it scans (geng-lang m3-scaling.md §SG11). */
char *const geng_gc_tables_low = (char *) &GC_arrays;
char *const geng_gc_tables_high = (char *) &GC_arrays + sizeof GC_arrays;

/* Not the release's: a range the runtime's `push_nursery` hands Boehm as a
 * root, pushed as `GC_push_all_stack` pushes a thread's stack with interior
 * pointers on, whole while the mark stack has room for it and scanned at once
 * when it is near full. `GC_push_all` aborts with "Unexpected mark stack
 * overflow" on a full mark stack, where marking recovers, and a deep stack
 * scanned before the nursery fills it (geng-lang m3-closeout.md D787). */
void geng_gc_push_range(void *bottom, void *top)
{
    if ((word)GC_mark_stack_top
        < (word)(GC_mark_stack_limit - INITIAL_MARK_STACK_SIZE/8)) {
        GC_push_all(bottom, top);
    } else {
        GC_push_all_eager(bottom, top);
    }
}

/* Not the release's: the bytes Boehm may still allocate before its next
 * allocation collects, 0 when one is due, by the test GC_should_collect
 * makes from functions static in this one unit. The runtime runs a full
 * collection after a minor one, and early enough that the next minor will not
 * make one due inside it (geng-lang Dnene151, m3-remset.md §RS19). Taken
 * with the allocation lock, as Boehm takes it. */
static void *geng_gc_room_locked(void *unused) {
    word need, done;
    (void) unused;
    if (GC_heapsize >= GC_collect_at_heapsize) return NULL;
    need = min_bytes_allocd();
    done = GC_adj_bytes_allocd();
    return done >= need ? NULL : (void *) (need - done);
}
size_t geng_gc_room(void) { return (size_t) (uintptr_t) GC_call_with_alloc_lock(geng_gc_room_locked, NULL); }
