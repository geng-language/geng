/* What the generated exports for bench/embed/lib's Main would be (ffi.md F5's
 * layer 1), written by hand: compiled in program.c's unit, where the Geng
 * functions are, each a job that embed_enter runs on the library's stack. */

#include "probe.h"

#ifdef GENG_LIBRARY
/* The runtime's geng_embed.c (embed.py's `runtime` mode), which has the
 * strings itself. */
#define embed_enter geng_embed_enter
#define embed_handle_new geng_embed_handle_new
#define embed_handle_get geng_embed_handle_get
#define embed_on_host geng_embed_on_host
enum { TYPE_STRING = GENG_HANDLE_STRING, TYPE_DICT_INT_INT = GENG_HANDLE_FIRST_GENERATED, TYPE_FN_I32_I32 };
#else
/* embed_rt.c's, in geng.c's unit. */
typedef void (*embed_job)(void *);
geng_status embed_enter(embed_job job, void *arg);
geng_handle embed_handle_new(void *value, uint32_t type);
geng_status embed_handle_get(geng_handle h, uint32_t type, void **out);
void embed_on_host(void (*job)(void *), void *arg);

enum { TYPE_DICT_INT_INT = 1, TYPE_STRING, TYPE_FN_I32_I32 };
#endif

#define I32_TO_I32(NAME, CALL)                                                          \
    typedef struct {                                                                    \
        int32_t n, out;                                                                 \
    } NAME##_args;                                                                      \
    static void NAME##_job(void *arg) {                                                 \
        NAME##_args *a = arg;                                                           \
        a->out = CALL;                                                                  \
    }                                                                                   \
    geng_status EMBED(NAME)(int32_t n, int32_t * out) {                                 \
        NAME##_args a = {n, 0};                                                         \
        geng_status s = embed_enter(NAME##_job, &a);                                    \
        if (s == GENG_OK) *out = a.out;                                                 \
        return s;                                                                       \
    }

I32_TO_I32(add1, g_app__Main__add1(NULL, a->n))
I32_TO_I32(fib, g_app__Main__fib(NULL, a->n))
I32_TO_I32(churn, g_app__Main__churn(NULL, a->n))
I32_TO_I32(check, g_app__Main__check(NULL, a->n))
I32_TO_I32(deep, g_app__Main__deep(NULL, a->n))
I32_TO_I32(deepAlloc, g_app__Main__deepAlloc(NULL, a->n, geng_bytes_new(0)))
I32_TO_I32(fromTable, g_app__Main__fromTable(NULL, a->n))

typedef struct {
    int32_t n;
    geng_handle out;
} build_args;

static void build_job(void *arg) {
    build_args *a = arg;
    a->out = embed_handle_new(g_app__Main__build(NULL, a->n), TYPE_DICT_INT_INT);
}

geng_status EMBED(build)(int32_t n, geng_handle *out) {
    build_args a = {n, 0};
    geng_status s = embed_enter(build_job, &a);
    if (s == GENG_OK) *out = a.out;
    return s;
}

typedef struct {
    geng_handle dict;
    int32_t k, out;
    geng_status status;
} lookup_args;

static void lookup_job(void *arg) {
    lookup_args *a = arg;
    void *dict;
    if ((a->status = embed_handle_get(a->dict, TYPE_DICT_INT_INT, &dict)) != GENG_OK) return;
    a->out = g_app__Main__lookup(NULL, dict, a->k);
}

geng_status EMBED(lookup)(geng_handle dict, int32_t k, int32_t *out) {
    lookup_args a = {dict, k, 0, GENG_OK};
    geng_status s = embed_enter(lookup_job, &a);
    if (s != GENG_OK) return s;
    if (a.status == GENG_OK) *out = a.out;
    return a.status;
}

/* STRINGS */

#ifndef GENG_LIBRARY

typedef struct {
    const uint8_t *bytes;
    size_t length;
    geng_handle out;
    geng_status status;
} from_utf8_args;

static void from_utf8_job(void *arg) {
    from_utf8_args *a = arg;
    geng_bytes *s = geng_bytes_new((int32_t) a->length);
    memcpy(s->data, a->bytes, a->length);
    /* A comparison answers Bool's tag, and True's is 0 (geng_prim.h). */
    if (geng_prim_str_utf8_valid(s) != GENG_TRUE) {
        a->status = GENG_BAD_UTF8;
        return;
    }
    a->out = embed_handle_new(s, TYPE_STRING);
}

geng_status EMBED(string_from_utf8)(const uint8_t *bytes, size_t length, geng_handle *out) {
    if (length > INT32_MAX) return GENG_BAD_UTF8;
    from_utf8_args a = {bytes, length, 0, GENG_OK};
    geng_status s = embed_enter(from_utf8_job, &a);
    if (s != GENG_OK) return s;
    if (a.status == GENG_OK) *out = a.out;
    return a.status;
}

typedef struct {
    geng_handle s;
    const uint8_t *bytes;
    size_t length;
    geng_status status;
} to_utf8_args;

static void to_utf8_job(void *arg) {
    to_utf8_args *a = arg;
    void *s;
    if ((a->status = embed_handle_get(a->s, TYPE_STRING, &s)) != GENG_OK) return;
    geng_bytes *b = s;
    a->bytes = b->data;
    a->length = (size_t) b->length;
}

geng_status EMBED(string_to_utf8)(geng_handle s, const uint8_t **bytes, size_t *length) {
    to_utf8_args a = {s, NULL, 0, GENG_OK};
    geng_status st = embed_enter(to_utf8_job, &a);
    if (st != GENG_OK) return st;
    if (a.status == GENG_OK) {
        *bytes = a.bytes;
        *length = a.length;
    }
    return a.status;
}
#endif

typedef struct {
    geng_handle name, out;
    geng_status status;
} greet_args;

static void greet_job(void *arg) {
    greet_args *a = arg;
    void *name;
    if ((a->status = embed_handle_get(a->name, TYPE_STRING, &name)) != GENG_OK) return;
    a->out = embed_handle_new(g_app__Main__greet(NULL, name), TYPE_STRING);
}

geng_status EMBED(greet)(geng_handle name, geng_handle *out) {
    greet_args a = {name, 0, GENG_OK};
    geng_status s = embed_enter(greet_job, &a);
    if (s != GENG_OK) return s;
    if (a.status == GENG_OK) *out = a.out;
    return a.status;
}

/* A HOST FUNCTION AS A GENG CLOSURE (F5's "one closure"): a closure of arity
 * one whose code calls the host's function with its context. It holds no
 * Geng pointer, so it is atomic. A host function that fails is a crash of
 * the call it was called from. */

typedef struct {
    geng_closure base;
    probe_i32_i32 f;
    void *ctx;
} host_fn;

static const geng_info host_fn_info = {1, NULL};

typedef struct {
    host_fn *h;
    int32_t arg, out;
    geng_status status;
} host_call;

static void host_call_job(void *arg) {
    host_call *c = arg;
    c->status = c->h->f(c->h->ctx, c->arg, &c->out);
}

static int32_t host_fn_code(void *self, int32_t arg) {
    host_call c = {self, arg, 0, GENG_OK};
    embed_on_host(host_call_job, &c);
    if (c.status != GENG_OK) geng_crash("a host function the call was handed failed");
    return c.out;
}

typedef struct {
    probe_i32_i32 f;
    void *ctx;
    geng_handle out;
} fn_args;

static void fn_job(void *arg) {
    fn_args *a = arg;
    host_fn *h = geng_alloc_atomic(sizeof *h, GENG_HEADER_RAW(sizeof *h));
    h->base.code = (geng_code) host_fn_code;
    h->base.info = &host_fn_info;
    h->f = a->f;
    h->ctx = a->ctx;
    a->out = embed_handle_new(h, TYPE_FN_I32_I32);
}

geng_status EMBED(fn_of_i32_i32)(probe_i32_i32 f, void *ctx, geng_handle *out) {
    fn_args a = {f, ctx, 0};
    geng_status s = embed_enter(fn_job, &a);
    if (s == GENG_OK) *out = a.out;
    return s;
}

typedef struct {
    geng_handle f;
    int32_t n, out;
    geng_status status;
} apply_args;

static void apply_job(void *arg) {
    apply_args *a = arg;
    void *f;
    if ((a->status = embed_handle_get(a->f, TYPE_FN_I32_I32, &f)) != GENG_OK) return;
    a->out = g_app__Main__applyTwice(NULL, f, a->n);
}

geng_status EMBED(applyTwice)(geng_handle f, int32_t n, int32_t *out) {
    apply_args a = {f, n, 0, GENG_OK};
    geng_status s = embed_enter(apply_job, &a);
    if (s != GENG_OK) return s;
    if (a.status == GENG_OK) *out = a.out;
    return a.status;
}
