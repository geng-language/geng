/* C threads answering rows through a post (D897). Every thread is started by
 * geng_thread_start and holds nothing of Geng's but its post. What asks the
 * platform, a sleep and a thread's signals, is in linux/ and windows/
 * (geng-lang D1078). */

#include <stdlib.h>

#include "geng.h"

void post_thread_sleep(int32_t ms);
int32_t post_thread_signals_blocked(void);

static int32_t refused;
static int32_t released;

static void start(void *(*work)(void *), void *arg) {
    if (geng_thread_start(work, arg) != 0) geng_crash("post_thread: no thread");
}

static geng_post *open_or_crash(void (*ready)(void *, void *), void *env) {
    geng_post *post = geng_post_open(ready, free, env);
    if (post == NULL) geng_crash("post_thread: no post");
    return post;
}

/* later */

typedef struct later_job {
    geng_post *post;
    int32_t ms; /* below 0: until post_thread_release */
    int32_t value;
} later_job;

static void *later_work(void *arg) {
    later_job *j = arg;
    if (j->ms < 0) {
        while (!__atomic_load_n(&released, __ATOMIC_SEQ_CST)) post_thread_sleep(1);
    } else {
        post_thread_sleep(j->ms);
    }
    int32_t *answer = malloc(sizeof *answer);
    *answer = j->value;
    if (!geng_post_send(j->post, answer)) {
        free(answer);
        __atomic_add_fetch(&refused, 1, __ATOMIC_SEQ_CST);
    }
    geng_post_done(j->post);
    free(j);
    return NULL;
}

static void later_answered(void *wait, void *message) {
    int32_t value = *(int32_t *) message;
    free(message);
    geng_succeed(wait, geng_slot_I4(value));
}

static geng_task *later_cancel(void *post) {
    geng_post_close(post);
    return NULL;
}

geng_cancel post_thread_later(int32_t ms, int32_t value, geng_wait *wait) {
    later_job *j = malloc(sizeof *j);
    j->post = open_or_crash(later_answered, wait);
    j->ms = ms;
    j->value = value;
    start(later_work, j);
    return (geng_cancel) {later_cancel, j->post};
}

geng_cancel post_thread_held(int32_t value, geng_wait *wait) { return post_thread_later(-1, value, wait); }

geng_cancel post_thread_release(int32_t unused, geng_wait *wait) {
    (void) unused;
    __atomic_store_n(&released, 1, __ATOMIC_SEQ_CST);
    geng_succeed(wait, geng_slot_I4(0));
    return (geng_cancel) {0};
}

geng_cancel post_thread_refused(int32_t unused, geng_wait *wait) {
    (void) unused;
    geng_succeed(wait, geng_slot_I4(__atomic_load_n(&refused, __ATOMIC_SEQ_CST)));
    return (geng_cancel) {0};
}

/* count */

typedef struct count_job {
    geng_post *post;
    int32_t n;
} count_job;

static void *count_work(void *arg) {
    count_job *j = arg;
    for (int32_t k = 1; k <= j->n; k++) {
        int32_t *m = malloc(sizeof *m);
        *m = k;
        if (!geng_post_send(j->post, m)) {
            free(m);
            break;
        }
    }
    geng_post_done(j->post);
    free(j);
    return NULL;
}

static void count_emit(void *source, void *message) {
    int32_t k = *(int32_t *) message;
    free(message);
    geng_source_emit(source, geng_slot_I4(k));
}

geng_cancel post_thread_count(void *source, int32_t n, geng_wait *wait) {
    count_job *j = malloc(sizeof *j);
    j->post = open_or_crash(count_emit, source);
    j->n = n;
    start(count_work, j);
    geng_succeed(wait, geng_slot_U(0));
    return (geng_cancel) {0};
}

/* forgets */

static void *forget_work(void *post) {
    geng_post_done(post);
    return NULL;
}

static void never(void *wait, void *message) {
    (void) wait;
    (void) message;
    geng_crash("post_thread: a thread that sends nothing was answered");
}

geng_cancel post_thread_forgets(int32_t unused, geng_wait *wait) {
    (void) unused;
    start(forget_work, open_or_crash(never, wait));
    return (geng_cancel) {0};
}

/* blocked: whether a thread geng_thread_start made keeps the signals a
 * program could listen for away from it. */

static void *blocked_work(void *post) {
    int32_t *answer = malloc(sizeof *answer);
    *answer = post_thread_signals_blocked();
    if (!geng_post_send(post, answer)) free(answer);
    geng_post_done(post);
    return NULL;
}

geng_cancel post_thread_blocked(int32_t unused, geng_wait *wait) {
    (void) unused;
    geng_post *post = open_or_crash(later_answered, wait);
    start(blocked_work, post);
    return (geng_cancel) {later_cancel, post};
}
