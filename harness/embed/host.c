/* harness/embed.py's C host (docs/m3-embed.md §EM19): a corpus case's
 * `results` as the library `corpus`'s one export, `output : {} -> String`,
 * read from C and written to standard output, which the gate compares with
 * the case's expected.txt.
 *
 *     ./host once                 one call, written out
 *     ./host threads N ROUNDS     the call first, written out, then N threads
 *                                 each making it ROUNDS times
 *     ./host fork                 the call first, written out, then again in
 *                                 a forked child and in the parent after it,
 *                                 then in 8 children forked while 4 threads
 *                                 call (D636)
 *
 * Every call after the first must answer the first's bytes, read after
 * another call made while they are lent. A status that is
 * not GENG_OK, or an answer that differs, is written to standard error with
 * the exit status 1. The library is found by LD_LIBRARY_PATH, so one host
 * serves every case: each case's header is the same, which the gate checks. */
#include "corpus.h"

#include <pthread.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

static uint8_t *first;
static size_t first_length;

static const char *status_name(geng_status s) {
    static const char *names[] = {"GENG_OK",       "GENG_CRASH",    "GENG_INVALID_HANDLE",
                                  "GENG_TYPE_ERROR", "GENG_NOT_INITIALIZED", "GENG_REENTRANT",
                                  "GENG_BAD_UTF8", "GENG_UNUSABLE"};
    return (unsigned) s < sizeof names / sizeof names[0] ? names[s] : "an unknown status";
}

/* The call, its String's bytes borrowed. On a failure the reason is written
 * and 1 answered. */
static int borrow(geng_handle *s, const uint8_t **bytes, size_t *length) {
    geng_status status = corpus_output(s);
    if (status != GENG_OK) {
        const char *message = "";
        size_t message_length = 0;
        corpus_last_error(&message, &message_length);
        fprintf(stderr, "output answered %s: %.*s\n", status_name(status), (int) message_length, message);
        return 1;
    }
    if ((status = corpus_string_to_utf8(*s, bytes, length)) != GENG_OK) {
        fprintf(stderr, "string_to_utf8 answered %s\n", status_name(status));
        return 1;
    }
    return 0;
}

static int release(geng_handle s) {
    geng_status status = corpus_release(s);
    if (status != GENG_OK) fprintf(stderr, "release answered %s\n", status_name(status));
    return status != GENG_OK;
}

/* The call, its bytes copied out and its handle released, or NULL. */
static uint8_t *call(size_t *length) {
    geng_handle s = 0;
    const uint8_t *bytes;
    if (borrow(&s, &bytes, length)) return NULL;
    uint8_t *copy = malloc(*length + 1);
    memcpy(copy, bytes, *length);
    if (release(s)) {
        free(copy);
        return NULL;
    }
    return copy;
}

/* Another call, held to the first's bytes, read only after a third call
 * made while they are lent: a borrow is good until its release, whatever
 * is called meanwhile (D635), and under GENG_GC_STRESS the call between
 * collects the nursery every time. */
static int again(const char *where) {
    geng_handle s = 0;
    const uint8_t *bytes;
    size_t length, between_length;
    if (borrow(&s, &bytes, &length)) {
        fprintf(stderr, "  (%s)\n", where);
        return 1;
    }
    uint8_t *between = call(&between_length);
    if (between == NULL) {
        fprintf(stderr, "  (%s, the call while a borrow was out)\n", where);
        return 1;
    }
    free(between);
    int differs = length != first_length || memcmp(bytes, first, length) != 0;
    if (differs) fprintf(stderr, "%s: answered %zu bytes that are not the first call's %zu\n", where, length, first_length);
    return release(s) || differs;
}

static int rounds;

static void *thread(void *arg) {
    (void) arg;
    for (int i = 0; i < rounds; i++)
        if (again("a thread")) return (void *) 1;
    return NULL;
}

static volatile int stop;

static void *until_stopped(void *arg) {
    (void) arg;
    while (!stop)
        if (again("a thread calling while the parent forks")) return (void *) 1;
    return NULL;
}

/* A child's call, which must answer as the parent's: a child that is killed
 * by its alarm has waited on a lock no thread of its own holds (D636). */
static int forked(const char *where) {
    pid_t child = fork();
    if (child == 0) {
        alarm(20);
        _exit(again(where));
    }
    int how;
    if (waitpid(child, &how, 0) != child || !WIFEXITED(how) || WEXITSTATUS(how) != 0) {
        if (WIFSIGNALED(how) && WTERMSIG(how) == SIGALRM)
            fprintf(stderr, "%s: still waiting after 20 seconds\n", where);
        else
            fprintf(stderr, "%s did not exit 0\n", where);
        return 1;
    }
    return 0;
}

int main(int argc, char **argv) {
    const char *mode = argc > 1 ? argv[1] : "once";
    geng_status status = corpus_init();
    if (status != GENG_OK) {
        fprintf(stderr, "init answered %s\n", status_name(status));
        return 1;
    }
    /* The review's N6: (NULL, 0) is the empty String and the empty Bytes. The
     * library is built with UBSan, which stops on a NULL handed to memcpy. */
    geng_handle empty;
    const uint8_t *bytes;
    size_t length;
    if ((status = corpus_string_from_utf8(NULL, 0, &empty)) != GENG_OK || (status = corpus_string_to_utf8(empty, &bytes, &length)) != GENG_OK || length != 0 ||
        (status = corpus_release(empty)) != GENG_OK || (status = corpus_bytes_from(NULL, 0, &empty)) != GENG_OK || (status = corpus_release(empty)) != GENG_OK) {
        fprintf(stderr, "the empty String or Bytes from (NULL, 0): %s\n", status_name(status));
        return 1;
    }
    if ((first = call(&first_length)) == NULL) return 1;
    fwrite(first, 1, first_length, stdout);
    fflush(stdout);

    if (strcmp(mode, "once") == 0) return 0;
    if (strcmp(mode, "threads") == 0 && argc == 4) {
        int n = atoi(argv[2]);
        rounds = atoi(argv[3]);
        pthread_t threads[64];
        if (n < 1 || n > 64) return fprintf(stderr, "1 to 64 threads\n"), 2;
        for (int i = 0; i < n; i++) pthread_create(&threads[i], NULL, thread, NULL);
        int failed = 0;
        for (int i = 0; i < n; i++) {
            void *answer;
            pthread_join(threads[i], &answer);
            failed |= answer != NULL;
        }
        return failed;
    }
    if (strcmp(mode, "fork") == 0) {
        if (forked("the forked child") || again("the parent after the fork")) return 1;
        pthread_t threads[4];
        for (int i = 0; i < 4; i++) pthread_create(&threads[i], NULL, until_stopped, NULL);
        int failed = 0;
        for (int i = 0; i < 8 && !failed; i++) {
            nanosleep(&(struct timespec){0, 2000000}, NULL);
            failed = forked("a child forked while 4 threads call");
        }
        stop = 1;
        for (int i = 0; i < 4; i++) {
            void *answer;
            pthread_join(threads[i], &answer);
            failed |= answer != NULL;
        }
        return failed;
    }
    fprintf(stderr, "usage: host once | threads N ROUNDS | fork\n");
    return 2;
}
