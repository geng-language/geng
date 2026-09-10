/* The Core -> C spike's hand-written C kernel. `geng_kernel.h` is the
 * contract and says what may be in here; this is the implementation.
 */

#include "geng_kernel.h"
#include "geng_tags.h"

#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* MEMORY (X8) */

/* One arena, bump-allocated, never freed. Sized so that no spike program
 * reaches the end of it -- `deep-self-recursion` is the one that allocates
 * most and it allocates nothing per iteration, because D82's join point is a
 * `goto`. If a program ever does exhaust this, that is a finding about the
 * program and not a reason to write a collector inside a spike.
 */
#define GENG_HEAP_BYTES (64u * 1024u * 1024u)

static char *geng_heap;
static size_t geng_used;

void geng_heap_init(void) {
    geng_heap = malloc(GENG_HEAP_BYTES);
    if (geng_heap == NULL) {
        geng_crash("out of memory reserving the heap");
    }
    geng_used = 0;
}

void *geng_alloc(size_t bytes) {
    /* Align every object to the widest scalar `Rep` has, which is `double`. */
    size_t aligned = (bytes + 7u) & ~(size_t) 7u;
    if (geng_used + aligned > GENG_HEAP_BYTES) {
        geng_crash("heap exhausted");
    }
    void *it = geng_heap + geng_used;
    geng_used += aligned;
    return it;
}

/* STRINGS */

geng_string *geng_string_literal(const char *bytes) {
    geng_string *it = geng_alloc(sizeof *it);
    it->len = (int32_t) strlen(bytes);
    it->bytes = bytes;
    return it;
}

geng_string *geng_kernel_Utils_append_s_s(geng_string *a, geng_string *b) {
    geng_string *it = geng_alloc(sizeof *it);
    char *buf = geng_alloc((size_t) a->len + (size_t) b->len + 1u);
    memcpy(buf, a->bytes, (size_t) a->len);
    memcpy(buf + a->len, b->bytes, (size_t) b->len);
    buf[a->len + b->len] = '\0';
    it->len = a->len + b->len;
    it->bytes = buf;
    return it;
}

/* INTEGER ARITHMETIC (D2, A6)
 *
 * `Int` is 32-bit and every integer operation wraps, without exception. Signed
 * overflow is undefined behaviour in C, so the arithmetic is done in
 * `uint32_t` -- where wrapping is what the standard says -- and converted
 * back. The conversion back is implementation-defined before C23 and every
 * compiler this targets defines it as the two's-complement reinterpretation,
 * which is what `accept/int-wrapping` pins.
 */

static int32_t wrap(uint32_t v) {
    return (int32_t) v;
}

int32_t geng_prim_i32_add(int32_t a, int32_t b) {
    return wrap((uint32_t) a + (uint32_t) b);
}

int32_t geng_prim_i32_sub(int32_t a, int32_t b) {
    return wrap((uint32_t) a - (uint32_t) b);
}

int32_t geng_prim_i32_mul(int32_t a, int32_t b) {
    return wrap((uint32_t) a * (uint32_t) b);
}

/* `negate minInt` is `minInt`, which is A6's headline and falls out of the
 * same `uint32_t` round trip: there is no branch here and no exception to it.
 */
int32_t geng_prim_i32_neg(int32_t a) {
    return wrap(0u - (uint32_t) a);
}

/* COMPARISON
 *
 * `Bool` is an all-nullary datatype, so `Core.Low` gave it `REnum` and it is
 * an `int32_t` tag rather than a pointer. The tags are Core's own:
 * `Basics.False` is 0 and `Basics.True` is 1, in constructor order, and the
 * generated C switches on exactly those numbers. Returning 0 and 1 here is
 * therefore not a convention this file invents -- it is the layout `Low`
 * computed, and a change to the declaration order in `core` would change both
 * ends together.
 */

/* GENG_TRUE and GENG_FALSE come from the generated `geng_tags.h` and are
 * Core's own constructor tags. They are NOT C's 1 and 0: `core` declares
 * `True` first, so GENG_TRUE is 0. Writing `return a <= b` here would return
 * `False` for every true comparison, and the generated `switch` would take the
 * wrong arm without any type error to catch it.
 */
#define GENG_BOOL(c) ((c) ? GENG_TRUE : GENG_FALSE)

int32_t geng_kernel_Utils_lt_i_i(int32_t a, int32_t b) { return GENG_BOOL(a < b); }
int32_t geng_kernel_Utils_le_i_i(int32_t a, int32_t b) { return GENG_BOOL(a <= b); }
int32_t geng_kernel_Utils_gt_i_i(int32_t a, int32_t b) { return GENG_BOOL(a > b); }
int32_t geng_kernel_Utils_ge_i_i(int32_t a, int32_t b) { return GENG_BOOL(a >= b); }
/* `Eq Int`'s method, which is `===` in JavaScript and `==` here (D142,
 * `docs/m1b-classes.md` §G40). It was `Utils.equal` -- the structural walker --
 * until D142, and an `int32_t` comparison is what the walker was doing at an
 * `Int` the whole time.
 */
int32_t geng_kernel_Utils_identical_i_i(int32_t a, int32_t b) { return GENG_BOOL(a == b); }

/* `Basics.compare` is a method of `class Ord` now (`docs/m1b-classes.md`
 * §G29), and `instance Ord Int`'s body is this. The tags are Core's, from the
 * generated `geng_tags.h`, for exactly the reason the Bool ones are.
 */
int32_t geng_kernel_Utils_compare_i_i(int32_t a, int32_t b) {
  return a < b ? GENG_LT : (a > b ? GENG_GT : GENG_EQ);
}

int32_t geng_kernel_Utils_lt_d_d(double a, double b) { return GENG_BOOL(a < b); }
int32_t geng_kernel_Utils_le_d_d(double a, double b) { return GENG_BOOL(a <= b); }

/* FLOAT ARITHMETIC
 *
 * Distinct functions from the integer ones, because `Float` and `Int` are not
 * the same C type. That is what `float-arith` exists to force (X9): if `Low`
 * were getting the representation wrong, this is where it would show up as a
 * type error rather than as a wrong answer.
 */

double geng_prim_f64_add(double a, double b) { return a + b; }
double geng_prim_f64_sub(double a, double b) { return a - b; }
double geng_prim_f64_mul(double a, double b) { return a * b; }
double geng_prim_f64_neg(double a) { return -a; }
double geng_kernel_Basics_fdiv_d_d(double a, double b) { return a / b; }

/* OUTPUT */

void geng_print_int(int32_t value) {
    printf("%" PRId32 "\n", value);
}

void geng_print_float(double value) {
    /* `representation.md` R5 has two halves and the spike implements one.
     *
     * The *layout* -- always a digit either side of the point -- is cheap and
     * is here, because without it a whole-valued float prints as an integer
     * and the spike disagrees with `geng-hs` on every such value. That started
     * mattering when `String.fromFloat` began laying R5 out
     * (`docs/m1b-ryu.md` §Y6); before it, both sides printed `4`.
     *
     * The *digits* are Ryu's and are not here (X10): `%.17g` round-trips but
     * is not shortest, so this prints `0.10000000000000001` where R5 pins
     * `0.1`. No spike program has such a value. When §Y7's port lands, the C
     * side of it replaces this function.
     */
    char buffer[32];
    snprintf(buffer, sizeof buffer, "%.17g", value);
    if (strpbrk(buffer, ".eEn") == NULL) {
        /* No point, no exponent, and not `nan`/`inf` -- so R5 wants `.0`. */
        printf("%s.0\n", buffer);
    } else {
        printf("%s\n", buffer);
    }
}

void geng_print_string(geng_string *value) {
    fwrite(value->bytes, 1, (size_t) value->len, stdout);
    fputc('\n', stdout);
}

void geng_print_opaque(void) {
    printf("<opaque>\n");
}

_Noreturn void geng_crash(const char *message) {
    fprintf(stderr, "geng: %s\n", message);
    exit(1);
}
