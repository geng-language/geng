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
 *   - **The event loop.** When the run queue is empty the loop waits, in
 *     poll(2) on every descriptor a row waits on on Linux (D527) and on a
 *     completion port on Windows (D1075), until something happens or the
 *     earliest timer on its heap is due, and hands on what happened. The
 *     wait is the platform's (`geng_sys.h`); the timers and posts are here.
 *     When there is no timer and no descriptor either, but for quiet ones
 *     (D774), and `main` is still waiting, nothing can wake it: that is the stall, reported as JavaScript
 *     reports it, and exit 1 (D263).
 *   - **Tail calls.** None are needed: `step` is a loop over a process's own
 *     stack, which is what makes a deep `andThen` chain cost no C stack.
 *   - **Memory.** Every object here is precise and young like a Geng value
 *     (D565, m3-memory.md §MM14): each struct's header names its pointers, a
 *     `LAYOUT` table where it holds a slot, and every list is a `geng_array`,
 *     of slots where it holds values. Unlike a Geng value an object here is
 *     written for as long as it lives, so every write of a pointer into one
 *     made before the last allocation goes through `SET`, `SET_SLOT` or
 *     `SET_ITEM`, which pass the write barrier. An object a C local holds is
 *     pinned, and so young, but one only another object holds may have been
 *     promoted by any allocation, and the barrier asks rather than this file
 *     reasoning about which.
 *
 * The comments that say *why* are JavaScript's, where they explain a rule of
 * §E18 rather than a line of this file, and are not repeated here: read the
 * two side by side.
 */

#define _GNU_SOURCE

#include "geng.h"
#include "geng_sys.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* ---- MEMORY ---------------------------------------------------------------- */

/* A write into an object that may be old, and its barrier. */
#define SET(object, field, value)                                                                             \
    do {                                                                                                      \
        (object)->field = (value);                                                                            \
        geng_write_barrier((object), &(object)->field, (object)->field);                                      \
    } while (0)

#define SET_SLOT(object, field, value)                                                                        \
    do {                                                                                                      \
        (object)->field = (value);                                                                            \
        geng_write_barrier_slot((object), &(object)->field);                                                  \
    } while (0)

/* Item `k` of a `geng_array` of pointers, and of slots. */
#define ITEMS(T, array) ((T *) GENG_ITEMS(array))
#define SET_ITEM(array, k, value)                                                                             \
    do {                                                                                                      \
        void **item_ = ITEMS(void *, array) + (k);                                                            \
        *item_ = (value);                                                                                     \
        geng_write_barrier((array), item_, *item_);                                                           \
    } while (0)
#define SET_SLOT_ITEM(array, k, value)                                                                        \
    do {                                                                                                      \
        geng_slot *item_ = ITEMS(geng_slot, array) + (k);                                                     \
        *item_ = (value);                                                                                     \
        geng_write_barrier_slot((array), item_);                                                              \
    } while (0)

static geng_array *pointers_alloc(int32_t length) { return geng_array_alloc(length, sizeof(void *), 0); }

/* A struct of words some of which are pointers. */
#define WORDS1(T, a) (GENG_HEADER_WORDS(T) | GENG_HEADER_POINTER(T, a))
#define WORDS2(T, a, b) (WORDS1(T, a) | GENG_HEADER_POINTER(T, b))
#define WORDS3(T, a, b, c) (WORDS2(T, a, b) | GENG_HEADER_POINTER(T, c))
#define WORDS4(T, a, b, c, d) (WORDS3(T, a, b, c) | GENG_HEADER_POINTER(T, d))

/* ---- NODES ----------------------------------------------------------------- */

enum { A_READ = 1, A_CARRIED = 2 };
enum { T_SUCCEED = 0, T_FAIL = 1, T_BINDING = 2, T_AND_THEN = 3, T_ON_ERROR = 4, T_BRACKET = 5, T_CONTEXT = 7, T_WITH = 8 };
enum { F_SUCCEED = 0, F_FAIL = 1, F_ACQUIRING = 5, F_RELEASE = 6, F_RESTORE = 7, F_RELEASING = 9, F_RELEASED = 10 };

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

/* A task node is its tag and the fields that tag uses, each tag its own
 * struct beginning with this one (D611, m3-sweep.md §SW19): one struct for
 * every tag was 128 bytes, which a `succeed` paid as an `andThen` did.
 * `answer` is set on a `succeed` that is a source's answer. */
struct geng_task {
    int32_t tag;
    int32_t answer;
};

/* `succeed` and `fail`. */
typedef struct {
    geng_task t;
    geng_slot value;
} geng_task_settled;

/* An answer a kill before it is read hands back (D377, D1045): a source's
 * event goes back to its source, and a row's (`geng_succeed_giving_back`)
 * to `give_back`, with `env` and what it gave. The node's `answer` is
 * A_READ for a reader's own answer and A_CARRIED for a race's that carries
 * one on (Dnene122), and 0 once it is stepped. */
typedef struct {
    geng_task_settled settled;
    void (*give_back)(void *env, geng_slot given);
    void *env;
    geng_slot given;
} geng_task_answer;

typedef struct {
    geng_task t;
    geng_run_fn run;
    void *env;
} geng_task_bound;

/* `andThen` and `onError`, and so `map`. The inner task is the word after
 * the tag in every node that has one, which `INNER` reads. */
typedef struct {
    geng_task t;
    geng_task *task;
    geng_cont cont;
} geng_task_then;

/* `task` acquires, and `bracket` is a `geng_bracket`: what releases and what
 * uses what it acquires. */
typedef struct {
    geng_task t;
    geng_task *task;
    void *bracket;
} geng_task_bracketed;

typedef struct {
    geng_task t;
    geng_task *task;
    void *context;
} geng_task_with;

typedef struct geng_ending {
    geng_wait *wait;
    struct geng_ending *next;
} geng_ending;

#define VALUE(x) (((geng_task_settled *) (x))->value)
#define INNER(x) (((geng_task_then *) (x))->task)

/* `context` is what an F_RESTORE puts back, and an F_ACQUIRING's `bracket`.
 *
 * An F_RELEASING is a release handler running (Dnene252): `cont.env` is the
 * outcome the process goes on with, `context` its context, and `release.env`
 * the kills waiting for the handler's end, a list of `geng_ending`. It is an
 * F_RELEASED from then on. */
typedef struct geng_frame {
    int32_t tag;
    geng_cont cont;
    geng_thunk release;
    void *context;
    struct geng_frame *rest;
} geng_frame;

/* `held` is the reader's answer this process last stepped, until it next
 * waits, which a race it answers carries on; `race` is the race this process
 * is a branch of, which a reader's answer it steps commits (Dnene122). */
struct geng_process {
    int64_t id;
    geng_task *root;
    geng_frame *stack;
    geng_wait *wait;
    geng_cancel cancel;
    void *context;
    geng_task_answer *held;
    struct geng_scope *race;
};

struct geng_wait {
    geng_process *process;
};

/* A continuation's `fn`, a thunk's and a cancel's are code, and an adapter is
 * the program's static data, which a header may name or not; they are named,
 * so that nothing here depends on where the program puts an adapter. */
static _Alignas(8) const uint32_t settled_layout[] = {
    sizeof(geng_task_settled),
    1,
    GENG_LAYOUT_SLOT(geng_task_settled, value),
};
static _Alignas(8) const uint32_t answer_layout[] = {
    sizeof(geng_task_answer),
    3,
    GENG_LAYOUT_SLOT(geng_task_answer, settled.value),
    offsetof(geng_task_answer, env),
    GENG_LAYOUT_SLOT(geng_task_answer, given),
};
#define H_SETTLED GENG_HEADER_LAYOUT(settled_layout)
#define H_ANSWER GENG_HEADER_LAYOUT(answer_layout)
#define H_BOUND WORDS1(geng_task_bound, env)
#define H_THEN WORDS4(geng_task_then, task, cont.env, cont.closure, cont.adapter)
#define H_BRACKETED WORDS2(geng_task_bracketed, task, bracket)
#define H_WITH WORDS2(geng_task_with, task, context)
#define H_CONTEXT GENG_HEADER_WORDS(geng_task)
#define H_FRAME                                                                                               \
    (WORDS4(geng_frame, cont.env, cont.closure, cont.adapter, release.env) | GENG_HEADER_POINTER(geng_frame, context) | \
     GENG_HEADER_POINTER(geng_frame, rest))
#define H_PROCESS                                                                                             \
    (WORDS4(geng_process, root, stack, wait, cancel.env) | GENG_HEADER_POINTER(geng_process, context) |      \
     GENG_HEADER_POINTER(geng_process, held) | GENG_HEADER_POINTER(geng_process, race))
#define H_WAIT WORDS1(geng_wait, process)

static void set_cancel(geng_process *p, geng_cancel cancel) {
    p->cancel = cancel;
    geng_write_barrier(p, &p->cancel.env, p->cancel.env);
}

static void *node(int32_t tag, size_t size, geng_header h) {
    geng_task *it = geng_alloc(size, h);
    memset(it, 0, size);
    it->tag = tag;
    return it;
}

geng_task *geng_task_succeed(geng_slot value) {
    geng_task_settled *it = node(T_SUCCEED, sizeof *it, H_SETTLED);
    it->value = value;
    return &it->t;
}

geng_task *geng_task_fail(geng_slot error) {
    geng_task_settled *it = node(T_FAIL, sizeof *it, H_SETTLED);
    it->value = error;
    return &it->t;
}

geng_task *geng_task_binding(geng_run_fn run, void *env) {
    geng_task_bound *it = node(T_BINDING, sizeof *it, H_BOUND);
    it->run = run;
    it->env = env;
    return &it->t;
}

static geng_task *then(int32_t tag, geng_cont cont, geng_task *task) {
    geng_task_then *it = node(tag, sizeof *it, H_THEN);
    it->cont = cont;
    it->task = task;
    return &it->t;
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
    geng_fn *it = geng_alloc(sizeof *it, WORDS2(geng_fn, closure, adapter));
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

static geng_task *scope(geng_array *tasks, int race, geng_shape shape, geng_fn *combine);

/* `map2` with one argument settled (D606, `docs/m3-sweep.md` §SW15): the
 * function, the settled value, and which side it was. */
typedef struct {
    geng_fn *f;
    geng_slot settled;
    int32_t first;
} geng_map2_half;

static _Alignas(8) const uint32_t map2_half_layout[] = {
    sizeof(geng_map2_half),
    2,
    offsetof(geng_map2_half, f),
    GENG_LAYOUT_SLOT(geng_map2_half, settled),
};

static geng_task *map2_half_step(void *env, geng_slot value) {
    geng_map2_half *h = env;
    geng_slot both[2];
    both[h->first ? 0 : 1] = h->settled;
    both[h->first ? 1 : 0] = value;
    return geng_task_succeed(h->f->adapter->call(h->f->closure, both));
}

static geng_task *map2_half(void *closure, geng_adapter *adapter, geng_slot settled, int32_t first, geng_task *other) {
    geng_fn *f = fn_of(closure, adapter);
    geng_map2_half *h = geng_alloc(sizeof *h, GENG_HEADER_LAYOUT(map2_half_layout));
    h->f = f;
    h->settled = settled;
    h->first = first;
    return then(T_AND_THEN, c_cont(map2_half_step, h), other);
}

geng_task *geng_task_map2(void *closure, geng_adapter *adapter, geng_task *a, geng_task *b) {
    if (a->tag == T_SUCCEED) return map2_half(closure, adapter, VALUE(a), 1, b);
    if (a->tag == T_FAIL) return a;
    if (b->tag == T_SUCCEED) return map2_half(closure, adapter, VALUE(b), 0, a);
    geng_array *both = pointers_alloc(2);
    ITEMS(geng_task *, both)[0] = a;
    ITEMS(geng_task *, both)[1] = b;
    return scope(both, 0, GENG_P, fn_of(closure, adapter));
}

typedef struct {
    geng_fn release;
    geng_fn use;
    geng_slot resource;
} geng_bracket;

static _Alignas(8) const uint32_t bracket_layout[] = {
    sizeof(geng_bracket),
    5,
    offsetof(geng_bracket, release.closure),
    offsetof(geng_bracket, release.adapter),
    offsetof(geng_bracket, use.closure),
    offsetof(geng_bracket, use.adapter),
    GENG_LAYOUT_SLOT(geng_bracket, resource),
};

static geng_task *bracket_release(void *env) {
    geng_bracket *b = env;
    return b->release.adapter->call(b->release.closure, &b->resource).v.p;
}

/* What releases `resource`, which `bracket`'s acquisition answered. */
static geng_thunk releasing_resource(void *bracket, geng_slot resource) {
    geng_bracket *b = geng_alloc(sizeof *b, GENG_HEADER_LAYOUT(bracket_layout));
    *b = *(geng_bracket *) bracket;
    b->resource = resource;
    return (geng_thunk) {bracket_release, b};
}

static geng_task *bracket_use(void *bracket, geng_slot resource) {
    geng_bracket *b = bracket;
    return b->use.adapter->call(b->use.closure, &resource).v.p;
}

geng_task *geng_task_bracket(geng_task *acquire, void *release, geng_adapter *release_adapter, void *use,
                             geng_adapter *use_adapter) {
    geng_bracket *b = geng_alloc(sizeof *b, GENG_HEADER_LAYOUT(bracket_layout));
    b->release = (geng_fn) {release, release_adapter};
    b->use = (geng_fn) {use, use_adapter};
    b->resource = geng_slot_U(0);
    geng_task_bracketed *it = node(T_BRACKET, sizeof *it, H_BRACKETED);
    it->bracket = b;
    it->task = acquire;
    return &it->t;
}

geng_task *geng_task_context(void) { return node(T_CONTEXT, sizeof(geng_task), H_CONTEXT); }

geng_task *geng_task_with_context(void *context, geng_task *task) {
    geng_task_with *it = node(T_WITH, sizeof *it, H_WITH);
    it->context = context;
    it->task = task;
    return &it->t;
}

/* ---- in order: what a cancellation leaves to do ---------------------------- */

/* On the C stack: the steps, each a thunk of its own, in an array of them. */
typedef struct {
    geng_array *items;
    int32_t count;
} geng_steps;

static void steps_push(geng_steps *s, geng_thunk t) {
    geng_thunk *box = geng_alloc(sizeof *box, WORDS1(geng_thunk, env));
    *box = t;
    if (s->items == NULL || s->count == s->items->length) {
        geng_array *items = pointers_alloc(s->items ? s->items->length * 2 : 4);
        if (s->count) memcpy(GENG_ITEMS(items), GENG_ITEMS(s->items), (size_t) s->count * sizeof(void *));
        s->items = items;
    }
    SET_ITEM(s->items, s->count, box);
    s->count++;
}

static geng_task *run_thunk(void *env, geng_slot ignored) {
    (void) ignored;
    geng_thunk *t = env;
    return t->fn(t->env);
}

static geng_task *in_order(geng_steps *s) {
    if (s->count == 0) return NULL;
    geng_thunk *first = ITEMS(geng_thunk *, s->items)[0];
    geng_task *chain = first->fn(first->env);
    for (int32_t k = 1; k < s->count; k++) chain = then(T_AND_THEN, c_cont(run_thunk, ITEMS(geng_thunk *, s->items)[k]), chain);
    return chain;
}

static geng_task *always(void *env) { return env; }

/* ---- PROCESSES ------------------------------------------------------------- */

static int64_t guid;
static geng_process *current;
static void *empty_context;

/* The run queue, an array of processes whose length is its capacity. */
static geng_array *queue;
static int32_t queued;
static int working;

static void step(geng_process *p);
static void commit(struct geng_scope *s, geng_process *winner);

static void enqueue(geng_process *p) {
    if (queue == NULL || queued == queue->length) {
        geng_array *grown = pointers_alloc(queue ? queue->length * 2 : 64);
        if (queued) memcpy(GENG_ITEMS(grown), GENG_ITEMS(queue), (size_t) queued * sizeof(void *));
        queue = grown;
    }
    SET_ITEM(queue, queued, p);
    queued++;
    if (working) return;
    working = 1;
    while (queued > 0) {
        geng_array *active = queue;
        int32_t count = queued;
        queue = NULL;
        queued = 0;
        for (int32_t k = 0; k < count; k++) step(ITEMS(geng_process *, active)[k]);
    }
    working = 0;
}

static geng_frame *frame_on(int32_t tag, geng_frame *rest) {
    geng_frame *f = geng_alloc(sizeof *f, H_FRAME);
    memset(f, 0, sizeof *f);
    f->tag = tag;
    f->rest = rest;
    return f;
}

static geng_process *raw_spawn(geng_task *task) {
    geng_process *p = geng_alloc(sizeof *p, H_PROCESS);
    memset(p, 0, sizeof *p);
    p->id = guid++;
    p->root = task;
    p->context = current ? current->context : empty_context;
    enqueue(p);
    return p;
}

/* A process answered and not stepped since may have acquired what a `bracket`
 * is to release (Dnene251, `docs/m1b-bracket.md` §E19). If it is acquiring,
 * this runs what is pure between the answer and the resource, and adds the
 * resource's release to the steps. A wait is not begun: what needs one had not
 * acquired. The release handlers it passes are innermost, so they go first. */
static void acquired(geng_task *root, geng_frame *stack, void *context, geng_steps *steps) {
    int32_t acquiring = 0;
    for (geng_frame *f = stack; f; f = f->rest) acquiring += f->tag == F_ACQUIRING;
    while (acquiring > 0) {
        int32_t tag = root->tag;
        if (tag == T_SUCCEED || tag == T_FAIL) {
            geng_frame *f = stack;
            stack = f->rest;
            if (f->tag == tag) {
                root = call(&f->cont, VALUE(root));
            } else if (f->tag == F_ACQUIRING) {
                if (tag == T_SUCCEED) {
                    steps_push(steps, releasing_resource(f->context, VALUE(root)));
                    return;
                }
                acquiring--;
            } else if (f->tag == F_RELEASE && f->release.fn) {
                steps_push(steps, f->release);
                f->release.fn = NULL;
            } else if (f->tag == F_RESTORE) {
                context = f->context;
            }
        } else if (tag == T_AND_THEN || tag == T_ON_ERROR) {
            stack = frame_on(tag == T_AND_THEN ? F_SUCCEED : F_FAIL, stack);
            stack->cont = ((geng_task_then *) root)->cont;
            root = INNER(root);
        } else if (tag == T_CONTEXT) {
            root = geng_task_succeed(geng_slot_P(context));
        } else if (tag == T_WITH) {
            stack = frame_on(F_RESTORE, stack);
            stack->context = context;
            context = ((geng_task_with *) root)->context;
            root = INNER(root);
        } else {
            return;
        }
    }
}

static void releases(geng_frame *stack, geng_steps *steps) {
    for (geng_frame *f = stack; f; f = f->rest) {
        if (f->tag == F_RELEASE && f->release.fn) {
            steps_push(steps, f->release);
            f->release.fn = NULL;
        }
    }
}

/* A task that ends when the release handler of an F_RELEASING has. */
static geng_cancel end_run(void *env, geng_wait *wait) {
    geng_frame *handler = env;
    if (handler->tag == F_RELEASED) {
        geng_answer(wait, geng_task_succeed(geng_slot_U(0)));
    } else {
        geng_ending *it = geng_alloc(sizeof *it, WORDS2(geng_ending, wait, next));
        it->wait = wait;
        it->next = handler->release.env;
        SET(handler, release.env, it);
    }
    return (geng_cancel) {0};
}

static geng_task *end_of(void *handler) { return geng_task_binding(end_run, handler); }

/* What this cancellation has left to do, or NULL if it is finished. A
 * process killed with an answer it has not stepped, which a race's loser can
 * be when two branches answer in one drain, hands it back first (D377,
 * D1045).
 *
 * One killed inside a release handler, the outermost if one is inside another,
 * runs on to its end, wait and all, with nothing after it (Dnene252). What was
 * after it is done from here, from the outcome the handler was run on. */
static geng_task *raw_kill(geng_process *p) {
    geng_steps steps = {0};
    geng_frame *handler = NULL;
    for (geng_frame *f = p->stack; f; f = f->rest) {
        if (f->tag == F_RELEASING) handler = f;
    }
    if (handler) {
        geng_frame *below = handler->rest;
        handler->rest = NULL;
        steps_push(&steps, (geng_thunk) {end_of, handler});
        acquired(handler->cont.env, below, handler->context, &steps);
        releases(below, &steps);
        return in_order(&steps);
    }
    if (p->root && p->root->answer && ((geng_task_answer *) p->root)->give_back && !p->wait) {
        geng_task_answer *a = (geng_task_answer *) p->root;
        void (*give_back)(void *, geng_slot) = a->give_back;
        a->give_back = NULL;
        give_back(a->env, a->given);
    } else if (p->root && !p->wait) {
        acquired(p->root, p->stack, p->context, &steps);
    }
    if (p->wait) {
        geng_cancel cancel = p->cancel;
        p->wait = NULL;
        p->cancel = (geng_cancel) {0};
        geng_task *pending = cancel.fn ? cancel.fn(cancel.env) : NULL;
        if (pending) steps_push(&steps, (geng_thunk) {always, pending});
    }
    releases(p->stack, &steps);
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
    SET(p, root, task);
    enqueue(p);
}

static void step_in(geng_process *p) {
    while (p->root) {
        int32_t tag = p->root->tag;
        if (tag == T_SUCCEED || tag == T_FAIL) {
            /* A reader's answer is read from here on, so a kill from inside
             * the continuation, which a race's reader reaches by winning, must
             * not give it back (D377). The process holds it instead, for a
             * race to carry while only pure work follows, and a reader's own
             * answer commits the race the process is a branch of (Dnene122). */
            if (p->root->answer) {
                int32_t kind = p->root->answer;
                p->root->answer = 0;
                SET(p, held, (geng_task_answer *) p->root);
                if (kind == A_READ && p->race) commit(p->race, p);
            }
            int unwound = 0;
            while (p->stack && p->stack->tag != tag) {
                if (p->stack->tag == F_RELEASE) {
                    geng_thunk release = p->stack->release;
                    geng_frame *f = frame_on(F_RELEASING, p->stack->rest);
                    f->cont.env = p->root;
                    f->context = p->context;
                    SET(p, stack, f);
                    SET(p, root, release.fn(release.env));
                    unwound = 1;
                    break;
                }
                /* The handler is a `Task Never {}`, so the outcome cannot be
                 * lost to a second failure on the way out. */
                if (p->stack->tag == F_RELEASING) {
                    geng_frame *handler = p->stack;
                    SET(p, root, (geng_task *) handler->cont.env);
                    SET(p, context, handler->context);
                    SET(p, stack, handler->rest);
                    handler->tag = F_RELEASED;
                    for (geng_ending *e = handler->release.env; e; e = e->next) geng_answer(e->wait, geng_task_succeed(geng_slot_U(0)));
                    unwound = 1;
                    break;
                }
                /* Acquired: the release handler is in place from here on. A
                 * failed acquisition passes the frame, with nothing to
                 * release. */
                if (p->stack->tag == F_ACQUIRING && tag == T_SUCCEED) {
                    void *bracket = p->stack->context;
                    geng_slot resource = VALUE(p->root);
                    geng_frame *f = frame_on(F_RELEASE, p->stack->rest);
                    f->release = releasing_resource(bracket, resource);
                    geng_write_barrier(f, &f->release.env, f->release.env);
                    SET(p, stack, f);
                    SET(p, root, bracket_use(bracket, resource));
                    unwound = 1;
                    break;
                }
                if (p->stack->tag == F_RESTORE) SET(p, context, p->stack->context);
                SET(p, stack, p->stack->rest);
            }
            if (unwound) continue;
            if (!p->stack) return;
            geng_frame *f = p->stack;
            SET(p, stack, f->rest);
            SET(p, root, call(&f->cont, VALUE(p->root)));
        } else if (tag == T_BINDING) {
            p->held = NULL;
            geng_wait *wait = geng_alloc(sizeof *wait, H_WAIT);
            wait->process = p;
            SET(p, wait, wait);
            p->cancel = (geng_cancel) {0};
            geng_task_bound *b = (geng_task_bound *) p->root;
            geng_cancel cancel = b->run(b->env, wait);
            if (p->wait == wait) set_cancel(p, cancel);
            return;
        } else if (tag == T_BRACKET) {
            geng_frame *f = frame_on(F_ACQUIRING, p->stack);
            f->context = ((geng_task_bracketed *) p->root)->bracket;
            SET(p, stack, f);
            SET(p, root, INNER(p->root));
        } else if (tag == T_CONTEXT) {
            SET(p, root, geng_task_succeed(geng_slot_P(p->context)));
        } else if (tag == T_WITH) {
            geng_frame *f = frame_on(F_RESTORE, p->stack);
            f->context = p->context;
            SET(p, stack, f);
            SET(p, context, ((geng_task_with *) p->root)->context);
            SET(p, root, INNER(p->root));
        } else {
            geng_frame *f = frame_on(tag == T_AND_THEN ? F_SUCCEED : F_FAIL, p->stack);
            f->cont = ((geng_task_then *) p->root)->cont;
            SET(p, stack, f);
            SET(p, root, INNER(p->root));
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
    } else if (env == current) {
        /* A release handler that kills its own process: it cannot wait for
         * its own end, so the kill takes effect when it gets there. */
        raw_spawn(pending);
        geng_answer(wait, geng_task_succeed(geng_slot_U(0)));
    } else {
        raw_spawn(then(T_AND_THEN, c_cont(answer_unit, wait), pending));
    }
    return (geng_cancel) {0};
}

geng_task *geng_task_kill(geng_process *process) { return geng_task_binding(kill_run, process); }

/* ---- SCOPES: concurrent, race, map2 ---------------------------------------- */

/* `tasks` is an array of them, and `procs` and `results` arrays of processes
 * and of slots, each `n` long. */
typedef struct {
    geng_array *tasks;
    int32_t n;
    int race;
    geng_shape shape;
    geng_fn *combine;
} geng_scope_def;

/* `committed` once a race's branch has stepped a reader's answer and its
 * siblings are cancelled, and `left` what their cancellations left to do,
 * which the settle runs (Dnene122). */
typedef struct geng_scope {
    geng_scope_def *def;
    geng_wait *wait;
    geng_array *procs;
    geng_array *results;
    geng_task *left;
    int32_t count;
    int settled;
    int abandoned;
    int committed;
} geng_scope;

typedef struct {
    geng_scope *scope;
    int32_t index;
} geng_child;

static geng_task *cancel_all(geng_scope *s) {
    geng_steps steps = {0};
    if (s->left) {
        steps_push(&steps, (geng_thunk) {always, s->left});
        s->left = NULL;
    }
    for (int32_t k = 0; k < s->def->n; k++) {
        geng_process *child = ITEMS(geng_process *, s->procs)[k];
        if (child == NULL) continue;
        geng_task *pending = raw_kill(child);
        if (pending) steps_push(&steps, (geng_thunk) {always, pending});
    }
    return in_order(&steps);
}

/* A race's branch has taken something: its siblings are cancelled now, so
 * that none is killed later holding what it took, and what that leaves to
 * do waits for the settle, when it ran before (Dnene122). */
static void commit(geng_scope *s, geng_process *winner) {
    if (s->committed || s->settled || s->abandoned) return;
    s->committed = 1;
    geng_steps steps = {0};
    for (int32_t k = 0; k < s->def->n; k++) {
        geng_process *child = ITEMS(geng_process *, s->procs)[k];
        if (child == NULL || child == winner) continue;
        geng_task *pending = raw_kill(child);
        if (pending) steps_push(&steps, (geng_thunk) {always, pending});
    }
    SET(s, left, in_order(&steps));
}

typedef struct {
    geng_scope *scope;
    geng_task *outcome;
} geng_settling;

static geng_task *settled_after(void *env, geng_slot ignored) {
    (void) ignored;
    geng_settling *s = env;
    if (!s->scope->abandoned) {
        geng_answer(s->scope->wait, s->outcome);
    } else if (s->outcome->answer) {
        /* Nobody takes the answer, so what it carries goes back. */
        geng_task_answer *a = (geng_task_answer *) s->outcome;
        s->outcome->answer = 0;
        a->give_back(a->env, a->given);
    }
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
    geng_settling *later = geng_alloc(sizeof *later, WORDS2(geng_settling, scope, outcome));
    later->scope = s;
    later->outcome = outcome;
    raw_spawn(then(T_AND_THEN, c_cont(settled_after, later), pending));
}

/* What the scope answers once every child has succeeded. */
static geng_task *all_done(geng_scope *s) {
    geng_scope_def *d = s->def;
    if (d->combine) return geng_task_succeed(d->combine->adapter->call(d->combine->closure, ITEMS(geng_slot, s->results)));
    static const size_t sizes[] = {1, 2, 4, 8, 4, 8, sizeof(geng_unit), sizeof(void *)};
    geng_array *out = geng_array_alloc(d->n, sizes[d->shape], d->shape != GENG_P);
    for (int32_t k = 0; k < d->n; k++) {
        char *at = GENG_ITEMS(out) + (size_t) k * sizes[d->shape];
        geng_slot v = ITEMS(geng_slot, s->results)[k];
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

static geng_task *answer_giving_back(geng_slot value, void (*give_back)(void *, geng_slot), void *env, geng_slot given);

static geng_task *child_succeeded(void *env, geng_slot value) {
    geng_child *c = env;
    geng_scope *s = c->scope;
    /* What the branch holds of a reader's answer it did only pure work after,
     * which a race's answer carries on: a race killed before its answer is
     * stepped hands the item back too. A carried answer gives back but does
     * not commit the race around it (Dnene122). */
    geng_task_answer *held = current->held;
    current->held = NULL;
    if (s->def->race) {
        if (held) {
            geng_task *carried = answer_giving_back(value, held->give_back, held->env, held->given);
            carried->answer = A_CARRIED;
            settle(s, carried);
        } else {
            settle(s, geng_task_succeed(value));
        }
    } else {
        SET_SLOT_ITEM(s->results, c->index, value);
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
    /* Old, since this frame holds it while the loop below allocates a process
     * for each task, and each child points at it (geng_alloc_old). */
    geng_scope *s = geng_alloc_old(sizeof *s, WORDS4(geng_scope, def, wait, procs, results) | GENG_HEADER_POINTER(geng_scope, left));
    memset(s, 0, sizeof *s);
    s->def = d;
    s->wait = wait;
    /* Both through the barrier: a collection in either allocation scans the
     * scope once, while the field is still empty, and forgets it (Dnene92). */
    SET(s, procs, pointers_alloc(d->n));
    SET(s, results, geng_slots_alloc(d->n));
    for (int32_t k = 0; k < d->n; k++) {
        geng_child *c = geng_alloc(sizeof *c, WORDS1(geng_child, scope));
        c->scope = s;
        c->index = k;
        geng_task *success = then(T_AND_THEN, c_cont(child_succeeded, c), ITEMS(geng_task *, d->tasks)[k]);
        geng_process *child = raw_spawn(then(T_ON_ERROR, c_cont(child_failed, s), success));
        SET_ITEM(s->procs, k, child);
        if (d->race) SET(child, race, s);
    }
    return (geng_cancel) {scope_cancel, s};
}

static geng_task *scope(geng_array *tasks, int race, geng_shape shape, geng_fn *combine) {
    geng_scope_def *d = geng_alloc(sizeof *d, WORDS2(geng_scope_def, tasks, combine));
    d->tasks = tasks;
    d->n = tasks->length;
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
    return scope(a, 0, shape, NULL);
}

geng_task *geng_task_race(geng_task *first, void *rest) {
    geng_array *a = rest;
    geng_array *all = pointers_alloc(a->length + 1);
    ITEMS(geng_task *, all)[0] = first;
    if (a->length) memcpy(ITEMS(geng_task *, all) + 1, GENG_ITEMS(a), (size_t) a->length * sizeof(void *));
    return scope(all, 1, GENG_P, NULL);
}

/* ---- SOURCES (D71) --------------------------------------------------------- */

/* `queue` is a ring of slots, `capacity` its length. `shape` is its element's,
 * what `Source.new`'s type said (m3-closeout.md §CL16): an emit is held to it,
 * and a reader answered at it. */
struct geng_source {
    geng_array *queue;
    int32_t head, count, capacity;
    geng_wait *waiting;
    int32_t shape;
    int closed;
};

static geng_cancel source_new_run(void *env, geng_wait *wait) {
    geng_source *s = geng_alloc(sizeof *s, WORDS2(geng_source, queue, waiting));
    memset(s, 0, sizeof *s);
    s->shape = (int32_t) (intptr_t) env;
    geng_answer(wait, geng_task_succeed(geng_slot_P(s)));
    return (geng_cancel) {0};
}

geng_task *geng_source_new(geng_shape shape) { return geng_task_binding(source_new_run, (void *) (intptr_t) shape); }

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

static void source_give_back(void *source, geng_slot value);

/* An answer that a kill before it is stepped hands to `give_back`. */
static geng_task *answer_giving_back(geng_slot value, void (*give_back)(void *, geng_slot), void *env, geng_slot given) {
    geng_task_answer *it = node(T_SUCCEED, sizeof *it, H_ANSWER);
    it->settled.value = value;
    it->settled.t.answer = A_READ;
    it->give_back = give_back;
    it->env = env;
    it->given = given;
    return &it->settled.t;
}

void geng_succeed_giving_back(geng_wait *wait, geng_slot value, void (*give_back)(void *env, geng_slot value), void *env) {
    geng_answer(wait, answer_giving_back(value, give_back, env, value));
}

/* A reader's answer: an array of the one event, which can go back (D377). */
static geng_task *source_answer(geng_source *s, geng_slot value) {
    void *event = one_of(value);
    return answer_giving_back(geng_slot_P(event), source_give_back, s, value);
}

static void source_push(geng_source *s, geng_slot value, int front) {
    if (s->count == s->capacity) {
        int32_t capacity = s->capacity ? s->capacity * 2 : 8;
        geng_array *grown = geng_slots_alloc(capacity);
        for (int32_t k = 0; k < s->count; k++) ITEMS(geng_slot, grown)[k] = ITEMS(geng_slot, s->queue)[(s->head + k) % s->capacity];
        SET(s, queue, grown);
        s->head = 0;
        s->capacity = capacity;
    }
    if (front) {
        s->head = (s->head + s->capacity - 1) % s->capacity;
        SET_SLOT_ITEM(s->queue, s->head, value);
    } else {
        SET_SLOT_ITEM(s->queue, (s->head + s->count) % s->capacity, value);
    }
    s->count++;
}

static void source_give_back(void *source, geng_slot value) {
    geng_source *s = source;
    if (s->waiting) {
        geng_wait *w = s->waiting;
        s->waiting = NULL;
        geng_answer(w, source_answer(s, value));
    } else {
        source_push(s, value, 1);
    }
}

static geng_task *next_cancel(void *env) {
    ((geng_source *) env)->waiting = NULL;
    return NULL;
}

static geng_array *no_event(geng_source *s) { return geng_array_alloc(0, shape_sizes[s->shape], s->shape != GENG_P); }

static geng_cancel next_run(void *env, geng_wait *wait) {
    geng_source *s = env;
    if (s->count > 0) {
        geng_slot value = ITEMS(geng_slot, s->queue)[s->head];
        s->head = (s->head + 1) % s->capacity;
        s->count--;
        geng_answer(wait, source_answer(s, value));
        return (geng_cancel) {0};
    }
    if (s->closed) {
        geng_answer(wait, geng_task_succeed(geng_slot_P(no_event(s))));
        return (geng_cancel) {0};
    }
    SET(s, waiting, wait);
    return (geng_cancel) {next_cancel, s};
}

geng_task *geng_source_next(void *source) { return geng_task_binding(next_run, source); }

static void source_shut(geng_source *s) {
    s->closed = 1;
    if (s->waiting) {
        geng_wait *w = s->waiting;
        s->waiting = NULL;
        geng_answer(w, geng_task_succeed(geng_slot_P(no_event(s))));
    }
}

static geng_cancel close_run(void *env, geng_wait *wait) {
    source_shut(env);
    geng_answer(wait, geng_task_succeed(geng_slot_U(0)));
    return (geng_cancel) {0};
}

geng_task *geng_source_close(void *source) { return geng_task_binding(close_run, source); }

void geng_source_shut(void *source) { source_shut(source); }

int geng_source_emit(void *source, geng_slot value) {
    geng_source *s = source;
    if (value.shape != s->shape) geng_crash_emitted(value.shape, s->shape);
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

/* D1100 (geng-lang source-emit.md §SE5) · Geng code pushing into a source,
 * through the emitter an extern's is: the event when the task runs, and for
 * `deliver` whether the source took it. */
typedef struct {
    void *source;
    geng_slot value, yes, no;
} geng_source_push;

static _Alignas(8) const uint32_t push_layout[] = {
    sizeof(geng_source_push),
    4,
    offsetof(geng_source_push, source),
    GENG_LAYOUT_SLOT(geng_source_push, value),
    GENG_LAYOUT_SLOT(geng_source_push, yes),
    GENG_LAYOUT_SLOT(geng_source_push, no),
};

static geng_source_push *push_env(void *source, geng_slot value, geng_slot yes, geng_slot no) {
    geng_source_push *p = geng_alloc(sizeof *p, GENG_HEADER_LAYOUT(push_layout));
    p->source = source;
    p->value = value;
    p->yes = yes;
    p->no = no;
    return p;
}

static geng_cancel emit_run(void *env, geng_wait *wait) {
    geng_source_push *p = env;
    geng_source_emit(p->source, p->value);
    geng_answer(wait, geng_task_succeed(geng_slot_U(0)));
    return (geng_cancel) {0};
}

static geng_cancel deliver_run(void *env, geng_wait *wait) {
    geng_source_push *p = env;
    geng_answer(wait, geng_task_succeed(geng_source_emit(p->source, p->value) ? p->yes : p->no));
    return (geng_cancel) {0};
}

geng_task *geng_source_emit_task(void *source, geng_slot value) {
    return geng_task_binding(emit_run, push_env(source, value, geng_slot_U(0), geng_slot_U(0)));
}

geng_task *geng_source_deliver(void *source, geng_slot value, geng_slot yes, geng_slot no) {
    return geng_task_binding(deliver_run, push_env(source, value, yes, no));
}

/* ---- TIMERS (D495) --------------------------------------------------------- */

struct geng_timer {
    double deadline;
    int64_t order;
    void (*fire)(void *env);
    void *env;
    int cancelled;
};

/* The heap of timers, an array whose length is its capacity. */
static geng_array *heap;
static int32_t heap_count;
#define HEAP(k) (ITEMS(geng_timer *, heap)[k])
static int64_t timer_order;

static int earlier(geng_timer *a, geng_timer *b) {
    return a->deadline < b->deadline || (a->deadline == b->deadline && a->order < b->order);
}

geng_timer *geng_timer_start(double delay, void (*fire)(void *env), void *env) {
    geng_timer *t = geng_alloc(sizeof *t, WORDS1(geng_timer, env));
    t->deadline = geng_now_monotonic() + (delay > 0 ? delay : 0);
    t->order = timer_order++;
    t->fire = fire;
    t->env = env;
    t->cancelled = 0;
    if (heap == NULL || heap_count == heap->length) {
        geng_array *grown = pointers_alloc(heap ? heap->length * 2 : 16);
        if (heap_count) memcpy(GENG_ITEMS(grown), GENG_ITEMS(heap), (size_t) heap_count * sizeof(void *));
        heap = grown;
    }
    int32_t k = heap_count++;
    while (k > 0 && earlier(t, HEAP((k - 1) / 2))) {
        SET_ITEM(heap, k, HEAP((k - 1) / 2));
        k = (k - 1) / 2;
    }
    SET_ITEM(heap, k, t);
    return t;
}

void geng_timer_cancel(geng_timer *timer) { timer->cancelled = 1; }

static geng_timer *heap_pop(void) {
    geng_timer *top = HEAP(0);
    geng_timer *last = HEAP(--heap_count);
    HEAP(heap_count) = NULL;
    int32_t k = 0;
    for (;;) {
        int32_t child = 2 * k + 1;
        if (child >= heap_count) break;
        if (child + 1 < heap_count && earlier(HEAP(child + 1), HEAP(child))) child++;
        if (!earlier(HEAP(child), last)) break;
        SET_ITEM(heap, k, HEAP(child));
        k = child;
    }
    if (heap_count > 0) SET_ITEM(heap, k, last);
    return top;
}

/* ---- POSTS (D897) ---------------------------------------------------------- */

/* A post is old, so it never moves, and `posts`, a static, holds it until both
 * its holders have let go, so it never dies under a sender's pointer. Its
 * three counts are the only fields another thread touches, under the
 * platform's post lock, as is the queue of what was sent, which is malloc'd
 * and holds no Geng object. Everything else is the program's thread's. How
 * the loop is woken is the platform's (`geng_sys.h`). */
struct geng_post {
    void (*ready)(void *env, void *message);
    void (*drop)(void *message);
    void *env;
    int32_t closed;
    int32_t done;
    int32_t queued;
};

typedef struct post_message {
    geng_post *post;
    void *message;
    struct post_message *next;
} post_message;

static post_message *post_head, *post_tail;
static geng_array *posts;
static int32_t post_count;
#define POST(k) (ITEMS(geng_post *, posts)[k])

/* Whether some post is still owed something: its senders hold it and it is
 * open, or a message for it is queued. */
static int posts_loud(void) {
    int loud = 0;
    geng_sys_post_lock();
    for (int32_t k = 0; k < post_count && !loud; k++) {
        geng_post *p = POST(k);
        loud = (!p->closed && !p->done) || p->queued > 0;
    }
    geng_sys_post_unlock();
    return loud;
}

static void posts_arm(void) {
    if (post_count == 0) geng_sys_posts_arm(0, 0);
    else geng_sys_posts_arm(1, posts_loud());
}

/* The loop was woken: everything queued, each to its post's `ready`, or its
 * `drop` when the post was closed, a `ready` before it in this round
 * included; then the posts both holders have let go of are let go here. */
void geng_posts_ready(void) {
    geng_sys_post_lock();
    post_message *m = post_head;
    post_head = post_tail = NULL;
    geng_sys_post_unlock();
    while (m != NULL) {
        post_message *next = m->next;
        geng_post *p = m->post;
        geng_sys_post_lock();
        p->queued--;
        int closed = p->closed;
        geng_sys_post_unlock();
        if (!closed) p->ready(p->env, m->message);
        else if (p->drop) p->drop(m->message);
        free(m);
        m = next;
    }
    int32_t kept = 0;
    geng_sys_post_lock();
    for (int32_t k = 0; k < post_count; k++) {
        geng_post *p = POST(k);
        if (!(p->closed && p->done && p->queued == 0)) {
            SET_ITEM(posts, kept, p);
            kept++;
        }
    }
    geng_sys_post_unlock();
    for (int32_t k = kept; k < post_count; k++) POST(k) = NULL;
    post_count = kept;
    posts_arm();
}

geng_post *geng_post_open(void (*ready)(void *env, void *message), void (*drop)(void *message), void *env) {
    if (!geng_sys_posts_open()) return NULL;
    geng_post *p = geng_alloc_old(sizeof *p, WORDS1(geng_post, env));
    p->ready = ready;
    p->drop = drop;
    SET(p, env, env);
    p->closed = p->done = p->queued = 0;
    if (posts == NULL || post_count == posts->length) {
        geng_array *grown = pointers_alloc(posts ? posts->length * 2 : 16);
        if (post_count) memcpy(GENG_ITEMS(grown), GENG_ITEMS(posts), (size_t) post_count * sizeof(void *));
        posts = grown;
    }
    SET_ITEM(posts, post_count, p);
    post_count++;
    posts_arm();
    return p;
}

int geng_post_send(geng_post *post, void *message) {
    post_message *m = malloc(sizeof *m);
    if (m == NULL) return 0;
    m->post = post;
    m->message = message;
    m->next = NULL;
    geng_sys_post_lock();
    if (post->closed) {
        geng_sys_post_unlock();
        free(m);
        return 0;
    }
    post->queued++;
    /* The loop takes the whole queue at once, so only the message that finds
     * it empty needs to wake it. */
    int first = post_head == NULL;
    if (post_tail) post_tail->next = m;
    else post_head = m;
    post_tail = m;
    geng_sys_post_unlock();
    if (first) geng_sys_post_wake();
    return 1;
}

void geng_post_done(geng_post *post) {
    geng_sys_post_lock();
    post->done = 1;
    geng_sys_post_unlock();
    geng_sys_post_wake();
}

/* What is queued for it is dropped when the loop next drains, which the wake
 * makes the next thing it does. */
void geng_post_close(geng_post *post) {
    geng_sys_post_lock();
    post->closed = 1;
    geng_sys_post_unlock();
    geng_sys_post_wake();
    geng_sys_posts_quiet(!posts_loud());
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

/* `Debug.log`'s line (S8, D640), after whatever the program wrote before it. */
void geng_debug_log(void *line) {
    geng_bytes *t = line;
    fflush(stdout);
    geng_std_write(2, t->data, (size_t) t->length);
    geng_std_write(2, "\n", 1);
}

static int program_argc;
static char **program_argv;

int geng_argc(void) { return program_argc; }
char **geng_argv(void) { return program_argv; }

int geng_run_main(int argc, char **argv, void *task) {
    program_argc = argc;
    program_argv = argv;
    /* Old, since this static holds it for good and every process points at
     * it (geng_alloc_old). */
    geng_array *empty = geng_alloc_old(sizeof(geng_array), GENG_HEADER_ARRAY);
    empty->length = 0;
    empty->size = sizeof(void *);
    empty->pointers = 1;
    empty->form = GENG_ARRAY_EXACT;
    empty->data = geng_no_items;
    empty_context = empty;
    raw_spawn(then(T_AND_THEN, c_cont(main_ended, NULL), task));
    while (!main_done) {
        while (heap_count > 0 && HEAP(0)->cancelled) heap_pop();
        int loud = geng_sys_loop_prune();
        if (heap_count == 0 && !loud) {
            fflush(stdout);
            fprintf(stderr, "main cannot complete: it is waiting for an event that nothing still running can deliver\n");
            return 1;
        }
        double wait = heap_count > 0 ? HEAP(0)->deadline - geng_now_monotonic() : -1;
        geng_sys_loop_wait(heap_count > 0 && wait < 0 ? 0 : wait);
        /* What a descriptor woke may have ended `main`, or cancelled the
         * timer, and the deadline is read again after the wait. */
        while (heap_count > 0 && HEAP(0)->cancelled) heap_pop();
        if (main_done || heap_count == 0 || HEAP(0)->deadline > geng_now_monotonic()) continue;
        geng_timer *due = heap_pop();
        due->fire(due->env);
    }
    fflush(stdout);
    fflush(stderr);
    return exit_status;
}
