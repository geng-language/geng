/* Main.geng's four rows (geng-lang docs/m3-native.md §NA14's macro half): what
 * the driver needs of files until the `os` package has them (§NA16 step 9).
 * Each answers at once, as D193's convention in C, and fails with the path and
 * strerror. */

#define _DEFAULT_SOURCE

#include <dirent.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "geng.h"

static geng_bytes *bytes_of(const void *data, size_t length) {
    geng_bytes *it = geng_alloc(sizeof *it);
    it->length = (int32_t) length;
    it->pad = 0;
    it->data = geng_alloc_atomic(length ? length : 1);
    it->buffer = NULL;
    memcpy(it->data, data, length);
    return it;
}

static char *c_string(void *string) {
    geng_bytes *s = string;
    char *it = geng_alloc_atomic((size_t) s->length + 1);
    memcpy(it, s->data, (size_t) s->length);
    it[s->length] = '\0';
    return it;
}

static geng_cancel failed(geng_wait *wait, const char *path) {
    char message[4096];
    int n = snprintf(message, sizeof message, "%s: %s", path, strerror(errno));
    geng_fail(wait, geng_slot_P(bytes_of(message, (size_t) n)));
    return (geng_cancel) {0};
}

geng_cancel geng_self_env(void *name, geng_wait *wait) {
    const char *value = getenv(c_string(name));
    if (value == NULL) value = "";
    geng_succeed(wait, geng_slot_P(bytes_of(value, strlen(value))));
    return (geng_cancel) {0};
}

geng_cancel geng_self_list(void *directory, geng_wait *wait) {
    char *path = c_string(directory);
    DIR *dir = opendir(path);
    if (dir == NULL) return failed(wait, path);
    size_t used = 0, capacity = 4096;
    char *names = malloc(capacity);
    struct dirent *entry;
    while ((entry = readdir(dir)) != NULL) {
        size_t n = strlen(entry->d_name);
        while (used + n + 1 > capacity) names = realloc(names, capacity *= 2);
        memcpy(names + used, entry->d_name, n);
        used += n;
        names[used++] = '\n';
    }
    closedir(dir);
    geng_succeed(wait, geng_slot_P(bytes_of(names, used)));
    free(names);
    return (geng_cancel) {0};
}

geng_cancel geng_self_read(void *file, geng_wait *wait) {
    char *path = c_string(file);
    FILE *in = fopen(path, "rb");
    if (in == NULL) return failed(wait, path);
    fseek(in, 0, SEEK_END);
    long length = ftell(in);
    fseek(in, 0, SEEK_SET);
    geng_bytes *it = bytes_of("", 0);
    it->data = geng_alloc_atomic(length ? (size_t) length : 1);
    it->length = (int32_t) length;
    size_t got = fread(it->data, 1, (size_t) length, in);
    fclose(in);
    if (got != (size_t) length) return failed(wait, path);
    geng_succeed(wait, geng_slot_P(it));
    return (geng_cancel) {0};
}

geng_cancel geng_self_write(void *file, void *text, geng_wait *wait) {
    char *path = c_string(file);
    geng_bytes *t = text;
    FILE *out = fopen(path, "wb");
    if (out == NULL) return failed(wait, path);
    size_t put = fwrite(t->data, 1, (size_t) t->length, out);
    if (fclose(out) != 0 || put != (size_t) t->length) return failed(wait, path);
    geng_succeed(wait, geng_slot_U(0));
    return (geng_cancel) {0};
}
