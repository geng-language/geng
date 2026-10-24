/* C threads answering rows through a post (D897). Every thread is started by
 * geng_thread_start and holds nothing of Geng's but its post. */

#define _GNU_SOURCE
#include <errno.h>
#include <pthread.h>
#include <signal.h>
#include <stdlib.h>
#include <time.h>

#include "geng.h"

static int32_t refused;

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
    int32_t ms;
    int32_t value;
} later_job;

static void *later_work(void *arg) {
    later_job *j = arg;
    struct timespec t = {j->ms / 1000, (long) (j->ms % 1000) * 1000000L};
    while (nanosleep(&t, &t) != 0 && errno == EINTR) {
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

/* blocked: whether a thread geng_thread_start made blocks SIGTERM and
 * SIGUSR1, which the program has not listened for. */

static void *blocked_work(void *post) {
    sigset_t mask;
    pthread_sigmask(SIG_BLOCK, NULL, &mask);
    int32_t *answer = malloc(sizeof *answer);
    *answer = sigismember(&mask, SIGTERM) && sigismember(&mask, SIGUSR1) && !sigismember(&mask, SIGSEGV);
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
