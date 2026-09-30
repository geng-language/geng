/* Calls per function, for docs/m3-bytes-access.md §BA12: compiled into a
 * native program with `GENG_CFLAGS="... -finstrument-functions count-calls.c"`,
 * it counts every entry, a function clang inlined included, and writes
 * "offset count" lines to $HOOK_OUT at exit; `nm` on the executable names the
 * offsets (from __executable_start). */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#define N (1u<<16)
static void *keys[N];
static unsigned long long counts[N];
__attribute__((no_instrument_function)) void __cyg_profile_func_enter(void *fn, void *site) {
  (void)site; uintptr_t h = ((uintptr_t)fn >> 4) * 2654435761u; unsigned i = h & (N-1);
  while (keys[i] && keys[i] != fn) i = (i+1) & (N-1);
  keys[i] = fn; counts[i]++;
}
__attribute__((no_instrument_function)) void __cyg_profile_func_exit(void *fn, void *site) { (void)fn; (void)site; }
__attribute__((no_instrument_function, destructor)) static void dump(void) {
  const char *p = getenv("HOOK_OUT"); if (!p) return; FILE *f = fopen(p, "w"); if (!f) return;
  extern char __executable_start; 
  for (unsigned i = 0; i < N; i++) if (keys[i]) fprintf(f, "%lx %llu\n", (unsigned long)((char*)keys[i] - &__executable_start), counts[i]);
  fclose(f);
}
