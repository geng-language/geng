/* Boehm 8.2.12 as one unit for a Geng library's private collector
 * (geng-lang docs/m3-embed.md D616, §EM16). Not part of the release: it is the
 * release's extra/gc.c, in the same order, less the nine files a
 * single-threaded build for Linux compiles to nothing (darwin_stop_world.c,
 * win32_threads.c, pthread_support.c, pthread_stop_world.c, pthread_start.c,
 * specific.c, thread_local_alloc.c, gc_dlopen.c and checksums.c), which are
 * not carried. Every other file here is the release's, unmodified.
 *
 * Compiled with `-I include/gc`, without GC_THREADS, and with every symbol
 * hidden. */

#define GC_SINGLE_OBJ_BUILD

#ifndef __cplusplus
# define GC_INNER STATIC
# define GC_EXTERN GC_INNER
#endif

#if defined(GC_THREADS)
# error "a library's Boehm is single-threaded (D616), and the thread files are not carried"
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

#include "dyn_load.c"
#if !defined(PLATFORM_MACH_DEP)
# include "mach_dep.c"
#endif
