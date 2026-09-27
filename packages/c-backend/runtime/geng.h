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

/* STRINGS AND BYTES (D8, §NA22). One struct for both: a length and a pointer
 * to the bytes, which for a `String` are UTF-8. So `str_to_utf8` and
 * `str_from_utf8` are the identity, as on the BEAM, and a slice is a view
 * into the same bytes -- O(1), and kept alive by the interior pointer Boehm
 * sees (D488). A literal is a static object the program emits. The bytes a
 * `String` points at are never written; a bytes transient's are, in place, as
 * JavaScript's `DataView` is. */
typedef struct geng_bytes {
    int32_t length;
    int32_t pad;
    uint8_t *data;
} geng_bytes;

static inline int geng_string_equal(void *a, void *b) {
    geng_bytes *x = a;
    geng_bytes *y = b;
    return x->length == y->length && (x->length == 0 || __builtin_memcmp(x->data, y->data, (size_t) x->length) == 0);
}

/* ARRAYS (R2, C7, §NA22). A flat block: the length, the size of an element
 * and whether elements are pointers, then the elements, eight-aligned. The
 * element's size is in the header because `arr_slice`, `arr_append` and
 * `arr_remove` do not change with the element's shape and so are not named
 * by it (D505); `pointers` is what step 6 allocates an atomic block by. A
 * transient's buffer is the same block, with `length` its capacity. */
typedef struct geng_array {
    int32_t length;
    uint16_t size;
    uint16_t pointers;
} geng_array;

#define GENG_ITEMS(a) ((char *) (a) + sizeof(geng_array))

void *geng_array_alloc(int32_t length, size_t size, int atomic);

static inline int32_t geng_array_length(void *array) { return ((geng_array *) array)->length; }
static inline void *geng_array_items(void *array) { return GENG_ITEMS(array); }

/* C7's transient, JavaScript's `_ArrayPrim_Transient`: the live count, whether
 * the buffer has been handed on, and the buffer. A write through a transient
 * whose buffer has escaped copies first, so a non-linear use is correct without
 * anything checking linearity. `owner` is §N7.1's: the thread that may write in
 * place, from the first line (§NA13), which on one thread always matches. */
typedef struct geng_transient {
    int32_t live;
    int32_t escaped;
    void *owner;
    geng_array *buffer;
} geng_transient;

extern char geng_main_thread;

/* ENTRIES. A program rooted at a value prints it; one rooted at `main` hands
 * the task to the runtime (§NA16 step 6). */
void geng_print_i32(int32_t value);
void geng_print_f64(double value);
void geng_print_string(void *value);
int geng_run_main(int argc, char **argv, void *task);

#endif
