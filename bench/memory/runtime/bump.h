/* bench/memory's allocation-free ceiling (docs/m3-memory.md): with
 * GENG_MEM_BUMP, every allocation is a pointer bump into one arena that is
 * never collected, inline in the emitted C. Included before every file of
 * the build by `-include`, so `geng.h`'s declaration of `geng_alloc` names
 * this inline function. Not a collector: nothing is ever freed. */

#ifndef GENG_MEM_BUMP_H
#define GENG_MEM_BUMP_H
#ifdef GENG_MEM_BUMPH
#define GENG_MEM_BUMP
#endif
#ifdef GENG_MEM_BUMP

/* Only the compiler's own header: this comes before a file's own
 * `_GNU_SOURCE`, which a libc header here would lock out. */
#include <stddef.h>

extern char *geng_bump_next;
extern char *geng_bump_end;
void *geng_bump_slow(size_t bytes, __UINT64_TYPE__ header);

/* The program hands every allocation its header word (geng.h, D559).
 * GENG_MEM_BUMP drops it, the ceiling as the survey measured it;
 * GENG_MEM_BUMPH writes it before the object, as the runtime does. */
static inline void *geng_bump(size_t bytes, __UINT64_TYPE__ header) {
    size_t take = (bytes + 7) & ~(size_t) 7;
#ifdef GENG_MEM_BUMPH
    take += 8;
#endif
    char *it = geng_bump_next;
    if (__builtin_expect(take <= (size_t) (geng_bump_end - it), 1)) {
        geng_bump_next = it + take;
#ifdef GENG_MEM_BUMPH
        *(__UINT64_TYPE__ *) it = header;
        return it + 8;
#else
        (void) header;
        return it;
#endif
    }
    return geng_bump_slow(bytes, header);
}

#define geng_alloc geng_bump
#define geng_alloc_atomic geng_bump

#endif
#endif
