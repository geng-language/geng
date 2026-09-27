/* `harness/beam-prim-diff/gen.js`'s rows through `geng_prim.h`
 * (docs/m3-native.md §NA22; `beam-prim-diff`'s README is the method).
 *
 * `gen.js` is a transcription of the JavaScript the JS backend emits for each
 * primitive, run over edge values; this reads its table, applies the C
 * primitive of the same name to the decoded arguments and compares. It exits
 * 0 when every row of every primitive the kernel has agrees, and prints the
 * first twenty disagreements otherwise. A row for a primitive the kernel does
 * not have yet is counted and named, not failed: step 5 lands a group at a
 * time, as §BM19.5–§BM19.10 did.
 *
 * A primitive's C signature is its shapes, so a `UInt32` travels in an
 * `int32_t`; the table below says each argument's and each result's Geng type,
 * which is how a value is decoded into its storage and printed back.
 */

#define GENG_TRUE 0
#define GENG_FALSE 1

#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "geng_prim.h"

typedef enum { T_I32, T_U32, T_I64, T_U64, T_I8, T_U8, T_I16, T_U16, T_F64, T_F32, T_B } ty;

typedef union {
    int32_t i32;
    int64_t i64;
    int8_t i8;
    int16_t i16;
    double f64;
    float f32;
} val;

/* The union member each Geng type is stored in. */
#define F_I32 i32
#define F_U32 i32
#define F_B i32
#define F_I64 i64
#define F_U64 i64
#define F_I8 i8
#define F_U8 i8
#define F_I16 i16
#define F_U16 i16
#define F_F64 f64
#define F_F32 f32

/* Every primitive the kernel has, with its Geng types: X1(name, arg, result)
 * and X2(name, arg, arg, result). */
#define PRIMS(X1, X2) \
    X2(i32_add, I32, I32, I32) X2(i32_sub, I32, I32, I32) X2(i32_mul, I32, I32, I32) X1(i32_neg, I32, I32) \
    X2(i32_div, I32, I32, I32) X2(i32_rem, I32, I32, I32) X2(i32_eq, I32, I32, B) X2(i32_lt, I32, I32, B) \
    X2(i32_and, I32, I32, I32) X2(i32_or, I32, I32, I32) X2(i32_xor, I32, I32, I32) X1(i32_not, I32, I32) \
    X2(i32_shl, I32, I32, I32) X2(i32_shr, I32, I32, I32) X2(i32_ushr, I32, I32, I32) X1(i32_clz, I32, I32) \
    X2(i64_add, I64, I64, I64) X2(i64_sub, I64, I64, I64) X2(i64_mul, I64, I64, I64) X1(i64_neg, I64, I64) \
    X2(i64_div, I64, I64, I64) X2(i64_rem, I64, I64, I64) X2(i64_eq, I64, I64, B) X2(i64_lt, I64, I64, B) \
    X2(i64_and, I64, I64, I64) X2(i64_or, I64, I64, I64) X2(i64_xor, I64, I64, I64) X1(i64_not, I64, I64) \
    X2(i64_shl, I64, I32, I64) X2(i64_shr, I64, I32, I64) X2(i64_ushr, I64, I32, I64) \
    X2(u32_add, U32, U32, U32) X2(u32_sub, U32, U32, U32) X2(u32_mul, U32, U32, U32) X1(u32_neg, U32, U32) \
    X2(u32_div, U32, U32, U32) X2(u32_rem, U32, U32, U32) X2(u32_eq, U32, U32, B) X2(u32_lt, U32, U32, B) \
    X2(u32_and, U32, U32, U32) X2(u32_or, U32, U32, U32) X2(u32_xor, U32, U32, U32) X1(u32_not, U32, U32) \
    X2(u32_shl, U32, I32, U32) X2(u32_ushr, U32, I32, U32) \
    X2(u64_add, U64, U64, U64) X2(u64_sub, U64, U64, U64) X2(u64_mul, U64, U64, U64) X1(u64_neg, U64, U64) \
    X2(u64_div, U64, U64, U64) X2(u64_rem, U64, U64, U64) X2(u64_eq, U64, U64, B) X2(u64_lt, U64, U64, B) \
    X2(u64_and, U64, U64, U64) X2(u64_or, U64, U64, U64) X2(u64_xor, U64, U64, U64) X1(u64_not, U64, U64) \
    X2(u64_shl, U64, I32, U64) X2(u64_ushr, U64, I32, U64) \
    X2(f64_add, F64, F64, F64) X2(f64_sub, F64, F64, F64) X2(f64_mul, F64, F64, F64) X2(f64_div, F64, F64, F64) \
    X1(f64_neg, F64, F64) X1(f64_abs, F64, F64) X1(f64_sqrt, F64, F64) X1(f64_floor, F64, F64) \
    X1(f64_ceil, F64, F64) X1(f64_trunc, F64, F64) X2(f64_eq, F64, F64, B) X2(f64_lt, F64, F64, B) \
    X1(f64_isnan, F64, B) X1(f64_isinf, F64, B) \
    X2(f32_add, F32, F32, F32) X2(f32_sub, F32, F32, F32) X2(f32_mul, F32, F32, F32) X2(f32_div, F32, F32, F32) \
    X1(f32_neg, F32, F32) X1(f32_abs, F32, F32) X1(f32_sqrt, F32, F32) X1(f32_floor, F32, F32) \
    X1(f32_ceil, F32, F32) X1(f32_trunc, F32, F32) X2(f32_eq, F32, F32, B) X2(f32_lt, F32, F32, B) \
    X1(f32_isnan, F32, B) X1(f32_isinf, F32, B) \
    X1(i32_to_i64, I32, I64) X1(u32_to_i64, U32, I64) X1(u32_to_u64, U32, U64) X1(i64_to_i32, I64, I32) \
    X1(u64_to_u32, U64, U32) X1(i32_as_u32, I32, U32) X1(u32_as_i32, U32, I32) X1(i64_as_u64, I64, U64) \
    X1(u64_as_i64, U64, I64) X1(i32_to_f64, I32, F64) X1(i64_to_f64, I64, F64) X1(u64_to_f64, U64, F64) \
    X1(f64_to_i32_trunc, F64, I32) X1(f64_to_i64_trunc, F64, I64) X1(f32_to_f64, F32, F64) X1(f64_to_f32, F64, F32) \
    X1(f64_bits, F64, U64) X1(f64_from_bits, U64, F64) X1(f32_bits, F32, U32) X1(f32_from_bits, U32, F32) \
    X1(char_to_i32, I32, I32) X1(i32_to_char, I32, I32) \
    X1(i8_to_i32, I8, I32) X1(u8_to_i32, U8, I32) X1(i16_to_i32, I16, I32) X1(u16_to_i32, U16, I32) \
    X1(i32_to_i8, I32, I8) X1(i32_to_u8, I32, U8) X1(i32_to_i16, I32, I16) X1(i32_to_u16, I32, U16) \
    X1(f64_high_word, F64, I32) X1(f64_low_word, F64, I32) X2(f64_from_words, I32, I32, F64)

#define DEF1(n, A, R) static void call_##n(val *a, val *o) { o->F_##R = geng_prim_##n(a[0].F_##A); }
#define DEF2(n, A, B, R) static void call_##n(val *a, val *o) { o->F_##R = geng_prim_##n(a[0].F_##A, a[1].F_##B); }
PRIMS(DEF1, DEF2)

typedef struct {
    const char *name;
    int arity;
    ty args[2];
    ty result;
    void (*call)(val *, val *);
} entry;

#define ENT1(n, A, R) {#n, 1, {T_##A, T_I32}, T_##R, call_##n},
#define ENT2(n, A, B, R) {#n, 2, {T_##A, T_##B}, T_##R, call_##n},
static const entry table[] = {PRIMS(ENT1, ENT2)};
#define TABLE_SIZE (sizeof table / sizeof table[0])

/* The README's tags: `i` a decimal integer, `b1`/`b0` a Bool, `f` a double's
 * sixteen hex digits. A float is compared as bits, with NaN the one quiet
 * pattern, as gen.js writes it. */

static int decode(const char *text, ty t, val *out) {
    if (text[0] == 'i') {
        if (t == T_U64) {
            out->i64 = (int64_t) strtoull(text + 1, NULL, 10);
        } else {
            long long n = strtoll(text + 1, NULL, 10);
            switch (t) {
            case T_I64: out->i64 = (int64_t) n; break;
            case T_I8: case T_U8: out->i8 = (int8_t) (uint8_t) n; break;
            case T_I16: case T_U16: out->i16 = (int16_t) (uint16_t) n; break;
            default: out->i32 = (int32_t) (uint32_t) n; break;
            }
        }
        return 1;
    }
    if (text[0] == 'b') {
        out->i32 = text[1] == '1' ? GENG_TRUE : GENG_FALSE;
        return 1;
    }
    if (text[0] == 'f') {
        uint64_t bits = strtoull(text + 1, NULL, 16);
        double d;
        memcpy(&d, &bits, sizeof d);
        if (t == T_F32) out->f32 = (float) d; else out->f64 = d;
        return 1;
    }
    return 0;
}

static void encode(val v, ty t, char *out, size_t size) {
    switch (t) {
    case T_I32: snprintf(out, size, "i%" PRId32, v.i32); break;
    case T_U32: snprintf(out, size, "i%" PRIu32, (uint32_t) v.i32); break;
    case T_I64: snprintf(out, size, "i%" PRId64, v.i64); break;
    case T_U64: snprintf(out, size, "i%" PRIu64, (uint64_t) v.i64); break;
    case T_I8: snprintf(out, size, "i%d", (int) v.i8); break;
    case T_U8: snprintf(out, size, "i%u", (unsigned) (uint8_t) v.i8); break;
    case T_I16: snprintf(out, size, "i%d", (int) v.i16); break;
    case T_U16: snprintf(out, size, "i%u", (unsigned) (uint16_t) v.i16); break;
    case T_B: snprintf(out, size, "%s", v.i32 == GENG_TRUE ? "b1" : v.i32 == GENG_FALSE ? "b0" : "b?"); break;
    case T_F64:
    case T_F32: {
        double d = t == T_F32 ? (double) v.f32 : v.f64;
        uint64_t bits;
        memcpy(&bits, &d, sizeof bits);
        if (isnan(d)) bits = UINT64_C(0x7FF8000000000000);
        snprintf(out, size, "f%016" PRIx64, bits);
        break;
    }
    }
}

static const entry *find(const char *name) {
    for (size_t k = 0; k < TABLE_SIZE; k++) {
        if (strcmp(table[k].name, name) == 0) return &table[k];
    }
    return NULL;
}

#define SHOWN 20
#define MAX_MISSING 256

int main(int argc, char **argv) {
    if (argc != 2) {
        fprintf(stderr, "usage: check TABLE\n");
        return 2;
    }
    FILE *in = fopen(argv[1], "r");
    if (in == NULL) {
        perror(argv[1]);
        return 2;
    }
    static char line[1 << 16];
    long rows = 0, checked = 0, bad = 0;
    int seen[TABLE_SIZE] = {0};
    static char missing[MAX_MISSING][64];
    int nmissing = 0;
    while (fgets(line, sizeof line, in) != NULL) {
        line[strcspn(line, "\n")] = 0;
        if (line[0] == 0) continue;
        rows++;
        char *name = line;
        char *args = strchr(name, '\t');
        if (args == NULL) continue;
        *args++ = 0;
        char *want = strchr(args, '\t');
        if (want == NULL) continue;
        *want++ = 0;
        const entry *e = find(name);
        if (e == NULL) {
            int known = 0;
            for (int m = 0; m < nmissing; m++) known |= strcmp(missing[m], name) == 0;
            if (!known && nmissing < MAX_MISSING) snprintf(missing[nmissing++], sizeof missing[0], "%.63s", name);
            continue;
        }
        seen[e - table] = 1;
        val in_args[2];
        char copy[1 << 12];
        snprintf(copy, sizeof copy, "%s", args);
        char *part = strtok(copy, "|");
        int k = 0;
        while (part != NULL && k < e->arity) {
            decode(part, e->args[k], &in_args[k]);
            k++;
            part = strtok(NULL, "|");
        }
        val got;
        e->call(in_args, &got);
        char text[64];
        encode(got, e->result, text, sizeof text);
        checked++;
        if (strcmp(text, want) != 0) {
            if (bad < SHOWN) printf("  %s(%s): the JavaScript answers %s, geng_prim %s\n", name, args, want, text);
            bad++;
        }
    }
    int covered = 0;
    for (size_t k = 0; k < TABLE_SIZE; k++) covered += seen[k];
    printf("%ld rows over %d primitives: %ld disagreed\n", checked, covered, bad);
    if (covered != (int) TABLE_SIZE) {
        printf("  %d primitives in the kernel have no rows\n", (int) TABLE_SIZE - covered);
        bad++;
    }
    printf("%ld rows of %d primitives not in the kernel yet:", rows - checked, nmissing);
    for (int m = 0; m < nmissing; m++) printf(" %s", missing[m]);
    printf("\n");
    return bad ? 1 : 0;
}
