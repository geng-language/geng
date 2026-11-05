/* The CAF section (m4-windows.md §WN4): GNU ld for PE defines __start_ and
 * __stop_ for a section whose name is a C identifier, as ELF ld does. */
#include <stdio.h>
#define GENG_CAF __attribute__((section("geng_cafs"), used))
static void *a GENG_CAF = (void *) 1;
static void *b GENG_CAF = (void *) 2;
static void *c GENG_CAF = (void *) 3;
extern void *__start_geng_cafs[] __attribute__((weak));
extern void *__stop_geng_cafs[] __attribute__((weak));
int main(void) {
    printf("start %p stop %p count %ld\n", (void *) __start_geng_cafs, (void *) __stop_geng_cafs,
           (long) (__stop_geng_cafs - __start_geng_cafs));
    (void) a; (void) b; (void) c;
    return 0;
}
