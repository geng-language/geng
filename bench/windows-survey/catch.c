/* The stack exhausted on the program's thread (D489), caught and not
 * (m4-windows.md §WN14). Built against the runtime as a build compiles it,
 * for Linux and for Windows. `geng_catch` (D764) takes a recursion that runs
 * into the guard three times in a row, each time as deep, so the guard is
 * back after each; then, given an argument, the program recurses with no
 * catch, which is the crash: D489's message and status 1.
 *
 * It prints how deep each recursion went, as the bytes between its first
 * frame and its last, which is the stack the program had. */

#include <stdint.h>
#include <stdio.h>

#include "geng.h"

static char *volatile first, *volatile last;

static int down(int n) {
    volatile char pad[512];
    pad[0] = (char) n;
    if (n == 0) first = (char *) pad;
    last = (char *) pad;
    return n < 0 ? 0 : down(n + 1) + pad[0];
}

static void job(void *arg) {
    (void) arg;
    down(0);
}

static int entry(int argc, char **argv) {
    (void) argv;
    for (int k = 1; k <= 3; k++) {
        geng_bytes *m = geng_catch(job, NULL);
        printf("catch %d: %.*s, %lld MiB deep\n", k, m ? (int) m->length : 4, m ? (const char *) m->data : "none",
               (long long) ((first - last) >> 20));
        fflush(stdout);
    }
    fflush(stdout);
    if (argc > 1) down(0);
    return 0;
}

int main(int argc, char **argv) { return geng_main(argc, argv, entry); }
