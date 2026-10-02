/* The scheduler: §E18 on one thread (D495), `docs/m3-native.md` §NA24.
 *
 * A transcription of the JavaScript backend's (`taskHelpers` in
 * `Generate/CoreJS/Prim.hs`), which is the working reference §E18 names and
 * which `geng_rt.erl` follows on the BEAM. What JavaScript writes as a closure
 * is here a function and the environment it captured, and three things
 * JavaScript has for free are built:
 *
 *   - **Values of every shape.** A task's value is a slot (D507); a Geng
 *     closure is called through the adapter the program generated for the
 *     shapes at the call site, so nothing here dispatches on a shape to call.
 *   - **The event loop.** When the run queue is empty the loop waits in
 *     poll(2) on every descriptor a row waits on, until one is ready or the
 *     earliest timer on its heap is due, and hands on what happened (D527).
 *     When there is no timer and no descriptor either and `main` is still
 *     waiting, nothing can wake it: that is the stall, reported as JavaScript
 *     reports it, and exit 1 (D263).
 *   - **Tail calls.** None are needed: `step` is a loop over a process's own
 *     stack, which is what makes a deep `andThen` chain cost no C stack.
 *
 * The comments that say *why* are JavaScript's, where they explain a rule of
 * §E18 rather than a line of this file, and are not repeated here: read the
 * two side by side.
 */

#define _GNU_SOURCE

#include "geng.h"

#include <errno.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

/* ---- NODES ----------------------------------------------------------------- */

enum { T_SUCCEED = 0, T_FAIL = 1, T_BINDING = 2, T_AND_THEN = 3, T_ON_ERROR = 4, T_BRACKET = 5, T_CONTEXT = 7, T_WITH = 8 };
enum { F_SUCCEED = 0, F_FAIL = 1, F_RELEASE = 6, F_RESTORE = 7 };

/* A continuation: a Geng closure called through its adapter, or one of the
 * scheduler's own. */
typedef struct geng_cont {
    geng_task *(*fn)(void *env, geng_slot value);
    void *env;
    void *closure;
    geng_adapter *adapter;
} geng_cont;

typedef struct geng_thunk {
    geng_task *(*fn)(void *env);
    void *env;
} geng_thunk;

typedef struct geng_source geng_source;

struct geng_task {
    int32_t tag;
    geng_slot value;
    geng_cont cont;
    geng_task *task;
    geng_run_fn run;
    void *env;
    geng_thunk release;
    void *context;
    /* A source's answer, which a kill before it is read hands back (D377),
     * and the event it holds. */
    geng_source *give_back;
    geng_slot given;
};

typedef struct geng_frame {
    int32_t tag;
    geng_cont cont;
    geng_thunk release;
    void *context;
    struct geng_frame *rest;
} geng_frame;

struct geng_process {
    int64_t id;
    geng_task *root;
    geng_frame *stack;
    geng_wait *wait;
    geng_cancel cancel;
    void *context;
};

struct geng_wait {
    geng_process *process;
};

static geng_task *node(int32_t tag) {
    geng_task *it = geng_alloc(sizeof *it, GENG_HEADER_ANY(sizeof *it));
    memset(it, 0, sizeof *it);
    it->tag = tag;
    return it;
}

geng_task *geng_task_succeed(geng_slot value) {
    geng_task *it = node(T_SUCCEED);
    it->value = value;
    return it;
}

geng_task *geng_task_fail(geng_slot error) {
    geng_task *it = node(T_FAIL);
    it->value = error;
    return it;
}

geng_task *geng_task_binding(geng_run_fn run, void *env) {
    geng_task *it = node(T_BINDING);
    it->run = run;
    it->env = env;
    return it;
}

static geng_task *then(int32_t tag, geng_cont cont, geng_task *task) {
    geng_task *it = node(tag);
    it->cont = cont;
    it->task = task;
    return it;
}

static geng_cont geng_cont_of(void *closure, geng_adapter *adapter) {
    return (geng_cont) {.closure = closure, .adapter = adapter};
}

static geng_cont c_cont(geng_task *(*fn)(void *, geng_slot), void *env) {
    return (geng_cont) {.fn = fn, .env = env};
}

geng_task *geng_task_and_then(void *closure, geng_adapter *adapter, geng_task *task) {
    return then(T_AND_THEN, geng_cont_of(closure, adapter), task);
}

geng_task *geng_task_on_error(void *closure, geng_adapter *adapter, geng_task *task) {
    return then(T_ON_ERROR, geng_cont_of(closure, adapter), task);
}

static geng_task *call(geng_cont *c, geng_slot value) {
    if (c->fn != NULL) return c->fn(c->env, value);
    return c->adapter->call(c->closure, &value).v.p;
}

/* ---- map, map2, bracket, context ------------------------------------------- */

typedef struct {
    void *closure;
    geng_adapter *adapter;
} geng_fn;

static geng_fn *fn_of(void *closure, geng_adapter *adapter) {
    geng_fn *it = geng_alloc(sizeof *it, GENG_HEADER_ANY(sizeof *it));
    it->closure = closure;
    it->adapter = adapter;
    return it;
}

static geng_task *map_step(void *env, geng_slot value) {
    geng_fn *f = env;
    return geng_task_succeed(f->adapter->call(f->closure, &value));
}

geng_task *geng_task_map(void *closure, geng_adapter *adapter, geng_task *task) {
    return then(T_AND_THEN, c_cont(map_step, fn_of(closure, adapter)), task);
}

static geng_task *scope(geng_task **tasks, int32_t n, int race, geng_shape shape, geng_fn *combine);

geng_task *geng_task_map2(void *closure, geng_adapter *adapter, geng_task *a, geng_task *b) {
    geng_task **both = geng_alloc(2 * sizeof *both, GENG_HEADER_ANY(2 * sizeof *both));
    both[0] = a;
    both[1] = b;
    return scope(both, 2, 0, GENG_P, fn_of(closure, adapter));
}

typedef struct {
    geng_fn release;
    geng_fn use;
    geng_slot resource;
} geng_bracket;

static geng_task *bracket_release(void *env) {
    geng_bracket *b = env;
    return b->release.adapter->call(b->release.closure, &b->resource).v.p;
}

static geng_task *bracket_acquired(void *env, geng_slot resource) {
    geng_bracket *b = geng_alloc(sizeof *b, GENG_HEADER_ANY(sizeof *b));
    *b = *(geng_bracket *) env;
    b->resource = resource;
    geng_task *it = node(T_BRACKET);
    it->release = (geng_thunk) {bracket_release, b};
    it->task = b->use.adapter->call(b->use.closure, &resource).v.p;
    return it;
}

geng_task *geng_task_bracket(geng_task *acquire, void *release, geng_adapter *release_adapter, void *use,
                             geng_adapter *use_adapter) {
    geng_bracket *b = geng_alloc(sizeof *b, GENG_HEADER_ANY(sizeof *b));
    b->release = (geng_fn) {release, release_adapter};
    b->use = (geng_fn) {use, use_adapter};
    return then(T_AND_THEN, c_cont(bracket_acquired, b), acquire);
}

geng_task *geng_task_context(void) { return node(T_CONTEXT); }

geng_task *geng_task_with_context(void *context, geng_task *task) {
    geng_task *it = node(T_WITH);
    it->context = context;
    it->task = task;
    return it;
}

/* Run one release handler, then carry on with the outcome that reached it. */
static geng_task *outcome_again(void *env, geng_slot ignored) {
    (void) ignored;
    return env;
}

static geng_task *releasing(geng_thunk release, geng_task *outcome) {
    return then(T_AND_THEN, c_cont(outcome_again, outcome), release.fn(release.env));
}

/* ---- in order: what a cancellation leaves to do ---------------------------- */

typedef struct {
    geng_thunk *items;
    int32_t count;
    int32_t capacity;
} geng_steps;

static void steps_push(geng_steps *s, geng_thunk t) {
    if (s->count == s->capacity) {
        int32_t capacity = s->capacity ? s->capacity * 2 : 4;
        geng_thunk *items = geng_alloc((size_t) capacity * sizeof *items, GENG_HEADER_ANY((size_t) capacity * sizeof *items));
        if (s->count) memcpy(items, s->items, (size_t) s->count * sizeof *items);
        s->items = items;
        s->capacity = capacity;
    }
    s->items[s->count++] = t;
}

static geng_task *run_thunk(void *env, geng_slot ignored) {
    (void) ignored;
    geng_thunk *t = env;
    return t->fn(t->env);
}

static geng_task *in_order(geng_steps *s) {
    if (s->count == 0) return NULL;
    geng_task *chain = s->items[0].fn(s->items[0].env);
    for (int32_t k = 1; k < s->count; k++) {
        geng_thunk *t = geng_alloc(sizeof *t, GENG_HEADER_ANY(sizeof *t));
        *t = s->items[k];
        chain = then(T_AND_THEN, c_cont(run_thunk, t), chain);
    }
    return chain;
}

static geng_task *always(void *env) { return env; }

/* ---- PROCESSES ------------------------------------------------------------- */

static int64_t guid;
static geng_process *current;
static void *empty_context;

static geng_process **queue;
static int32_t queued, queue_capacity;
static int working;

static void step(geng_process *p);

static void enqueue(geng_process *p) {
    if (queued == queue_capacity) {
        int32_t capacity = queue_capacity ? queue_capacity * 2 : 64;
        geng_process **grown = geng_alloc((size_t) capacity * sizeof *grown, GENG_HEADER_ANY((size_t) capacity * sizeof *grown));
        if (queued) memcpy(grown, queue, (size_t) queued * sizeof *grown);
        queue = grown;
        queue_capacity = capacity;
    }
    queue[queued++] = p;
    if (working) return;
    working = 1;
    while (queued > 0) {
        geng_process **active = queue;
        int32_t count = queued;
        queue = NULL;
        queued = 0;
        queue_capacity = 0;
        for (int32_t k = 0; k < count; k++) step(active[k]);
    }
    working = 0;
}

static geng_process *raw_spawn(geng_task *task) {
    geng_process *p = geng_alloc(sizeof *p, GENG_HEADER_ANY(sizeof *p));
    memset(p, 0, sizeof *p);
    p->id = guid++;
    p->root = task;
    p->context = current ? current->context : empty_context;
    enqueue(p);
    return p;
}

static void source_give_back(geng_source *source, geng_slot value);

/* What this cancellation has left to do, or NULL if it is finished. */
static geng_task *raw_kill(geng_process *p) {
    geng_steps steps = {0};
    if (p->root && p->root->give_back && !p->wait) {
        geng_source *source = p->root->give_back;
        p->root->give_back = NULL;
        source_give_back(source, p->root->given);
    }
    if (p->wait) {
        geng_cancel cancel = p->cancel;
        p->wait = NULL;
        p->cancel = (geng_cancel) {0};
        geng_task *pending = cancel.fn ? cancel.fn(cancel.env) : NULL;
        if (pending) steps_push(&steps, (geng_thunk) {always, pending});
    }
    for (geng_frame *f = p->stack; f; f = f->rest) {
        if (f->tag == F_RELEASE && f->release.fn) {
            steps_push(&steps, f->release);
            f->release.fn = NULL;
        }
    }
    p->root = NULL;
    return in_order(&steps);
}

void geng_succeed(geng_wait *wait, geng_slot value) { geng_answer(wait, geng_task_succeed(value)); }
void geng_fail(geng_wait *wait, geng_slot error) { geng_answer(wait, geng_task_fail(error)); }

void geng_answer(geng_wait *wait, geng_task *task) {
    geng_process *p = wait->process;
    if (p->wait != wait) return;
    p->wait = NULL;
    p->cancel = (geng_cancel) {0};
    p->root = task;
    enqueue(p);
}

static void step_in(geng_process *p) {
    while (p->root) {
        int32_t tag = p->root->tag;
        if (tag == T_SUCCEED || tag == T_FAIL) {
            if (p->root->give_back) p->root->give_back = NULL;
            int unwound = 0;
            while (p->stack && p->stack->tag != tag) {
                if (p->stack->tag == F_RELEASE) {
                    geng_thunk release = p->stack->release;
                    p->stack = p->stack->rest;
                    if (release.fn) {
                        p->root = releasing(release, p->root);
                        unwound = 1;
                        break;
                    }
                    continue;
                }
                if (p->stack->tag == F_RESTORE) p->context = p->stack->context;
                p->stack = p->stack->rest;
            }
            if (unwound) continue;
            if (!p->stack) return;
            geng_frame *f = p->stack;
            p->stack = f->rest;
            p->root = call(&f->cont, p->root->value);
        } else if (tag == T_BINDING) {
            geng_wait *wait = geng_alloc(sizeof *wait, GENG_HEADER_ANY(sizeof *wait));
            wait->process = p;
            p->wait = wait;
            p->cancel = (geng_cancel) {0};
            geng_cancel cancel = p->root->run(p->root->env, wait);
            if (p->wait == wait) p->cancel = cancel;
            return;
        } else if (tag == T_BRACKET) {
            geng_frame *f = geng_alloc(sizeof *f, GENG_HEADER_ANY(sizeof *f));
            memset(f, 0, sizeof *f);
            f->tag = F_RELEASE;
            f->release = p->root->release;
            f->rest = p->stack;
            p->stack = f;
            p->root = p->root->task;
        } else if (tag == T_CONTEXT) {
            p->root = geng_task_succeed(geng_slot_P(p->context));
        } else if (tag == T_WITH) {
            geng_frame *f = geng_alloc(sizeof *f, GENG_HEADER_ANY(sizeof *f));
            memset(f, 0, sizeof *f);
            f->tag = F_RESTORE;
            f->context = p->context;
            f->rest = p->stack;
            p->stack = f;
            p->context = p->root->context;
            p->root = p->root->task;
        } else {
            geng_frame *f = geng_alloc(sizeof *f, GENG_HEADER_ANY(sizeof *f));
            memset(f, 0, sizeof *f);
            f->tag = tag == T_AND_THEN ? F_SUCCEED : F_FAIL;
            f->cont = p->root->cont;
            f->rest = p->stack;
            p->stack = f;
            p->root = p->root->task;
        }
    }
}

static void step(geng_process *p) {
    geng_process *outer = current;
    current = p;
    step_in(p);
    current = outer;
}

/* ---- spawn and kill -------------------------------------------------------- */

static geng_cancel spawn_run(void *env, geng_wait *wait) {
    geng_answer(wait, geng_task_succeed(geng_slot_P(raw_spawn(env))));
    return (geng_cancel) {0};
}

geng_task *geng_task_spawn(geng_task *task) { return geng_task_binding(spawn_run, task); }

static geng_task *answer_unit(void *env, geng_slot ignored) {
    (void) ignored;
    geng_answer(env, geng_task_succeed(geng_slot_U(0)));
    return geng_task_succeed(geng_slot_U(0));
}

static geng_cancel kill_run(void *env, geng_wait *wait) {
    geng_task *pending = raw_kill(env);
    if (!pending) {
        geng_answer(wait, geng_task_succeed(geng_slot_U(0)));
    } else {
        raw_spawn(then(T_AND_THEN, c_cont(answer_unit, wait), pending));
    }
    return (geng_cancel) {0};
}

geng_task *geng_task_kill(geng_process *process) { return geng_task_binding(kill_run, process); }

/* ---- SCOPES: concurrent, race, map2 ---------------------------------------- */

typedef struct {
    geng_task **tasks;
    int32_t n;
    int race;
    geng_shape shape;
    geng_fn *combine;
} geng_scope_def;

typedef struct {
    geng_scope_def *def;
    geng_wait *wait;
    geng_process **procs;
    geng_slot *results;
    int32_t count;
    int settled;
    int abandoned;
} geng_scope;

typedef struct {
    geng_scope *scope;
    int32_t index;
} geng_child;

static geng_task *cancel_all(geng_scope *s) {
    geng_steps steps = {0};
    for (int32_t k = 0; k < s->def->n; k++) {
        if (s->procs[k] == NULL) continue;
        geng_task *pending = raw_kill(s->procs[k]);
        if (pending) steps_push(&steps, (geng_thunk) {always, pending});
    }
    return in_order(&steps);
}

typedef struct {
    geng_scope *scope;
    geng_task *outcome;
} geng_settling;

static geng_task *settled_after(void *env, geng_slot ignored) {
    (void) ignored;
    geng_settling *s = env;
    if (!s->scope->abandoned) geng_answer(s->scope->wait, s->outcome);
    return geng_task_succeed(geng_slot_U(0));
}

static void settle(geng_scope *s, geng_task *outcome) {
    if (s->settled || s->abandoned) return;
    s->settled = 1;
    geng_task *pending = cancel_all(s);
    if (!pending) {
        geng_answer(s->wait, outcome);
        return;
    }
    geng_settling *later = geng_alloc(sizeof *later, GENG_HEADER_ANY(sizeof *later));
    later->scope = s;
    later->outcome = outcome;
    raw_spawn(then(T_AND_THEN, c_cont(settled_after, later), pending));
}

/* What the scope answers once every child has succeeded. */
static geng_task *all_done(geng_scope *s) {
    geng_scope_def *d = s->def;
    if (d->combine) return geng_task_succeed(d->combine->adapter->call(d->combine->closure, s->results));
    static const size_t sizes[] = {1, 2, 4, 8, 4, 8, sizeof(geng_unit), sizeof(void *)};
    geng_array *out = geng_array_alloc(d->n, sizes[d->shape], d->shape != GENG_P);
    for (int32_t k = 0; k < d->n; k++) {
        char *at = GENG_ITEMS(out) + (size_t) k * sizes[d->shape];
        geng_slot v = s->results[k];
        switch (d->shape) {
        case GENG_I1: *(int8_t *) at = geng_get_I1(v); break;
        case GENG_I2: *(int16_t *) at = geng_get_I2(v); break;
        case GENG_I4: *(int32_t *) at = geng_get_I4(v); break;
        case GENG_I8: *(int64_t *) at = geng_get_I8(v); break;
        case GENG_F4: *(float *) at = geng_get_F4(v); break;
        case GENG_F8: *(double *) at = geng_get_F8(v); break;
        case GENG_U: *(geng_unit *) at = 0; break;
        case GENG_P: *(void **) at = geng_get_P(v); break;
        }
    }
    return geng_task_succeed(geng_slot_P(out));
}

static geng_task *child_succeeded(void *env, geng_slot value) {
    geng_child *c = env;
    geng_scope *s = c->scope;
    if (s->def->race) {
        settle(s, geng_task_succeed(value));
    } else {
        s->results[c->index] = value;
        if (++s->count == s->def->n) settle(s, all_done(s));
    }
    return geng_task_succeed(geng_slot_U(0));
}

static geng_task *child_failed(void *env, geng_slot error) {
    settle(env, geng_task_fail(error));
    return geng_task_succeed(geng_slot_U(0));
}

static geng_task *scope_cancel(void *env) {
    geng_scope *s = env;
    s->abandoned = 1;
    return cancel_all(s);
}

static geng_cancel scope_run(void *env, geng_wait *wait) {
    geng_scope_def *d = env;
    geng_scope *s = geng_alloc(sizeof *s, GENG_HEADER_ANY(sizeof *s));
    memset(s, 0, sizeof *s);
    s->def = d;
    s->wait = wait;
    s->procs = geng_alloc((size_t) d->n * sizeof *s->procs, GENG_HEADER_ANY((size_t) d->n * sizeof *s->procs));
    memset(s->procs, 0, (size_t) d->n * sizeof *s->procs);
    s->results = geng_alloc((size_t) d->n * sizeof *s->results, GENG_HEADER_ANY((size_t) d->n * sizeof *s->results));
    for (int32_t k = 0; k < d->n; k++) {
        geng_child *c = geng_alloc(sizeof *c, GENG_HEADER_ANY(sizeof *c));
        c->scope = s;
        c->index = k;
        geng_task *success = then(T_AND_THEN, c_cont(child_succeeded, c), d->tasks[k]);
        s->procs[k] = raw_spawn(then(T_ON_ERROR, c_cont(child_failed, s), success));
    }
    return (geng_cancel) {scope_cancel, s};
}

static geng_task *scope(geng_task **tasks, int32_t n, int race, geng_shape shape, geng_fn *combine) {
    geng_scope_def *d = geng_alloc(sizeof *d, GENG_HEADER_ANY(sizeof *d));
    d->tasks = tasks;
    d->n = n;
    d->race = race;
    d->shape = shape;
    d->combine = combine;
    return geng_task_binding(scope_run, d);
}

geng_task *geng_task_concurrent(void *tasks, geng_shape shape) {
    geng_array *a = tasks;
    if (a->length == 0) {
        static const size_t sizes[] = {1, 2, 4, 8, 4, 8, sizeof(geng_unit), sizeof(void *)};
        return geng_task_succeed(geng_slot_P(geng_array_alloc(0, sizes[shape], shape != GENG_P)));
    }
    return scope((geng_task **) GENG_ITEMS(a), a->length, 0, shape, NULL);
}

geng_task *geng_task_race(geng_task *first, void *rest) {
    geng_array *a = rest;
    geng_task **all = geng_alloc((size_t) (a->length + 1) * sizeof *all, GENG_HEADER_ANY((size_t) (a->length + 1) * sizeof *all));
    all[0] = first;
    if (a->length) memcpy(all + 1, GENG_ITEMS(a), (size_t) a->length * sizeof *all);
    return scope(all, a->length + 1, 1, GENG_P, NULL);
}

/* ---- SOURCES (D71) --------------------------------------------------------- */

struct geng_source {
    geng_slot *queue;
    int32_t head, count, capacity;
    geng_wait *waiting;
    geng_shape waiting_shape;
    int closed;
};

static geng_cancel source_new_run(void *env, geng_wait *wait) {
    (void) env;
    geng_source *s = geng_alloc(sizeof *s, GENG_HEADER_ANY(sizeof *s));
    memset(s, 0, sizeof *s);
    geng_answer(wait, geng_task_succeed(geng_slot_P(s)));
    return (geng_cancel) {0};
}

geng_task *geng_source_new(void) { return geng_task_binding(source_new_run, NULL); }

static const size_t shape_sizes[] = {1, 2, 4, 8, 4, 8, sizeof(geng_unit), sizeof(void *)};

static geng_array *one_of(geng_slot value) {
    geng_array *out = geng_array_alloc(1, shape_sizes[value.shape], value.shape != GENG_P);
    char *at = GENG_ITEMS(out);
    switch (value.shape) {
    case GENG_I1: *(int8_t *) at = geng_get_I1(value); break;
    case GENG_I2: *(int16_t *) at = geng_get_I2(value); break;
    case GENG_I4: *(int32_t *) at = geng_get_I4(value); break;
    case GENG_I8: *(int64_t *) at = geng_get_I8(value); break;
    case GENG_F4: *(float *) at = geng_get_F4(value); break;
    case GENG_F8: *(double *) at = geng_get_F8(value); break;
    case GENG_U: *(geng_unit *) at = 0; break;
    default: *(void **) at = geng_get_P(value); break;
    }
    return out;
}

/* A reader's answer: an array of the one event, which can go back (D377). */
static geng_task *source_answer(geng_source *s, geng_slot value) {
    geng_task *it = geng_task_succeed(geng_slot_P(one_of(value)));
    it->give_back = s;
    it->given = value;
    return it;
}

static void source_push(geng_source *s, geng_slot value, int front) {
    if (s->count == s->capacity) {
        int32_t capacity = s->capacity ? s->capacity * 2 : 8;
        geng_slot *grown = geng_alloc((size_t) capacity * sizeof *grown, GENG_HEADER_ANY((size_t) capacity * sizeof *grown));
        for (int32_t k = 0; k < s->count; k++) grown[k] = s->queue[(s->head + k) % s->capacity];
        s->queue = grown;
        s->head = 0;
        s->capacity = capacity;
    }
    if (front) {
        s->head = (s->head + s->capacity - 1) % s->capacity;
        s->queue[s->head] = value;
    } else {
        s->queue[(s->head + s->count) % s->capacity] = value;
    }
    s->count++;
}

static void source_give_back(geng_source *s, geng_slot value) {
    if (s->waiting) {
        geng_wait *w = s->waiting;
        s->waiting = NULL;
        geng_answer(w, source_answer(s, value));
    } else {
        source_push(s, value, 1);
    }
}

typedef struct {
    geng_source *source;
    geng_shape shape;
} geng_next;

static geng_task *next_cancel(void *env) {
    ((geng_source *) env)->waiting = NULL;
    return NULL;
}

static geng_cancel next_run(void *env, geng_wait *wait) {
    geng_next *n = env;
    geng_source *s = n->source;
    if (s->count > 0) {
        geng_slot value = s->queue[s->head];
        s->head = (s->head + 1) % s->capacity;
        s->count--;
        geng_answer(wait, source_answer(s, value));
        return (geng_cancel) {0};
    }
    if (s->closed) {
        geng_answer(wait, geng_task_succeed(geng_slot_P(geng_array_alloc(0, shape_sizes[n->shape], n->shape != GENG_P))));
        return (geng_cancel) {0};
    }
    s->waiting = wait;
    s->waiting_shape = n->shape;
    return (geng_cancel) {next_cancel, s};
}

geng_task *geng_source_next(void *source, geng_shape shape) {
    geng_next *n = geng_alloc(sizeof *n, GENG_HEADER_ANY(sizeof *n));
    n->source = source;
    n->shape = shape;
    return geng_task_binding(next_run, n);
}

static void source_shut(geng_source *s) {
    s->closed = 1;
    if (s->waiting) {
        geng_wait *w = s->waiting;
        s->waiting = NULL;
        geng_answer(w, geng_task_succeed(geng_slot_P(geng_array_alloc(0, shape_sizes[s->waiting_shape], s->waiting_shape != GENG_P))));
    }
}

static geng_cancel close_run(void *env, geng_wait *wait) {
    source_shut(env);
    geng_answer(wait, geng_task_succeed(geng_slot_U(0)));
    return (geng_cancel) {0};
}

geng_task *geng_source_close(void *source) { return geng_task_binding(close_run, source); }

int geng_source_emit(void *source, geng_slot value) {
    geng_source *s = source;
    if (s->closed) return 0;
    if (s->waiting) {
        geng_wait *w = s->waiting;
        s->waiting = NULL;
        geng_answer(w, source_answer(s, value));
    } else {
        source_push(s, value, 0);
    }
    return 1;
}

/* ---- TIMERS (D495) --------------------------------------------------------- */

struct geng_timer {
    double deadline;
    int64_t order;
    void (*fire)(void *env);
    void *env;
    int cancelled;
};

static geng_timer **heap;
static int32_t heap_count, heap_capacity;
static int64_t timer_order;

double geng_now_monotonic(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (double) t.tv_sec * 1000.0 + (double) t.tv_nsec / 1e6;
}

int64_t geng_now_wall(void) {
    struct timespec t;
    clock_gettime(CLOCK_REALTIME, &t);
    return (int64_t) t.tv_sec * 1000 + t.tv_nsec / 1000000;
}

static int earlier(geng_timer *a, geng_timer *b) {
    return a->deadline < b->deadline || (a->deadline == b->deadline && a->order < b->order);
}

geng_timer *geng_timer_start(double delay, void (*fire)(void *env), void *env) {
    geng_timer *t = geng_alloc(sizeof *t, GENG_HEADER_ANY(sizeof *t));
    t->deadline = geng_now_monotonic() + (delay > 0 ? delay : 0);
    t->order = timer_order++;
    t->fire = fire;
    t->env = env;
    t->cancelled = 0;
    if (heap_count == heap_capacity) {
        int32_t capacity = heap_capacity ? heap_capacity * 2 : 16;
        geng_timer **grown = geng_alloc((size_t) capacity * sizeof *grown, GENG_HEADER_ANY((size_t) capacity * sizeof *grown));
        if (heap_count) memcpy(grown, heap, (size_t) heap_count * sizeof *grown);
        heap = grown;
        heap_capacity = capacity;
    }
    int32_t k = heap_count++;
    while (k > 0 && earlier(t, heap[(k - 1) / 2])) {
        heap[k] = heap[(k - 1) / 2];
        k = (k - 1) / 2;
    }
    heap[k] = t;
    return t;
}

void geng_timer_cancel(geng_timer *timer) { timer->cancelled = 1; }

static geng_timer *heap_pop(void) {
    geng_timer *top = heap[0];
    geng_timer *last = heap[--heap_count];
    int32_t k = 0;
    for (;;) {
        int32_t child = 2 * k + 1;
        if (child >= heap_count) break;
        if (child + 1 < heap_count && earlier(heap[child + 1], heap[child])) child++;
        if (!earlier(heap[child], last)) break;
        heap[k] = heap[child];
        k = child;
    }
    if (heap_count > 0) heap[k] = last;
    return top;
}

/* ---- DESCRIPTORS (D527) ---------------------------------------------------- */

/* A wait on a descriptor, as a timer is one on the clock: one-shot, answered
 * from the loop, and cancelled by marking it, since the loop drops a
 * cancelled one before it next polls. */
struct geng_io {
    int fd;
    short events;
    void (*ready)(void *env, short revents);
    void *env;
    int cancelled;
};

static geng_io **ios;
static int32_t io_count, io_capacity;
static struct pollfd *polled;
static geng_io **readied;
static int32_t polled_capacity;

geng_io *geng_io_wait(int fd, short events, void (*ready)(void *env, short revents), void *env) {
    geng_io *io = geng_alloc(sizeof *io, GENG_HEADER_ANY(sizeof *io));
    io->fd = fd;
    io->events = events;
    io->ready = ready;
    io->env = env;
    io->cancelled = 0;
    if (io_count == io_capacity) {
        int32_t capacity = io_capacity ? io_capacity * 2 : 16;
        geng_io **grown = geng_alloc((size_t) capacity * sizeof *grown, GENG_HEADER_ANY((size_t) capacity * sizeof *grown));
        if (io_count) memcpy(grown, ios, (size_t) io_count * sizeof *grown);
        ios = grown;
        io_capacity = capacity;
    }
    ios[io_count++] = io;
    return io;
}

void geng_io_cancel(geng_io *io) {
    io->cancelled = 1;
    io->ready = NULL;
}

static void io_prune(void) {
    int32_t kept = 0;
    for (int32_t k = 0; k < io_count; k++)
        if (!ios[k]->cancelled) ios[kept++] = ios[k];
    for (int32_t k = kept; k < io_count; k++) ios[k] = NULL;
    io_count = kept;
}

/* Wait in poll(2) for at most `wait` ms, or without a limit when it is
 * negative, and hand on every descriptor that is ready, in the order they were
 * waited on. A wait registered by a `ready` is polled next time round; one
 * cancelled by an earlier `ready` in the same round is not handed on. */
static void io_poll(double wait) {
    if (io_count > polled_capacity) {
        polled = geng_alloc_atomic((size_t) io_count * sizeof *polled, GENG_HEADER_RAW((size_t) io_count * sizeof *polled));
        readied = geng_alloc((size_t) io_count * sizeof *readied, GENG_HEADER_ANY((size_t) io_count * sizeof *readied));
        polled_capacity = io_count;
    }
    int32_t n = io_count;
    for (int32_t k = 0; k < n; k++) polled[k] = (struct pollfd) {.fd = ios[k]->fd, .events = ios[k]->events};
    struct timespec t, *limit = NULL;
    if (wait >= 0) {
        long long ns = (long long) (wait * 1e6);
        t = (struct timespec) {(time_t) (ns / 1000000000LL), (long) (ns % 1000000000LL)};
        limit = &t;
    }
    if (ppoll(polled, (nfds_t) n, limit, NULL) <= 0) return;
    int32_t count = 0;
    for (int32_t k = 0; k < n; k++)
        if (polled[k].revents) {
            readied[count] = ios[k];
            polled[count].revents = polled[k].revents;
            ios[k]->cancelled = 1;
            count++;
        }
    io_prune();
    for (int32_t k = 0; k < count; k++) {
        geng_io *io = readied[k];
        readied[k] = NULL;
        /* Marked above so that the loop drops it; a cancel since has taken
         * its `ready` away. */
        if (io->ready) {
            void (*ready)(void *, short) = io->ready;
            io->ready = NULL;
            ready(io->env, polled[k].revents);
        }
    }
}

/* ---- MAIN ------------------------------------------------------------------ */

static int main_done;
static int32_t exit_status;

void geng_set_exit_status(int32_t status) { exit_status = status; }

_Noreturn void geng_exit(int32_t status) {
    fflush(stdout);
    fflush(stderr);
    exit(status);
}

static geng_task *main_ended(void *env, geng_slot value) {
    (void) env;
    main_done = 1;
    return geng_task_succeed(value);
}

void geng_debug_log(void *tag, void *text) {
    (void) tag;
    geng_bytes *t = text;
    fflush(stdout);
    fwrite(t->data, 1, (size_t) t->length, stderr);
    fputc('\n', stderr);
}

static int program_argc;
static char **program_argv;

int geng_argc(void) { return program_argc; }
char **geng_argv(void) { return program_argv; }

int geng_run_main(int argc, char **argv, void *task) {
    program_argc = argc;
    program_argv = argv;
    empty_context = geng_array_alloc(0, sizeof(void *), 0);
    raw_spawn(then(T_AND_THEN, c_cont(main_ended, NULL), task));
    while (!main_done) {
        while (heap_count > 0 && heap[0]->cancelled) heap_pop();
        io_prune();
        if (heap_count == 0 && io_count == 0) {
            fflush(stdout);
            fprintf(stderr, "main cannot complete: it is waiting for an event that nothing still running can deliver\n");
            return 1;
        }
        double wait = heap_count > 0 ? heap[0]->deadline - geng_now_monotonic() : -1;
        if (io_count > 0) {
            io_poll(heap_count > 0 && wait < 0 ? 0 : wait);
        } else if (wait > 0) {
            struct timespec t = {(time_t) (wait / 1000.0), (long) (((long long) (wait * 1e6)) % 1000000000LL)};
            while (nanosleep(&t, &t) != 0 && errno == EINTR) {
            }
        }
        /* What a descriptor woke may have ended `main`, or cancelled the
         * timer, and the deadline is read again after the wait. */
        while (heap_count > 0 && heap[0]->cancelled) heap_pop();
        if (main_done || heap_count == 0 || heap[0]->deadline > geng_now_monotonic()) continue;
        geng_timer *due = heap_pop();
        due->fire(due->env);
    }
    fflush(stdout);
    fflush(stderr);
    return exit_status;
}
