/* A push onto a builder that holds 2147483647 elements already (geng-lang
 * review-2026-11-21 N4). `harness/native.py` runs this.
 *
 * A builder's length is an `int32_t`, and a push computed `live + 1` before
 * anything checked it: signed overflow, a negative end the ownership test
 * passed, and a write two gigabytes past the buffer. Building such a builder
 * from a program takes two gigabytes and minutes, so this makes the
 * transient by hand, at that length over a buffer of four, and pushes once:
 * the push has to stop with the runtime's message and status 1 before it
 * reads the buffer. Each scenario is a process of its own, named by the first
 * argument, since a crash ends the process. */

#define GENG_TRUE 0
#define GENG_FALSE 1

#include <stdio.h>
#include <string.h>

#include "geng_prim.h"

static void *full(size_t size, int atomic) {
    return geng_transient_new(INT32_MAX, GENG_TR_MINE, geng_array_alloc(4, size, atomic));
}

int main(int argc, char **argv) {
    const char *scenario = argc > 1 ? argv[1] : "";
    if (strcmp(scenario, "push-I1") == 0) geng_prim_tr_push_I1(full(1, 1), 7);
    else if (strcmp(scenario, "push-I4") == 0) geng_prim_tr_push_I4(full(4, 1), 7);
    else if (strcmp(scenario, "push-P") == 0) geng_prim_tr_push_P(full(sizeof(void *), 0), NULL);
    else if (strcmp(scenario, "push-utf8-ascii") == 0) geng_prim_tr_push_utf8(full(1, 1), 'a');
    else if (strcmp(scenario, "push-utf8-wide") == 0) geng_prim_tr_push_utf8(full(1, 1), 0x1F642);
    else {
        printf("no scenario %s\n", scenario);
        return 2;
    }
    printf("pushed: %s\n", scenario);
    return 0;
}
