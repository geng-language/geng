/* The C every program the Geng C backend emits is compiled against.
 * docs/m3-native.md §NA21.
 *
 * What is here is what `Geng.C.Print` names: the closure header and its
 * `geng_info`, the two allocators, the crash, strings and arrays as far as a
 * literal needs them, and `main`'s entries. The primitives are `geng_prim.h`'s
 * (§NA16 step 5); the runtime proper -- Boehm, D19's thread, §E18's scheduler
 * -- is step 6's, and until then `geng.c` is the spike's bump allocator and
 * a program can only be rooted at a value.
 */

#ifndef GENG_H
#define GENG_H

#include <math.h>
#include <stddef.h>
#include <stdint.h>

/* Every generated function is `static`, and a program links what it reaches
 * rather than what it calls, so some are not called: a trampolined member
 * nothing outside its group enters, a join nothing jumps to. */
#define GENG_UNUSED __attribute__((unused))

/* `{}`: one value, so its contents are never read. */
typedef uint8_t geng_unit;

/* A code pointer, cast to its exact type at every call: every function's C
 * signature is a function of its shapes (`Geng.C.Low`'s calling convention). */
typedef void (*geng_code)(void);

/* What a closure takes: its arity, and for each number of arguments short of
 * it, the function that makes a partial application holding them. Only the
 * function knows the shapes of the arguments it has not been given yet, so it
 * is the one to say how they are stored (§NA19). */
typedef struct geng_info {
    int32_t arity;
    const geng_code *paps;
} geng_info;

/* Every closure starts with this; a closure that captures is a struct of its
 * own whose captures follow. */
typedef struct geng_closure {
    geng_code code;
    const geng_info *info;
} geng_closure;

/* MEMORY. Every allocation goes through one of these two (DESIGN.md 4.3c,
 * D488): the second for an object that holds no pointer. */
void geng_init(void);
void *geng_alloc(size_t bytes);
void *geng_alloc_atomic(size_t bytes);

/* A crash: the message, and exit 1 (P8). */
_Noreturn void geng_crash(const char *message);
_Noreturn void geng_crash_todo(const char *where, void *message);

/* STRINGS AND ARRAYS, as far as a literal needs them. D8's String and R2's
 * flat array are the kernel's (§NA16 step 5). */
void *geng_string_literal(const char *bytes, int32_t length);
int geng_string_equal(void *a, void *b);
void *geng_array_alloc(int32_t length, size_t size, int atomic);
int32_t geng_array_length(void *array);
void *geng_array_items(void *array);

/* ENTRIES. A program rooted at a value prints it; one rooted at `main` hands
 * the task to the runtime (§NA16 step 6). */
void geng_print_i32(int32_t value);
void geng_print_f64(double value);
void geng_print_string(void *value);
int geng_run_main(int argc, char **argv, void *task);

#endif
