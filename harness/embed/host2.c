/* harness/embed.py's two-library host (docs/m3-embed.md §EM8, §EM19): two
 * corpus cases built as the libraries `one` and `two`, each with its own
 * Boehm and its own layer 0, loaded into one process. Each one's output is
 * written once, `one`'s and then `two`'s, and then THREADS threads call both,
 * alternately, ROUNDS times, and every answer must be its library's first.
 *
 *     ./host2 THREADS ROUNDS */
#include "one.h"
#include "two.h"

#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    const char *name;
    geng_status (*output)(geng_handle *);
    geng_status (*to_utf8)(geng_handle, const uint8_t **, size_t *);
    geng_status (*release)(geng_handle);
    uint8_t *first;
    size_t length;
} library;

static library libraries[2] = {
    {"one", one_output, one_string_to_utf8, one_release, NULL, 0},
    {"two", two_output, two_string_to_utf8, two_release, NULL, 0},
};

static uint8_t *call(library *lib, size_t *length) {
    geng_handle s = 0;
    const uint8_t *bytes;
    geng_status status;
    if ((status = lib->output(&s)) != GENG_OK || (status = lib->to_utf8(s, &bytes, length)) != GENG_OK) {
        fprintf(stderr, "%s answered status %d\n", lib->name, status);
        return NULL;
    }
    uint8_t *copy = malloc(*length + 1);
    memcpy(copy, bytes, *length);
    if ((status = lib->release(s)) != GENG_OK) {
        fprintf(stderr, "%s's release answered status %d\n", lib->name, status);
        free(copy);
        return NULL;
    }
    return copy;
}

static int rounds;

static void *thread(void *arg) {
    (void) arg;
    for (int i = 0; i < rounds; i++)
        for (int l = 0; l < 2; l++) {
            size_t length;
            uint8_t *bytes = call(&libraries[l], &length);
            int differs = bytes == NULL || length != libraries[l].length || memcmp(bytes, libraries[l].first, length) != 0;
            free(bytes);
            if (differs) {
                fprintf(stderr, "%s answered a thread what it did not answer first\n", libraries[l].name);
                return (void *) 1;
            }
        }
    return NULL;
}

int main(int argc, char **argv) {
    if (argc != 3) return fprintf(stderr, "usage: host2 THREADS ROUNDS\n"), 2;
    int n = atoi(argv[1]);
    rounds = atoi(argv[2]);
    if (n < 1 || n > 64) return fprintf(stderr, "1 to 64 threads\n"), 2;
    if (one_init() != GENG_OK || two_init() != GENG_OK) return fprintf(stderr, "init failed\n"), 1;
    for (int l = 0; l < 2; l++) {
        if ((libraries[l].first = call(&libraries[l], &libraries[l].length)) == NULL) return 1;
        fwrite(libraries[l].first, 1, libraries[l].length, stdout);
    }
    fflush(stdout);
    pthread_t threads[64];
    for (int i = 0; i < n; i++) pthread_create(&threads[i], NULL, thread, NULL);
    int failed = 0;
    for (int i = 0; i < n; i++) {
        void *answer;
        pthread_join(threads[i], &answer);
        failed |= answer != NULL;
    }
    return failed;
}
