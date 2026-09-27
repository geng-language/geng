/* The runtime, as far as §NA16's fourth step needs one. docs/m3-native.md
 * §NA21.
 *
 * `geng_alloc` bump-allocates and never frees, as the spike's did: the
 * programs this runs compute one value and exit. Step 6 puts Boehm behind the
 * same two names (D5, D488) and adds D19's thread and §E18's scheduler; step 5
 * replaces the string and array stand-ins with D8's and R2's.
 */

#include "geng.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* MEMORY */

#define GENG_CHUNK ((size_t) 64 << 20)

static char *geng_next;
static char *geng_end;

void geng_init(void) {
    geng_next = NULL;
    geng_end = NULL;
}

void *geng_alloc(size_t bytes) {
    bytes = (bytes + 15) & ~(size_t) 15;
    if (geng_next == NULL || (size_t) (geng_end - geng_next) < bytes) {
        size_t size = bytes > GENG_CHUNK ? bytes : GENG_CHUNK;
        geng_next = malloc(size);
        if (geng_next == NULL) {
            geng_crash("out of memory");
        }
        geng_end = geng_next + size;
    }
    void *it = geng_next;
    geng_next += bytes;
    return it;
}

void *geng_alloc_atomic(size_t bytes) {
    return geng_alloc(bytes);
}

/* CRASHES */

_Noreturn void geng_crash(const char *message) {
    fflush(stdout);
    fprintf(stderr, "%s\n", message);
    exit(1);
}

_Noreturn void geng_crash_todo(const char *where, void *message) {
    geng_bytes *text = message;
    fflush(stdout);
    fprintf(stderr, "TODO in %s: %.*s\n", where, (int) text->length, text->data);
    exit(1);
}

/* ARRAYS */

char geng_main_thread;

void *geng_array_alloc(int32_t length, size_t size, int atomic) {
    size_t bytes = sizeof(geng_array) + (size_t) length * size;
    geng_array *it = atomic ? geng_alloc_atomic(bytes) : geng_alloc(bytes);
    it->length = length;
    it->size = (uint16_t) size;
    it->pointers = (uint16_t) !atomic;
    return it;
}

/* ENTRIES */

void geng_print_i32(int32_t value) {
    printf("%d\n", (int) value);
}

/* R5's layout -- a digit either side of the point -- and not yet its digits,
 * which are Ryu's (§NA16 step 5). `%.17g` round-trips and is not shortest. */
void geng_print_f64(double value) {
    char buffer[32];
    snprintf(buffer, sizeof buffer, "%.17g", value);
    if (strpbrk(buffer, ".eEn") == NULL) {
        printf("%s.0\n", buffer);
    } else {
        printf("%s\n", buffer);
    }
}

void geng_print_string(void *value) {
    geng_bytes *text = value;
    fwrite(text->data, 1, (size_t) text->length, stdout);
    fputc('\n', stdout);
}

int geng_run_main(int argc, char **argv, void *task) {
    (void) argc;
    (void) argv;
    (void) task;
    geng_crash("no runtime yet to run a main with (docs/m3-native.md §NA16 step 6)");
}
