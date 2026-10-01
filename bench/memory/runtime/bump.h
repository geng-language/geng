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

#include <stddef.h>

extern char *geng_bump_next;
extern char *geng_bump_end;
void *geng_bump_slow(size_t bytes);

/* GENG_MEM_BUMPH: a header word before every object, written, as a copying
 * collector needs one to find an object's size and its pointers. */
static inline void *geng_bump(size_t bytes) {
    bytes = (bytes + 7) & ~(size_t) 7;
#ifdef GENG_MEM_BUMPH
    bytes += 8;
#endif
    char *it = geng_bump_next;
    if (__builtin_expect(bytes <= (size_t) (geng_bump_end - it), 1)) {
        geng_bump_next = it + bytes;
#ifdef GENG_MEM_BUMPH
        *(size_t *) it = bytes;
        return it + 8;
#else
        return it;
#endif
    }
    return geng_bump_slow(bytes);
}

#define geng_alloc geng_bump
#define geng_alloc_atomic geng_bump

#endif
#endif
