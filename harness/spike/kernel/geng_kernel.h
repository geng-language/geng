/* The Core -> C spike's hand-written C kernel. `docs/m1a-c-spike.md` X5, X8.
 *
 * Two rules bound what may be in here, and they are what stop a spike becoming
 * a `core` port:
 *
 *   1. This file may only implement names the linker reports as `missing`.
 *      That list is produced by `Core.Program`'s `Missing` and dumped by
 *      `GENG_DUMP_LINK`, so the budget is mechanical rather than a matter of
 *      taste. `harness/spike.py` checks it: a kernel function with no missing
 *      entry behind it fails the run.
 *   2. If a spike program needs more than ~15 of them, the program is wrong
 *      and not the budget. The spike is a layout experiment; a program that
 *      drags in `String.split` is asking a `core` question, and X10 says
 *      `core` on C is not what this is.
 *
 * D81 is why this is C and not `@prim`. C13's primitive table would delete
 * this file, and it is where the table is first exercised anyway — but D81
 * scoped `@prim` out of M1a deliberately, and a spike that first rewrites
 * `core` is not a week.
 */

#ifndef GENG_KERNEL_H
#define GENG_KERNEL_H

#include <stdint.h>
#include <stddef.h>

/* MEMORY (X8)
 *
 * `DESIGN.md` 4.3c names two reversibility conditions and the first is that
 * all allocation goes through `geng_alloc`. That is what keeps D5's Boehm a
 * link-line decision instead of a rewrite, and it costs nothing to hold from
 * the first line, so `Generate.LowC` emits no other allocator.
 *
 * The implementation bump-allocates and never frees. A spike program computes
 * one value and exits, so a collector would collect nothing; what the spike
 * has to prove is that `Low` can *name* every allocation site, which is
 * exactly what this seam makes checkable. Swapping in Boehm is `-lgc` and one
 * function body.
 *
 * The second condition -- no Boehm types in `Low` -- holds by inspection:
 * `Core.Low.Rep` has no allocator-shaped constructor.
 */
void geng_heap_init(void);
void *geng_alloc(size_t bytes);

/* VALUES
 *
 * R2.1 fixes the scalars: `Int` is `int32_t`, `Float` is `double`, `Char` is
 * an `int32_t` Unicode scalar value. Those need no declaration here. What does
 * is the two heap shapes `Low` builds that are not program-specific.
 */

/* A closure: a code pointer and its captured environment, allocated together.
 *
 * `Generate.LowC` casts `code` back to the exact signature at each call site,
 * which it can do because `Core.Low` knows every argument's `Rep` there. That
 * is R2 paying off: with no uniform boxed representation there is nothing to
 * unbox, and the cast is exact rather than a guess.
 */
typedef struct geng_closure {
    void *code;
    /* The environment struct follows inline; `Generate.LowC` emits a typed
     * `struct geng_env_<fn>` per function and casts this to it. */
    char env[];
} geng_closure;

/* A string. Not `core`'s String (X10) -- just enough for `++` and printing.
 * Bytes are UTF-8; `len` is in bytes and is not a character count.
 */
typedef struct geng_string {
    int32_t len;
    const char *bytes;
} geng_string;

geng_string *geng_string_literal(const char *bytes);

/* THE KERNEL FUNCTIONS
 *
 * One per `gren/kernel` name a spike program reaches, at each representation
 * it is reached at. `Core.Low` mangles `gren-lang/kernel:Utils.le` applied to
 * two `Int`s into `geng_kernel_Utils_le_i_i`, so the names here are the
 * linker's and not this file's.
 *
 * The `_i_i` and `_d_d` suffixes are `Core.Low`'s, and they are a finding
 * rather than a naming scheme. `core` declares
 *
 *     le : comparable -> comparable -> Bool
 *
 * so Core names *one* `Utils.le` for every comparable type, and C needs one
 * function per representation because R2 refuses a uniform boxed one natively.
 * `Low` knows which is which -- the call site's Core types are solved -- so it
 * appends a tag per argument `Rep`: `_i` for `int32_t`, `_d` for `double`,
 * `_s` for a string. The suffix is that finding, not a decision taken here.
 *
 * `Basics.add` used to head that paragraph and does not belong to it any more:
 * it is a primitive since D144 and lives under `geng_prim_` below, and
 * `Basics.fdiv` followed it with D145 -- so no suffixed *arithmetic* name is
 * left in this file at all, only the comparisons further down. X5's budget is
 * what made that visible rather than optional: the C kernel may implement only
 * names the linker reports as missing, so a `core` function becoming a
 * primitive deletes its entry here on the same day.
 */

/* THE PRIMITIVES (C13)
 *
 * These have no representation suffix, and that is the point. `+`, `-`, `*`
 * and `negate` are `Num`'s methods since D144 and each instance body is one
 * `@prim` declaration, so Core writes `i32_add` and `f64_add` as *different
 * names* rather than one `Basics.add` at two representations. `Core.Low` puts
 * `geng_prim_` in front of the name Core wrote and has nothing to work out --
 * one of the derivations the paragraph above describes is gone for exactly
 * these operations (`docs/m1b-int.md` §I11). `i32_div`, `i32_rem` and `f64_div`
 * joined them with D145 (§I12), where `//`, `remainderBy` and `/` became
 * `Integral`'s and `Fractional`'s methods.
 *
 * D2 and A6 still govern the integer group: `Int` is 32-bit and every integer
 * operation wraps, without exception. Signed overflow is undefined behaviour
 * in C, so each of these does its arithmetic in `uint32_t` and converts back,
 * which is well defined and is what `accept/int-wrapping` pins.
 */
int32_t geng_prim_i32_add(int32_t a, int32_t b);
int32_t geng_prim_i32_sub(int32_t a, int32_t b);
int32_t geng_prim_i32_mul(int32_t a, int32_t b);
int32_t geng_prim_i32_neg(int32_t a);
int32_t geng_prim_i32_div(int32_t a, int32_t b);
int32_t geng_prim_i32_rem(int32_t a, int32_t b);

double geng_prim_f64_add(double a, double b);
double geng_prim_f64_sub(double a, double b);
double geng_prim_f64_mul(double a, double b);
double geng_prim_f64_neg(double a);
double geng_prim_f64_div(double a, double b);

/* Comparison. `Basics.le` is `Utils.le` in Core -- the alias `Core.Low` looks
 * through -- so these carry `Utils`' name and not `Basics`'. The names are the
 * linker's; picking them is not this file's business.
 *
 * Each returns GENG_TRUE or GENG_FALSE from the generated `geng_tags.h`, and
 * NOT C's 0 and 1. `core` declares `True` before `False`, so True is tag 0,
 * and `return a <= b` would return `False` for every true comparison. That is
 * the sort of thing that is silently wrong, so the tags are generated from
 * Core's own declaration rather than agreed by hand.
 */
int32_t geng_kernel_Utils_lt_i_i(int32_t a, int32_t b);
int32_t geng_kernel_Utils_le_i_i(int32_t a, int32_t b);
int32_t geng_kernel_Utils_gt_i_i(int32_t a, int32_t b);
int32_t geng_kernel_Utils_ge_i_i(int32_t a, int32_t b);

/* `Eq` and `Ord` at `Int` and `Float` since D333: `core` names the primitive
 * and the instance builds the `Order`. Each answers a `Bool` tag, as above.
 */
int32_t geng_prim_i32_eq(int32_t a, int32_t b);
int32_t geng_prim_i32_lt(int32_t a, int32_t b);
int32_t geng_prim_f64_eq(double a, double b);
int32_t geng_prim_f64_lt(double a, double b);

/* `Bool`'s own two, at the `REnum` representation `Core.Low` gives an
 * all-nullary datatype. `int-arith` reaches them through A11's Euclidean
 * correction in `Basics`, which asks whether two signs disagree.
 */
int32_t geng_kernel_Basics_not_e(int32_t a);
int32_t geng_kernel_Basics_and_e_e(int32_t a, int32_t b);

int32_t geng_kernel_Utils_lt_d_d(double a, double b);
int32_t geng_kernel_Utils_le_d_d(double a, double b);

geng_string *geng_kernel_Utils_append_s_s(geng_string *a, geng_string *b);

/* OUTPUT
 *
 * X3 makes the root a scalar binding rather than a `main`, so the C `main`
 * computes one value and formats it. There is no runtime here: no scheduler,
 * no `Task`, no ports, no effect managers.
 */
void geng_print_int(int32_t value);
void geng_print_float(double value);
void geng_print_string(geng_string *value);
void geng_print_opaque(void);

/* D19 decided that stack exhaustion is a guard page and a signal handler, and
 * building that answer is M3's. A spike that dies on deep non-tail recursion
 * has demonstrated a problem already decided, so this is the honest crash and
 * not a guard.
 *
 * `_Noreturn` is load-bearing rather than decoration. `Generate.LowC` emits a
 * `switch` over a datatype's tags whose `default` crashes, and every arm
 * assigns the result temporary; without `_Noreturn` the compiler cannot see
 * that the default does not fall through and warns that the temporary may be
 * used uninitialized. The spike treats a warning in the generated C as a
 * finding, so that warning would be a false one.
 */
_Noreturn void geng_crash(const char *message);

#endif
