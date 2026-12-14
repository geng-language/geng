/* `Time`'s rows that ask Linux (D499; geng-lang docs/m3-native.md §NA24), as
 * the Erlang row answers them: the monotonic clock in milliseconds, the local
 * offset in minutes with the zone's rules (docs/time-zones.md), and a zone's
 * name from `TZ`, `/etc/localtime`'s link into the zoneinfo tree or
 * `/etc/timezone`. */

#define _DEFAULT_SOURCE

#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

#include "geng.h"

/* `CLOCK_MONOTONIC` in whole milliseconds, computed in integers. */
geng_cancel geng_core_time_monotonic(void *build, void *adapter, geng_wait *wait) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    int64_t millis = (int64_t) ts.tv_sec * 1000 + ts.tv_nsec / 1000000;
    geng_succeed(wait, geng_call(build, adapter, (geng_slot[]) {geng_slot_I8(millis)}));
    return (geng_cancel) {0};
}

static int32_t offset_minutes(void) {
    time_t now = time(NULL);
    struct tm local;
    localtime_r(&now, &local);
    return (int32_t) (local.tm_gmtoff / 60);
}

static geng_bytes *text(const char *s, size_t n) {
    geng_bytes *b = geng_alloc(sizeof *b + n, GENG_HEADER_BYTES(sizeof *b + n));
    b->length = (int32_t) n;
    b->pad = 0;
    b->data = (uint8_t *) (b + 1);
    b->buffer = NULL;
    b->block = NULL;
    memcpy(b->data, s, n);
    return b;
}

/* A zone file is a few kilobytes; one past this is not one. */
#define ZONE_FILE_MOST (1 << 20)

/* A regular file that starts with `TZif`, read into `out` (malloc'd), or 0. */
static size_t read_tzif(const char *path, char **out) {
    int fd = open(path, O_RDONLY | O_NONBLOCK | O_CLOEXEC);
    if (fd < 0) return 0;
    struct stat st;
    if (fstat(fd, &st) < 0 || !S_ISREG(st.st_mode) || st.st_size < 4 || st.st_size > ZONE_FILE_MOST) {
        close(fd);
        return 0;
    }
    size_t size = (size_t) st.st_size, used = 0;
    char *buf = malloc(size);
    if (buf == NULL) {
        close(fd);
        return 0;
    }
    while (used < size) {
        ssize_t n = read(fd, buf + used, size - used);
        if (n < 0 && errno == EINTR) continue;
        if (n <= 0) break;
        used += (size_t) n;
    }
    close(fd);
    if (used != size || memcmp(buf, "TZif", 4) != 0) {
        free(buf);
        return 0;
    }
    *out = buf;
    return size;
}

/* The offset now, a newline and the zone's rules, as `Time.fromHost` reads
 * them (geng-lang docs/time-zones.md TZ4), found as the C library finds them:
 * `TZ` unset is `/etc/localtime`; `TZ` empty is UTC; `TZ` naming a file (a
 * path, or a name under `TZDIR` or `/usr/share/zoneinfo`) is that file; and any
 * other `TZ` is a POSIX rule. Rules that cannot be found are left out, and the
 * zone is the offset now. */
geng_cancel geng_core_time_here(void *build, void *adapter, geng_wait *wait) {
    char head[24];
    int head_n = snprintf(head, sizeof head, "%d\n", (int) offset_minutes());
    char *file = NULL;
    size_t file_n = 0;
    const char *rule = NULL;
    const char *tz = getenv("TZ");
    if (tz == NULL) {
        file_n = read_tzif("/etc/localtime", &file);
    } else if (tz[0] == 0) {
        rule = "UTC0";
    } else {
        if (tz[0] == ':') tz++;
        if (tz[0] == '/') {
            file_n = read_tzif(tz, &file);
        } else {
            const char *dir = getenv("TZDIR");
            if (dir == NULL || dir[0] == 0) dir = "/usr/share/zoneinfo";
            char path[PATH_MAX];
            int n = snprintf(path, sizeof path, "%s/%s", dir, tz);
            if (n > 0 && (size_t) n < sizeof path) file_n = read_tzif(path, &file);
        }
        if (file_n == 0) rule = tz;
    }
    size_t rule_n = rule == NULL ? 0 : strlen(rule);
    size_t n = (size_t) head_n + file_n + (rule == NULL ? 0 : 5 + rule_n);
    geng_bytes *b = geng_alloc(sizeof *b + n, GENG_HEADER_BYTES(sizeof *b + n));
    b->length = (int32_t) n;
    b->pad = 0;
    b->data = (uint8_t *) (b + 1);
    b->buffer = NULL;
    b->block = NULL;
    memcpy(b->data, head, (size_t) head_n);
    if (file_n > 0) memcpy(b->data + head_n, file, file_n);
    if (rule != NULL) {
        memcpy(b->data + head_n, "rule ", 5);
        memcpy(b->data + head_n + 5, rule, rule_n);
    }
    free(file);
    geng_succeed(wait, geng_call(build, adapter, (geng_slot[]) {geng_slot_P(b)}));
    return (geng_cancel) {0};
}

static geng_bytes *zone_name(void) {
    const char *tz = getenv("TZ");
    if (tz != NULL && tz[0] != 0) {
        if (tz[0] == ':') tz++;
        return text(tz, strlen(tz));
    }
    static char link[PATH_MAX];
    ssize_t n = readlink("/etc/localtime", link, sizeof link - 1);
    if (n > 0) {
        link[n] = 0;
        char *at = strstr(link, "zoneinfo/");
        return at == NULL ? NULL : text(at + 9, strlen(at + 9));
    }
    FILE *f = fopen("/etc/timezone", "r");
    if (f != NULL) {
        char line[256];
        geng_bytes *name = NULL;
        if (fgets(line, sizeof line, f) != NULL) {
            size_t k = strcspn(line, "\r\n");
            while (k > 0 && (line[k - 1] == ' ' || line[k - 1] == '\t')) k--;
            if (k > 0) name = text(line, k);
        }
        fclose(f);
        return name;
    }
    return NULL;
}

geng_cancel geng_core_time_getZoneName(void *name, void *name_adapter, void *offset, void *offset_adapter,
                                       geng_wait *wait) {
    geng_bytes *zone = zone_name();
    geng_succeed(wait, zone != NULL ? geng_call(name, name_adapter, (geng_slot[]) {geng_slot_P(zone)})
                                    : geng_call(offset, offset_adapter, (geng_slot[]) {geng_slot_I4(-offset_minutes())}));
    return (geng_cancel) {0};
}
